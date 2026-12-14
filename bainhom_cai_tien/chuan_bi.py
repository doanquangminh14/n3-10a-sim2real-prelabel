"""Tạo dữ liệu 2 lớp (car, truck) ở D:/data/yolo2lop từ các danh sách ảnh đã có.

- train: 3.493 ảnh thật BDD100K TRAIN có nhãn (bdd_fewshot_5pct: có ngày, đêm, mưa).
- theo_doi: 200 ảnh BDD TRAIN khác, chỉ để xem đường cong khi train.
Không dùng ảnh nào của BDD val, vì BDD val là ảnh chấm điểm.
"""
import os
import random
from collections import Counter
from pathlib import Path

SRC, OUT = Path("D:/data/yolo"), Path("D:/data/yolo2lop")


def read(name):
    return [l.strip()[2:] for l in (SRC / f"{name}.txt").read_text(encoding="utf-8").splitlines() if l.strip()]


def build(name, paths):
    for d in ("images", "labels"):
        (OUT / name / d).mkdir(parents=True, exist_ok=True)
    n = Counter()
    for p in paths:
        src = SRC / p
        assert "bdd100k_train/" in p, p
        dst = OUT / name / "images" / src.name
        if not dst.exists():
            os.link(src, dst)
        lab = src.parent.parent / "labels" / f"{src.stem}.txt"
        rows = [l for l in lab.read_text().splitlines() if l.split()[:1] and l.split()[0] in "01"] if lab.exists() else []
        n.update(r.split()[0] for r in rows)
        (OUT / name / "labels" / f"{src.stem}.txt").write_text("\n".join(rows))
    print(f"{name}: {len(paths)} ảnh, {n['0']} car, {n['1']} truck")


train = read("bdd_fewshot_5pct")
pool = sorted(set(read("bdd_pseudo_pool")) - set(train) - set(read("bdd_timing")))
val = random.Random(0).sample(pool, 200)
assert not {Path(p).stem for p in train + val} & {Path(p).stem for p in read("bdd_val")}, "trùng ảnh chấm"
build("train", train)
build("theo_doi", val)
(OUT / "data.yaml").write_text(f"path: {OUT.as_posix()}\ntrain: train/images\nval: theo_doi/images\nnames:\n  0: car\n  1: truck\n")
