"""Fit the hands of ViewHands::FSeed: the pinch of the right hand, the bed of the left palm, and one hand from the other.

    python fit_pinch.py Hands.blend meta.json pinch.json      (Blender 5's Python module and scipy, some minutes)

Hands.blend and meta.json as in fit_grip.py. The skin is posed as in the game, with the shapes that correct a bent joint.
1. The seed, a lozenge of RIM by HIGH cm, is taken by its rim between the pads of thumb and index; the middle finger stays just behind it.
   The pads may sink in by about .06 cm. No finger goes through another or reaches far past the seed.
2. It is laid on the cupped palm CUP, on the skin under it. CUP was set by hand from pictures.
3. The turn of the right hand from the left is searched for the least depth of one hand in the other as they both have the seed.
Prints degrees from the open bind hand as Whole has them, the seed from the wrist ahead, right and up, the way its flat side faces,
and the best turns as w, x, y, z. FSeed's own turn was then chosen from pictures of both hands from the eye, and its seed lies .15 cm higher.
"""
import sys,json,pathlib,numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import bpy
from hand_flex import DIGITS,normals,rot,unit
from flex_fit import read
BLEND,MOVED,OUT=sys.argv[1:4]
RIM,HIGH=.91,.452
CUP=dict(thumb=((14,2,-18),(5,11,-3),(8,18,-5)),index=((22,9,-2),(30,0,0),(15,0,0)),middle=((27,3,0),(36,0,0),(19,0,0)),ring=((32,-4,0),(40,0,0),(21,0,0)),pinky=((36,-12,0),(40,0,0),(22,0,0)))
AT=(7.975,.504)                           # where on the cupped palm the seed lies: ahead and to the thumb's far side, cm
WRIST=np.array((18.,32.,-40.))            # hand_R in the bind pose
bpy.ops.wm.open_mainfile(filepath=BLEND);O=bpy.data.objects;H=read(O['Armature'],O['SK_ThenarFlex'])
META={k:np.array(v) for k,v in json.load(open(MOVED)).items()}
def bones(A):
    o={f'meta_{d}.R':(M[:3,:3],M[:3,3]) for d,M in META.items()}
    for n,(R,t) in H.bones(A).items():
        M=META.get(n.replace('mid_','').split('_')[0]);o[n]=(R,t) if M is None else (M[:3,:3]@R,M[:3,:3]@t+M[:3,3])
    return o
def pose(A,I,n=None):
    v,W,B=H.v[I],H.W[I],bones(A)
    for k,q in H.amounts(A).items():v=v+q*H.extra[k][I] if q else v
    o=np.zeros_like(v);m=np.zeros_like(v)
    for k,g in enumerate(H.g):
        q=W[:,k]>0
        if q.any():
            R,t=B.get(g,(np.eye(3),np.zeros(3)));o[q]+=W[q,k,None]*(v[q]@R.T+t)
            if n is not None:m[q]+=W[q,k,None]*(n[q]@R.T)
    return o if n is None else (o,m/np.maximum(np.linalg.norm(m,axis=1,keepdims=True),1e-9))
def signed(a,b,n):
    d,i=cKDTree(b).query(a,k=4);s=np.median(((a[:,None]-b[i])*n[i]).sum(2),1);d=d[:,0];return np.where((s<0)&(d<.7),-np.minimum(-s,d+.05),np.where(d<.12,np.maximum(s,0),d))
N0=normals(H.v,H.f);dom=np.array(H.g)[H.W.argmax(1)]
def basis(a):
    u=np.cross(a,[1.,0,0]);u/=np.linalg.norm(u);return np.stack([u,np.cross(a,u),a])
def seed(v,c,a):
    q=(v-c)@basis(unit(a)).T;E=np.array([RIM,RIM,HIGH]);k0=np.linalg.norm(q/E,axis=1);k1=np.linalg.norm(q/E**2,axis=1);return k0*(k0-1)/np.maximum(k1,1e-6)
# pads: the middle of the fleshy side of the end joints
P=H.P;pad={}
ax=unit(np.array((.24,-.14,.53)));
for d in('thumb','index','middle'):
    b=P[d][3]-P[d][2];L=np.linalg.norm(b);b/=L;n=unit(np.cross(ax,b)) if d=='thumb' else np.array([0,0,1.]);n=unit(n-b*(n@b))
    k=np.flatnonzero(dom==f'{d}_03.R');t=(H.v[k]-P[d][2])@b/L;pn=N0[k]@n;q=k[(np.abs(t-(.78 if d!='thumb' else .74))<.16)&(pn>.72)];pad[d]=q;print(d,len(q),'tip len %.2f'%L)
some=lambda m,n:(lambda k:np.random.default_rng(0).choice(k,min(len(k),n),replace=False))(np.flatnonzero(m))
K=[some(np.isin(dom,[f'{d}_0{j}.R' for j in(2,3)]),900) for d in DIGITS];ALL=np.concatenate(K+[pad[d] for d in('thumb','index','middle')]);
lab=np.concatenate([np.full(len(k),i) for i,k in enumerate(K+[pad[d] for d in('thumb','index','middle')])]);N=N0[ALL]
REL=dict(ring=(57,62,29),pinky=(58,68,34))
# x: thumb 9, index f1 lean f2 f3, middle same, seed centre 3, axis 2 angles
def unpack(x):
    h=lambda t,e:tuple(t*np.array((.24,.53,-.14))/.6+e*np.array((1.,0,0)));A={'thumb':[tuple(x[0:3]),h(x[3],x[4]),h(x[6],x[7])]}
    A['index']=[(x[9],0,x[10]),(x[11],0,0),(x[12],0,0)];A['middle']=[(x[13],0,x[14]),(x[15],0,0),(x[16],0,0)]
    A['ring']=[(REL['ring'][0],0,-4),(REL['ring'][1],0,2),(REL['ring'][2],0,0)];A['pinky']=[(REL['pinky'][0],0,0),(REL['pinky'][1],0,0),(REL['pinky'][2],0,0)]
    a=x[20:23]/np.linalg.norm(x[20:23]);return A,x[17:20],a
def terms(x):
    A,c,a=unpack(x);v,n=pose(A,ALL,N);s=seed(v,c,a);r=[];g=lambda i:lab==i
    pt,pi,pm=[v[g(i)].mean(0) for i in(5,6,7)];nt,ni,nm=[unit(n[g(i)].mean(0)) for i in(5,6,7)]
    u=unit(pi-pt)
    for i in(0,1,2):
        q=np.sort(s[g(i)]);r+=[8*min(0,q[:10].mean()+.10)]
        if i<2:r+=[5*(q[:12].mean()+.06)]
    r+=[1.5*(1-nt@unit(c-pt)),1.5*(1-ni@unit(c-pi)),2*(u@a),1.*(1+nt@ni)]
    # the seed's middle lies between the pads
    m=c-pt;r+=[1.5*(np.linalg.norm(m-u*(m@u))),.8*((m@u)-(pi-pt)@u/2)]
    for i,j in((0,1),(0,2),(1,2),(2,3)):
        q=np.sort(signed(v[g(i)],v[g(j)],n[g(j)]))[:8].mean();r+=[5*min(0,q+.06)]
    up=a*np.sign(a[2])
    r+=[3*max(0,np.linalg.norm(up-unit(np.array((.18,-.1,.98))))-.15)]
    for i,m in((0,.68),(1,.68),(2,.62),(3,.5),(4,.4)):r+=[4*max(0,np.sort((v[g(i)]-c)@up)[-6:].mean()-m)]
    q=np.sort(signed(v[g(1)],v[g(2)],n[g(2)]))[:8].mean();r+=[1.*max(0,q-.12)]
    return r
def cost(x):return np.r_[terms(x),W*(x-X0),[.15*min(0,x[k]-a) for k,a,b in LIM],[.15*min(0,b-x[k]) for k,a,b in LIM]]
W=np.r_[np.full(9,.006),.012,.03,.012,.02,.02,.05,.02,.02,0,0,0,.2,.2,.2]
W[4]=W[7]=.04;W[5]=W[8]=.02
LIM=[(3,2,45),(6,0,45),(9,20,75),(11,25,80),(12,8,45),(13,20,80),(15,25,80),(16,8,45)]
best=None
for th in(((20,-20,-54),(6,0,0),(10,0,0)),((20,0,-40),(10,0,0),(12,0,0)),((5,0,-50),(20,0,0),(20,0,0)),((25,0,-55),(15,0,0),(25,0,0))):
    A={d:[(0,0,0)]*3 for d in DIGITS};
    X0=np.r_[np.ravel(th),46,-6,48,22, 54,-6,54,28, 0,0,0, 0,0,1].astype(float)
    A,_,_=unpack(X0);v=pose(A,ALL);X0[17:20]=(v[lab==5].mean(0)+v[lab==6].mean(0))/2
    u=unit(v[lab==6].mean(0)-v[lab==5].mean(0));a=np.array((.18,-.1,.98));a=a-u*(a@u);X0[20:23]=unit(a)
    q=least_squares(cost,X0,diff_step=1e-3,x_scale=np.r_[np.full(17,10.),1,1,1,1,1,1],max_nfev=40);e=np.linalg.norm(terms(q.x));print('start',th,'cost %.3f terms %.3f'%(q.cost,e),flush=True)
    if best is None or q.cost<best[0]:best=(q.cost,q.x.copy())
x=best[1];A,c,a=unpack(x);v,n=pose(A,ALL,N);s=seed(v,c,a)
for d in DIGITS:print(d,np.round(A[d],1).tolist())
up=a*np.sign(a[2]);print('beyond seed',[round(float(((v[lab==i]-c)@up).max()),2) for i in range(5)]);print('seed at',np.round(c-WRIST,2)[[1,0,2]],'axis',np.round(a,3)[[1,0,2]]);
for i in range(3):q=np.sort(s[lab==i]);print(DIGITS[i],'seed deepest %.2f 12th %.2f'%(q[0],q[12]))
for i,j in((0,1),(0,2),(1,2),(2,3)):print(i,j,'%.2f'%np.sort(signed(v[lab==i],v[lab==j],n[lab==j]))[:8].mean())
PINCH=dict(A={d:np.array(A[d]).tolist() for d in A},c=c.tolist(),a=(a*np.sign(a[2])).tolist())
# the seed on the cupped palm, as a right hand; the game mirrors it
v,n=pose(CUP,slice(None),N0);c=WRIST+np.array((AT[1],AT[0],3.));a=np.array((0,0,1.));k=np.hypot(v[:,0]-c[0],v[:,1]-c[1])<4;q,m=v[k],n[k]
for _ in range(12):
    lo,hi=0.,6.
    for _ in range(30):
        z=(lo+hi)/2;s=seed(q,np.array((c[0],c[1],WRIST[2]+z)),a);lo,hi=(z,hi) if s.min()<-.1 else (lo,z)
    c[2]=WRIST[2]+hi;near=(np.linalg.norm(q-c,axis=1)<1.5)&(m@a>.2);a=unit(.6*a+.4*unit((m*near[:,None]).sum(0)))
# ahead, right, up from the wrist, and the left hand as itself
eye=lambda v:np.asarray(v)[...,[1,0,2]];FLIP=np.array((1,-1,1))
InL,FlatL=eye(c-WRIST)*FLIP,eye(a)*FLIP;InR,FlatR=eye(np.array(PINCH['c'])-WRIST),eye(PINCH['a'])
say=lambda k,v:print(k,'{%.3f,%.3f,%.3f}'%tuple(v));say('InLeft',InL);say('FlatLeft',FlatL);say('InRight',InR);say('its flat side, either way',FlatR)
def frame(a,b):b=b-a*(a@b);b=unit(b);return np.c_[a,b,np.cross(a,b)]
def about(v):
    t=np.linalg.norm(v);return rot(v/t,np.degrees(t)) if t>1e-9 else np.eye(3)
def quat(M):
    w=np.sqrt(max(1e-12,1+np.trace(M)))/2;return np.array([w,(M[2,1]-M[1,2])/4/w,(M[0,2]-M[2,0])/4/w,(M[1,0]-M[0,1])/4/w])
own=~np.array([d.startswith(('lower','upper','twist','clav')) for d in dom]);LV,LN=eye(v-WRIST)[own]*FLIP,eye(n)[own]*FLIP
RV=eye(pose(PINCH['A'],np.random.default_rng(1).choice(np.flatnonzero(own),4000,replace=False))-WRIST);tree=cKDTree(LV);found=[]
for lean in range(-40,11,10):
    for phi in range(0,360,15):
        d=-FlatL;w=about(d*np.radians(phi))@frame(d,np.array([1.,.01,0]))@frame(FlatR,np.array([1.,0,0])).T
        Q=about(unit(np.cross(d,w@[1.,0,0]))*np.radians(lean))@w
        if (Q@[1.,0,0])[1]>-.35:continue  # it comes from the right
        p=(RV-InR)@Q.T+InL;e,i=tree.query(p,k=4);s=np.median(((p[:,None]-LV[i])*LN[i]).sum(2),1);x=np.sort(np.where((s<0)&(e[:,0]<1.5),np.minimum(-s,e[:,0]+.05),0))[::-1]
        found.append((x[:15].mean()+.002*(x>.15).sum(),lean,phi,x[0],quat(Q)))
for f in sorted(found,key=lambda f:f[0])[:6]:print('lean %4d round %3d deepest %.2f cm  {%.5f,%.5f,%.5f,%.5f}'%(*f[1:4],*f[4]))
json.dump(dict(pinch=PINCH,seed_in_palm=c.tolist(),flat=a.tolist()),open(OUT,'w'))
