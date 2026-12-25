"""Fit the closed fist of ViewHands::Fist on the skin of the first-person hands.

    python fit_fist.py skin.npz meta.json fist.json      (needs numpy and scipy, about 50 s)

skin.npz holds the right hand in its bind pose, palm up, fingers along Y, in cm: co and no (vertices and normals), W (weights),
names (their bones). meta.json holds how the resting clip moves each palm bone relative to the hand, as 4x4 matrices.
The thumb and the index's end joint in ViewHands.h were set later on the same skin (Docs/ViewHands.md): keep them.
Both come out of the hand mesh in Blender and stay out of the repository with it. Copy the printed table into ViewHands.h.
"""
import sys
import numpy as np,json
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
Z=np.load(sys.argv[1]);co,no,W=Z['co'],Z['no'],Z['W'];names=list(Z['names'])
P={'thumb':[[19.58,33.9,-39.86],[22.17,36.48,-39.2],[23.76,38.81,-38.96],[24.85,40.86,-38.92]],'index':[[20.75,40.72,-39.98],[21.68,44.21,-39.98],[22.25,46.37,-39.98],[22.72,48.13,-39.98]],'middle':[[18.92,41.02,-39.98],[19.23,45.06,-39.98],[19.42,47.57,-39.98],[19.56,49.51,-39.98]],'ring':[[17.05,40.67,-39.98],[16.62,44.46,-39.98],[16.35,46.82,-39.98],[16.14,48.61,-39.98]],'pinky':[[15.39,39.92,-39.98],[14.48,42.91,-39.98],[13.94,44.7,-39.98],[13.48,46.2,-39.98]]}
P={k:np.array(v) for k,v in P.items()};F=['index','middle','ring','pinky'];ALL=['thumb']+F
def rot(ax,deg):
    ax=np.array(ax,float);ax/=np.linalg.norm(ax);t=np.radians(deg);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def hinge(d):
    if d=='thumb':return np.array([1.,0,0])
    u=P[d][1]-P[d][0];return np.array([u[1],-u[0],0])/np.hypot(u[0],u[1])
def J(d,a):return rot((0,0,1),a[1])@rot((0,1,0),a[2])@rot(hinge(d),a[0])
dom=np.array([names[i] for i in W.argmax(1)]);wd={d:W[:,[i for i,n in enumerate(names) if n.split('_')[0]==d]].sum(1) for d in ALL}
rng=np.random.default_rng(0)
def along(d,j):
    u=P[d][j]-P[d][j-1];return (co-P[d][j-1])@u/(u@u)
def pick(m,n):
    i=np.flatnonzero(m);return i if len(i)<=n else rng.choice(i,n,replace=False)
SET={}
for d in ALL:
    for j in(1,2,3):
        m=(dom==f'{d}_0{j}.R')&(wd[d]>(.6 if d=='thumb' else .9))
        if j==1:m&=along(d,1)>(.55 if d!='thumb' else .3)
        SET[d,j]=pick(m,350)
PALM=pick(np.isin(dom,['hand.R','meta_index.R','meta_middle.R','meta_ring.R','meta_pinky.R'])&(no[:,2]>.3)&(co[:,1]>31),900)
META={k:np.array(v) for k,v in json.load(open(sys.argv[2])).items()}   # how the resting clip sets the palm bones
def bones(A):
    out={f'meta_{d}.R':(M[:3,:3],M[:3,3]) for d,M in META.items()}
    for d in ALL:
        R,t=out.get(f'meta_{d}.R',(np.eye(3),np.zeros(3)))
        for j in range(3):
            r=J(d,A[d][j]);p=P[d][j];t=R@(p-r@p)+t;R=R@r;out[f'{d}_0{j+1}.R']=(R.copy(),t.copy())
    return out
def pose(A,I):
    B=bones(A);v=np.zeros((len(I),3));n=np.zeros((len(I),3));w=W[I]
    for k,nm in enumerate(names):
        c=w[:,k];q=c>0
        if not q.any():continue
        R,t=B.get(nm,(np.eye(3),np.zeros(3)));v[q]+=c[q,None]*(co[I[q]]@R.T+t);n[q]+=c[q,None]*(no[I[q]]@R.T)
    return v,n/np.linalg.norm(n,axis=1,keepdims=True)
def signed(a,b,bn):
    """signed distance of points a to the skin b (negative = inside)"""
    t=cKDTree(b);d,i=t.query(a,k=4);v=a[:,None]-b[i];s=(v*bn[i]).sum(2);s0=np.median(s,1);dd=d[:,0]
    return np.where((s0<0)&(dd<.7),-np.minimum(-s0,dd+.05),np.where(dd<.12,np.maximum(s0,0),dd))
import os
PIP=float(os.environ.get('PIP','114'));PRI={'index':(82,PIP,50),'middle':(86,PIP,52),'ring':(86,PIP-2,52),'pinky':(84,PIP-6,48)}
def unpack(x):
    A={};k=0
    for d in F:A[d]=[(x[k],0,x[k+3]),(x[k+1],0,x[k+4]),(x[k+2],0,0)];k+=5
    A['thumb']=[(0,0,0)]*3;return A
PV=pose({'thumb':[(0,0,0)]*3,**{d:[(0,0,0)]*3 for d in F}},PALM)
def soft(s,q=3):return np.sort(s)[:q].mean()
def rf(x):
    A=unpack(x);S={k:pose(A,I) for k,I in SET.items() if k[0]!='thumb'};pv,pn=PV;o=[]
    for d in F:
        a=A[d];o+=[(.012,.05,.012)[j]*(a[j][0]-PRI[d][j]) for j in range(3)]+[.012*a[0][2],.03*a[1][2]]
        g=soft(signed(S[d,3][0],pv,pn));o.append((4 if g<0 else 1.5)*(g+.03))
        g=soft(signed(S[d,2][0],pv,pn));o.append(4*min(0,g))
    for a,b in zip(F,F[1:]):
        for j in(1,2,3):
            bv=np.vstack([S[b,i][0] for i in(1,2,3)]);bn=np.vstack([S[b,i][1] for i in(1,2,3)])
            g=soft(signed(S[a,j][0],bv,bn));o.append((3 if g<0 else 1.6)*(g+.04))
    return np.array(o)
def fit_fingers():
    x0=[];[x0.extend([*PRI[d],l,0]) for d,l in zip(F,(-8,-3,3,8))]
    s=least_squares(rf,x0,diff_step=.03,x_scale=10.,max_nfev=25);return unpack(s.x),s
def rt(x,A,S,fv,fn):
    """The thumb folds over the fist: its tip lies in front of the index's middle bone, half way to the middle finger."""
    a=dict(A);a['thumb']=[tuple(x[:3]),(x[3],x[4],0),(x[5],x[6],0)];o=[];T={j:pose(a,SET['thumb',j]) for j in(1,2,3)};B=bones(a)
    at=lambda j,p:B[f'index_0{j}.R'][0]@P['index'][p]+B[f'index_0{j}.R'][1]
    c=np.mean([at(1,0),at(1,1),at(2,2),at(3,3)],0);a1,a2,a3=(S['index',j][0].mean(0) for j in(1,2,3));b2=S['middle',2][0].mean(0);front=(a2+b2)/2
    N=np.cross(a2-a1,b2-a2);N/=np.linalg.norm(N);N=N*np.sign(N@(a2-a3))   # out of the fist, from the front of the fingers
    for j,k in((3,2),(2,1.5)):
        g=soft(signed(T[j][0],fv,fn),6);o.append((5 if g<0 else k)*(g+.03))
    for j in(1,2,3):o.append(10*min(0,soft(signed(T[j][0],fv,fn),4)+.1))
    m=T[2][0].mean(0);tip=B['thumb_03.R'][0]@P['thumb'][3]+B['thumb_03.R'][1]
    o+=[.5*(m[1]-c[1]),.5*(m[2]-c[2]),.9*((tip-front)@N-1.5),*(.5*((tip-front)-((tip-front)@N)*N))]
    o+=list(.004*np.array(x[:3]))+[.004*(x[3]-20),.03*x[4],.004*(x[5]-40),.03*x[6]]
    for v,l,h in((x[0],-60,60),(x[1],-40,60),(x[2],-95,40),(x[3],-5,60),(x[5],-5,80),(x[4],-12,12),(x[6],-12,12)):o.append(.08*(min(0,v-l)+max(0,v-h)))
    return np.array(o)
i=(dom=='thumb_03.R');PREV=[(25,1,-38),(6,16,0),(-17,21,0)];NAIL=(J('thumb',PREV[0])@J('thumb',PREV[1])@J('thumb',PREV[2])).T@np.array([.7,0,.7])   # the nail's side of the thumb in the bind; refined below
def fit_thumb(A):
    S={k:pose(A,I) for k,I in SET.items() if k[0]!='thumb'};fv=np.vstack([v[0] for v in S.values()]);fn=np.vstack([v[1] for v in S.values()])
    # Started from a folded thumb: from others it also fits, but points away from the hand.
    best=least_squares(rt,[-22,12,-52,16,1,64,3],args=(A,S,fv,fn),diff_step=.05,x_scale=10.,max_nfev=60)
    x=best.x;A=dict(A);A['thumb']=[tuple(x[:3]),(x[3],x[4],0),(x[5],x[6],0)];return A,best.cost
def report(A):
    S={k:pose(A,I) for k,I in SET.items()};pv,pn=PV;r={}
    for d in F:r[d+'-palm']=[round(float(signed(S[d,j][0],pv,pn).min()),2) for j in(1,2,3)]
    for a,b in zip(F,F[1:]):
        bv=np.vstack([S[b,i][0] for i in(1,2,3)]);bn=np.vstack([S[b,i][1] for i in(1,2,3)]);r[a+'-'+b]=[round(float(signed(S[a,j][0],bv,bn).min()),2) for j in(1,2,3)]
    for d in F[:3]:
        bv=np.vstack([S[d,i][0] for i in(1,2,3)]);bn=np.vstack([S[d,i][1] for i in(1,2,3)]);r['thumb-'+d]=[round(float(signed(S['thumb',j][0],bv,bn).min()),2) for j in(1,2,3)]
    return r
if __name__=='__main__':
    import time;t=time.time()
    A,s=fit_fingers();print('fingers',round(s.cost,3),round(time.time()-t,1),flush=True)
    A,c=fit_thumb(A);print('nail',NAIL.round(2),{k:len(v) for k,v in SET.items() if k[0]=='thumb'});print('thumb',round(c,3),round(time.time()-t,1))
    for d in ALL:print(d,[tuple(int(round(v)) for v in a) for a in A[d]])
    A={k:[tuple(int(round(v)) for v in a) for a in q] for k,q in A.items()}
    for k,v in report(A).items():print(k,v)
    json.dump({k:[list(map(float,a)) for a in v] for k,v in A.items()},open(sys.argv[3],'w'))
