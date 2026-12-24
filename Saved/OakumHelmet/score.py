"""Score helmet renders against the reference views. python score.py <round_dir>  -> score.json and sheet.png
Per view: silhouettes cropped to their bounding boxes and fitted into the same 256 px box (aspect kept, centred);
IoU of silhouettes; edge distance = mean |Sobel(ref) - Sobel(render)| inside the union (0..1); colour distance =
mean Lab-ish RGB distance inside the intersection (0..1). Total = mean IoU - .5*edge - .5*colour (higher is better)."""
import sys,json
import numpy as np
from PIL import Image
from scipy import ndimage
R=sys.argv[1];D=R.rsplit('/',1)[0] if '/' in R else '.'
import os;D=os.path.dirname(os.path.abspath(__file__))   # the references live beside this script
N=256
def fit(rgb,mask):
    ys,xs=np.where(mask);y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    rgb=rgb[y0:y1,x0:x1];m=mask[y0:y1,x0:x1];h,w=m.shape;k=N/max(h,w);nh,nw=max(1,int(h*k)),max(1,int(w*k))
    I=np.asarray(Image.fromarray(rgb).resize((nw,nh),Image.LANCZOS),float)/255;M=np.asarray(Image.fromarray((m*255).astype(np.uint8)).resize((nw,nh)))>127
    O=np.ones((N,N,3));Mo=np.zeros((N,N),bool);oy,ox=(N-nh)//2,(N-nw)//2;O[oy:oy+nh,ox:ox+nw]=I;Mo[oy:oy+nh,ox:ox+nw]=M
    return O,Mo
def edges(img):
    g=img.mean(2);return np.hypot(ndimage.sobel(g,0),ndimage.sobel(g,1))
out={};tiles=[]
for i in range(4):
    ref=np.asarray(Image.open(f'{D}/Reference_{i}.jpeg').convert('RGB'))
    rm=ref.astype(int).sum(2)<3*235                      # white background
    rm=ndimage.binary_opening(ndimage.binary_fill_holes(rm),iterations=2)
    ren=np.asarray(Image.open(f'{R}/view_{i}.png').convert('RGBA'))
    nm=ren[...,3]>20;nrgb=ren[...,:3].copy();nrgb[~nm]=255
    A,Am=fit(ref,rm);B,Bm=fit(nrgb,nm)
    iou=float((Am&Bm).sum()/max(1,(Am|Bm).sum()))
    ea,eb=edges(A),edges(B);ea/=ea.max()+1e-9;eb/=eb.max()+1e-9;u=Am|Bm
    edge=float(np.abs(ea-eb)[u].mean())
    both=Am&Bm;col=float(np.linalg.norm(A-B,axis=2)[both].mean()/np.sqrt(3)) if both.any() else 1.
    out[f'view_{i}']=dict(iou=round(iou,4),edge=round(edge,4),colour=round(col,4))
    tiles.append((A,B))
tot=float(np.mean([v['iou'] for v in out.values()])-.5*np.mean([v['edge'] for v in out.values()])-.5*np.mean([v['colour'] for v in out.values()]))
out['total']=round(tot,4)
json.dump(out,open(f'{R}/score.json','w'),indent=1)
sheet=Image.new('RGB',(N*4,N*2),'white')
for i,(A,B) in enumerate(tiles):
    sheet.paste(Image.fromarray((A*255).astype(np.uint8)),(i*N,0));sheet.paste(Image.fromarray((B*255).astype(np.uint8)),(i*N,N))
sheet.save(f'{R}/sheet.png');print('SCORE',json.dumps(out))
