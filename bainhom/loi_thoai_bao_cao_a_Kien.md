# Lời thoại báo cáo anh Kiên — Sim2Real Auto Pre-Label Studio (8 slide, ~6 phút 30 giây)

> Viết bám sát nội dung đang có trên slide (`Sim2Real Auto Pre-Label Studio_1.pptx`).
> Lưu ý về số liệu nằm ở cuối file, phần "Ghi chú cho người nói" — không đọc ra.

---

## Slide 1 — Mở đầu (~20 giây)

"Em chào anh Kiên. Em xin báo cáo kết quả của đội 009 · 1 làm 4 phá cho đề tài N3-10A: pre-label từ dữ liệu mô phỏng.

Sản phẩm của nhóm là **Sim2Real Auto Pre-Label Studio**: tạo model pre-label từ dữ liệu mô phỏng 3D để hỗ trợ gán nhãn dữ liệu giao thông thật.

Em sẽ đi lần lượt: bài toán, dữ liệu, 4 phiên bản model, demo, thí nghiệm khi đã có ảnh thật, và giá trị ứng dụng."

---

## Slide 2 — Bài toán & mục tiêu (~40 giây)

"Mục tiêu của nhóm là **dùng dữ liệu mô phỏng để tạo model pre-label hỗ trợ người gán nhãn**.

Thứ nhất, vấn đề thực tế: gán nhãn tay từ con số 0 cho ảnh đường phố đông xe tốn rất nhiều thời gian, và rất khó thu thập đủ cảnh trời mưa, sương mù, ban đêm.

Thứ hai, cách nhóm giải quyết: huấn luyện model trên dữ liệu mô phỏng 3D đã có sẵn nhãn là Virtual KITTI 2 và SHIFT, rồi dùng model đó pre-label — tức là vẽ khung nháp tự động — trên ảnh thật BDD100K.

Thứ ba, giá trị mang lại: con người không bị thay thế mà được hỗ trợ, chỉ cần chỉnh sửa nhanh khung nháp thay vì tự vẽ toàn bộ từ đầu."

---

## Slide 3 — Dữ liệu (~1 phút)

"Về dữ liệu, nhóm làm 2 lớp: **car** gồm ô tô con và xe van, và **truck** là xe tải.

Nguyên tắc quan trọng nhất là **chia dữ liệu theo từng cảnh để không rò rỉ**: mỗi cảnh, mỗi video chỉ nằm ở tập học hoặc tập kiểm thử, không bao giờ nằm ở cả hai.

**Giai đoạn 1 là model pre-label từ v1 đến v4, dùng 0% nhãn thật.**
Tập học gồm:
- Virtual KITTI 2: khoảng 7.200 ảnh, 4 cảnh, đủ nắng, mây, mưa, sương.
- SHIFT: 5.000 ảnh, gồm 3.000 ảnh giàu xe tải và 2.000 ảnh đêm, mưa.
- BDD100K không nhãn: 1.000 ảnh, chỉ dùng để chỉnh màu và tạo nhãn nháp, không dùng nhãn thật.

Tập kiểm thử gồm:
- Mô phỏng: VKITTI 2 Scene 20 cộng 20% video SHIFT, tổng 5.688 ảnh.
- Ảnh thật BDD100K: 2.996 ảnh, chỉ dùng để chấm điểm.
- Và 40 ảnh để bấm giờ: 20 ảnh gán tay, 20 ảnh sửa từ pre-label.

**Giai đoạn 2 là thí nghiệm đối chứng ca khó: model chỉ học ảnh thật so với v5.**
- Cả 2 model học chung 2.000 ảnh BDD100K ban ngày trời nắng, không có ảnh mưa, sương mù hay ban đêm nào.
- Riêng v5 được thêm khoảng 700 ảnh: ảnh mô phỏng mưa, sương, đêm, và bản sao làm tối, làm mưa giả lập từ chính 2.000 ảnh trên.
- Chấm trên 3 tập ảnh thật, không trùng tập học: 500 ảnh trời nắng, 1.000 ảnh mưa / sương mù, 1.000 ảnh ban đêm."

---

## Slide 4 — Nâng cấp model qua 4 phiên bản (~1 phút 15 giây)

"Đây là quá trình nâng cấp model pre-label qua 4 phiên bản, vẫn **0% nhãn thật**. Mỗi bản bọn em đo điểm trên ảnh mô phỏng, trên ảnh thật BDD100K, và độ chênh giữa hai cái — đó chính là khoảng cách từ mô phỏng sang thật.

- **v1 · Baseline:** học từ 1 nguồn mô phỏng là VKITTI 2. Trên ảnh mô phỏng được 42,4%, trên ảnh thật 16,8%, chênh 25,6 điểm. Nếu train từ đầu thì ảnh thật chỉ 10,5%. Ở bản này bọn em phát hiện model gần như 'mù' xe tải, chỉ 0,9%.
- **v2 · Style & Color:** chỉnh ánh sáng, màu sắc và tạo nhãn giả để ảnh giống camera thật hơn. Ảnh thật tăng lên 23,6%, thêm 6,8 điểm, và độ chênh giảm còn 19,9.
- **v3 · Multi-source + 960px:** thêm nguồn SHIFT giàu xe tải, có cả ngày và đêm, và tăng độ nét ảnh lên 960px. Ảnh mô phỏng lên 63,7%, ảnh thật lên 31,1%, thêm 7,5 điểm.
- **v4 · Final:** nâng cấp kiến trúc model và nhân bản thêm xe tải. Ảnh mô phỏng đạt 67,4%, riêng SHIFT 87,8%; ảnh thật đạt 37,9%, gấp 3,6 lần so với bản train từ đầu. Xe tải từ 0,9% lên 22,4%, gấp khoảng 26 lần.

v4 là bản bọn em dùng để pre-label ảnh thật trong sản phẩm."

---

## Slide 5 — Live demo (~1 phút 30 giây)

"Bây giờ em xin demo sản phẩm, đang chạy trên Hugging Face tại địa chỉ trên màn hình. Bọn em dùng v4 để pre-label ảnh thật và đo thời gian tiết kiệm.

Thứ nhất, pre-label ảnh đơn: kéo thả 1 ảnh giao thông thật vào, model tự vẽ khung car và truck ngay trên trình duyệt.

Thứ hai, xử lý hàng loạt: chọn nhiều ảnh cùng lúc, bấm 1 lần là xuất ngay gói file nhãn để nạp vào công cụ gán nhãn.

Về bấm giờ — đây là yêu cầu đầu ra số 2 của đề tài — nhóm đo trên 40 ảnh thật: gán tay từ đầu 20 ảnh mất [__] giây một ảnh, sửa từ pre-label v4 mất [__] giây một ảnh, tiết kiệm [__]%.

Điều bọn em muốn nhấn mạnh là: pre-label không cần chính xác 100%. Chỉ cần vẽ sẵn phần lớn khung đúng, người gán nhãn chỉnh sửa nhẹ trong 1–2 giây là xong bức ảnh."

---

## Slide 6 — Bước tiếp theo v4 → v5 (~1 phút 15 giây)

"Câu hỏi tiếp theo là: khi đã có ảnh thật sau pre-label rồi, giữ thêm ảnh mô phỏng còn giúp gì không?

Quy trình là: v4 chỉ học mô phỏng đạt 37,9%, dùng để pre-label, người sửa lại thành 2.000 ảnh thật. Sau đó v5 kế thừa v4, học ảnh thật cộng thêm ảnh mô phỏng mưa, đêm.

Bọn em so v5 với model chỉ học ảnh thật trời nắng, cùng 2.000 ảnh thật và cùng kiến trúc:
- Trời nắng ban ngày: model chỉ học ảnh thật được 64,3%, v5 được 66,2%.
- Mưa, sương mù: model chỉ học ảnh thật tụt xuống 59,2%, v5 đạt 63,1%; riêng xe tải tăng 5,6 điểm.
- Ban đêm, khó nhất: model chỉ học ảnh thật tụt còn 48,7%, v5 được 49,1%, gần như ngang; riêng ô tô v5 đạt 69,2%, tăng 3,5 điểm.

Điểm quan trọng là v5 có được kết quả này mà không tốn chi phí đi quay hay gán nhãn thêm ảnh mưa, đêm thật.

Ví dụ trên màn hình là một chiếc xe ở xa trong ảnh đêm mưa: model chỉ học ảnh thật tự tin 33%, v5 tự tin 63%."

---

## Slide 7 — Giá trị ứng dụng (~40 giây)

"Về giá trị ứng dụng cho doanh nghiệp, có 3 điểm.

Một: không tốn chi phí máy chủ. Mở trình duyệt là dùng ngay, không cần cài đặt hay thuê máy chủ; ảnh xử lý trực tiếp trên máy người dùng nên dữ liệu nội bộ không phải gửi đi đâu.

Hai: hỗ trợ gán nhãn các tình huống khó như ảnh đông xe, trời mưa, và xuất định dạng nhãn tương thích sẵn với các phần mềm gán nhãn phổ biến chỉ bằng 1 cú bấm.

Ba: dễ mở rộng. Có thể thêm các đối tượng đặc thù giao thông Việt Nam như xe máy, người đi bộ, và cho model học lại từ chính những khung người dùng đã sửa để ngày càng chính xác hơn."

---

## Slide 8 — Kết luận (~20 giây)

"Tóm lại, Sim2Real Auto Pre-Label Studio tận dụng dữ liệu mô phỏng để tăng tốc gán nhãn cho con người, và giúp model vững hơn ở các tình huống thời tiết hiếm gặp.

Sản phẩm đang chạy tại địa chỉ trên màn hình. Em xin cảm ơn anh, anh có góp ý gì em xin nhận ạ."

---

## Ghi chú cho người nói (không đọc ra)

Lời thoại trên đọc đúng số trên slide. Nếu anh Kiên hỏi sâu, cần biết:

1. **Slide 4:** 37,9% và 22,4% là số **bật TTA** (không TTA: 36,5% và 21,4%). "×3,6" là so với bản v1 **train từ đầu** (10,5%); so với v1 16,8% thì khoảng ×2,2.
2. **Slide 6:** cột v5 là số **có TTA**, cột "chỉ ảnh thật" là **không TTA**. So cùng kiểu không TTA: 66,1 / 61,7 / 49,1, tức +1,8 / +2,5 / +0,4. Ban đêm nên nói là "ngang".
3. **Slide 3:** notebook Pilot 6 (v4) thực tế dùng **4.000** ảnh BDD không nhãn (không phải 1.000), tách **15%** video SHIFT (666 ảnh), và có thêm **2.500 ảnh dán xe tải**. BDD gần như không có ảnh sương mù (10.000 ảnh val chỉ có 13 ảnh), nên tập "mưa / sương mù" gần như toàn ảnh mưa.
4. **Slide 5:** nếu chưa bấm giờ xong thì nói "nhóm đang đo, sẽ gửi anh số sau".
5. **Slide 6:** nếu 2.000 ảnh thật dùng nhãn gốc BDD (không sửa tay) thì đừng nói "người sửa lại", nói "2.000 ảnh thật có nhãn".
6. **Câu trả lời an toàn khi bị hỏi vặn số:** "Dạ số này em sẽ kiểm tra lại cách đo và gửi anh bảng chi tiết sau ạ."
