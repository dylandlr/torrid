"""Run RestingHands.inl outside Unreal: it binds to its own rest pose, refuses another, blends, and both hands mirror each other."""
from pathlib import Path
import re,subprocess,sys,tempfile

R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
import test_player_build as build
SLERP="""struct FQuat
{
    static FQuat Slerp(const FQuat& A,const FQuat& B,double T)
    {
        double D=A.X*B.X+A.Y*B.Y+A.Z*B.Z+A.W*B.W;const double S=D<0?-1:1;D*=S;if(D>.999999)return B;
        const double H=std::acos(D),P=std::sin((1-T)*H)/std::sin(H),Q=S*std::sin(T*H)/std::sin(H);
        return {A.X*P+B.X*Q,A.Y*P+B.Y*Q,A.Z*P+B.Z*Q,A.W*P+B.W*Q};
    }"""
MAIN=r'''
#include "RestingHands.inl"
static int Fail(const char* What){std::printf("FAIL %s\n",What);return 1;}
int main()
{
    int32 N=0;const auto* T=FRestingHands::Rows(N);FReferenceSkeleton Ref;
    auto Put=[&](const char* Name,FQuat Q){FTransform B;B.Q=Q.GetNormalized();B.T=FVector(0,0,0);Ref.Names.Add(Name);Ref.Parents.Add(-1);Ref.Pose.Add(B);};
    Put("hand_L",FQuat(0,0,0,1));
    for(int K=N-1;K>=0;--K)Put(T[K].Name,FQuat(-T[K].Rest[0],-T[K].Rest[1],-T[K].Rest[2],-T[K].Rest[3])); // the same turn, other sign
    FRestingHands H;if(N!=38||!H.Bind(Ref)||H.Bone.Num()!=38)return Fail("bind");
    TArray<FTransform> P=Ref.Pose;H.Apply(P,0.);
    for(int I=0;I<P.Num();++I)if(FRestingHands::Same(P[I].Q,Ref.Pose[I].Q)<1-1e-9)return Fail("share 0 moved a bone");
    H.Apply(P,1.);
    for(int K=0;K<N;++K)if(FRestingHands::Same(P[H.Bone[K]].Q,H.Hang[K])<1-1e-9)return Fail("share 1 is not the pose");
    if(FRestingHands::Same(P[0].Q,Ref.Pose[0].Q)<1-1e-9)return Fail("the wrist moved");
    TArray<FTransform> M=Ref.Pose;H.Apply(M,.5);
    for(int K=0;K<N;++K)
    {
        const int I=H.Bone[K];const double A=std::acos(std::fmin(1.,FRestingHands::Same(M[I].Q,H.Hang[K]))),B=std::acos(std::fmin(1.,FRestingHands::Same(M[I].Q,Ref.Pose[I].Q)));
        if(std::fabs(A-B)>1e-4)return Fail("half is not halfway");
        const FQuat& L=H.Hang[K-K%2];const FQuat& Q=H.Hang[K-K%2+1];
        if(FRestingHands::Same(L,FQuat(Q.X,-Q.Y,-Q.Z,Q.W))<1-1e-6)return Fail("left and right differ");
    }
    FReferenceSkeleton Off=Ref;Off.Pose[5].Q=(Off.Pose[5].Q*FQuat(FVector(0,0,1),.06)).GetNormalized();
    if(H.Bind(Off)||H.Bone.Num())return Fail("took a skeleton 3 degrees off");
    Off=Ref;Off.Names[7]="gone";if(H.Bind(Off)||H.Bone.Num())return Fail("took a skeleton without a finger");
    std::printf("resting hands ok\n");return 0;
}
'''
def main():
    fixture=build.FIXTURE.split('#include "PlayerBuild.inl"')[0].replace("struct FQuat\n{",SLERP,1)
    with tempfile.TemporaryDirectory() as d:
        c=Path(d)/'t.cpp';c.write_text(fixture+MAIN)
        subprocess.run(['c++','-std=c++17','-I',str(R/'Source/Torrid'),str(c),'-o',str(Path(d)/'t')],check=True)
        subprocess.run([str(Path(d)/'t')],check=True)
    s=(R/'Source/Torrid/PlayerRigger.inl').read_text()
    assert s.index('Resting.Apply(')<s.index('ThirdPerson::Hold('),'the grip must come after the resting pose'
    # Unreal's UE_LOG is a block, so the semicolon after it ends an `if`, and an `else` behind it doesn't compile.
    for f in sorted((R/'Source').rglob('*.*')):
        if f.suffix in('.inl','.cpp','.h'):
            m=re.search(r'^[ \t]*(?:else )?if\b[^;{}\n]*UE_LOG\([^\n]*\);\s*else\b',f.read_text(errors='replace'),re.M)
            assert not m,f.name+': else after UE_LOG: '+m.group(0).strip()[:80]
if __name__=='__main__':main()
