"""Chạy MỘT thí nghiệm theo file cấu hình configs/experiments/<ID>.yaml, rồi đánh giá 2 miền.

    python scripts/train.py E1
    python scripts/train.py E1 --epochs 3 --fraction 0.05 --no-eval     # thử pipeline nhanh
    python scripts/train.py E0                                          # E0: không train, chỉ đánh giá

Quy tắc Bước 3: giữ nguyên model, imgsz, epochs, seed giữa các thí nghiệm; mỗi lần chỉ đổi MỘT yếu tố.
Các giá trị chung nằm ở configs/experiments/_base.yaml.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import yaml

from common import CONFIG_DIR, REPO_ROOT

EXP_DIR = CONFIG_DIR / "experiments"


def load_exp(exp_id: str) -> dict:
    base = yaml.safe_load((EXP_DIR / "_base.yaml").read_text(encoding="utf-8"))
    exp = yaml.safe_load((EXP_DIR / f"{exp_id}.yaml").read_text(encoding="utf-8"))
    train = {**base.get("train", {}), **exp.get("train", {})}
    return {**base, **exp, "train": train}


def strong_augmentations():
    """Augmentation mạnh / domain randomization cho E4: thời tiết, nhiễu cảm biến, mờ, nén ảnh."""
    import albumentations as A

    return [
        A.OneOf([A.RandomRain(p=1), A.RandomFog(p=1), A.RandomSunFlare(p=1), A.RandomShadow(p=1)], p=0.3),
        A.OneOf([A.GaussNoise(p=1), A.ISONoise(p=1), A.MultiplicativeNoise(p=1)], p=0.4),
        A.OneOf([A.MotionBlur(p=1), A.GaussianBlur(p=1), A.Defocus(p=1)], p=0.3),
        A.OneOf([A.ColorJitter(p=1), A.RandomGamma(p=1), A.CLAHE(p=1), A.ToGray(p=1)], p=0.4),
        A.ImageCompression(quality_range=(30, 90), p=0.4),
        A.Downscale(scale_range=(0.4, 0.9), p=0.2),
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("exp", help="E0..E8, E1_fs5 (tên file trong configs/experiments)")
    ap.add_argument("--epochs", type=int)
    ap.add_argument("--batch", type=int)
    ap.add_argument("--fraction", type=float, help="chỉ dùng một phần tập train (thử nhanh)")
    ap.add_argument("--device", default=None)
    ap.add_argument("--workers", type=int, help="số luồng đọc ảnh; giảm khi Windows báo thiếu bộ nhớ (không đổi cách học)")
    ap.add_argument("--no-eval", action="store_true")
    ap.add_argument("--eval-max-images", type=int, default=0)
    ap.add_argument("--resume", action="store_true",
                    help="train tiếp từ runs/<name>/weights/last.pt; kèm --epochs để đổi tổng số epoch")
    args = ap.parse_args()

    cfg = load_exp(args.exp)
    name = cfg["name"]
    # eval_weights: last = lấy epoch cuối, không chọn epoch theo điểm val (dùng khi val khác miền với mục tiêu)
    weights = REPO_ROOT / "runs" / name / "weights" / f"{cfg.get('eval_weights', 'best')}.pt"

    if args.resume:
        import torch
        from ultralytics import YOLO

        last = weights.with_name("last.pt")
        ckpt = torch.load(last, map_location="cpu", weights_only=False)
        old = ckpt["train_args"]["epochs"]
        if args.epochs and args.epochs != old:
            if args.epochs <= ckpt["epoch"] + 1:
                raise SystemExit(f"Đã train {ckpt['epoch'] + 1} epoch, --epochs phải lớn hơn số đó.")
            ckpt["train_args"]["epochs"] = args.epochs
            torch.save(ckpt, last)
        if args.workers is not None and args.workers != ckpt["train_args"].get("workers"):
            ckpt["train_args"]["workers"] = args.workers
            torch.save(ckpt, last)
        if cfg.get("augment") == "strong":
            print("CẢNH BÁO: train tiếp không nạp lại augmentation Albumentations (không lưu được trong checkpoint).")
        print(f"[{args.exp}] train tiếp từ {last}: đã xong {ckpt['epoch'] + 1} epoch, "
              f"tổng epoch {old} -> {ckpt['train_args']['epochs']}")
        YOLO(str(last)).train(resume=True)
        cfg["desc"] = f"{cfg.get('desc', '')} ({ckpt['train_args']['epochs']} epoch, dừng rồi train tiếp từ epoch {ckpt['epoch'] + 1})"
    elif cfg.get("data"):
        from ultralytics import YOLO

        model_path = cfg["model"]
        if model_path.startswith("runs/"):
            model_path = str(REPO_ROOT / model_path)
            if not Path(model_path).exists():
                raise SystemExit(f"{args.exp} khởi tạo từ {model_path} nhưng chưa có: chạy thí nghiệm đó trước.")
        params = dict(cfg["train"])
        for k in ("epochs", "batch", "fraction", "device", "workers"):
            if getattr(args, k) is not None:
                params[k] = getattr(args, k)
        if cfg.get("augment") == "strong":
            params.update(cfg.get("strong_hyp", {}))
            params["augmentations"] = strong_augmentations()
        print(f"[{args.exp}] {cfg.get('desc', '')}\n  model={model_path}\n  data={cfg['data']}\n  {params}")
        YOLO(model_path).train(data=str(CONFIG_DIR.parent / cfg["data"]), project=str(REPO_ROOT / "runs"),
                               name=name, exist_ok=True, **params)
    else:
        weights = Path(cfg["model"])  # E0: dùng thẳng model pretrain

    if not args.no_eval:
        cmd = [sys.executable, str(Path(__file__).with_name("evaluate.py")), "--exp", args.exp,
               "--model", str(weights), "--imgsz", str(cfg["train"]["imgsz"]),
               "--sim", *cfg.get("eval_sim", ["shift_val"]), "--note", cfg.get("desc", "")]
        if args.eval_max_images:  # chạy thử: không ghi vào experiments/results.csv
            cmd += ["--max-images", str(args.eval_max_images), "--no-csv"]
        if args.device is not None:
            cmd += ["--device", args.device]
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    from common import start_log

    start_log(__file__)
    main()
