"""One stride of a captured person's walk on Oakum's own bones, as a loop the game can play.
    python on_body.py RIG.npz OUT.npz [person] [metres a second]
RIG.npz comes from rig_dump.py: rest matrices and the present clips. OUT.npz holds a matrix for every bone and frame.
The game plays one stride by the distance walked, and shares its phase with the sprint, so the clip is one stride long, moves at an
even pace, and brings each foot forward at the same phase as the present walk.
The rig's _L bones are on his RIGHT. Armature: centimetres, z up, facing -y."""
import copy,sys
import numpy as np,people,selfplay as sp,walker,capture,measure
from capture import J
C=np.array([[1.,0,0],[0,0,-1],[0,1,0]])                       # ours (left, up, ahead, metres) to the armature
REAL={'L':'_R','R':'_L'}                                      # his real side to the rig's name for it

def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
def frame(a,b):
    """axes from a bone's direction and the way its hinge bends"""
    x=unit(a);y=unit(b-x*np.sum(x*b,-1,keepdims=True));return np.stack([x,y,np.cross(x,y)],-1)
def least(a,b):
    """the smallest turn that takes direction a to b"""
    a,b=np.broadcast_arrays(unit(a),unit(b));v=np.cross(a,b);c=np.sum(a*b,-1);K=np.zeros(a.shape[:-1]+(3,3))
    K[...,0,1],K[...,0,2],K[...,1,0],K[...,1,2],K[...,2,0],K[...,2,1]=-v[...,2],v[...,1],v[...,2],-v[...,0],-v[...,1],v[...,0]
    return np.eye(3)+K+K@K/(1+c)[...,None,None]
def tidy(M):u,_,v=np.linalg.svd(M);return u@v
def part(M,k):
    """a share k of a turn"""
    c=np.clip((np.trace(M,axis1=-2,axis2=-1)-1)/2,-1,1);t=np.arccos(c);a=np.stack([M[...,2,1]-M[...,1,2],M[...,0,2]-M[...,2,0],M[...,1,0]-M[...,0,1]],-1)
    n=np.linalg.norm(a,axis=-1);a=a/np.maximum(n,1e-9)[...,None];K=np.zeros(M.shape)
    K[...,0,1],K[...,0,2],K[...,1,0],K[...,1,2],K[...,2,0],K[...,2,1]=-a[...,2],a[...,1],a[...,2],-a[...,0],-a[...,1],a[...,0]
    t=(t*k)[...,None,None];return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*(K@K)

def singles(P,R,ss):
    """every left-to-left stride of a capture as a take of its own, with the size of the gap where it closes"""
    for s in [s for s in ss if s['side']=='L']:
        o=[q for q in ss if q['side']=='R' and s['start']<q['start']<s['end']]
        if not o:continue
        a,b=s['start'],s['end'];root=.5*(P[:,J['hip_L']]+P[:,J['hip_R']]);q=P-root[:,None]
        yield walker.take(P,R,[s,o[0]]),float(np.sqrt(((q[a]-q[b])**2).sum(-1).mean()))

def between(a,b,k):
    """two strides of the same person in the same walk, k of the way from one to the other"""
    n=a['n'];u=np.arange(n)/n*b['n'];lo=u.astype(int);f=u-lo
    ring=lambda q:q[...,lo]*(1-f)+q[...,(lo+1)%b['n']]*f
    h=np.concatenate([b['hips'],b['hips'][:1]+[0,0,b['far']]]);h=h[lo]*(1-f)[:,None]+h[lo+1]*f[:,None];mix=lambda x,y:x*(1-k)+y*k
    c=np.interp(np.arange(n+1)/n*b['n'],np.arange(b['n']+1),b['clock'])
    return dict(a,trunk=mix(a['trunk'],ring(b['trunk'])),limb=[mix(x,ring(y)) for x,y in zip(a['limb'],b['limb'])],hips=mix(a['hips'],h),clock=mix(a['clock'],c),
        **{q:mix(a[q],b[q]) for q in('far','stance','half','froude')})

def bones(P,info,rig):
    """P: one stride of joints, without its travel. Returns a turn for every bone from rest, and where the pelvis is."""
    names=list(rig['names']);head=dict(zip(names,rig['rest'][:,:3,3]));K=len(P);at=info['at']
    T=info['frames'];lo=np.minimum(at.astype(int),T-1);f=(at-lo)[:,None,None];hi=(lo+1)%T
    even=lambda M:C@tidy(M[lo]*(1-f)+M[hi]*f)@C.T
    p={j:P[:,J[j]]@C.T*100 for j in J};D={b:even(info['turn'][b]) for b in walker.TRUNK};D['root']=np.tile(np.eye(3),(K,1,1))
    for S,s in REAL.items():
        h=lambda b:head[b+s]
        hip,kn,an=p['hip_'+S],p['knee_'+S],p['ankle_'+S];bend=(kn-hip)+(kn-an);r0=(h('shin')-h('thigh'))+(h('shin')-h('foot'))
        D['thigh'+s]=frame(kn-hip,bend)@frame(h('shin')-h('thigh'),r0).T
        D['shin'+s]=frame(an-kn,bend)@frame(h('foot')-h('shin'),r0).T
        D['foot'+s],D['toe'+s]=even(info['parts']['foot_'+S]),even(info['parts']['toe_'+S])
        D['clavicle'+s]=even(info['parts']['collar_'+S])
        for b,q,(u,w),(a,c) in(('upper','clavicle',('shoulder','elbow'),('upper','lower')),('lower','upper',('elbow','wrist'),('lower','hand'))):
            now=np.einsum('tij,j->ti',D[q+s],h(c)-h(a));D[b+s]=least(now,p[w+'_'+S]-p[u+'_'+S])@D[q+s]
        L=np.swapaxes(D['thigh'+s],1,2)@D['shin'+s];D['patella'+s]=D['thigh'+s]@part(L,.48)      # as in player_body.py
    return D,p['pelvis']

def booted(rig):
    """his body with the sole of the boot he really wears"""
    v=rig['boots']@rig['bootw'][:3,:3].T+rig['bootw'][:3,3];w=rig['boottoe'];w=w[:,1]/np.maximum(w.sum(1),1e-6);rows=[]
    for a in np.arange(-8.2,22.2,1.6):
        k=np.where(abs(-v[:,1]-a)<.8)[0]
        if len(k):q=k[v[k,2]<=v[k,2].min()+.15];rows.append((-v[q,1].mean()/100,v[q,2].min()/100,w[q].mean()))
    b=copy.copy(walker.OAKUM);b.sole=np.array(rows);return b

SPARE=.010                                    # metres a leg stays short of full stretch. Pinned there, the knee gives with a jolt as the heel lands
CLEAR=1.5                                     # cm between the sole and the ground at the middle of the swing; people clear 1 to 2
def low(D,ankle,rig,s):
    """lowest point of the real boot, frame by frame, in cm"""
    v=rig['boots']@rig['bootw'][:3,:3].T+rig['bootw'][:3,3];w=rig['boottoe'];k=((v[:,0]>0)==(s=='_R'))&(w.sum(1)>.98);v=v[k];w=(w[k,1]/w[k].sum(1))[:,None]
    names=list(rig['names']);h=lambda b:rig['rest'][names.index(b+s),:3,3];f,t=D['foot'+s],D['toe'+s]
    ball=np.einsum('tij,j->ti',f,h('toe')-h('foot'));q=np.einsum('tij,vj->tvi',f,v-h('foot'))*(1-w)+(ball[:,None]+np.einsum('tij,vj->tvi',t,v-h('toe')))*w
    return ankle+q[...,2].min(1)
def sink(P,wide=8):
    """Lower the hips, softly, wherever a leg would have to be longer than it is. People's hips are lowest there too, as the heel lands."""
    P=P.copy();K=len(P);top=walker.OAKUM.thigh+walker.OAKUM.shank-SPARE;need=np.zeros(K);feet=[J[j+S] for j in('ankle_','ball_','tip_') for S in'LR']
    for S in'LR':
        d=P[:,J['ankle_'+S]]-P[:,J['hip_'+S]];need=np.maximum(need,-d[:,1]-np.sqrt(np.maximum(top**2-d[:,0]**2-d[:,2]**2,0)))
    q=np.max([np.roll(need,k) for k in range(-wide,wide+1)],0);w=np.hanning(2*wide+3)[1:-1];w/=w.sum();q=sum(np.roll(q,k-wide)*w[k] for k in range(2*wide+1))
    P[:,[j for j in range(P.shape[1]) if j not in feet],1]-=q[:,None];return P,float(q.max()*100)
def knees(P):
    A=walker.OAKUM.thigh;B=walker.OAKUM.shank
    for S in'LR':
        h,k,a=(P[:,J[j+S]] for j in('hip_','knee_','ankle_'));x=a-h;L=np.linalg.norm(x,axis=1);x=x/L[:,None];R=np.minimum(L,A+B-.001);u=(R**2+A**2-B**2)/(2*R)
        n=k-h;n=unit(n-x*np.sum(n*x,1,keepdims=True));P[:,J['knee_'+S]]=h+x*u[:,None]+n*np.sqrt(np.maximum(A**2-u**2,0))[:,None]
    return P
def settle(P,D,rig,stance):
    """Stand the real boot on the ground, and keep it clear of the ground in the air. The knee gives; hips and foot angles stay."""
    P=P.copy();K=len(P);most=0
    for f,(S,s) in enumerate(REAL.items()):
        y=low(D,P[:,J['ankle_'+S],1]*100,rig,s);ph=(np.arange(K)/K-.5*f)%1;p=np.clip((ph-stance)/(1-stance),0,1)
        want=np.where(p>0,np.maximum(0,CLEAR*np.minimum(1,np.minimum(p/.25,(1-p)/.12))),0);d=np.where(p>0,want+.35*np.logaddexp(0,(y-want)/.35)-y,-y)
        q=np.array([.25,.5,.25]);e=np.convolve(np.r_[d[-1:],d,d[:1]],q,'valid');d=np.where(p>0,np.maximum(e,-y),d);most=max(most,abs(d).max())
        for j in('ankle_','ball_','tip_'):P[:,J[j+S],1]+=d/100
    P,down=sink(P)
    return knees(P),(round(float(most),1),round(down,1))

def clip(t,crowd,rig,mps,old='A_Rigger_Walk'):
    P,info=walker.like(crowd,t,mps,loops=1,body=booted(rig));K=len(P);far=info['stride'];phase=np.arange(K)/K
    D,_=bones(P,info,rig);P,moved=settle(P,D,rig,info['release'])
    whole=np.concatenate([P+[0,0,far*i] for i in range(4)])
    G,q=fit(P,info,rig,far,old);return G,far*100,whole,dict(boots_and_hips_moved_cm=moved,**q)
def fit(P,info,rig,far,old):
    """joints of one stride onto his bones, in step with a present clip"""
    K=len(P);phase=np.arange(K)/K
    names=list(rig['names']);par=dict(zip(names,rig['parents']));rest=rig['rest'];was=rig[old][:-1]@np.linalg.inv(rest)
    Q=P-phase[:,None,None]*[0,0,far];mid=.5*(Q[:,J['hip_L'],2]+Q[:,J['hip_R'],2]).mean();Q=Q-[0,0,mid]
    # each foot furthest ahead at the same phase as in the present clip
    ahead=lambda y:np.angle(np.sum(y*np.exp(-2j*np.pi*np.arange(len(y))/len(y))))/(2*np.pi)
    i={S:names.index('foot'+s) for S,s in REAL.items()};d=np.array([ahead(Q[:,J['ankle_'+S],2])-ahead(-rig[old][:-1,i[S],1,3]) for S in'LR']);d=(d+.5)%1-.5
    shift=int(round(np.mean(d)*K));D,pel=bones(Q,info,rig);roll=lambda x:np.roll(x,shift,0);D={b:roll(x) for b,x in D.items()};pel=roll(pel);Q=roll(Q)
    # Where a marker sat on the captured neck shows as a tilt that never goes away, and the head tilts back against it. Keep how they
    # move; take how they are held from the present clip.
    for b in('neck','head'):
        own=tidy(D[b].mean(0));held=tidy(was[:,names.index(b),:3,:3].mean(0));D[b]=D[b]@own.T@held
    # hands, fingers and coat flaps keep the present clip's own turns against their parent
    u=np.arange(K)/K*len(was);lo=u.astype(int);f=(u-lo)[:,None,None]
    for b in names:
        if b in D:continue
        g=was[:,names.index(b),:3,:3];q=was[:,names.index(par[b]),:3,:3];L=np.swapaxes(q,1,2)@g
        D[b]=D[par[b]]@tidy(L[lo%len(was)]*(1-f)+L[(lo+1)%len(was)]*f)
    G=np.zeros((K,len(names),4,4));G[...,3,3]=1;head=rest[:,:3,3];at={}
    for n,b in enumerate(names):
        q=par[b]
        at[b]=np.zeros((K,3))+head[n] if not q else (pel if b=='pelvis' else at[q]+np.einsum('tij,j->ti',D[q],head[n]-head[names.index(q)]))
        G[:,n,:3,:3]=D[b]@rest[n,:3,:3];G[:,n,:3,3]=at[b]
    G=np.concatenate([G,G[:1]]);miss={j:float(np.linalg.norm(at[b+s]-Q[:,J[j+'_'+S]]@C.T*100,axis=1).max()) for S,s in REAL.items() for j,b in(('hip','thigh'),('knee','shin'),('ankle','foot'),('ball','toe'),('shoulder','upper'),('elbow','lower'),('wrist','hand'))}
    return G,dict(frames=K,shift=shift,apart=float(abs(d[0]-d[1])),miss=max(miss.values()),worst=max(miss,key=miss.get))

if __name__=='__main__':
    rig=np.load(sys.argv[1]);who=int(sys.argv[3]) if len(sys.argv)>3 else 43;mps=float(sys.argv[4]) if len(sys.argv)>4 else 1.5
    dev,_=people.split(people.load());st,ch,on,tk=sp.gather(dev);crowd=walker.Crowd(ch);j=sp.Judge(on);rows={r['id']:r for r in people.clips()};best=[]
    M=np.array([np.nanmedian([s['feel'][8:13] for s in ss],0) for ss in on.values()])
    for c in sorted({s['clip'] for s in dev[who]}):
        P,R=capture.glb(people.path(rows[c]),turns=True)
        tk1=[(str(n),t) for n,(t,gap) in enumerate(singles(P,R,[s for s in dev[who] if s['clip']==c])) if gap<.04]
        tk1+=[('%s to %s, %.2f'%(tk1[n][0],tk1[n+1][0],k),between(tk1[n][1],tk1[n+1][1],k)) for n in range(len(tk1)-1) for k in(.25,.5,.75)]
        for n,t in tk1:
            Q,i=walker.like(crowd,t,mps);ss=sp.judged(Q)
            if not ss:continue
            a=np.median([j.both(s) for s in ss],0);e=100*np.mean(M<np.nanmedian([s['feel'][8:13] for s in ss],0),0)
            print(c,'stride',n.ljust(12),'own pace %.2f'%(t['froude']*sp.G_),'judge',a.round(2),'left against right, percentile of people',e.round().astype(int),'slide %.3f'%walker.slide(Q,i))
            # a loop repeats the same limp at every step, so nothing rarer than one person in ten
            best.append((9*(e[:3].max()>90)+a[0]+.4*a[1]+.01*np.mean(abs(e[:3]-50)),c,n,t))
    _,c,n,t=min(best,key=lambda b:b[0]);G,far,whole,i=clip(t,crowd,rig,mps);ss=sp.judged(whole);print('taken:',c,'stride',n,'length %.1f cm'%far,i)
    print('finished clip: judge',np.median([j.both(s) for s in ss],0).round(2),'left against right',(100*np.mean(M<np.nanmedian([s['feel'][8:13] for s in ss],0),0)).round().astype(int),{k:round(float(np.median([s['scalars'][k] for s in ss])),3) for k in measure.SCALARS})
    assert i['miss']<1.,'the bones do not land where the walk put the joints'
    np.savez(sys.argv[2],names=rig['names'],walk=G,stride=far,source='%s stride %s'%(c,n))
