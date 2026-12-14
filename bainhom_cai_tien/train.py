"""Train v6: tiếp từ v5 (model2_v2 của nhóm) bằng ảnh thật BDD có nhãn, đủ ngày, đêm, mưa.

    python bainhom_cai_tien/train.py            # train mới
    python bainhom_cai_tien/train.py --resume   # chạy tiếp khi bị tắt máy giữa chừng
    python bainhom_cai_tien/train.py --thu      # chỉ thử tốc độ và bộ nhớ, không lưu kết quả
Dùng last.pt (vòng cuối), không chọn vòng theo điểm.
"""
import argparse
from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
V5 = "D:/kaggle_results/bainhom_models/model2_v2_best.pt"
RUN = ROOT / "runs" / "v6"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--thu", action="store_true")
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--epochs", type=int, default=12)
    a = ap.parse_args()
    if a.resume:
        return YOLO(RUN / "weights" / "last.pt").train(resume=True)
    if RUN.exists() and not a.thu:
        raise SystemExit(f"{RUN} đã có. Dùng --resume để chạy tiếp.")
    YOLO(V5).train(
        data="D:/data/yolo2lop/data.yaml", imgsz=960, batch=a.batch, epochs=1 if a.thu else a.epochs,
        fraction=0.06 if a.thu else 1.0, project=str(RUN.parent), name="v6_thu" if a.thu else "v6", exist_ok=a.thu,
        optimizer="AdamW", lr0=0.0003, lrf=0.05, cos_lr=True, warmup_epochs=0.5, warmup_bias_lr=0.0,
        close_mosaic=3, hsv_v=0.5, patience=0, seed=0, deterministic=True, workers=2, plots=not a.thu)


if __name__ == "__main__":
    main()
