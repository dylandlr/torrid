"""Finds where captured people stand, set off and stop, and measures it.

`still.py stand` prints how people stand while they wait; `still.py go` prints how they set off and stop. The numbers are what
our own standing, starting and stopping will be held against."""
import re,sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import capture,people
from capture import J
FPS=60
# 137 also acts characters; only the take named normal counts. 113 and 111 are pregnant.
WAIT={'40_10','40_11','77_02','82_08','137_28','140_06','140_07','141_20'}
GO={'16_33','16_34','82_08','131_01','131_02'}

def smooth(x,s=.1):
    n=int(3*s*FPS);k=np.exp(-.5*(np.arange(-n,n+1)/(s*FPS))**2);k/=k.sum()
    y=np.concatenate([np.repeat(x[:1],n,0),x,np.repeat(x[-1:],n,0)])
    return np.stack([np.convolve(y[:,i],k,'valid') for i in range(x.shape[1])],1)
def pace(P):
    """Speed of the hips over the ground, m/s, with the sway of single steps smoothed away."""
    q=smooth(P[:,J['pelvis']][:,[0,2]],.2);return np.linalg.norm(np.gradient(q,1/FPS,axis=0),axis=1)
def feet(P):
    a=(P[:,[J['ankle_L'],J['ankle_R']]]+P[:,[J['ball_L'],J['ball_R']]])/2
    return np.stack([np.linalg.norm(np.gradient(smooth(a[:,i],.05),1/FPS,axis=0),axis=1) for i in (0,1)],1)
def runs(m,least):
    e=np.flatnonzero(np.diff(np.r_[0,m.astype(int),0]));return [(a,b) for a,b in zip(e[::2],e[1::2]) if b-a>=least*FPS]
def quiet(P):return runs((feet(P)<.12).all(1),1.)

def stand(P):
    """Standing: how far the hips wander, how often the weight changes feet, how often a foot is moved."""
    out=[]
    for a,b in quiet(P):
        if b-a<3*FPS:continue
        q=P[a:b]
        l,r=[(q[:,J['ankle_'+s]]+q[:,J['ball_'+s]])[:,[0,2]].mean(0)/2 for s in 'LR']
        d=r-l;w=np.linalg.norm(d);h=q[:,J['pelvis']][:,[0,2]]
        on=((h-l)@d)/w**2                                       # 0: hips over the left foot, 1: over the right
        on=smooth(on[:,None],.25)[:,0]
        side=0;shifts=0
        for v in on:
            now=1 if v>.6 else -1 if v<.4 else 0
            if now and side and now!=side:shifts+=1
            side=now or side
        head=q[:,J['head']]-q[:,J['neck']]
        out.append(dict(seconds=(b-a)/FPS,width=w,lean=float(on.mean()),wander=float(h.std(0).sum()*100),shifts=shifts,
            speed=float(np.linalg.norm(np.gradient(smooth(h,.1),1/FPS,axis=0),axis=1).mean()*100),
            nod=float(np.degrees(np.arctan2(np.linalg.norm(head[:,[0,2]]-head[:,[0,2]].mean(0),axis=1),head[:,1].mean())).mean())))
    return out
def go(P):
    """Setting off and stopping: seconds from standing to a steady pace and back, and which way the hips go before a foot lifts."""
    v=pace(P);f=feet(P);out=[]
    fast=runs(v>.8,.6)
    for a,b in quiet(P):
        for c,d in fast:
            top=np.median(v[c:d])
            if 0<=c-b<1.5*FPS and d-c>.6*FPS:                       # stands, then walks
                lift=next((t for t in range(max(a,b-30),c) if f[t].max()>.4),None)
                if lift is None:continue
                foot=int(f[lift].argmax());near=np.flatnonzero(v[lift:d]>.9*top)
                if not len(near):continue
                S=P[lift,J['ankle_L' if foot else 'ankle_R']]-P[lift,J['ankle_R' if foot else 'ankle_L']]      # towards the foot that stays
                S=S[[0,2]]/np.linalg.norm(S[[0,2]]);h=P[max(a,lift-60):lift+1,J['pelvis']][:,[0,2]]@S
                out.append(dict(kind='start',at=lift/FPS,top=float(top),seconds=float(near[0]/FPS),first='LR'[foot],
                    away=float((h[0]-h.min())*100),onto=float((h[-1]-h.min())*100)))
            if 0<=a-d<1.5*FPS:                                      # walks, then stands
                last=np.flatnonzero(v[c:a]>.9*top)
                if len(last):out.append(dict(kind='stop',at=a/FPS,top=float(top),seconds=float((a-c-last[-1])/FPS)))
    return out
def _one(r):
    P=capture.glb(people.path(r));return r,stand(P),go(P)
def rows(which):
    want=[r for r in people.index() if r['id'].split('-')[0] in which];people.fetch(want);return want
def show(d):return ' '.join(f'{k} {v:.2f}' if isinstance(v,float) else f'{k} {v}' for k,v in d.items())
if __name__=='__main__':
    mode=sys.argv[1]
    want=rows(WAIT) if mode=='stand' else rows(GO)+people.clips()
    if mode=='go':people.fetch(want)
    with ProcessPoolExecutor(4) as x:
        for r,s,g in x.map(_one,want):
            for d in (s if mode=='stand' else g):print(r['id'][:34].ljust(35),show(d))
