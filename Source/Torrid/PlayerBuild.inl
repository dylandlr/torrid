// Oakum's approved build: arms as long as a real man's of his height, slimmer sleeves, a slightly narrower chest.
// It resizes the finished pose, so every garment on the body follows and no mesh or clip has to be made again.
// Must run last, after every solver, on a pose rebuilt from the clips in this frame.
struct FPlayerBuild
{
    // Share of the original size. The arms were 6% short from shoulder to fingertip.
    static constexpr double ArmLength=1.06,HandSize=1.08,UpperWidth=.95,ForearmWidth=.88,ChestWidth=.93;
    // The narrower shoulders bring the hands 1.3 cm nearer the coat. Turning the arms out wins that back.
    static constexpr double TurnOut=.026; // radians
    // The human walk swings the hands through the coat's sides, so the arms open a little more in it.
    static constexpr double WalkTurnOut=.044;
    struct FBone{int32 Index=-1;FVector Scale=FVector(1.,1.,1.),Move=FVector(0.,0.,0.),Above=FVector(1.,1.,1.);};
    TArray<FBone> Bones;
    int32 Upper[2]={-1,-1},Hand[2]={-1,-1};

    static FVector Along(const FQuat& Q,const FVector& Axis,double Length,double Width)
    {
        // How much a stretch along Axis changes each of the bone's own axes. A bone can scale only along those.
        const FVector A=Q.Inverse().RotateVector(Axis);
        return FVector(Width+(Length-Width)*A.X*A.X,Width+(Length-Width)*A.Y*A.Y,Width+(Length-Width)*A.Z*A.Z);
    }
    bool Bind(const FReferenceSkeleton& Ref)
    {
        Bones.Reset();
        const auto& Rest=Ref.GetRefBonePose();
        const int32 Count=Ref.GetNum();
        TArray<FQuat> Q;
        TArray<FVector> At,To,Size;
        Q.SetNum(Count);At.SetNum(Count);To.SetNum(Count);Size.SetNum(Count);
        for(int32 I=0;I<Count;++I)
        {
            const int32 Up=Ref.GetParentIndex(I);
            if(!(Rest[I].GetScale3D()-FVector(1.,1.,1.)).IsNearlyZero())return false;
            Q[I]=Up<0?Rest[I].GetRotation():(Q[Up]*Rest[I].GetRotation()).GetNormalized();
            At[I]=Up<0?Rest[I].GetTranslation():At[Up]+Q[Up].RotateVector(Rest[I].GetTranslation());
            To[I]=At[I];Size[I]=FVector(1.,1.,1.);
        }
        auto Find=[&](const TCHAR* Name){return Ref.FindBoneIndex(FName(Name));};
        const FVector Side(1.,0.,0.);
        const int32 Trunk[2]={Find(TEXT("spine")),Find(TEXT("chest"))};
        for(int32 I:Trunk)
        {
            if(I<0)return false;
            Size[I]=Along(Q[I],Side,ChestWidth,1.);
        }
        const TCHAR* Names[2][4]={{TEXT("clavicle_L"),TEXT("upper_L"),TEXT("lower_L"),TEXT("hand_L")},{TEXT("clavicle_R"),TEXT("upper_R"),TEXT("lower_R"),TEXT("hand_R")}};
        for(int32 K=0;K<2;++K)
        {
            const int32 C=Find(Names[K][0]),U=Find(Names[K][1]),L=Find(Names[K][2]),H=Find(Names[K][3]);
            if(C<0||U<0||L<0||H<0||Ref.GetParentIndex(U)!=C||Ref.GetParentIndex(L)!=U||Ref.GetParentIndex(H)!=L)return false;
            Upper[K]=U;Hand[K]=H;
            Size[C]=Along(Q[C],Side,ChestWidth,1.);
            To[C].X=At[C].X*ChestWidth;
            To[U].X=At[U].X*ChestWidth;
            Size[U]=Along(Q[U],(At[L]-At[U]).GetSafeNormal(),ArmLength,UpperWidth);
            To[L]=To[U]+(At[L]-At[U])*ArmLength;
            Size[L]=Along(Q[L],(At[H]-At[L]).GetSafeNormal(),ArmLength,ForearmWidth);
            To[H]=To[L]+(At[H]-At[L])*ArmLength;
            Size[H]=FVector(HandSize,HandSize,HandSize);
        }
        for(int32 I=0;I<Count;++I)
        {
            const int32 Up=Ref.GetParentIndex(I);
            // Everything below the wrist takes its size and place from the hand.
            bool Finger=false;
            for(int32 J=Up;J>=0;J=Ref.GetParentIndex(J))Finger=Finger||J==Hand[0]||J==Hand[1];
            if(Finger||Up<0)continue;
            FBone B;
            B.Index=I;B.Above=Size[Up];
            // Unreal hands a parent's scale down axis by axis, to the child's size and to its place. Take both out again.
            B.Scale=Size[I]/Size[Up];
            B.Move=Q[Up].Inverse().RotateVector((To[I]-To[Up])-(At[I]-At[Up]));
            const bool Same=(B.Scale-FVector(1.,1.,1.)).IsNearlyZero()&&B.Move.IsNearlyZero()&&(B.Above-FVector(1.,1.,1.)).IsNearlyZero();
            if(!Same)Bones.Add(B);
        }
        return true;
    }
    void Apply(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,double Walking=0.) const
    {
        if(!Bones.Num())return;
        // Turn the arms out first, on the pose as the solvers left it.
        for(int32 K=0;K<2;++K)
        {
            FQuat Over(FVector(0.,0.,1.),0.);
            for(int32 J=Ref.GetParentIndex(Upper[K]);J>=0;J=Ref.GetParentIndex(J))Over=(Pose[J].GetRotation()*Over).GetNormalized();
            const FQuat Now=(Over*Pose[Upper[K]].GetRotation()).GetNormalized();
            const FVector Down=Now.RotateVector(Pose[Ref.GetParentIndex(Hand[K])].GetTranslation()).GetSafeNormal();
            const FVector Out(Over.RotateVector(Pose[Upper[K]].GetTranslation()).X>0.?1.:-1.,0.,0.);
            const FVector Axis=FVector::CrossProduct(Down,Out);
            // The cross product fades the turn out as the arm lifts sideways, so it never flips.
            const double Lean=FMath::Sqrt(FVector::DotProduct(Axis,Axis));
            if(Lean<.05)continue;
            const FQuat Turned=FQuat(Axis*(1./Lean),(TurnOut+WalkTurnOut*Walking)*Lean)*Now;
            Pose[Upper[K]].SetRotation((Over.Inverse()*Turned).GetNormalized());
        }
        for(const FBone& B:Bones)
        {
            auto& T=Pose[B.Index];
            T.SetTranslation((T.GetTranslation()+B.Move)/B.Above);
            T.SetScale3D(T.GetScale3D()*B.Scale);
        }
    }
};
