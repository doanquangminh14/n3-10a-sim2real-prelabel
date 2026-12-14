from pptx import Presentation
P=Presentation('Sim2Real_slide_ban_cuoi.pptx');S=list(P.slides)
L=P.slides._sldIdLst;ids=list(L)
def sh(s,n): return next(x for x in s.shapes if x.name.startswith(n))
def dat(s,n,*t):
    for p,v in zip(sh(s,n).text_frame.paragraphs,t): p.runs[0].text=v
dat(S[1],'Text 0','N3-10A · PRE-LABEL DỮ LIỆU THẬT BẰNG MODEL HỌC TỪ DỮ LIỆU MÔ PHỎNG · ĐỘI 009')
dat(S[9],'Text 1','Đã có ảnh thật, thêm mô phỏng thì được gì?')
dat(S[9],'Bước Kéo','1   Model 1','Chỉ học ảnh thật')
dat(S[9],'Bước Model','2   Model 2 v2 (v5)','Ảnh thật, thêm mô phỏng')
dat(S[9],'Bước Tải','3   Người chỉ sửa chỗ sai','Tải nhãn về CVAT hoặc Label Studio')
N={1:('0:00 – 0:45','Chào anh chị, em đại diện đội 009. Muốn dạy model nhận ra xe thì phải có ảnh đã gán nhãn, tức là có người ngồi vẽ khung quanh từng chiếc xe. Việc này rất tốn công. Trong khi đó ảnh mô phỏng thì máy tạo ra, có sẵn nhãn.\nNên nhóm em làm ba bước. Một, cho model học từ ảnh mô phỏng. Hai, để model vẽ nháp lên ảnh thật. Ba, người chỉ sửa chỗ sai. Ví dụ ở ảnh này, người giữ 5 khung, xóa 1 và vẽ thêm 4.\nNhóm em đo hai thứ: điểm chênh bao nhiêu khi sang ảnh thật, và sửa nháp đỡ được bao nhiêu việc.',''),
4:('0:45 – 1:40','Đầu ra thứ nhất là điểm nhận diện. Chấm xanh là điểm trên ảnh thật, chấm trắng là điểm trên ảnh mô phỏng.\nBản đầu tiên được 16,8 phần trăm trên ảnh thật. Sau bốn bản thì lên 36,5 phần trăm, mà chưa dùng nhãn BDD100K nào. Nhóm em đã thêm bộ ảnh SHIFT, tăng độ nét ảnh, và dán thêm hơn sáu nghìn xe tải vào ảnh học.\nNhưng mức chênh vẫn còn, 30,8 điểm. Tức là model vẫn làm tốt trên mô phỏng hơn hẳn ảnh thật. Vậy có bản nháp rồi sửa thì có đỡ công hơn gán từ đầu không?',
 'Nếu bị hỏi: mức chênh TĂNG từ 25,6 lên 30,8 vì điểm mô phỏng tăng nhanh hơn điểm ảnh thật. v1 đến v4 khởi đầu từ trọng số COCO, có ảnh thật. Trên đủ 10.000 ảnh BDD val, v4 đạt 31,9%.\n666 trong 5.688 ảnh mô phỏng để chấm có trong ảnh học của v3 và Pilot 5 (bản mà v4 học tiếp), nên mức chênh 30,8 có thể cao hơn thực tế. Điểm ảnh thật không bị ảnh hưởng.\nv2 đến v4 có học ảnh BDD100K KHÔNG nhãn (model tự gán nháp): nói “chưa dùng nhãn BDD100K”, đừng nói “chỉ học mô phỏng”.\nNếu bị hỏi so với model tải sẵn: YOLO11m gốc học từ COCO đạt 53,7% trên 7.598 ảnh, CAO HƠN v4. Nên đừng nói mô phỏng là cách tốt nhất khi chưa có nhãn. Model 2 v2 đạt 58,5%, cao hơn model gốc.'),
6:('1:40 – 2:55','Câu trả lời là có. Đây là đầu ra thứ hai, công sửa nhãn. Nhóm em bấm giờ thật. Gán từ đầu mất trung bình 75 giây một ảnh. Sửa từ bản nháp chỉ mất 44 giây, bớt 41 phần trăm thời gian. Đây là đo một lần, mỗi cách 20 ảnh khác nhau, nên em coi là kết quả bước đầu.\nĐể chắc hơn, nhóm em đếm trên gần 7.600 ảnh xem người phải vẽ thêm hoặc xóa bao nhiêu khung. Model chưa dùng nhãn BDD100K nào đã giúp bớt 26 phần trăm. Cho học ảnh thật thì bớt khoảng 46 phần trăm, có thêm mô phỏng hay không thì số khung cũng gần ngang nhau.',
 'Hai nhóm là 20 ảnh KHÁC NHAU của BDD100K, đo một lần, nên đừng nói con số 41% đúng cho mọi bộ ảnh.\nChưa đánh giá độ chính xác của nhãn sau khi sửa. Báo cáo chưa ghi nháp do model nào vẽ và ai gán: hỏi người đo trước khi trình bày, và đừng nói 41% là nhờ mô phỏng.\nĐừng nói 46,5% là nhờ mô phỏng: Model 1 chỉ học ảnh thật cũng bớt 45,8%. Ở ngưỡng 0,15: v4 bớt 25,4%, v5 bớt 33,0%.'),
9:('2:55 – 4:15','Vậy đã có ảnh thật rồi, thêm mô phỏng thì được gì? Em cho xem hai model trên cùng một ảnh.\n[Chỉ Model 1] Model 1 chỉ học ảnh thật. Ở ảnh này nó bỏ sót cả chiếc xe tải bên phải.\n[Chỉ Model 2] Model 2 học ảnh thật và có thêm mô phỏng, thì nhận ra chiếc xe tải đó.\n[Chỉ chỗ còn sót] Vẫn còn vài xe bị sót, nhưng người chỉ cần vẽ thêm, không phải làm lại từ đầu.\nEm nói rõ: đây là ảnh nhóm em chọn để dễ thấy. Nhưng chấm trên gần 7.600 ảnh, Model 2 vẫn hơn Model 1 là 3,6 điểm.',
 'Nếu chạy web: ảnh anh_demo/model1_v5/1_xe_tai_lon.jpg, tab So sánh 2 Model, trái Model 1, phải Model 2 v2, ngưỡng 0,25, chạy thử trước một lần. Mạng lỗi: mở anh_demo/model1_v5/so_sanh_model1_v5.png.\nModel 2 v2 (v5) còn khởi đầu từ v4, nên khác biệt đến từ cả v4 lẫn ảnh mô phỏng thêm vào.\nĐiểm chấm lại trên 7.598 ảnh: Model 1 55,0%, Model 2 v2 58,5%, hơn 3,6 điểm (khoảng 95%: 2,9 đến 4,2; tính từ số chưa làm tròn). Mưa +3,6, đêm +3,3. Không dùng số +1,8, +2,4, +0,4 trên web: chưa có log đối chứng.\nKhông đọc số “ước tính tiết kiệm” trên web: đó là công thức, không phải đo.'),
10:('4:15 – 5:00','Tóm lại ba ý. Một, điểm trên ảnh thật tăng từ 16,8 lên 36,5 phần trăm khi chưa dùng nhãn BDD100K. Hai, sửa từ nháp bớt 41 phần trăm thời gian trong lần đo của nhóm em. Ba, đã có ảnh thật mà học thêm mô phỏng thì hơn 3,6 điểm. Tức là mô phỏng có ích khi đi cùng ảnh thật, chứ chưa thay được ảnh thật.\nViệc cần làm tiếp là ban đêm, vì ban đêm Model 2 mới đạt 48 phần trăm, còn ban ngày là 65. Em cảm ơn anh chị.','Ban đêm 48,1% trên 3.929 ảnh, ban ngày không nắng 65,2% trên 2.856 ảnh, đều là Model 2 v2 (v5).')}
tong=0
for i,(t,noi,phu) in N.items():
    tong+=len(noi.split());S[i].notes_slide.notes_text_frame.text=f'({t})\n{noi}'+(f'\n\n--- KHÔNG ĐỌC ---\n{phu}' if phu else '')
    print(t,len(noi.split()),'tiếng')
print('tong',tong)
for i,e in enumerate(ids):
    if i not in N: P.part.drop_rel(e.rId);L.remove(e)
P.save('Sim2Real_5_phut_moi.pptx')
