# bakes the painted boards and cut-outs of this section into board/. helpers from S1/mkart.py. run: python3 mkart.py [names]
import sys,io,math
from PIL import Image,ImageDraw,ImageFilter,ImageFont,ImageChops
import numpy as np
from fontTools.ttLib import TTFont
P=160;W,H=15*P,10*P
rs=np.random.RandomState
def blur(a,sx,sy):
    im=Image.fromarray(a.astype(np.float32),'F')
    def one(im,s,ax):
        if s<=0: return im
        n=np.asarray(im);k=int(s*3)+1;x=np.arange(-k,k+1);g=np.exp(-x*x/(2*s*s));g/=g.sum()
        pad=[(k,k),(0,0)] if ax==0 else [(0,0),(k,k)]
        q=np.pad(n,pad,'reflect');f=np.apply_along_axis(lambda v:np.convolve(v,g,'valid'),ax,q) if q.size<4e5 else fftc(q,g,ax,k)
        return Image.fromarray(f.astype(np.float32),'F')
    return np.asarray(one(one(im,sx,1),sy,0))
def fftc(q,g,ax,k):
    n=q.shape[ax]+len(g);F=np.fft.rfft(q,n,axis=ax);G=np.fft.rfft(g,n);G=G[:,None] if ax==0 else G[None,:]
    r=np.fft.irfft(F*G,n,axis=ax);s=slice(2*k,2*k+q.shape[ax]-2*k);return r[s] if ax==0 else r[:,s]
def noise(h,w,sx,sy,seed):
    f=max(1,int(min(sx,sy)/3)) if min(sx,sy)>6 else 1
    n=blur(rs(seed).randn(h//f+2,w//f+2),sx/f,sy/f);n=(n-n.mean())/n.std()
    return np.asarray(Image.fromarray(n.astype(np.float32),'F').resize((w,h),Image.BICUBIC)) if f>1 else n[:h,:w]
def sig(x): return 1/(1+np.exp(-np.clip(x,-30,30)))
YY,XX=np.mgrid[0:H,0:W]/P
def dry(d,ax,seed,amp=.5,soft=.03):
    "alpha of a dry brush edge; d = signed distance in inches into the paint, ax = way the brush was drawn"
    s=noise(H,W,70,1.6,seed) if ax=='x' else noise(H,W,1.6,70,seed)
    l=noise(H,W,60,60,seed+1);g=noise(H,W,1.1,1.1,seed+2)
    return sig((d+amp*(.42*s+.4*l)+.05*g-.0)/soft)
def dry2(d,seed,amp=.7,grain=.35,soft=.06):
    "a loaded brush running out sideways: broad bristle bands that break up on the tooth of the ground"
    s=.75*noise(H,W,150,9,seed)+.45*noise(H,W,110,3.4,seed+3);l=noise(H,W,50,70,seed+1)
    g=.6*noise(H,W,5,1.6,seed+2)+.6*noise(H,W,2,2,seed+4)
    e=d+amp*(.5*s+.35*l);t=np.clip(1-np.abs(e)/1.1,0,1)
    return sig((e+grain*g*t)/soft)
def load(n,w,extra=1):
    im=Image.open(f'../art/c5_{n}.jpg').convert('RGB');ww=int(w*P);hh=int(im.height*ww/im.width)
    return im.resize((ww,hh),Image.LANCZOS)
def layer(im,x,y,fill=(20,19,20)):
    c=Image.new('RGB',(W,H),fill);c.paste(im,(int(x*P),int(y*P)));m=np.zeros((H,W));x0,y0=int(x*P),int(y*P)
    m[max(0,y0):max(0,y0+im.height),max(0,x0):max(0,x0+im.width)]=1
    return np.asarray(c,float),m
def board(n,b=1.0): return np.clip(np.asarray(Image.open(f'board/{n}.jpg').convert('RGB').resize((W,H),Image.LANCZOS),float)*b,0,255)
def save(a,n,q=89): Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(f'board/{n}.jpg',quality=q,optimize=True)
def ridge(base,alpha,k=26,dark=.35):
    "raised lip and small shadow where a slab of paint ends on plaster"
    a=blur(alpha,1.2,1.2);gy,gx=np.gradient(a);r=-(gx+gy)
    s=np.roll(np.roll(blur(alpha,3,3),5,0),4,1);s[:6]=alpha[:6];s[:,:5]=alpha[:,:5];sh=np.clip(s-alpha,0,1)
    return base*(1-dark*sh[...,None])+np.clip(-r,-1,1)[...,None]*k*0+np.clip((gx+gy),-1,1)[...,None]*k*4*alpha[...,None]
_f={}
def font(file,size):
    if file not in _f:
        t=TTFont(f'../fonts/{file}.woff2');t.flavor=None;b=io.BytesIO();t.save(b);_f[file]=b.getvalue()
    return ImageFont.truetype(io.BytesIO(_f[file]),size)


SRC={}
def src(n):
    if n not in SRC: SRC[n]=moth() if n=='moth0' else Image.open(f'../art/c5_{n}.jpg').convert('RGB')
    return SRC[n]
def curve(pts,n=60):
    "Catmull-Rom through points"
    p=[pts[0]]+list(pts)+[pts[-1]];o=[]
    for i in range(1,len(p)-2):
        a,b,c,d=[np.array(q,float) for q in p[i-1:i+3]]
        for t in np.linspace(0,1,n,endpoint=False): o.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return np.array(o+[np.array(pts[-1],float)])
def poly(size,pts,s=1):
    m=Image.new('L',size,0);ImageDraw.Draw(m).polygon([tuple(p) for p in pts],fill=255);return np.asarray(m,float)/255
def moth():
    "the text says there is no works in it, only one hair round a peg: paint the wheels out and lay the hair in"
    im=Image.open('../art/c5_mothplate.jpg').convert('RGB');A=np.asarray(im,float);dy=350
    x0,y0,x1,y1=740,480+dy,1100,1110+dy;c=A[y0:y1,x0:x1].copy();h,w=c.shape[:2]
    P_=[(838,498),(985,498),(1008,560),(1022,690),(1046,830),(1052,1000),(1034,1064),(812,1058),(786,930),(784,870),(800,760),(808,640),(818,560)]
    k=poly((w,h),[(x-x0,y+dy-y0) for x,y in P_]);k=sig((blur(k,2.5,2.5)-.5+.10*noise(h,w,3,9,5))/.10)
    q=np.asarray(Image.open('../art/c5_shopnails.jpg').convert('RGB').crop((1660,1290,2140,1650)).resize((h+40,w+30)).rotate(90,expand=True),float)[8:8+h,8:8+w].mean(2);v=np.clip((q-14)/120,0,.9)*.75+.05*noise(h,w,2,16,7)*0+.05
    yy,xx=np.mgrid[0:h,0:w].astype(float);u=(xx+x0-915)/125;v*=1-.55*np.clip(np.abs(u),0,1)**2;v*=.75+.5*(yy/h)
    d=np.stack([15+118*v,12+82*v,10+52*v],-1)
    c=c*(1-k[...,None])+d*k[...,None];o=A.copy();o[y0:y1,x0:x1]=c
    # the small plate at the foot and the peg are the painter's own
    for cx,cy,rx,ry in((972,1052,44,24),(906,612,19,19)):
        a,b,e,f=cx-rx-8,cy+dy-ry-8,cx+rx+8,cy+dy+ry+8;yy,xx=np.mgrid[b:f,a:e];q=sig((1-((xx-cx)/rx)**2-((yy-cy-dy)/ry)**2)/.12)[...,None];o[b:f,a:e]=o[b:f,a:e]*(1-q)+A[b:f,a:e]*q
    S=4;W_,H_=x1-x0,y1-y0;L={}
    def st(path,wd,col,al,off=(0,0),seed=1):
        m=Image.new('L',(W_*S,H_*S),0);dr=ImageDraw.Draw(m);r=rs(seed);j=blur(r.randn(1,len(path)),0,0)[0] if 0 else np.convolve(r.randn(len(path)+40),np.ones(12)/12,'same')[:len(path)]
        for i in range(len(path)-1):
            (xa,ya),(xb,yb)=path[i],path[i+1];ww=(wd(i/len(path)) if callable(wd) else wd)*(1+.35*j[i])*S
            f=lambda x,y:((x+off[0]-x0)*S,(y+off[1]+dy-y0)*S);p,q=f(xa,ya),f(xb,yb);dr.line([p,q],fill=255,width=max(1,int(ww)));dr.ellipse([q[0]-ww/2,q[1]-ww/2,q[0]+ww/2,q[1]+ww/2],fill=255)
        k=np.asarray(m.resize((W_,H_),Image.LANCZOS),float)/255*al;k=k[...,None];o[y0:y1,x0:x1]=o[y0:y1,x0:x1]*(1-k)+np.array(col,float)*k
    t=np.linspace(0,1,150);loop=[(906+(27+9*a)*math.cos(-2.2+a*4*math.pi),612+(25+9*a)*math.sin(-2.2+a*4*math.pi)) for a in t]
    path=np.concatenate([curve([(850,506),(858,540),(876,570),loop[0]],30),np.array(loop),curve([loop[-1],(866,640),(850,720),(872,800),(926,870),(944,940),(930,1000),(958,1040),(972,1050)],40)])
    wd=lambda u:5.6*(1-.62*math.exp(-((u-.735)/.055)**2))
    st(path,lambda u:wd(u)+3,(8,5,3),.75,(4,5));st(path,wd,(150,98,34),1);st(path,lambda u:wd(u)*.62,(222,172,70),1,(-.7,-.8),2);st(path,lambda u:wd(u)*.24,(255,236,176),.85,(-1.4,-1.5),3)
    tail=curve([(972,1050),(1000,1030),(1016,985),(1004,950)],30);st(tail,4.4,(8,5,3),.6,(3,4));st(tail,2.4,(206,154,62),1);st(tail,.9,(255,236,176),.7,(-.6,-.6))
    # where the spoon slipped: a bright scratch across the case
    sc=curve([(1036,700),(1052,735),(1074,762),(1086,800)],20);st(sc,5,(20,12,6),.8,(2,2));st(sc,3.2,(240,226,196),1)
    r=Image.fromarray(np.clip(o,0,255).astype(np.uint8));r.save('board/moth_plate.jpg',quality=92);return r
def cut(n,box,ppi,rot=0,cover=None,drop=None,thr=.80,flip=False):
    "an object off a white painting: (ratio to its own ground, mask), at 160 to the inch"
    im=src(n);w0,h0=im.size;pad=60;b=(max(0,box[0]-pad),max(0,box[1]-pad),min(w0,box[2]+pad),min(h0,box[3]+pad));c=im.crop(b);s=P/ppi
    c=c.resize((round(c.width*s),round(c.height*s)),Image.LANCZOS);L=np.asarray(c,float);h,w=L.shape[:2]
    lum=L.mean(2);wt=(lum>172)*1.+1e-3;sg=70*s;ref=np.stack([blur(L[...,i]*wt,sg,sg)/blur(wt,sg,sg) for i in range(3)],-1);r=np.clip(L/np.maximum(ref,150),0,1.06)
    m=np.zeros((h,w));q=[int((box[i]-b[i%2])*s) for i in range(4)];m[q[1]:q[3],q[0]:q[2]]=1
    if cover: m*=poly((w,h),[((x-b[0])*s,(y-b[1])*s) for x,y in cover])
    for d in drop or []: m*=1-poly((w,h),[((x-b[0])*s,(y-b[1])*s) for x,y in d])
    m=blur(m,4,4);g=blur(r.min(2),1.4,1.4);k=sig((thr-g)/.035)*m;k=np.clip(blur(k,3.2,3.2)*2.6,0,1)*m
    solid=np.clip(blur((r.min(2)<.8)*m,9,9)*2.2-.25,0,1)      # inside the object the painter's lights stay
    k=np.maximum(k,solid)
    if rot:
        R_=lambda a,f:np.asarray(Image.fromarray(a.astype(np.float32),'F').rotate(rot,Image.BICUBIC,expand=True,fillcolor=f),float)
        r=np.stack([R_(r[...,i],1.) for i in range(3)],-1);k=np.clip(R_(k,0.),0,1)
    if flip: r=r[:,::-1];k=k[:,::-1]
    return r,k
def lay(o,rk,x,y,centre=False,shadow=0):
    r,k=rk;h,w=k.shape;X,Y=int(x*P),int(y*P)
    if centre: X-=w//2;Y-=h//2
    a,b,c,d=max(0,X),max(0,Y),min(W,X+w),min(H,Y+h);r=r[b-Y:d-Y,a-X:c-X];k=k[b-Y:d-Y,a-X:c-X,None];g=o[b:d,a:c]
    o[b:d,a:c]=g*(1-k)+g*r*k;return o
def feather(img,x,y,w,ground,l=None,r=None,t=None,b=None,seed=1,box=None):
    "a painting laid into black; sides given as (where, softness) end in dry strokes"
    im=img if not isinstance(img,str) else src(img)
    if box: im=im.crop(box)
    s=int(w*P)/im.width;im=im.resize((int(w*P),int(im.height*s)),Image.LANCZOS);L,m=layer(im,x,y);al=m.copy()
    if l: al*=dry2(XX-l[0],seed,*l[1:])
    if r: al*=dry2(r[0]-XX,seed+7,*r[1:])
    if t: al*=dry(YY-t[0],'x',seed+11,*t[1:])
    if b: al*=dry(b[0]-YY,'x',seed+17,*b[1:])
    return ground*(1-al[...,None])+L*al[...,None]

HERON=[(1740,120),(2470,120),(2470,1600),(2080,1600),(2080,1520),(1945,1505),(1955,1445),(2060,1425),(2040,1200),(1850,900),(1740,600)]
SPOON=[(1420,1300),(1700,1290),(1720,1700),(1500,1900),(1290,2150),(1120,2140),(1130,2000),(1380,1800),(1440,1700),(1425,1500)]
FLK=[(1108,1405),(1160,1405),(1160,1445),(1108,1445)]
SCIS=[(1712,1228),(1800,1228),(2130,1352),(2200,1345),(2250,1343),(2288,1385),(2289,1450),(2225,1612),(2060,1605),(2045,1480),(1712,1375)]
def sp01():   # the opening: one tray of things
    o=board('salt1',1.1)
    lay(o,cut('retired',(70,200,2330,1200),324,cover=[(180,190),(700,190),(700,420),(1180,300),(1560,430),(1900,470),(2330,700),(2330,900),(1980,1200),(1500,1210),(1250,1120),(960,1175),(200,1000),(150,700),(160,190)]),7.62,5.75)
    lay(o,cut('lacquer',(110,470,2370,1390),386,drop=[[(1650,1190),(1900,1190),(1900,1460),(1650,1460)]]),.42,6.35)
    lay(o,cut('animals',(1740,130,2450,1580),262,cover=HERON),7.6,.2)
    lay(o,cut('animals',(630,1010,1130,1510),205,drop=[FLK]),4.68,.42)
    lay(o,cut('retired',(1715,1235,2305,1610),196,rot=62,cover=SCIS),4.25,3.3)
    lay(o,cut('lacquer',(1690,1210,1880,1440),220),2.9,4.85)
    save(o,'sp01')
def sp03():   # the man with the net, let into the black on the right
    o=feather('mothman',-.12,-.12,8.62,board('tar1'),r=(8.05,.5,.35,.06),seed=21,box=(14,14,1800,2160));save(o,'sp03')
def sp05():   # the moth, its back off
    o=board('salt2',1.1);lay(o,cut('moth0',(40,395,1775,1850),166,drop=[[(1400,1330),(1800,1200),(1800,2272),(1140,2272),(1300,1850),(1400,1500)]]),4.02,.12)
    lay(o,cut('moth0',(1130,1300,1690,2130),182,cover=SPOON,drop=[[(1590,1690),(1690,1690),(1690,1800),(1590,1800)]]),.85,4.7);save(o,'sp05')
def sp09():   # brass friends, drawn to one scale: the boot is 28 cm and 2.1 in, so the heron fills the page
    o=board('salt4',1.1)
    for b,ppi,x,base in(((110,1140,615,1512),240,.35,9.05),((625,1010,1130,1520),345,3.15,9.05),((1110,1335,1355,1520),166,5.3,9.12),((1365,1185,2030,1520),153,1.1,5.75),((1740,130,2460,1590),158,9.45,9.5)):
        cv=HERON if b[0]==1740 else None;dp=[[(1945,1425),(2100,1415),(2100,1600),(1945,1600)]] if b[0]==1365 else [FLK] if b[0]==625 else None
        rk=cut('animals',b,ppi,cover=cv,drop=dp);lay(o,rk,x,base-rk[1].shape[0]/P+60/ppi)
    save(o,'sp09')
def sp11(): save(feather('eleventh',7.5,-.1,8.2,board('tar2'),seed=31,box=(22,22,1800,2230)),'sp11')
def sp15(): save(feather('slippers',3.5,-4.0,11.6,board('tar3'),l=(4.2,.42,.3,.05),b=(10.3,.3,.05),seed=43,box=(6,20,1795,2250)),'sp15')
def sp17(): save(feather('crick',7.5,-.12,8.2,board('salt3',1.1),seed=3,box=(22,20,1795,2250)),'sp17')
def sp19(): save(feather('capstan',-.2,-.18,15.45,board('tar1'),seed=3,box=(20,20,2476,1644)),'sp19')
def sp23():
    save(feather('shopnails',-.42,2.22,8.95,board('tar2'),r=(8.6,.3,.2,.04),t=(2.72,.16,.10),b=(8.05,.25,.10),seed=51,box=(14,14,2482,1650)),'sp23')
def sp25(): save(feather('lacquer',-.12,-.12,15.24,board('salt1'),seed=3,box=(16,12,2480,1652)),'sp25')
def gold():   # only the cracks
    im=src('lacquer');L=np.asarray(im,float);R_,G,B=L[...,0],L[...,1],L[...,2];sat=(R_-B)/np.maximum(R_,1)
    k=sig((sat-.30)/.04)*sig((R_-118)/10);w,h=im.size;m=np.zeros((h,w))
    for p in([(505,515),(560,515),(730,585),(735,620),(590,612),(505,545)],[(140,700),(330,635),(395,660),(390,700),(250,715),(190,760),(140,755)],[(690,735),(740,735),(835,830),(830,855),(720,790)],[(1205,735),(1260,735),(1330,820),(1390,835),(1460,765),(1540,760),(1590,870),(1570,890),(1500,820),(1380,900),(1345,930),(1330,900),(1240,885),(1330,850)],[(1445,490),(1620,490),(1600,540),(1580,575),(1545,575),(1530,535),(1450,515)],[(1825,725),(1870,725),(1950,850),(2100,830),(2105,870),(1970,905),(1965,1045),(1930,1045),(1930,870)]):
        m=np.maximum(m,poly((w,h),p))
    m=blur(m,3,3);k=np.clip(blur(k*m,1,1)*1.5,0,1);k*=sig((blur(k,5,5)-.30)/.05);C=np.clip((L-60)*1.12+52,0,255);q=Image.fromarray((k*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.8));wt=blur(k,2.2,2.2)[...,None]+1e-3;S_=np.stack([blur(C[...,i]*k,2.2,2.2) for i in range(3)],-1)/wt
    C=np.where(k[...,None]>.6,C,S_);k=np.asarray(q,float)/255;C=np.clip((C-150)*1.15+150,0,255);o=np.dstack([C,k*255]).clip(0,255).astype(np.uint8)
    o=Image.fromarray(o,'RGBA').crop((130,480,2130,1070));o.save('board/gold.png',optimize=True);print(o.size)
def candle():   # the end of a candle, lying on its side: wax lets light in, so the dark side stays warm
    w,h=1000,520;yy,xx=np.mgrid[0:h,0:w].astype(float)
    n=noise(h,w,60,5,3);n2=noise(h,w,16,16,4);fi=noise(h,w,1.6,1.6,6);br=noise(h,w,40,2.2,9);cy=250;x0,x1=215,760
    top=5*noise(h,w,46,900,5)[0:1];bot=5*noise(h,w,52,900,8)[0:1];R=112-10*np.clip((330-xx)/120,0,1)**2
    v=np.where(yy<cy,(yy-cy)/(R+top),(yy-cy)/(R+bot));cv=np.sqrt(np.clip(1-v*v,0,1))
    e0=x0+16-26*cv+3*n2;e1=x1+18*cv+2*n2
    body=sig((1-np.abs(v))*R/1.6)*sig((xx-e0)/1.6)*sig((e1-xx)/1.6)
    # wax that ran while it burned, set along the side
    z=np.zeros((h,w))
    for y0,wd,ln_,hh in((-.30,.13,250,1.),(.22,.16,330,1.),(.66,.13,190,.9),(-.72,.10,150,.8)):
        u=np.clip((xx-x0)/ln_,0,1.4);z=np.maximum(z,hh*np.clip(1-((v-y0-.03*np.sin(xx/38+y0*9))/(wd*(1.05-.35*u+.55*np.exp(-((u-.93)/.10)**2))))**2,0,1)**.55*sig((1-u)/.03))
    z=blur(z,2.2,2.2);gy,gx=np.gradient(z)
    lam=np.clip(.55*cv-.62*v+.34,0,1.15);li=.30+.62*lam+3.4*np.clip(gx*.5+gy,-.09,.09)+.018*n+.022*br+.014*fi
    li+=.10*sig((v-.80)/.05)                                  # light off the paper
    li+=.16*np.exp(-((v+.46+.02*n)/.055)**2)*sig((xx-300)/20)*sig((735-xx)/14)*np.clip(.75+.35*n2,0,1.2)
    li-=.10*sig((xx-(e1-16))/5)
    # the burnt end, seen a little from the front: a shallow cup with a soft lip
    ew=31;ex=x0-2;rr=np.sqrt(((xx-ex)/(ew+1.5*n2))**2+((yy-cy)/(R*.97))**2);face=sig((1-rr)/.025);cup=sig((.80+.03*n2-rr)/.05)
    lf=.93-.10*(yy-cy)/R+.03*n2;lc=.80+.13*(yy-cy)/R-.12*sig((ex-6-xx)/10)+.03*n2
    li=li*(1-face)+face*(lf*(1-cup)+lc*cup);k=np.clip(np.maximum(body,face),0,1);li=np.clip(li,0,1.08)
    st=np.array([[0,.30,.62,1.08],[116,176,226,255],[78,136,204,249],[38,82,152,226]],float)
    col=np.stack([np.interp(li,st[0],c) for c in st[1:]],-1)
    ed=np.clip(1-np.abs(blur(k,1.6,1.6)-.5)*2.6,0,1)*sig((noise(h,w,50,50,8)+.4)/.4)*.55;col=col*(1-ed[...,None])+np.array([70,44,20])*ed[...,None]
    so=np.exp(-(((xx-ex-3)/13)**2+((yy-cy)/22)**2))[...,None]*.8;col=col*(1-so)+np.array([44,30,20])*so
    im=Image.fromarray(np.dstack([col,k*255]).clip(0,255).astype(np.uint8),'RGBA');d=ImageDraw.Draw(im)
    c=curve([(ex+4,cy+2),(ex-20,cy-3),(ex-44,cy-17),(ex-60,cy-40),(ex-58,cy-52)],24)
    for i,(a,b) in enumerate(c): q=6.2-1.6*i/len(c)+rs(i).rand()*1.3;d.ellipse([a-q,b-q,a+q,b+q],fill=(24,18,15,255))
    for i,(a,b) in enumerate(c[::5]): d.line([(a-3,b-3),(a+3,b-5)],fill=(104,88,72,255),width=2)
    a=np.asarray(im,float);al=a[...,3]/255;sh=np.roll(np.roll(blur(al,4,4),14,0),9,1)*.46+np.roll(np.roll(blur(al,15,15),30,0),20,1)*.26;sh*=sig((yy-cy+30)/40)
    A_=al+sh*(1-al);C=(a[...,:3]*al[...,None]+np.array([52,34,16.])*(sh*(1-al))[...,None])/np.maximum(A_,1e-3)[...,None]
    Image.fromarray(np.dstack([C,A_*255]).clip(0,255).astype(np.uint8),'RGBA').rotate(9,Image.BICUBIC,expand=True).save('board/candle.png',optimize=True)
def over(o,c,a): return o*(1-a[...,None])+c*a[...,None]
def sp13():   # five sailmaker's needles: round shank, three-edged point, an eye, and pitch still on them
    o=board('salt2',1.0);S=2;ND=[(8.75,1.05,4.5,17,1),(9.35,2.75,4.3,-13,2),(10.0,.85,4.4,39,3),(8.95,3.85,4.45,-4,4),(9.9,4.05,4.35,-33,5)]
    PS=P*S;hh,ww=int(1.1*PS),int(5.2*PS);y,x=np.mgrid[0:hh,0:ww].astype(float);x=x/PS-.35;y=y/PS-.55
    for X,Y,L,ang,sd in ND:
        q=rs(sd);u=x/L;bl=.60                                           # blade from here to the point
        hw=np.where(u<bl,.036+.010*np.clip((.10-u)/.10,0,1)*np.clip(u/.012,0,1),.036+.030*np.sin(np.clip((u-bl)/(1-bl),0,1)*np.pi)**.8*(1-np.clip((u-bl)/(1-bl),0,1))+.0)
        hw=np.where(u>bl,np.minimum(hw,(1-u)*L*.075+.004),hw)*np.clip(u/.008,0,1)**.5;hw=np.maximum(hw,1e-4)
        m=sig((hw-np.abs(y))*PS/1.0)*(u>0)*(u<1)*(hw>.003);v=np.clip(y/hw,-1,1);n=noise(hh,ww,60,1.5,sd*11);n1=noise(hh,ww,2,2,sd*11+1);n2=noise(hh,ww,26,26,sd*11+2)
        rd=.20+.72*np.exp(-((v+.38)/.26)**2)+.20*np.exp(-((v-.72)/.16)**2);fl=np.where(v<-.06+.05*n2,.80+.10*n,.25+.08*n);fl=fl+.55*np.exp(-((v+.06)/.07)**2)
        t_=sig((u-bl-.02)/.012);s=rd*(1-t_)+fl*t_+.05*n+.04*n1;rust=np.clip(.5*n2-.35+.25*n1,0,.7)
        C=np.stack([34+206*s,31+200*s,29+188*s],-1);C=C*(1-rust[...,None])+C*np.array([.80,.52,.32])*rust[...,None]
        ey=sig((1-((x-.17)/.10)**2-(y/.0165)**2)/.18);C=over(C,np.array([26,20,16.]),ey);C=C+(np.exp(-(((np.abs(y)-.024)/.006)**2))*sig((.12-np.abs(x-.17))/.01)*60)[...,None]
        # the pitch: a drawn-out lump, thick in the middle and pulled into threads
        c0=q.uniform(.30,.48)*L;ln_=q.uniform(.42,.72);g=np.clip(1-np.abs((x-c0)/ln_)**1.7,0,1);pw=(.036+.040*g**.7*(1+.10*n2)+.004*n2)*(g>0)
        off=.018*np.sin(x*4+sd);d=pw-np.abs(y-off-.008*noise(hh,ww,14,14,sd*7));pm=sig(d*PS/1.4)*sig((g-.10)/.02)*(g>.02)
        z=blur(np.sqrt(np.clip(d,0,1))*pm+.010*noise(hh,ww,9,7,sd*5)*pm,3,3);gy,gx=np.gradient(z);lit=gx*.5+gy;lit=lit/np.percentile(lit[pm>.6],98)
        pc=np.stack([22+0*x,15+0*x,10+0*x],-1)+(np.clip(lit,0,1)**1.6*60)[...,None]*np.array([.95,.74,.5])+(sig((lit-.93)/.05)*sig((n2+.2)/.3)*sig((d-.010)/.004)*150)[...,None]
        C=over(C,pc,np.where(m>.98,pm,sig((pm-.05)/.01)));A=np.maximum(m,pm)
        im=Image.fromarray(np.dstack([C,A*255]).clip(0,255).astype(np.uint8),'RGBA');D=int(5.6*PS);cv=Image.new('RGBA',(D*2,D*2));cv.paste(im,(D-int(.35*PS),D-int(.55*PS)))
        cv=cv.rotate(-ang,Image.BICUBIC,center=(D,D)).resize((D*2//S,D*2//S),Image.LANCZOS);a=np.asarray(cv,float);dd=D//S
        X0,Y0=int(X*P)-dd,int(Y*P)-dd;F=np.zeros((H,W,4));ax,ay=max(0,X0),max(0,Y0);bx,by=min(W,X0+dd*2),min(H,Y0+dd*2);F[ay:by,ax:bx]=a[ay-Y0:by-Y0,ax-X0:bx-X0]
        al=F[...,3]/255;sh=np.roll(np.roll(blur(al,1.4,1.4),5,0),4,1)*.62+np.roll(np.roll(blur(al,5,5),11,0),8,1)*.30
        o=o*(1-(sh*(1-al))[...,None]*np.array([.80,.84,.90]));o=over(o,F[...,:3],al)
    save(o,'sp13',91)
def gum():   # a bead of brown gum, squeezed flat, that has kept a scrap of what it was stuck to
    w,h=560,460;yy,xx=np.mgrid[0:h,0:w].astype(float);n=noise(h,w,46,46,3);n1=noise(h,w,16,16,4);n2=noise(h,w,3,3,5)
    f=1-np.sqrt(((xx-262)/150)**2+((yy-222)/112)**2)+.13*n+.035*n1;film=1-np.sqrt(((xx-300)/215)**2+((yy-262)/150)**2)+.20*n+.05*n1+.02*n2
    k=sig(f/.012);kf=sig(film/.015)*.80;z=blur(np.clip(f,0,1)**.5,5,5)*70+blur(n1,3,3)*1.1*k;gy,gx=np.gradient(z);nz=1/np.sqrt(1+gx*gx+gy*gy);nx,ny=-gx*nz,-gy*nz
    dp=np.clip(f*1.7,0,1);C=np.stack([np.interp(dp,[0,.35,1],c) for c in([150,96,62],[88,46,26],[30,14,8])],-1)
    gl=np.clip(nx*.45+ny*.75,0,1)**1.5;C=C+gl[...,None]*np.array([150,86,26])*.9                       # light that has gone through comes out low on the right
    hv=np.clip(nx*-.40+ny*-.52+nz*.755,0,1);sp=hv**90*1.1+hv**14*.16;C=C+(sp*np.clip(.8+.4*n1,0,1.3))[...,None]*np.array([235,226,205])
    FC=np.stack([118-26*sig(film*-20+1.2)+8*n2,72-22*sig(film*-20+1.2)+6*n2,30+4*n2],-1);C=np.where(k[...,None]>.001,C*k[...,None]+FC*(1-k[...,None]),FC);A=np.maximum(k,kf*.86)
    sh=np.roll(np.roll(blur(k,5,5),9,0),7,1)*.55;A2=A+sh*(1-A);C=(C*A[...,None]+np.array([20,12,6.])*(sh*(1-A))[...,None])/np.maximum(A2,1e-3)[...,None]
    Image.fromarray(np.dstack([C,A2*255]).clip(0,255).astype(np.uint8),'RGBA').save('board/gum.png',optimize=True)
def bluestain():   # the wet spoon was folded into the bill: the same mark above and below the fold, drawn along by it
    D=150;w,h=int(6.3*D),int(3.2*D);yy,xx=np.mgrid[0:h,0:w].astype(float);X=xx/D;Y=(yy-h/2)/D;half=np.abs(Y)
    def nn(sx,sy,sd,mir): a=noise(h,w,sx,sy,sd);b=a[::-1];return (a*(1-mir)+np.where(Y>0,b,a)*mir)
    q_=np.sqrt(((X-4.55)/.80)**2+(half/.50)**2);b=(1-q_)*.50;t=.165+.10*np.clip((X-3.0)/.9,0,1)**2-half;t=np.where((X>.95)&(X<4.4),t,-np.hypot(np.maximum(.95-X,X-4.4),half)+.165)
    d=np.logaddexp(b*14,t*14)/14;d=d+.045*nn(26,26,2,.8)+.018*nn(7,7,3,.6)+.010*nn(2.2,2.2,4,.2)+.05*np.exp(-half/.035)*(.6+.5*nn(30,2,5,0))
    g=d*D;ins=sig(g/1.6);edge=np.exp(-np.abs(g-2)/3.2)*ins;halo=np.exp(np.clip(g,-400,0)/16)*(1-ins)
    dens=np.clip(.58+.16*nn(38,38,6,.7)+.07*nn(9,9,7,.5)+.05*nn(1.3,1.3,8,0),.2,.9);a=ins*dens+edge*.30+halo*.13+np.exp(-half/.022)*ins*.22
    a*=np.where(Y>0,.86,1.);a=np.clip(a,0,.92);u=np.clip(a/.9,0,1)[...,None];C=np.array([78,142,205])*(1-u)+np.array([20,70,142])*u
    Image.fromarray(np.dstack([C,a*255]).clip(0,255).astype(np.uint8),'RGBA').save('board/bluestain.png',optimize=True)
def oil():   # oil gone into card: it creeps in from the edges and has no hard shore; and the marks of the lid
    D=130;w,h=int(13.9*D),int(8.75*D);yy,xx=np.mgrid[0:h,0:w].astype(float);X,Y=xx/D,yy/D;e=np.minimum(np.minimum(X,13.9-X),np.minimum(Y,8.75-Y))
    n=noise(h,w,190,150,1);n1=noise(h,w,60,60,2);n2=noise(h,w,16,16,3);f=noise(h,w,9,1.6,4);g=noise(h,w,1.2,1.2,5)
    cr=np.minimum(np.hypot(X-.2,Y-8.6),np.hypot(X-13.9,Y-.2)+.8)
    a=.06*np.exp(-e/.30)+.055*sig((n+.5*n1+.2*n2-1.0)/.14)+.10*sig((1.7-cr+.4*n1+.12*n2+.02*f)/.09)+.012*n2+.024*g+.015*n1
    # rust of two lid screws, and long rubs where it slid in and out
    r_=rs(9)
    for px,py in((.62,.55),(13.2,.62)):
        q=np.hypot(X-px,Y-py)+.012*n2;a+=.55*np.exp(-((q-.115)/.022)**2)*(.55+.3*n2)+.20*np.exp(-(q/.20)**2)
    C=np.zeros((h,w,3))+np.array([70,42,12]);im=Image.new('L',(w,h),0);d=ImageDraw.Draw(im)
    for _ in range(46):
        x,y=r_.uniform(0,w),r_.uniform(0,h);L=r_.uniform(60,420);s=r_.uniform(-.05,.05);d.line([(x,y),(x+L,y+L*s)],fill=int(r_.uniform(90,230)),width=2)
    sc=np.asarray(im,float)/255*sig((noise(h,w,20,2,12)+.2)/.3);a=np.clip(a,0,.7);C=over(C,np.array([246,232,190]),np.clip(sc*1.4,0,1));a=np.maximum(a,sc*.55)
    Image.fromarray(np.dstack([C,a*255]).clip(0,255).astype(np.uint8),'RGBA').save('board/oil.png',optimize=True)
PARTS=[
 [(702,836),(708,815),(735,786),(760,780),(790,772),(820,782),(845,802),(862,815),(878,848),(880,870),(866,900),(852,945),(845,975),(828,980),(805,975),(798,962),(772,948),(760,930),(735,905),(718,885)],   # head
 [(400,1000),(470,966),(520,940),(545,930),(552,960),(500,990),(450,1012),(410,1024)],                          # near upper arm
 [(408,1046),(446,1034),(520,1130),(542,1170),(548,1200),(545,1240),(516,1240),(505,1175),(478,1130),(440,1090)],# near forearm
 [(508,1238),(545,1240),(538,1262),(545,1282),(522,1282),(500,1290),(490,1272),(492,1255)],                      # near hand
 [(546,888),(645,845),(690,840),(718,880),(745,940),(762,960),(764,1010),(735,1065),(712,1105),(690,1150),(665,1190),(650,1172),(580,1190),(545,1145),(510,1110),(470,1060),(455,1020),(552,965),(560,925)],  # waistcoat
 [(450,1050),(478,1095),(500,1140),(440,1230),(395,1290),(355,1360),(318,1400),(310,1396),(345,1300),(365,1220),(400,1140),(435,1080)],                      # wing case
 [(764,1010),(785,1040),(805,1100),(815,1140),(790,1165),(772,1130),(750,1080),(738,1060)],                       # far upper arm
 [(800,1145),(820,1155),(880,1190),(950,1215),(1000,1235),(1020,1262),(1035,1288),(1018,1292),(1002,1278),(970,1256),(945,1236),(880,1216),(805,1192)],       # arm that feeds
 [(908,1250),(960,1262),(1040,1290),(1095,1316),(1140,1336),(1190,1342),(1235,1352),(1262,1378),(1262,1398),(1230,1412),(1190,1410),(1158,1390),(1130,1352),(1090,1334),(1035,1308),(960,1278),(912,1266)], # spoon
 [(1160,1352),(1200,1348),(1240,1358),(1256,1380),(1250,1396),(1222,1402),(1190,1396),(1168,1378)],                # bowl
 [(712,1205),(726,1212),(762,1280),(776,1330),(772,1345),(760,1372),(756,1368),(764,1340),(752,1300),(742,1270)],  # spare arm
 [(570,1170),(650,1180),(640,1205),(645,1250),(625,1285),(580,1310),(560,1280),(565,1230)],                        # belly
 [(462,1202),(490,1198),(520,1260),(552,1310),(588,1395),(585,1405),(548,1402),(520,1350),(480,1290),(460,1240)],  # near thigh
 [(546,1402),(588,1402),(588,1432),(552,1440)],
 [(548,1432),(588,1446),(550,1510),(520,1560),(492,1602),(470,1600),(492,1540),(512,1480)],                        # near shin
 [(470,1604),(500,1614),(520,1640),(556,1650),(585,1670),(592,1686),(580,1684),(556,1664),(562,1690),(550,1676),(520,1656),(478,1640),(458,1632)],              # near foot
 [(640,1246),(668,1258),(700,1330),(708,1384),(676,1392),(645,1330),(600,1300),(620,1285)],                        # far thigh
 [(672,1390),(702,1390),(704,1412),(676,1414)],
 [(670,1410),(700,1414),(670,1480),(640,1540),(620,1590),(604,1582),(630,1510),(652,1450)],                        # far shin
 [(606,1586),(630,1578),(665,1598),(700,1596),(722,1618),(700,1608),(668,1608),(640,1606),(608,1600)],              # far foot
 [(385,1400),(430,1310),(470,1290),(500,1350),(498,1380),(440,1420),(400,1436),(380,1425)]]                          # tail
LINES=[[(810,806),(835,750),(866,685),(905,645),(950,610),(1005,577)],[(858,808),(905,765),(950,730),(1005,712),(1080,696),(1140,688)],[(785,955),(792,982),(812,1002)],[(842,970),(848,985),(838,1004)],
 [(378,1420),(300,1480),(236,1522)],[(392,1432),(362,1490),(335,1538)],[(760,1282),(754,1310),(748,1345)],[(508,1478),(498,1482)],[(502,1500),(486,1510)],[(492,1530),(474,1542)],[(636,1480),(620,1492)],[(628,1506),(612,1518)],[(980,1282),(986,1304)],[(996,1284),(1006,1308)],[(1018,1296),(1030,1318)]]
def crickline():   # printer's cut of the toy, one plum ink: traced part by part off the painting
    im=src('crick');x0,y0,x1,y1=215,545,1300,1710;S=3;w,h=(x1-x0)*S//2,(y1-y0)*S//2;f=S/2
    L=np.asarray(im.crop((x0,y0,x1,y1)).resize((w,h),Image.LANCZOS),float);g=blur(L@np.array([.4,.45,.15]),1.6,1.6)
    n=noise(h,w,40,40,3);k=np.zeros((h,w));yy,xx=np.mgrid[0:h,0:w].astype(float)
    def smooth(p): return [tuple(v) for v in curve(p+[p[0]],6)]
    for i in (20,5,10,16,17,18,19,11,12,13,14,15,6,4,1,2,3,0,7,8,9):
        p=[((x-x0)*f,(y-y0)*f) for x,y in smooth(PARTS[i])];m=poly((w,h),p);mm=blur(m,1.2,1.2)
        e=g/np.percentile(g[m>.5],92);tone=np.clip(1.02-e*1.05,0,1)
        ph=((yy*.97+xx*(.25 if i%2 else -.22))/9.5)%1;hat=sig((tone*.80-np.abs(ph-.5)*2-.02)/.10);solid=sig((tone-.80)/.05)
        ink=np.maximum(hat,solid)*sig((mm-.5)/.08)
        if i in(8,): ink*=0
        if i==9: ink=sig((.62-np.abs(ph-.5)*2)/.1)*mm
        k=k*(1-sig((mm-.5)/.05))+ink
        o=Image.new('L',(w,h),0);d=ImageDraw.Draw(o);d.line(p+[p[0],p[1]],fill=255,width=5,joint='curve');k=np.maximum(k,np.asarray(o.filter(ImageFilter.GaussianBlur(.8)),float)/255*np.clip(1.1+.15*n,0,1))
    o=Image.new('L',(w,h),0);d=ImageDraw.Draw(o)
    for q in LINES:
        c=[((x-x0)*f,(y-y0)*f) for x,y in curve(q,10)];N_=len(c)
        for j in range(N_-1): d.line([c[j],c[j+1]],fill=255,width=max(2,int(7-4.5*j/N_)))
    # buttons and the eye
    e=lambda x,y,r,fi=255:d.ellipse([(x-x0-r)*f,(y-y0-r)*f,(x-x0+r)*f,(y-y0+r)*f],fill=fi)
    e(784,848,25);e(792,838,8,0);e(684,1086,6);e(664,1130,6)
    ee=np.asarray(o.filter(ImageFilter.GaussianBlur(.8)),float)/255;k=np.maximum(k,ee);k[int((838-y0-9)*f):int((838-y0+9)*f),int((792-x0-9)*f):int((792-x0+9)*f)]*=.0+ee[int((838-y0-9)*f):int((838-y0+9)*f),int((792-x0-9)*f):int((792-x0+9)*f)]
    k=np.clip((k-.09)/.91,0,1)*np.clip(.93+.07*noise(h,w,1.4,1.4,6),0,1);o=np.zeros((h,w,4),np.uint8);o[...,:3]=(66,14,34);o[...,3]=k*248
    Image.fromarray(o).save('board/crickline.png',optimize=True);print(w,h)
todo=sys.argv[1:] or [k for k in list(globals()) if k.startswith('sp') and k[2:].isdigit()]+['gold','crickline','candle','gum','bluestain','oil']
for t in todo: globals()[t]();print(t,flush=True)
