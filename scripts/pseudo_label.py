"""Self-training (E7): model tốt nhất từ sim tự gán nhãn ảnh BDD100K train KHÔNG dùng nhãn thật,
giữ box điểm cao, ghi thành tập bdd100k_pseudo để train lại.

    python scripts/pseudo_label.py --model runs/E4_mix_strongaug/weights/best.pt --n 10000 --conf 0.5

Sau đó: python scripts/train.py E7
Lưu ý: nhãn thật của các ảnh này không được đọc ở đây (chỉ dùng đường dẫn ảnh).
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

from common import YOLO_ROOT, link_or_copy, load_class_map, write_labels
from evaluate import read_list
from make_splits import write_data_yamls


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--source", default="bdd_pseudo_pool")
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--conf", type=float, default=0.5, help="chỉ giữ box có điểm >= ngưỡng")
    ap.add_argument("--min-boxes", type=int, default=0, help="bỏ ảnh có ít box hơn (0 = giữ cả ảnh nền)")
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default=None)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    from ultralytics import YOLO

    classes = load_class_map()["classes"]
    model = YOLO(args.model)
    if [model.names[i] for i in sorted(model.names)] != classes:
        raise SystemExit("Model phải được train trên 6 lớp chung.")
    imgs = read_list(args.source)
    random.Random(args.seed).shuffle(imgs)
    imgs = imgs[: args.n]
    out = YOLO_ROOT / "bdd100k_pseudo"
    kept, n_boxes = [], 0
    for s in range(0, len(imgs), args.batch):
        chunk = imgs[s: s + args.batch]
        for p, r in zip(chunk, model.predict([str(x) for x in chunk], imgsz=args.imgsz, conf=args.conf,
                                             device=args.device, verbose=False, stream=True)):
            xywhn, cls = r.boxes.xywhn.cpu().numpy(), r.boxes.cls.cpu().numpy().astype(int)
            if len(cls) < args.min_boxes:
                continue
            lines = [f"{c} {x:.6f} {y:.6f} {w:.6f} {h:.6f}" for c, (x, y, w, h) in zip(cls, xywhn)]
            write_labels(out / "labels" / f"{p.stem}.txt", lines)
            link_or_copy(Path(p), out / "images" / p.name)
            kept.append(f"./bdd100k_pseudo/images/{p.name}")
            n_boxes += len(lines)
        print(f"\r  {min(s + args.batch, len(imgs))}/{len(imgs)}", end="", flush=True)
    print()
    (YOLO_ROOT / "bdd_pseudo.txt").write_text("\n".join(kept) + "\n", encoding="utf-8")
    print(f"Pseudo-label: {len(kept)} ảnh, {n_boxes} box (conf >= {args.conf}) -> {out}")
    write_data_yamls()


if __name__ == "__main__":
    from common import start_log

    start_log(__file__)
    main()
