# paper surfaces for this section, made in numpy -> board/. grey 128 is flat; laid on with soft-light
import numpy as np
from PIL import Image
D=100
def blur(a,s):
    m=min(int(s*3)+3,*[k-1 for k in a.shape if k>1]) if min(a.shape)>1 else 0
    if m: a=np.pad(a,m,mode='reflect');return _blur(a,s)[m:-m,m:-m]
    return _blur(a,s)
def _blur(a,s):
    h,w=a.shape;fy=np.fft.fftfreq(h)[:,None];fx=np.fft.fftfreq(w)[None]
    return np.fft.ifft2(np.fft.fft2(a)*np.exp(-2*(np.pi*s)**2*(fx*fx+fy*fy))).real
def noise(r,h,w,s):
    p=int(s*3)+2;a=blur(r.standard_normal((h+2*p,w+2*p)),s)[p:p+h,p:p+w];return (a-a.mean())/a.std()
def lit(z,k):   # light from the top left
    gy,gx=np.gradient(z);return k*(gx+gy)
def save(a,n,r,q=92):
    a=128+a+r.uniform(-.8,.8,a.shape);Image.fromarray(np.clip(a,0,255).astype(np.uint8),'L').save(f'board/{n}.jpg',quality=q);print(n,a.shape[::-1],round(float(a.std()),1))
def crinkle(r,h,w,n,soft=1.2):   # thin paper: many short shallow creases that change the slope
    y,x=np.mgrid[0:h,0:w].astype(float);z=np.zeros((h,w))
    for _ in range(n):
        t=r.uniform(0,np.pi);cx,cy=r.uniform(0,w),r.uniform(0,h);u=(x-cx)*np.cos(t)+(y-cy)*np.sin(t);v=-(x-cx)*np.sin(t)+(y-cy)*np.cos(t)
        L=r.uniform(60,260);z+=r.choice((-1,1))*r.uniform(.3,1)*np.abs(u+6*np.sin(v/40+t))*np.exp(-(v/L)**2-(u/(L*.6))**2)
    return blur(z,soft)
def folded(n,w,h,nx,ny,seed,tilt=7,crease=20,cr=30,wave=6,line=1,flip=False):
    r=np.random.default_rng(seed);W,H=int(w*D),int(h*D);y,x=np.mgrid[0:H,0:W].astype(float);a=np.zeros((H,W))
    if nx>1 or ny>1:
        for ax,k,L,t in((x,nx,W,y),(y,ny,H,x)):
            for i in range(1,k):
                wob=blur(r.standard_normal((1,max(W,H)*2)),14)[0];wob=wob/wob.std()*.5
                c=L*i/k+wob[t.astype(int)];d=ax-c;s=r.choice((-1,1)) if k>2 else 1
                g=r.uniform(.75,1.15)
                a+=g*s*crease*(np.exp(-np.abs(d)/22)*np.sign(d))*(.75+.25*noise(r,H,W,60))      # the paper bends either side
                a+=line*g*(-34*np.exp(-(d/1.0)**2)+30*np.exp(-((d-1.9)/1.0)**2))*(.72+.28*np.clip(noise(r,H,W,9),-2,2))
        ph=[r.uniform(-1,1,(ny,nx)) for _ in(0,1)];jx=np.clip((x*nx/W).astype(int),0,nx-1);jy=np.clip((y*ny/H).astype(int),0,ny-1)
        fx,fy=x*nx/W%1-.5,y*ny/H%1-.5
        a+=tilt*(ph[0][jy,jx]*fx*1.6+ph[1][jy,jx]*fy*1.6)
    a+=wave*noise(r,H,W,75)
    if cr: z=lit(crinkle(r,H,W,int(w*h*2.2)),1);a+=z/z.std()*cr/5
    if flip: a=-a[:,::-1]
    save(a,n,r)
def damp(n,w,h,seed):   # a page that has been wet and dried: long soft cockles, strongest at the edges
    r=np.random.default_rng(seed);W,H=int(w*D),int(h*D);y,x=np.mgrid[0:H,0:W].astype(float)
    q=y+26*noise(r,H,W,70)+.10*x;am=.45+.55*np.clip(np.abs(x/W-.55)*1.8+.25*noise(r,H,W,60),0,1.3)
    z=am*(np.sin(q/21)+.6*np.sin(q/12.7+1.3)+.35*noise(r,H,W,11));a=lit(z,1);a=a/a.std()*15+5*noise(r,H,W,60);save(a,n,r)
    # water marks: pale inside, a fine brown line where it stopped, feathered on the wet side
    f=noise(r,H,W,55)*.55+noise(r,H,W,14)*.13+noise(r,H,W,3)*.03;al=np.zeros((H,W))
    for lv,o in((y/H*4.6-3.7,1.),((1-y/H)*4.4-3.75+x/W*-.5,.75),(y/H*5-4.55+x/W*.5,.7)):
        d=(lv*1.0+f*.55);g=np.hypot(*np.gradient(blur(d,2)))+.0025;e=d/g          # distance in pixels to the shore, positive is wet
        al=np.maximum(al,o*(np.where(e>0,np.exp(-e/2.6)*.42+np.exp(-e/20)*.16+.055,np.exp(e/.9)*.42)))
    al*=.8+.2*np.clip(noise(r,H,W,20),-2,2)
    im=np.zeros((H,W,4),np.uint8);im[...,:3]=(104,70,34);im[...,3]=np.clip(al*255,0,255);Image.fromarray(im,'RGBA').save('board/damp_tide.png')
def ring(n,rad,col,seed,o=1,w=5.5,gap=.5):   # wet foot of an urn or a jar, 200 px to the inch
    r=np.random.default_rng(seed);R=int(rad*200);S=2*R+80;y,x=np.mgrid[0:S,0:S]-S/2.;t=np.arctan2(y,x);k=np.arange(1.,40)
    def per(p): c=r.standard_normal(39)*k**-p;f=r.uniform(0,6.28,39);v=sum(c[i]*np.cos(k[i]*t+f[i]) for i in range(39));return (v-v.mean())/v.std()
    d=np.hypot(x,y)-R-.9*per(1.7);wd=w*np.exp(.3*per(1.7));dens=np.clip(1-gap*(.5+.5*per(1.1)),.06,1.25)
    a=dens*(.62*np.exp(-(d/1.5)**2)+.5*np.exp(-((d+wd*2)/1.2)**2)*np.clip(per(1),0,1)+.26*((d<0)&(d>-wd*2))*(1+.2*noise(r,S,S,5)))+.05*np.exp(-np.abs(d+wd*2)/16)*(d<-wd*2)*dens+.018*(d<0)
    # two drops that ran
    for _ in range(3):
        th=r.uniform(0,6.28);q=R+r.uniform(8,26);c=np.hypot(x-q*np.cos(th),y-q*np.sin(th));s=r.uniform(2,5);a+=.45*np.exp(-((c-s)/1.1)**2)+.12*(c<s)
    im=np.zeros((S,S,4),np.uint8);im[...,:3]=col;im[...,3]=np.clip(blur(a,.6)*255*o,0,255);Image.fromarray(im,'RGBA').save(f'board/{n}.png');print(n,S/200)
def dustline(n,h,seed):   # pale dust that has run down into a fold
    r=np.random.default_rng(seed);H,W=int(h*200),160;im=np.zeros((H,W,4),np.uint8);y,x=np.mgrid[0:H,0:W].astype(float);x-=W/2
    lie=np.clip(.35+.65*(y/H)+.5*noise(r,H,W,70),.05,1.6);p=lie*(.55*np.exp(-np.abs(x)/3.2)+.10*np.exp(-np.abs(x)/13));g=r.random((H,W))
    a=np.clip(np.where(g<p,r.uniform(.45,1,(H,W)),0)+.35*p,0,1);a=blur(a,.55);c=np.array([(250,246,232),(236,226,200),(205,188,150)])[r.integers(0,3,(H,W))];im[...,:3]=c;im[...,3]=np.clip(a*255*1.25,0,255)
    Image.fromarray(im,'RGBA').save(f'board/{n}.png')
folded('t_fool',6.4,9.3,1,3,41,tilt=5,crease=26,line=2.0,cr=8,wave=7)      # stiff foolscap
for i in range(4): folded(f't_leaf{i}',3.5,9.0,1,1,50+i,cr=9,wave=9)        # school leaves
for i in range(5): folded(f't_card{i}',6.3,4.35,1,1,60+i,cr=0,wave=5)       # card
folded('t_bill',6.2,7.1,1,2,71,tilt=16,crease=44,line=2.6,cr=16,wave=9)     # handbill
folded('t_oil',13.4,8.2,1,1,72,cr=0,wave=9)
folded('t_knit',6.9,9.45,4,1,73,tilt=26,crease=36,line=2.4,cr=42,wave=9)    # folded to three fingers, then a neck
folded('t_iv1',6.4,9.3,2,3,74,tilt=9,crease=20,line=1.7,cr=26,wave=9);folded('t_iv2',6.4,9.3,2,3,75,tilt=9,crease=20,line=1.7,cr=26,wave=9)
