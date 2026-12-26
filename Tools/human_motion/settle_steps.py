"""Setting off, stopping and turning on the spot, simulated with the game's own formulas: how far do Oakum's boots slide,
now and with real steps?    python settle_steps.py RIG.npz WALK.npz STAND.npz
`Now` copies PlayerRigger.inl (speed, Move, Phase, the blend) and the foot lock in PlayerGround.inl. `Steps` runs the
proposal itself, Source/Torrid/SettleSteps.h (needs g++).
The ball of the foot is what stays put: the heel may roll over it."""
import sys
import numpy as np
from scipy.spatial.transform import Rotation as Q
DT=1/60;WALK=150.;LENGTH=161.;EASE=13.                           # EASE: how the game's speed closes on the wanted speed, 1/s
FLAT,GONE=.10,.55                                                # the walking clip's ball of the foot is still between these phases; before, the boot rolls over its heel
def smoothstep(a,b,x):q=np.clip((x-a)/(b-a),0,1);return q*q*(3-2*q)
def jerk(p):p=min(1,max(0,p));return p**3*(10+p*(-15+6*p))
def turn(a,p):c,s=np.cos(a),np.sin(a);return np.array([c*p[0]-s*p[1],s*p[0]+c*p[1],p[2]])
def near(a):return (a+np.pi)%(2*np.pi)-np.pi
def mix(A,B,f):
    qb=np.where((A[1]*B[1]).sum(1,keepdims=True)<0,-B[1],B[1]);q=A[1]*(1-f)+qb*f;return A[0]*(1-f)+B[0]*f,q/np.linalg.norm(q,axis=1,keepdims=True)
class Clip:
    def __init__(s,M,par):
        L=np.array([M[:,k] if p<0 else np.linalg.inv(M[:,p])@M[:,k] for k,p in enumerate(par)]);s.p=L[:,:-1,:3,3];s.n=M.shape[0]-1
        s.q=Q.from_matrix(L[:,:-1,:3,:3].reshape(-1,3,3)).as_quat().reshape(len(par),s.n,4)
    def at(s,u):x=(u%1)*s.n;a=int(x)%s.n;b=(a+1)%s.n;return mix((s.p[:,a],s.q[:,a]),(s.p[:,b],s.q[:,b]),x-int(x))
class Body:
    def __init__(s,rig,walk,stand):
        n=[str(x) for x in rig['names']];par=[n.index(str(p)) if str(p) in n else -1 for p in rig['parents']];s.names=n
        s.walk=Clip(walk,par);s.stand=Clip(stand,par);s.chain=[]
        for b in('toe_L','toe_R'):
            c=[n.index(b)]
            while par[c[-1]]>=0:c.append(par[c[-1]])
            s.chain.append(c[::-1])
        r=rig['rest'][:,:3,3];d=lambda a,b:np.linalg.norm(r[n.index(a)]-r[n.index(b)]);s.leg=d('thigh_L','shin_L')+d('shin_L','foot_L')
    def legs(s,phase,time,move):
        """ball, ankle and hip of each leg in the body's own frame: right, ahead, up, cm"""
        P=mix(s.stand.at(time/(s.stand.n*DT)),s.walk.at(phase),move);out=[]
        for c in s.chain:
            R=Q.identity();t=np.zeros(3);g={}
            for k in c:t=t+R.apply(P[0][k]);R=R*Q.from_quat(P[1][k]);g[s.names[k][:-2]]=t*[-1,-1,1]
            out.append((g['toe'],g['foot'],g['thigh']))
        return np.array(out)
class Now:
    """world balls of the feet as the game has them today"""
    phase=0.
    def __init__(s,body,first):s.lock=[None,None];s.phase=first;s.move=0.;s.body=body
    def step(s,t,x,v,yaw,go):
        s.move+=(smoothstep(4,132,v)-s.move)*min(1,15*DT);s.phase=(s.phase+v*DT/LENGTH)%1;F=s.body.legs(s.phase,t,s.move);W=[turn(yaw,F[i,0])+[0,x,0] for i in(0,1)];out=[]
        for i in(0,1):
            T=(s.phase+.5*i)%1;o=W[i].copy()
            if s.move<.93 or T<.065 or T>.37:s.lock[i]=None
            else:
                if s.lock[i] is None:s.lock[i]=W[i].copy()
                e=s.lock[i]-W[i];e[2]=0;o+=e*min(1,3.5/max(1e-9,np.linalg.norm(e)))*smoothstep(.065,.11,T)*(1-smoothstep(.325,.37,T))
            out.append((o,yaw,(FLAT<T<GONE or s.move<.5)))
        return F,out
SHIM='''#include "SettleSteps.h"
extern "C"{FSettleSteps* make(){return new FSettleSteps;}void drop(FSettleSteps* s){delete s;}
void reset(FSettleSteps* s,const double* stand,double x,double y,double yaw){for(int i=0;i<2;++i)s->Stand[i]={stand[3*i],stand[3*i+1],stand[3*i+2]};s->Reset({x,y,0},yaw);}
void begin(FSettleSteps* s,double dt,const double* to,const double* was,double yaw,double length,int loose,int back,double* o){s->Begin(dt,{to[0],to[1],0},yaw,length,loose,back,{was[0],was[1],0});
 o[0]=s->Phase;o[1]=s->Speed;o[2]=s->Body.X;o[3]=s->Body.Y;}
void feet(FSettleSteps* s,double dt,const double* w,double* o){FSettleSteps::V p[2]={{w[0],w[1],w[2]},{w[3],w[4],w[5]}};s->Feet(dt,p);for(int i=0;i<2;++i){auto& f=s->Foot[i];double* q=o+6*i;q[0]=f.Ball.X;q[1]=f.Ball.Y;q[2]=f.Ball.Z;q[3]=f.Yaw;q[4]=f.Down;q[5]=f.Fell;}}
void held(FSettleSteps* s,int on){s->Held=on;}}'''
def library():
    """the game's own SettleSteps.h, compiled for this test"""
    import ctypes,hashlib,subprocess,tempfile
    from pathlib import Path
    src=Path(__file__).resolve().parents[2]/'Source/Torrid';out=Path(tempfile.gettempdir())/('settle_%s.so'%hashlib.sha1((SHIM+(src/'SettleSteps.h').read_text()).encode()).hexdigest()[:12])
    if not out.exists():
        part=out.with_suffix('.%d.tmp'%__import__('os').getpid());subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I',str(src),'-x','c++','-','-o',str(part)],input=SHIM.encode(),check=True);part.replace(out)
    L=ctypes.CDLL(str(out));L.make.restype=ctypes.c_void_p;d=ctypes.c_double;p=ctypes.c_void_p;L.reset.argtypes=[p,p,d,d,d];L.begin.argtypes=[p,d,p,p,d,d,ctypes.c_int,ctypes.c_int,p];L.feet.argtypes=[p,d,p,p];L.drop.argtypes=[p];L.held.argtypes=[p,ctypes.c_int];return L
HELD=0
class Steps:
    """SettleSteps.h, driven the way the game would"""
    L=None
    def __init__(s,body,first):
        if Steps.L is None:Steps.L=library()
        s.body=body;s.move=0.;s.me=s.L.make();s.stand=np.ascontiguousarray(body.legs(0,0,0)[:,0]);s.was=None;s.first=first
    def __del__(s):s.L.drop(s.me)
    def step(s,t,x,v,yaw,go,dt=None):
        dt=dt or DT;p=lambda a:a.ctypes.data
        if s.was is None:s.L.reset(s.me,p(s.stand),0.,x,yaw);s.was=np.array([0.,x]);s.L.held(s.me,HELD)
        o=np.zeros(4);q=np.zeros(12);to=np.array([0.,x]);s.L.begin(s.me,dt,p(to),p(s.was),yaw,LENGTH,0,0,p(o));s.was=to;s.phase,v,_,s.x=o
        s.move+=(smoothstep(4,132,v)-s.move)*min(1,15*dt);F=s.body.legs(s.phase,t,s.move);w=np.ascontiguousarray([turn(yaw,F[i,0])+[0,s.x,0] for i in(0,1)]);s.L.feet(s.me,dt,p(w),p(q))
        return F,[(q[6*i:6*i+3].copy(),q[6*i+3],bool(q[6*i+4])) for i in(0,1)]
HEEL=np.array([np.hypot(12,7)*np.array([0,-np.cos(a),np.sin(a)]) for a in np.arctan2(7,12)+np.radians(np.arange(0,56,5))])
def short(ball,ankle,hip,yaw,leg):
    """how far the leg fails to reach once the heel has come up over the ball as far as a foot allows, 55 degrees"""
    return min([np.linalg.norm(ankle-hip)]+[np.linalg.norm(ball+turn(yaw,h)-hip) for h in HEEL])-leg
def simulate(body,how,wants,end,first=0.,yaws=lambda t:0.):
    s=how(body,first);x=v=0.;rows=[]
    for k in range(int(end/DT)):
        t=k*DT;go=wants(t);v+=((WALK if go else 0.)-v)*min(1,EASE*DT);x+=v*DT;yaw=yaws(t);F,o=s.step(t,x,v,yaw,go);X=getattr(s,'x',x)
        r=[t,X,v,s.phase]
        for i in(0,1):
            b,y,down=o[i];ankle=b+turn(y,F[i,1]-F[i,0]);hip=turn(yaw,F[i,2])+[0,X,0];r+=[*b,down,short(b,ankle,hip,y,body.leg),y]
        rows.append(r)
    return np.array(rows,float)
def score(R,a,b):
    """slide of the boots on the ground, cm; twist on the ground, degrees; fastest boot, m/s; hardest push, g; reach past a straight leg, cm; seconds until the last boot is down"""
    r=R[(R[:,0]>=a)&(R[:,0]<b)];sl=tw=0;fast=[];push=[];last=0.;reach=0
    for i in(0,1):
        q=r[:,4+6*i:10+6*i];on=(q[1:,3]>0)&(q[:-1,3]>0);d=np.diff(q[:,:3],axis=0);sl+=np.linalg.norm(d[:,:2],axis=1)[on].sum();tw+=np.degrees(np.abs(np.diff(q[:,5]))[on].sum())
        fast.append(np.linalg.norm(d,axis=1).max()/DT/100);push.append(np.linalg.norm(np.diff(d,axis=0),axis=1).max()/DT**2/981);reach=max(reach,q[:,4].max())
        u=np.flatnonzero(q[:,3]==0);last=max(last,r[u[-1],0]-a if len(u) else 0)
    return sl,tw,max(fast),max(push),reach,last,((r[:,7]+r[:,13])==0).sum()*DT
def trial(a):
    body,how,n=a;q=[]
    for k in range(24):
        stop=3+k*LENGTH/WALK/24
        if n=='set off':q.append(score(simulate(body,how,lambda t:t>=1,2,k/24),.95,1.9))
        if n=='stop':q.append(score(simulate(body,how,lambda t:1<=t<stop,stop+1.7),stop,stop+1.6))
        if n=='tap':q.append(score(simulate(body,how,lambda t:1<=t<1.05+k*.04,3.6,k/24),.95,3.6))
        if n=='turn 90' and k<2:q.append(score(simulate(body,how,lambda t:False,4,0,lambda t:(2*k-1)*np.pi/2*smoothstep(1,1.5,t)),.95,4))
    return how.__name__+' '+n,np.array(q)
if __name__=='__main__':
    rig=np.load(sys.argv[1]);body=Body(rig,np.load(sys.argv[2])['walk'],np.load(sys.argv[3])['walk'])
    print(' '*20+'slide cm med/worst | twist deg | fastest m/s | push g | past straight leg cm | last boot down s | both up s')
    steady=simulate(body,Now,lambda t:True,4.);q=score(steady,2.,3.5);print('steady walk'.ljust(20),' '.join('%8.1f'%v for v in q))
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as pool:
        for n,q in pool.map(trial,[(body,how,n) for how in(Now,Steps) for n in('set off','stop','tap','turn 90')]):
            m,w=np.median(q,0),q.max(0);print(n.ljust(20),'%5.0f /%4.0f | %4.0f | %5.1f | %5.1f | %5.1f | %.2f /%.2f | %.2f'%(m[0],w[0],w[1],w[2],w[3],w[4],m[5],w[5],w[6]))
