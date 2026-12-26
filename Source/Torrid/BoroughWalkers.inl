// Four pairs have business on the same pavement: Della and Ossa compare
// linen, Kelm and Sela weigh samples, Viri brings Elva a dye swatch, and
// Tess checks Nessa's apothecary delivery. A pair reserves a single route.
namespace VeyMetro
{
static int DeliveryPartner(int Index)
{
    constexpr int Partners[][2]={{1,2},{4,21},{7,19},{11,16}};
    for(const auto& Pair:Partners)
    {
        if(Pair[0]==Index)return Pair[1];
        if(Pair[1]==Index)return Pair[0];
    }
    return INDEX_NONE;
}

// Signed metres along this walk. Shops are to the left, kerb furniture to
// the right. Choose a display bay to one side of the door, never the door.
static double ErrandAt(const FBrick& Block,V A,V B,int I,double& Merit)
{
    constexpr int Trade[]={3,7,7,3,2,3,7,1,1,4,4,4,2,3,1,3,4,6,2,1,6,6};
    static_assert(UE_ARRAY_COUNT(Trade)==VeyResidents);
    const V Axis=(B-A).GetSafeNormal(),Normal=Left(Axis);
    const double Length=(B-A).Size();
    double Target=0.;
    Merit=0.;
    auto Consider=[&](V At,bool Shop,double Bias)
    {
        const double Along=Dot(At-A,Axis),Reach=Dot(At-A,Normal)*(Shop?1.:-1.);
        if(Along<.38 || Along>Length-.38 || Reach<.72 || Reach>2.94)return;
        const double Value=Bias+FMath::Abs(Along-Length*.5)*.52-FMath::Abs(Reach-1.15);
        if(Value>Merit){Merit=Value;Target=Shop?Along:-Along;}
    };
    // A pitch has facing walks on both sides. A negative stop turns
    // the resident towards the stock on the right of their booked path.
    for(const auto& Pitch:Block.Pitches)
    {
        const V Mid=(A+B)*.5;
        if(FMath::Abs(Dot(Axis,Pitch.Axis))<.999 || (Pitch.Centre-Mid+Normal*2.47).Size()>.01)continue;
        const int Client[]={6,1,7,2};
        Merit=Trade[I]==Client[Pitch.Trade]?124.:66.;
        return -Length*.5;
    }
    for(const auto& L:Block.Lots)
    {
        if(Dot(Axis,L.X)<.985 || (L.Front-A).SizeSquared()>1600.)continue;
        for(double Side:{-1.,1.})
            Consider(L.Front+L.X*(Side*L.Width*.254),true,L.Kind==Trade[I]?76.:14.);
    }
    // Handcarts, municipal chit dispensers and gauge cabinets are distinct
    // footprints in BoroughKerbs. Only match the low counters at this kerb.
    for(const auto& Counter:Block.Solid)
    {
        if(Dot(Counter.X,Axis)<.985 || (Counter.Mid-A).SizeSquared()>900.)continue;
        const bool Cart=Counter.Half.Equals(V(1.6835,.7765),.002);
        const bool Ticket=Counter.Half.Equals(V(.8105,.6305),.002);
        const bool Meter=Counter.Half.Equals(V(.789,.497),.002);
        if(!Cart && !Ticket && !Meter)continue;
        const bool Match=Cart?(I==17 || I==20 || I==8):Ticket?(I==13 || I==6 || I==15):(I==0 || I==3 || I==12 || I==18);
        Consider(Counter.Mid-Axis*(Cart?.346:0.),false,Match?90.:19.);
    }
    return Target;
}
}

bool ATidePawn::MetroWalker(int I,FJobLeg& Leg,FRoundPose& Pose,FVector& Relative)
{
    using namespace VeyMetro;
    if(!Region)return false;
    auto& R=*Region;
    if(Winders.IsValidIndex(I))Winders[I].Left=0.;
    if(R.ServePerson(I,Leg,Pose,Relative)){if(Winders.IsValidIndex(I) && Winders[I].Spring)RestWinder(I);return true;}
    if(R.Floor==102)
    {
        if(I>=6)return false;
        bool South=I<3;
        Z At=Anchor+Z((I%3-1)*667.,South?652.:1618.,0.);
        Z Dir(0,South?1.:-1.,0);
        Leg.Points={At,At+Dir*100};Leg.Distances={0.,100.};Leg.Hold=3600;
        Pose=FRoundPose();Pose.Base=At;Pose.Yaw=South?90.:-90.;
        Pose.Stationary=true;Pose.Seconds=Clock+I*13.4;
        Pose.Work=.57f+.26f*FMath::Sin(Clock*.641+I);
        Relative=Anchor+Z(R.In,1.64)*100.-Pose.Base;
        return true;
    }
    static const bool Lane=VeyStreets();
    if(Lane && R.Floor==0 && R.Home.Lane==HallLane::Tea)
    {
        LanePeople::FAct Act;
        if(!LanePeople::InShop(I,Clock,Act))return false;
        LanePeople::Give(Act,Leg,Pose,[&](V Q){return Anchor+Z(Q,0.)*100.;});
        Relative=Anchor+Z(R.In,1.64)*100.-Pose.Base;
        return true;
    }
    if(R.Floor>=0)return false;
    if(Lane && LanePeople::InQueue(I))
    {
        // Five of the street's people leave their errands while the tap is in sight.
        const double Away=(R.Here-LanePeople::Tap()).Size();
        const bool Here=Away<(R.TapLine?84.:76.);
        if(I==LanePeople::Queue[4])R.TapLine=Here;
        if(Here)
        {
            if(R.Paths[I].Key!=R.Paths[I].Value){R.Paths[I].Key=R.Paths[I].Value=V::ZeroVector;R.ErrandStops[I]=0.;RestWinder(I);}
            LanePeople::Give(LanePeople::AtTap(I,Clock),Leg,Pose,[&](V Q){return Anchor+Z(Q-R.Shift,Height(Q)+.14)*100.;});
            Relative=Anchor+Z(R.Here-R.Shift,R.Ground+1.64)*100.-Pose.Base;
            return true;
        }
    }
    const int Mate=DeliveryPartner(I);
    const bool Paired=Mate!=INDEX_NONE;
    const int Lead=Paired?FMath::Min(I,Mate):I;
    // PoseCitizens visits indices in order. The lower index books both
    // slots together, including on the first tick after a tram journey.
    auto& Walkway=R.Paths[I];
    if(I==Lead && ((Walkway.Key-Walkway.Value).Size()<4 ||
        ((Walkway.Key+Walkway.Value)*.5-R.Here).Size()>52.))
    {
        double Best=1.e9;
        Walkway.Key=Walkway.Value=V::ZeroVector;
        R.ErrandStops[I]=0.;
        RestWinder(I);
        if(Paired)R.Paths[Mate]=Walkway;
        for(const auto& Pair:R.Blocks)
        for(const auto& Route:Pair.Value.Pavements)
        {
            const V D=Route.Value-Route.Key;
            const V Delta=R.Here-Route.Key;
            double Score=(Delta-D*FMath::Clamp(Dot(Delta,D)/D.SizeSquared(),0.,1.)).SizeSquared();
            if(Score>=Best+125.)continue;
            bool Taken=false;
            for(auto& Used:R.Paths)if(Used.Key.Equals(Route.Key,.01)){Taken=true;break;}
            if(Taken)continue;
            double Merit=0.;
            const double Stop=Paired?0.:ErrandAt(Pair.Value,Route.Key,Route.Value,I,Merit);
            if(Paired)
            {
                // Prefer room for a customer and a porter to arrive from
                // the street. A post or stall can split an otherwise clear bay.
                const V Axis=D.GetSafeNormal(),Mid=(Route.Key+Route.Value)*.5;
                const FObstacle Approach{Mid-Left(Axis)*1.61,Axis,V(1.19,1.84)};
                for(const auto& Other:R.Blocks)
                {
                    if(Other.Value.LOD<1 || (Other.Value.Site-Mid).SizeSquared()>156.*156.)continue;
                    bool Occupied=false;
                    for(const auto& O:Other.Value.Solid)
                    {
                        if((O.Mid-Mid).SizeSquared()>196. && O.Half.Size()<8.)continue;
                        if(Overlaps(Approach,O)){Occupied=true;break;}
                    }
                    if(Occupied){Score+=1320.;break;}
                }
                for(const auto& Doorway:Pair.Value.Lots)
                    if((Doorway.Front-Mid).SizeSquared()<3.3){Score+=140.;break;}
            }
            Score-=Merit;
            if(Score<Best){Best=Score;Walkway=Route;R.ErrandStops[I]=Stop;}
        }
        if(Paired)
        {
            R.Paths[Mate].Key=Walkway.Value;
            R.Paths[Mate].Value=Walkway.Key;
        }
    }
    if(Walkway.Key==Walkway.Value)return false;
    V A=Walkway.Key,B=Walkway.Value;
    const V Axis=(B-A).GetSafeNormal();
    const double Stop=R.ErrandStops[I];
    bool Reversed=I!=Lead;
    if(Paired)
    {
        B=(A+B)*.5-Axis*.77;
        Leg.Partner=Mate;
    }
    else if(Stop!=0.)
    {
        // Keep the longer approach, so they travel a full shop width
        // between a delivery and their return to the public thoroughfare.
        const V Counter=A+Axis*FMath::Abs(Stop);
        Reversed=FMath::Abs(Stop)<(B-A).Size()*.5;
        if(Reversed)A=B;
        B=Counter;
    }
    const double Length=(B-A).Size();
    const double SpeedM=Rounds[Lead].Speed*.01;
    const double Ease=FMath::Min(.51,Length/(SpeedM*3.));
    const double Span=Length/SpeedM+Ease;
    const double MeetingHold=10.4+Lead%5;
    const double HomeWait=2.85+.81*(Lead%4);
    const double AtWork=Paired?MeetingHold:4.6+1.19*(I%5);
    const double Period=2.*Span+AtWork+HomeWait;
    // Offset the meetings, but keep both halves of a transaction in step.
    const double Offset=Paired?(Lead==1?.30:Lead==4?.74:Lead==7?.09:.54):FMath::Fmod(.61803399*(I+1),1.);
    // The courier arrives first, stays through the exchange, then waits
    // while the recipient moves off. The full cycle remains identical.
    const double Early=(Paired && I==Lead)?.63:0.;
    const double Late=(Paired && I==Lead)?.52:0.;
    // A Dryhand that ran down, or stood to speak, is late by that much for good.
    const double Lost=!Paired && Winders.IsValidIndex(I)?Winders[I].Behind+Winders[I].Wait:0.;
    double Time=FMath::Fmod(FMath::Fmod(double(Clock)-Lost+Period*Offset+Early,Period)+Period,Period);
    const double ForwardHold=AtWork+Early+Late;
    const bool Returning=Time>=Span+ForwardHold;
    if(Returning){Swap(A,B);Time-=Span+ForwardHold;}
    const double Hold=Returning?HomeWait-Early-Late:ForwardHold;
    const double Remaining=FMath::Max(Span-Time,0.);
    const double Travel=Time<Ease?SpeedM*.5*Time*Time/Ease:
        Remaining<Ease?Length-SpeedM*.5*Remaining*Remaining/Ease:SpeedM*(Time-.5*Ease);
    const V XY=A+(B-A)*(Travel/Length);
    const double H=Height(XY)+.14;
    auto World=[&](V Q){return Anchor+Z(Q-R.Shift,H)*100.;};
    Leg.Points={World(A),World(B)};Leg.Distances={0.,Length*100.};Leg.Hold=Hold;
    Pose=FRoundPose();Pose.Base=World(XY);
    Pose.Travel=Travel*100;Pose.Yaw=Z(B-A,0).Rotation().Yaw;
    Pose.Seconds=Time;Pose.Walk=FMath::Clamp(FMath::Min(Time,Remaining)/Ease,0.,1.);
    if(Time>=Span)
    {
        Pose.Seconds=Time-Span;Pose.Stationary=true;
        const bool Meeting=Paired && !Returning;
        // A transaction needs no arrival turn. Else use two quarter turns
        // with a working pause between, always looking toward the counter.
        const bool Shop=Returning?(I%3!=0):Stop>=0.;
        const double Direction=((Shop!=Reversed)!=Returning)?1.:-1.;
        Leg.Ease=Meeting?1.31:.73;
        Leg.Facing=Direction*(Meeting?180.:90.);
        const double Arrive=FMath::SmoothStep(0.,Leg.Ease,Pose.Seconds);
        const double Leave=FMath::SmoothStep(Hold-Leg.Ease,Hold,Pose.Seconds);
        Pose.Yaw+=Leg.Facing*((Meeting?0.:Arrive)+Leave);
        const double Still=Arrive*(1.-Leave);
        if(Meeting)
        {
            Leg.Start=Early;
            const double Shared=Pose.Seconds-Early;
            Pose.Chat=FMath::SmoothStep(0.,.64,Shared)*(1.-FMath::SmoothStep(MeetingHold-1.31,MeetingHold,Shared));
            // Both have the same local clock. One displays a sample while
            // the other takes the speaking turn, then the roles reverse.
            const double Show=FMath::Sin(Shared*1.54+I+Mate)*(I<Mate?1.:-1.);
            Pose.Work=Pose.Chat*FMath::SmoothStep(-.42,.65,Show);
        }
        else
        {
            Pose.Work=Still*(Returning?.32:1.);
            if(Winders.IsValidIndex(I) && Arrive>=1.)Winders[I].Left=FMath::Max(0.,Hold-Leg.Ease-Pose.Seconds);
        }
    }
    Relative=Anchor+Z(R.Here-R.Shift,R.Ground+1.64)*100.-Pose.Base;
    return true;
}
