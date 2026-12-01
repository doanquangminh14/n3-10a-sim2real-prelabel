# N3-10A · Sim2Real Pre-label

Train detector **chỉ trên ảnh mô phỏng** (SHIFT, Virtual KITTI 2), dùng nó **pre-label ảnh thật** (BDD100K), rồi đo:

1. **Chênh mAP** = mAP sim-val − mAP real-val (baseline E1 → các pilot E4–E7).
2. **Thời gian sửa pre-label** so với **gán nhãn từ đầu** trên CVAT.

Quy trình chi tiết: [QUY_TRINH.md](QUY_TRINH.md).

## Quyết định Bước 0 (đang dùng, sửa ở `configs/class_map.yaml` nếu đội chốt khác)

| Mục | Lựa chọn |
|---|---|
| Đầu ra | Box (detection) |
| Lớp chung | `car, truck, bus, pedestrian, motorcycle, bicycle` |
| VKITTI2 | `Car, Van → car`, `Truck → truck` (không có người, xe máy, xe đạp, bus) |
| BDD100K `rider` | Bỏ khỏi train và đánh giá |
| BDD100K `train, trailer, other vehicle, other person, traffic light, traffic sign` | Bỏ (sim không có) |
| Lọc nhãn (chung cho mọi bộ) | box cao < 1.5% ảnh, rộng < 0.5% ảnh, nằm ngoài khung > 50%, bị che > 85% (khi có thông tin) |

## Cài đặt

```bash
python -m venv .venv
.venv\Scripts\activate                     # Linux/Kaggle: source .venv/bin/activate
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128   # GPU
pip install -r requirements.txt
```

Dữ liệu để **ngoài repo**, mặc định `D:/data` (đổi bằng biến môi trường `SIM2REAL_DATA`):

```
D:/data/
├── shift/      discrete/images/{train,val}/front/{img.zip, det_2d.json}
├── vkitti2/    rgb/SceneXX/...  textgt/SceneXX/...
├── bdd100k/    images/100k/{train,val}/  labels/det_20/det_{train,val}.json
└── yolo/       do các script bên dưới sinh ra
```

## Chạy

```bash
# 1. Tải dữ liệu: xem QUY_TRINH.md mục 1a. Giải nén VKITTI2:
#    tar -xf D:/data/vkitti2/vkitti_2.0.3_rgb.tar -C D:/data/vkitti2/rgb --exclude "*/Camera_1/*"   (chỉ dùng camera 0)
#    tar -xzf D:/data/vkitti2/vkitti_2.0.3_textgt.tar.gz -C D:/data/vkitti2/textgt

# 2. Chuyển sang YOLO (in thống kê giữ/lọc nhãn theo lớp)
python scripts/convert_vkitti2.py --textgt D:/data/vkitti2/textgt --rgb D:/data/vkitti2/rgb
python scripts/convert_shift.py --split val
python scripts/convert_shift.py --split train
python scripts/convert_bdd100k.py --split val
python scripts/convert_bdd100k.py --split train

# 3. Kiểm tra bằng mắt 20–30 ảnh mỗi bộ -> runs/preview/<bộ>/
python scripts/preview_labels.py --dataset vkitti2 -n 30

# 4. Chia tập cố định + sinh configs/*.yaml
python scripts/make_splits.py --shift-from-val   # hiện chỉ có SHIFT val; bỏ cờ khi có SHIFT train

# 5. Thí nghiệm (mỗi lệnh train rồi tự đánh giá 2 miền, ghi experiments/results.csv)
python scripts/train.py E0                     # đối chứng: COCO pretrain, không train
python scripts/train.py E1                     # baseline
python scripts/train.py E4                     # augmentation mạnh
python scripts/train.py E5                     # + 1% ảnh thật
python scripts/pseudo_label.py --model runs/E4_mix_strongaug/weights/best.pt
python scripts/train.py E7                     # self-training
#    Thử pipeline nhanh: python scripts/train.py E1 --epochs 2 --fraction 0.02 --eval-max-images 200

# 6. Pre-label ảnh thật cho CVAT + chia nửa A/B
python scripts/prelabel.py --model runs/<model_tot_nhat>/weights/best.pt --source bdd_timing

# 7. Sau khi gán nhãn trên CVAT, ghi experiments/timing_log.csv (mẫu: timing_log_template.csv)
python scripts/timing_report.py --exports runs/cvat_exports --gt runs/prelabel/bdd_timing/gt_bdd100k.json
```

## Notebook

Mở bằng VS Code / Jupyter, chọn kernel Python của `.venv` (đã đăng ký tên **Python (.venv sim2real)**).
Các notebook chỉ gọi lại code trong `scripts/` (qua `scripts/nb_utils.py`), không có logic riêng.

| Notebook | Xem gì |
|---|---|
| [00_chuan_bi_du_lieu](notebooks/00_chuan_bi_du_lieu.ipynb) | **Nhật ký Bước 1 có bằng chứng**: môi trường, mã băm file gốc, output chuyển đổi, ảnh kiểm tra, chia tập |
| [01_du_lieu](notebooks/01_du_lieu.ipynb) | Số ảnh, số box theo lớp, kích thước box, ngày/đêm/thời tiết, ảnh mẫu kèm nhãn |
| [02_chia_tap](notebooks/02_chia_tap.ipynb) | Kích thước các tập, kiểm tra rò rỉ giữa các tập, cơ cấu lớp |
| [03_train](notebooks/03_train.ipynb) | Chạy một thí nghiệm E0–E8 (có chế độ thử nhanh), đường cong loss / mAP |
| [04_danh_gia](notebooks/04_danh_gia.ipynb) | Bảng kết quả, chênh mAP sim–real, AP theo lớp, theo điều kiện, đường cong fine-tune |
| [05_prelabel](notebooks/05_prelabel.ipynb) | Ảnh đúng / sai / sót, chọn ngưỡng conf theo recall–precision, xuất COCO cho CVAT |
| [06_thoi_gian](notebooks/06_thoi_gian.ipynb) | Thời gian gán từ đầu vs sửa pre-label, tỉ lệ tiết kiệm, chất lượng nhãn cuối |

**Bằng chứng mỗi lần chạy:** mọi script tự ghi `experiments/logs/<ngày-giờ>_<script>.log`
(lệnh, thời điểm, commit git, toàn bộ output kể cả lỗi), dù chạy từ notebook hay terminal.

## Nguồn dữ liệu thực tế đang dùng

| Bộ | Nguồn | Lưu ý |
|---|---|---|
| Virtual KITTI 2 | trang Naver Labs (chính thức) | MD5 khớp; chỉ camera 0 |
| SHIFT | bản chép lại Hugging Face `KevinConnorLee/SHIFT`, `discrete/videos/val/front` | máy chủ chính thức sập ([shift-dev#79](https://github.com/SysCV/shift-dev/issues/79), [#80](https://github.com/SysCV/shift-dev/issues/80)); SHA256 khớp với giá trị HF; ảnh cắt từ video 10 fps, lấy 1/10 khung; chưa có SHIFT train nên chia **SHIFT val theo chuỗi** (400 train / 100 val) |
| BDD100K | `BDD100K.zip` từ Kaggle (chép lại) | nhãn **bản 2018**, không phải Detection 2020 |

Khác biệt định nghĩa nhãn đã thấy: `bicycle` của SHIFT bao cả người lẫn xe, BDD100K tách `bicycle` và `rider`.

## Thí nghiệm

| ID | Cấu hình | Dữ liệu train | Kỹ thuật |
|---|---|---|---|
| E0 | `configs/experiments/E0.yaml` | (không train) | Đối chứng COCO |
| E1 | `E1.yaml` | SHIFT | **Baseline** |
| E2 | `E2.yaml` | VKITTI2 | So sánh nguồn sim |
| E3 | `E3.yaml` | SHIFT + VKITTI2 | Trộn nguồn |
| E4 | `E4.yaml` | như E3 | Augmentation mạnh |
| E5 / E6 | `E5.yaml` / `E6.yaml` | E4 + 1% / 5% BDD train | Fine-tune từ E4 |
| E7 | `E7.yaml` | E4 + pseudo-label BDD | Self-training từ E4 |
| E8 | `E8.yaml` | BDD train, cùng số ảnh với E1 | Mức trần |

Giá trị chung (model `yolo26s.pt`, `imgsz=960`, 50 epoch, seed 0) ở `configs/experiments/_base.yaml`.
Máy RTX 3050 6GB: hạ `batch` xuống 4–8, hoặc train trên Kaggle/Colab (chỉ cần sửa `path` trong `configs/*.yaml`).

`evaluate.py` tự so khớp dự đoán với nhãn theo đúng cách của Ultralytics (mAP@0.5, mAP@0.5:0.95, conf 0.001),
để dùng được cho E0 (ánh xạ lớp COCO), tách real-val theo `timeofday`/`weather`, và đo recall tại ngưỡng pre-label.

## Nguồn và giấy phép dữ liệu

- SHIFT (CVPR 2022) — CC BY-NC-SA 4.0 — https://www.vis.xyz/shift/
- Virtual KITTI 2 — **CC BY-NC-SA 3.0, chỉ dùng phi thương mại** — https://europe.naverlabs.com/research/computer-vision/proxy-virtual-worlds-vkitti-2
- BDD100K (CVPR 2020) — theo điều khoản BDD100K — https://bdd-data.berkeley.edu
