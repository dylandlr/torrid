"""Run WristTwist.inl outside Unreal against small stand-ins, then compare it with the authored clips."""
from pathlib import Path
import subprocess,tempfile
import numpy as np
from scipy.spatial.transform import Rotation

R=Path(__file__).resolve().parents[1]
BLEND=R/'Art'/'Rill'/'Thenar'/'Hands.blend'

# Unreal's conventions: X,Y,Z,W quaternions, Hamilton product, A*B applies B first.
# Handedness changes what a positive angle looks like, not the algebra.
FIXTURE=r'''
#include <cmath>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <string>
#include <vector>
using int32=int;
using TCHAR=char;
#define TEXT(s) s
struct FMath
{
    static double Atan2(double Y,double X){return std::atan2(Y,X);}
    static double Sqrt(double V){return std::sqrt(V);}
    static double DegreesToRadians(double V){return V*std::acos(-1.)/180.;}
};
struct FVector
{
    // Unreal leaves a default vector or quaternion unset, so here it is poison.
    double X=NAN,Y=NAN,Z=NAN;
    FVector()=default;
    FVector(double x,double y,double z):X(x),Y(y),Z(z){}
    static double DotProduct(const FVector& A,const FVector& B){return A.X*B.X+A.Y*B.Y+A.Z*B.Z;}
    static FVector CrossProduct(const FVector& A,const FVector& B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    FVector operator+(const FVector& B)const{return {X+B.X,Y+B.Y,Z+B.Z};}
    FVector operator-(const FVector& B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
    FVector operator*(const FVector& B)const{return {X*B.X,Y*B.Y,Z*B.Z};}
    FVector operator*(double S)const{return {X*S,Y*S,Z*S};}
    bool IsNearlyZero()const{return std::fabs(X)<1e-4&&std::fabs(Y)<1e-4&&std::fabs(Z)<1e-4;}
    FVector GetSafeNormal()const
    {
        const double L=std::sqrt(X*X+Y*Y+Z*Z);
        return L>1e-8?*this*(1./L):FVector(0,0,0);
    }
};
struct FQuat
{
    double X=NAN,Y=NAN,Z=NAN,W=NAN;
    FQuat()=default;
    FQuat(double x,double y,double z,double w):X(x),Y(y),Z(z),W(w){}
    FQuat(const FVector& Axis,double Angle)
    {
        const double S=std::sin(.5*Angle);
        X=Axis.X*S;Y=Axis.Y*S;Z=Axis.Z*S;W=std::cos(.5*Angle);
    }
    FQuat operator*(const FQuat& B)const
    {
        return {W*B.X+X*B.W+Y*B.Z-Z*B.Y,W*B.Y-X*B.Z+Y*B.W+Z*B.X,
                W*B.Z+X*B.Y-Y*B.X+Z*B.W,W*B.W-X*B.X-Y*B.Y-Z*B.Z};
    }
    FQuat Inverse()const{return {-X,-Y,-Z,W};}
    FQuat GetNormalized()const
    {
        const double L=std::sqrt(X*X+Y*Y+Z*Z+W*W);
        return {X/L,Y/L,Z/L,W/L};
    }
    FVector RotateVector(const FVector& V)const
    {
        const FVector Q(X,Y,Z),T=FVector::CrossProduct(Q,V)*2.;
        return V+T*W+FVector::CrossProduct(Q,T);
    }
};
struct FTransform
{
    FQuat Q;
    FVector T,S=FVector(1,1,1);
    FQuat GetRotation()const{return Q;}
    FVector GetTranslation()const{return T;}
    FVector GetScale3D()const{return S;}
    void SetRotation(const FQuat& In){Q=In;}
    void AddToTranslation(const FVector& In){T=T+In;}
};
template<class T> struct TArray
{
    std::vector<T> V;
    int32 Num()const{return int32(V.size());}
    T& operator[](int32 I){return V.at(I);}
    const T& operator[](int32 I)const{return V.at(I);}
};
struct FName
{
    std::string S;
    FName(const TCHAR* In):S(In){}
};
struct FReferenceSkeleton
{
    std::vector<std::string> Names;
    std::vector<int32> Parents;
    TArray<FTransform> Pose;
    int32 FindBoneIndex(const FName& N)const
    {
        for(size_t I=0;I<Names.size();++I)if(Names[I]==N.S)return int32(I);
        return -1;
    }
    int32 GetParentIndex(int32 I)const{return Parents.at(I);}
    const TArray<FTransform>& GetRefBonePose()const{return Pose;}
    int32 GetNum()const{return Pose.Num();}
};
#include "WristTwist.inl"

static FQuat Quat(){FQuat Q;std::cin>>Q.X>>Q.Y>>Q.Z>>Q.W;return Q;}
static FTransform Read()
{
    FTransform X;
    std::cin>>X.T.X>>X.T.Y>>X.T.Z;
    X.Q=Quat();
    std::cin>>X.S.X>>X.S.Y>>X.S.Z;
    return X;
}
static void Print(const FQuat& Q){std::printf("%.17g %.17g %.17g %.17g\n",Q.X,Q.Y,Q.Z,Q.W);}
int main(int,char** Argv)
{
    if(!std::strcmp(Argv[1],"math"))
    {
        FQuat A,B;
        FVector V,Axis;
        double Angle;
        while(std::cin>>A.X)
        {
            std::cin>>A.Y>>A.Z>>A.W;B=Quat();
            std::cin>>V.X>>V.Y>>V.Z>>Axis.X>>Axis.Y>>Axis.Z>>Angle;
            Print(A*B);Print(A.Inverse());Print(FQuat(Axis,Angle));
            const FVector Out=A.RotateVector(V);
            std::printf("%.17g %.17g %.17g\n",Out.X,Out.Y,Out.Z);
        }
        return 0;
    }
    FReferenceSkeleton Ref;
    int32 N,Count,Calls;
    std::cin>>N;
    for(int32 I=0;I<N;++I)
    {
        std::string Name;
        int32 Parent;
        std::cin>>Name>>Parent;
        Ref.Names.push_back(Name);Ref.Parents.push_back(Parent);Ref.Pose.V.push_back(Read());
    }
    FWristTwist Wrist;
    std::printf("%d\n",int(Wrist.Bind(Ref)));
    // Any number of poses against the one binding.
    while(std::cin>>Count>>Calls)
    {
        TArray<FTransform> Pose;
        for(int32 I=0;I<Count;++I)Pose.V.push_back(Read());
        for(int32 I=0;I<Calls;++I)Wrist.Solve(Pose);
        for(const FTransform& X:Pose.V)
        {
            std::printf("%.17g %.17g %.17g ",X.T.X,X.T.Y,X.T.Z);
            std::printf("%.17g %.17g %.17g %.17g ",X.Q.X,X.Q.Y,X.Q.Z,X.Q.W);
            std::printf("%.17g %.17g %.17g\n",X.S.X,X.S.Y,X.S.Z);
        }
    }
    return 0;
}
'''

def build(folder):
    source=Path(folder)/'wrist.cpp';source.write_text(FIXTURE)
    exe=Path(folder)/'wrist'
    subprocess.run(['g++','-std=c++17','-Wall','-Wshadow','-Werror','-I',str(R/'Source'/'Torrid'),str(source),'-o',str(exe)],check=True)
    return exe

def text(values):
    return ' '.join(repr(float(v)) for v in values)

def run(exe,names,parents,ref,poses,calls=1):
    """A pose is one row per bone: translation, x y z w, scale."""
    lines=[str(len(names))]+[f'{n} {p} {text(r)}' for n,p,r in zip(names,parents,ref)]
    for pose in poses:
        lines+=[f'{len(pose)} {calls}']+[text(r) for r in pose]
    out=subprocess.run([str(exe),'pose'],input='\n'.join(lines),capture_output=True,text=True,check=True).stdout.split('\n')
    values=np.array([row.split() for row in out[1:] if row],float)
    result,at=[],0
    for pose in poses:
        result.append(values[at:at+len(pose)]);at+=len(pose)
    return bool(int(out[0])),result

def check_math(exe):
    rng=np.random.default_rng(3)
    rows=[]
    for _ in range(200):
        a,b=Rotation.random(2,random_state=rng)
        axis=rng.normal(size=3);axis/=np.linalg.norm(axis)
        rows.append((a,b,rng.normal(size=3),axis,rng.uniform(-6,6)))
    feed='\n'.join(text([*a.as_quat(),*b.as_quat(),*v,*axis,angle]) for a,b,v,axis,angle in rows)
    out=iter(subprocess.run([str(exe),'math'],input=feed,capture_output=True,text=True,check=True).stdout.split('\n'))
    read=lambda:np.array(next(out).split(),float)
    for a,b,v,axis,angle in rows:
        for want in (a*b,a.inv(),Rotation.from_rotvec(axis*angle)):
            got=read()
            assert min(abs(got-want.as_quat()).max(),abs(got+want.as_quat()).max())<1e-12
        assert np.allclose(read(),a.apply(v),atol=1e-12)

# Two arms. The imported axes are unknown, so no rest rotation is identity and no bone runs along a named axis.
ARM=[('clavicle',None),('upperarm','clavicle'),('lowerarm','upperarm'),('twist_01','lowerarm'),('twist_02','lowerarm'),
     ('hand','lowerarm'),('meta_index','hand'),('index_01','meta_index'),('meta_pinky','hand'),('pinky_01','meta_pinky')]
NAMES=['root']+[n+s for s in ('_L','_R') for n,_ in ARM]
PARENTS=[-1]+[0 if up is None else NAMES.index(up+s) for s in ('_L','_R') for _,up in ARM]
FOLD,LEAN=40.,25.

def skeleton():
    rng=np.random.default_rng(11)
    ref=np.zeros((len(NAMES),10))
    ref[:,:3]=rng.uniform(-20,20,(len(NAMES),3))
    ref[:,3:7]=Rotation.random(len(NAMES),random_state=rng).as_quat()
    ref[:,7:]=1
    for s in ('_L','_R'):
        hand=NAMES.index('hand'+s)
        along=ref[hand,:3]/np.linalg.norm(ref[hand,:3])
        for share,n in ((1/3,'twist_01'),(2/3,'twist_02')):
            ref[NAMES.index(n+s),:3]=along*27*share
    return ref

def animated(ref,seed):
    """Every bone away from its reference, so that anything Solve should not write is visible."""
    rng=np.random.default_rng(seed)
    pose=ref.copy()
    pose[:,:3]+=rng.uniform(-1,1,(len(ref),3))
    pose[:,3:7]=Rotation.random(len(ref),random_state=rng).as_quat()
    pose[:,7:]=rng.uniform(.8,1.2,(len(ref),1))
    return pose

def world(rows,n,parents=PARENTS):
    """Component-space rotation and position of one bone."""
    i=NAMES.index(n);r,t=Rotation.from_quat(rows[i,3:7]),rows[i,:3]
    while parents[i]>=0:
        i=parents[i];q=Rotation.from_quat(rows[i,3:7]);r,t=q*r,q.apply(rows[i,7:]*t)+rows[i,:3]
    return r,t

def bend_of(ref,rows,s):
    """Bend toward the palm or back and toward the thumb or little finger, measured from positions in the hand's own frame."""
    bind,hand=world(ref,'hand'+s);inv=bind.inv()
    along=inv.apply(hand-world(ref,'lowerarm'+s)[1]);along/=np.linalg.norm(along)
    across=inv.apply(world(ref,'index_01'+s)[1]-world(ref,'pinky_01'+s)[1])
    across-=along*(across@along);across/=np.linalg.norm(across)
    # The hand's own translation can be animated, but the axis the solver knows is the bind one.
    now=world(rows,'hand'+s)[0].inv()*world(rows,'lowerarm'+s)[0]
    seen=now.apply(axis_of(ref,s))
    side=seen@across;fold=seen@np.cross(along,across);size=np.hypot(side,fold)
    if size<1e-9:return np.zeros(2)
    return np.degrees(np.arctan2(size,seen@along))*np.array([fold,side])/size

def excess(bend):
    return np.hypot(bend[0]/FOLD,bend[1]/LEAN)

def roll_of(ref,rows,s):
    i=NAMES.index('hand'+s)
    q=(Rotation.from_quat(rows[i,3:7])*Rotation.from_quat(ref[i,3:7]).inv()).as_quat()
    v,w=q[:3]@axis_of(ref,s),q[3]
    if w<0:v,w=-v,-w
    return np.degrees(2*np.arctan2(v,w))

def axis_of(ref,s):
    t=ref[NAMES.index('hand'+s),:3]
    return t/np.linalg.norm(t)

def posed(ref,rolls,swing,swing_first,seed=5,way=(.3,-.5,.8)):
    """Hands rolled about their own forearm and swung across it, in the forearm's frame."""
    pose=animated(ref,seed)
    for s,roll in zip(('_L','_R'),rolls):
        i=NAMES.index('hand'+s);a=axis_of(ref,s)
        across=np.cross(a,way);across/=np.linalg.norm(across)
        t=Rotation.from_rotvec(a*np.radians(roll));w=Rotation.from_rotvec(across*np.radians(swing))
        delta=t*w if swing_first else w*t
        pose[i,3:7]=(delta*Rotation.from_quat(ref[i,3:7])).as_quat()
    return pose

def degrees_between(a,b):
    return np.degrees((Rotation.from_quat(a).inv()*Rotation.from_quat(b)).magnitude())

def check_result(ref,before,after):
    written=[];limited=0
    for s in ('_L','_R'):
        was,now=bend_of(ref,before,s),bend_of(ref,after,s)
        arm=[NAMES.index(n+s) for n in ('clavicle','lowerarm','hand')]
        if excess(was)<=1:
            assert np.array_equal(after[arm],before[arm]),'Solve moved an arm that was inside the limit'
        else:
            limited+=1;written+=arm
            # Back to the limit, in the direction the wrist was already bent.
            assert abs(excess(now)-1)<1e-6 and np.allclose(now,was/excess(was),atol=1e-4),(was,now)
            for n in ('hand','index_01'):
                (r0,t0),(r1,t1)=world(before,n+s),world(after,n+s)
                assert np.abs(t0-t1).max()<1e-9 and (r0.inv()*r1).magnitude()<1e-7,'The hand moved'
            assert np.array_equal(after[arm[1],:3],before[arm[1],:3]) and np.array_equal(after[arm[2],:3],before[arm[2],:3])
            assert np.array_equal(after[arm[0],3:7],before[arm[0],3:7])
        roll=roll_of(ref,after,s);a=axis_of(ref,s)
        for n,k in (('twist_01',.32),('twist_02',.64)):
            i=NAMES.index(n+s);written.append(i)
            want=Rotation.from_rotvec(a*np.radians(k*roll))*Rotation.from_quat(ref[i,3:7])
            error=degrees_between(want.as_quat(),after[i,3:7])
            assert error<.01,(n+s,roll,error)
            assert np.array_equal(after[i,:3],before[i,:3])
    other=[i for i in range(len(NAMES)) if i not in written]
    assert np.array_equal(after[other],before[other]),'Solve wrote a bone it does not own'
    assert np.array_equal(after[:,7:],before[:,7:])
    return limited

def check_solve(exe):
    ref=skeleton()
    cases=[((roll,-roll),swing,first) for roll in (0,60,-107,154,-154,179,-179)
           for swing,first in ((0,False),(45,False),(45,True))]
    cases+=[((60,-107),45,False),((0,0),45,False),((0,0),120,True)]
    poses=[posed(ref,*case) for case in cases]
    poses+=[posed(ref,(roll,-roll),swing,False,way=way) for roll in (0,107,-154) for swing in (8,24,41,58,95)
            for way in np.random.default_rng(2).normal(size=(6,3))]
    ok,once=run(exe,NAMES,PARENTS,ref,poses)
    assert ok,'Bind refused a good skeleton'
    limited=sum(check_result(ref,before,after) for before,after in zip(poses,once))
    assert 0<limited<2*len(poses)
    # The roll that goes in is the roll the twist bones follow.
    for (rolls,swing,_),after in zip(cases,once):
        if not swing:
            for s,roll in zip(('_L','_R'),rolls):assert abs(roll_of(ref,after,s)-roll)<1e-6
    # A second call changes nothing.
    _,twice=run(exe,NAMES,PARENTS,ref,poses,calls=2)
    for a,b in zip(once,twice):assert np.abs(a-b).max()<1e-9
    # Wrong twist keys, including the right answer of another frame, are overwritten.
    keyed=posed(ref,(154,-154),45,False)
    for s in ('_L','_R'):
        keyed[NAMES.index('twist_01'+s),3:7]=Rotation.from_rotvec(axis_of(ref,s)*2).as_quat()
        keyed[NAMES.index('twist_02'+s),3:7]=once[1][NAMES.index('twist_02'+s),3:7]
    _,(fixed,)=run(exe,NAMES,PARENTS,ref,[keyed])
    check_result(ref,keyed,fixed)
    # The other sign of the same quaternions.
    flipped=[p.copy() for p in poses]
    for p in flipped:p[[NAMES.index('hand_L'),NAMES.index('hand_R')],3:7]*=-1
    _,negated=run(exe,NAMES,PARENTS,ref,flipped)
    for a,b in zip(once,negated):
        for i,n in enumerate(NAMES):
            if n.startswith('twist'):assert degrees_between(a[i,3:7],b[i,3:7])<.01
    return len(poses),limited

def check_refusals(exe):
    ref=skeleton();pose=posed(ref,(90,-90),20,False)
    broken=[]
    for s in ('_L','_R'):
        for n in ('clavicle','upperarm','lowerarm','twist_01','twist_02','hand','index_01','pinky_01'):
            names=list(NAMES);names[names.index(n+s)]='gone'
            broken.append((names,PARENTS,ref))
        for n in ('twist_01','twist_02','hand'):
            parents=list(PARENTS);parents[NAMES.index(n+s)]=0
            broken.append((NAMES,parents,ref))
        for n,up in (('lowerarm','root'),('lowerarm','clavicle'+s),('upperarm','root')):   # a gap in the arm
            parents=list(PARENTS);parents[NAMES.index(n+s)]=NAMES.index(up)
            broken.append((NAMES,parents,ref))
        flat=ref.copy();flat[NAMES.index('index_01'+s)]=flat[NAMES.index('pinky_01'+s)]
        flat[NAMES.index('meta_index'+s)]=flat[NAMES.index('meta_pinky'+s)]
        broken.append((NAMES,PARENTS,flat))
        flat=ref.copy();flat[NAMES.index('hand'+s),:3]=0
        broken.append((NAMES,PARENTS,flat))
    for names,parents,r in broken:
        ok,(after,)=run(exe,names,parents,r,[pose])
        assert not ok and np.array_equal(after,pose)
    # A pose from some other skeleton is left alone.
    for other in (pose[:-1],np.vstack([pose,pose[:1]])):
        ok,(after,)=run(exe,NAMES,PARENTS,ref,[other])
        assert ok and np.array_equal(after,other)
    return len(broken)

def compare_clips(exe):
    """Feed every authored frame through Solve. Report each wrist's bend before and after, and what the arm does instead."""
    if not BLEND.exists():
        print(f'clips: skipped, {BLEND.relative_to(R)} is absent');return
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    rig=bpy.data.objects['Armature'];scene=bpy.context.scene
    rig.data.pose_position='POSE'
    bones=[n if n=='root' else n[:-2]+'.'+n[-1] for n in NAMES]
    def rows(matrix):
        out=np.ones((len(bones),10))
        for i,n in enumerate(bones):
            m=matrix(n) if PARENTS[i]<0 else matrix(bones[PARENTS[i]]).inverted()@matrix(n)
            out[i,:3]=m.translation;out[i,3:7]=Rotation.from_matrix(np.array(m.to_3x3())).as_quat()
        return out
    for i,n in enumerate(bones):
        assert PARENTS[i]<0 or rig.data.bones[n].parent.name==bones[PARENTS[i]]
    ref=rows(lambda n:rig.data.bones[n].matrix_local)
    print('clip             side  most fold/lean before     after  forearm swings  elbow moves  frames limited')
    total=0
    for action in sorted(bpy.data.actions,key=lambda a:a.name):
        rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        first,last=map(int,action.frame_range)
        poses=[]
        for frame in range(first,last+1):
            scene.frame_set(frame);poses.append(rows(lambda n:rig.pose.bones[n].matrix))
        ok,solved=run(exe,NAMES,PARENTS,ref,poses);assert ok
        for before,after in zip(poses,solved):check_result(ref,before,after)
        total+=len(poses)
        for s in ('_L','_R'):
            was=np.abs([bend_of(ref,p,s) for p in poses]);now=np.abs([bend_of(ref,p,s) for p in solved])
            arms=[(world(p,'lowerarm'+s),world(q,'lowerarm'+s)) for p,q in zip(poses,solved)]
            swing=max(np.degrees((a[0].inv()*b[0]).magnitude()) for a,b in arms)
            slip=max(np.linalg.norm(a[1]-b[1]) for a,b in arms)
            assert max(map(excess,now))<1+1e-6
            print('%-16s %s       %5.1f %5.1f       %5.1f %5.1f      %5.1f        %5.1f cm     %4d/%d'%(
                action.name,s[1],*was.max(0),*now.max(0),swing,slip,sum(excess(b)>1 for b in was),len(poses)))
    print(f'PASS {total} authored frames, no hand moved')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        exe=build(folder)
        check_math(exe)
        print('stand-in quaternions match scipy')
        poses,limited=check_solve(exe)
        refused=check_refusals(exe)
        print(f'PASS {poses} hand poses, {limited} of {2*poses} wrists limited, {refused} refused skeletons')
        compare_clips(exe)
