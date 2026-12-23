// Forearm twist that follows the hand. Solve runs last on a finished local pose.
// It sets the two twist bones and never adds to them, so it can run every frame.
struct FWristTwist
{
    struct FSide
    {
        int32 First=0,Second=0,Hand=0;
        FQuat FirstRest,SecondRest,HandRest;
        FVector Axis;
        bool Bind(const FReferenceSkeleton& Ref,const TCHAR* Arm,const TCHAR* One,const TCHAR* Two,const TCHAR* Palm)
        {
            const int32 Lower=Ref.FindBoneIndex(FName(Arm));
            First=Ref.FindBoneIndex(FName(One));Second=Ref.FindBoneIndex(FName(Two));Hand=Ref.FindBoneIndex(FName(Palm));
            if(Lower<0||First<0||Second<0||Hand<0)return false;
            if(Ref.GetParentIndex(First)!=Lower||Ref.GetParentIndex(Second)!=Lower||Ref.GetParentIndex(Hand)!=Lower)return false;
            const auto& R=Ref.GetRefBonePose();
            FirstRest=R[First].GetRotation();SecondRest=R[Second].GetRotation();HandRest=R[Hand].GetRotation();
            // Imported axes can differ. The forearm runs to the hand.
            Axis=R[Hand].GetTranslation().GetSafeNormal();
            return !Axis.IsNearlyZero();
        }
    };
    FSide Side[2];
    int32 Num=0;
    bool Ready=false;

    bool Bind(const FReferenceSkeleton& Ref)
    {
        Num=Ref.GetNum();
        Ready=Side[0].Bind(Ref,TEXT("lowerarm_L"),TEXT("twist_01_L"),TEXT("twist_02_L"),TEXT("hand_L"))&&
              Side[1].Bind(Ref,TEXT("lowerarm_R"),TEXT("twist_01_R"),TEXT("twist_02_R"),TEXT("hand_R"));
        return Ready;
    }
    // Pose is local to each parent and in the bound skeleton's bone order.
    void Solve(TArray<FTransform>& Pose) const
    {
        if(!Ready||Pose.Num()!=Num)return;
        for(const FSide& S:Side)
        {
            // Roll is measured from the hand's reference rotation relative to the
            // posed forearm, about the forearm. Swing does not count toward it.
            const FQuat Delta=Pose[S.Hand].GetRotation()*S.HandRest.Inverse();
            double V=FVector::DotProduct(FVector(Delta.X,Delta.Y,Delta.Z),S.Axis),W=Delta.W;
            // q and -q are one rotation. Take the roll within half a turn either way.
            if(W<0.){V=-V;W=-W;}
            const double Roll=2.*FMath::Atan2(V,W);
            Pose[S.First].SetRotation((FQuat(S.Axis,.32*Roll)*S.FirstRest).GetNormalized());
            Pose[S.Second].SetRotation((FQuat(S.Axis,.64*Roll)*S.SecondRest).GetNormalized());
        }
    }
};
