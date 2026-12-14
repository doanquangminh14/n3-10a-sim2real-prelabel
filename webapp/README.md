# Bàn gán nhãn xe

Web gán nhãn car/truck bằng model v5, sửa khung và bấm giờ ngay trên trình duyệt.

    python webapp/serve.py      # rồi mở http://localhost:8123

- `models/v5.onnx` (80 MB) không nằm trong git. Xuất từ `model2_v2_best.pt`: ONNX, imgsz 960, dynamic, opset 17.
- `bo_thu/`: 20 ảnh BDD val để bấm giờ (10 ngày, 6 đêm, 4 mưa), không nằm trong git.
- Ngưỡng mặc định car 0,25 và truck 0,30 chọn theo F1 trên 10.000 ảnh BDD val.
- Bấm giờ: ảnh lẻ vẽ từ đầu, ảnh chẵn sửa nhãn máy; so số giây trên mỗi khung. Không tính thời gian máy chạy model.
