# Tổng hợp kết quả đề tài N3-10A: Sim2Real Pre-label

Cập nhật: 07/12/2026

**Kết luận chính:** chỉ học ảnh mô phỏng là chưa đủ. Model mất khoảng 76% điểm khi sang ảnh thật, và còn kém model gốc.

## 1. Mục tiêu

Dạy model bằng ảnh mô phỏng (có nhãn sẵn), rồi cho model vẽ khung trước lên ảnh thật để người gán nhãn chỉ cần sửa. Đề tài đo hai chỉ số:

1. **Chênh mAP** giữa ảnh mô phỏng và ảnh thật: đã đo.
2. **Thời gian gán nhãn tiết kiệm được**: chưa đo.

## 2. Dữ liệu: 126.123 ảnh, 6 lớp chung

| Bộ | Loại | Số ảnh | Đã dùng để |
|---|---|---:|---|
| SHIFT (val) | Mô phỏng | 25.000 | Train 20.000, chấm điểm 5.000 |
| Virtual KITTI 2 | Mô phỏng | 21.260 | Chấm điểm 2.700, chưa dùng để train |
| BDD100K | Ảnh thật | 79.863 | Chấm điểm 10.000, chưa dùng để train |

- 6 lớp: car, truck, bus, pedestrian, motorcycle, bicycle.
- Ba bộ dùng chung một bảng ghép lớp và một bộ lọc nhãn (`configs/class_map.yaml`).
- Không có ảnh nào trùng giữa train và tập chấm điểm.

## 3. Sửa lỗi nhãn bus của SHIFT

"Bus" trong SHIFT thực ra là xe van nhỏ. Cho model gốc nhận diện 140 box bus: 50% được nhận là car, 32% không phát hiện được, 10% là bus, 8% là truck.

Đã ghép bus của SHIFT vào car. Điểm E0 trên ảnh mô phỏng tăng từ 33,8 lên 40,1.

## 4. Kết quả chính

- **E0:** YOLO26s gốc, đã học sẵn trên COCO (ảnh thật), không train thêm.
- **E1:** YOLO26s train thêm trên 20.000 ảnh SHIFT, 25 epoch, ảnh 960, batch 8, khoảng 12 giờ trên RTX 3050 6 GB.

| | E0 | E1 |
|---|---:|---:|
| mAP@0.5, ảnh mô phỏng (7.700 ảnh) | 40,1 | **73,5** |
| mAP@0.5, ảnh thật (10.000 ảnh) | **45,8** | 17,6 |
| Chênh mAP@0.5 (mô phỏng − thật) | −5,7 | **+56,0** |
| mAP@0.5:0.95, ảnh mô phỏng | 23,7 | 54,4 |
| mAP@0.5:0.95, ảnh thật | 27,2 | 8,2 |
| Chênh mAP@0.5:0.95 | −3,5 | +46,3 |
| Recall trên ảnh thật (conf 0,25) | 52,6% | 33,0% |
| Precision trên ảnh thật (conf 0,25) | 76,5% | 71,7% |

Các số chênh tính từ giá trị chưa làm tròn, nên có thể lệch 0,1 so với phép trừ trên bảng.

### Ảnh thật theo thời điểm chụp (mAP@0.5)

| | Ban ngày | Rạng sáng / chạng vạng | Ban đêm |
|---|---:|---:|---:|
| E0 | 49,3 | 46,9 | 35,2 |
| E1 | 20,9 | 17,5 | 11,0 |

### Theo từng lớp (AP@0.5)

| | car | truck | bus | pedestrian | motorcycle | bicycle |
|---|---:|---:|---:|---:|---:|---:|
| E0, ảnh thật | 66,3 | 39,7 | 40,6 | 57,8 | 34,8 | 35,4 |
| E1, ảnh thật | 45,0 | 7,2 | 0 | 35,7 | 9,8 | 7,7 |
| E1, ảnh mô phỏng | 86,8 | 72,6 | – | 77,2 | 66,2 | 65,0 |

## 5. Pre-label thử trên 100 ảnh thật

100 ảnh lấy ngẫu nhiên từ BDD val, tổng cộng 1.176 vật, conf 0,25.

| | E0 | E1 |
|---|---:|---:|
| Box model vẽ sẵn | 721 | 479 |
| Đúng, giữ nguyên | **569** | 347 |
| Thừa hoặc sai, phải xóa/sửa | 152 | 132 |
| Bị sót, phải vẽ tay | **607** | 829 |
| Recall | **48,4%** | 29,5% |
| Precision | **78,9%** | 72,4% |

## 6. Nhận xét

- E1 học được ảnh mô phỏng (40,1 → 73,5) nhưng kém đi trên ảnh thật (45,8 → 17,6). Nguyên nhân có thể là model quen với kiểu ảnh mô phỏng; chưa kiểm chứng riêng.
- Hiện nên dùng E0 để pre-label, vì nó vẽ sẵn đúng nhiều vật hơn.
- Ban đêm là điểm yếu của cả hai model.
- Phải kiểm tra định nghĩa nhãn trước khi train, như trường hợp bus của SHIFT.

## 7. Giới hạn của số liệu

- Ảnh mô phỏng không có lớp bus, nên mAP mô phỏng là trung bình 5 lớp, còn mAP ảnh thật là trung bình 6 lớp. Nếu chỉ tính 5 lớp chung, ảnh thật của E0 khoảng 46,8 và E1 khoảng 21,1; kết luận không đổi.
- Mới có SHIFT val, nên phải chia bộ này theo chuỗi để vừa train vừa chấm điểm.
- BDD100K dùng nhãn bản 2018.
- Box bicycle của SHIFT bao cả người lái, khác với BDD100K; chưa xử lý.
- Mỗi thí nghiệm mới chạy một lần (seed 0).

## 8. Chưa làm

- Đo thời gian gán nhãn trên CVAT, cần 2 người gán.
- Các thí nghiệm E2–E8, ví dụ trộn hai nguồn mô phỏng (E3) hoặc thêm 1–5% ảnh thật có nhãn (E5, E6).

Giấy phép dữ liệu: SHIFT CC BY-NC-SA 4.0; Virtual KITTI 2 CC BY-NC-SA 3.0 (chỉ phi thương mại); BDD100K theo điều khoản của BDD100K.
