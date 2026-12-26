"""The two picture sheets of the new Blacktide, computed point by point from the plates themselves: base colour, normal (green up) and occlusion/roughness/metal.  python paint.py [half]"""
import sys,pickle,numpy as np
from multiprocessing import Pool
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates,gaussian_filter,spline_filter
GR=pickle.load(open('grid_oakum.pkl','rb')); ROW=pickle.load(open('uv_plates.pkl','rb')); HALF=1
rng=np.random.default_rng(7); VOL=[spline_filter(gaussian_filter(rng.normal(size=(64,)*3),.8,mode='wrap'),order=3,mode='grid-wrap') for _ in range(4)]; VOL=[v/v.std() for v in VOL]
def noise(p,scale,i=0,order=1):
    "p in cm, features about `scale` cm wide, roughly -2..2"
    q=p/scale*1.7+np.array([13.1,7.7,3.3])*(i+1); return map_coordinates(VOL[i%4],np.moveaxis(q,-1,0),order=order,mode='grid-wrap',prefilter=False).astype('f4')
def fbm(p,scale,o,i=0,g=.55): return sum(noise(p,scale/2**k,i+k,3 if k==0 else 1)*g**k for k in range(o))/sum(g**(2*k) for k in range(o))**.5
def sm(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def mix(a,b,t): t=t[...,None] if np.ndim(b)==1 or np.ndim(a)==1 or a.ndim>t.ndim else t; return a*(1-t)+b*t
col=lambda *c: np.array(c,'f4')
def scratches(shape,ppu,ppv,n,seed,L=(.3,2.2),ang=(-.5,.5)):
    r=np.random.default_rng(seed); im=Image.new('L',(shape[1],shape[0])); d=ImageDraw.Draw(im)
    for _ in range(n):
        x,y=r.uniform(0,shape[1]),r.uniform(0,shape[0]); l=r.uniform(*L)*r.uniform(.3,1); a=r.normal(0,.35)+(r.random()<.25)*1.2; pts=[(x+l*t*np.cos(a)*ppu,y+l*t*np.sin(a)*ppv+4*np.sin(t*2)) for t in np.linspace(0,1,6)]; d.line(pts,fill=int(r.uniform(60,255)),width=1)
    return gaussian_filter(np.asarray(im,'f4')/255,.55)
def normal(h,su,sv):
    gy,gx=np.gradient(h); nx=-gx/su; ny=gy/sv; n=np.stack([nx,ny,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1)[...,None]; return n
def srgb(c): c=np.clip(c,0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
ORG={sd:np.load(f'orig_{sd}.npz')['A'].astype('f4') for sd in 'LR'}; S0,TOPZ,RR=200,166.,8.; CY=-1.5
from scipy.ndimage import distance_transform_edt
for sd,A in ORG.items():      # holes of the grille and everything outside take the nearest point of the mask
    n=distance_transform_edt(A[...,8]<=0,return_distances=False,return_indices=True); EDG=globals().setdefault('LEAF',{}); v=A[...,8]>0; EDG[sd]=TOPZ-(v.argmax(0)+.5)/S0; ORG[sd]=A[tuple(n)]
    # which part of the shell is metal: all of it but the black rim along the outline and the leather round the pearl
    rough=sm((gaussian_filter(ORG[sd][...,3],4)-.485)/.06); rimd=distance_transform_edt(v); th=((np.arange(A.shape[1])+.5)/(RR*S0))[None]; zz=(TOPZ-(np.arange(A.shape[0])+.5)/S0)[:,None]
    globals().setdefault('STEEL',{})[sd]=1-rough*np.maximum(1-sm((rimd-60)/30),sm((th-.98)/.06)*sm((zz-160.6)/.4))
lin=lambda c: np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def orig(sd,t,z): return np.stack([map_coordinates(ORG[sd][...,k],[(TOPZ-z)*S0-.5,np.maximum(t,.003)*RR*S0-.5],order=1,mode='nearest') for k in range(8)],-1)
def finish(o,shell):
    "dyl's colours and wear stay; the painted shell becomes metal"
    c=lin(np.clip(o[...,:3],0,1)); ro,me=o[...,3],o[...,4]; lum=c.mean(-1); st=shell; dark=st*(1-sm((lum-.10)/.25)); c=c*(1+GAIN*dark)[...,None]; m=me*(1-st)+st*np.maximum(me,METAL); r=ro*(1-st)+st*np.clip(ROUGH+(ro-.30)*.45+.05*(1-me)*0,.17,.6); return c,r,m
GAIN,METAL,ROUGH=[float(x) for x in __import__('os').environ.get('FIN','3.4,1.0,.31').split(',')]
def relief(sd,t,z,n,T,B,N,w):
    "where the surface was re-shaped only the fine relief of the original stays, not its old large slope"
    if np.isscalar(w) and w==0: return n
    if sd not in LOWN: LOWN[sd]=np.stack([gaussian_filter(ORG[sd][...,k],36) for k in(5,6,7)],-1)
    M=unit(np.stack([map_coordinates(LOWN[sd][...,k],[(TOPZ-z)*S0-.5,np.maximum(t,.003)*RR*S0-.5],order=1,mode='nearest') for k in range(3)],-1)); n=unit(n); V=np.cross(M,N); c=(M*N).sum(-1)[...,None]; q=n*c+np.cross(V,n)+V*(V*n).sum(-1)[...,None]/np.maximum(1+c,.1); w=np.broadcast_to(w,t.shape)[...,None]; return unit(n*(1-w)+q*w)
LOWN={}
def framed(n,T,B,N): v=np.stack([(n*T).sum(-1),(n*B).sum(-1),(n*N).sum(-1)],-1); v[...,2]=np.maximum(v[...,2],.15); return v/np.linalg.norm(v,axis=-1)[...,None]
unit=lambda v: v/np.maximum(np.linalg.norm(v,axis=-1),1e-9)[...,None]
def leather(p,d0,d1,top,shape,su,sv,s_cm):
    cells=abs(noise(p,.13,0))+.6*abs(noise(p,.07,1)); big=fbm(p,1.6,3,2); mid=fbm(p,.5,3,3); crease=sm((noise(p*np.array([1,1,.35]),.55,1)-.9)/.8)
    h=.0052*np.clip(cells,0,1.5)-.008*crease+.004*mid; c=mix(col(.0125,.0088,.0068),col(.032,.0215,.0150),sm(.45+.35*big)); worn=np.maximum(sm((.07+.03*mid-d0)/.05),sm((mid-1.1)/.9)*.5); c=mix(c,col(.080,.050,.031),worn*.7); c=c*(.72+.28*np.clip(cells,0,1.4))[...,None]; rough=.56+.06*big*.5-.10*worn+.08*(1-np.clip(cells,0,1)); 
    for d in(d0-.235,d1-.66):
        t=((s_cm/.34)%1); on=sm((.5-abs(t-.42)-.13)/.06); x=d+.012*(t-.42); th=np.sqrt(np.clip(1-(x/.030)**2,0,1))*on; groove=np.exp(-(d/.055)**2); h=h-.014*groove+.024*th; hole=np.exp(-((x/.03)**2+((abs(t-.95)-.0)/.05)**2)); h=h-.012*hole; tw=.5+.5*np.sin(s_cm*2*np.pi/.055+d*90); m=sm(th/.35); c=mix(c*(1-.35*groove*(1-m))[...,None],col(.095,.058,.033)*(.75+.45*tw)[...,None],m); rough=rough*(1-m)+.72*m; h=h+.003*tw*m
    h=h-.010*sm((d0-.06)/.03)*sm((.10-d0)/.03)
    c=np.where(top[...,None],c,col(.10,.066,.045)); rough=np.where(top,rough,.85); return c,rough,np.zeros_like(rough),h,1-.4*np.exp(-((d1-.45)/.10)**2)
def mesh_(p,a_cm,b_cm):
    f=.088; u,v=(a_cm+b_cm)/f/1.414,(a_cm-b_cm)/f/1.414; iu,iv=np.floor(u),np.floor(v); fu,fv=u-iu-.5,v-iv-.5; par=((iu+iv)%2)*2-1; r=.27; wu=np.sqrt(np.clip(1-(fu/r)**2,0,1)); wv=np.sqrt(np.clip(1-(fv/r)**2,0,1)); zu=wu*.5+.42*par*np.cos(np.pi*fv); zv=wv*.5-.42*par*np.cos(np.pi*fu); zu=np.where(wu>0,zu,-1); zv=np.where(wv>0,zv,-1); z=np.maximum(zu,zv); wire=(z>-.9)
    c=np.where(wire[...,None],mix(col(.055,.043,.032),col(.24,.17,.10),sm(z*.8)),col(.003,.003,.003)); return c,np.where(wire,.42,.95),wire.astype('f4'),np.where(wire,z*.014,-.030),np.where(wire,.6+.4*sm(z),.1)
def plate(job):
    sd,i=job; g=GR[sd][i]; R=ROW[g['name']+g['kind']]; x0,x1=int(R['x0']-8),int(R['x1']+8); y0,y1=int(R['y'][0]-7),int(R['y'][-1]+7); X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); nq,nl=g['pos0'].shape[:2]
    q=np.interp((X-R['x0'])/(R['x1']-R['x0']),R['q'],np.arange(nq)); l=np.interp(Y,R['y'],np.arange(nl+1)); f=lambda A: map_coordinates(np.concatenate([A,A[:,:1]],1),[q,l],order=1,mode='nearest').astype('f4')
    p=np.stack([f(g['pos0'][...,k]*[1,1,1][k]) for k in range(3)],-1); p=p*np.array([1 if sd=='L' else -1,1,1],'f4')+(0 if sd=='L' else .0); d0,d1,de=f(g['d0']),f(g['d1']),f(g['de']); top=l<g['top'].sum()-.5
    su=np.maximum(np.linalg.norm(np.gradient(p,axis=1),axis=-1),1e-4); sv=np.maximum(np.linalg.norm(np.gradient(p,axis=0),axis=-1),8e-4); ppu,ppv=1/np.median(su),1/np.median(sv)
    s=np.cumsum(su,1); k=g['kind']
    if k=='gr':
        c,r,m,h,ao=mesh_(p,s*.68,d0*.68); c=c*np.array([.75,.95,1.3],'f4'); n=normal(h.astype('f4'),su,sv)
    else:
        G=g['pos0']; nt=int(g['top'].sum()); Tq=np.gradient(G[:,:nt],axis=0); Tl=np.gradient(G[:,:nt],axis=1); Nv=unit(np.cross(unit(Tq),unit(Tl))); Nv*=np.sign((Nv*(G[:,:nt]-[0,CY,0])*[1,1,0]).sum(-1).mean()); lt=np.clip(l,0,nt-1.001); f2=lambda A: np.stack([map_coordinates(A[...,k_],[q,lt],order=1,mode='nearest') for k_ in range(3)],-1); N=unit(f2(Nv)); pc=f2(G); T=f2(unit(Tq)); T=unit(T-N*(T*N).sum(-1)[...,None]); L_=f2(unit(Tl)); B=-unit(L_-N*(L_*N).sum(-1)[...,None]-T*(L_*T).sum(-1)[...,None])
        t,z=np.arctan2(pc[...,0],-(pc[...,1]-CY)),pc[...,2]
        if k=='lea':
            t=np.where(t<.07,.14-np.clip(t,-.05,.07),t); t=np.where(t>.88,1.76-t,t); a=np.clip(d0/np.maximum(d0+d1-.45,.3),0,.97); lf=np.interp(np.maximum(t,0),(np.arange(len(LEAF[sd]))+.5)/(RR*S0),LEAF[sd]); tz=np.interp(np.maximum(t,0),[0,.06,.12,.17,.25,.35,.5,.65,.8,.97,1.02,1.06,1.12,1.22],[161.97,161.80,161.47,161.31,161.31,161.56,161.95,162.30,162.70,163.16,163.55,163.92,164.33,164.55]); z=lf-.012-a*np.maximum(lf-tz-.03,.05); zl=tz+.13; z=np.where(z<zl,zl+.22+(zl-z),z)
        o=orig(sd,t,z); wl=1. if k=='lea' else 0.; o[...,5:8]=relief(sd,t,z,o[...,5:8],T,B,N,wl); c,r,m=finish(o,0. if k=='lea' else map_coordinates(STEEL[sd],[(TOPZ-z)*S0-.5,np.maximum(t,.003)*RR*S0-.5],order=1,mode='nearest')); n=framed(unit(o[...,5:8]),T,B,N); w_=~top; c=np.where(w_[...,None],c*.45,c); r=np.where(w_,.5,r); n=np.where(w_[...,None],np.array([0,0,1.]),n); ao=np.ones_like(r)
    return (y0,x0),(srgb(c)*255+.5).clip(0,255).astype('u1'),(n*127.5+128).clip(0,255).astype('u1'),(np.stack([ao,np.clip(r,.12,1),m],-1)*255+.5).clip(0,255).astype('u1')
def compose(size,parts,base,name):
    W,H=size; B=np.zeros((H,W,3),'u1')+np.array(base,'u1'); N=np.zeros((H,W,3),'u1')+np.array([128,128,255],'u1'); O=np.zeros((H,W,3),'u1')+np.array([255,110,255],'u1')
    for (y,x),b,n,o in parts:
        h,w=b.shape[:2]; b,n,o=[z[max(0,-y):H-y,max(0,-x):W-x] for z in(b,n,o)]; y,x=max(y,0),max(x,0); h,w=b.shape[:2]; B[y:y+h,x:x+w]=b; N[y:y+h,x:x+w]=n; O[y:y+h,x:x+w]=o
    for a,t in((B,'B'),(N,'N'),(O,'ORM')): Image.fromarray(a).save(f'tex/{name}_{t}.png',compress_level=3)
def kit():
    D=pickle.load(open('kit_oakum.pkl','rb')); PX,ST=D['PX'],D['ST']; out=[]
    enc=lambda pos,c,r,m,h,ao,s: out.append((pos,(srgb(c)*255+.5).clip(0,255).astype('u1'),(normal(h.astype('f4'),s,s)*127.5+128).clip(0,255).astype('u1'),(np.stack([ao,np.clip(r,.06,1),m],-1)*255+.5).clip(0,255).astype('u1')))
    def hide(P2,W,c0,c1,s_cm,holes=()):
        p=np.stack([P2[...,0],P2[...,1],0*P2[...,0]],-1).astype('f4'); cells=abs(noise(p,.12,0))+.6*abs(noise(p,.06,1)); big=fbm(p,2.4,3,2); mid=fbm(p,.55,3,3); cr=sm((noise(p*np.array([.8,.25,1]),.35,1)-1.0)/.8); e=np.minimum(c0,c1)
        h=.0050*np.clip(cells,0,1.5)-.010*cr+.004*mid; c=mix(col(.0135,.0140,.0145),col(.032,.033,.034),sm(.45+.38*big)); worn=np.maximum(sm((.055+.025*mid-abs(e-.02))/.05),sm((mid-1.0)/.8)*.55); c=mix(c,col(.105,.080,.052),worn*.65)*(.70+.30*np.clip(cells,0,1.4))[...,None]; r=.53+.05*big*.5-.10*worn+.08*(1-np.clip(cells,0,1))
        gr=np.exp(-((e-.13)/.045)**2); h=h-.012*gr; c=c*(1-.30*gr)[...,None]; h=h-.012*np.exp(-((e-.215)/.014)**2)
        for q in holes: d=np.hypot(P2[...,0]-q,(c0-c1)/2); k=sm((.085-d)/.02); c=mix(c,col(.004,.003,.003),k); h=h-.05*k+.012*np.exp(-((d-.12)/.03)**2); r=r*(1-k)+.9*k
        return c,r,np.zeros_like(r),h,1-.3*gr
    for n,y0 in(('A',0),('B',420)):
        S=ST[n]; g=S['g']; hh=int(g[-1]*PX+20); w=int((S['s1']-S['s0'])*PX*.95+40); X,Y=np.meshgrid(np.arange(min(w,4096)),np.arange(hh)); s=(X-16)/(PX*.95)+S['s0']; v=(Y-8)/PX; topw=g[12]; c0,c1=v,topw-v; under=v>g[12]
        c,r,m,h,ao=hide(np.stack([s,v+(5 if n=='B' else 0)],-1),W=S['W'],c0=np.where(under,9,c0),c1=np.where(under,9,c1),s_cm=s,holes=ST['holes'] if n=='B' else ()); c=np.where(under[...,None],col(.10,.066,.045)*(1+.12*noise(np.stack([s,v,s*0],-1).astype('f4'),.1,0))[...,None],c); r=np.where(under,.85,r); enc((y0,0),c,r,m,h,ao,1/PX)
    x,y,s=D['patch']['BRASS']; Xp,Yp=np.meshgrid(np.arange(s),np.arange(s)); p=np.stack([Xp/PX,Yp/PX,0*Xp],-1).astype('f4'); mid=fbm(p,.7,4,1); fin=noise(p,.05,2); pat=sm((mid+.75)/1.5); c=mix(col(.40,.255,.120),col(.085,.055,.032),pat*.92)*(1+.10*fin)[...,None]; pit=sm((noise(p,.09,0)-1.6)/.5); c=mix(c,col(.04,.028,.02),pit*.6); h=.0022*mid-.003*pit+.0005*fin; r=.29+.20*pat+.03*fin+.2*pit; sc=scratches((s,s),PX,PX,420,3,(.1,.9)); c=mix(c,col(.70,.54,.32),sc*.4); enc((y,x),c,r,np.ones_like(r),h-.0008*sc,1-.3*pit,1/PX)
    x,y,s=D['patch']['AMBER']; Xp,Yp=np.meshgrid(np.linspace(-1.03,1.03,s),np.linspace(-1.03,1.03,s)); rr=np.hypot(Xp,Yp); p=np.stack([Xp,Yp,0*Xp],-1).astype('f4'); lvl=.10+.012*np.sin(Xp*5); liq=sm((Yp-lvl)/.02); glow=np.exp(-((Xp*.9)**2+(Yp-.55)**2)/.22); cl=mix(col(.30,.075,.006),col(.95,.40,.045),np.clip(glow*1.05,0,1)); cu=mix(col(.075,.040,.014),col(.21,.125,.050),np.clip(np.exp(-((Xp+.3)**2+(Yp+.45)**2)/.12)+.3*sm(Yp+.3),0,1)); c=mix(cu,cl,liq); men=np.exp(-((Yp-lvl)/.022)**2); c=mix(c,col(1.,.62,.20),men*.75*(rr<.93)); 
    for bx,by,br in((-.35,.32,.035),(-.28,.42,.022),(.22,.27,.028),(.42,.5,.018),(.05,.62,.02)): d=np.hypot(Xp-bx,Yp-by); c=mix(c,col(1,.72,.32),np.exp(-((d-br)/.010)**2)*.6)
    c=c*(1-.80*sm((rr-.70)/.28))[...,None]; enc((y,x),c,np.full_like(rr,.075),np.zeros_like(rr),0*rr,np.ones_like(rr),.01)
    TD=pickle.load(open('tide_oakum.pkl','rb'))
    for sd in 'LR':
        x,y,s=D['patch']['PEARL'][sd]; hg=TD['hinge'][sd]; mir=np.array([1 if sd=='L' else -1,1,1]); c0,ax=hg['c']*mir,hg['ax']*mir; up=np.array([0,0,1.])-ax*ax[2]; up/=np.linalg.norm(up); fw=np.cross(ax,up); fw*=-np.sign(fw[1]); k=1.355/.97*2/s; Xp,Yp=np.meshgrid((np.arange(s)+.5-s/2)*k,-(np.arange(s)+.5-s/2)*k); q=c0+Xp[...,None]*fw+Yp[...,None]*up; R8=map_coordinates
        for _ in range(3): t=np.arctan2(q[...,0],-(q[...,1]-CY)); rr=R8(ORG[sd][...,8],[(TOPZ-q[...,2])*S0-.5,t*RR*S0-.5],order=1,mode='nearest'); hh=((np.stack([rr*np.sin(t),CY-rr*np.cos(t),q[...,2]],-1)-c0)@ax); q=c0+Xp[...,None]*fw+Yp[...,None]*up+hh[...,None]*ax
        o=orig(sd,t,q[...,2]); hs=gaussian_filter(hh,2.5); gy,gx=np.gradient(hs,k); N=unit(-gx[...,None]*fw+gy[...,None]*up+ax); T=unit(fw-N*(N@fw)[...,None]); B=unit(up-N*(N@up)[...,None]-T*(T@up)[...,None]); n=framed(unit(o[...,5:8]),T,B,N); w=sm((.86-np.hypot(Xp,Yp))/.08)[...,None]; n=unit(n*(1-w)+np.array([0,0,1.])*w); md=np.hypot(Xp,Yp)<.7; o[...,3:5]=o[...,3:5]*(1-w)+np.median(o[md][:,3:5],0)*w; c=lin(np.clip(o[...,:3],0,1)); out.append(((y,x),(srgb(c)*255+.5).clip(0,255).astype('u1'),(n*127.5+128).clip(0,255).astype('u1'),(np.stack([np.ones((s,s)),np.clip(o[...,3],.08,1),o[...,4]],-1)*255+.5).clip(0,255).astype('u1')))
    x,y,s=D['patch']['THREAD']; Xp,Yp=np.meshgrid(np.arange(s),np.arange(s)); tw=.5+.5*np.sin((Xp*.9+Yp*1.1)/3.1); c=col(.230,.150,.080)*(.6+.55*tw)[...,None]; enc((y,x),c,np.full(tw.shape,.75),np.zeros(tw.shape),.004*tw,.7+.3*tw,1/PX)
    x,y,s=D['patch']['DARK']; Xp,Yp=np.meshgrid(np.arange(s)/PX,np.arange(s)/PX); c,r,m,h,ao=hide(np.stack([Xp,Yp+9],-1),1.,np.full_like(Xp,9),np.full_like(Xp,9),Xp); enc((y,x),c,r,m,h,ao,1/PX)
    compose((4096,2048),out,(38,28,22),'T_BlacktideStrap')
if __name__=='__main__':
    with Pool(4) as pool: k=pool.apply_async(kit); parts=pool.map(plate,[(s,i) for s in 'LR' for i in range(6)],chunksize=1); k.get()
    compose((4096,4096),parts,(60,68,80),'T_Blacktide')
