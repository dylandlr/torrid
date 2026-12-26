"""The shape and the skin weights of the first-person hands, set by what is measured on real hands (Docs/HandStudy.md).

Plain numpy, one right hand in its bind pose: palm up (+Z), fingers along Y, cm. flex_fit.py builds the game mesh with it,
hand_score.py marks it. Three things change against the Thenar hand it starts from:
  shape    the palm widens towards the knuckles and takes the knuckle joints along, fingers and thumb get a man's breadth and
           depth at each joint, each finger is centred on its bones. Nothing moves below the heel of the hand.
  weights  every joint of a finger gets a ramp of its own, and the skin beside the index's knuckle no longer hangs on the thumb.
  helpers  a bone in each joint takes half the joint's turn and moves out of the bend. Without it a bent joint caves in.
Then learn() lays the shape on top that was fitted to photographs of real hands, with a corrective shape for each bent joint and
one for the closed fist (Docs/HandStudy.md, "Photographs"). That data stays out of the repository.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.sparse import coo_matrix,diags
from scipy.spatial import ConvexHull
FINGERS=('index','middle','ring','pinky');DIGITS=('thumb',)+FINGERS
# Breadth and depth at the middle and the end joint, mm, for a hand 178 mm long: Rogers 2008, the other fingers by Greiner 1991.
BREADTH=dict(index=(19.4,17.0),middle=(19.6,17.0),ring=(18.2,15.8),pinky=(15.9,14.5))
DEPTH  =dict(index=(17.8,14.0),middle=(18.3,14.4),ring=(17.3,13.6),pinky=(15.3,12.3))
THUMB=22.1                                        # breadth at the thumb's end joint
WIDEN=.155                                        # how much the palm grows sideways at the knuckles
RAMP=((.9,.7),(.65,.5),(.55,.45))                 # half the length of a joint's bend over the back and over the palm side, cm: knuckle, middle, end
PUSH=(.08,.30,.04)                                # how far a helper moves out of a bend of 90 degrees, cm. The thumb's do not.
# The same for every digit after the photographs, knuckle to end joint. FlexHand.inl holds these numbers too.
PUSHED=dict(thumb=(0.,0.,-.001),index=(-.037,.241,.032),middle=(.028,.251,.045),ring=(-.037,.247,.041),pinky=(-.094,.280,.024))
FULL=105.                                         # the bend at which a joint's corrective shape is whole, degrees. The fist's is whole at 90.
LATE=45.                                          # a hand without helper bones: the bend of the knuckles where the fist's shape sets in
ROLLS=[(d,j) for d in FINGERS for j in(1,2)]+[('thumb',1),('thumb',2)]
HEEL=33.                                          # skin below this Y stays: the sleeve is fitted to it
def unit(a):return a/np.linalg.norm(a)
def ease(t):t=np.clip(t,0,1);return t*t*(3-2*t)
def edges(f):return np.unique(np.sort(np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),1),axis=0)
def normals(v,f):
    n=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for i in range(3):np.add.at(n,f[:,i],c)
    return n/np.maximum(np.linalg.norm(n,axis=1),1e-12)[:,None]
def neighbours(f,n):
    E=edges(f);A=coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr()
    return diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
def relax(L,x,times):
    for _ in range(times):x=.5*x+.5*(L@x)
    return x
def rot(ax,deg):
    ax=np.array(ax,float);ax/=np.linalg.norm(ax);t=np.radians(deg);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def split(R):
    """axis and angle of a rotation"""
    t=np.arccos(np.clip((np.trace(R)-1)/2,-1,1))
    return (np.array((1.,0,0)),0.) if t<1e-7 else (np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])/(2*np.sin(t)),np.degrees(t))
def helper(R,along,push):
    """What a helper bone does when its joint turns by R, in the parent's frame: half the turn, and a step out of the bend.
    along is the bone past the joint. FlexHand.inl does the same in the game."""
    ax,deg=split(R);turned=R@along;t=np.arccos(np.clip(along@turned,-1,1));return rot(ax,deg/2),push*np.sin(t/2)*(along-turned)
def bent(R,along,palm):
    """how far a turn takes a digit towards the palm, degrees. palm is the way out of the palm, both in the frame above the joint."""
    n=unit(palm-along*(palm@along));t=R@along;return np.degrees(np.arctan2(t@n,t@along))
def share(deg):return max(deg,0.)/FULL
def closed(knuckles,start=0.,middles=()):
    """how much of a fist: the knuckles' mean bend, and with a late start also the least bent middle joint. A hand that holds something is no fist."""
    f=np.clip((np.mean(knuckles)-start)/(90-start),0,1.15);return float(f*np.clip((min(middles)-start)/(90-start),0,1) if start else f)
class Hand:
    """v, f, W (weights), g (their bones), P (the four joints of each digit, tip last), push (helper name to cm),
    extra: corrective shapes, (digit, joint) or 'fist' to what they add to v"""
    def __init__(s,v,f,W,g,P,push=None,extra=None):s.v,s.f,s.W,s.g,s.P,s.push,s.extra=v.copy(),f,W.copy(),list(g),{d:np.array(p,float) for d,p in P.items()},dict(push or {}),dict(extra or {})
    def palm(s):
        """the way out of the palm, by the joints alone, as the game finds it"""
        k=[s.P[d][0] for d in FINGERS];n=unit(np.cross(k[0]-k[3],s.P['middle'][1]-k[1]));return n*np.sign((s.P['thumb'][2]-np.mean(k,0))@n)
    def late(s):return 0. if s.push else LATE
    def amounts(s,A):
        n=s.palm();b=lambda d,j:bent(s.turn(d,A[d][j]),s.along(d,j),n);o={(d,j):share(b(d,j)) for d,j in ROLLS};o['fist']=closed([b(d,0) for d in FINGERS],s.late(),[b(d,1) for d in FINGERS]);return o
    def rest(s,A):
        v=s.v
        if s.extra:
            q=s.amounts(A)
            for k,D in s.extra.items():v=v+q[k]*D
        return v
    def hinge(s,d):
        if d=='thumb':return np.array([1.,0,0])
        u=s.P[d][1]-s.P[d][0];return np.array([u[1],-u[0],0])/np.hypot(u[0],u[1])
    def turn(s,d,a):return rot((0,0,1),a[1])@rot((0,1,0),a[2])@rot(s.hinge(d),a[0])    # as ViewHands::Close: flex, turn, lean
    def along(s,d,j):
        """the way a digit runs past joint j, 0 to 2. The game has no finger tips, so the end joint goes by the bone before it."""
        k=min(j,1);return unit(s.P[d][k+1]-s.P[d][k])
    def bones(s,A):
        out={}
        for d in DIGITS:
            R,t=np.eye(3),np.zeros(3)
            for j in range(3):
                r=s.turn(d,A[d][j]);p=s.P[d][j];n=f'mid_{d}_0{j+1}.R'
                if n in s.push:h,o=helper(r,s.along(d,j),s.push[n]);out[n]=(R@h,R@(p+o-h@p)+t)
                t=R@(p-r@p)+t;R=R@r;out[f'{d}_0{j+1}.R']=(R,t)
        return out
    def pose(s,A,pick=None):
        v=s.rest(A);v,W=(v,s.W) if pick is None else (v[pick],s.W[pick]);B=s.bones(A);o=np.zeros_like(v)
        for k,n in enumerate(s.g):
            q=W[:,k]>0
            if q.any():R,t=B.get(n,(np.eye(3),np.zeros(3)));o[q]+=W[q,k,None]*(v[q]@R.T+t)
        return o
class Sheet:
    """Cuts through the skin."""
    def __init__(s,H):s.H=H;s.E=edges(H.f);s.fing={d:H.W[:,[i for i,n in enumerate(H.g) if n.startswith((d,'mid_'+d))]].sum(1) for d in DIGITS}
    def cut(s,p,ax,mask):
        q=(s.H.v-p)@ax;a,b=s.E.T;k=(q[a]*q[b]<0)&(mask[a]|mask[b]);a,b=a[k],b[k];return a,b,(q[a]/(q[a]-q[b]))[:,None]
    def at(s,c,v=None):v=s.H.v if v is None else v;a,b,t=c;return v[a]+t*(v[b]-v[a])
def nail_roll(H,d):
    """how far a nail is turned about its finger, against the finger's own width: the angle most of its skin faces"""
    P=H.P[d];a=unit(P[3]-P[2]);x=unit(np.array((1.,0,0))-a*a[0]);z=np.cross(x,a);n=normals(H.v,H.f);s=(H.v-P[2])@a
    q=n[(H.W[:,H.g.index(f'{d}_03.R')]>.9)&(s>.75)&(s<1.5)];t=np.degrees(np.arctan2(q@x,-(q@z)));h=np.arange(-80,81,2)
    return float(h[int(np.argmax([(np.abs(t-k)<8).sum() for k in h]))])
def middle(S,P,a,x,z,at,mask):
    """the middle of the skin's outline along a digit"""
    q=[S.at(S.cut(P+a*b,a,mask))-P for b in at];return np.array([[np.ptp(c@x)/2+(c@x).min(),np.ptp(c@z)/2+(c@z).min()] for c in q])
def shape(H):
    """The same skin with a real hand's sizes. Vertex order, faces and weights stay."""
    H=Hand(H.v,H.f,H.W,H.g,H.P,H.push);v0=H.v.copy();L=neighbours(H.f,len(v0));wf={d:H.W[:,[i for i,n in enumerate(H.g) if n.startswith(d)]].sum(1) for d in DIGITS}
    # The palm widens from the heel to the knuckles; each finger rides out with its knuckle.
    c=np.mean([H.P[d][0][0] for d in FINGERS]);out={d:(H.P[d][0][0]-c)*WIDEN for d in FINGERS};move=np.zeros_like(v0)
    move[:,0]=np.maximum(1-sum(wf.values()),0)*(v0[:,0]-c)*WIDEN*ease((v0[:,1]-33.2)/5.2)+sum(wf[d]*out[d] for d in FINGERS);v=H.v=v0+relax(L,move,40)
    for d in FINGERS:H.P[d]=H.P[d]+np.array((out[d],0,0))
    # The webs sit a little nearer the wrist.
    move=np.zeros_like(v);S=Sheet(H)
    for one,two in zip(FINGERS,FINGERS[1:]):
        mid=(H.P[one]+H.P[two])/2;along=unit(mid[1]-mid[0]);n=unit(np.cross(along,(0,0,1)));t=(S.at(S.cut(mid[0],n,np.ones(len(v),bool)))-mid[0])@along;w=mid[0]+along*t[(t>0)&(t<3.4)].max()
        move-=.25*np.exp(-(((v-w)@along/.8)**2+((v-w)@n/.5)**2+((v[:,2]-w[2])/1.2)**2))[:,None]*along
    v=H.v=v+relax(L,move,8)
    for again in range(3):
        S=Sheet(H);move=np.zeros_like(v)
        for d in FINGERS:
            P=H.P[d];wide,deep,over,up,T=[],[],[],[],[]
            for j in(1,2):
                a=unit(P[j+1]-P[j-1]);x=unit(np.array((1.,0,0))-a*a[0]);z=np.cross(x,a);q=S.at(S.cut(P[j],a,S.fing[d]>.5))-P[j];u=np.array((q@x,q@z)).T;lo,hi=u.min(0),u.max(0)
                wide.append(BREADTH[d][j-1]/10/(hi-lo)[0]);deep.append(DEPTH[d][j-1]/10/(hi-lo)[1]);over.append(-(lo+hi)[0]/2);up.append(-(lo+hi)[1]/2);T.append((P[j]-P[0])@unit(P[3]-P[0]))
            a=unit(P[3]-P[0]);x=unit(np.array((1.,0,0))-a*a[0]);z=np.cross(x,a);r=v-P[0];s=r@a;end=(P[3]-P[0])@a
            knots=np.r_[-1.,T[0]*.45,T,end+1.];curve=lambda first,q:PchipInterpolator(knots,np.r_[first,first+(q[0]-first)*.75,q[0],q[1],q[1]])(np.clip(s,-1,end+1))
            at=np.linspace(T[0]*.4,end,26);m=middle(S,P[0],a,x,z,at,S.fing[d]>.5);cx,cz=np.interp(s,at,m[:,0]),np.interp(s,at,m[:,1])
            nx,nz=(r@x-cx)*curve(1.,wide),(r@z-cz)*curve(1.,deep)
            if not again and d!='middle':                        # the nail square to the joint; the middle finger's already is
                t=np.radians(nail_roll(H,d)*ease((s-T[0]*.2)/(T[1]-T[0]*.2)));nx,nz=nx*np.cos(t)+nz*np.sin(t),nz*np.cos(t)-nx*np.sin(t)
            g=ease((s-T[0]*.18)/(T[0]*.5))*ease(wf[d]*1.6-.3)
            move+=g[:,None]*((nx+cx+curve(0.,over)-r@x)[:,None]*x+(nz+cz+curve(0.,up)-r@z)[:,None]*z)
        P=H.P['thumb'];a=unit(P[3]-P[1]);r=v-P[1];s=r@a;l1,l2=(P[2]-P[1])@a,(P[3]-P[1])@a;x=unit(np.cross(a,(0,0,1)));z=np.cross(x,a);q=S.at(S.cut(P[2],a,S.fing['thumb']>.5))-P[2]
        q=np.array((q@x,q@z)).T;q=q[ConvexHull(q).vertices];w=max(np.ptp(q@(np.cos(t),np.sin(t))) for t in np.radians(range(0,180,4)))
        at=np.linspace(l1*.35,l2,14);m=middle(S,P[1],a,x,z,at,S.fing['thumb']>.7);g=ease((s+.2)/(l1*.9))*ease(wf['thumb']*2-1)*(THUMB/10/w-1)
        move+=g[:,None]*((r@x-np.interp(s,at,m[:,0]))[:,None]*x+(r@z-np.interp(s,at,m[:,1]))[:,None]*z)
        v=H.v=v+relax(L,move,4)
    H.v=v0+(v-v0)*ease((v0[:,1]-HEEL)/1.2)[:,None];return H
def weights(H):
    """The shaped hand with a ramp and a helper bone in each joint, at most four bones a vertex."""
    v,g,P=H.v,H.g,H.P;C={n:H.W[:,i].copy() for i,n in enumerate(g)};own={d:[f'{d}_0{j}.R' for j in(1,2,3)] for d in DIGITS};palm=[n for n in g if not n.startswith(DIGITS)]
    L=neighbours(H.f,len(v));free=ease((v[:,1]-HEEL-.2)/1.5)      # 0 at the heel, where nothing may change
    def reach(a,b):u=b-a;t=np.clip((v-a)@u/(u@u),0,1);return np.linalg.norm(v-a-t[:,None]*u,axis=1)
    def level():
        t=sum(C.values())
        for n in C:C[n]=C[n]/t
    # The thumb lets go of the index's side: its outer bones hold only skin near themselves, its base fades towards the index's palm bone.
    T=P['thumb'];one,two,three=own['thumb'];near=np.minimum(np.minimum(reach(T[0],T[1]),reach(T[1],T[2])),reach(T[2],T[3]))
    other=np.minimum(reach(np.array((19.6,33.6,-40.)),P['index'][0]),reach(P['index'][0],P['index'][3]))
    keep=1-free*(1-ease((other/(near+other+1e-6)-.38)/.3));outer=1-free*(1-ease((2.3-reach(T[1],T[3]))/.8))
    for n in(two,three):C[one]+=C[n]*(1-outer);C[n]*=outer
    for n in own['thumb']:C[n]=C[n]*keep;C[n]=C[n]+(relax(L,C[n],30)-C[n])*free
    C['meta_index.R']=np.maximum(C['meta_index.R']+1-sum(C.values()),0);level()
    # Even out the ragged edge of what each digit holds of the palm.
    held={}
    for d in DIGITS:
        o=sum(C[n] for n in own[d]);n=relax(L,o,60);n=np.where(n<.012,0,(n-.012)/.988);held[d]=o+(n-o)*free
        for b in own[d]:C[b]=np.where(o>1e-6,C[b]*held[d]/np.maximum(o,1e-6),held[d] if b.endswith('_01.R') else 0)
    k=1/np.maximum(sum(held.values()),1)
    for d in DIGITS:
        held[d]=held[d]*k
        for b in own[d]:C[b]=C[b]*k
    r=sum(C[n] for n in palm);left=1-sum(held.values())
    for n in palm:C[n]=np.where(r>1e-6,C[n]*left/np.maximum(r,1e-6),0)
    C['hand.R']=C['hand.R']+np.where(r<1e-6,left,0)
    for n in palm:C[n]=C[n]+(relax(L,C[n],60)-C[n])*free
    t=sum(C.values());held={d:held[d]/t for d in DIGITS};level()
    # A ramp in each joint. The knuckle keeps the edge the finger has, because that follows the web.
    for d in FINGERS:
        full=held[d];ramp=[]
        for j in(1,2):
            al=unit(unit(P[d][j+1]-P[d][j])+unit(P[d][j]-P[d][j-1]));s=(v-P[d][j])@al;b=ease(((v[:,2]-P[d][j][2])/.85+1)/2);w=RAMP[j][0]*(1-b)+RAMP[j][1]*b
            ramp.append(np.clip(s/(2*w)+.5,0,1))
        c1=ramp[0]*ease(full*4-1.5);c2=np.minimum(np.minimum(ramp[1]*ease(full*4-2),c1),full);c1=np.minimum(c1,full)
        for b,q in zip(own[d],(full-c1,c1-c2,c2)):C[b]=q
        others=[n for n in g if n not in own[d]];r=sum(C[n] for n in others);k=np.where(full>0,np.where(r>1e-9,(1-full)/np.maximum(r,1e-9),1),1)
        for n in others:C[n]=C[n]*k
    # A helper takes from both sides of its joint, most where they share the skin evenly.
    push={}
    for d in DIGITS:
        for j in((0,1,2) if d!='thumb' else (1,2)):
            low=own[d][j:];up=[own[d][j-1]] if j else [n for n in C if not n.startswith('mid_') and n not in low]
            r,u=sum(C[n] for n in low),sum(C[n] for n in up);m=np.minimum(r,u)
            for side,total in((up,u),(low,r)):
                k=np.where(total>1e-9,(total-m)/np.maximum(total,1e-9),0)
                for n in side:C[n]=C[n]*k
            n=f'mid_{d}_0{j+1}.R';C[n]=2*m;push[n]=PUSH[j] if d!='thumb' else 0.
    # Four bones a vertex. Taking the fifth off all of them first leaves no jump where the choice changes; a plain cut left pits.
    names=list(C);W=np.column_stack([C[n] for n in names]);W=np.maximum(W-np.maximum(np.sort(W,1)[:,-5],.002)[:,None],0)
    return Hand(v,H.f,W/W.sum(1,keepdims=True),names,P,push)
def learn(H,file):
    """The hand with what the photographs taught: same vertices, faces and weights."""
    with np.load(file,allow_pickle=False) as z:
        assert z['v'].shape==H.v.shape and np.abs(z['start']-H.v).max()<1e-3,'The learned shape belongs to another hand'
        P={d:z['P_'+d] for d in DIGITS};extra={k:z['roll'][i].astype(float) for i,k in enumerate(ROLLS)};extra['fist']=z['fist'].astype(float);v=z['v'].astype(float)
    low=H.v[:,1]<=HEEL;assert np.abs(v-H.v)[low].max()<1e-5 and all(np.abs(D[low]).max()<1e-5 for D in extra.values()),'The learned shape moves skin under the sleeve'
    return Hand(v,H.f,H.W,H.g,P,{n:PUSHED[n[4:-5]][int(n[-3])-1] for n in H.push},extra)
