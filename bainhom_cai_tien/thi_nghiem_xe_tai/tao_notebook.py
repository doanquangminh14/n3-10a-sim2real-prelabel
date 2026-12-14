"""Tạo thi_nghiem_xe_tai.ipynb từ kết quả đã lưu, không train lại."""
from pathlib import Path

import nbformat as nf
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent
md, code = nf.v4.new_markdown_cell, nf.v4.new_code_cell
cells = [
    md("""# Thí nghiệm: mô phỏng có vá được điểm yếu xe tải không?

Hai model YOLO11m (COCO), 10 vòng, cùng số ảnh mỗi vòng:
- **Đối chứng:** 1.878 ảnh thật BDD train ban ngày, lặp 2 lần.
- **Có mô phỏng:** 1.878 ảnh thật đó + 1.878 ảnh SHIFT ban ngày có xe tải (xe tải 1.128 → 3.983).

**Tiêu chí đặt trước khi chạy:** (chính) AP xe tải trên 10.000 ảnh tăng, khoảng 95% nằm hẳn trên 0; (phụ) xe tải tăng nhiều hơn ô tô.

**Kết quả: không đạt cả hai.** Xe tải giảm 6,0 điểm."""),
    code("""import json, yaml, random
from pathlib import Path
import pandas as pd, matplotlib.pyplot as plt
from PIL import Image
REPO = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / 'runs' / 'xt_that').exists())
TEN = {'that': 'đối chứng', 'that_sim': 'có mô phỏng'}; KQ = json.load(open(REPO / 'runs/eval_2lop/xe_tai.json', encoding='utf-8'))
a = {n: yaml.safe_load(open(REPO / f'runs/xt_{n}/args.yaml', encoding='utf-8')) for n in TEN}
pd.DataFrame({TEN[n]: {k: a[n][k] for k in ('model','data','epochs','imgsz','batch','optimizer','lr0','seed')} for n in TEN})"""),
    md("## Quá trình train\nĐo trên 200 ảnh BDD train để theo dõi, không phải điểm báo cáo. Bên đối chứng bị hết RAM ở vòng 4 rồi chạy tiếp, số luồng đọc ảnh giảm từ 2 xuống 1."),
    code("""fig, ax = plt.subplots(figsize=(8, 3.4))
for n in TEN:
    d = pd.read_csv(REPO / f'runs/xt_{n}/results.csv'); d.columns = d.columns.str.strip(); ax.plot(d.epoch, d['metrics/mAP50(B)'] * 100, marker='o', label=TEN[n])
ax.set(xlabel='vòng', ylabel='mAP@0.5'); ax.legend(); plt.tight_layout(); plt.show()"""),
    md("## Điểm trên 10.000 ảnh BDD val\nKhông ảnh nào dùng để train. Khoảng 95%: bootstrap 200 lần."),
    code("""pd.DataFrame([{'cảnh': c, 'loại': {'mAP':'trung bình','car':'ô tô','truck':'xe tải'}[t], 'đối chứng': round(v['that'],1), 'có mô phỏng': round(v['that_sim'],1), 'chênh [95%]': '{:+.1f} [{:+.1f}; {:+.1f}]'.format(v['chenh'], *v['ci'])} for c in KQ for t in ('mAP','car','truck') for v in [KQ[c][t]]]).set_index(['cảnh','loại'])"""),
    md("## Ảnh mô phỏng đã dùng (4 ảnh ngẫu nhiên)"),
    code("""S = sorted(Path('D:/data/yolo2lop/xt_sim/images').glob('*')); fig, ax = plt.subplots(2, 2, figsize=(13, 8))
for x, f in zip(ax.flat, random.Random(0).sample(S, 4)):
    im = Image.open(f); w, h = im.size; x.imshow(im); x.axis('off')
    for l in open(str(f.parent.parent / 'labels' / (f.stem + '.txt'))):
        c, cx, cy, bw, bh = map(float, l.split()[:5]); x.add_patch(plt.Rectangle(((cx - bw / 2) * w, (cy - bh / 2) * h), bw * w, bh * h, fill=False, ec=['#00b8d9', '#ff7a1a'][int(c)], lw=2))
plt.tight_layout(); plt.show()"""),
    md("""## Giới hạn
Bên đối chứng học mỗi ảnh thật 2 lượt, bên kia 1 lượt. Vì vậy phần giảm gồm cả việc **học ảnh thật ít hơn**, chưa tách riêng được tác hại của ảnh mô phỏng. Mỗi model chỉ train 1 lần."""),
]
nb = nf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
NotebookClient(nb, timeout=300, resources={"metadata": {"path": str(HERE)}}).execute()
nf.write(nb, HERE / "thi_nghiem_xe_tai.ipynb")
for i, c in enumerate(nb.cells):
    for o in c.get("outputs", []):
        if "image/png" in o.get("data", {}) and i > 8:
            import base64
            (HERE.parents[1] / "runs/logs_xt/mau.png").write_bytes(base64.b64decode(o["data"]["image/png"]))
print("xong")
