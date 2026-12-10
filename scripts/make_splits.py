"""Chia tập CỐ ĐỊNH cho cả đội và sinh các file data.yaml.

Sinh danh sách ảnh (mỗi dòng ./<dataset>/images/<stem>.jpg) vào:
    <YOLO_ROOT>/<tên>.txt      để Ultralytics đọc
    configs/splits/<tên>.txt   bản lưu trên git (đường dẫn tương đối, dùng được trên Kaggle/Colab)

Các tập:
    shift_train, shift_val     SHIFT train/val chính thức (vốn đã tách theo chuỗi)
                               Nếu chưa có SHIFT train: --shift-from-val chia SHIFT val theo chuỗi.
    vkitti2_train, vkitti2_val chia theo CẢNH (--vkitti-val-scenes)
    bdd_val                    BDD100K val (real-val), KHÔNG BAO GIỜ dùng để train
    bdd_test                   (tùy chọn, --real-test-frac) tách từ BDD val, chỉ chạy 1 lần cuối
    bdd_val_<điều kiện>        BDD val tách theo timeofday / weather để đo mAP theo điều kiện
    bdd_timing                 ảnh BDD train dành riêng cho bài đo thời gian gán nhãn
    bdd_fewshot_1pct / 5pct    ảnh BDD train có nhãn cho fine-tune (1% nằm trong 5%)
    bdd_pseudo_pool            ảnh BDD train còn lại, dùng như ảnh KHÔNG nhãn cho self-training
    bdd_oracle                 ảnh BDD train, cùng số lượng với shift_train (mức trần E8)

Chạy lại với cùng seed luôn ra cùng kết quả.
    python scripts/make_splits.py
    python scripts/make_splits.py --shift-from-val     # khi mới có SHIFT val
"""
from __future__ import annotations

import argparse
import random
from collections import defaultdict
from pathlib import Path

import yaml

from common import CONFIG_DIR, YOLO_ROOT, load_class_map, read_meta


def exists(dataset: str) -> bool:
    return (YOLO_ROOT / dataset / "meta.csv").exists()


def paths(dataset: str, rows: list[dict]) -> list[str]:
    return [f"./{dataset}/images/{r['stem']}.jpg" for r in rows]


def split_by_group(rows: list[dict], val_frac: float, seed: int) -> tuple[list[dict], list[dict]]:
    groups = sorted({r["group"] for r in rows})
    random.Random(seed).shuffle(groups)
    n_val = max(1, round(len(groups) * val_frac))
    val_groups = set(groups[:n_val])
    return [r for r in rows if r["group"] not in val_groups], [r for r in rows if r["group"] in val_groups]


def pick_car_heavy(items: list[str], n: int) -> list[str]:
    """Xếp ảnh theo (ô tô - người đi bộ - xe tải - 3 x (xe máy + xe đạp)), bỏ ảnh không có ô tô, lấy n ảnh đầu."""
    scored = []
    for k, p in enumerate(items):
        lab = YOLO_ROOT / (p.replace("/images/", "/labels/").rsplit(".", 1)[0] + ".txt")
        c = [0] * 6
        for line in filter(str.strip, lab.read_text(encoding="utf-8").splitlines()):
            c[int(line.split()[0])] += 1
        if c[0]:
            scored.append((-(c[0] - c[3] - c[1] - 3 * (c[4] + c[5])), k, p))
    return sorted(p for _, _, p in sorted(scored)[:n])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--shift-from-val", action="store_true")
    ap.add_argument("--shift-val-frac", type=float, default=0.2)
    ap.add_argument("--max-shift-train", type=int, default=20000, help="0 = lấy hết")
    ap.add_argument("--vkitti-val-scenes", nargs="+", default=["Scene06"])
    ap.add_argument("--real-test-frac", type=float, default=0.0)
    ap.add_argument("--timing-n", type=int, default=100)
    ap.add_argument("--fewshot-pcts", type=float, nargs="+", default=[1, 5])
    args = ap.parse_args()

    rng = random.Random(args.seed)
    lists: dict[str, list[str]] = {}

    # ---- SHIFT ----
    if args.shift_from_val and exists("shift_val"):
        tr, va = split_by_group(read_meta("shift_val"), args.shift_val_frac, args.seed)
        lists["shift_train"], lists["shift_val"] = paths("shift_val", tr), paths("shift_val", va)
    else:
        if exists("shift_train"):
            rows = read_meta("shift_train")
            if args.max_shift_train and len(rows) > args.max_shift_train:
                # lấy đều theo chuỗi để giữ đủ ngày/đêm/thời tiết
                by_seq = defaultdict(list)
                for r in rows:
                    by_seq[r["group"]].append(r)
                per = max(1, args.max_shift_train // len(by_seq))
                rows = [r for seq in sorted(by_seq) for r in by_seq[seq][:: max(1, len(by_seq[seq]) // per)][:per]]
            lists["shift_train"] = paths("shift_train", rows)
        if exists("shift_val"):
            lists["shift_val"] = paths("shift_val", read_meta("shift_val"))

    # ---- Virtual KITTI 2 ----
    if exists("vkitti2"):
        rows = read_meta("vkitti2")
        vs = set(args.vkitti_val_scenes)
        lists["vkitti2_train"] = paths("vkitti2", [r for r in rows if r["group"] not in vs])
        lists["vkitti2_val"] = paths("vkitti2", [r for r in rows if r["group"] in vs])

    # Bản nhỏ để train nhanh: 1/4 khung của MỌI chuỗi (khung liền nhau gần giống nhau)
    if "shift_train" in lists:
        lists["shift_train_quarter"] = sorted(lists["shift_train"])[::4]
        lists["shift_val_fifth"] = sorted(lists["shift_val"])[::5]   # chỉ để theo dõi khi train
        # Ca khó: mọi khung ban đêm trong shift_train (BDD val có 3.929 ảnh đêm để chấm; sương mù chỉ có 13)
        ds = "shift_val" if args.shift_from_val else "shift_train"
        night = set(paths(ds, [r for r in read_meta(ds) if r["timeofday"] == "night"]))
        lists["shift_train_night"] = [x for x in sorted(lists["shift_train"]) if x in night]
        # 2.000 khung đêm rải đều (tỉ lệ khoảng 1 sim : 1 thật cho kịch bản "chưa có ảnh đêm thật")
        n8 = lists["shift_train_night"]
        lists["shift_train_night_2k"] = [n8[i * len(n8) // 2000] for i in range(min(2000, len(n8)))]
        # Bản cân loại vật: SHIFT có quá nhiều người đi bộ/xe máy so với BDD (43% và 4,8% so với 11% và 0,4%).
        # Chọn 2.000 khung đêm có nhiều ô tô, ít người đi bộ/xe tải/xe máy/xe đạp -> tỉ lệ gần BDD hơn.
        lists["shift_train_night_2k_bal"] = pick_car_heavy(n8, 2000)

    # Ảnh sim đêm đã làm giống ảnh thật (scripts/make_sim_realistic.py), cùng 2.000 ảnh với shift_train_night_2k
    if exists("shift_night_real"):
        lists["shift_night_real"] = paths("shift_night_real", sorted(read_meta("shift_night_real"), key=lambda r: r["stem"]))
    if exists("shift_night_cut"):
        lists["shift_night_cut"] = paths("shift_night_cut", sorted(read_meta("shift_night_cut"), key=lambda r: r["stem"]))

    # ---- BDD100K val ----
    if exists("bdd100k_val"):
        rows = sorted(read_meta("bdd100k_val"), key=lambda r: r["stem"])
        if args.real_test_frac > 0:
            shuffled = rows[:]
            rng.shuffle(shuffled)
            n_test = round(len(rows) * args.real_test_frac)
            test = {r["stem"] for r in shuffled[:n_test]}
            lists["bdd_test"] = paths("bdd100k_val", [r for r in rows if r["stem"] in test])
            rows = [r for r in rows if r["stem"] not in test]
        lists["bdd_val"] = paths("bdd100k_val", rows)
        for key in ("timeofday", "weather"):
            for value in sorted({r[key] for r in rows if r[key]}):
                tag = value.replace(" ", "_").replace("/", "_")
                lists[f"bdd_val_{key}_{tag}"] = paths("bdd100k_val", [r for r in rows if r[key] == value])

    # ---- BDD100K train ----
    if exists("bdd100k_train"):
        rows = sorted(read_meta("bdd100k_train"), key=lambda r: r["stem"])
        rng2 = random.Random(args.seed + 1)
        order = rows[:]
        rng2.shuffle(order)
        timing, rest = order[: args.timing_n], order[args.timing_n:]
        lists["bdd_timing"] = paths("bdd100k_train", timing)
        used = 0
        for pct in sorted(args.fewshot_pcts):
            n = round(len(rows) * pct / 100)
            lists[f"bdd_fewshot_{pct:g}pct"] = paths("bdd100k_train", rest[:n])  # lồng nhau: 1% ⊂ 5%
            used = max(used, n)
        # Kịch bản "chưa có ảnh đêm thật": chỉ giữ ảnh ban ngày trong 5% ảnh thật
        n5 = round(len(rows) * 5 / 100)
        if 5 in args.fewshot_pcts:
            lists["bdd_fewshot_5pct_day"] = paths("bdd100k_train", [r for r in rest[:n5] if r["timeofday"] == "daytime"])
        lists["bdd_pseudo_pool"] = paths("bdd100k_train", rest[used:])
        n_oracle = len(lists.get("shift_train", [])) or 10000
        lists["bdd_oracle"] = paths("bdd100k_train", rest[used: used + n_oracle])

    if not lists:
        raise SystemExit(f"Chưa có bộ dữ liệu nào đã chuyển trong {YOLO_ROOT}. Chạy các script convert_* trước.")

    split_dir = CONFIG_DIR / "splits"
    split_dir.mkdir(parents=True, exist_ok=True)
    for name, items in lists.items():
        text = "\n".join(items) + "\n"
        (YOLO_ROOT / f"{name}.txt").write_text(text, encoding="utf-8")
        (split_dir / f"{name}.txt").write_text(text, encoding="utf-8")
        print(f"  {name:<36} {len(items):>7} ảnh")

    write_data_yamls()


def write_data_yamls() -> None:
    """Sinh configs/*.yaml từ các danh sách đang có trong YOLO_ROOT (pseudo_label.py cũng gọi hàm này)."""
    have = {p.stem for p in YOLO_ROOT.glob("*.txt")}
    names = dict(enumerate(load_class_map()["classes"]))

    def dump(fname: str, train: list[str], val: list[str], require: str | None = None):
        if require and require not in have:
            return  # thiếu phần làm nên khác biệt của thí nghiệm -> không sinh yaml gây nhầm
        train = [f"{t}.txt" for t in train if t in have]
        val = [f"{v}.txt" for v in val if v in have]
        if not val:
            return
        cfg = {"path": YOLO_ROOT.as_posix(),
               "train": (train[0] if len(train) == 1 else train) if train else val[0],
               "val": val[0] if len(val) == 1 else val,
               "names": names}
        with open(CONFIG_DIR / fname, "w", encoding="utf-8") as f:
            f.write("# Sinh tự động bởi scripts/make_splits.py. Trên Kaggle/Colab chỉ cần sửa `path`.\n")
            yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)
        print(f"  -> configs/{fname}")

    sim_tr, sim_va = ["shift_train", "vkitti2_train"], ["shift_val", "vkitti2_val"]
    dump("sim.yaml", ["shift_train"], ["shift_val"], require="shift_train")              # E1
    dump("vkitti2.yaml", ["vkitti2_train"], ["vkitti2_val"], require="vkitti2_train")    # E2
    dump("sim_mix.yaml", sim_tr, sim_va)                                                # E3, E4
    dump("sim_mix_fs1.yaml", sim_tr + ["bdd_fewshot_1pct"], sim_va, require="bdd_fewshot_1pct")  # E5
    dump("sim_mix_fs5.yaml", sim_tr + ["bdd_fewshot_5pct"], sim_va, require="bdd_fewshot_5pct")  # E6
    dump("sim_mix_pseudo.yaml", sim_tr + ["bdd_pseudo"], sim_va, require="bdd_pseudo")  # E7
    dump("e1_fs5.yaml", ["shift_train_quarter", "bdd_fewshot_5pct"], ["shift_val_fifth"], require="bdd_fewshot_5pct")  # E1_fs5
    dump("r_fs5.yaml", ["bdd_fewshot_5pct"], ["shift_val_fifth"], require="bdd_fewshot_5pct")  # R_fs5: đối chứng không sim
    dump("e1_fs5_night.yaml", ["shift_train_night", "bdd_fewshot_5pct"], ["shift_val_fifth"], require="shift_train_night")  # E1_fs5_night
    dump("r_fs1.yaml", ["bdd_fewshot_1pct"], ["shift_val_fifth"], require="bdd_fewshot_1pct")  # R_fs1, E1_ft1: 699 ảnh thật
    dump("r_fs1_night.yaml", ["shift_train_night", "bdd_fewshot_1pct"], ["shift_val_fifth"], require="shift_train_night")  # R_fs1_night
    dump("r_day.yaml", ["bdd_fewshot_5pct_day"], ["shift_val_fifth"], require="bdd_fewshot_5pct_day")  # R_day: chỉ ảnh thật ban ngày
    dump("r_day_night.yaml", ["shift_train_night_2k", "bdd_fewshot_5pct_day"], ["shift_val_fifth"], require="shift_train_night_2k")  # R_day_night
    dump("r_day_night_bal.yaml", ["shift_train_night_2k_bal", "bdd_fewshot_5pct_day"], ["shift_val_fifth"], require="shift_train_night_2k_bal")  # R_day_night_bal
    dump("r_day_night_real.yaml", ["shift_night_real", "bdd_fewshot_5pct_day"], ["shift_val_fifth"], require="shift_night_real")  # R_day_night_real
    dump("r_day_night_cut.yaml", ["shift_night_cut", "bdd_fewshot_5pct_day"], ["shift_val_fifth"], require="shift_night_cut")  # R_day_night_cut
    dump("bdd_oracle.yaml", ["bdd_oracle"], ["bdd_val"], require="bdd_oracle")          # E8
    dump("bdd_val.yaml", [], ["bdd_val"])                                               # real-val
    dump("bdd_test.yaml", [], ["bdd_test"])


if __name__ == "__main__":
    from common import start_log

    start_log(__file__)
    main()
