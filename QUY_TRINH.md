# Quy trình thực hiện đề tài N3-10A: Sim2Real Pre-label

> **Đề tài:** Pre-label dữ liệu thật bằng model học từ dữ liệu mô phỏng
> **Khối:** Tạo và tìm dữ liệu · **Chủ đề gốc:** 10 · Sim2Real · **Mức độ:** Nâng cao
> **Dữ liệu:** Virtual KITTI 2 / SHIFT (mô phỏng) + BDD100K (ảnh thật)

---

## 1. Bài toán trong một câu

Train một detector **chỉ trên ảnh mô phỏng có sẵn nhãn**, dùng nó **pre-label ảnh thật**, rồi đo:

| # | Chỉ số chính | Ý nghĩa |
|---|---|---|
| 1 | **Chênh mAP** = mAP trên sim-val − mAP trên real-val | Khoảng cách Sim2Real: model mất bao nhiêu độ chính xác khi chuyển từ ảnh mô phỏng sang ảnh thật |
| 2 | **Thời gian sửa nhãn** so với **gán nhãn từ đầu** | Pre-label có thật sự giúp người gán nhãn nhanh hơn không |

Cả hai chỉ số được đo ở **2 mốc**: **baseline** (cách đơn giản nhất) → **pilot** (sau khi áp dụng kỹ thuật cải thiện).

---

## 2. Toàn cảnh quy trình

```mermaid
flowchart LR
    A[Dữ liệu sim<br/>SHIFT, VKITTI 2] --> B[Chuyển sang YOLO<br/>gộp lớp, lọc nhãn]
    B --> C[Train YOLO26<br/>E1 - E8]
    P[Kỹ thuật pilot<br/>augmentation, fine-tune,<br/>pseudo-label] --> C
    C --> D[Đánh giá<br/>sim-val và real-val]
    D --> M1[[Chỉ số 1:<br/>Chênh mAP]]
    C -->|model tốt nhất| E[Pre-label<br/>ảnh thật]
    E --> F[CVAT<br/>sửa vs gán từ đầu]
    F --> M2[[Chỉ số 2:<br/>Thời gian sửa nhãn]]
```

**Hàng trên** cho chỉ số 1. **Hàng dưới** dùng model tốt nhất để đo chỉ số 2. Các kỹ thuật pilot quay lại bước train.

---

## 3. Kiến thức cần nắm trước khi bắt đầu

### 3.1. Object detection
- Detector nhận một ảnh và trả về danh sách **box**, mỗi box có **lớp** và **điểm tin cậy** (confidence).
- Dùng họ **YOLO** (Ultralytics YOLO26): nhanh, dễ train, có sẵn lệnh train, val, predict.
- Thuật ngữ cần biết: backbone, pretrained weights, fine-tune, epoch, batch size, `imgsz`, augmentation, overfitting.

### 3.2. Cách đo detector
- **IoU**: diện tích giao chia diện tích hợp giữa box dự đoán và box chuẩn. IoU ≥ 0.5 thường được tính là đúng.
- **Precision**: trong các box model vẽ, bao nhiêu phần trăm là đúng.
- **Recall**: trong các vật thật có trong ảnh, model tìm được bao nhiêu phần trăm.
- **AP** của một lớp = diện tích dưới đường precision–recall. **mAP** = trung bình AP các lớp.
  - **mAP@0.5**: ngưỡng IoU 0.5.
  - **mAP@0.5:0.95**: trung bình nhiều ngưỡng IoU, khắt khe hơn.
- Với pre-label, **recall quan trọng hơn precision**: xóa một box sai nhanh hơn nhiều so với vẽ một box bị sót.

### 3.3. Domain shift (Sim2Real)
Model học trên **miền nguồn** (ảnh mô phỏng) rồi chạy trên **miền đích** (ảnh thật) thì kém đi, vì hai miền khác nhau về ánh sáng, texture, nhiễu camera, mật độ vật thể và cách gán nhãn.

Tham khảo: theo bài báo RealDriveSim (arXiv 2506.16319), detector **chỉ train trên SHIFT** đạt khoảng **14.9% mAP@0.5** trên ảnh thật. Khi pretrain bằng SHIFT rồi **fine-tune thêm ảnh thật**, con số này lên khoảng **63.0%**. Baseline của đội gần như chắc chắn sẽ thấp. Đó là điều bình thường, và phần pilot chính là để thu hẹp khoảng cách này.

### 3.4. Các kỹ thuật thu hẹp khoảng cách

| Kỹ thuật | Ý tưởng | Độ khó | Cần ảnh thật có nhãn? |
|---|---|---|---|
| Augmentation mạnh / domain randomization | Biến đổi ảnh sim thật đa dạng (màu, nhiễu, mờ, thời tiết) | Dễ | Không |
| Trộn nhiều nguồn sim | Train trên SHIFT + Virtual KITTI 2 | Dễ | Không |
| Few-shot fine-tune | Fine-tune thêm 1% hoặc 5% ảnh thật có nhãn | Dễ | Có, ít |
| Self-training / pseudo-label | Model tự gán nhãn ảnh thật, giữ box điểm cao, train lại | Trung bình | Không |
| Style transfer | Biến ảnh sim trông giống ảnh thật (CycleGAN, diffusion) | Khó | Không |
| Feature alignment | Ép đặc trưng hai miền giống nhau (DANN, adversarial) | Khó | Không |

**Ưu tiên làm 4 dòng đầu.** Hai dòng cuối chỉ làm nếu còn thời gian.

---

## 4. Công cụ

| Công cụ | Dùng để |
|---|---|
| Python + PyTorch (GPU) | Nền tảng chạy mọi thứ |
| **Ultralytics (YOLO26)** | Train, đánh giá, pre-label |
| **Kaggle / Google Colab** | GPU miễn phí để train (máy cá nhân RTX 3050 6GB chỉ hợp với thử nhanh và pre-label) |
| SHIFT DevKit (GitHub) | Tải từng phần SHIFT, đọc nhãn |
| **FiftyOne** | Xem ảnh cùng nhãn và dự đoán, lọc lỗi, so sánh model |
| pycocotools | Tính mAP chuẩn COCO để đối chiếu |
| Albumentations | Augmentation mạnh (thời tiết, nhiễu, mờ) |
| **CVAT** | Sửa pre-label và gán từ đầu khi đo thời gian |
| TensorBoard / Weights & Biases | Theo dõi loss và mAP khi train |
| Git + GitHub | Quản lý code và cấu hình thí nghiệm |
| Google Sheets / Excel | Bảng tổng hợp kết quả thí nghiệm và thời gian gán nhãn |

---

## 5. Cấu trúc repo đề xuất

```
n3-10a-sim2real/
├── README.md
├── QUY_TRINH.md              ← file này
├── requirements.txt
├── .gitignore                ← bỏ qua data/, runs/, *.pt
├── configs/
│   ├── class_map.yaml        ← bảng ghép lớp chung (MỘT nơi duy nhất)
│   ├── sim.yaml              ← data.yaml cho tập sim-train / sim-val
│   ├── bdd_val.yaml          ← data.yaml cho real-val
│   └── splits/               ← danh sách file của từng tập (cố định cho cả đội)
├── scripts/
│   ├── convert_shift.py      ← SHIFT → YOLO
│   ├── convert_vkitti2.py    ← Virtual KITTI 2 → YOLO
│   ├── convert_bdd100k.py    ← BDD100K → YOLO
│   ├── make_splits.py        ← chia tập theo cảnh/chuỗi
│   ├── preview_labels.py     ← vẽ nhãn lên ảnh để kiểm tra
│   ├── train.py              ← chạy một thí nghiệm theo config
│   ├── evaluate.py           ← đánh giá 2 miền, tính chênh mAP, tách theo điều kiện
│   ├── prelabel.py           ← pre-label ảnh thật, xuất COCO cho CVAT
│   └── timing_report.py      ← tổng hợp thời gian gán nhãn
├── experiments/
│   └── results.csv           ← mỗi dòng một thí nghiệm
├── notebooks/                ← notebook Kaggle/Colab để train
├── data/                     ← KHÔNG đẩy lên git
└── runs/                     ← KHÔNG đẩy lên git (model, log)
```

---

## 6. Các bước thực hiện

### Bước 0: Chốt phạm vi (cả đội)
- [ ] Đầu ra là **box** (detection) hay **mask** (YOLO-seg)?
- [ ] **Bộ lớp chung** giữa sim và real. Đề xuất: `car`, `truck`, `bus`, `pedestrian`, `motorcycle`, `bicycle`.
- [ ] Cách xử lý `rider` của BDD100K (bỏ khỏi đánh giá, hoặc gộp với xe).
- [ ] Hạn nộp, phân công, tài khoản Kaggle/Colab.

> Model học từ mô phỏng **không thể học** các lớp mà dữ liệu mô phỏng không có (Sign, Traffic light, Other vehicle). Chỉ đo mAP trên bộ lớp chung.

### Bước 1: Tải và chuẩn bị dữ liệu

#### 1a. Dữ liệu cần tải

Chỉ cần tải **một phần** mỗi bộ. Lưu tất cả ở ổ D, **ngoài repo**:

```
D:\data\
├── shift\          ← tải val trước để thử, sau đó tải train
├── vkitti2\        ← rgb + textgt
└── bdd100k\        ← 100K Images + Detection 2020 Labels
```

| Bộ dữ liệu | Vai trò | Tải ở đâu | Phần cần tải | Dung lượng |
|---|---|---|---|---|
| **SHIFT** | Sim chính | https://www.vis.xyz/shift/ · DevKit: https://github.com/SysCV/shift-dev | Camera trước, bộ *discrete*, ảnh + nhãn box 2D (`det_2d`) | Chưa rõ, tải `val` trước để ước lượng |
| **Virtual KITTI 2** | Sim phụ | https://europe.naverlabs.com/research/computer-vision/proxy-virtual-worlds-vkitti-2 | `vkitti_2.0.3_rgb.tar` + `vkitti_2.0.3_textgt.tar.gz` | 7.01 GB + 23.3 MB |
| **BDD100K** | Ảnh thật | https://bdd-data.berkeley.edu (phải đăng ký tài khoản) · Toolkit: https://github.com/bdd100k/bdd100k | **100K Images** + **Detection 2020 Labels** | Khoảng 5–6 GB phần ảnh |

**SHIFT**: tải bằng script của DevKit.
```bash
git clone https://github.com/SysCV/shift-dev.git
cd shift-dev
# Thử trước với tập val
python download.py --view "[front]" --group "[img, det_2d]" --split "[val]" --framerate "[images]" --shift "discrete" D:\data\shift
# Pipeline chạy ổn rồi mới tải train
python download.py --view "[front]" --group "[img, det_2d]" --split "[train]" --framerate "[images]" --shift "discrete" D:\data\shift
```
- Tên file theo mẫu `<seq>/<frame>_<group>_<view>.<ext>`, ví dụ `00000000_img_front.jpg`. Nhãn nằm trong `det_2d.json`.
- Nếu làm segmentation thì thêm `det_insseg_2d` vào `--group`.

**Virtual KITTI 2**: tải thủ công 2 file trên trang Naver Labs.
- Không cần các file depth, flow, scene flow (mỗi file 7–30 GB). `vkitti_2.0.3_instanceSegmentation.tar` (166 MB) chỉ cần khi làm segmentation.
- Nhãn box nằm trong `bbox.txt`: `frame, cameraID, trackID, left, right, top, bottom, number_pixels, truncation_ratio, occupancy_ratio, isMoving`. Tên lớp (Car, Van, Truck) lấy từ `info.txt` qua `trackID`.
- Dùng `truncation_ratio` và `occupancy_ratio` để **lọc box bị cắt hoặc bị che quá nhiều**.
- **Không có người đi bộ**: bộ này chỉ giúp các lớp xe.
- Giấy phép CC BY-NC-SA 3.0, chỉ dùng phi thương mại.

**BDD100K**: đăng ký tài khoản, chờ duyệt, rồi tải 2 gói trên.
- Ảnh 720p, chia train / val / test. Dùng **tập val (10.000 ảnh)** để đánh giá, một ít tập train cho few-shot và bài đo thời gian.
- Chuyển nhãn sang COCO bằng toolkit, rồi dùng script của đội chuyển sang YOLO:
  ```bash
  pip install bdd100k
  python -m bdd100k.label.to_coco -m det -i bdd100k/labels/det_20/det_val.json -o bdd100k/jsons/det_val_coco.json
  ```
  (kiểm tra lại tên file nhãn thực tế sau khi giải nén).
- Có bản chép lại (mirror) trên Hugging Face, nhưng **ưu tiên tải từ trang chính thức**. Mirror chỉ dùng khi trang chính thức lỗi, và vẫn phải tuân theo điều khoản gốc.

**Thứ tự tải đề xuất**
1. **BDD100K** trước: phải chờ duyệt tài khoản, và tập val là thước đo cho mọi thí nghiệm.
2. **SHIFT val**: để viết và thử script chuyển đổi.
3. **Virtual KITTI 2** (rgb + textgt).
4. **SHIFT train**: sau khi pipeline chạy ổn.

> Model YOLO26 pretrain **không cần tải tay**: Ultralytics tự tải khi chạy lệnh train.

#### 1b. Chuẩn bị dữ liệu

| Bộ dữ liệu | Vai trò | Phần dùng |
|---|---|---|
| SHIFT | Sim chính | Bắt đầu 10–20 nghìn ảnh, đủ ngày/đêm/mưa/sương |
| Virtual KITTI 2 | Sim phụ | 5 cảnh, chỉ các lớp xe |
| BDD100K | Ảnh thật | Tập val để đánh giá; một ít tập train cho few-shot; thuộc tính `timeofday`, `weather` |

1. Ghi **bảng ghép lớp** vào `configs/class_map.yaml`, ví dụ `van → car`, `motor → motorcycle`.
2. Viết 3 script **chuyển sang YOLO**: mỗi ảnh một file `.txt`, mỗi dòng `lớp x_tâm y_tâm rộng cao` (chuẩn hóa 0–1).
3. **Lọc nhãn không hợp lệ**: box quá nhỏ, box của vật bị che hoàn toàn, box nằm ngoài ảnh. Áp **cùng quy tắc** cho sim và real.
4. **Kiểm tra bằng mắt** 20–30 ảnh mỗi bộ. Sai ở bước này làm hỏng mọi con số về sau.
5. **Chia tập cố định**:
   - `sim-train` / `sim-val`: chia **theo cảnh hoặc chuỗi**, không chia ngẫu nhiên từng frame.
   - `real-val`: BDD100K val, không bao giờ dùng để train.
   - `real-test` (tùy chọn): chỉ chạy một lần cuối để báo cáo.
   - `real-fewshot`: một ít ảnh BDD100K train cho thí nghiệm 1% và 5%.
   - `real-timing`: 50–100 ảnh BDD100K dành riêng cho bài đo thời gian.

### Bước 2: Baseline
```bash
# Train chỉ trên sim
yolo detect train data=configs/sim.yaml model=yolo26s.pt imgsz=960 epochs=50 batch=16 seed=0 project=runs name=E1_shift

# Đánh giá trên 2 miền bằng cùng một model
yolo detect val model=runs/E1_shift/weights/best.pt data=configs/sim.yaml     imgsz=960 split=val
yolo detect val model=runs/E1_shift/weights/best.pt data=configs/bdd_val.yaml imgsz=960
```

> **Chú ý:** `yolo26s.pt` đã pretrain trên COCO (ảnh thật). Khi báo cáo phải nói rõ điều này và luôn chạy kèm thí nghiệm đối chứng **E0**. Nếu còn thời gian, chạy thêm bản khởi tạo từ `yolo26s.yaml` (không pretrain) để có con số Sim2Real thuần.

### Bước 3: Pilot
Giữ nguyên model, `imgsz`, số epoch và seed. Mỗi lần chỉ đổi **một** yếu tố.

| ID | Dữ liệu train | Kỹ thuật | Vai trò |
|---|---|---|---|
| E0 | Không train thêm (YOLO26 pretrain COCO) | — | Đối chứng |
| E1 | SHIFT | Mặc định | **Baseline** |
| E2 | Virtual KITTI 2 | Mặc định | So sánh hai nguồn sim |
| E3 | SHIFT + Virtual KITTI 2 | Mặc định | Trộn nguồn |
| E4 | Như E3 | Augmentation mạnh | Pilot 1 |
| E5 | E4 + 1% ảnh thật | Fine-tune | Pilot 2 |
| E6 | E4 + 5% ảnh thật | Fine-tune | Pilot 2 |
| E7 | E4 + pseudo-label trên BDD100K | Self-training | Pilot 3 |
| E8 | Ảnh thật BDD100K, cùng số lượng với E1 | Mặc định | Mức trần (oracle) |

Mỗi thí nghiệm ghi một dòng vào `experiments/results.csv`: mAP@0.5 và mAP@0.5:0.95 trên sim-val và real-val, chênh lệch, AP từng lớp, mAP ảnh ngày và ảnh đêm.

### Bước 4: Pre-label ảnh thật
```bash
yolo detect predict model=runs/<model_tot_nhat>/weights/best.pt source=data/real_timing/ conf=0.25 save_txt=True save_conf=True
```
Chuyển kết quả sang COCO rồi **Upload annotations** vào CVAT (đã có script tương tự từ phần SAM 3).

### Bước 5: Đo thời gian sửa nhãn
1. Chia tập `real-timing` làm hai nửa **A** và **B**.
2. Người 1: **gán từ đầu** nửa A, **sửa pre-label** nửa B. Người 2: làm ngược lại.
3. **Xen kẽ thứ tự** (người 1 gán từ đầu trước, người 2 sửa pre-label trước) để loại bỏ hiệu ứng quen tay.
4. Cùng guideline, cùng lớp, cùng quy tắc vật nhỏ cho cả hai cách.
5. Ghi cho mỗi ảnh: **số giây**, **số box thêm / xóa / sửa**.
6. So nhãn của người làm với **nhãn chuẩn BDD100K** để chắc rằng sửa pre-label không làm chất lượng kém đi.

### Bước 6: Tổng hợp và báo cáo
- Bảng kết quả E0–E8 và **chênh mAP baseline → pilot**.
- Biểu đồ AP theo lớp (sim so với real) và mAP theo điều kiện (ngày/đêm, thời tiết).
- Đường cong **số ảnh thật dùng để fine-tune → mAP** (E4, E5, E6, E8).
- Thời gian trung bình mỗi ảnh: **gán từ đầu** so với **sửa pre-label**, và **tỉ lệ tiết kiệm** = 1 − thời gian sửa / thời gian gán từ đầu.
- Vài ảnh minh họa: model đúng, model sai, và các lỗi điển hình do domain shift.

---

## 7. Bảng chỉ số cần báo cáo

| Chỉ số | Cách tính | Đo ở đâu |
|---|---|---|
| mAP sim-val | `yolo val` trên sim-val | Mọi thí nghiệm |
| mAP real-val | `yolo val` trên BDD100K val | Mọi thí nghiệm |
| **Chênh mAP** | mAP sim-val − mAP real-val (số tuyệt đối và % mất đi) | Baseline so với pilot |
| AP từng lớp | Kết quả `yolo val` | Mọi thí nghiệm |
| mAP theo điều kiện | Tách BDD100K val theo `timeofday`, `weather` | Baseline và pilot tốt nhất |
| Recall tại ngưỡng pre-label | Recall trên real-val với `conf` dùng thật | Model dùng để pre-label |
| **Thời gian mỗi ảnh** | Giây/ảnh: gán từ đầu và sửa pre-label | Tập real-timing |
| Tỉ lệ tiết kiệm | 1 − thời gian sửa / thời gian gán từ đầu | Tập real-timing |
| Số thao tác mỗi ảnh | Box thêm, xóa, sửa | Tập real-timing |
| Chất lượng nhãn cuối | mAP của nhãn người làm so với nhãn chuẩn | Tập real-timing |

> Đề tài không ghi mức cụ thể. Đội tự đặt mục tiêu (ví dụ pilot thu hẹp chênh mAP rõ rệt so với baseline, sửa pre-label nhanh hơn gán từ đầu ≥ 30%), và hỏi lại ban tổ chức nếu có tiêu chí chính thức.

---

## 8. Rủi ro thường gặp

| Rủi ro | Cách tránh |
|---|---|
| Định nghĩa nhãn khác nhau giữa sim và real | Xem kỹ vài chục ảnh mỗi bộ, ghi bảng quy ước, áp cùng bộ lọc |
| Sim có box của vật bị che hoàn toàn hoặc quá nhỏ | Lọc theo kích thước và độ nhìn thấy trước khi train |
| Chia sim-train/sim-val ngẫu nhiên từng frame | Chia theo cảnh hoặc chuỗi |
| Dùng real-val để chọn tham số quá nhiều lần | Giữ riêng real-test, chỉ chạy một lần cuối |
| Lớp hiếm (bus, truck, motorcycle) cho AP dao động | Báo cáo số vật mỗi lớp, chạy lặp vài seed nếu kịp |
| Kích thước ảnh khác nhau giữa các bộ | Dùng cùng `imgsz` khi train và đánh giá |
| Người gán nhãn quen tay dần | Xen kẽ thứ tự và đổi nửa ảnh giữa các người |
| Pretrain COCO đã thấy ảnh thật | Nói rõ trong báo cáo, luôn kèm E0 |
| Hết giờ GPU miễn phí | Thử với dữ liệu nhỏ trước, ưu tiên E0, E1, E4, E5 |

---

## 9. Checklist nộp bài

- [ ] Bảng kết quả E0–E8 (ít nhất E0, E1 và một pilot).
- [ ] Chênh mAP baseline → pilot, kèm AP từng lớp.
- [ ] Kết quả đo thời gian: gán từ đầu so với sửa pre-label, tỉ lệ tiết kiệm.
- [ ] Code chuyển dữ liệu, train, đánh giá, pre-label (chạy lại được).
- [ ] Bảng ghép lớp và danh sách file của các tập.
- [ ] Ảnh minh họa và phần phân tích lỗi.
- [ ] Ghi rõ nguồn và giấy phép dữ liệu (Virtual KITTI 2: CC BY-NC-SA 3.0, chỉ dùng phi thương mại).

---

## 10. Mở rộng sau khi đạt chuẩn

**Tích hợp vào quy trình gán nhãn**
- Bọc model thành **CVAT auto-annotation function** (CVAT SDK): một lệnh `cvat-cli` tự pre-label cả task.
- **CVAT agent**: model hiện trong AI Tools cho cả đội dùng (cần kiểm tra bản CVAT local có hỗ trợ không).
- **Box → mask bằng SAM 3** để đáp ứng guideline YOLO-seg.
- Bổ sung các lớp sim không có (Sign, Traffic light) bằng **YOLOE / SAM 3** (prompt chữ).
- **Active learning**: ưu tiên cho người sửa các ảnh model kém chắc chắn nhất, rồi dùng nhãn đã sửa để fine-tune lại model.

**Mở rộng nghiên cứu**
- Domain adaptation nâng cao: Mean Teacher, feature alignment, style transfer bằng diffusion.
- Tự sinh dữ liệu mô phỏng giao thông Việt Nam bằng **CARLA** (nhiều xe máy, nhãn tự động).
- Thêm **video thi bằng lái (mô phỏng tình huống)** làm **miền đánh giá phụ**: gán tay 100–200 frame để đo model trên "mô phỏng kiểu Việt Nam". Video không có nhãn và có bản quyền riêng, nên chỉ dùng để đánh giá hoặc làm dữ liệu không nhãn, không phát hành lại.
- Mở sang tracking (chuỗi frame) hoặc 3D/LiDAR (SHIFT có box 3D).

---

## Nguồn tham khảo

**Dữ liệu và công cụ tải**
- SHIFT: https://www.vis.xyz/shift/ · DevKit: https://github.com/SysCV/shift-dev
- Virtual KITTI 2: https://europe.naverlabs.com/research/computer-vision/proxy-virtual-worlds-vkitti-2
- BDD100K: https://bdd-data.berkeley.edu · Toolkit: https://github.com/bdd100k/bdd100k
- Hướng dẫn chuẩn bị BDD100K: https://github.com/SysCV/bdd100k-models/blob/main/doc/PREPARE_DATASET.md
- Ultralytics YOLO: https://docs.ultralytics.com/

**Bài báo cần trích dẫn**
- SHIFT (CVPR 2022): https://arxiv.org/abs/2206.08367
- Virtual KITTI 2: https://arxiv.org/abs/2001.10773
- BDD100K (CVPR 2020): https://arxiv.org/abs/1805.04687
- RealDriveSim (số liệu Sim2Real tham khảo): https://arxiv.org/abs/2506.16319
