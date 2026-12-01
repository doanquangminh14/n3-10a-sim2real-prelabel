"""Hàm dùng chung cho các notebook trong notebooks/: đọc thống kê nhãn, vẽ ảnh kèm box, vẽ biểu đồ.

Màu: mỗi lớp (và mỗi bộ dữ liệu) luôn giữ MỘT màu cố định trong mọi biểu đồ.
Bảng màu đã kiểm tra phân biệt được với người mù màu; vài màu nhạt trên nền sáng
nên biểu đồ luôn kèm nhãn số hoặc bảng.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

from common import REPO_ROOT, YOLO_ROOT, load_class_map

CLASSES: list[str] = load_class_map()["classes"]

# Thứ tự màu cố định (không xoay vòng)
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
CLASS_COLOR = {c: SERIES[i] for i, c in enumerate(CLASSES)}
DATASET_COLOR = {"vkitti2": SERIES[0], "shift": SERIES[1], "bdd100k": SERIES[2]}
STATUS = {"good": "#0ca30c", "warning": "#fab219", "critical": "#d03b3b"}
INK, INK2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def setup_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.titlecolor": INK,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
        "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
        "legend.frameon": False, "legend.labelcolor": INK2,
        "lines.linewidth": 2, "font.size": 10, "figure.dpi": 110,
    })


def dataset_color(name: str) -> str:
    return next((c for k, c in DATASET_COLOR.items() if name.startswith(k)), MUTED)


# ------------------------------------------------------------------ dữ liệu
def available_datasets() -> list[str]:
    return sorted(p.parent.name for p in YOLO_ROOT.glob("*/meta.csv"))


def read_meta(dataset: str) -> pd.DataFrame:
    return pd.read_csv(YOLO_ROOT / dataset / "meta.csv")


def box_table(dataset: str, max_images: int = 0, seed: int = 0) -> pd.DataFrame:
    """Mỗi box một dòng: stem, lớp, tâm và kích thước (tỉ lệ 0–1 theo ảnh)."""
    stems = read_meta(dataset)["stem"].astype(str).tolist()
    if max_images and len(stems) > max_images:
        stems = list(np.random.default_rng(seed).choice(stems, max_images, replace=False))
    rows = []
    lab_dir = YOLO_ROOT / dataset / "labels"
    for s in stems:
        f = lab_dir / f"{s}.txt"
        if not f.exists():
            continue
        for line in f.read_text().splitlines():
            p = line.split()
            if len(p) >= 5:
                rows.append((s, CLASSES[int(p[0])], *map(float, p[1:5])))
    df = pd.DataFrame(rows, columns=["stem", "cls", "cx", "cy", "w", "h"])
    df.attrs["n_images"] = len(stems)
    return df


def read_split(name: str) -> list[Path]:
    f = YOLO_ROOT / f"{name}.txt"
    return [YOLO_ROOT / ln.strip()[2:] for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]


def read_yolo(img: Path) -> list[tuple[int, float, float, float, float]]:
    lab = img.parent.parent / "labels" / f"{img.stem}.txt"
    if not lab.exists():
        return []
    out = []
    for line in lab.read_text().splitlines():
        p = line.split()
        if len(p) >= 5:
            out.append((int(p[0]), *map(float, p[1:5])))
    return out


# ------------------------------------------------------------------ vẽ ảnh
def draw_boxes(img: Path | Image.Image, boxes, color_by_class: bool = True, color: str | None = None,
               width: int = 2, dashed: bool = False, labels: list[str] | None = None) -> Image.Image:
    """boxes: list (cls, x1, y1, x2, y2) theo pixel."""
    im = Image.open(img).convert("RGB") if isinstance(img, (str, Path)) else img
    d = ImageDraw.Draw(im)
    for i, (c, x1, y1, x2, y2) in enumerate(boxes):
        col = color or (CLASS_COLOR[CLASSES[c]] if color_by_class else SERIES[0])
        if dashed:
            for (a, b) in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
                n = max(1, int(np.hypot(b[0] - a[0], b[1] - a[1]) // 8))
                for k in range(0, n, 2):
                    t0, t1 = k / n, min(1, (k + 1) / n)
                    d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                            (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=col, width=width)
        else:
            d.rectangle([x1, y1, x2, y2], outline=col, width=width)
        tag = labels[i] if labels else CLASSES[c]
        if tag:
            d.text((x1 + 2, max(0, y1 - 11)), tag, fill=col)
    return im


def gt_boxes_px(img: Path) -> list[tuple[int, float, float, float, float]]:
    w, h = Image.open(img).size
    return [(c, (cx - bw / 2) * w, (cy - bh / 2) * h, (cx + bw / 2) * w, (cy + bh / 2) * h)
            for c, cx, cy, bw, bh in read_yolo(img)]


def show_grid(images: list[Image.Image], titles: list[str] | None = None, cols: int = 2, width: float = 15):
    rows = int(np.ceil(len(images) / cols))
    ar = images[0].height / images[0].width
    fig, axes = plt.subplots(rows, cols, figsize=(width, width / cols * ar * rows * 1.08))
    for ax in np.atleast_1d(axes).ravel():
        ax.axis("off")
    for i, (ax, im) in enumerate(zip(np.atleast_1d(axes).ravel(), images)):
        ax.imshow(im)
        if titles:
            ax.set_title(titles[i], fontsize=9, fontweight="normal")
    plt.tight_layout()
    plt.show()


def show_samples(dataset: str, n: int = 4, seed: int = 0, cols: int = 2, stems: list[str] | None = None):
    imgs = sorted((YOLO_ROOT / dataset / "images").glob("*.jpg"))
    if stems:
        imgs = [YOLO_ROOT / dataset / "images" / f"{s}.jpg" for s in stems]
    else:
        imgs = list(np.random.default_rng(seed).choice(imgs, min(n, len(imgs)), replace=False))
    ims = [draw_boxes(p, gt_boxes_px(p), width=3) for p in imgs]
    show_grid(ims, [f"{dataset} · {p.stem} · {len(read_yolo(p))} box" for p in imgs], cols=cols)


def class_legend(ax, classes: list[str] | None = None, **kw):
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=CLASS_COLOR[c], label=c) for c in (classes or CLASSES)], **kw)


# ------------------------------------------------------------------ kết quả
def load_results() -> pd.DataFrame:
    f = REPO_ROOT / "experiments" / "results.csv"
    return pd.read_csv(f) if f.exists() else pd.DataFrame()


def load_reports() -> dict[str, dict]:
    out = {}
    for f in sorted((REPO_ROOT / "runs" / "eval").glob("*/report.json")):
        out[f.parent.name] = json.loads(f.read_text(encoding="utf-8"))
    return out


def label_bars(ax, bars, fmt="{:.1f}", horizontal: bool = False):
    """Ghi số ở đầu mỗi cột (chữ màu mực, không dùng màu của cột)."""
    for b in bars:
        if horizontal:
            ax.annotate(fmt.format(b.get_width()), (b.get_width(), b.get_y() + b.get_height() / 2),
                        xytext=(3, 0), textcoords="offset points", va="center", fontsize=8, color=INK2)
        else:
            ax.annotate(fmt.format(b.get_height()), (b.get_x() + b.get_width() / 2, b.get_height()),
                        xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=8, color=INK2)
