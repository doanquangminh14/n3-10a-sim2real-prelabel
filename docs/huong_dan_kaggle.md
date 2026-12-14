# Hướng dẫn train trên Kaggle

Mục đích: train thêm model trên Kaggle (miễn phí, khoảng 30 giờ GPU/tuần) song song với máy ở nhà, không phải để máy bật.

## Chuẩn bị một lần

### 1. Tài khoản

- Đăng nhập Kaggle, vào **Settings** và **xác minh số điện thoại**. Chưa xác minh thì không bật được GPU và Internet.
- Số giờ GPU còn lại trong tuần xem ở **Settings → Quotas** (hoặc trang hồ sơ).

### 2. Tải lên 2 dataset (để **Private**)

Hai file nằm trong `D:\kaggle_upload\`:

| File | Dung lượng | Đặt tên dataset |
|---|---|---|
| `sim2real-yolo-full.zip` | khoảng 12,5 GB | `sim2real-yolo-full` |
| `sim2real-code.zip` | khoảng 39 MB | `sim2real-code` |

Cách tải: **Datasets → New Dataset**, kéo file zip vào, đặt tên, để **Private**, bấm **Create**. Kaggle tự giải nén. File 12,5 GB có thể mất 1–3 tiếng tùy mạng: để máy cắm sạc, không đóng tab và không cho máy ngủ trong lúc tải.

- **Phải để Private:** giấy phép BDD100K và SHIFT không cho phát tán lại dữ liệu.
- `sim2real-yolo-full` là **toàn bộ** dữ liệu đã xử lý trong `D:/data/yolo`: 126.123 ảnh (SHIFT 25.000, Virtual KITTI 2 21.260, BDD100K train 69.863, BDD100K val 10.000), nhãn, `meta.csv` và mọi danh sách ảnh. Mọi thí nghiệm sau này đều chạy được trên Kaggle mà không cần tải thêm. Dữ liệu giống hệt trên máy (xem `docs/du_lieu_dang_dung.md`).
- Không có dữ liệu gốc (ví dụ `img.tar` của SHIFT, 9,6 GB), vì train chỉ cần bản đã xử lý.
- Gói nhỏ `sim2real-yolo-data.zip` (5,5 GB, 41.293 ảnh) là bản rút gọn, chỉ đủ cho các thí nghiệm hiện có. **Đã tải gói đầy đủ thì không cần gói này.**
- Riêng bước tự gán nhãn ảnh chưa có nhãn (`pseudo_label.py`) đang ghi vào thư mục dữ liệu, mà trên Kaggle thư mục này chỉ đọc được. Khi đến bước đó cần sửa code để ghi sang `/kaggle/working`.
- `sim2real-code` gồm `scripts/`, `configs/`, `yolo26s.pt` và model E1 (`runs/E1_shift/weights/best.pt`) để các thí nghiệm bắt đầu từ E1.

Khi sửa code hoặc thêm thí nghiệm mới, chạy lại `python D:/kaggle_upload/make_packages.py <thư mục repo> code` rồi vào dataset `sim2real-code` → **New Version**, tải file mới lên.

### 3. Tạo notebook

1. **Code → New Notebook → File → Import Notebook**, chọn `kaggle/train_kaggle.ipynb` trong repo.
2. Bên phải: **Add Input** → thêm cả 2 dataset ở trên.
3. **Settings:** Accelerator = **GPU T4 x2** (hoặc GPU P100), Internet = **On**.

### 4. Chạy thử lần đầu (khoảng 10 phút)

Trước lần train thật đầu tiên, đặt `EXP = "R_fs1"` và `TEST_ARGS = "--epochs 1 --fraction 0.05 --eval-max-images 200"`, rồi bấm **Run All** (không cần Save Version). Nếu ô cuối in ra điểm (số rất thấp là bình thường) thì mọi thứ đã sẵn sàng. Sau đó **xóa trắng `TEST_ARGS`** trước khi train thật.

Trên máy nhà đã kiểm tra được: notebook tìm đúng dữ liệu và code, nạp model, đọc ảnh và nhãn từ gói, chấm điểm đủ các điều kiện ngày, đêm và thời tiết, gom file zip kết quả. Phần train trên GPU của Kaggle chỉ kiểm tra được ở bước chạy thử này.

## Mỗi lần train

1. Ở ô **"1. Chọn thí nghiệm"**, sửa `EXP`, ví dụ `EXP = "R_fs1"`. Tên phải trùng một file trong `configs/experiments/`.
2. Bấm **Save Version → Save & Run All (Commit) → Save**. Notebook chạy ngầm, **đóng trình duyệt được**. Mỗi lần chạy tối đa khoảng 12 giờ, đủ cho mọi thí nghiệm hiện có.
3. Xong (có email báo), mở version đó → tab **Output** → tải `ket_qua_<EXP>.zip`.
4. Gửi file zip cho Claude, hoặc giải nén vào thư mục repo (đè lên `runs/` và `experiments/`). Sau đó chạy phần so sánh trên 100 ảnh và tạo notebook kết quả như các lần train trên máy.

**Chạy nhiều thí nghiệm cùng lúc:** Kaggle cho chạy nhiều phiên song song (thường 2 phiên GPU). Mỗi phiên là một lần Save Version với `EXP` khác nhau.

## Thí nghiệm "học sim trước, rồi học ảnh thật lâu hơn" (40 epoch)

Câu hỏi: nếu học ảnh thật lâu hơn (40 thay vì 15 epoch), model học sim trước (E1_ft5) có đuổi kịp hoặc vượt model chỉ học ảnh thật (R_fs5) không? Hai model phải cùng 40 epoch mới so công bằng.

| `EXP` | Bắt đầu từ | Học gì | Thời gian ước tính trên T4 |
|---|---|---|---|
| `R_fs5_e40` | YOLO26s gốc | 3.493 ảnh thật BDD | khoảng 3–4 giờ |
| `E1_ft5_e40` | E1 (đã học 20.000 ảnh sim) | đúng 3.493 ảnh thật đó | khoảng 3–4 giờ |

Cách chạy:

1. Gói code mới (`sim2real-code.zip`, đã có 2 file cấu hình này): vào dataset `sim2real-code` → **New Version**, tải file mới từ `D:\kaggle_upload\` lên. Nếu chưa từng tạo dataset này thì tạo mới như bước 2 ở trên.
2. Làm bước chạy thử 10 phút (bước 4) nếu chưa làm.
3. Ở ô **"1. Chọn thí nghiệm"**: `EXP = "R_fs5_e40"`, `TEST_ARGS = ""`. Bấm **Save Version → Save & Run All (Commit) → Save**.
4. Sửa thành `EXP = "E1_ft5_e40"`, rồi **Save Version** thêm một lần nữa. Hai lần chạy chạy song song, mỗi lần một phiên GPU. Nếu Kaggle báo hết phiên thì đợi lần đầu xong rồi mới chạy lần hai.
5. Đóng trình duyệt được. Xong, mỗi version có file `ket_qua_R_fs5_e40.zip` và `ket_qua_E1_ft5_e40.zip` ở tab **Output**. Tải cả hai về rồi gửi cho Claude hoặc giải nén vào thư mục repo.

Hai lần chạy dùng khoảng 7–8 giờ GPU trong 30 giờ mỗi tuần.

## Lưu ý để kết quả so được với máy nhà

- **Không đổi** batch (8), kích thước ảnh (960), seed (0). Số epoch lấy theo file cấu hình (15, riêng các thí nghiệm `_e40` là 40). Notebook dùng đúng file cấu hình trong `configs/experiments/`.
- Kaggle dùng card khác (T4/P100) nên kết quả có thể lệch nhẹ so với train trên máy. Tên card được ghi trong `KAGGLE.txt` bên trong file zip. Khi báo cáo, ghi rõ model nào train trên Kaggle.
- Không train cùng một thí nghiệm ở cả hai nơi: tên thư mục kết quả giống nhau sẽ đè lên nhau khi giải nén.
- Ô `TEST_ARGS` chỉ dùng khi chạy thử nhanh. Khi train thật phải để trống.
