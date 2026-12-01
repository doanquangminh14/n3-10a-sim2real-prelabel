"""BDD100K (Detection 2020 labels) -> YOLO.

Đọc thẳng file nhãn det_20 (không cần qua COCO), nên không phụ thuộc toolkit bdd100k.

Đầu vào (sau khi giải nén 2 gói tải từ bdd-data.berkeley.edu):
    <root>/images/100k/<split>/*.jpg
    <root>/labels/det_20/det_<split>.json    (Detection 2020)
      hoặc <root>/labels/bdd100k_labels_images_<split>.json  (bản 2018, có trong gói BDD100K.zip của đội)

Mỗi phần tử JSON: {"name", "attributes": {"weather","timeofday","scene"},
                    "labels": [{"category", "attributes": {"occluded","truncated"}, "box2d": {...}}]}

Đầu ra: <YOLO_ROOT>/bdd100k_<split>/{images,labels,meta.csv}
    meta.csv giữ timeofday / weather / scene để đánh giá mAP theo điều kiện.
    group = tên ảnh (ảnh BDD100K là các video khác nhau, không có chuỗi).

Ví dụ:
    python scripts/convert_bdd100k.py --split val
    python scripts/convert_bdd100k.py --split train
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import DATA_ROOT, YOLO_ROOT, Converter, link_or_copy, write_labels, write_meta

BDD_W, BDD_H = 1280, 720


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", default="val", choices=["train", "val"])
    ap.add_argument("--root", type=Path, default=DATA_ROOT / "bdd100k")
    ap.add_argument("--ann", type=Path, default=None)
    ap.add_argument("--img", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    if args.ann:
        ann = args.ann
    else:  # Detection 2020 (det_20) nếu có, không thì bản 2018 (bdd100k_labels_images_*.json)
        cands = [args.root / "labels" / "det_20" / f"det_{args.split}.json",
                 args.root / "labels" / f"bdd100k_labels_images_{args.split}.json"]
        ann = next((c for c in cands if c.exists()), cands[0])
    img = args.img or args.root / "images" / "100k" / args.split
    out = args.out or YOLO_ROOT / f"bdd100k_{args.split}"

    # Một số bản chép lại chia ảnh vào thư mục con (vd train/trainA, train/testB): tìm đệ quy theo tên
    index = {p.name: p for p in img.rglob("*.jpg")}
    print(f"{len(index)} ảnh trong {img}")

    print(f"Đọc {ann} ...")
    with open(ann, encoding="utf-8") as f:
        frames = json.load(f)

    conv = Converter("bdd100k")
    meta, missing = [], 0
    for fr in frames:
        src = index.get(fr["name"])
        if src is None:
            missing += 1
            continue
        stem = Path(fr["name"]).stem
        lines = []
        for lab in fr.get("labels") or []:
            b = lab.get("box2d")
            if not b:
                continue
            line = conv.box_to_yolo(lab["category"], b["x1"], b["y1"], b["x2"], b["y2"], BDD_W, BDD_H)
            if line:
                lines.append(line)
        write_labels(out / "labels" / f"{stem}.txt", lines)
        link_or_copy(src, out / "images" / f"{stem}.jpg")
        a = fr.get("attributes") or {}
        meta.append({"stem": stem, "group": stem, "timeofday": a.get("timeofday", ""),
                     "weather": a.get("weather", ""), "scene": a.get("scene", ""), "n_boxes": len(lines)})
    write_meta(out / "meta.csv", meta)
    print(conv.report())
    print(f"Số ảnh: {len(meta)}  | thiếu ảnh: {missing}  | ra: {out}")


if __name__ == "__main__":
    from common import start_log

    start_log(__file__)
    main()
