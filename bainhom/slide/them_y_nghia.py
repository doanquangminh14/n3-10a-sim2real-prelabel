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
OUT='Sim2Real_slide_ket_qua.pptx'
P=Presentation('_them.pptx');S=list(P.slides)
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
s=S[1];clean(s);head(s,'Ý NGHĨA ĐỀ TÀI','Học từ mô phỏng để đỡ gán nhãn tay ảnh thật')
W=3.62
for k,(f,h,t,c) in enumerate((('qt1','Mô phỏng có sẵn nhãn','Virtual KITTI 2 + SHIFT',INK),('qt2','Model vẽ nháp (pre-label)','Trên ảnh thật BDD100K',INK),('qt3','Người chỉ sửa','Vẽ thêm 4 (cam), xóa 1, giữ 5',TD))):
    x=.9+k*3.96;im=Image.open(R+f+'.png');hh=pic(s,f+'.png',(0,0)+im.size,x,2.15,W,f'{h}: {t}')
    box(s,x,4.28,W,.7,[[(f'{k+1}  {h}',16,True,c)],[(t,12,False,GRY)]],h)
    if k<2: box(s,x+W+.03,2.95,.32,.5,[[('→',20,True,TD)]],f'Mũi tên {k+1}')
box(s,.9,5.3,3.62,1.4,[[('Vì sao cần',12,True,LT)],[('Gán nhãn tay từng xe rất tốn công',18,True,WH)]],'Vì sao cần',INK,M)
for k,(h,t) in enumerate((('Đầu ra 1','Chênh mAP giữa mô phỏng và thật'),('Đầu ra 2','Thời gian sửa nhãn so với gán từ đầu'))):
    box(s,.9+(k+1)*3.96,5.3,3.62,1.4,[[(h,12,True,TD)],[(t,18,True,INK)]],h,CARD,M)
note(s,'(40 giây) Muốn dạy AI nhận xe, phải có người vẽ khung từng chiếc xe trên hàng nghìn ảnh thật, rất tốn công. Ảnh mô phỏng thì máy tính tạo ra nên đã có sẵn nhãn. Ý tưởng của đề tài: (1) dạy model bằng ảnh mô phỏng Virtual KITTI 2 và SHIFT, (2) cho model vẽ khung nháp lên ảnh thật BDD100K, gọi là pre-label, (3) người chỉ sửa chỗ sai. Ở ảnh ví dụ này, model v4 vẽ 6 khung: người giữ 5, xóa 1 và vẽ thêm 4.\nKhó ở chỗ ảnh mô phỏng khác ảnh thật, nên đề tài đo 2 thứ: điểm chênh bao nhiêu khi sang ảnh thật, và sửa nháp có nhanh hơn gán từ đầu không.\nCâu nối: “Em nói luôn kết quả.”')
# trang ket qua: bo dong quy trinh da chuyen len trang truoc
s=S[2]
for x in list(s.shapes):
    if x.name.startswith(('Bước','Mũi tên')): x._element.getparent().remove(x._element)
    elif x.name not in('Text 0','Text 1'): x.top,x.height=I(2.4),I(3.6)
n=s.notes_slide.notes_text_frame;n.text=n.text.split('\nCách làm:')[0]
P.save(OUT);os.remove('_them.pptx')
