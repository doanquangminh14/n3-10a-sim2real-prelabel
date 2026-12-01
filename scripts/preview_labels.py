"""Vẽ nhãn YOLO lên ảnh để kiểm tra bằng mắt (Bước 1b, mục 4: 20–30 ảnh mỗi bộ).

    python scripts/preview_labels.py --dataset vkitti2 -n 30
    python scripts/preview_labels.py --dataset bdd100k_val -n 30 --out runs/preview

Ảnh ra ở runs/preview/<dataset>/ (mặc định). Mở thư mục đó và xem từng ảnh:
box có khớp vật không, lớp có đúng không, có vật nào bị sót / box rác không.
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw

from common import REPO_ROOT, YOLO_ROOT, load_class_map

COLORS = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#42d4f4"]


def draw(img_path: Path, label_path: Path, names: list[str]) -> Image.Image:
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    d = ImageDraw.Draw(im)
    if label_path.exists():
        for line in label_path.read_text().splitlines():
            p = line.split()
            if len(p) < 5:
                continue
            c, cx, cy, bw, bh = int(p[0]), *map(float, p[1:5])
            x1, y1, x2, y2 = (cx - bw / 2) * w, (cy - bh / 2) * h, (cx + bw / 2) * w, (cy + bh / 2) * h
            col = COLORS[c % len(COLORS)]
            d.rectangle([x1, y1, x2, y2], outline=col, width=2)
            tag = names[c] + (f" {float(p[5]):.2f}" if len(p) > 5 else "")
            d.text((x1 + 2, max(0, y1 - 11)), tag, fill=col)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", required=True, help="thư mục trong YOLO_ROOT, vd vkitti2, shift_val, bdd100k_val")
    ap.add_argument("-n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "runs" / "preview")
    args = ap.parse_args()

    names = load_class_map()["classes"]
    root = YOLO_ROOT / args.dataset
    imgs = sorted((root / "images").glob("*.jpg"))
    if not imgs:
        raise SystemExit(f"Không có ảnh trong {root / 'images'}")
    pick = random.Random(args.seed).sample(imgs, min(args.n, len(imgs)))
    out = args.out / args.dataset
    out.mkdir(parents=True, exist_ok=True)
    for p in pick:
        draw(p, root / "labels" / f"{p.stem}.txt", names).save(out / p.name, quality=90)
    print(f"Đã vẽ {len(pick)} ảnh vào {out}")


if __name__ == "__main__":
    from common import start_log

    start_log(__file__)
    main()
