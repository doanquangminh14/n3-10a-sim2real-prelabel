# Dữ liệu đang dùng trong đề tài N3-10A

Cập nhật: 10/12/2026. Mục đích: để cả nhóm kiểm tra mình có **cùng một bộ dữ liệu**, cùng cách xử lý và cùng cách chia tập. Nếu khác ở bất kỳ mục nào bên dưới thì kết quả sẽ không so được với nhau.

## 1. Ba bộ dữ liệu gốc

| Bộ | Loại | Bản đang dùng | File đã tải | Ảnh lấy ra |
|---|---|---|---|---|
| **SHIFT** | Mô phỏng | Discrete, camera **front**, **chỉ tập val**. Bản 10 khung hình/giây chép lại trên Hugging Face (máy chủ chính thức bị sập) | `discrete/videos/val/front/`: `det_2d.json`, `img.tar` (9,6 GB), `seq.csv` | **25.000 ảnh**, 500 đoạn video × 50 ảnh, lấy 1 trên 10 khung hình, tức tương đương 1 khung/giây |
| **Virtual KITTI 2** | Mô phỏng | **2.0.3**, chỉ **Camera_0** (camera trái) | `vkitti_2.0.3_rgb.tar`, `vkitti_2.0.3_textgt.tar.gz` | **21.260 ảnh**: 5 cảnh (Scene01, 02, 06, 18, 20) × 10 biến thể × 2.126 khung |
| **BDD100K** | Ảnh thật | Ảnh 100k, **nhãn bản 2018** (`bdd100k_labels_images_train.json`, `bdd100k_labels_images_val.json`), **không phải** nhãn Detection 2020 (`det_20`) | `images/100k/train`, `images/100k/val` + 2 file nhãn JSON | **69.863 ảnh train**, **10.000 ảnh val** |

Lưu ý:
- **SHIFT:** nhóm chưa có tập train chính thức, nên đang **tự chia tập val thành train và chấm điểm theo đoạn video**. Nếu ai dùng SHIFT train chính thức hoặc bản 1 khung/giây chính thức thì sẽ khác.
- **Virtual KITTI 2:** 10 biến thể gồm `clone`, `fog`, `morning`, `overcast`, `rain`, `sunset`, `15-deg-left`, `15-deg-right`, `30-deg-left`, `30-deg-right`.
- **BDD100K:** nhãn bản 2018 dùng tên lớp cũ (`person`, `bike`, `motor`). Code đã tự đổi sang tên mới.

## 2. Sáu lớp chung và cách ghép lớp

Thứ tự lớp (số lớp trong file nhãn YOLO): `0 car`, `1 truck`, `2 bus`, `3 pedestrian`, `4 motorcycle`, `5 bicycle`.

| Lớp gốc | SHIFT | Virtual KITTI 2 | BDD100K |
|---|---|---|---|
| car | car | Car, **Van** → car | car |
| truck | truck | Truck | truck |
| bus | **bus → car** (xem dưới) | không có | bus |
| pedestrian | pedestrian | không có | pedestrian, person |
| motorcycle | motorcycle | không có | motorcycle, motor |
| bicycle | bicycle | không có | bicycle, bike |
| Bỏ khỏi train và chấm điểm | | | rider (đếm riêng), train, trailer, other vehicle, other person, traffic light, traffic sign |

- **Bus của SHIFT được ghép vào car,** vì "bus" trong SHIFT thực ra là xe van nhỏ (VW T2), mà BDD100K gán xe van là car. Vì vậy ảnh mô phỏng không có lớp bus.
- Toàn bộ quy tắc nằm trong một file: `configs/class_map.yaml`.

## 3. Bộ lọc nhãn (dùng chung cho cả 3 bộ)

| Quy tắc | Giá trị |
|---|---|
| Bỏ box thấp hơn | 1,5% chiều cao ảnh |
| Bỏ box hẹp hơn | 0,5% chiều rộng ảnh |
| Bỏ box bị cắt ở mép ảnh, phần còn lại dưới | 50% diện tích |
| Bỏ box bị che, phần nhìn thấy dưới (chỉ Virtual KITTI 2 có thông tin này) | 15% |

Kích thước ảnh: SHIFT 1280×800, Virtual KITTI 2 1242×375, BDD100K 1280×720.

## 4. Số box sau khi chuyển đổi và lọc

| Bộ | car | truck | bus | pedestrian | motorcycle | bicycle | Bị lọc vì quá nhỏ |
|---|---:|---:|---:|---:|---:|---:|---:|
| SHIFT (25.000 ảnh) | 61.625 | 13.911 | 0 | 64.745 | 7.354 | 5.002 | 58.629 |
| Virtual KITTI 2 (21.260 ảnh) | 151.764 | 3.019 | 0 | 0 | 0 | 0 | 28.374 (+ 51.564 bị che, 30.314 bị cắt) |
| BDD100K val (10.000 ảnh) | 97.584 | 4.201 | 1.589 | 13.059 | 443 | 999 | 5.194 |
| BDD100K train (69.863 ảnh) | 678.359 | 29.716 | 11.558 | 89.989 | 2.956 | 7.165 | 36.672 |

Số box trong các danh sách hay dùng:

| Danh sách | Tổng box | car | truck | bus | pedestrian | motorcycle | bicycle |
|---|---:|---:|---:|---:|---:|---:|---:|
| `shift_train` | 125.018 | 49.942 | 11.319 | 0 | 53.843 | 5.942 | 3.972 |
| `shift_val` | 27.619 | 11.683 | 2.592 | 0 | 10.902 | 1.412 | 1.030 |
| `shift_train_night` | 29.444 | 11.220 | 2.516 | 0 | 13.291 | 1.422 | 995 |
| `shift_train_night_2k` | 11.793 | 4.520 | 999 | 0 | 5.298 | 575 | 401 |
| `shift_train_night_2k_bal` | 8.585 | 5.714 | 834 | 0 | 1.667 | 227 | 143 |
| `vkitti2_val` | 6.251 | 5.426 | 825 | 0 | 0 | 0 | 0 |
| `bdd_val` | 117.875 | 97.584 | 4.201 | 1.589 | 13.059 | 443 | 999 |
| `bdd_fewshot_5pct` | 40.632 | 33.369 | 1.507 | 543 | 4.650 | 156 | 407 |
| `bdd_fewshot_1pct` | 8.009 | 6.700 | 303 | 88 | 822 | 25 | 71 |
| `bdd_fewshot_5pct_day` | 24.476 | 19.059 | 1.128 | 395 | 3.461 | 115 | 318 |

Nếu bạn chuyển đổi xong mà ra số ảnh hoặc số box khác bảng này, nghĩa là dữ liệu hoặc cách xử lý đang khác.

## 5. Cách chia tập

Mọi danh sách ảnh nằm trong `configs/splits/*.txt`, mỗi dòng một ảnh, đã đưa lên git. **Nên dùng thẳng các file này, không tự chia lại.**

| Danh sách | Số ảnh | Lấy từ | Dùng để | Mã kiểm tra |
|---|---:|---|---|---|
| `shift_train` | 20.000 | SHIFT, 400 đoạn video | Train E1 | `32004c1105e8` |
| `shift_val` | 5.000 | SHIFT, 100 đoạn video **khác** | Chấm điểm ảnh mô phỏng | `ff4e284dd0a8` |
| `shift_train_quarter` | 5.000 | 1/4 khung của mọi đoạn trong `shift_train` | Train E1_fs5 | `89fb4fa48c2f` |
| `shift_train_night` | 5.000 | Mọi ảnh ban đêm trong `shift_train` (100 đoạn) | Train các model `_night` | `26caa7c010d9` |
| `shift_train_night_2k` | 2.000 | Rải đều trong `shift_train_night` | Train R_day_night | `2d2f4b35d108` |
| `shift_train_night_2k_bal` | 2.000 | Ảnh nhiều ô tô, ít người đi bộ/xe máy trong `shift_train_night` (xem dưới) | Train R_day_night_bal | `8e39d238451c` |
| `shift_night_real` | 2.000 | Đúng 2.000 ảnh của `shift_train_night_2k`, làm giống ảnh thật bằng tay (xem dưới) | Train R_day_night_real | `d9146022653a` |
| `shift_night_cut` | 2.000 | Đúng 2.000 ảnh của `shift_train_night_2k`, đổi kiểu bằng CUT (xem dưới) | Train R_day_night_cut | `fac334cc57c2` |
| `shift_val_fifth` | 1.000 | 1/5 của `shift_val` | Chỉ để theo dõi khi train | `b1dd703252ed` |
| `vkitti2_train` | 18.560 | Virtual KITTI 2, trừ Scene06 | Chưa dùng | `cbc296f60344` |
| `vkitti2_val` | 2.700 | Virtual KITTI 2, Scene06 | Chấm điểm ảnh mô phỏng | `e8fe5dca7657` |
| `bdd_val` | 10.000 | Toàn bộ BDD100K val | **Chấm điểm ảnh thật. Không bao giờ dùng để train** | `1e5d79137389` |
| `bdd_fewshot_5pct` | 3.493 | BDD100K train, chọn ngẫu nhiên | Ảnh thật để fine-tune | `86933e477456` |
| `bdd_fewshot_1pct` | 699 | Nằm trong `bdd_fewshot_5pct` | Ảnh thật để fine-tune | `c1f46bc9c12b` |
| `bdd_fewshot_5pct_day` | 1.878 | Chỉ ảnh ban ngày trong `bdd_fewshot_5pct` | Kịch bản "chưa có ảnh đêm thật" (R_day...) | `1f97941cea3f` |
| `bdd_timing` | 100 | BDD100K train | Để riêng cho bài đo thời gian gán nhãn | `1d4b6a3f09e8` |

- **Chấm điểm ảnh mô phỏng** = `shift_val` + `vkitti2_val` = 7.700 ảnh.
- **Chấm điểm ảnh thật** = `bdd_val` = 10.000 ảnh. Tập này còn được tách theo thời điểm và thời tiết, ví dụ `bdd_val_timeofday_night` có 3.929 ảnh.
- **Không có ảnh trùng** giữa các tập train và các tập chấm điểm, `bdd_timing`. Đã kiểm tra bằng code.
- **`shift_train_night_2k_bal`** chọn như sau: mỗi ảnh đêm được chấm điểm = số ô tô − số người đi bộ − số xe tải − 3 × (số xe máy + số xe đạp); bỏ ảnh không có ô tô; lấy 2.000 ảnh điểm cao nhất (hàm `pick_car_heavy` trong `scripts/make_splits.py`). Mục đích là tỉ lệ loại vật gần BDD hơn: ô tô 67% thay vì 38%, người đi bộ 19% thay vì 45%.
- **`shift_night_real`** và **`shift_night_cut`** là ảnh mới sinh ra từ `shift_train_night_2k`, nhãn chép nguyên (toạ độ tương đối nên đổi cỡ ảnh không lệch box), số box giống hệt `shift_train_night_2k`. Hai bộ này phải tạo trên máy trước khi chạy `make_splits.py`:
  - `python scripts/make_sim_realistic.py` → `D:/data/yolo/shift_night_real` (lóa, ám màu, giảm phân giải, mờ, nhiễu, tối góc, JPEG; seed 0).
  - `python scripts/cut_prepare.py` (A = 2.000 ảnh SHIFT đêm, B = 2.000 ảnh BDD train ban đêm lấy từ `bdd_pseudo_pool`, không dùng nhãn), train CUT bằng code gốc `taesungp/contrastive-unpaired-translation` (25 epoch, cắt 256, ảnh co về rộng 960), rồi `python scripts/cut_apply.py` → `D:/data/yolo/shift_night_cut` (ảnh 960×600).
  - Gói Kaggle `sim2real-yolo-full` hiện **chưa có** hai bộ này.
- Chia với **seed 0**. Chạy lại `python scripts/make_splits.py --shift-from-val` luôn ra đúng các danh sách trên (cờ `--shift-from-val` là bắt buộc).

### Cách kiểm tra danh sách có giống không

Mã kiểm tra là 12 ký tự đầu của MD5, tính trên danh sách **đã sắp xếp**, bỏ qua kiểu xuống dòng (Windows hay Linux đều ra cùng mã). Ở thư mục gốc của repo, chạy bằng Python:

```python
import hashlib, pathlib
for n in ["shift_train", "shift_val", "shift_train_quarter", "shift_train_night", "shift_val_fifth",
          "vkitti2_train", "vkitti2_val", "bdd_val", "bdd_fewshot_5pct", "bdd_fewshot_1pct", "bdd_timing",
          "shift_train_night_2k", "shift_train_night_2k_bal", "bdd_fewshot_5pct_day",
          "shift_night_real", "shift_night_cut"]:
    lines = sorted(l for l in pathlib.Path(f"configs/splits/{n}.txt").read_text().splitlines() if l.strip())
    print(n, len(lines), hashlib.md5(("\n".join(lines) + "\n").encode()).hexdigest()[:12])
```

Ra đúng số ảnh và đúng mã như bảng trên là giống nhau.

## 6. Thư mục trên máy

```
D:/data/                      (đổi bằng biến môi trường SIM2REAL_DATA)
  shift/discrete/videos/val/front/   det_2d.json, img.tar, seq.csv
  vkitti2/rgb, vkitti2/textgt        giải nén từ 2 file 2.0.3
  bdd100k/images/100k/{train,val}
  bdd100k/labels/bdd100k_labels_images_{train,val}.json
  yolo/                       dữ liệu đã chuyển sang dạng YOLO + các danh sách *.txt
```

Lệnh chuyển đổi đã chạy (theo log trong `experiments/logs/`):

```bash
python scripts/convert_shift.py --split val
python scripts/convert_vkitti2.py --textgt D:/data/vkitti2/textgt --rgb D:/data/vkitti2/rgb
python scripts/convert_bdd100k.py --split val
python scripts/convert_bdd100k.py --split train
python scripts/make_splits.py --shift-from-val
```

## 7. Giấy phép

- SHIFT: CC BY-NC-SA 4.0.
- Virtual KITTI 2: CC BY-NC-SA 3.0, chỉ dùng phi thương mại.
- BDD100K: theo điều khoản của BDD100K.
