"""Chuẩn bị dữ liệu cho CUT (đổi kiểu ảnh sim đêm -> giống ảnh BDD đêm thật).

trainA = 2.000 ảnh SHIFT ban đêm (đúng danh sách shift_train_night_2k, có nhãn).
trainB = 2.000 ảnh BDD train ban đêm lấy từ bdd_pseudo_pool (KHÔNG dùng nhãn).
Ảnh được tạo bằng hard link (không tốn thêm ổ đĩa).

    python scripts/cut_prepare.py --out D:/data/cut/sim2bdd_night
"""
import argparse
import csv
import os
from pathlib import Path

YOLO_ROOT = Path("D:/data/yolo")


def read_list(name):
    return [l.strip() for l in (YOLO_ROOT / f"{name}.txt").read_text(encoding="utf-8").splitlines() if l.strip()]


def link(src, dst):
    if not dst.exists():
        try:
            os.link(src, dst)
        except OSError:
            dst.write_bytes(src.read_bytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="D:/data/cut/sim2bdd_night")
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args()
    out = Path(a.out)
    for d in ("trainA", "trainB"):
        (out / d).mkdir(parents=True, exist_ok=True)

    sim = read_list("shift_train_night_2k")
    for p in sim:
        src = YOLO_ROOT / p
        link(src, out / "trainA" / src.name)

    night = {r["stem"] for r in csv.DictReader(open(YOLO_ROOT / "bdd100k_train/meta.csv", encoding="utf-8"))
             if r["timeofday"] == "night"}
    pool = [p for p in read_list("bdd_pseudo_pool") if Path(p).stem in night]
    pool.sort()
    pick = [pool[i * len(pool) // a.n] for i in range(a.n)]
    for p in pick:
        src = YOLO_ROOT / p
        link(src, out / "trainB" / src.name)
    (out / "trainB_list.txt").write_text("\n".join(pick) + "\n", encoding="utf-8")
    print(f"trainA {len(sim)} ảnh SHIFT đêm, trainB {len(pick)} ảnh BDD đêm (từ {len(pool)} ảnh đêm trong pool) -> {out}")


if __name__ == "__main__":
    main()
