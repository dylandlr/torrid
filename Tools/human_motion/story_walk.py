"""Walks for the ice porter on her own bones: walking empty, pulling her cart, and carrying a block of ice.
    python story_walk.py RIG.npz OUTDIR [person]
RIG.npz comes from story_rig.py. One captured person's stride, kept whole, gives legs, hips and trunk. Where her hands are busy they
hold what the game puts in front of her: the cart's handle bar (DrawCart in Porter.inl) or the ice (DrawIce), which rides on her chest.
Without `person` every person kept for making walks is tried."""
import os,pickle,sys
import numpy as np
import capture,on_body,people,walker
import selfplay as sp
from capture import J
from on_body import REAL,frame,least,unit,part
FAST=1.0028/(54/60);SLOW=FAST/1.2                             # m/s: her haul and her carry legs in Porter.inl
def body(rig):
    n=list(rig['names']);h=lambda b:rig['rest'][n.index(b),:3,3];c=lambda v:(v[0]/100,v[2]/100,-v[1]/100);z=np.zeros(3)
    f=h('foot_R');crown=h('head')+[0,0,(h('head')-h('neck'))[2]*2.6]
    return walker.Body(hip=c(h('thigh_R')),knee=c(h('shin_R')),ankle=c(f),ball=c(h('toe_R')),tip=c(h('toe_R')+[0,-6,0]),pelvis=c(h('pelvis')),waist=c(h('spine')),thorax=c(h('chest')),
        neck=c(h('neck')),crown=c(crown),collar=c(h('clavicle_R')),shoulder=c(h('upper_R')),elbow=c(h('lower_R')),wrist=c(h('hand_R')),sole=[(-.05,.001,0),(0,.002,0),(.05,.0005,0),(.11,.001,0),(.14,.008,0)])

def about(axis,deg):
    a=np.radians(deg);x,y,z=axis;K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]);return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
def hand_axes(rig,s):
    """rest: along the fingers, towards the thumb, out of the palm"""
    n=list(rig['names']);h=lambda b:rig['rest'][n.index(b+s),:3,3]
    f=unit(sum(h('digit%d_0'%k) for k in(1,2,3,4))/4-h('hand'));t=h('digit1_0')-h('digit4_0');t=unit(t-f*(t@f));p=np.cross(f,t)
    return np.stack([f,t,p if s=='_R' else -p],1)                # a left hand's palm is fingers x thumb; `_R` is her left

# where each wrist goes and how the hand lies (fingers, thumb), for the hand on her left; the right one is its mirror
HOLD=dict(pull=dict(wrist=(27.5,-20.8,104.4),fingers=(-.05,-.95,-.22),thumb=(-1,.02,0),lean=6.,twist=.35,curl=(48,62,40),elbow=(.45,1.,-.55),chest=False),
          carry=dict(wrist=(16.5,-27.,93.6),fingers=(-.62,-.78,.06),thumb=(.75,-.62,.1),lean=-2.5,twist=.4,curl=(-2,0,2),elbow=(.35,.8,-1.),chest=True))
def busy(rig,how):
    """bones() from on_body, with the trunk quieter and leaning, and both hands on what she holds"""
    def go(P,info,rig_):
        D,pel=on_body._bones(P,info,rig_);go.reach=grip(rig,how,D,pel,go.first);return D,pel
    go.first=0;go.reach=None;return go
def grip(rig,how,D,pel,first=0,chest0=None):
    """first: the frame the finished clip will begin with. There what she carries hangs exactly where the game puts it on her chest.
    chest0: place and turn of the chest in that frame, when another clip has settled where it hangs"""
    names=list(rig['names']);head=dict(zip(names,rig['rest'][:,:3,3]));o=HOLD[how];K=len(pel);most=0
    for b,share in(('spine',.6),('chest',1.)):
        M=D[b];mean=on_body.tidy(M.mean(0));sway=part(mean.T@M,o['twist']);D[b]=np.einsum('ij,tjk->tik',about((1,0,0),o['lean']*share)@mean,sway)
    # the trunk faces ahead when she holds something with both hands: no lasting twist or tilt to a side
        m=on_body.tidy(D[b].mean(0));up=m@[0,0,1.];up[0]=0;clean=np.stack([[1.,0,0],np.cross(unit(up),[1.,0,0]),unit(up)],1);D[b]=np.einsum('ij,tjk->tik',clean@m.T,D[b])
    spine=pel+np.einsum('tij,j->ti',D['pelvis'],head['spine']-head['pelvis']);chest=spine+np.einsum('tij,j->ti',D['spine'],head['chest']-head['spine'])
    c0,C0=chest0 or (chest[first],D['chest'][first])
    for s,m in(('_R',1),('_L',-1)):
        z=np.array([m,1,1.]);w0=np.array(o['wrist'])*z;f=unit(np.array(o['fingers'])*z);t=np.array(o['thumb'])*z;t=unit(t-f*(t@f));H0=np.stack([f,t,np.cross(f,t)],1);R=hand_axes(rig,s);R=np.stack([R[:,0],R[:,1],np.cross(R[:,0],R[:,1])],1);Hw=H0@R.T
        if o['chest']:                                       # what she carries goes where her chest goes
            T=np.einsum('tij,kj->tik',D['chest'],C0);w=chest+np.einsum('tij,j->ti',T,w0-c0);H=T@Hw
        else:w=np.tile(w0,(K,1));H=np.tile(Hw,(K,1,1))
        D['clavicle'+s]=D['chest']@part(np.swapaxes(D['chest'],1,2)@D['clavicle'+s],.3)
        sh=chest+np.einsum('tij,j->ti',D['chest'],head['clavicle'+s]-head['chest']);sh=sh+np.einsum('tij,j->ti',D['clavicle'+s],head['upper'+s]-head['clavicle'+s])
        a=np.linalg.norm(head['lower'+s]-head['upper'+s]);b=np.linalg.norm(head['hand'+s]-head['lower'+s]);v=w-sh;L=np.linalg.norm(v,axis=1);most=max(most,float((L/(a+b)).max()));L=np.minimum(L,(a+b)*.995);v=unit(v)
        n=np.array(o['elbow'])*z;n=unit(n-v*(v@n)[:,None]);u=(L**2+a**2-b**2)/(2*L);el=sh+v*u[:,None]+n*np.sqrt(np.maximum(a**2-u**2,0))[:,None]
        D['upper'+s]=least(np.einsum('tij,j->ti',D['clavicle'+s],head['lower'+s]-head['upper'+s]),el-sh)@D['clavicle'+s]
        D['lower'+s]=least(np.einsum('tij,j->ti',D['upper'+s],head['hand'+s]-head['lower'+s]),sh+v*L[:,None]-el)@D['upper'+s]
        # turn the forearm half way with the hand, so the wrist doesn't wring
        ax=unit(sh+v*L[:,None]-el);E=H@np.swapaxes(D['lower'+s],1,2);x=np.einsum('tij,tj->ti',E,ax);E=least(x,ax)@E;D['lower'+s]=part(E,.5)@D['lower'+s];D['hand'+s]=H
        for d in range(5):
            Q=H
            for k in range(3):
                b='digit%d_%d%s'%(d,k,s);c=o['curl'][k]*(1. if d else .4);A=unit(R[:,1])
                sign=np.sign(np.cross(R[:,0],hand_axes(rig,s)[:,2])@A);Q=Q@about(A,sign*c);D[b]=Q
    return most
on_body._bones=on_body.bones

def make(rig,crowd,t,mps,how=None):
    walker.OAKUM=body(rig);on_body.booted=lambda r:body(r);hook=busy(rig,how) if how else on_body._bones;on_body.bones=hook
    try:
        P,info=walker.like(crowd,t,mps,loops=1,body=body(rig));far=info['stride'];D,_=on_body._bones(P,info,rig);P,moved=on_body.settle(P,D,rig,info['release'])
        whole=np.concatenate([P+[0,0,far*i] for i in range(4)]);G,q=on_body.fit(P,info,rig,far,'hurry')
        if how:hook.first=-q['shift']%len(P);G,q=on_body.fit(P,info,rig,far,'hurry')
    finally:on_body.bones=on_body._bones
    real=rig['real'];return G[:,real],far*100,whole,dict(moved=moved,reach=getattr(hook,'reach',None),**q),info
def slip(G,names,rig,far):
    """how far the lowest point of each boot slides while it is on the ground, cm a stride, as the game would show it"""
    v=rig['boots'];r=rig['rest'];n0=list(rig['names']);out=[]
    for s,m in(('_R',v[:,0]>0),('_L',v[:,0]<0)):
        k=names.index('foot'+s);q=np.concatenate([v[m],np.ones((m.sum(),1))],1)@np.linalg.inv(r[n0.index('foot'+s)]).T;p=np.einsum('tij,vj->tvi',G[:,k],q)[...,:3];K=len(G)-1
        p[...,1]-=np.arange(K+1)[:,None]/K*far;d=np.linalg.norm(np.diff(p[...,:2],axis=0),axis=2);z=.5*(p[1:,:,2]+p[:-1,:,2]);i=z.argmin(1);out.append((round(float(sum(d[t,i[t]] for t in range(K) if z[t,i[t]]<.5)),1),round(float(p[...,2].min()),2)))
    return out
if __name__=='__main__':
    rig=dict(np.load(sys.argv[1]));out=sys.argv[2];os.makedirs(out,exist_ok=True);names=[str(n) for n,r in zip(rig['names'],rig['real']) if r];who=[int(sys.argv[3])] if len(sys.argv)>3 else None
    dev,_=people.split(people.load());st,ch,on,tk=sp.gather(dev);crowd=walker.Crowd(ch);j=sp.Judge(on);rows={r['id']:r for r in people.clips()};best=[]
    M=np.array([np.nanmedian([s['feel'][8:13] for s in ss],0) for ss in on.values()]);walker.OAKUM=body(rig);b=body(rig)
    for p in who or dev:
        for c in sorted({s['clip'] for s in dev[p]}):
            P,R=capture.glb(people.path(rows[c]),turns=True)
            for n,(t,gap) in enumerate(on_body.singles(P,R,[s for s in dev[p] if s['clip']==c])):
                own=t['froude']*np.sqrt(walker.G*b.leg)
                if gap>.05 or abs(own-FAST)>.3:continue
                Q,i=walker.like(crowd,t,FAST,body=b);ss=sp.judged(Q)
                if not ss:continue
                a=np.median([j.both(s) for s in ss],0);e=100*np.mean(M<np.nanmedian([s['feel'][8:13] for s in ss],0),0)
                best.append((9*(e[:3].max()>90)+a[0]+.4*a[1]+.01*np.mean(abs(e[:3]-50)),p,c,n,t,own,a.round(2),e.round()))
    best.sort(key=lambda q:q[0])
    for q in best[:8]:print('%.2f'%q[0],'person',q[1],q[2][:30],q[3],'own pace %.2f'%q[5],q[6],q[7])
    _,p,c,n,t=best[0][:5]
    for title,v,how in(('walk',FAST,None),('pull',FAST,'pull'),('carry',SLOW,'carry')):
        G,far,whole,i,info=make(rig,crowd,t,v,how);ss=sp.judged(whole);print(title,'%.1f cm, %d frames, %.3f m/s'%(far,len(G)-1,far/100/((len(G)-1)/60)),'judge',np.median([j.both(s) for s in ss],0).round(2),i,'slip and lowest',slip(G,names,rig,far))
        np.savez('%s/Mara_%s.npz'%(out,title),names=names,walk=G,stride=far,source='%s stride %d'%(c,n))
