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
struct FMath{static double Atan2(double Y,double X){return std::atan2(Y,X);}};
struct FVector
{
    double X=0,Y=0,Z=0;
    FVector()=default;
    FVector(double x,double y,double z):X(x),Y(y),Z(z){}
    static double DotProduct(const FVector& A,const FVector& B){return A.X*B.X+A.Y*B.Y+A.Z*B.Z;}
    static FVector CrossProduct(const FVector& A,const FVector& B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    FVector operator+(const FVector& B)const{return {X+B.X,Y+B.Y,Z+B.Z};}
    FVector operator*(double S)const{return {X*S,Y*S,Z*S};}
    bool IsNearlyZero()const{return std::fabs(X)<1e-4&&std::fabs(Y)<1e-4&&std::fabs(Z)<1e-4;}
    FVector GetSafeNormal()const
    {
        const double L=std::sqrt(X*X+Y*Y+Z*Z);
        return L>1e-8?*this*(1./L):FVector();
    }
};
struct FQuat
{
    double X=0,Y=0,Z=0,W=1;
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
    void SetRotation(const FQuat& In){Q=In;}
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
NAMES=['root']+[n+s for s in ('_L','_R') for n in ('lowerarm','twist_01','twist_02','hand','thumb')]
PARENTS=[-1,0,1,1,1,4,0,6,6,6,9]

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
    pose[:,7:]=rng.uniform(.8,1.2,(len(ref),3))
    return pose

def axis_of(ref,s):
    t=ref[NAMES.index('hand'+s),:3]
    return t/np.linalg.norm(t)

def posed(ref,rolls,swing,swing_first,seed=5):
    """Hands rolled about their own forearm and swung across it, in the forearm's frame."""
    pose=animated(ref,seed)
    for s,roll in zip(('_L','_R'),rolls):
        i=NAMES.index('hand'+s);a=axis_of(ref,s)
        across=np.cross(a,[.3,-.5,.8]);across/=np.linalg.norm(across)
        t=Rotation.from_rotvec(a*np.radians(roll));w=Rotation.from_rotvec(across*np.radians(swing))
        delta=t*w if swing_first else w*t
        pose[i,3:7]=(delta*Rotation.from_quat(ref[i,3:7])).as_quat()
    return pose

def degrees_between(a,b):
    return np.degrees((Rotation.from_quat(a).inv()*Rotation.from_quat(b)).magnitude())

def check_result(ref,before,after,rolls):
    written=[]
    for s,roll in zip(('_L','_R'),rolls):
        a=axis_of(ref,s)
        for n,k in (('twist_01',.32),('twist_02',.64)):
            i=NAMES.index(n+s);written.append(i)
            want=Rotation.from_rotvec(a*np.radians(k*roll))*Rotation.from_quat(ref[i,3:7])
            error=degrees_between(want.as_quat(),after[i,3:7])
            assert error<.01,(n+s,roll,error)
    other=[i for i in range(len(NAMES)) if i not in written]
    assert np.array_equal(after[other],before[other]),'Solve wrote a bone it does not own'
    assert np.array_equal(after[:,:3],before[:,:3]) and np.array_equal(after[:,7:],before[:,7:])

def check_solve(exe):
    ref=skeleton()
    cases=[((roll,-roll),swing,first) for roll in (0,60,-107,154,-154,179,-179)
           for swing,first in ((0,False),(45,False),(45,True))]
    cases+=[((60,-107),45,False),((0,0),45,False),((0,0),120,True)]
    poses=[posed(ref,*case) for case in cases]
    ok,once=run(exe,NAMES,PARENTS,ref,poses)
    assert ok,'Bind refused a good skeleton'
    for (rolls,_,_),before,after in zip(cases,poses,once):
        check_result(ref,before,after,rolls)
    # A second call changes nothing.
    _,twice=run(exe,NAMES,PARENTS,ref,poses,calls=2)
    for a,b in zip(once,twice):assert np.abs(a-b).max()<1e-12
    # Wrong twist keys, including the right answer of another frame, are overwritten.
    keyed=posed(ref,(154,-154),45,False)
    for s in ('_L','_R'):
        keyed[NAMES.index('twist_01'+s),3:7]=Rotation.from_rotvec(axis_of(ref,s)*2).as_quat()
        keyed[NAMES.index('twist_02'+s),3:7]=once[1][NAMES.index('twist_02'+s),3:7]
    _,(fixed,)=run(exe,NAMES,PARENTS,ref,[keyed])
    check_result(ref,keyed,fixed,(154,-154))
    # The other sign of the same quaternions.
    flipped=[p.copy() for p in poses]
    for p in flipped:p[[NAMES.index('hand_L'),NAMES.index('hand_R')],3:7]*=-1
    _,negated=run(exe,NAMES,PARENTS,ref,flipped)
    for a,b in zip(once,negated):
        for i,n in enumerate(NAMES):
            if n.startswith('twist'):assert degrees_between(a[i,3:7],b[i,3:7])<.01
    return len(cases)

def check_refusals(exe):
    ref=skeleton();pose=posed(ref,(90,-90),20,False)
    broken=[]
    for s in ('_L','_R'):
        for n in ('lowerarm','twist_01','twist_02','hand'):
            names=list(NAMES);names[names.index(n+s)]='gone'
            broken.append((names,PARENTS,ref))
        for n in ('twist_01','twist_02','hand'):
            parents=list(PARENTS);parents[NAMES.index(n+s)]=0
            broken.append((NAMES,parents,ref))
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
    """Feed every authored frame through Solve and set it beside the baked twist keys."""
    if not BLEND.exists():
        print(f'clips: skipped, {BLEND.relative_to(R)} is absent');return
    import bpy
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    rig=bpy.data.objects['Armature'];scene=bpy.context.scene
    bones=[n+s for s in ('.L','.R') for n in ('lowerarm','twist_01','twist_02','hand')]
    names=[n.replace('.','_') for n in bones]
    parents=[-1,0,0,0,-1,4,4,4]
    ref=np.zeros((8,10));ref[:,6:]=1
    for i,n in enumerate(bones):
        b=rig.data.bones[n]
        # Identity rest frames, so Blender's local rotation is already in the forearm's frame.
        assert np.allclose(np.array(b.matrix_local.to_3x3()),np.eye(3),atol=1e-5)
        ref[i,:3]=b.head_local-b.parent.head_local
    def local(n):
        p=rig.pose.bones[n]
        return rig.convert_space(pose_bone=p,matrix=p.matrix,from_space='POSE',to_space='LOCAL').to_quaternion()
    def roll(q):
        v,w=q[1],q[3]
        if w<0:v,w=-v,-w
        return float(np.degrees(2*np.arctan2(v,w)))
    print('clip             side  worst diff  frame  hand roll  twist_02 rule  authored  ik_wrist Y  max roll  frames>3')
    unexplained=0.
    for action in sorted(bpy.data.actions,key=lambda a:a.name):
        rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        first,last=map(int,action.frame_range)
        poses=[];authored=[];driver=[]
        for frame in range(first,last+1):
            scene.frame_set(frame)
            pose=ref.copy()
            for i,n in enumerate(bones):
                q=local(n);pose[i,3:7]=q.x,q.y,q.z,q.w
            poses.append(pose);authored.append(pose[:,3:7].copy())
            driver.append([np.degrees(local('ik_wrist.'+s).to_euler('XYZ').y) for s in 'LR'])
        ok,solved=run(exe,names,parents,ref,poses);assert ok
        for side,s in enumerate('LR'):
            rows=[]
            for k,(after,key,y) in enumerate(zip(solved,authored,driver)):
                base=4*side
                diff=max(degrees_between(after[base+j,3:7],key[base+j]) for j in (1,2))
                hand,rule,was=roll(key[base+3]),roll(after[base+2,3:7]),roll(key[base+2])
                rows.append((diff,first+k,hand,rule,was,y[side]))
                # What the authored keys are: fixed shares of ik_wrist's Euler Y against the armature axes.
                for j,share in ((1,.32),(2,.64)):
                    want=Rotation.from_rotvec([0,np.radians(share*y[side]),0]).as_quat()
                    unexplained=max(unexplained,degrees_between(want,key[base+j]))
            worst=max(rows)
            print('%-16s %s    %8.2f   %5d   %8.1f   %11.1f  %8.1f  %10.1f  %8.1f  %4d/%d'%(
                action.name,s,*worst,max(abs(r[2]) for r in rows),sum(r[0]>3 for r in rows),len(rows)))
    print(f'authored keys differ from .32/.64 of ik_wrist Euler Y by at most {unexplained:.3f} degrees')
    # This holds for the clips as authored. Re-baking them to the runtime rule would trip it.
    assert unexplained<.1

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        exe=build(folder)
        check_math(exe)
        print('stand-in quaternions match scipy')
        poses=check_solve(exe)
        refused=check_refusals(exe)
        print(f'PASS {poses} hand poses, {refused} refused skeletons')
        compare_clips(exe)
