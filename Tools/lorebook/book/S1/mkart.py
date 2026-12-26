# bakes the painted boards and the small printed matter of this section into board/. run: python3 mkart.py [names]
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
    im=Image.open(f'../art/c0_{n}.jpg').convert('RGB');ww=int(w*P);hh=int(im.height*ww/im.width)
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

def drycanal(L):
    "the painter's white spray reads as water; turn it to dust the colour of the bed"
    m=Image.new('L',(W,H),0);ImageDraw.Draw(m).polygon([(900+a,850+c) for a,c in [(80,20),(400,20),(610,85),(800,190),(925,150),(925,262),(1040,300),(1120,335),(1170,330),(1225,250),(1290,225),(1300,400),(1400,470),(1500,480),(1500,760),(500,760),(395,600),(270,470),(285,380),(240,290),(60,110)]],fill=255)
    m=blur(np.asarray(m,float)/255,5,5);lum=L.mean(2);sat=L.max(2)-L.min(2)
    k=m*sig((78-sat)/9)*sig((lum-62)/9);k=np.clip(blur(k,1.6,1.6)*1.25,0,1)
    t=np.clip(lum/200,0,1.15)[...,None];ochre=np.array([176,104,36.])*(.42+.50*t)
    return L*(1-k[...,None])+ochre*k[...,None]
def lit(o):
    "lamps behind the windows down the street, laid in with a small flat brush"
    vx,vy=790,800;n=noise(H,W,1.6,9,91);n2=noise(H,W,9,2,92);n3=noise(H,W,3,3,93)
    wins=[(1088,1150,250,366,.95),(1088,1148,470,574,.8),(1090,1146,668,756,1.0),(985,1020,560,622,.9),(985,1018,690,742,.7),(872,888,712,744,.85),
          (596,632,430,512,.9),(594,630,596,668,.7),(596,630,744,806,.95),(690,706,668,706,.85),(690,705,754,786,.75),(748,756,768,792,.7),
          (462,520,560,660,.55)]
    hide=[(462,520,560,660)]
    for i,(x0,x1,t,b,g) in enumerate(wins):
        near=x1 if x0>vx else x0;q=lambda x,y:vy+(y-vy)*(x-vx)/(near-vx)
        m=Image.new('L',(W,H),0);d=ImageDraw.Draw(m);d.polygon([(x0,q(x0,t)),(x1,q(x1,t)),(x1,q(x1,b)),(x0,q(x0,b))],fill=255)
        k0=np.asarray(m,float)/255;k=sig((blur(k0,1.5,1.5)-.5+.10*n+.05*n2)/.09)*np.clip(blur(k0,3,3)*4,0,1)
        bars=Image.new('L',(W,H),0);d=ImageDraw.Draw(bars);xm=(x0+x1)/2;wd=max(2,int((x1-x0)*.09));d.line([(xm,q(xm,t)),(xm,q(xm,b))],fill=255,width=wd);ym=t+(b-t)*.42;d.line([(x0,q(x0,ym)),(x1,q(x1,ym))],fill=255,width=wd)
        bb=np.clip(blur(np.asarray(bars,float)/255,.9,.9)*1.1+.12*n3,0,1)*.88
        up=np.clip((YY*P-t)/(b-t),0,1);tone=(.42+.42*up+.07*n+.04*n2+.13*noise(H,W,14,14,95))*g;tone=np.clip(tone,.05,1.05)
        col=np.stack([232*tone+14,170*tone+6,70*tone**1.3],-1);col=np.clip(col,0,250);col=col*(1-bb[...,None])+np.array([24,17,13.])*bb[...,None]
        # a lip of ground colour round the opening, as the painter leaves elsewhere
        e=np.clip(blur((k>.5).astype(float),3,3)-k,0,1)*sig((n+.2)/.3);o=o*(1-.55*e[...,None])+np.array([128,82,40.])*.55*e[...,None]
        o=o*(1-k[...,None])+col*k[...,None]
    return o
def sp1(): # opening: a slab of black dragged across the plaster, the bank and the buckets under it
    b=board('salt1',1.1);L,m=layer(load('buckets',15.2),-.1,.5)
    line=2.42+.098*XX+.07*np.sin(XX*.6+1)
    al=dry(YY-line,'x',11,.16,.02)
    al=np.maximum(al,0)*m
    L=drycanal(L);o=b*(1-al[...,None])+L*al[...,None];save(ridge(o,al),'sp01')
def sp2(): # one breath, runs over the gutter and out in dry strokes
    b=board('tar1');L,m=layer(load('onebreath',10.4),-.12,-1.0)
    al=dry2(9.75-XX,21,.55,.30,.05)*m
    save(b*(1-al[...,None])+L*al[...,None],'sp02')
def sp4(): L,m=layer(load('schoolplay',15.44),-.22,-.15);save(L,'sp04')
def sp6():
    b=board('tar2');L,m=layer(load('silence',12.6),-.95,1.72)
    al=dry(np.minimum(YY-2.25-.5*np.exp(-((XX-4.6)/2.2)**2),XX+3),'y',31,.75,.14)*dry(11.2-XX,'x',35,.5,.08)*m*np.maximum(dry2(XX-1.42+.10*(YY-2),33,.62,.42,.07),sig((YY-5.35+.12*noise(H,W,30,30,34))/.09))
    save(b*(1-al[...,None])+L*al[...,None],'sp06')
def sp7(): # coat, printed into the plaster
    b=board('salt3',1.1);im=load('coat',11.3);L,m=layer(im,-.08,-1.35,(214,208,200))
    bgr=np.array([212,207,199.]);r=np.clip(L/bgr,0,1.12)
    # keep the coat and its shadow, let the plaster round it go
    lum=L.mean(2);k=sig((172-blur(lum,5,5))/7);k=np.clip(blur(k,9,9)*1.7,0,1)
    x=(XX+.08)/11.3;y=(YY+1.35)/(11.3*1.25);box=sig((np.minimum(np.minimum(x-.02,.985-x),np.minimum(y-.245,.74-y)))/.006);k=k*box
    lum2=np.clip(r,0,1);save(b*(1-k[...,None])+b*np.minimum(r,1.02)*k[...,None],'sp07',91)
def sp8():
    b=board('tar3');L,m=layer(load('horse',8.05),-.28,-.03)
    al=dry(7.5-XX+.02,'x',41,.0,.01)*m
    save(lit(b*(1-al[...,None])+L*al[...,None]),'sp08')
def sp10():
    b=board('tar2')[:, ::-1];L,m=layer(load('musichall',8.6),6.75,-.35)
    al=dry2(XX-7.2,51,.35,.25,.05)*m
    save(b*(1-al[...,None])+L*al[...,None],'sp10')
def sp12():
    L,m=layer(load('rainday',15.44),-.22,-.15)
    # a scribble like lettering on the man's back: lay the cloth beside it over the top
    e=((XX*P-1692)/82)**2+((YY*P-1388)/50)**2;k=sig((1-e)/.12)[...,None];L=L*(1-k)+np.roll(L,(-20,-118),(0,1))*k;save(L,'sp12')
def sp13():
    b=board('salt4',1.1);L,m=layer(load('bronze',9.0),6.2,-.75)
    al=dry(XX-6.55+.05*np.sin(YY),'y',61,.12,.02)*m
    o=b*(1-al[...,None])+L*al[...,None];o=ridge(o,al);q=np.exp(-(((XX-14.32)/.42)**2+((YY-9.74)/.2)**2)**2)*np.clip(.86+.10*noise(H,W,60,3,65),0,1);o=o*(1-q[...,None])+(np.array([190,176,160.])*(1+.03*noise(H,W,40,1.6,66))[...,None])*q[...,None];save(o,'sp13')
def sp14(): L,m=layer(load('weighing',15.44),-.22,-.15);save(L,'sp14')
def sp18():
    b=board('tar3');L,m=layer(load('wayin',13.7),1.72,-4.75)
    al=dry2(XX-2.62,71,.6,.42,.09)*m
    save(b*(1-al[...,None])+L*al[...,None],'sp18')

def sp16(): # the last line of the roll, enlarged; the stroke of purple
    h,w=H,W
    b=board('tar1');top=2.55
    pap=np.array([188,164,122.]);f1=noise(h,w,40,2.2,3);f2=noise(h,w,3,1.2,4);mo=noise(h,w,130,90,5);mm=noise(h,w,26,26,6)
    A=pap*(1+.009*f1+.022*f2+.012*mo+.008*mm)[...,None]
    A*=np.array([1,.99,.965])**np.clip(.25*mo+1,0,3)[...,None]
    # long fibres
    fi=Image.new('L',(w,h),0);d=ImageDraw.Draw(fi);r=rs(8)
    for _ in range(420):
        x,y,a,l=r.rand()*w,r.rand()*h,r.rand()*6.28,20+r.rand()*70;c=r.randn()*.02
        pts=[(x+math.cos(a+c*i)*l*i/12,y+math.sin(a+c*i)*l*i/12) for i in range(12)];d.line(pts,fill=int(40+r.rand()*90),width=1)
    A*=(1-.32*np.asarray(fi.filter(ImageFilter.GaussianBlur(.7)),float)/255)[...,None]
    def ink(mask,col,op,edge=.35,seed=1):
        "iron ink: soft in the paper, darker at the rim, thin where the nib ran dry"
        nonlocal A
        n=noise(h,w,2.2,2.2,seed);k=np.asarray(mask,float)/255;k=sig((blur(k,1.6,1.6)-.5+.05*n)/.07)
        rim=np.clip(k-blur(k,7,7),0,1);v=.82+.10*noise(h,w,30,30,seed+1)+.05*n
        t=np.clip(k*op*(v+edge*rim*1.8),0,1)[...,None];A=A*(1-t)+A*np.array(col)/255.*t
    def ruled(y,c,o,wd=7):
        m=Image.new('L',(w,h),0);ImageDraw.Draw(m).line([(0,y*P),(w,(y+.05)*P)],fill=255,width=wd);ink(m,c,o,.1,int(y*10))
    ruled(4.05,(110,140,165),.55);ruled(8.35,(110,140,165),.6)
    m=Image.new('L',(w,h),0);d=ImageDraw.Draw(m);d.line([(3.62*P,0),(3.55*P,h)],fill=255,width=8);d.line([(3.74*P,0),(3.67*P,h)],fill=255,width=4);ink(m,(170,60,45),.6,.1,30)
    pf='petit-formal-script-latin-400-normal'
    br=(74,38,12)
    m=Image.new('L',(w,h),0);d=ImageDraw.Draw(m)
    d.text((.62*P,8.33*P),'44',font=font(pf,int(2.05*P*1.0)),fill=255,anchor='ls')
    # feet of the line above
    d.text((4.6*P,3.98*P),'fgypfgyjf',font=font(pf,int(3.1*P)),fill=0,anchor='ls')
    ink(m,br,.95,.4,40)
    # the name: joined minims, tall strokes and one tail, never meant to be made out
    nm=Image.new('L',(w,h),0);d=ImageDraw.Draw(nm)
    d.text((4.8*P,8.33*P),'Ilnunmy',font=font(pf,int(2.0*P)),fill=255,anchor='ls')
    ink(nm,br,.95,.4,50)
    # ditto of a fare never paid
    # purple: one broad stroke, wet at the start, dragged at the end
    yc=7.62-.030*(XX-4)+.05*np.sin(XX*.7)
    half=1.22+.025*np.sin(XX*1.3+1)-.022*(XX-4)
    st=noise(h,w,190,1.5,61);lo=noise(h,w,50,24,62);g=noise(h,w,1.2,1.2,63)
    dd=half-np.abs(YY-yc)+.022*lo+.03*st
    u=np.clip(np.abs(YY-yc)/half,0,1.2);lead=noise(h,w,60,14,64)
    start=XX-4.02-.42*u**3.2-.16*(YY-yc)+.05*lo+.05*lead+.004*st;end=15.3-XX+.55*st*.6+.15*lo
    k=sig(np.minimum(dd,start)/.012)*sig(end/.05)
    dry_=np.clip((XX-11.2)/5.4,0,1)
    cover=sig((1.55-2.35*dry_+.8*st+.25*g)/.16)
    k=k*(cover*.96+.04)
    rim=np.clip(k-blur(k,10,10),0,1);den=np.clip(.895+.05*st+.03*lo+.5*rim+.07*sig((5.6-XX)*3)+.05*sig((XX-4.6)*3)*sig((7.9-XX)*2),0,.975)*k
    pu=np.array([84,34,118.]);A=A*(1-den[...,None])+(A/255.*pu*.25+pu*.70)*den[...,None]
    # spots thrown off the brush
    m=Image.new('L',(w,h),0);d=ImageDraw.Draw(m);r=rs(12)
    for x,y,q in [(5.1,5.45,.045),(5.35,5.62,.02),(4.7,8.75,.06),(4.86,8.95,.02),(12.9,8.75,.03),(9.6,5.2,.018)]:
        d.ellipse([(x-q)*P,(y-q*.9)*P,(x+q)*P,(y+q*1.1)*P],fill=255)
    k2=blur(np.asarray(m,float)/255,1,1)[...,None]*.86;A=A*(1-k2)+A/255.*pu*k2
    # light from top left, page falls away to the lower right
    A*=(1.07-.018*XX-.012*(YY-3))[...,None]
    tooth=noise(h,w,1.0,1.0,70);gy,gx=np.gradient(blur(tooth,.8,.8));A*=(1+.05*(gx+gy))[...,None]
    # torn top edge on the tar
    e=top+.10*noise(h,w,80,300,81)+.035*noise(h,w,9,30,82)+.012*noise(h,w,2,6,83)-.02*(XX-7)
    core=e+.06+.035*np.abs(noise(h,w,14,40,84))
    a1=sig((YY-e)/.006);a2=sig((YY-core)/.012)
    A=A*a2[...,None]+np.array([214,196,160.])*(1+.03*f2)[...,None]*(1-a2)[...,None]
    sh=np.clip(blur(a1,9,9),0,1)
    o=b*(1-.6*sh[...,None])*(1-a1[...,None])+A*a1[...,None];save(o,'sp16',88)

def cloud(): # small engraving: a rain cloud cut in lines
    w,h=1300,560;yy,xx=np.mgrid[0:h,0:w].astype(float)
    r=rs(5);d=np.zeros((h,w));hgt=np.zeros((h,w))
    puffs=[(330,300,150),(470,215,165),(640,170,150),(800,215,160),(960,290,150),(560,310,190),(760,320,190),(240,345,90),(1070,345,95),(410,335,150),(900,340,150)]
    for cx,cy,q in puffs:
        t=1-((xx-cx)**2+((yy-cy)*1.12)**2)/(q*q);hgt=np.maximum(hgt,np.where(t>0,np.sqrt(np.clip(t,0,1))*q*(1-.0004*cy),0))
    n=noise(h,w,16,12,7);inside=(hgt>8)&(yy<392+6*noise(h,w,40,8,9))
    gy,gx=np.gradient(blur(hgt+5*n,3,3));nrm=np.sqrt(gx*gx+gy*gy+1);lit=np.clip((gx*.62+gy*.72+.75)/nrm,-1,1)
    tone=np.clip(.52-.50*lit+.62*np.clip((yy-255)/150,0,1),.05,.93)
    phase=(yy+hgt*.30+5*np.sin(xx/70))/6.4
    ln=np.abs((phase%1)-.5)*2;k=sig((tone-ln)/.10)*inside
    # cross cut in the darks
    ph2=(yy*.72-xx*.69+hgt*.2)/7.5;l2=np.abs((ph2%1)-.5)*2;k=np.maximum(k,sig((tone*1.15-.52-l2)/.09)*inside)
    ed=np.clip(np.abs(blur(inside.astype(float),1.2,1.2)-.5),0,1)<.30;k=np.maximum(k,ed*.9)
    im=Image.fromarray((k*255).astype(np.uint8));dr=ImageDraw.Draw(im)
    for i in range(150): # rain, ruled with a graver
        x=250+i*5.6+r.randn()*1.5;y0=398+r.rand()*14;l=55+75*r.rand()*(1-abs(i-75)/110)
        dr.line([(x,y0),(x-l*.30,y0+l)],fill=235,width=1 if i%3 else 2)
    o=np.zeros((h,w,4),np.uint8);o[...,:3]=(22,19,15);o[...,3]=np.asarray(im);Image.fromarray(o).save('board/cloud.png',optimize=True)

def marble(): # combed marbling for the ledger edge
    w,h=420,1500;yy,xx=np.mgrid[0:h,0:w].astype(float)
    a=noise(h,w,60,30,3);b=noise(h,w,14,9,4);v=(xx/26+2.2*a+.7*b+1.1*np.sin(yy/21+a));t=v%4
    cols=np.array([[96,30,28],[34,48,66],[196,168,112],[60,46,34.]]);i=np.floor(t).astype(int);fr=t-i;o=cols[i].copy()
    o[(fr<.12)]=[214,196,152];o*=(1+.05*noise(h,w,1,1,5))[...,None];save(o,'marble',88)
def wallp(): # the printed side of a cheap wallpaper
    w,h=1000,760;im=Image.new('RGB',(w,h),(186,170,138));d=ImageDraw.Draw(im)
    for x in range(0,w,125):
        d.rectangle([x,0,x+34,h],fill=(174,155,122));d.line([(x+40,0),(x+40,h)],fill=(150,92,78),width=2);d.line([(x-6,0),(x-6,h)],fill=(150,92,78),width=2)
    r=rs(3)
    for j,y in enumerate(range(-20,h+60,105)):
        for x in range(82,w+60,125):
            yy=y+(52 if (x//125)%2 else 0)
            d.line([(x,yy+44),(x+8,yy+8)],fill=(92,104,78),width=4)
            for s,q in((-1,24),(1,30)): d.polygon([(x+4,yy+q+4),(x+4+s*20,yy+q-12),(x+4+s*24,yy+q+2)],fill=(104,114,84))
            for k in range(7):
                a=k*.9;d.ellipse([x+8+12*math.cos(a)-8,yy+12*math.sin(a)-8,x+8+12*math.cos(a)+8,yy+12*math.sin(a)+8],fill=(158,78,66) if k%2 else (174,100,84))
            d.ellipse([x+2,yy-6,x+14,yy+6],fill=(120,48,44))
    a=np.asarray(im.filter(ImageFilter.GaussianBlur(.9)),float);wear=np.clip(.55+.22*noise(h,w,30,40,6)+.12*noise(h,w,2,2,7),0,.95)[...,None]
    a=a*(1-wear*.55)+np.array([190,176,146])*wear*.55;save(a*(1+.03*noise(h,w,1,1,8))[...,None],'wallp',90)
def seal(): # pressed without ink: only light and shade
    n=760;yy,xx=np.mgrid[0:n,0:n].astype(float);S=4;im=Image.new('L',(n,n),0);d=ImageDraw.Draw(im);c=n/2
    def ring(r,wd,f=255): d.ellipse([c-r,c-r,c+r,c+r],outline=f,width=wd)
    ring(352,16);ring(262,7)
    for k in range(60):
        a=k*math.tau/60;x,y=c+308*math.cos(a),c+308*math.sin(a);q=9 if k%5 else 17;d.ellipse([x-q,y-q,x+q,y+q],fill=255)
    # the great beam, level, and its two pans
    d.rectangle([c-190,c-92,c+190,c-74],fill=255);d.polygon([(c-13,c-128),(c+13,c-128),(c+9,c+150),(c-9,c+150)],fill=255);d.ellipse([c-24,c-160,c+24,c-112],fill=255)
    d.polygon([(c-80,c+172),(c+80,c+172),(c+46,c+146),(c-46,c+146)],fill=255)
    for s in(-1,1):
        x=c+s*180
        d.line([(x,c-80),(x-56,c+40)],fill=255,width=6);d.line([(x,c-80),(x+56,c+40)],fill=255,width=6);d.chord([x-66,c+2,x+66,c+86],0,180,fill=255)
    a=blur(np.asarray(im,float)/255,3.2,3.2)*1.0+.35*blur((np.hypot(xx-c,yy-c)<372).astype(float),6,6)
    gy,gx=np.gradient(a);l=(gx+gy)*3.4;l*=np.clip(.86+.2*noise(n,n,60,60,4),0,1.2)
    o=np.zeros((n,n,4),np.uint8);o[...,:3]=np.where(l[...,None]>0,255,0)*np.array([1,1,1])+np.where(l[...,None]>0,0,1)*np.array([48,42,34])
    o[...,3]=np.clip(np.where(l>0,l*330,-l*150),0,190);Image.fromarray(o).save('board/seal.png',optimize=True)
def ghost(): # the purple note seen through the leaf, reversed
    w,h=1500,190;im=Image.new('L',(w,h),0);d=ImageDraw.Draw(im);f=font('petit-formal-script-latin-400-normal',62)
    d.text((w/2,h/2),'Line 44 was entered in error. No child was lost.',font=f,fill=255,anchor='mm')
    k=np.asarray(im.transpose(Image.FLIP_LEFT_RIGHT),float)/255
    q=blur(k,3.4,3.4)*.55+blur(k,13,11)*.95+.10*blur((k>0).astype(float),36,24);q*=1+.35*noise(h,w,50,40,3)
    o=np.zeros((h,w,4),np.uint8);o[...,:3]=(84,40,118);o[...,3]=np.clip(q*175,0,170);Image.fromarray(o).save('board/ghost.png',optimize=True)
def paintspot(): # school poster paint, dried in the fold
    w,h=420,900;yy,xx=np.mgrid[0:h,0:w].astype(float);d=np.abs(xx-w*.5)
    a=noise(h,w,16,55,3);b=noise(h,w,4,7,4);e=np.minimum(yy-90,760-yy)/230
    t=24+36*np.clip(e,-2.6,1)+15*a+4*b-d;k=sig(t/2.0)
    for x,y,q in[(300,300,26),(338,350,9),(96,560,18),(286,690,12),(70,602,6),(352,268,6)]: k=np.maximum(k,sig((q+2*b-np.hypot(xx-x,(yy-y)*.9))/1.5))
    rim=np.clip(k-blur(k,8,8),0,1);hue=1+.10*noise(h,w,30,60,8)[...,None]
    o=np.zeros((h,w,4),np.uint8);o[...,:3]=np.clip(np.array([30,74,156])*hue*(1-.5*rim[...,None]),0,255);o[...,3]=np.clip(k*(205+60*rim+14*b),0,240);Image.fromarray(o).save('board/poster.png',optimize=True)
def sstamp(): # a school's rubber stamp, worn
    w,h=700,420;im=Image.new('L',(w,h),0);d=ImageDraw.Draw(im);r=rs(4)
    d.ellipse([20,20,w-20,h-20],outline=255,width=13);d.ellipse([70,66,w-70,h-66],outline=255,width=5)
    f=font('big-shoulders-display-latin-700-normal',74)
    f1=font('big-shoulders-display-latin-700-normal',78);f1=font('big-shoulders-display-latin-700-normal',150);d.text((w/2,h/2),'SCHOOL',font=f1,fill=255,anchor='mm')
    k=np.asarray(im,float)/255;k=blur(k,1.6,1.6);n=noise(h,w,34,26,5);g=noise(h,w,2,2,6);k=np.clip(k*1.5,0,1)*sig((n+.55*g+.75)/.35)
    o=np.zeros((h,w,4),np.uint8);o[...,:3]=(58,36,92);o[...,3]=np.clip(k*215,0,225);Image.fromarray(o).save('board/school.png',optimize=True)
todo=sys.argv[1:] or [k for k in list(globals()) if k.startswith('sp') and k[2:].isdigit()]+['cloud','marble','wallp','seal','ghost','paintspot','sstamp']
for t in todo: globals()[t]();print(t,flush=True)
