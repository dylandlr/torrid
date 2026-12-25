"""One stride of a captured runner on Oakum's own bones, at the game's running speed, as a loop.
    python on_body_run.py RIG.npz OUT.npz [metres a second] [steps a minute]
The capture is CMU 127_06, 4.17 m/s at 185 steps a minute; nobody in that library runs straight and evenly any faster. The game runs at
5.96 m/s, and 186 steps a minute, so the timing stays and only the stride grows. Faster runners at one cadence spend less time on the ground
and more in the air, while the legs swing only a little wider. So here: contact is shortened, the feet's path under the hips is widened by what
the shorter contact still asks for, and the hips rise and fall as gravity and the shorter push demand. Trunk, head and arms are the
capture's own. Frame of the capture: left, up, ahead, metres."""
import sys
import numpy as np
import capture,people,walker,on_body as ob
from capture import J,TURNS
from measure import smooth
from scipy.interpolate import PchipInterpolator,CubicSpline
CLIP,FIRST,LAST='127_06',31,70               # left foot furthest ahead, to the same again
DOWN={'L':(3.3,15.2),'R':(22.2,35.2)}        # frames after FIRST in which the ball of the foot stands still
N=64;EVEN=.6                                 # his two sides differ more than a loop can repeat: this share of the way to their mean
GRAVITY=9.81
REACH=1.1                                    # how far the body travels over a standing foot, in legs
AHEAD=.03                                    # the feet land this much further ahead of the hips than the runner's, metres
SIDES='LR'
UPRIGHT=.17                                  # he leans 28 degrees, twice as far as the other runners, because he is still gaining speed: taken back, arms and all

# His coat stands further out than a runner's hips. On the back swing the elbow and the wrist are moved this far out, metres
CLEAR=(.06,.10)

def source():
    r=next(r for r in people.index() if r['id'].startswith(CLIP));people.fetch([r]);P,R=capture.glb(people.path(r),turns=True)
    P=smooth(P,14.);R=smooth(R.reshape(len(R),-1),12.).reshape(R.shape)
    a,b=FIRST,LAST;z=(P[b,0]-P[a,0])*[1,0,1];far=np.linalg.norm(z);z/=far;F=np.stack([np.cross([0,1,0],z),[0,1,0],z])
    P=(P[a:b+1]-P[a,0]*[1,0,1])@F.T;R=F@R[a:b+1];n=b-a;u=np.arange(n+1)/n
    hip=.5*(P[:,J['hip_L']]+P[:,J['hip_R']]);leg=np.mean([np.linalg.norm(P[:,J['hip_'+S]]-P[:,J['knee_'+S]],axis=1)+np.linalg.norm(P[:,J['knee_'+S]]-P[:,J['ankle_'+S]],axis=1) for S in SIDES])
    # close the loop: the small difference between first and last frame is spread over the stride
    shut=lambda x:x-(x[-1]-x[0])*(u-.5).reshape((-1,)+(1,)*(x.ndim-1))
    ring=lambda x:CubicSpline(u,np.concatenate([(y:=shut(x))[:-1],y[:1]]),bc_type='periodic')
    way=lambda p,q:P[:,J[q]]-P[:,J[p]]
    c=dict(leg=leg,n=n,far=far,rise=ring(hip[:,1]),side=ring(hip[:,0]),surge=ring(hip[:,2]-far*u))
    for k,b_ in dict(pelvis='root',spine='upperback',chest='thorax',neck='lowerneck',head='head',collar_L='lclavicle',collar_R='rclavicle').items():c[k]=ring(R[:,TURNS.index(b_)])
    for S in SIDES:
        c['ankle_'+S]=ring(way('hip_'+S,'ankle_'+S)/leg);c['knee_'+S]=ring(way('hip_'+S,'knee_'+S)/leg)
        for k,(p,q) in dict(foot=('ankle','ball'),toe=('ball','tip'),arm=('shoulder','elbow'),fore=('elbow','wrist')).items():
            v=way(p+'_'+S,q+'_'+S)
            if k in('foot','toe'):c[k+'_'+S]=ring(np.stack([np.unwrap(np.arctan2(v[:,1],v[:,2])),np.arctan2(v[:,0],np.hypot(v[:,1],v[:,2]))],1))
            else:c[k+'_'+S]=ring(v/np.linalg.norm(v,axis=1,keepdims=True))
    return c

MIR=np.diag([-1.,1,1])
def even(c,k):
    """k of the way to a runner whose left and right are alike"""
    o=dict(c);h=.5*k
    def mix(a,b,flip):return lambda u:a(u%1)*(1-h)+flip(b((u+.5)%1))*h
    for q in('rise','surge'):o[q]=mix(c[q],c[q],lambda x:x)
    o['side']=mix(c['side'],c['side'],lambda x:-x)
    for q in('pelvis','spine','chest','neck','head'):o[q]=mix(c[q],c[q],lambda x:MIR@x@MIR)
    for S,O in('LR','RL'):
        o['collar_'+S]=mix(c['collar_'+S],c['collar_'+O],lambda x:MIR@x@MIR)
        for q in('ankle','knee','arm','fore'):o[q+'_'+S]=mix(c[q+'_'+S],c[q+'_'+O],lambda x:x*[-1,1,1])
        for q in('foot','toe'):o[q+'_'+S]=mix(c[q+'_'+S],c[q+'_'+O],lambda x:x*[1,-1])
    return o

def straighten(c,a):
    X=walker.rot(*np.array([[-a],[0.],[0.]]))[0];o=dict(c)
    for q in('spine','chest','neck','head','collar_L','collar_R'):o[q]=lambda u,f=c[q]:X@f(u)
    for q in('arm_L','arm_R','fore_L','fore_R'):o[q]=lambda u,f=c[q]:f(u)@X.T
    return o

def bounce(contact,step,n=400):
    """height of a body that is thrown from step to step, pushed up by a half sine while a foot is down. contact, step in seconds; 0 is mid-contact"""
    t=np.arange(n)/n*step;t=np.where(t>step/2,t-step,t);a=np.where(abs(t)<contact/2,np.cos(np.pi*t/contact)*np.pi/2*GRAVITY*step/contact,0)-GRAVITY
    a-=a.mean();f=np.fft.rfftfreq(n,step/n)*2*np.pi;A=np.fft.rfft(a);A[1:]/=-f[1:]**2;A[0]=0;y=np.fft.irfft(A,n);return CubicSpline(np.arange(n+1)/n,np.r_[y,y[:1]],bc_type='periodic')

def hermite(u,a,b,x0,x1,v0,v1):
    """from x0 at a to x1 at b, with the speeds v0 and v1"""
    p=((u-a)/(b-a))[:,None];h=b-a;return x0*(1+2*p)*(1-p)**2+v0*h*p*(1-p)**2+x1*p*p*(3-2*p)-v1*h*p*p*(1-p)

def run(c,mps,spm,rig,contact=None,body=walker.OAKUM):
    n=c['n'];stride=120/spm;far=mps*stride;u=np.arange(N)/N;scale=body.leg
    was={S:((DOWN[S][0]/n),(DOWN[S][1]/n)) for S in SIDES};wide=np.mean([b-a for a,b in was.values()]);own=c['far']*60/n
    contact=contact or REACH*body.leg/mps/stride                          # part of the stride a foot is down
    mid={'L':.5*(sum(was['L'])/2+sum(was['R'])/2-.5),};mid['R']=mid['L']+.5
    gain=mps*contact/(own*wide)*c['leg']/scale                             # how much wider the feet travel under the hips, in legs
    P=np.zeros((N,len(J),3));turn={b:c[b](u) for b in walker.TRUNK};turn={b:ob.tidy(m) for b,m in turn.items()};parts={}
    new,old=bounce(contact*stride,stride/2),bounce(wide*n/60,n/120)
    s=2*((u-mid['L'])%.5);so=2*((u-mid['L'])%.5)
    hips=np.stack([c['side'](u)-c['side'](u).mean(),(c['rise'](u)-c['rise'](u).mean())+new(s)-old(so),c['surge'](u)-c['surge'](u).mean()],1)
    feet={}
    for S,sg in zip(SIDES,(1,-1)):
        m=np.array([sg,1,1.]);a,b=mid[S]-contact/2,mid[S]+contact/2;a0,b0=was[S]
        w=(u-a)%1                                       # since this foot came down; src: the same moment in the capture
        # the speed through the capture may not jump as the foot lands and leaves
        k=np.array([0,contact*.15,contact*.85,contact+.15*(1-contact),1-.15*(1-contact),1]);v=np.array([a0+0,a0+.15*(b0-a0),a0+.85*(b0-a0),b0+.15*(a0+1-b0),b0+.85*(a0+1-b0),a0+1])
        src=PchipInterpolator(np.r_[k[-2]-1,k,1+k[1]],np.r_[v[-2]-1,v,1+v[1]])(w)%1
        hip=np.einsum('tij,j->ti',turn['pelvis'],body.hip*m-body.pelvis)
        an=c['ankle_'+S](src)*scale;kn=c['knee_'+S](src)*scale;f=c['foot_'+S](src).copy();t=c['toe_'+S](src).copy()
        g=(w>.3*contact)&(w<.55*contact);flat=np.median(f[g,0]);toe0=np.median((t-f)[g,0])
        pitch=f[:,0]-flat;bendy=np.clip((t[:,0]-f[:,0])-toe0,-.1,.75);yaw=np.full(N,np.median(f[g,1]))
        # flat while the weight is on it, and rolling over the ball with the heel up
        Rf=walker.rot(-pitch,yaw,0*u);Rt=walker.rot(-(pitch+bendy),yaw,0*u);parts['foot_'+S],parts['toe_'+S]=Rf,Rt
        ball=hip+an+np.einsum('tij,j->ti',Rf,(body.ball-body.ankle)*m)
        down=w<=contact;feet[S]=dict(w=w,down=down,ball=ball,Rf=Rf,Rt=Rt,m=m,knee=kn,hip=hip,pitch=pitch)
    # the ball of the foot stands still while it is down; the difference is let out through the swing without a jolt
    for S in SIDES:
        q=feet[S];w,down,ball=q['w'],q['down'],q['ball'];o=np.argsort(w);W=w[o];B=ball[o]+hips[o]*[1,0,1];d=down[o]
        want=B.copy();v=-far;tm=W[d]
        zmid=(B[d,2]-v*tm).mean();want[d,2]=zmid+AHEAD+v*tm;want[d,0]=B[d,0].mean()
        e=want-B;i=np.where(d)[0];sl=lambda j,k:(e[k]-e[j])/(W[k]-W[j])
        out=~d;e[out]=hermite(W[out],W[i[-1]],1+W[i[0]],e[i[-1]],e[i[0]],sl(i[-3],i[-1]),sl(i[0],i[2]));e[:,1]=0
        g=np.empty_like(e);g[o]=e;q['ball']=ball+g;q['ankle']=q['ball']-np.einsum('tij,j->ti',q['Rf'],(body.ball-body.ankle)*q['m']);q['fix']=float(abs(e[:,2]).max())
    return dict(P=P,turn=turn,parts=parts,hips=hips,feet=feet,far=far,contact=contact,gain=gain,mid=mid,stride=stride)

def stand(c,r,rig,body):
    """heights: the real sole on the ground while the foot is down, the capture's height with room under it in the air; then the hips"""
    hips,feet=r['hips'].copy(),r['feet'];info=dict(turn=r['turn'],parts=r['parts']);bend=[]
    for S,s in ob.REAL.items():
        q=feet[S];D={b+s:ob.C@q[k]@ob.C.T for b,k in(('foot','Rf'),('toe','Rt'))}
        q['sole']=-ob.low(D,np.zeros(N),rig,s)/100                              # how high the ankle is above the lowest point of the boot
        
    # hips as high as lets the standing legs bend as much as the runner's
    need=[]
    for S in SIDES:
        q=feet[S];g=(q['w']>.25*r['contact'])&(q['w']<.75*r['contact']);src=np.linalg.norm(c['ankle_'+S](np.linspace(*[x/c['n'] for x in DOWN[S]],9)[2:7]%1),axis=1).mean()*body.leg
        d=q['ankle']-q['hip'];need.append((q['sole']+np.sqrt(np.maximum(src**2-d[:,0]**2-d[:,2]**2,0))-q['hip'][:,1]-hips[:,1])[g].mean())
    hips[:,1]+=np.mean(need)
    for S in SIDES:
        q=feet[S];w,ct=q['w'],r['contact'];y=q['ankle'][:,1]+hips[:,1];o=np.argsort(w);W=w[o];d=q['down'][o];e=(q['sole']-y)[o];i=np.where(d)[0];out=~d
        p=(W[out]-W[i[-1]])/(1+W[i[0]]-W[i[-1]]);e[out]=e[i[-1]]*(1-walker.bend(p)[0])+e[i[0]]*walker.bend(p)[0]
        g=np.empty(N);g[o]=e;y=y+g;pw=np.clip((w-ct)/(1-ct),0,1);floor=.022*np.minimum(1,np.minimum(pw/.12,(1-pw)/.12));over=y-q['sole']-floor
        y=np.where(q['down'],y,q['sole']+floor+np.minimum(1,np.minimum(pw/.06,(1-pw)/.06))*.004*np.logaddexp(0,over/.004))
        q['y']=y
    return hips

def joints(c,r,hips,body=walker.OAKUM):
    u=np.arange(N)/N;t=r['turn'];pos={};base=hips*[0,1,0];pos['pelvis']=base;e=lambda M,v:np.einsum('tij,j->ti',M,v)
    pos['waist']=base+e(t['pelvis'],body.waist-body.pelvis);pos['thorax']=pos['waist']+e(t['spine'],body.thorax-body.waist);pos['chest']=pos['thorax']+t['chest'][:,:,2]*.1
    pos['neck']=pos['thorax']+e(t['chest'],body.neck-body.thorax);hd=pos['neck']+e(t['neck'],(body.crown-body.neck)*.28);pos['head']=hd+e(t['head'],(body.crown-body.neck)*.72);pos['face']=pos['head']+t['head'][:,:,2]*.1
    short=0
    for S in SIDES:
        q=r['feet'][S];m=q['m'];hip=base+q['hip'];an=q['ankle'].copy();an[:,1]=q['y'];d=an-hip;D=np.linalg.norm(d,axis=1);top=body.leg-.006
        ease=np.where(q['down'],D,top-.008*np.logaddexp(0,(top-D)/.008));d=d*(ease/D)[:,None];an=hip+d;D=ease       # in the air a leg that would have to be longer than it is trails less
        short=max(short,(D-body.leg).max());ax=d/D[:,None];D=np.minimum(D,body.leg-.002)
        x=(D**2+body.thigh**2-body.shank**2)/(2*D);a=c['ankle_'+S];kn=q['knee'];pole=kn-ax*np.sum(ax*kn,1,keepdims=True)
        pole=pole+np.array([0,0,.02])-ax*(ax@np.array([0,0,.02]))[:,None];pole/=np.linalg.norm(pole,axis=1,keepdims=True)
        pos['hip_'+S],pos['ankle_'+S]=hip,an;pos['knee_'+S]=hip+ax*x[:,None]+pole*np.sqrt(np.maximum(body.thigh**2-x**2,0))[:,None]
        pos['ball_'+S]=an+e(q['Rf'],(body.ball-body.ankle)*m);pos['tip_'+S]=pos['ball_'+S]+e(q['Rt'],(body.tip-body.ball)*m)
        col=ob.tidy(c['collar_'+S](u));r['parts']['collar_'+S]=col;sh=pos['thorax']+e(t['chest'],body.collar*m-body.thorax)+e(col,(body.shoulder-body.collar)*m)
        up,low=np.linalg.norm(body.elbow-body.shoulder),np.linalg.norm(body.wrist-body.elbow);arm,fore=up*ob.unit(c['arm_'+S](u)),low*ob.unit(c['fore_'+S](u))
        back=(sh+arm+fore-pos['pelvis'])[:,2];k=(back.max()-back)/np.ptp(back);k=np.clip(k/.6,0,1);k=(k*k*(3-2*k))[:,None];side=t['chest'][:,:,0]*m[0]
        arm=up*ob.unit(arm+side*CLEAR[0]*k);fore=low*ob.unit(fore+side*(CLEAR[1]-CLEAR[0])*k);el=sh+arm;wr=el+fore
        pos['shoulder_'+S],pos['elbow_'+S],pos['wrist_'+S]=sh,el,wr;pos['hand_'+S]=wr+(wr-el)*.35
    P=np.stack([pos[j] for j in capture.JOINTS],1)+np.stack([hips[:,0],0*u,hips[:,2]],1)[:,None];return P,float(short*100)

if __name__=='__main__':
    rig=np.load(sys.argv[1]);mps=float(sys.argv[3]) if len(sys.argv)>3 else 5.96;spm=float(sys.argv[4]) if len(sys.argv)>4 else 186.
    body=ob.booted(rig);c=straighten(even(source(),EVEN),UPRIGHT);r=run(c,mps,spm,rig,body=body);hips=stand(c,r,rig,body);P,short=joints(c,r,hips,body)
    print('stride %.1f cm, contact %.3f s, feet travel %.2f of the runner\'s, leg too short by %.1f cm, ball moved by up to %.1f cm'%(r['far']*100,r['contact']*r['stride'],r['gain'],short,100*max(q['fix'] for q in r['feet'].values())),'hips rise %.1f cm, height %.1f'%(np.ptp(hips[:,1])*100,hips[:,1].mean()*100))
    G,info=ob.fit(P+(np.arange(N)/N*r['far'])[:,None,None]*[0,0,1],dict(frames=N,at=np.arange(N)*1.,turn=r['turn'],parts=r['parts']),rig,r['far'],'A_Rigger_Sprint');print(info)
    np.savez(sys.argv[2],names=rig['names'],walk=G,stride=r['far']*100,source='CMU %s frames %d to %d'%(CLIP,FIRST,LAST),contact=r['contact'])
