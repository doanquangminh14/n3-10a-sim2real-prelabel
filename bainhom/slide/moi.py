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

R='../../runs/slide_anh/'
WH,LT,ORG2='FFFFFF','B7C7CF','F08A3C'
M=MSO_ANCHOR.MIDDLE
def clean(s,keep=('Text 0','Text 1')):
    for x in list(s.shapes):
        if x.name not in keep: x._element.getparent().remove(x._element)
def head(s,k,t): tx(s,'Text 0',k); tx(s,'Text 1',t)
def vn(v): return f'{v:.1f}'.replace('.',',')
def chart(s,kind,cats,ser,x,y,w,h,cols,mx,size=14,gap=45,legend=True,ptcol=None,name='Biểu đồ',suf=''):
    cd=CategoryChartData();cd.categories=cats
    for n,v in ser: cd.add_series(n,v)
    g=s.shapes.add_chart(kind,I(x),I(y),I(w),I(h),cd);g.name=name;c=g.chart
    c.font.name=F;c.font.size=Pt(13);c.font.color.rgb=C.from_string(GRY);c.has_title=False
    c.has_legend=legend
    if legend: c.legend.position=XL_LEGEND_POSITION.TOP;c.legend.include_in_layout=False;c.legend.font.size=Pt(14)
    va=c.value_axis;va.visible=False;va.has_major_gridlines=False;va.minimum_scale=0;va.maximum_scale=mx
    c.category_axis.format.line.color.rgb=C.from_string('D4D6D2');c.category_axis.has_major_gridlines=False
    if kind==XL_CHART_TYPE.BAR_CLUSTERED: c.category_axis.reverse_order=True
    pl=c.plots[0];pl.gap_width=gap;pl.overlap=-5
    for (n,v),q,col in zip(ser,pl.series,cols):
        q.format.fill.solid();q.format.fill.fore_color.rgb=C.from_string(col)
        for i,val in enumerate(v):
            pt=q.points[i]
            if ptcol: pt.format.fill.solid();pt.format.fill.fore_color.rgb=C.from_string(ptcol[i])
            dl=pt.data_label;dl.position=XL_LABEL_POSITION.OUTSIDE_END
            r=dl.text_frame.paragraphs[0].add_run();r.text=vn(val)+suf;r.font.size=Pt(size);r.font.bold=True;r.font.name=F;r.font.color.rgb=C.from_string(INK)
    return c
def pic(s,f,crop,x,y,w,alt):
    im=Image.open(R+f).crop(crop);fn='cat_'+f.replace('.png','.jpg');im.save(fn,quality=93)
    p=s.shapes.add_picture(fn,I(x),I(y),I(w));p.name='Ảnh '+alt;p._element.nvPicPr.cNvPr.set('descr',alt);return w*im.size[1]/im.size[0]
def legend(s,x,y):
    box(s,x,y,7,.3,[[('■ ',14,True,'22C55E'),('vẽ đúng     ',12,False,INK),('■ ',14,True,'FF3B30'),('bỏ sót     ',12,False,INK),('■ ',14,True,'E0B400'),('vẽ thừa / sai',12,False,INK)]],'Chú thích màu')

# 1
note(S[0],'(20 giây) Chào anh chị. Đội 009 làm đề tài N3-10A: dùng ảnh mô phỏng đã có sẵn nhãn để dạy model, rồi cho model vẽ khung nháp trên ảnh thật. Em đi thẳng vào kết quả.')
# 2 ket qua chinh
s=S[1];clean(s);head(s,'KẾT QUẢ CHÍNH','Ảnh mô phỏng giúp giảm công gán nhãn')
for k,(big,h,t,fill,c1,c2,c3) in enumerate((
  ('×2,2','Điểm trên ảnh thật','16,8% → 36,5%, chưa dùng nhãn thật nào',CARD,TD,INK,GRY),
  ('+2,4 điểm','Ảnh trời mưa','59,2% → 61,7% khi giữ thêm mô phỏng',CARD,TD,INK,GRY),
  ('−26,2%','Số khung phải làm','v4 so với gán từ đầu, chưa dùng nhãn thật nào',INK,TEAL,WH,LT))):
    box(s,.9+k*3.96,2.3,3.62,2.75,[[(big,44,True,c1)],[(h,18,True,c2)],[(t,14,False,c3)]],h,fill,M,.04)
for k,(t,f,c) in enumerate((('Ảnh mô phỏng, có sẵn nhãn',CARD,INK),('Model vẽ khung nháp trên ảnh thật',CARD,INK),('Người chỉ sửa chỗ sai','D6F1ED',TD))):
    box(s,.9+k*3.96,5.5,3.62,.85,[[(t,14,True,c)]],f'Bước {k+1}',f,M,.2)
    if k<2: box(s,.9+k*3.96+3.64,5.67,.32,.5,[[('→',20,True,TD)]],f'Mũi tên {k+1}')
note(s,'(40 giây) Ba kết quả. Một: chưa dùng nhãn thật nào để học, điểm trên ảnh thật tăng từ 16,8% lên 36,5%. Hai: khi đã có 2.000 ảnh thật trời nắng, cách làm giữ thêm mô phỏng giúp ảnh mưa tăng 2,4 điểm. Ba: dùng nháp của v4, người gán nhãn bớt 26,2% số khung phải vẽ thêm hoặc xóa; với v5 là 46,5%.\nCách làm: học từ ảnh mô phỏng có sẵn nhãn, model vẽ nháp trên ảnh thật, người chỉ sửa.')
# 3 hai mien
s=S[2];clean(s);head(s,'SO SÁNH HAI MIỀN · CÙNG MODEL V4','Sang ảnh thật, điểm giảm gần một nửa')
for k,(f,crop,n,v,col,cnt,alt) in enumerate((('sim_3.png',(0,0,850,375),'Ảnh mô phỏng','67,4%',INK,'Ảnh này: đúng 12 · sót 6 · thừa 0','Ảnh mô phỏng VKITTI 2, v4 đúng 12 sót 6'),
   ('that_1.png',(0,170,1100,655),'Ảnh thật','36,5%',ORG,'Ảnh này: đúng 3 · sót 6 · thừa 2','Ảnh thật BDD100K, v4 đúng 3 sót 6 thừa 2'))):
    x=.9+k*5.95;h=pic(s,f,crop,x,2.15,5.6,alt)
    box(s,x,2.15+h+.1,5.6,.3,[[(cnt,12,False,GRY)]],'Đếm '+n)
    box(s,x,5.1,5.6,1.15,[[(v,44,True,col),('   mAP@0.5 · '+n.lower(),16,True,INK)]],'Điểm '+n,CARD,M)
legend(s,.9,6.5)
note(s,'(40 giây) Đây là lý do bài toán khó. Cùng model v4: trên 5.688 ảnh mô phỏng đạt 67,4%, trên 2.996 ảnh thật chỉ còn 36,5%. Ảnh thật lộn xộn hơn: kính xe, trời âm u, xe nhỏ ở xa.\nHai ảnh là minh họa. Ảnh thật này model thấy 3 trên 9 xe, gần bằng mức trung bình của v4 trên ảnh thật là khoảng 1/3 số xe.\nNguồn: bảng Phần A trên trang Hugging Face của đội; 36,54% lấy từ notebook Pilot 6, chấm không TTA.')
# 4 dau ra 1
s=S[3];clean(s);head(s,'ĐẦU RA 1 · CHÊNH MAP MÔ PHỎNG – THẬT','Điểm ảnh thật tăng gấp 2,2 lần so với baseline')
chart(s,XL_CHART_TYPE.COLUMN_CLUSTERED,['v1 · Baseline','v2 · Chỉnh màu','v3 · Thêm SHIFT','v4 · Pilot'],[('Ảnh mô phỏng',(42.4,43.4,63.7,67.4)),('Ảnh thật',(16.8,23.6,31.1,36.5))],.8,2.05,7.2,4.55,('B4BDB8',TEAL),78,name='Điểm mô phỏng và thật qua 4 bản')
box(s,8.35,2.15,4.1,.35,[[('Baseline → Pilot',14,True,GRY)]],'Nhãn bảng')
for k,(h,a,b,f,c1,c2) in enumerate((('Ảnh thật','16,8%','36,5%',INK,TEAL,LT),('Chênh mô phỏng – thật (điểm)','25,6','30,8',CARD,ORG,GRY),('Phần điểm giữ được khi sang ảnh thật','40%','54%',CARD,TD,GRY))):
    box(s,8.35,2.6+k*1.36,4.1,1.22,[[(h,12,False,c2)],[(a+' → '+b,28,True,c1)]],h,f,M)
note(s,'(1 phút) Đây là đầu ra thứ nhất của đề tài. Cả 4 bản chấm trên cùng 5.688 ảnh mô phỏng và cùng 2.996 ảnh thật, chưa dùng nhãn thật để học. Ảnh thật tăng đều: 16,8; 23,6; 31,1; 36,5.\nNói thẳng: độ chênh KHÔNG giảm ở bản cuối, từ 25,6 lên 30,8 điểm, vì điểm mô phỏng tăng nhanh hơn. Bản có chênh thấp nhất là v2, 19,9 điểm. Nhưng tính theo tỉ lệ thì model giữ được 54% điểm khi sang ảnh thật, trước đây là 40%.\nTỉ lệ: 16,82/42,44 = 40%; 36,54/67,38 = 54%.\nSố 37,92% trên trang Hugging Face là v4 có bật TTA; slide dùng số không TTA 36,54%. “×3,6” trên trang đó là so với bản học từ con số 0 (10,51%), không phải so với baseline 16,82%.\nNếu bị hỏi so với model có sẵn: YOLO11m gốc học từ COCO (ảnh thật) đạt khoảng 54% trên 7.598 ảnh BDD, cao hơn v4 (31%). v4 cho biết mô phỏng đi được đến đâu khi không có nhãn của bộ ảnh đích, không phải model mạnh nhất. v5 đạt 58,5% trên cùng bộ, cao hơn model gốc.')
# 5 xe tai
s=S[4];clean(s);head(s,'KHÁC BIỆT GIỮA CÁC MODEL · ẢNH THẬT','Xe tải: từ gần như không thấy đến 21,4%')
chart(s,XL_CHART_TYPE.COLUMN_CLUSTERED,['v1 · Baseline','v2 · Chỉnh màu','v3 · Thêm SHIFT','v4 · Pilot'],[('Xe tải trên ảnh thật',(0.87,4.76,9.16,21.35))],.8,2.05,7.2,4.55,(ORG2,),24,size=20,gap=55,legend=False,ptcol=('B4BDB8','B4BDB8','B4BDB8',ORG2),name='AP xe tải qua 4 bản',suf='%')
box(s,8.35,2.15,4.1,.35,[[('Điều gì tạo khác biệt',14,True,GRY)]],'Nhãn')
for k,(a,b) in enumerate((('v2','Chỉnh màu giống camera thật'),('v3','Thêm 5.000 ảnh SHIFT, nhiều xe tải'),('v4','YOLO11m và dán thêm 6.177 xe tải'))):
    last=k==2
    box(s,8.35,2.6+k*1.36,4.1,1.22,[[(a,22,True,ORG2 if last else TD)],[(b,14,False,WH if last else INK)]],'Cải tiến '+a,INK if last else CARD,M)
note(s,'(40 giây) Khác biệt rõ nhất giữa các bản là xe tải. Baseline gần như không thấy xe tải trên ảnh thật: 0,9%. v2 chỉnh màu và thêm nhãn nháp: 4,8%. v3 thêm 5.000 ảnh SHIFT và tăng ảnh lên 960: 9,2%. v4 đổi sang YOLO11m và cắt dán thêm 6.177 xe tải vào ảnh học: 21,4%.\nÔ tô cũng tăng: 32,8% lên 51,7%.\nChính xác hơn: v4 gồm 2 bước, Pilot 5 đổi sang YOLO11m (19,3%) rồi Pilot 6 dán thêm xe tải (21,4%), nên phần lớn mức tăng đến từ Pilot 5. Xe tải vẫn còn yếu.')
# 6 v5 vs model 1
s=S[6];clean(s);head(s,'SO SÁNH MODEL · 3 ĐIỀU KIỆN ẢNH THẬT','Giữ thêm mô phỏng: ảnh mưa tăng 2,4 điểm')
chart(s,XL_CHART_TYPE.COLUMN_CLUSTERED,['Nắng','Mưa / sương','Đêm'],[('Model 1 · chỉ ảnh thật',(64.3,59.2,48.7)),('v5 · thêm mô phỏng',(66.1,61.7,49.1))],.8,2.05,7.2,4.2,('B4BDB8',TEAL),76,size=16,name='Model 1 và v5 theo điều kiện')
box(s,.9,6.35,7.1,.5,[[('mAP@0.5, không TTA. Hai model học cùng 2.000 ảnh thật trời nắng.',12,False,GRY)]],'Cách chấm')
box(s,8.35,2.15,4.1,.35,[[('v5 hơn Model 1 (điểm)',14,True,GRY)]],'Nhãn')
for k,(h,a,f,c1,c2) in enumerate((('Nắng · 500 ảnh','+1,8',CARD,TD,GRY),('Mưa / sương · 1.000 ảnh','+2,4',INK,TEAL,LT),('Đêm · 1.000 ảnh · gần như ngang','+0,4',CARD,GRY,GRY))):
    box(s,8.35,2.6+k*1.36,4.1,1.22,[[(h,12,False,c2)],[(a,32,True,c1)]],h,f,M)
note(s,'(50 giây) Khi đã có 2.000 ảnh thật trời nắng, thêm mô phỏng có giúp không? Model 1 chỉ học 2.000 ảnh đó. v5 học cùng 2.000 ảnh, kế thừa v4 và thêm ảnh mô phỏng mưa, đêm. v5 hơn ở nắng 1,8 điểm, mưa 2,4 điểm; ban đêm chỉ 0,4 điểm, gần như ngang.\nChấm lại độc lập trên bộ ảnh lớn hơn: mưa 738 ảnh 55,7 → 59,3 (+3,6, khoảng 95% là 1,9 đến 5,5); đêm 3.929 ảnh 44,9 → 48,1 (+3,3, khoảng 1,9 đến 5,0).\nNếu bị hỏi có chắc nhờ mô phỏng không: v5 khác Model 1 ở nhiều điểm (kế thừa v4, thêm ảnh mô phỏng, thêm bản sao làm tối/mưa), nên đây là hiệu quả của cả cách làm, chưa tách riêng được phần mô phỏng.')
# 7 anh 3 model
s=S[7];clean(s);head(s,'SO SÁNH HÌNH ẢNH · CÙNG ẢNH, CÙNG NGƯỠNG','Cùng một ảnh: v5 bỏ sót ít xe nhất')
W=3.75
for j,(n,sub,c) in enumerate((('v4',' · chỉ mô phỏng',INK),('Model 1',' · chỉ ảnh thật',INK),('v5',' · ảnh thật + mô phỏng',TD))):
    box(s,.9+j*3.9,2.0,W,.32,[[(n,16,True,c),(sub,12,False,GRY)]],'Cột '+n)
for r,(f,alt,cs) in enumerate((('mua_0','mưa',((4,9,0),(8,5,6),(11,2,3))),('dem_4','ban đêm',((4,9,0),(8,5,0),(12,1,1))))):
    y=2.38+r*2.2
    for j,m in enumerate(('v4','m1','v5')):
        a,b,c_=cs[j];h=pic(s,f'{f}_{m}.png',(0,96,1280,696),.9+j*3.9,y,W,f'Ảnh {alt}, {m}: đúng {a}, sót {b}, thừa {c_}')
        box(s,.9+j*3.9,y+h+.05,W,.3,[[(f'Sót {b}',14,True,TD if j==2 else 'D23A30'),(f'   đúng {a} · thừa {c_}',12,False,GRY)]],f'Đếm {alt} {m}')
legend(s,.9,6.8)
note(s,'(45 giây) Xanh là vẽ đúng, đỏ là bỏ sót, vàng là vẽ thừa hoặc sai. Ảnh mưa có 13 xe: v4 sót 9, Model 1 sót 5, v5 sót 2. Ảnh đêm có 13 xe: v4 sót 9, Model 1 sót 5, v5 sót 1.\nHai ảnh này được chọn để dễ nhìn. Không phải ảnh nào v5 cũng hơn: trong 3.929 ảnh đêm, v5 đúng nhiều xe hơn Model 1 ở 1.758 ảnh, bằng ở 1.673 ảnh, kém ở 498 ảnh; đổi lại v5 vẽ thừa nhiều hơn (7.801 khung so với 5.424).')
# 8 dau ra 2
s=S[8];clean(s);head(s,'ĐẦU RA 2 · SỬA NHÃN SO VỚI GÁN TỪ ĐẦU','Sửa nháp: v4 bớt 26,2%, v5 bớt 46,5% khung')
box(s,.9,2.1,7,.35,[[('Số khung người phải vẽ thêm hoặc xóa (gán từ đầu = 100%)',14,True,GRY)]],'Nhãn biểu đồ')
chart(s,XL_CHART_TYPE.BAR_CLUSTERED,['Gán từ đầu','v4 · 0 nhãn thật','v5 · có ảnh thật'],[('Khối lượng',(100,73.8,53.5))],.8,2.5,7.2,3.5,(TEAL,),122,size=20,gap=45,legend=False,ptcol=('B4BDB8','7CCFC4',TEAL),name='Khối lượng sửa nhãn',suf='%')
box(s,.9,6.1,7.1,.5,[[('Đếm trên 7.598 ảnh thật, 75.167 xe. Khung trùng từ 50% trở lên được coi là dùng được.',12,False,GRY)]],'Cách đếm')
box(s,8.35,2.1,4.1,.35,[[('Thời gian bấm giờ · 40 ảnh',14,True,GRY)]],'Nhãn bấm giờ')
for k,(h,a,f,c1,c2) in enumerate((('Gán từ đầu · 20 ảnh','___ giây/ảnh',WH,INK,GRY),('Sửa từ nháp · 20 ảnh','___ giây/ảnh',WH,INK,GRY),('Tiết kiệm thời gian','___ %',INK,TEAL,LT))):
    box(s,8.35,2.55+k*1.36,4.1,1.22,[[(h,12,False,c2)],[(a,28,True,c1)]],'Bấm giờ '+h,f,M)
note(s,'CẦN ĐIỀN 3 Ô BẤM GIỜ TRƯỚC KHI TRÌNH BÀY. Nếu không kịp, xóa 3 ô bên phải và nói rõ đây mới là số khung, chưa phải thời gian.\n(50 giây) Đầu ra thứ hai. Gán từ đầu phải vẽ 75.167 khung. Dùng nháp v4 còn 55.446 khung phải vẽ thêm hoặc xóa, bớt 26,2%. Dùng nháp v5 còn 40.225, bớt 46,5%.\nPhần của mô phỏng là v4: 26,2%, vì v4 chưa dùng nhãn thật nào. v5 có học 2.000 ảnh thật; Model 1 chỉ học ảnh thật cũng bớt 45,8%, nên ĐỪNG nói 46,5% là nhờ mô phỏng.\nCách tính: số xe bị sót + số khung thừa. Ngưỡng tin cậy car 0,25, truck 0,30. Khung trùng với nhãn thật từ 50% (IoU 0,5) coi là dùng được; nếu đòi khớp chặt hơn (IoU 0,75) thì v5 chỉ có 46% số xe đạt, nên người vẫn phải chỉnh mép một số khung. Vì vậy tỉ lệ này KHÔNG phải là thời gian tiết kiệm.\nKhông dùng con số “Ước tính tiết kiệm CVAT” trên web: đó là công thức giả định, không phải đo.')
# 9 demo
s=S[5];q=sh(s,'Shape 2');p_=sh(s,'Image 0');u=sh(s,'Text 3');clean(s,('Text 0','Text 1','Shape 2','Image 0','Text 3'))
head(s,'LIVE DEMO','Dùng thử ngay trên trình duyệt')
pos(q,.9,2.3,3.9,3.9);pos(p_,1.12,2.52,3.46,3.46);pos(u,.9,6.38,11.5,.3)
for k,(a,b) in enumerate((('Kéo ảnh vào','Không cài đặt, ảnh không rời khỏi máy'),('Model vẽ khung nháp','Ô tô và xe tải, đổi được model để so sánh'),('Tải nhãn về sửa','Đúng định dạng CVAT và Label Studio'))):
    box(s,5.3,2.3+k*1.35,7.15,1.2,[[(f'{k+1}   {a}',22,True,TEAL)],[(b,14,False,LT)]],'Bước '+a,'17293A',M)
note(s,'(1 phút) Mở web hoặc phát clip quay sẵn. Kéo 1 ảnh mưa hoặc đêm vào, chạy model, rồi sang tab So sánh 2 Model để cho thấy Model 1 và Model 2 v2 (chính là v5). Lần đầu tải model khoảng 76 MB nên mở sẵn trước khi trình bày.')
# 10 ket luan
s=S[9];clean(s);pos(sh(s,'Text 0'),.89,.89);pos(sh(s,'Text 1'),.89,1.25,11.9,.6)
tx(s,'Text 0','KẾT LUẬN · BASELINE → PILOT');tx(s,'Text 1','Mô phỏng có ích, chưa thay được ảnh thật')
r=sh(s,'Text 1').text_frame.paragraphs[0];r.line_spacing=Pt(39);r.runs[0].font.size=Pt(36)
for k,(h,a,t) in enumerate((('ĐẦU RA 1 · CHÊNH MÔ PHỎNG – THẬT','16,8 → 36,5%','Điểm ảnh thật. Chênh lệch 25,6 → 30,8 điểm'),('ĐẦU RA 2 · SỬA SO VỚI GÁN TỪ ĐẦU','−26,2%','Số khung phải làm (v4); v5: −46,5%. Thời gian: ___ %'))):
    box(s,.9+k*5.95,2.3,5.6,2.3,[[(h,12,True,LT)],[(a,40,True,TEAL)],[(t,14,False,WH)]],h,'17293A',M,.04)
for k,(h,t,c) in enumerate((('Làm được','Ảnh mưa +2,4 điểm, xe tải 0,9 → 21,4%',TEAL),('Cần làm tiếp','Ban đêm mới 49,1%, gần như chưa cải thiện',ORG2))):
    box(s,.9+k*5.95,4.9,5.6,1.0,[[(h,16,True,c)],[(t,14,False,WH)]],h,'17293A',M,.08)
box(s,.9,6.35,11.5,.4,[[('Đội 009 · 1 làm 4 phá. Cảm ơn và mời đặt câu hỏi!',16,True,LT)]],'Cảm ơn')
note(s,'(30 giây) Đầu ra 1: điểm ảnh thật tăng gấp 2,2 lần khi chưa có nhãn thật, nhưng chênh lệch tuyệt đối chưa giảm, còn 30,8 điểm. Đầu ra 2: sửa nháp của v4 bớt 26,2% số khung, của v5 bớt 46,5%; NHỚ điền % thời gian sau khi bấm giờ. Mô phỏng có ích nhất khi kết hợp với một ít ảnh thật, rõ nhất ở ảnh mưa. Việc tiếp theo là ban đêm. Cảm ơn anh chị.')
# chuyen demo ve vi tri 8
L=P.slides._sldIdLst;e=L[5];L.remove(e);L.insert(7,e)
P.save(OUT);os.remove('_tam.pptx')
