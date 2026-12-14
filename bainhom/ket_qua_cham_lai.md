# Chấm lại model bài nhóm trên 10.000 ảnh BDD val (11/12/2026)

> **ĐÍNH CHÍNH (11/12/2026): đừng dùng điểm "Toàn bộ" và "Ban ngày" của v5 ở các bảng bên dưới.**
>
> Nhiều khả năng 2.000 ảnh thật nhóm dùng để train nằm trong chính BDD val. Dấu hiệu: ở 2.402 ảnh ban ngày nắng/ít mây, v5 được 83,0 và Model 1 được 68,5, trong khi ở ban ngày các thời tiết khác chỉ 65,2 và 61,7. Model COCO và R_fs5_e40 không tăng như vậy. Cần nhóm xác nhận bằng `shared_splits.json`.
>
> Điểm sau khi bỏ 2.402 ảnh đó (mAP@0.5):
>
> | | Số ảnh | COCO | Model 1 | v5 | v5 − Model 1 (khoảng 95%) |
> |---|---:|---:|---:|---:|---:|
> | Toàn bộ ảnh sạch | 7.598 | 53,7 | 55,0 | 58,5 | +3,6 [+2,9; +4,2] |
> | Ban ngày, không nắng | 2.856 | 61,1 | 61,7 | 65,2 | +3,5 [+2,6; +4,6] |
> | Ban đêm | 3.929 | 41,9 | 44,9 | 48,1 | +3,3 [+1,9; +5,0] |
> | Mưa | 738 | 55,9 | 55,7 | 59,3 | +3,6 [+1,9; +5,5] |
>
> Kết luận 2 và 4 bên dưới cũng không còn đúng: v5 chỉ hơn COCO 4,8 điểm trên ảnh sạch, và mức hơn Model 1 **không** nằm trong dao động.

- Ảnh: toàn bộ BDD100K val (10.000 ảnh), danh sách `configs/splits/bdd_val.txt`, không ảnh nào dùng để train model của repo.
- Chỉ tính 2 lớp **car, truck** (nhãn thật và dự đoán). mAP@0.5 = trung bình AP@0.5 của car và truck.
- Ảnh 960, conf 0,001, NMS IoU 0,7, max_det 300, **không TTA**. Cùng một code cho mọi model: `scripts/eval_2lop.py`.
- Khoảng tin cậy 95%: bootstrap theo ảnh, 150 lần, cùng mẫu cho mọi model (so cặp).
- Model COCO: `yolo11m.pt` gốc của Ultralytics, lấy lớp car → car, truck → truck, không train thêm.

## Kết quả (mAP@0.5, [khoảng tin cậy 95%])

| Model | Toàn bộ | Ban ngày | Ban đêm | Mưa | Đêm + mưa |
|---|---:|---:|---:|---:|---:|
| COCO YOLO11m gốc (không train) | 55,1 [54,3–56,0] | 60,0 | 41,9 | 55,9 | 43,0 |
| v4 · Pilot 6 (`pilot6_best.pt`) | 31,9 [31,3–32,9] | 36,9 | 22,5 | 33,2 | 26,3 |
| v5 · model2 (18 epoch) | 64,7 | 71,5 | 46,4 | 59,1 | 49,1 |
| v5 · model2_v2 (`model2_v2_best`) | 66,7 [66,0–67,6] | 73,6 | 48,1 [46,3–50,2] | 59,3 [56,1–61,9] | 50,9 |
| Tham khảo: R_fs5_e40 (YOLO26s, 3.493 ảnh BDD có nhãn, có cả ảnh đêm) | 65,2 [64,5–66,2] | 66,9 | 61,5 | 66,7 | 65,7 |

Số ảnh: ngày 5.258 · đêm 3.929 · mưa 738 · đêm + mưa 286.

## Chênh lệch có chắc chắn không (khoảng 95%)

| So sánh | Toàn bộ | Ban đêm | Mưa |
|---|---:|---:|---:|
| v4 − COCO gốc | −23,1 [−23,9, −22,4] | −19,3 | −22,5 |
| v5_v2 − COCO gốc | +11,5 [+10,8, +12,3] | +6,3 [+4,4, +8,1] | +3,3 [+0,9, +5,7] |

## Kết luận

1. **v4 (0% nhãn thật) kém model COCO tải về dùng ngay 23 điểm**, ở mọi điều kiện. Học từ ảnh mô phỏng làm model kém đi so với điểm xuất phát. Với pre-label khi chưa có nhãn thật, nên dùng thẳng model COCO.
2. **v5 tốt thật:** 66,7, hơn COCO 11,5 điểm (chắc chắn), ban ngày 73,6.
3. **Ban đêm và mưa là chỗ yếu của v5:** hơn COCO chỉ 6,3 (đêm) và 3,3 (mưa). Model có ảnh đêm thật có nhãn (R_fs5_e40) được 61,5 ban đêm.
4. **Độ rộng khoảng tin cậy:** tập 738 ảnh mưa có khoảng ±3 điểm; tập 500–1.000 ảnh của nhóm cũng cỡ ±2–3 điểm. Các mức chênh +1,8 / +2,5 / +0,4 ở Slide 6 **nằm trong mức dao động**, chưa đủ để nói v5 hơn Model 1.
5. **Chưa kiểm được** phần sim đóng góp vào v5: thiếu file Model 1 (chỉ học 2.000 ảnh thật). Cũng cần xác nhận 2.000 ảnh ban ngày của nhóm lấy từ BDD train (nếu từ BDD val thì điểm v5 ở đây bị đội lên).
