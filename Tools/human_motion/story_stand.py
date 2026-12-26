"""A captured person waiting, on a story person's bones, as a loop for someone who keeps a stall.
    python story_stand.py RIG.npz OLDCLIP OUT.npz TAKE [--mirror] [--gesture] [--seconds 14]
Feet and posture are the present clip's, and so are the face, the breath and the fingers. --gesture lets the present clip's own arm
movement happen once a loop, on top of the captured one. --mirror swaps left and right, so that two people who stand like the same
captured person don't look it."""
import argparse
import numpy as np
import capture,people,still,walker
import on_body_stand as stand
from on_body import tidy
def turn(G):return G[...,:3,:3]
def locals_(G,names,par):
    return np.stack([np.linalg.inv(G[:,names.index(q)])@G[:,k] if q else G[:,k] for k,q in enumerate(par)],1)
def world(L,names,par):
    G=L.copy()
    for k,q in enumerate(par):
        if q:G[:,k]=G[:,names.index(q)]@L[:,k]
    return G
def main():
    a=argparse.ArgumentParser();a.add_argument('rig');a.add_argument('old');a.add_argument('out');a.add_argument('take');a.add_argument('--mirror',action='store_true');a.add_argument('--gesture',action='store_true');a.add_argument('--hold',choices=('pull','carry'));a.add_argument('--match',help='the clip she walks with, for --hold carry');a.add_argument('--seconds',type=float,default=14);a=a.parse_args()
    rig=dict(np.load(a.rig));names=[str(n) for n in rig['names']];par=[str(p) for p in rig['parents']];r=still.rows({a.take})[0];P,R=capture.glb(people.path(r),turns=True)
    if a.mirror:Z=np.diag([-1.,1,1]);P=P[:,walker.SWAP]*[-1,1,1];R=Z@R[:,[0,1,2,3,4,6,5]]@Z
    w=stand.window(P,a.seconds);G,i=stand.clip(P,R,w[1],w[2],rig,a.old);G=G[:-1];K=len(G);old=rig[a.old];old=old[:-1] if np.abs(old[0]-old[-1]).max()<.05 else old;O=locals_(old,names,par);L=locals_(G,names,par)
    n=max(1,round(K/len(O)));at=(np.arange(K)*n*len(O)/K);lo=at.astype(int);f=(at-lo)[:,None,None];face=lambda k:O[lo%len(O),k]*(1-f)+O[(lo+1)%len(O),k]*f
    body=('root','pelvis','spine','chest','neck','head','clavicle','upper','lower','hand','thigh','shin','foot','toe','patella','digit');begin=None
    for k,b in enumerate(names):
        if not b.startswith(body):M=face(k);M[:,:3,:3]=tidy(M[:,:3,:3]);L[:,k]=M
    if a.gesture:
        begin=int(.5*K) if K>10*60 else int(.3*K);t=np.arange(len(O));e=np.minimum(1,np.minimum(t,len(O)-1-t)/15.)[:,None,None]
        for k,b in enumerate(names):
            if b.startswith(('upper','lower','hand','digit')):
                q=turn(O[:1,k]);d=np.swapaxes(q,1,2)@turn(O[:,k]);d=tidy(np.eye(3)*(1-e)+d*e);s=slice(begin,begin+len(O));L[s,k,:3,:3]=L[s,k,:3,:3]@d
    if a.hold:                                                   # she waits with the cart's bar or the ice in her hands
        from story_walk import grip
        G=world(L,names,par);ri=np.linalg.inv(rig['rest']);D={b:turn(G[:,k]@ri[k]) for k,b in enumerate(names)};ref=None
        if a.match:m=np.load(a.match);k=list(m['names']).index('chest');k0=names.index('chest');g=m['walk'][0,k];ref=(g[:3,3],g[:3,:3]@rig['rest'][k0,:3,:3].T)
        grip(rig,a.hold,D,G[:,names.index('pelvis'),:3,3],chest0=ref)
        face=[b for b in names if not b.startswith(body)];W=L.copy()
        for k,b in enumerate(names):
            if par[k] and b not in face:W[:,k,:3,:3]=np.swapaxes(D[par[k]]@turn(rig['rest'][names.index(par[k])]),1,2)@D[b]@turn(rig['rest'][k])
        L=W
    G=world(L,names,par);G=np.concatenate([G,G[:1]]);real=rig['real'];feet=max(np.abs(G[:,names.index('foot'+s),:3,3]-G[0,names.index('foot'+s),:3,3]).max() for s in('_L','_R'))
    print(r['id'][:24],stand.report(G,names),i,'feet move %.3f cm'%feet,'gesture at %s'%(None if begin is None else '%.2f s'%(begin/60)));assert feet<.05
    np.savez(a.out,names=[b for b,q in zip(names,real) if q],walk=G[:,real],stride=0.,gesture=-1. if begin is None else begin/60,source='%s from %.2f s'%(r['id'],w[1]/60))
if __name__=='__main__':main()
