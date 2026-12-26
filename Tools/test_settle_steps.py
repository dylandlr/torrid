"""Check SettleSteps.h: boots on the ground never slide, never jump, and come to rest where he can stand, at any frame rate.
  python -B Tools/test_settle_steps.py        needs g++ and numpy, no Unreal and no captures; the walk here is a drawn one"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent/'human_motion'))
from settle_steps import library,smoothstep,turn
L=library();STAND=np.array([[11.,12,3],[-11,12,3]]);ptr=lambda a:a.ctypes.data
def ball(i,phase,length,gone):
    """a walking foot in the body's frame: still on the ground to `gone`, then swung through"""
    T=(phase+.5*i)%1;side=11-22*i;mid=12+length*gone/2
    if T<gone:return np.array([side,mid-T*length,3.])
    p=(T-gone)/(1-gone);return np.array([side,mid-gone*length+length*gone*smoothstep(0,1,p),3+12*np.sin(np.pi*p)**2])
def run(want,seconds,rate,yaw=lambda t:0.,first=0.,jitter=0.,back=False,seed=0,held=0,way=None):
    """want(t): speed asked for, cm/s. way(t): the direction the keys ask for; he then turns after his path as the game has him do. Returns time, body, and for each foot ball, yaw, down"""
    s=L.make();L.reset(s,ptr(STAND),0.,0.,yaw(0.));L.held(s,held);rng=np.random.default_rng(seed);x=np.zeros(2);v=np.zeros(2);t=move=race=face=0.;rows=[]
    while t<seconds:
        dt=(1+jitter*rng.uniform(-1,1))/rate;t+=dt;a=yaw(t) if way is None else face;go=turn(a if way is None else way(t),np.array([0,want(t)*(-1 if back else 1),0]))[:2];v=v+(go-v)*min(1,13*dt);was=x;x=x+v*dt;V=np.linalg.norm(v)
        if way is not None and V>9:to=np.arctan2(-v[0],v[1])-face;face+=((to+np.pi)%(2*np.pi)-np.pi)*(1-np.exp(-15*dt));a=face
        race+=(smoothstep(250,540,V)-race)*min(1,12*dt);length=161*(1-race)+308*race;o=np.zeros(4);q=np.zeros(12)
        L.begin(s,dt,ptr(np.ascontiguousarray(x)),ptr(np.ascontiguousarray(was)),a,length,int(race>.05 or back),int(back),ptr(o));move+=(smoothstep(4,132,o[1])-move)*min(1,15*dt)
        w=np.ascontiguousarray([turn(a,STAND[i]*(1-move)+ball(i,o[0],length,.55*(1-race)+.3*race)*move)+[o[2],o[3],0] for i in(0,1)]);L.feet(s,dt,ptr(w),ptr(q))
        rows.append([t,dt,o[2],o[3],V,*q[[0,1,2,3,4,6,7,8,9,10]],*x,q[5],q[11],*(np.hypot(*(q[6*i:6*i+2]-w[i,:2])) if q[6*i+4]>0 else 0 for i in(0,1))])
    L.drop(s);return np.array(rows)
def check(name,R,quick=9.,end=True):
    assert np.isfinite(R).all(),name;out=[];turned=name.startswith(('corner','again'))
    assert np.linalg.norm(R[:,2:4]-R[:,15:17],axis=1).max()<17.01,(name,'the body left the game position')
    for i in(0,1):
        q=R[:,5+5*i:10+5*i];on=(q[1:,4]>0)&(q[:-1,4]>0);d=np.diff(q[:,:3],axis=0);slide=np.linalg.norm(d[:,:2],axis=1)[on].sum();twist=np.abs(np.diff(q[:,3]))[on].sum();fast=(np.linalg.norm(d,axis=1)/R[1:,1]).max()/100
        assert slide<1e-6 and twist<1e-6,(name,'a boot slides or twists on the ground, cm',slide,twist)
        assert fast<quick,(name,'a boot is thrown, m/s',fast);assert q[:,2].min()>2.9,(name,'a boot goes under the ground',q[:,2].min());out.append(fast)
        if not name.startswith(('run','back')):                  # every time a boot comes to bear weight there was one footfall, and no other
            falls=R[1:,17+i].sum();lands=((q[1:,4]>0)&(q[:-1,4]==0)).sum();assert falls<=lands if turned else falls==lands,(name,'footfalls against landings',falls,lands)
        if end:
            home=R[-1,2:4]+turn(R[-1,8+5*i],STAND[i])[:2]        # with the facing it stands at
            assert q[-1,4]>0 and np.linalg.norm(q[-1,:2]-home)<13,(name,'comes to rest where he cannot stand',np.linalg.norm(q[-1,:2]-home))
            late=R[1:,0][np.linalg.norm(d,axis=1)>1e-3];assert not len(late) or late[-1]<R[-1,0]-.5,(name,'never comes to rest')
    if turned:                                # a boot that steps after the path almost with the other one makes no second sound
        t=R[1:,0];heard=t[(R[1:,17:19]>0).any(1)];lands=t[((R[1:,[9,14]]>0)&(R[:-1,[9,14]]==0)).any(1)]
        assert np.diff(heard).min()>.2,(name,'two step sounds too close, s',np.diff(heard).min());far=max(np.abs(heard-x).min() for x in lands);assert far<.3,(name,'a boot lands with no sound near it, s',far)
    return max(out)
if __name__=='__main__':
    top={}
    for rate in(24,30,60,144):
        for k in range(12):
            off=2.4+k*.09;w=lambda t:150. if .6<t<off else 0.
            top['walk',rate]=max(top.get(('walk',rate),0),check('walk %d %d'%(rate,k),run(w,off+2.4,rate,jitter=.3,seed=k)))
            top['tap',rate]=max(top.get(('tap',rate),0),check('tap %d %d'%(rate,k),run(lambda t:150. if .6<t<.65+k*.05 else 0.,4.2,rate,jitter=.3,seed=k)))
            top['run',rate]=max(top.get(('run',rate),0),check('run %d %d'%(rate,k),run(lambda t:596. if .6<t<off else 0.,off+2.6,rate,jitter=.3,seed=k),22.))
            top['back',rate]=max(top.get(('back',rate),0),check('back %d %d'%(rate,k),run(w,off+2.4,rate,back=True,jitter=.3,seed=k)))
            top['curve',rate]=max(top.get(('curve',rate),0),check('curve %d %d'%(rate,k),run(w,off+2.4,rate,yaw=lambda t:.8*(min(t,off)-.6) if t>.6 else 0.,jitter=.3,seed=k)))
        for k in range(12):
            for a in(.8,1.57,2.36,3.1):                          # another key while walking: a planted boot must step after the path, or it drags the hips down
                n='corner %d %d %.1f'%(rate,k,a);R=run(lambda t:150. if .6<t<3.6 else 0.,6.,rate,way=lambda t:a if t>1.5+k*.09 else 0.,jitter=.3,seed=k)
                top['corner',rate]=max(top.get(('corner',rate),0),check(n,R,12. if a<3 else 26.));m=(R[:,0]>1.5+k*.09)&(R[:,0]<3.5)
                assert R[m,19:21].max()<30,(n,'a planted boot is left behind, cm',R[m,19:21].max())
        for k in range(6):check('held %d %d'%(rate,k),run(w,off+2.4,rate,jitter=.3,seed=k,held=1))
        for a in(-3.,-1.57,.4,1.57,3.):top['turn',rate]=max(top.get(('turn',rate),0),check('turn %d %.1f'%(rate,a),run(lambda t:0.,4.5,rate,yaw=lambda t:a*smoothstep(.5,1.,t),jitter=.3)))
        for k in range(6):check('again %d %d'%(rate,k),run(lambda t:150. if .6<t<2 or 2.1+k*.08<t<3.4 else 0.,6,rate,jitter=.3,seed=k))
    print('fastest boot, m/s',{' '.join(map(str,k)):round(v,1) for k,v in top.items() if k[1] in(30,144)})
    print('PASS boots stay where they are set down, at 24 to 144 frames a second, walking, running, backwards, curving, turning and changing direction')
