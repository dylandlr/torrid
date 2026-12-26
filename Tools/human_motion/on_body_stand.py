"""A captured person waiting, on Oakum's own bones, as a loop the game can play for standing.
    python on_body_stand.py RIG.npz OUT.npz [take] [seconds]
His feet stay where the present standing clip has them and his posture stays his own. What is added is how the person moved around
their own posture: weight from foot to foot, sway, breath, head and arms. Without `take` it lists what every take would give."""
import sys
import numpy as np
import capture,people,still
from capture import J,TURNS
from on_body import C,REAL,unit,frame,least,tidy,part
FPS=60;FADE=1.
PAIR=dict(pelvis='root',spine='upperback',chest='thorax',neck='lowerneck',head='head')

BEND=dict(neck=(1.5,2.),head=(4.,11.))                        # degrees from how he holds them now: nod or tilt, and turn
def limit(M,most):
    """turns no larger than `most` degrees; small ones stay as they are"""
    a=np.degrees(np.arccos(np.clip((np.trace(M,axis1=1,axis2=2)-1)/2,-1,1)));k=np.where(a>1e-6,most*np.tanh(a/most)/np.maximum(a,1e-6),1);return part(M,k)
def held(M,most):
    up=np.array([0,0,1.]);lean=least(up,M@up);return limit(lean,most[0])@limit(np.swapaxes(lean,1,2)@M,most[1])
def ease(R,s):
    """smooth a run of turns"""
    return tidy(still.smooth(R.reshape(len(R),-1),s).reshape(R.shape))
def window(P,seconds):
    """The stretch of quiet feet that is easiest to close into a loop: where it ends, the pose is nearest to where it began."""
    best=None
    for a,b in still.quiet(P):
        a+=12;b-=12;f=int(FADE*FPS)                              # the feet are still settling at both ends
        q=P[a:b]-P[a:b,[J['pelvis']]].mean(0)
        for i in range(f,len(q)-int(4*FPS),6):
            for j in range(i+int(4*FPS),len(q),6):
                if j-i>seconds*FPS:break
                gap=np.sqrt(((q[i]-q[j-1])**2).sum(-1).mean())+.3*np.sqrt((((q[i]-q[i-6])-(q[j-1]-q[j-7]))**2).sum(-1).mean())
                score=gap-.004*(j-i)/FPS                         # a longer loop is worth a slightly worse join
                if best is None or score<best[0]:best=(score,a+i,a+j,float(gap))
    return best
def loop(x,f):
    """x has f frames of run-in. They are faded over its last f frames, so the end runs into the beginning."""
    w=np.arange(f)/f;w=(w*w*(3-2*w)).reshape((f,)+(1,)*(x.ndim-1));y=x[f:].copy();y[-f:]=y[-f:]*(1-w)+x[:f]*w;return y

def clip(P,R,a,b,rig,old='A_Rigger_Stand'):
    f=int(FADE*FPS);P=still.smooth(P.reshape(len(P),-1),.05).reshape(P.shape);R=np.stack([ease(R[:,k],.05) for k in range(R.shape[1])],1)
    P=P[a-f:b];R=R[a-f:b]
    foot=lambda s:(P[:,J['ankle_'+s]]+P[:,J['ball_'+s]]).mean(0)/2
    across=(foot('L')-foot('R'))*[1,0,1];width=np.linalg.norm(across);x=across/width
    ahead=sum(P[:,J['ball_'+s]]-P[:,J['ankle_'+s]] for s in'LR').mean(0)*[1,0,1];z=ahead-x*(ahead@x);z/=np.linalg.norm(z);x=np.cross([0,1,0],z)
    F=np.stack([x,[0,1,0],z]);P=P@F.T;R=F@R
    names=list(rig['names']);par=dict(zip(names,rig['parents']));rest=rig['rest'];head=rest[:,:3,3];at0=dict(zip(names,rig[old][0,:,:3,3]))
    was={n:tidy(rig[old][0,k,:3,:3]@np.linalg.inv(rest[k,:3,:3])) for k,n in enumerate(names)};leg=np.median(sum(np.linalg.norm(P[:,J[u+'_L']]-P[:,J[w+'_L']],axis=1) for u,w in(('hip','knee'),('knee','ankle'))))
    legs={s:np.linalg.norm(at0['shin'+s]-at0['thigh'+s])+np.linalg.norm(at0['foot'+s]-at0['shin'+s]) for s in REAL.values()}
    size=legs['_L']/100/leg;wide=min(1.,abs(at0['foot_L'][0]-at0['foot_R'][0])/100/width)
    D={'root':was['root']};K=b-a
    for n,q in PAIR.items():
        r=R[:,TURNS.index(q)];d=r@tidy(r.mean(0)).T;D[n]=C@tidy(loop(d,f))@C.T@was[n]
    # His collar covers his throat only while the neck stays near its own place, and nodding opens it, so that is eased off towards a limit
    for n,q in(('neck','chest'),('head','neck')):D[n]=D[q]@was[q].T@held(was[q]@np.swapaxes(D[q],1,2)@D[n]@was[n].T,BEND[n])@was[n]
    for S_,s in REAL.items():
        r=R[:,TURNS.index(('l' if S_=='L' else 'r')+'clavicle')];D['clavicle'+s]=C@tidy(loop(r@tidy(r.mean(0)).T,f))@C.T@was['clavicle'+s]
        for n,(u,w) in dict(upper=('shoulder','elbow'),lower=('elbow','wrist')).items():
            d=unit(P[:,J[w+'_'+S_]]-P[:,J[u+'_'+S_]]);D[n+s]=C@tidy(loop(least(unit(d.mean(0)),d),f))@C.T@was[n+s]
    h=P[:,J['pelvis']]-P[:,J['pelvis']].mean(0);h=loop(h,f)*[size*wide,0,size]*100;pel=at0['pelvis']+h@C.T
    # hips as high as both legs allow at the length they have today: the leg that carries him stays as it is, the other bends
    top=np.full((2,K),0.)
    for k,s in enumerate(REAL.values()):
        hip=pel+np.einsum('tij,j->ti',D['pelvis'],head[names.index('thigh'+s)]-head[names.index('pelvis')]);L=np.linalg.norm(at0['foot'+s]-at0['thigh'+s])
        d=at0['foot'+s]-hip;top[k]=at0['foot'+s][2]+np.sqrt(L**2-d[:,0]**2-d[:,1]**2)-hip[:,2]
    pel[:,2]+=-.15*np.log(np.exp(-top/.15).sum(0))                # the lower of the two, without a corner
    for s in REAL.values():
        A=np.linalg.norm(head[names.index('shin'+s)]-head[names.index('thigh'+s)]);B=np.linalg.norm(head[names.index('foot'+s)]-head[names.index('shin'+s)])
        hip=pel+np.einsum('tij,j->ti',D['pelvis'],head[names.index('thigh'+s)]-head[names.index('pelvis')]);v=at0['foot'+s]-hip;L=np.linalg.norm(v,axis=1);v/=L[:,None]
        bend=(at0['shin'+s]-at0['thigh'+s])+(at0['shin'+s]-at0['foot'+s]);n=unit(bend-v*(v@bend)[:,None]);u=(L**2+A**2-B**2)/(2*L);knee=hip+v*u[:,None]+n*np.sqrt(np.maximum(A**2-u**2,0))[:,None]
        r0=bend;D['thigh'+s]=frame(knee-hip,(knee-hip)+(knee-at0['foot'+s]))@frame(at0['shin'+s]-at0['thigh'+s],r0).T@was['thigh'+s]
        D['shin'+s]=frame(at0['foot'+s]-knee,(knee-hip)+(knee-at0['foot'+s]))@frame(at0['foot'+s]-at0['shin'+s],r0).T@was['shin'+s]
        D['foot'+s]=np.tile(was['foot'+s],(K,1,1));D['toe'+s]=np.tile(was['toe'+s],(K,1,1));L=np.swapaxes(D['thigh'+s],1,2)@D['shin'+s];D['patella'+s]=D['thigh'+s]@part(L,.48)
    D['root']=np.tile(was['root'],(K,1,1));at={};G=np.zeros((K,len(names),4,4));G[...,3,3]=1
    for k,n in enumerate(names):
        q=par[n]
        if n not in D:D[n]=D[q]@was[q].T@was[n]
        at[n]=np.tile(at0[n],(K,1)) if not q else pel if n=='pelvis' else at[q]+np.einsum('tij,j->ti',D[q],head[k]-head[names.index(q)])
        G[:,k,:3,:3]=D[n]@rest[k,:3,:3];G[:,k,:3,3]=at[n]
    miss=max(np.abs(at['foot'+s]-at0['foot'+s]).max() for s in REAL.values());return np.concatenate([G,G[:1]]),dict(feet_moved_cm=round(float(miss),3),wide=round(float(wide),2))
def report(G,names):
    p=lambda n:G[:,names.index(n),:3,3];r=lambda n:np.ptp(p(n),axis=0).round(1).tolist()
    v=np.linalg.norm(np.diff(G[:,:,:3,3],axis=0),axis=2);j=np.linalg.norm(np.diff(G[:,:,:3,3],n=2,axis=0),axis=2);e=np.linalg.norm((G[1]-G[0]-(G[-1]-G[-2]))[:,:3,3],axis=1)
    return dict(seconds=round((len(G)-1)/FPS,1),hips=r('pelvis'),head=r('head'),hands=(r('hand_L'),r('hand_R')),jolt=round(float(j.max()),2),join=round(float(e.max()),2))
if __name__=='__main__':
    rig=np.load(sys.argv[1]);names=list(rig['names']);want=sys.argv[3] if len(sys.argv)>3 else None;sec=float(sys.argv[4]) if len(sys.argv)>4 else 14
    for r in still.rows({want} if want else still.WAIT):
        P,R=capture.glb(people.path(r),turns=True);w=window(P,sec)
        if w is None:print(r['id'][:30],'nothing long enough');continue
        G,i=clip(P,R,w[1],w[2],rig);print(r['id'][:30].ljust(31),'from %.1f s, gap %.3f'%(w[1]/FPS,w[3]),report(G,names),i)
        if want:np.savez(sys.argv[2],names=rig['names'],walk=G,stride=0.,source='%s from %.2f s'%(r['id'],w[1]/FPS))
