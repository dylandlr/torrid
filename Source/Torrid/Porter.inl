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
    V PorterCentre=V::ZeroVector,PorterAxis=V(1.,0.);    // the Moth pitch's centre and axis her frame was made from
    double PorterStart=0.,PorterSpeed=.56,PorterLast=0.,PorterHeld=0.,PorterWaitSince=0.,PorterParkSince=0.;
    int PorterOverlaps=0,PorterBrushes=0,PorterWaits=0;
    uint64 PorterCounted=MAX_uint64;    // the GFrameCounter her overlap frames were last counted in
    bool PorterWaiting=false,PorterParked=false,PorterGone=false,PorterDue=false,CartShown=false;
    V PorterAt=V::ZeroVector,CartAt=V::ZeroVector;
    double CartYaw=0.;
    int CartWay=-1;
    // The cart rolling from where she let go of it to its parking place (ParkCart): the pose it left, the seconds of
    // the roll done and the roll's length, and the wall-clock time of the last step. Until round 14 it jumped 2.4 m
    // and turned 90 degrees in one frame.
    bool CartRolling=false;
    V RollFrom=V::ZeroVector;
    double RollYawFrom=0.,RollDone=0.,RollLength=0.,RollLast=0.;
    // While it rolls the cart is solid where it is drawn (RollSolid, in the Moth block's solids while RollSolidOn), so
    // no one walks into it; at the end of the roll that solid becomes its parked CartBox. CartSign is the solids round
    // its parking place as CartNearSign last read them: when a neighbouring block is built or rebuilt at another LOD
    // the ways round the cart are read again (TendCartWay).
    bool RollSolidOn=false;
    FObstacle RollSolid{V::ZeroVector,V(1.,0.),V::ZeroVector};
    uint32 CartSign=0;
    bool CartSignRead=false;
    // The cells round the parked cart's place that reach the edge of CartLeavesWay's window by gaps at least twice
    // CartWide across: bit 1 with the cart's block in place, bit 2 without it. Read once a seating, like CartWay.
    TArray<uint8> CartRoom;
    // Where she is drawn, in pitch-local metres and degrees, with what moves with her: the cart she pulls (stage 0)
    // and the ice she carries (stages 0 to 2). Her hold sweeps these, not only her own point.
    struct FPorterPose{double X,Y,Yaw;bool Pulls,Carries;};
    FPorterPose PorterPose{FarX,WalkY,0.,true,true};
    // Who her next move holds for: no one, the player, a vendor (Index in Vendors) or a resident (Index in StreetPeople).
    enum{HeldByNoOne,HeldByPlayer,HeldByVendor,HeldByResident};
    struct FPorterHold{int Kind=HeldByNoOne,Index=-1;};
    FPorterHold PorterBy;    // who holds her in the hold under way (TendPorter), PorterByFor seconds so far
    double PorterByFor=0.;
    // Would her own step From to To come within 0.55 m of Who? The step is swept along its own direction with Ahead
    // more past its end (0.45 m for her hold), so it holds her whichever way she is stepping (along the row, or across
    // it from the walk to the counter line) about a metre short of someone in her way, and never lets a single step,
    // however long the frame, pass closer than 0.55 m. A step that takes her no nearer to them is always allowed, so
    // someone who walks into her never pins her. HoldReach is 0.55 m for the hold; her way round asks a little more
    // (PorterRoundSlack), so a plan the hold would pass only by a rounding error is not taken.
    static bool StepNears(const V& From,const V& To,const V& Who,double Ahead,double HoldReach=.55)
    {
        const V Step=To-From;
        const double Len=Step.Size();
        if(Len<1.e-6)return false;
        const V Sweep=Step+Step/Len*Ahead;
        const double U=FMath::Clamp(Dot(Who-From,Sweep)/Sweep.SizeSquared(),0.,1.);
        const double D=(Who-(From+Sweep*U)).Size();
        return D<HoldReach && D<(Who-From).Size();
    }
    // Would her next move hold her, and for whom? Her own step (StepNears) against the player, every vendor at a
    // counter and every resident on the street, and what moves with her (PorterSweeps) against the player and every
    // resident. The player is asked first, so a hold the player is part of is always logged as theirs; then the
    // vendors, then the residents in StreetPeople order. Orso stands 0.93 m off the counter line she walks to (and is
    // not in Vendors), so he never holds her.
    FPorterHold PorterBlocked(const FSpindle& Stall,const V& From,const V& To,const FPorterPose& PoseFrom,const FPorterPose& PoseTo)const
    {
        if(StepNears(From,To,Here,.45) || PorterSweeps(PoseFrom,PoseTo,PorterLocal(Stall,Here),.45))return {HeldByPlayer,-1};
        for(int I=0;I<Vendors.Num();++I)if(StepNears(From,To,Vendors[I].Foot,.45))return {HeldByVendor,I};
        for(int I=0;I<Pawn->StreetPeople.Num();++I)
        {
            if(!PorterResident(I))continue;
            const V At=PorterResidentAt(I);
            if(StepNears(From,To,At,.45) || PorterSweeps(PoseFrom,PoseTo,PorterLocal(Stall,At),.45))return {HeldByResident,I};
        }
        return {};
    }
    // The residents in her way, one bit each (VeyResidents fits): those her next move would hold her for if the sweeps
    // looked GiveWayAhead past the step instead of 0.45 m (Way), and, from the last stretch of her haul until the cart
    // parks, those within PorterClear of its parking place (Bay). StepAside moves them; TendPorter adds to Way anyone
    // she brushes and the resident she holds for.
    void PorterInWay(const FSpindle& Stall,const V& From,const V& To,const FPorterPose& PoseFrom,const FPorterPose& PoseTo,uint32& Way,uint32& Bay)const
    {
        static_assert(VeyResidents<=32,"one bit a resident");
        Way=Bay=0;
        const bool Parks=Cart && !PorterParked && (PorterStage==1 || (PorterStage==0 && PoseTo.X>=CartX-3.));
        for(int I=0;I<Pawn->StreetPeople.Num() && I<VeyResidents;++I)
        {
            if(!PorterResident(I))continue;
            const V At=PorterResidentAt(I),L=PorterLocal(Stall,At);
            if(StepNears(From,To,At,GiveWayAhead) || PorterSweeps(PoseFrom,PoseTo,L,GiveWayAhead))Way|=1u<<I;
            if(Parks && CartGap(L,CartX,CartY,0.)<PorterClear)Bay|=1u<<I;
        }
    }
    // Residents give way to her. One in her way (PorterInWay) steps across the line she is walking (PorterAim) and away
    // from it at GiveWaySpeed, to at most GiveWayReach off their own route, or straight away from her while she has no
    // line; one by the cart's parking place before it parks steps out along the row. A resident within 0.25 m of her
    // line who cannot step to their own side steps to the other. They never step into a solid Allowed() reads, nor
    // nearer the player once within 0.6 m of them. They go back to their route at the same pace once the way back is
    // GiveWayClear from her and 1 m from the cart and the ice, and not into a solid unless they already stand in one
    // (their route crosses the parked cart). MetroWalker moves a resident's whole leg by PorterAside, so their feet
    // stay under them. Service attendants (ServePerson) work their own lanes beside their machines and never step
    // aside: they only hold her, as before.
    V PorterAside[VeyResidents]{};
    V PorterAim=V::ZeroVector;
    uint32 PorterWay=0,PorterBay=0;
    double PorterAsideLast=0.;
    bool Serving(int I)const
    {
        for(const auto& J:Jobs)if(J.Active && J.Person==I && J.Period>0.)return true;
        return false;
    }
    void StepAside()
    {
        const double Now=StoryNow(),Pace=GiveWaySpeed*FMath::Clamp(Now-PorterAsideLast,0.,.1);
        PorterAsideLast=Now;
        const FSpindle* Stall=MothPitch();
        const bool Afoot=Stall && Porter.IsValid() && PorterStage>=0;
        if(!Afoot)PorterWay=PorterBay=0;
        for(int I=0;I<VeyResidents;++I)
        {
            V& Aside=PorterAside[I];
            if(!Pawn->StreetPeople.IsValidIndex(I) || !PorterResident(I) || Serving(I)){Aside=V::ZeroVector;continue;}
            const V At=PorterResidentAt(I);
            if((PorterWay|PorterBay)>>I&1u)
            {
                const V L=PorterLocal(*Stall,At),Her(PorterPose.X,PorterPose.Y);
                V Away=(L-Her).GetSafeNormal();
                double Across=1.;
                if(PorterBay>>I&1u)Away=V(L.X<CartX?-1.:1.,0.);
                else if(!PorterAim.IsNearlyZero()){Across=Dot(L-Her,Left(PorterAim));Away=Left(PorterAim)*(Across<0.?-1.:1.);}
                if(Away.IsNearlyZero())continue;
                for(const double Side:{1.,-1.})
                {
                    if(Side<0. && FMath::Abs(Across)>=.25)break;
                    const V Dir=(Stall->Axis*Away.X+Left(Stall->Axis)*Away.Y)*(Side*Pace),To=At+Dir;
                    if((Aside+Dir).Size()>GiveWayReach || !Allowed(To,false))continue;
                    if((To-Here).Size()<.6 && (To-Here).Size()<(At-Here).Size())continue;
                    Aside+=Dir;
                    break;
                }
            }
            else if(!Aside.IsZero())
            {
                const V Back=Aside.Size()<=Pace?-Aside:-Aside.GetSafeNormal()*Pace,To=At+Back;
                if(Afoot && ((To-PorterAt).Size()<GiveWayClear || PorterBodyGap(PorterLocal(*Stall,To),PorterPose)<1.))continue;
                if(!Allowed(To,false) && Allowed(At,false))continue;
                Aside+=Back;
            }
        }
    }
    // She is seated with no collision at the west end of the walk, and the cart and the ice appear with her, so never
    // onto anyone: while the player or a resident stands within 0.6 m of her seat, or within PorterPad of the cart or
    // the ice in her first pose, seating waits (the cart stays hidden) and SeatPorter tries again next frame. Along is
    // where on her haul she is seated: FarX, or a place further on once her seat has stayed taken (PorterSeatPast).
    bool PorterSeatFree(const FSpindle& Stall,double Along)const
    {
        const V Seat=Stall.Centre+Stall.Axis*Along+Left(Stall.Axis)*WalkY;
        const FPorterPose First{Along,WalkY,0.,true,true};
        auto Clear=[&](const V& Who){return (Who-Seat).Size()>=.6 && PorterBodyGap(PorterLocal(Stall,Who),First)>=PorterPad;};
        if(!Clear(Here))return false;
        for(int I=0;I<Pawn->StreetPeople.Num();++I)if(PorterResident(I) && !Clear(PorterResidentAt(I)))return false;
        return true;
    }
    // Her seat at the west end of the walk has stayed taken for PorterSeatAfter seconds (the player, or a resident,
    // standing on it or on the cart's first place): the first place along her haul, on her walk line every 0.25 m up
    // to 3 m short of the cart's parking place, where she can be seated by the same rule (PorterSeatFree), where she
    // stands on ground Allowed() accepts and where her first step does not hold her for the player, so she starts
    // past them and walks away from them. CartX when there is none.
    double PorterSeatPast(const FSpindle& Stall)
    {
        auto At=[&](double Along){return Stall.Centre+Stall.Axis*Along+Left(Stall.Axis)*WalkY;};
        for(double Along=FarX+.25;Along<=CartX-3.;Along+=.25)
        {
            if(!PorterSeatFree(Stall,Along) || !Allowed(At(Along),false))continue;
            const FPorterPose Seat{Along,WalkY,0.,true,true},Onward{Along+.1,WalkY,0.,true,true};
            if(PorterBlocked(Stall,At(Along),At(Along+.1),Seat,Onward).Kind!=HeldByPlayer)return Along;
        }
        return CartX;
    }
    // A resident on the street in pitch-local metres. StreetPeople is world space, which carries the borough Anchor
    // (like every walker's Pose.Base). A hidden resident (StepPhase -1) keeps a stale position, so it never counts.
    bool PorterResident(int I)const{return Pawn->StepPhase.IsValidIndex(I) && Pawn->StepPhase[I]>=0.f;}
    V PorterResidentAt(int I)const{return V(Pawn->StreetPeople[I]-Anchor)*.01+Shift;}
    int PorterStage=-1,PorterPhase=-1;
    bool PorterBeat=false,PorterFailed=false;
    FString PorterName;
    UAnimSequence *PorterWalk=nullptr,*PorterGesture=nullptr;
    // Her two clips held against garbage collection: the component references only the clip it is playing, so the
    // other one (the walk through the exchange, the gesture through the walk) had no reference and could be collected
    // under her, and Walking() then played a freed clip (round 10 block test, point 2: access violation at the turn to
    // stage 4 after the exchange).
    TStrongObjectPtr<UAnimSequence> PorterWalkHeld,PorterGestureHeld;
    static constexpr double CartX=-3.3,CartY=.45,WalkY=2.47,FarX=-27.;
    // The footprints of what moves with her, in metres, from the drawing code. The cart in its own frame (DrawCart):
    // the wheels and hubs reach 0.44 m either side, the handle bar 1.515 m to the handle end, the tailboard 0.775 m.
    // The ice on her rig (DrawIce at 0.26 on IceCarried, 34 cm before her along the rig's +Y): 0.175 m either side,
    // 0.21 to 0.47 m ahead. Anyone is kept PorterPad clear of them as they move (the player's own padding is 0.22 m),
    // and the cart parks only with the player PorterClear from its footprint, outside its padded solid.
    static constexpr double CartSide=.44,CartHandles=-1.515,CartTail=.775,IceSide=.175,IceNear=.21,IceFar=.47,PorterPad=.35,PorterClear=.45;
    // How residents give way to her (StepAside): how far past her step they look, in metres; how fast they step aside,
    // in metres a second; how far off their own route they go; how far she must be before they go back.
    static constexpr double GiveWayAhead=2.,GiveWaySpeed=1.,GiveWayReach=1.4,GiveWayClear=1.5;
    // CartLeavesWay's window round CartBox: 5 cm cells, 2.5 m out. A way out counts as wide where it keeps CartWide
    // from every solid, so a gap of 0.24 m between padded solids (0.68 m between their real faces) or more.
    static constexpr double CartCell=.05,CartMargin=2.5,CartWide=.12;
    // Her way round someone who stands still in her way (PorterPlanRound, TendPorter). Once one holder has held her
    // for PorterRoundAfter seconds without moving more than PorterStillMove, she looks for a way round: an offset across
    // the line she is walking, PorterRoundWide metres out, added to her schedule's places. She steps out to it at
    // PorterRoundPace of her walking pace with her clock standing, walks on with it, and from schedule time Back eases
    // it out again over Ease seconds of her schedule (PorterRoundEase metres along her path for each metre out), so she
    // rejoins her own path. Every place of it, the easing back and PorterRoundTail metres of her own path after it (to
    // the end of her leg at most), is first tried with the hold's own tests asking PorterRoundSlack metres more, so the
    // plan never takes her, the cart or the ice nearer anyone than a hold allows, and no frame of it is held. With no
    // way round she tries again every PorterRoundRetry seconds, never planning more than PorterRoundAhead seconds of her
    // schedule ahead. One still holder's holds add up: after PorterRestAfter seconds of them in all she sets the ice
    // down on the cart if she carries it (stages 0 to 2), and after PorterHoldMost seconds she gives up her round and
    // leaves where she stands (PorterLeave). On her way out, within PorterLeaveShort metres of her lane end, she leaves
    // short of it as soon as she finds no way round (the mirror of PorterSeatPast).
    static constexpr double PorterRoundAfter=2.5,PorterRoundRetry=2.,PorterRestAfter=8.,PorterHoldMost=15.,PorterStillMove=.05,PorterRoundPace=.6,PorterRoundEase=2.5,PorterRoundAhead=8.;
    static constexpr double PorterRoundSlack=.01,PorterRoundTail=3.,PorterLeaveShort=3.;
    static constexpr double PorterRoundWide[]={.3,.45,.6,.75,.9,1.05,1.2};
    // Her seat taken for PorterSeatAfter seconds: she is seated further along her haul instead (PorterSeatPast).
    static constexpr double PorterSeatAfter=3.;
    struct FPorterRound{V From=V::ZeroVector,To=V::ZeroVector;double Stepped=1.,Back=0.,Ease=1.,Began=0.;int Stage=-1;FPorterHold By;bool On=false;};
    FPorterRound PorterRound;
    FPorterHold PorterStillBy;    // the holder whose stillness PorterStillSince times, standing at PorterStillAt
    V PorterStillAt=V::ZeroVector;
    // PorterStillSince: when the hold under way began, if PorterStillBy holds it. PorterStillHeld: every second
    // PorterStillBy has held her since they last moved, over all their holds.
    double PorterStillSince=0.,PorterStillHeld=0.,PorterRoundNext=0.,PorterSeatSince=0.;
    // How she left, for the block test's point line: none, end, off, short or gaveup (PorterLeave).
    const TCHAR* PorterLeftAs=TEXT("none");
    int PorterRounds=0,PorterRests=0;
    bool PorterResting=false,PorterRoundMissed=false;
    // Pitch-local metres (along the row, across it) of a point in borough metres.
    V PorterLocal(const FSpindle& Stall,const V& W)const{const V D=W-Stall.Centre;return V(Dot(D,Stall.Axis),Dot(D,Left(Stall.Axis)));}
    // Distance from P to the rectangle X0..X1 by Y0..Y1 of a frame at Mid turned Yaw degrees (all pitch-local).
    static double PorterRectGap(const V& P,const V& Mid,double Yaw,double X0,double X1,double Y0,double Y1)
    {
        const V D=(P-Mid).GetRotated(-Yaw);
        return FMath::Sqrt(FMath::Square(FMath::Max3(X0-D.X,0.,D.X-X1))+FMath::Square(FMath::Max3(Y0-D.Y,0.,D.Y-Y1)));
    }
    // How far the rectangle X0..X1 by Y0..Y1 of a pitch-local frame at Mid turned Yaw degrees reaches into solid O
    // (borough metres, padded like every solid), by the separating axes of the two boxes: the least overlap of their
    // projections, 0 or less when they are apart. Her way round (PorterPlanRound) keeps the whole cart and the whole
    // ice out of every solid with it, so a post between the points it samples cannot pass inside the cart.
    static double PorterRectSink(const FSpindle& Stall,const V& Mid,double Yaw,double X0,double X1,double Y0,double Y1,const FObstacle& O)
    {
        auto Turned=[&](const V& D){return Stall.Axis*D.X+Left(Stall.Axis)*D.Y;};
        const V Ax=Turned(V(1.,0.).GetRotated(Yaw)),Ay=Left(Ax),Ox=O.X,Oy=Left(O.X);
        const V Mine=Stall.Centre+Turned(Mid+V((X0+X1)*.5,(Y0+Y1)*.5).GetRotated(Yaw)),Apart=O.Mid-Mine;
        const double Hx=(X1-X0)*.5,Hy=(Y1-Y0)*.5;
        if(Apart.Size()>FMath::Sqrt(Hx*Hx+Hy*Hy)+O.Half.Size())return -1.;
        double Sink=1.e9;
        for(const V& N:{Ax,Ay,Ox,Oy})
            Sink=FMath::Min(Sink,Hx*FMath::Abs(Dot(Ax,N))+Hy*FMath::Abs(Dot(Ay,N))+O.Half.X*FMath::Abs(Dot(Ox,N))+O.Half.Y*FMath::Abs(Dot(Oy,N))-FMath::Abs(Dot(Apart,N)));
        return Sink;
    }
    static double CartGap(const V& P,double X,double Y,double Yaw){return PorterRectGap(P,V(X,Y),Yaw,-CartSide,CartSide,CartHandles,CartTail);}
    // Her rig looks down its local +Y, turned Yaw-90 (TendPorter), so the ice is ahead of her.
    static double IceGap(const V& P,double X,double Y,double Yaw){return PorterRectGap(P,V(X,Y),Yaw-90.,-IceSide,IceSide,IceNear,IceFar);}
    // The nearest the cart she pulls (1.25 m behind her, turned 90) or the ice she carries comes to P at a pose.
    static double PorterBodyGap(const V& P,const FPorterPose& Pose)
    {
        return FMath::Min(Pose.Pulls?CartGap(P,Pose.X-1.25,Pose.Y,90.):1.e9,Pose.Carries?IceGap(P,Pose.X,Pose.Y,Pose.Yaw):1.e9);
    }
    // Would the move From to To bring the cart or the ice nearer than PorterPad to Who (pitch-local)? Like her own
    // step (StepNears) it is swept along its direction with Ahead more past its end (0.45 m for her hold), after turning
    // in place from her drawn yaw to the new one (a stage change turns her at once), in samples 0.02 m and 2 degrees
    // apart, which the 0.13 m between PorterPad and the player's 0.22 m padding covers. A move that brings them no
    // nearer is allowed. HoldPad is PorterPad for the hold, a little more for her way round (PorterRoundSlack).
    static bool PorterSweeps(const FPorterPose& From,const FPorterPose& To,const V& Who,double Ahead,double HoldPad=PorterPad)
    {
        if(!To.Pulls && !To.Carries)return false;
        const V Step(To.X-From.X,To.Y-From.Y);
        const double Len=Step.Size(),Turn=FMath::FindDeltaAngleDegrees(From.Yaw,To.Yaw);
        const V Reach=Len<1.e-6?V::ZeroVector:Step*((Len+Ahead)/Len);
        const int Turns=FMath::CeilToInt(FMath::Abs(Turn)/2.),Steps=FMath::CeilToInt(Reach.Size()/.02);
        FPorterPose At=To;At.X=From.X;At.Y=From.Y;At.Yaw=From.Yaw;
        const double Was=PorterBodyGap(Who,At);
        double Gap=Was;
        for(int K=1;K<=Turns;++K){At.Yaw=From.Yaw+Turn*K/Turns;Gap=FMath::Min(Gap,PorterBodyGap(Who,At));}
        At.Yaw=To.Yaw;
        for(int K=1;K<=Steps;++K){At.X=From.X+Reach.X*K/Steps;At.Y=From.Y+Reach.Y*K/Steps;Gap=FMath::Min(Gap,PorterBodyGap(Who,At));}
        return Gap<HoldPad && Gap<Was;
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
    // What stands on the street (her and the cart) follows the ground under it. Her frame is set at the pitch centre's
    // height, and the shore undulates by up to about 4 cm a metre, so along her 24 m haul a fixed height left the
    // pulled cart sunk to its hubs (round 13's Morning film, 104 to 106 s). The plan, the holds and the sweeps are
    // all in the pitch's plane and are unchanged.
    // Inside a block's kerbs the paving stands 0.14 m above the grade, as the player's floor does (RiggerFloorZ): with
    // the grade alone her feet and the cart's wheels sank a seventh of a metre into the court, a fifth of each wheel
    // (round 14's cart-roll stills, 110 and 111 s).
    double PorterFloor(const V& Q)const{return Height(Q)+(OnWalk(Q)?.14:0.);}
    FTransform PorterGround(double X,double Y,double Yaw)const
    {
        const V Q=PorterCentre+PorterAxis*X+Left(PorterAxis)*Y;
        return PorterPlace(X,Y,Yaw,PorterFloor(Q)-Height(PorterCentre));
    }
    void RetirePorter()
    {
        PorterPlays=nullptr;
        for(auto* Piece:{&Cart,&IceCarried,&IceLanded})if(*Piece){(*Piece)->DestroyComponent();*Piece=nullptr;}
        if(Porter.IsValid())Porter->DestroyComponent();
        StopExchange();ExchangeStart=0.;
        Porter=nullptr;PorterStand=nullptr;PorterStage=-1;PorterBeat=false;PorterWaiting=false;PorterParked=false;CartRolling=false;PorterGone=false;PorterDue=false;
        DropRollSolid();
        CartShown=false;CartWay=-1;CartRoom.Reset();CartSign=0;CartSignRead=false;
        PorterRound=FPorterRound();PorterResting=false;PorterSeatSince=0.;PorterStillHeld=0.;PorterLeftAs=TEXT("none");
    }
    // Every place the cart is put, shown or hidden, goes through here, so its pose is known to the overlap count.
    void PutCart(double X,double Y,double Yaw,bool Show)
    {
        Cart->SetRelativeTransform(PorterGround(X,Y,Yaw));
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
            // The shafts splay to 0.41 m at the handles (0.44 m with their radius, the wheels' reach), so she stands
            // between them: at 0.3 m they passed through her skirt (round 14's cart-roll stills).
            P.Beam({S*.3,-.75,.74},{S*.41,-1.5,.98},.03,Oak);
            P.Beam({S*.3,.7,.17},{S*.3,.7,.6},.04,Coal);
        }
        P.Beam({-.43,-.35,.36},{.43,-.35,.36},.03,Coal);
        P.Beam({-.41,-1.5,.98},{.41,-1.5,.98},.03,Oak);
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
            PorterCentre=Stall->Centre;PorterAxis=Stall->Axis;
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
        // then), tried again each frame. If they stay taken for PorterSeatAfter seconds she is seated further along her
        // haul instead, past whoever stands there (PorterSeatPast), with her clock started as if she had walked there.
        const double SeatTime=StoryNow();
        double SeatX=FarX;
        PorterDue=!PorterSeatFree(*Stall,FarX);
        if(PorterDue)
        {
            if(PorterSeatSince<=0.)PorterSeatSince=SeatTime;
            if(SeatTime-PorterSeatSince<PorterSeatAfter)return;
            SeatX=PorterSeatPast(*Stall);
            if(SeatX>=CartX)return;
            PorterDue=false;
        }
        auto* Body=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/SK_EX_Mara.SK_EX_Mara"));
        PorterWalk=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/A_EX_Mara_hurry.A_EX_Mara_hurry"));
        PorterGesture=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/A_EX_Mara_indicate.A_EX_Mara_indicate"));
        if(!Body || !PorterWalk || !PorterGesture || Body->GetSkeleton()!=PorterWalk->GetSkeleton() || Body->GetSkeleton()!=PorterGesture->GetSkeleton())
        {
            PorterFailed=true;
            UE_LOG(LogTemp,Error,TEXT("MOTH porter failed binding"));
            return;
        }
        PorterWalkHeld.Reset(PorterWalk);PorterGestureHeld.Reset(PorterGesture);
        // Mara's hurry covers 1.0028 m a cycle in the gait register.
        PorterSpeed=1.0028/FMath::Max(.3,double(PorterWalk->GetPlayLength()));
        PorterHuman=HumanStory && LoadPorterClips(Body);
        // Her gloves are partly tied to her thighs in SK_EX_Mara, which pulls her fingers off what she holds. The import
        // makes a copy without that.
        if(PorterHuman)
        {
            const bool There=StoryHas(TEXT("/StoryMotion/SK_EX_Mara_Hands"));
            auto* Free=There?LoadObject<USkeletalMesh>(nullptr,TEXT("/StoryMotion/SK_EX_Mara_Hands.SK_EX_Mara_Hands")):nullptr;
            if(Free && Free->GetSkeleton()==Body->GetSkeleton())Body=Free;
            else if(There)UE_LOG(LogTemp,Error,TEXT("STORY porter without SK_EX_Mara_Hands: her fingers will follow her legs"));
        }
        auto* C=NewObject<USkeletalMeshComponent>(Pawn);
        C->SetupAttachment(B->Mesh);
        C->SetRelativeTransform(PorterGround(SeatX,WalkY,-90.));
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
        if(PorterHuman)
        {
            HangIce(C,IceCarried,PorterClip[StoryCarry].Get());
            PorterHuman=PorterSoftly(C);
        }
        PorterPlays=nullptr;
        // Seated further along her haul, her clock starts as if she had walked there from her seat.
        PorterLast=StoryNow();PorterStart=PorterLast-(SeatX-FarX)/PorterSpeed;PorterStage=0;
        PorterHeld=0.;PorterParkSince=0.;PorterWaits=0;PorterOverlaps=0;PorterBrushes=0;PorterCounted=MAX_uint64;PorterByFor=0.;PorterAt=Stall->Centre+Stall->Axis*SeatX+Left(Stall->Axis)*WalkY;
        PorterRound=FPorterRound();PorterStillBy=FPorterHold();PorterStillSince=0.;PorterStillHeld=0.;PorterRoundNext=0.;PorterRounds=0;PorterRests=0;PorterResting=false;PorterRoundMissed=false;
        PorterLeftAs=TEXT("none");
        PorterPose={SeatX,WalkY,0.,true,true};
        PutCart(SeatX-1.25,WalkY,90.,true);
        if(SeatX>FarX)UE_LOG(LogTemp,Display,TEXT("MOTH porter seated %.2f m along her haul after %.1f s with her seat taken"),SeatX-FarX,SeatTime-PorterSeatSince);
        PorterSeatSince=0.;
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
        // Her steps between those two lines: stage 1's turn in from the walk at the cart, and stage 5's slant back out to
        // it (from the counter to about 4.5 m west), sampled on three lines between them, so every place she stands is
        // within 0.25 m of a checked one (CH-12; before, those stages were up to 0.49 m off both lines).
        for(double X=-4.55;X<=CartX;X+=.25)Check(X,2.08);
        for(double X=-5.8;X<=CartX;X+=.25)Check(X,2.21);
        for(double X=-7.05;X<=CartX;X+=.25)Check(X,2.34);
        UE_LOG(LogTemp,Display,TEXT("MOTH porter %s speed %.2f path %d samples clear %d"),*PorterName,PorterSpeed,Samples,Clear);
    }
    // The parked cart's whole footprint, handles included, padded like every other solid.
    FObstacle CartBox(const FSpindle& Stall)const{return CartBoxAt(Stall,V(CartX,CartY),0.);}
    // The same footprint with the cart at pitch-local At turned Yaw degrees, as CartGap reads it.
    static FObstacle CartBoxAt(const FSpindle& Stall,const V& At,double Yaw)
    {
        const V BoxMid=At+V(0.,(CartHandles+CartTail)*.5).GetRotated(Yaw),BoxDir=V(1.,0.).GetRotated(Yaw);
        return {Stall.Centre+Stall.Axis*BoxMid.X+Left(Stall.Axis)*BoxMid.Y,Stall.Axis*BoxDir.X+Left(Stall.Axis)*BoxDir.Y,V(CartSide+.22,(CartTail-CartHandles)*.5+.22)};
    }
    static bool SameSolid(const FObstacle& A,const FObstacle& B){return A.Mid==B.Mid && A.X==B.X && A.Half==B.Half;}
    bool IsRollSolid(const FObstacle& O)const{return RollSolidOn && SameSolid(O,RollSolid);}
    // Take the rolling cart's solid out of the Moth block's solids (a retired porter, or the roll's end).
    void DropRollSolid()
    {
        if(RollSolidOn)if(auto* B=Blocks.Find({-12,4}))B->Solid.RemoveAll([&](const FObstacle& O){return SameSolid(O,RollSolid);});
        RollSolidOn=false;
    }
    // The solids round the parking place, as a signature: a block built, rebuilt or dropped near it changes it.
    uint32 CartNearSign(const FSpindle& Stall)const
    {
        const FObstacle Box=CartBox(Stall);
        uint32 Sign=0;
        for(const auto& Pair:Blocks)if(Pair.Value.LOD>=1 && (Pair.Value.Site-Box.Mid).SizeSquared()<=156*156)for(const auto& O:Pair.Value.Solid)
            if(!IsRollSolid(O) && !SameSolid(O,Box) && (O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+CartMargin*1.5)
                Sign=HashCombine(Sign,HashCombine(GetTypeHash(O.Mid),HashCombine(GetTypeHash(O.X),GetTypeHash(O.Half))));
        return Sign;
    }
    // Read the ways round the cart again when the solids round its place change. Unparked, CartClear reads them before
    // it parks; parked, a cart whose solid would now close a way loses its solid and stays where it is, passable.
    void TendCartWay(const FSpindle& Stall)
    {
        const uint32 Now=CartNearSign(Stall);
        if(CartSignRead && Now==CartSign)return;
        const bool Was=CartSignRead;
        CartSign=Now;CartSignRead=true;
        if(!Was)return;
        // A held roll's solid is read again too: if it would now close a way it is taken away, and the cart there is
        // passable until its next step.
        if(RollSolidOn && !CartLeavesWayAt(RollSolid,false))
        {
            DropRollSolid();
            UE_LOG(LogTemp,Warning,TEXT("MOTH porter rolling cart would now close a way (the solids round it changed); its solid is taken away"));
        }
        if(!PorterParked){CartWay=-1;return;}
        if(CartWay==0 || CartLeavesWayAt(CartBox(Stall),false))return;
        CartWay=0;
        if(auto* B=Blocks.Find({-12,4})){const FObstacle Box=CartBox(Stall);B->Solid.RemoveAll([&](const FObstacle& O){return SameSolid(O,Box);});}
        UE_LOG(LogTemp,Warning,TEXT("MOTH porter cart would now close a way (the solids round it changed); its solid is taken away"));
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
    bool CartLeavesWay(const FSpindle& Stall){return CartLeavesWayAt(CartBox(Stall),true);}
    // The same test for the cart's solid Box anywhere (a step of its roll: FillRoom false leaves CartRoom alone). The
    // roll's own solid, and a copy of Box itself (the parked cart's solid, when its ways are read again), are not
    // among the solids it is tested against.
    bool CartLeavesWayAt(const FObstacle& Box,bool FillRoom)
    {
        const double G=CartCell,M=CartMargin,W=CartWide;
        const int NX=FMath::CeilToInt((Box.Half.X+M)*2./G)+1,NY=FMath::CeilToInt((Box.Half.Y+M)*2./G)+1;
        TArray<const FObstacle*> Near;
        for(const auto& Pair:Blocks)if(Pair.Value.LOD>=1)if((Pair.Value.Site-Box.Mid).SizeSquared()<=156*156)for(const auto& O:Pair.Value.Solid)if(!IsRollSolid(O) && !SameSolid(O,Box) && (O.Mid-Box.Mid).Size()<O.Half.Size()+Box.Half.Size()+M*1.5)Near.Add(&O);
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
        if(FillRoom)CartRoom.Init(0,NX*NY);
        if(FillRoom)for(const uint8 Bit:{uint8(1),uint8(2)})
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
    // Shown where she let go of it, the cart rolls to its place over RollLength seconds (0.8 m/s, at least 2 s),
    // turning from her heading to the row's as it goes. Each step is taken only if the cart's footprint there stays
    // CartRollClear from the player and from every resident; otherwise it holds where it is and tries again next
    // frame, so it never rolls into anyone. It is solid at each step where that closes no way (RollSolid), and its
    // parked solid replaces that once it stands in its place.
    // 0.32 m, past the corner of the 0.22 m padded solid each step adds (0.311 m off the footprint), so no one is ever
    // inside the solid it puts down.
    static constexpr double CartRollClear=.32;
    void ParkCart()
    {
        if(!Cart || PorterParked)return;
        auto* B=Blocks.Find({-12,4});
        const FSpindle* Stall=MothPitch();
        if(!B || !Stall)return;
        // Held before it may move at all (someone too near the parked place, or no way round it there): passable, as a
        // roll held by CartRollClear is below, so no step's solid stays up while it waits (gate round 11).
        if(!CartClear(*Stall) || !CartWay){DropRollSolid();return;}
        const double Now=StoryNow();
        if(CartShown && !CartRolling && ((CartAt-V(CartX,CartY)).Size()>.02 || FMath::Abs(CartYaw)>.5))
        {
            CartRolling=true;RollFrom=CartAt;RollYawFrom=CartYaw;RollDone=0.;RollLast=Now;
            RollLength=FMath::Max(2.,(CartAt-V(CartX,CartY)).Size()/.8);
            UE_LOG(LogTemp,Display,TEXT("MOTH porter cart rolls %.2f m to its place over %.1f s"),(CartAt-V(CartX,CartY)).Size(),RollLength);
        }
        if(CartRolling)
        {
            const double RollStep=FMath::Min(Now-RollLast,.1),RollTo=FMath::Min(RollDone+RollStep,RollLength);
            RollLast=Now;
            const double RollEase=FMath::SmoothStep(0.,1.,RollTo/RollLength);
            const V RollAt=FMath::Lerp(RollFrom,V(CartX,CartY),RollEase);
            const double RollYaw=FMath::Lerp(RollYawFrom,0.,RollEase);
            bool RollBlocked=CartGap(PorterLocal(*Stall,Here),RollAt.X,RollAt.Y,RollYaw)<CartRollClear;
            for(int I=0;I<Pawn->StreetPeople.Num() && !RollBlocked;++I)
                if(PorterResident(I) && CartGap(PorterLocal(*Stall,PorterResidentAt(I)),RollAt.X,RollAt.Y,RollYaw)<CartRollClear)RollBlocked=true;
            // Held, the cart is passable again, as it was before it rolled: round 14's block test at e19a818 held the
            // roll by the player at point 3 with its last step's solid up, and that solid closed her only way round
            // the player on her way back, so she gave up after 15 s held (on 3584aa2, with no solid, she went round).
            if(RollBlocked){DropRollSolid();return;}
            RollDone=RollTo;
            if(RollTo<RollLength)
            {
                // Solid where it is drawn, unless its solid there would close a way (CartLeavesWayAt): then it rolls
                // on through that step passable, as it was before it rolled at all.
                PutCart(RollAt.X,RollAt.Y,RollYaw,true);
                DropRollSolid();
                const FObstacle StepBox=CartBoxAt(*Stall,RollAt,RollYaw);
                if(CartLeavesWayAt(StepBox,false)){B->Solid.Add(StepBox);RollSolid=StepBox;RollSolidOn=true;}
                return;
            }
            CartRolling=false;
            UE_LOG(LogTemp,Display,TEXT("MOTH porter cart parked after rolling"));
        }
        DropRollSolid();
        PutCart(CartX,CartY,0.,true);
        B->Solid.Add(CartBox(*Stall));
        PorterParked=true;
        CartSign=CartNearSign(*Stall);CartSignRead=true;
    }
    void Walking(bool On)
    {
        if(!Porter.IsValid() || Porter->GetAnimationMode()!=EAnimationMode::AnimationSingleNode)return;
        auto* Want=On?PorterWalk:PorterGesture;
        if(PorterPlays!=Want){PorterPlays=Want;Porter->PlayAnimation(Want,true);}
    }
    // The holder as her hold log names it: player, vendor <index in Vendors>, or resident <index> <name> (the name
    // from the resident's round, spaces made underscores, Pil<index> when it has none).
    FString PorterHolderName(const FPorterHold& By)const
    {
        if(By.Kind==HeldByPlayer)return TEXT("player");
        if(By.Kind==HeldByVendor)return FString::Printf(TEXT("vendor %d"),By.Index);
        FString Name=Pawn->Rounds.IsValidIndex(By.Index)?Pawn->Rounds[By.Index].Name.TrimStartAndEnd().Replace(TEXT(" "),TEXT("_")):FString();
        if(Name.IsEmpty())Name=FString::Printf(TEXT("Pil%d"),By.Index);
        return FString::Printf(TEXT("resident %d %s"),By.Index,*Name);
    }
    // Where the one holding her stands (borough metres): the player, a vendor at their counter or a resident.
    V PorterHolderAt(const FPorterHold& By)const
    {
        if(By.Kind==HeldByVendor && Vendors.IsValidIndex(By.Index))return Vendors[By.Index].Foot;
        if(By.Kind==HeldByResident && Pawn->StreetPeople.IsValidIndex(By.Index))return PorterResidentAt(By.Index);
        return Here;
    }
    // Her schedule's stage times, from when she is seated less any time held: the table in Spindle.md. End[S] is when
    // stage S ends.
    struct FPorterTimes{double End[6]={};};
    FPorterTimes PorterStages()
    {
        const double Haul=(CartX-FarX)/PorterSpeed;        // walk in with the cart
        // The counter at -1.35 is east of the cart, so the distance is the magnitude of the gap.
        const double Carry=FMath::Abs(CartX+1.35)/PorterSpeed*1.2;   // from the cart to the counter
        const double Beat=ExchangeBeat();
        const double Table[]={Haul,Haul+1.5,Haul+1.5+Carry,Haul+1.5+Carry+Beat,Haul+1.5+Carry+Beat+Carry,Haul+1.5+Carry+Beat+Carry+Haul};
        FPorterTimes Times;
        for(int I=0;I<6;++I)Times.End[I]=Table[I];
        return Times;
    }
    // Where her schedule puts her at schedule time T, in pitch-local metres and degrees, with what moves with her: the
    // cart she pulls in stage 0, the ice she carries in stages 0 to 2. Past the end of stage 5 she is where it ends.
    FPorterPose PorterScheduled(double T,const FPorterTimes& Times)const
    {
        const double* Stages=Times.End;
        int Stage=0;
        while(Stage<6 && T>=Stages[Stage])++Stage;
        const double Haul=Stages[0],Carry=Stages[2]-Stages[1];
        double X=FarX,Y=WalkY,Yaw=0.;
        bool Pulling=false,Carrying=true;
        if(Stage==0){X=FMath::Lerp(FarX,CartX,T/Haul);Pulling=true;}
        else if(Stage==1){X=CartX;Y=FMath::Lerp(WalkY,1.95,(T-Stages[0])/1.5);Yaw=90.;}
        else if(Stage==2){X=FMath::Lerp(CartX,-1.35,(T-Stages[1])/Carry);Y=1.95;}
        else if(Stage==3){X=-1.35;Y=1.95;Yaw=-40.;Carrying=false;}
        else if(Stage==4){X=FMath::Lerp(-1.35,CartX,(T-Stages[3])/Carry);Y=1.95;Yaw=180.;Carrying=false;}
        else if(Stage==5){X=FMath::Lerp(CartX,FarX,(T-Stages[4])/Haul);Y=FMath::Lerp(1.95,WalkY,FMath::Min(1.,(T-Stages[4])/1.5));Yaw=180.;Carrying=false;}
        else {X=FarX;Y=WalkY;Yaw=180.;Carrying=false;}
        return {X,Y,Yaw,Pulling,Carrying};
    }
    // The offset her way round adds to her schedule's place at schedule time When: from From to To while she steps
    // out (her clock standing), To until Back, then eased out to nothing over Ease seconds of her schedule.
    static V RoundOffset(const FPorterRound& Round,double When)
    {
        if(!Round.On)return V::ZeroVector;
        if(Round.Stepped<1.)return Round.From+(Round.To-Round.From)*Round.Stepped;
        if(When<=Round.Back)return Round.To;
        return Round.To*FMath::Max(0.,1.-(When-Round.Back)/Round.Ease);
    }
    // A way round By, who stands at Who (borough metres) and has held her still for PorterRoundAfter seconds, from
    // schedule time Start, where she stands now (PorterPose, with the offset of any way round under way). Each offset
    // across the line she is walking, nearest first and on the side away from By first, is walked through in steps of
    // 0.1 m of her pace: out to it with her clock standing, on with it, and back from each Back in turn, every 0.25 s
    // of her schedule and at the last Back her leg allows, until one is clear; the easing back and PorterRoundTail
    // metres of her own path after it, up to the end of her leg, must be clear too. A step is clear when the hold's own
    // tests (StepNears, PorterSweeps, 0.45 m ahead, PorterRoundSlack more) pass against the player, By and every
    // vendor, when it leaves her 0.55 m and the cart and the ice PorterPad from the player and By, PorterRoundSlack
    // more (or no nearer than they are now), and when her place and points round the cart's and the ice's footprints
    // are ground Allowed() accepts, unless the same point on her own path at that moment is not, and when the whole cart
    // and the whole ice reach no deeper into any solid than on her own path then (PorterRectSink).
    // So that every frame of the plan passes PorterBlocked, the steps end at every corner of her path (a stage's end,
    // the end of stage 5's turn onto her walk line, where the easing starts and where it ends, and where her step out
    // ends): between corners her path is straight, and a frame's step there sweeps part of what a step of the plan
    // swept. A frame's step across a corner is cut at no corner, so steps across each one are tried in several
    // directions between the two it joins, as a frame that spans it takes it.
    // The offset is gone before stage 3 (the ice is set down at the counter); on her way out, from the turn at the end
    // of stage 3, it may last until she leaves, and she then leaves from beside her lane end (TendPorter). Residents
    // are not planned round: they step aside. The plan is only a choice of places: each frame's move is still tried
    // by PorterBlocked before she takes it.
    bool PorterPlanRound(const FSpindle& Stall,double Start,const FPorterHold& By,const V& Who)
    {
        const FPorterTimes Times=PorterStages();
        const double* Stages=Times.End;
        int First=0;
        while(First<6 && Start>=Stages[First])++First;
        if(First>=6)return false;
        // On her way in the offset must be gone by stage 3; on her way out it may last until she leaves, since the
        // end of her walk out is where she leaves the row and someone may stand by it. She is held in stage 3 only as
        // she turns to walk out (she stands still at the counter until then), so a hold there plans her way out.
        const bool Leaving=First>=3;
        const double Limit=First<3?Stages[2]:Stages[5],Tick=.1/PorterSpeed;
        const FPorterPose Own=PorterScheduled(Start,Times);
        V Dir(PorterScheduled(Start+.3,Times).X-Own.X,PorterScheduled(Start+.3,Times).Y-Own.Y);
        if(Dir.IsNearlyZero(1.e-4))Dir=V(PorterScheduled(Start+1.,Times).X-Own.X,PorterScheduled(Start+1.,Times).Y-Own.Y);
        if(Dir.IsNearlyZero(1.e-4))return false;
        const V Side=Left(Dir.GetSafeNormal());
        auto World=[&](const V& L){return Stall.Centre+Stall.Axis*L.X+Left(Stall.Axis)*L.Y;};
        // The people a plan keeps its distance from, each with how near she, and the cart and the ice, are now.
        struct FKeep{V At;double Body,Gap;};
        TArray<FKeep> Keep;
        for(const V& Person:{PorterLocal(Stall,Here),PorterLocal(Stall,Who)})
            Keep.Add(FKeep{Person,(Person-V(PorterPose.X,PorterPose.Y)).Size(),PorterBodyGap(Person,PorterPose)});
        TArray<V> Stands;
        for(const auto& Vendor:Vendors)Stands.Add(PorterLocal(Stall,Vendor.Foot));
        const double Away=Dot(PorterLocal(Stall,Who)-V(PorterPose.X,PorterPose.Y),Side)>0.?-1.:1.;
        const V Was=RoundOffset(PorterRound,Start);
        // Her place and points round the cart she pulls and the ice she carries, pitch-local.
        auto Points=[](const FPorterPose& P,TArray<V>& Into)
        {
            Into.Reset();
            Into.Add(V(P.X,P.Y));
            if(P.Pulls)for(const double Across:{-CartSide,CartSide})for(const double Length:{CartHandles,(CartHandles+CartTail)*.5,CartTail})
                Into.Add(V(P.X-1.25,P.Y)+V(Across,Length).GetRotated(90.));
            if(P.Carries)for(const double Length:{IceNear,IceFar})Into.Add(V(P.X,P.Y)+V(0.,Length).GetRotated(P.Yaw-90.));
        };
        // Allowed(Q,false) as it reads, against the solids within reach of the plan, gathered once.
        TArray<const FObstacle*> Near;
        const V Her=World(V(PorterPose.X,PorterPose.Y));
        for(const auto& Pair:Blocks)if(Pair.Value.LOD>=1)for(const auto& O:Pair.Value.Solid)
            if((O.Mid-Her).Size()<O.Half.Size()+PorterRoundAhead*PorterSpeed+6.)Near.Add(&O);
        auto Footing=[&](const V& Q)
        {
            if((!Cab && CoachBlocks(Q)) || FMath::Abs(Q.X)>East || FMath::Abs(Q.Y)>North)return false;
            for(const auto* O:Near)if(O->Contains(Q))return false;
            return true;
        };
        // How far the cart a pose pulls and the ice it carries reach into solid O, each 0 or less when clear of it.
        auto Sinks=[&](const FPorterPose& P,const FObstacle& O,double& CartIn,double& IceIn)
        {
            CartIn=P.Pulls?PorterRectSink(Stall,V(P.X-1.25,P.Y),90.,-CartSide,CartSide,CartHandles,CartTail,O):-1.;
            IceIn=P.Carries?PorterRectSink(Stall,V(P.X,P.Y),P.Yaw-90.,-IceSide,IceSide,IceNear,IceFar,O):-1.;
        };
        TArray<V> Mine,Ours;
        auto Free=[&](const FPorterPose& A,const FPorterPose& B,const FPorterPose& Path)
        {
            const V From(A.X,A.Y),To(B.X,B.Y);
            for(const FKeep& K:Keep)
            {
                if(StepNears(From,To,K.At,.45,.55+PorterRoundSlack) || PorterSweeps(A,B,K.At,.45,PorterPad+PorterRoundSlack))return false;
                if((To-K.At).Size()<FMath::Min(.55+PorterRoundSlack,K.Body) || PorterBodyGap(K.At,B)<FMath::Min(PorterPad+PorterRoundSlack,K.Gap))return false;
            }
            for(const V& Stand:Stands)if(StepNears(From,To,Stand,.45,.55+PorterRoundSlack))return false;
            Points(B,Mine);Points(Path,Ours);
            for(int I=0;I<Mine.Num();++I)if(!Footing(World(Mine[I])) && (!Ours.IsValidIndex(I) || Footing(World(Ours[I]))))return false;
            // The whole cart and the whole ice, not only those points: no deeper into any solid than on her own path.
            for(const auto* O:Near)
            {
                double CartIn,IceIn,CartWas,IceWas;
                Sinks(B,*O,CartIn,IceIn);
                if(CartIn<=0. && IceIn<=0.)continue;
                Sinks(Path,*O,CartWas,IceWas);
                if(CartIn>FMath::Max(CartWas,0.)+1.e-6 || IceIn>FMath::Max(IceWas,0.)+1.e-6)return false;
            }
            return true;
        };
        auto Shifted=[&](double When,const V& Lean){FPorterPose P=PorterScheduled(When,Times);P.X+=Lean.X;P.Y+=Lean.Y;return P;};
        // Her pose at schedule time When on a way round that holds To until Back and eases it out over Ease.
        auto Rounded=[&](double When,double Back,double Ease,const V& To){return Shifted(When,To*FMath::Clamp(1.-(When-Back)/Ease,0.,1.));};
        // The parts, before and after a corner, of the steps across it that are tried, in half steps of the plan.
        static constexpr double SpanBefore[]={1.,1.,1.,1.,.5,.25,.125},SpanAfter[]={.125,.25,.5,1.,1.,1.,1.};
        static constexpr int Spans=7;
        const double Brief=Tick*.5;
        // Is her walk on the way round from schedule time From to Upto clear, from pose Prior (moved on to where it
        // ends)? Steps of at most Tick, cut at every corner of her path in that time, with the steps across each corner.
        auto Walks=[&](double From,double Upto,double Back,double Ease,const V& To,FPorterPose& Prior)
        {
            double Corner[8];
            int Corners=0;
            for(const double C:{Stages[0],Stages[1],Stages[2],Stages[3],Stages[4],Stages[4]+1.5,Back,Back+Ease})
                if(Corners<8 && C>=From-1.e-9 && C<Upto-1.e-9)Corner[Corners++]=C;
            for(int K=0;K<Corners;++K)for(int J=0;J<Spans;++J)
            {
                const double Then=Corner[K]+SpanAfter[J]*Brief;
                if(!Free(Rounded(Corner[K]-SpanBefore[J]*Brief,Back,Ease,To),Rounded(Then,Back,Ease,To),PorterScheduled(Then,Times)))return false;
            }
            for(double At=From;At<Upto-1.e-9;)
            {
                double Then=FMath::Min(At+Tick,Upto);
                for(int K=0;K<Corners;++K)if(Corner[K]>At+1.e-9)Then=FMath::Min(Then,Corner[K]);
                const FPorterPose P=Rounded(Then,Back,Ease,To);
                if(!Free(Prior,P,PorterScheduled(Then,Times)))return false;
                Prior=P;At=Then;
            }
            return true;
        };
        for(const double Wide:PorterRoundWide)for(const double Sign:{Away,-Away})
        {
            const V To=Side*(Sign*Wide);
            const double Ease=Wide*PorterRoundEase/PorterSpeed;
            if(!Leaving && Start+Ease>Limit)continue;
            // Out to To, her clock standing.
            FPorterPose Prior=PorterPose;
            bool Clear=true;
            const int Outs=FMath::Max(1,FMath::CeilToInt((To-Was).Size()/.1));
            for(int K=1;K<=Outs && Clear;++K){const FPorterPose P=Shifted(Start,Was+(To-Was)*(double(K)/Outs));Clear=Free(Prior,P,Own);Prior=P;}
            // The corner where her step out ends and she walks on.
            if(Clear && (To-Was).Size()>.05)for(int J=0;J<Spans;++J)
            {
                const double Then=Start+SpanAfter[J]*Brief;
                if(!Free(Shifted(Start,To-(To-Was).GetSafeNormal()*(SpanBefore[J]*.05)),Shifted(Then,To),PorterScheduled(Then,Times))){Clear=false;break;}
            }
            if(!Clear)continue;
            // On with To, trying to ease back every 0.25 s of her schedule and at the last Back her leg allows: on her
            // way in with the offset gone at the counter, on her way out at the row's end, where she leaves with it.
            const double LastBack=FMath::Min(Leaving?Limit:Limit-Ease,Start+PorterRoundAhead);
            double Back=Start,Tried=-1.e9;
            while(Clear && Back<=LastBack+1.e-9)
            {
                if(Back-Tried>=.25-1.e-9 || Back>=LastBack-1.e-9)
                {
                    Tried=Back;
                    FPorterPose Trail=Prior;
                    if(Walks(Back,FMath::Min(Back+Ease+PorterRoundTail/PorterSpeed,Limit),Back,Ease,To,Trail))
                    {
                        PorterRound.From=Was;PorterRound.To=To;PorterRound.Stepped=0.;PorterRound.Back=Back;PorterRound.Ease=Ease;
                        PorterRound.Began=PorterWaitSince;PorterRound.Stage=PorterStage;PorterRound.By=By;PorterRound.On=true;
                        return true;
                    }
                }
                if(Back>=LastBack-1.e-9)break;
                const double Then=FMath::Min(Back+Tick,LastBack);
                Clear=Walks(Back,Then,1.e18,1.,To,Prior);
                Back=Then;
            }
        }
        return false;
    }
    // She leaves the row: hidden where she stands with the ice she carries, and with the cart if she still pulls it (it
    // was never parked, and is not left standing in the row), so leaving moves nothing into anyone. How is how she
    // left, for the block test (PorterLeftAs): end (at her lane end), off (beside it, a way round's offset still on),
    // short (short of it, PorterLeaveShort) or gaveup (after PorterHoldMost seconds held by one still holder).
    void PorterLeave(double Now,const TCHAR* How)
    {
        if(PorterRound.On && PorterRound.Stepped>=1.)
        {
            ++PorterRounds;
            UE_LOG(LogTemp,Display,TEXT("MOTH porter stepped round %s at stage %d after %.2f s"),*PorterHolderName(PorterRound.By),PorterRound.Stage,Now-PorterRound.Began);
        }
        PorterRound.On=false;
        if(PorterPose.Pulls && Cart && !PorterParked){Cart->DestroyComponent();Cart=nullptr;CartShown=false;}
        Porter->SetVisibility(false,true);PorterStage=-1;PorterGone=true;PorterWaiting=false;PorterLeftAs=How;
        UE_LOG(LogTemp,Display,TEXT("MOTH porter waits %d held %.1f s overlaps %d residents %d"),PorterWaits,PorterHeld,PorterOverlaps,PorterBrushes);
        UE_LOG(LogTemp,Display,TEXT("MOTH porter %s left"),*PorterName);
    }
    void TendPorter()
    {
        SeatPorter();
        StepAside();
        if(Cart && !PorterParked && (GMarketPhase==MarketMidday || PorterStage>=1 || PorterGone))ParkCart();
        if(Cart)if(const FSpindle* WayStall=MothPitch())TendCartWay(*WayStall);
        if(!Porter.IsValid() || PorterStage<0)return;
        const FSpindle* Stall=MothPitch();
        const double Now=StoryNow();
        const FPorterTimes Times=PorterStages();
        const double* Stages=Times.End;
        // Where her schedule puts her if she walks on this frame. That move is tried below before she takes it. While
        // she steps out to a way round (PorterRound) her clock stands, as in a hold.
        const double Lapse=Now-PorterLast;
        const bool Stepping=PorterRound.On && PorterRound.Stepped<1.;
        double T=Now-PorterStart-PorterHeld-(Stepping?Lapse:0.);
        int Stage=0;
        while(Stage<6 && T>=Stages[Stage])++Stage;
        // One stage a tick: a frame longer than a stage (a hitch, a stall, a breakpoint) would otherwise jump her over
        // it, and stage 3 is where the exchange starts and the ice is set down, stage 1 where the cart parks. She takes
        // the next stage from its start instead, and the time skipped is added to PorterHeld below when she moves (a
        // held frame already adds it), so the schedule runs on from there.
        double Skipped=0.;
        if(Stage>PorterStage+1){Skipped=T-Stages[PorterStage];T=Stages[PorterStage];Stage=PorterStage+1;}
        if(Stage>=6)
        {
            // A way round on her way out may last until she leaves (PorterPlanRound): she is past whoever she stepped
            // round, and leaves from beside her lane end, as clear of them as every step of it was.
            const double OffLane=FMath::Abs(PorterPose.Y-WalkY);
            const bool Beside=PorterRound.On && OffLane>=.01;
            if(Beside)
            {
                UE_LOG(LogTemp,Display,TEXT("MOTH porter leaves %.2f m off her lane end past %s at stage %d"),OffLane,*PorterHolderName(PorterRound.By),PorterRound.Stage);
            }
            PorterLeave(Now,Beside?TEXT("off"):TEXT("end"));
            return;
        }
        // Her schedule's place, with the offset of a way round under way, its step out moved on by this frame.
        FPorterRound RoundNow=PorterRound;
        if(Stepping)RoundNow.Stepped=FMath::Min(1.,RoundNow.Stepped+Lapse*PorterSpeed*PorterRoundPace/FMath::Max((RoundNow.To-RoundNow.From).Size(),.01));
        FPorterPose Pose=PorterScheduled(T,Times);
        const V Off=RoundOffset(RoundNow,T);
        Pose.X+=Off.X;Pose.Y+=Off.Y;
        const double X=Pose.X,Y=Pose.Y,Yaw=Pose.Yaw;
        const bool Pulling=Pose.Pulls,Carrying=Pose.Carries,Stride=Stage==0 || Stage==2 || Stage==4 || Stage==5 || Stepping;
        // She holds when that move, on any stage and in whatever direction it goes, would take her within reach of
        // someone or bring the cart she pulls or the ice she carries, turning with her, within PorterPad of them
        // (PorterBlocked), and before parking while the player stands within PorterClear of where the cart goes. A
        // held frame is added to PorterHeld and she stays where she is, so her positions stay the schedule's, later,
        // and nothing releases her into a person: after 3 s with the player by the cart's place she gives up only the
        // parking (the cart stays unparked; ParkCart tries again), and her next step is still checked like every
        // other. Residents in her way step aside (StepAside, from PorterInWay) before she comes near enough to hold,
        // so a resident holds her only while they cannot. Someone who stands still in her way she walks round
        // (PorterPlanRound) after PorterRoundAfter seconds, every step of it tried here like any other. With no one in
        // her way she is never held and the schedule runs as the table in Spindle.md gives it.
        const V Next=Stall?Stall->Centre+Stall->Axis*X+Left(Stall->Axis)*Y:PorterAt;
        const V Aim(Pose.X-PorterPose.X,Pose.Y-PorterPose.Y);
        if(!Aim.IsNearlyZero(1.e-6))PorterAim=Aim.GetSafeNormal();
        uint32 Way=0,Bay=0;
        if(Stall)PorterInWay(*Stall,PorterAt,Next,PorterPose,Pose,Way,Bay);
        const FPorterHold By=Stall?PorterBlocked(*Stall,PorterAt,Next,PorterPose,Pose):FPorterHold();
        const bool Blocked=By.Kind!=HeldByNoOne;
        // The resident she holds for steps aside too, even where the 2 m sweep, sampled at other points, just misses
        // them: a resident who stopped at its edge would otherwise hold her for as long as they stand there.
        if(By.Kind==HeldByResident && By.Index<VeyResidents)Way|=1u<<By.Index;
        // The 3 s run from when the cart's place was first not clear, not from the start of a hold that may have
        // begun for someone in her way, so a hold for a resident at the end of the haul does not use up the parking hold.
        const bool ParkWait=Stall && PorterStage==0 && Stage>=1 && !CartClear(*Stall);
        if(!ParkWait)PorterParkSince=0.;
        else if(PorterParkSince<=0.)PorterParkSince=Now;
        const bool Parking=ParkWait && Now-PorterParkSince<=3.;
        const bool Waiting=Blocked || Parking;
        // Who holds her this frame: whoever her move comes too near, else the player by the cart's place. Each run of
        // frames with one holder logs 'MOTH porter held by <holder> at stage <the stage she holds in> for <s> s' when
        // the holder changes or the hold ends, so a hold's lines add up to what it put on PorterHeld.
        const FPorterHold Holder=Blocked?By:Waiting?FPorterHold{HeldByPlayer,-1}:FPorterHold();
        if(PorterWaiting && (Holder.Kind!=PorterBy.Kind || Holder.Index!=PorterBy.Index))
        {
            UE_LOG(LogTemp,Display,TEXT("MOTH porter held by %s at stage %d for %.2f s"),*PorterHolderName(PorterBy),PorterStage,PorterByFor);
            PorterByFor=0.;
        }
        if(Waiting){if(!PorterWaiting){++PorterWaits;PorterWaitSince=Now;}PorterHeld+=Lapse;PorterByFor+=Lapse;PorterBy=Holder;}
        else
        {
            // Stepping out to a way round, her clock stands as in a hold.
            if(Stepping)PorterHeld+=Lapse;
            if(PorterWaiting)UE_LOG(LogTemp,Display,TEXT("MOTH porter waits %d held %.1f s"),PorterWaits,PorterHeld);
            if(Skipped>0.)
            {
                PorterHeld+=Skipped;
                UE_LOG(LogTemp,Display,TEXT("MOTH porter long frame skipped %.2f s into stage %d"),Skipped,Stage);
            }
        }
        // A holder who has stood still (within PorterStillMove): after PorterRoundAfter seconds of one hold she looks
        // for a way round them, again every PorterRoundRetry seconds while none is clear. Their holds add up over a
        // walk (PorterStillHeld), however often a way round or a step between holds breaks them, until another holds her
        // or they move: after PorterRestAfter seconds of them she sets the ice down on the cart (hidden from her hands; it
        // is still reckoned where she would carry it, so taking it up again moves nothing), and after PorterHoldMost
        // seconds she gives up her round and leaves where she stands. On her way out, within PorterLeaveShort of her lane
        // end, she leaves short of it as soon as she finds no way round (the mirror of PorterSeatPast on her way in).
        // Leaving moves nothing (she, and the cart she pulls, are hidden where they stand), so it ends a hold safely.
        const TCHAR* Leaves=nullptr;
        if(Blocked && Stall)
        {
            const V Who=PorterHolderAt(By);
            const bool Same=By.Kind==PorterStillBy.Kind && By.Index==PorterStillBy.Index && (Who-PorterStillAt).Size()<=PorterStillMove;
            if(!Same){PorterStillBy=By;PorterStillAt=Who;PorterStillHeld=0.;}
            if(!PorterWaiting || !Same){PorterStillSince=Now;PorterRoundNext=0.;PorterRoundMissed=false;}
            else if(Now-PorterStillSince>=PorterRoundAfter && Now>=PorterRoundNext)
            {
                PorterRoundNext=Now+PorterRoundRetry;
                if(PorterPlanRound(*Stall,Now-PorterStart-PorterHeld,By,Who))
                {
                    UE_LOG(LogTemp,Display,TEXT("MOTH porter steps round %s at stage %d by %.2f m, back at %.1f s"),*PorterHolderName(By),PorterStage,PorterRound.To.Size(),PorterRound.Back);
                }
                else
                {
                    if(!PorterRoundMissed)
                    {
                        PorterRoundMissed=true;
                        UE_LOG(LogTemp,Display,TEXT("MOTH porter finds no way round %s at stage %d"),*PorterHolderName(By),PorterStage);
                    }
                    if(PorterStage>=3 && PorterPose.X<=FarX+PorterLeaveShort)
                    {
                        UE_LOG(LogTemp,Display,TEXT("MOTH porter leaves short of her lane end by %.2f m for %s at stage %d"),PorterPose.X-FarX,*PorterHolderName(By),PorterStage);
                        Leaves=TEXT("short");
                    }
                }
            }
            PorterStillHeld+=Lapse;
            if(!PorterResting && PorterPose.Carries && PorterStillHeld>=PorterRestAfter)
            {
                PorterResting=true;++PorterRests;
                if(IceCarried)IceCarried->SetVisibility(false);
                UE_LOG(LogTemp,Display,TEXT("MOTH porter sets the ice down for %s at stage %d after %.2f s"),*PorterHolderName(By),PorterStage,PorterStillHeld);
            }
            if(!Leaves && PorterStillHeld>=PorterHoldMost)
            {
                UE_LOG(LogTemp,Display,TEXT("MOTH porter gives up her round for %s at stage %d after %.2f s held"),*PorterHolderName(By),PorterStage,PorterStillHeld);
                Leaves=TEXT("gaveup");
            }
        }
        if(Leaves)
        {
            // The hold ends as she leaves: its lines first, so they still add up to what it put on her clock.
            UE_LOG(LogTemp,Display,TEXT("MOTH porter held by %s at stage %d for %.2f s"),*PorterHolderName(PorterBy),PorterStage,PorterByFor);
            UE_LOG(LogTemp,Display,TEXT("MOTH porter waits %d held %.1f s"),PorterWaits,PorterHeld);
            PorterByFor=0.;PorterLast=Now;
            PorterLeave(Now,Leaves);
            return;
        }
        PorterWaiting=Waiting;
        PorterLast=Now;
        if(PorterHuman && Porter.IsValid())
        {
            // The pace of the stage she walks (PorterScheduled), of her step round someone, or none.
            const double Pace=Waiting?0.:Stepping?PorterSpeed*PorterRoundPace:Stage==0 || Stage==5?PorterSpeed:Stage==1?(WalkY-1.95)/1.5:Stage==2 || Stage==4?PorterSpeed/1.2:0.;
            const FPorterPose& Drawn=Waiting?PorterPose:Pose;
            PorterMoves(Porter.Get(),Pace,Drawn.Pulls,Drawn.Carries && !(Waiting && PorterResting),Drawn.Yaw,Now);
        }
        else Walking(Stride && !Waiting);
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
            Porter->SetRelativeTransform(PorterGround(X,Y,Yaw-90.));
            PorterAt=Next;
            PorterPose=Pose;
            // While she pulls the cart her hands are on its handles, so the block rides in the bed (DrawCart draws it
            // there) and the one in her hands is shown only once she lets go. The sweeps still reckon it where she would
            // carry it, as before. Round 13's film showed it floating at her chest while she pulled.
            if(IceCarried)IceCarried->SetVisibility(Carrying && !Pulling);
            if(Pulling && Cart)PutCart(X-1.25,Y,90.,true);
            if(PorterResting){PorterResting=false;UE_LOG(LogTemp,Display,TEXT("MOTH porter takes the ice up at stage %d"),PorterStage);}
            // Her way round: the step out moves on with her, and once she is back on her own path it is done.
            PorterRound.Stepped=RoundNow.Stepped;
            if(PorterRound.On && PorterRound.Stepped>=1. && T>=PorterRound.Back+PorterRound.Ease)
            {
                PorterRound.On=false;++PorterRounds;
                UE_LOG(LogTemp,Display,TEXT("MOTH porter stepped round %s at stage %d after %.2f s"),*PorterHolderName(PorterRound.By),PorterRound.Stage,Now-PorterRound.Began);
            }
        }
        if(Stall)
        {
            // Overlap frames, held or not: someone within 0.45 m of where she stands, or within the player's 0.22 m
            // padding of the ice she carries or of the cart wherever it is shown. The player in PorterOverlaps (the
            // scripted block test), residents in PorterBrushes; a resident she brushes also steps aside (Way). Counted
            // once an engine frame: TendMoth can run more than once in one (Stream(true) calls FocusStock(true), and
            // the spindle check's greeting test calls TendMoth twice). Way is marked on every call, since PorterWay
            // below takes this call's Way. Her clock, her holds and StepAside need no such guard: each advances by
            // the wall-clock time since its last call (PorterLast, PorterAsideLast), so a second call in the same
            // frame adds only the moments between the two.
            const bool CountsNow=PorterCounted!=GFrameCounter;
            PorterCounted=GFrameCounter;
            auto Touches=[&](const V& Who)
            {
                const V L=PorterLocal(*Stall,Who);
                return (Who-PorterAt).Size()<.45 || PorterBodyGap(L,PorterPose)<.22 || (Cart && CartShown && CartGap(L,CartAt.X,CartAt.Y,CartYaw)<.22);
            };
            for(int I=0;I<Pawn->StreetPeople.Num();++I)if(PorterResident(I) && Touches(PorterResidentAt(I)))
            {
                if(CountsNow)++PorterBrushes;
                if(I<VeyResidents)Way|=1u<<I;
            }
            if(CountsNow && Touches(Here))++PorterOverlaps;
        }
        PorterWay=Way;PorterBay=Bay;
    }
