# Lời thuyết trình bản ngắn (6 slide)

## Slide 1. Pre-label ảnh thật bằng model học từ ảnh mô phỏng

Em chào mọi người. Hôm nay em xin báo cáo những gì em đã làm được trong đề tài N3-10A, Sim2Real Pre-label.

Vấn đề là gán nhãn ảnh thật rất tốn công, vì phải có người vẽ khung quanh từng chiếc xe, từng người đi bộ. Trong khi đó, ảnh mô phỏng do máy tính tạo ra thì có nhãn sẵn.

Ý tưởng của đề tài là dạy model bằng ảnh mô phỏng, rồi cho model vẽ khung trước lên ảnh thật, người gán nhãn chỉ cần sửa lại. Câu hỏi em cần trả lời trước tiên là: model học từ ảnh mô phỏng thì dùng được đến đâu trên ảnh thật?

## Slide 2. 7 bước đã xong, bước nào cũng có kết quả

Đến nay em đã làm xong bảy bước, chia thành hai phần.

Phần một là chuẩn bị dữ liệu. Em đã tải ba bộ, tổng cộng hơn 126 nghìn ảnh: SHIFT và Virtual KITTI 2 là ảnh mô phỏng, BDD100K là ảnh thật. Mỗi bộ đặt tên lớp và định dạng nhãn một kiểu, nên em chuyển tất cả về định dạng YOLO với 6 lớp chung và cùng một bộ lọc nhãn. Sau đó em chia thành các tập cố định, và đã kiểm tra không có ảnh nào bị trùng giữa tập train và tập kiểm tra.

Phần hai là model. Em đo model YOLO26s gốc để làm mốc, gọi là E0. Từ kết quả đó em phát hiện và sửa một lỗi nhãn. Rồi em train thí nghiệm đầu tiên, gọi là E1, và đánh giá trên cả ảnh mô phỏng lẫn ảnh thật.

## Slide 3. “Bus” của SHIFT thực ra là xe van nhỏ

Đây là lỗi nhãn em vừa nhắc đến. Khi đo model gốc lần đầu, em thấy lớp bus trên ảnh mô phỏng chỉ được khoảng 2 điểm, trong khi trên ảnh thật được khoảng 40 điểm. Chênh lệch này bất thường nên em kiểm tra lại dữ liệu.

Em cắt 24 khung có nhãn bus trong SHIFT ra xem, như hình bên trái, thì thấy đó là xe van nhỏ chứ không phải xe buýt lớn. Em cho model gốc nhận diện thử 140 khung bus, thì một nửa được nhận là xe hơi, chỉ 10% được nhận là bus.

Em đã sửa bằng cách ghép bus của SHIFT vào lớp car, rồi đo lại. Điểm của model gốc trên ảnh mô phỏng tăng từ 33,8 lên 40,1.

Nhận xét của em là phải kiểm tra nhãn trước khi train. Nếu bỏ qua bước này, model sẽ học sai lớp bus và con số so sánh cũng bị lệch.

## Slide 4. Chưa train, model đã tốt hơn trên ảnh thật

Đây là kết quả E0, tức là model gốc đã được học sẵn trên bộ ảnh thật COCO, em chưa train thêm.

Điểm ở đây là mAP, đo độ chính xác khi nhận diện, thang từ 0 đến 100, càng cao càng tốt. Model gốc được 40,1 điểm trên ảnh mô phỏng và 45,8 điểm trên ảnh thật. Chênh lệch là âm 5,7, nghĩa là model nhận ảnh thật tốt hơn ảnh mô phỏng. Điều này hợp lý, vì COCO là ảnh thật.

Ý nghĩa của E0 là làm mốc so sánh. Model em train sau này phải vượt 45,8 điểm trên ảnh thật thì mới gọi là có ích hơn model có sẵn.

## Slide 5. Giỏi trên mô phỏng, mất 3/4 điểm trên ảnh thật

Đây là kết quả chính của em, thí nghiệm E1. Em train model chỉ bằng 20 nghìn ảnh mô phỏng SHIFT, 25 epoch, mất khoảng 12 giờ trên máy cá nhân.

Trên ảnh mô phỏng, điểm tăng từ 40,1 lên 73,5. Nghĩa là quá trình train chạy đúng và model có học được. Nhưng trên ảnh thật, model chỉ được 17,6 điểm. Chênh lệch là 56 điểm, tức là mất khoảng 76% khi chuyển từ ảnh mô phỏng sang ảnh thật.

So với model gốc, E1 cũng thấp hơn trên ảnh thật: 17,6 so với 45,8. Theo em, nguyên nhân có thể là model đã quen với kiểu ảnh mô phỏng, nên nhận ảnh thật kém đi.

Kết quả này thấp, nhưng nó cho em con số cụ thể về khoảng cách giữa mô phỏng và thực tế, đúng là điều đề tài cần đo.

## Slide 6. Đã đo được khoảng cách, E1 chưa dùng được

Cuối cùng, em xin nhận xét về những gì đã đạt được.

Về mặt đạt được: thứ nhất, em đã có bộ dữ liệu hơn 126 nghìn ảnh, thống nhất 6 lớp và chia tập rõ ràng. Thứ hai, em đã có quy trình chạy trọn từ chuyển dữ liệu, train đến đánh giá, kết quả được lưu lại để kiểm tra. Thứ ba, em đã tìm ra và sửa được lỗi nhãn bus. Thứ tư, em đã đo được khoảng cách Sim2Real là 56 điểm.

Về mặt chưa đạt: E1 chưa dùng để gán nhãn trước được, vì mới tìm thấy khoảng 33% số vật trong ảnh thật, còn model gốc tìm được khoảng 53%. Ngoài ra em chưa đo được thời gian tiết kiệm cho người gán nhãn.

Kết luận của em là chỉ học ảnh mô phỏng thì chưa đủ để dùng trên ảnh thật. Em đã có dữ liệu, quy trình và mốc so sánh để cải tiến tiếp.

Phần trình bày của em đến đây là hết. Em cảm ơn mọi người đã lắng nghe.
