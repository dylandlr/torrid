// VeyHands, included before FRigger. Input is the fresh blended local pose in cm.
// A kerb is a discontinuity in the city's walk hull, not a steeply pitched plane.
struct FPlayerGround
{
    struct FChain
    {
        int32 Hip=INDEX_NONE,Knee=INDEX_NONE,Ankle=INDEX_NONE,Toe=INDEX_NONE,Cap=INDEX_NONE;
        FTransform FootRest,ToeRest;
        FVector Pin=FVector::ZeroVector;
        bool Locked=false;
    } Leg[2];

    double Offset[2]={},Weight[2]={},Residual[2]={},PelvisShift=0.;
    int32 Pelvis=INDEX_NONE,PreviousView=-1,Sample=0;
    FVector Previous=FVector::ZeroVector;
    bool Diagnostics=FParse::Param(FCommandLine::Get(),TEXT("RiggerFilm"))||FParse::Param(FCommandLine::Get(),TEXT("GroundQA"));
    bool Ready=false;

    static FTransform Component(const TArray<FTransform>& Local,const FReferenceSkeleton& Ref,int32 I)
    {
        FTransform Result=Local[I];
        for(int32 J=Ref.GetParentIndex(I);J!=INDEX_NONE;J=Ref.GetParentIndex(J))Result*=Local[J];
        return Result;
    }
    bool Bind(const FReferenceSkeleton& Ref)
    {
        Pelvis=Ref.FindBoneIndex(TEXT("pelvis"));
        if(Pelvis==INDEX_NONE)return false;
        for(int32 I=0;I<2;++I)
        {
            auto& L=Leg[I];
            L.Hip=Ref.FindBoneIndex(I?TEXT("thigh_R"):TEXT("thigh_L"));
            L.Knee=Ref.FindBoneIndex(I?TEXT("shin_R"):TEXT("shin_L"));
            L.Ankle=Ref.FindBoneIndex(I?TEXT("foot_R"):TEXT("foot_L"));
            L.Toe=Ref.FindBoneIndex(I?TEXT("toe_R"):TEXT("toe_L"));
            L.Cap=Ref.FindBoneIndex(I?TEXT("patella_R"):TEXT("patella_L"));
            if(L.Hip<0||L.Knee<0||L.Ankle<0||L.Toe<0||Ref.GetParentIndex(L.Hip)!=Pelvis||
               Ref.GetParentIndex(L.Knee)!=L.Hip||Ref.GetParentIndex(L.Ankle)!=L.Knee||Ref.GetParentIndex(L.Toe)!=L.Ankle)return false;
            L.FootRest=Component(Ref.GetRefBonePose(),Ref,L.Ankle);
            L.ToeRest=Component(Ref.GetRefBonePose(),Ref,L.Toe);
        }
        Ready=true;
        return true;
    }

    // Keep the animated bend plane and preserve both segment lengths. A short
    // reach reserve avoids flicking the knee through straight on fast strides.
    static FVector KneeTarget(const FVector& Upper,const FVector& Lower,FVector& Target)
    {
        const double A=Upper.Size(),B=Lower.Size();
        const FVector Axis=Target.GetSafeNormal(1.e-8,FVector(0.,0.,-1.));
        const double Reserve=FMath::Min(.16,FMath::Max(.002,A+B-(Upper+Lower).Size()));
        const double D=FMath::Clamp(Target.Size(),FMath::Abs(A-B)+.01,A+B-Reserve);
        Target=Axis*D;
        const FVector Original=(Upper+Lower).GetSafeNormal();
        FVector Pole=Upper-Original*FVector::DotProduct(Original,Upper);
        if(Pole.SizeSquared()<.01)Pole=FVector(0.,1.,0.);
        Pole=Pole-Axis*FVector::DotProduct(Axis,Pole);
        if(Pole.SizeSquared()<1.e-8)
        {
            const FVector Side=FMath::Abs(Axis.X)<.8?FVector(1.,0.,0.):FVector(0.,1.,0.);
            Pole=Side-Axis*FVector::DotProduct(Axis,Side);
        }
        Pole=Pole.GetSafeNormal();
        const double Along=(D*D+A*A-B*B)/ (2.*D);
        return Axis*Along+Pole*FMath::Sqrt(FMath::Max(0.,A*A-Along*Along));
    }

    void Solve(ATidePawn* P,UPoseableMeshComponent* Legs,double Dt,double Move,double Run,double Phase,bool Reset,FSettleSteps* Settle=nullptr)
    {
        if(!P||!Legs||!(P->Region||ThirdPerson::Showing(P))||!P->RiggerGrounded||!Legs->GetSkinnedAsset()){PreviousView=-1;return;}
        const auto& Ref=Legs->GetSkinnedAsset()->GetRefSkeleton();
        auto& Local=Legs->BoneSpaceTransforms;
        if(Local.Num()!=Ref.GetNum()||(!Ready&&!Bind(Ref)))return;
        const FTransform World=Legs->GetComponentTransform();
        const FVector Base=World.GetTranslation(),Up(0.,0.,1.);
        Reset=Reset||PreviousView!=P->RiggerView||Dt>.15||(Base-Previous).SizeSquared()>6400.;
        PreviousView=P->RiggerView;Previous=Base;
        const double H=FMath::Clamp(Dt,0.,.1);
        const FTransform Root=Component(Local,Ref,Pelvis);
        struct FStep
        {
            FTransform Hip,Knee,Foot;
            FVector Goal;
            FQuat Tilt;
        } Steps[2];
        double Ceiling=20.,Low=20.,High=-20.;
        FVector Ball[2];
        FQuat Toes[2];
        bool Free[2]={true,true};
        if(Settle)
        {
            // The pose says where the boots would be; Settle says where they are.
            FSettleSteps::V Pose[2];
            for(int32 I=0;I<2;++I)
            {
                const FTransform Toe=Component(Local,Ref,Leg[I].Toe);
                Ball[I]=Toe.GetTranslation();Toes[I]=Toe.GetRotation();
                const FVector Q=World.TransformPosition(Ball[I]);
                Pose[I]={Q.X,Q.Y,Q.Z};
            }
            Settle->Feet(Dt,Pose);
        }
        for(int32 I=0;I<2;++I)
        {
            FChain& L=Leg[I];
            FStep& S=Steps[I];
            S.Hip=Local[L.Hip]*Root;
            S.Knee=Local[L.Knee]*S.Hip;
            S.Foot=Local[L.Ankle]*S.Knee;
            const FTransform Toe=Local[L.Toe]*S.Foot;
            const FVector Ankle=S.Foot.GetTranslation();
            const double T=FMath::Fmod(Phase+I*.5,1.);
            const double Release=FMath::Lerp(.60,.29,Run);
            const double Plant=1.-FMath::SmoothStep(Release-.035,Release+.045,T)+FMath::SmoothStep(.93,1.,T);
            const double Before=Weight[I];
            Weight[I]=1.-Move*(1.-Plant);
            // Hold only the flat middle of stance. Let the heel and toe roll,
            // and release on a sharp turn rather than dragging the boot.
            FVector Shift=FVector::ZeroVector;
            const double HeelOff=FMath::Lerp(.37,.15,Run);
            const FVector At=World.TransformPosition(Ankle);
            const FSettleSteps::FFoot* Held=Settle?&Settle->Foot[I]:nullptr;
            // Running or walking backwards, once the gap to the clip is closed, the clip and the lock below do it alone.
            if(Held&&Settle->Loose&&Held->From.Level()<.3&&FMath::Abs(Held->YawFrom)<.01)Held=nullptr;
            Free[I]=!Held;
            FQuat Swivel=FQuat::Identity;
            if(Held)
            {
                L.Locked=false;
                if(!Settle->Loose)Weight[I]=FMath::FInterpTo(Before,Held->Down?1.:0.,H,18.);
                Swivel=FQuat(Up,FSettleSteps::Turned(Held->Yaw-Settle->Yaw));
                FVector Go=World.InverseTransformPosition(FVector(Held->Ball.X,Held->Ball.Y,Base.Z))-Ball[I];Go.Z=0.;
                Shift=Go+Swivel.RotateVector(Ankle-Ball[I])-(Ankle-Ball[I]);
            }
            else if(Reset||Move<.93||T<.065||T>HeelOff)L.Locked=false;
            else
            {
                if(!L.Locked){L.Pin=At;L.Locked=true;}
                FVector Error=L.Pin-At;Error.Z=0.;
                const double Alpha=FMath::SmoothStep(.065,.11,T)*(1.-FMath::SmoothStep(HeelOff-.045,HeelOff,T));
                Shift=World.InverseTransformVectorNoScale(Error.GetClampedToMaxSize(3.5))*Alpha;
                if(Error.SizeSquared()>64.)L.Locked=false;
            }

            // Region blocks are streamed and rebased. Always query at the
            // transformed sole, not the camera (which has a first-person offset).
            auto Height=[&](FVector Q){return P->RiggerFloorZ(World.TransformPosition(Q+Shift))-Base.Z;};
            auto Grade=[](double Rise,double Span){return FMath::Abs(Rise)<Span*.26?Rise/Span:0.;};
            const FVector Along(0.,9.,0.),Across(4.,0.,0.);
            const double GradeY=Grade(Height(Ankle+Along)-Height(Ankle-Along),18.);
            const double GradeX=Grade(Height(Ankle+Across)-Height(Ankle-Across),8.);
            const FVector Normal=FVector(-GradeX,-GradeY,1.).GetSafeNormal();
            S.Tilt=FQuat::Slerp(FQuat::Identity,FQuat::FindBetweenNormals(Up,Normal),Weight[I]).GetNormalized()*Swivel;

            // Contact envelope of the 30.5 cm boot, in bind-space cm relative
            // to the ankle. The two front points follow the articulated toe.
            double Lowest=100.,Lift=-100.;
            auto Probe=[&](double Forward,double Sole,double Flex)
            {
                const FVector Q=L.FootRest.GetTranslation()+FVector(0.,Forward,Sole-10.);
                const FVector Heel=S.Foot.TransformPosition(L.FootRest.InverseTransformPosition(Q));
                const FVector Front=Toe.TransformPosition(L.ToeRest.InverseTransformPosition(Q));
                const FVector Spot=Ankle+S.Tilt.RotateVector(FMath::Lerp(Heel,Front,Flex)-Ankle);
                Lowest=FMath::Min(Lowest,Spot.Z);
                Lift=FMath::Max(Lift,Height(Spot)-Spot.Z);
            };
            Probe(-7.,.26,0.);Probe(-.2,.15,0.);Probe(8.,0.,0.);
            Probe(14.,0.,.80);Probe(18.,.44,1.);Probe(21.,1.46,1.);
            // Keep swing clearance and authored sprint flight; close gaps
            // at stance without trying to flatten a deliberate toe-off.
            const double Clearance=FMath::Max(0.,Lowest-.6*Weight[I]);
            double Air=Clearance;
            if(Held)
            {
                // On the ground the sole touches it; carried, it has its own height; walking, the clip's, less the gap still to close.
                const double Rise=FMath::Max(0.,Held->Ball.Z-Settle->Body.Z-Settle->Stand[I].Z);
                Air=Held->Down?0.:Held->Fly==FSettleSteps::Placing?Rise:FMath::Max(0.,Clearance+Held->Ball.Z-World.TransformPosition(Ball[I]).Z);
            }
            const double Wanted=FMath::Clamp(Lift+Air,-16.,18.);
            const double Ease=Reset?1.:1.-FMath::Exp(-34.*H);
            Offset[I]=FMath::Lerp(Offset[I],Wanted,Ease);
            Offset[I]=FMath::Max(Offset[I],FMath::Min(18.,Lift));
            S.Goal=Ankle+Shift+Up*Offset[I];
            if(Held){const FVector Slip=(Swivel.RotateVector(Ball[I]-Ankle)-S.Tilt.RotateVector(Ball[I]-Ankle));S.Goal+=FVector(Slip.X,Slip.Y,0.);}
            Low=FMath::Min(Low,Offset[I]);High=FMath::Max(High,Offset[I]);
            const FVector Thigh=S.Knee.GetTranslation()-S.Hip.GetTranslation();
            const FVector Calf=Ankle-S.Knee.GetTranslation();
            const double MaxLength=Thigh.Size()+Calf.Size()-.08;
            if(Held)
            {
                // A leg that can't reach lifts its heel over the ball of the foot, before the hips have to come down.
                const FVector Pivot=S.Goal+S.Tilt.RotateVector(Ball[I]-Ankle);
                const FVector Hinge=Swivel.RotateVector(FVector(1.,0.,0.));
                const FVector From=S.Goal-Pivot;
                Toes[I]=S.Tilt*Toes[I];
                for(int32 Step=0;Step<110;++Step)
                {
                    const FQuat Heel(Hinge,FMath::DegreesToRadians(-.5*Step));
                    const FVector Goal=Pivot+Heel.RotateVector(From);
                    if((Goal-S.Hip.GetTranslation()).Size()>MaxLength&&Step<109)continue;
                    S.Goal=Goal;S.Tilt=Heel*S.Tilt;break;
                }
            }
            const FVector Axis=S.Goal-S.Hip.GetTranslation();
            const double MaxVertical=FMath::Sqrt(FMath::Max(0.,MaxLength*MaxLength-Axis.SizeSquared2D()));
            Ceiling=FMath::Min(Ceiling,Axis.Z+MaxVertical);
        }
        const double Aim=FMath::Clamp(.78*Low+.22*High,-15.,11.);
        PelvisShift=FMath::Lerp(PelvisShift,Aim,Reset?1.:1.-FMath::Exp(-22.*H));
        PelvisShift=FMath::Clamp(FMath::Min(PelvisShift,Ceiling),-16.,11.);
        const FVector Rise=Up*PelvisShift;
        const int32 Parent=Ref.GetParentIndex(Pelvis);
        Local[Pelvis].AddToTranslation(Parent<0?Rise:Component(Local,Ref,Parent).InverseTransformVector(Rise));
        for(int32 I=0;I<2;++I)
        {
            const FChain& L=Leg[I];
            const FStep& S=Steps[I];
            const FVector A=S.Knee.GetTranslation()-S.Hip.GetTranslation();
            const FVector B=S.Foot.GetTranslation()-S.Knee.GetTranslation();
            FVector Target=S.Goal-S.Hip.GetTranslation()-Rise;
            const FVector Bend=KneeTarget(A,B,Target);
            Residual[I]=(Target+Rise+S.Hip.GetTranslation()-S.Goal).Size();
            const FQuat Hip=(FQuat::FindBetweenVectors(A,Bend)*S.Hip.GetRotation()).GetNormalized();
            const FQuat Knee=(FQuat::FindBetweenVectors(B,Target-Bend)*S.Knee.GetRotation()).GetNormalized();
            const FQuat Foot=(S.Tilt*S.Foot.GetRotation()).GetNormalized();
            const FQuat ThighLocal=(Root.GetRotation().Inverse()*Hip).GetNormalized();
            const FQuat CalfLocal=(Hip.Inverse()*Knee).GetNormalized();
            const FQuat FootLocal=(Knee.Inverse()*Foot).GetNormalized();
            if(ThighLocal.ContainsNaN()||CalfLocal.ContainsNaN()||FootLocal.ContainsNaN())continue;
            if(L.Cap>=0)
            {
                const FQuat Extra=CalfLocal*Local[L.Knee].GetRotation().Inverse();
                Local[L.Cap].SetRotation((FQuat::Slerp(FQuat::Identity,Extra,.48)*Local[L.Cap].GetRotation()).GetNormalized());
            }
            Local[L.Hip].SetRotation(ThighLocal);
            Local[L.Knee].SetRotation(CalfLocal);
            Local[L.Ankle].SetRotation(FootLocal);
            if(!Free[I])Local[L.Toe].SetRotation((Foot.Inverse()*Toes[I]).GetNormalized());
        }
        if(Diagnostics&&Sample++%24==0)
            UE_LOG(LogTemp,Display,TEXT("GROUND sample %d pelvis %.3f feet %.3f %.3f load %.3f %.3f residual %.4f %.4f"),
                Sample-1,PelvisShift,Offset[0],Offset[1],Weight[0],Weight[1],Residual[0],Residual[1]);
    }
};
