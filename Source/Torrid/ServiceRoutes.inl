    // Service beats use a single pavement reservation each. The worker and
    // machine enter from opposite ends. No lane or tram crossing is required.
    V ServiceStart[4]{};

    // Sweep the whole moving footprint against the block's oriented boxes.
    // The stored obstacles already include a 22 cm walking margin.
    bool ServiceClear(V A,V B,double Radius)const
    {
        const V U=(B-A).GetSafeNormal(),Mid=(A+B)*.5;
        const double Half=(B-A).Size()*.5;
        if(Half<.01)return false;
        if(Floor>=0)
        {
            const V R(Radius,Radius);
            if(!Room.Bounds.IsInside(A-R) || !Room.Bounds.IsInside(A+R) ||
               !Room.Bounds.IsInside(B-R) || !Room.Bounds.IsInside(B+R))return false;
        }
        else if(!Allowed(A,false) || !Allowed(B,false))return false;
        auto Hit=[&](V Centre,V Along,V Extent)
        {
            const V D=Centre-Mid;
            const double Pad=Radius-.22+.056;
            for(V Axis:{U,Left(U),Along,Left(Along)})
            {
                const double Reach=Half*FMath::Abs(Dot(Axis,U))+
                    (Extent.X+Pad)*FMath::Abs(Dot(Axis,Along))+
                    (Extent.Y+Pad)*FMath::Abs(Dot(Axis,Left(Along)));
                if(FMath::Abs(Dot(Axis,D))>Reach)return false;
            }
            return true;
        };
        if(Floor>=0)
        {
            for(const auto& W:Room.Walls)
                if(Hit(W.GetCenter(),V(1,0),W.GetExtent()))return false;
            return true;
        }
        for(const auto& Pair:Blocks)
        {
            const auto& Bld=Pair.Value;
            if(Bld.LOD<1 || (Bld.Site-Mid).SizeSquared()>180.*180.)continue;
            for(const auto& O:Bld.Solid)
            {
                if((O.Mid-Mid).SizeSquared()>256. && O.Half.SizeSquared()<64.)continue;
                if(Hit(O.Mid,O.X,O.Half))return false;
            }
        }
        return true;
    }

    void AssignJobs()
    {
        // The renderer owns Time and Period. Reselecting a walk never restarts
        // the automaton or relocates an existing trade appointment.
        for(int K=0;K<4;K++)
        {
            auto& J=Jobs[K];
            if(J.Active && K<3 && J.Person>=0)
                Paths[J.Person].Key=Paths[J.Person].Value=V::ZeroVector;
            J.Active=false;J.Kind=K;J.Person=INDEX_NONE;
        }
        if(Floor>=0)
        {
            if(Floor<101 || Floor>104)return;
            // The sluice bank, back of the market counters, shelter aisle
            // and clear side of the pear shaft are all in room coordinates.
            constexpr double Trips[][4]={{4.47,2.26,4.47,9.94},{-1.26,16.31,-5.63,16.31},
                                          {-5.13,8.42,4.84,8.42},{-4.59,10.52,-4.59,18.43}};
            const auto& Trip=Trips[Floor-101];
            auto& J=Jobs[3];
            J.A=V(Trip[0],Trip[1]);J.B=V(Trip[2],Trip[3]);
            if(!ServiceClear(J.A,J.B,.56))return;
            J.Active=true;
            if(Floor==102)
            {
                // Bero stands on the north side of the western counter.
                J.Person=3;J.Desk=V(-6.67,16.18);
            }
            else J.Desk=J.B+(J.B-J.A).GetSafeNormal();
            J.Face=(J.Desk-J.B).GetSafeNormal();
            return;
        }
        constexpr int Attendant[]={15,18,6}; // Osric, Corin, Ludo
        const auto& Station=Stops[Closest(Here)];
        const auto* Hall=Blocks.Find(FIntPoint(Station.I,Station.J));
        const bool NearTram=Hall && Hall->VaultHalf>0. && (Hall->VaultMid-Here).SizeSquared()<44.*44.;
        const V Focus=NearTram?Hall->VaultMid:Here;
        for(int K=0;K<3;K++)
        {
            auto& J=Jobs[K];
            const int Actor=Attendant[K];
            double Best=K==0?86.*86.:64.*64.;
            TPair<V,V> Reservation;
            for(const auto& Pair:Blocks)
            {
                const auto& Bld=Pair.Value;
                if(Bld.LOD!=2)continue;
                for(const auto& Lane:Bld.Pavements)
                {
                    const V Axis=(Lane.Value-Lane.Key).GetSafeNormal(),Normal=Left(Axis);
                    const double Length=(Lane.Value-Lane.Key).Size();
                    if(Length<7.1)continue;
                    const V Centre=(Lane.Key+Lane.Value)*.5;
                    if((Centre-Here).SizeSquared()>96.*96.)continue;
                    bool Reserved=false;
                    for(int N=0;N<VeyResidents;N++)
                        if(N!=Actor && Paths[N].Key.Equals(Lane.Key,.01)){Reserved=true;break;}
                    if(Reserved)continue;
                    auto Test=[&](V Point,V Along,V Roof,double RoofZ)
                    {
                        const double Gap=K==0?.91:K==1?1.01:1.31;
                        const V Desk=Point+Along*Gap;
                        const double LeadIn=Dot(Along,Point-Lane.Key);
                        const double Before=LeadIn<0.?Length+LeadIn:LeadIn;
                        const double Behind=Length-Before-Gap;
                        if(Behind<2.1 || Before<(K==0?.42:3.25))return;
                        const double WalkIn=FMath::Min(Behind-.13,K==0?3.88:K==1?4.31:4.65);
                        const double RunIn=K?FMath::Min(Before-.12,K==1?6.26:5.48):0.;
                        const V Origin=Desk+Along*WalkIn;
                        const V Start=Point-Along*RunIn;
                        double Score=.57*(Point-Here).SizeSquared()+.43*(Point-Focus).SizeSquared()
                           +11.*FMath::Square(FMath::Max(0.,4.-WalkIn))
                           +(K?4.*FMath::Square(FMath::Max(0.,5.-RunIn)):0.);
                        if(Score>=Best)return;
                        for(int N=0;N<K;N++)if(Jobs[N].Active && (Jobs[N].B-Point).SizeSquared()<25.)return;
                        for(const auto& L:Bld.Lots)
                            if((L.Front-Desk).SizeSquared()<2.27 || (L.Front-Point).SizeSquared()<2.27)return;
                        if(!ServiceClear(Origin,Desk,.33))return;
                        if(K)
                        {
                            // Include the forward tray and the rearward
                            // extent at the turnaround in the sweep.
                            const double Extra=K==2?.51:.09;
                            if(!ServiceClear(Start-Along*Extra,Point+Along*Extra,K==1?.48:.55))return;
                        }
                        else if(!ServiceClear(Point,Desk,.29))return;
                        J.A=Start;J.B=Point;J.Desk=Desk;J.Person=Actor;
                        J.Face=K?Along:-Normal;J.Roof=Roof;J.RoofZ=RoofZ;
                        J.Active=true;ServiceStart[K]=Origin;Reservation=Lane;Best=Score;
                    };
                    if(K)
                    {
                        for(double U:{.5,.38,.62,.29,.71})
                            for(double S:{1.,-1.})
                                Test(Lane.Key+Axis*(U*Length),Axis*S,V::ZeroVector,0.);
                    }
                    else for(const auto& L:Bld.Lots)
                    {
                        // Match the metal fascia above BoroughShop's front canopy.
                        // The collection pipe meets the pavement below the lip.
                        if(L.Arcade || L.Lane || L.Row || Dot(L.X,Axis)<.9999)continue;
                        const bool Theatre=L.Kind==5 || L.Kind==7;
                        // Narrow boards use a projecting iron saddle for rotor clearance.
                        const double Depth=Theatre?1.49:1.24;
                        const double Reach=Dot(L.Front-Lane.Key,Normal);
                        if(Reach<.80 || Reach>2.85)continue;
                        const double Board=FMath::Min(L.Width-2.2,9.2);
                        const double Z0=Height(L.Front)+.14+3.208+.365;
                        for(double S:{1.,-1.})
                        {
                            const V Bay=L.Front+L.X*(S*FMath::Min(.247*L.Width,Board*.5-.96));
                            const V Roof=Bay-Normal*(Depth+.038);
                            const double At=Dot(Bay-Lane.Key,Axis);
                            if(At<.42 || At>Length-.42)continue;
                            for(double G:{1.,-1.})Test(Lane.Key+Axis*At,Axis*G,Roof,Z0);
                        }
                    }
                }
            }
            if(J.Active){Paths[Actor]=Reservation;ErrandStops[Actor]=0.;}
        }
    }

    bool ServePerson(int I,FJobLeg& Leg,FRoundPose& Pose,FVector& Relative)const
    {
        for(int K=0;K<4;K++)
        {
            const auto& J=Jobs[K];
            if(!J.Active || J.Person!=I || J.Period<=0.)continue;
            const double Phase=FMath::Fmod(double(J.Time)/double(J.Period)+1.,1.);
            Pose=FRoundPose();
            if(K==3)
            {
                if(Floor!=102)continue;
                // Bero turns from his scales toward the inspection hatch.
                // Keep his original place behind the counter and free the lane.
                const Z Stand=Anchor+Z(J.Desk,0.)*100.;
                Leg.Points={Stand,Stand+Z(0.,-100.,0.)};Leg.Distances={0.,100.};
                Leg.Hold=J.Period*.492;Leg.Ease=J.Period*.085;
                const double Turn=Z(J.B-J.Desk,0.).Rotation().Yaw+90.;
                Leg.Facing=Phase<.5?Turn:-Turn;
                const double U=FMath::SmoothStep(.247,.332,Phase)*(1.-FMath::SmoothStep(.654,.739,Phase));
                Pose.Base=Stand;Pose.Stationary=true;Pose.Yaw=-90.+Turn*U;
                Pose.Seconds=J.Period*FMath::Fmod(Phase+.753,1.);
                Pose.Work=.19+.81*U;
                Relative=Anchor+Z(In,1.64)*100.-Pose.Base;
                return true;
            }
            if(Floor>=0)continue;
            // Arrive a little before the latch opens. The receiver remains
            // facing the mechanism until it closes, then pivots on both feet.
            constexpr double Approach=.267,Leave=.666,HomeAt=.930;
            const bool Leaving=Phase>=Leave;
            const V From=Leaving?J.Desk:ServiceStart[K];
            const V To=Leaving?ServiceStart[K]:J.Desk;
            const double Length=(To-From).Size();
            if(Length<.2)continue;
            const double End=Leaving?HomeAt:Approach;
            const double Time=(Phase-(Leaving?Leave:0.))*J.Period;
            const double Span=(End-(Leaving?Leave:0.))*J.Period;
            const double Ease=FMath::Min(.47,Span*.24);
            const double Vmax=Length/(Span-Ease);
            const double Remain=FMath::Max(Span-Time,0.);
            const double Dist=Time<Ease?.5*Vmax*Time*Time/Ease:
                Remain<Ease?Length-.5*Vmax*Remain*Remain/Ease:Vmax*(Time-.5*Ease);
            const V XY=From+(To-From)*(Dist/Length);
            const double H=Height(XY)+.14;
            auto World=[&](V P){return Anchor+Z(P-Shift,H)*100.;};
            Leg.Points={World(From),World(To)};Leg.Distances={0.,Length*100.};
            Pose.Base=World(XY);Pose.Travel=Dist*100.;Pose.Yaw=Z(To-From,0.).Rotation().Yaw;
            Pose.Walk=FMath::Clamp(FMath::Min(Time,Remain)/Ease,0.,1.);
            Pose.Seconds=Time;
            if(Phase>=End)
            {
                Pose.Stationary=true;
                // Match the rig's one full handling cycle to the service
                // window. The contact cue occurs while the tray is presented.
                constexpr double Handling[]={3.72,4.52,3.06};
                Leg.Hold=Leaving?(1.-End)*J.Period:Handling[K];
                const double HoldFraction=(Phase-End)/((Leaving?1.:Leave)-End);
                Pose.Seconds=Leg.Hold*HoldFraction;
                Leg.Ease=Leg.Hold*(Leaving?1.:.172);
                Leg.Facing=Leaving?-180.:180.;
                Pose.Yaw+=Leg.Facing*FMath::SmoothStep(Leg.Hold-Leg.Ease,Leg.Hold,Pose.Seconds);
                if(!Leaving)
                    Pose.Work=FMath::SmoothStep(.312,.394,Phase)*(1.-FMath::SmoothStep(.557,.613,Phase));
            }
            Relative=Anchor+Z(Here-Shift,Ground+1.64)*100.-Pose.Base;
            return true;
        }
        return false;
    }
