# Hỏi đáp khi thuyết trình

Câu trong ngoặc kép là để nói. Dòng "Nền" là để bạn hiểu, không cần đọc.

## Số cần nhớ
| | |
|---|---|
| Ảnh thật, v1 → v4 | 16,8% → 36,5% |
| Mức chênh mô phỏng và thật | 25,6 → 30,8 điểm |
| Thời gian mỗi ảnh | 75,1 → 44,2 giây, bớt 41,1% |
| Model 1 / Model 2 v2 (7.598 ảnh) | 55,0% / 58,5%, hơn 3,6 điểm |
| Model 2 v2 ban ngày không nắng / đêm / mưa | 65,2% / 48,1% / 59,3% |
| Khung phải vẽ thêm hoặc xóa: v4 / Model 1 / Model 2 v2 | giảm 26,2% / 45,8% / 46,5% |

## Câu dễ bị hỏi nhất

**1. Sao mức chênh lại tăng, vậy có thất bại không?**
"Dạ điểm ảnh thật tăng gần 20 điểm, nhưng điểm mô phỏng còn tăng nhanh hơn, nên khoảng cách rộng ra. Nhóm em cải thiện được ảnh thật nhưng chưa thu hẹp được khoảng cách."
Nền: mức chênh thấp nhất là v2, 19,9 điểm. Điểm mô phỏng của v3, v4 có thể bị cao vì 666 trong 5.688 ảnh chấm từng nằm trong ảnh học.

**2. 36,5% thấp vậy thì dùng được gì?**
"Dạ model này chỉ vẽ nháp, người vẫn duyệt. Đếm trên gần 7.600 ảnh, số khung phải vẽ thêm hoặc xóa giảm 26%."

**3. Sao không dùng luôn model YOLO tải sẵn?**
"Dạ nhóm em có thử. YOLO11m gốc được 53,7%, cao hơn v4. Nên nếu chỉ cần nhận xe thì dùng model có sẵn là hợp lý. Mô phỏng có ích hơn khi đi cùng ảnh thật: Model 2 được 58,5%."

**4. Con số 41% có đáng tin không?**
"Dạ đây là kết quả bước đầu. Nhóm em đo một lần, mỗi cách 20 ảnh khác nhau, nên độ khó có thể lệch. Muốn chắc thì cần đo trên cùng bộ ảnh, nhiều người hơn."
Nền: tổng 25 phút 2 giây so với 14 phút 44 giây. Chưa đo độ đúng của nhãn sau khi sửa.
Nếu hỏi người phải sửa bao nhiêu: nháp có 94 khung, 80 khung khớp với nhãn cuối, 14 khung bị bỏ hoặc đổi; nhãn cuối có 100 khung.

**5. Bản nháp lúc bấm giờ do model nào vẽ?**
CHƯA RÕ, phải hỏi người đo. Nếu chưa hỏi được: "Dạ báo cáo đo chưa ghi rõ phiên bản, em xin kiểm tra lại." Đừng đoán là v4.

**6. Model 1 và Model 2 khác nhau gì?**
"Dạ cả hai cùng YOLO11m, cùng 2.000 ảnh thật ban ngày trời quang. Model 2 học tiếp từ v4, thêm ảnh mô phỏng mưa và đêm, và thêm ảnh thật được làm tối, làm mưa."
Nền: mỗi vòng học có 4.000 lượt ảnh thật, khoảng 1.300 ảnh làm tối hoặc làm mưa, 700 ảnh mô phỏng.

**7. Vậy 3,6 điểm là nhờ mô phỏng hết à?**
"Dạ chưa tách riêng được. Đó là kết quả của cả gói: học tiếp từ v4, ảnh mô phỏng, và ảnh thật làm tối, làm mưa. Muốn biết riêng mô phỏng thì cần thêm một thí nghiệm bỏ phần này ra."

**8. Chấm có trùng ảnh học không?**
"Dạ với Model 1 và Model 2, 2.000 ảnh học lấy từ BDD val, nên nhóm em loại cả 2.402 ảnh ban ngày trời quang khi chấm, còn 7.598 ảnh."
Nền: riêng điểm mô phỏng của v3, v4 có trùng 666 ảnh (câu 1).

**9. "Không dùng nhãn thật" nghĩa là gì?**
"Dạ v1 đến v4 không dùng nhãn BDD100K do người gán. Nhưng model khởi đầu từ trọng số COCO, và từ v2 có dùng ảnh BDD100K không nhãn để chỉnh màu và tự gán nháp."

**10. Sao ban đêm kém?**
"Dạ 2.000 ảnh thật để học đều là ban ngày, chưa có ảnh đêm thật. Ban đêm được 48%, ban ngày không nắng 65%. Bước tiếp theo là bổ sung ảnh đêm thật có nhãn."
Nền: thử học tiếp với 3.493 ảnh thật đủ ngày, mưa, đêm thì đêm lên 59,6%, nhưng đây là thử nghiệm riêng, chủ yếu nhờ nhãn thật.

## Câu kỹ thuật

**11. mAP@0.5 là gì?**
"Dạ là điểm tổng hợp giữa tìm đủ xe và không vẽ nhầm. Khung trùng khung chuẩn từ 50% trở lên thì tính đúng."

**12. Dữ liệu gồm những gì?**
"Dạ mô phỏng có Virtual KITTI 2 khoảng 7.200 ảnh và SHIFT khoảng 5.000 ảnh. Ảnh thật là BDD100K. Nhóm em nhận hai loại là ô tô và xe tải."

**13. Bốn phiên bản khác nhau gì?**
"Dạ v1 học Virtual KITTI 2. v2 thêm SHIFT, chỉnh màu và nhãn nháp. v3 tăng ảnh lên 960 và tăng ảnh có xe tải. v4 đổi sang model lớn hơn và dán thêm 6.177 xe tải."

**14. Chỉnh màu (FDA) làm thế nào?**
"Dạ lấy phần màu và ánh sáng của ảnh thật ghép sang ảnh mô phỏng, còn hình dạng xe giữ nguyên, nên nhãn vẫn dùng được."

**15. Nhãn nháp tự gán có sợ sai không?**
"Dạ có. Nên nhóm em chỉ giữ những khung model rất chắc, ví dụ từ 70% trở lên ở v2."

**16. Sao xe tải thấp, 21,4%?**
"Dạ xe tải ít hơn ô tô nhiều và xe tải mô phỏng khác xe tải thật. Ban đầu chỉ 0,9%, sau khi tăng ảnh xe tải thì lên 21,4%."

**17. Demo chạy ở đâu?**
"Dạ chạy trên web Hugging Face, xuất được nhãn để đưa vào công cụ gán nhãn."

## Những câu KHÔNG nên nói
- "Chỉ học mô phỏng, không có ảnh thật": sai, xem câu 9.
- "Người sửa nháp của v4 thành 2.000 ảnh thật": lời thoại cũ có câu này, nhưng code dùng nhãn gốc của BDD100K.
- "41% là nhờ mô phỏng" hoặc "nhờ v4": chưa rõ model vẽ nháp.
- "v4 đạt 37,9%": đó là số bật TTA. Trên slide dùng 36,5%, không TTA.
- "Chia dữ liệu hoàn toàn không rò rỉ": điểm mô phỏng có trùng 666 ảnh.
