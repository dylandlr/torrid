    // The ice porter. Each morning she walks the hand cart in along the vendor
    // walk from the western end of the row, parks it at the row end, carries
    // a block to Orso's counter, shares a beat with him, and goes back the way
    // she came. Midday the cart stands parked; evening it is gone. She wears
    // Mara's street rig with its own walk and gesture; her name comes from the
    // register and not from any sign. Her tally is the fifth readable item.
    TWeakObjectPtr<USkeletalMeshComponent> Porter;
    UProceduralMeshComponent *Cart=nullptr,*IceCarried=nullptr,*IceLanded=nullptr;
    UPrimitiveComponent* PorterStand=nullptr;
    FTransform PorterFrame;
    double PorterStart=0.,PorterSpeed=.56,PorterLast=0.,PorterHeld=0.,PorterWaitSince=0.;
    int PorterOverlaps=0,PorterBrushes=0,PorterWaits=0;
    bool PorterWaiting=false,PorterParked=false,PorterGone=false;
    V PorterAt=V::ZeroVector;
    // Anyone within reach ahead of her in her own lane: the player, a resident on the street, or a vendor at a
    // counter. Only the corridor 0.6 m either side of her line counts, so a vendor behind a counter beside the walk
    // (Orso stands 0.93 m off the counter line she walks to, and is not in Vendors) never holds her.
    bool PorterBlocked(const V& At,const V& Forward)const
    {
        const V Lane=Forward.GetSafeNormal();
        auto Ahead=[&](const V& Who,double Reach){const V D=Who-At;const double Along=Dot(D,Lane);return Along>0. && Along<Reach && FMath::Abs(Dot(D,Left(Lane)))<.6;};
        if(Ahead(Here,1.1))return true;
        for(int I=0;I<Pawn->StreetPeople.Num();++I)
            if(PorterResident(I) && Ahead(PorterResidentAt(I),1.0))return true;
        for(const auto& Vendor:Vendors)if(Ahead(Vendor.Foot,.9))return true;
        return false;
    }
    // A resident on the street in pitch-local metres. StreetPeople is world space, which carries the borough Anchor
    // (like every walker's Pose.Base). A hidden resident (StepPhase -1) keeps a stale position, so it never counts.
    bool PorterResident(int I)const{return Pawn->StepPhase.IsValidIndex(I) && Pawn->StepPhase[I]>=0.f;}
    V PorterResidentAt(int I)const{return V(Pawn->StreetPeople[I]-Anchor)*.01+Shift;}
    int PorterStage=-1,PorterPhase=-1;
    bool PorterBeat=false,PorterFailed=false;
    FString PorterName;
    UAnimSequence *PorterWalk=nullptr,*PorterGesture=nullptr;
    static constexpr double CartX=-3.3,CartY=.45,WalkY=2.47,FarX=-27.;
    FString PorterRegisterName()const
    {
        const int Page=Key(-12,4,977)%65536;
        return FString::Printf(TEXT("%s %s%s"),RegisterNames::Given[Page%64],RegisterNames::Roots[(Page/64)%32],RegisterNames::Ends[Page/2048]);
    }
    // Pitch-local metres to a block-relative transform, like the brine helper.
    FTransform PorterPlace(double X,double Y,double Yaw,double H=0.)const
    {
        return FTransform(FRotator(0,Yaw,0),Z(X,Y,H)*100.)*PorterFrame;
    }
    void RetirePorter()
    {
        for(auto* Piece:{&Cart,&IceCarried,&IceLanded})if(*Piece){(*Piece)->DestroyComponent();*Piece=nullptr;}
        if(Porter.IsValid())Porter->DestroyComponent();
        StopExchange();ExchangeStart=0.;
        Porter=nullptr;PorterStand=nullptr;PorterStage=-1;PorterBeat=false;PorterWaiting=false;PorterParked=false;PorterGone=false;
    }
    UProceduralMeshComponent* PorterPiece(TFunctionRef<void(FPen&)> Draw,UPrimitiveComponent* Parent)
    {
        FBrick Blank;FPen Pen(Blank);
        Draw(Pen);
        Pen.Finish(Pawn,V::ZeroVector);
        auto* Piece=Blank.Mesh;
        Piece->AttachToComponent(Parent,FAttachmentTransformRules::SnapToTargetIncludingScale);
        Piece->SetCullDistance(4200.f);
        return Piece;
    }
    static void DrawCart(FPen& P)
    {
        constexpr uint32 Oak=0x663822,Coal=0x242837,Brass=0xbd8540,Sack=0xa08a63,Ice=0xd6e6e9;
        FKerbDetail D(P,11);
        P.Box(0,0,.62,.72,1.5,.08,Oak,4);
        for(double S:{-1.,1.})P.Box(S*.34,0,.78,.05,1.5,.24,0x714d39,4);
        P.Box(0,.75,.78,.72,.05,.24,0x714d39,4);
        for(double S:{-1.,1.})
        {
            D.Spun({S*.43,-.35,.36},{S*.38,-.35,.36},.36,.36,Coal,7);
            D.Spun({S*.44,-.35,.36},{S*.37,-.35,.36},.07,.07,Brass,1);
            P.Beam({S*.3,-.75,.74},{S*.3,-1.5,.98},.03,Oak);
            P.Beam({S*.3,.7,.17},{S*.3,.7,.6},.04,Coal);
        }
        P.Beam({-.43,-.35,.36},{.43,-.35,.36},.03,Coal);
        P.Beam({-.3,-1.5,.98},{.3,-1.5,.98},.03,Oak);
        P.Box(-.1,.25,.74,.3,.42,.16,Sack,5);
        P.Box(.16,-.1,.69,.22,.2,.06,Ice,7);
    }
    static void DrawIce(FPen& P,double Size)
    {
        P.Box(0,0,Size*.5,Size*1.3,Size,Size,0xd6e6e9,7);
        P.Box(0,0,Size*.5,Size*1.34,Size*.2,Size*1.04,0x8a6a3e,5);
    }
    void SeatPorter()
    {
        if(EmptyFair || PorterFailed)return;
        const auto* B=Blocks.Find({-12,4});
        const FSpindle* Stall=MothPitch();
        if(!Stall || !B || !B->Mesh){if(Porter.IsValid() || PorterStand)RetirePorter();return;}
        if(PorterStand==B->Mesh && PorterPhase==GMarketPhase)return;
        RetirePorter();
        PorterPhase=GMarketPhase;PorterStand=B->Mesh;
        PorterFrame=FTransform(FRotator(0,Z(Stall->Axis,0).Rotation().Yaw,0),Z(Stall->Centre-B->Site,Height(Stall->Centre))*100.);
        PorterName=PorterRegisterName();
        if(GMarketPhase==MarketEvening)return;
        // The cart: parked at the row end at midday, walked in each morning.
        Cart=PorterPiece([](FPen& P){DrawCart(P);},B->Mesh);
        const bool Morning=GMarketPhase==MarketMorning;
        Cart->SetRelativeTransform(PorterPlace(Morning?FarX-1.25:CartX,Morning?WalkY:CartY,Morning?90.:0.));
        if(!Morning){ParkCart();return;}
        auto* Body=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/SK_EX_Mara.SK_EX_Mara"));
        PorterWalk=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/A_EX_Mara_hurry.A_EX_Mara_hurry"));
        PorterGesture=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/A_EX_Mara_indicate.A_EX_Mara_indicate"));
        if(!Body || !PorterWalk || !PorterGesture || Body->GetSkeleton()!=PorterWalk->GetSkeleton() || Body->GetSkeleton()!=PorterGesture->GetSkeleton())
        {
            PorterFailed=true;
            UE_LOG(LogTemp,Error,TEXT("MOTH porter failed binding"));
            return;
        }
        // Mara's hurry covers 1.0028 m a cycle in the gait register.
        PorterSpeed=1.0028/FMath::Max(.3,double(PorterWalk->GetPlayLength()));
        auto* C=NewObject<USkeletalMeshComponent>(Pawn);
        C->SetupAttachment(B->Mesh);
        C->SetRelativeTransform(PorterPlace(FarX,WalkY,0.));
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCanEverAffectNavigation(false);
        C->SetSkeletalMesh(Body);
        C->SetCastShadow(true);
        C->RegisterComponent();
        C->StreamingDistanceMultiplier=.5f;
        C->PlayAnimation(PorterWalk,true);
        Porter=C;
        IceCarried=PorterPiece([](FPen& P){DrawIce(P,.26);},C);
        IceCarried->SetRelativeTransform(FTransform(FRotator(0,0,0),Z(0,34.,96.)));
        PorterStart=FPlatformTime::Seconds();PorterLast=PorterStart;PorterStage=0;
        PorterHeld=0.;PorterWaits=0;PorterOverlaps=0;PorterBrushes=0;PorterAt=Stall->Centre+Stall->Axis*FarX+Left(Stall->Axis)*WalkY;
        // Every walk position she will use, checked against the same rule as the residents.
        int Samples=0,Clear=0;
        auto Check=[&](double X,double Y)
        {
            ++Samples;
            if(Allowed(Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y,false))++Clear;
            else UE_LOG(LogTemp,Display,TEXT("MOTH porter blocked at %.2f %.2f"),X,Y);
        };
        for(double X=FarX;X<=CartX;X+=.5)Check(X,WalkY);
        for(double X=CartX;X<=-1.35;X+=.25)Check(X,1.95);
        UE_LOG(LogTemp,Display,TEXT("MOTH porter %s speed %.2f path %d samples clear %d"),*PorterName,PorterSpeed,Samples,Clear);
    }
    // The parked cart's footprint, padded like every other solid.
    FObstacle CartBox(const FSpindle& Stall)const
    {
        return {Stall.Centre+Stall.Axis*CartX+Left(Stall.Axis)*CartY,Stall.Axis,V(.95*.5+.22,1.75*.5+.22)};
    }
    // Never parked onto the player: while they stand in its footprint the cart stays passable and the
    // parking is tried again each frame (TendPorter), also after she has left, so it can never shut them in.
    void ParkCart()
    {
        if(!Cart || PorterParked)return;
        auto* B=Blocks.Find({-12,4});
        const FSpindle* Stall=MothPitch();
        if(Stall && CartBox(*Stall).Contains(Here))return;
        Cart->SetRelativeTransform(PorterPlace(CartX,CartY,0.));
        if(B && Stall)B->Solid.Add(CartBox(*Stall));
        PorterParked=true;
    }
    void Walking(bool On)
    {
        if(!Porter.IsValid() || Porter->GetAnimationMode()!=EAnimationMode::AnimationSingleNode)return;
        auto* Want=On?PorterWalk:PorterGesture;
        if(Porter->AnimationData.AnimToPlay!=Want){Porter->PlayAnimation(Want,true);}
    }
    void TendPorter()
    {
        SeatPorter();
        if(Cart && !PorterParked && (GMarketPhase==MarketMidday || PorterStage>=1 || PorterGone))ParkCart();
        if(!Porter.IsValid() || PorterStage<0)return;
        const FSpindle* Stall=MothPitch();
        const double Now=FPlatformTime::Seconds(),Dt=FMath::Min(Now-PorterLast,.25);
        const double Haul=(CartX-FarX)/PorterSpeed;        // walk in with the cart
        // The counter at -1.35 is east of the cart, so the distance is the magnitude of the gap.
        const double Carry=FMath::Abs(CartX+1.35)/PorterSpeed*1.2;   // from the cart to the counter
        const double Beat=ExchangeBeat();
        const double Stages[]={Haul,Haul+1.5,Haul+1.5+Carry,Haul+1.5+Carry+Beat,Haul+1.5+Carry+Beat+Carry,Haul+1.5+Carry+Beat+Carry+Haul};
        // She holds while someone stands in her lane on a walking stage, and before parking while the player
        // stands where the cart goes. Her clock pauses for the hold, so her positions stay the schedule's, later.
        // After 3 s with the player in the cart's footprint she leaves the cart unparked (ParkCart tries again).
        const bool Afoot=PorterStage==0 || PorterStage==2 || PorterStage==4 || PorterStage==5;
        const bool Blocked=Stall && Afoot && PorterBlocked(PorterAt,PorterStage<4?Stall->Axis:-Stall->Axis);
        const bool Parking=Stall && PorterStage==0 && Now-PorterStart-PorterHeld>=Stages[0] && CartBox(*Stall).Contains(Here)
            && !(PorterWaiting && Now-PorterWaitSince>3.);
        const bool Waiting=Blocked || Parking;
        if(Waiting){if(!PorterWaiting){++PorterWaits;PorterWaitSince=Now;}PorterHeld+=Now-PorterLast;}
        else if(PorterWaiting)UE_LOG(LogTemp,Display,TEXT("MOTH porter waits %d held %.1f s"),PorterWaits,PorterHeld);
        PorterWaiting=Waiting;
        PorterLast=Now;
        const double T=Now-PorterStart-PorterHeld;
        int Stage=0;
        while(Stage<6 && T>=Stages[Stage])++Stage;
        double X=FarX,Y=WalkY,Yaw=0.;
        bool Pulling=false,Carrying=true;
        if(Stage==0){X=FMath::Lerp(FarX,CartX,T/Haul);Pulling=true;Walking(!Waiting);}
        else if(Stage==1){X=CartX;Y=FMath::Lerp(WalkY,1.95,(T-Stages[0])/1.5);Yaw=90.;Walking(false);}
        else if(Stage==2){X=FMath::Lerp(CartX,-1.35,(T-Stages[1])/Carry);Y=1.95;Walking(!Waiting);}
        else if(Stage==3){X=-1.35;Y=1.95;Yaw=-40.;Walking(false);Carrying=false;PorterBeat=true;}
        else if(Stage==4){X=FMath::Lerp(-1.35,CartX,(T-Stages[3])/Carry);Y=1.95;Yaw=180.;Walking(!Waiting);Carrying=false;PorterBeat=false;}
        else if(Stage==5){X=FMath::Lerp(CartX,FarX,(T-Stages[4])/Haul);Y=FMath::Lerp(1.95,WalkY,FMath::Min(1.,(T-Stages[4])/1.5));Yaw=180.;Walking(!Waiting);Carrying=false;}
        else {Porter->SetVisibility(false,true);PorterStage=-1;PorterGone=true;UE_LOG(LogTemp,Display,TEXT("MOTH porter waits %d held %.1f s overlaps %d residents %d"),PorterWaits,PorterHeld,PorterOverlaps,PorterBrushes);UE_LOG(LogTemp,Display,TEXT("MOTH porter %s left"),*PorterName);return;}
        if(Stage!=PorterStage)
        {
            if(Stage==1 && Cart)ParkCart();
            if(Stage==3)StartExchange();
            if(Stage==3 && !IceLanded)
            {
                if(auto* B=Blocks.Find({-12,4}))
                {
                    IceLanded=PorterPiece([](FPen& P){DrawIce(P,.26);},B->Mesh);
                    IceLanded->SetRelativeTransform(PorterPlace(-1.25,.3,0.,.938));
                }
            }
            UE_LOG(LogTemp,Display,TEXT("MOTH porter %s stage %d at %.1f s"),*PorterName,Stage,T);
            PorterStage=Stage;
        }
        // The rig looks down its local +Y like Brine's: a yaw of zero walks along +X.
        Porter->SetRelativeTransform(PorterPlace(X,Y,Yaw-90.));
        if(Stall)
        {
            PorterAt=Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y;
            // Overlap frames: the player in PorterOverlaps (the scripted block test), residents, who do not
            // avoid her, in PorterBrushes.
            for(int I=0;I<Pawn->StreetPeople.Num();++I)if(PorterResident(I) && (PorterResidentAt(I)-PorterAt).Size()<.45)++PorterBrushes;
            if((Here-PorterAt).Size()<.45)++PorterOverlaps;
        }
        if(IceCarried)IceCarried->SetVisibility(Carrying);
        if(Pulling && Cart)Cart->SetRelativeTransform(PorterPlace(X-1.25,Y,90.));
    }
