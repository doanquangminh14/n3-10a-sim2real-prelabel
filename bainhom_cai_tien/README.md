# Bài nhóm, bản cải tiến (v6)

Train tiếp model v5 của nhóm bằng 3.493 ảnh thật BDD train có nhãn (đủ ngày, mưa, đêm), rồi đưa vào web.

| mAP@0.5, ảnh sạch | v5 (nhóm) | v6 |
|---|---:|---:|
| Toàn bộ (7.598 ảnh) | 58,5 | **65,8** |
| Ban ngày, không nắng | 65,2 | **69,9** |
| Ban đêm | 48,1 | **59,6** |
| Mưa | 59,3 | **67,1** |

v6 dùng nhiều nhãn thật hơn v5, nên phần tăng chủ yếu nhờ nhãn thật. v6 ngang R_fs5_e40 (65,0), model không dùng ảnh mô phỏng.

- `chuan_bi.py`: tạo dữ liệu 2 lớp. `train.py`: train v6. `tao_notebook.py`: tạo notebook.
- `train_v6.ipynb`: kết quả train, có sẵn bảng và hình.
- `web/`: web gán nhãn và so sánh. Chạy `python bainhom_cai_tien/web/serve.py`, mở http://localhost:8124
- Model không nằm trong git: `runs/v6/weights/last.pt`, `web/models/v6.onnx` (ONNX, imgsz 960, dynamic, opset 17).
