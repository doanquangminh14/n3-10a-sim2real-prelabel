"""Làm ảnh mô phỏng trông giống ảnh camera hành trình thật hơn (nhãn giữ nguyên).

Ảnh SHIFT (CARLA) quá sạch: nét căng, không nhiễu, màu rực, đèn không lóa. Ảnh BDD100K thì
mờ, nhiễu (nhất là ban đêm), nén JPEG mạnh, màu nhạt và đèn bị lóa. Script này áp lên mỗi ảnh
sim một chuỗi biến đổi ngẫu nhiên (cố định theo seed) để thu hẹp khác biệt đó:

    lóa đèn -> màu/độ sáng -> giảm độ phân giải -> mờ -> nhiễu cảm biến -> tối góc -> nén JPEG

Vị trí vật không đổi nên dùng lại nguyên file nhãn.

Ví dụ:
    python scripts/make_sim_realistic.py --list shift_train_night_2k --out shift_night_real
    python scripts/make_sim_realistic.py --list shift_train_night_2k --preview 4   # chỉ xem thử, không ghi dữ liệu

Ra: <YOLO_ROOT>/<out>/{images,labels,meta.csv}; chạy lại make_splits.py để có danh sách <out>.
"""
from __future__ import annotations

import argparse
import csv
import shutil
from pathlib import Path

import cv2
import numpy as np

from common import REPO_ROOT, YOLO_ROOT


def bloom(img: np.ndarray, rng) -> np.ndarray:
    """Quầng sáng quanh đèn: lấy phần rất sáng, làm nhòe ở hai cỡ (lõi + quầng rộng) rồi cộng lại."""
    f = img.astype(np.float32)
    lum = f.max(axis=2, keepdims=True)
    bright = f * np.clip((lum - rng.uniform(150, 200)) / 55, 0, 1)
    glow = cv2.GaussianBlur(bright, (0, 0), rng.uniform(3, 6)) + 0.8 * cv2.GaussianBlur(bright, (0, 0), rng.uniform(15, 35))
    return np.clip(f + rng.uniform(1.0, 2.5) * glow, 0, 255)

def color(f: np.ndarray, rng) -> np.ndarray:
    f = f * rng.uniform(0.9, 1.1, size=3)                       # lệch cân bằng trắng
    if rng.random() < 0.5:                                      # ánh đèn đường vàng cam (BGR)
        f = f * np.array([0.85, 0.97, 1.12])
    hsv = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] *= rng.uniform(0.6, 0.95)                       # màu nhạt hơn
    f = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    g = rng.uniform(0.95, 1.4)                                  # gamma > 1: vùng tối tối hơn
    f = 255 * (f / 255) ** g
    c = rng.uniform(0.8, 1.0)                                   # tương phản thấp hơn
    return (f - 128) * c + 128 + rng.uniform(-8, 8)


def low_res(f: np.ndarray, rng) -> np.ndarray:
    h, w = f.shape[:2]
    s = rng.uniform(0.5, 0.8)
    small = cv2.resize(f, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)


def blur(f: np.ndarray, rng) -> np.ndarray:
    if rng.random() < 0.35:                                     # nhòe do xe chạy
        k = int(rng.integers(3, 10))
        ker = np.zeros((k, k), np.float32)
        ker[k // 2, :] = 1
        M = cv2.getRotationMatrix2D((k / 2 - 0.5, k / 2 - 0.5), rng.uniform(-20, 20), 1)
        ker = cv2.warpAffine(ker, M, (k, k))
        return cv2.filter2D(f, -1, ker / max(ker.sum(), 1e-6))
    return cv2.GaussianBlur(f, (0, 0), rng.uniform(0.5, 1.4))


def noise(f: np.ndarray, rng) -> np.ndarray:
    """Nhiễu cảm biến: nhiễu nền + nhiễu tỉ lệ căn bậc hai độ sáng; vùng tối nhiễu rõ hơn sau gamma."""
    base = rng.uniform(2, 7)
    shot = rng.uniform(0.3, 0.9)
    sd = np.sqrt(base ** 2 + shot ** 2 * np.clip(f, 0, 255))
    lum_noise = rng.standard_normal(f.shape[:2] + (1,)).astype(np.float32)
    chroma = rng.standard_normal(f.shape).astype(np.float32) * 0.5
    return f + sd * (lum_noise + chroma)


def vignette(f: np.ndarray, rng) -> np.ndarray:
    h, w = f.shape[:2]
    y, x = np.ogrid[:h, :w]
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    return f * (1 - rng.uniform(0.1, 0.35) * np.clip(r / 1.4, 0, 1) ** 2)[..., None]


def jpeg(f: np.ndarray, rng) -> np.ndarray:
    q = int(rng.integers(35, 76))
    ok, buf = cv2.imencode(".jpg", np.clip(f, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def realistic(img: np.ndarray, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    f = bloom(img, rng)
    f = color(f, rng)
    f = low_res(f, rng)
    f = blur(f, rng)
    f = noise(f, rng)
    if rng.random() < 0.6:
        f = vignette(f, rng)
    return jpeg(f, rng)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", default="shift_train_night_2k", help="danh sách ảnh sim trong YOLO_ROOT (không có .txt)")
    ap.add_argument("--out", default="shift_night_real", help="tên bộ dữ liệu ra trong YOLO_ROOT")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--preview", type=int, default=0, help="chỉ lưu N ảnh trước/sau vào runs/debug_realistic để xem")
    args = ap.parse_args()

    items = [l.strip() for l in (YOLO_ROOT / f"{args.list}.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.preview:
        out = REPO_ROOT / "runs" / "debug_realistic"
        out.mkdir(parents=True, exist_ok=True)
        for k in np.linspace(0, len(items) - 1, args.preview).astype(int):
            img = cv2.imread(str(YOLO_ROOT / items[k]))
            cv2.imwrite(str(out / f"{k:04d}_a_goc.jpg"), img)
            cv2.imwrite(str(out / f"{k:04d}_b_giong_that.jpg"), realistic(img, args.seed * 100003 + k))
        print(f"-> {out}")
        return

    dst = YOLO_ROOT / args.out
    (dst / "images").mkdir(parents=True, exist_ok=True)
    (dst / "labels").mkdir(parents=True, exist_ok=True)
    stems = set()
    srcs = set()
    for k, p in enumerate(items):
        src = YOLO_ROOT / p
        stem = src.stem
        img = cv2.imread(str(src))
        cv2.imwrite(str(dst / "images" / f"{stem}.jpg"), realistic(img, args.seed * 100003 + k), [cv2.IMWRITE_JPEG_QUALITY, 95])
        shutil.copyfile(src.parent.parent / "labels" / f"{stem}.txt", dst / "labels" / f"{stem}.txt")
        stems.add(stem)
        srcs.add(src.parent.parent.name)
        if (k + 1) % 500 == 0:
            print(f"  {k + 1}/{len(items)}")
    # meta.csv: chép các dòng tương ứng từ bộ gốc (thời điểm, thời tiết, nhóm chuỗi)
    rows, fields = [], None
    for ds in sorted(srcs):
        with open(YOLO_ROOT / ds / "meta.csv", encoding="utf-8", newline="") as fh:
            rd = csv.DictReader(fh)
            fields = fields or rd.fieldnames
            rows += [r for r in rd if r["stem"] in stems]
    with open(dst / "meta.csv", "w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        wr.writeheader()
        wr.writerows(sorted(rows, key=lambda r: r["stem"]))
    print(f"-> {dst}: {len(stems)} ảnh, nguồn {sorted(srcs)}")


if __name__ == "__main__":
    main()
