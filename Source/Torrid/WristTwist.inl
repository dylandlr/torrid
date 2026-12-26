// The wrist of the first-person arms. Solve runs last on a finished local pose.
// First it limits the bend. Past the limit the forearm swings into line about the
// wrist and the unseen shoulder follows, so the hand and its prop never move.
// Then it sets the two twist bones from the hand's roll. A second call changes nothing.
struct FWristTwist
{
    struct FSide
    {
        int32 First=0,Second=0,Hand=0,Lower=0,Upper=0,Shoulder=0;
        FQuat FirstRest,SecondRest,HandRest;
        FVector Axis,Across,Normal;   // along the forearm, across the palm, out of the palm, all in the forearm's frame
        bool Bind(const FReferenceSkeleton& Ref,const TCHAR* Collar,const TCHAR* Top,const TCHAR* Arm,const TCHAR* One,const TCHAR* Two,const TCHAR* Palm,const TCHAR* Index,const TCHAR* Pinky)
        {
            Shoulder=Ref.FindBoneIndex(FName(Collar));Upper=Ref.FindBoneIndex(FName(Top));Lower=Ref.FindBoneIndex(FName(Arm));
            First=Ref.FindBoneIndex(FName(One));Second=Ref.FindBoneIndex(FName(Two));Hand=Ref.FindBoneIndex(FName(Palm));
            if(Shoulder<0||Upper<0||Lower<0||First<0||Second<0||Hand<0)return false;
            if(Ref.GetParentIndex(Upper)!=Shoulder||Ref.GetParentIndex(Lower)!=Upper)return false;
            if(Ref.GetParentIndex(First)!=Lower||Ref.GetParentIndex(Second)!=Lower||Ref.GetParentIndex(Hand)!=Lower)return false;
            const auto& R=Ref.GetRefBonePose();
            FirstRest=R[First].GetRotation();SecondRest=R[Second].GetRotation();HandRest=R[Hand].GetRotation();
            // Imported axes can differ. The forearm runs to the hand.
            Axis=R[Hand].GetTranslation().GetSafeNormal();
            if(Axis.IsNearlyZero())return false;
            // The knuckle line gives the direction across the palm.
            FVector Knuckle[2]={FVector(0.,0.,0.),FVector(0.,0.,0.)};   // FVector() leaves its values unset
            const TCHAR* Finger[2]={Index,Pinky};
            for(int32 I=0;I<2;++I)
            {
                int32 Bone=Ref.FindBoneIndex(FName(Finger[I]));
                for(;Bone>=0&&Bone!=Hand;Bone=Ref.GetParentIndex(Bone))
                    Knuckle[I]=R[Bone].GetTranslation()+R[Bone].GetRotation().RotateVector(Knuckle[I]);
                if(Bone!=Hand)return false;
            }
            Across=HandRest.RotateVector(Knuckle[0]-Knuckle[1]);
            Across=(Across-Axis*FVector::DotProduct(Across,Axis)).GetSafeNormal();
            Normal=FVector::CrossProduct(Axis,Across);
            return !Across.IsNearlyZero();
        }
    };
    FSide Side[2];
    int32 Num=0;
    bool Ready=false;

    bool Bind(const FReferenceSkeleton& Ref)
    {
        Num=Ref.GetNum();
        Ready=Side[0].Bind(Ref,TEXT("clavicle_L"),TEXT("upperarm_L"),TEXT("lowerarm_L"),TEXT("twist_01_L"),TEXT("twist_02_L"),TEXT("hand_L"),TEXT("index_01_L"),TEXT("pinky_01_L"))&&
              Side[1].Bind(Ref,TEXT("clavicle_R"),TEXT("upperarm_R"),TEXT("lowerarm_R"),TEXT("twist_01_R"),TEXT("twist_02_R"),TEXT("hand_R"),TEXT("index_01_R"),TEXT("pinky_01_R"));
        return Ready;
    }
    // How far a wrist goes before the arm has to help, in degrees: toward the palm or
    // the back of the hand, and toward the thumb or the little finger.
    static constexpr double Fold=40.,Lean=25.;
    static void Straighten(TArray<FTransform>& Pose,const FSide& S)
    {
        const FQuat Lower=Pose[S.Lower].GetRotation(),Hand=Pose[S.Hand].GetRotation();
        const FQuat Delta=Hand*S.HandRest.Inverse();
        // The forearm as the hand sees it. At rest this is the axis itself.
        const FVector Seen=Delta.Inverse().RotateVector(S.Axis);
        const double Along=FVector::DotProduct(Seen,S.Axis);
        const FVector Off=Seen-S.Axis*Along;
        const double Sine=FMath::Sqrt(FVector::DotProduct(Off,Off));
        if(Sine<1.e-6)return;
        const double Bend=FMath::Atan2(Sine,Along);
        const double A=FVector::DotProduct(Off,S.Normal)/(Sine*FMath::DegreesToRadians(Fold));
        const double B=FVector::DotProduct(Off,S.Across)/(Sine*FMath::DegreesToRadians(Lean));
        const double Most=1./FMath::Sqrt(A*A+B*B);
        if(!(Bend>Most))return;   // also when a value is not a number
        // Turn the forearm about the wrist, across the plane of the bend, by the excess.
        const FVector Hinge=Delta.RotateVector(FVector::CrossProduct(Seen,S.Axis)*(1./Sine));
        const FQuat Turn(Hinge,Bend-Most);
        const FQuat Next=(Lower*Turn).GetNormalized();
        const FVector Reach=Pose[S.Hand].GetTranslation()*Pose[S.Lower].GetScale3D();
        const FVector Slip=Pose[S.Upper].GetRotation().RotateVector((Lower.RotateVector(Reach)-Next.RotateVector(Reach))*Pose[S.Upper].GetScale3D());
        Pose[S.Lower].SetRotation(Next);
        Pose[S.Hand].SetRotation((Turn.Inverse()*Hand).GetNormalized());
        Pose[S.Shoulder].AddToTranslation(Pose[S.Shoulder].GetRotation().RotateVector(Slip*Pose[S.Shoulder].GetScale3D()));
    }
    // Pose is local to each parent and in the bound skeleton's bone order.
    void Solve(TArray<FTransform>& Pose) const
    {
        if(!Ready||Pose.Num()!=Num)return;
        for(const FSide& S:Side)
        {
            Straighten(Pose,S);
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
