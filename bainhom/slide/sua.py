import zipfile,os,copy
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Inches as I,Pt
from pptx.dml.color import RGBColor as C
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE,XL_LEGEND_POSITION,XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
OUT='Sim2Real_slide_sua.pptx'
with zipfile.ZipFile('_tam.pptx','w',zipfile.ZIP_DEFLATED) as z:
    fs=[p for p in Path('un').rglob('*') if p.is_file()]
    fs.sort(key=lambda p:p.name!='[Content_Types].xml')
    for p in fs: z.write(p,p.relative_to('un').as_posix())
P=Presentation('_tam.pptx');S=list(P.slides)
INK,TEAL,TD,ORG,GRY,CARD='0E1A24','14B8A6','0B7A6E','B8571A','4A5568','E8ECE6'
F='Be Vietnam Pro'
def sh(s,n): return next(x for x in s.shapes if x.name==n)
def runs(par,*t):
    r=list(par.runs)
    for a,b in zip(r,t): a.text=b
    for a in r[len(t):]: a._r.getparent().remove(a._r)
def tx(s,n,*t): runs(sh(s,n).text_frame.paragraphs[0],*t)
def rm(s,*ns):
    for n in ns:
        e=sh(s,n)._element; e.getparent().remove(e)
def pos(x,l=None,t=None,w=None,h=None):
    for k,v in zip(('left','top','width','height'),(l,t,w,h)):
        if v is not None: setattr(x,k,I(v))
def box(s,x,y,w,h,paras,name,fill=None,anchor=None,rad=.06):
    if fill:
        b=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,I(x),I(y),I(w),I(h));b.adjustments[0]=rad
        b.fill.solid();b.fill.fore_color.rgb=C.from_string(fill);b.line.fill.background();b.shadow.inherit=False
        m=.2
    else: b=s.shapes.add_textbox(I(x),I(y),I(w),I(h));m=0
    b.name=name;tf=b.text_frame;tf.word_wrap=True
    tf.margin_left=tf.margin_right=I(m);tf.margin_top=tf.margin_bottom=I(m*.6)
    tf.vertical_anchor=anchor or MSO_ANCHOR.TOP
    for i,rs in enumerate(paras):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.alignment=1
        for t,sz,bd,col in rs:
            r=p.add_run();r.text=t;r.font.size=Pt(sz);r.font.bold=bd;r.font.name=F;r.font.color.rgb=C.from_string(col)
    return b
def note(s,t): s.notes_slide.notes_text_frame.text=t
def cell(t,r,c,*x): runs(t.cell(r,c).text_frame.paragraphs[0],*x)

# 2 muc tieu: bo "gap doi" chua do
s=S[1]; tx(s,'Text 15','Con người không bị thay thế mà được ','hỗ trợ gán nhãn nhanh hơn',': chỉ chỉnh sửa khung nháp thay vì tự vẽ toàn bộ từ đầu.')

# 3 khac biet
s=S[2]
tx(s,'Text 0','ĐIỂM KHÁC BIỆT CỦA DỰ ÁN'); tx(s,'Text 1','Có model gán nhãn trước khi có nhãn thật')
rm(s,'Text 6','Text 11')
D=[('Shape 2','Text 3','Text 4','Text 5','0 nhãn thật','Vẫn tạo được model',
    'Học từ ảnh mô phỏng có sẵn nhãn. Độ chính xác trên ảnh thật tăng từ 16,8% (v1) lên 36,5% (v4).',TD),
   ('Shape 7','Text 8','Text 9','Text 10','+2,4 điểm','Nhận xe dưới mưa tốt hơn',
    'So với model chỉ học cùng 2.000 ảnh thật trời nắng: 59,2% lên 61,7%. Không có ảnh mưa thật nào được gán nhãn.',TD),
   ('Shape 12','Text 13','Text 14','Text 15','1 trang web','Dùng ngay, không cài đặt',
    'Kéo ảnh vào, model vẽ khung nháp, tải file nhãn về để sửa tiếp. Ảnh không rời khỏi máy.',TEAL)]
for k,(c,a,b,d,big,h,t,col) in enumerate(D):
    x=.9+k*3.96
    pos(sh(s,c),x,2.2,3.62,2.95); 
    pos(sh(s,a),x+.25,2.42,3.2,.75);pos(sh(s,b),x+.25,3.25,3.2,.4);pos(sh(s,d),x+.25,3.68,3.15,1.4)
    tx(s,a,big);tx(s,b,h);tx(s,d,t)
    r=sh(s,a).text_frame.paragraphs[0];r.line_spacing=Pt(44);r.runs[0].font.size=Pt(34);r.runs[0].font.name=F
    sh(s,b).text_frame.paragraphs[0].runs[0].font.size=Pt(16)
    sh(s,d).text_frame.paragraphs[0].runs[0].font.size=Pt(14)
    sh(s,d).text_frame.paragraphs[0].runs[0].font.bold=False
box(s,.9,5.45,5.63,1.15,[[('Cách thường',14,True,INK)],[('Thu ảnh → gán tay toàn bộ → mới có model',14,False,GRY)]],'Cách thường',CARD,MSO_ANCHOR.MIDDLE)
box(s,6.8,5.45,5.65,1.15,[[('Cách của đội',14,True,TD)],[('Model vẽ nháp trước → người chỉ sửa → model giỏi hơn',14,False,INK)]],'Cách của đội','D6F1ED',MSO_ANCHOR.MIDDLE)
note(s,'(40 giây) Điểm khác biệt của bọn em gồm 3 ý. Một là chưa cần nhãn thật nào vẫn có model để vẽ khung nháp, vì model học từ ảnh mô phỏng đã có sẵn nhãn. Hai là với cùng 2.000 ảnh thật trời nắng, v5 nhận xe dưới mưa tốt hơn model chỉ học ảnh thật 2,4 điểm, dù không có ảnh mưa thật nào được gán nhãn. Ba là đã đóng gói thành web dùng được ngay.\nNếu bị hỏi “có chắc là nhờ mô phỏng không?”: v5 vừa kế thừa v4, vừa có thêm ảnh mô phỏng và bản sao làm tối/mưa, nên đây là kết quả của cả cách làm, bọn em chưa tách riêng được phần của mô phỏng.')

# 4 du lieu
s=S[3]; tx(s,'Text 10','BDD100K không nhãn',' · chỉ chỉnh màu, tạo nhãn nháp'); tx(s,'Text 11','4.000')
n=s.notes_slide.notes_text_frame; n.text=n.text.replace('1.000 ảnh thật BDD100K chỉ dùng','4.000 ảnh thật BDD100K không nhãn (1.000 + 3.000) chỉ dùng').replace('666 ảnh từ 20% video SHIFT','666 ảnh từ video SHIFT')

# 5 bon phien ban
s=S[4]; tx(s,'Text 1','Điểm trên ảnh thật tăng từ 16,8% lên 36,5%')
t=sh(s,'Table 0').table
cell(t,1,1,'Học từ 1 nguồn mô phỏng (VKITTI 2) → phát hiện “mù” ','xe tải',' (0,9%)')
cell(t,1,2,'42,4%');cell(t,1,3,'16,8%');cell(t,1,4,'25,6')
cell(t,2,2,'43,4%');cell(t,2,3,'23,6% ','+6,8');cell(t,2,4,'19,9')
cell(t,3,2,'63,7%');cell(t,3,3,'31,1% ','+7,5');cell(t,3,4,'32,6')
cell(t,4,2,'67,4%');cell(t,4,3,'36,5% ','+5,4');cell(t,4,4,'30,9')
cards=[('×2,2','Ảnh thật: v4 so với v1',TD),('0,9 → 21,4%','Riêng xe tải trên ảnh thật',ORG),('0','Nhãn thật dùng để học v1 → v4',TD)]
for k,(a,b,col) in enumerate(cards):
    box(s,.9+k*3.96,5.75,3.6,1.1,[[(a,22,True,col)],[(b,12,False,GRY)]],f'Số chính {k+1}',CARD,MSO_ANCHOR.MIDDLE)
t0=sh(s,'Table 0'); t0.top=I(2.0)
note(s,'(1 phút) Theo đúng yêu cầu đề tài, bọn em đo độ chênh mAP giữa ảnh mô phỏng và ảnh thật qua 4 phiên bản, chưa dùng nhãn thật nào để học. v1 chỉ đạt 16,8% trên ảnh thật và gần như không thấy xe tải. v2 chỉnh màu, ánh sáng cho giống camera thật: 23,6%. v3 thêm nguồn mô phỏng SHIFT và ảnh nét hơn: 31,1%. v4 đạt 36,5%, gấp 2,2 lần v1; riêng xe tải từ 0,9% lên 21,4%.\nVì sao độ chênh v4 (30,9) vẫn lớn hơn v1 (25,6)? Vì điểm trên ảnh mô phỏng còn tăng nhanh hơn. Điểm trên ảnh thật mới là thứ cần nhìn: nó tăng đều qua cả 4 bản.\nSố dự phòng: v4 nếu bật TTA (chấm nhiều góc) đạt 37,9%, xe tải 22,4%. v1 nếu học từ đầu, không dùng trọng số có sẵn: 10,5%.')

# 6 demo
s=S[5]; tx(s,'Text 19','“Pre-label không cần chính xác 100%: model vẽ sẵn những khung đúng, người gán nhãn chỉ sửa những chỗ lệch.”')
n=s.notes_slide.notes_text_frame; n.text=n.text.replace('vẽ sẵn phần lớn khung đúng, người gán nhãn chỉ chỉnh sửa nhẹ trong 1–2 giây là xong bức ảnh.','vẽ sẵn những khung đúng, người gán nhãn chỉ sửa những chỗ lệch.').replace('Câu nối sang Slide 5','Câu nối sang slide sau')

# 7 v4->v5
s=S[6]; tx(s,'Text 1','Cùng 2.000 ảnh thật, giữ thêm mô phỏng: ảnh mưa tăng 2,4 điểm')
tx(s,'Text 2','v4 · chỉ mô phỏng: 36,5%'); tx(s,'Text 6','v5 · v4 + ảnh thật + mô phỏng mưa/đêm')
t=sh(s,'Table 0').table
cell(t,0,3,'Mức tăng (điểm)')
cell(t,1,1,'64,3%');cell(t,1,2,'66,1%');cell(t,1,3,'+1,8')
cell(t,2,1,'59,2%');cell(t,2,2,'61,7%');cell(t,2,3,'+2,4')
cell(t,3,1,'48,7%');cell(t,3,2,'49,1%');cell(t,3,3,'+0,4 ','gần như ngang')
tx(s,'Text 7','mAP@0.5 trung bình car + truck, không TTA. Cả 2 model học cùng 2.000 ảnh thật trời nắng, cùng kiến trúc.')
rm(s,'Text 8','Text 9','Shape 10','Text 11','Text 12','Shape 13','Text 14','Text 15')
cd=CategoryChartData();cd.categories=['Nắng','Mưa / sương','Đêm'];cd.add_series('Chỉ ảnh thật',(64.3,59.2,48.7));cd.add_series('v5',(66.1,61.7,49.1))
g=s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,I(8.45),I(3.2),I(4.0),I(3.5),cd);g.name='Biểu đồ Model 1 và v5';c=g.chart
c.font.name=F;c.font.size=Pt(12);c.font.color.rgb=C.from_string(GRY);c.has_title=False
c.has_legend=True;c.legend.position=XL_LEGEND_POSITION.TOP;c.legend.include_in_layout=False
va=c.value_axis;va.visible=False;va.has_major_gridlines=False;va.minimum_scale=0;va.maximum_scale=75
c.category_axis.format.line.color.rgb=C.from_string('D4D6D2');c.category_axis.has_major_gridlines=False
pl=c.plots[0];pl.gap_width=45;pl.overlap=-5
for q,col in zip(pl.series,('9AA6A0',TEAL)):
    q.format.fill.solid();q.format.fill.fore_color.rgb=C.from_string(col)
    dl=q.data_labels;dl.show_value=True;dl.number_format='0.0';dl.number_format_is_linked=False;dl.position=XL_LABEL_POSITION.OUTSIDE_END;dl.font.size=Pt(11);dl.font.name=F;dl.font.color.rgb=C.from_string(INK)
note(s,'(1 phút 15 giây) Sau khi có 2.000 ảnh thật trời nắng, bọn em so sánh 2 cách. Cách thứ nhất chỉ học 2.000 ảnh thật đó: gặp mưa tụt còn 59,2%, gặp đêm còn 48,7%. Cách thứ hai là v5: kế thừa v4, học cùng 2.000 ảnh đó và giữ thêm ảnh mô phỏng mưa, đêm. Kết quả: nắng tăng 1,8 điểm, mưa tăng 2,4 điểm, ban đêm tăng 0,4 điểm, tức là gần như ngang.\nNói thẳng: lợi ích rõ nhất là ở ảnh mưa; ban đêm vẫn là điểm yếu cần làm tiếp.')

# 8 so sanh anh
s=S[7]
for x in list(s.shapes):
    if x.name not in ('Text 0','Text 1'): x._element.getparent().remove(x._element)
tx(s,'Text 0','SO SÁNH HÌNH ẢNH · CÙNG ẢNH, CÙNG NGƯỠNG'); tx(s,'Text 1','v5 thấy thêm những xe mà Model 1 bỏ sót')
W,H,X0=4.1,2.0,.9
for j,(n,sub) in enumerate((('Model 1',' · chỉ học ảnh thật'),('v5',' · thêm mô phỏng'))):
    box(s,X0+j*(W+.15),1.98,W,.32,[[(n,14,True,INK if j==0 else TD),(sub,12,False,GRY)]],f'Tên cột {n}')
R='../../runs/slide_anh/'
for r,(f,crop,cap,alt) in enumerate((('mua_0',(0,96,1280,720),((8,5,6),(11,2,3)),'mưa'),('dem_4',(0,96,1280,720),((8,5,0),(12,1,1)),'ban đêm'))):
    y=2.33+r*2.38
    for j,m in enumerate(('m1','v5')):
        im=Image.open(f'{R}{f}_{m}.png').crop((crop[0],crop[1],crop[2],min(720,crop[3])))
        # can ti le W:H bang cach cat deu
        w,h=im.size;th=round(w*H/W)
        if h>th: im=im.crop((0,(h-th)//2,w,(h-th)//2+th))
        fn=f'cat_{f}_{m}.jpg';im.save(fn,quality=92)
        pc=s.shapes.add_picture(fn,I(X0+j*(W+.15)),I(y),I(W),I(W*im.size[1]/im.size[0]))
        a,b,c_=cap[j];pc.name=f'Ảnh {alt} {m}';pc._element.nvPicPr.cNvPr.set('descr',f'Ảnh {alt}, model {m}: đúng {a}, sót {b}, thừa {c_}')
        box(s,X0+j*(W+.15),y+H+.04,W,.28,[[(f'Đúng {a}',12,True,TD),(f'  ·  sót {b}  ·  thừa {c_}',12,False,GRY)]],f'Đếm {alt} {m}')
x=9.6
box(s,x,1.98,2.85,.5,[[('Không chỉ 2 ảnh này',14,True,INK)],[('mAP@0.5 trên toàn bộ ảnh:',12,False,GRY)]],'Nhãn số liệu')
for k,(h,a,b,d) in enumerate((('Mưa · 738 ảnh','55,7','59,3','+3,6 điểm'),('Đêm · 3.929 ảnh','44,9','48,1','+3,3 điểm'))):
    box(s,x,2.62+k*1.52,2.85,1.38,[[(h,12,False,'B7C7CF')],[(a+' → '+b,22,True,'FFFFFF')],[(d,14,True,TEAL)]],f'Số {h}',INK,MSO_ANCHOR.MIDDLE)
box(s,x,5.72,2.85,1.0,[[('■ ',14,True,'22C55E'),('vẽ đúng',12,False,INK)],[('■ ',14,True,'FF3B30'),('bỏ sót',12,False,INK)],[('■ ',14,True,'E0B400'),('vẽ thừa / sai',12,False,INK)]],'Chú thích màu')
note(s,'(45 giây) Cùng một ảnh, cùng ngưỡng. Khung xanh là vẽ đúng, đỏ là bỏ sót, vàng là vẽ thừa hoặc sai. Ảnh mưa phía trên: Model 1 đúng 8 xe, v5 đúng 11 xe, có cả chiếc xe tải. Ảnh đêm phía dưới: Model 1 đúng 8, v5 đúng 12.\nHai ảnh này là ảnh minh họa được chọn cho dễ nhìn, nên bên phải là điểm trên toàn bộ 738 ảnh mưa và 3.929 ảnh đêm.\nNếu bị hỏi “có ảnh nào v5 kém hơn không?”: Có. Trong 3.929 ảnh đêm, v5 tìm đúng nhiều xe hơn ở 1.758 ảnh, bằng nhau 1.673 ảnh, ít hơn 498 ảnh. Đổi lại v5 vẽ thừa nhiều hơn: 7.801 khung so với 5.424.\nNếu bị hỏi “sao đêm ở đây +3,3 mà slide trước +0,4?”: Hai lần đo khác bộ ảnh. Slide trước là 1.000 ảnh đêm nhóm chấm; slide này chấm lại trên 3.929 ảnh đêm của BDD100K val. Cả hai đều cho thấy v5 không kém hơn.')

# 9 gia tri
s=S[8]; tx(s,'Text 4','Không tốn chi phí máy chủ, ảnh không rời khỏi máy')
tx(s,'Text 9','Gợi ý sẵn khung cho cả ảnh đông xe, trời mưa, ban đêm và xuất định dạng nhãn tương thích với các phần mềm gán nhãn phổ biến chỉ bằng 1 cú bấm chuột.')
tx(s,'Text 12','Có thể học tiếp từ nhãn đã sửa')
n=s.notes_slide.notes_text_frame; n.text=n.text.replace('bảo mật ảnh tuyệt đối vì chạy trực tiếp ngay trên trình duyệt','ảnh không rời khỏi máy vì model chạy ngay trên trình duyệt').replace('tự học thông minh hơn sau mỗi lần người dùng chỉnh sửa','có thể dùng nhãn đã sửa để huấn luyện lại')
# 10 ket luan
s=S[9]; tx(s,'Text 1','Sim2Real Auto Pre-Label Studio: dùng dữ liệu mô phỏng để ','có model vẽ nháp khi chưa có nhãn thật',' và ','nhận xe dưới mưa tốt hơn','.')
n=s.notes_slide.notes_text_frame; n.text=n.text.replace('tận dụng dữ liệu mô phỏng để tăng tốc gán nhãn cho con người và nâng vững độ chính xác ở các tình huống thời tiết hiếm gặp','dùng dữ liệu mô phỏng để có model vẽ nháp ngay khi chưa có nhãn thật, và nhận xe dưới mưa tốt hơn')
P.save(OUT);os.remove('_tam.pptx')
