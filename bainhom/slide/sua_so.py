from pptx import Presentation
from pptx.util import Inches as I,Pt
import copy
def sh(s,n): return next(x for x in s.shapes if x.name==n)
def thay(P,L,notes=()):
    dem={a:0 for a,_ in L}
    for s in P.slides:
        for x in s.shapes:
            if x.has_text_frame:
                for p in x.text_frame.paragraphs:
                    for r in p.runs:
                        for a,b in L:
                            if a in r.text: r.text=r.text.replace(a,b);dem[a]+=1
    for s in P.slides:
        if s.has_notes_slide:
            t=n=s.notes_slide.notes_text_frame.text
            for a,b in notes: n=n.replace(a,b)
            if n!=t: s.notes_slide.notes_text_frame.text=n
    print(dem);assert all(dem.values())
def tit(x,lines,size,sp):
    p=x.text_frame.paragraphs[0];p.runs[0].text=lines[0];p.runs[0].font.size=Pt(size);p.line_spacing=Pt(sp)
    for t in lines[1:]:
        q=copy.deepcopy(p._p);x.text_frame._txBody.append(q);x.text_frame.paragraphs[-1].runs[0].text=t
# ---- slide chinh
f='Sim2Real_slide_ket_qua_font_chuan.pptx';P=Presentation(f);S=list(P.slides)
x=sh(S[0],'Text 1');tit(x,['Pre-label dữ liệu thật','bằng model học từ','dữ liệu mô phỏng'],38,50)
y=sh(S[0],'Text 2').text_frame.paragraphs[0];y.runs[0].text='Sim2Real Auto Pre-Label Studio'
for r in y.runs[1:]: r._r.getparent().remove(r._r)
p=sh(S[2],'Điểm trên ảnh thật').text_frame.paragraphs
p[0].runs[0].text='16,8 → 36,5%';p[0].runs[0].font.size=Pt(34);p[2].runs[0].text='mAP@0.5, chưa dùng nhãn BDD100K nào'
thay(P,[('Điểm ảnh thật tăng gấp 2,2 lần so với baseline','Điểm ảnh thật tăng từ 16,8% lên 36,5%'),
 ('v4 so với gán từ đầu, chưa dùng nhãn thật nào','v4 so với gán từ đầu, chưa dùng nhãn BDD100K nào'),
 ('Chỉnh màu giống camera thật','Chỉnh màu và thêm nhãn nháp'),('Thêm 5.000 ảnh SHIFT, nhiều xe tải','Thêm ảnh SHIFT, nhiều xe tải'),
 ('Khung trùng từ 50% trở lên được coi là dùng được.','Trùng từ 50% coi là dùng được; ngưỡng tin cậy car 0,25, truck 0,30.')],
 [('chưa dùng nhãn thật nào để học','chưa dùng nhãn BDD100K nào để học'),('chưa dùng nhãn thật để học','chưa dùng nhãn BDD100K để học'),
  ('chưa dùng nhãn thật nào','chưa dùng nhãn BDD100K nào'),('tăng gấp 2,2 lần khi chưa có nhãn thật','tăng từ 16,8% lên 36,5% khi chưa dùng nhãn BDD100K'),
  ('thêm 5.000 ảnh SHIFT','thêm khoảng 5.000 ảnh SHIFT')])
def them(i,t): n=S[i].notes_slide.notes_text_frame;n.text=n.text+'\n'+t
them(4,'Nói chính xác: “chưa dùng nhãn BDD100K”, không nói “chưa từng học ảnh thật”, vì v1 đến v4 khởi đầu từ trọng số COCO (có ảnh thật).\nĐiểm phụ thuộc bộ ảnh: 36,5% là trên 2.996 ảnh nhóm chọn. Chấm lại v4 trên đủ 10.000 ảnh BDD val được 31,9%: ban ngày 36,9%, ban đêm 22,5%.')
them(9,'Kết quả phụ thuộc ngưỡng tin cậy. Ở ngưỡng 0,15 (mặc định trên web): v4 bớt 25,4%, v5 bớt 33,0%, vì v5 vẽ thừa nhiều hơn. Số trên slide dùng ngưỡng car 0,25 và truck 0,30.')
c=next(x for x in S[9].shapes if x.has_chart).chart
from pptx.chart.data import CategoryChartData
for pt in c.part._element.iter('{http://schemas.openxmlformats.org/drawingml/2006/chart}v'):
    if pt.text=='v4 · 0 nhãn thật': pt.text='v4 · 0 nhãn BDD'
import io,openpyxl
wb=c.part.chart_workbook.xlsx_part;w=openpyxl.load_workbook(io.BytesIO(wb.blob))
for row in w.active.iter_rows():
    for q in row:
        if q.value=='v4 · 0 nhãn thật': q.value='v4 · 0 nhãn BDD'
b=io.BytesIO();w.save(b);wb._blob=b.getvalue()
P.core_properties.title='Pre-label dữ liệu thật bằng model học từ dữ liệu mô phỏng'
P.save('Sim2Real_slide_ban_cuoi.pptx')
# ---- thumbnail + diagram
f='Sim2Real_thumbnail_diagram.pptx';P=Presentation(f);s=P.slides[0]
e=sh(s,'Số nhấn')._element;e.getparent().remove(e)
x=sh(s,'Text 1');x.top,x.width,x.height=I(4.55),I(12.3),I(1.5);tit(x,['Pre-label dữ liệu thật bằng model','học từ dữ liệu mô phỏng'],44,54)
a=sh(s,'Phụ đề');a.top,a.width=I(6.2),I(12.3);r=a.text_frame.paragraphs[0].runs[0];r.text='Sim2Real · Virtual KITTI 2 / SHIFT → BDD100K';r.font.size=Pt(20)
sh(s,'Đội').top=I(6.75);sh(s,'Đội').text_frame.paragraphs[0].runs[0].text='N3-10A · Đội 009 · 1 làm 4 phá'
thay(P,[('0 nhãn thật','0 nhãn BDD100K')]);P.save(f)
