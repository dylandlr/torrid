// Live secondary motion on the two authored oilskin panels. Coordinates are cm.
// This runs on the blended pose before the leader updates its garment followers.
struct FPlayerDrape
{
    double Response=0.,Angle[2]={},Penetration=0.;
    int32 Contacts=0,Substeps=0;
    static constexpr int32 Columns=5,Rows=4,Count=Columns*Rows;

    struct FSample
    {
        FVector Arm=FVector::ZeroVector; // displacement from the flap pivot, in flap space
        double Weight=0.;
    };
    struct FNode
    {
        FVector X=FVector::ZeroVector,V=FVector::ZeroVector,Previous=FVector::ZeroVector;
    };
    struct FPanel
    {
        int32 Flap=INDEX_NONE,Hip=INDEX_NONE,Knee=INDEX_NONE;
        FSample Cut[Count],Skin[9*11];
        FNode Nodes[Count];
        FVector PreviousHip=FVector::ZeroVector,PreviousKnee=FVector::ZeroVector;
    };
    FPanel Panels[2];
    int32 Belt=INDEX_NONE;
    bool Ready=false;
    FVector LastOrigin=FVector::ZeroVector;
    double LastYaw=0.;

    // Reconstruct the sewn panel of Tools/player_body.py in the imported
    // bone basis, including the fold ridges and the pelvis weight gradient.
    bool Bind(const FReferenceSkeleton& Ref)
    {
        Belt=Ref.FindBoneIndex(TEXT("pelvis"));
        const int32 Spine=Ref.FindBoneIndex(TEXT("spine"));
        if(Belt<0||Spine<0||Ref.GetParentIndex(Spine)!=Belt)return false;
        const auto& Rest=Ref.GetRefBonePose();
        double Length=PlayerEdition()==TEXT("Marl")?28.:24.;
        double Override=0.;
        if(FParse::Value(FCommandLine::Get(),TEXT("DrapeLength="),Override)&&FMath::IsFinite(Override))
            Length=FMath::Clamp(Override,16.,31.);
        for(int32 I=0;I<2;++I)
        {
            auto& Part=Panels[I];
            Part.Flap=Ref.FindBoneIndex(I?TEXT("flap_R"):TEXT("flap_L"));
            Part.Hip=Ref.FindBoneIndex(I?TEXT("thigh_R"):TEXT("thigh_L"));
            Part.Knee=Ref.FindBoneIndex(I?TEXT("shin_R"):TEXT("shin_L"));
            if(Part.Flap<0||Part.Hip<0||Part.Knee<0||Ref.GetParentIndex(Part.Flap)!=Belt||
                Ref.GetParentIndex(Part.Hip)!=Belt||Ref.GetParentIndex(Part.Knee)!=Part.Hip)return false;
        }
        const FVector A=Rest[Panels[0].Flap].GetTranslation(),B=Rest[Panels[1].Flap].GetTranslation();
        const FVector Lateral=(B-A).GetSafeNormal(),Up=Rest[Spine].GetTranslation().GetSafeNormal();
        const FVector Front=FVector::VectorPlaneProject(A+B,Up).GetSafeNormal();
        if(Front.IsNearlyZero()||Lateral.IsNearlyZero()||Up.IsNearlyZero())return false;
        for(int32 I=0;I<2;++I)
        {
            auto& Part=Panels[I];
            auto Cut=[&](double U,double V)
            {
                const double Arc=.62+1.47*U;
                const double Fold=(.46*FMath::Sin(U*5.*UE_DOUBLE_PI+.72*V)+.18*FMath::Sin(U*11.*UE_DOUBLE_PI-V))*FMath::Pow(1.-V,1.3);
                const double Drop=(1.-V)*(Length+3.*FMath::Sin(U*UE_DOUBLE_PI));
                const FVector Arm=Lateral*((I?1.:-1.)*((22.2-2.9*V)*FMath::Sin(Arc)+Fold-15.))+
                    Front*((15.7-1.2*V)*FMath::Cos(Arc)+.56*Fold-8.)-Up*Drop;
                const double Blend=FMath::Clamp((1.+Drop)/15.,0.,1.);
                return FSample{Rest[Part.Flap].GetRotation().UnrotateVector(Arm),Blend*Blend*(3.-2.*Blend)};
            };
            for(int32 J=0;J<Count;++J)Part.Cut[J]=Cut((J%Columns)/4.,1.-(J/Columns)/3.);
            for(int32 J=0;J<99;++J)Part.Skin[J]=Cut((J%9)/8.,(J/9)*3./38.);
        }
        return true;
    }

    struct FThigh
    {
        FVector Hip,Axis;
        double Inv;
        FThigh(const FVector& H,const FVector& K):Hip(H),Axis(K-H),Inv(1./FMath::Max(Axis.SizeSquared(),.001)){}
        // Positive inside the tapered capsule. Mirrors the Blender bake.
        double Depth(const FVector& X,FVector& Normal) const
        {
            const double U=FMath::Clamp(((X-Hip)|Axis)*Inv,0.,1.);
            Normal=X-Hip-U*Axis;
            const double D=Normal.Size();
            Normal/=FMath::Max(.00001,D);
            return 11.7-2.8*U-D;
        }
    };

    void Advance(FPanel& Part,const FVector* Goal,const FVector& Hip,const FVector& Knee,double Dt,double Speed,bool Reset)
    {
        if(Reset)
        {
            Part.PreviousHip=Hip;Part.PreviousKnee=Knee;
            for(int32 I=0;I<Count;++I)Part.Nodes[I]={Goal[I],FVector::ZeroVector,Goal[I]};
            return;
        }
        const double H=Dt/Substeps;
        const double Drag=FMath::Exp(-14.*H);
        // Gravity and the steady running load are already in the authored pose.
        // Preserve those equilibrium shapes and solve their inertial displacement.
        for(int32 Step=1;Step<=Substeps;++Step)
        {
            const double T=double(Step)/Substeps;
            const FThigh Leg(FMath::Lerp(Part.PreviousHip,Hip,T),FMath::Lerp(Part.PreviousKnee,Knee,T));
            FVector X[Count],Target[Count];
            for(int32 I=0;I<Count;++I)
            {
                const auto& Node=Part.Nodes[I];
                Target[I]=FMath::Lerp(Node.Previous,Goal[I],T);
                if(I<Columns){X[I]=Target[I];continue;}
                const FVector Drift=(Goal[I]-Node.Previous)/Dt;
                const double Tether=I<Columns*2?480.:156.;
                const FVector Air=-Drift*FMath::Min(Speed*.001,.55);
                const FVector V=Drift+Drag*(Node.V-Drift)+H*(Air+Tether*(Target[I]-Node.X-Drift*H));
                X[I]=Node.X+V*H;
            }
            for(int32 Pass=0;Pass<3;++Pass)
            {
                auto Link=[&](int32 A,int32 B,double Strength)
                {
                    const FVector Span=X[B]-X[A];
                    const double Want=(Target[B]-Target[A]).Size();
                    const FVector Move=Span*((1.-Want/FMath::Max(.0001,Span.Size()))*Strength*(A<Columns?1.:.5));
                    X[B]-=Move;
                    if(A>=Columns)X[A]+=Move;
                };
                for(int32 I=Columns;I<Count;++I)
                {
                    Link(I-Columns,I,.94);
                    if(I%Columns) {Link(I-1,I,.86);Link(I-Columns-1,I,.48);}
                    if(I%Columns<Columns-1)Link(I-Columns+1,I,.48);
                    if(I>=Columns*2)Link(I-Columns*2,I,.18);
                    if(I%Columns>=2)Link(I-2,I,.28);
                }
                for(int32 I=Columns;I<Count;++I)
                {
                    X[I]=Target[I]+(X[I]-Target[I]).GetClampedToMaxSize(4.5*Part.Cut[I].Weight);
                    FVector Normal;
                    const double Depth=Leg.Depth(X[I],Normal);
                    if(Depth>0.){X[I]+=Depth*Normal;++Contacts;}
                }
            }
            for(int32 I=0;I<Count;++I)
            {
                auto& Node=Part.Nodes[I];
                Node.V=((X[I]-Node.X)/H).GetClampedToMaxSize(1400.);
                Node.X=X[I];
            }
        }
        for(int32 I=0;I<Count;++I)Part.Nodes[I].Previous=Goal[I];
        Part.PreviousHip=Hip;Part.PreviousKnee=Knee;
    }

    // A single skinned bone per side can express only the rigid part of the
    // solution. Fit the weighted angular displacement and then retest the
    // resulting skin, since a safe particle does not guarantee a safe hem.
    FQuat Fit(const FPanel& Part,const FVector* Goal,const FVector& Pivot,const FQuat& BindQ,
              const FQuat& Animated,const FThigh& Leg,FVector& Slide)
    {
        FVector Axis=FVector::ZeroVector;
        double Sum=0.;
        for(int32 I=Columns;I<Count;++I)
        {
            const FVector Arm=Animated.RotateVector(Part.Cut[I].Arm)*Part.Cut[I].Weight;
            Axis+=(Arm^(Part.Nodes[I].X-Goal[I]));
            Sum+=Arm.SizeSquared();
        }
        Axis=(Axis/FMath::Max(Sum,1.)).GetClampedToMaxSize(.165);
        auto AsQuat=[](const FVector& V)
        {
            const double A=V.Size();
            return A<.000001?FQuat::Identity:FQuat(V/A,A);
        };
        FQuat Correction=AsQuat(Axis);
        FVector Normal;
        double BestError=0.;
        // If the input animation already overlaps a proxy, never make that
        // witness worse. Blended legs can differ from the source walk cycle.
        for(const auto& Point:Part.Skin)
        {
            if(Point.Weight<.62)continue;
            const FVector X=Pivot+FMath::Lerp(BindQ.RotateVector(Point.Arm),Animated.RotateVector(Point.Arm),Point.Weight);
            BestError=FMath::Max(BestError,Leg.Depth(X,Normal));
        }
        // A kerb can raise the post-IK knee by a full step. Keep the ordinary
        // inertial cap, but allow extra clearance only for an existing overlap.
        const double Limit=FMath::Min(.57,.185+BestError*.073);
        for(int32 Pass=0;Pass<12;++Pass)
        {
            double Worst=0.;
            for(const auto& Point:Part.Skin)
            {
                if(Point.Weight<.62)continue;
                const FVector Fixed=Pivot+BindQ.RotateVector(Point.Arm)*(1.-Point.Weight);
                const FVector Arm=Correction.RotateVector(Animated.RotateVector(Point.Arm))*Point.Weight;
                const double Depth=Leg.Depth(Fixed+Arm,Normal);
                Worst=FMath::Max(Worst,Depth);
                if(Depth<.002)continue;
                ++Contacts;
                const FVector Gradient=Arm^Normal;
                const FVector Delta=Gradient*(Depth/(Gradient.SizeSquared()+.25));
                Axis=(Axis+Delta).GetClampedToMaxSize(Limit);
                Correction=AsQuat(Axis);
            }
            if(Worst<.003)break;
        }
        // A planted foot on a kerb can still pinch the inner hem after
        // rotation. Give the free end a small outward displacement. The
        // waistband retains the original near-zero flap skin weight.
        Slide=FVector::ZeroVector;
        if(BestError>.01)
        {
            for(int32 Pass=0;Pass<6;++Pass)
            {
                double Worst=0.;
                for(const auto& Point:Part.Skin)
                {
                    if(Point.Weight<.62)continue;
                    const FVector X=Pivot+FMath::Lerp(BindQ.RotateVector(Point.Arm),
                        Correction.RotateVector(Animated.RotateVector(Point.Arm))+Slide,Point.Weight);
                    const double Depth=Leg.Depth(X,Normal);
                    if(Depth<=.002)continue;
                    Slide=(Slide+Normal*((Depth+.002)/Point.Weight)).GetClampedToMaxSize(2.25);
                    Worst=FMath::Max(Worst,Depth);
                }
                if(Worst<.003)break;
            }
        }
        double Residual=0.;
        for(const auto& Point:Part.Skin)
        {
            if(Point.Weight<.62)continue;
            const FVector Fixed=Pivot+BindQ.RotateVector(Point.Arm)*(1.-Point.Weight);
            const FVector Arm=Animated.RotateVector(Point.Arm)*Point.Weight;
            const double OldDepth=Leg.Depth(Fixed+Arm,Normal);
            const double Depth=Leg.Depth(Fixed+Correction.RotateVector(Arm)+Slide*Point.Weight,Normal);
            if(Depth>FMath::Max(0.,OldDepth)+.01)
            {
                Slide=FVector::ZeroVector;
                Penetration=FMath::Max(Penetration,BestError);
                return FQuat::Identity;
            }
            Residual=FMath::Max(Residual,Depth);
        }
        Penetration=FMath::Max(Penetration,Residual);
        return Correction;
    }

    FVector Trail=FVector::ZeroVector;      // how far the body is behind the game's position (SettleSteps.h)
    void Solve(ATidePawn* P,UPoseableMeshComponent* Legs,double Dt,double Speed,double Heading,bool Reset)
    {
        Response=Penetration=Angle[0]=Angle[1]=0.;Contacts=Substeps=0;
        if(!P||!Legs||!Legs->GetSkinnedAsset()||!FMath::IsFinite(Dt)||Dt<=.00001){Ready=false;return;}
        const auto& Ref=Legs->GetSkinnedAsset()->GetRefSkeleton();
        auto& Pose=Legs->BoneSpaceTransforms;
        if(Pose.Num()!=Ref.GetNum()||(!Ready&&!Bind(Ref)))return;
        const FVector Origin=P->RiggerOrigin+Trail;
        Reset=Reset||!Ready||Dt>.10||(Origin-LastOrigin).Size()>FMath::Max(65.,Dt*900.)||
              FMath::Abs(FMath::FindDeltaAngleDegrees(LastYaw,Heading))>70.;
        LastOrigin=Origin;LastYaw=Heading;Ready=true;
        Substeps=Reset?0:FMath::Clamp(FMath::CeilToInt(Dt*180.),1,18);
        FTransform Waist=Pose[Belt];
        for(int32 J=Ref.GetParentIndex(Belt);J!=INDEX_NONE;J=Ref.GetParentIndex(J))Waist=Waist*Pose[J];
        // Ignore the camera-only translation used to reveal boots when looking down.
        Waist=Waist*FTransform(Legs->GetComponentQuat(),Origin);
        for(int32 I=0;I<2;++I)
        {
            auto& Part=Panels[I];
            auto& FlapPose=Pose[Part.Flap];
            const FTransform Thigh=Pose[Part.Hip]*Waist;
            const FVector Hip=Thigh.GetTranslation(),Knee=Thigh.TransformPosition(Pose[Part.Knee].GetTranslation());
            const FVector Pivot=Waist.TransformPosition(FlapPose.GetTranslation());
            const FQuat BindQ=Waist.GetRotation()*Ref.GetRefBonePose()[Part.Flap].GetRotation();
            const FQuat Animated=Waist.GetRotation()*FlapPose.GetRotation();
            FVector Goal[Count];
            for(int32 J=0;J<Count;++J)
            {
                const auto& S=Part.Cut[J];
                Goal[J]=Pivot+FMath::Lerp(BindQ.RotateVector(S.Arm),Animated.RotateVector(S.Arm),S.Weight);
            }
            Advance(Part,Goal,Hip,Knee,Dt,Speed,Reset);
            if(Reset)continue;
            FVector Slide;
            const FQuat Delta=Fit(Part,Goal,Pivot,BindQ,Animated,FThigh(Hip,Knee),Slide);
            FlapPose.AddToTranslation(Waist.GetRotation().UnrotateVector(Slide));
            FlapPose.SetRotation((Waist.GetRotation().Inverse()*Delta*Animated).GetNormalized());
            Angle[I]=FMath::RadiansToDegrees(Delta.GetAngle());
            Response=FMath::Max(Response,Angle[I]);
        }
    }
};
