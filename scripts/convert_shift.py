"""SHIFT (discrete, camera front) -> YOLO.

Đầu vào: <root>/discrete/<images|videos>/<split>/front/
    det_2d.json      nhãn dạng Scalabel: frames[] gồm name, videoName, frameIndex, labels[].box2d
    img.zip / img.tar / img/   ảnh: <videoName>/<frame>_img_front.jpg
    seq.csv          (tùy chọn) thời tiết, thời điểm của từng chuỗi

    images = 1 khung hình/giây (bản chính thức, download.py --framerate images)
    videos = 10 khung hình/giây (bản chép lại trên Hugging Face khi máy chủ chính thức sập).
             Mặc định chỉ lấy 1 trên 10 khung hình (--every 10) để tương đương bản images.

Đầu ra: <YOLO_ROOT>/shift_<split>/{images,labels,meta.csv}
    tên ảnh: <videoName>_<frame>    group: videoName (để chia tập theo chuỗi)

Ví dụ:
    python scripts/convert_shift.py --split val                    # tự chọn images hoặc videos
    python scripts/convert_shift.py --split val --every 20          # thưa hơn
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import tarfile
import zipfile
from pathlib import Path

from common import DATA_ROOT, YOLO_ROOT, Converter, link_or_copy, write_labels, write_meta

SHIFT_W, SHIFT_H = 1280, 800


def find_base(root: Path, split: str, framerate: str | None) -> Path:
    for fr in ([framerate] if framerate else ["images", "videos"]):
        base = root / "discrete" / fr / split / "front"
        if (base / "det_2d.json").exists():
            return base
    raise SystemExit(f"Không thấy det_2d.json trong {root}/discrete/<images|videos>/{split}/front")


def frame_index(fr: dict) -> int:
    if fr.get("frameIndex") is not None:
        return int(fr["frameIndex"])
    m = re.match(r"(\d+)", fr["name"])
    return int(m.group(1)) if m else 0


def read_seq_csv(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {r["video"]: r for r in csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", default="val")
    ap.add_argument("--root", type=Path, default=DATA_ROOT / "shift")
    ap.add_argument("--framerate", choices=["images", "videos"], default=None, help="mặc định: tự tìm")
    ap.add_argument("--every", type=int, default=None, help="lấy 1 trên N khung hình (mặc định 10 với videos, 1 với images)")
    ap.add_argument("--ann", type=Path, default=None)
    ap.add_argument("--img", type=Path, default=None, help="img.zip / img.tar / thư mục ảnh")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    base = find_base(args.root, args.split, args.framerate)
    every = args.every or (10 if base.parent.parent.name == "videos" else 1)
    ann = args.ann or base / "det_2d.json"
    img = args.img or next((p for p in (base / "img.zip", base / "img.tar", base / "img") if p.exists()), base / "img")
    out = args.out or YOLO_ROOT / f"shift_{args.split}"
    seq_info = read_seq_csv(base / "seq.csv")
    print(f"Nguồn: {base}  | lấy 1/{every} khung hình  | ảnh: {img.name}")

    print(f"Đọc {ann} ...")
    with open(ann, encoding="utf-8") as f:
        data = json.load(f)
    frames = data["frames"] if isinstance(data, dict) else data
    frames = [fr for fr in frames if frame_index(fr) % every == 0]

    # 1) Nhãn + danh sách ảnh cần lấy
    conv = Converter("shift")
    meta, wanted = [], {}  # wanted: "<seq>/<name>" -> stem
    for fr in frames:
        seq, name = fr["videoName"], fr["name"]
        stem = f"{seq}_{Path(name).stem}"
        lines = []
        for lab in fr.get("labels") or []:
            b = lab.get("box2d")
            if not b:
                continue
            line = conv.box_to_yolo(lab["category"], b["x1"], b["y1"], b["x2"], b["y2"], SHIFT_W, SHIFT_H)
            if line:
                lines.append(line)
        write_labels(out / "labels" / f"{stem}.txt", lines)
        wanted[f"{seq}/{name}"] = stem
        attrs = fr.get("attributes") or {}
        si = seq_info.get(seq, {})
        meta.append({"stem": stem, "group": seq, "frame": frame_index(fr),
                     "timeofday": attrs.get("timeofday_coarse") or si.get("start_timeofday_fine", ""),
                     "weather": attrs.get("weather_coarse") or si.get("start_weather_fine", ""),
                     "town": si.get("town", ""), "n_boxes": len(lines)})

    # 2) Ảnh: đọc thẳng từ file nén, chỉ lấy ảnh cần
    got = set()

    def key_of(member: str) -> str | None:
        parts = member.replace("\\", "/").split("/")
        return "/".join(parts[-2:]) if len(parts) >= 2 else None

    # Ánh xạ (chuỗi, số khung) -> khóa, dùng khi ảnh nằm trong video .mp4
    by_seq: dict[str, dict[int, str]] = {}
    for fr in frames:
        by_seq.setdefault(fr["videoName"], {})[frame_index(fr)] = f"{fr['videoName']}/{fr['name']}"
    frame_mismatch = []

    def take_video(fileobj, seq: str) -> None:
        """Bản videos trên Hugging Face lưu mỗi chuỗi thành <seq>.mp4: cắt khung theo số thứ tự."""
        import tempfile

        import cv2
        need = by_seq.get(seq, {})
        if not need:
            return
        if all((out / "images" / f"{wanted[k]}.jpg").exists() for k in need.values()):
            got.update(need.values())  # đã cắt từ lần chạy trước: bỏ qua, không giải mã lại
            return
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp.write(fileobj.read())
        cap = cv2.VideoCapture(tmp.name)
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            k = need.get(idx)
            if k:
                dst = out / "images" / f"{wanted[k]}.jpg"
                dst.parent.mkdir(parents=True, exist_ok=True)
                if not dst.exists():
                    cv2.imwrite(str(dst), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                got.add(k)
            idx += 1
        cap.release()
        Path(tmp.name).unlink(missing_ok=True)
        if idx - 1 < max(need):
            frame_mismatch.append((seq, idx, max(need) + 1))

    if img.suffix == ".tar":
        with tarfile.open(img) as tf:
            for i, m in enumerate(tf):
                if m.isfile() and m.name.endswith(".mp4"):
                    take_video(tf.extractfile(m), Path(m.name).stem)
                    print(f"\r  video {i}: đã lấy {len(got)}/{len(wanted)} ảnh", end="", flush=True)
                    continue
                k = key_of(m.name)
                if m.isfile() and k in wanted:
                    dst = out / "images" / f"{wanted[k]}.jpg"
                    if not dst.exists():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        dst.write_bytes(tf.extractfile(m).read())
                    got.add(k)
                if i % 20000 == 0:
                    print(f"\r  quét tar: {i} mục, đã lấy {len(got)}/{len(wanted)} ảnh", end="", flush=True)
            print()
    elif img.suffix == ".zip":
        with zipfile.ZipFile(img) as zf:
            for n in zf.namelist():
                k = key_of(n)
                if k in wanted:
                    dst = out / "images" / f"{wanted[k]}.jpg"
                    if not dst.exists():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        dst.write_bytes(zf.read(n))
                    got.add(k)
    else:
        for k, stem in wanted.items():
            src = img / k
            if src.exists():
                link_or_copy(src, out / "images" / f"{stem}.jpg")
                got.add(k)

    # Bỏ nhãn của ảnh không tìm thấy, để YOLO không gặp nhãn mồ côi
    for k, stem in wanted.items():
        if k not in got:
            (out / "labels" / f"{stem}.txt").unlink(missing_ok=True)
    meta = [r for r, k in zip(meta, wanted) if k in got]
    write_meta(out / "meta.csv", meta)
    print(conv.report())
    if frame_mismatch:
        print(f"CẢNH BÁO: {len(frame_mismatch)} video ít khung hơn nhãn, vd (chuỗi, số khung video, số khung nhãn):",
              frame_mismatch[:5])
    print(f"Số ảnh: {len(meta)}  | số chuỗi: {len({r['group'] for r in meta})}  "
          f"| thiếu ảnh: {len(wanted) - len(got)}  | ra: {out}")


if __name__ == "__main__":
    from common import start_log

    start_log(__file__)
    main()
