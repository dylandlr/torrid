"""A walk built from how people move, for any body.

1. People: every channel (joint angle or path of the hips) is a short Fourier series over the stride, and each
   coefficient changes with speed. Between-people differences are kept as a few "character" directions.
2. Body: the series drive the character's own bones.
3. Ground: the sole rolls over the floor without slipping (heel, flat, ball, toe). The hips follow the capture,
   the knees are solved between the two, and in the air the foot is brought to its next print on a least-jerk curve.
Axes: +X left, +Y up, +Z ahead. Metres, radians."""
import numpy as np
import capture
from capture import J,TURNS
from measure import smooth,G,FPS
from judge import basis

N=64;H=9
TRUNK=['pelvis','spine','chest','neck','head']
# channel: +1 repeats on every step, -1 changes sign from step to step, 0 belongs to one limb
CH={}
for b in TRUNK:CH.update({b+'_pitch':1,b+'_yaw':-1,b+'_roll':-1})
CH.update(rise=1,side=-1,surge=1)
for c in ('thigh','thigh_out','shank','shank_out','foot','foot_out','toe','collar_pitch','collar_yaw','collar_roll','arm','arm_out','fore','fore_out'):CH[c]=0
NAMES=list(CH);K={c:i for i,c in enumerate(NAMES)}
LIMB=[c for c in NAMES if CH[c]==0]
LEGS={'rise','side','surge','thigh','thigh_out','shank','shank_out','foot','foot_out','toe'}
NUMBERS=['length','stance','width']

def euler(R):
    """yaw about Y, then pitch about X, then roll about Z (degrees of freedom kept small and separate)."""
    pitch=np.arcsin(np.clip(-R[...,1,2],-1,1))
    return pitch,np.arctan2(R[...,0,2],R[...,2,2]),np.arctan2(R[...,1,0],R[...,1,1])
def rot(pitch,yaw,roll):
    cx,sx,cy,sy,cz,sz=np.cos(pitch),np.sin(pitch),np.cos(yaw),np.sin(yaw),np.cos(roll),np.sin(roll)
    o=np.zeros_like(cx);i=o+1
    f=lambda *a:np.stack(a,-1).reshape(cx.shape+(3,3))
    return f(cy,o,sy,o,i,o,-sy,o,cy)@f(i,o,o,o,cx,-sx,o,sx,cx)@f(cz,-sz,o,sz,cz,o,o,o,i)
def swing(v):
    """a bone's direction as (angle ahead of straight down, angle out to the left)"""
    v=v/np.linalg.norm(v,axis=-1,keepdims=True)
    return np.unwrap(np.arctan2(v[...,2],-v[...,1]),axis=0),np.arcsin(np.clip(v[...,0],-1,1))
def direction(a,o):return np.stack([np.sin(o),-np.cos(a)*np.cos(o),np.sin(a)*np.cos(o)],-1)

def channels(P,R,ss):
    """Every measured stride of a capture as [channel, phase] for the near side = left, plus its three numbers."""
    P=smooth(P,10.);out=[]
    R=smooth(R.reshape(len(R),-1),10.).reshape(R.shape)
    for s in ss:
        a,b=s['start'],s['end'];idx=np.linspace(a,b,N,endpoint=False);lo=np.floor(idx).astype(int);f=idx-lo
        hips=.5*(P[:,J['hip_L']]+P[:,J['hip_R']])
        go=(hips[b]-hips[a])*[1,0,1];dist=np.linalg.norm(go);z=go/dist;x=np.cross([0,1,0],z)
        F=np.stack([x,[0,1,0],z])                      # world to travel frame
        p=(P[lo]*(1-f)[:,None,None]+P[lo+1]*f[:,None,None])@F.T
        r=F@(R[lo]*(1-f)[:,None,None,None]+R[lo+1]*f[:,None,None,None])
        near,far=('L','R') if s['side']=='L' else ('R','L')
        if s['side']=='R':                             # mirror left and right
            M=np.diag([-1,1,1.]);p=p@M;r=M@r@M
        t=np.arange(N)/N;C=np.empty((len(NAMES),N));D=np.empty((len(LIMB),N))
        order=dict(pelvis='root',spine='upperback',chest='thorax',neck='lowerneck',head='head')
        for k,n in order.items():
            C[K[k+'_pitch']],C[K[k+'_yaw']],C[K[k+'_roll']]=euler(r[:,TURNS.index(n)])
        h=.5*(p[:,J['hip_L']]+p[:,J['hip_R']])/s['leg']
        C[K['rise']]=h[:,1]-h[:,1].mean()
        q=(.5*(P[b,J['hip_L']]+P[b,J['hip_R']])@F.T)[0]*(1 if near=='L' else -1)/s['leg']
        w=h[:,0]-h[0,0]-(q-h[0,0])*t;C[K['side']]=w-w.mean()
        w=h[:,2]-h[0,2]-dist/s['leg']*t;C[K['surge']]=w-w.mean()
        for side,T,flip in ((near,C,1),(far,D,-1)):
            at=lambda n:p[:,J[n+'_'+side]]
            col=np.swapaxes(r[:,TURNS.index('thorax')],1,2)@r[:,TURNS.index(('l' if side=='L' else 'r')+'clavicle')]
            v={}
            for n,(u,w) in dict(thigh=('hip','knee'),shank=('knee','ankle'),foot=('ankle','ball'),toe=('ball','tip'),
                                arm=('shoulder','elbow'),fore=('elbow','wrist')).items():
                v[n],v[n+'_out']=swing(at(w)-at(u))
            v['collar_pitch'],v['collar_yaw'],v['collar_roll']=euler(col)
            for n in LIMB:
                q=v[n]*(flip if n.endswith(('_out','_yaw','_roll')) else 1)
                T[K[n] if flip==1 else LIMB.index(n)]=q
        A=C.copy()
        for n in LIMB:                                 # both legs teach one curve
            C[K[n]]=.5*(C[K[n]]+np.roll(D[LIMB.index(n)],-(N//2)))
        for n in NAMES:                                # a steady walk is the same on both sides
            if CH[n]:C[K[n]]=.5*(C[K[n]]+CH[n]*np.roll(C[K[n]],N//2))
        A=(A-C)*(1 if near=='L' else -1)               # what is left is this person's lopsidedness, left minus right
        for n in ('foot','toe'):C[K[n]]-=np.median(C[K[n]][N//6:N//3])   # shoes and bare feet differ: zero at mid-stance
        S=s['scalars'];out.append((C,[S['length'],S['stance'],S['width']],S['speed'],A))
    return out

def pack(C):return np.fft.rfft(C,axis=-1)[...,:H+1]/N
def curve(F,t):
    k=np.arange(H+1);w=np.where(k==0,1,2)
    return np.real((F*w)@np.exp(2j*np.pi*np.outer(k,t)))

class Crowd:
    def __init__(self,data,ridge=.5,characters=17):
        """data: {person: [(C, numbers, speed, lopsided), ...]}"""
        X,v,w,who,Y=[],[],[],[],[]
        for p,rows in data.items():
            for C,n,s,A in rows:
                F=pack(C);X.append(np.concatenate([F.real.ravel(),F.imag.ravel(),n]));Q=pack(A);Y.append(np.concatenate([Q.real.ravel(),Q.imag.ravel(),[0,0,0]]));v.append(s);w.append(1/np.sqrt(len(rows)));who.append(p)
        X=np.array(X);v=np.array(v);w=np.array(w)[:,None];who=np.array(who)
        B=basis(v);self.coef=np.linalg.solve(B.T@(w*B)+np.diag([1e-6,ridge,ridge*2]),B.T@(w*X))
        r=X-B@self.coef
        m=np.array([r[who==p].mean(0) for p in data])
        u,s,vt=np.linalg.svd(m,full_matrices=False)
        self.kinds=vt[:characters]*(s[:characters]/np.sqrt(len(m)))[:,None]
        self.people=m
        def main(e,k):
            u,s,vt=np.linalg.svd(e,full_matrices=False);return vt[:k]*(s[:k]/np.sqrt(len(e)))[:,None]
        many=[p for p in data if (who==p).sum()>3];Y=np.array(Y);self.sides=np.array([Y[who==p].mean(0) for p in data]);self.names=list(data)
        each=lambda Z:np.concatenate([(Z[who==p]-Z[who==p].mean(0))/np.sqrt((who==p).sum()/20) for p in many])
        self.wobble=main(each(r),16);self.uneven=main(np.array([Y[who==p].mean(0) for p in many]),17);self.limp=main(each(Y),12)
        # each person counts once, whatever number of strides they gave
        self.wobble*=np.sqrt(len(each(r))/(20*len(many)));self.limp*=np.sqrt(len(each(r))/(20*len(many)))
    def at(self,froude,character=None,person=None):
        x=(basis(froude)@self.coef)[0]
        if character is not None:x=x+np.asarray(character)@self.kinds[:len(character)]
        if person is not None:x=x+self.people[person]
        return self.split(x)
    @staticmethod
    def split(x):
        m=len(NAMES)*(H+1);return (x[:m]+1j*x[m:2*m]).reshape(len(NAMES),H+1),dict(zip(NUMBERS,x[2*m:]))

class Body:
    """Rest joints in metres, +X left, +Y up, +Z ahead; one side only, the other is its mirror."""
    def __init__(self,hip,knee,ankle,ball,tip,pelvis,waist,thorax,neck,crown,collar,shoulder,elbow,wrist,sole):
        for k,v in locals().items():
            if k!='self':setattr(self,k,np.array(v,float))
        n=np.linalg.norm
        self.thigh,self.shank=n(self.knee-self.hip),n(self.ankle-self.knee);self.leg=self.thigh+self.shank
def cm(x,y,z):return (x/100,z/100,-y/100)            # from the rig's own axes
OAKUM=Body(hip=cm(10,0,91),knee=cm(11,-2,49),ankle=cm(11,0,10),ball=cm(11,-12,3),tip=cm(11,-21,3),pelvis=cm(0,0,91),waist=cm(0,0,103),
    thorax=cm(0,-1,122),neck=cm(0,0,148),crown=cm(0,-2,180),collar=cm(6,0,143),shoulder=cm(19,1,141),elbow=cm(24,1,115),wrist=cm(28,-1,90),
    # the boot's sole from PlayerGround.inl: how far ahead of the ankle, height, and how much it bends with the toe
    sole=[(-.07,.0026,0),(-.035,.0021,0),(-.002,.0015,0),(.04,.0008,0),(.08,0,0),(.11,0,.35),(.14,0,.8),(.16,.0022,.9),(.18,.0044,1),(.21,.0146,1)])

def bend(p):
    """least-jerk 0 to 1, and the two curves that carry a start and an end velocity"""
    p=np.clip(p,0,1);return p**3*(10+p*(-15+6*p)),p*(1-p)**3*(1+3*p),-(1-p)*p**3*(1+3*(1-p))

DEFAULT=dict(stance=0.,width=1.,length=1.,lift=0.,knee=0.,crouch=.001,elbow=0.,arm_out=0.,heel=1.,push=1.,
             wobble=0.,uneven=0.,step=0.,tempo=0.,steady=.45,calm=0.,upright=1.,soft=0.,crisp=0.,height=0.,give=.5)
PART=.48         # thigh as a part of the leg in the captures. A foot lands where it would on those legs, whatever this body's own split
LATE=.035        # measure.py finds toe-off this much of a stride after the sole has let go
def drift(rng,M,n,k=1):
    """k smooth random signals with spread 1 that change from stride to stride and close into a loop of M strides"""
    f=np.arange(1,max(2,M//2+1));t=np.arange(M*n)/(M*n)
    a=rng.normal(size=(k,len(f),2))/np.sqrt(len(f))
    return a[...,0]@np.cos(2*np.pi*np.outer(f,t))+a[...,1]@np.sin(2*np.pi*np.outer(f,t))

def synth(crowd,body=OAKUM,mps=1.35,cycles=5,gain=None,shift=None,add=None,how=None,character=None,person=None,fps=FPS,numbers=None,seed=None):
    """Joint positions of a steady walk: a loop of `cycles` strides. With no seed every stride is the same.
    gain, shift (part of a stride) and add (radians) are per channel."""
    gain,shift,add=gain or {},shift or {},add or {};o={**DEFAULT,**(how or {})}
    fr=mps/np.sqrt(G*body.leg);F,num=crowd.at(fr,character,person)
    if numbers:num.update(numbers)
    k=np.arange(H+1);gn=np.ones(len(NAMES));sh=np.zeros(len(NAMES))
    for c,g in gain.items():gn[K[c]]=g
    for c,s in shift.items():sh[K[c]]=s
    tune=np.exp(2j*np.pi*np.outer(sh,k));tune[:,1:]*=gn[:,None]
    top=[i for i,c in enumerate(NAMES) if c not in LEGS];tune[top]*=np.exp(-o['soft']*np.maximum(0,k-3))
    hip=[K[c] for c in('pelvis_roll','side','surge')];tune[hip]*=np.exp(o['crisp']*np.clip(k-2,0,4))      # averaging people blurs the hips' quick parts
    F=F*tune
    for c,a in add.items():F[K[c],0]+=a
    length=num['length']*o['length']*body.leg
    n=max(24,2*int(round(length/mps*fps/2)));M_=1 if seed is None else cycles;T=M_*n
    ph=np.arange(n)/n;PH=np.tile(ph,M_);t=np.arange(T)/n
    even,odd=np.tile(curve(F,ph),M_),np.tile(curve(F,ph+.5),M_)
    lop,lod=np.zeros((2,len(NAMES),T));pace=np.zeros(T);prints=np.zeros((2,M_))
    if seed is not None:
        rng=np.random.default_rng(seed);o['wobble']*=np.exp(o['steady']*np.clip(rng.normal(),-2,2))   # some people walk like clockwork, some don't
        for dirs,size,far in ((crowd.wobble,o['wobble'],1),(crowd.limp,o['wobble'],-1)):
            for w,a in zip(dirs,drift(rng,M_,n,len(dirs))*size):
                Q=crowd.split(w)[0]*tune*np.exp(-o['calm']*k);Q[[K[b+'_pitch'] for b in TRUNK]]*=o['upright'];x,y=np.tile(curve(Q,ph),M_)*a,np.tile(curve(Q,ph+.5),M_)*a
                if far>0:even=even+x;odd=odd+y
                else:lop+=x;lod+=y
        for w in crowd.uneven:
            Q=crowd.split(w)[0]*tune*rng.normal()*o['uneven'];lop+=np.tile(curve(Q,ph),M_);lod+=np.tile(curve(Q,ph+.5),M_)
        pace=drift(rng,M_,n)[0]*o['tempo'];pace-=pace.mean()
        prints=rng.normal(size=(2,M_))*o['step']*body.leg
    way=length*(t+np.cumsum(pace)/n)
    trunk=even+lop;hips=np.stack([trunk[K['side']]*body.leg,trunk[K['rise']]*body.leg,trunk[K['surge']]*body.leg+way],1)
    release=float(np.clip(num['stance']-LATE+o['stance'],.5,.74))
    P,i=embody(trunk,[even+lop,odd-lod],hips,n,M_,release,.5*num['width']*o['width']*body.leg,length*M_,body,o,prints)
    if M_==1:P=np.concatenate([P+[0,0,length*j] for j in range(cycles)])
    i.update(stride=length,seconds=n/fps,mps=length/(n/fps),down=[np.tile(d,len(P)//T) for d in i['down']]);return P,i

def embody(trunk,limb,hips,n,M_,release,half,far,body=OAKUM,o=DEFAULT,prints=None):
    """Channels of M_ strides of n frames, each from left strike to left strike, onto a body with feet that hold the ground.
    hips: path of the hips in metres. half: half the width between the feet. far: how far the whole walk goes."""
    T=M_*n;ph=np.arange(n)/n;t=np.arange(T)/n;prints=np.zeros((2,M_)) if prints is None else prints
    c=lambda x,f=None:(trunk if f is None else limb[f])[K[x]]
    turn={b:rot(c(b+'_pitch'),c(b+'_yaw'),c(b+'_roll')) for b in TRUNK}
    out={};legs=[];s=body.sole
    down=ph<=release;e=np.where(down)[0][-1];dp=1/n;Ls=1-ph[e]
    p=np.clip((ph-ph[e])/Ls,0,1);s0,s1,s2=bend(p)
    def carry(g):
        """g[stride, phase] is right while the foot is down; in the air it moves to the next print without a jolt."""
        nx=np.roll(g,-1,0);v0=(g[:,e]-g[:,e-1])/dp;v1=(nx[:,1]-nx[:,0])/dp
        return np.where(down,g,g[:,[e]]+(nx[:,[0]]-g[:,[e]])*s0+v0[:,None]*Ls*s1+v1[:,None]*Ls*s2)
    for f,sg in ((0,1),(1,-1)):
        m=np.array([sg,1,1.]);r=f*(n//2)
        own=lambda x,r=r:np.roll(x,-r,0).reshape((M_,n)+x.shape[1:])            # from this foot's own strike; r is bound here, since the name is used again below
        back=lambda x,r=r:np.roll(x.reshape((T,)+x.shape[2:]),r,0)
        hip=np.einsum('tij,j->ti',turn['pelvis'],body.hip*m-body.pelvis)
        d_th=direction(c('thigh',f),c('thigh_out',f)*sg);d_sh=direction(c('shank',f)-o['knee'],c('shank_out',f)*sg)
        free=hip+body.leg*(PART*d_th+(1-PART)*d_sh)         # where the capture's leg would put the ankle, from the hips
        pitch=c('foot',f)*1.;pitch=pitch*np.where(pitch>0,o['heel'],o['push'])      # + is toes up
        toe=np.clip(c('toe',f)-pitch,-.1,.7);yaw=c('foot_out',f).mean()
        # the sole: bend its front about the ball, then turn the foot about the ankle
        rel=body.ball-body.ankle;x=s[:,0];y=s[:,1]-body.ankle[1]
        ca,sa=np.cos(toe)[:,None],np.sin(toe)[:,None];bx,by=x-rel[2],y-rel[1]
        px=x+(rel[2]+bx*ca-by*sa-x)*s[:,2];py=y+(rel[1]+bx*sa+by*ca-y)*s[:,2]
        ca,sa=np.cos(pitch)[:,None],np.sin(pitch)[:,None];qx,qy=px*ca-py*sa,px*sa+py*ca
        low=qy.min(1);floor=-low;press=np.exp((low[:,None]-qy)/.0015);press/=press.sum(1,keepdims=True)
        legs.append(dict(sg=sg,own=own,back=back,hip=hip,free=free,pitch=pitch,toe=toe,yaw=yaw,d_th=d_th,floor=floor))
        L=legs[-1]
        # Roll: while the foot is down the pressed part of the sole stands still, so the ankle moves by the rest.
        X,W=own(qx),own(press);st=np.zeros((M_,n));st[:,1:]=-np.einsum('mij,mij->mi',.5*(W[:,1:]+W[:,:-1]),X[:,1:]-X[:,:-1])
        plan=np.cumsum(st,1);plan-=plan[:,[np.argmin(abs(ph-.25))]]
        hz=np.roll(hips[:,2],-r);hz=hz+np.where(np.arange(T)>=T-r,far,0);world=(own(free[:,2])+hz.reshape(M_,n))
        mid=(ph>.12)&(ph<.40);spot=np.median((world-plan)[:,mid],1,keepdims=True)
        L['z']=back(world+carry(plan+spot-world)-hz.reshape(M_,n))           # from the hips' own place
        w=np.tile((sg*half+prints[f])[:,None],(1,n))
        L['x']=back(carry(w)+sg*.35*max(0,body.hip[0]-half)*np.sin(np.pi*np.clip((ph-release)/(1-release),0,1))**2)-hips[:,0]
        L['down']=back(np.tile(down,(M_,1)))
    # The hips stand as high as the standing legs allow, plus the capture's own rise and fall.
    base=np.full(T,1e9);reach=body.leg-o['crouch']
    for L in legs:
        h=L['hip'];dx,dz=L['x']-h[:,0],L['z']-h[:,2]
        lim=L['floor']+np.sqrt(np.maximum(reach**2-dx**2-dz**2,.01))-h[:,1]-hips[:,1]
        base=np.minimum(base,np.where(L['down'],lim,1e9))
    stand=[(L['floor']-L['free'][:,1]-hips[:,1])[L['back'](np.tile((ph>.1)&(ph<.45),(M_,1)))] for L in legs]
    top=np.median(np.concatenate(stand))+o['height'];
    # ...and let them give a little, frame by frame, so that a standing leg keeps the bend it had in the capture
    w=np.stack([L['back'](np.tile(np.where(down,np.sin(np.pi*np.clip(ph/release,0,1))**2,0),(M_,1))) for L in legs])+1e-6
    want=(w*np.stack([L['floor']-L['free'][:,1]-hips[:,1] for L in legs])).sum(0)/w.sum(0)-top
    r=max(3,n//10);q=np.hanning(2*r+1);q/=q.sum();want=np.convolve(np.concatenate([want[-r:],want,want[:r]]),q,'valid')
    hips=hips+np.outer(o['give']*want,[0,1,0]);base=base-o['give']*want;over=np.minimum(0,base-top)
    q=np.hanning(9);q/=q.sum();over=np.convolve(np.concatenate([over[-4:],over,over[:4]]),q,'valid')
    hipy=top+hips[:,1]+over
    for L in legs:
        y=L['own'](L['free'][:,1]+hipy);fl=L['own'](L['floor']);hump=np.sin(np.pi*p)
        y=y+carry(fl-y)+o['lift']*hump**2
        short=fl+.012*hump**2-y
        y=np.where(down,y,y+.004*np.logaddexp(0,short/.004)*np.sqrt(np.maximum(hump,0)))
        L['ankle']=np.stack([L['x'],L['back'](y),L['z']],1)
    base_=np.stack([hipy*0,hipy,hipy*0],1);pos={'pelvis':base_}
    q=base_+np.einsum('tij,j->ti',turn['pelvis'],body.waist-body.pelvis);pos['waist']=q
    q=q+np.einsum('tij,j->ti',turn['spine'],body.thorax-body.waist);pos['thorax']=q
    pos['chest']=q+turn['chest'][:,:,2]*.1
    nk=q+np.einsum('tij,j->ti',turn['chest'],body.neck-body.thorax);pos['neck']=nk
    hd=nk+np.einsum('tij,j->ti',turn['neck'],(body.crown-body.neck)*.28);pos['head']=hd+np.einsum('tij,j->ti',turn['head'],(body.crown-body.neck)*.72)
    pos['face']=pos['head']+turn['head'][:,:,2]*.1
    for f,L in enumerate(legs):
        sg=L['sg'];S='L' if sg>0 else 'R';m=np.array([sg,1,1.])
        hip=base_+L['hip'];d=L['ankle']-hip;D=np.linalg.norm(d,axis=1);ax=d/D[:,None];D=np.minimum(D,body.leg-.002)
        run=(D**2+body.thigh**2-body.shank**2)/(2*D)
        pole=np.stack([L['yaw']*sg*.6+0*D+L['d_th'][:,0]*.5,0*D,1+0*D],1)     # knees point ahead, a little out with the foot
        pole-=ax*np.sum(ax*pole,1,keepdims=True);pole/=np.linalg.norm(pole,axis=1,keepdims=True)
        pos['hip_'+S]=hip;pos['knee_'+S]=hip+ax*run[:,None]+pole*np.sqrt(np.maximum(body.thigh**2-run**2,0))[:,None]
        pos['ankle_'+S]=hip+ax*D[:,None]
        R=rot(-L['pitch'],0*D+L['yaw']*sg,0*D);R2=rot(-(L['pitch']+L['toe']),0*D+L['yaw']*sg,0*D)
        pos['ball_'+S]=pos['ankle_'+S]+np.einsum('tij,j->ti',R,(body.ball-body.ankle)*m)
        pos['tip_'+S]=pos['ball_'+S]+np.einsum('tij,j->ti',R2,(body.tip-body.ball)*m)
        out['foot_'+S],out['toe_'+S]=R,R2
        col=turn['chest']@rot(c('collar_pitch',f),c('collar_yaw',f)*sg,c('collar_roll',f)*sg)
        sh_=pos['thorax']+np.einsum('tij,j->ti',turn['chest'],body.collar*m-body.thorax)+np.einsum('tij,j->ti',col,(body.shoulder-body.collar)*m)
        el=sh_+np.linalg.norm(body.elbow-body.shoulder)*direction(c('arm',f),(c('arm_out',f)+o['arm_out'])*sg)
        wr=el+np.linalg.norm(body.wrist-body.elbow)*direction(c('fore',f)+o['elbow'],(c('fore_out',f)+o['arm_out']*.5)*sg)
        pos['shoulder_'+S],pos['elbow_'+S],pos['wrist_'+S]=sh_,el,wr
        pos['hand_'+S]=wr+(wr-el)*.35
        out['collar_'+S]=col
    P=np.stack([pos[j] for j in capture.JOINTS],1)+np.stack([hips[:,0],0*t,hips[:,2]],1)[:,None]
    return P,dict(frames=T,release=release,turn=turn,parts=out,down=[L['down'] for L in legs])

SWAP=[J[n[:-1]+dict(L='R',R='L').get(n[-1],'')] if n[-2:] in('_L','_R') else J[n] for n in capture.JOINTS]
def take(P,R,ss):
    """A real person's own steps as channels, frame by frame: the longest unbroken run of clean strides, closed into a loop.
    Lengths are in legs."""
    runs=[]
    for side in 'LR':
        for s in sorted([s for s in ss if s['side']==side],key=lambda s:s['start']):
            if runs and runs[-1][-1]['side']==side and runs[-1][-1]['end']==s['start']:runs[-1].append(s)
            else:runs.append([s])
    run=max(runs,key=len);side=run[0]['side'];hit={s[k] for s in ss if s['side']!=side for k in('start','end')}
    if side=='R':
        P=P[:,SWAP]*[-1,1,1];Z=np.diag([-1.,1,1]);R=Z@R[:,[0,1,2,3,4,6,5]]@Z
    at=[run[0]['start']]
    for s in run:
        m=[h for h in hit if s['start']<h<s['end']];at+=[m[0] if m else s['start']+s['scalars']['step_ratio']*(s['end']-s['start']),s['end']]
    leg=np.median([s['leg'] for s in run]);k=1/leg;M_=len(run);n=max(24,2*int(round(np.mean([s['end']-s['start'] for s in run])/2)))
    P=smooth(P,10.);R=smooth(R.reshape(len(R),-1),10.).reshape(R.shape)
    clock=np.interp(np.arange(M_*n+1)/(n/2),np.arange(len(at)),at);lo=np.minimum(np.floor(clock).astype(int),len(P)-2);f=clock-lo
    hip=.5*(P[:,J['hip_L']]+P[:,J['hip_R']]);z=(hip[at[-1]]-hip[at[0]])*[1,0,1];far=np.linalg.norm(z);z/=far;F=np.stack([np.cross([0,1,0],z),[0,1,0],z])
    p=(P[lo]*(1-f)[:,None,None]+P[lo+1]*f[:,None,None]-hip[at[0]]*[1,0,1])@F.T
    r=F@(R[lo]*(1-f)[:,None,None,None]+R[lo+1]*f[:,None,None,None])
    trunk=np.zeros((len(NAMES),len(clock)));limb=[trunk.copy(),trunk.copy()]
    for b,q in dict(pelvis='root',spine='upperback',chest='thorax',neck='lowerneck',head='head').items():
        trunk[K[b+'_pitch']],trunk[K[b+'_yaw']],trunk[K[b+'_roll']]=euler(r[:,TURNS.index(q)])
    ph=(np.arange(len(clock))/n)%1
    for i,(S,sg) in enumerate((('L',1),('R',-1))):
        at_=lambda q:p[:,J[q+'_'+S]]
        for q,(u,w) in dict(thigh=('hip','knee'),shank=('knee','ankle'),foot=('ankle','ball'),toe=('ball','tip'),arm=('shoulder','elbow'),fore=('elbow','wrist')).items():
            x,y=swing(at_(w)-at_(u));limb[i][K[q]]=x
            if q!='toe':limb[i][K[q+'_out']]=y*sg
        x,y,w=euler(np.swapaxes(r[:,TURNS.index('thorax')],1,2)@r[:,TURNS.index(('l' if S=='L' else 'r')+'clavicle')])
        limb[i][K['collar_pitch']],limb[i][K['collar_yaw']],limb[i][K['collar_roll']]=x,y*sg,w*sg
        own=(ph-.5*i)%1;mid=(own>1/6)&(own<1/3)
        for q in('foot','toe'):limb[i][K[q]]-=np.median(limb[i][K[q]][mid])
    h=.5*(p[:,J['hip_L']]+p[:,J['hip_R']])*k;h[:,1]-=h[:,1].mean()
    h[:,0]-=np.polyval(np.polyfit(clock,h[:,0],1),clock)
    T=M_*n;ramp=np.arange(T+1)/T                       # spread the small gap between first and last frame over the run
    for q in (trunk,*limb):q-=(q[:,[-1]]-q[:,[0]])*ramp
    for q in(0,1):h[:,q]-=(h[-1,q]-h[0,q])*ramp
    far=h[-1,2]-h[0,2]
    mid=lambda q:float(np.median([s['scalars'][q] for s in run]))
    return dict(trunk=trunk[:,:-1],limb=[q[:,:-1] for q in limb],hips=h[:-1],far=far,n=n,strides=M_,clock=clock-clock[0],stance=mid('stance'),half=.5*mid('width'),
        froude=far*leg/((clock[-1]-clock[0])/FPS)/np.sqrt(G*leg))
def perform(t,body=OAKUM,loops=3,o=DEFAULT,seconds=None):
    """a take, on this body. seconds: how long the whole run lasts, if not as long as it did"""
    n,M_=t['n'],t['strides'];T=n*M_;far=t['far']*body.leg
    Q,info=embody(t['trunk'],t['limb'],t['hips']*body.leg,n,M_,float(np.clip(t['stance']-LATE+o['stance'],.5,.74)),t['half']*o['width']*body.leg,far,body,o)
    time=t['clock']*(1 if seconds is None else seconds*FPS/t['clock'][-1]);even=np.arange(int(time[-1]))*time[-1]/int(time[-1]);j=np.interp(even,time,np.arange(T+1))
    Q=np.concatenate([Q,Q[:1]+[0,0,far]]);lo=np.minimum(j.astype(int),T-1);f=(j-lo)[:,None,None];Q=Q[lo]*(1-f)+Q[lo+1]*f
    info.update(strides=M_,at=j,mps=far/(time[-1]/FPS),down=[np.tile(d[lo],loops) for d in info['down']]);return np.concatenate([Q+[0,0,far*i] for i in range(loops)]),info
def replay(P,R,ss,body=OAKUM,loops=3):return perform(take(P,R,ss),body,loops)

def like(crowd,t,mps,push=None,lean=None,body=OAKUM,gain=None,add=None,how=None,loops=3,fade=0.):
    """A new walk that keeps every small thing one real person did: a take, moved to another speed the way people change with
    speed, and pushed towards other habits. push: shared habits, lean: lopsided ones, both as in Crowd.
    fade: how fast the push dies out in the quicker parts of a stride, above the hips. Two people's quick parts don't line up, so adding them only shakes."""
    o={**DEFAULT,**(how or {})};fr=mps/np.sqrt(G*body.leg)
    x=((basis(fr)-basis(t['froude']))@crowd.coef)[0]
    Q,num=crowd.split(x);B,more=crowd.split(0*x if push is None else push);W=0*Q if lean is None else crowd.split(lean)[0]
    k=np.exp(-fade*np.maximum(0,np.arange(H+1)-1));top=np.array([c not in LEGS for c in NAMES])[:,None];k=np.where(top,k,1);Q=Q+B*k;W=W*k;num={a:num[a]+more[a] for a in num}
    n,M_=t['n'],t['strides'];ph=np.arange(n)/n;c=lambda F,d=0:np.tile(curve(F,ph+d),M_)
    trunk=t['trunk']+c(Q)+c(W);limb=[t['limb'][0]+c(Q)+c(W),t['limb'][1]+c(Q,.5)-c(W,.5)]
    for ch,g in(gain or {}).items():
        for q in(trunk,*limb):a=q[K[ch]];a[:]=a.mean()+(a-a.mean())*g
    for ch,a in(add or {}).items():
        for q in(trunk,*limb):q[K[ch]]+=a
    hips=t['hips']+np.stack([(c(Q)+c(W))[K['side']],c(Q)[K['rise']],c(Q)[K['surge']]],1)
    was=t['far']/M_;now=max(.5*was,(was+num['length'])*o['length']);hips[:,2]+=np.arange(n*M_)/n*(now-was)
    v=dict(t,trunk=trunk,limb=limb,hips=hips,far=now*M_,stance=t['stance']+num['stance'],half=max(.01,t['half']+.5*num['width']))
    P,i=perform(v,body,loops,o,seconds=now*M_*body.leg/mps);i['stride']=now*body.leg;return P,i

def slide(P,info,body=OAKUM):
    """Metres of sole travel per stride while pressed to the ground: ankle, against the rolling sole's own answer, at mid-stance."""
    got=[]
    for S,d in zip('LR',info['down']):
        a=P[:,J['ball_'+S]];v=np.linalg.norm(np.diff(a[:,[0,2]],axis=0),axis=1)*FPS;h=a[:,1]
        still=d[1:]&d[:-1]&(h[1:]<h[d].min()+.004)                  # its own lowest: some people stand with the ball a little up
        got.append(v[still].mean() if still.any() else 9)
    return float(max(got))
