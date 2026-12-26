"""Cut the four reference views into square, centred multiview inputs (white background, equal margin).
python -I cut_views.py  -> multiview/view_{0..3}.png, 1024 px, object fills 88 % of the longer side, shared scale."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
H=Path(__file__).resolve().parent;N=1024;FILL=.88
boxes=[];imgs=[]
for i in range(4):
    im=np.asarray(Image.open(H/f'Reference_{i}.jpeg').convert('RGB'))
    m=ndimage.binary_opening(im.astype(int).sum(2)<3*235,iterations=2);ys,xs=np.where(m)
    boxes.append((ys.min(),ys.max()+1,xs.min(),xs.max()+1));imgs.append(im)
# one scale for all views (the object's real size is the same in every view): fit the largest box
big=max(max(b[1]-b[0],b[3]-b[2]) for b in boxes);k=N*FILL/big
for i,(im,(y0,y1,x0,x1)) in enumerate(zip(imgs,boxes)):
    crop=Image.fromarray(im[y0:y1,x0:x1]);w,h=crop.size;crop=crop.resize((max(1,round(w*k)),max(1,round(h*k))),Image.LANCZOS)
    out=Image.new('RGB',(N,N),(255,255,255));out.paste(crop,((N-crop.width)//2,(N-crop.height)//2))
    out.save(H/'multiview'/f'view_{i}.png',optimize=True);print(i,crop.size)
s=Image.new('RGB',(N*2,N//2),(255,255,255))
for i in range(4):s.paste(Image.open(H/'multiview'/f'view_{i}.png').resize((N//2,N//2)),(i*N//2,0))
s.save(H/'multiview'/'multiview_sheet.png',optimize=True)
