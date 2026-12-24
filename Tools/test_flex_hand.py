"""Run FlexHand.inl outside Unreal against small stand-ins and compare it with hand_flex.py. Needs g++, numpy and scipy, no art."""
from pathlib import Path
import subprocess,tempfile
import numpy as np
from scipy.spatial.transform import Rotation as Rot
import test_wrist_twist as wrist
from hand_flex import helper,unit,bent,share,closed,LATE,FULL,PUSHED,ROLLS,FINGERS
R=Path(__file__).resolve().parents[1];DIGITS=('thumb','index','middle','ring','pinky')
def swap(text,*pairs):
    for a,b in pairs:assert text.count(a)==1,a;text=text.replace(a,b)
    return text
def fixture():
    head,_=wrist.FIXTURE.split('#include "WristTwist.inl"')
    head=swap(head,('    FVector()=default;','    FVector()=default;\n    static const FVector ZeroVector;\n    double Size()const{return std::sqrt(X*X+Y*Y+Z*Z);}'),
        ('    FVector T,S=FVector(1,1,1);','    FVector T,S=FVector(1,1,1);\n    static const FTransform Identity;\n    FTransform operator*(const FTransform& Up)const{return {(Up.Q*Q).GetNormalized(),Up.Q.RotateVector(T)+Up.T};}'),
        ('    FQuat()=default;','    FQuat()=default;\n    static const FQuat Identity;'),
        ('struct FMath\n{','constexpr double UE_DOUBLE_PI=3.141592653589793;\nstruct FMath\n{\n    static double Max(double A,double B){return A>B?A:B;}\n    static double Min(double A,double B){return A<B?A:B;}\n    static double Clamp(double V,double A,double B){return V<A?A:V>B?B:V;}'),
        ('    T& operator[](int32 I){return V.at(I);}','    T& operator[](int32 I){return V.at(I);}\n    void SetNum(int32 N){V.resize(N);}\n    auto begin()const{return V.begin();}\n    auto end()const{return V.end();}'),
        ('    int32 GetNum()const{return Pose.Num();}','    int32 GetNum()const{return Pose.Num();}\n    FName GetBoneName(int32 I)const{return FName(Names.at(I).c_str());}'),
        ('struct FName\n','struct FString\n{\n    std::string S;\n    const char* operator*()const{return S.c_str();}\n    template<class... A> static FString Printf(const char* F,A... Rest){char B[200];std::snprintf(B,200,F,Rest...);return {B};}\n};\nconstexpr int32 INDEX_NONE=-1;\nstruct FName\n'))
    body=(R/'Source/Torrid/FlexHand.inl').read_text().split('// Puts SK_ThenarFlex')[0]
    return head+'const FVector FVector::ZeroVector(0,0,0);\nconst FTransform FTransform::Identity={FQuat(0,0,0,1),FVector(0,0,0)};\nconst FQuat FQuat::Identity(0,0,0,1);\n'+body+r'''
static FTransform Read()
{
    FTransform X;std::cin>>X.T.X>>X.T.Y>>X.T.Z>>X.Q.X>>X.Q.Y>>X.Q.Z>>X.Q.W;return X;
}
static FReferenceSkeleton Bones()
{
    FReferenceSkeleton Ref;int32 N;std::cin>>N;
    for(int32 I=0;I<N;++I){std::string Name;int32 Up;std::cin>>Name>>Up;Ref.Names.push_back(Name);Ref.Parents.push_back(Up);Ref.Pose.V.push_back(Read());}
    return Ref;
}
int main()
{
    const auto Hands=Bones(),Flex=Bones();FFlexBones Hand;const bool Ok=Hand.Bind(Hands,Flex);std::printf("%d\n",int(Ok));
    if(Ok)
    {
        const FVector A=Hand.Across();std::cerr<<A.X<<" "<<A.Y<<" "<<A.Z;
        for(float F:{-1.f,0.f,.19f,.43f,.86f,1.15f})std::cerr<<" "<<FFlexBones::Folded(F);
    }
    int32 Count;std::cin>>Count;
    for(int32 K=0;K<Count;++K)
    {
        TArray<FTransform> Led,Out;for(int32 I=0;I<Hands.GetNum();++I)Led.V.push_back(Read());
        Out.SetNum(Flex.GetNum());Hand.Follow(Led,Out);
        for(const auto& X:Out.V)std::printf("%.17g %.17g %.17g %.17g %.17g %.17g %.17g\n",X.T.X,X.T.Y,X.T.Z,X.Q.X,X.Q.Y,X.Q.Z,X.Q.W);
        if(Ok)for(int32 S=0;S<2;++S){float W[FFlexBones::Shapes];Hand.Share(Led,S,W);for(float Q:W)std::printf("%.9g ",Q);std::printf("\n");}
    }
}
'''
rng=np.random.default_rng(4)
def skeletons():
    """Two hands with bones turned any way, as an importer may leave them, and a mirrored left one."""
    names,up,at=['root','hand_R','hand_L'],[-1,0,0],[(0,0,0),(18,32,-40),(-18,32,-40)];shift={}
    for s,flip in(('R',1),('L',-1)):
        for k,d in enumerate(DIGITS):
            parent=names.index('hand_'+s);p=np.array((flip*(24-2.*k),34.+(k>0)*5,-40.))
            for j in range(3):names.append(f'{d}_0{j+1}_{s}');up.append(parent);at.append(p);parent=len(names)-1;shift[names[-1]]=np.array((flip*.1*(3-k),0,0))*(k>0);p=p+np.array((flip*(1.5-.5*k)*.3,3.5-j,.2*j))
    n=len(names);at=np.array(at,float);turn=[Rot.from_quat(q) for q in Rot.random(n,random_state=5).as_quat()]
    names2,up2,at2,turn2=list(names),list(up),[a+shift.get(m,0) for a,m in zip(at,names)],list(turn)
    for m in list(names):
        if m[:-5] in DIGITS and not m.startswith('thumb_01'):i=names.index(m);names2.append('mid_'+m);up2.append(up[i]);at2.append(at2[i]);turn2.append(turn[i])
    # the bones in the order an importer might give them: parents first, the rest mixed
    return (names,up,np.array(at),turn),(names2,up2,np.array(at2),turn2)
def local(up,at,turn):return [(p,t) if u<0 else (turn[u].inv().apply(p-at[u]),turn[u].inv()*t) for u,p,t in zip(up,at,turn)]
def row(p,t):return wrist.text([*p,*t.as_quat()])
def ask(exe,A,B,poses):
    feed=[]
    for names,up,at,turn in(A,B):feed+=[str(len(names))]+[f'{n} {u} {row(*x)}' for n,u,x in zip(names,up,local(up,at,turn))]
    feed+=[str(len(poses))]+[row(*x) for pose in poses for x in pose]
    run=subprocess.run([str(exe)],input='\n'.join(feed),capture_output=True,text=True,check=True);out=run.stdout.split('\n')
    if out[0]=='1':   # the skin folds: every joint on its own side of the plane between the hands, and none of them in a grip
        fold=np.array(run.stderr.split(),float);assert all((p@fold[:3]>5)==(n[-1]=='R') and abs(p@fold[:3])>5 for n,p in zip(B[0],B[2]) if n!='root'),fold[:3]
        assert np.abs(fold[3:]-(0,0,.19/.86,.5,1,1)).max()<1e-6,fold[3:]
    return out[0]=='1',[r for r in out[1:] if r]
def world(up,rows):
    out=[]
    for u,(p,t) in zip(up,rows):out.append((p,t) if u<0 else (out[u][0]+out[u][1].apply(p),out[u][1]*t))
    return out
if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as temp:
        src=Path(temp)/'flex.cpp';src.write_text(fixture());exe=Path(temp)/'flex';subprocess.run(['g++','-std=c++17','-Wall','-Wshadow','-Werror',str(src),'-o',str(exe)],check=True)
        A,B=skeletons();rest=local(*A[1:]);poses=[rest]
        for size in(20,60,110,150):
            for _ in range(8):poses.append([(p+rng.normal(0,.05,3),Rot.from_rotvec(np.radians(size)*rng.uniform(.2,1)*unit(rng.normal(size=3)))*t) for p,t in rest])
        ok,rows=ask(exe,A,B,poses);assert ok,'Bind refused a good pair';n=len(B[0]);worst=0;most=0;many=0
        # the rest pose comes back untouched
        for i,(p,t) in enumerate(local(*B[1:])):x=np.array(rows[i].split(),float);assert np.abs(x[:3]-p).max()<1e-9 and (Rot.from_quat(x[3:])*t.inv()).magnitude()<1e-7,B[0][i]
        for k,pose in enumerate(poses):
            m=n+2;got=[(x[:3],Rot.from_quat(x[3:])) for x in (np.array(r.split(),float) for r in rows[k*m:k*m+n])];have=world(B[1],got)
            for i,name in enumerate(B[0]):
                if not name.startswith('mid_'):
                    j=A[0].index(name);want=local(*B[1:])[i][0]-rest[j][0]+pose[j][0];assert np.abs(got[i][0]-want).max()<1e-9 and (got[i][1]*pose[j][1].inv()).magnitude()<1e-7;continue
                # hand_flex.py works in bind space: carry its answer through the parent's movement
                j=B[0].index(name[4:]);u=B[1][j];d=name[4:-5];J=int(name[-3])-1;Q=have[u][1]*B[3][u].inv();turn=(Q.inv()*have[j][1]*B[3][j].inv()).as_matrix()
                a,b=(j,B[0].index(f'{d}_0{J+2}{name[-2:]}')) if J<2 else (u,j);h,o=helper(turn,unit(B[2][b]-B[2][a]),PUSHED[d][J])
                worst=max(worst,np.abs(have[j][0]+Q.apply(o)-have[i][0]).max());most=max(most,np.linalg.norm(o));err=(Q*Rot.from_matrix(h)*B[3][i]*have[i][1].inv()).magnitude();assert err<1e-6,(name,err)
            # the corrective shapes, from the same joints
            for s,side in enumerate('LR'):
                at=lambda d,j:B[0].index(f'{d}_0{j+1}_{side}');K=[B[2][at(d,0)] for d in FINGERS];out=unit(np.cross(K[0]-K[3],B[2][at('middle',1)]-K[1]));out=out*np.sign((B[2][at('thumb',2)]-np.mean(K,0))@out)
                def bend(d,j):
                    i=at(d,j);u=B[1][i];Q=have[u][1]*B[3][u].inv();a,b=(i,at(d,j+1)) if j<2 else (u,i);return bent((Q.inv()*have[i][1]*B[3][i].inv()).as_matrix(),unit(B[2][b]-B[2][a]),out)
                want=[share(bend(d,j)) for d,j in ROLLS]+[closed([bend(d,0) for d in FINGERS])];have_=np.array(rows[k*m+n+s].split(),float);assert np.abs(have_-want).max()<1e-5,(k,side,have_,want);many=max(many,max(want))
        assert worst<1e-9 and most>.25 and many>.9,(worst,most,many)
        # A hand without helpers follows too, and its fist sets in later.
        n=len(A[0]);bare=[x[:n] for x in B];ok,fewer=ask(exe,A,bare,poses);assert ok,'Bind refused the hand without helpers';m=n+2;old=len(B[0])+2
        for k in range(len(poses)):
            for i in range(n):assert np.abs(np.array(fewer[k*m+i].split(),float)-np.array(rows[k*old+i].split(),float)).max()<1e-9,(k,A[0][i])
            for s in range(2):
                a,b=(np.array(x.split(),float) for x in (rows[k*old+old-2+s],fewer[k*m+n+s]));assert np.abs(a[:-1]-b[:-1]).max()<1e-6
                if 0<a[-1]<1.15:assert abs(b[-1]-closed([a[-1]*90],LATE,a[:8:2]*FULL))<1e-5,(k,s,a[-1],b[-1])
        # Close the four knuckles by a known angle: the fist comes from 0 degrees with helpers, from 45 without.
        # Without helpers it also needs all four middle joints bent. The index's may bend by another angle.
        def close(deg,mid=0,last=None):
            pose=list(rest)
            for side in 'LR':
                at=lambda d,j:A[0].index(f'{d}_0{j+1}_{side}');K=[bare[2][at(d,0)] for d in FINGERS];out=unit(np.cross(K[0]-K[3],bare[2][at('middle',1)]-K[1]));out=out*np.sign((bare[2][at('thumb',2)]-np.mean(K,0))@out)
                for d in FINGERS:
                    for j,x in((0,deg),(1,mid if last is None or d!='index' else last)):
                        i=at(d,j);p,t=rest[i];axis=unit(np.cross(bare[2][at(d,j+1)]-bare[2][i],out));pose[i]=(p,Rot.from_rotvec(np.radians(x)*A[3][A[1][i]].inv().apply(axis))*t)
            return pose
        bends=(-20,0,30,45,60,75,90,100,120)
        for hand,start in((B,0.),(bare,45.)):
            # a full fist, a half closed one, and a hand round something with the index nearly straight
            for mid,last,gate in((110,None,1.),(67.5,None,.5),(100,21,0.),(0,None,0.)):
                _,out_=ask(exe,A,hand,[close(x,mid,last) for x in bends]);size=len(hand[0])+2
                for k,x in enumerate(bends):
                    for s in(1,2):assert abs(float(out_[(k+1)*size-s].split()[-1])-np.clip((x-start)/(90-start),0,1.15)*(gate if start else 1))<1e-5,(start,x,mid,last)
        # A mesh that isn't this hand's is refused.
        for change in('few','gone','far','stray','parent'):
            C=[list(B[0]),list(B[1]),B[2].copy(),list(B[3])]
            if change=='few':C=[x[:-1] for x in C]
            if change=='gone':C[0][-1]='mid_nobody_R'
            if change=='far':C[2][C[0].index('index_01_R')]+=(1.,0,0)
            if change=='stray':C[0].append('stray');C[1].append(0);C[2]=np.vstack([C[2],(1,1,1)]);C[3].append(C[3][0])
            if change=='parent':C[1][-1]=0
            ok,_=ask(exe,A,C,[rest]);assert not ok,change
    print('PASS FlexHand.inl: helpers and corrective shapes match hand_flex.py on',len(poses),'poses, largest step %.2f cm'%most)
