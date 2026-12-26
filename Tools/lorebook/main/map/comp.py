import numpy as np,math
from PIL import Image,ImageFilter,ImageDraw
from scipy.ndimage import gaussian_filter as G,map_coordinates
B='/home/user/lorebook/book/';r=np.random.default_rng(5);D=300
m=Image.open('map_hi.png').convert('RGB');p=Image.open('pencil_hi.png').convert('L')
w,h=m.size;a=np.asarray(m).astype(np.float32)/255
def n(s,sz=(h,w)):
    k=max(1,int(s/3));q=G(r.normal(size=(sz[0]//k+3,sz[1]//k+3)).astype(np.float32),s/k);q/=q.std()
    q=np.asarray(Image.fromarray(q).resize((sz[1],sz[0]),3)) if k>1 else q[:sz[0],:sz[1]]
    return q
paper=np.array([.89,.878,.785]);n1,n2,n40,n200=n(1),n(3.5),n(40),n(220)
# print: ink sits unevenly, and never as deep as black
ink=a/paper;ink=np.minimum(ink,1);cov=1-ink
cov*=np.clip(.93+.05*n2+.04*n1,.6,1)[...,None]
# red stone a hair out of register with the black
red=(a[...,0]-a[...,1]>.25)
base=paper*(1+.012*n1+.010*n2+.012*n40+.018*n200)[...,None]
img=base*(1-cov*.97)
# pencil: graphite catches on the tooth of the paper
q=1-np.asarray(p).astype(np.float32)/255;q=G(q,.8)
q*=np.clip(.98+.22*n1+.16*n2,.35,1)
img=img*(1-q[...,None]*.90)+q[...,None]*.90*np.array([.17,.165,.175])
# folds: four across, two down; opened many times
Y,X=np.mgrid[0:h,0:w].astype(np.float32)
sh=np.ones((h,w),np.float32);wear=np.zeros((h,w),np.float32)
for i,fx in enumerate([.25,.5,.75]):
    d=X-fx*w+3*np.sin(Y/310+i);s=1 if i%2 else -1
    sh+=s*.075*np.sign(d)*np.exp(-np.abs(d)/85)+(-.10)*np.exp(-(d/3.2)**2)+.07*np.exp(-((d-s*6)/4)**2)
    wear+=np.exp(-(d/4.5)**2)*(n2>.55)
d=Y-.5*h+3*np.sin(X/400)
sh+=.07*np.sign(d)*np.exp(-np.abs(d)/85)-.11*np.exp(-(d/3.2)**2)+.07*np.exp(-((d+6)/4)**2);wear+=np.exp(-(d/4.5)**2)*(n2>.5)
sh*=1+.05*(X/w-.5)*-1
img=img*sh[...,None]*(1)+0
wr=np.clip(G(np.clip(wear,0,1),.8),0,1)[...,None]*.75;img=img*(1-wr)+wr*np.array([.95,.94,.88])
img=np.clip(img,0,1)
im=Image.fromarray((img*255).astype(np.uint8))
# blue thumbs, the book's own
def th(i,x,y,ang,wd=.86,op=.9):
    global im
    t=Image.open(B+f'S4a/board/thumb{i}.png').convert('RGBA');k=wd*D/t.width;t=t.resize((int(t.width*k),int(t.height*k)),3).rotate(ang,expand=True,resample=3)
    al=np.asarray(t).astype(np.float32)/255;c=np.asarray(im).astype(np.float32)/255
    x,y=int(x*D),int(y*D);H,W_=al.shape[:2];x1,y1=min(w,x+W_),min(h,y+H);al=al[:y1-y,:x1-x];s=c[y:y1,x:x1].copy()
    s*=1-al[...,3:]*op*(1-al[...,:3]);cc=c.copy();cc[y:y1,x:x1]=s;im=Image.fromarray((cc*255).astype(np.uint8))
th(1,13.05,6.15,18);th(3,.45,8.1,-30);th(2,6.75,8.3,12);th(0,4.62,3.0,-40,.8,.75)
# edges: cut on three sides, torn on the left where it was pulled out of the binding
mask=np.ones((h,w),np.float32);e=14+16*np.abs(G(r.normal(size=h),30)*9)+G(r.normal(size=h),2.5)*9
mask[X<e[:,None]]=0
e2=e+7+8*np.abs(G(r.normal(size=h),6)*4);core=(X>=e[:,None])&(X<e2[:,None])
c=np.asarray(im).astype(np.float32)/255;c[core]=c[core]*.25+.75*np.array([.96,.95,.90]);
mask=G(mask,.7)
# lay it on the tar board
bd=Image.open(B+'PL/board/tar2.jpg').convert('RGB').resize((15*D,10*D),3);bd=np.asarray(bd).astype(np.float32)/255
ox,oy=int(.40*D),int(.38*D);S=np.zeros((10*D,15*D),np.float32);S[oy:oy+h,ox:ox+w]=mask
def shift(s,dx,dy): return np.roll(np.roll(s,dy,0),dx,1)
sh=np.clip(.55*G(shift(S,9,12),7)+.45*G(shift(S,24,30),26),0,1);bd=bd*(1-.80*sh)[...,None]
M=mask[...,None];bd[oy:oy+h,ox:ox+w]=bd[oy:oy+h,ox:ox+w]*(1-M)+c*M
out=Image.fromarray((np.clip(bd,0,1)*255).astype(np.uint8));out=out.rotate(0)
out.save('/home/user/lorebook/main/map/map_spread.png');out.resize((2000,1333),3).save('map_view.jpg',quality=90)
