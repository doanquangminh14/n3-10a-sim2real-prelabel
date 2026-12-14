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
OUT='Sim2Real_thumbnail_diagram.pptx'
P=Presentation('Sim2Real_slide_ket_qua.pptx');S=list(P.slides)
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
R='../../runs/slide_anh/'
WH,LT,ORG2='FFFFFF','B7C7CF','F08A3C'
M=MSO_ANCHOR.MIDDLE
def clean(s,keep=('Text 0','Text 1')):
    for x in list(s.shapes):
        if x.name not in keep: x._element.getparent().remove(x._element)
def head(s,k,t): tx(s,'Text 0',k); tx(s,'Text 1',t)
def pic(s,f,crop,x,y,w,alt):
    im=Image.open(R+f).crop(crop);fn='cat_'+f.replace('.png','.jpg');im.save(fn,quality=93)
    p=s.shapes.add_picture(fn,I(x),I(y),I(w));p.name='Ảnh '+alt;p._element.nvPicPr.cNvPr.set('descr',alt);return w*im.size[1]/im.size[0]
from pptx.enum.shapes import MSO_CONNECTOR
from lxml import etree
# giu 2 trang: nen toi (cuoi) lam thumbnail, nen sang (2) lam diagram
L=P.slides._sldIdLst;ids=list(L);a,b=ids[-1],ids[1];sa,sb=S[-1],S[1]
for e in ids:
    L.remove(e)
    if e not in(a,b): P.part.drop_rel(e.rId)
L.append(a);L.append(b)
for s in (sa,sb): s.notes_slide.notes_text_frame.text=''
# ---- THUMBNAIL
s=sa;clean(s,('Text 1',))
t=sh(s,'Text 1')
def cut(f,crop,name,alt,x,w,h):
    im=Image.open(R+f).convert('RGB').crop(crop).resize((int(w*200),int(h*200)),Image.LANCZOS);im.save(name,quality=94)
    p=s.shapes.add_picture(name,I(x),0,I(w),I(h));p.name=alt;p._element.nvPicPr.cNvPr.set('descr',alt)
cut('qt1.png',(0,0,580,375),'thumb_1.jpg','Ảnh mô phỏng có nhãn',0,6.62,4.28)
cut('thumb_that.png',(0,130,885,702),'thumb_2.jpg','Ảnh thật đã gán nhãn',6.71,6.623,4.28)
box(s,.5,.4,2.3,.55,[[('MÔ PHỎNG',18,True,WH)]],'Nhãn mô phỏng',INK,M,.2)
box(s,7.21,.4,2.0,.55,[[('ẢNH THẬT',18,True,INK)]],'Nhãn thật',TEAL,M,.2)
c=box(s,6.17,1.65,1.0,1.0,[[('→',36,True,INK)]],'Mũi tên',TEAL,M,.5);c.text_frame.margin_left=c.text_frame.margin_right=0;c.text_frame.paragraphs[0].alignment=2
pos(t,.5,4.6,8.6,1.2);tx(s,'Text 1','Sim2Real Pre-Label')
r=t.text_frame.paragraphs[0];r.line_spacing=Pt(66);r.runs[0].font.size=Pt(60);t._element.getparent().append(t._element)
box(s,.5,5.75,8.4,.6,[[('Học từ mô phỏng, đỡ gán nhãn tay',28,True,TEAL)]],'Phụ đề')
box(s,.5,6.65,8.4,.4,[[('Đội 009 · 1 làm 4 phá',18,False,LT)]],'Đội')
box(s,9.3,4.75,3.55,2.25,[[('×2,2',66,True,TEAL)],[('điểm trên ảnh thật',18,True,WH)],[('16,8% → 36,5%',16,False,LT)]],'Số nhấn','17293A',M,.06)
for n in ('Nhãn mô phỏng','Nhãn thật'): sh(s,n).text_frame.paragraphs[0].alignment=2
# ---- DIAGRAM
s=sb;clean(s);head(s,'SƠ ĐỒ BÀI LÀM · ĐỘI 009','Từ ảnh mô phỏng đến nhãn ảnh thật')
for n,y in (('Text 0',.42),('Text 1',.74)): pos(sh(s,n),.6,y)
X=[2.5,5.18,7.86,10.54];BW,BH=2.25,1.42;Y=[1.62,3.42,5.22]
def lane(y,n,h,t):
    b=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,I(.45),I(y-.13),I(12.5),I(BH+.26));b.adjustments[0]=.06;b.fill.solid();b.fill.fore_color.rgb=C.from_string(CARD);b.line.fill.background();b.shadow.inherit=False;b.name='Làn '+n
    box(s,.65,y,1.7,BH,[[(n,28,True,TD)],[(h,14,True,INK)],[(t,12,False,GRY)]],'Tên làn '+n,None,M)
def node(c,y,h,t,big=None,fill=WH,c1=INK,c2=GRY,c3=TD):
    p=[[(h,14,True,c1)],[(t,12,False,c2)]]
    if big: p.append([(big,18,True,c3)])
    q=box(s,X[c],y,BW,BH,p,h,fill,M,.08);q.text_frame.margin_left=q.text_frame.margin_right=I(.14);return q
def noi(a,i,b,j,txt=None):
    k=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,0,0,0,0);k.begin_connect(a,i);k.end_connect(b,j)
    k.line.color.rgb=C.from_string(TD);k.line.width=Pt(2.25);k.name='Nối'
    ln=k.line._get_or_add_ln();e=etree.SubElement(ln,'{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd');e.set('type','triangle')
lane(Y[0],'1','Học từ mô phỏng','0 nhãn thật')
lane(Y[1],'2','Thêm ảnh thật','So 2 cách học')
lane(Y[2],'3','Dùng trên web','Đỡ gán nhãn tay')
v1=node(0,Y[0],'v1 · Baseline','Virtual KITTI 2','16,8%');v2=node(1,Y[0],'v2 · Chỉnh màu','+ nhãn nháp ảnh thật','23,6%')
v3=node(2,Y[0],'v3 · Thêm SHIFT','+ ảnh nét 960px','31,1%');v4=node(3,Y[0],'v4 · Pilot','YOLO11m + thêm xe tải','36,5%',INK,WH,LT,TEAL)
m1=node(0,Y[1],'Model 1 · đối chứng','Chỉ học ảnh thật','Mưa 59,2%');d=node(1,Y[1],'2.000 ảnh thật','BDD100K, trời nắng')
sm=node(2,Y[1],'~700 ảnh mưa, đêm','Mô phỏng + giả lập');v5=node(3,Y[1],'v5','v4 + ảnh thật + mô phỏng','Mưa 61,7%',INK,WH,LT,TEAL)
w=[node(0,Y[2],'Ảnh thật mới','Kéo vào trình duyệt'),node(1,Y[2],'Model vẽ nháp','Chạy ngay trên máy'),node(2,Y[2],'Người sửa','CVAT hoặc Label Studio'),node(3,Y[2],'Nhãn hoàn chỉnh','Khung phải làm (v4)','−26,2%','D6F1ED')]
for a_,b_ in ((v1,v2),(v2,v3),(v3,v4),(w[0],w[1]),(w[1],w[2]),(w[2],w[3]),(sm,v5)): noi(a_,3,b_,1)
noi(d,1,m1,3);noi(v4,2,v5,0)
q=box(s,X[1]+BW,Y[1]+.42,.43,.55,[[('+',24,True,TD)]],'Dấu cộng',None,M);q.text_frame.paragraphs[0].alignment=2
box(s,.65,6.98,12.2,.3,[[('% là mAP@0.5 trên ảnh thật BDD100K, không TTA.  Đầu ra 1: chênh mô phỏng – thật 25,6 → 30,8 điểm.  Đầu ra 2: công sửa nhãn so với gán từ đầu.',12,False,GRY)]],'Chú thích')
P.save(OUT)
