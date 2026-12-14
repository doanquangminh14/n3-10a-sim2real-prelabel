"""Thí nghiệm: ảnh mô phỏng có nhiều xe tải có vá được điểm yếu xe tải của dữ liệu thật không?

Hai model giống hệt nhau (YOLO11m COCO, 10 vòng, cùng số ảnh mỗi vòng), chỉ khác phần thêm vào:
  that     1.878 ảnh BDD train ban ngày, lặp 2 lần   (đối chứng)
  that_sim 1.878 ảnh đó + 1.878 ảnh SHIFT ban ngày có xe tải
Lặp 2 lần để số bước học bằng nhau, nếu không bên có sim được học lâu gấp đôi.

TIÊU CHÍ ĐẶT TRƯỚC KHI CHẠY (không đổi sau khi xem số):
  Chính: AP@0.5 xe tải trên 10.000 ảnh BDD val, chênh that_sim - that, khoảng 95% nằm hẳn trên 0.
  Phụ: mức tăng xe tải lớn hơn mức tăng ô tô.

    python chay.py data | train that | train that_sim | diem      (train thêm --resume để chạy tiếp)
"""
import csv
import json
import os
import pickle
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC, OUT = Path("D:/data/yolo"), Path("D:/data/yolo2lop")
sys.path.insert(0, str(ROOT / "scripts"))


def read(name):
    return [l.strip()[2:] for l in (SRC / f"{name}.txt").read_text(encoding="utf-8").splitlines() if l.strip()]


def rows2(p):
    lab = SRC / p.replace("/images/", "/labels/").rsplit(".", 1)[0]
    lab = Path(str(lab) + ".txt")
    return [l for l in lab.read_text().splitlines() if l.split()[:1] and l.split()[0] in "01"]


def build(name, paths):
    n, out = Counter(), []
    for d in ("images", "labels"):
        (OUT / name / d).mkdir(parents=True, exist_ok=True)
    for p in paths:
        dst = OUT / name / "images" / Path(p).name
        if not dst.exists():
            os.link(SRC / p, dst)
        r = rows2(p)
        n.update(x.split()[0] for x in r)
        (OUT / name / "labels" / f"{dst.stem}.txt").write_text("\n".join(r))
        out.append(dst.as_posix())
    print(f"{name}: {len(paths)} ảnh, {n['0']} car, {n['1']} truck", flush=True)
    return out


def data():
    real = read("bdd_fewshot_5pct_day")
    meta = {r["stem"]: r for r in csv.DictReader(open(SRC / "shift_val/meta.csv", encoding="utf-8"))}
    cand = []
    for p in read("shift_train"):
        m = meta[Path(p).stem]
        if m["timeofday"] == "daytime" and m["weather"] != "foggy":
            t = sum(x.split()[0] == "1" for x in rows2(p))
            if t:
                cand.append((t, m["group"], p))
    random.Random(0).shuffle(cand)
    cand.sort(key=lambda c: -c[0])  # nhiều xe tải trước
    for cap in range(10, 1000, 5):  # chia đều giữa các đoạn phim
        k, sim = defaultdict(int), []
        for t, g, p in cand:
            if k[g] < cap and len(sim) < len(real):
                k[g] += 1
                sim.append(p)
        if len(sim) == len(real):
            break
    print(f"SHIFT: {len(cand)} ảnh đủ điều kiện, lấy {len(sim)} ảnh từ {len(k)} đoạn phim, tối đa {cap} ảnh/đoạn")
    assert len(sim) == len(real) and not {Path(p).stem for p in real} & {Path(p).stem for p in read("bdd_val")}
    R, S = build("xt_that", real), build("xt_sim", sim)
    for name, files in (("that", R + R), ("that_sim", R + S)):
        (OUT / f"xt_{name}.txt").write_text("\n".join(files) + "\n")
        (OUT / f"xt_{name}.yaml").write_text(f"path: {OUT.as_posix()}\ntrain: xt_{name}.txt\nval: theo_doi/images\nnames:\n  0: car\n  1: truck\n")


def train(name, resume):
    from ultralytics import YOLO

    run = ROOT / "runs" / f"xt_{name}"
    if resume:
        return YOLO(run / "weights" / "last.pt").train(resume=True, workers=1)
    if run.exists():
        raise SystemExit(f"{run} đã có, dùng --resume")
    YOLO(str(ROOT / "yolo11m.pt")).train(
        data=str(OUT / f"xt_{name}.yaml"), imgsz=960, batch=4, epochs=10, project=str(run.parent), name=run.name,
        optimizer="AdamW", lr0=0.0005, lrf=0.05, cos_lr=True, warmup_epochs=1, warmup_bias_lr=0.0, close_mosaic=3,
        patience=0, seed=0, deterministic=True, workers=1)


def diem():
    import numpy as np
    from eval_2lop import ap50

    meta = {r["stem"]: r for r in csv.DictReader(open(SRC / "bdd100k_val/meta.csv", encoding="utf-8"))}
    R = {n: pickle.load(open(ROOT / f"runs/eval_2lop/xt_{n}.pkl", "rb"))["stats"] for n in ("that", "that_sim")}
    G = {"Toàn bộ": lambda m: True, "Ban ngày": lambda m: m["timeofday"] == "daytime",
         "Ban đêm": lambda m: m["timeofday"] == "night", "Trời mưa": lambda m: m["weather"] == "rainy"}
    rng, kq = np.random.default_rng(0), {}

    def f(n, ks):
        a, c = ap50(R[n], ks)
        return np.array([a, c.get(0, 0), c.get(1, 0), c.get(1, 0) - c.get(0, 0)]) * 100

    for g, ok in G.items():
        ks = [k for k in meta if k in R["that"] and ok(meta[k])]
        a, b = f("that", ks), f("that_sim", ks)
        d = []
        for _ in range(200):
            q = [ks[i] for i in rng.integers(0, len(ks), len(ks))]
            d.append(f("that_sim", q) - f("that", q))
        lo, hi = np.percentile(d, [2.5, 97.5], axis=0)
        kq[g] = {"n": len(ks), **{t: {"that": a[i], "that_sim": b[i], "chenh": b[i] - a[i], "ci": [lo[i], hi[i]]}
                                  for i, t in enumerate(("mAP", "car", "truck", "truck_tru_car"))}}
        print(f"\n{g} ({len(ks)} ảnh)")
        for t, v in kq[g].items():
            if t != "n":
                print(f"  {t:14s} {v['that']:6.1f} -> {v['that_sim']:6.1f}  {v['chenh']:+.1f} [{v['ci'][0]:+.1f}; {v['ci'][1]:+.1f}]")
    json.dump(kq, open(ROOT / "runs/eval_2lop/xe_tai.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    if sys.argv[1] == "data":
        data()
    elif sys.argv[1] == "train":
        train(sys.argv[2], "--resume" in sys.argv)
    else:
        diem()
