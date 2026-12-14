# Bản 11 trang: thay số chưa có log bằng số chấm lại trong ket_qua_cham_lai.md, xếp lại thứ tự
from pptx import Presentation
from pptx.chart.data import CategoryChartData
P=Presentation('truoc_loc_so.pptx');S=list(P.slides)
sh=lambda s,n:next(x for x in s.shapes if x.name==n)
def dat(x,*t):
    for p,v in zip(x.text_frame.paragraphs,t):
        if v is None: continue
        p.runs[0].text=v
        for r in p.runs[1:]: r._r.getparent().remove(r._r)
def note(s,*c):
    n=s.notes_slide.notes_text_frame;t=n.text
    for a,b in c:
        assert t.count(a)>=1,a;t=t.replace(a,b)
    n.text=t
KT='Số chấm lại trên BDD100K val, đã bỏ 2.402 ảnh nghi trùng ảnh học của nhóm, còn 7.598 ảnh: Model 1 55,0%, v5 58,5%, hơn 3,6 điểm (khoảng 95%: 2,9 đến 4,2; tính từ số chưa làm tròn). Nguồn: ket_qua_cham_lai.md.'
s=S[2];dat(sh(s,'Ảnh trời mưa'),'+3,6 điểm','Khi học thêm mô phỏng','So với chỉ học ảnh thật, đo trên 7.598 ảnh')
note(s,('Hai: đã có ảnh thật mà thêm mô phỏng thì ảnh mưa hơn 2,4 điểm.','Hai: đã có ảnh thật mà học thêm mô phỏng thì hơn 3,6 điểm.'))
s.notes_slide.notes_text_frame.text+='\n'+KT
s=S[6];dat(sh(s,'Text 1'),'Học thêm mô phỏng: hơn 3,6 điểm')
c=sh(s,'Model 1 và v5 theo điều kiện').chart;d=CategoryChartData();d.categories=['Ngày, không nắng','Mưa','Đêm']
d.add_series('Model 1 · chỉ ảnh thật',(61.7,55.7,44.9));d.add_series('v5 · thêm mô phỏng',(65.2,59.3,48.1));c.replace_data(d)
dat(sh(s,'Cách chấm'),'mAP@0.5, không TTA, chấm lại trên BDD100K val. Mức hơn tính từ số chưa làm tròn.')
dat(sh(s,'Nắng · 500 ảnh'),'Ngày, không nắng · 2.856 ảnh','+3,5');dat(sh(s,'Mưa / sương · 1.000 ảnh'),'Mưa · 738 ảnh','+3,6');dat(sh(s,'Đêm · 1.000 ảnh · gần như ngang'),'Đêm · 3.929 ảnh','+3,3')
s.notes_slide.notes_text_frame.text='(50 giây) Khi đã có ảnh thật, thêm mô phỏng có giúp không? Model 1 chỉ học ảnh thật. v5 học ảnh thật, kế thừa v4 và thêm ảnh mô phỏng. v5 hơn ở cả ba điều kiện: ban ngày không nắng 3,5 điểm, mưa 3,6 điểm, ban đêm 3,3 điểm. Tính chung 7.598 ảnh thì hơn 3,6 điểm.\n'+KT+'\nKhoảng 95%: ngày không nắng 2,6 đến 4,6; mưa 1,9 đến 5,5; đêm 1,9 đến 5,0. Có ảnh vừa đêm vừa mưa nên hai nhóm trùng nhau một phần.\nSố trên web (+1,8, +2,4, +0,4) là chấm trên bộ ảnh nhỏ hơn và chưa có log, nên slide không dùng. Nếu bị hỏi vì sao khác web, nói đúng như vậy.\nNếu bị hỏi có chắc nhờ mô phỏng không: v5 khác Model 1 ở nhiều điểm (kế thừa v4, thêm ảnh mô phỏng, thêm bản sao làm tối/mưa), nên đây là hiệu quả của cả cách làm, chưa tách riêng được phần mô phỏng.'
note(S[9],('v5 có học 2.000 ảnh thật','v5 có học ảnh thật'))
s=S[10];dat(sh(s,'Làm được'),None,'Thêm mô phỏng +3,6 điểm, xe tải 0,9 → 21,4%');dat(sh(s,'Cần làm tiếp'),None,'Ban đêm v5 mới 48,1%, ban ngày không nắng 65,2%')
note(s,('Mô phỏng có ích nhất khi kết hợp với một ít ảnh thật, rõ nhất ở ảnh mưa. Việc tiếp theo là ban đêm.','Mô phỏng có ích khi đi cùng ảnh thật: hơn 3,6 điểm so với chỉ học ảnh thật. Việc tiếp theo là ban đêm, v5 mới đạt 48,1%.'))
L=P.slides._sldIdLst;e=list(L);L.remove(e[9]);L.insert(6,e[9])  # đầu ra 2 ngay sau đầu ra 1
P.save('Sim2Real_slide_ban_cuoi.pptx')
# nhãn trên cột là chữ gõ sẵn nên phải đổi theo dữ liệu mới; thẻ Đêm cùng màu thẻ Ngày
from copy import deepcopy
A='{http://schemas.openxmlformats.org/drawingml/2006/main}';C='{http://schemas.openxmlformats.org/drawingml/2006/chart}'
s=S[6];c=sh(s,'Model 1 và v5 theo điều kiện').chart
for q,V in zip(c._chartSpace.iter(C+'ser'),((61.7,55.7,44.9),(65.2,59.3,48.1))):
    n=0
    for l in q.iter(C+'dLbl'):
        i=int(l.find(C+'idx').get('val'));t=list(l.iter(A+'t'))
        if t:
            t[0].text=f'{V[i]:.1f}'.replace('.',',');n+=1
            for x in t[1:]: x.text=''
    print('nhãn đã sửa',n)
a,b=sh(s,'Ngày, không nắng') if any(x.name=='Ngày, không nắng' for x in s.shapes) else sh(s,'Nắng · 500 ảnh'),sh(s,'Đêm · 1.000 ảnh · gần như ngang')
x,y=a.text_frame.paragraphs[1].runs[0]._r,b.text_frame.paragraphs[1].runs[0]._r
y.replace(y.find(A+'rPr'),deepcopy(x.find(A+'rPr')))
P.save('Sim2Real_slide_ban_cuoi.pptx')
# ghi rõ nguồn điểm v1 đến v3
s=S[4];n=s.notes_slide.notes_text_frame;n.text=n.text+'\nNguồn: điểm ảnh thật của v4 (36,54%) có trong notebook Pilot 6. Điểm của v1, v2, v3 và điểm mô phỏng gộp lấy từ bảng kết quả của nhóm, chưa có notebook trong tay. Xin nhóm gửi notebook baseline trước khi trình bày.'
P.save('Sim2Real_slide_ban_cuoi.pptx')
# theo code trong notebooks_full_v1_to_v5: SHIFT vào từ v2; v3 là ảnh 960 + tăng ảnh có xe tải; v4 có nhãn nháp trên ảnh thật
import io,openpyxl
def doi_chart(c,cu,moi):
    n=0
    for v in c.part._element.iter(C+'v'):
        if v.text==cu: v.text=moi;n+=1
    wb=c.part.chart_workbook.xlsx_part;w=openpyxl.load_workbook(io.BytesIO(wb.blob))
    for row in w.active.iter_rows():
        for q in row:
            if q.value==cu: q.value=moi
    b=io.BytesIO();w.save(b);wb._blob=b.getvalue();assert n,cu
for i in (4,5):
    c=next(x for x in S[i].shapes if x.has_chart).chart
    doi_chart(c,'v2 · Chỉnh màu','v2 · Thêm SHIFT');doi_chart(c,'v3 · Thêm SHIFT','v3 · Ảnh nét 960')
dat(sh(S[5],'Cải tiến v2'),None,'Thêm SHIFT, chỉnh màu, nhãn nháp');dat(sh(S[5],'Cải tiến v3'),None,'Ảnh nét 960, tăng ảnh có xe tải')
note(S[5],('v2 chỉnh màu và thêm nhãn nháp: 4,8%. v3 thêm khoảng 5.000 ảnh SHIFT và tăng ảnh lên 960: 9,2%.','v2 thêm ảnh SHIFT, chỉnh màu giống ảnh thật và thêm nhãn nháp: 4,8%. v3 tăng ảnh lên 960 và tăng số ảnh SHIFT có xe tải: 9,2%.'))
x=sh(S[7],'Cột v4');t=x.text_frame.paragraphs[0];assert 'chỉ mô phỏng' in x.text_frame.text
for r in t.runs: r.text=r.text.replace('chỉ mô phỏng','0 nhãn BDD')
for s in (S[2],S[6]): note(s,('nghi trùng ảnh học của nhóm','ban ngày trời quang, vì 2.000 ảnh học của Model 1 và v5 lấy từ nhóm ảnh này (đã đối chiếu code)'))
n=S[4].notes_slide.notes_text_frame;n.text=n.text.split('\nNguồn: điểm ảnh thật của v4')[0]+'\nNguồn: điểm ảnh thật của v4 (36,54%) có trong notebook Pilot 6. Điểm của v1, v2, v3 và điểm mô phỏng gộp lấy từ bảng kết quả của nhóm; đã có code (notebook 01 đến 05) nhưng các notebook đó chưa lưu kết quả chạy.\nLưu ý khi bị hỏi về mức chênh: 5.688 ảnh mô phỏng gồm 5.022 ảnh VKITTI 2 Scene 20 và 666 ảnh SHIFT. Theo code, 666 ảnh SHIFT này nằm trong bộ ảnh học của v3 và của Pilot 5 (bản mà v4 học tiếp), nên điểm mô phỏng của v3, v4 có thể cao hơn thực tế, kéo theo mức chênh 30,8 cũng có thể cao hơn thực tế. Điểm ảnh thật không bị ảnh hưởng. Riêng VKITTI 2, v4 đạt 53,5%.\nv2 đến v4 có học thêm ảnh BDD100K KHÔNG nhãn (model tự gán nhãn nháp), nên nói “chưa dùng nhãn BDD100K”, không nói “chỉ học mô phỏng”.'
P.save('Sim2Real_slide_ban_cuoi.pptx')
