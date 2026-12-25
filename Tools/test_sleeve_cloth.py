"""Check the sleeve cloth outside Unreal: SleeveCloth.h as it is, and SleeveArm.inl against small stand-ins.

    python3 Tools/test_sleeve_cloth.py
"""
from pathlib import Path
import os,subprocess,sys,tempfile,time
import numpy as np
from scipy.spatial.transform import Rotation as Rot
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sleeve_cloth as sc
import test_wrist_twist as wrist
SOURCE=sc.SOURCE

# ---- the arm of the game's rig: shoulder, elbow, two twist bones and the hand, right side, bind pose ----
JOINT=dict(upperarm=(18,-8,-15),lowerarm=(18,5,-40),twist_01=(18,14,-40),twist_02=(18,23,-40),hand=(18,32,-40))
BASE=np.array([[*JOINT[n],0,0,0,1.] for n in sc.NAMES])
E,H=BASE[1,:3],BASE[4,:3]
def pose(flex=0.,roll=0.,wrist_=0.,move=(0,0,0),whole=None):
    """Extra elbow bend, roll of the hand carried along the forearm, a bend of the wrist, then the whole arm."""
    bend=Rot.from_euler('x',flex,degrees=True);out=BASE.copy()
    for i,share in((1,0),(2,.32),(3,.64),(4,1.)):
        r=bend*Rot.from_euler('y',roll*share,degrees=True)
        if i==4:r=r*Rot.from_euler('x',wrist_,degrees=True)
        out[i,:3]=E+bend.apply(BASE[i,:3]-E);out[i,3:]=r.as_quat()
    if whole is not None:
        for i in range(5):out[i,:3]=whole.apply(out[i,:3]);out[i,3:]=(whole*Rot.from_quat(out[i,3:])).as_quat()
    out[:,:3]+=move
    return out
def hang(s,p,n=90,down=(0,0,-1),dt=1/60):
    for _ in range(n):s.step(p,down,dt)
    return s.get()[:,:3].reshape(sc.RN,sc.AN,3)
def girth(P):return np.linalg.norm(P-np.roll(P,-1,1),axis=2).sum(1)
def clearance(s,P,p,flesh=True):
    """How far each place is from the skin, by the shape the asset is made from, for a bend within the bind pose's frame."""
    worst=9.
    for R in range(sc.RN):
        S=sc.RS[R]
        if abs(S)<7 or S>22:continue      # the elbow and the wrist turn with two bones; the mesh sweep covers them
        i=0 if S<0 else (1 if S<13 else 3);r=Rot.from_quat(p[i,3:]);C,T,N,B=s.line(float(S))
        if 5<=S<=22:
            d=S-s_shift;share=np.interp(d,[0,9,18],[0,.32,.64]);r=Rot.from_quat(p[1,3:])*Rot.from_euler('y',share*ROLL,degrees=True)
        L=(r.inv().apply(P[R]-p[1,:3])+E)-C
        for l in L:worst=min(worst,np.hypot(l@N,l@B)-sc.L.skin(float(S+l@T),float(np.arctan2(l@B,l@N))))
    return worst
ROLL=0.;first=sc.Sleeve(BASE,1);s_shift=sc.L.from_joint(first.h,0.)
free=[R for R in range(sc.RN) if R not in sc.FIRM]

def test_shape():
    for right in(1,0):
        a=BASE.copy()
        if not right:a[:,0]*=-1
        s=sc.Sleeve(a,right);h=s.home();assert np.isfinite(h).all()
        if right:keep=h
    assert np.abs(h*[-1,1,1]-keep).max()<1e-9,'the left sleeve is not the mirror of the right'
    # Hardly bent, the cloth hardly turns: a wrong turn at rest would wring the mesh
    s=sc.Sleeve(BASE,1);hang(s,BASE);t=np.degrees(Rot.from_quat(s.get()[:,3:]).magnitude());assert np.median(t)<8 and t.max()<40,(np.median(t),t.max())
    # The sleeve is cut with room all round and the middle line has no corner
    for S in np.arange(-12,26,.5):
        for A in np.arange(0,6.3,.3):
            assert .34<sc.L.cloth(S,A)-sc.L.skin(S,A)<1.4 and sc.L.flesh(S,A)<=sc.L.skin(S,A)+1e-12
    p=np.array([s.line(float(S))[0] for S in np.arange(-12,26,.05)]);step=np.linalg.norm(np.diff(p,axis=0),axis=1)
    assert abs(step-.05).max()<2e-4,'S is not the length along the arm'
def test_rest():
    """It settles, keeps its girth, stays off the skin and hangs below the arm more than above."""
    global ROLL
    for flex in(-20,0,20,45):
        for ROLL in(-70.,0.,70.):
            s=sc.Sleeve(BASE,1);p=pose(flex,ROLL);P=hang(s,p,270);still=0   # the elbow takes the longest to settle
            for _ in range(30):Q=P;P=hang(s,p,1);still=max(still,np.linalg.norm(P-Q,axis=2).max())
            assert still<.004,('restless',flex,ROLL,still)
            g=girth(P)/girth(s.home().reshape(sc.RN,sc.AN,3));assert .93<g.min() and g.max()<1.12,(flex,ROLL,g)
            c=clearance(s,P,p);assert c>.2,('cloth in the arm',flex,ROLL,c)
    ROLL=0.
    s=sc.Sleeve(BASE,1);up=hang(s,BASE,down=(0,0,1));s=sc.Sleeve(BASE,1);dn=hang(s,BASE);fore=[R for R in free if 5<sc.RS[R]<10]
    assert (up[fore]-dn[fore])[...,2].mean()>.2,'gravity does not reach the sleeve'
def test_follow():
    """The shoulder is rigid, the straps give a little, the cloth moves with the arm, trails it, and comes to rest again."""
    s=sc.Sleeve(BASE,1);hang(s,BASE)
    for k in range(1,16):
        p=pose(45*k/15,move=(0,1.2*k,.4*k));s.step(p,(0,0,-1),1/60);g=s.get().reshape(sc.RN,sc.AN,7)
        r=Rot.from_quat(p[1,3:]);h=s.home().reshape(sc.RN,sc.AN,3)
        slip=np.linalg.norm(g[11:16,:,:3]-(p[1,:3]+r.apply(h[11:16].reshape(-1,3)-E).reshape(5,sc.AN,3)),axis=2).max();assert slip<1.5,('the straps slip',slip)
        assert np.abs(g[0,:,:3]-(h[0]+[0,1.2*k,.4*k])).max()<1e-9
    a=s.get()[:,:3].copy();b=hang(s,p).reshape(-1,3);assert .05<np.linalg.norm(a-b,axis=1).max()<3,'the cloth does not trail the arm'
    # A turn of the view swings the cloth, a steady view does not
    s=sc.Sleeve(BASE,1);a=hang(s,BASE);q=Rot.from_euler('z',4,degrees=True).as_quat();s.step(BASE,(0,0,-1),1/60,[*q,0,0,0]);c=s.get()[:,:3].reshape(a.shape)
    assert np.linalg.norm(c-a,axis=2).max()>.02
    back=np.linalg.norm(hang(s,BASE)-a,axis=2).max();assert back<.6,back   # skin holds cloth, so folds may settle elsewhere
def test_frames():
    """30, 60, 144 and 240 frames a second look the same while the arm moves, when it stops and at rest."""
    out=[]
    for fps in(30,60,144,240):
        s=sc.Sleeve(BASE,1);hang(s,BASE,dt=1/fps,n=int(1.5*fps));n=round(.5*fps);o=[]
        for k in range(1,n+1):
            s.step(pose(40*k/n,40*k/n),(0,0,-1),1/fps)
            if k in(fps//6,n):o.append(s.get()[:,:3])
        o.append(hang(s,pose(40,40),n=2*fps,dt=1/fps).reshape(-1,3));out.append(o)
    far=np.array([[np.linalg.norm(a-b,axis=1).max() for a,b in zip(o,out[1])] for o in out]);assert far.max()<.3,far.round(3)
def test_uneven():
    """Frames of uneven length: a still arm has a still sleeve, a moving one is not shaken."""
    rng=np.random.default_rng(5)
    for fps,part in((60,.03),(90,.15),(144,.3),(400,.3)):
        s=sc.Sleeve(BASE,1);P=hang(s,BASE,180);most=0
        for _ in range(200):Q=P;P=hang(s,BASE,1,dt=(1+rng.uniform(-part,part))/fps);most=max(most,np.linalg.norm(P-Q,axis=2).max())
        assert most<.004,('shimmer',fps,most)
    # The same uneven frames, each cut in five: the sleeve goes the same way
    # A fold in the elbow or the cuff can tip a moment earlier or later, one or two bones of it, whatever the shape of the arm.
    at=lambda t:pose(45*min(t/.5,1),move=(0,20*min(t,.5),0))
    for seed in range(6):
        rng=np.random.default_rng(seed);one,five=sc.Sleeve(BASE,1),sc.Sleeve(BASE,1);hang(one,BASE);hang(five,BASE);t=most=fold=0
        while t<.8:
            dt=(1+rng.uniform(-.3,.3))/60;one.step(at(t+dt),(0,0,-1),dt)
            for k in range(1,6):five.step(at(t+dt*k/5),(0,0,-1),dt/5)
            t+=dt;d=np.linalg.norm(one.get()[:,:3]-five.get()[:,:3],axis=1);tight=np.sort(d[:sc.CUFF*sc.AN]);most=max(most,tight[-3]);fold=max(fold,d.max())
        assert most<.2 and fold<.6,('uneven frames',seed,most,fold)
def test_idle():
    """The living idle, rolled harder than ViewHands::FIdle does it: the whole arm turns 35 degrees about the wrist and drifts."""
    for right,base in((1,BASE),(0,BASE*[-1,1,1,1,1,1,1])):
        s=sc.Sleeve(base,right);hang(s,base);h=base[4,:3];home=s.home().reshape(sc.RN,sc.AN,3);rest=girth(home);jump=0;last=None
        for k in range(1200):
            t=k/60;ease=min(t,1)**2*(3-2*min(t,1));r=Rot.from_euler('yxz',ease*np.array([35*np.sin(1.6*t),8*np.sin(1.1*t),7*np.sin(.7*t)]),degrees=True);d=ease*np.array([1.6*np.sin(5*t),np.sin(2*t),2*np.sin(10*t)])
            p=base.copy();p[:,:3]=h+r.apply(base[:,:3]-h)+d;p[:,3:]=r.as_quat();s.step(p,(0,0,-1),1/60);P=s.get()[:,:3]
            local=(r.inv().apply(P-h-d)+h).reshape(home.shape);g=girth(local)/rest;assert .9<g.min() and g.max()<1.15,(t,g)
            for R in free:
                S=float(sc.RS[R])
                if abs(S)<2 or S>22:continue
                C,T,N,B=s.line(S)
                for l in local[R]-C:assert np.hypot(l@N,l@B)-sc.L.skin(S+l@T,np.arctan2(l@B,l@N))>.15,('cloth in the arm',t,R)
            if last is not None:jump=max(jump,np.linalg.norm(local-last,axis=2).max())
            last=local
        assert jump<.25,('the sleeve jumps',jump)
def test_waking():
    """Shown again after a rest, it hangs in its old folds, quickly and near where it settles."""
    s=sc.Sleeve(BASE,1);P=hang(s,BASE,180);t=time.perf_counter()
    for _ in range(20):sc.L.forget(s.h);Q=hang(s,BASE,1)
    cost=(time.perf_counter()-t)/20*2e3;assert np.linalg.norm(P-Q,axis=2).max()<.3,np.linalg.norm(P-Q,axis=2).max();print('both arms, waking: %.1f ms here'%cost)
    sc.L.forget(s.h);p=pose(30,move=(40,0,0));a=hang(s,p,1);b=hang(s,p,90);assert np.linalg.norm(a-b,axis=2).max()<1.6,np.linalg.norm(a-b,axis=2).max()
def test_abuse():
    """Cuts, long frames, shaking and bad numbers never leave the sleeve torn or lost."""
    rng=np.random.default_rng(4);s=sc.Sleeve(BASE,1);home=girth(s.home().reshape(sc.RN,sc.AN,3))
    for k in range(600):
        p=pose(rng.uniform(-60,55),rng.uniform(-140,140),rng.uniform(-40,40),rng.uniform(-9,9,3),Rot.from_rotvec(rng.normal(0,.3,3)))
        s.step(p,rng.normal(0,1,3)*.6,rng.choice([0,1/144,1/60,.1,.24,3]),[*Rot.from_rotvec(rng.normal(0,.5,3)).as_quat(),*rng.normal(0,60,3)]);g=s.get()
        assert np.isfinite(g).all() and abs(np.linalg.norm(g[:,3:],axis=1)-1).max()<1e-9
    P=hang(s,BASE);clean=hang(sc.Sleeve(BASE,1),BASE);assert np.linalg.norm(P-clean,axis=2).max()<1.2,'does not recover'
    was=s.get()
    for bad in(np.nan,np.inf):
        p=BASE.copy();p[1,1]=bad;s.step(p,(0,0,-1),1/60);assert (s.get()==was).all()
        s.step(BASE,(0,0,-1),bad);assert (s.get()==was).all()
        s.step(BASE,(0,0,bad),1/60);assert (s.get()==was).all()
        s.step(BASE,(0,0,-1),1/60,[bad,0,0,1,0,0,0]);assert (s.get()==was).all()
    s.step(BASE,(0,0,-1),1/60);assert np.isfinite(s.get()).all()
    for bad in(np.zeros((5,7)),np.full((5,7),np.nan)):assert not sc.L.make(np.ascontiguousarray(bad).ctypes.data,1)
def test_fast_maths():
    """Bad numbers are still caught when the compiler assumes there are none, as Unreal's flags may let it."""
    code="import sys;sys.path.insert(0,%r);import test_sleeve_cloth as t;t.test_abuse()"%str(Path(__file__).resolve().parent)
    subprocess.run([sys.executable,'-c',code],check=True,env={**os.environ,'CXXFLAGS':'-ffast-math'})
def test_cost():
    s=sc.Sleeve(BASE,1);hang(s,BASE);a=[pose(30*np.sin(k/9),20*np.sin(k/7)) for k in range(300)];t=time.perf_counter()
    for p in a:s.step(p,(0,0,-1),1/60)
    print('both arms, one frame at 60 a second: %.3f ms here'%(2e3*(time.perf_counter()-t)/300))

# ---- the Unreal side, against the wrist test's stand-ins plus the few calls it adds ----
MORE=r'''
#define INDEX_NONE -1
#include <cstdarg>
#include "SleeveCloth.h"
'''
MAIN=r'''
int main()
{
    FReferenceSkeleton Ref[2];
    for(auto& R:Ref){int32 N;std::cin>>N;for(int32 I=0;I<N;++I){std::string S;int32 P;std::cin>>S>>P;R.Names.push_back(S);R.Parents.push_back(P);R.Pose.V.push_back(Read());}}
    FSleeveBones B;const bool Ok=B.Bind(Ref[0],Ref[1]);std::printf("%d\n",int(Ok));
    int32 Count;std::cin>>Count;
    TArray<FTransform> Out;Out.V.resize(Ref[1].GetNum());
    FTransform Was;bool First=true;
    for(int32 K=0;K<Count&&Ok;++K)
    {
        const FTransform View=Read();TArray<FTransform> Led;for(int32 I=0;I<Ref[0].GetNum();++I)Led.V.push_back(Read());
        B.Follow(Led,Out,View,First?View:Was,1./60.);Was=View;First=false;
        for(auto& X:Out.V)std::printf("%.12g %.12g %.12g %.12g %.12g %.12g %.12g\n",X.T.X,X.T.Y,X.T.Z,X.Q.X,X.Q.Y,X.Q.Z,X.Q.W);
    }
}
'''
def fixture():
    head,_=wrist.FIXTURE.split('#include "WristTwist.inl"')
    def swap(a,b):
        nonlocal head
        assert head.count(a)==1,a;head=head.replace(a,b)
    swap('    void SetRotation(const FQuat& In)','''    FTransform()=default;
    FTransform(const FQuat& q,const FVector& t):Q(q),T(t){}
    // A*B applies A first, and scale is one throughout.
    FTransform operator*(const FTransform& B)const{return FTransform(B.Q*Q,B.Q.RotateVector(T)+B.T);}
    FTransform Inverse()const{return FTransform(Q.Inverse(),Q.Inverse().RotateVector(T)*-1.);}
    void SetRotation(const FQuat& In)''')
    swap('    T& operator[]','    void SetNum(int32 N){V.resize(N);}\n    T& operator[]')
    swap('template<class T> struct TArray','''struct FString
{
    std::string S;
    const TCHAR* operator*()const{return S.c_str();}
    static FString Printf(const TCHAR* F,...){char O[64];va_list A;va_start(A,F);std::vsnprintf(O,64,F,A);va_end(A);return {O};}
};
template<class T> struct TArray''')
    swap('    int32 GetParentIndex','    FName GetBoneName(int32 I)const{return FName(Names.at(I).c_str());}\n    int32 GetParentIndex')
    swap('using int32=int;','#include <cstdarg>\nusing int32=int;')
    read='static FQuat Quat()'+wrist.FIXTURE.split('static FQuat Quat()')[1].split('static void Print')[0]
    return head+MORE+'#include "SleeveArm.inl"\n'+read+MAIN
def test_unreal_side():
    """The bones Follow places are the ones the solver asked for, in a mirrored space as Unreal has it, and bad skeletons are refused."""
    flip=lambda a:np.asarray(a,float)*[1,-1,1]
    fq=lambda q:np.array([-q[0],q[1],-q[2],q[3]])       # Y turned over
    hands=[('root',-1,(0,0,0))]
    for t,x in(('_L',-1),('_R',1)):
        b=len(hands)
        for n,p in(('clavicle',0),('upperarm',b),('lowerarm',b+1),('twist_01',b+2),('twist_02',b+2),('hand',b+2),('index_01',b+5)):
            v=dict(JOINT,clavicle=(4,-8,-15),index_01=(20,40,-40))[n];hands.append((n+t,p,(v[0]*x,v[1],v[2])))
    twist=Rot.from_rotvec([.3,-.2,.5])                   # imported bones have axes of their own
    local=lambda names:[(n,p,flip(v),fq((twist if p>=0 else Rot.identity()).as_quat())) for n,p,v in names]
    left=BASE.copy();left[:,0]*=-1;cloth=[]
    for t,a,r in(('_L',left,0),('_R',BASE,1)):
        h=sc.Sleeve(a,r).home();up,lo,ha=(next(i for i,x in enumerate(hands) if x[0]==n+t) for n in('upperarm','lowerarm','twist_02'))
        for R in free:
            for A in range(sc.AN):cloth.append((f'cloth_{R:02d}_{A:02d}{t}',ha if R>sc.CUFF else lo if sc.RS[R]>0 else up,h[R*sc.AN+A]))
    def text(names):
        L=local(names);out=[str(len(L))]
        for n,p,v,q in L:
            if p<0:t,r=v,Rot.from_quat(q)
            else:inv=Rot.from_quat(L[p][3]).inv();t=inv.apply(v-L[p][2]);r=inv*Rot.from_quat(q)
            out.append(' '.join([n,str(p),*map(repr,map(float,(*t,*r.as_quat(),1,1,1)))]))
        return out
    with tempfile.TemporaryDirectory() as f:
        (Path(f)/'a.cpp').write_text(fixture());subprocess.run(['g++','-std=c++20','-O1','-Wall','-Wextra','-Werror','-I'+str(SOURCE),f+'/a.cpp','-o',f+'/a'],check=True)
        run=lambda a,b,frames=():subprocess.run([f+'/a'],input='\n'.join(text(a)+text(b)+[str(len(frames))]+list(frames)),text=True,capture_output=True,check=True).stdout.split('\n')
        full=hands+cloth
        moved=[(n,p,v+np.array([0,.2,0])) if n=='cloth_05_03_R' else (n,p,v) for n,p,v in full]
        for name,b in(('a missing cloth bone',full[:-1]),('a missing arm bone',[(n if n!='hand_R' else 'palm_R',p,v) for n,p,v in full]),('a stray bone',full+[('tail',0,(0,0,0))]),('another shape',moved)):
            assert run(hands,b)[0]=='0',name+' was accepted'
        # Bend both elbows and roll the view, with the solver beside it in Blender's space
        L=local(hands);solo={'_L':sc.Sleeve(left,0),'_R':sc.Sleeve(BASE,1)};frames=[];want=[];was=None
        for k in range(25):
            bend=Rot.from_euler('x',1.5*k,degrees=True);W=[]
            for n,p,v in hands:
                a=bend if n[:-2] in('lowerarm','twist_01','twist_02','hand','index_01') else Rot.identity();e=E*([-1 if n.endswith('_L') else 1,1,1]);v=np.array(v,float)
                W.append((e+a.apply(v-e) if a.magnitude()>0 else v,a))
            view=Rot.from_rotvec([.01*k,.02*k,.05*np.sin(k)]);at=np.array([3.*k,-k,.5*k]);row=[*flip(at),*fq(view.as_quat()),1,1,1]
            U=[(flip(v),Rot.from_quat(fq(a.as_quat()))*Rot.from_quat(l[3])) for (v,a),l in zip(W,L)]
            for i,(n,p,_) in enumerate(hands):
                t,r=U[i] if p<0 else (U[p][1].inv().apply(U[i][0]-U[p][0]),U[p][1].inv()*U[i][1]);row+=[*t,*r.as_quat(),1,1,1]
            frames.append(' '.join(map(repr,map(float,row))))
            carry=[0,0,0,1,0,0,0] if was is None else [*(view.inv()*was[0]).as_quat(),*view.inv().apply(was[1]-at)];was=(view,at);g={}
            for t in solo:
                a=np.array([[*W[i][0],*W[i][1].as_quat()] for n in sc.NAMES for i,x in enumerate(hands) if x[0]==n+t]);solo[t].step(a,view.inv().apply([0,0,-1]),1/60,carry);g[t]=solo[t].get().reshape(sc.RN,sc.AN,7)
            want.append(g)
        out=run(hands,full,frames);assert out[0]=='1','the right skeleton was refused';D=np.array([l.split() for l in out[1:] if l],float).reshape(25,len(full),7);most=0
        C=local(full)
        for k in range(25):
            X=[]
            for i,(n,p,_) in enumerate(full):
                t,r=D[k,i,:3],Rot.from_quat(D[k,i,3:]);X.append((t,r) if p<0 else (X[p][0]+X[p][1].apply(t),X[p][1]*r))
                if n.startswith('cloth'):
                    w=want[k][n[-2:]][int(n[6:8]),int(n[9:11])];most=max(most,np.abs(flip(X[i][0])-w[:3]).max());d=(Rot.from_quat(fq(w[3:]))*Rot.from_quat(C[i][3])).inv()*X[i][1];most=max(most,d.magnitude())
        assert most<2e-3,most
if __name__=='__main__':
    for n,f in list(globals().items()):
        if n.startswith('test_') and callable(f):f();print('ok',n)
    print('PASS')
