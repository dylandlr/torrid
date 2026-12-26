"""Blacktide rebuilt as clean plates on the fitted shape: a leather band pressed to the cheekbones and nose, three steel blades, a cheek blade with a grille behind its slit.
All five turn about the axis of the amber pearl and settle as one slim stack from the pearl, down in front of the ear, close under the lobe.  python blade.py oakum|nerys -> tide_K.pkl, grid_K.pkl"""
import sys,pickle,numpy as np
from scipy.ndimage import gaussian_filter,gaussian_filter1d,maximum_filter,distance_transform_edt
from scipy.interpolate import PchipInterpolator,CubicSpline
K=sys.argv[1]; P=pickle.load(open(f'/root/w/wear_{K}.pkl','rb')); G0,TH,ZZ,CY,Z0=[P[k] for k in('G','TH','ZZ','CY','Z0')]; KEYS=12; dth=np.radians(1.5); T0,T1,GAP=.10,.042,.015; RIN=.70
EAR={'oakum':dict(L=(1.70,2.12,159.75,166.2),R=(1.68,2.12,159.6,166.2)),'nerys':dict(L=(1.50,1.97,151.8,157.6),R=(1.50,1.92,151.8,157.2))}[K]
# outlines as (bearing, height), read off the unrolled mask and face
if K=='oakum': EDGE=dict(
 lea=[(1.33,164.95),(1.2,164.85),(1.1,164.52),(1.0,164.12),(.9,163.82),(.8,163.70),(.65,163.72),(.57,163.66),(.5,163.48),(.4,163.18),(.3,163.05),(.25,163.03),(.2,163.10),(.15,163.28),(.1,163.55),(.05,163.8),(0,163.95)],
 top=[(1.22,164.55),(1.12,164.33),(1.06,163.92),(1.02,163.55),(.97,163.16),(.80,162.70),(.65,162.30),(.50,161.95),(.35,161.56),(.25,161.31),(.17,161.31),(.12,161.47),(.06,161.80),(0,161.97)],
 sup=[(1.375,160.45),(1.2,159.96),(1.0,159.50),(.80,158.98),(.60,158.56),(.50,158.22),(.44,157.93),(.40,157.60),(.355,157.1),(.33,156.6),(.32,156.1),(.31,155.2),(.31,153.35)],
 slo=[(1.335,160.32),(1.2,159.68),(1.0,158.86),(.80,158.20),(.60,157.99),(.50,157.90),(.44,157.74),(.40,157.55),(.355,157.1),(.33,156.6),(.32,156.1),(.31,155.2),(.31,153.35)],
 s1=[(1.25,162.15),(1.12,161.75),(.98,161.35),(.80,160.85),(.60,160.25),(.38,159.45),(.18,158.75),(0,158.45)],
 s2=[(1.315,161.45),(1.22,160.95),(1.08,160.52),(.85,159.95),(.62,159.42),(.46,158.8),(.33,157.9),(.20,156.7),(.08,155.7),(0,155.4)],
 low=[(1.40,162.4),(1.425,161.6),(1.41,160.6),(1.37,159.75),(1.3,158.75),(1.2,157.75),(1.1,157.05),(1.0,156.6),(.80,155.55),(.60,154.6),(.40,153.7),(.31,153.35),(.2,153.03),(.1,152.86),(0,152.74)])
else: EDGE=dict(
 lea=[(1.11,154.0),(1.0,153.95),(.92,153.75),(.80,153.38),(.70,153.06),(.58,152.98),(.48,152.90),(.38,152.68),(.28,152.50),(.22,152.50),(.16,152.68),(.10,152.95),(.05,153.18),(0,153.32)],
 top=[(1.02,153.72),(.93,153.52),(.88,153.2),(.84,152.75),(.78,152.42),(.65,152.02),(.50,151.64),(.35,151.36),(.24,151.17),(.16,151.17),(.10,151.42),(.05,151.65),(0,151.78)],
 sup=[(1.135,150.28),(1.0,149.93),(.80,149.48),(.60,149.05),(.50,148.85),(.40,148.55),(.35,148.27),(.31,147.88),(.285,147.4),(.27,146.9),(.262,146.3),(.262,145.35)],
 slo=[(1.105,150.12),(1.0,149.58),(.90,149.05),(.80,148.78),(.70,148.55),(.60,148.38),(.50,148.33),(.42,148.33),(.35,148.17),(.31,147.84),(.285,147.4),(.27,146.9),(.262,146.3),(.262,145.35)],
 s1=[(1.05,151.6),(.95,151.25),(.84,150.98),(.70,150.65),(.52,150.2),(.33,149.55),(.16,149.0),(0,148.75)],
 s2=[(1.10,151.05),(1.03,150.7),(.92,150.40),(.72,149.98),(.54,149.52),(.40,149.02),(.29,148.3),(.18,147.4),(.07,146.75),(0,146.55)],
 low=[(1.17,151.9),(1.19,151.1),(1.165,150.3),(1.12,149.7),(1.0,148.75),(.85,147.6),(.70,146.8),(.50,145.95),(.40,145.6),(.262,145.35),(.15,145.0),(0,144.85)])
def noear(G,box):
    t,z=np.meshgrid(TH,ZZ,indexing='ij'); a0,a1,z0,z1=box; m=(abs((t-(a0+a1)/2)/((a1-a0)/2+.05))**3+abs((z-(z0+z1)/2)/((z1-z0)/2+.35))**3)<1; F=G.copy(); F[m]=G[~m&(abs(t-a0)<.2)].mean()
    for _ in range(900): F[m]=(.25*(np.roll(F,1,0)+np.roll(F,-1,0)+np.roll(F,1,1)+np.roll(F,-1,1)))[m]
    return F
def look(A,th,z):
    i=(th-TH[0])/dth; j=np.clip((z-Z0)/.25,0,len(ZZ)-1.001); a=np.floor(i).astype(int); b=np.floor(j).astype(int); u,v=i-a,j-b; a2=(a+1)%len(TH); a=a%len(TH)
    return (A[a,b]*(1-u)+A[a2,b]*u)*(1-v)+(A[a,b+1]*(1-u)+A[a2,b+1]*u)*v
def smooth(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def field(th,z,val):
    i=np.round((th-TH[0])/dth).astype(int)%len(TH); j=np.clip(np.round((z-Z0)/.25).astype(int),0,len(ZZ)-1); f=np.full(G0.shape,-1e9); np.maximum.at(f,(i,j),val); return np.where(f<-1e8,np.nan,f)
def fill(F): n=distance_transform_edt(np.isnan(F),return_distances=False,return_indices=True); return F[tuple(n)]
out={}; GRID={}; HINGE={}; low_all=9
for sd,sg in(('L',1),('R',-1)):
    q0=P['parts']['Faceplate_'+sd]; hy,hz=q0['pivot'][1:]; G=G0 if sg>0 else G0[(-np.arange(len(TH)))%len(TH)]; bare=np.maximum(noear(G,EAR[sd]),0); half=gaussian_filter(maximum_filter(bare,(3,3)),(2,2),mode=('wrap','nearest'))
    tp=np.arctan2(abs(q0['pivot'][0]),-(hy-CY)); c0=int(round((0-TH[0])/dth))
    dR=np.gradient(half,axis=0)/dth; run=np.sqrt(half**2+dR**2)*dth; run=np.cumsum((run+np.roll(run,1,0))/2,0); ip=(tp-TH[0])/dth; run-=(run[int(ip)]*(1-ip%1)+run[int(ip)+1]*(ip%1)); BG=np.arange(-18,18.01,.1); INV=np.stack([np.interp(BG,run[:,j],TH) for j in range(len(ZZ))],1)
    def roll(B,D):
        z=hz-D; i=np.clip((B+18)/.1,0,len(BG)-1.001); j=np.clip((z-Z0)/.25,0,len(ZZ)-1.001); a=i.astype(int); b=j.astype(int); u,v=i-a,j-b; return (INV[a,b]*(1-u)+INV[a+1,b]*u)*(1-v)+(INV[a,b+1]*(1-u)+INV[a+1,b+1]*u)*v,z
    def pol(t,z): B,D=look(run,t,z),hz-z; return np.hypot(B,D),np.degrees(np.arctan2(D,-B))
    def unpol(ro,ph): return roll(-ro*np.cos(np.radians(ph)),ro*np.sin(np.radians(ph)))
    # the steel's surface: the old mask's outside, smoothed on its own half so the centre stays a crisp ridge
    X=q0['co']*[sg,1,1.]; t_=np.arctan2(X[:,0],-(X[:,1]-CY)); F=fill(field(t_,X[:,2],np.hypot(X[:,0],X[:,1]-CY))); F[c0]=F[c0+1:c0+3].mean(0)
    n_=60; E=np.concatenate([2*F[c0][None]-F[c0+1:c0+n_+1][::-1],F[c0:c0+n_+40]]); E=gaussian_filter(E,(1.1,1.3),mode='nearest'); R0=F.copy(); R0[c0:c0+n_+40]=E[n_:]
    for k in range(1,n_): R0[c0-k]=R0[c0+k]
    tt,zz_=np.meshgrid(TH,ZZ,indexing='ij'); near=smooth((np.hypot((tt-tp)*look(half,np.array([tp]),np.array([hz]))[0],zz_-hz)-1.3)/1.6); far=smooth((tt-tp-.05)/.25); R0=R0*near+(half+.30)*(1-near); R0=np.maximum(R0*(1-far)+(half+.28)*far,gaussian_filter(np.maximum(half,bare),1)+.24)
    lea=gaussian_filter(maximum_filter(bare,(1,1)),(.8,.8),mode=('wrap','nearest')); lea=np.maximum(lea,bare)   # what the leather is pressed against
    RG=np.arange(.4,18,.02)
    def curve(pts):
        p=np.array(pts,float); s=np.r_[0,np.cumsum(np.hypot(np.diff(p[:,0])*8,np.diff(p[:,1])))]; c=PchipInterpolator(s,p)(np.linspace(0,s[-1],600)); r,f=pol(c[:,0],c[:,1]); f=np.unwrap(np.radians(f)); f=np.degrees(f); k=np.maximum.accumulate(r)<=r+1e-9; r,f=r[k],f[k]; i=r.argmin(); return gaussian_filter1d(np.interp(RG,r[i:],f[i:]),4),r.max()
    # the left leather laps over the right on the bridge of the nose, so no skin shows between the halves
    lap=lambda k,v: v+[(-.045,2*v[-1][1]-v[-1][1]+(v[-2][1]-v[-1][1])*.045/v[-2][0])] if sg>0 and k in('lea','top') else v
    C={k:curve(lap(k,v)) for k,v in EDGE.items()}; LEA,TOP,SUP,SLO,LOW=[C[k][0] for k in('lea','top','sup','slo','low')]; rh=C['sup'][1]
    # dyl: nothing may bulge under the eyes. The shell's upper edge is drawn in toward the cheek, fading out below it and at the ridge of the nose
    tq=np.array([p[0] for p in EDGE['top']])[::-1]; zq=np.array([p[1] for p in EDGE['top']])[::-1]; dn=np.interp(np.abs(tt),tq,zq)-zz_; at_=np.abs(tt); wt=smooth((at_-.03)/.17)*smooth((1.0-at_)/.25); pull=np.maximum(R0-np.maximum(lea,half)-.30,0); pull=gaussian_filter(pull*wt*smooth((dn+1.5)/1.),(5,3),mode='nearest')*wt*(1-smooth((dn-.1)/3.2))*float(__import__('os').environ.get('PULL','.15')); R0=np.maximum(R0-pull,np.minimum(R0,gaussian_filter(np.maximum(lea,half),1)+.2))
    join=smooth((RG-(rh-.25))/.25); SUPm=np.minimum(SUP,LOW); SUPm=SUPm*(1-join)+LOW*join; arm=LOW-np.degrees(.85/np.maximum(RG,.8)); SLm=np.minimum(SLO,LOW); ARM=np.minimum(SLm,np.where(RG<rh*.62,arm,1e9)); SPLIT=[TOP+(SUPm-TOP)*(f*(1-w)+w*np.clip((C[k][0]-TOP)/np.maximum(SUPm-TOP,1),.08,.92)) for k,f in(('s1',.31),('s2',.64)) for w in [smooth((RG-1.0)/.7)]]
    hair=0.                                      # half the width of the line between two blades
    dg=lambda w: np.degrees(w/np.maximum(RG,.5))
    BL=[('lea',LEA,TOP+dg(.45)),('m1',TOP,SPLIT[0]-dg(hair)),('m2',SPLIT[0]+dg(hair),SPLIT[1]-dg(hair)),('m3',SPLIT[1]+dg(hair),SUPm-dg(hair)),('ck',ARM+dg(hair),LOW)]
    a0,a1,z0,z1=EAR[sd]; eb=lambda t,z: look(run,np.array([t]),np.array([z]))[0]; zb_=z0+1.2; f_=eb(a0,zb_); k_=eb(a1-.1,zb_); low_=hz-z0
    # down in front of the ear, under the lobe, then along the jaw's edge to a point
    PATH=np.array([[.12,RIN],[f_*.42,low_*.56],[f_*.76,low_*.88],[f_+.08,low_+.72],[(f_+k_)/2-.22,low_+1.45],[(f_+k_)/2+.0,low_+2.15],[(f_+k_)/2+.12,low_+2.9]]); s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(PATH,axis=0),axis=1))]; s_/=s_[-1]; CP=CubicSpline(s_,PATH); WD=PchipInterpolator([0,.12,.35,.62,.85,1],[1.1,1.35,1.70,1.60,1.0,.14])
    def rest_at(q,a,i):
        c=CP(q); d=CP(q,1); d/=np.linalg.norm(d,axis=-1)[...,None]; n=np.stack([d[...,1],-d[...,0]],-1); ins=.045*(4-i); w=np.maximum(WD(q)-2*ins,.05); return c+n*((a-.5)*w)[...,None]   # inner blades a hair narrower, so only the outer one shows
    ed=np.array([0,.012,.035,.075,.13,.20,.30,.45]); st=[]; NA=13
    def make(i,name,lo,hi,kind):
        wmax=None; aa=np.linspace(0,1,41); rr=RG[RG>=RIN]; Lo,Hi=lo[RG>=RIN],hi[RG>=RIN]
        ends=[]
        for a in aa:
            if kind=='ck' or kind=='gr': ends.append(rh-.10); continue
            t,_=unpol(rr,Lo+(Hi-Lo)*a); tm=-.04 if kind=='lea' and sg>0 else .0016; k=np.argmax(t<tm); ends.append(rr[k] if (t<tm).any() else rr[-1])
        ends=np.array(ends); du=np.array([.40,.22,.12,.06,.028,.01,0]); r0=RIN if kind!='gr' else 2.75; nq=128
        def at(q,a,dend=0): e=np.interp(a,aa,ends); ro=r0+(e-r0)*q-dend; ph=np.interp(ro,rr,Lo)*(1-a)+np.interp(ro,rr,Hi)*a; return ro,ph
        Lmax=ends.max()-r0; qs=np.r_[np.linspace(0,1-.5/Lmax,nq),1-du/Lmax]; qs=np.unique(qs)
        Q=qs[:,None]; ro_,_=at(Q,np.full((1,1),.5)); W=np.radians(np.maximum(np.interp(ro_,rr,Hi)-np.interp(ro_,rr,Lo),.02))*ro_
        sc_=np.minimum(1,W/(2*ed[-1]+.25)); d=np.concatenate([ed*sc_/W,np.linspace(0,1,NA+2)[1:-1]*(1-2*ed[-1]*sc_/W)+ed[-1]*sc_/W,1-ed[::-1]*sc_/W],1)   # (nq, na)
        A_top=d; na=A_top.shape[1]; d0=A_top*W; d1=(1-A_top)*W; de=(1-Q)*Lmax*np.ones_like(d0)
        ro,ph=at(Q*np.ones_like(A_top),A_top); t,z=unpol(ro,ph)
        near=lambda x,r: np.where(x<r,1-np.sqrt(np.clip(1-(1-x/r)**2,0,1)),0)
        T=T0 if kind!='lea' else .12
        r=look(R0,t,z); skin=look(lea,t,z)
        if kind=='lea':
            tuck=np.degrees(0)+0; w=smooth((d0-.15)/np.maximum(W-.45-.15,.2))**2.6; under=smooth((.62-d1)/.35); on=np.maximum(skin,0)+.115; mid=on*(1-w)+np.maximum(r-.02,on)*w; r=mid-under*.13; r=np.maximum(r+.0*np.sin(np.pi*np.clip(d0/np.maximum(W-.45,.3),0,1)),skin+.105)
            r=gaussian_filter(r,(1.2,1.0),mode='nearest'); r=np.maximum(r,skin+.085); T=np.minimum(.12,np.maximum(r-skin-.012,.05)); T=T*(1-.45*smooth((.22-d0)/.22)); lp=smooth((.012-t)/.014)*(sg>0); r=r+.065*lp; T=T*(1-lp)+.05*lp
            if sg<0: u0=.08*smooth((.030-t)/.020); r=np.maximum(r-u0,np.minimum(r,skin+.035)); T=np.minimum(T,np.maximum(r-skin-.012,.03))      # the covered edge lies a little lower, or it pokes through the lap
        elif kind=='gr': r=np.maximum(r-.235,skin+.06); T=.03
        else:
            lip=lambda x,h,w: h*np.exp(-((x-.085)/w)**2)
            if kind=='m1': r=r+lip(d0,.025,.075)+.015*smooth(1-d0/.35)
            if kind=='m3': vis=smooth((ro-3.0)/.5)*smooth((rh-1.6-ro)/1.2); r=r+lip(d1,.02,.07)*vis
            if kind=='ck': gapd=np.radians(np.interp(ro,RG,SLm-ARM))*ro; vis=smooth(1-gapd/.2)*smooth((rh-1.6-ro)/1.2)*smooth((ro-3.)/.5); r=r+lip(d0,.02,.07)*vis-.09*smooth((gapd-d0+.15)/.2)*smooth(gapd/.12)
            r=r+.010*np.exp(-((de-.07)/.06)**2)*(kind!='ck')   # the ridge along the centre
            r=np.maximum(r,skin+.13)
            T=np.minimum(T0,r-skin-.02)
        rim=.05; T=np.broadcast_to(np.asarray(T,float),r.shape); soft0,soft1=(0 if kind in('m2','m3') else 1 if kind!='ck' else smooth((ro-3.2)/.4)*smooth((9.6 if K=='oakum' else 7.4)-ro)),(0 if kind in('m1','m2') else 1 if kind!='m3' else smooth((ro-3.2)/.4)*smooth((9.6 if K=='oakum' else 7.4)-ro)); drop=np.maximum.reduce([near(d0,rim)*soft0,near(d1,rim)*soft1,near(de,rim)*(kind not in('ck','gr'))])*np.minimum(T*.55,.055)
        rt=r-drop; rb=r-T+drop*.5
        und=np.arange(na)[::-1][::2] if na%2 else np.r_[np.arange(na)[::-1][::2],0]; und=np.unique(und)[::-1]
        I=np.r_[np.arange(na),und]; top=np.r_[np.ones(na),np.zeros(len(und))].astype(bool)
        g=dict(name=name,kind=kind,ro=ro[:,I],ph=ph[:,I],a=A_top[:,I],q=(Q*np.ones_like(ro))[:,I],t0=t[:,I],z0=z[:,I],r0=np.where(top,rt[:,I],rb[:,I]),top=top,d0=d0[:,I],d1=d1[:,I],de=de[:,I],W=W,i=i,rs=r[:,I],dp=np.where(top,drop[:,I],(T-drop*.5)[:,I]),Tm=T[:,I]); g['c']=np.nan; return g
    for i,(k,lo,hi) in enumerate(BL): st.append(make(i,f'Plate_{sd}_{i+1}',lo,hi,k))
    gr=make(4,f'Plate_{sd}_5',SUPm-dg(.55),np.minimum(SLm+dg(.30),LOW-dg(.05)),'gr'); order=[gr]+st
    mid=lambda g: g['ph'][g['ro']>3.2].mean(); cs=[mid(g) for g in st]; restp=[]
    for g in order:
        i=g['i']; a=g['a'] if g['kind']!='gr' else .25+.5*g['a']; q=g['q'] if g['kind']!='gr' else .25+.55*g['q']; c1=rest_at(q,a,i if g['kind']!='gr' else 0); g['r1']=np.maximum(np.hypot(c1[...,0],c1[...,1]),.35); p1=np.degrees(np.arctan2(c1[...,1],-c1[...,0])); g['p1']=np.where(p1<-60,p1+360,p1); g['c']=cs[i]
    END=np.median(np.concatenate([g['p1'][(g['q']>.25)&(g['q']<.6)] for g in st])); lay={id(g):n for n,g in enumerate(order)}; pk=1.0
    for g in order: g['keys']=[]
    ck=st[4]; rr_=RG[RG>=RIN]; ckend=ck['ro'].max(); c4=ck['ph'].shape and cs[4]
    def cheek(q,a,gg,m):
        ro=RIN+(ckend-RIN)*q; lo,hi=np.interp(ro,RG,ARM+dg(hair)),np.interp(ro,RG,LOW); ph=lo+(hi-lo)*a; pc=(lo+hi)/2; X=rest_at(q,a,4); r1=np.maximum(np.hypot(X[...,0],X[...,1]),.35); fold=lambda X: (lambda p: np.where(p<-60,p+360,p))(np.degrees(np.arctan2(X[...,1],-X[...,0]))); p1=fold(X); p1c=fold(rest_at(q,.5+0*a,4)); cu=smooth((gg-.45)/.55); nw=smooth(m*1.5)
        return ro+(r1-ro)*smooth(m*1.1), pc+(END-c4)*m+((p1c-END)-(pc-c4))*cu+(ph-pc)*(1-nw)+(p1-p1c)*nw
    VK=4 if K=='oakum' else 3; V1=1.3 if K=='oakum' else 1.1; m1_=st[1]; zseam=st[3]['z0'][-1].max(); zlow=st[3]['z0'][-1].min(); ZT={}
    for n in(VK,VK+1): gg=n/KEYS; mc_=np.clip((cs[0]+(END-cs[0])*gg-cs[4])/(END-cs[4]),0,1); mc_*=smooth(mc_*5+.35); m_=np.clip((cs[0]+(END-cs[0])*gg-cs[1])/(cs[4]-cs[1]),0,1); ro_,ph_=cheek(m1_['q']*.895,.135+.73*m1_['a'],gg,mc_); ZT[n]=unpol(m1_['ro']+(ro_-m1_['ro'])*smooth(m_),m1_['ph']+(ph_-m1_['ph'])*m_)[1][-1].max()
    low=9; u4=np.clip(.22+.40*gr['a'],0,1)
    for n in range(0,KEYS+1):
        gg=n/KEYS; floor=None; sweep=cs[0]+(END-cs[0])*gg
        for g in order:
            i=g['i']; own=g['kind']=='ck'; mc=np.clip((sweep-cs[4])/(END-cs[4]),0,1); mc=1. if n==KEYS else mc*smooth(mc*5+.35)
            # the cheek blade turns to its place round the ear; the others turn until they lie inside it, then ride along
            m=mc if own else smooth((gg-.25)/.2) if g['kind']=='gr' else np.clip((sweep-cs[i])/(cs[4]-cs[i]),0,1); m=1. if n==KEYS else m
            if n==0: g['pos0']=np.stack([g['r0']*np.sin(g['t0']),CY-g['r0']*np.cos(g['t0']),g['z0']],-1)
            if own: ro,ph=cheek(g['q'],g['a'],gg,mc)
            else:
                q2,a2=(.25+.5*g['q'],.3+.4*g['a']) if g['kind']=='gr' else (g['q']*(.955-.02*(4-i)),.045*(4-i)+(1-.09*(4-i))*g['a']); ro,ph=cheek(q2,a2,gg,mc); ro=g['ro']+(ro-g['ro'])*smooth(m); ph=g['ph']+(ph-g['ph'])*m
            t,z=unpol(ro,ph)
            # the leather goes straight down behind the shell first and only then swings away, so the halves never part over the nose
            hold=(1-smooth((m-.33)/.2)) if g['kind']=='lea' and n else 0.; t=t+(g['t0']-t)*hold*smooth((g['q']-.3)/.4); lap_=.065*smooth((.012-g['t0'])/.014)*hold*(sg>0)
            # all blades of a half end on one line: shut on the seam until the leather is down, then a V that opens from the top
            if g['kind'] not in('gr','ck') and 0<n<=VK+1:
                rc=look(R0,0*z,z)
                x=np.zeros_like(z) if n<VK or (n==VK and g['kind']=='m3') else V1*np.clip((z-zseam)/(ZT[n]-zseam),0,1.2) if n==VK else .9+1.0*np.clip((z-zlow)/(ZT[n]-zlow),0,1.2)
                tt_=np.arcsin(np.clip(x/rc,0,.6))+(g['t0'][-1:]*(1 if n<VK else 0)); t=t+(tt_[-1:]-t[-1:])*smooth((g['q']-.4)/.6)
            e=smooth((mc-.15)/.8); f=smooth(m*7); L=lay[id(g)]
            Tn=g['Tm']*(1-f)+T1*f; frac=np.where(g['top'],np.clip(g['dp']/np.maximum(g['Tm'],1e-3),0,1),np.clip(g['dp']/np.maximum(g['Tm'],1e-3),0,1))*Tn
            lift=(g['rs']-look(R0,g['t0'],g['z0']))*(1-e)
            sink=(T0-T1+.02+(5-L)*(T1+.018))*f if n and L<5 else 0; sink=sink*(1-e)
            on=look(R0,t,z)*(1-e)+(look(half,t,z)+.03+L*(T1+GAP)+T1)*e; r=on+lift-sink*(g['kind']!='gr')*(1 if g['kind']!='lea' else 0)
            if g['kind'] in('lea','gr'): sk0=look(half,g['t0'],g['z0']); u_=smooth(m*7) if g['kind']=='lea' else smooth(gg*6); r=(look(half,t,z)+(g['rs']-sk0)*(1-u_)+(.03+L*(T1+GAP)+T1)*u_*(g['kind']!='gr')+.045*u_*(g['kind']=='gr')); r=np.where(m>0,np.minimum(r,np.maximum(look(R0,t,z)-sink*(1-e),look(half,t,z)+.09)),r)
            if n==0: r=g['rs']; g['keys'].append(g['pos0']); r_s=r
            else:
                skin=np.maximum(look(half,t,z)*.6+look(bare,t,z)*.4,look(bare,t,z)); r_s=np.maximum(r,skin+.03+Tn)+lap_
                if g['kind']=='lea':      # behind the shell it stays behind the shell, squeezed thin where the nose leaves no room
                    beh=smooth((np.interp(np.abs(t),tq,zq)-z+.05)/.12)*(1-smooth((m-.6)/.2)); cap=np.maximum(look(R0,t,z)-.05,look(bare,t,z)+.02); r_s=r_s-beh*np.maximum(r_s-cap,0); Tn=np.minimum(Tn,np.where(beh>.01,np.maximum(r_s-look(bare,t,z)-.012,.008),9)); frac=np.minimum(frac,Tn)
                if floor is not None: need=np.clip(look(floor,t,z)+GAP+Tn-r_s,0,.6); need=gaussian_filter(maximum_filter(need,(9,11),mode=('nearest','wrap')),(5,5),mode=('nearest','wrap')); r_s=r_s+need
                rr=r_s-frac; rr=np.maximum(rr,look(bare,t,z)+.015); low=min(low,(rr-look(bare,t,z)).min()); g['keys'].append(np.stack([rr*np.sin(t),CY-rr*np.cos(t),z],-1))
            tf=field(t,z,r_s); nr=distance_transform_edt(np.isnan(tf)); tf=np.where(nr<=1.5,fill(tf),0); floor=(floor if m<=0 or g['kind']=='gr' else tf if floor is None else np.maximum(floor,tf))
    # the game goes from key to key in straight lines: keep those lines out of the skin too
    pq=lambda x: (np.arctan2(x[...,0],-(x[...,1]-CY)),np.hypot(x[...,0],x[...,1]-CY))
    for g in order:
        for _ in range(6):
            worst=0
            for n in range(KEYS):
                A,B=g['keys'][n],g['keys'][n+1]; nd=0
                for w in(.25,.5,.75): X=A*(1-w)+B*w; t,r=pq(X); dd=np.clip(look(bare,t,X[...,2])+.02-r,0,None); nd=np.maximum(nd,dd*(1-smooth((np.interp(np.abs(t),tq,zq)-X[...,2]-(.25 if K=='nerys' else .10))/.25)) if g['kind']=='lea' and n<=(1 if K=='nerys' else 0) else dd)      # what the shell covers may dip into the nose for a moment
                worst=max(worst,nd.max()); 
                if nd.max()<.004: continue
                nd=gaussian_filter(maximum_filter(nd,(7,9),mode=('nearest','wrap')),(3,3),mode=('nearest','wrap'))*1.15
                for m in(n,n+1):
                    if m in(0,KEYS): continue
                    X=g['keys'][m]; t,r=pq(X); g['keys'][m]=X+nd[...,None]*np.stack([np.sin(t),-np.cos(t),0*t],-1)
            if worst<.004: break
        if g['kind']=='lea':      # and the mending may not push the leather out through the shell
            for n in(1,2):
                X=g['keys'][n]; t,r=pq(X); m_=np.clip((cs[0]+(END-cs[0])*n/KEYS-cs[1])/(cs[4]-cs[1]),0,1); dp=np.interp(np.abs(t),tq,zq)-X[...,2]; fl=np.where(dp<.3,look(bare,t,X[...,2])+.012,0) if K=='nerys' else 0; over=np.maximum(r-np.maximum(look(R0,t,X[...,2])-.05,fl),0)*smooth((np.interp(np.abs(t),tq,zq)-X[...,2])/.12)*(1-smooth((m_-.05)/.2)); g['keys'][n]=X-over[...,None]*np.stack([np.sin(t),-np.cos(t),0*t],-1)
        g['worst']=worst
    # while it hides, the leather also stays under the moving blades themselves, the lap past the middle included
    lea_=st[0]
    for n in range(1,VK):
        X=np.concatenate([g['keys'][n][:,g['top']].reshape(-1,3) for g in st[1:4]]); t,r=pq(X); fd=field(t,X[:,2],r); nr=distance_transform_edt(np.isnan(fd)); fd=np.where(nr<=1.5,fill(fd),9e3); m1x=st[1]['keys'][n][:,st[1]['top']][:,0]; tE,_=pq(m1x); o_=np.argsort(tE); zE=np.interp
        X=lea_['keys'][n]; t,r=pq(X); at=np.maximum(np.abs(t),.004); dep=zE(at,tE[o_],m1x[o_,2])-X[...,2]; cp=look(fd,at,X[...,2]); cp=np.where(cp>99,1e3,cp); ov=np.maximum(r-(cp-T1-.03),0)*smooth((dep+.02)/.10); ov=np.where(cp>99,0,ov); print('W',K,sd,'key',n,'leather lowered under the blades by at most %.3f cm, %d points'%(ov.max(),(ov>.002).sum()))
        lea_['keys'][n]=X-ov[...,None]*np.stack([np.sin(t),-np.cos(t),0*t],-1)
    print('W',K,sd,'deepest the straight lines between keys reach into skin (cm):',[round(float(g['worst']),3) for g in order])
    S_=np.array([sg,1,1.])
    def mesh(g):
        nq,nl=g['ro'].shape; na=int(g['top'].sum()); idx=lambda a,b: a*nl+b%nl; F=[];C=[]
        for a in range(nq-1):
            for b in range(nl): F.append((idx(a,b),idx(a,b+1),idx(a+1,b+1),idx(a+1,b))); C.append(((a,b),(a,b+1),(a+1,b+1),(a+1,b)))
        for row,fl in((0,False),(nq-1,True)):
            for b in range((nl-1)//2):
                f=[(row,b),(row,nl-1-b),(row,nl-2-b),(row,b+1)]; f=f if not fl else f[::-1]
                if f[1]==f[2]: continue
                F.append(tuple(idx(*x) for x in f)); C.append(tuple(f))
        return np.array(F),np.array(C)
    # hinge: axis square to the skin at the pearl
    e_=.6; pt=lambda t,z: np.array([look(half,np.array([t]),np.array([z]))[0]*np.sin(t),CY-look(half,np.array([t]),np.array([z]))[0]*np.cos(t),z]); ax=np.cross(pt(tp+.09,hz)-pt(tp-.09,hz),pt(tp,hz+e_)-pt(tp,hz-e_)); ax/=np.linalg.norm(ax); ax*=np.sign(ax[0]); HINGE[sd]=dict(c=(pt(tp,hz)+0)*S_,ax=ax*S_,spin=np.radians(END-cs[0]),tp=tp,hz=hz)
    piv=HINGE[sd]['c']
    for g in order:
        F,C=mesh(g); g['F'],g['C']=F,C
    for i,g in enumerate(st):
        gs=[g]+([gr] if i==4 else []); co=[];ks=[[] for _ in range(KEYS)];FF=[];CC=[];o=0
        for h in gs:
            co.append(h['pos0'].reshape(-1,3)); [ks[n].append(h['keys'][n+1].reshape(-1,3)) for n in range(KEYS)]; FF.append(h['F']+o); o+=len(co[-1])
        nl=g['ro'].shape[1]; na=int(g['top'].sum()); nq=g['ro'].shape[0]; sh=[(a*nl+b,(a+1)*nl+b) for a in range(nq-1) for b in((0,) if g['kind'] in('m3','ck') else (na-1,) if g['kind']=='m1' else (0,na-1) if g['kind']=='m2' else ())]+([(a*nl+na-1,(a+1)*nl+na-1) for a in range(nq-1)] if g['kind']=='m3' else [])
        out[g['name']]=dict(sharp=np.array(sh,int).reshape(-1,2),co=np.concatenate(co)*S_,faces=np.concatenate(FF),keys={f'Slide_{n+1:02d}':np.concatenate(ks[n])*S_ for n in range(KEYS)},pivot=piv,pivot0=piv,sg=sg)
    GRID[sd]=[{k:g[k] for k in('name','kind','pos0','top','d0','d1','de','q','a','F','C','ro','ph','Tm')} for g in order]
    cl=np.concatenate([g['pos0'].reshape(-1,3) for g in st]); op=np.concatenate([g['keys'][-1].reshape(-1,3) for g in st]); gp=lambda x: np.hypot(x[:,0],x[:,1]-CY)-look(bare,np.arctan2(x[:,0],-(x[:,1]-CY)),x[:,2])
    l=st[0]; lt=l['pos0'][:,l['top']]; lg=gp(l['pos0'][:,-1]); print('W',K,sd,'edges end',[f'{g["ro"].max():.1f}' for g in st],'centres',np.round(cs),'END %.0f'%END,'| closed min gap %.3f'%gp(cl).min(),'| leather edge outer face to skin mean %.2f max %.2f'%(gp(l['pos0'][:,2]).mean(),gp(l['pos0'][:,2]).max()),'| open outer face mean %.2f max %.2f, closest over slide %.3f'%(gp(op).mean(),gp(op).max(),low),'faces',[len(g['F']) for g in order]); low_all=min(low_all,low)
    
    if P.get('collar') is not None:
        CO=P['collar'] if sg>0 else P['collar'][(-np.arange(len(TH)))%len(TH)]; room=[]
        for n in range(KEYS+1): x=np.concatenate([g['keys'][n].reshape(-1,3) for g in st]); t=np.arctan2(x[:,0],-(x[:,1]-CY)); i=np.round((t-TH[0])/dth).astype(int)%len(TH); j=np.clip(np.round((x[:,2]-Z0)/.25).astype(int),0,len(ZZ)-1); room.append(round(float((CO[i,j]-np.hypot(x[:,0],x[:,1]-CY)).min()),2))
        print('W',K,sd,'room to the inside of the collar, key by key (cm):',room)
    P.setdefault('maps',{})[sd]=dict(bare=bare,half=half,R0=R0,tp=tp,hz=hz)
fr={}
for k,L in P['frames'].items():
    n=len(L); x=np.linspace(0,1,n)
    if k=='Retract': a=smooth((x-.10)/.82)
    elif k=='Deploy': a=smooth((x-.08)/.84)[::-1]
    else: a=np.array([np.arccos(np.clip((np.trace(D['Faceplate_L'][:3,:3])-1)/2,-1,1)) for D,_ in L]); a=np.clip(a/a.max(),0,1)
    fr[k]=[]
    for v in a:
        w=[max(0.,1-abs(v*KEYS-j)) for j in range(1,KEYS+1)]; D={}
        for sd,h in HINGE.items():
            an=h['spin']*v*(1 if sd=='L' else -1); ax,c=h['ax'],h['c']; ax=ax if sd=='L' else ax; kx=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); Rm=np.eye(3)+np.sin(an)*kx+(1-np.cos(an))*kx@kx; X=np.eye(4); X[:3,:3]=Rm; X[:3,3]=c-Rm@c; D['Temple_'+sd]=X
        fr[k].append((D,{n_:w for n_ in out}))
P['parts']=out; P['frames']=fr; P['hinge']=HINGE; pickle.dump(P,open(f'/root/w/tide_{K}.pkl','wb')); pickle.dump(GRID,open(f'/root/w/grid_{K}.pkl','wb'))
