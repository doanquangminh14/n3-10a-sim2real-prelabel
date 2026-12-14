"""Tạo notebook báo cáo cho MỘT lần train, output nhúng sẵn để xem lại hoặc gửi cho người khác.

    python scripts/train_notebook.py E1
    python scripts/train_notebook.py E1_fs5

Ra notebooks/train_<exp>.ipynb. Notebook chỉ đọc kết quả đã có (log, results.csv, pre-label), không train lại.
Phần so sánh trên cùng 100 ảnh cần chạy trước cho từng model:
    python scripts/prelabel.py --model <best.pt> --source bdd_val --n 100 --out runs/prelabel/thu_<exp>
"""
from __future__ import annotations

import argparse

import nbformat as nf
from nbclient import NotebookClient

from common import REPO_ROOT

SETUP = '''import sys, re, json
from pathlib import Path
REPO = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(REPO / "scripts"))
import numpy as np, pandas as pd, yaml
import matplotlib.pyplot as plt
import nb_utils as U
from common import CONFIG_DIR
from evaluate import match, box_iou
from train import load_exp
U.setup_style()
EXP = "@EXP@"
MODELS = @MODELS@   # các model đặt cạnh nhau để so
cfg = load_exp(EXP); RUN = REPO / "runs" / cfg["name"]
print(EXP, "·", cfg["desc"])'''

CONFIG = '''used = yaml.safe_load((RUN / "args.yaml").read_text(encoding="utf-8"))   # tham số THẬT của lần train
data = yaml.safe_load((REPO / cfg["data"]).read_text(encoding="utf-8"))
tr = data["train"] if isinstance(data["train"], list) else [data["train"]]
n = {t: len((CONFIG_DIR / "splits" / t).read_text().split()) for t in tr}
rows = {"model khởi tạo": cfg["model"], **{f"ảnh train · {k}": f"{v:,}".replace(",", ".") for k, v in n.items()},
        **{k: used[k] for k in ("epochs", "imgsz", "batch", "seed")}}
display(pd.DataFrame({"giá trị": rows}))'''

LOGS = '''logs = [p for p in sorted((REPO / "experiments/logs").glob("*_train.log"))
        if re.search(rf"train\\.py {EXP}(\\s|$)", p.read_text(encoding="utf-8", errors="replace")[:600])]
for p in logs:
    print(p.name); print("".join(p.read_text(encoding="utf-8", errors="replace").splitlines(True)[:3]))'''

CURVE = '''h = pd.read_csv(RUN / "results.csv"); h.columns = h.columns.str.strip()
fig, ax = plt.subplots(1, 2, figsize=(14, 4))
for c, lab in (("train/box_loss", "box"), ("train/cls_loss", "phân lớp")):
    if c in h: ax[0].plot(h["epoch"], h[c], marker="o", markersize=3, label=lab)
ax[0].set_title("Sai số trên ảnh train (càng thấp càng tốt)"); ax[0].set_xlabel("epoch"); ax[0].legend()
ax[1].plot(h["epoch"], 100 * h["metrics/mAP50(B)"], marker="o", markersize=3, label="mAP@0.5")
ax[1].plot(h["epoch"], 100 * h["metrics/mAP50-95(B)"], marker="o", markersize=3, label="mAP@0.5:0.95")
ax[1].set_title(f"Điểm trên ảnh mô phỏng theo dõi khi train ({data['val']})"); ax[1].set_xlabel("epoch"); ax[1].legend()
plt.show()
t = h["time"].to_numpy(); t = t + np.concatenate([[0], np.cumsum(np.where(np.diff(t) < 0, t[:-1], 0))])  # cộng dồn khi train tiếp
print(f"Đã train {len(h)}/{used['epochs']} epoch, tổng {t[-1] / 3600:.1f} giờ")'''

SCORE = '''R = {e: json.loads(f.read_text(encoding="utf-8")) for e in dict.fromkeys(MODELS + [EXP])
     if (f := REPO / "runs/eval" / e / "report.json").exists()}
if EXP not in R: print("CHƯA có điểm của", EXP)
def row(x):
    s, t, k, c = x["sim"], x["real"], x["real_at_prelabel_conf"], x["real_by_condition"]
    return {"mAP@0.5 mô phỏng": s["map50"], "mAP@0.5 ảnh thật": t["map50"], "chênh": s["map50"] - t["map50"],
            "mAP@0.5:0.95 mô phỏng": s["map"], "mAP@0.5:0.95 ảnh thật": t["map"],
            "recall ảnh thật (conf 0,25)": k["recall"], "precision ảnh thật (conf 0,25)": k["precision"],
            "ảnh thật · ban ngày": c["timeofday_daytime"]["map50"], "ảnh thật · rạng sáng/chạng vạng": c["timeofday_dawn_dusk"]["map50"],
            "ảnh thật · ban đêm": c["timeofday_night"]["map50"],
            "ảnh thật · mưa": c["weather_rainy"]["map50"]}
display((100 * pd.DataFrame({e: row(x) for e, x in R.items()})).round(1))
pc = pd.DataFrame({e: [100 * x["real"]["ap50_per_class"].get(str(i), np.nan) for i in range(6)] for e, x in R.items()}, index=U.CLASSES)
ax = pc.plot.bar(figsize=(12, 4), rot=0, width=0.8); ax.set_title("AP@0.5 từng lớp trên ảnh thật (10.000 ảnh BDD val)")
for b in ax.containers: ax.bar_label(b, fmt="%.1f", fontsize=8)
plt.show()'''

SAME = '''def load(f):
    d = json.loads(f.read_text(encoding="utf-8")); name = {i["id"]: i["file_name"] for i in d["images"]}
    r = {k: ([], []) for k in name.values()}
    for a in d["annotations"]:
        x, y, w, h = a["bbox"]; b, c = r[name[a["image_id"]]]; b.append([x, y, x + w, y + h]); c.append(a["category_id"] - 1)
    return {k: (np.array(b, float).reshape(-1, 4), np.array(c, int)) for k, (b, c) in r.items()}

def compare(gb, gc, pb, pc):
    ok = match(gb, gc, pb, pc, thresholds=[0.5])[:, 0]; found = np.zeros(len(gb), bool)
    iou = box_iou(gb, pb) * (gc[:, None] == pc[None])
    for j in np.flatnonzero(ok): found[int(np.where(found, -1, iou[:, j]).argmax())] = True
    return ok, found

P = REPO / "runs/prelabel"
order = [e for e in MODELS if e != EXP] + sorted(p.name[4:] for p in P.glob(f"thu_{EXP}_ep*")) + [EXP]
order = [e for e in dict.fromkeys(order) if (P / f"thu_{e}/prelabels_all.json").exists()]
PRE = {e: load(P / f"thu_{e}/prelabels_all.json") for e in order}; GT = load(P / "thu_E0/gt_bdd100k.json")
assert all(set(PRE[e]) == set(GT) for e in order), "các model phải chạy trên cùng bộ ảnh"
rows = {}
for e in order:
    T = sum(int(compare(*GT[f], *PRE[e][f])[0].sum()) for f in GT); N = sum(len(PRE[e][f][0]) for f in GT); G = sum(len(GT[f][0]) for f in GT)
    rows[e] = {"vẽ sẵn đúng": T, "thừa/sai": N - T, "bị sót": G - T, "recall %": f"{100 * T / G:.1f}", "precision %": f"{100 * T / N:.1f}"}
print(len(GT), "ảnh,", G, "vật thật"); display(pd.DataFrame(rows).T)'''

VIEW = '''def view(e, f):
    gb, gc = GT[f]; pb, pc = PRE[e][f]; ok, found = compare(gb, gc, pb, pc)
    im = U.draw_boxes(P / "thu_E0/images" / f, [(c, *b) for b, c, m in zip(gb, gc, found) if not m], color=U.STATUS["warning"], width=3)
    im = U.draw_boxes(im, [(c, *b) for b, c, m in zip(pb, pc, ok) if m], color=U.STATUS["good"], width=3)
    im = U.draw_boxes(im, [(c, *b) for b, c, m in zip(pb, pc, ok) if not m], color=U.STATUS["critical"], dashed=True, width=3)
    return im, f"{e} · đúng {ok.sum()} · thừa/sai {(~ok).sum()} · sót {(~found).sum()} / {len(gb)}"
real_only = "R_fs5_e40" if EXP == "E1_ft5_e40" else "R_day" if "day" in EXP else "R_fs1" if "fs1" in EXP or "ft1" in EXP else "R_fs5"
ref = real_only if real_only in PRE and EXP not in ("E0", "E1", real_only) else "E1"   # model có sim đặt cạnh model chỉ ảnh thật
show = [e for e in dict.fromkeys(("E0", ref, EXP)) if e in PRE]
pick = np.random.default_rng(0).choice(sorted(f for f, (b, _) in GT.items() if len(b) >= 5), 4, replace=False)
v = [view(e, f) for f in pick for e in show]
U.show_grid([x[0] for x in v], [x[1] for x in v], cols=len(show), width=8 * len(show))'''


FS5 = ["E0", "E1", "R_fs5", "E1_fs5", "E1_fs5_night", "R_fs5_night", "E1_ft5"]
FS1 = ["E0", "E1", "R_fs1", "E1_ft1", "R_fs1_night"]
DAY = ["E0", "E1", "R_fs5", "R_day", "R_day_night", "R_day_night_bal", "R_day_night_real", "R_day_night_cut"]   # kịch bản "chưa có ảnh đêm thật"
E40 = ["E0", "E1", "R_fs5", "E1_ft5", "R_fs5_e40", "E1_ft5_e40"]   # 40 epoch, train trên Kaggle


def models(exp: str) -> list[str]:
    return E40 if "e40" in exp else DAY if "day" in exp else FS1 if "fs1" in exp or "ft1" in exp else FS5


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("exp")
    exp = ap.parse_args().exp
    md, co = nf.v4.new_markdown_cell, nf.v4.new_code_cell
    nb = nf.v4.new_notebook(cells=[
        md(f"# Kết quả train {exp}\n\nNotebook đọc lại kết quả đã lưu của lần train, không train lại. "
           "Mọi bảng và hình đã có sẵn bên dưới, chỉ cần mở ra xem.\n\n"
           "- **E0:** YOLO26s gốc, học sẵn trên COCO, không train thêm.\n- **E1:** E0 train thêm trên 20.000 ảnh mô phỏng SHIFT.\n"
           "- **R_fs5:** E0 train thêm CHỈ trên 3.493 ảnh thật BDD, không có ảnh mô phỏng.\n"
           "- **E1_fs5:** E1 train thêm trên đúng 3.493 ảnh thật đó + 5.000 ảnh SHIFT đủ điều kiện.\n"
           "- **E1_fs5_night:** như E1_fs5 nhưng 5.000 ảnh SHIFT đều là ban đêm.\n"
           "- **R_fs5_night:** cùng ảnh train với E1_fs5_night nhưng bắt đầu từ E0, không qua E1. So với R_fs5 chỉ khác phần ảnh mô phỏng.\n"
           "- **E1_ft5:** E1 fine-tune CHỈ bằng 3.493 ảnh thật (học sim trước, sau đó chỉ học ảnh thật).\n"
           "- **R_fs1 / E1_ft1 / R_fs1_night:** như R_fs5 / E1_ft5 / R_fs5_night nhưng chỉ có 699 ảnh thật (1% BDD train).\n"
           "- **R_day / R_day_night:** kịch bản chưa có ảnh đêm thật: chỉ 1.878 ảnh thật BAN NGÀY (lấy từ 3.493 ảnh của R_fs5); R_day_night thêm 2.000 ảnh SHIFT ban đêm. Chấm chính ở cột ban đêm.\n"
           "- **R_day_night_bal:** như R_day_night nhưng 2.000 ảnh SHIFT đêm được chọn nhiều ô tô, ít người đi bộ/xe máy, cho tỉ lệ loại vật gần BDD hơn.\n"
           "- **R_day_night_real:** như R_day_night (cùng 2.000 ảnh SHIFT đêm) nhưng ảnh sim đã được làm giống ảnh camera thật: lóa đèn, màu nhạt, mờ, nhiễu, nén JPEG (scripts/make_sim_realistic.py).\n"
           "- **R_day_night_cut:** như R_day_night (cùng 2.000 ảnh SHIFT đêm) nhưng ảnh sim đã được đổi sang kiểu ảnh BDD đêm bằng model CUT (học không cần cặp ảnh, scripts/cut_prepare.py).\n"
           "- **R_fs5_e40 / E1_ft5_e40:** như R_fs5 / E1_ft5 nhưng 40 epoch thay vì 15, train trên Kaggle (Tesla T4), tắt dừng sớm.\n"
           "- **mAP:** điểm phát hiện vật thể, thang 0–100, càng cao càng tốt.\n"
           "- **chênh:** điểm ảnh mô phỏng trừ điểm ảnh thật."),
        co(SETUP.replace("@EXP@", exp).replace("@MODELS@", repr(models(exp)))),
        md("## 1. Cấu hình"), co(CONFIG),
        md("## 2. Các lần chạy (lệnh và thời điểm, lấy từ log)"), co(LOGS),
        md("## 3. Quá trình học qua từng epoch"), co(CURVE),
        md("## 4. Điểm trên ảnh mô phỏng (7.700 ảnh) và ảnh thật (10.000 ảnh)"), co(SCORE),
        md("## 5. Các model gán cùng 100 ảnh thật\n\nẢnh lấy ngẫu nhiên từ BDD val (seed 0), conf 0,25. `_epN` là model ở epoch N."), co(SAME),
        md("## 6. Xem tận mắt\n\nXanh = đúng, đỏ nét đứt = thừa hoặc sai, vàng = bị sót. 4 ảnh chọn ngẫu nhiên, không chọn ảnh đẹp."), co(VIEW),
    ])
    NotebookClient(nb, timeout=900, resources={"metadata": {"path": str(REPO_ROOT / "notebooks")}}).execute()
    out = REPO_ROOT / "notebooks" / f"train_{exp}.ipynb"
    nf.write(nb, out)
    print(f"-> {out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
