# six printed things, two to a spread, laid on the tar board. Each has its own press.
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter as G
B='/home/user/lorebook/book/';D=300;r=np.random.default_rng(8)
def n(s,h,w):
    k=max(1,int(s/3));q=G(r.normal(size=(h//k+3,w//k+3)).astype(np.float32),s/k);q/=q.std()
    return np.asarray(Image.fromarray(q).resize((w,h),3)) if k>1 else q[:h,:w]
def item(i,wd):
    im=Image.open(f'p{i}_hi.png').convert('RGB');k=wd*D/im.width;im=im.resize((int(im.width*k),int(im.height*k)),3)
    a=np.asarray(im).astype(np.float32)/255;h,w=a.shape[:2];n1,n2,n40,n150=n(1,h,w),n(3.5,h,w),n(40,h,w),n(150,h,w)
    Y,X=np.mgrid[0:h,0:w].astype(np.float32)
    if i==6:                               # lithographed tin: gloss, a bright rim, rubbed paint
        R=np.hypot(X-w/2,Y-h/2)/(w*350/720);m=np.clip((1-R)*w*.486+.5,0,1)
        ang=np.arctan2(Y-h/2,X-w/2);rim=np.exp(-((R-.985)/.013)**2)
        a=a*(1+.10*np.cos(ang+2.3)*np.clip(R,0,1)+.012*n1)[...,None]
        a=a*(1-rim[...,None]*.8)+rim[...,None]*.8*(np.array([.72,.68,.58])*(1+.32*np.cos(ang+2.3))[...,None])
        c=((n2>2.35)|((R>.9)&(n(5,h,w)>2.0)))*1.;c=G(c.astype(np.float32),.8)[...,None]
        a=a*(1-c)+c*np.array([.55,.52,.46]);return np.clip(a,0,1),m
    if i in(1,2,3):                        # lino and litho: solid colours that break up a little; paper shows
        gap={1:2.55,2:2.7,3:2.8}[i];c=G((n2>gap).astype(np.float32),.7)[...,None]*.8;a=a*(1+.018*n1+.022*n2+.02*n40)[...,None];a=a*(1-c)+c*np.array([.93,.89,.79])
    if i==4: a=a*(1+.02*n1+.012*n2+.03*n150)[...,None]
    if i==5: a=a*(1+.015*n1+.02*n40)[...,None]
    # folded for the post, or pasted: soft creases
    sh=np.ones((h,w),np.float32)
    for v,q,d in ([(.5*h,1,Y)] if i in(1,3,5) else [(.5*h,1,Y),(.5*w,-1,X)] if i==4 else []):
        e=d-v+2*np.sin((X+Y)/330);sh+=q*.05*np.sign(e)*np.exp(-np.abs(e)/80)-.09*np.exp(-(e/2.6)**2)+.06*np.exp(-((e+5)/4)**2)
    a=a*(sh*(1+.015*n150))[...,None]
    e=3+2*G(r.normal(size=(h,w)).astype(np.float32),3)*4;m=((X>e)&(Y>e)&(X<w-e)&(Y<h-e)).astype(np.float32);return np.clip(a,0,1),G(m,.7)
def spread(name,L):
    bd=np.asarray(Image.open(B+'PL/board/tar2.jpg').convert('RGB').resize((15*D,10*D),3)).astype(np.float32)/255
    for i,x,y,wd,rot in L:
        a,m=item(i,wd);A=Image.fromarray((np.dstack([a,m])*255).astype(np.uint8),'RGBA').rotate(rot,expand=True,resample=3)
        A=np.asarray(A).astype(np.float32)/255;h,w=A.shape[:2];x=int(x*D-w/2);y=int(y*D-h/2);S=np.zeros((10*D,15*D),np.float32);S[y:y+h,x:x+w]=A[...,3]
        f=lambda dx,dy:np.roll(np.roll(S,dy,0),dx,1)
        sh=np.clip(.6*G(f(8,11),7)+.4*G(f(24,30),26),0,1);bd*=(1-.8*sh)[...,None];M=A[...,3:]
        bd[y:y+h,x:x+w]=bd[y:y+h,x:x+w]*(1-M)+A[...,:3]*M
    o=Image.fromarray((np.clip(bd,0,1)*255).astype(np.uint8));o.save(name+'.png');o.resize((1500,1000),3).save(name+'_view.jpg',quality=90)
import sys
S={'posters_1':[(1,3.75,5,6.5,0),(2,11.25,5,6.5,0)],'posters_2':[(3,3.75,5,6.5,0),(4,11.25,5,6.3,.8)],'posters_3':[(5,3.75,5,6.5,-.7),(6,11.25,5,5.9,0)]}
spread(sys.argv[1],S[sys.argv[1]])
