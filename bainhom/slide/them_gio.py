# Đưa kết quả bấm giờ (so_sanh_label_tay_va_prelabel.md) vào bản 11 trang, rồi sửa lời thoại bản 3 phút
from pptx import Presentation
from pptx.util import Pt
P=Presentation('truoc_thoi_gian.pptx');S=list(P.slides)
sh=lambda s,n:next(x for x in s.shapes if x.name==n)
def dat(x,*t):
    for p,v in zip(x.text_frame.paragraphs,t):
        if v is None: continue
        p.runs[0].text=v
        for r in p.runs[1:]: r._r.getparent().remove(r._r)
HO='Bấm giờ: gán từ đầu 20 ảnh hết 25 phút 2 giây, sửa từ nháp 20 ảnh hết 14 phút 44 giây, giảm 41,1%. '
HAN='Hai nhóm là 20 ảnh KHÁC NHAU của BDD100K, đo một lần, nên đừng nói con số này đúng cho mọi bộ ảnh. Nhóm sửa nháp có nhiều khung hơn (100 so với 92); tính theo khung thì 16,3 giây xuống 8,8 giây mỗi khung.\nChưa đánh giá độ chính xác của nhãn sau khi sửa. Báo cáo chưa ghi nháp do model nào vẽ và ai gán, nên hỏi người đo trước khi trình bày.'
s=S[2];dat(sh(s,'Text 1'),'Pre-label giúp giảm công gán nhãn')
c=next(x for x in s.shapes if x.has_text_frame and x.text_frame.paragraphs[0].runs and x.text_frame.paragraphs[0].runs[0].text=='−26,2%')
dat(c,'−41,1%','Thời gian gán nhãn','Sửa nháp so với gán từ đầu, đo 20 ảnh mỗi cách')
n=s.notes_slide.notes_text_frame;n.text='(40 giây) Ba kết quả chính. Một: điểm trên ảnh thật tăng từ 16,8% lên 36,5% khi chưa dùng nhãn BDD100K. Hai: đã có ảnh thật mà thêm mô phỏng thì ảnh mưa hơn 2,4 điểm. Ba: sửa từ nháp bớt 41,1% thời gian so với gán từ đầu.\n'+HAN
s=S[9];dat(sh(s,'Text 1'),'Sửa nháp bớt 41,1% thời gian')
dat(sh(s,'Nhãn bấm giờ'),'Thời gian thật · 2 nhóm ảnh khác nhau')
dat(sh(s,'Bấm giờ Gán từ đầu · 20 ảnh'),None,'75,1 giây/ảnh');dat(sh(s,'Bấm giờ Sửa từ nháp · 20 ảnh'),None,'44,2 giây/ảnh');dat(sh(s,'Bấm giờ Tiết kiệm thời gian'),None,'41,1%')
n=s.notes_slide.notes_text_frame;L=n.text.split('\n');i=next(i for i,l in enumerate(L) if l.startswith('(50 giây)'))
n.text='\n'.join(['(50 giây) Đầu ra thứ hai. '+HO+HAN,'Số khung phải làm (biểu đồ): '+L[i].split('Đầu ra thứ hai. ')[-1]]+[l for l in L[i+1:]])
s=S[10];dat(sh(s,'ĐẦU RA 2 · SỬA SO VỚI GÁN TỪ ĐẦU'),None,'−41,1%','Thời gian. Số khung: v4 −26,2%, v5 −46,5%')
n=s.notes_slide.notes_text_frame;n.text=n.text.replace('sửa nháp của v4 bớt 26,2% số khung, của v5 bớt 46,5%; NHỚ điền % thời gian sau khi bấm giờ.','sửa từ nháp bớt 41,1% thời gian so với gán từ đầu (đo 20 ảnh mỗi cách); tính theo số khung thì v4 bớt 26,2%, v5 bớt 46,5%.')
assert 'NHỚ' not in n.text
P.save('Sim2Real_slide_ban_cuoi.pptx')
for k,s in enumerate(S,1):
    t=' '.join(x.text_frame.text for x in s.shapes if x.has_text_frame)+s.notes_slide.notes_text_frame.text if s.has_notes_slide else ''
    if '___' in t or 'CẦN ĐIỀN' in t: print('CON TRONG',k)
p='ba_phut.py';t=open(p,encoding='utf-8').read();a=t.index("9:('1:55");b=t.index("tong=0")
t=t[:a]+"""9:('1:55 – 2:30','Đầu ra thứ hai là thời gian. Nhóm em bấm giờ thật: gán từ đầu mất 75 giây một ảnh, sửa từ nháp chỉ 44 giây, bớt 41 phần trăm thời gian. Đo trên hai nhóm, mỗi nhóm 20 ảnh. Đếm trên gần tám nghìn ảnh, nháp của v4 cũng bớt 26 phần trăm số khung phải làm.',
 """+repr(__import__('re').search(r"HAN='(.*)'\n",open('them_gio.py',encoding='utf-8').read()).group(1).replace('\\n','\n'))+"""+'\\nĐừng nói 46,5% là nhờ mô phỏng: Model 1 chỉ học ảnh thật cũng bớt 45,8%. Ở ngưỡng 0,15: v4 bớt 25,4%, v5 bớt 33,0%.'),
10:('2:30 – 3:00','Tóm lại, sửa từ nháp bớt 41 phần trăm thời gian so với gán từ đầu, và mô phỏng giúp có nháp ngay khi bộ ảnh mới chưa có nhãn. Nhưng nó chưa thay được ảnh thật, và ban đêm vẫn là điểm yếu nhóm em cần làm tiếp. Em cảm ơn anh chị.','')}
"""+t[b:]
open(p,'w',encoding='utf-8').write(t)
