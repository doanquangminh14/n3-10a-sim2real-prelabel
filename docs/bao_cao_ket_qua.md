# Báo cáo kết quả đề tài N3-10A: Sim2Real Pre-label

Cập nhật: 10/12/2026 · Nhánh git `thi-nghiem-anh-that-va-sim-dem` · 17 model

## Tóm tắt

- **Chỉ học ảnh mô phỏng thì không dùng được cho ảnh thật.** Model E1 đạt 73,5 mAP@0.5 trên ảnh mô phỏng nhưng chỉ 17,6 trên ảnh thật, mất 76% điểm. Model gốc chưa train thêm (E0) còn đạt 45,8.
- **Ảnh thật có nhãn là thứ giúp nhiều nhất.** Model chỉ học 3.493 ảnh thật đạt 51,4 (R_fs5, 15 epoch) và 52,6 khi train 40 epoch (R_fs5_e40). R_fs5_e40 là model tốt nhất hiện có.
- **Đã thử 11 cách dùng ảnh mô phỏng, chưa cách nào hơn model chỉ học ảnh thật.** Các cách đã thử gồm trộn chung, học sim trước rồi học ảnh thật (15 và 40 epoch), chỉ lấy sim ban đêm, ít ảnh thật (699 ảnh), cân lại loại vật trong sim, làm ảnh sim giống ảnh thật bằng tay, và đổi kiểu ảnh sim bằng model CUT.
- **Kể cả khi hoàn toàn không có ảnh đêm thật, thêm sim đêm vẫn không giúp.** Model chỉ học ảnh thật ban ngày được 38,7 điểm ban đêm. Thêm 2.000 ảnh sim đêm còn 36,0; làm sim giống ảnh thật bằng tay còn 35,8; đổi kiểu bằng CUT còn 32,4.
- **Train lâu hơn thu hẹp khoảng cách nhưng chưa lật được.** Ở 40 epoch, học sim trước (E1_ft5_e40) được 51,3, kém R_fs5_e40 1,3 điểm (ở 15 epoch kém 2,1). Bù lại nó giữ điểm ảnh mô phỏng cao hơn hẳn (52,1 so với 42,0).
- **Tính theo số khung thì sim gần như không gây hại.** Ở thước đo này, E1_ft5_e40 được 75,8 so với 76,4 của R_fs5_e40. Phần lớn điểm mất nằm ở các lớp hiếm (xe buýt, xe máy, xe đạp).
- **Nguyên nhân chính là ảnh mô phỏng nhìn khác ảnh thật**, không phải do kiểu vẽ khung hay tỉ lệ loại vật (mục 5). Hai cách làm ảnh sim giống thật đã thử đều không giúp.
- **Chưa làm:** đo thời gian gán nhãn trong CVAT.

## 1. Mục tiêu

Dạy model bằng ảnh mô phỏng (có nhãn sẵn, không tốn công gán), rồi cho model vẽ khung trước lên ảnh thật để người gán nhãn chỉ cần sửa. Đề tài đo hai thứ:

1. **Chênh điểm (mAP) giữa ảnh mô phỏng và ảnh thật.** Đã đo.
2. **Thời gian gán nhãn tiết kiệm được.** Chưa đo.

Theo hướng nhóm đã chốt với anh Kiên: so model chỉ dùng ảnh thật với model fine-tune từ model full sim có thêm ảnh thật và ảnh sim theo kịch bản khó, xem ảnh mô phỏng có giúp ở kịch bản đó hay không.

## 2. Dữ liệu và cách làm

| Bộ | Loại | Số ảnh | Dùng để |
|---|---|---:|---|
| SHIFT | Mô phỏng | 25.000 | Train 20.000, chấm điểm 5.000 |
| Virtual KITTI 2 | Mô phỏng | 21.260 | Chấm điểm 2.700 |
| BDD100K | Ảnh thật | 79.863 | Chấm điểm 10.000 ảnh val; train tối đa 3.493 ảnh |

- **Model:** YOLO26s, học sẵn trên COCO (ảnh thật), máy RTX 3050 6 GB.
- **6 lớp:** car, truck, bus, pedestrian, motorcycle, bicycle. Ba bộ dùng chung một bảng ghép lớp (`configs/class_map.yaml`).
- **Chấm điểm trên ảnh thật:** luôn dùng 10.000 ảnh BDD val. Tập này không bao giờ dùng để train hay để chọn model.
- **Kiểm tra trùng ảnh:** không có ảnh train nào nằm trong tập chấm điểm hoặc trong 100 ảnh để riêng cho bài đo thời gian.
- **Cùng một cách train** cho mọi model few-shot: ảnh 960, batch 8, seed 0, 15 epoch, lấy model ở epoch cuối. Chênh lệch giữa các model chỉ đến từ dữ liệu và điểm bắt đầu.
- **Chọn kịch bản ban đêm, không chọn sương mù:** tập chấm điểm BDD chỉ có 13 ảnh sương mù, quá ít để kết luận. Ban đêm có 3.929 ảnh, model gốc yếu rõ ở đây (35,2 so với 49,3 ban ngày), và SHIFT có 5.000 ảnh đêm để train.
- **Sửa nhãn bus của SHIFT:** "bus" trong SHIFT thực ra là xe van nhỏ, nên đã ghép vào car.
- Chi tiết dữ liệu, danh sách ảnh và mã kiểm tra: `docs/du_lieu_dang_dung.md`.

## 3. Các model đã train

| Model | Bắt đầu từ | Ảnh thật BDD | Ảnh mô phỏng SHIFT | Thời gian train |
|---|---|---|---|---:|
| E0 | (không train) | 0 | 0 | 0 |
| E1 | E0 | 0 | 20.000 | 12,2 giờ (25 epoch) |
| **Nhóm 5% ảnh thật** | | | | |
| R_fs5 | E0 | 3.493 | 0 | 1,1 giờ |
| E1_fs5 | E1 | 3.493 | 5.000 (đủ điều kiện) | 2,8 giờ |
| E1_fs5_night | E1 | 3.493 | 5.000 (ban đêm) | 4,1 giờ |
| R_fs5_night | E0 | 3.493 | 5.000 (ban đêm) | 2,9 giờ |
| E1_ft5 | E1 | 3.493 | 0 (chỉ học sim ở bước E1) | bị gián đoạn, không đo được |
| **Nhóm 1% ảnh thật** | | | | |
| R_fs1 | E0 | 699 | 0 | bị gián đoạn, không đo được |
| E1_ft1 | E1 | 699 | 0 (chỉ học sim ở bước E1) | bị gián đoạn, không đo được |
| R_fs1_night | E0 | 699 | 5.000 (ban đêm) | 2,3 giờ |
| **Kịch bản "chưa có ảnh đêm thật"** | | | | |
| R_day | E0 | 1.878 (chỉ ban ngày) | 0 | 0,7 giờ |
| R_day_night | E0 | 1.878 (chỉ ban ngày) | 2.000 (ban đêm) | 1,4 giờ |
| R_day_night_bal | E0 | 1.878 (chỉ ban ngày) | 2.000 (ban đêm, chọn nhiều ô tô) | 1,3 giờ |
| R_day_night_real | E0 | 1.878 (chỉ ban ngày) | 2.000 (ban đêm, làm giống ảnh thật bằng tay) | 1,5 giờ |
| R_day_night_cut | E0 | 1.878 (chỉ ban ngày) | 2.000 (ban đêm, đổi kiểu bằng CUT) | 1,4 giờ (+ CUT ~6,3 giờ) |
| **Train 40 epoch (Kaggle, Tesla T4)** | | | | |
| R_fs5_e40 | E0 | 3.493 | 0 | 1,5 giờ |
| E1_ft5_e40 | E1 | 3.493 | 0 (chỉ học sim ở bước E1) | 1,6 giờ |

- **Fine-tune:** lấy model đã học sẵn rồi train thêm bằng ảnh của mình. Cần ít ảnh và ít thời gian hơn train từ đầu.
- **"_ft" khác "_fs":** E1_ft5 học sim trước (qua E1) rồi chỉ học ảnh thật. E1_fs5 cũng bắt đầu từ E1 nhưng học ảnh thật trộn chung với ảnh sim.
- 699 ảnh của nhóm 1% nằm trong 3.493 ảnh của nhóm 5%. 1.878 ảnh ban ngày cũng được lọc từ 3.493 ảnh đó.
- 2.000 ảnh sim đêm của R_day_night được rải đều trong 5.000 ảnh đêm. R_day_night_bal chọn 2.000 ảnh nhiều ô tô, ít người đi bộ và xe máy, để tỉ lệ loại vật gần BDD hơn (mục 5).
- R_day_night_real và R_day_night_cut dùng đúng 2.000 ảnh đêm của R_day_night, nhãn giữ nguyên, chỉ đổi cách hiển thị ảnh:
  - **_real** (`scripts/make_sim_realistic.py`): thêm lóa đèn, ám màu đèn đường, giảm độ phân giải, mờ, nhiễu, tối góc, nén JPEG; tham số ngẫu nhiên theo từng ảnh.
  - **_cut** (`scripts/cut_prepare.py`, `scripts/cut_apply.py`): train model CUT (Contrastive Unpaired Translation, code gốc của tác giả) 25 epoch để đổi ảnh SHIFT đêm sang kiểu 2.000 ảnh BDD train ban đêm **không nhãn** (lấy từ phần ảnh chưa dùng, không trùng tập chấm). Không dùng nhãn đêm thật nào, đúng kịch bản. Ảnh ra cỡ 960×600.
- R_fs5_e40 và E1_ft5_e40 giống R_fs5 và E1_ft5, chỉ đổi 15 → 40 epoch và tắt dừng sớm. Lần chạy đầu của E1_ft5_e40 bị dừng sớm ở epoch 21 vì luật "20 epoch không tiến bộ" chấm trên ảnh **sim** (điểm sim giảm khi model học ảnh thật); đã tắt luật này và chạy lại, số trong báo cáo là lần chạy lại đủ 40 epoch.

## 4. Kết quả

### 4.1. Điểm trên ảnh thật (thang 0–100)

- **mAP 6 lớp:** mAP@0.5 chia đều cho 6 lớp. Đây là cách tính chuẩn.
- **Theo số khung:** AP@0.5 của từng lớp, có trọng số theo số khung của lớp đó trên ảnh thật. Ô tô chiếm 82% số khung nên nặng nhất. Cách này sát với công gán nhãn hơn.

| Model | mAP 6 lớp | Theo số khung | mAP@0.5:0.95 | Ban ngày | Chạng vạng | **Ban đêm** | Trời mưa | Ảnh mô phỏng |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E0 | 45,8 | 63,7 | 27,2 | 49,3 | 46,9 | 35,2 | 44,5 | 40,1 |
| E1 | 17,6 | 41,6 | 8,2 | 20,9 | 17,5 | 11,0 | 17,8 | 73,5 |
| R_fs5 | 51,4 | 75,4 | 30,4 | 52,9 | **52,4** | 47,0 | 50,3 | 43,6 |
| E1_fs5 | 47,2 | 74,2 | 27,4 | 49,1 | 47,0 | 41,9 | 46,4 | **74,7** |
| E1_fs5_night | 48,2 | 74,3 | 28,0 | 50,0 | 47,4 | 43,0 | 47,4 | 69,6 |
| R_fs5_night | 49,1 | 74,7 | 29,0 | 50,6 | 49,3 | 44,6 | 48,3 | 65,9 |
| E1_ft5 | 49,3 | 75,0 | 29,0 | 50,6 | 50,5 | 45,5 | 49,0 | 55,6 |
| R_fs1 | 42,8 | 71,2 | 24,4 | 45,0 | 42,4 | 36,6 | 41,5 | 37,3 |
| E1_ft1 | 35,5 | 70,1 | 19,0 | 37,2 | 37,2 | 30,5 | 32,4 | 60,4 |
| R_fs1_night | 37,7 | 68,9 | 20,8 | 40,0 | 37,3 | 31,5 | 35,7 | 64,4 |
| R_day | 49,4 | 71,9 | 29,4 | 53,0 | 48,8 | 38,7 | 47,2 | 44,9 |
| R_day_night | 46,9 | 71,1 | 27,5 | 51,0 | 48,0 | 36,0 | 46,9 | 64,1 |
| R_day_night_bal | 46,5 | 70,8 | 27,4 | 50,9 | 47,7 | 34,1 | 46,6 | 58,1 |
| R_day_night_real | 46,7 | 71,3 | 27,6 | 50,9 | 50,6 | 35,8 | 47,8 | 57,6 |
| R_day_night_cut | 45,6 | 70,1 | 27,0 | 50,9 | 45,7 | 32,4 | 45,1 | 58,5 |
| **R_fs5_e40** | **52,6** | **76,4** | **31,1** | **54,2** | 52,0 | **48,2** | **51,6** | 42,0 |
| E1_ft5_e40 | 51,3 | 75,8 | 30,3 | 53,0 | 50,4 | 46,9 | 50,0 | 52,1 |

Số ảnh chấm: ban ngày 5.258, chạng vạng 778, ban đêm 3.929, trời mưa 738. Ảnh mô phỏng là 7.700 ảnh SHIFT val + Virtual KITTI 2 val.

### 4.2. Theo từng lớp trên ảnh thật (AP@0.5)

| Model | car | truck | bus | pedestrian | motorcycle | bicycle |
|---|---:|---:|---:|---:|---:|---:|
| E0 | 66,3 | 39,7 | 40,6 | 57,8 | **34,8** | 35,4 |
| E1 | 45,0 | 7,2 | 0,0 | 35,7 | 9,8 | 7,7 |
| R_fs5 | 79,3 | 49,5 | 46,0 | 62,0 | 31,7 | 39,8 |
| E1_fs5 | 78,3 | 45,9 | 37,6 | 61,7 | 27,8 | 32,1 |
| E1_fs5_night | 78,4 | 46,6 | 40,2 | 61,7 | 27,0 | 35,1 |
| R_fs5_night | 78,7 | 48,8 | 43,7 | 61,6 | 26,0 | 35,6 |
| E1_ft5 | 79,0 | 48,0 | 38,1 | 62,5 | 31,9 | 36,4 |
| R_fs1 | 75,7 | 40,5 | 29,9 | 57,1 | 22,8 | 31,0 |
| E1_ft1 | 75,3 | 30,8 | 4,0 | 57,0 | 22,4 | 23,7 |
| R_fs1_night | 73,6 | 35,5 | 23,7 | 55,7 | 18,2 | 19,6 |
| R_day | 75,3 | 48,0 | 44,5 | 61,7 | 28,6 | 38,3 |
| R_day_night | 74,7 | 45,6 | 41,9 | 60,4 | 23,4 | 35,3 |
| R_day_night_bal | 74,5 | 45,7 | 40,5 | 59,4 | 22,6 | 36,2 |
| R_day_night_real | 75,0 | 46,0 | 41,2 | 59,9 | 24,2 | 34,1 |
| R_day_night_cut | 73,6 | 44,6 | 40,8 | 59,6 | 21,3 | 33,6 |
| **R_fs5_e40** | **80,3** | **50,2** | **46,6** | **62,8** | 34,2 | **41,6** |
| E1_ft5_e40 | 79,7 | 48,5 | 45,1 | **62,8** | 32,7 | 39,1 |

### 4.3. Vẽ khung sẵn cho cùng 100 ảnh thật

100 ảnh lấy ngẫu nhiên từ BDD val (seed 0), tổng cộng 1.176 vật, conf 0,25.

| Model | Vẽ đúng | Thừa hoặc sai, phải xóa/sửa | Bị sót, phải vẽ tay |
|---|---:|---:|---:|
| E0 | 569 | 152 | 607 |
| E1 | 347 | 132 | 829 |
| R_fs5 | 771 | 168 | 405 |
| E1_fs5 | 781 | 175 | 395 |
| E1_fs5_night | 787 | 195 | 389 |
| R_fs5_night | 776 | 164 | 400 |
| E1_ft5 | 779 | 190 | 397 |
| R_fs1 | 729 | 199 | 447 |
| E1_ft1 | 747 | 216 | 429 |
| R_fs1_night | 704 | 166 | 472 |
| R_day | 716 | 192 | 460 |
| R_day_night | 709 | 176 | 467 |
| R_day_night_bal | 717 | 168 | 459 |
| R_day_night_real | 722 | 179 | 454 |
| R_day_night_cut | 698 | 174 | 478 |
| R_fs5_e40 | **807** | 191 | **369** |
| E1_ft5_e40 | **807** | 213 | **369** |

Trên 100 ảnh này, chênh lệch giữa các model cùng nhóm chỉ vài chục vật, nhỏ hơn mức dao động ngẫu nhiên của mẫu 100 ảnh. Kết luận dựa trên bảng 4.1 (10.000 ảnh).

## 5. Vì sao ảnh mô phỏng chưa giúp được: kiểm tra nhãn

Vì 8 cách dùng sim đều kém hơn, đã kiểm tra xem có nguyên nhân chung hay không.

**Kích thước khung gần giống nhau, nên kiểu vẽ khung không phải nguyên nhân.** Chiều cao khung tính khi đưa ảnh về 960 px:

| | Chiều cao trung vị | Khung dưới 16 px | Khung/ảnh | Ảnh không có khung |
|---|---:|---:|---:|---:|
| SHIFT train | 25,5 px | 24% | 6,3 | 7,2% |
| Virtual KITTI 2 train | 27,1 px | 27% | 8,0 | 4,0% |
| BDD train (3.493 ảnh) | 29,8 px | 22% | 11,6 | 0,7% |
| BDD val (10.000 ảnh) | 29,2 px | 22% | 11,8 | 0,8% |

**Tỉ lệ loại vật lệch mạnh** (% số khung):

| | car | truck | bus | pedestrian | motorcycle | bicycle |
|---|---:|---:|---:|---:|---:|---:|
| SHIFT train | 40 | 9,1 | 0 | 43 | 4,8 | 3,2 |
| SHIFT đêm (R_day_night) | 38 | 8,5 | 0 | 45 | 4,9 | 3,4 |
| SHIFT đêm đã cân (R_day_night_bal) | 67 | 9,7 | 0 | 19 | 2,6 | 1,7 |
| Virtual KITTI 2 train | 98,5 | 1,5 | 0 | 0 | 0 | 0 |
| BDD train | 82 | 3,7 | 1,3 | 11 | 0,4 | 1,0 |

**Thử cân lại loại vật không giúp.** R_day_night_bal dùng sim có tỉ lệ gần BDD hơn, nhưng ban đêm được 34,1, còn kém R_day_night (36,0). Mức chênh 1,9 điểm này có thể chỉ do dao động giữa các lần train, nhưng chắc chắn không có cải thiện.

**Phần lớn điểm mất nằm ở các lớp hiếm.** Xe buýt, xe máy, xe đạp chỉ chiếm 2,7% số khung trên ảnh thật nhưng chiếm 3/6 điểm mAP. Ví dụ khi thêm sim đêm (R_day so với R_day_night): car −0,6, pedestrian −1,3, truck −2,4, bus −2,6, bicycle −3,0, motorcycle −5,2.

**Thử làm ảnh sim giống ảnh thật cũng không giúp.** Cùng 2.000 ảnh sim đêm, cùng nhãn:

| Ảnh sim đêm | Ban đêm | Toàn bộ |
|---|---:|---:|
| Không thêm sim (R_day) | **38,7** | **49,4** |
| Ảnh gốc (R_day_night) | 36,0 | 46,9 |
| Làm giống thật bằng tay (R_day_night_real) | 35,8 | 46,7 |
| Đổi kiểu bằng CUT (R_day_night_cut) | 32,4 | 45,6 |

Làm bằng tay gần như không đổi so với ảnh gốc. CUT còn kém hơn 3,6 điểm ban đêm. Xem ảnh mẫu thì CUT giữ đúng vị trí xe và người, màu và đèn giống camera BDD hơn hẳn, nhưng sinh thêm vân nhiễu, vệt sáng lạ trên mặt đường và vài đốm giống vật mà không có nhãn. Có thể model học theo các vết lạ này và bị phạt vì "thấy" vật không có nhãn. Đây mới là một lần chạy CUT, chưa thử chỉnh.

**Kết luận:** nguyên nhân chính là **ảnh mô phỏng nhìn khác ảnh thật**. E1 (chỉ học sim) chỉ tìm được 18% vật thật trên ảnh thật, nghĩa là model không nhận ra vật trên ảnh thật, chứ không phải vẽ khung sai kiểu. Ảnh đêm càng khác: đèn, bóng tối và nhiễu trong SHIFT (CARLA) khác hẳn camera hành trình thật.

## 6. Nhận xét

1. **Khoảng cách mô phỏng – thật rất lớn.** E1 mất 76% điểm khi sang ảnh thật và kém cả model gốc E0.
2. **Ảnh thật có nhãn là thứ giúp nhiều nhất.** Chỉ 3.493 ảnh (5% BDD train) đã đưa model từ 45,8 lên 51,4, và ban đêm từ 35,2 lên 47,0. 699 ảnh (1%) thì chưa đủ: 42,8, còn kém E0.
3. **Mọi cách thêm ảnh mô phỏng đều kém hơn model chỉ học ảnh thật:**
   - với 3.493 ảnh thật: kém 2–4 điểm;
   - với 699 ảnh thật: kém 5–7 điểm. Ít ảnh thật thì sim càng kéo model lệch;
   - kể cả khi hoàn toàn không có ảnh đêm thật: kém 2,7–6,3 điểm ban đêm, kể cả khi đã làm ảnh sim giống thật.
4. **Học sim trước rồi chỉ học ảnh thật (E1_ft5) là cách dùng sim tốt nhất.** Ở 15 epoch nó kém R_fs5 2,1 điểm; ở 40 epoch chỉ kém 1,3 (51,3 so với 52,6), tính theo số khung kém 0,6. Cả hai train lâu đều tăng 1–2 điểm.
5. **Thiếu ảnh đêm thật thì mất khoảng 8 điểm ban đêm** (R_fs5 47,0 so với R_day 38,7). Đây là khoảng trống mà sim cần lấp, nhưng hiện chưa lấp được.
6. **Khi vẽ khung sẵn thì các model có 3.493 ảnh thật gần ngang nhau.** Trên 100 ảnh, chúng vẽ đúng 771–807 trên 1.176 vật, so với 569 của E0. Tức là người gán phải vẽ tay ít hơn khoảng 200–240 vật.
7. **Lớp hiếm vẫn yếu:** xe máy và xe đạp chỉ khoảng 20–40 điểm, và cũng là lớp bị sim kéo xuống nhiều nhất.
8. **Không chọn model và không dừng sớm theo điểm ảnh sim.** Khi model học ảnh thật, điểm sim giảm dần nên "best" theo sim thường là epoch đầu. Lỗi này đã làm E1_ft5_e40 lần đầu dừng ở epoch 21; mọi model trong báo cáo đều chấm bằng epoch cuối.

## 7. Giới hạn

- Mỗi model mới train **một lần** (seed 0). Chênh khoảng 1–2 điểm có thể chỉ là ngẫu nhiên.
- **R_fs1, E1_ft1 và E1_ft5 bị gián đoạn giữa chừng** (máy hết bộ nhớ hoặc tắt máy) rồi train tiếp với số luồng đọc ảnh giảm từ 4 xuống 2 (`--workers 2`). R_fs1 dừng ở epoch 11, E1_ft5 ở epoch cuối. Cách học không đổi nhưng thứ tự ảnh có thể khác, nên kết quả có thể lệch một chút so với chạy liền một mạch. Các model chạy sau đó (R_fs1_night, R_day, R_day_night, R_day_night_bal) dùng 2 luồng từ đầu; các model trước đó dùng 4 luồng.
- 5.000 ảnh đêm chỉ đến từ 100 đoạn video SHIFT, nên cảnh ít đa dạng.
- Mới có SHIFT val nên phải chia bộ này theo chuỗi để vừa train vừa chấm điểm.
- Ảnh mô phỏng không có lớp bus, nên mAP mô phỏng tính trên 5 lớp, còn ảnh thật tính trên 6 lớp.
- Box bicycle của SHIFT bao cả người lái, khác với BDD100K; chưa xử lý.
- Điểm theo từng lớp chỉ có cho toàn bộ 10.000 ảnh, chưa có riêng cho ban đêm.
- R_fs5_e40 và E1_ft5_e40 train trên Kaggle (Tesla T4, 4 luồng đọc ảnh), các model khác train trên RTX 3050. Cùng tham số nhưng khác máy nên so với nhóm 15 epoch chỉ nên xem xu hướng.
- CUT mới train một lần (25 epoch, ảnh cắt 256×256) và bị dừng giữa chừng 2 lần rồi chạy tiếp từ bản lưu.

## 8. Việc tiếp theo

1. **Đo thời gian gán nhãn trong CVAT** trên 100 ảnh để riêng: so vẽ từ đầu với sửa khung model vẽ sẵn (dùng R_fs5). Cần 2 người gán.
2. **Tự gán nhãn (pseudo-label):** cho R_fs5_e40 và E1_ft5_e40 gán nhãn khoảng 10.000 ảnh BDD chưa dùng, giữ box chắc chắn, rồi train model mới trên ảnh thật + ảnh tự gán. So hai "thầy" để xem học sim trước có giúp tạo nhãn tốt hơn không. Train trên Kaggle (`docs/huong_dan_kaggle.md`).
3. **Cải thiện R_fs5_e40 không cần train lại:** chỉnh ngưỡng conf và cỡ ảnh khi dự đoán.
4. **Chạy lại vài model với seed khác** để biết mức dao động thật giữa các lần train.
5. Đã làm xong: train 40 epoch (mục 4), làm ảnh sim giống ảnh thật bằng tay và bằng CUT (mục 5).

## 9. Bằng chứng và file liên quan

- **Notebook có sẵn kết quả:** mỗi model có `notebooks/train_<tên>.ipynb`. Mở bằng VS Code hoặc Google Colab, không cần dữ liệu hay card đồ họa.
  - Đủ nhóm 5%: `notebooks/train_E1_ft5.ipynb` và `notebooks/train_R_fs5_night.ipynb`.
  - Đủ nhóm 1%: `notebooks/train_R_fs1_night.ipynb`.
  - Đủ kịch bản không có ảnh đêm thật: `notebooks/train_R_day_night_cut.ipynb`.
  - Đủ nhóm 40 epoch: `notebooks/train_E1_ft5_e40.ipynb`.
- **Ảnh mẫu CUT trước/sau:** `runs/debug_cut/` (8 ảnh); model CUT nằm ngoài repo ở `D:/tools/cut_runs/sim2bdd_night`.
- **Bảng điểm:** `experiments/results.csv`; báo cáo chấm điểm từng model: `runs/eval/<tên>/report.json`.
- **Log từng lần chạy:** `experiments/logs/`.
- **Cấu hình thí nghiệm:** `configs/experiments/`; danh sách ảnh: `configs/splits/`.
- **Model đã train** nằm trong `runs/` trên máy, không đưa lên git vì quá nặng.

Giấy phép dữ liệu: SHIFT CC BY-NC-SA 4.0; Virtual KITTI 2 CC BY-NC-SA 3.0 (chỉ phi thương mại); BDD100K theo điều khoản của BDD100K.
