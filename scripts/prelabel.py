"""Bước 4: pre-label ảnh thật bằng model tốt nhất, xuất COCO để "Upload annotations" vào CVAT,
và chia sẵn 2 nửa A/B cho bài đo thời gian (Bước 5).

    python scripts/prelabel.py --model runs/E6_fewshot5/weights/best.pt --source bdd_timing --conf 0.25
    python scripts/prelabel.py --model yolo26s.pt --source bdd_val --n 100 --out runs/prelabel/thu_E0   # chạy thử

Nhận model train trên 6 lớp chung, hoặc model COCO gốc (E0, tự ánh xạ lớp như evaluate.py).

Ra thư mục runs/prelabel/<source>/:
    images/                ảnh để tạo task CVAT (copy, có thể nén zip để upload)
    prelabels_all.json     COCO, mọi ảnh
    prelabels_A.json / _B  COCO, riêng từng nửa (để chỉ nạp pre-label cho nửa cần "sửa")
    assignment.csv         ai làm nửa nào, cách nào, thứ tự nào (xen kẽ để loại hiệu ứng quen tay)
    gt_bdd100k.json        nhãn chuẩn BDD100K (đã ghép lớp) để timing_report.py chấm chất lượng
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import shutil
from pathlib import Path

from PIL import Image

from common import REPO_ROOT, load_class_map
from evaluate import COCO_TO_COMMON, read_gt, read_list


def coco(images: list[dict], anns: list[dict], classes: list[str]) -> dict:
    return {"images": images, "annotations": anns,
            "categories": [{"id": i + 1, "name": c, "supercategory": ""} for i, c in enumerate(classes)]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--source", default="bdd_timing", help="tên danh sách trong YOLO_ROOT hoặc một thư mục ảnh")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--device", default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n", type=int, default=None, help="chỉ lấy ngẫu nhiên n ảnh (theo --seed) để chạy thử")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    from ultralytics import YOLO

    classes = load_class_map()["classes"]
    src = Path(args.source)
    imgs = sorted(src.glob("*.jpg")) if src.is_dir() else read_list(args.source)
    if args.n and args.n < len(imgs):
        imgs = sorted(random.Random(args.seed).sample(imgs, args.n))
    out = args.out or REPO_ROOT / "runs" / "prelabel" / (src.name if src.is_dir() else args.source)
    (out / "images").mkdir(parents=True, exist_ok=True)

    model = YOLO(args.model)
    names = model.names
    if [names[i] for i in sorted(names)] == classes:
        remap = {i: i for i in names}
    elif len(names) == 80 and names.get(2) == "car":  # model COCO gốc (E0)
        remap = {i: classes.index(COCO_TO_COMMON[n]) for i, n in names.items() if n in COCO_TO_COMMON}
        print("Model COCO: ánh xạ", {names[k]: classes[v] for k, v in remap.items()})
    else:
        raise SystemExit("Model phải là COCO gốc hoặc train trên 6 lớp chung (configs/class_map.yaml).")

    images, anns, gt_anns, has_gt = [], [], [], True
    for i, p in enumerate(imgs, 1):
        shutil.copy2(p, out / "images" / p.name)
        w, h = Image.open(p).size
        images.append({"id": i, "file_name": p.name, "width": w, "height": h})
        r = next(iter(model.predict(str(p), imgsz=args.imgsz, conf=args.conf, device=args.device,
                                    classes=list(remap), verbose=False)))
        for (x1, y1, x2, y2), c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist()):
            anns.append({"id": len(anns) + 1, "image_id": i, "category_id": remap[int(c)] + 1,
                         "bbox": [round(x1, 2), round(y1, 2), round(x2 - x1, 2), round(y2 - y1, 2)],
                         "area": round((x2 - x1) * (y2 - y1), 2), "iscrowd": 0,
                         "score": round(s, 4), "attributes": {"score": round(s, 4)}})
        lab = p.parent.parent / "labels" / f"{p.stem}.txt"
        if lab.exists():
            gb, gc = read_gt(p, w, h)
            for (x1, y1, x2, y2), c in zip(gb.tolist(), gc.tolist()):
                gt_anns.append({"id": len(gt_anns) + 1, "image_id": i, "category_id": int(c) + 1,
                                "bbox": [x1, y1, x2 - x1, y2 - y1], "area": (x2 - x1) * (y2 - y1), "iscrowd": 0})
        else:
            has_gt = False
        print(f"\r  {i}/{len(imgs)}", end="", flush=True)
    print()

    # Chia nửa A/B ngẫu nhiên nhưng cố định
    order = list(range(len(images)))
    random.Random(args.seed).shuffle(order)
    half = {images[k]["file_name"]: ("A" if j < len(order) // 2 else "B") for j, k in enumerate(order)}
    for part in ("A", "B"):
        ids = {im["id"] for im in images if half[im["file_name"]] == part}
        sub_imgs = [im for im in images if im["id"] in ids]
        (out / f"prelabels_{part}.json").write_text(
            json.dumps(coco(sub_imgs, [a for a in anns if a["image_id"] in ids], classes)), encoding="utf-8")
    (out / "prelabels_all.json").write_text(json.dumps(coco(images, anns, classes)), encoding="utf-8")
    if has_gt:
        (out / "gt_bdd100k.json").write_text(json.dumps(coco(images, gt_anns, classes)), encoding="utf-8")

    with open(out / "assignment.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["annotator", "order", "half", "mode"])
        # Người 1: gán từ đầu A trước, rồi sửa pre-label B. Người 2: sửa pre-label A trước, rồi gán từ đầu B.
        w.writerows([["nguoi1", 1, "A", "scratch"], ["nguoi1", 2, "B", "prelabel"],
                     ["nguoi2", 1, "A", "prelabel"], ["nguoi2", 2, "B", "scratch"]])
    with open(out / "halves.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image", "half"])
        w.writerows(sorted(half.items()))

    print(f"{len(images)} ảnh, {len(anns)} box pre-label (conf >= {args.conf}) -> {out}")
    print("CVAT: tạo task với ảnh trong images/, rồi Actions > Upload annotations > COCO 1.0 > prelabels_<nửa>.json")


if __name__ == "__main__":
    from common import start_log

    start_log(__file__)
    main()
