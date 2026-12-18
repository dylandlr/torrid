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
    bool PorterWaiting=false,PorterParked=false,PorterGone=false,PorterDue=false,CartShown=false;
    V PorterAt=V::ZeroVector,CartAt=V::ZeroVector;
    double CartYaw=0.;
    int CartWay=-1;
    // The cells round the parked cart's place that reach the edge of CartLeavesWay's window by gaps at least twice
    // CartWide across: bit 1 with the cart's block in place, bit 2 without it. Read once a seating, like CartWay.
    TArray<uint8> CartRoom;
    // Where she is drawn, in pitch-local metres and degrees, with what moves with her: the cart she pulls (stage 0)
    // and the ice she carries (stages 0 to 2). Her hold sweeps these, not only her own point.
    struct FPorterPose{double X,Y,Yaw;bool Pulls,Carries;};
    FPorterPose PorterPose{FarX,WalkY,0.,true,true};
    // Would her next move, From to To, take her within 0.55 m of someone: the player, a resident on the street, or a
    // vendor at a counter? The move is swept along its own direction with 0.45 m more ahead of it, so it holds her
    // whichever way she is stepping (along the row, or across it from the walk to the counter line) about a metre
    // short of someone in her way, and never lets a single step, however long the frame, pass closer than 0.55 m.
    // A move that takes her no nearer to someone is always allowed, so a resident who walks into her never pins her.
    // Orso stands 0.93 m off the counter line she walks to (and is not in Vendors), so he never holds her.
    bool PorterBlocked(const V& From,const V& To)const
    {
        const V Step=To-From;
        const double Len=Step.Size();
        if(Len<1.e-6)return false;
        const V Sweep=Step+Step/Len*.45;
        auto Nearer=[&](const V& Who){const double U=FMath::Clamp(Dot(Who-From,Sweep)/Sweep.SizeSquared(),0.,1.);const double D=(Who-(From+Sweep*U)).Size();return D<.55 && D<(Who-From).Size();};
        if(Nearer(Here))return true;
        for(int I=0;I<Pawn->StreetPeople.Num();++I)
            if(PorterResident(I) && Nearer(PorterResidentAt(I)))return true;
        for(const auto& Vendor:Vendors)if(Nearer(Vendor.Foot))return true;
        return false;
    }
    // She is seated with no collision at the west end of the walk, and the cart and the ice appear with her, so never
    // onto anyone: while the player or a resident stands within 0.6 m of her seat, or within PorterPad of the cart or
    // the ice in her first pose, seating waits (the cart stays hidden) and SeatPorter tries again next frame.
    bool PorterSeatFree(const FSpindle& Stall)const
    {
        const V Seat=Stall.Centre+Stall.Axis*FarX+Left(Stall.Axis)*WalkY;
        const FPorterPose First{FarX,WalkY,0.,true,true};
        auto Clear=[&](const V& Who){return (Who-Seat).Size()>=.6 && PorterBodyGap(PorterLocal(Stall,Who),First)>=PorterPad;};
        if(!Clear(Here))return false;
        for(int I=0;I<Pawn->StreetPeople.Num();++I)if(PorterResident(I) && !Clear(PorterResidentAt(I)))return false;
        return true;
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
    // The footprints of what moves with her, in metres, from the drawing code. The cart in its own frame (DrawCart):
    // the wheels and hubs reach 0.44 m either side, the handle bar 1.515 m to the handle end, the tailboard 0.775 m.
    // The ice on her rig (DrawIce at 0.26 on IceCarried, 34 cm before her along the rig's +Y): 0.175 m either side,
    // 0.21 to 0.47 m ahead. Anyone is kept PorterPad clear of them as they move (the player's own padding is 0.22 m),
    // and the cart parks only with the player PorterClear from its footprint, outside its padded solid.
    static constexpr double CartSide=.44,CartHandles=-1.515,CartTail=.775,IceSide=.175,IceNear=.21,IceFar=.47,PorterPad=.35,PorterClear=.45;
    // CartLeavesWay's window round CartBox: 5 cm cells, 2.5 m out. A way out counts as wide where it keeps CartWide
    // from every solid, so a gap of 0.24 m between padded solids (0.68 m between their real faces) or more.
    static constexpr double CartCell=.05,CartMargin=2.5,CartWide=.12;
    // Pitch-local metres (along the row, across it) of a point in borough metres.
    V PorterLocal(const FSpindle& Stall,const V& W)const{const V D=W-Stall.Centre;return V(Dot(D,Stall.Axis),Dot(D,Left(Stall.Axis)));}
    // Distance from P to the rectangle X0..X1 by Y0..Y1 of a frame at Mid turned Yaw degrees (all pitch-local).
    static double PorterRectGap(const V& P,const V& Mid,double Yaw,double X0,double X1,double Y0,double Y1)
    {
        const V D=(P-Mid).GetRotated(-Yaw);
        return FMath::Sqrt(FMath::Square(FMath::Max3(X0-D.X,0.,D.X-X1))+FMath::Square(FMath::Max3(Y0-D.Y,0.,D.Y-Y1)));
    }
    static double CartGap(const V& P,double X,double Y,double Yaw){return PorterRectGap(P,V(X,Y),Yaw,-CartSide,CartSide,CartHandles,CartTail);}
    // Her rig looks down its local +Y, turned Yaw-90 (TendPorter), so the ice is ahead of her.
    static double IceGap(const V& P,double X,double Y,double Yaw){return PorterRectGap(P,V(X,Y),Yaw-90.,-IceSide,IceSide,IceNear,IceFar);}
    // The nearest the cart she pulls (1.25 m behind her, turned 90) or the ice she carries comes to P at a pose.
    static double PorterBodyGap(const V& P,const FPorterPose& Pose)
    {
        return FMath::Min(Pose.Pulls?CartGap(P,Pose.X-1.25,Pose.Y,90.):1.e9,Pose.Carries?IceGap(P,Pose.X,Pose.Y,Pose.Yaw):1.e9);
    }
    // Would the move From to To bring the cart or the ice nearer than PorterPad to the player or a resident? Like her
    // own step (PorterBlocked) it is swept along its direction with 0.45 m more ahead, after turning in place from her
    // drawn yaw to the new one (a stage change turns her at once), in samples 0.02 m and 2 degrees apart, which the
    // 0.13 m between PorterPad and the player's 0.22 m padding covers. A move that brings them no nearer is allowed.
    bool PorterSweeps(const FSpindle& Stall,const FPorterPose& From,const FPorterPose& To)const
    {
        if(!To.Pulls && !To.Carries)return false;
        const V Step(To.X-From.X,To.Y-From.Y);
        const double Len=Step.Size(),Turn=FMath::FindDeltaAngleDegrees(From.Yaw,To.Yaw);
        const V Reach=Len<1.e-6?V::ZeroVector:Step*((Len+.45)/Len);
        const int Turns=FMath::CeilToInt(FMath::Abs(Turn)/2.),Steps=FMath::CeilToInt(Reach.Size()/.02);
        auto Nearer=[&](const V& Who)
        {
            FPorterPose At=To;At.X=From.X;At.Y=From.Y;At.Yaw=From.Yaw;
            const double Was=PorterBodyGap(Who,At);
            double Gap=Was;
            for(int K=1;K<=Turns;++K){At.Yaw=From.Yaw+Turn*K/Turns;Gap=FMath::Min(Gap,PorterBodyGap(Who,At));}
            At.Yaw=To.Yaw;
            for(int K=1;K<=Steps;++K){At.X=From.X+Reach.X*K/Steps;At.Y=From.Y+Reach.Y*K/Steps;Gap=FMath::Min(Gap,PorterBodyGap(Who,At));}
            return Gap<PorterPad && Gap<Was;
        };
        if(Nearer(PorterLocal(Stall,Here)))return true;
        for(int I=0;I<Pawn->StreetPeople.Num();++I)if(PorterResident(I) && Nearer(PorterLocal(Stall,PorterResidentAt(I))))return true;
        return false;
    }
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
        Porter=nullptr;PorterStand=nullptr;PorterStage=-1;PorterBeat=false;PorterWaiting=false;PorterParked=false;PorterGone=false;PorterDue=false;
        CartShown=false;CartWay=-1;CartRoom.Reset();
    }
    // Every place the cart is put, shown or hidden, goes through here, so its pose is known to the overlap count.
    void PutCart(double X,double Y,double Yaw,bool Show)
    {
        Cart->SetRelativeTransform(PorterPlace(X,Y,Yaw));
        Cart->SetVisibility(Show);
        CartAt=V(X,Y);CartYaw=Yaw;CartShown=Show;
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
        const bool Fresh=PorterStand!=B->Mesh || PorterPhase!=GMarketPhase;
        if(!Fresh && !PorterDue)return;
        if(Fresh)
        {
            RetirePorter();
            PorterPhase=GMarketPhase;PorterStand=B->Mesh;
            PorterFrame=FTransform(FRotator(0,Z(Stall->Axis,0).Rotation().Yaw,0),Z(Stall->Centre-B->Site,Height(Stall->Centre))*100.);
            PorterName=PorterRegisterName();
            if(GMarketPhase==MarketEvening)return;
            // The cart: parked at the row end at midday, walked in each morning. It is made hidden where it will first
            // stand and shown only once that place is clear: at midday by ParkCart, in the morning when she is seated.
            Cart=PorterPiece([](FPen& P){DrawCart(P);},B->Mesh);
            const bool Morning=GMarketPhase==MarketMorning;
            PutCart(Morning?FarX-1.25:CartX,Morning?WalkY:CartY,Morning?90.:0.,false);
            if(!Morning){ParkCart();return;}
        }
        // A morning: she is seated once her seat, the cart's place and the ice's are free (her schedule clock starts
        // then), tried again each frame.
        PorterDue=!PorterSeatFree(*Stall);
        if(PorterDue)return;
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
        C->SetRelativeTransform(PorterPlace(FarX,WalkY,-90.));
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
        PorterPose={FarX,WalkY,0.,true,true};
        PutCart(FarX-1.25,WalkY,90.,true);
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
    // The parked cart's whole footprint, handles included, padded like every other solid.
    FObstacle CartBox(const FSpindle& Stall)const
    {
        return {Stall.Centre+Stall.Axis*CartX+Left(Stall.Axis)*(CartY+(CartHandles+CartTail)*.5),Stall.Axis,V(CartSide+.22,(CartTail-CartHandles)*.5+.22)};
    }
    // May the cart park now? The player is PorterClear from its footprint, so outside its solid with room to spare,
    // the block closes no way (CartWay, read the first time this is asked after a seating) and it leaves the player
    // the wide way out they had (CartFreesPlayer). ParkCart parks only then, and she holds before parking until then.
    bool CartClear(const FSpindle& Stall)
    {
        if(CartWay<0)
        {
            CartWay=CartLeavesWay(Stall)?1:0;
            if(!CartWay)UE_LOG(LogTemp,Warning,TEXT("MOTH porter cart would close a way at its row end; it stays unparked"));
        }
        return CartGap(PorterLocal(Stall,Here),CartX,CartY,0.)>=PorterClear && CartFreesPlayer(Stall);
    }
    // Would the block narrow the player's way out? Where a cell within CartWide (and a cell and a half) of them reached
    // the window's edge by wide gaps without the block but none does with it, parking would leave them only narrow
    // gaps: between the block and the counter's end the ways out are 0.1 m past the west posts and 0.2 m between the
    // counter and the street-side post, against an open way to the street before. Outside the window, or where no way
    // was wide before, the block changes nothing.
    bool CartFreesPlayer(const FSpindle& Stall)const
    {
        const FObstacle Box=CartBox(Stall);
        const double G=CartCell,M=CartMargin;
        const int NX=FMath::CeilToInt((Box.Half.X+M)*2./G)+1,NY=FMath::CeilToInt((Box.Half.Y+M)*2./G)+1;
        if(CartRoom.Num()!=NX*NY)return true;
        const V D=Here-Box.Mid;
        const int I0=FMath::RoundToInt((Dot(D,Box.X)+Box.Half.X+M)/G),J0=FMath::RoundToInt((Dot(D,Left(Box.X))+Box.Half.Y+M)/G),R=FMath::CeilToInt(CartWide/G+1.5);
        uint8 Seen=0;
        for(int I=FMath::Max(I0-R,0);I<=FMath::Min(I0+R,NX-1);++I)for(int J=FMath::Max(J0-R,0);J<=FMath::Min(J0+R,NY-1);++J)
            if((I-I0)*(I-I0)+(J-J0)*(J-J0)<=R*R)Seen|=CartRoom[I*NY+J];
        return Seen!=2;
    }
    // Would the parked cart's solid leave every way open? On a 5 cm grid 2.5 m round CartBox, against the solids
    // Allowed() reads, every free cell next to CartBox must reach every other one without crossing it. Then a way
    // that ran over the cart's place still runs round it, so the cart closes no one in against a counter, a post or
    // a wall, wherever they stand. Read once a seating (the solids change only when the block is rebuilt). The same
    // pass fills CartRoom for CartFreesPlayer.
    bool CartLeavesWay(const FSpindle& Stall)
    {
        const FObstacle Box=CartBox(Stall);
        const double G=CartCell,M=CartMargin,W=CartWide;
        const int NX=FMath::CeilToInt((Box.Half.X+M)*2./G)+1,NY=FMath::CeilToInt((Box.Half.Y+M)*2./G)+1;
        TArray<const FObstacle*> Near;
        for(const auto& Pair:Blocks)if(Pair.Value.LOD>=1)for(const auto& O:Pair.Value.Solid)if((O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+M*1.5)Near.Add(&O);
        // Cell: 0 free, 1 solid, 2 the cart's block. Tight: within CartWide of a solid (1) or of the block (2).
        TArray<uint8> Cell,Tight;Cell.SetNumZeroed(NX*NY);Tight.SetNumZeroed(NX*NY);
        for(int I=0;I<NX;++I)for(int J=0;J<NY;++J)
        {
            const V L(I*G-Box.Half.X-M,J*G-Box.Half.Y-M),Q=Box.Mid+Box.X*L.X+Left(Box.X)*L.Y;
            uint8& C=Cell[I*NY+J];
            uint8& Narrow=Tight[I*NY+J];
            if(FMath::Abs(L.X)<Box.Half.X+W && FMath::Abs(L.Y)<Box.Half.Y+W)Narrow=2;
            if(FMath::Abs(Q.X)>East-W || FMath::Abs(Q.Y)>North-W)Narrow=1;
            if(FMath::Abs(Q.X)>East || FMath::Abs(Q.Y)>North)C=1;
            for(const auto* O:Near)if(FObstacle{O->Mid,O->X,O->Half+V(W,W)}.Contains(Q)){Narrow=1;if(O->Contains(Q)){C=1;break;}}
            if(FMath::Abs(L.X)<Box.Half.X && FMath::Abs(L.Y)<Box.Half.Y)C=2;
        }
        // Each of the four neighbours of cell K on the grid.
        auto Around=[&](int K,auto&& Do){const int I=K/NY,J=K%NY;if(I>0)Do(K-NY);if(I+1<NX)Do(K+NY);if(J>0)Do(K-1);if(J+1<NY)Do(K+1);};
        TArray<int32> Rings,Open;
        // CartRoom: flood from the window's edge through cells that are not Tight, with the block (bit 1) and without (bit 2).
        CartRoom.Init(0,NX*NY);
        for(const uint8 Bit:{uint8(1),uint8(2)})
        {
            auto Wide=[&](int K){return !(Tight[K]==1 || (Bit==1 && Tight[K]==2)) && !(CartRoom[K]&Bit);};
            for(int K=0;K<NX*NY;++K)if((K<NY || K>=(NX-1)*NY || K%NY==0 || K%NY==NY-1) && Wide(K)){CartRoom[K]|=Bit;Open.Add(K);}
            while(Open.Num())Around(Open.Pop(EAllowShrinking::No),[&](int N){if(Wide(N)){CartRoom[N]|=Bit;Open.Add(N);}});
        }
        for(int K=0;K<NX*NY;++K)if(!Cell[K]){bool Edge=false;Around(K,[&](int N){if(Cell[N]==2)Edge=true;});if(Edge)Rings.Add(K);}
        if(Rings.IsEmpty())return true;
        Open.Add(Rings[0]);Cell[Rings[0]]=3;
        while(Open.Num())Around(Open.Pop(EAllowShrinking::No),[&](int N){if(!Cell[N]){Cell[N]=3;Open.Add(N);}});
        for(const int K:Rings)if(Cell[K]!=3)return false;
        return true;
    }
    // Never parked onto or beside the player, and never where its solid would close a way: while they stand within
    // PorterClear of its footprint the cart stays where it is, passable, and the parking is tried again each frame
    // (TendPorter), also after she has left. At midday it is first shown here, so it is never drawn onto them either.
    void ParkCart()
    {
        if(!Cart || PorterParked)return;
        auto* B=Blocks.Find({-12,4});
        const FSpindle* Stall=MothPitch();
        if(!B || !Stall || !CartClear(*Stall) || !CartWay)return;
        PutCart(CartX,CartY,0.,true);
        B->Solid.Add(CartBox(*Stall));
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
        const double Now=FPlatformTime::Seconds();
        const double Haul=(CartX-FarX)/PorterSpeed;        // walk in with the cart
        // The counter at -1.35 is east of the cart, so the distance is the magnitude of the gap.
        const double Carry=FMath::Abs(CartX+1.35)/PorterSpeed*1.2;   // from the cart to the counter
        const double Beat=ExchangeBeat();
        const double Stages[]={Haul,Haul+1.5,Haul+1.5+Carry,Haul+1.5+Carry+Beat,Haul+1.5+Carry+Beat+Carry,Haul+1.5+Carry+Beat+Carry+Haul};
        // Where her schedule puts her if she walks on this frame. That move is tried below before she takes it.
        const double T=Now-PorterStart-PorterHeld;
        int Stage=0;
        while(Stage<6 && T>=Stages[Stage])++Stage;
        double X=FarX,Y=WalkY,Yaw=0.;
        bool Pulling=false,Carrying=true,Stride=false;
        if(Stage==0){X=FMath::Lerp(FarX,CartX,T/Haul);Pulling=true;Stride=true;}
        else if(Stage==1){X=CartX;Y=FMath::Lerp(WalkY,1.95,(T-Stages[0])/1.5);Yaw=90.;}
        else if(Stage==2){X=FMath::Lerp(CartX,-1.35,(T-Stages[1])/Carry);Y=1.95;Stride=true;}
        else if(Stage==3){X=-1.35;Y=1.95;Yaw=-40.;Carrying=false;}
        else if(Stage==4){X=FMath::Lerp(-1.35,CartX,(T-Stages[3])/Carry);Y=1.95;Yaw=180.;Stride=true;Carrying=false;}
        else if(Stage==5){X=FMath::Lerp(CartX,FarX,(T-Stages[4])/Haul);Y=FMath::Lerp(1.95,WalkY,FMath::Min(1.,(T-Stages[4])/1.5));Yaw=180.;Stride=true;Carrying=false;}
        else {Porter->SetVisibility(false,true);PorterStage=-1;PorterGone=true;UE_LOG(LogTemp,Display,TEXT("MOTH porter waits %d held %.1f s overlaps %d residents %d"),PorterWaits,PorterHeld,PorterOverlaps,PorterBrushes);UE_LOG(LogTemp,Display,TEXT("MOTH porter %s left"),*PorterName);return;}
        // She holds when that move, on any stage and in whatever direction it goes, would take her within reach of
        // someone (PorterBlocked) or bring the cart she pulls or the ice she carries, turning with her, within
        // PorterPad of them (PorterSweeps), and before parking while the player stands within PorterClear of where
        // the cart goes. A held frame is added to PorterHeld and she stays where she is, so her positions stay the
        // schedule's, later, and nothing releases her into a person: after 3 s with the player by the cart's place
        // she gives up only the parking (the cart stays unparked; ParkCart tries again), and her next step is still
        // checked like every other. With no one in her way she is never held and the schedule runs as the table in
        // Spindle.md gives it.
        const V Next=Stall?Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y:PorterAt;
        const FPorterPose Pose{X,Y,Yaw,Pulling,Carrying};
        const bool Blocked=Stall && (PorterBlocked(PorterAt,Next) || PorterSweeps(*Stall,PorterPose,Pose));
        const bool Parking=Stall && PorterStage==0 && Stage>=1 && !CartClear(*Stall)
            && !(PorterWaiting && Now-PorterWaitSince>3.);
        const bool Waiting=Blocked || Parking;
        if(Waiting){if(!PorterWaiting){++PorterWaits;PorterWaitSince=Now;}PorterHeld+=Now-PorterLast;}
        else if(PorterWaiting)UE_LOG(LogTemp,Display,TEXT("MOTH porter waits %d held %.1f s"),PorterWaits,PorterHeld);
        PorterWaiting=Waiting;
        PorterLast=Now;
        Walking(Stride && !Waiting);
        if(!Waiting)
        {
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
            PorterBeat=Stage==3;
            // The rig looks down its local +Y like Brine's: a yaw of zero walks along +X.
            Porter->SetRelativeTransform(PorterPlace(X,Y,Yaw-90.));
            PorterAt=Next;
            PorterPose=Pose;
            if(IceCarried)IceCarried->SetVisibility(Carrying);
            if(Pulling && Cart)PutCart(X-1.25,Y,90.,true);
        }
        if(Stall)
        {
            // Overlap frames, held or not: someone within 0.45 m of where she stands, or within the player's 0.22 m
            // padding of the ice she carries or of the cart wherever it is shown. The player in PorterOverlaps (the
            // scripted block test), residents, who do not avoid her, in PorterBrushes.
            auto Touches=[&](const V& Who)
            {
                const V L=PorterLocal(*Stall,Who);
                return (Who-PorterAt).Size()<.45 || PorterBodyGap(L,PorterPose)<.22 || (Cart && CartShown && CartGap(L,CartAt.X,CartAt.Y,CartYaw)<.22);
            };
            for(int I=0;I<Pawn->StreetPeople.Num();++I)if(PorterResident(I) && Touches(PorterResidentAt(I)))++PorterBrushes;
            if(Touches(Here))++PorterOverlaps;
        }
    }
