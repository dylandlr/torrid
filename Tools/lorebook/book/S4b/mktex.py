# paper surfaces, engraved cuts, the cupboard door and the pictures of this section -> board/.  python3 mktex.py [names]
import sys,math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
src=open('../S2b/mktex.py').read();exec(src[:src.index("folded('f_loy'")])
rs=np.random.default_rng
sig=lambda x:1/(1+np.exp(-np.clip(x,-30,30)))
def noi(h,w,sy,sx,seed):   # stretched noise, any scale
    f=max(1,int(min(sx,sy)/3));hh,ww=h//f+3,w//f+3;a=rs(seed).standard_normal((hh,ww))
    fy=np.fft.fftfreq(hh)[:,None];fx=np.fft.fftfreq(ww)[None]
    a=np.fft.ifft2(np.fft.fft2(a)*np.exp(-2*np.pi**2*((fx*sx/f)**2+(fy*sy/f)**2))).real;a=(a-a.mean())/a.std()
    return a[:h,:w] if f==1 else np.asarray(Image.fromarray(a.astype(np.float32),'F').resize((w,h),Image.BICUBIC))
A='../art/c4_'
def pic(n,w,crop=None,out=None):
    im=Image.open(A+n+'.jpg').convert('RGB')
    if crop: im=im.crop(crop)
    im=im.resize((w,round(im.height*w/im.width)),3) if w!=im.width else im
    im.save(f'board/{out or n}.jpg',quality=90)
def pics():
    for n in('cleanman','giving','belltower','handcart'): pic(n,1817)
    for n in('nightcar','hats'): pic(n,2272)
    for n in('cordage','pan','communion'): pic(n,2400)
    im=Image.open(A+'door.jpg').convert('RGB');ox,oy=380,200     # the marks belong to the child's side: take them off this one
    for x0,y0,x1,y1,dy in((232,650,438,872,-372),(616,650,806,884,-372)):
        s=im.crop((ox+x0,oy+y0+dy,ox+x1,oy+y1+dy));m=Image.new('L',s.size,0);ImageDraw.Draw(m).rectangle([14,34,s.width-15,s.height-35],fill=255);im.paste(s,(ox+x0,oy+y0),m.filter(ImageFilter.GaussianBlur(11)))
    im.save('board/door.jpg',quality=90)
def papers():
    folded('f_v1',6.4,7.4,4,5,31,tilt=22,crease=34,line=2.2,cr=26,wave=6)
    folded('f_v2',6.45,8.9,4,5,32,tilt=22,crease=34,line=2.2,cr=26,wave=6)
    folded('f_v3',6.45,8.9,4,5,33,tilt=16,crease=26,line=2.0,cr=16,wave=6)
    folded('f_agent',6.5,9.35,2,3,41,tilt=5,crease=24,line=1.7,cr=5,wave=5)
    folded('f_note',6.5,9.4,1,2,43,tilt=7,crease=32,line=2.2,cr=10,wave=3)
    folded('f_led',14.1,8,1,1,44,cr=10,wave=3)
    folded('f_memo',6.5,4.9,1,3,45,tilt=6,crease=22,line=1.6,cr=8,wave=6)
    damp('damp',6.45,8.9,9)
def salt():   # sea water that stood and dried: crust at the shore, paper dulled inside
    S=560;r=rs(6);y,x=np.mgrid[0:S,0:S]-S/2.;t=np.arctan2(y,x);k=np.arange(1.,60);c=r.standard_normal(59)*k**-1.35;f=r.uniform(0,6.28,59)
    v=sum(c[i]*np.cos(k[i]*t+f[i]) for i in range(59));v/=v.std();d=np.hypot(x,y*1.04)-200-3.2*v
    g=noi(S,S,1.3,1.3,2);g2=noi(S,S,14,14,3);den=np.clip(.75+.45*g2,.12,1.3)
    crust=np.exp(-((d+2)/4.2)**2)*den*sig((g+.35)/.25)+.75*np.exp(-np.abs(d+5)/13)*(d<0)*sig((g-.8)/.2)*den+.25*(d<-8)*sig((g-1.75)/.15)
    dull=.30*np.exp(-((d-4)/2.2)**2)*den+.012*(d<0)+.07*np.exp(d/14)*(d<0)
    im=np.zeros((S,S,4));tot=np.clip(crust+dull,1e-4,1.4);im[...,:3]=(np.array([255,255,252])*crust[...,None]+np.array([96,92,78])*dull[...,None])/(crust+dull+1e-6)[...,None]
    im[...,3]=np.clip(tot*255,0,250);Image.fromarray(im.astype(np.uint8),'RGBA').save('board/salt.png')
def engrave(h,tone,mask,pitch,seed,cross=.5,bend=.3,ang=0):
    H_,W_=h.shape;y,x=np.mgrid[0:H_,0:W_].astype(float);n=noi(H_,W_,30,60,seed)
    ph=(y*math.cos(ang)+x*math.sin(ang)+h*bend+2.2*n)/pitch;l=np.abs((ph%1)-.5)*2;k=sig((tone-l)/.11)
    p2=(y*.72-x*.69+h*bend*.7)/(pitch*1.1);l2=np.abs((p2%1)-.5)*2;k=np.maximum(k,sig((tone*1.2-cross-l2)/.1))
    return k*mask
def rgba(k,n,col=(22,18,14)):
    o=np.zeros(k.shape+(4,),np.uint8);o[...,:3]=col;o[...,3]=np.clip(k,0,1)*255;Image.fromarray(o).save(f'board/{n}.png',optimize=True)
def poly(W_,H_,pts,s=3):
    im=Image.new('L',(W_*s,H_*s),0);ImageDraw.Draw(im).polygon([(a*s,b*s) for a,b in pts],fill=255);return np.asarray(im.resize((W_,H_),3),float)/255
def curve(P,n=14):   # closed Catmull-Rom
    o=[]
    for i in range(len(P)):
        a,b,c,d=[np.array(P[(i+j)%len(P)],float) for j in(-1,0,1,2)]
        for t in np.linspace(0,1,n,endpoint=False): o.append(tuple(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)))
    return o
def gull():
    W_,H_=1300,980;y,x=np.mgrid[0:H_,0:W_].astype(float)
    body=poly(W_,H_,curve([(215,232),(262,176),(330,168),(384,206),(402,262),(440,322),(560,352),(720,392),(860,452),(930,508),(800,560),(640,604),(480,590),(350,530),(278,430),(262,330),(238,284)]))
    beak=poly(W_,H_,curve([(232,226),(190,232),(150,240),(134,252),(134,270),(142,275),(152,267),(190,267),(232,268)],8))*(x<236)
    wing=poly(W_,H_,curve([(420,372),(520,360),(690,396),(870,470),(1010,540),(1130,604),(1010,604),(880,590),(740,572),(600,548),(480,500),(426,440)]))
    tail=poly(W_,H_,[(840,500),(1040,590),(1070,634),(960,628),(800,574)])
    m=np.maximum(np.maximum(body,wing),tail);d=blur(m,34);h=np.sqrt(np.clip(d,0,1))*90
    gy,gx=np.gradient(blur(h,4));lit=np.clip((gx*.6+gy*.8)*1.1,-1,1)
    tb=np.clip(.20-.32*lit+.42*np.clip((y-430)/190,0,1)*(x>300),.0,.8)
    k=engrave(h,tb,body*(1-wing),10,3,cross=.62)
    # the folded wing: rows of feathers, each with its own curve
    u=(x-420)*math.cos(.30)+(y-380)*math.sin(.30);v=-(x-420)*math.sin(.30)+(y-380)*math.cos(.30)
    row=np.clip(v/46,0,3.999);ri=np.floor(row);per=58+ri*30;q=((u+ri*27+18*(row-ri)**2)/per);fr=q-np.floor(q)
    tw=np.clip(.40+.34*fr-.12*(row-ri)+.16*np.clip((u-420)/300,0,1),0,.97)
    kw=engrave(fr*30+(row-ri)*16,tw,wing,8,5,cross=.85,bend=.5,ang=.5)
    fe=np.maximum(np.exp(-((fr-.985)*per/2.6)**2),np.exp(-((row-ri-.98)*46/2.4)**2));kw=np.maximum(kw,fe*wing)
    tip=sig((u-560)/6);kw=np.maximum(kw,tip*wing*sig((np.abs(((v+u*.05)/15)%1-.5)*2-.16)/.08))
    k=np.maximum(k,kw);k=np.maximum(k,engrave(h,np.full_like(h,.5),tail*(1-wing)*(1-body),9,7,ang=-.4))
    k=np.maximum(k,engrave(h*0,np.clip((y-226)/60,0,.8),beak,8,8,bend=0))
    def ed(m_,w=2.2):
        e=blur(m_,1.3);return np.clip(1-np.abs(e-.5)*2,0,1)**.7
    for a in(m,wing,beak): k=np.maximum(k,ed(a))
    im=Image.new('L',(W_*2,H_*2),0);D_=ImageDraw.Draw(im);L=lambda p,w:D_.line([(a*2,b*2) for a,b in p],fill=255,width=w*2,joint='curve')
    L([(146,257),(190,252),(236,252),(250,258)],3);D_.ellipse([2*q for q in(279,221,295,237)],fill=255);D_.arc([2*q for q in(273,215,301,243)],0,360,fill=255,width=3)
    for lx in(520,612):     # legs, webbed feet
        L([(lx,585),(lx+8,660),(lx-6,770)],9);L([(lx-4,585),(lx+3,660),(lx-11,770)],2)
        D_.polygon([(2*a,2*b) for a,b in[(lx-6,764),(lx-84,792),(lx-60,800),(lx-26,797),(lx-6,806),(lx+22,796),(lx+34,786)]],fill=255)
    ink=np.asarray(im.resize((W_,H_),3),float)/255;k=np.maximum(k,ink);k*=1-sig((2.2-np.hypot(x-284.5,y-226.5))/.6)
    # wet sand, ruled
    r=rs(4)
    im=Image.new('L',(W_,H_),0);D_=ImageDraw.Draw(im)
    for i in range(15):
        yy=806+i*9;a=250+r.uniform(-60,60)-i*8;b=930+r.uniform(-90,90)+i*14
        while a<b:
            l=r.uniform(50,230);D_.line([(a,yy+r.uniform(-1,1)),(min(b,a+l),yy+r.uniform(-1,1))],fill=255,width=3 if i%3==0 else 2);a+=l+r.uniform(8,44)
    k=np.maximum(k,blur(np.asarray(im,float)/255,.6));rgba(k,'gull',(26,24,24))
def cup():    # woodcut: black block, white cut; the lid is another man's knife, set a little out of true
    W_,H_=900,1080;y,x=np.mgrid[0:H_,0:W_].astype(float);c=450
    def rev(prof):   # half width by height, straight between points
        ys,ws=zip(*prof);return np.interp(y,ys,ws,left=0,right=0)
    hw=rev([(330,232),(346,240),(362,226),(470,222),(600,196),(690,140),(735,70),(752,40),(790,30),(806,58),(822,58),(838,30),(880,36),(920,64),(945,150),(975,190),(1000,196),(1001,0)])
    n1=noi(H_,W_,18,18,3);n=noi(H_,W_,5,40,11);g=noi(H_,W_,1.6,1.6,12)
    m=((np.abs(x-c)+1.6*n1<hw)&(y>=330)).astype(float);t=np.clip((x-c)/(hw+1e-6),-1,1)
    # handles
    for s in(-1,1):
        e=np.hypot((x-(c+s*232))/92,(y-452)/112);out=(s*(x-c)>205)&(e<1.0+.02*n1)&(e>.66);m=np.maximum(m,out)
    dep=np.sqrt(np.clip(1-t*t,0,1));ph=(y-26*dep)/15.5
    lightw=np.clip(.92-1.05*np.abs(t+.42)**.9,0,.86)+.22*np.exp(-((t-.80)/.10)**2)      # width of the white cut
    cut=sig((lightw-np.abs((ph+.10*n)%1-.5)*2)/.09)
    band=((y>470)&(y<492))|((y>362)&(y<372))|((y>806)&(y<812));cut=np.where(band,sig((.72-np.abs(t))/.03),cut)
    e2=np.zeros_like(x)
    for s in(-1,1):
        e=np.hypot((x-(c+s*232))/92,(y-452)/112);e2=np.maximum(e2,((s*(x-c)>226)&(np.abs(e-.80-.015*n1)<.045)&(y<520)).astype(float))
    k=np.where(np.abs(x-c)<hw,m*(1-cut),m*(1-e2))
    k*=sig((g+2.0)/.3)*(y<1000)*(y>=330);k=blur(k,.8)
    rgba(k,'cup',(24,19,15))
    # lid
    W2,H2=900,430;y,x=np.mgrid[0:H2,0:W2].astype(float);ys=[70,92,118,140,150,165,176,250,300,345,362,386,387];ws=[0,26,36,26,14,18,60,196,236,262,270,266,0]
    hw=np.interp(y,ys,ws,left=-20,right=-20);n1=noi(H2,W2,10,10,31);n=noi(H2,W2,26,5,32);m=(np.abs(x-c)+3.4*n1<hw).astype(float);t=np.clip((x-c)/(hw+1e-6),-1,1)
    rad=np.arctan2(x-c,y-120)*11+.16*n;lw=np.clip(.78-1.0*np.abs(t+.35),0,.7)*(y>186)
    cut=sig((lw-np.abs(rad%1-.5)*2)/.10);cut=np.where((y>340)&(y<351),sig((.80-np.abs(t))/.04),cut);cut=np.where((np.hypot(x-438,y-104)<11),1,cut)
    k=blur(m*(1-cut),.8);rgba(k*sig((noi(H2,W2,2,2,33)+2.2)/.3),'lid',(24,19,15))
def deal():   # the inside of a cupboard door, 7.7 x 10.2 in at 200 to the inch. green paint lifted off a painted floor, cream off the plaster
    P=200;W_,H_=int(7.7*P),int(10.2*P);y,x=np.mgrid[0:H_,0:W_].astype(float)/P
    fine=noi(H_,W_,1.0,1.0,4);J=[2.58,5.16]
    g=Image.open('../art/c3_president.jpg').convert('RGB');q=lambda *b:g.crop([int(v*1.25)+(650 if i%2 else 0) for i,v in enumerate(b)])
    c=g.crop((int(400*1.25)-640,int(520*1.25)+650-640,int(400*1.25)+640,int(520*1.25)+650+640)).rotate(52,Image.BICUBIC)
    strips=[c.crop((505,270,775,1090)),q(985,300,1690,545).rotate(90,expand=True),q(1080,560,1880,795).rotate(270,expand=True).transpose(Image.FLIP_LEFT_RIGHT)]
    o=np.zeros((H_,W_,3));ed=[0,*J,7.7]
    for i,s_ in enumerate(strips):
        a,b=int(ed[i]*P),int(ed[i+1]*P);t=np.asarray(s_.resize((b-a,H_),Image.LANCZOS),float);L=t.mean(2,keepdims=True);low=np.stack([np.asarray(Image.fromarray(t[...,k].astype(np.uint8)).filter(ImageFilter.GaussianBlur(150)),float) for k in range(3)],-1)
        t=(t-low*.72+np.array([10,54,38.])*.72);t=t*.62+np.stack([np.asarray(Image.fromarray(np.clip(t[...,k],0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26)),float) for k in range(3)],-1)*.38;R_,G_,B_=t[...,0],t[...,1],t[...,2];gr=np.clip((G_-R_)/30,0,1)[...,None]     # chips stay brown, paint turns leaf green
        leaf=np.stack([R_*.9+.34*G_,G_*1.16+4,B_*.52+.10*G_],-1)*1.08;o[:,a:b]=(leaf*gr+t*1.1*(1-gr))*(1.0,.94,1.05)[i]
    sw=noi(H_,W_,5,170,31);sw2=noi(H_,W_,14,260,32);cl=noi(H_,W_,70,110,33)
    dj=np.min([np.abs(x-j-.007*noi(H_,W_,60,60,9+i)) for i,j in enumerate(J)],0)
    o=o*(1-.45*np.exp(-(dj/.035)**2)*np.clip(.8+.4*noi(H_,W_,60,6,51),0,1.2))[...,None]
    wn=sig((.9*noi(H_,W_,60,7,21)+.55*noi(H_,W_,9,4,22)-2.2+1.5*np.exp(-(dj/.06)**2))/.10)*(dj<.16);wood=np.array([134,92,54.])*(1+.2*noi(H_,W_,120,2.4,5)+.05*fine)[...,None];o=o*(1-wn[...,None])+wood*wn[...,None];gv=sig((.013-dj)/.004)*.92;o=o*(1-gv[...,None])+np.array([13,15,9.])*gv[...,None]
    sl=np.asarray(Image.open('board/salt1.jpg').convert('RGB').resize((3000,2000),Image.LANCZOS),float)[:,:];sl=np.concatenate([sl,sl[::-1]],0)[:H_,300:300+W_]
    sn=sl.mean(2);sn=(sn-blur(sn,40));sn/=sn.std()                                     # the tooth of real plaster
    # untouched distemper at the foot; above it only what a rag and hardly any water left
    line=9.12+.20*np.sin(x*.95+.9)+.08*np.sin(x*2.9)-.24*cl+.30*sw2+.14*sw
    lay=sig((y-line+.05*sn)/.03)*.985
    film=np.clip(.05+.022*y+.05*cl,0,1)                                                # a thin bloom over the washed part
    st=np.zeros_like(x)
    for cx,cy,r0,wd,a in((1.6,1.2,5.9,.34,.5),(5.6,2.0,5.6,.42,.6),(2.4,4.6,3.5,.40,.9),(5.9,4.2,3.95,.36,.8),(3.9,6.0,2.75,.30,.8)):
        rr=np.hypot(x-cx,(y-cy)*1.05);br=.7*np.sin(rr*46+2*cl)+.5*np.sin(rr*103+1.4)+.45*sn+.5*cl
        st=np.maximum(st,a*np.exp(-((rr-r0)/wd)**4)*(y>cy)*sig((br-.55)/.22))
    st*=np.clip((y-2.4)/5.5,0,1)
    cor=sig((sn*.45+.8*cl+2.4*np.exp(-((7.7-x)/.16)**2)+1.6*np.exp(-(x/.12)**2)+.9*np.exp(-(dj/.03)**2)-1.9)/.12)*np.clip((y-1)/4,.12,1)*.8
    al=np.clip(np.maximum.reduce([lay,film,st*.48+film,cor]),0,.985);cream=np.array([224,213,184.])*(sl/blur3(sl,60))
    o=o*(1-al[...,None])+cream*al[...,None]
    lp=blur(lay,1.6);gy,gx=np.gradient(lp);o=o*(1+np.clip((gx+gy)*1.6,-.3,.25))[...,None]
    o*=(1+.012*fine)[...,None]
    r=rs(8)
    kx,ky=6.78,5.25;m=Image.new('L',(W_*2,H_*2),0);d=ImageDraw.Draw(m);X,Y=kx*P*2,ky*P*2;d.ellipse([X-32,Y-32,X+32,Y+32],fill=255);d.polygon([(X-15,Y+14),(X+15,Y+14),(X+30,Y+100),(X-30,Y+100)],fill=255)
    k0=np.asarray(m.resize((W_,H_),3),float)/255;k=blur(k0,.8)
    rag=blur(k0,5.)*(3.2+.7*noi(H_,W_,4,4,71));rim=sig((rag-.75)/.12)*(1-k)
    o=o*(1-rim[...,None])+np.array([38,25,14.])*(1+.25*sn)[...,None]*rim[...,None]
    sd=np.roll(np.roll(k,6,0),5,1);day=np.array([250,249,242.]);o=o*(1-k[...,None])+(day*(.52+.48*sd)[...,None])*k[...,None]
    for i in range(12):
        cy=.50+i*.80+r.uniform(-.30,.30);cx=7.18+r.uniform(-.06,.10);a=r.uniform(-.75,.05);rx,ry=.15*r.uniform(.9,1.08),.215*r.uniform(.8,1.1)
        s0=(slice(max(0,int((cy-.5)*P)),int((cy+.5)*P)),slice(int((cx-.5)*P),W_));xx,yy=x[s0]-cx,y[s0]-cy
        u=xx*math.cos(a)+yy*math.sin(a);v=-xx*math.sin(a)+yy*math.cos(a);h_,w_=u.shape;e=np.hypot(u/rx,v/ry)
        n1,n2,n3=noi(h_,w_,14,14,60+i),noi(h_,w_,5,5,80+i),noi(h_,w_,22,22,90+i)
        fld=np.where(v<.05,np.hypot(u,v-.05)+.0,np.abs(u)*(1-.8*np.clip((v-.05)*3,0,1))+.9*(v-.05));rid=.5+.5*np.sin(2*np.pi*(fld/.021)+.8*n1)
        kd=sig((1-e+.07*n2)/.05)*np.clip(.36+.72*sig((rid-.42)/.13)+.10*n3,.15,1)*np.clip(1.05-.35*np.clip(n3-.4,0,2)+.0*e,.3,1)*r.uniform(.78,1)
        kd*=sig((n2*.5+.8*sn[s0]*.3+1.2)/.2);b_=np.array([24,72,176.])*(1+.10*n3)[...,None]
        o[s0]=o[s0]*(1-kd[...,None])+b_*kd[...,None]
    Image.fromarray(np.clip(o,0,255).astype(np.uint8)).save('board/deal.jpg',quality=90)
def blur3(a,s): return np.stack([blur(a[...,k],s) for k in range(3)],-1)
if __name__=='__main__':
    for t in sys.argv[1:] or ['pics','papers','salt','gull','cup','deal']: globals()[t]();print(t,flush=True)
