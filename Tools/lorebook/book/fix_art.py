import numpy as np
from PIL import Image,ImageFilter,ImageDraw
B='/home/user/lorebook/book/';r=np.random.default_rng(11)
def blur(a,sx,sy=None):
    from scipy.ndimage import gaussian_filter as G
    return G(a.astype(float),(sy if sy is not None else sx,sx))
def noise(h,w,sx,sy):
    n=blur(r.normal(0,1,(h,w)),sx,sy);return (n-n.mean())/n.std()
# 131: dry-brush edge instead of the blocky tear
op=np.asarray(Image.open(B+'S4a/board/opening.jpg').convert('RGB')).astype(float);sa=np.asarray(Image.open(B+'S4a/board/salt2.jpg').convert('RGB')).astype(float)
sa*=1.06
H,W=op.shape[:2];x=np.arange(W)[None,:]
edge=1262+noise(H,1,0.1,70)[:, :1]*20+noise(H,1,.1,9)[:, :1]*9
st=noise(H,W,34,1.1)*.62+noise(H,W,7,2.2)*.38+noise(H,W,1.5,1.5)*.18
m=(edge-x)/38+st*1.0*np.clip(1-np.abs(edge-x)/95,0,1)
m=np.clip(m*2.2+.5,0,1);m=blur(m,.7);m[:, :1140]=1;m[:,1345:]=0
Image.fromarray((op*m[...,None]+sa.clip(0,255)*(1-m[...,None])).clip(0,255).astype('uint8')).save(B+'S4a/board/opening2.jpg',quality=93)
# 217: a painted plate
w,h=1270,1790
g=np.asarray(Image.open(B+'S5b/board/tar2.jpg').convert('L').resize((2400,1900))).astype(float)[:h,300:300+w]
g2=np.asarray(Image.open(B+'S5b/board/salt4.jpg').convert('L').resize((2700,1800))).astype(float)[:h,200:200+w]
hp=lambda a:(lambda d:d/d.std())(a-blur(a,18))
sw=noise(h,w,120,3)*.12+noise(h,w,240,40)*.55
t=.50+.075*hp(g).clip(-3,3)+.05*hp(g2).clip(-3,3)+.10*sw
yy,xx=np.mgrid[0:h,0:w];d=np.minimum.reduce([xx,yy,w-1-xx,h-1-yy]).astype(float)
t-=.34*np.exp(-d/38)*(1+.35*noise(h,w,30,30));t-=.10*(xx/w+yy/h-1)
t=t.clip(0,1);c=np.array([[22,15,9],[92,62,26],[160,122,62],[214,186,124]],float);p=t*3
i=np.minimum(p.astype(int),2);f=(p-i)[...,None];rgb=c[i]*(1-f)+c[i+1]*f
v=np.clip((noise(h,w,26,26)-1.9)*1.6,0,.55)*np.exp(-d/150);rgb=rgb*(1-v[...,None])+np.array([70,120,104])*v[...,None]
im=Image.fromarray(rgb.clip(0,255).astype('uint8')).convert('RGBA')
D=ImageDraw.Draw(im,'RGBA')
for k,(cx,cy) in enumerate(((62,64),(w-66,60),(60,h-66),(w-62,h-62))):
    L=Image.new('RGBA',(w,h));q=ImageDraw.Draw(L);R=25
    q.ellipse((cx-R-4,cy-R-2,cx+R+7,cy+R+9),fill=(12,8,5,190));q.ellipse((cx-R,cy-R,cx+R,cy+R),fill=(112,80,38,255));q.arc((cx-R+2,cy-R+2,cx+R-2,cy+R-2),170,300,fill=(212,180,112,230),width=4)
    a=(.7,2.1,2.7,1.2)[k];q.line((cx-R*.8*np.cos(a),cy-R*.8*np.sin(a),cx+R*.8*np.cos(a),cy+R*.8*np.sin(a)),fill=(18,12,7,255),width=7)
    im=Image.alpha_composite(im,L.filter(ImageFilter.GaussianBlur(1.1)))
M=Image.new('L',(w*2,h*2));ImageDraw.Draw(M).rounded_rectangle((3,3,2*w-4,2*h-4),34,fill=255);im.putalpha(M.resize((w,h),Image.LANCZOS));im.save(B+'S5b/board/plate2.png')
# 143: quieter straw, brushed rather than drawn
s=Image.open(B+'S4a/board/straw.png');a=np.asarray(s).astype(float);l=a[...,:3].mean(2)/255;l=(l+noise(*l.shape,5,1.5)*.10).clip(0,1)
rgb=np.stack([30+l*165,22+l*138,14+l*88],-1);al=a[...,3]*(.86+.14*np.tanh(noise(*l.shape,3,3)+1))
o=Image.fromarray(np.dstack([rgb,al]).clip(0,255).astype('uint8'),'RGBA').filter(ImageFilter.GaussianBlur(1.0)).filter(ImageFilter.ModeFilter(3));o.save(B+'S4a/board/straw2.png')
