"""Tạo train_v6.ipynb có sẵn bảng và hình, chỉ đọc kết quả đã lưu, không train lại."""
from pathlib import Path

import nbformat as nf
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent
md, code = nf.v4.new_markdown_cell, nf.v4.new_code_cell
cells = [
    md("""# Kết quả train v6 (bản cải tiến của bài nhóm)

- **v5 (nhóm):** YOLO11m, 2.000 ảnh thật ban ngày và ảnh mô phỏng.
- **v6:** train tiếp từ v5 bằng **3.493 ảnh thật BDD train có nhãn**, đủ ngày, mưa, đêm. 12 vòng, lấy vòng cuối.

v6 dùng nhiều nhãn thật hơn v5, nên phần tăng điểm chủ yếu đến từ nhãn thật, không phải ảnh mô phỏng."""),
    code("""import json, pickle, random, yaml
from pathlib import Path
import pandas as pd, matplotlib.pyplot as plt
from PIL import Image
REPO = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / 'runs' / 'v6').exists())
RUN = REPO / 'runs' / 'v6'
KQ = json.load(open(REPO / 'runs/eval_2lop/v6_so_sanh.json', encoding='utf-8'))"""),
    md("## 1. Cấu hình train thật"),
    code("""u = yaml.safe_load(open(RUN / 'args.yaml', encoding='utf-8'))
pd.Series({k: u[k] for k in ['model','data','epochs','imgsz','batch','optimizer','lr0','lrf','cos_lr','warmup_epochs','close_mosaic','hsv_v','seed']}, name='giá trị').to_frame()"""),
    md("## 2. Quá trình train\nĐiểm ở đây đo trên 200 ảnh BDD train để theo dõi, không phải điểm báo cáo."),
    code("""d = pd.read_csv(RUN / 'results.csv'); d.columns = d.columns.str.strip()
fig, ax = plt.subplots(1, 2, figsize=(12, 3.6))
for c, t in (('train/box_loss','box'),('train/cls_loss','cls')): ax[0].plot(d.epoch, d[c], marker='o', label=t)
ax[0].set(title='Loss khi train', xlabel='vòng'); ax[0].legend()
ax[1].plot(d.epoch, d['metrics/mAP50(B)'] * 100, marker='o', color='tab:green'); ax[1].set(title='mAP@0.5 trên 200 ảnh theo dõi', xlabel='vòng')
plt.tight_layout(); plt.show()
d[['epoch','time','train/box_loss','train/cls_loss','metrics/mAP50(B)','metrics/mAP50-95(B)']].round(3)"""),
    md("""## 3. Điểm trên ảnh chấm (mAP@0.5, car và truck)
Đã bỏ 2.402 ảnh ban ngày nắng/ít mây của BDD val, vì nhiều khả năng một phần đã dùng để train v5. Ảnh 960, không TTA. Khoảng 95%: bootstrap 200 lần."""),
    code("""TEN = {'coco_yolo11m':'COCO gốc','model1':'Model 1','v5_model2_v2':'v5','v6':'v6','R_fs5_e40':'R_fs5_e40'}
CANH = [c for c in KQ if c != 'NGHI LẪN']
t = pd.DataFrame({c: {'số ảnh': KQ[c]['n'], **{v: round(100 * KQ[c][k][0], 1) for k, v in TEN.items()},
     **{f'v6 − {TEN[m]}': '{:+.1f} [{:+.1f}; {:+.1f}]'.format(100 * (KQ[c]['v6'][0] - KQ[c][m][0]), *[100 * x for x in KQ[c]['ci'][m]]) for m in ('v5_model2_v2', 'R_fs5_e40')}} for c in CANH}).T
t"""),
    code("""p = pd.DataFrame({c: {TEN[m]: 100 * KQ[c][m][0] for m in ('model1','v5_model2_v2','v6')} for c in CANH}).T
ax = p.plot.bar(figsize=(9, 3.8), rot=0, color=['#a8b3b8', '#4a90a4', '#14532d']); ax.set(ylabel='mAP@0.5', ylim=(0, 80)); ax.legend(ncol=3)
for b in ax.containers: ax.bar_label(b, fmt='%.1f', fontsize=8)
plt.tight_layout(); plt.show()"""),
    md("## 4. Đỡ bao nhiêu công sửa nhãn\nNgưỡng ô tô 0,25 và xe tải 0,30."),
    code("""pd.DataFrame([{'cảnh': c, 'model': TEN[m], 'tổng xe': x[3], 'đúng': x[0], 'sót': x[1], 'thừa': x[2]} for c in ('Toàn bộ ảnh sạch','Ban đêm','Trời mưa') for m in ('v5_model2_v2','v6') for x in [KQ[c][m + '_dem']]]).set_index(['cảnh','model'])"""),
    md("## 5. Xem thử 3 ảnh đêm bốc ngẫu nhiên\nXanh lá: đúng. Đỏ: sót. Vàng: thừa."),
    code("""import sys; sys.path.insert(0, str(REPO / 'scripts'))
from ultralytics import YOLO
from evaluate import match, read_gt
D = Path('D:/data/yolo/bdd100k_val'); B = Path('D:/kaggle_results/bainhom_models')
meta = pd.read_csv(D / 'meta.csv'); anh = meta[(meta.timeofday == 'night') & (meta.n_boxes > 6)].sample(3, random_state=0).stem
fig, ax = plt.subplots(3, 2, figsize=(15, 13))
for j, (n, f) in enumerate((('v5', 'model2_v2_best.pt'), ('v6', 'v6.pt'))):
    m = YOLO(B / f)
    for i, s in enumerate(anh):
        f = D / 'images' / f'{s}.jpg'; im = Image.open(f); gb, gc = read_gt(f, *im.size); k = gc < 2; gb, gc = gb[k], gc[k]
        r = m.predict(str(f), imgsz=960, conf=.25, device='cpu', verbose=False)[0].boxes
        pc, pb, cf = r.cls.numpy().astype(int), r.xyxy.numpy(), r.conf.numpy(); k = (pc == 0) | (cf >= .3); pc, pb = pc[k], pb[k]
        ok = match(gb, gc, pb, pc)[:, 0]; hit = match(pb, pc, gb, gc)[:, 0]
        a = ax[i, j]; a.imshow(im); a.axis('off'); a.set_title(f'{n}: đúng {ok.sum()}/{len(gb)}, sót {(~hit).sum()}, thừa {(~ok).sum()}')
        for L, c in ((pb[ok], '#22e06b'), (pb[~ok], '#ffd60a'), (gb[~hit], '#ff3b30')):
            for x1, y1, x2, y2 in L: a.add_patch(plt.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec=c, lw=1.5))
plt.tight_layout(); plt.show()"""),
    md("""## Kết luận
- v6 hơn v5 ở mọi cảnh trên ảnh sạch, nhiều nhất là ban đêm.
- v6 chỉ ngang R_fs5_e40, model học cùng 3.493 ảnh thật mà **không** dùng ảnh mô phỏng. Chưa thấy phần mô phỏng giúp thêm."""),
]
nb = nf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
NotebookClient(nb, timeout=600, resources={"metadata": {"path": str(HERE)}}).execute()
nf.write(nb, HERE / "train_v6.ipynb")
print("xong", sum(o.get("data", {}).get("image/png") is not None for c in nb.cells for o in c.get("outputs", [])), "hình")
