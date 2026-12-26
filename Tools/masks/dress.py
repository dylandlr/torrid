"""Hinge, amber and strap for the new Blacktide, and where every surface sits on the two picture sheets. After blade.py.  python dress.py oakum|nerys"""
import sys,pickle,numpy as np
from scipy.ndimage import gaussian_filter,maximum_filter,gaussian_filter1d,distance_transform_edt
from scipy.interpolate import CubicSpline,PchipInterpolator
K=sys.argv[1]; P=pickle.load(open(f'tide_{K}.pkl','rb')); GR=pickle.load(open(f'grid_{K}.pkl','rb')); G,TH,ZZ,CY,Z0=[P[k] for k in('G','TH','ZZ','CY','Z0')]; dth=np.radians(1.5)
STEEL,KIT='Blacktide | Weathered steel, leather and amber','Blacktide | Strap, brass and amber'
P['parts']={k:v for k,v in P['parts'].items() if k.startswith('Plate_')}; WEAR=pickle.load(open(f'wear_{K}.pkl','rb'))
# ---------- sheet 1: one straight strip for every plate, the same for both heads
UVF='uv_plates.pkl'
if K=='oakum':
    ROW={}; H=4096
    for sd in 'LR':
        hs=[]
        for g in GR[sd]:
            p=g['pos0']; n=p.shape[1]; w=np.linalg.norm(np.roll(p,-1,1)-p,axis=2); w=w[len(w)//4:].mean(0); t=np.r_[g['top'],True]; nt=g['top'].sum(); sc=np.ones(n); sc[nt:]=.3; hs.append(np.r_[0,np.cumsum(w*sc)])
        k=(H-16*7)/sum(h[-1] for h in hs); y=16
        for g,h in zip(GR[sd],hs): ROW[g['name']+g['kind']]=dict(x0=16+(2048 if sd=='R' else 0),x1=2048-16+(2048 if sd=='R' else 0),y=y+h*k,pxcm=k); y+=h[-1]*k+16
    pickle.dump(ROW,open(UVF,'wb'))
ROW=pickle.load(open(UVF,'rb')); acc={}
for sd in 'LR':
    for g in GR[sd]:
        R=ROW[g['name']+g['kind']]; nq,nl=g['pos0'].shape[:2]; assert len(R['y'])==nl+1; C=g['C']; q=np.linspace(0,1,nq); s=np.linalg.norm(np.diff(g['pos0'][:,nl//3],axis=0),axis=1); q=np.r_[0,np.cumsum(s)]/s.sum()
        if K=='oakum': R['q']=q; pickle.dump(ROW,open(UVF,'wb'))
        q=R['q']; assert len(q)==nq; a,b=C[...,0],C[...,1]; u=R['x0']+(R['x1']-R['x0'])*q[a]; v=R['y'][b]; cap=(a==a[:,:1]).all(1); un=~np.r_[g['top'],True][b]
        for f in np.where(cap)[0]:
            lo=b[f].argmin(); u[f]=np.where(un[f],u[f]+(6 if a[f,0]==0 else -6),u[f]); vt=v[f][~un[f]]; v[f]=np.where(un[f],vt.mean() if len(vt) else v[f],v[f])
        uv=np.stack([u/4096,1-v/4096],-1); acc.setdefault(g['name'],[]).append(uv)
for n,q in P['parts'].items():
    order=[1,0] if n.endswith('5') else [0]        # the cheek blade first, its grille second, as blade.py joins them
    uv=np.concatenate([acc[n][i] for i in order]); F=q['faces']; assert len(F)==len(uv)
    if n[6]=='R': F,uv=F[:,::-1],uv[:,::-1]
    q['faces']=[tuple(int(x) for x in f) for f in F]; q['uv']=uv.reshape(-1,2); q['slot']=[STEEL]*len(F)
    qf=np.array([len(set(f)) for f in q['faces']]); assert (qf==4).all()
# ---------- sheet 2 (4096 x 2048): strap strips, then square patches
SW,SH=4096,2048; PX=190.
PEARL=dict(L=(1800,1050,900),R=(2720,1050,900))
BRASS,AMBER,THREAD,DARK=(16,1040,980),(1040,1040,480),(1560,1040,200),(1560,1280,200)
class Mesh:
    def __init__(s): s.v=[];s.f=[];s.uv=[];s.k=0
    def add(s,v,f,uv):
        s.v.append(np.asarray(v,float)); s.f+=[tuple(int(i)+s.k for i in t) for t in f]; s.uv+=[tuple(x) for c in uv for x in c]; s.k+=len(v)
    def part(s,**k): uv=np.array(s.uv); return dict(co=np.concatenate(s.v),faces=s.f,uv=np.stack([uv[:,0]/SW,1-uv[:,1]/SH],1),slot=[KIT]*len(s.f),**k)
def loft(M,rings,patch,closed=False,wrap=True,seed=0,uvs=None,caps=True):
    "skin a row of rings; (u,v) follow length and girth in cm on a patch"
    r=np.asarray(rings,float); n,k=r.shape[:2]; L=np.r_[0,np.cumsum(np.linalg.norm(np.roll(r,-1,0)-r,axis=2).mean(1))]; Gt=np.r_[0,np.cumsum(np.linalg.norm(np.roll(r,-1,1)-r,axis=2).mean(0))]; x,y,s=patch; sc=min(PX,s*.98/L[n if closed else n-1],s*.98/Gt[-1]); ox=((seed*.377)%1)*(s-sc*L[n if closed else n-1]); oy=((seed*.618)%1)*(s-sc*Gt[-1]); f=[];uv=[]
    for i in range(n if closed else n-1):
        for j in range(k if wrap else k-1):
            f.append((i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k)); q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]; uv.append([(x+ox+L[a]*sc,y+oy+Gt[b]*sc) for a,b in q] if uvs is None else [uvs(a,b) for a,b in q])
    if not closed and caps and wrap:
        for row,fl in((0,True),(n-1,False)):
            c=r[row].mean(0); d=r[row]-c; a=np.linalg.svd(d,full_matrices=False)[2]; p=d@a[:2].T; g=[row*k+j for j in range(k)]; w=[(x+s*.5+p[j,0]*sc,y+s*.5+p[j,1]*sc) for j in range(k)]
            if fl: g,w=g[::-1],w[::-1]
            f.append(tuple(g[::-1])); uv.append(w[::-1])
    M.add(r.reshape(-1,3),f,uv)
def fix(M):
    "wind every closed shell outwards"
    V=np.concatenate(M.v); par=np.arange(len(V)); 
    return M
def look(A,th,z):
    i=(np.asarray(th)-TH[0])/dth; j=np.clip((np.asarray(z)-Z0)/.25,0,len(ZZ)-1.001); a=np.floor(i).astype(int); b=np.floor(j).astype(int); u,v=i-a,j-b; a2=(a+1)%len(TH); a=a%len(TH); return (A[a,b]*(1-u)+A[a2,b]*u)*(1-v)+(A[a,b+1]*(1-u)+A[a2,b+1]*u)*v
def sm(x): x=np.clip(x,0,1); return x*x*(3-2*x)
sc=1. if K=='oakum' else .9; HB={}
# highest the plates ever stand, everywhere: the strap runs over them
TOPS=np.zeros(G.shape)
for n,q in P['parts'].items():
    for c in [q['co']]+list(q['keys'].values()):
        i=np.round((np.arctan2(c[:,0],-(c[:,1]-CY))-TH[0])/dth).astype(int)%len(TH); j=np.clip(np.round((c[:,2]-Z0)/.25).astype(int),0,len(ZZ)-1); np.maximum.at(TOPS,(i,j),np.hypot(c[:,0],c[:,1]-CY))
TOPS=maximum_filter(TOPS,(3,3)); FR={}
for sd in 'LR':
    h=P['hinge'][sd]; c,ax=h['c'],h['ax']; up=np.array([0,0,1.])-ax*ax[2]; up/=np.linalg.norm(up); fw=np.cross(ax,up) if sd=='L' else np.cross(up,ax); fw*=-np.sign(fw[1]); X=np.concatenate([x for n,q in P['parts'].items() if n[6]==sd for x in [q['co']]+list(q['keys'].values())])-c
    a=X@ax; rr=np.linalg.norm(X-a[:,None]*ax,axis=1); hb=np.percentile(a[(rr<.98*sc)&(a>-.4)],99.7)+.035; s_=np.linspace(0,2*np.pi,73)[:-1]; e=lambda r,hh,k=0: c+ax*hh+r[:,None]*(np.cos(s_)[:,None]*up+np.sin(s_)[:,None]*fw) if np.ndim(r) else c+ax*hh+r*(np.cos(s_)[:,None]*up+np.sin(s_)[:,None]*fw); FR[sd]=(c,ax,up,fw,hb); print('W hinge',K,sd,'stands %.2f cm off the skin'%hb)
    turn=lambda rings: rings if np.dot(np.cross(rings[0][1]-rings[0][0],rings[1][0]-rings[0][0]),rings[0][0]-c)>0 else [x[::-1] for x in rings]
    def lathe(M,prof,seed,knurl=0,caps=False):
        rings=[e(r*sc*(1+(knurl*(np.arange(72)%3==0) if k in(1,2) else 0*s_)),hb+z*sc) for k,(r,z) in enumerate(prof)]; o=rings; a_=np.array([np.linalg.norm(np.diff(x,axis=0),axis=1).sum() for x in o])
        # profile runs from the skin side outwards and in over the top: faces must look outwards
        n0=np.cross(o[1][0]-o[0][0],o[0][1]-o[0][0]); 
        if np.dot(n0,o[0][0]-(c+ax*np.dot(o[0][0]-c,ax)))<0: o=[x[::-1] for x in o]
        loft(M,o,BRASS,seed=seed,caps=caps)
    # dyl's own pearl and ring, cut from the fitted original and set over the plates
    m=Mesh(); lathe(m,[(.62,-hb/sc+.02),(.62,-.30),(.60,-.20),(.60,-.06)],5); P['parts']['Temple_'+sd]=m.part(pivot=c,pivot0=c)      # the post the plates turn on
    W0=WEAR['parts']['Faceplate_'+sd]; V=W0['co']; F=np.array(W0['faces']); D_=V-c; hh=D_@ax; u_,v_=D_@fw,D_@up; r_=np.hypot(u_,v_); RP=1.355 if K=='oakum' else 1.155; ok=(r_<RP)&(hh>-1.); T_=F[ok[F].all(1)]; n_=np.cross(V[T_[:,1]]-V[T_[:,0]],V[T_[:,2]]-V[T_[:,0]]); T_=T_[((n_@ax)>-.2*np.linalg.norm(n_,axis=1))|((r_[T_].max(1)<.8)&(hh[T_].min(1)>np.percentile(hh[ok&(r_<.8)],60)-.45))]
    import collections; par=np.arange(len(V))
    def root(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    key=np.unique(np.round(V,4),axis=0,return_inverse=True)[1].ravel(); first={}
    from scipy.spatial import cKDTree
    dome=np.where((r_<.95)&(hh>.6*np.percentile(hh[ok&(r_<.8)],90)))[0]; rep=np.arange(len(V))
    for a_,b_ in sorted(cKDTree(V[dome]).query_pairs(.02)): rep[dome[b_]]=min(rep[dome[b_]],rep[dome[a_]])
    key=key[rep] 
    for x in np.unique(T_): first.setdefault(key[x],x)
    wel=lambda x: first[key[x]]; T_=np.array([[wel(x) for x in t] for t in T_]); T_=T_[(T_[:,0]!=T_[:,1])&(T_[:,1]!=T_[:,2])&(T_[:,0]!=T_[:,2])]
    n_=np.cross(V[T_[:,1]]-V[T_[:,0]],V[T_[:,2]]-V[T_[:,0]]); T_=T_[(np.linalg.norm(n_,axis=1)>1e-6)&(((n_@ax)>0)|(r_[T_].max(1)>.7))]; T_=T_[np.unique(np.sort(T_,1),axis=0,return_index=True)[1]]      # the scan repeats some triangles, up to 32 times
    for _ in range(4):      # and leaves loose slivers lying over the dome
        E_=collections.Counter(tuple(sorted(e)) for t in T_.tolist() for e in((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))); op=np.array([sum(E_[tuple(sorted(e))]!=2 for e in((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))) for t in T_.tolist()]); T_=T_[(op<2)|(r_[T_].max(1)>.95)]
    for t in T_: par[root(t[0])]=root(t[1]); par[root(t[1])]=root(t[2])
    lab=np.array([root(t[0]) for t in T_]); T_=T_[lab==collections.Counter(lab).most_common(1)[0][0]]
    ids=np.unique(T_); re_=np.full(len(V),-1); re_[ids]=np.arange(len(ids)); T_=re_[T_]; X=V[ids]; u1,v1,h1=u_[ids],v_[ids],hh[ids]; r1=np.hypot(u1,v1); base_=np.median(h1[r1>RP*.93]); h1=h1-base_+hb+.035
    E_=collections.Counter(tuple(sorted(e)) for t in T_.tolist() for e in((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))); rim=sorted({x for e,k in E_.items() if k==1 for x in e if r1[x]>RP*.8}); k_=RP/np.maximum(r1[rim],1e-6); u1[rim]*=k_; v1[rim]*=k_; h1[rim]=hb+.0
    X=c+h1[:,None]*ax+u1[:,None]*fw+v1[:,None]*up; x0,y0,s0=PEARL[sd]; pu=lambda t: (x0+s0/2+u1[t]/RP*s0*.485,y0+s0/2-v1[t]/RP*s0*.485); m=Mesh(); m.add(X,T_.tolist(),[[pu(x) for x in t] for t in T_])
    rg=[e(RP/1.,hb+z) for z in(-.34,-.12,.012)]; n0=np.cross(rg[1][0]-rg[0][0],rg[0][1]-rg[0][0]); rg=rg if np.dot(n0,rg[0][0]-c-ax*hb)>0 else [x[::-1] for x in rg]; loft(m,rg,BRASS,seed=2,caps=False)
    print('W pearl',K,sd,len(T_),'triangles, ring radius %.2f, dome stands %.2f above it, off centre by %.2f %.2f'%(RP,np.percentile(h1[r1<.6],95)-hb,u1[h1>np.percentile(h1,97)].mean(),v1[h1>np.percentile(h1,97)].mean()))
    P['parts']['Anchor_'+sd]=m.part(pivot=c,pivot0=c)
# ---------- the strap
WAY={'oakum':[(1.36,164.35),(1.52,165.25),(1.70,166.05),(1.87,166.42),(2.05,166.36),(2.3,165.95),(2.7,165.15),(3.1416,164.75)],'nerys':[(1.15,154.0),(1.32,155.35),(1.50,156.75),(1.70,157.6),(1.88,157.75),(2.1,157.4),(2.6,156.2),(3.1416,155.6)]}[K]; W=1.22*sc
tl,tr=P['hinge']['L']['tp'],P['hinge']['R']['tp']; hz=P['hinge']['L']['hz']; w_=[(tl,hz)]+WAY+[(2*np.pi-t,z) for t,z in WAY[-2::-1]]+[(2*np.pi-tr,hz)]; w_=np.array(w_)
SK=np.maximum(G,0); fl=(-np.arange(len(TH)))%len(TH); half_=np.arange(len(TH))>=len(TH)//2; NE=np.where(half_[:,None],P['maps']['L']['bare'],P['maps']['R']['bare'][fl]); base=gaussian_filter(maximum_filter(NE,(3,1)),(2.2,1.6),mode=('wrap','nearest')); q_=np.r_[0,np.cumsum(np.hypot(np.diff(w_[:,0])*8.5,np.diff(w_[:,1])))]; cs=CubicSpline(q_,w_); fine=cs(np.linspace(0,q_[-1],1600)); 
def pt(t,z,r): return np.stack([r*np.sin(t),CY-r*np.cos(t),z],-1)
p=pt(fine[:,0],fine[:,1],look(base,fine[:,0],fine[:,1])); al=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; LEN=al[-1]; at=lambda s: (np.interp(s,al,fine[:,0]),np.interp(s,al,fine[:,1]))
def rawr(s,cr):
    t,z=at(s); t1,z1=at(s+.15); t0,z0=at(s-.15); r=look(base,t,z); d=np.stack([(t1-t0)*r,z1-z0],-1); d/=np.maximum(np.linalg.norm(d,axis=-1),1e-6)[...,None]; tt=t-d[...,1]*cr/r; zz=z+d[...,0]*cr; tw=(tt+np.pi)%(2*np.pi)-np.pi; return tt,zz,np.maximum(look(base,tt,zz),0),look(NE,tw,zz),look(TOPS,tw,zz)
sg=np.linspace(0,LEN,900); cg=np.linspace(-.5,.5,9); S2,C2=np.meshgrid(sg,cg,indexing='ij'); tt,zz,rb,rs,rt=rawr(S2,C2*W); RR=np.maximum(np.maximum(rb,rs+.02),np.where(rt>1,rt+.03,0)); 
for sd,d in(('L',sg),('R',LEN-sg)):      # under the ring the strap ends flush below the brass plate
    c,ax,up,fw,hb=FR[sd]; Q=pt(tt,zz,RR)-c; hh=Q@ax; want=hb-.40; near=d<1.6; RR[near]=np.maximum(RR[near],RR[near]+(want-hh[near])*.9*(1-sm((d[near]-1.05)/.5))[:,None])
RR=np.maximum(gaussian_filter(maximum_filter(RR,(7,1)),(9,1.0),mode='nearest'),np.maximum(rs+.02,0))
from scipy.interpolate import RegularGridInterpolator
RI=RegularGridInterpolator((sg,cg),RR,bounds_error=False,fill_value=None)
def on(s,cr,h):
    s,cr,h=np.broadcast_arrays(np.asarray(s,float),np.asarray(cr,float),np.asarray(h,float)); t,z,*_=rawr(s,cr); r=RI(np.stack([np.clip(s,0,LEN),np.clip(cr/W,-.5,.5)],-1)); return pt(t,z,r+h)
TK=.17*sc; ST={}
wf=lambda s: 1+.42*(sm((3.1*sc-s)/1.5)+sm((3.1*sc-(LEN-s))/1.5))
def strip(M,s0,s1,lift,row,point=False,name=''):
    n=int((s1-s0)/.11); s=np.linspace(s0,s1,n) if not callable(lift) or True else 0; w=np.full(n,W/2); 
    if point: e=np.clip((s1-s)/(.62*W),0,1); w=W/2*np.sqrt(np.clip(1-(1-e)**2.2,.02,1))
    e2=np.clip((s-s0)/.05,0,1); prof=[(-1.,.35),(-.985,.72),(-.95,.93),(-.88,1.),(-.6,1.03),(-.3,1.04),(0,1.04),(.3,1.04),(.6,1.03),(.88,1.),(.95,.93),(.985,.72),(1.,.35),(.98,.06),(.9,0),(.3,0),(-.3,0),(-.9,0),(-.98,.06)]
    L_=lift(s) if callable(lift) else np.full(n,lift); rg=np.stack([on(s,a*w*wf(s),L_+h*TK) for a,h in prof],1); g=np.r_[0,np.cumsum(np.linalg.norm(np.roll(rg,-1,1)-rg,axis=2)[n//3])]; g=np.where(np.arange(len(g))>13,g[13]+(g-g[13])*.35,g); ST[name]=dict(s0=s0,s1=s1,row=row,g=g,W=W,n=n); f=lambda i,j: (16+(s[min(i,n-1)]-s0)*PX*.95,row+8+g[j]*PX)
    loft(M,rg[:,::-1] if False else rg,DARK,uvs=f); return s
def orient(M):
    "each added shell outwards, by its signed volume"
    out=[];k=0;uvp=0; V=np.concatenate(M.v); lab=np.concatenate([np.full(len(v),i) for i,v in enumerate(M.v)]); F=M.f; vol=np.zeros(len(M.v)); cen=[v.mean(0) for v in M.v]
    for f in F:
        i=lab[f[0]]; p=V[list(f)]-cen[i]
        for a in range(1,len(f)-1): vol[i]+=np.dot(p[0],np.cross(p[a],p[a+1]))
    uv=[];o=0;nf=[]
    for f in F:
        u=M.uv[o:o+len(f)]; o+=len(f); fl=vol[lab[f[0]]]<0; nf.append(tuple(f[::-1]) if fl else f); uv+=u[::-1] if fl else u
    M.f,M.uv=nf,uv; return M
def stitch(M,s0,s1,cr0,lift,seed):
    for k,a in enumerate(np.arange(s0,s1,.36*sc)):
        s=np.array([a,a+.05,a+.13,a+.21,a+.26])*1.; cr=np.sign(cr0)*(abs(cr0)+W/2*(wf(a)-1)); h=np.array([-.01,.022,.03,.022,-.01])*sc; r=np.array([.010,.020,.022,.020,.010])*sc; L_=lift(s) if callable(lift) else lift; t=np.linspace(0,2*np.pi,7)[:-1]; c0=on(s,cr,L_+TK+h); u=on(s,cr,L_+TK+h+.1)-c0; u/=np.linalg.norm(u,axis=1)[:,None]; v=on(s,cr+.1,L_+TK+h)-c0; v-=(v*u).sum(1)[:,None]*u; v/=np.linalg.norm(v,axis=1)[:,None]; loft(M,np.stack([c0+r[:,None]*(np.cos(x)*u*.8+np.sin(x)*v) for x in t],1),THREAD,seed=k+seed)
def stud(M,s,cr,h,size,seed,washer=True):
    c0=on([s],cr,h)[0]; u=on([s],cr,h+.2)[0]-c0; u/=np.linalg.norm(u); a=on([s+.1],cr,h)[0]-c0; a-=u*np.dot(a,u); a/=np.linalg.norm(a); b=np.cross(u,a); t=np.linspace(0,2*np.pi,29)[:-1]; k=size*sc; pr=([(1.45,-.06),(1.45,.04),(1.38,.09),(1.22,.10),(1.08,.07)] if washer else [])+[(1.0,.04),(1.0,.16),(.94,.30),(.80,.44),(.58,.55),(.30,.62),(.04,.64)]; loft(M,[c0+u*z*k+r*k*(np.cos(t)[:,None]*a+np.sin(t)[:,None]*b) for r,z in pr],BRASS,seed=seed)
def bar(M,pts,rad,seed,closed=False,k=12,flat=1.):
    p=np.asarray(pts); T=np.roll(p,-1,0)-np.roll(p,1,0) if closed else np.gradient(p,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; o=np.stack([p[:,0],p[:,1]-CY,0*p[:,0]],1); o-=(o*T).sum(1)[:,None]*T; o/=np.linalg.norm(o,axis=1)[:,None]; b=np.cross(T,o); t=np.linspace(0,2*np.pi,k,endpoint=False); rad=np.broadcast_to(rad,len(p))[:,None]; loft(M,np.stack([p+rad*(np.cos(x)*o*flat+np.sin(x)*b) for x in t],1),BRASS,seed=seed,closed=closed)
mid=LEN/2; lay=TK+.03
liftB=lambda s: (lay+.005)*sm((mid+1.5-s)/1.1); m=Mesh()
strip(m,.35,mid-.1,0.,0,name='A'); strip(m,mid-4.2*sc,LEN-.35,liftB,420,name='B')
# the tail's own point: B is built from the right, so turn the profile round there
b_=m.v[-1]; nB=ST['B']['n']; r_=b_.reshape(nB,-1,3); sB=np.linspace(mid-4.2*sc,LEN-.35,nB); e=np.clip((sB-sB[0])/(.75*W),0,1); w=np.sqrt(np.clip(1-(1-e)**2.2,.015,1)); r_[:]=r_.mean(1)[:,None]*(1-w[:,None,None])+r_*w[:,None,None] if False else r_
mids=r_[:,[6]]; low=np.where(e[:,None,None]<1,1,0); r_[:]=np.where(low>0,mids+(r_-mids)*np.array([1.])*(w[:,None,None]),r_); m.v[-1]=r_.reshape(-1,3); ST['B']['taper']=w
e_=.13*sc
for cr in(-W/2+e_,W/2-e_): stitch(m,1.55,mid-.9,cr,0.,0); stitch(m,mid-4.2*sc+.95,LEN-1.55,cr,liftB,5)
P['parts']['Strap']=orient(m).part(bare=True)
m=Mesh(); hw=W/2+.13*sc; a=np.linspace(0,2*np.pi,64,endpoint=False); sq=lambda x: np.sign(x)*abs(x)**.28; bl=.62*sc
lv=lambda s: lay+TK*.5+0*s
bar(m,on(mid+bl*sq(np.cos(a)),hw*sq(np.sin(a)),lay+.10+.04*np.cos(a)*0),.085*sc,11,True,flat=.8)
bar(m,on(np.full(13,mid-.05),np.linspace(-hw,hw,13),lay-.02),.055*sc,12)
bar(m,on(np.linspace(mid-.05,mid-bl-.05,11),np.zeros(11),lay+TK+.05+.05*np.sin(np.linspace(0,np.pi,11))),np.linspace(.055,.035,11)*sc,13)
for k,s in enumerate((mid-2.0*sc,)):       # keeper: a flat leather loop round both layers
    a=np.linspace(0,2*np.pi,48,endpoint=False); cr=(W/2+.045)*sq(np.cos(a)); hh=(lay+TK)/2+((lay+TK)/2+.05)*sq(np.sin(a)); hh=np.maximum(hh,.0); ring=lambda s_,o: on(np.full(48,s_),cr*(1+o),hh+o*.6*(np.sin(a)>0)); rg=[ring(s-.19*sc,0),ring(s-.17*sc,.055),ring(s+.17*sc,.055),ring(s+.19*sc,0)]; loft(m,rg,DARK,seed=k,caps=False)
stud(m,mid-.62*sc-.35,0,-.02,.0001,30,False)
for s in(1.42*sc+.25,LEN-1.42*sc-.25): stud(m,s,0,TK,.155,int(s*7)%9)
for s in(2.35*sc+.25,LEN-2.35*sc-.25): stud(m,s,0,TK,.125,int(s*5)%9)
stud(m,mid+1.65*sc,0,TK,.10,4)
P['parts']['Buckle']=orient(m).part(bare=True)
ST['mid']=mid; ST['LEN']=LEN; ST['holes']=[mid-.62*sc-.35-k*.62*sc for k in range(-0,5)]; pickle.dump(dict(ST=ST,PX=PX,sc=sc,patch=dict(PEARL=PEARL,BRASS=BRASS,AMBER=AMBER,THREAD=THREAD,DARK=DARK)),open(f'kit_{K}.pkl','wb'))
V=P['parts']['Strap']['co']; t=np.arctan2(V[:,0],-(V[:,1]-CY)); gp=np.hypot(V[:,0],V[:,1]-CY)-look(SK,t,V[:,2]); print('W strap',K,'length %.1f'%LEN,'gap to head and hair: min %.3f median %.2f 95%% %.2f max %.2f'%(gp.min(),np.median(gp),np.percentile(gp,95),gp.max()),'| below 0.02 at (angle, height):',[(round(float(a),2),round(float(b),1),round(float(c),2)) for a,b,c in sorted(zip(t[gp<.02],V[gp<.02,2],gp[gp<.02]),key=lambda x:x[2])[:200:25]],(gp<.02).sum(),'of',len(gp))
for q in P['parts'].values(): q.setdefault('pivot',P['hinge']['L']['c']*[0,1,1]); q['faces']=[tuple(int(x) for x in f) for f in q['faces']]
pickle.dump(P,open(f'tide_{K}.pkl','wb')); g=f'gear_{K}.pkl'
import os
if os.path.exists(g): os.remove(g)      # the old strap (kept in old/)
