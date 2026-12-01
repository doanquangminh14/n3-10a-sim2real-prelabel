"""SHIFT (discrete, camera front) -> YOLO.

Đầu vào (do download.py của SHIFT DevKit tải về):
    <root>/discrete/images/<split>/front/det_2d.json   nhãn dạng Scalabel
    <root>/discrete/images/<split>/front/img.zip        ảnh: <videoName>/<frame>_img_front.jpg
      (hoặc thư mục đã giải nén, truyền bằng --img)

Đầu ra: <YOLO_ROOT>/shift_<split>/{images,labels,meta.csv}
    tên ảnh: <videoName>_<name>
    group  : videoName (chuỗi), để chia tập theo chuỗi

Ví dụ:
    python scripts/convert_shift.py --split val
    python scripts/convert_shift.py --split train --max-per-seq 10   # giới hạn số ảnh mỗi chuỗi
"""
from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

from common import DATA_ROOT, YOLO_ROOT, Converter, link_or_copy, write_labels, write_meta

SHIFT_W, SHIFT_H = 1280, 800


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", default="val")
    ap.add_argument("--root", type=Path, default=DATA_ROOT / "shift")
    ap.add_argument("--ann", type=Path, default=None, help="mặc định <root>/discrete/images/<split>/front/det_2d.json")
    ap.add_argument("--img", type=Path, default=None, help="img.zip hoặc thư mục ảnh đã giải nén")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--max-per-seq", type=int, default=0, help="0 = lấy hết")
    args = ap.parse_args()

    base = args.root / "discrete" / "images" / args.split / "front"
    ann = args.ann or base / "det_2d.json"
    img = args.img or (base / "img.zip" if (base / "img.zip").exists() else base / "img")
    out = args.out or YOLO_ROOT / f"shift_{args.split}"

    print(f"Đọc {ann} ...")
    with open(ann, encoding="utf-8") as f:
        data = json.load(f)
    frames = data["frames"] if isinstance(data, dict) else data

    zf = zipfile.ZipFile(img) if img.suffix == ".zip" else None
    zip_names = set(zf.namelist()) if zf else set()

    conv = Converter("shift")
    meta, per_seq, missing = [], {}, 0
    for fr in frames:
        seq, name = fr["videoName"], fr["name"]
        if args.max_per_seq and per_seq.get(seq, 0) >= args.max_per_seq:
            continue
        stem = f"{seq}_{Path(name).stem}"
        dst = out / "images" / f"{stem}.jpg"
        rel = f"{seq}/{name}"
        if zf:
            member = next((m for m in (rel, f"img/{rel}", f"front/{rel}") if m in zip_names), None)
            if member is None:
                missing += 1
                continue
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(zf.read(member))
        else:
            src = img / rel
            if not src.exists():
                missing += 1
                continue
            link_or_copy(src, dst)
        per_seq[seq] = per_seq.get(seq, 0) + 1

        lines = []
        for lab in fr.get("labels") or []:
            b = lab.get("box2d")
            if not b:
                continue
            line = conv.box_to_yolo(lab["category"], b["x1"], b["y1"], b["x2"], b["y2"], SHIFT_W, SHIFT_H)
            if line:
                lines.append(line)
        write_labels(out / "labels" / f"{stem}.txt", lines)
        attrs = fr.get("attributes") or {}
        meta.append({"stem": stem, "group": seq, "frame": fr.get("frameIndex", ""),
                     "timeofday": attrs.get("timeofday_coarse", attrs.get("timeofday", "")),
                     "weather": attrs.get("weather_coarse", attrs.get("weather", "")),
                     "n_boxes": len(lines),
                     **{f"attr_{k}": v for k, v in attrs.items()}})
    write_meta(out / "meta.csv", meta)
    print(conv.report())
    print(f"Số ảnh: {len(meta)}  | số chuỗi: {len(per_seq)}  | thiếu ảnh: {missing}  | ra: {out}")


if __name__ == "__main__":
    main()
