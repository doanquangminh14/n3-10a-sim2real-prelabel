"""Bước 5–6: tổng hợp thời gian gán nhãn và chất lượng nhãn cuối.

Đầu vào:
    experiments/timing_log.csv   mỗi dòng một ảnh (mẫu: experiments/timing_log_template.csv)
        image, annotator, mode (scratch | prelabel), seconds, added, deleted, modified
    --exports                    (tùy chọn) file COCO xuất từ CVAT sau khi làm xong, đặt tên
                                 <annotator>_<mode>.json, ví dụ nguoi1_scratch.json
    --gt                         runs/prelabel/<source>/gt_bdd100k.json (do prelabel.py sinh)

    python scripts/timing_report.py --log experiments/timing_log.csv \
        --exports runs/cvat_exports --gt runs/prelabel/bdd_timing/gt_bdd100k.json
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from common import REPO_ROOT
from evaluate import match


def load_coco(path: Path) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    d = json.loads(path.read_text(encoding="utf-8"))
    cats = {c["id"]: c["name"] for c in d["categories"]}
    names = {im["id"]: Path(im["file_name"]).name for im in d["images"]}
    boxes = defaultdict(list)
    for a in d["annotations"]:
        x, y, w, h = a["bbox"]
        boxes[names[a["image_id"]]].append((x, y, x + w, y + h, cats[a["category_id"]]))
    out = {}
    for n in names.values():
        b = boxes.get(n, [])
        out[n] = (np.array([t[:4] for t in b]).reshape(-1, 4), np.array([t[4] for t in b]))
    return out


def quality(pred: dict, gt: dict) -> dict:
    tp = n_p = n_g = 0
    names = sorted({c for _, cls in gt.values() for c in cls} | {c for _, cls in pred.values() for c in cls})
    idx = {c: i for i, c in enumerate(names)}
    for img, (gb, gc) in gt.items():
        pb, pc = pred.get(img, (np.zeros((0, 4)), np.array([])))
        c = match(gb, np.array([idx[x] for x in gc]), pb, np.array([idx[x] for x in pc]), thresholds=[0.5])
        tp += int(c.sum())
        n_p += len(pb)
        n_g += len(gb)
    p, r = tp / max(n_p, 1), tp / max(n_g, 1)
    return {"precision": p, "recall": r, "f1": 2 * p * r / max(p + r, 1e-9), "n_images": len(gt)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--log", type=Path, default=REPO_ROOT / "experiments" / "timing_log.csv")
    ap.add_argument("--exports", type=Path, default=None)
    ap.add_argument("--gt", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "experiments" / "timing_summary.md")
    args = ap.parse_args()

    df = pd.read_csv(args.log)
    df["ops"] = df[["added", "deleted", "modified"]].sum(axis=1)
    lines = ["# Kết quả đo thời gian gán nhãn", ""]

    by_mode = df.groupby("mode").agg(images=("image", "count"), sec_mean=("seconds", "mean"),
                                     sec_median=("seconds", "median"), added=("added", "mean"),
                                     deleted=("deleted", "mean"), modified=("modified", "mean"),
                                     ops=("ops", "mean"))
    lines += ["## Theo cách làm", "", by_mode.round(2).to_markdown(), ""]

    by_ann = df.pivot_table(index="annotator", columns="mode", values="seconds", aggfunc="mean")
    if {"scratch", "prelabel"} <= set(by_ann.columns):
        by_ann["tiet_kiem_%"] = 100 * (1 - by_ann["prelabel"] / by_ann["scratch"])
    lines += ["## Theo người gán (giây/ảnh)", "", by_ann.round(2).to_markdown(), ""]

    if {"scratch", "prelabel"} <= set(by_mode.index):
        s, p = by_mode.loc["scratch", "sec_mean"], by_mode.loc["prelabel", "sec_mean"]
        lines += [f"**Gán từ đầu:** {s:.1f} s/ảnh · **Sửa pre-label:** {p:.1f} s/ảnh · "
                  f"**Tỉ lệ tiết kiệm = 1 − sửa/gán từ đầu = {100 * (1 - p / s):.1f}%**", ""]

    if args.exports and args.gt:
        gt = load_coco(args.gt)
        rows = []
        for f in sorted(args.exports.glob("*_*.json")):
            annot, mode = f.stem.rsplit("_", 1)
            pred = load_coco(f)
            q = quality(pred, {k: v for k, v in gt.items() if k in pred})
            rows.append({"annotator": annot, "mode": mode, **q})
        if rows:
            lines += ["## Chất lượng nhãn cuối so với nhãn chuẩn BDD100K (IoU 0.5)", "",
                      pd.DataFrame(rows).round(3).to_markdown(index=False), ""]

    text = "\n".join(lines)
    args.out.write_text(text, encoding="utf-8")
    print(text)
    print(f"\nĐã ghi {args.out}")


if __name__ == "__main__":
    from common import start_log

    start_log(__file__)
    main()
