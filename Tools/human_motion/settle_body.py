"""Oakum setting off, walking and stopping on his own bones, as the game moves him: a run of poses for film_body.py.
    python settle_body.py RIG.npz WALK.npz STAND.npz OUT.npz now|steps [seconds he walks]
`now` is what the game does today, `steps` the proposal in settle_steps.py. The floor is flat."""
import sys
import numpy as np
from scipy.spatial.transform import Rotation as Q
import settle_steps as ss
from on_body import low,unit,frame,part
TURN=np.array([-1,-1,1.]);SPARE=.4
def world(P,par):
    R=[];t=[]
    for k,p in enumerate(par):
        q=Q.from_quat(P[1][k])
        if p<0:R.append(q);t.append(P[0][k])
        else:t.append(t[p]+R[p].apply(P[0][k]));R.append(R[p]*q)
    G=np.tile(np.eye(4),(len(par),1,1));G[:,:3,:3]=[r.as_matrix() for r in R];G[:,:3,3]=t;return G
class Legs:
    def __init__(s,rig):s.rig=rig;s.n=n=[str(x) for x in rig['names']];s.rest=rig['rest'];s.par=[n.index(str(p)) if str(p) in n else -1 for p in rig['parents']]
    def under(s,k):
        out=[k]
        for j,p in enumerate(s.par):
            if p in out:out.append(j)
        return out
    def turnof(s,G,b):k=s.n.index(b);return G[k,:3,:3]@s.rest[k,:3,:3].T
    def reach(s,G,x,f):return np.linalg.norm(x-G[s.n.index('thigh'+f),:3,3])-(s.len(f)-SPARE)
    def len(s,f):p=lambda b:s.rest[s.n.index(b+f),:3,3];return np.linalg.norm(p('thigh')-p('shin'))+np.linalg.norm(p('shin')-p('foot'))
    def solve(s,G,balls,down):
        """balls: where each ball of the foot goes, armature cm; the height comes from the boot's own sole"""
        G=G.copy();plan=[];drop=0
        for i,f in enumerate(('_L','_R')):
            foot,toe=(s.n.index(b+f) for b in('foot','toe'));A=G[foot,:3,3].copy();B=G[toe,:3,3].copy();x=A-B+balls[i];D={b+f:s.turnof(G,b+f)[None] for b in('foot','toe')}
            y=low(D,x[2:3],s.rig,f)[0];lift=-y if down[i] else max(0,-y);x[2]+=lift;ball=balls[i]+[0,0,lift];H=np.eye(3)
            if s.reach(G,x,f)>0:                                 # the heel comes up over the ball until the leg reaches
                for a in np.radians(np.arange(.5,55.1,.5)):
                    H=Q.from_rotvec([a,0,0]).as_matrix();y=ball+H@(x-ball)
                    if s.reach(G,y,f)<=0:break
                x=y
            drop=max(drop,s.need(G,x,f));plan.append((x,H,ball))
        up=[k for k in range(len(s.n)) if s.n[k]!='root'];G[up,2,3]-=drop
        for (x,H,ball),f in zip(plan,('_L','_R')):
            k={b:s.n.index(b+f) for b in('thigh','shin','foot','toe','patella')};hip,knee,ank=(G[k[b],:3,3].copy() for b in('thigh','shin','foot'))
            a=np.linalg.norm(s.rest[k['shin'],:3,3]-s.rest[k['thigh'],:3,3]);b=np.linalg.norm(s.rest[k['foot'],:3,3]-s.rest[k['shin'],:3,3]);v=x-hip;L=min(np.linalg.norm(v),a+b-.01);v=unit(v);x=hip+v*L
            pole=(knee-hip)+(knee-ank)
            if np.linalg.norm(pole)<1:pole=np.array([0,-1.,0])
            u=(L*L+a*a-b*b)/(2*L);n=unit(pole-v*(v@pole));new=hip+v*u+n*np.sqrt(max(a*a-u*u,0));old=unit(ank-hip);m=unit(pole-old*(old@pole))
            q0,q1=frame(knee-hip,m),frame(new-hip,n);w0,w1=frame(ank-knee,m),frame(x-new,n)
            thigh=q1@q0.T@s.turnof(G,'thigh'+f);shin=w1@w0.T@s.turnof(G,'shin'+f);foot=H@s.turnof(G,'foot'+f);G[k['toe'],:3,3]=x+H@(G[k["toe"],:3,3]-ank)
            for b,R,p in(('thigh',thigh,hip),('shin',shin,new),('foot',foot,x),('patella',thigh@part((thigh.T@shin)[None],.48)[0],None)):
                j=k[b];G[j,:3,:3]=R@s.rest[j,:3,:3]
                if p is not None:G[j,:3,3]=p
            j=k['patella'];G[j,:3,3]=hip+thigh@(s.rest[j,:3,3]-s.rest[k['thigh'],:3,3])
        return G,drop
    def need(s,G,x,f):
        h=G[s.n.index('thigh'+f),:3,3];d=x-h;L=s.len(f)-SPARE;return max(0,-d[2]-np.sqrt(max(L*L-d[0]**2-d[1]**2,0)))
def run(rig,walk,stand,how,seconds,first=0.,before=1.,after=1.6):
    body=ss.Body(rig,walk,stand);legs=Legs(rig);s=(ss.Now if how=='now' else ss.Steps)(body,first);x=v=0.;G=[];travel=[];drops=[];balls=[]
    for k in range(int((before+seconds+after)*60)):
        t=k/60;go=before<=t<before+seconds;v+=((ss.WALK if go else 0.)-v)*min(1,ss.EASE*ss.DT);x+=v*ss.DT;F,o=s.step(t,x,v,0.,go);at=getattr(s,'x',x)
        P=ss.mix(body.stand.at(t/(body.stand.n*ss.DT)),body.walk.at(s.phase),s.move);g=world(P,legs.par);g[1:,1,3]-=at-x
        b=[(q[0]-[0,x,0])*TURN for q in o];g,d=legs.solve(g,b,[q[2] for q in o]);G.append(g);travel.append(x);drops.append(d);balls.append([g[legs.n.index('toe'+f),:3,3]*TURN+[0,x,0] for f in('_L','_R')])
    return np.array(G),np.array(travel),np.array(drops),np.array(balls)
if __name__=='__main__':
    rig=np.load(sys.argv[1]);sec=float(sys.argv[6]) if len(sys.argv)>6 else 2.4;G,travel,drops,balls=run(rig,np.load(sys.argv[2])['walk'],np.load(sys.argv[3])['walk'],sys.argv[5],sec)
    names=[str(x) for x in rig['names']];p=G[:,:,:3,3]+np.c_[0*travel,-travel,0*travel][:,None];j=np.linalg.norm(np.diff(p,n=2,axis=0),axis=2)
    for n in('pelvis','head','shin_L','shin_R','foot_L','foot_R','hand_L'):print(n,'hardest jolt %.1f cm a frame, at %.2f s'%(j[:,names.index(n)].max(),j[:,names.index(n)].argmax()/60))
    print('hips lowered at most %.1f cm'%drops.max());np.savez(sys.argv[4],names=rig['names'],walk=np.concatenate([G,G[-1:]]),stride=0.,travel=travel)
