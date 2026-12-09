# Lời thuyết trình: N3-10A Sim2Real Pre-label

## Slide 1. Pre-label ảnh thật bằng model học từ ảnh mô phỏng

Xin chào mọi người. Hôm nay mình báo cáo tiến độ đề tài N3-10A, tên là Sim2Real Pre-label.

Câu hỏi của đề tài là: nếu chỉ dùng ảnh mô phỏng, loại ảnh có nhãn sẵn và không tốn công gán, để dạy một model nhận diện xe và người, thì model đó dùng được đến đâu trên ảnh đường phố thật? Và nếu dùng nó vẽ khung sẵn lên ảnh thật thì người gán nhãn có làm nhanh hơn không?

Để trả lời, mình dùng hai bộ ảnh mô phỏng là SHIFT và Virtual KITTI 2, một bộ ảnh thật là BDD100K, và model YOLO26 cỡ s của Ultralytics.

Phần trình bày đi theo thứ tự: ý tưởng và hai chỉ số cần đo, quy trình và dữ liệu đã chuẩn bị, một phát hiện về nhãn của SHIFT, kết quả đo mốc đối chứng E0, và cuối cùng là kết quả thí nghiệm đầu tiên có train, gọi là E1.

## Slide 2. Học ảnh mô phỏng, gán nhãn trước ảnh thật

Ý tưởng của đề tài xuất phát từ chi phí gán nhãn. Với ảnh thật, phải có người vẽ khung quanh từng chiếc xe, từng người đi bộ, rất tốn công. Còn ảnh mô phỏng thì máy tính biết sẵn mọi vật nằm ở đâu, nên có nhãn miễn phí.

Vì vậy đề tài thử làm như sau: dạy model bằng ảnh mô phỏng, rồi cho model tự vẽ khung sẵn lên ảnh thật, người gán nhãn chỉ cần sửa lại.

Để biết ý tưởng này có đáng làm không, mình đo hai chỉ số. Chỉ số một là chênh mAP, tức là mAP trên ảnh mô phỏng trừ mAP trên ảnh thật. mAP là điểm đo độ chính xác của model, thang từ 0 đến 100, càng cao càng tốt. Chênh càng nhỏ nghĩa là model học từ mô phỏng càng dùng được trên ảnh thật.

Chỉ số hai là tỉ lệ tiết kiệm thời gian: sửa nhãn có sẵn nhanh hơn vẽ từ đầu bao nhiêu phần trăm. Chỉ số này cần model đã train xong và cần hai người gán nhãn trên CVAT, nên hiện chưa đo. Hôm nay mình báo cáo chỉ số một.

## Slide 3. 7 bước đã xong, bước nào cũng có kết quả

Đây là quy trình mình đã làm, gồm bảy bước, và bước nào cũng có bằng chứng lưu lại, là notebook đã chạy hoặc file log.

Nhóm một là chuẩn bị dữ liệu. Bước một, tải ba bộ dữ liệu, tổng cộng hơn một trăm hai mươi sáu nghìn ảnh, và ghi lại mã băm file để kiểm chứng. Bước hai, chuyển tất cả sang định dạng YOLO, dùng chung sáu lớp: car, truck, bus, pedestrian, motorcycle, bicycle, và dùng chung một bộ lọc nhãn cho cả ảnh mô phỏng lẫn ảnh thật. Bước ba, chia tập cố định theo chuỗi và theo cảnh, và đã kiểm tra không có ảnh nào trùng giữa train và tập kiểm tra.

Nhóm hai là model và đo lường. Bước bốn, đo mốc E0: lấy nguyên model YOLO26s đã pretrain sẵn, không train thêm, để làm mốc so sánh. Bước năm, trong lúc phân tích lỗi mình phát hiện nhãn bus của SHIFT bị lệch, đã sửa bằng cách ghép bus thành car và đo lại E0. Bước sáu, train thí nghiệm E1, chỉ dùng ảnh SHIFT, hai mươi lăm epoch, mất khoảng mười hai giờ trên máy cá nhân. Bước bảy, đánh giá trên cả ảnh mô phỏng và ảnh thật: mAP trên ảnh mô phỏng là 73,5, trên ảnh thật chỉ 17,6.

## Slide 4. Ba bộ dữ liệu đã tải và chuyển xong

Về dữ liệu, mình có ba bộ.

SHIFT là bộ mô phỏng chính: hai mươi lăm nghìn ảnh từ năm trăm chuỗi video, với hơn một trăm năm mươi hai nghìn khung nhãn. Máy chủ chính thức của SHIFT hiện không truy cập được, nên mình dùng bản chép trên Hugging Face, đã kiểm tra mã băm khớp với giá trị công bố ở đó. Bản này là video mười khung hình mỗi giây, mình cắt lấy một khung trong mười khung để tương đương bản gốc.

Virtual KITTI 2 là bộ mô phỏng phụ: hai mươi mốt nghìn ảnh từ năm cảnh, chỉ có xe hơi và xe tải, không có người đi bộ. Tải từ trang chính thức, mã MD5 khớp.

BDD100K là bộ ảnh thật: gần tám mươi nghìn ảnh, trong đó mười nghìn ảnh val dùng để đo, không bao giờ đem đi train. Mình lấy từ Kaggle, nên nhãn là bản năm 2018 chứ không phải bản Detection 2020.

Một lưu ý: SHIFT mình mới có tập val, chưa có tập train, nên tạm chia SHIFT val theo chuỗi, bốn trăm chuỗi để train và một trăm chuỗi để kiểm tra.

## Slide 5. Cùng một bộ lọc cho cả ảnh mô phỏng và ảnh thật

Bước hai là chuyển nhãn sang định dạng YOLO. Việc quan trọng nhất ở bước này là làm cho ba bộ dữ liệu nói cùng một ngôn ngữ.

Thứ nhất là ghép lớp. Mỗi bộ gọi tên xe một kiểu, nên mình dùng một bảng ghép lớp duy nhất, thống nhất sáu lớp. Ví dụ Virtual KITTI 2 có xe van thì ghép vào car, BDD100K có person thì ghép thành pedestrian. Các lớp mà ảnh mô phỏng không có, như đèn giao thông và biển báo, mình bỏ. Lớp rider của BDD, tức người đang lái xe máy hoặc xe đạp, cũng bỏ khỏi cả train lẫn đánh giá.

Thứ hai là một bộ lọc dùng chung: bỏ box quá nhỏ, box nằm ngoài khung ảnh hơn một nửa, và box của vật bị che gần hết. Bảng bên phải cho thấy số box giữ lại và số box bị lọc. Ảnh mô phỏng bị lọc nhiều hơn ảnh thật, vì mô phỏng có rất nhiều xe ở xa hoặc bị che mà người gán nhãn thật sẽ không vẽ. Nếu không lọc thì model sẽ học cách vẽ cả những box đó.

Riêng dòng thứ hai trong phần ghép lớp, SHIFT bus thành car, là kết quả của một phát hiện mà mình sẽ trình bày ở slide sau.

## Slide 6. Các tập cố định, chia theo chuỗi và cảnh

Bước ba là chia tập. Mình chia thành bảy tập cố định, danh sách file được lưu lại để cả nhóm dùng chung.

Tập sim-train gồm ba mươi tám nghìn năm trăm sáu mươi ảnh mô phỏng, và sim-val gồm bảy nghìn bảy trăm ảnh để đo trên mô phỏng. Tập real-val là mười nghìn ảnh BDD, dùng để đo trên ảnh thật, và nguyên tắc là không bao giờ đem đi train.

Các tập còn lại là chuẩn bị cho những thí nghiệm sau: tập few-shot một phần trăm và năm phần trăm ảnh thật có nhãn, tập pseudo-pool là ảnh thật bỏ nhãn để model tự gán, tập oracle là mức trần khi chỉ học ảnh thật, và một trăm ảnh dành riêng cho bài đo thời gian gán nhãn.

Điểm quan trọng là cách chia. Mình chia theo chuỗi video và theo cảnh, không chia ngẫu nhiên từng khung hình. Lý do: các khung hình trong cùng một chuỗi rất giống nhau, nếu một khung nằm trong train và khung bên cạnh nằm trong val thì điểm đo sẽ cao một cách giả tạo. Mình đã kiểm tra bằng notebook, không có ảnh, không có chuỗi SHIFT và không có cảnh Virtual KITTI nào vừa nằm ở train vừa nằm ở tập kiểm tra.

## Slide 7. Mỗi con số trả lời một câu hỏi

Trước khi vào kết quả, mình giải thích nhanh bốn con số sẽ xuất hiện nhiều lần, để mọi người dễ theo dõi.

Thứ nhất, IoU. Đây là cách quyết định một khung model vẽ có đúng hay không: khung đó phải chồng lên khung chuẩn từ năm mươi phần trăm trở lên và đúng lớp.

Thứ hai, mAP. Đây là điểm tổng hợp độ chính xác của model trên các lớp, thang từ không đến một trăm, càng cao càng tốt. mAP@0.5 dùng ngưỡng IoU bằng 0,5, còn mAP@0.5:0.95 khắt khe hơn vì yêu cầu khung phải khít hơn nhiều.

Thứ ba, chênh mAP, bằng điểm trên ảnh mô phỏng trừ điểm trên ảnh thật. Nếu dương, model kém đi khi sang ảnh thật. Càng gần không thì càng tốt. Nếu âm nghĩa là model hợp với ảnh thật hơn ảnh mô phỏng.

Thứ tư, recall và precision tại ngưỡng tin cậy 0,25, tức ngưỡng sẽ dùng khi pre-label. Recall là trong số vật thật có trong ảnh, model vẽ sẵn được bao nhiêu phần trăm, phần còn lại người gán nhãn phải vẽ tay. Precision là trong số khung model vẽ, bao nhiêu phần trăm đúng, phần sai người gán nhãn phải xóa. Với pre-label, recall quan trọng hơn precision, vì xóa một khung sai nhanh hơn nhiều so với vẽ thêm một khung bị sót.

## Slide 8. “Bus” của SHIFT thực ra là xe van nhỏ

Đây là một phát hiện từ phân tích lỗi. Khi đo mốc E0 lần đầu, mình thấy điểm AP của lớp bus trên ảnh mô phỏng chỉ khoảng hai, trong khi trên ảnh thật là bốn mươi. Chênh quá lớn ở đúng một lớp, nên mình đi kiểm tra.

Bên trái là hai mươi bốn khung có nhãn bus trong SHIFT, viền cam. Gần như tất cả là xe van nhỏ kiểu Volkswagen, không có chiếc xe buýt lớn nào. Kích thước trung vị của các khung này chỉ khoảng bốn mươi sáu nhân hai mươi bảy điểm ảnh, còn nhỏ hơn cả khung xe hơi.

Bên phải là kết quả khi cho model gốc dự đoán trên một trăm bốn mươi khung bus của SHIFT: một nửa bị nhận là xe hơi, ba mươi hai phần trăm không phát hiện được, chỉ mười phần trăm được nhận đúng là bus. Tức là model không sai, mà SHIFT và BDD100K gọi cùng một loại xe bằng hai cái tên khác nhau. Trong BDD100K, xe van được gán là xe hơi.

Cách xử lý là ghép bus của SHIFT thành car, cùng quy ước với BDD100K và Virtual KITTI 2. Sau khi sửa, mình chuyển đổi lại SHIFT và đo lại E0: điểm trên ảnh mô phỏng tăng từ 33,8 lên 40,1. Hệ quả là từ giờ ảnh mô phỏng không còn xe buýt thật nào, nên model học từ mô phỏng sẽ không học được lớp bus. Đây là giới hạn của dữ liệu, không phải lỗi.

## Slide 9. Chưa train, model đã tốt hơn trên ảnh thật

Đây là kết quả của thí nghiệm E0, thí nghiệm đối chứng. E0 dùng nguyên model YOLO26s mà Ultralytics đã train sẵn trên bộ ảnh COCO, mình không train thêm gì, tức là không epoch nào. Mình chỉ đem model đó đi đo trên ảnh mô phỏng và ảnh thật, với sáu lớp chung.

Kết quả: trên ảnh mô phỏng, mAP@0.5 là 40,1. Trên ảnh thật là 45,8. Chênh là âm 5,7.

Con số âm này là hợp lý, không phải lỗi. COCO toàn là ảnh thật, nên model quen với ảnh thật hơn ảnh mô phỏng, và nhận ảnh thật tốt hơn khoảng 5,7 điểm.

Ý nghĩa của E0 là làm mốc so sánh. Nếu một model học từ ảnh mô phỏng mà vượt được con số 45,8 trên ảnh thật thì mới chứng minh ảnh mô phỏng thật sự giúp được. Mình cũng ghi chú rằng trước khi sửa nhãn bus, điểm trên ảnh mô phỏng chỉ là 33,8 và chênh là âm 12, vì nhãn bus bị lệch kéo điểm xuống. Khi báo cáo phải nói rõ E0 là model đã học từ ảnh thật COCO.

## Slide 10. Ban đêm kém hơn ban ngày 14 điểm

Mình tách kết quả E0 trên ảnh thật theo điều kiện chụp, dùng thuộc tính thời điểm có sẵn trong BDD100K.

Ban ngày, mAP là 49,3. Rạng sáng và chạng vạng là 46,9. Ban đêm chỉ còn 35,2, thấp hơn ban ngày khoảng mười bốn điểm. Ảnh đêm chiếm gần bốn mươi phần trăm tập kiểm tra, nên ánh sáng là điểm yếu lớn nhất của model gốc.

Bên phải là hai con số quan trọng cho mục tiêu pre-label, đo tại ngưỡng tin cậy 0,25. Recall là năm mươi hai phẩy sáu phần trăm: model chỉ tìm thấy hơn một nửa số vật thật một chút. Nghĩa là nếu dùng model gốc để pre-label, người gán nhãn vẫn phải vẽ tay gần một nửa số vật. Precision là bảy mươi sáu phẩy năm phần trăm: trong các khung model vẽ, khoảng ba phần tư là đúng, một phần tư còn lại phải xóa.

Hai con số này là mốc để so sánh. Một model dùng được cho pre-label thì cần nâng được recall lên cao hơn mức này.

## Slide 11. Train 25 epoch, mAP trên SHIFT ổn định từ epoch 13

Đây là thí nghiệm E1, baseline của đề tài: dạy model chỉ bằng ảnh mô phỏng SHIFT, không dùng ảnh thật.

Cấu hình: bắt đầu từ model YOLO26s đã pretrain trên COCO, train trên hai mươi nghìn ảnh SHIFT, ảnh đầu vào chín trăm sáu mươi điểm, batch tám vì card đồ họa chỉ có sáu gigabyte, hạt giống ngẫu nhiên cố định bằng không để chạy lại được.

Biểu đồ bên trái là mAP trên tập kiểm tra SHIFT sau mỗi epoch. Model học nhanh trong mười lăm epoch đầu: từ 68 lên 77,7, rồi đi ngang quanh 77 cho đến epoch hai mươi lăm. Vì vậy dừng ở hai mươi lăm epoch là hợp lý.

Một chi tiết về cách làm: kế hoạch ban đầu là năm mươi epoch. Để rút ngắn thời gian, mình dừng sau epoch chín, đổi tổng số epoch xuống hai mươi lăm rồi cho chạy tiếp từ checkpoint đã lưu. Phần chín epoch đầu không bị mất. Mình đã thêm tùy chọn chạy tiếp này vào script train, và ghi chú rõ trong bảng kết quả là E1 train hai mươi lăm epoch, có dừng rồi chạy tiếp. Tổng thời gian khoảng mười hai giờ.

Lưu ý nhỏ: đường cong này đo trên SHIFT năm nghìn ảnh nên khác một chút so với con số 73,5 ở slide sau, vì con số đó đo trên cả SHIFT và Virtual KITTI.

## Slide 12. Giỏi trên mô phỏng, mất 3/4 điểm trên ảnh thật

Đây là kết quả chính của hôm nay, và là con số Sim2Real đầu tiên của đề tài.

Trên ảnh mô phỏng, E1 đạt mAP@0.5 là 73,5, tăng từ 40,1 của E0. Điều này dễ hiểu vì model vừa học đúng loại ảnh này.

Nhưng trên ảnh thật, E1 chỉ đạt 17,6. Chênh mAP là cộng 56 điểm, nghĩa là model mất khoảng ba phần tư độ chính xác khi chuyển từ ảnh mô phỏng sang ảnh thật. Nhìn ở thang khắt khe hơn, mAP@0.5:0.95, thì mất 85 phần trăm, từ 54,4 xuống 8,2.

Mình so với E0: E0 chưa học gì từ mô phỏng nhưng được 45,8 trên ảnh thật, còn E1 học xong chỉ được 17,6. Tức là chỉ học thuần ảnh mô phỏng không những chưa giúp mà còn làm model kém đi trên ảnh thật, giảm hơn 28 điểm so với model gốc.

Con số này nằm cùng cỡ với tài liệu tham khảo mà quy trình dẫn, bài RealDriveSim, họ báo cáo model chỉ train trên SHIFT đạt khoảng 15 phần trăm trên ảnh thật. Điều kiện đo không giống hệt nên chỉ để tham khảo, nhưng nó cho thấy điểm thấp như vậy là bình thường với model chỉ học mô phỏng.

Với đề tài, đây là baseline: nó cho thấy khoảng cách Sim2Real là rất lớn, và là mốc để các cải tiến về sau cố thu hẹp.

## Slide 13. Xe tải, xe máy, xe đạp giảm mạnh nhất

Slide này là điểm AP của từng lớp, mỗi lớp có ba cột. Cột xanh là E1 trên ảnh mô phỏng, cột cam là E1 trên ảnh thật, cột xám là E0, model gốc chưa train, trên ảnh thật. Lớp bus không vẽ vì sau khi ghép bus thành car, dữ liệu mô phỏng không còn xe buýt nào, nên không có điểm để so.

Cột xanh rất cao ở mọi lớp, từ 65 đến 87: model nhận ảnh mô phỏng rất tốt. Cột cam thì thấp hơn nhiều. Xe hơi giảm từ 87 xuống 45. Người đi bộ từ 77 xuống 36.

Đáng chú ý nhất là xe tải, xe máy và xe đạp: chỉ còn từ 7 đến 10 điểm trên ảnh thật, trong khi model gốc E0, cột xám, được 35 đến 40.

Mình có hai giả thuyết, chưa kiểm chứng riêng từng cái. Một là dữ liệu ít: trong SHIFT, xe máy chỉ có khoảng bảy nghìn box và xe đạp năm nghìn box, so với hơn sáu mươi nghìn box xe hơi. Hai là lệch định nghĩa nhãn: box xe đạp của SHIFT bao cả người lái, còn BDD100K tách riêng xe và người lái.

Điểm chung ở mọi lớp: cột cam đều thấp hơn cột xám, tức là E1 kém hơn model gốc trên ảnh thật ở tất cả các lớp.

## Slide 14. E1 chưa dùng để pre-label được

Vậy kết quả E1 cho mình biết điều gì?

Nhìn từ phía người gán nhãn: tại ngưỡng pre-label, recall của E1 là ba mươi ba phần trăm. Tức là cứ ba vật trong ảnh thì model chỉ vẽ sẵn được một, hai vật còn lại người vẫn phải vẽ tay. Model gốc E0 được hơn năm mươi hai phần trăm. Precision thì gần như giữ được, khoảng bảy mươi hai phần trăm. Nói cách khác, những gì E1 vẽ ra thì phần lớn là đúng, nhưng nó bỏ sót quá nhiều.

Ban đêm vẫn là điểm yếu: chỉ còn 11 điểm, so với 20,9 ban ngày.

Nhìn từ phía đề tài: kết quả này trả lời rằng chỉ học ảnh mô phỏng thì chưa đủ để pre-label ảnh thật. Model gốc chưa train còn tốt hơn. Cách hiểu hợp lý là khi học thuần ảnh mô phỏng, model thích nghi với kiểu ảnh đó và mất bớt khả năng nhận ảnh thật có được từ COCO.

Đây không phải là thất bại. Baseline thấp là điều đã dự đoán trước trong quy trình. Giá trị của nó là cho mình một mốc rõ ràng: mọi cải tiến sau này phải thu hẹp được mức chênh 56 điểm, và muốn thật sự có ích thì phải vượt 45,8 trên ảnh thật.

## Slide 15. Bốn điều rút ra đến hiện tại

Tóm lại, mình rút ra bốn điều.

Một, khoảng cách giữa mô phỏng và ảnh thật là rất lớn. Model mất khoảng bảy mươi sáu phần trăm mAP khi chuyển sang ảnh thật.

Hai, học thuần ảnh mô phỏng chưa có lợi. Trên ảnh thật, E1 còn thấp hơn model gốc chưa train.

Ba, bài học về dữ liệu: phải kiểm tra định nghĩa nhãn trước khi train. Nhãn bus của SHIFT thực ra là xe van, mình đã sửa. Nhãn xe đạp của SHIFT bao cả người lái, điểm này mình đã biết nhưng chưa xử lý.

Bốn, có ba giới hạn cần nói thẳng. Dữ liệu mô phỏng không có xe buýt thật, nên điểm lớp bus của E1 trên ảnh thật bằng không. Nếu chỉ tính năm lớp còn lại thì điểm trên ảnh thật là khoảng 21, chênh khoảng 52 điểm, kết luận không đổi. Mình mới có SHIFT val, phải tách ra để train. Và nhãn BDD100K là bản 2018.

## Slide 16. Mọi con số đều tra lại được trong repo

Cuối cùng là bằng chứng. Mọi con số mình vừa trình bày đều tra lại được trong repo.

Thư mục notebooks ghi lại từng bước. Mỗi lần chạy script đều tự sinh một file log, ghi lệnh đã chạy, thời điểm, phiên bản code và toàn bộ kết quả in ra. File results.csv là bảng tổng hợp, có các dòng E0 và E1. Thư mục configs chứa bảng ghép lớp và danh sách ảnh của từng tập, để người khác chạy lại trên đúng dữ liệu đó.

Ba bộ dữ liệu đều dùng cho mục đích học tập, phi thương mại, theo giấy phép ghi ở cuối slide.

Phần trình bày của mình đến đây là hết. Cảm ơn mọi người đã lắng nghe, mình sẵn sàng trả lời câu hỏi.
