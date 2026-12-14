# Dựng Sim2Real_slide.html (một file, mở không cần mạng). Chạy: python dung.py <thư mục ảnh và d.json>
import sys,json,base64,io
from pathlib import Path
from PIL import Image,ImageFilter
from pptx import Presentation
H=Path(sys.argv[1]);O=Path(__file__).parent
def b64(im,q=84,f='JPEG'):
    b=io.BytesIO();im.save(b,f,quality=q);return f'data:image/{f.lower()};base64,'+base64.b64encode(b.getvalue()).decode()
t=Image.open(H/'that_goc.jpg').convert('RGB')
for b in ((484,486,542,522),(202,455,244,478),(82,444,112,463)): t.paste(t.crop(b).filter(ImageFilter.GaussianBlur(8)),b[:2])
A={'that':b64(t),'sim':b64(Image.open(H/'sim.jpg').convert('RGB'),90)}
for n in ('1_xe_tai_lon','2_dem_taxi','3_duong_uot_xe_tai'): A[n]=b64(Image.open(H/f'{n}.jpg'))
P=Presentation(O.parent/'Sim2Real_5_phut_moi.pptx');S=list(P.slides)
qr=next(x for x in S[3].shapes if x.name=='Image 0').image.blob;q=Image.open(io.BytesIO(qr)).convert('RGBA');w=Image.new('RGBA',q.size,'white');w.alpha_composite(q);QR=b64(w.convert('RGB'),f='PNG')
N={'bia':['Trước khi bắt đầu','Đồng hồ chạy khi sang trang sau.','Nhấn F để mở toàn màn hình.']}
for i,s in zip(('quytrinh','chenh','cong','demo','ket'),S):
    a,_,h=s.notes_slide.notes_text_frame.text.partition('\n\n--- KHÔNG ĐỌC ---\n');m,_,l=a.partition('\n');N[i]=[m.strip('()'),l,h]
N['demo'][1]=N['demo'][1].replace('[Chỉ Model 1]','[Kéo vạch sang phải]').replace('[Chỉ Model 2]','[Kéo vạch sang trái]')
N['demo'][2]='Khung trên trang này là kết quả chạy sẵn, không phải chạy trực tiếp. Đỏ là xe có trong nhãn chuẩn mà model bỏ sót.\nNhấn 1, 2, 3 để đổi ảnh.\n'+N['demo'][2]
N['cong'][2]=N['cong'][2].replace('v5','Model 2 v2')+'\nNhấn T nếu đo lại và muốn đổi số.'
N['ket'][2]+='\nSau trang này có 2 trang dự phòng cho phần hỏi đáp: bốn bản học từ mô phỏng, cách đo.'
N['bang']=['Dự phòng','',''];N['cachdo']=['Dự phòng','','']
h=(O/'mau.html').read_text(encoding='utf-8')
for k,v in {'QR':QR,'D':(H/'d.json').read_text(),'A':json.dumps(A),'NOI':json.dumps(N,ensure_ascii=False)}.items(): h=h.replace('{{'+k+'}}',v)
assert 'ỷ' not in (O/'mau.html').read_text(encoding='utf-8')
f=O.parent/'Sim2Real_slide.html';f.write_text(h,encoding='utf-8');print(f,round(f.stat().st_size/1e6,2),'MB')
