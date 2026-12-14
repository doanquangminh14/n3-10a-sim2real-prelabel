import sys,numpy as np
sys.path.insert(0,'scripts')
from pathlib import Path
from PIL import Image,ImageDraw
from evaluate import match,read_gt
from ultralytics import YOLO
O=Path('runs/slide_anh');T,OR='#14b8a6','#f08a3c'
def gt(f):
    im=Image.open(f).convert('RGB');b,c=read_gt(Path(f),*im.size);return im,b[c<2],c[c<2]
def ve(im,L,col,w):
    d=ImageDraw.Draw(im)
    for x in L: d.rectangle([float(v) for v in x],outline=col,width=w)
s=next(Path('D:/data/yolo/vkitti2/images').glob('Scene20_clone_c0_00041.jpg'))
im,b,c=gt(s);ve(im,b,T,5);im.crop((0,0,667,375)).save(O/'qt1.png');print('sim xe',len(b),'ngoai khung',int((b[:,0]>667).sum()))
f='D:/data/yolo/bdd100k_val/images/c806608d-592923fd.jpg'
im,b,c=gt(f);im2=im.copy()
r=YOLO('D:/kaggle_results/bainhom_models/v4_pilot6_best.pt').predict(f,imgsz=960,conf=.25,iou=.7,device=0,verbose=False)[0].boxes
pc,pb,cf=r.cls.cpu().numpy().astype(int),r.xyxy.cpu().numpy(),r.conf.cpu().numpy();q=(pc==0)|(cf>=.3);pc,pb=pc[q],pb[q]
ok=match(b,c,pb,pc)[:,0];hit=match(pb,pc,b,c)[:,0]
ve(im,pb,T,8);im.save(O/'qt2.png');ve(im2,pb[ok],T,8);ve(im2,b[~hit],OR,8);im2.save(O/'qt3.png')
print('nhap',len(pb),'giu',ok.sum(),'them',(~hit).sum(),'xoa',(~ok).sum())
