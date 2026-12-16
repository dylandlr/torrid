// Weave pose-space correctives. The incoming regular local poses must be
// rebuilt from the base actions and foot contacts for every evaluation.
struct FPlayerJoints
{
    struct FSide
    {
        int32 Upper,Lower,Hand,Thigh,Shin,Foot,Pad;
        bool Bind(const FReferenceSkeleton& Ref,const TCHAR* Suffix)
        {
            auto Get=[&](const TCHAR* Name){return Ref.FindBoneIndex(FName(*(FString(Name)+Suffix)));};
            Upper=Get(TEXT("upper"));Lower=Get(TEXT("lower"));Hand=Get(TEXT("hand"));
            Thigh=Get(TEXT("thigh"));Shin=Get(TEXT("shin"));Foot=Get(TEXT("foot"));Pad=Get(TEXT("patella"));
            if(Upper<0||Lower<0||Hand<0||Thigh<0||Shin<0||Foot<0||Pad<0)return false;
            return Ref.GetParentIndex(Lower)==Upper&&Ref.GetParentIndex(Hand)==Lower&&
                   Ref.GetParentIndex(Shin)==Thigh&&Ref.GetParentIndex(Pad)==Thigh&&Ref.GetParentIndex(Foot)==Shin;
        }
    };
    FSide Side[2];
    const FReferenceSkeleton* Bound=nullptr;
    bool Ready=false;
    double ElbowDeg=0.,KneeDeg=0.,RollDeg=0.,RadialPct=0.,PadTravel=0.;

    // Relative to the incoming bone's rest axis. Measuring the swings separately
    // prevents pronating a straight arm from triggering the flexion response.
    static double Angle(const FQuat& Delta,const FVector& Axis)
    {
        return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Axis,Delta.RotateVector(Axis)),-1.,1.)));
    }
    static double Roll(const FQuat& Delta,const FVector& Axis)
    {
        const double V=FVector::DotProduct(FVector(Delta.X,Delta.Y,Delta.Z),Axis);
        // sin(twist) is continuous through the quaternion sign boundary.
        return 2.*V*Delta.W/FMath::Max(.015625,Delta.W*Delta.W+V*V);
    }
    static void Share(FTransform& Parent,FTransform& Child,double Radians)
    {
        // Rotate about the line joining the two pivots, then remove that same
        // rotation from the child so the rest of the chain stays on target.
        const FVector Axis=(Parent.GetScale3D()*Child.GetTranslation()).GetSafeNormal();
        if(Axis.IsNearlyZero())return;
        const FQuat Twist(Axis,Radians);
        Parent.SetRotation((Parent.GetRotation()*Twist).GetNormalized());
        Child.SetRotation((Twist.Inverse()*Child.GetRotation()).GetNormalized());
    }
    static FVector Radial(FTransform& Bone,const FVector& Axis,double Radius)
    {
        // Imported axes can differ. The segment lies along its child's offset.
        const FVector Ratio=FVector::OneVector+(FVector::OneVector-Axis*Axis)*Radius;
        Bone.SetScale3D(Bone.GetScale3D()*Ratio);
        return Ratio;
    }
    static void Cancel(FTransform& Child,const FVector& Ratio)
    {
        // FTransform concatenates scales componentwise and scales the child
        // offset in the parent's axes. Neutralize both effects at the joint.
        Child.SetScale3D(Child.GetScale3D()/Ratio);
        Child.SetTranslation(Child.GetTranslation()/Ratio);
    }
    void Solve(UPoseableMeshComponent* Legs,double /*Dt*/)
    {
        ElbowDeg=KneeDeg=RollDeg=RadialPct=PadTravel=0.;
        if(!Legs||!Legs->GetSkinnedAsset())return;
        const auto& Ref=Legs->GetSkinnedAsset()->GetRefSkeleton();
        if(Bound!=&Ref)
        {
            Bound=&Ref;
            Ready=Side[0].Bind(Ref,TEXT("_L"))&&Side[1].Bind(Ref,TEXT("_R"));
        }
        auto& P=Legs->BoneSpaceTransforms;
        if(!Ready||P.Num()!=Ref.GetNum())return;
        const auto& R=Ref.GetRefBonePose();
        for(const FSide& S:Side)
        {
            const FVector Humerus=R[S.Lower].GetTranslation().GetSafeNormal();
            const FVector Radius=R[S.Hand].GetTranslation().GetSafeNormal();
            const FVector Femur=R[S.Shin].GetTranslation().GetSafeNormal();
            const FVector Tibia=R[S.Foot].GetTranslation().GetSafeNormal();
            const FQuat Elbow=R[S.Lower].GetRotation().Inverse()*P[S.Lower].GetRotation();
            const FQuat Knee=R[S.Shin].GetRotation().Inverse()*P[S.Shin].GetRotation();
            const FQuat Wrist=P[S.Hand].GetRotation()*R[S.Hand].GetRotation().Inverse();
            const double E=Angle(Elbow,Radius),K=Angle(Knee,Tibia);
            const double Curl=FMath::SmoothStep(18.,112.,E);
            const double Bend=FMath::SmoothStep(15.,105.,K);
            const double ArmRoll=.24*Roll(Elbow,Radius);
            const double WristRoll=.31*Roll(Wrist,Radius);
            Share(P[S.Upper],P[S.Lower],ArmRoll);
            Share(P[S.Lower],P[S.Hand],WristRoll);
            // The upper sleeve and thigh own most of the profile. Keep the
            // fitted glove, shin-high boot shaft and metalwork close to bind.
            Cancel(P[S.Lower],Radial(P[S.Upper],Humerus,.064*Curl));
            Cancel(P[S.Hand],Radial(P[S.Lower],Radius,.021*Curl));
            const FVector ThighScale=Radial(P[S.Thigh],Femur,.035*Bend);
            // Rebuild the pad's bisector after contact IK. The source animation
            // rotates the pad at its own pivot. Carry that pivot along an arc
            // about the knee as the straps slide on the trousers.
            const FQuat ShinDelta=(P[S.Shin].GetRotation()*R[S.Shin].GetRotation().Inverse()).GetNormalized();
            const FQuat Bisect=FQuat::Slerp(FQuat::Identity,ShinDelta,.48).GetNormalized();
            const FVector Offset=R[S.Pad].GetTranslation()-R[S.Shin].GetTranslation();
            const FVector Swept=Bisect.RotateVector(Offset);
            // Tension in the straps brings the pad up to 4.8 mm closer to the
            // shin at full flexion. Keep its clearance comparable with standing.
            const FVector Slide=(Swept-Offset)*(.55*Bend)-Swept.GetSafeNormal()*(.48*Bend*Bend);
            P[S.Pad].AddToTranslation(Slide);
            P[S.Pad].SetRotation(FQuat::Slerp(P[S.Pad].GetRotation(),Bisect*R[S.Pad].GetRotation(),Bend).GetNormalized());
            Cancel(P[S.Pad],ThighScale);
            Cancel(P[S.Shin],ThighScale);
            Cancel(P[S.Foot],Radial(P[S.Shin],Tibia,.013*Bend));
            ElbowDeg=FMath::Max(ElbowDeg,E);
            KneeDeg=FMath::Max(KneeDeg,K);
            RollDeg=FMath::Max(RollDeg,FMath::RadiansToDegrees(FMath::Max(FMath::Abs(ArmRoll),FMath::Abs(WristRoll))));
            RadialPct=FMath::Max(RadialPct,FMath::Max(6.4*Curl,3.5*Bend));
            PadTravel=FMath::Max(PadTravel,Slide.Size());
        }
    }
};

