// Who is on Hall Lane when -VeyStreets is on: a queue at the public tap, and the keeper and customers of the tea shop.
// One cup each, so whoever has drunk walks round and joins the end again.
// Every pose comes from the clock alone, so a film, a pause and a reload all show the same thing.
namespace VeyMetro::LanePeople
{
    using namespace HallLane;
    // None of these is half of a delivery pair or a service attendant (15, 18 and 6).
    constexpr int Queue[]={8,9,10,12,13};
    constexpr int Keeper=14,Payer=17,Waiter=0,Drinker=20;
    constexpr double Turn=17.,Gap=.9,Pivot=.95,Speed=.92;    // seconds at the tap, metres between two, seconds to turn, metres a second

    struct FTrack
    {
        TArray<V> P;TArray<double> S;
        // Corners are cut four times, so a turn is walked and not snapped.
        FTrack(TArray<V> Q)
        {
            for(int Pass=0;Pass<4;++Pass)
            {
                TArray<V> R;R.Add(Q[0]);
                for(int K=0;K+1<Q.Num();++K)
                {
                    if(K>0)R.Add(Q[K]*.75+Q[K+1]*.25);
                    if(K+2<Q.Num())R.Add(Q[K]*.25+Q[K+1]*.75);
                }
                R.Add(Q[Q.Num()-1]);Q=R;
            }
            P=Q;double D=0.;S.Add(0.);
            for(int K=1;K<P.Num();++K){D+=(P[K]-P[K-1]).Size();S.Add(D);}
        }
        double Length()const{return S[S.Num()-1];}
        V At(double D)const
        {
            if(D<=0.)return P[0];
            for(int K=1;K<P.Num();++K)if(D<S[K])return P[K-1]+(P[K]-P[K-1])*((D-S[K-1])/FMath::Max(1.e-6,S[K]-S[K-1]));
            return P[P.Num()-1];
        }
        double Yaw(double D)const{const V W=At(D+.38)-At(D-.27);return FMath::RadiansToDegrees(FMath::Atan2(W.Y,W.X));}
    };
    struct FAct{TArray<V> Path;V Here{0.,0.};double Yaw=0.,Travel=0.,Walk=0.,Seconds=0.,Hold=0.,Turn=0.,Ease=0.,Work=0.;bool Still=true;};

    static double Between(double A,double B){double D=FMath::Fmod(B-A,360.);return D>180.?D-360.:D<-180.?D+360.:D;}
    static double Takes(double Length){return Length/Speed+FMath::Min(.51,Length/(Speed*3.));}
    // From A to B metres along a track, T seconds after setting off.
    static FAct Walk(const FTrack& W,double A,double B,double T)
    {
        const double Length=B-A,Ease=FMath::Min(.51,Length/(Speed*3.)),Left=FMath::Max(0.,Takes(Length)-T);
        const double D=T<Ease?Speed*.5*T*T/Ease:Left<Ease?Length-Speed*.5*Left*Left/Ease:Speed*(T-.5*Ease);
        FAct Out;Out.Still=false;Out.Travel=D;Out.Here=W.At(A+D);Out.Yaw=W.Yaw(A+D);Out.Seconds=T;
        Out.Walk=FMath::Clamp(FMath::Min(T,Left)/Ease,0.,1.);
        Out.Path.Add(W.At(A));for(int K=0;K<W.P.Num();++K)if(W.S[K]>A+.02 && W.S[K]<B-.02)Out.Path.Add(W.P[K]);
        Out.Path.Add(W.At(B));return Out;
    }
    // Arrive facing In, turn to Face, stand, and turn to Out before leaving.
    static FAct Stand(const V& At,double In,double Face,double Away,double T,double Hold,double Work)
    {
        FAct Out;Out.Here=At;Out.Path.Add(At);Out.Path.Add(At+V(FMath::Cos(FMath::DegreesToRadians(Face)),FMath::Sin(FMath::DegreesToRadians(Face))));
        const double A=Between(In,Face),B=Between(Face,Away);const bool First=T<Hold*.5;
        const double Came=FMath::SmoothStep(0.,Pivot,T),Goes=FMath::SmoothStep(Hold-Pivot,Hold,T);
        Out.Yaw=In+A*(FMath::Abs(A)<.5?1.:Came)+B*(FMath::Abs(B)<.5?0.:Goes);
        Out.Turn=First?A:B;Out.Ease=FMath::Abs(Out.Turn)<.5?0.:Pivot;Out.Seconds=T;Out.Hold=Hold;
        Out.Work=Work*Came*(1.-Goes);return Out;
    }

    static V Tap(){return At(89.17,-5.23);}
    static bool InQueue(int I){for(int Q:Queue)if(Q==I)return true;return false;}
    static FAct AtTap(int I,double Clock)
    {
        // Walked towards the tap. The tail is Tail metres back.
        static const FTrack Line({At(93.35,-3.72),At(91.2,-3.62),Tap()});
        static const FTrack Off({Tap(),At(90.55,-5.45),At(91.45,-6.5),At(91.6,-8.3)});
        static const double End=Line.Length(),Tail=End-4*Gap;
        static const FTrack Round({At(91.6,-8.3),At(92.75,-8.),At(93.5,-5.6),At(93.5,-3.85),Line.At(Tail)});
        int N=0;while(Queue[N]!=I)++N;
        const double Now=Clock/Turn,T=(Now-FMath::FloorToDouble(Now))*Turn;
        const int Place=3-int(FMath::Fmod(FMath::FloorToDouble(Now)+N,5.));    // 3 to 0 in the line, then -1: gone round
        if(Place>=0)
        {
            // The line closes up one after another, not all at once.
            const double Begin=1.35+.5*Place,A=End-(Place+1)*Gap,B=A+Gap,Span=Takes(Gap);
            const double Was=Line.Yaw(A),Is=Line.Yaw(B);
            if(T<Begin)return Stand(Line.At(A),Place==3?Round.Yaw(Round.Length()):Was,Was,Was,T,99.,0.);
            if(T<Begin+Span)return Walk(Line,A,B,T-Begin);
            const double Held=T-Begin-Span,Hold=Turn-Begin-Span;
            if(Place)return Stand(Line.At(B),Is,Is,Is,Held,99.,0.);
            return Stand(Line.At(B),Is,Is,Off.Yaw(0.),Held,Hold,1.);
        }
        const double Out=Takes(Off.Length()),Home=Takes(Round.Length()),Rest=Turn-Out-Home,AwayYaw=Off.Yaw(Off.Length());
        if(T<Out)return Walk(Off,0.,Off.Length(),T);
        if(T<Out+Rest)return Stand(Off.At(99.),AwayYaw,AwayYaw,Round.Yaw(0.),T-Out,Rest,.8);
        return Walk(Round,0.,Round.Length(),T-Out-Rest);
    }
    // Room metres, the floor of LaneTeaRoom: the counter is at X 1.95 and the door at Y 0.
    static bool InShop(int I,double Clock,FAct& Out)
    {
        if(I==Payer){Out=Stand(V(1.16,7.0),0.,0.,0.,FMath::Fmod(Clock,900.)+Pivot,2000.,.7);return true;}
        if(I==Waiter){Out=Stand(V(.3,5.9),52.,52.,52.,FMath::Fmod(Clock+3.,900.)+Pivot,2000.,0.);return true;}
        if(I==Drinker){Out=Stand(V(-2.1,5.2),180.,180.,180.,FMath::Fmod(Clock+7.,900.)+Pivot,2000.,.75);return true;}
        if(I!=Keeper)return false;
        // He stands at the near end most of the time, in view of the door: the cups, the first urn, the till, and back again.
        static const FTrack Up({V(2.92,3.45),V(2.92,7.35)}),Down({V(2.92,7.35),V(2.92,3.45)});
        constexpr double KeeperStops[]={0.,1.05,3.9};constexpr double Holds[]={11.,9.,4.5};
        const double A=Takes(KeeperStops[1]),B=Takes(KeeperStops[2]-KeeperStops[1]),C=Takes(KeeperStops[2]);
        double T=FMath::Fmod(Clock,Holds[0]+A+Holds[1]+B+Holds[2]+C);
        if(T<Holds[0]){Out=Stand(Up.At(0.),-90.,180.,90.,T,Holds[0],1.);return true;}T-=Holds[0];
        if(T<A){Out=Walk(Up,0.,KeeperStops[1],T);return true;}T-=A;
        if(T<Holds[1]){Out=Stand(Up.At(KeeperStops[1]),90.,180.,90.,T,Holds[1],.6);return true;}T-=Holds[1];
        if(T<B){Out=Walk(Up,KeeperStops[1],KeeperStops[2],T);return true;}T-=B;
        if(T<Holds[2]){Out=Stand(Up.At(KeeperStops[2]),90.,180.,-90.,T,Holds[2],1.);return true;}T-=Holds[2];
        Out=Walk(Down,0.,KeeperStops[2],T);return true;
    }
    // Into what PoseCitizens reads. World turns a point of the act into centimetres.
    template<class F> static void Give(const FAct& Act,FJobLeg& Leg,FRoundPose& Pose,F World)
    {
        Leg.Points.Reset();Leg.Distances.Reset();double D=0.;
        for(int K=0;K<Act.Path.Num();++K)
        {
            if(K)D+=(Act.Path[K]-Act.Path[K-1]).Size()*100.;
            Leg.Points.Add(World(Act.Path[K]));Leg.Distances.Add(D);
        }
        Leg.Ease=Act.Ease;Leg.Facing=Act.Turn;Leg.Hold=Act.Hold;
        Pose=FRoundPose();Pose.Base=World(Act.Here);Pose.Yaw=Act.Yaw;Pose.Travel=Act.Travel*100.;Pose.Walk=Act.Walk;
        Pose.Seconds=Act.Seconds;Pose.Stationary=Act.Still;Pose.Work=Act.Work;
    }
}
