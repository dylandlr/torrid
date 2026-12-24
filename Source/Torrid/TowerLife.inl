    // Live mechanisms on the tall lots near the market: the store hoist
    // lowers and raises its load on the market clock, the bell house rings
    // the market hours from one shaft angle, and the municipal red cloth
    // moves in the wind. Pieces are procedural, hung on the block mesh at
    // the anchors the façade records, and retire with the block.
    struct FTowerPiece
    {
        FString Key;int Kind=0;UPrimitiveComponent* Stand=nullptr;
        FTransform Anchor;double Size=1.,Drop=0.;
        TArray<UProceduralMeshComponent*> Parts;
        double Phase=0.,Angle=0.,Speed=0.;int Struck=0,Strikes=0;
    };
    TArray<FTowerPiece> TowerPieces;
    double TowerLast=0.,MarketWind=.4;
    int TowerStrikesHeard=0,HoistCycles=0,LiftCuesHeard=0;
    static constexpr double HoistPeriod=96.,BellEvery=120.;
    void RetireTowerLife()
    {
        for(auto& Piece:TowerPieces)for(auto* Part:Piece.Parts)if(Part)Part->DestroyComponent();
        TowerPieces.Reset();
    }
    UProceduralMeshComponent* TowerPart(TFunctionRef<void(FPen&)> Draw,UPrimitiveComponent* Parent)
    {
        FBrick Blank;FPen Pen(Blank);
        Draw(Pen);
        Pen.Finish(Pawn,V::ZeroVector);
        auto* Part=Blank.Mesh;
        Part->AttachToComponent(Parent,FAttachmentTransformRules::SnapToTargetIncludingScale);
        Part->SetCullDistance(26000.f);
        return Part;
    }
    void SeatTowerLife()
    {
        if(EmptyFair)return;
        const FSpindle* Stall=MothPitch();
        if(!Stall){if(TowerPieces.Num())RetireTowerLife();return;}
        // Drop pieces whose block went, then add pieces for anchors not yet live.
        for(int I=TowerPieces.Num()-1;I>=0;--I)
        {
            bool Alive=false;
            for(const auto& Pair:Blocks)if(Pair.Value.Mesh==TowerPieces[I].Stand && Pair.Value.LOD==2)Alive=true;
            if(!Alive){for(auto* Part:TowerPieces[I].Parts)if(Part)Part->DestroyComponent();TowerPieces.RemoveAt(I);}
        }
#if !UE_BUILD_SHIPPING
        for(auto& Pair:Blocks)
        {
            FBrick& B=Pair.Value;
            if(B.LOD!=2 || !B.Mesh || (B.Site-Stall->Centre).Size()>260.)continue;
            for(const auto& Entry:B.Review)
            {
                const FString& Name=Entry.Key;
                const int Kind=Name.StartsWith(TEXT("Hoist"))?1:Name.StartsWith(TEXT("Bell"))?2:Name.StartsWith(TEXT("Cloth"))?3:0;
                if(!Kind)continue;
                bool Have=false;
                for(const auto& Piece:TowerPieces)if(Piece.Stand==B.Mesh && Piece.Key==Name)Have=true;
                if(Have)continue;
                FTowerPiece& Piece=TowerPieces.AddDefaulted_GetRef();
                Piece.Key=Name;Piece.Kind=Kind;Piece.Stand=B.Mesh;Piece.Anchor=Entry.Value;
                Piece.Size=Entry.Value.GetScale3D().X;Piece.Drop=Entry.Value.GetScale3D().Y;
                Piece.Phase=double(Key(Name.Len(),Kind,17)%97)/97.;
                constexpr uint32 Ink=0x27292A,Brass=0xCA8847,Red=0x9b2d24,Oak=0x663822;
                if(Kind==1)
                {
                    // Rope and a slung crate; the rope is scaled to the drop each tick.
                    Piece.Parts.Add(TowerPart([](FPen& P){P.Beam(Z(0,0,0),Z(0,0,-1.),.05,0x8a7a5a,4);},B.Mesh));
                    Piece.Parts.Add(TowerPart([](FPen& P){P.Box(0,0,-.45,1.1,.9,.9,Oak,4);for(double S:{-1.,1.})P.Beam(Z(S*.5,0,0),Z(0,0,.5),.03,Ink);P.Box(0,0,-.02,1.14,.14,.14,Brass,1);},B.Mesh));
                }
                else if(Kind==2)
                {
                    const double S=Piece.Size;
                    Piece.Parts.Add(TowerPart([S](FPen& P)
                    {
                        FKerbDetail D(P,7);
                        D.Bell(0,0,0,S);
                    },B.Mesh));
                }
                else
                {
                    const double Wd=Piece.Size,Ht=Piece.Drop;
                    Piece.Parts.Add(TowerPart([Wd,Ht](FPen& P)
                    {
                        // Eight hanging strips; the tick bends them below the rail.
                        for(int K=0;K<8;++K)P.Quad(Z(-Wd*.5,0,-Ht*K/8.),Z(Wd*.5,0,-Ht*K/8.),Z(Wd*.5,0,-Ht*(K+1)/8.),Z(-Wd*.5,0,-Ht*(K+1)/8.),Red,5);
                    },B.Mesh));
                }
                UE_LOG(LogTemp,Display,TEXT("TOWER live %s at %s"),*Name,*Entry.Value.GetLocation().ToString());
            }
        }
#endif
    }
    void TendTowerLife()
    {
        SeatTowerLife();
        if(TowerPieces.IsEmpty())return;
        const double Now=FPlatformTime::Seconds(),Dt=FMath::Min(Now-TowerLast,.25);
        TowerLast=Now;
        // Gusts over the square: a slow swell with a faster flutter on top.
        MarketWind=.35+.3*FMath::Sin(Now*.21)+.2*FMath::Sin(Now*1.7+1.)+.15*FMath::Sin(Now*4.3);
        const double Day=FMath::Fmod(Now-MarketStart,MarketDay);
        const int Hour=int(Day/BellEvery);
        const int Count=GMarketPhase==MarketMidday?12:6;
        for(auto& Piece:TowerPieces)
        {
            if(Piece.Parts.IsEmpty() || !Piece.Parts[0])continue;
            const Z At=Piece.Anchor.GetLocation();
            const FQuat Turn=Piece.Anchor.GetRotation();
            if(Piece.Kind==1)
            {
                // Down for the first third of the cycle, held, then up; a cue at each start.
                const double T=FMath::Fmod(Day/HoistPeriod+Piece.Phase,1.);
                const double Reach=FMath::Max(2.,Piece.Size-2.6);
                const double Drop=T<.3?Reach*(T/.3):T<.55?Reach:T<.85?Reach*(1.-(T-.55)/.3):0.;
                const int Leg=T<.3?1:T<.55?2:T<.85?3:0;
                if(Leg!=Piece.Struck){Piece.Struck=Leg;if(Leg==1 || Leg==3){Pawn->Sound->CueAt(TEXT("Lift"),Piece.Stand->GetComponentTransform().TransformPosition(At));++LiftCuesHeard;if(Leg==1)++HoistCycles;}}
                Piece.Parts[0]->SetRelativeTransform(FTransform(Turn,At,Z(1,1,FMath::Max(.05,Drop*100.))));
                if(Piece.Parts.Num()>1)Piece.Parts[1]->SetRelativeTransform(FTransform(Turn*FQuat(Z::UpVector,.08*FMath::Sin(Now*.9+Piece.Phase)),At-Z(0,0,Drop*100.)));
            }
            else if(Piece.Kind==2)
            {
                // The bell rings the market hour: a damped swing driven by a strike impulse each half period.
                const bool Ringing=FMath::Fmod(Day,BellEvery)<Count*1.9 && Day>1.;
                if(Hour!=Piece.Struck){Piece.Struck=Hour;Piece.Strikes=0;}
                if(Ringing && Piece.Strikes<Count && FMath::Fmod(Day,BellEvery)>=Piece.Strikes*1.9)
                {
                    ++Piece.Strikes;++TowerStrikesHeard;
                    Piece.Speed+=(Piece.Strikes%2?1.:-1.)*1.9;
                    Pawn->Sound->CueAt(Piece.Strikes%2?TEXT("IronPeal"):TEXT("FullToll"),Piece.Stand->GetComponentTransform().TransformPosition(At));
                }
                // Pendulum about the hanger, lightly damped.
                Piece.Speed+=-9.81/FMath::Max(.8,Piece.Size*.7)*FMath::Sin(Piece.Angle)*Dt-Piece.Speed*.35*Dt;
                Piece.Angle+=Piece.Speed*Dt;
                Piece.Parts[0]->SetRelativeTransform(FTransform(Turn*FQuat(Z::ForwardVector,Piece.Angle),At));
            }
            else
            {
                // The cloth hangs from its rail and leans with the gust, a shiver on top.
                const double Lean=FMath::Clamp(MarketWind,0.,1.)*.55+.06*FMath::Sin(Now*5.1+Piece.Phase*6.);
                Piece.Parts[0]->SetRelativeTransform(FTransform(Turn*FQuat(Z::RightVector,-Lean),At));
            }
        }
    }
