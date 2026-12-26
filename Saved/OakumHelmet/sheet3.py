"""Method 3 sheets (Pillow only). python -I sheet3.py  -> Previews/Oakum/Helmet/Helmet_M3_*.jpg"""
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
H=Path(__file__).resolve().parent;R=H/'round_fit3';P=H.parents[1]/'Previews'/'Oakum'/'Helmet';P.mkdir(parents=True,exist_ok=True)
FA=json.load(open(R/'fit3A.json'));FB=json.load(open(R/'fit3B.json'))
def im(p,size=None):
    i=Image.open(p).convert('RGB')
    if size:i=i.resize((size,size))
    return i
def label(img,txt,y=8):
    d=ImageDraw.Draw(img);d.rectangle([0,y-4,len(txt)*7+12,y+14],fill=(0,0,0));d.text((6,y),txt,fill=(255,255,0));return img
def row(imgs,T=1024,title=''):
    s=Image.new('RGB',(T*len(imgs),T+30),(240,240,240));ImageDraw.Draw(s).text((8,8),title,fill=(20,20,20))
    for i,x in enumerate(imgs):s.paste(x.resize((T,T)),(i*T,30))
    return s
# 1. pinned view first: worn front before (round 2) and after (A, B)
before=label(im(H/'round_fit2'/'01_worn_front.png'),'BEFORE: round 2 (bent outer shell)')
A=label(im(R/'A_worn_front.png'),'A: uniform scale %.1f cm/unit, lenses off-centre'%FA['s_min_cm_per_unit'])
B=label(im(R/'B_worn_front.png'),'B: eye groups moved in %.1f / %.1f cm'%(abs(FB['B_shift_cm']['L'][0]),abs(FB['B_shift_cm']['R'][0])))
row([before,A,B],1024,'Pinned view (dyl): worn front, before and after').save(P/'Helmet_M3_1_pinned_front_before_after.jpg',quality=90)
# 2. A vs B: three-quarter, side, eyes
rows=[]
for nm in ('worn_three_quarter','worn_side','eyes_front','eyes_side'):
    rows.append(row([label(im(R/f'A_{nm}.png'),'A '+nm),label(im(R/f'B_{nm}.png'),'B '+nm)],1024))
s=Image.new('RGB',(2048,sum(r.height for r in rows)));y=0
for r in rows:s.paste(r,(0,y));y+=r.height
s.save(P/'Helmet_M3_2_A_vs_B.jpg',quality=88)
# 3. close-ups beside the reference crops (front and side), jaw parts check
ref0=Image.open(H/'reference'/'0_front.jpeg').convert('RGB');ref3=Image.open(H/'reference'/'3_right.jpeg').convert('RGB')
m0=np.load(H/'reference'/'mask_0.npy');ys,xs=np.where(m0);top,bot,lft,rgt=ys.min(),ys.max(),xs.min(),xs.max();h=bot-top;w=rgt-lft;cx=(lft+rgt)//2
def crop(img,cxy,half):x,y=cxy;return img.crop((int(x-half),int(y-half),int(x+half),int(y+half))).resize((1024,1024),Image.LANCZOS)
eyes_ref=crop(ref0,(cx,top+.50*h),.30*w);jaw_ref=crop(ref0,(cx,top+.86*h),.42*w)
m3=np.load(H/'reference'/'mask_3.npy');ys3,xs3=np.where(m3);t3,b3,l3,r3=ys3.min(),ys3.max(),xs3.min(),xs3.max()
eyes_ref_side=crop(ref3,(l3+.80*(r3-l3),t3+.50*(b3-t3)),.20*(r3-l3));jaw_ref_side=crop(ref3,(l3+.62*(r3-l3),t3+.84*(b3-t3)),.30*(r3-l3))
for tag,F_ in (('A',FA),('B',FB)):
    rows=[row([label(eyes_ref,'reference eyes front'),label(im(R/f'{tag}_eyes_front.png'),f'{tag} eyes front')],1024),
          row([label(eyes_ref_side,'reference eyes side (right 3/4)'),label(im(R/f'{tag}_eyes_side.png'),f'{tag} eyes side')],1024),
          row([label(jaw_ref,'reference jaw front'),label(im(R/f'{tag}_jaw_front.png'),f'{tag} jaw front')],1024),
          row([label(jaw_ref_side,'reference jaw side (right 3/4)'),label(im(R/f'{tag}_jaw_side.png'),f'{tag} jaw side')],1024)]
    s=Image.new('RGB',(2048,sum(r.height for r in rows)));y=0
    for r in rows:s.paste(r,(0,y));y+=r.height
    s.save(P/f'Helmet_M3_3_closeups_{tag}_vs_reference.jpg',quality=86)
# 4. outline overlay: reference front silhouette (red) on A and B worn front, aligned on helmet top and centre
def outline(mask):
    e=Image.fromarray((mask*255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES);return np.array(e)>0
edge=outline(m0)[top:bot+1,lft:rgt+1]
def overlay(tag,F_):
    base=im(R/f'{tag}_worn_front.png');ppc=1024/48.;Hc=F_['helmet_size_cm'][2];Wc=F_['helmet_size_cm'][0]
    hpx=Hc*ppc;k=hpx/edge.shape[0];E=Image.fromarray(edge.astype(np.uint8)*255).resize((max(1,int(edge.shape[1]*k)),max(1,int(hpx))))
    ztop=F_['chin_bottom_z']+Hc;py=512-(ztop-157.)*ppc;px=512-E.width/2
    col=Image.new('RGB',E.size,(255,40,40));base.paste(col,(int(px),int(py)),E)
    d=ImageDraw.Draw(base);yy=990
    for nm in ('brow','ear','mouth','jaw'):
        d.text((10,yy-80+20*['brow','ear','mouth','jaw'].index(nm)),f"{nm}: A {FA['widths_A_cm'].get(nm)} cm"+(f"  B {FB['widths_B_cm'].get(nm)} cm" if tag=='B' else ''),fill=(255,255,0))
    return label(base,f'{tag}: reference front outline in red')
row([overlay('A',FA),overlay('B',FB)],1024,'Front outline vs reference; widths at brow, ear, mouth, jaw').save(P/'Helmet_M3_4_outline_overlay.jpg',quality=88)
print('sheets ok')
