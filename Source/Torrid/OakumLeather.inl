// Oakum. Reduced-coordinate XPBD leather. Distances in mm, time in seconds,
// masses in kg and spring constants in N/m. The high-resolution lining and
// its stitching share the same displacement field at their common edge.
struct FOakumMembrane
{
    enum EMode { RaiseL, KnitL, MalarL, RaiseR, KnitR, MalarR, FoldL, FoldR,
                 BandL, BandR, Back, Twist, Axial, PleatL, PleatR, Shoulder, Diagonal, Count };
    static constexpr double H=1./240.;
    static constexpr double Span[Count]={4.55,3.20,3.50,4.55,3.20,3.50,.86,.86,2.22,2.22,1.72,4.,4.4,3.55,3.55,3.1,2.45};
    // Lumped mass of each free section, including fittings on the band and sling.
    static constexpr double Mass[Count]={.007,.005,.008,.007,.005,.008,.003,.003,.010,.010,.018,.039,.034,.016,.016,.054,.038};
    static constexpr double Stiffness[Count]={54.,46.,58.,54.,46.,58.,19.,19.,23.,23.,24.,59.,48.,33.,33.,52.,41.};
    static constexpr double Drag[Count]={93.,98.,86.,93.,98.,86.,72.,72.,48.,48.,37.,42.,40.,51.,51.,30.,34.};
    struct FLoad
    {
        double Rest[Count]={};
        double Force[Count]={};  // non-inertial frame accelerations (mm/s²)
        double LeftSupport=0.,RightSupport=0.;
    };
    double X[Count]={},V[Count]={},Clock=0.,LastClearance=1.;
    int Steps=0,Presses=0;
    FLoad Previous;
    bool Started=false;

    static double Limit(double Val,double Lo,double Hi){return Val<Lo?Lo:Val>Hi?Hi:Val;}
    static double Abs(double Val){return Val<0.?-Val:Val;}
    // The nine exposed bounding planes are the convex hull of face vs lining
    // samples, in the dual of the six facial coordinates. See contacts.py.
    // Each row is a unit-free lower bound, incl. reserve for the actual seam,
    // normal/tangent splitting, morph quantisation and the brow crease.
    double Guard(const FLoad& Load)
    {
        static constexpr double Plane[][6]={
            {-1.4172654, 2.7183656, -0.0498199, 0.0000000, 0.0000000, 0.0000000},
            {0.0000000, 0.0000000, 0.0000000, -1.7430835, 3.8997809, -0.0951955},
            {0.0000000, 0.0000000, 0.0000000, -1.9903590, 1.3171460, -0.1101119},
            {-1.9892638, 1.6224011, -0.1204848, 0.0000000, 0.0000000, 0.0000000},
            {-2.1815690, 2.5333547, -0.1385510, 0.0000000, 0.0000000, 0.0000000},
            {-1.7994063, 2.8267352, -0.0748427, 0.0000000, 0.0000000, 0.0000000},
            {-1.9403840, 1.4695190, -0.1108348, 0.0000000, 0.0000000, 0.0000000},
            {-1.9908376, 2.8071666, -0.1061516, 0.0000000, 0.0000000, 0.0000000},
            {0.0000000, 0.0000000, 0.0000000, -3.4279980, 4.5518461, -0.1826631},
        };
        double Offset[6]={};
        for(int J=0;J<6;++J)Offset[J]=Limit(X[J]-Load.Rest[J],-.74,.74);
        double Scale=1.;
        for(const auto& Row:Plane)
        {
            double Loss=0.;
            for(int J=0;J<6;++J)Loss-=Offset[J]*Row[J];
            if(Loss>1.)Scale=Limit(1./Loss,0.,Scale);
        }
        if(Scale<1.)++Presses;
        // A single radial projection preserves the elastic contact direction
        // at the brow, including changes of sign on an abrupt reversal.
        double Residual=1.;
        for(int J=0;J<6;++J)X[J]=Load.Rest[J]+Offset[J]*Scale;
        for(const auto& Row:Plane)
        {
            double Gap=1.;
            for(int J=0;J<6;++J)Gap+=Row[J]*(X[J]-Load.Rest[J]);
            Residual=Limit(Gap,-100.,Residual);
        }
        return Residual;
    }
    void Bound(const FLoad& Load)
    {
        for(int J=0;J<Count;++J)
        {
            const double Lo=J==Twist?-Span[J]:J==Axial?-3.32:0.;
            X[J]=Limit(X[J],Lo,Span[J]);
        }
        X[PleatL]=Limit(X[PleatL],Load.LeftSupport,Span[PleatL]);
        X[PleatR]=Limit(X[PleatR],Load.RightSupport,Span[PleatR]);
        // Under chin compression the attached edge cannot lag below the moving lining.
        X[Twist]=Limit(X[Twist],Load.Rest[Twist]-.98,Load.Rest[Twist]+.98);
        X[Axial]=Limit(X[Axial],Load.Rest[Axial]-1.08,Load.Rest[Axial]+1.08);
        LastClearance=Guard(Load);
    }
    void Integrate(const FLoad& Load)
    {
        // The differential stretch and cross-grain links couple the two sides through
        // the bridge, rear slide, nape gussets and baldric. No solvers on rigid brass.
        struct FSeam {int A,B;double Slope,K;};
        static constexpr FSeam Links[]={
            {RaiseL,RaiseR,1.,2.7},{KnitL,KnitR,1.,4.7},{MalarL,MalarR,1.,2.1},
            {RaiseL,MalarL,.52,3.3},{RaiseR,MalarR,.52,3.3},
            {KnitL,FoldL,2.1,1.7},{KnitR,FoldR,2.1,1.7},
            {BandL,Back,.70,6.5},{BandR,Back,.70,6.5},
            {BandL,MalarL,.16,2.2},{BandR,MalarR,.16,2.2},
            {PleatL,PleatR,1.,1.6},{PleatL,Twist,-.68,3.8},{PleatR,Twist,.68,3.8},
            {Shoulder,Diagonal,1.,8.9}
        };
        double Old[Count],Attach[Count]={},Stretch[sizeof(Links)/sizeof(Links[0])]={};
        for(int J=0;J<Count;++J)
        {
            Old[J]=X[J];
            // Backward drag is dissipative even after a hitch. Limit injection from
            // camera cuts before advancing the physical state.
            V[J]=(V[J]+H*Load.Force[J])/(1.+Drag[J]*H);
            X[J]+=V[J]*H;
        }
        for(int I=0;I<5;++I)
        {
            for(int J=0;J<Count;++J)
            {
                const double Inv=1./Mass[J],Alpha=1./(Stiffness[J]*H*H);
                const double DL=(Load.Rest[J]-X[J]-Alpha*Attach[J])/(Inv+Alpha);
                X[J]+=Inv*DL;Attach[J]+=DL;
            }
            int N=0;
            for(const auto& E:Links)
            {
                const double A=1./Mass[E.A],B=1./Mass[E.B],Alpha=1./(E.K*H*H);
                const double DL=(E.Slope*X[E.B]-X[E.A]-Alpha*Stretch[N])/(A+E.Slope*E.Slope*B+Alpha);
                X[E.A]+=A*DL;X[E.B]-=E.Slope*B*DL;Stretch[N++]+=DL;
            }
            Bound(Load);
        }
        for(int J=0;J<Count;++J)V[J]=Limit((X[J]-Old[J])/H,-155.,155.);
        ++Steps;
    }
    void Solve(double Dt,const FLoad& Goal,bool Rebase)
    {
        if(!Started||Rebase||!(Dt>=0.&&Dt<=.125))
        {
            for(int J=0;J<Count;++J){X[J]=Goal.Rest[J];V[J]=0.;}
            Previous=Goal;Clock=0.;Started=true;Bound(Goal);
            return;
        }
        Clock+=Dt;
        while(Clock+1.e-11>=H)
        {
            Clock-=H;
            const double T=Dt>1.e-9?Limit(1.-Clock/Dt,0.,1.):1.;
            FLoad Q;
            for(int J=0;J<Count;++J)
            {
                Q.Rest[J]=Previous.Rest[J]+(Goal.Rest[J]-Previous.Rest[J])*T;
                Q.Force[J]=Previous.Force[J]+(Goal.Force[J]-Previous.Force[J])*T;
            }
            Q.LeftSupport=Previous.LeftSupport+(Goal.LeftSupport-Previous.LeftSupport)*T;
            Q.RightSupport=Previous.RightSupport+(Goal.RightSupport-Previous.RightSupport)*T;
            Integrate(Q);
        }
        Previous=Goal;
        // Also enforce the contact manifold at the exact pose that will be rendered.
        Bound(Goal);
    }
    double Read(int Index)const{return X[Index]/Span[Index];}
};



// Only the OakumLeather edition uses these fields. This also runs on the
// character while off camera, so cycling F4 never restarts a loose strap.
struct FOakumLeather
{
    static bool Enabled()
    {
        static const bool Use=PlayerEdition()==TEXT("OakumLeather")&&FParse::Param(FCommandLine::Get(),TEXT("Weave"))&&
            !FParse::Param(FCommandLine::Get(),TEXT("StillLeather"));
        return Use;
    }
    static bool Layer(const TCHAR* Key)
    {
        return Enabled()&&(!FCString::Strcmp(Key,TEXT("Base"))||!FCString::Strcmp(Key,TEXT("Hood"))||
               !FCString::Strcmp(Key,TEXT("Face"))||!FCString::Strcmp(Key,TEXT("Trim"))||!FCString::Strcmp(Key,TEXT("Mantle")));
    }
    static constexpr int ChannelCount=9;
    static const TCHAR* ModeName(int I)
    {
        static const TCHAR* Names[]={
            TEXT("HideArchL"),TEXT("HideFocusL"),TEXT("HideCheekL"),TEXT("HideArchR"),TEXT("HideFocusR"),TEXT("HideCheekR"),
            TEXT("CreaseL"),TEXT("CreaseR"),TEXT("ReinL"),TEXT("ReinR"),TEXT("Stay"),
            TEXT("Shear"),TEXT("Gather"),TEXT("GussetL"),TEXT("GussetR"),TEXT("Sling"),TEXT("Tug")
        };
        return Names[I];
    }
    static const TCHAR* SkinName(int I)
    {
        static const TCHAR* Names[]={TEXT("SkinArchL"),TEXT("SkinFocusL"),TEXT("SkinCheekL"),TEXT("SkinArchR"),TEXT("SkinFocusR"),
          TEXT("SkinCheekR"),TEXT("SkinCornerL"),TEXT("SkinCornerR"),TEXT("SkinPress")};
        return Names[I];
    }
    using M=FOakumMembrane;
    M Sim;
    int Head=-1,Neck=-1,Chest=-1;
    bool Live=Enabled(),Entered=false,HavePose=false;
    bool StartNear=FParse::Param(FCommandLine::Get(),TEXT("OakumMotion"));
    bool Pin=FParse::Param(FCommandLine::Get(),TEXT("OakumPinned"));
    TMap<FName,float> BaseCurves,FaceCurves,HoodCurves,TrimCurves,MantleCurves;
    double Face[ChannelCount]={},Drive[ChannelCount]={};
    bool ProofPose=false;double ProofTurn=0.,ProofNod=0.; // -ClockShots only: exact head angles past the wearer's limits
    double Turn=0.,Pitch=0.,Yaw=0.,Nod=0.,LastHeading=0.,Rate=0.,DipRate=0.,Accel=0.,DipAccel=0.,SpineAccel=0.;
    double SpeedPrev=0.,Clock=0.,SolverUS=0.,HeadInput=0.,PitchInput=0.;
    FQuat RestHead=FQuat::Identity,RestChest=FQuat::Identity,Prior=FQuat::Identity;
    static FQuat Reference(const FReferenceSkeleton& R,int I)
    {
        FQuat Q=FQuat::Identity;
        for(;I>=0;I=R.GetParentIndex(I))Q=R.GetRefBonePose()[I].GetRotation()*Q;
        return Q.GetNormalized();
    }
    bool Init(UPoseableMeshComponent* Leader,USkeletalMeshComponent* Base,USkeletalMeshComponent* FaceLayer,
        USkeletalMeshComponent* Hood,USkeletalMeshComponent* Sling,USkeletalMeshComponent* Mantle)
    {
        if(!Live)return true;
        const auto& Ref=Leader->GetSkinnedAsset()->GetRefSkeleton();
        Head=Ref.FindBoneIndex(TEXT("head"));Neck=Ref.FindBoneIndex(TEXT("neck"));Chest=Ref.FindBoneIndex(TEXT("chest"));
        if(Head<0||Neck<0||Chest<0)return false;
        RestHead=Reference(Ref,Head);RestChest=Reference(Ref,Chest);
        for(int I=0;I<ChannelCount;++I)
        {
            const FName K(SkinName(I));BaseCurves.Add(K,0.f);FaceCurves.Add(K,0.f);
            if(I<6)HoodCurves.Add(K,0.f);
        }
        for(int J=0;J<M::Count;++J)
        {
            const FName K(ModeName(J));
            if(J<=M::Back||J>=M::Shoulder)BaseCurves.Add(K,0.f);
            if(J>=M::Twist&&J<=M::PleatR)HoodCurves.Add(K,0.f);
            if(J>=M::Shoulder)TrimCurves.Add(K,0.f);
        }
        HoodCurves.Add(TEXT("Drop"),0.f);
        BaseCurves.Add(TEXT("SeatL"),0.f);BaseCurves.Add(TEXT("SeatR"),0.f);
        MantleCurves.Add(TEXT("SeatL"),0.f);MantleCurves.Add(TEXT("SeatR"),0.f);
        auto Check=[](USkeletalMeshComponent* C,const TMap<FName,float>& Curves)
        {
            if(!C||!C->GetSkeletalMeshAsset())return false;
            for(const auto& It:Curves)
                if(!C->GetSkeletalMeshAsset()->FindMorphTarget(It.Key))
                {
                    UE_LOG(LogTemp,Error,TEXT("OAKUM missing %s %s"),*C->GetName(),*It.Key.ToString());
                    return false;
                }
            return true;
        };
        if(!Check(Base,BaseCurves)||!Check(FaceLayer,FaceCurves)||!Check(Hood,HoodCurves)||!Check(Sling,TrimCurves)||!Check(Mantle,MantleCurves))return false;
        UE_LOG(LogTemp,Display,TEXT("OAKUM live ready base %d face %d helmet %d sling %d facing %d fixed 240 pinned %d"),
            BaseCurves.Num(),FaceCurves.Num(),HoodCurves.Num(),TrimCurves.Num(),MantleCurves.Num(),int(Pin));
        return true;
    }
    void Start(ATidePawn* P,bool Visible,int& Outfit)
    {
        if(!Live||!Visible||!P->RiggerGrounded||Entered)return;
        if(StartNear){P->RiggerView=3;Outfit=2;}
        Entered=true;
    }
    static double Slew(double A,double B,double Response,double Dt)
    {
        return A+(B-A)*(1.-FMath::Exp(-Response*Dt));
    }
    static double Clip(double X){return M::Limit(X,0.,1.);}
    static FVector2D Angles(const FQuat& Q)
    {
        const FVector D=Q.RotateVector(FVector::RightVector);
        return FVector2D(FMath::RadiansToDegrees(FMath::Atan2(-D.X,D.Y)),FMath::RadiansToDegrees(FMath::Asin(M::Limit(D.Z,-1.,1.))));
    }
    void Animate(ATidePawn* P,UPoseableMeshComponent* Body,double Dt,bool Reset,double Heading,double Speed,double Run,double Study,double Reach)
    {
        if(!Live)return;
        const auto& R=Body->GetSkinnedAsset()->GetRefSkeleton();
        auto& Local=Body->BoneSpaceTransforms;
        const auto* PC=P->GetWorld()->GetFirstPlayerController();
        auto Held=[PC](FKey K){return double(PC&&PC->IsInputKeyDown(K));};
        const double Delta=FMath::Clamp(Dt,0.,.125);
        const bool Cut=!HavePose||Reset||Dt>.125||Dt<=0.;
        const double Omega=Cut?0.:FMath::FindDeltaAngleDegrees(LastHeading,Heading)/Dt;
        LastHeading=Heading;
        const double Lead=M::Limit(FMath::FindDeltaAngleDegrees(Heading,P->RiggerYaw),-20.,20.);
        const double T=Clock+=Delta;
        const double TurnKeys=Held(EKeys::Period)-Held(EKeys::Comma);
        const double NodKeys=Held(EKeys::Equals)-Held(EKeys::Hyphen);
        const double Interest=Held(EKeys::N),Effort=Held(EKeys::X),Smile=Held(EKeys::Z);
        const double Listen=Interest*(1.-Effort);
        const double Force=Clip(Effort+.38*Run+.19*Reach);
        const double Alert=Clip(.014*FMath::Abs(Omega)+.05*FMath::Abs(Lead));
        const double Look=T>0.?FMath::Sin(T*1.39)*.041:0.;
        const double Strain=Force*(1.-.66*Listen);
        Drive[0]=Clip(.064+Look+.88*Listen+.31*Study+.19*Alert);
        Drive[1]=Clip(.018+.86*Strain+.18*Study);
        Drive[2]=Clip(.039+.78*Smile+.65*Strain+.16*Study);
        Drive[3]=Clip(.057-Look+.57*Listen+.17*Study+.25*Alert);
        Drive[4]=Clip(.017+.94*Strain+.098*Study);
        Drive[5]=Clip(.027+.96*Smile+.48*Strain+.09*Study);
        Drive[6]=Clip(.008+.83*Smile);
        Drive[7]=Clip(.01+.99*Smile);
        Drive[8]=Clip(.88*Force+.32*Study);
        for(int J=0;J<ChannelCount;++J)
        {
            // The two sets of curves remain independent. Contact is solved against
            // the current facial pose, never against a predicted future pose.
            Face[J]=Slew(Face[J],Drive[J],Drive[J]>Face[J]?15.5:10.8,Delta);
        }
        const FQuat ChestQ=FPlayerGround::Component(Local,R,Chest).GetRotation()*RestChest.Inverse();
        auto Relative=[&](){return (ChestQ.Inverse()*FPlayerGround::Component(Local,R,Head).GetRotation()*RestHead.Inverse()).GetNormalized();};
        const FVector2D PreviousAngles=Angles(Relative());
        // A world rebase invalidates inertial loads. Keep the wearer's local gaze
        // and facial intention continuous across a step onto a different floor.
        HeadInput=Slew(HeadInput,TurnKeys*30.+Lead*.56+M::Limit(.048*Omega,-8.,8.)+Listen*2.9-Smile*1.7,11.8,Delta);
        PitchInput=Slew(PitchInput,NodKeys*10.7+1.1*Listen-1.8*Effort,10.4,Delta);
        double AddedTurn=M::Limit(PreviousAngles.X+HeadInput,-32.,32.)-PreviousAngles.X;
        double AddedPitch=M::Limit(PreviousAngles.Y+PitchInput,-11.5,12.5)-PreviousAngles.Y;
        if(ProofPose){AddedTurn=ProofTurn-PreviousAngles.X;AddedPitch=ProofNod-PreviousAngles.Y;}
        // Distribute the glance over both joints on a freshly evaluated animation.
        for(int J:{Neck,Head})
        {
            const FQuat Parent=FPlayerGround::Component(Local,R,R.GetParentIndex(J)).GetRotation();
            const double Rad=(J==Neck?.32:.68)*UE_DOUBLE_PI/180.;
            const FQuat LocalQ=FQuat(FVector::UpVector,AddedTurn*Rad)*FQuat(FVector::ForwardVector,AddedPitch*Rad);
            const FQuat Axis=Parent.Inverse()*ChestQ;
            Local[J].SetRotation((Axis*LocalQ*Axis.Inverse()*Local[J].GetRotation()).GetNormalized());
        }
        const FVector2D Cur=Angles(Relative());
        Yaw=Cur.X;Nod=Cur.Y;Turn=M::Limit(Yaw/32.,-1.,1.);Pitch=M::Limit(Nod/12.,-1.,1.);
        const FQuat World=(Body->GetComponentQuat()*FPlayerGround::Component(Local,R,Head).GetRotation()*RestHead.Inverse()).GetNormalized();
        if(Cut)
        {
            Rate=DipRate=Accel=DipAccel=SpineAccel=0.;
        }
        else
        {
            const FVector RV=(Prior.Inverse()*World).GetNormalized().ToRotationVector()/Dt;
            const double NewRate=Slew(Rate,M::Limit(RV.Z,-6.,6.),29.,Dt);
            const double NewDip=Slew(DipRate,M::Limit(RV.X,-4.,4.),27.,Dt);
            Accel=Slew(Accel,M::Limit((NewRate-Rate)/Dt,-50.,50.),34.,Dt);
            DipAccel=Slew(DipAccel,M::Limit((NewDip-DipRate)/Dt,-36.,36.),32.,Dt);
            Rate=NewRate;DipRate=NewDip;
            SpineAccel=Slew(SpineAccel,M::Limit((Speed-SpeedPrev)/Dt,-1400.,1400.),19.,Dt);
        }
        Prior=World;SpeedPrev=Speed;HavePose=true;
        Advance(Dt,Cut,Run);
    }

    void Advance(double Dt,bool Cut,double Run)
    {
        M::FLoad Load;
        auto& Goal=Load.Rest;
        auto& A=Load.Force;
        for(int J=0;J<6;++J)Goal[J]=Face[J]*M::Span[J];
        const double Down=Clip(-Pitch),Up=Clip(Pitch);
        const double TwistL=Clip(-Turn),TwistR=Clip(Turn);
        Goal[M::FoldL]=.71*Face[1]+.12*Face[2];Goal[M::FoldR]=.71*Face[4]+.12*Face[5];
        Goal[M::BandL]=.18*Face[0]+.21*Face[2]+.32*TwistL;
        Goal[M::BandR]=.18*Face[3]+.21*Face[5]+.32*TwistR;
        Goal[M::Back]=.24*Down+.11*Up+.11*Run;
        Goal[M::Twist]=2.92*Turn;
        Goal[M::Axial]=3.56*Up-1.73*Down;
        Goal[M::PleatL]=2.13*TwistL+1.24*Down;
        Goal[M::PleatR]=2.13*TwistR+1.24*Down;
        Load.LeftSupport=1.52*TwistL+.90*Down;
        Load.RightSupport=1.52*TwistR+.90*Down;
        Goal[M::Shoulder]=.52*TwistL+.31*TwistR+.38*Down+.13*Run;
        Goal[M::Diagonal]=.13*FMath::Abs(Turn)+.22*Run;
        // Angular acceleration times effective lever arm. The anchors near the eye
        // are short, while the rear buckle and chest loop have longer free spans.
        for(int J=0;J<6;++J)A[J]=(J<3?-1.:1.)*Accel*2.1-DipAccel*2.6;
        A[M::BandL]=27.*Accel+42.*Rate*Rate;
        A[M::BandR]=-27.*Accel+42.*Rate*Rate;
        A[M::Back]=31.*DipAccel+38.*Rate*Rate;
        A[M::Twist]=-32.*Accel;
        A[M::Axial]=29.*DipAccel;
        A[M::PleatL]=15.*Accel+18.*Rate*Rate;
        A[M::PleatR]=-15.*Accel+18.*Rate*Rate;
        A[M::Shoulder]=-8.8*Accel+.66*SpineAccel+12.*Rate*Rate;
        A[M::Diagonal]=.46*SpineAccel+7.*Accel;
        const double Begin=FPlatformTime::Seconds();
        Sim.Solve(Dt,Load,Cut);
        SolverUS=(FPlatformTime::Seconds()-Begin)*1.e6;
    }
    void Apply(USkeletalMeshComponent* Base,USkeletalMeshComponent* FaceLayer,USkeletalMeshComponent* Hood,USkeletalMeshComponent* Sling,USkeletalMeshComponent* Mantle)
    {
        if(!Live)return;
        for(int J=0;J<ChannelCount;++J)
        {
            const FName K(SkinName(J));
            const float W=float(Face[J]);
            BaseCurves.FindChecked(K)=FaceCurves.FindChecked(K)=W;
            if(J<6)HoodCurves.FindChecked(K)=W;
        }
        for(int J=0;J<M::Count;++J)
        {
            const FName K(ModeName(J));const float W=Pin?0.f:float(Sim.Read(J));
            if(J<=M::Back||J>=M::Shoulder)BaseCurves.FindChecked(K)=W;
            if(J>=M::Twist&&J<=M::PleatR)HoodCurves.FindChecked(K)=J==M::Axial?FMath::Max(0.f,W):W;
            if(J>=M::Shoulder)TrimCurves.FindChecked(K)=W;
        }
        HoodCurves.FindChecked(TEXT("Drop"))=Pin?0.f:float(Clip(-Sim.X[M::Axial]/3.32));
        // The turned shirt edge picks up compression from the corresponding side
        // of the neck. It is part of Base in Vesper and of Mantle in the other outfits.
        BaseCurves.FindChecked(TEXT("SeatL"))=MantleCurves.FindChecked(TEXT("SeatL"))=Pin?0.f:float(Sim.Read(M::PleatL));
        BaseCurves.FindChecked(TEXT("SeatR"))=MantleCurves.FindChecked(TEXT("SeatR"))=Pin?0.f:float(Sim.Read(M::PleatR));
        auto Send=[](USkeletalMeshComponent* C,TMap<FName,float>& Weights)
        {
            if(!C||!C->IsVisible())return;
            static_cast<USkinnedMeshComponent*>(C)->UpdateFollowerComponent();
            C->ApplyAnimationCurvesToComponent(nullptr,&Weights);
            C->MarkRenderDynamicDataDirty();
        };
        Send(Base,BaseCurves);Send(FaceLayer,FaceCurves);Send(Hood,HoodCurves);Send(Sling,TrimCurves);Send(Mantle,MantleCurves);
    }
};

