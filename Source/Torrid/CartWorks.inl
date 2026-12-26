    // The ice porter's thaw cart (ThawCart.h): the rigged model hangs on the plain cart of Porter.inl and is posed by the physics.
    // Porter.inl still decides where the cart is and when; this reads how it moved and never moves it. Without the
    // imported model, or with -PlainCart, the cart DrawCart draws stays as it is.
    const bool WantsThaw=!FParse::Param(FCommandLine::Get(),TEXT("PlainCart"));
    TStrongObjectPtr<USkeletalMesh> ThawMesh;
    TWeakObjectPtr<USkeletalMeshComponent> ThawRig;
    TWeakObjectPtr<UThawCartAnim> ThawAnim;
    FThawCart Thaw;
    bool ThawFailed=false;
    double ThawAt=0.;
    V ThawWas=V::ZeroVector;
    // The street along her haul as it is drawn (HaulGround.h): every triangle of every mesh of the near blocks that lies on or
    // just over the road's grade there. Read once, a share each frame, and kept for her next rounds; again only when a block
    // there has been drawn anew, and never while she is on her way over it.
    static constexpr double HaulX0=-29.5,HaulX1=1.5,HaulY0=-1.4,HaulY1=4.6;
    static constexpr int HaulShare=60000;                          // a frame: one for a triangle, one for six cells it covers
    struct FHaulPart{TWeakObjectPtr<UProceduralMeshComponent> Mesh;V Site;int Section;};
    TSharedPtr<const FHaulGround,ESPMode::ThreadSafe> HaulStreet;
    TSharedPtr<FHaulGround,ESPMode::ThreadSafe> HaulLaying;
    TArray<FHaulPart> HaulParts;
    TWeakObjectPtr<UPrimitiveComponent> HaulOf;
    uint64 HaulSign=0;
    double HaulLooked=0.;
    int HaulPart=0,HaulTri=0,HaulFrames=0,HaulRead=0,HaulKept=0;
    double HaulSpent=0.,HaulWorst=0.;
    double HaulGrade(double X,double Y)const{return Height(PorterCentre+PorterAxis*X+Left(PorterAxis)*Y)-Height(PorterCentre);}
    double HaulFloor(double X,double Y)const{return PorterFloor(PorterCentre+PorterAxis*X+Left(PorterAxis)*Y)-Height(PorterCentre);}
    // The sections of the near blocks' meshes that reach into the lane, and a number that changes with them.
    uint64 HaulSections(TArray<FHaulPart>& Parts)const
    {
        uint64 Sign=1469598103934665603ull;
        for(const auto& Pair:Blocks)
        {
            const FBrick& B=Pair.Value;
            if(!B.Mesh)continue;
            // Where the lane is in the block's own frame, cm.
            FBox Lane(ForceInit);
            for(const double X:{HaulX0,HaulX1})for(const double Y:{HaulY0,HaulY1})
            {
                const V Q=PorterCentre+PorterAxis*X+Left(PorterAxis)*Y;
                Lane+=Z(Q-B.Site,Height(Q))*100.;
            }
            Lane=Lane.ExpandBy(Z(0.,0.,60.));
            auto Take=[&](UProceduralMeshComponent* M)
            {
                if(!M)return;
                for(int S=0;S<M->GetNumSections();++S)
                {
                    const FProcMeshSection* Section=M->GetProcMeshSection(S);
                    if(!Section || !Section->SectionLocalBox.Intersect(Lane))continue;
                    Parts.Add({M,B.Site,S});
                    for(const uint64 N:{uint64(M->GetUniqueID()),uint64(S),uint64(Section->ProcIndexBuffer.Num())})Sign=(Sign^N)*1099511628211ull;
                }
            };
            Take(B.Mesh);
            for(auto* Piece:B.Pieces)if(Piece!=B.Mesh)Take(Piece);
        }
        return Sign;
    }
    void LayHaul()
    {
        if(!PorterStand)return;
        const double From=FPlatformTime::Seconds();
        const bool Other=HaulOf.Get()!=PorterStand;
        // Blocks further along may be drawn after hers, or anew. She is near the far end of it then, or has let go of the bar.
        if(!HaulLaying && (Other || (From-HaulLooked>1. && (PorterStage!=0 || PorterPose.X<-19.))))
        {
            HaulLooked=From;
            TArray<FHaulPart> Parts;
            const uint64 Sign=HaulSections(Parts);
            if(!Other && Sign==HaulSign)return;
            if(Other)HaulStreet.Reset();
            HaulOf=PorterStand;HaulSign=Sign;HaulParts=MoveTemp(Parts);
            HaulPart=HaulTri=HaulFrames=HaulRead=HaulKept=0;HaulSpent=HaulWorst=0.;
            HaulLaying=MakeShared<FHaulGround,ESPMode::ThreadSafe>();
            HaulLaying->Lay(HaulX0,HaulX1,HaulY0,HaulY1);
            return;
        }
        if(Other){HaulLaying.Reset();return;}
        if(!HaulLaying)return;
        ++HaulFrames;
        const double Zero=Height(PorterCentre);
        // Once everything is read the last frames make the ground of it, a third each.
        const bool Whole=HaulPart>=HaulParts.Num() && HaulLaying->Some([this](double X,double Y){return HaulGrade(X,Y);},[this](double X,double Y){return HaulFloor(X,Y);},52);
        for(int Share=HaulShare;Share>0 && HaulPart<HaulParts.Num();)
        {
            const FHaulPart& Part=HaulParts[HaulPart];
            auto* M=Part.Mesh.Get();
            const FProcMeshSection* Section=M?M->GetProcMeshSection(Part.Section):nullptr;
            const int Tris=Section?Section->ProcIndexBuffer.Num()/3:0;
            --Share;
            for(;HaulTri<Tris && Share>0;++HaulTri)
            {
                --Share;
                double P[3][3],Lo[2]={1.e9,1.e9},Hi[2]={-1.e9,-1.e9};
                for(int K=0;K<3;++K)
                {
                    const Z& At=Section->ProcVertexBuffer[Section->ProcIndexBuffer[HaulTri*3+K]].Position;
                    const V D=Part.Site+V(At.X,At.Y)*.01-PorterCentre;
                    P[K][0]=Dot(D,PorterAxis);P[K][1]=Dot(D,Left(PorterAxis));P[K][2]=At.Z*.01-Zero;
                    for(int A=0;A<2;++A){Lo[A]=FMath::Min(Lo[A],P[K][A]);Hi[A]=FMath::Max(Hi[A],P[K][A]);}
                }
                if(Hi[0]<HaulX0 || Lo[0]>HaulX1 || Hi[1]<HaulY0 || Lo[1]>HaulY1)continue;
                // Only what she and the wheels stand on: not what stands on the street or hangs over it.
                bool On=true;
                for(const auto& Q:P){const double Above=Q[2]-HaulGrade(Q[0],Q[1]);On&=Above>-.08 && Above<.2;}
                if(On){Share-=HaulLaying->Add(P[0],P[1],P[2])/6;++HaulKept;}
            }
            if(HaulTri>=Tris){++HaulPart;HaulRead+=Tris;HaulTri=0;}
        }
        const double Took=(FPlatformTime::Seconds()-From)*1000.;
        HaulSpent+=Took;HaulWorst=FMath::Max(HaulWorst,Took);
        if(!Whole)return;
        HaulStreet=HaulLaying;HaulLaying.Reset();HaulParts.Reset();
        UE_LOG(LogTemp,Display,TEXT("CART street read: %d triangles, %d on her way, %.1f%% of it seen, %.2f ms over %d frames, at most %.2f ms in one"),HaulRead,HaulKept,HaulStreet->Share()*100.,HaulSpent,HaulFrames,HaulWorst);
    }
    FThawCart::FPlace ThawPlace()const
    {
        FThawCart::FPlace At;
        At.X=CartAt.X;At.Y=CartAt.Y;At.Yaw=FMath::DegreesToRadians(CartYaw);At.Floor=HaulFloor(CartAt.X,CartAt.Y);
        return At;
    }
    // Her model has nothing between her boots and her skirt, which shows when a foot is behind her. A dark stocking on each
    // shin, seen only then: in front of her it would come through the skirt.
    TWeakObjectPtr<UProceduralMeshComponent> Stocking[2];
    void DressPorter(bool Dressed)
    {
        static const FName Shin[]={TEXT("shin_L"),TEXT("shin_R")},Foot[]={TEXT("foot_L"),TEXT("foot_R")},Hips(TEXT("pelvis"));
        auto* C=Porter.Get();
        for(int S=0;S<2;++S)
        {
            if(Stocking[S].IsValid() && (!C || Stocking[S]->GetAttachParent()!=C)){Stocking[S]->DestroyComponent();Stocking[S]=nullptr;}
            if(!C || !Dressed || !C->DoesSocketExist(Shin[S]) || !C->DoesSocketExist(Foot[S]))continue;
            const FTransform Knee=C->GetSocketTransform(Shin[S],RTS_Component);
            const Z Ankle=C->GetSocketTransform(Foot[S],RTS_Component).GetTranslation();
            if(!Stocking[S].IsValid())
            {
                auto* Made=PorterPiece([](FPen& P)
                {
                    FKerbDetail D(P,11);
                    static constexpr double Leg[][2]={{-.10,.046},{0.,.052},{.06,.054},{.12,.056},{.18,.050},{.24,.042},{.29,.037},{.34,.037}};
                    for(int K=0;K+1<int(UE_ARRAY_COUNT(Leg));++K)D.Spun({0.,0.,-Leg[K][0]},{0.,0.,-Leg[K+1][0]},Leg[K][1],Leg[K+1][1],0x211d1d,5);
                },C);
                const FTransform Stands(FQuat::FindBetweenNormals(Z(0.,0.,-1.),(Ankle-Knee.GetTranslation()).GetSafeNormal()),Knee.GetTranslation());
                Made->AttachToComponent(C,FAttachmentTransformRules::KeepRelativeTransform,Shin[S]);
                Made->SetRelativeTransform(Stands.GetRelativeTransform(Knee));
                Stocking[S]=Made;
            }
            // She looks along the component's +Y.
            Stocking[S]->SetVisibility(PorterStage>=0 && C->IsVisible() && Ankle.Y<C->GetSocketTransform(Hips,RTS_Component).GetTranslation().Y-6.);
        }
    }
    // How near the cart and she come to the player and the residents where they are DRAWN: a kerb holds them up to a third of a
    // metre behind their places in the schedule, which is what PorterOverlaps and the block test's body= and cart= go by. The same
    // limits: .22 m round the cart, .45 m round her. Logged once a round.
    // Residents walk near and through the plain cart too (PorterBrushes, residents= in the block test). So each of them is
    // measured twice in the same frame, against what is drawn and against the schedule: what differs is this cart's doing.
    double DrawnCart=1.e9,DrawnHer=1.e9,DrawnBehind=0.,DrawnAhead=0.,DrawnCartOther=1.e9,DrawnHerOther=1.e9;
    int DrawnTouch=0,DrawnBrush=0,DrawnPlan=0,DrawnNew=0,DrawnSpared=0;
    TMap<int,int> DrawnInto;    // residents who stood in the cart: 1 as drawn, 2 by the schedule, 3 both
    TMap<int,int> DrawnIntoNew;    // and for how many frames only as drawn
    bool DrawnOpen=false;
    void DrawnReport()
    {
        if(!DrawnOpen)return;
        DrawnOpen=false;
        auto Num=[](double D){return D>=1.e8?FString(TEXT("none")):FString::Printf(TEXT("%.3f"),D);};
        int Into[4]={};
        for(const auto& Who:DrawnInto)++Into[Who.Value&3];
        int IntoNew=0,IntoWorst=0;
        for(const auto& Who:DrawnIntoNew){IntoNew+=Who.Value;IntoWorst=FMath::Max(IntoWorst,Who.Value);}
        UE_LOG(LogTemp,Display,TEXT("CART drawn cart=%s her=%s overlaps=%d residents cart=%s her=%s near=%d scheduled=%d new=%d spared=%d inside only drawn=%d only scheduled=%d both=%d insidenew=%d worst=%d behind=%.3f ahead=%.3f work %.0f J hardest %.0f N spring lifted %.0f J held %.0f J has %.0f J"),
            *Num(DrawnCart),*Num(DrawnHer),DrawnTouch,*Num(DrawnCartOther),*Num(DrawnHerOther),DrawnBrush,DrawnPlan,DrawnNew,DrawnSpared,Into[1],Into[2],Into[3],IntoNew,IntoWorst,DrawnBehind,DrawnAhead,Thaw.HerWork,Thaw.HardestPull,Thaw.Lifted,Thaw.Lowered,Thaw.Wound);
        DrawnCart=DrawnHer=DrawnCartOther=DrawnHerOther=1.e9;DrawnBehind=DrawnAhead=0.;
        DrawnTouch=DrawnBrush=DrawnPlan=DrawnNew=DrawnSpared=0;DrawnInto.Reset();DrawnIntoNew.Reset();
    }
    void DrawnMeasure()
    {
        const FSpindle* Stall=MothPitch();
        if(!Stall)return;
        DrawnOpen=true;
        const V Ahead=V(0.,-1.).GetRotated(CartYaw);
        const V CartIs=CartAt+Ahead*Thaw.Cart;
        const double YawIs=CartYaw+FMath::RadiansToDegrees(-Thaw.Yaw);    // the model is the cart's frame seen in a mirror
        const bool Pulls=PorterStage==0 && Porter.IsValid();
        const V Her(PorterPose.X+(Pulls?Thaw.Mara:0.),PorterPose.Y);
        DrawnBehind=FMath::Max3(DrawnBehind,-Thaw.Cart,Pulls?-Thaw.Mara:0.);
        DrawnAhead=FMath::Max3(DrawnAhead,Thaw.Cart,Pulls?Thaw.Mara:0.);
        const V HerPlan(PorterPose.X,PorterPose.Y);
        struct FSpace{double Cart,Her;bool Near()const{return Cart<.22 || Her<.45;}};
        auto Drawn=[&](const V& L){return FSpace{CartGap(L,CartIs.X,CartIs.Y,YawIs),Pulls?(L-Her).Size():1.e9};};
        auto Planned=[&](const V& L){return FSpace{CartGap(L,CartAt.X,CartAt.Y,CartYaw),Pulls?(L-HerPlan).Size():1.e9};};
        // Said at once the first time in a round, so that a run that ends before the round does shows it too.
        auto Say=[&](const TCHAR* Whom,const FSpace& Is,const FSpace& Plan)
        {
            auto Num=[](double D){return D>=1.e8?FString(TEXT("none")):FString::Printf(TEXT("%.3f"),D);};
            UE_LOG(LogTemp,Display,TEXT("CART drawn too near a %s: cart %.3f her %s, scheduled cart %.3f her %s, at %.2f %.2f stage %d behind %.3f"),
                Whom,Is.Cart,*Num(Is.Her),Plan.Cart,*Num(Plan.Her),PorterPose.X,PorterPose.Y,PorterStage,-Thaw.Cart);
        };
        {
            const V L=PorterLocal(*Stall,Here);
            const FSpace Is=Drawn(L);
            DrawnCart=FMath::Min(DrawnCart,Is.Cart);DrawnHer=FMath::Min(DrawnHer,Is.Her);
            if(Is.Near() && !DrawnTouch++)Say(TEXT("player"),Is,Planned(L));
        }
        for(int I=0;I<Pawn->StreetPeople.Num();++I)
        {
            if(!PorterResident(I))continue;
            const V L=PorterLocal(*Stall,PorterResidentAt(I));
            const FSpace Is=Drawn(L),Plan=Planned(L);
            DrawnCartOther=FMath::Min(DrawnCartOther,Is.Cart);DrawnHerOther=FMath::Min(DrawnHerOther,Is.Her);
            DrawnBrush+=int(Is.Near());DrawnPlan+=int(Plan.Near());
            if(Is.Cart<=0. || Plan.Cart<=0.)DrawnInto.FindOrAdd(I,0)|=int(Is.Cart<=0.)|int(Plan.Cart<=0.)*2;
            if(Is.Cart<=0. && Plan.Cart>0.)++DrawnIntoNew.FindOrAdd(I,0);
            DrawnSpared+=int(Plan.Near() && !Is.Near());
            if(Is.Near() && !Plan.Near() && !DrawnNew++)Say(TEXT("resident"),Is,Plan);
        }
    }
    bool HangThaw()
    {
        if(!ThawMesh.IsValid())
        {
            if(!FPackageName::DoesPackageExist(TEXT("/StoryMotion/ThawCart/SK_ThawCart")))
            {
                UE_LOG(LogTemp,Warning,TEXT("CART the thaw cart is not in this checkout: the plain cart stays (Tools/ImportThawCart.ps1)"));
                return false;
            }
            ThawMesh.Reset(LoadObject<USkeletalMesh>(nullptr,TEXT("/StoryMotion/ThawCart/SK_ThawCart.SK_ThawCart")));
        }
        auto* Rig=ThawMesh.IsValid()?NewObject<USkeletalMeshComponent>(Pawn):nullptr;
        if(!Rig)
        {
            UE_LOG(LogTemp,Error,TEXT("CART the thaw cart cannot be loaded: the plain cart stays"));
            return false;
        }
        Rig->SetupAttachment(Cart);
        Rig->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Rig->SetCanEverAffectNavigation(false);
        Rig->SetSkeletalMesh(ThawMesh.Get());
        Rig->SetCastShadow(true);
        Rig->SetCullDistance(4200.f);
        Rig->RegisterComponent();
        Rig->SetAnimInstanceClass(UThawCartAnim::StaticClass());
        ThawAnim=Cast<UThawCartAnim>(Rig->GetAnimInstance());
        if(!ThawAnim.IsValid() || !ThawAnim->Bind(ThawMesh.Get()))
        {
            UE_LOG(LogTemp,Error,TEXT("CART the thaw cart's joints are not where the code expects them: the plain cart stays"));
            Rig->DestroyComponent();
            return false;
        }
        Rig->SetRelativeRotation(FRotator(0.,ThawAnim->Yaw(),0.));    // the bar where DrawCart has it
        ThawRig=Rig;
        Thaw=FThawCart();
        Thaw.Put(HaulStreet.Get(),ThawPlace(),PorterStage==0?PorterSpeed:0.);
        ThawWas=CartAt;ThawAt=StoryNow();
        ThawAnim->Show(Thaw);
        // Posed after this has said how, not a picture later.
        Rig->AddTickPrerequisiteActor(Pawn);
        Cart->ClearAllMeshSections();
        UE_LOG(LogTemp,Display,TEXT("CART thaw cart hung"));
        return true;
    }
    // After TendPorter, which may have moved, hidden, replaced or taken away the cart this frame.
    void TendCart()
    {
        if(WantsThaw && !ThawFailed)LayHaul();
        if(ThawRig.IsValid() && (!Cart || ThawRig->GetAttachParent()!=Cart)){DrawnReport();ThawRig->DestroyComponent();ThawRig=nullptr;}
        if(PorterGone)DrawnReport();
        if(Cart && WantsThaw && !ThawFailed && !ThawRig.IsValid() && !HangThaw())ThawFailed=true;
        MoveCart();
        LeadPorter();
    }
    // Whether her schedule may stop in a moment (HaulWatch.h): for the player, a vendor or a resident who will be in her way, or at
    // the end of her haul. TendPorter has tried this frame's move already; this only looks, with the same limits, further on.
    FHaulWatch::FWho HaulEyes[VeyResidents+1];    // the residents, and last the player
    bool HaulSoonStops(double Dt)
    {
        constexpr auto Same=[](double A,double B){return A-B<1.e-9 && B-A<1.e-9;};
        static_assert(Same(FHaulWatch::Pad,PorterPad) && Same(FHaulWatch::Side,CartSide) && Same(FHaulWatch::Front,-CartHandles-1.25) && Same(FHaulWatch::Tail,CartTail+1.25),"she looks for what the hold looks for");
        const FSpindle* Stall=MothPitch();
        if(!Stall)return false;
        bool Soon=PorterWaiting || PorterPose.X+PorterSpeed*FHaulWatch::Early>=CartX;
        auto Heed=[&](FHaulWatch::FWho& Who,const V& At)
        {
            const V L=PorterLocal(*Stall,At);
            Who.See(L.X,L.Y,Dt);
            Soon|=FHaulWatch::Soon(L.X-PorterPose.X,L.Y-PorterPose.Y,Who.Vx,Who.Vy,PorterSpeed);
        };
        Heed(HaulEyes[VeyResidents],Here);
        for(int I=0;I<Pawn->StreetPeople.Num() && I<VeyResidents;++I)
        {
            if(PorterResident(I))Heed(HaulEyes[I],PorterResidentAt(I));
            else HaulEyes[I].Seen=false;
        }
        for(const auto& Who:Vendors)
        {
            const V L=PorterLocal(*Stall,Who.Foot);
            Soon|=FHaulWatch::Soon(L.X-PorterPose.X,L.Y-PorterPose.Y,0.,0.,PorterSpeed,false);
        }
        return Soon;
    }
    void MoveCart()
    {
        if(!Cart || !ThawRig.IsValid())return;
        const double Now=StoryNow(),Dt=Now-ThawAt;
        ThawRig->SetVisibility(CartShown);
        if(Dt<=0.)return;
        // How far it went along itself, towards the bar. A jump is a new place, not a movement.
        const V Went=CartAt-ThawWas;
        const bool Jumped=Went.Size()>.5 || !CartShown;
        const double Go=Jumped?0.:Dot(Went,V(0.,-1.).GetRotated(CartYaw))/Dt;
        ThawAt=Now;ThawWas=CartAt;
        // She has lifted her block out once she lets go of the bar; until then it is the one the hidden ice stands for.
        const bool Held=PorterStage==0 || (GMarketPhase==MarketMorning && !PorterGone && PorterStage<0);
        Thaw.Ice[3].Here=Held;
        if(Jumped)Thaw.Put(HaulStreet.Get(),ThawPlace());
        if(!CartShown)return;
        Thaw.Wary=PorterStage==0 && HaulSoonStops(Dt);
        Thaw.Tick(Dt,Go,!Held,HaulStreet.Get(),ThawPlace());
        ThawAnim->Show(Thaw);
        ThawRig->SetMorphTarget(TEXT("run_a"),float(Thaw.RunA()));
        ThawRig->SetMorphTarget(TEXT("run_b"),float(Thaw.RunB()));
        if(!PorterGone)DrawnMeasure();
    }
    // Where she really is, what is under her feet, and the bar in her hands, for her pose (StoryAnim.h, HaulBody.h).
    TWeakObjectPtr<USkeletalMeshComponent> PorterLed;
    double PorterLedAt=0.;
    void LeadPorter()
    {
        const double Lapse=FMath::Clamp(StoryNow()-PorterLedAt,0.,.1);
        PorterLedAt=StoryNow();
        auto* Anim=PorterAnim.Get();
        const bool Leads=PorterHuman && Porter.IsValid() && Anim && ThawRig.IsValid() && PorterStage>=0;
        DressPorter(Leads);
        if(!Anim)return;
        auto& Street=Anim->Street;
        Street.On=Leads;
        if(!Leads)return;
        if(PorterLed.Get()!=Porter.Get()){PorterLed=Porter;Porter->AddTickPrerequisiteActor(Pawn);}
        Street.Ground=HaulStreet;
        FHaulBody::FStreet& Now=Street.Now;
        Now.X=PorterPose.X;Now.Y=PorterPose.Y;Now.Floor=HaulFloor(PorterPose.X,PorterPose.Y);
        const bool Pulls=PorterStage==0;
        Now.Holds=Pulls?1.:0.;
        if(Pulls)FHaulBody::Take(Now,Thaw,HaulFloor(CartAt.X,CartAt.Y));
        else {Now.Ahead*=FMath::Exp(-4.*Lapse);Now.Pull=0.;}
    }
