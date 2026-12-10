"""Đổi ảnh sim đêm sang kiểu ảnh BDD đêm bằng generator CUT đã train, giữ nguyên nhãn.

Nhãn YOLO là toạ độ tương đối nên đổi cỡ ảnh (1280x800 -> 960x600) không làm lệch box.
CUT chỉ đổi màu sắc / vân bề mặt, không dịch chuyển vật, nên dùng lại nhãn gốc.

    python scripts/cut_apply.py --cut-dir D:/tools/cut --ckpt D:/tools/cut_runs/sim2bdd_night/latest_net_G.pth
    python scripts/cut_apply.py ... --preview 8      # chỉ lưu ảnh trước/sau vào runs/debug_cut

Ra D:/data/yolo/shift_night_cut/{images,labels,meta.csv}.
"""
import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

YOLO_ROOT = Path("D:/data/yolo")
REPO = Path(__file__).resolve().parents[1]


def load_generator(cut_dir: Path, ckpt: Path, device):
    sys.path.insert(0, str(cut_dir))
    from models import networks  # code CUT gốc

    # đúng tham số đã dùng khi train (xem train_opt.txt): resnet_9blocks, ngf 64, instance norm, không dropout
    net = networks.define_G(3, 3, 64, "resnet_9blocks", "instance", False, "xavier", 0.02, False, False, [], None)
    state = torch.load(ckpt, map_location="cpu")
    state = {k.replace("module.", ""): v for k, v in state.items()}
    net.load_state_dict(state)
    return net.to(device).eval()


@torch.no_grad()
def translate(net, im: Image.Image, width: int, device) -> Image.Image:
    w, h = im.size
    nh = int(round(h * width / w / 4)) * 4               # generator cần cạnh chia hết cho 4
    x = np.asarray(im.convert("RGB").resize((width, nh), Image.BICUBIC), np.float32) / 127.5 - 1
    t = torch.from_numpy(x).permute(2, 0, 1)[None].to(device)
    y = net(t)[0].clamp(-1, 1).permute(1, 2, 0).cpu().numpy()
    return Image.fromarray(((y + 1) * 127.5).round().astype(np.uint8))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cut-dir", default="D:/tools/cut")
    ap.add_argument("--ckpt", default="D:/tools/cut_runs/sim2bdd_night/latest_net_G.pth")
    ap.add_argument("--list", default="shift_train_night_2k")
    ap.add_argument("--out", default="shift_night_cut")
    ap.add_argument("--width", type=int, default=960)
    ap.add_argument("--preview", type=int, default=0)
    a = ap.parse_args()

    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    net = load_generator(Path(a.cut_dir), Path(a.ckpt), dev)
    items = [l.strip() for l in (YOLO_ROOT / f"{a.list}.txt").read_text(encoding="utf-8").splitlines() if l.strip()]

    if a.preview:
        out = REPO / "runs/debug_cut"; out.mkdir(parents=True, exist_ok=True)
        for p in items[:: max(1, len(items) // a.preview)][: a.preview]:
            src = Image.open(YOLO_ROOT / p).convert("RGB")
            dst = translate(net, src, a.width, dev)
            src = src.resize(dst.size)
            both = Image.new("RGB", (dst.width * 2 + 10, dst.height), "white")
            both.paste(src, (0, 0)); both.paste(dst, (dst.width + 10, 0))
            both.save(out / (Path(p).stem + ".jpg"), quality=90)
        print(f"{a.preview} ảnh trước/sau -> {out}")
        return

    root = YOLO_ROOT / a.out
    (root / "images").mkdir(parents=True, exist_ok=True); (root / "labels").mkdir(parents=True, exist_ok=True)
    for i, p in enumerate(items, 1):
        src = YOLO_ROOT / p
        translate(net, Image.open(src), a.width, dev).save(root / "images" / src.name, quality=95)
        lab = YOLO_ROOT / (p.replace("/images/", "/labels/").rsplit(".", 1)[0] + ".txt")
        shutil.copy2(lab, root / "labels" / lab.name)
        if i % 200 == 0:
            print(f"  {i}/{len(items)}", flush=True)
    # meta giống hệt bộ shift_night_real (cùng 2.000 ảnh nguồn)
    shutil.copy2(YOLO_ROOT / "shift_night_real/meta.csv", root / "meta.csv")
    print(f"{len(items)} ảnh -> {root} (ckpt {a.ckpt})")


if __name__ == "__main__":
    main()
