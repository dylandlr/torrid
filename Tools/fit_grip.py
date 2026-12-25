"""Fit the right hand of ViewHands::Hilt round a sword handle, on the skin of the first-person hands.

    python fit_grip.py Hands.blend meta.json grip.json [thick deep]      (Blender 5's Python module and scipy, about a minute)

Hands.blend is the one flex_fit.py writes beside SK_ThenarFlex.fbx, meta.json as in fit_fist.py. Needs hand_flex.py and flex_fit.py, which
come with the hand (PR 25). The skin is posed as in the game, with the shapes that correct a bent joint and FlexHand.inl's share of the fist.
Thick and deep are the handle's section in cm, 2.7 by 3.4 if left out. The search starts at the grip in START and stays near it.
Writes and prints whole degrees for Hilt, and HiltAt, HiltAlong and HiltBack, then how far each part of the hand is from the handle in mm,
below zero inside it.
"""
import sys,json,itertools,pathlib,numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import bpy
from hand_flex import DIGITS,normals,rot
from flex_fit import read
BLEND,MOVED,OUT=sys.argv[1:4];TH,DP=map(float,sys.argv[4:6]) if len(sys.argv)>5 else (2.7,3.4)
SINK=.12                                  # how far flesh may give way, cm
WRIST=np.array((18.,32.,-40.))            # hand_R in the bind pose
START=dict(h=(39.222,-36.974,13.278,-3.337,1.939),thumb=((4.36,1.04,-33.78),(27.64,-4.73,-8.62),(10.76,26.42,-12.8)),
    index=((52.4,0,-14.06),(68.42,0,.99),(35.07,0,0)),middle=((64.09,0,-8.13),(81.97,0,2.2),(34.88,0,0)),
    ring=((66.02,0,-.6),(80.23,0,4.),(34.18,0,0)),pinky=((59.88,0,8.56),(68.9,0,-1.03),(29.88,0,0)))
bpy.ops.wm.open_mainfile(filepath=BLEND);O=bpy.data.objects;H=read(O['Armature'],O['SK_ThenarFlex'])
META={k:np.array(v) for k,v in json.load(open(MOVED)).items()}
def bones(A):
    o={f'meta_{d}.R':(M[:3,:3],M[:3,3]) for d,M in META.items()}
    for n,(R,t) in H.bones(A).items():
        M=META.get(n.replace('mid_','').split('_')[0]);o[n]=(R,t) if M is None else (M[:3,:3]@R,M[:3,:3]@t+M[:3,3])
    return o
def pose(A,I,n=None):
    """the skin at I, or with its normals n those turned along"""
    v,W,B=H.v[I],H.W[I],bones(A)
    for k,q in H.amounts(A).items():v=v+q*H.extra[k][I] if q else v
    o=np.zeros_like(v);m=np.zeros_like(v)
    for k,g in enumerate(H.g):
        q=W[:,k]>0
        if q.any():
            R,t=B.get(g,(np.eye(3),np.zeros(3)));o[q]+=W[q,k,None]*(v[q]@R.T+t)
            if n is not None:m[q]+=W[q,k,None]*(n[q]@R.T)
    return o if n is None else (o,m/np.linalg.norm(m,axis=1,keepdims=True))
def handle(h):
    y,z,yaw,pit,rol=h;a=rot((0,0,1),yaw)@rot((0,1,0),pit)@np.array([1.,0,0]);u=np.array([0,1.,0]);u-=a*(u@a);u/=np.linalg.norm(u);u=rot(a,rol)@u;return np.array([18.,y,z]),a,u,np.cross(a,u)
def off(v,h):
    c,a,u,w=handle(h);d=v-c;p,q=np.abs(d@u)/(DP/2),np.abs(d@w)/(TH/2);n=2.5;return np.hypot(d@u,d@w)*(1-1/((p**n+q**n)**(1/n)+1e-9)),d@a
def signed(a,b,n):
    """distance of points a to the skin b, below zero inside it"""
    d,i=cKDTree(b).query(a,k=4);s=np.median(((a[:,None]-b[i])*n[i]).sum(2),1);d=d[:,0];return np.where((s<0)&(d<.7),-np.minimum(-s,d+.05),np.where(d<.12,np.maximum(s,0),d))
def unpack(x):
    A={d:[(x[k],0,x[k+3]),(x[k+1],0,x[k+4]),(x[k+2],0,0)] for d,k in zip(DIGITS[1:],range(5,25,5))};A['thumb']=[tuple(x[k:k+3]) for k in(25,28,31)];return A,x[:5]
A0={d:START[d] for d in DIGITS};x0=np.r_[START['h'],[v for d in DIGITS[1:] for v in(*[j[0] for j in A0[d]],A0[d][0][2],A0[d][1][2])],np.ravel(A0['thumb'])].astype(float)
dom=np.array(H.g)[H.W.argmax(1)];rng=np.random.default_rng(0);some=lambda m,n:(lambda k:rng.choice(k,min(len(k),n),replace=False))(np.flatnonzero(m))
PALM=np.isin(dom,['hand.R']+[f'meta_{d}.R' for d in META]);PARTS=[(d,j) for d in DIGITS for j in(1,2,3)]+[('palm',0)];part=lambda d,j:dom==f'{d}_0{j}.R' if j else PALM
s,x=off(pose(A0,slice(None)),START['h']);near=(s<.9)&(np.abs(x)<7)
I=[some(near&part(d,j),300 if j else 500) for d,j in PARTS];lab=np.repeat(range(len(I)),[len(k) for k in I])
K=[some(np.isin(dom,[f'{d}_0{j}.R' for j in((2,3) if d=='thumb' else (1,2,3))]),1100) for d in DIGITS];side=np.repeat(range(5),[len(k) for k in K]);ALL=np.concatenate(I+K);N=normals(H.v,H.f)[ALL]
def look(A):
    v,n=pose(A,ALL,N);q,m=v[len(lab):],n[len(lab):]
    return v[:len(lab)],[np.sort(signed(q[side==a],q[side==b],m[side==b]))[:8].mean() for a,b in((0,1),(0,2),(1,2),(2,3),(3,4))]
MOST=[max(-SINK,min(0,t)) for t in look(A0)[1]]
def cost(x):
    A,h=unpack(x);v,meet=look(A);s=off(v,h)[0];r=[]
    for i,(d,j) in enumerate(PARTS):
        q=np.sort(s[lab==i])
        if len(q)<20:continue
        r.append(6*np.sqrt(np.mean(np.minimum(0,q[:60]+SINK)**2)))                                                     # not too deep
        if (d,j)!=('thumb',1):r.append((1.2 if j in(0,3) or d!='thumb' else .3)*max(0,q[:12].mean()+.05))              # and it touches
    r+=[3*min(0,t-w) for t,w in zip(meet,MOST)]+[.4*max(0,t-w-.05) for t,w in zip(meet[1:],MOST[1:])]                  # nor into each other
    return np.r_[r,np.r_[.03,.03,.03,.04,.02,np.tile([.012,.012,.016,.04,.05],4),np.full(9,.018)]*(x-x0)]
s=x0.copy();s[:2]+=.12,.2;A,h=unpack(least_squares(cost,s,diff_step=1e-3,max_nfev=18).x)
# Whole degrees for the game. The thumb's nine are chosen together, because half a degree at its root is a millimetre at its tip.
T=np.ravel(A['thumb']);A={d:[[round(v) for v in j] for j in A[d]] for d in DIGITS};k=np.flatnonzero(part('thumb',2)|part('thumb',3));two=part('thumb',2)[k];best=(1e9,)
for c in itertools.product(*[(np.floor(v),np.floor(v)+1) for v in T]):
    s=off(pose({**A,'thumb':np.reshape(c,(3,3))},k),h)[0]*10;a,b=s[two].min(),np.sort(s[~two])[:12];best=min(best,(max(0,-a-1.6)+2*max(0,b.mean()+.4)+max(0,-b[0]-1.2)+.1*np.abs(c-T).sum(),c))
A['thumb']=np.reshape(best[1],(3,3)).astype(int).tolist();c,a,u,_=handle(h);out=lambda v:[round(float(v[i]),3) for i in(1,0,2)]
G=dict(A=A,h=[float(v) for v in h],TH=TH,DP=DP,HiltAt=out(c-WRIST),HiltAlong=out(-a),HiltBack=out(-u));json.dump(G,open(OUT,'w'))
for d in DIGITS:print(d,A[d])
print({k:G[k] for k in('HiltAt','HiltAlong','HiltBack')});s,x=off(pose(A,slice(None)),h)
for d,j in PARTS:q=np.sort(s[part(d,j)&(np.abs(x)<7)])*10;print(f'{d} {j or ""}: deepest {q[0]:.1f}, nearest 40 within {q[40]:.1f}')
