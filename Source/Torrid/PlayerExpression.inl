// Curves are sampled after the pose leader has refreshed. The leader is a
// poseable body, so it has no AnimInstance that could forward facial curves.
struct FPlayerExpression
{
    TArray<uint8> Data,Reply,Signal;
    bool SiennaFace=FParse::Param(FCommandLine::Get(),TEXT("Sienna"));
    bool UmberFace=SiennaFace||FParse::Param(FCommandLine::Get(),TEXT("Umber"));
    bool LoomFace=FParse::Param(FCommandLine::Get(),TEXT("Loom"));
    bool Anatomical=false,Second=false,Third=false;
    TMap<FName,float> Curves;
    double Age=-1.,Time=0.,Jaw=0.,Blink=0.,Gaze=0.,Press=0.,Round=0.;
    bool Ready=false,Brine=PlayerEdition()==TEXT("Brine");
    void Init(USkeletalMeshComponent* Face)
    {
        if(!FFileHelper::LoadFileToArray(Data,*(FPaths::ProjectContentDir()/TEXT("Models")/(PlayerEdition()+TEXT("Bell.vis")))))return;
        if(Data.Num()<40||Data.Num()%4||Data.Num()>60000)return;
        for(const TCHAR* Key:{TEXT("LidL"),TEXT("LidR"),TEXT("LookX"),TEXT("LookNX"),TEXT("LookDown"),TEXT("BrowL"),TEXT("BrowR"),
            TEXT("Breath"),TEXT("Jaw"),TEXT("Smile"),TEXT("Wide"),TEXT("Press"),TEXT("Round")})
        {
            if(!Face->GetSkeletalMeshAsset()->FindMorphTarget(FName(Key)))return;
            Curves.Add(FName(Key),0.f);
        }
        Anatomical=Face->GetSkeletalMeshAsset()->FindMorphTarget(FName(TEXT("TongueTip")))!=nullptr;
        if(Anatomical)
        {
            for(const TCHAR* Key:{TEXT("LookXL"),TEXT("LookXR"),TEXT("LookNXL"),TEXT("LookNXR"),TEXT("LookUp"),TEXT("LookUpL"),TEXT("LookUpR"),TEXT("LookDownL"),TEXT("LookDownR"),TEXT("TongueTip"),TEXT("TongueBack"),TEXT("CheekL"),TEXT("CornerL"),TEXT("FrownL"),TEXT("NostrilL"),TEXT("KnitL"),TEXT("SneerL"),TEXT("CheekR"),TEXT("CornerR"),TEXT("FrownR"),TEXT("NostrilR"),TEXT("KnitR"),TEXT("SneerR"),TEXT("ChinRaise"),TEXT("LipBite")})
            {
                if(!Face->GetSkeletalMeshAsset()->FindMorphTarget(FName(Key)))return;
                Curves.Add(FName(Key),0.f);
            }
            if(!FFileHelper::LoadFileToArray(Reply,*(FPaths::ProjectContentDir()/TEXT("Models")/(PlayerEdition()+TEXT("Below.vis"))))
                ||Reply.Num()<40||Reply.Num()%4||Reply.Num()>60000)return;
        }
        if(Anatomical&&FParse::Param(FCommandLine::Get(),TEXT("Livery")))
        {
            if(!FFileHelper::LoadFileToArray(Signal,*(FPaths::ProjectContentDir()/TEXT("Models")/(PlayerEdition()+TEXT("Signal.vis"))))
                ||Signal.Num()<40||Signal.Num()%4||Signal.Num()>60000)return;
        }
        Ready=true;
        UE_LOG(LogTemp,Display,TEXT("BELL shapes %d frames %d"),Curves.Num(),Data.Num()/4);
    }
    void Speak(ATidePawn* P,bool Answer=false,bool Call=false)
    {
        if(!Ready||Age>=0.||(Answer&&!Anatomical))return;
        if(Call&&!Signal.Num())return;
        Third=Call;Second=Answer;
        Age=0.;
        if(P->Sound)P->Sound->Cue(FString(Third?TEXT("VO_Signal_"):Second?TEXT("VO_Below_"):TEXT("VO_Bell_"))+PlayerEdition());
        UE_LOG(LogTemp,Display,TEXT("%s %s"),Third?TEXT("LIVERY signal"):Second?TEXT("IRIS reply"):TEXT("BELL voice"),*PlayerEdition());
    }
    // The lift mechanic turns toward the bell. The surveyor counts before
    // answering. Apply the small accents in component space, on a fresh pose.
    void Accents(UPoseableMeshComponent* Body,double Dt)
    {
        if(!Ready)return;
        auto Beat=[&](double Centre,double W){return Age>=0.?FMath::Exp(-FMath::Square((Age-Centre)/W)):0.;};
        const double Turn=Third?0.:Second?(Brine?-4.2*Beat(.36,.38)+2.4*Beat(1.64,.5):4.4*Beat(.62,.37)-3.6*Beat(2.21,.41)):Brine?6.3*Beat(.55,.41)-3.5*Beat(1.46,.42): -5.4*Beat(1.26,.72)+2.9*Beat(2.54,.54);
        const double Nod=Third?0.:Second?(Brine?2.3*Beat(.64,.28)-3.3*Beat(1.91,.42):3.9*Beat(.82,.31)+2.9*Beat(2.22,.32)):Brine?3.2*Beat(.24,.18)-3.6*Beat(1.14,.26)+3.8*Beat(2.45,.34): -3.3*Beat(.67,.33)+2.5*Beat(1.79,.32)-2.6*Beat(3.18,.27);
        Accent=FMath::Lerp(Accent,FVector(Turn,Nod,1.9*Beat(Brine?2.38:1.48,.55)),1.-FMath::Exp(-17.*Dt));
        const auto& Ref=Body->GetSkinnedAsset()->GetRefSkeleton();
        auto& LocalPose=Body->BoneSpaceTransforms;
        for(int32 K=0;K<2;++K)
        {
            int32 I=Ref.FindBoneIndex(K?TEXT("head"):TEXT("neck"));
            if(I<0)continue;
            FQuat Parent=FQuat::Identity;
            for(int32 J=Ref.GetParentIndex(I);J>=0;J=Ref.GetParentIndex(J))Parent=LocalPose[J].GetRotation()*Parent;
            const double ToRad=UE_DOUBLE_PI/180.*(K?.68:.32);
            const FQuat Q=FQuat(FVector::UpVector,Accent.X*ToRad)*FQuat(FVector::ForwardVector,Accent.Y*ToRad)*FQuat(FVector::RightVector,Accent.Z*ToRad);
            LocalPose[I].SetRotation((Parent.Inverse()*Q*Parent*LocalPose[I].GetRotation()).GetNormalized());
        }
    }
    FVector Accent=FVector::ZeroVector;
    void Update(USkeletalMeshComponent* Face,double Dt,double Study)
    {
        if(!Ready)return;
        Time+=Dt;
        auto Set=[&](const TCHAR* Key,double V){Curves.FindChecked(FName(Key))=float(FMath::Clamp(V,0.,1.));};
        const bool Speaking=Age>=0.;
        const double Local=Speaking?Age:Time;
        auto Pulse=[](double T,double A,double Width){const double X=(T-A)/Width;return FMath::Exp(-X*X);};
        auto Lid=[](double T){return FMath::SmoothStep(-.082,-.017,T)*(1.-FMath::SmoothStep(.024,.128,T));};
        const double Beat=Speaking?(Third?(Brine?.49:1.01):Second?(Brine?1.04:1.25):(Brine?.92:1.17)):2.6;
        double Cycle=Speaking?Age:FMath::Fmod(Time,7.3);
        auto Close=[&](double T){return FMath::Max(Lid(T-Beat),Lid(T-(Speaking?3.015:5.78)));};
        Blink=Close(Cycle);
        const double Rest=Brine?.13:.17;
        Set(TEXT("LidL"),Rest+(1.-Rest)*Blink);Set(TEXT("LidR"),Rest+(1.-Rest)*Close(Cycle-.009));
        double Glance=.44*FMath::Tanh(5.*FMath::Sin(Local*2.07+.35))+.14*FMath::Sin(Local*5.1);
        if(Speaking)Glance*=1.-.79*FMath::SmoothStep(Beat,Beat+.17,Age);
        Gaze=FMath::Lerp(Gaze,Glance,1.-FMath::Exp(-29.*Dt));
        Set(TEXT("LookX"),Gaze*(1.-Blink));Set(TEXT("LookNX"),-Gaze*(1.-Blink));
        Set(TEXT("LookDown"),(.08+Study*.81+.43*Pulse(Local,Beat,.22))*(1.-Blink));
        const double Thought=Speaking?.52*Pulse(Age,.49,.32)+.39*Pulse(Age,Brine?2.48:2.76,.39):0.;
        Set(TEXT("BrowL"),.08+Thought+.03*FMath::Sin(Time*3.)+.21*Study);
        Set(TEXT("BrowR"),.09+.61*Thought+.025*FMath::Cos(Time*3.)+.11*Study);
        Set(TEXT("Breath"),.4+.3*FMath::Sin(Time*1.74));
        Set(TEXT("Smile"),Speaking?.17*Pulse(Age,1.2,.6):.057);
        const TArray<uint8>& Track=Third?Signal:Second?Reply:Data;
        auto Sample=[&](int I)->double
        {
            if(!Speaking)return 0.;
            const double U=Age*60.;
            const int32 J=FMath::Min(Track.Num()/4-1,FMath::FloorToInt(U));
            return FMath::Lerp(double(Track[4*J+I]),double(Track[FMath::Min(4*J+4+I,Track.Num()-4+I)]),U-J)/255.;
        };
        Jaw=Sample(0);Round=Sample(1);Press=Sample(3);
        Set(TEXT("Jaw"),Jaw);Set(TEXT("Round"),Round);Set(TEXT("Wide"),Sample(2));Set(TEXT("Press"),Press);
        if(Anatomical)
        {
            auto Point=[&](double Centre,double Width){return Speaking?Pulse(Age,Centre,Width):0.;};
            const double Strain=Third?.71*Point(Brine?.23:1.60,.32)+.47*Point(Brine?1.19:.62,.36):Second?(Brine?.72*Point(1.86,.49)+.46*Point(.39,.29):.54*Point(.61,.41)+.4*Point(2.27,.53)):
                (Brine?.43*Point(1.48,.44)+.55*Point(2.36,.36):.36*Point(.64,.41)+.56*Point(3.10,.65));
            // Look at the speaker, then the lift. Counter-rotate during the head turn.
            const double Shift=(Brine?.56:-.34)*Point(Beat-.34,.34);
            const double X=FMath::Clamp((LoomFace?-.04:-.58)+Accent.X/13.85+Shift+(LoomFace?.09:.19)*Gaze,-.86,.85);
            const double Y=(SiennaFace?-.091:LoomFace?-.028:.048)+.67*Study+.37*Point(Beat,.25)+.052*FMath::Sin(3.3*Time)-.26*Point(Second?1.69:2.38,.33);
            // Ease the convergence on long looks toward the lift. The near
            // inspection pose keeps its stronger binocular focus.
            const double Focus=UmberFace?FMath::Lerp(.058,.14,Study):.095+.045*Study;
            Set(TEXT("LookX"),0.);Set(TEXT("LookNX"),0.);Set(TEXT("LookDown"),0.);
            Set(TEXT("LookXL"),X+Focus);Set(TEXT("LookNXL"),-X-Focus);
            Set(TEXT("LookXR"),X-Focus);Set(TEXT("LookNXR"),-X+Focus);
            Set(TEXT("LookDownL"),Y);Set(TEXT("LookDownR"),Y);
            Set(TEXT("LookUpL"),-Y);Set(TEXT("LookUpR"),-Y);
            const double Soft=(SiennaFace?(Brine?.159:.181):UmberFace?(Brine?.121:.141):LoomFace?(Brine?.135:.112):(Brine?.143:.178))+.095*Strain+.13*FMath::Max(0.,Y)-.084*Thought;
            Set(TEXT("LidL"),Soft+(1.-Soft)*Blink);
            Set(TEXT("LidR"),Soft+(1.-Soft)*Close(Cycle-.009));
            const double Pull=Sample(2)*.34;
            Set(TEXT("Smile"),.022+.04*Pull);
            Set(TEXT("KnitL"),Strain*.87);Set(TEXT("KnitR"),Strain*.67);
            Set(TEXT("FrownL"),Strain*.42);Set(TEXT("FrownR"),Strain*.53);
            Set(TEXT("CornerL"),Pull);Set(TEXT("CornerR"),Pull*.73);
            Set(TEXT("CheekL"),.39*Strain+.2*Blink);Set(TEXT("CheekR"),.33*Strain+.22*Blink);
            Set(TEXT("NostrilL"),.33*Strain+.11*Jaw);Set(TEXT("NostrilR"),.28*Strain+.12*Jaw);
            Set(TEXT("SneerL"),.18*Jaw+.15*Strain);Set(TEXT("SneerR"),.12*Jaw+.07*Strain);
            Set(TEXT("ChinRaise"),.33*Press+.12*Strain);
            // Listening marks on these four Fish Audio takes. Gate the tip behind the incisors.
            auto Phone=[&](double Centre){return Point(Centre,.066);};
            const double Tip=Third?(Brine?Phone(.18)+Phone(.67)+Phone(1.13)+Phone(1.75):Phone(.45)+Phone(.63)+Phone(1.66)):Second?(Brine?Phone(.09)+Phone(.42)+Phone(1.62)+Phone(1.97):Phone(.13)+Phone(.33)+Phone(1.78)+Phone(2.26)):
                (Brine?Phone(.31)+Phone(.96)+Phone(2.78):Phone(.24)+Phone(.79)+Phone(2.39)+Phone(3.02));
            const double Back=Third?(Brine?Phone(1.39):Phone(.05)+Phone(1.43)+Phone(2.16)):Second?(Brine?Phone(.27)+Phone(.55):Phone(.47)+Phone(.72)+Phone(1.97)):
                (Brine?Phone(2.56):Phone(2.21));
            Set(TEXT("TongueTip"),Tip*FMath::SmoothStep(.16,.47,Jaw));
            Set(TEXT("TongueBack"),Back*FMath::SmoothStep(.14,.39,Jaw));
            Set(TEXT("LipBite"),(Second||Third)?0.:.68*Phone(Brine?1.13:2.47));
        }
        if(Face->IsVisible())
        {
            static_cast<USkinnedMeshComponent*>(Face)->UpdateFollowerComponent();
            Face->ApplyAnimationCurvesToComponent(nullptr,&Curves);
            Face->MarkRenderDynamicDataDirty();
        }
        if(Speaking){Age+=Dt;if(Age*60.>=Track.Num()/4)Age=-1.;}
    }
};
