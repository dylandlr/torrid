"""What holds each mask on: strap, buckle, rivets, and for Escapement a leather cushion against the face. python gear.py oakum|nerys|esc"""
import sys,pickle,numpy as np
from scipy.ndimage import gaussian_filter,maximum_filter,distance_transform_edt
from scipy.spatial import ConvexHull
K=sys.argv[1]; P=pickle.load(open('/root/w/'+('wear' if K=='esc' else 'tide')+f'_{K}.pkl','rb')); G,TH,ZZ,CY,Z0=[P[k] for k in('G','TH','ZZ','CY','Z0')]; dth=np.radians(1.5); B={}
def look(A,th,z):
    i=(th-TH[0])/dth; j=np.clip((z-Z0)/.25,0,len(ZZ)-1.001); a=np.floor(i).astype(int); b=np.floor(j).astype(int); u,v=i-a,j-b; a2=(a+1)%len(TH); a=a%len(TH); return (A[a,b]*(1-u)+A[a2,b]*u)*(1-v)+(A[a,b+1]*(1-u)+A[a2,b+1]*u)*v
def sm(x): x=np.clip(x,0,1); return x*x*(3-2*x)
class Mesh:
    def __init__(s): s.v=[];s.f=[];s.m=[];s.k=0
    def add(s,v,f,m): s.v.append(np.asarray(v,float)); s.f+=[tuple(int(i)+s.k for i in t) for t in f]; s.m+=[m]*len(f); s.k+=len(v)
    def part(s,**k): return dict(co=np.concatenate(s.v),faces=s.f,slot=s.m,**k)
def tube(M_,rings,mat,closed=False):
    n,k=rings.shape[:2]; f=[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k) for i in range(n if closed else n-1) for j in range(k)]
    if not closed: f+=[tuple(range(k)),tuple(range((n-1)*k,n*k))[::-1]]
    M_.add(rings.reshape(-1,3),f,mat)
def start(sd):
    if K=='esc': c=P['parts'][sd+'_Temple_Carrier']['co']; b=c[c[:,1]>c[:,1].max()-.9]; return np.r_[b[:,:2].mean(0),(b[:,2].min()+b[:,2].max())/2],np.ptp(b[:,2])
    p=P['parts']['Temple_'+sd]['pivot']; return p+np.array([0,1.15,.55]),1.5
eL,hL=start('L'); eR,hR=start('R'); (eL,hL),(eR,hR)=((eL,hL),(eR,hR)) if eL[0]>0 else ((eR,hR),(eL,hL)); bear=lambda p: np.arctan2(p[0],-(p[1]-CY)); tL,tR=bear(eL),bear(eR)%(2*np.pi)
top={'oakum':167.4,'nerys':158.3,'esc':158.1}[K]; back={'oakum':166.2,'nerys':156.6,'esc':156.4}[K]; W1={'oakum':1.35,'nerys':1.15,'esc':.8}[K]
n=220; t=np.linspace(tL,tR,n); d=np.minimum(t-t[0],t[-1]-t); zz=np.where(t<np.pi,eL[2],eR[2]); zz=zz+(top-zz)*sm(.12+.88*d/np.radians(33)); zz=zz+(back-top)*sm((d-np.radians(38))/np.radians(45)); w=np.where(t<np.pi,min(hL,1.7),min(hR,1.7)); w=w+(W1-w)*sm(d/np.radians(22)); zz=gaussian_filter(zz,3,mode='nearest')
# a pulled strap runs straight across hollows: take the convex outline of the hair under it
S=gaussian_filter(np.maximum(maximum_filter(G,(3,3)),0),(1.5,1),mode=('wrap','nearest')); R=np.stack([np.max([look(S,t,zz+w*k+e) for e in(-.15,0,.15)],0) for k in(-.5,-.25,0,.25,.5)],1); r0=R.max(1)
q=np.stack([r0*np.sin(t),-r0*np.cos(t)],1); hv=ConvexHull(np.r_[q,[[0,0]]]).vertices; hv=np.sort(hv[hv<n]); rh=1/np.interp(t,t[hv],1/r0[hv]); rh=np.maximum(rh,r0); tilt=R-r0[:,None]; tilt=gaussian_filter(np.clip(tilt,-.35,0),(6,1),mode='nearest'); rh=gaussian_filter(rh,2.5,mode='nearest')
for e,i in((eL,0),(eR,-1)):  # leave the tab at the tab's own distance
    re=np.hypot(e[0],e[1]-CY); a=1-sm(abs(np.arange(n)-(i%n))/16); rh=rh*(1-a)+np.maximum(re-.02,rh)*a if K!='esc' else rh*(1-a)+(re-.05)*a
def on(i,s,h):
    "point on the strap: i along, s across -.5..+.5, h above its inner face"
    i=np.asarray(i,float); T=np.interp(i,np.arange(n),t); Z=np.interp(i,np.arange(n),zz)+s*np.interp(i,np.arange(n),w); ra=np.interp(i,np.arange(n),rh)+np.array([np.interp(x,np.linspace(-.5,.5,5),[np.interp(x2,np.arange(n),tilt[:,c]) for c in range(5)]) for x,x2 in zip(np.broadcast_to(s,i.shape),i)])+.06+h; return np.stack([ra*np.sin(T),CY-ra*np.cos(T),Z],-1)
TK=.2; m=Mesh(); prof=[(-.5,.05),(-.47,TK-.04),(-.42,TK),(-.2,TK+.015),(.0,TK+.02),(.2,TK+.015),(.42,TK),(.47,TK-.04),(.5,.05),(.45,0),(0,0),(-.45,0)]
I=np.arange(n); tube(m,np.stack([on(I,np.full(n,a),h) for a,h in prof],1)[:, ::-1],'Strap leather')
L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(on(I,np.zeros(n),0),axis=0),axis=1))]
for s in(-.36,.36):   # stitching
    for a in np.arange(.5,L[-1]-.5,.42):
        i0,i1=np.interp([a,a+.25],L,I); c=np.array([[i0,s-.018/1],[i0,s+.018],[i1,s+.018],[i1,s-.018]]); lo=on(c[:,0],c[:,1],TK-.02); hi=on(c[:,0]*.86+c[:,0].mean()*.14,c[:,1],TK+.045); m.add(np.r_[lo,hi],[(4,5,6,7)[::-1],(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'Strap thread')
strap=m; b=Mesh(); mid=(n-1)/2; per=(n-1)/L[-1]
def ringpath(pts,rad,mat,closed=True,k=8):
    pts=np.asarray(pts); T=np.roll(pts,-1,0)-np.roll(pts,1,0) if closed else np.gradient(pts,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; out=np.stack([pts[:,0],pts[:,1]-CY,0*pts[:,0]],1); out/=np.linalg.norm(out,axis=1)[:,None]; A=np.cross(T,out); A/=np.linalg.norm(A,axis=1)[:,None]; Bn=np.cross(A,T); an=np.linspace(0,2*np.pi,k,endpoint=False); tube(b,np.stack([pts+rad*(np.cos(x)*A+np.sin(x)*Bn) for x in an],1),mat,closed)
hw=.5+.16/W1; bl=.95*per; a=np.linspace(0,2*np.pi,48,endpoint=False); sq=lambda x: np.sign(x)*abs(x)**.35
ringpath(on(mid+bl*sq(np.cos(a)),hw*sq(np.sin(a)),TK+.06),.115,'Strap brass'); 
for o_ in(-.0,): ringpath(on(np.full(9,mid+o_*per),np.linspace(-hw,hw,9),TK+.10),.085,'Strap brass',False)
ringpath(on(np.linspace(mid,mid+1.0*per,7),np.zeros(7),TK+.19),.05,'Strap brass',False)
for i in np.r_[.55*per,(n-1)-.55*per]:   # rivets where strap meets mask
    for s in (0,):
        c=on([i],s,TK)[0]; o=np.array([c[0],c[1]-CY,0]); o/=np.linalg.norm(o); x=np.cross([0,0,1],o); an=np.linspace(0,2*np.pi,14,endpoint=False); rg=np.stack([c+o*h+rr*(np.cos(an)[:,None]*x+np.sin(an)[:,None]*np.array([0,0,1.])) for rr,h in((.27,-.05),(.27,.03),(.23,.08),(.14,.13),(.03,.15))]); tube(b,rg,'Strap brass')
B['Strap']=strap.part(bare=True); B['Buckle']=b.part(bare=True)
g=np.concatenate([on(I,np.full(n,s),0) for s in(-.5,0,.5)]); tt=np.arctan2(g[:,0],-(g[:,1]-CY)); gg=np.hypot(g[:,0],g[:,1]-CY)-look(G,tt,g[:,2]); print('W strap',K,'length %.1f cm, gap to head min %.2f median %.2f max %.2f'%(L[-1],gg.min(),np.median(gg),gg.max()),'ends z',eL[2].round(1),eR[2].round(1))
if K=='esc':
    # leather cushion: fills the space between the frame and her skin
    def fld(t,z,v,mx):
        F=np.full(G.shape,-1e9 if mx else 1e9); i=np.round((t-TH[0])/dth).astype(int)%len(TH); j=np.clip(np.round((z-Z0)/.25).astype(int),0,len(ZZ)-1); (np.maximum if mx else np.minimum).at(F,(i,j),v); F[abs(F)>1e8]=np.nan; nn=distance_transform_edt(np.isnan(F),return_distances=False,return_indices=True); return gaussian_filter(F[tuple(nn)],.8)
    fr=[(sd,part,P['parts'][sd+part]) for sd in('L','R') for part in('_Orbital_Frame','_Temple_Carrier')]
    c=np.concatenate([q['co'] for *_,q in fr]); t_,r_=np.arctan2(c[:,0],-(c[:,1]-CY)),np.hypot(c[:,0],c[:,1]-CY); hi,lo=fld(t_,c[:,2],r_,True),fld(t_,c[:,2],r_,False); sk=gaussian_filter(np.maximum(G,0),1.0)
    for sd,part,q in fr:
        c=q['co']; t_,r_=np.arctan2(c[:,0],-(c[:,1]-CY)),np.hypot(c[:,0],c[:,1]-CY); z=c[:,2]; H,Lo,s0=look(hi,t_,z),look(lo,t_,z),np.maximum(look(sk,t_,z),look(G,t_,z)); fq=np.clip((r_-Lo)/np.maximum(H-Lo,.05),0,1); out=np.maximum(Lo+.04,s0+.03); r2=s0-.02+fq*(out-s0+.02); f=[tuple(x) for x in q['faces']]; B[sd+part.replace('_Orbital_Frame','_Cushion').replace('_Temple_Carrier','_Arm_Cushion')]=dict(co=np.stack([r2*np.sin(t_),CY-r2*np.cos(t_),z],1),faces=f,slot=['Pad']*len(f)); print('W cushion',sd,part,'thickness median %.2f max %.2f'%(np.median(out-s0),np.max(out-s0)))
pickle.dump(dict(parts=B),open(f'/root/w/gear_{K}.pkl','wb'))
