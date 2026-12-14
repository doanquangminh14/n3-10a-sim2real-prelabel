"""Hàm dùng chung cho các script chuyển đổi, chia tập, đánh giá.

Quy ước thư mục (ngoài repo):
    <DATA_ROOT>/                 mặc định D:/data, đổi bằng biến môi trường SIM2REAL_DATA
        shift/ vkitti2/ bdd100k/ dữ liệu gốc
        yolo/<dataset>/images/   ảnh (hardlink tới ảnh gốc khi cùng ổ, không tốn thêm dung lượng)
        yolo/<dataset>/labels/   nhãn YOLO, cùng tên với ảnh
        yolo/<dataset>/meta.csv  mỗi ảnh một dòng: stem, group (cảnh/chuỗi), thuộc tính
        yolo/*.txt               danh sách ảnh của từng tập (do make_splits.py sinh)
"""
from __future__ import annotations

import csv
import os
import shutil
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = REPO_ROOT / "configs"
DATA_ROOT = Path(os.environ.get("SIM2REAL_DATA", "D:/data"))
YOLO_ROOT = DATA_ROOT / "yolo"


LOG_DIR = REPO_ROOT / "experiments" / "logs"


class _Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st in self.streams:
            st.write(s)
            st.flush()
        return len(s)

    def flush(self):
        for st in self.streams:
            st.flush()

    def isatty(self):
        return False

    def __getattr__(self, name):
        # Thư viện khác (vd. ray trên Kaggle) đọc sys.stdout.encoding, .fileno()...: lấy từ luồng gốc (màn hình)
        return getattr(self.streams[0], name)


def start_log(script: str) -> Path:
    """Ghi lại MỌI lần chạy script làm bằng chứng: lệnh, thời gian, commit git, toàn bộ output.

    File: experiments/logs/<ngày-giờ>_<script>.log (được commit lên git).
    """
    import datetime as dt
    import subprocess
    import sys

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now()
    name = Path(script).stem
    path = LOG_DIR / f"{now:%Y%m%d-%H%M%S}_{name}.log"
    try:
        commit = subprocess.run(["git", "-C", str(REPO_ROOT), "rev-parse", "--short", "HEAD"],
                                capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(REPO_ROOT), "status", "--porcelain", "scripts", "configs"],
                               capture_output=True, text=True).stdout.strip()
    except OSError:
        commit, dirty = "?", ""
    f = open(path, "w", encoding="utf-8")
    f.write(f"# thời gian : {now:%Y-%m-%d %H:%M:%S}\n# lệnh      : {' '.join([Path(sys.executable).name, *sys.argv])}\n"
            f"# commit    : {commit}{' (có thay đổi chưa commit trong scripts/configs)' if dirty else ''}\n"
            f"# DATA_ROOT : {DATA_ROOT}\n\n")
    for st in (sys.stdout, sys.stderr):  # console Windows cp1252 không in được tiếng Việt
        if hasattr(st, "reconfigure"):
            st.reconfigure(encoding="utf-8", errors="replace")
    sys.stdout = _Tee(sys.__stdout__ if sys.stdout is None else sys.stdout, f)
    sys.stderr = _Tee(sys.__stderr__ if sys.stderr is None else sys.stderr, f)  # cả lỗi / traceback
    print(f"[log] {path.relative_to(REPO_ROOT)}")
    return path


def load_class_map(path: Path | None = None) -> dict:
    with open(path or CONFIG_DIR / "class_map.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


@dataclass
class Converter:
    """Ánh xạ lớp + lọc box theo class_map.yaml, ghi nhãn YOLO, đếm thống kê."""

    source: str
    cfg: dict = field(default_factory=load_class_map)
    stats: Counter = field(default_factory=Counter)

    def __post_init__(self):
        self.classes: list[str] = self.cfg["classes"]
        self.class_id = {c: i for i, c in enumerate(self.classes)}
        self.map: dict = {k.lower(): v for k, v in self.cfg["source_maps"][self.source].items()}
        self.f: dict = self.cfg["filters"]

    def map_class(self, name: str) -> int | None:
        name = name.lower().strip()
        if name not in self.map:
            self.stats[f"unknown:{name}"] += 1
            return None
        target = self.map[name]
        if target is None:
            self.stats[f"dropped:{name}"] += 1
            return None
        if target == "ignore":
            self.stats[f"ignored:{name}"] += 1
            return None
        return self.class_id[target]

    def box_to_yolo(self, cls_name: str, x1: float, y1: float, x2: float, y2: float,
                    w: int, h: int, occupancy: float | None = None,
                    truncation: float | None = None) -> str | None:
        """Trả về một dòng YOLO, hoặc None nếu box bị lọc.

        occupancy : phần vật KHÔNG bị che (0..1), nếu bộ dữ liệu có.
        truncation: phần vật nằm NGOÀI khung ảnh (0..1), nếu bộ dữ liệu có
                    (box đã bị cắt sẵn theo khung nên không tự suy ra được).
        """
        cid = self.map_class(cls_name)
        if cid is None:
            return None
        if x2 < x1:
            x1, x2 = x2, x1
        if y2 < y1:
            y1, y2 = y2, y1
        area0 = (x2 - x1) * (y2 - y1)
        if area0 <= 0:
            self.stats["filtered:degenerate"] += 1
            return None
        cx1, cy1, cx2, cy2 = max(0.0, x1), max(0.0, y1), min(float(w), x2), min(float(h), y2)
        if cx2 <= cx1 or cy2 <= cy1:
            self.stats["filtered:outside_image"] += 1
            return None
        visible = (cx2 - cx1) * (cy2 - cy1) / area0
        if truncation is not None:
            visible = min(visible, 1.0 - truncation)
        if visible < self.f["min_visible_frac"]:
            self.stats["filtered:truncated"] += 1
            return None
        if (cy2 - cy1) / h < self.f["min_height_frac"] or (cx2 - cx1) / w < self.f["min_width_frac"]:
            self.stats["filtered:too_small"] += 1
            return None
        if occupancy is not None and occupancy < self.f["min_occupancy"]:
            self.stats["filtered:occluded"] += 1
            return None
        self.stats[f"kept:{self.classes[cid]}"] += 1
        bw, bh = cx2 - cx1, cy2 - cy1
        return f"{cid} {(cx1 + bw / 2) / w:.6f} {(cy1 + bh / 2) / h:.6f} {bw / w:.6f} {bh / h:.6f}"

    def report(self) -> str:
        lines = [f"[{self.source}] thống kê nhãn:"]
        for k in sorted(self.stats):
            lines.append(f"  {k:<32} {self.stats[k]}")
        return "\n".join(lines)


def link_or_copy(src: Path, dst: Path) -> None:
    """Hardlink ảnh (không tốn dung lượng); khác ổ thì copy."""
    if dst.exists():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def write_labels(path: Path, lines: list[str]) -> None:
    """Luôn ghi file, kể cả rỗng (ảnh nền không có vật), để YOLO biết ảnh đã có nhãn."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def write_meta(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def read_meta(dataset: str) -> list[dict]:
    with open(YOLO_ROOT / dataset / "meta.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))
