"""Tạo kaggle/train_kaggle.ipynb: notebook train MỘT thí nghiệm trên Kaggle, ra 1 file zip kết quả.

    python scripts/make_kaggle_notebook.py

Hướng dẫn dùng: docs/huong_dan_kaggle.md
"""
from __future__ import annotations

import nbformat as nf

from common import REPO_ROOT

INTRO = """# Train một thí nghiệm trên Kaggle

Cần 2 dataset (Private) đã thêm vào notebook qua **Add Input**: `sim2real-yolo-full` (hoặc bản rút gọn `sim2real-yolo-data`) và `sim2real-code`.
Settings: **Accelerator = GPU T4 x2** (hoặc P100), **Internet = On**.

Chỉ cần sửa `EXP` ở ô dưới, rồi **Save Version → Save & Run All (Commit)**. Notebook chạy tiếp kể cả khi đóng trình duyệt.
Xong, vào tab **Output** tải `ket_qua_<EXP>.zip` về.

Giữ nguyên cài đặt train như trên máy (batch 8, ảnh 960, seed 0, 15 epoch) để so sánh được với các model đã có."""

SETTINGS = '''EXP = "R_fs1"        # tên thí nghiệm, đúng tên file trong configs/experiments/
TEST_ARGS = ""       # để trống. Chỉ dùng khi chạy thử, ví dụ: "--epochs 1 --fraction 0.01 --no-eval"'''

INSTALL = '''!pip install -q "ultralytics==8.4.224"
# Kaggle cài sẵn ray, wandb, mlflow...: tắt các tích hợp này để train không bị lỗi hay đòi đăng nhập
from ultralytics import settings
settings.update({k: False for k in ("raytune", "wandb", "mlflow", "comet", "clearml", "dvc", "neptune", "tensorboard", "hub") if k in settings})
print({k: settings[k] for k in ("raytune", "wandb", "mlflow") if k in settings})'''

SETUP = '''import os, re, shutil, subprocess, sys, yaml
from pathlib import Path

INPUT = Path("/kaggle/input")
WORK = Path("/kaggle/working")

def find(name, depth=4):
    """Tìm thư mục chứa `name` trong /kaggle/input (đường dẫn dataset khác nhau tùy tài khoản)."""
    for root, dirs, files in os.walk(INPUT):
        if len(Path(root).relative_to(INPUT).parts) > depth:
            dirs[:] = []
            continue
        if name in dirs or name in files:
            return Path(root)
    raise SystemExit(f"Không thấy {name} trong {INPUT}: đã Add Input đủ 2 dataset chưa?")

DATA = find("yolo")                 # thư mục chứa yolo/
CODE = find("scripts")              # thư mục chứa scripts/, configs/
REPO = WORK / "repo"
shutil.copytree(CODE, REPO, dirs_exist_ok=True)
os.environ["SIM2REAL_DATA"] = str(DATA)
for f in (REPO / "configs").glob("*.yaml"):    # đổi đường dẫn dữ liệu trong các file data.yaml
    s = f.read_text(encoding="utf-8")
    f.write_text(re.sub(r"^path: .*$", f"path: {(DATA / 'yolo').as_posix()}", s, flags=re.M), encoding="utf-8")
print("dữ liệu:", DATA, "| code:", CODE)
cfg = {**yaml.safe_load((REPO / "configs/experiments/_base.yaml").read_text(encoding="utf-8")),
       **yaml.safe_load((REPO / f"configs/experiments/{EXP}.yaml").read_text(encoding="utf-8"))}
print(EXP, "·", cfg["desc"])
!nvidia-smi --query-gpu=name,memory.total --format=csv'''

TRAIN = '''# Train rồi tự chấm điểm trên 10.000 ảnh thật và 7.700 ảnh mô phỏng (giống hệt trên máy)
r = subprocess.run(f"cd {REPO} && {sys.executable} scripts/train.py {EXP} {TEST_ARGS}", shell=True)
print("mã thoát:", r.returncode)'''

PACK = '''# Gom kết quả vào 1 file zip: model, điểm, log, dòng mới trong results.csv
out = WORK / f"ket_qua_{EXP}"
shutil.rmtree(out, ignore_errors=True)
for rel in [f"runs/{cfg['name']}", f"runs/eval/{EXP}", f"runs/eval/{EXP}_quick", "experiments/logs", "experiments/results.csv"]:
    src = REPO / rel
    if src.is_dir():
        shutil.copytree(src, out / rel)
    elif src.exists():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, out / rel)
(out / "KAGGLE.txt").write_text(f"EXP={EXP}\\nTEST_ARGS={TEST_ARGS}\\n" + subprocess.run(
    "nvidia-smi --query-gpu=name --format=csv,noheader", shell=True, capture_output=True, text=True).stdout)
zip_path = shutil.make_archive(str(out), "zip", out)
shutil.rmtree(out); shutil.rmtree(REPO)           # chỉ giữ file zip trong Output
print(zip_path, round(Path(zip_path).stat().st_size / 1e6), "MB")
'''

SCORE = '''import json, zipfile
with zipfile.ZipFile(zip_path) as z:
    names = [n for n in (f"runs/eval/{EXP}/report.json", f"runs/eval/{EXP}_quick/report.json") if n in z.namelist()]
    if names:
        r = json.loads(z.read(names[0]))
        if "_quick" in names[0]:
            print("(chạy thử: chỉ chấm trên vài trăm ảnh, điểm thấp là bình thường)")
        c = r["real_by_condition"]
        print(f"{EXP}: ảnh thật {100 * r['real']['map50']:.1f} | ban đêm {100 * c['timeofday_night']['map50']:.1f} | "
              f"ban ngày {100 * c['timeofday_daytime']['map50']:.1f} | ảnh mô phỏng {100 * r['sim']['map50']:.1f}  (mAP@0.5)")
    else:
        print("Chưa có điểm (chạy thử với --no-eval, hoặc train bị lỗi: xem log ở trên).")'''


def main():
    md, co = nf.v4.new_markdown_cell, nf.v4.new_code_cell
    nb = nf.v4.new_notebook(cells=[
        md(INTRO),
        md("## 1. Chọn thí nghiệm"), co(SETTINGS),
        md("## 2. Cài thư viện (cùng bản với máy)"), co(INSTALL),
        md("## 3. Chuẩn bị code và dữ liệu"), co(SETUP),
        md("## 4. Train và chấm điểm"), co(TRAIN),
        md("## 5. Gom kết quả để tải về"), co(PACK.rstrip() + "\n"),
        md("## 6. Điểm"), co(SCORE),
    ])
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    out = REPO_ROOT / "kaggle" / "train_kaggle.ipynb"
    out.parent.mkdir(exist_ok=True)
    nf.write(nb, out)
    print("->", out)


if __name__ == "__main__":
    main()
