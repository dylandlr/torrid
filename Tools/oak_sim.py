"""Offline lock simulation for the Warden groom: short locks that keep their root direction and sculpted rest shape.

python -B Tools/oak_sim.py --groom OakComb --solver rod --hz 60 [--stiff .6 --damp .08 --iters 6] [--json out.json]

Reads the simulated guides (strand 0 of every lock) from Saved/Crest/<groom>.wgr, the worn head and the Vesper mask from
Saved/WardenDetail/Oakum/Oakum.npz, and head motion from Saved/WardenSim/HeadMotion.npz (Tools/oak_sim_motion.py:
walk, sprint, a 70 deg head turn). Solvers, all position based with substeps:
  free  stretch only, root point pinned (a soft unconstrained sim: what makes OakBound hang onto the forehead)
  pbd   stretch + per-segment rest-direction projection in the head frame (stiffness falls toward the tip),
        first two segments attached to the root frame
  rod   discrete Cosserat rod (position and orientation based): stretch-shear plus bend-twist constraints with rest
        Darboux vectors, root orientation attached to the head
Collision: face skin without the scalp shell (vertex normals) and mask (PCA normals) as a signed-distance proxy in the head frame, 0.05 cm skin.
Scores per take and overall: liveliness (mean std of tip position in the head frame, cm), max penetration beyond the rest sculpt (cm, must be 0), mean deviation from the rest sculpt (cm), forehead drop
(mean downward tip displacement of locks rooted in front of the crown, cm), eye-zone intrusion (frames with any hair
point in the box in front of the eyes), stability (finite, max segment stretch, max speed).
"""
import argparse,json,struct,math
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot,Slerp
ROOT=Path(__file__).resolve().parents[1]
EYES=np.array([0.,-9.5,164.3])
def read_guides(name):
    raw=(ROOT/'Saved/Crest'/(name+'.wgr')).read_bytes()
    tag,steps,groups=struct.unpack_from('<4sII',raw,0);assert tag==b'WGR1' and steps==16;o=12;out=[]
    for _ in range(groups):
        n,k=struct.unpack_from('<II',raw,o);o+=8
        a=np.frombuffer(raw,'<f4',n*(k+1)*67,o).reshape(n,k+1,67);o+=a.nbytes
        out.append(a[:,0,3:].reshape(n,16,4)[...,:3])          # guide strand: right, up, forward (cm, eyes origin)
    c=np.concatenate(out).astype('d')
    return np.stack((c[...,0]+EYES[0],-c[...,2]+EYES[1],c[...,1]+EYES[2]),-1)   # back to worn-mesh world cm
def proxy():
    d=np.load(ROOT/'Saved/WardenDetail/Oakum/Oakum.npz');p=d['p'].astype('d');t=d['tri']
    fn=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]);vn=np.zeros_like(p)
    for j in range(3):np.add.at(vn,t[:,j],fn)
    vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12)
    centre=p.mean(0);flip=np.einsum('ij,ij->i',vn,p-centre)<0;vn[flip]*=-1
    # The worn head includes the sculpted hair shell; the strands lie on it. Keep only skin: drop head vertices within
    # 0.6 cm of the scalp cloud ('hair'), so the proxy is the face plus the Vesper mask.
    skin=(cKDTree(d['hair'].astype('d')).query(p)[0]>.6)&(p[:,2]<169.)&(p[:,1]<-4.)   # front skin below the hairline
    p=p[skin];vn=vn[skin]
    m=d['mask'].astype('d');tree=cKDTree(m);_,nb=tree.query(m,k=12)
    q=m[nb]-m[nb].mean(1,keepdims=True);_,_,vt=np.linalg.svd(q,full_matrices=False);mn=vt[:,2]
    s=np.einsum('ij,ij->i',mn,m-centre)<0;mn[s]*=-1
    pts=np.concatenate((p,m));nrm=np.concatenate((vn,mn))
    return cKDTree(pts),pts,nrm
def motion(hz):
    d=np.load(ROOT/'Saved/WardenSim/HeadMotion.npz');fps=float(d['fps']);out={}
    for k in ('walk','sprint','turn'):
        m=d[k].astype('d');t0=np.arange(len(m))/fps;t1=np.arange(0,t0[-1],1./hz)
        r=Slerp(t0,Rot.from_matrix(m[:,:3,:3]))(t1).as_matrix()
        tr=np.stack([np.interp(t1,t0,m[:,i,3]) for i in range(3)],-1)
        M=np.tile(np.eye(4),(len(t1),1,1));M[:,:3,:3]=r;M[:,:3,3]=tr;out[k]=M
    return out
def qmul(a,b):
    w1,x1,y1,z1=np.moveaxis(a,-1,0);w2,x2,y2,z2=np.moveaxis(b,-1,0)
    return np.stack((w1*w2-x1*x2-y1*y2-z1*z2,w1*x2+x1*w2+y1*z2-z1*y2,w1*y2-x1*z2+y1*w2+z1*x2,w1*z2+x1*y2-y1*x2+z1*w2),-1)
def qconj(q):return q*np.array([1,-1,-1,-1])
def qrot(q,v):return qmul(qmul(q,np.concatenate((np.zeros(v.shape[:-1]+(1,)),v),-1)),qconj(q))[...,1:]
def qnorm(q):return q/np.linalg.norm(q,axis=-1,keepdims=True)
def frames_from(rest):
    """Per-segment orientation with d3 along the segment (parallel transport from an up-ish first frame)."""
    e=rest[:,1:]-rest[:,:-1];d3=e/np.linalg.norm(e,axis=-1,keepdims=True)
    q=np.zeros(d3.shape[:-1]+(4,))
    z=np.array([0.,0.,1.])
    for i in range(d3.shape[1]):
        a=np.cross(z,d3[:,i]);c=np.einsum('j,ij->i',z,d3[:,i]);s=np.linalg.norm(a,axis=-1)
        ang=np.arctan2(s,c);ax=a/np.maximum(s,1e-12)[:,None]
        q[:,i]=np.concatenate((np.cos(ang/2)[:,None],ax*np.sin(ang/2)[:,None]),-1)
    return qnorm(q)
def signed(tree,pts,nrm,q,reach=.5,k=8):
    """Signed distance to the face/mask proxy near q (cm); +9 where no surface is within reach. The plane through the
    mean of the k nearest samples with their averaged normal: smooth across concave brow and eye-socket skin."""
    d,i=tree.query(q,k=k,distance_upper_bound=reach);ok=np.isfinite(d[:,0]);sd=np.full(len(q),9.);n=np.zeros((len(q),3))
    if ok.any():
        ii=i[ok];valid=np.isfinite(d[ok]);ii=np.where(valid,ii,ii[:,:1])
        c=pts[ii].mean(1);nn=nrm[ii].sum(1);nn/=np.maximum(np.linalg.norm(nn,axis=-1,keepdims=True),1e-12)
        sdo=np.einsum('ij,ij->i',q[ok]-c,nn)
        # Beside an edge (the mask's rim, the hairline cut) the plane extends past the surface: only count a contact when
        # the projection onto the plane lands within 0.2 cm of a real sample (face p95 spacing 0.19, mask 0.08).
        lat=np.linalg.norm(q[ok]-sdo[:,None]*nn-pts[ii[:,0]],axis=-1)
        sd[ok]=np.where(lat<=.2,sdo,9.);n[ok]=nn
    return sd,n
class Sim:
    def __init__(s,rest,solver,stiff,damp,iters,proxy_,wq=.05,wparent=.1):
        s.rest=rest;s.solver=solver;s.k=stiff;s.damp=damp;s.iters=iters;s.wq=wq;s.wparent=wparent
        s.tree,s.pts,s.nrm=proxy_
        s.L=np.linalg.norm(np.diff(rest,axis=1),axis=-1)
        s.dir=np.diff(rest,axis=1)/s.L[...,None]
        n=rest.shape[1]-1;s.kseg=stiff*(1.-.55*np.arange(n)/max(n-1,1))      # stiffer near the root
        if solver=='rod':
            s.q0=frames_from(rest);s.D0=qmul(qconj(s.q0[:,:-1]),s.q0[:,1:])   # rest Darboux (as relative rotation)
        # Per-point allowance: the sculpt's edge strands already sit on the skin at the hairline. A point may go as deep
        # as it is at rest and no deeper; elsewhere it keeps a 0.05 cm skin. Penetration is measured beyond this.
        sd,_=signed(s.tree,s.pts,s.nrm,rest.reshape(-1,3))
        s.allow=np.minimum(sd,.05)
    def reset(s,M):
        s.x=s.apply(M,s.rest);s.v=np.zeros_like(s.x)
        if s.solver=='rod':s.q=qmul(np.broadcast_to(Rot.from_matrix(M[:3,:3]).as_quat()[[3,0,1,2]],s.q0.shape),s.q0)
    @staticmethod
    def apply(M,p):return p@M[:3,:3].T+M[:3,3]
    def local(s,M,p):return (p-M[:3,3])@M[:3,:3]
    def collide(s,M):
        Q=s.local(M,s.x).reshape(-1,3);nr=s.near if s.near is not None else np.arange(len(Q))
        q=Q[nr];sd,n=signed(s.tree,s.pts,s.nrm,q);allow=s.allow[nr]
        # Contact planes fixed at the start of the step: a point near the proxy must stay on its starting side (no
        # tunnelling through the thin Vesper shell, where the signed distance flips on the far side).
        if s.planes is not None:
            pc,pn,pok=(a[nr] for a in s.planes);dp=np.einsum('ij,ij->i',q-pc,pn)
            use=pok&(dp<allow)&((sd>=allow)|(dp<sd))
            sd=np.where(use,dp,sd);n=np.where(use[:,None],pn,n)
        hit=sd<allow
        if hit.any():
            q[hit]+=n[hit]*(allow[hit]-sd[hit]+1e-4)[:,None];Q[nr]=q
            x=s.apply(M,Q).reshape(s.x.shape);pin=2 if s.solver!='free' else 1
            s.x[:,pin:]=x[:,pin:]
        s.hits=int(hit.sum())
    def penetration(s,M):
        q=s.local(M,s.x).reshape(-1,3);sd,_=signed(s.tree,s.pts,s.nrm,q)
        return float(max(0.,(np.minimum(s.allow,0.)-sd).max()))         # depth beyond the rest sculpt
    planes=None;near=None
    def step(s,M,dt,g=np.array([0,0,-981.])):
        prev=s.x.copy();R=M[:3,:3]
        q0=s.local(M,s.x).reshape(-1,3)
        s.near=np.where(np.isfinite(s.tree.query(q0,distance_upper_bound=1.)[0]))[0]   # only points within 1 cm can touch
        sd0,n0=signed(s.tree,s.pts,s.nrm,q0)
        ok0=sd0<9.;s.planes=(q0-sd0[:,None]*n0,n0,ok0)          # start-of-step contact planes (head frame)
        s.v*= (1.-s.damp);s.x=s.x+s.v*dt+g*dt*dt
        target=s.apply(M,s.rest)
        pin=1 if s.solver=='free' else 2
        s.x[:,:pin]=target[:,:pin]
        if s.solver=='rod':
            qroot=Rot.from_matrix(R).as_quat()[[3,0,1,2]]
            s.q[:,0]=qmul(np.broadcast_to(qroot,s.q0[:,0].shape),s.q0[:,0])
        for _ in range(s.iters):
            if s.solver=='pbd':
                d=s.dir@R.T
                for i in range(pin,s.x.shape[1]):     # rest-shape projection then stretch, root to tip
                    goal=s.x[:,i-1]+d[:,i-1]*s.L[:,i-1,None]
                    s.x[:,i]+=(goal-s.x[:,i])*s.kseg[i-1]
            if s.solver=='rod':s.rod_project(pin)
            for i in range(pin,s.x.shape[1]):         # inextensibility, parent fixed (root to tip)
                e=s.x[:,i]-s.x[:,i-1];l=np.linalg.norm(e,axis=-1,keepdims=True)
                s.x[:,i]=s.x[:,i-1]+e/np.maximum(l,1e-9)*s.L[:,i-1,None]
            s.collide(M)                               # inside the loop: concave skin needs repeated projection
        for _ in range(4):                             # settle: length and contact alternate, contact last (hard)
            for i in range(pin,s.x.shape[1]):
                e=s.x[:,i]-s.x[:,i-1];l=np.linalg.norm(e,axis=-1,keepdims=True)
                s.x[:,i]=s.x[:,i-1]+e/np.maximum(l,1e-9)*s.L[:,i-1,None]
            s.collide(M)
        for _ in range(10):                            # contact last: repeat until no point is inside (curved mask)
            s.collide(M)
            if not s.hits:break
        s.v=(s.x-prev)/dt
    def rod_project(s,pin):
        n=s.q.shape[1];e3=np.array([0.,0.,1.])
        # bend-twist: relative rotation of consecutive frames towards the rest Darboux vector
        for i in range(n-1):
            O=qmul(qconj(s.q[:,i]),s.q[:,i+1]);D=s.D0[:,i]
            sgn=np.where(np.einsum('ij,ij->i',O,D)<0,-1.,1.)[:,None]
            dO=O-sgn*D;dO[:,0]=0.;k=s.kseg[i]
            wu,wd=(0.,1.) if i==0 else (.5,.5)
            if wu:s.q[:,i]=qnorm(s.q[:,i]+k*wu*qmul(s.q[:,i+1],dO*np.array([1,1,1,1])))
            s.q[:,i+1]=qnorm(s.q[:,i+1]-k*wd*qmul(s.q[:,i],dO))
        # stretch-shear: segment direction equals the frame's d3 (positions and orientation both move)
        for i in range(n):
            d3=qrot(s.q[:,i],np.broadcast_to(e3,(len(s.q),3)));L=s.L[:,i,None]
            gam=(s.x[:,i+1]-s.x[:,i])/L-d3
            wp0=0. if i<pin else s.wparent;wp1=0. if i+1<pin else 1.;wq=0. if i==0 else s.wq   # heavy parent, low wq: frames lead
            den=(wp0+wp1)/L[:,0]+4*wq*L[:,0]+1e-9;g=gam/den[:,None]
            s.x[:,i]+=wp0*g;s.x[:,i+1]-=wp1*g
            if wq:
                gq=np.concatenate((np.zeros((len(g),1)),g),-1)
                s.q[:,i]=qnorm(s.q[:,i]+wq*L*qmul(qmul(gq,s.q[:,i]),np.broadcast_to([0,0,0,-1.],s.q[:,i].shape)))
def score(name,solver,hz,stiff,damp,iters,wq=.01,wparent=.1,sub=1,takes_only=None):
    rest=read_guides(name);px=proxy();takes=motion(hz)
    if takes_only:takes={k:v for k,v in takes.items() if k in takes_only}
    front=(rest[:,0,1]<-8.)&(rest[:,0,2]>166.)              # roots along the forehead hairline (front quarter)
    res={}
    for take,Ms in takes.items():
        sim=Sim(rest,solver,stiff,damp,iters,px,wq,wparent);sim.reset(Ms[0])
        pen=dev=drop=0.;eye=0;stretch=1.;speed=0.;ok=True;devs=[];tips=[]
        for f,M in enumerate(Ms):
            P=Ms[f-1] if f else M
            for j in range(1,sub+1):                   # substeps: head transform interpolated within the frame
                a=j/sub;Mj=M.copy();Mj[:3,3]=P[:3,3]*(1-a)+M[:3,3]*a
                Mj[:3,:3]=Slerp([0,1],Rot.from_matrix([P[:3,:3],M[:3,:3]]))([a]).as_matrix()[0]
                sim.step(Mj,1./(hz*sub))
            if not np.isfinite(sim.x).all():ok=False;break
            q=sim.local(M,sim.x)
            devs.append(float(np.linalg.norm(q-rest,axis=-1).mean()));tips.append(q[:,-1].copy())
            dz=(rest[front,-1,2]-q[front,-1,2]);drop=max(drop,float(dz.mean()) if front.any() else 0.)
            l=q-EYES;eyes=(np.abs(l[...,0])<5.)&(l[...,2]>-1.5)&(l[...,2]<2.5)&(l[...,1]<-1.)
            eye+=int(eyes.any())
            pen=max(pen,sim.penetration(M))
            stretch=max(stretch,float((np.linalg.norm(np.diff(sim.x,axis=1),axis=-1)/sim.L).max()))
            speed=max(speed,float(np.linalg.norm(sim.v,axis=-1).max()))
        live=float(np.linalg.norm(np.std(np.array(tips),axis=0),axis=-1).mean()) if len(tips)>2 else 0.
        res[take]=dict(stable=ok,liveliness_cm=round(live,4),penetration_cm=round(pen,4),deviation_cm=round(float(np.mean(devs)) if devs else 99.,4),
                       forehead_drop_cm=round(drop,4),eye_frames=eye,frames=len(Ms),max_stretch=round(stretch,4),max_speed=round(speed,1))
    tot=dict(stable=all(r['stable'] for r in res.values()),penetration_cm=max(r['penetration_cm'] for r in res.values()),
             deviation_cm=round(float(np.mean([r['deviation_cm'] for r in res.values()])),4),
             forehead_drop_cm=max(r['forehead_drop_cm'] for r in res.values()),eye_frames=sum(r['eye_frames'] for r in res.values()),
             liveliness_cm=round(float(np.mean([r['liveliness_cm'] for r in res.values()])),4),
             max_stretch=max(r['max_stretch'] for r in res.values()),max_speed=max(r['max_speed'] for r in res.values()))
    return dict(groom=name,solver=solver,hz=hz,stiff=stiff,damp=damp,iters=iters,wq=wq,wparent=wparent,substeps=sub,guides=len(rest),front_guides=int(front.sum()),total=tot,takes=res)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--groom',default='OakComb');a.add_argument('--solver',default='rod',choices=['free','pbd','rod'])
    a.add_argument('--hz',type=float,default=60);a.add_argument('--stiff',type=float,default=.6);a.add_argument('--damp',type=float,default=.08)
    a.add_argument('--iters',type=int,default=6);a.add_argument('--wq',type=float,default=.01);a.add_argument('--wparent',type=float,default=.1);a.add_argument('--sub',type=int,default=1);a.add_argument('--takes',nargs='*');a.add_argument('--json');o=a.parse_args()
    r=score(o.groom,o.solver,o.hz,o.stiff,o.damp,o.iters,o.wq,o.wparent,o.sub,o.takes);print('SIM',json.dumps(r['total']),r['guides'],'guides')
    if o.json:Path(o.json).write_text(json.dumps(r,indent=1))
