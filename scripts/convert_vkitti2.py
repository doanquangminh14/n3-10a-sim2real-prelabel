"""Virtual KITTI 2 -> YOLO.

Đầu vào (giải nén 2 file tải về):
    <textgt>/SceneXX/<variation>/bbox.txt, info.txt
    <rgb>/SceneXX/<variation>/frames/rgb/Camera_<c>/rgb_<frame:05d>.jpg

bbox.txt: frame cameraID trackID left right top bottom number_pixels truncation_ratio occupancy_ratio isMoving
info.txt: trackID label model color   (label: Car / Van / Truck)

Đầu ra: <YOLO_ROOT>/vkitti2/{images,labels,meta.csv}
    tên ảnh: SceneXX_<variation>_c<cam>_<frame:05d>.jpg
    group  : SceneXX  (mọi biến thể thời tiết/góc của cùng một cảnh chung một nhóm,
             để make_splits không để lọt cùng khung hình vào cả train lẫn val)

Ví dụ:
    python scripts/convert_vkitti2.py --textgt D:/data/vkitti2/textgt --rgb D:/data/vkitti2/rgb
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from PIL import Image

from common import YOLO_ROOT, Converter, link_or_copy, write_labels, write_meta

VKITTI_W, VKITTI_H = 1242, 375
WEATHER = {"fog": "foggy", "rain": "rainy", "overcast": "overcast", "clone": "clear",
           "morning": "clear", "sunset": "clear"}
TIMEOFDAY = {"morning": "dawn/dusk", "sunset": "dawn/dusk"}


def read_info(path: Path) -> dict[int, str]:
    out = {}
    for line in path.read_text().splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            out[int(parts[0])] = parts[1]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--textgt", type=Path, required=True)
    ap.add_argument("--rgb", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=YOLO_ROOT / "vkitti2")
    ap.add_argument("--cameras", type=int, nargs="+", default=[0], help="0 = camera trái (mặc định)")
    ap.add_argument("--variations", nargs="+", default=None, help="mặc định: tất cả")
    ap.add_argument("--stride", type=int, default=1, help="lấy 1 frame mỗi N frame")
    ap.add_argument("--labels-only", action="store_true", help="ghi nhãn kể cả khi chưa có ảnh (để thử)")
    args = ap.parse_args()

    conv = Converter("vkitti2")
    meta, missing = [], 0
    for bbox_file in sorted(args.textgt.glob("Scene*/*/bbox.txt")):
        var_dir = bbox_file.parent
        scene, variation = var_dir.parent.name, var_dir.name
        if args.variations and variation not in args.variations:
            continue
        info = read_info(var_dir / "info.txt")
        boxes = defaultdict(list)  # (frame, cam) -> rows
        for line in bbox_file.read_text().splitlines()[1:]:
            p = line.split()
            boxes[(int(p[0]), int(p[1]))].append(p)
        frames = sorted({f for f, _ in boxes})
        for cam in args.cameras:
            img_dir = args.rgb / scene / variation / "frames" / "rgb" / f"Camera_{cam}"
            # Frame không có box nào không xuất hiện trong bbox.txt: lấy dải frame theo ảnh có thật
            n_img = len(list(img_dir.glob("rgb_*.jpg"))) if img_dir.exists() else 0
            n_frames = max(n_img, (max(frames) + 1) if frames else 0)
            all_frames = range(0, n_frames, args.stride)
            size = None
            for frame in all_frames:
                src = img_dir / f"rgb_{frame:05d}.jpg"
                if not src.exists():
                    missing += 1
                    if not args.labels_only:
                        continue
                if size is None:
                    size = Image.open(src).size if src.exists() else (VKITTI_W, VKITTI_H)
                w, h = size
                lines = []
                for p in boxes.get((frame, cam), []):
                    track = int(p[2])
                    left, right, top, bottom = map(float, p[3:7])
                    line = conv.box_to_yolo(info.get(track, "unknown"), left, top, right + 1, bottom + 1,
                                            w, h, occupancy=float(p[9]), truncation=float(p[8]))
                    if line:
                        lines.append(line)
                stem = f"{scene}_{variation}_c{cam}_{frame:05d}"
                write_labels(args.out / "labels" / f"{stem}.txt", lines)
                if src.exists():
                    link_or_copy(src, args.out / "images" / f"{stem}.jpg")
                meta.append({"stem": stem, "group": scene, "variation": variation, "camera": cam,
                             "frame": frame, "timeofday": TIMEOFDAY.get(variation, "daytime"),
                             "weather": WEATHER.get(variation, "clear"), "n_boxes": len(lines)})
    write_meta(args.out / "meta.csv", meta)
    print(conv.report())
    print(f"Số ảnh: {len(meta)}  | thiếu ảnh gốc: {missing}  | ra: {args.out}")


if __name__ == "__main__":
    from common import start_log

    start_log(__file__)
    main()
