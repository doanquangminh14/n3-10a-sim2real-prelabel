"""Đánh giá MỘT model trên 2 miền (sim-val và real-val), tính chênh mAP, tách theo điều kiện,
và ghi một dòng vào experiments/results.csv.

Tự dự đoán rồi tự so khớp (cùng cách tính của Ultralytics: mAP@0.5 và mAP@0.5:0.95,
conf=0.001), vì cần:
  - E0 dùng model COCO 80 lớp -> phải ánh xạ lớp COCO sang 6 lớp chung;
  - tách real-val theo timeofday / weather mà không phải dự đoán lại;
  - đo recall/precision tại đúng ngưỡng conf dùng khi pre-label.

Ví dụ:
    python scripts/evaluate.py --exp E0 --model yolo26s.pt --sim shift_val vkitti2_val
    python scripts/evaluate.py --exp E1 --model runs/E1_shift/weights/best.pt --sim shift_val
    python scripts/evaluate.py --exp E1 --model ... --max-images 200      # chạy thử nhanh
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
from pathlib import Path

import numpy as np

from common import REPO_ROOT, YOLO_ROOT, load_class_map

IOUV = np.linspace(0.5, 0.95, 10)
COCO_TO_COMMON = {"car": "car", "truck": "truck", "bus": "bus", "person": "pedestrian",
                  "motorcycle": "motorcycle", "bicycle": "bicycle"}
RESULTS_CSV = REPO_ROOT / "experiments" / "results.csv"


# ---------------------------------------------------------------- dữ liệu
def read_list(name: str) -> list[Path]:
    f = YOLO_ROOT / f"{name}.txt"
    return [YOLO_ROOT / line.strip()[2:] if line.startswith("./") else Path(line.strip())
            for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_gt(img: Path, w: int, h: int) -> tuple[np.ndarray, np.ndarray]:
    lab = img.parent.parent / "labels" / f"{img.stem}.txt"
    rows = [list(map(float, line.split()[:5])) for line in lab.read_text().splitlines() if line.strip()] \
        if lab.exists() else []
    if not rows:
        return np.zeros((0, 4)), np.zeros(0, dtype=int)
    a = np.array(rows)
    cx, cy, bw, bh = a[:, 1] * w, a[:, 2] * h, a[:, 3] * w, a[:, 4] * h
    return np.stack([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], 1), a[:, 0].astype(int)


# ---------------------------------------------------------------- so khớp
def box_iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    lt = np.maximum(a[:, None, :2], b[None, :, :2])
    rb = np.minimum(a[:, None, 2:], b[None, :, 2:])
    inter = np.clip(rb - lt, 0, None).prod(2)
    area_a = (a[:, 2:] - a[:, :2]).prod(1)
    area_b = (b[:, 2:] - b[:, :2]).prod(1)
    return inter / (area_a[:, None] + area_b[None] - inter + 1e-9)


def match(gt_box, gt_cls, pr_box, pr_cls, thresholds=IOUV) -> np.ndarray:
    """Ma trận đúng/sai (số dự đoán x số ngưỡng IoU), so khớp tham lam theo IoU như Ultralytics."""
    correct = np.zeros((len(pr_box), len(thresholds)), dtype=bool)
    if len(gt_box) == 0 or len(pr_box) == 0:
        return correct
    iou = box_iou(gt_box, pr_box) * (gt_cls[:, None] == pr_cls[None])
    for i, t in enumerate(thresholds):
        g, p = np.nonzero(iou >= t)
        if len(g):
            m = np.stack([g, p, iou[g, p]], 1)
            m = m[m[:, 2].argsort()[::-1]]
            m = m[np.unique(m[:, 1], return_index=True)[1]]
            m = m[np.unique(m[:, 0], return_index=True)[1]]
            correct[m[:, 1].astype(int), i] = True
    return correct


# ---------------------------------------------------------------- dự đoán
def predict_all(model, imgs: list[Path], imgsz: int, batch: int, device, remap: dict[int, int] | None) -> dict:
    out = {}
    for s in range(0, len(imgs), batch):
        chunk = [str(p) for p in imgs[s: s + batch]]
        for p, r in zip(imgs[s: s + batch],
                        model.predict(chunk, imgsz=imgsz, conf=0.001, iou=0.7, max_det=300,
                                      device=device, verbose=False, stream=True)):
            b = r.boxes
            box, cls, conf = b.xyxy.cpu().numpy(), b.cls.cpu().numpy().astype(int), b.conf.cpu().numpy()
            if remap is not None:
                keep = np.array([c in remap for c in cls], dtype=bool)
                box, conf = box[keep], conf[keep]
                cls = np.array([remap[c] for c in cls[keep]], dtype=int)
            h, w = r.orig_shape
            gb, gc = read_gt(p, w, h)
            out[p.stem] = {"pb": box, "pc": cls, "conf": conf, "gb": gb, "gc": gc,
                           "tp": match(gb, gc, box, cls)}
        print(f"\r  dự đoán {min(s + batch, len(imgs))}/{len(imgs)}", end="", flush=True)
    print()
    return out


def metrics(stats: dict, stems=None, nc: int = 6) -> dict:
    from ultralytics.utils.metrics import ap_per_class

    items = [stats[k] for k in (stems if stems is not None else stats) if k in stats]
    if not items:
        return {}
    tp = np.concatenate([x["tp"] for x in items])
    conf = np.concatenate([x["conf"] for x in items])
    pc = np.concatenate([x["pc"] for x in items])
    gc = np.concatenate([x["gc"] for x in items])
    res = {"n_images": len(items), "n_boxes": int(len(gc))}
    if len(gc) == 0:
        return res
    if len(tp) == 0:
        res.update({"map50": 0.0, "map": 0.0})
        return res
    _, _, p, r, _, ap, ucls, *_ = ap_per_class(tp, conf, pc, gc)
    res.update({"map50": float(ap[:, 0].mean()), "map": float(ap.mean()),
                "precision": float(p.mean()), "recall": float(r.mean()),
                "ap50_per_class": {int(c): float(ap[i, 0]) for i, c in enumerate(ucls)},
                "ap_per_class": {int(c): float(ap[i].mean()) for i, c in enumerate(ucls)},
                "n_per_class": {int(c): int((gc == c).sum()) for c in range(nc)}})
    return res


def at_threshold(stats: dict, thr: float) -> dict:
    """Recall/precision tại ngưỡng conf dùng khi pre-label, IoU 0.5 (so khớp lại sau khi lọc)."""
    tp_n = n_pred = n_gt = 0
    for x in stats.values():
        keep = x["conf"] >= thr
        c = match(x["gb"], x["gc"], x["pb"][keep], x["pc"][keep], thresholds=[0.5])
        tp_n += int(c.sum())
        n_pred += int(keep.sum())
        n_gt += len(x["gc"])
    return {"recall": tp_n / max(n_gt, 1), "precision": tp_n / max(n_pred, 1)}


# ---------------------------------------------------------------- chính
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exp", required=True, help="mã thí nghiệm, vd E1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--sim", nargs="*", default=["shift_val"], help="danh sách sim-val (tên file trong YOLO_ROOT)")
    ap.add_argument("--real", default="bdd_val")
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default=None)
    ap.add_argument("--prelabel-conf", type=float, default=0.25)
    ap.add_argument("--max-images", type=int, default=0, help="chỉ để chạy thử; 0 = hết")
    ap.add_argument("--note", default="")
    ap.add_argument("--no-csv", action="store_true")
    args = ap.parse_args()

    from ultralytics import YOLO

    classes = load_class_map()["classes"]
    model = YOLO(args.model)
    names = model.names
    remap = None
    if len(names) == 80 and names.get(2) == "car":  # model COCO gốc (E0)
        remap = {i: classes.index(COCO_TO_COMMON[n]) for i, n in names.items() if n in COCO_TO_COMMON}
        print("Model COCO: ánh xạ", {names[k]: classes[v] for k, v in remap.items()})
    elif [names[i] for i in sorted(names)] != classes:
        raise SystemExit(f"Lớp của model {list(names.values())} khác class_map {classes}")

    def run(list_names: list[str]) -> dict:
        missing = [n for n in list_names if not (YOLO_ROOT / f"{n}.txt").exists()]
        if missing:
            print(f"CẢNH BÁO: chưa có danh sách {missing} (chưa tải/chuyển dữ liệu?), bỏ qua.")
            list_names[:] = [n for n in list_names if n not in missing]
        if not list_names:
            return {}
        imgs = [p for n in list_names for p in read_list(n)]
        if args.max_images and len(imgs) > args.max_images:
            imgs = imgs[:: max(1, len(imgs) // args.max_images)][: args.max_images]
        print(f"[{'+'.join(list_names)}] {len(imgs)} ảnh")
        return predict_all(model, imgs, args.imgsz, args.batch, args.device, remap)

    # chạy thử trên một phần ảnh -> thư mục riêng, không lẫn với kết quả thật
    out_dir = REPO_ROOT / "runs" / "eval" / (args.exp + ("_quick" if args.max_images else ""))
    out_dir.mkdir(parents=True, exist_ok=True)
    report: dict = {"exp": args.exp, "model": args.model, "imgsz": args.imgsz}

    sim_stats = run(args.sim) if args.sim else {}
    report["sim"] = metrics(sim_stats) if sim_stats else {}
    real_stats = run([args.real])
    if not real_stats:
        raise SystemExit(f"Không có real-val ({args.real}). Chuyển BDD100K và chạy make_splits.py trước.")
    report["real"] = metrics(real_stats)
    report["real_at_prelabel_conf"] = {"conf": args.prelabel_conf, **at_threshold(real_stats, args.prelabel_conf)}

    # mAP theo điều kiện (các danh sách bdd_val_<thuộc tính>_<giá trị> do make_splits sinh)
    report["real_by_condition"] = {}
    if args.real == "bdd_val":
        for f in sorted(YOLO_ROOT.glob("bdd_val_*_*.txt")):
            stems = {p.stem for p in read_list(f.stem)}
            m = metrics(real_stats, stems)
            if m.get("n_boxes"):
                report["real_by_condition"][f.stem.removeprefix("bdd_val_")] = {
                    k: m.get(k) for k in ("n_images", "n_boxes", "map50", "map")}

    s, r = report["sim"], report["real"]
    if s.get("map50") is not None and r.get("map50") is not None:
        report["gap"] = {"map50": s["map50"] - r["map50"], "map": s["map"] - r["map"],
                         "map50_pct_lost": 100 * (s["map50"] - r["map50"]) / max(s["map50"], 1e-9),
                         "map_pct_lost": 100 * (s["map"] - r["map"]) / max(s["map"], 1e-9)}

    (out_dir / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print_report(report, classes)
    if not args.no_csv:
        append_csv(report, classes, args)
    print(f"Chi tiết: {out_dir / 'report.json'}")


def print_report(rep: dict, classes: list[str]) -> None:
    def f(x):
        return "  -  " if x is None else f"{100 * x:5.1f}"
    s, r = rep["sim"], rep["real"]
    print(f"\n{'':<12}{'mAP50':>7}{'mAP50-95':>10}")
    print(f"{'sim-val':<12}{f(s.get('map50')):>7}{f(s.get('map')):>10}")
    print(f"{'real-val':<12}{f(r.get('map50')):>7}{f(r.get('map')):>10}")
    if "gap" in rep:
        g = rep["gap"]
        print(f"{'chênh':<12}{f(g['map50']):>7}{f(g['map']):>10}   (mất {g['map50_pct_lost']:.0f}% mAP50)")
    print("\nAP50 từng lớp (sim / real, số box real):")
    for i, c in enumerate(classes):
        print(f"  {c:<11} {f(s.get('ap50_per_class', {}).get(i))} / {f(r.get('ap50_per_class', {}).get(i))}"
              f"   n={r.get('n_per_class', {}).get(i, 0)}")
    t = rep["real_at_prelabel_conf"]
    print(f"\nTại conf={t['conf']}: recall {100 * t['recall']:.1f}%, precision {100 * t['precision']:.1f}% (IoU 0.5)")
    for k, v in rep["real_by_condition"].items():
        print(f"  {k:<28} mAP50 {f(v['map50'])}  ({v['n_images']} ảnh)")


def append_csv(rep: dict, classes: list[str], args) -> None:
    s, r, g = rep["sim"], rep["real"], rep.get("gap", {})
    row = {"date": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "exp": args.exp, "model": args.model,
           "imgsz": args.imgsz, "sim_val": "+".join(args.sim), "real_val": args.real,
           "sim_map50": s.get("map50"), "sim_map": s.get("map"),
           "real_map50": r.get("map50"), "real_map": r.get("map"),
           "gap_map50": g.get("map50"), "gap_map": g.get("map"), "gap_map50_pct": g.get("map50_pct_lost"),
           "recall_at_conf": rep["real_at_prelabel_conf"]["recall"],
           "precision_at_conf": rep["real_at_prelabel_conf"]["precision"],
           "prelabel_conf": args.prelabel_conf}
    for i, c in enumerate(classes):
        row[f"sim_ap50_{c}"] = s.get("ap50_per_class", {}).get(i)
        row[f"real_ap50_{c}"] = r.get("ap50_per_class", {}).get(i)
    for k in ("timeofday_daytime", "timeofday_night", "timeofday_dawn_dusk"):
        row[f"real_map50_{k.split('_', 1)[1]}"] = rep["real_by_condition"].get(k, {}).get("map50")
    row["n_sim_images"], row["n_real_images"] = s.get("n_images"), r.get("n_images")
    row["max_images"] = args.max_images or ""
    row["note"] = args.note
    row = {k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in row.items()}

    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    new = not RESULTS_CSV.exists() or RESULTS_CSV.stat().st_size == 0
    if not new:
        with open(RESULTS_CSV, encoding="utf-8") as f:
            header = next(csv.reader(f))
        if header != list(row):
            raise SystemExit(f"Cột của {RESULTS_CSV} khác định dạng hiện tại; đổi tên file cũ rồi chạy lại.")
    with open(RESULTS_CSV, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    print(f"Đã ghi 1 dòng vào {RESULTS_CSV}")


if __name__ == "__main__":
    from common import start_log

    start_log(__file__)
    main()
