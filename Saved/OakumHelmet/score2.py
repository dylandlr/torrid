"""Score a round against dyl's four views. python -I score2.py <round_dir> [label]
Per view: silhouette IoU (both cropped to bbox, fitted in 512 px, aspect kept) and brass coverage % inside the silhouette
(HSV hue 20-60 deg, sat > .2, value > .3 of the view's own 98th-percentile value inside the silhouette, so lighting level cancels). Writes score.json and sheet.png (reference row on top, render row below)."""
import sys,json,colorsys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;R=Path(sys.argv[1]);label=sys.argv[2] if len(sys.argv)>2 else R.name;N=512
names=('front','left','back','right')
def fit(rgb,m):
    ys,xs=np.where(m);y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1;rgb=rgb[y0:y1,x0:x1].copy();m=m[y0:y1,x0:x1];rgb[~m]=255
    h,w=m.shape;k=N*.92/max(h,w);nh,nw=max(1,round(h*k)),max(1,round(w*k))
    I=np.asarray(Image.fromarray(rgb).resize((nw,nh),Image.LANCZOS));M=np.asarray(Image.fromarray(m.astype(np.uint8)*255).resize((nw,nh)))>127
    O=np.full((N,N,3),255,np.uint8);Mo=np.zeros((N,N),bool);oy,ox=(N-nh)//2,(N-nw)//2;O[oy:oy+nh,ox:ox+nw]=I;Mo[oy:oy+nh,ox:ox+nw]=M;return O,Mo
def brass(rgb,m):
    f=rgb.astype(float)/255;mx=f.max(2);mn=f.min(2);d=mx-mn+1e-9;r,g,b=f[...,0],f[...,1],f[...,2]
    hue=np.where(mx==r,((g-b)/d)%6,np.where(mx==g,(b-r)/d+2,(r-g)/d+4))*60;sat=d/(mx+1e-9)
    vr=mx/(np.percentile(mx[m],98)+1e-9)
    return float(((hue>=20)&(hue<=60)&(sat>.2)&(vr>.3)&m).sum()/max(1,m.sum())*100)
out={};tiles=[]
for i,n in enumerate(names):
    ref=np.asarray(Image.open(H/'reference'/f'{i}_{n}.jpeg').convert('RGB'));rm=np.load(H/'reference'/f'mask_{i}.npy')
    ren=np.asarray(Image.open(R/f'view_{i}.png').convert('RGBA'));nm=ren[...,3]>25
    A,Am=fit(ref,rm);B,Bm=fit(ren[...,:3].copy(),nm)
    iou=float((Am&Bm).sum()/max(1,(Am|Bm).sum()));ba,bb=brass(A,Am),brass(B,Bm)
    out[n]=dict(iou=round(iou,3),brass_ref=round(ba,1),brass=round(bb,1),iou_pass=iou>=.90,brass_pass=abs(ba-bb)<=5)
    tiles.append((A,B,Am,Bm))
out['all_iou_pass']=all(out[n]['iou_pass'] for n in names);out['all_brass_pass']=all(out[n]['brass_pass'] for n in names)
json.dump(out,open(R/'score.json','w'),indent=1)
T=N//2;sheet=Image.new('RGB',(T*4,T*2+60),'white');dr=ImageDraw.Draw(sheet)
for i,(A,B,Am,Bm) in enumerate(tiles):
    sheet.paste(Image.fromarray(A).resize((T,T)),(i*T,0));sheet.paste(Image.fromarray(B).resize((T,T)),(i*T,T))
    o=out[names[i]];dr.text((i*T+6,2*T+6),f"{names[i]}  IoU {o['iou']:.3f}",fill='black');dr.text((i*T+6,2*T+24),f"brass {o['brass']:.0f}% (ref {o['brass_ref']:.0f}%)",fill='black')
dr.text((6,2*T+42),f'{label}: top = reference, bottom = render',fill=(90,90,90))
sheet.save(R/'sheet.png',optimize=True);print('SCORE',json.dumps(out))
