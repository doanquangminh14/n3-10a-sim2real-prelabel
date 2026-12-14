"""Chấm các model 2 lớp car/truck (bài nhóm, YOLO11m) trên CÙNG 10.000 ảnh BDD val của repo.

Cùng cách chấm với scripts/evaluate.py (conf 0.001, NMS IoU 0.7, max_det 300, ảnh 960, KHÔNG TTA),
nhưng chỉ giữ 2 lớp: nhãn thật car/truck, dự đoán car/truck. Model COCO gốc: car (2) -> car, truck (7) -> truck.
Model 6 lớp của repo (vd R_fs5_e40): giữ lớp 0, 1.

    python scripts/eval_2lop.py predict --name coco_yolo11m --model yolo11m.pt
    python scripts/eval_2lop.py predict --name v4_pilot6 --model bainhom/pilot6_best.pt
    python scripts/eval_2lop.py predict --name v5_1280_tta --model <pt> --imgsz 1280 --tta --batch 4
    python scripts/eval_2lop.py report  --names coco_yolo11m v4_pilot6 ... --boot 200

Dự đoán lưu ở runs/eval_2lop/<name>.pkl, bảng kết quả ở runs/eval_2lop/report.json.
"""
import argparse
import csv
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import REPO_ROOT, YOLO_ROOT  # noqa: E402
from evaluate import match, predict_all, read_gt, read_list  # noqa: E402

OUT = REPO_ROOT / "runs" / "eval_2lop"
SUBSETS = {"Toàn bộ": None, "Ban ngày": ("timeofday", "daytime"), "Ban đêm": ("timeofday", "night"),
           "Trời mưa": ("weather", "rainy"), "Ban đêm + mưa": ("both", None)}


def keep2(box, cls, conf=None):
    k = (cls == 0) | (cls == 1)
    return (box[k], cls[k]) if conf is None else (box[k], cls[k], conf[k])


def cmd_predict(a):
    from ultralytics import YOLO

    m = YOLO(a.model)
    names = m.names
    if len(names) == 80 and names.get(2) == "car":
        remap = {2: 0, 7: 1}
    else:
        remap = {i: i for i in names if names[i] in ("car", "truck") and i in (0, 1)}
    print(a.name, "· lớp:", {names[k]: ["car", "truck"][v] for k, v in remap.items()})
    imgs = read_list("bdd_val")
    if a.imgsz == 960 and not a.tta:
        stats = predict_all(m, imgs, 960, 16, 0, remap)
    else:
        stats = predict_tta(m, imgs, a.imgsz, a.batch, remap, a.tta)
    small = {}
    for k, x in stats.items():
        gb, gc = keep2(x["gb"], x["gc"])
        pb, pc, conf = x["pb"], x["pc"], x["conf"]
        small[k] = {"conf": conf.astype(np.float32), "pc": pc.astype(np.int8), "gc": gc.astype(np.int8),
                    "tp": match(gb, gc, pb, pc)}
    OUT.mkdir(parents=True, exist_ok=True)
    pickle.dump({"model": str(a.model), "stats": small}, open(OUT / f"{a.name}.pkl", "wb"))
    print("->", OUT / f"{a.name}.pkl")


def predict_tta(m, imgs, imgsz, batch, remap, tta):
    """Như evaluate.predict_all nhưng có thêm TTA (augment=True: lật ngang + nhiều cỡ ảnh, gộp bằng NMS) và cỡ ảnh khác."""
    import time

    out, t0 = {}, time.time()
    for s in range(0, len(imgs), batch):
        chunk = imgs[s: s + batch]
        for p, r in zip(chunk, m.predict([str(x) for x in chunk], imgsz=imgsz, conf=0.001, iou=0.7, max_det=300,
                                         device=0, verbose=False, stream=True, augment=tta)):
            b = r.boxes
            box, cls, conf = b.xyxy.cpu().numpy(), b.cls.cpu().numpy().astype(int), b.conf.cpu().numpy()
            keep = np.array([c in remap for c in cls], dtype=bool)
            box, conf = box[keep], conf[keep]
            cls = np.array([remap[c] for c in cls[keep]], dtype=int)
            h, w = r.orig_shape
            gb, gc = read_gt(p, w, h)
            out[p.stem] = {"pb": box, "pc": cls, "conf": conf, "gb": gb, "gc": gc}
        if (s // batch) % 50 == 0:
            n = s + len(chunk); print(f"  {n}/{len(imgs)} · {1000 * (time.time() - t0) / n:.0f} ms/ảnh", flush=True)
    print(f"  tổng {time.time() - t0:.0f}s · {1000 * (time.time() - t0) / len(imgs):.0f} ms/ảnh", flush=True)
    return out


def concat(stats, keys):
    tp = np.concatenate([stats[k]["tp"] for k in keys])
    conf = np.concatenate([stats[k]["conf"] for k in keys])
    pc = np.concatenate([stats[k]["pc"] for k in keys])
    gc = np.concatenate([stats[k]["gc"] for k in keys])
    return tp, conf, pc, gc


def ap50(stats, keys):
    from ultralytics.utils.metrics import ap_per_class

    tp, conf, pc, gc = concat(stats, keys)
    _, _, _, _, _, ap, ucls, *_ = ap_per_class(tp, conf, pc, gc)
    per = {int(c): float(ap[i, 0]) for i, c in enumerate(ucls)}
    return float(np.mean([per.get(0, 0.0), per.get(1, 0.0)])), per


def cmd_report(a):
    meta = {r["stem"]: r for r in csv.DictReader(open(YOLO_ROOT / "bdd100k_val/meta.csv", encoding="utf-8"))}
    runs = {n: pickle.load(open(OUT / f"{n}.pkl", "rb"))["stats"] for n in a.names}
    stems = sorted(next(iter(runs.values())))
    assert all(sorted(s) == stems for s in runs.values()), "các model phải chấm cùng bộ ảnh"

    def subset(rule):
        if rule is None:
            return stems
        if rule[0] == "both":
            return [s for s in stems if meta[s]["timeofday"] == "night" and meta[s]["weather"] == "rainy"]
        return [s for s in stems if meta[s][rule[0]] == rule[1]]

    rng = np.random.default_rng(0)
    rep = {}
    for sname, rule in SUBSETS.items():
        keys = subset(rule)
        n_gt = sum(len(runs[a.names[0]][k]["gc"]) for k in keys)
        row = {"n_images": len(keys), "n_boxes": n_gt, "models": {}}
        for n in a.names:
            m, per = ap50(runs[n], keys)
            row["models"][n] = {"map50": m, "car": per.get(0, 0.0), "truck": per.get(1, 0.0)}
        # bootstrap theo ảnh, cùng mẫu cho mọi model (so cặp)
        if a.boot:
            draws = {n: [] for n in a.names}
            for _ in range(a.boot):
                idx = rng.integers(0, len(keys), len(keys))
                ks = [keys[i] for i in idx]
                for n in a.names:
                    draws[n].append(ap50(runs[n], ks)[0])
            for n in a.names:
                d = np.array(draws[n]); row["models"][n]["ci95"] = [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
            row["diff_ci95"] = {}
            for i, x in enumerate(a.names):
                for y in a.names[i + 1:]:
                    d = np.array(draws[y]) - np.array(draws[x])
                    row["diff_ci95"][f"{y} - {x}"] = [float(d.mean()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
        rep[sname] = row
        print(f"\n== {sname}: {len(keys)} ảnh, {n_gt} khung car/truck")
        for n, v in row["models"].items():
            ci = f"  [{100 * v['ci95'][0]:.1f}–{100 * v['ci95'][1]:.1f}]" if "ci95" in v else ""
            print(f"  {n:22s} mAP50 {100 * v['map50']:5.1f}{ci}   car {100 * v['car']:5.1f}  truck {100 * v['truck']:5.1f}")
        for k, (m, lo, hi) in row.get("diff_ci95", {}).items():
            print(f"    {k:40s} {100 * m:+5.1f}  [{100 * lo:+.1f}, {100 * hi:+.1f}]")
    json.dump(rep, open(OUT / "report.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n->", OUT / "report.json")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("predict"); p.add_argument("--name", required=True); p.add_argument("--model", required=True); p.add_argument("--imgsz", type=int, default=960); p.add_argument("--tta", action="store_true"); p.add_argument("--batch", type=int, default=8)
    r = sub.add_parser("report"); r.add_argument("--names", nargs="+", required=True); r.add_argument("--boot", type=int, default=0)
    a = ap.parse_args()
    {"predict": cmd_predict, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
