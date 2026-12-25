"""Cut a walk into strides and describe each stride by numbers any skeleton can give.

A stride runs from one heel strike to the next of the same foot ("near" side; the other is "far").
Lengths are divided by leg length and speeds by sqrt(g*leg), so tall and short bodies compare."""
import numpy as np
from scipy.signal import butter,sosfiltfilt,find_peaks
from capture import J

FPS=60.;G=9.81;N=50            # samples in a stride
CURVES=['thigh','knee','shank','foot','thigh_out','far_thigh','far_knee','far_foot',
        'pelvis_turn','pelvis_drop','lean','sway','shoulder_turn','shoulder_drop','head_nod',
        'arm','arm_out','elbow','far_arm','far_elbow',
        'rise','side','surge','ankle_up','ball_up','far_ankle_up','far_ball_up']
SCALARS=['speed','length','time','stance','double','width','step_ratio']

def smooth(x,cut=8.):
    return sosfiltfilt(butter(4,cut,fs=FPS,output='sos'),x,axis=0,padlen=min(27,len(x)-1))

def deg(a,b):return np.degrees(np.arctan2(a,b))
def level(a):return a-np.round((a.mean()-0)/360)*360

def strides(P,cut=8.,steady=True):
    """P[time, joint, xyz] to a list of dicts, one for each clean straight stride."""
    if len(P)<40:return []
    P=smooth(P,cut) if cut else P
    root=.5*(P[:,J['hip_L']]+P[:,J['hip_R']])
    ground=root*[1,0,1]
    # Heading over about one stride, so the sway of each step does not count as turning.
    late=np.minimum(np.arange(len(P))+30,len(P)-1);soon=np.maximum(np.arange(len(P))-30,0)
    ahead=ground[late]-ground[soon]
    pace=np.linalg.norm(ahead,axis=1)/((late-soon)/FPS)
    ahead/=np.maximum(np.linalg.norm(ahead,axis=1,keepdims=True),1e-6)
    out=[]
    leg=np.median([np.linalg.norm(P[:,J['hip_'+s]]-P[:,J['knee_'+s]],axis=1)+
                   np.linalg.norm(P[:,J['knee_'+s]]-P[:,J['ankle_'+s]],axis=1) for s in 'LR'])
    strike,lift={},{}
    for s in 'LR':
        strike[s]=find_peaks(np.einsum('ti,ti->t',P[:,J['ankle_'+s]]-root,ahead),distance=24,prominence=.12*leg)[0]
        lift[s]=find_peaks(-np.einsum('ti,ti->t',P[:,J['tip_'+s]]-root,ahead),distance=24,prominence=.12*leg)[0]
    for s,o in ('LR','RL'):
        for a,b in zip(strike[s],strike[s][1:]):
            if not 36<=b-a<=130:continue
            go=ground[b]-ground[a];dist=np.linalg.norm(go);fwd=go/max(dist,1e-6)
            off=[k for k in lift[s] if a<k<b];hit=[k for k in strike[o] if a<k<b];oth=[k for k in lift[o] if a<k<b]
            if not(len(off)==len(hit)==len(oth)==1) or not oth[0]<hit[0]<off[0]:continue
            turn=np.degrees(np.arccos(np.clip(ahead[a+5:b-4]@fwd,-1,1))).max()
            change=np.ptp(pace[a:b+1])/max(pace[a:b+1].mean(),1e-6)
            speed=dist/((b-a)/FPS)
            if speed<.4 or steady and (turn>12 or change>.28):continue
            sign=1 if s=='L' else -1
            up=np.array([0.,1.,0.]);left=np.cross(up,fwd)*sign     # towards the near side
            idx=np.linspace(a,b,N,endpoint=False)
            lo=np.floor(idx).astype(int);fr=(idx-lo)[:,None,None]
            Q=P[lo]*(1-fr)+P[lo+1]*fr
            f,l,u=Q@fwd,Q@left,Q[:,:,1]
            def at(n,side=None):
                k=J[n if side is None else n+'_'+side];return np.stack([f[:,k],l[:,k],u[:,k]],1)
            def seg(n,m,side):return at(m,side)-at(n,side)
            C={}
            def lim(side,pre):
                t,h,k=seg('hip','knee',side),seg('knee','ankle',side),seg('ankle','ball',side)
                C[pre+'thigh']=deg(t[:,0],-t[:,2]);C[pre+'shank']=deg(h[:,0],-h[:,2])
                C[pre+'knee']=C[pre+'thigh']-C[pre+'shank']
                C[pre+'foot']=deg(k[:,2],k[:,0]);C[pre+'thigh_out']=deg(t[:,1]*(1 if side==s else -1),-t[:,2])
                A,B=seg('shoulder','elbow',side),seg('elbow','wrist',side)
                C[pre+'arm']=deg(A[:,0],-A[:,2]);C[pre+'arm_out']=deg(A[:,1]*(1 if side==s else -1),-A[:,2])
                C[pre+'elbow']=np.degrees(np.arccos(np.clip((A*B).sum(1)/np.linalg.norm(A,axis=1)/np.linalg.norm(B,axis=1),-1,1)))
                C[pre+'ankle_up'],C[pre+'ball_up']=at('ankle',side)[:,2]/leg,at('ball',side)[:,2]/leg
            lim(s,'');lim(o,'far_')
            hip=at('hip',s)-at('hip',o);sh=at('shoulder',s)-at('shoulder',o)
            C['pelvis_turn'],C['pelvis_drop']=deg(hip[:,0],hip[:,1]),deg(hip[:,2],np.hypot(hip[:,0],hip[:,1]))
            C['shoulder_turn'],C['shoulder_drop']=deg(sh[:,0],sh[:,1]),deg(sh[:,2],np.hypot(sh[:,0],sh[:,1]))
            mid=.5*(at('hip',s)+at('hip',o));top=.5*(at('shoulder',s)+at('shoulder',o))
            trunk=top-mid;C['lean'],C['sway']=deg(trunk[:,0],trunk[:,2]),deg(trunk[:,1],trunk[:,2])
            h=at('head')-at('neck');C['head_nod']=deg(h[:,0],h[:,2])
            t=np.arange(N)/N
            C['rise']=(mid[:,2]-mid[:,2].mean())/leg
            x=mid[:,1]-np.interp(t,[0,1],[mid[0,1],root[b]@left])
            C['side']=(x-x.mean())/leg
            x=mid[:,0]-mid[0,0]-dist*t;C['surge']=(x-x.mean())/leg
            # A shoe's sole and a bare foot sit at different angles, so measure from mid-stance.
            for k,w in (('foot',slice(8,16)),('far_foot',slice(33,41))):C[k]=C[k]-np.median(C[k][w])
            for k,w in (('ankle_up',slice(8,16)),('far_ankle_up',slice(33,41))):C[k]=C[k]-np.median(C[k][w])
            floor=min(C['ball_up'].min(),C['far_ball_up'].min())
            for k in ('ball_up','far_ball_up'):C[k]=C[k]-floor
            foot=lambda i,side:P[i,J['ankle_'+side]]
            step=(foot(hit[0],o)-foot(a,s))@fwd
            S=dict(speed=speed/np.sqrt(G*leg),length=dist/leg,time=(b-a)/FPS/np.sqrt(leg/G),
                   stance=(off[0]-a)/(b-a),double=((oth[0]-a)+(off[0]-hit[0]))/(b-a),
                   width=abs((foot(hit[0],o)-foot(a,s))@left)/leg,step_ratio=step/dist)
            out.append(dict(side=s,start=int(a),end=int(b),leg=leg,mps=speed,scalars=S,
                            curves={k:C[k] for k in CURVES}))
    return out

def vector(st):
    return np.concatenate([[st['scalars'][k] for k in SCALARS]]+[st['curves'][k] for k in CURVES])
