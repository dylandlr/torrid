// Courtyards are public service passages. Stall fronts face their own treadway,
// with open counters rather than concealed rooms behind closed doors.
void CourtLife(FPen& P,int Seed,int Tier,double Radius)
{
    if(Tier<1 || Radius<7.)return;
    const V Origin=P.Base,Axis=P.XAxis;
    const double Datum=P.Alt;
    const bool Follow=P.Contour, Near=Tier>=2;
    constexpr double Turn=6.283185307179586;
    constexpr uint32 Iron=0x364143, Brass=0xb68b54, Copper=0x497a70, Plank=0x815339;
    const int Salt=Key(Seed,91,704);
    const int Layout=Salt%4;
    auto Dir=[](double T){return V(FMath::Cos(T),FMath::Sin(T));};
    const V Heading=Dir(Turn*((Salt/4)%158)/158.);
    const uint32 Dye[]={0x8c3e35,0x37605c,0xc99449,0x3c5168,0x936664,0xb8a475};
    const double Alley=Radius>12.?1.467:1.126;
    const double Depth=FMath::Clamp(Radius*.095,1.121,1.876);
    const double Outer=Alley+Depth;
    const double Extent=.694*Radius;
    const double Limit=Radius-1.19;
    const int Count=Layout==2?3:Layout==3?4:FMath::Clamp(FMath::FloorToInt(Radius/4.),2,4);

    for(int I=0;I<Count;++I)
    {
        V Mid,Along;
        double Distance;
        if(Layout==2)
        {
            // A three-way landing, with open diagonal exits between the stalls.
            V D=Dir(I*Turn/3.);
            Along=Heading*D.X+Left(Heading)*D.Y;
            double Start=Outer*.614+.397;
            Mid=Along*((Extent+Start)*.5);
            Distance=Extent-Start;
        }
        else if(Layout==3)
        {
            // A clockwise pinwheel of fronts around the collection well.
            V D=Dir(I*Turn/4.),Normal=Heading*D.X+Left(Heading)*D.Y;
            Along=V(Normal.Y,-Normal.X);
            Mid=Normal*(Radius*.418);
            Distance=.681*Radius;
        }
        else
        {
            // The old culvert meanders. The second plan follows a folded seam
            // in the retaining wall, reversing the offset at the half landing.
            auto Point=[&](double T)
            {
                double Offset=Layout==0?.079*FMath::Sin(T*Turn+.84):
                    .237*(FMath::Abs(T-.5)-.231);
                return Heading*(Extent*(2.*T-1.))+Left(Heading)*(Radius*Offset);
            };
            V A=Point(double(I)/Count),B=Point(double(I+1)/Count);
            Along=(B-A).GetSafeNormal();Mid=(A+B)*.5;
            Distance=(B-A).Size();
        }
        const V Across=Left(Along);
        const int K=Key(Seed,I,783);
        // Allow for the swept outside of each turn. Check the farthest corners
        // again before placing a counter or a cable, retaining an outer walk.
        double Span=FMath::Min(5.62,Distance-(Layout>=2?.63:.55*Outer+.24));
        while(Span>.97)
        {
            bool Clear=true;
            for(double A:{-1.,1.})for(double B:{-1.,1.})
                if((Mid+Along*(A*(Span*.5+.13))+Across*(B*(Outer+.09))).SizeSquared()>Limit*Limit)
                    Clear=false;
            if(Clear)break;
            Span-=.144;
        }
        if(Span<=.97)continue;
        P.Basis(Origin+Mid,Along,0,true);
        FKerbDetail Detail(P,K);
        if(Near)
        {
            // Short, slightly uneven wear boards and caulked seams sit on the
            // street surface. Contrasting runners lead the eye through each bend.
            int N=FMath::CeilToInt(Distance/.234);
            for(int J=0;J<N;++J)
            {
                double X=Distance*((J+.5)/N-.5);
                Detail.Tile(X,0,.175+(I%2)*.014,Distance/N-.015,2.*Alley-.081,
                            (J+K%5)%5==0?0x704936:0x937157,4);
            }
            for(double S:{-1.,1.})Detail.Tile(0,S*(Alley-.192),.204+I*.003,Distance,.052,Brass,1);
        }
        else Detail.Tile(0,0,.201,Distance,2.*Alley,Plank,4);

        const double Crown=3.887+.137*((K/3)%5);
        for(double Side:{-1.,1.})
        {
            V Face=Origin+Mid+Across*(Side*Alley);
            P.Basis(Face,Along*Side,0,true);
            const double E=Span*.5;
            if(Layout==3 && Side<0.)
            {
                // A lone stanchion supports the cable at the inside of the turn.
                P.Block(0,.126,.178,.191);
                P.Box(0,.126,Crown*.5,.14,.143,Crown,Iron,1);
                if(Near)Detail.Flare(0,.126,.013,.933,.107,.081,Brass);
                continue;
            }
            int Trade=(K%4+(Side<0?2:0))%4;
            uint32 Colour=Dye[(Salt%6+I+(Side<0?2:0))%6];
            P.Block(0,Depth*.5,Span,Depth);
            double Peak=Crown-.433, Nose=2.82+.147*Trade;
            if(!Near)
            {
                P.Box(0,Depth*.53,1.342,Span,Depth*.91,2.63,Colour,4);
                P.Quad({-E,-.193,Nose},{E,-.193,Nose},{E,Depth,Peak},{-E,Depth,Peak},Copper,1);
                continue;
            }
            // Raised roof with double-sided enamel sheets, rain spout and lamp.
            P.Box(0,Depth-.063,Peak*.5,Span,.112,Peak,Colour,4);
            P.Box(0,.113,.478,Span,.144,.948,Plank,4);
            P.Box(0,Depth*.48,.991,Span,Depth*.966,.122,0x644833,4);
            P.Box(0,.027,.948,Span,.064,.076,Brass,1);
            for(double T:{-1.,1.})
            {
                double X=T*(E-.073);
                P.Box(X,.091,Nose*.5,.117,.13,Nose,Iron,1);
                P.Beam({X,-.21,Nose},{X,Depth,Peak},.116,Brass);
                P.Beam({X,.091,Nose-.542},{X,.63,Nose+.071},.073,Copper);
            }
            Z A(-E,-.207,Nose),B(E,-.207,Nose),C(E,Depth,Peak),D(-E,Depth,Peak);
            P.Quad(A,B,C,D,Trade==2?Colour:Copper,1);
            P.Quad(D,C,B,A,0x604936,4);
            P.Box(0,-.181,Nose,Span,.172,.111,Iron,1);
            P.Box(0,.126,(Crown+Nose)*.5,.134,.138,Crown-Nose+.085,Iron,1);
            P.Box(0,.076,Nose-.158,Span*.573,.1,.111,0xffb45f,2,1.613);
            if(Trade==0)
            {
                // A communal water allotment. Copper taps and an amber crest
                // mark show the ration left after the ninth bell.
                P.Box(0,Depth*.466,1.089,Span*.818,Depth*.707,.101,0x8b6548,1);
                Detail.Drift(.25,Depth*.528,1.147,.312);
                P.Box(0,Depth-.216,1.758,Span,.123,.144,Copper,1);
                for(double T:{-1.,1.})
                {
                    double X=Span*.237*T;
                    P.Beam({X,Depth-.199,1.757},{X,.487,1.757},.094,Brass);
                    P.Box(X,.487,1.68,.085,.094,.232,Brass,1);
                    P.Box(X,Depth-.301,1.87,.162,.144,.06,0xa44733,1);
                }
                for(int J=0;J<9;++J)P.Face(0,Depth-.129,1.349+.13*J,J%3?.12:.22,.038,
                                              J==7?0xffb54a:Brass,1,J==7?.97:0.);
                // A thin bypass behind the public meter runs into a private
                // flask beside two chits bearing the same punched pattern.
                if((I+Salt%4)%2)
                {
                    double BX=.319*Span;
                    P.Beam({BX,Depth-.216,1.762},{BX,Depth-.216,1.358},.036,Brass);
                    P.Beam({BX,Depth-.216,1.358},{BX,.332,1.358},.038,Brass);
                    Detail.Flare(BX,.332,1.137,1.351,.114,.067,0x804331);
                    for(double T:{-.14,.14})
                    {
                        Detail.Tile(T,.176,1.145,.217,.131,0xd9bf87);
                        for(int J=-1;J<=1;++J)Detail.Tile(T+J*.047,.177,1.15,.019,.037,Iron);
                    }
                }
            }
            else if(Trade==1)
            {
                // Bell repair, with three sizes of salvaged bronze in the rack.
                P.Box(0,.449,2.202,Span,.117,.101,Iron,1);
                for(int J=-1;J<=1;++J)
                {
                    double X=J*Span*.292;
                    double Size=FMath::Min(.648+.104*J,Span*.248);
                    Detail.Bell(X,.444,2.219,Size);
                }
                for(double T:{-1.,1.})P.Beam({T*(E-.072),.095,2.201},{T*(E-.072),.489,2.201},.07,Brass);
            }
            else if(Trade==2)
            {
                // Swatches from the dye vats dry in the rising heat.
                for(int J=-2;J<=2;++J)
                {
                    double X=Span*.156*J,H=1.198+.082*((J+2+K%3)%3);
                    P.Box(X,.504,H,Span*.141,.681,2.*(H-1.051),Dye[J+2],5);
                    P.Box(X,.504,H,.056,.697,2.*(H-1.046),0xcbac74,5);
                }
            }
            else
            {
                // Banded porcelain collection jars catch rain from the trough.
                for(int J=-1;J<=1;++J)
                {
                    double X=Span*J*.277,H=1.472+.146*J;
                    double R=FMath::Min(.268,Span*.119);
                    Detail.Flare(X,.504,1.051,H,.88*R,R,0xa17a57);
                    Detail.Flare(X,.504,H,H+.126,R,.714*R,Copper);
                    Detail.Flare(X,.504,H+.126,H+.141,.719*R,0,0x244344);
                    Detail.Flare(X,.504,H-.124,H-.079,R*1.018,R*1.018,Brass);
                }
            }
        }
        if(!Near)continue;
        P.Basis(Origin+Mid,Along,0,true);
        // Paired capillaries feed the workshops above the laundry line.
        // Amber repeater lenses pick out a working branch at dusk.
        for(double S:{-1.,1.})
        {
            P.Box(0,S*(Alley+.126),Crown+.211,.084,.086,.481,Iron,1);
            P.Box(0,S*(Alley+.126),Crown+.414,.618,.087,.096,Copper,1);
            P.Box(S*.247,0,Crown+.414,.054,2.*Alley+.292,.062,S<0?Brass:Copper,1);
            for(double B:{-1.,1.})P.Box(.247*S,B*.714,Crown+.414,.104,.089,.106,Brass,1);
        }
        P.Box(0,0,Crown+.414,.608,.193,.166,Iron,1);
        P.Box(0,0,Crown+.316,.197,.156,.066,K%4?0xffac57:0xe17536,2,1.64);
        auto Line=[&](int J)
        {
            double T=J*.125;
            return Z(0,(Alley+.126)*(2.*T-1.),Crown-1.31*T*(1.-T));
        };
        for(int J=0;J<8;++J)P.Beam(Line(J),Line(J+1),.032,Iron);
        if(K%3!=0)
        {
            for(int J=1;J<7;++J)
            {
                if(J==(K/4)%6+1)continue;
                Z A=Line(J),B=Line(J+1);
                double Drop=Detail.Pick(.492,1.275);
                Z C=B+Z(.208,-.014,-Drop),D=A+Z(.146,.018,-Drop+.044);
                uint32 Cloth=Dye[(K%6+J)%6];
                P.Quad(A,B,C,D,Cloth,5);P.Quad(D,C,B,A,Cloth,5);
                Z Edge(.004,0,.077);
                P.Quad(C,D,D+Edge,C+Edge,0xd6bd97,5);
            }
        }
        else
        {
            // Pulley and suspended collection pail. The clapper-like profile
            // echoes the street bells, with the lip facing up to the rain.
            Z M=Line(4);
            P.Box(0,0,M.Z-.163,.038,.042,.336,Iron,1);
            Detail.Flare(0,0,M.Z-.742,M.Z-.322,.183,.273,Copper);
            Detail.Flare(0,0,M.Z-.364,M.Z-.313,.274,.282,Brass);
            Detail.Flare(0,0,M.Z-.327,M.Z-.314,.268,0,0x25454b);
            for(int J=0;J<8;++J)
            {
                V D=Dir(J*Turn/8.)*.16,E=Dir((J+1)*Turn/8.)*.16;
                P.Beam({D.X,0,M.Z+D.Y},{E.X,0,M.Z+E.Y},.039,Brass);
            }
        }
    }
    if(Layout==3)
    {
        P.Basis(Origin,Heading,Height(Origin));
        FKerbDetail Basin(P,Seed);
        double R=FMath::Min(1.94,Radius*.128);
        P.Block(0,0,R*2.,R*2.);
        Basin.Flare(0,0,-.096,.815,R,R*.939,0x4b5f56,0,10);
        Basin.Flare(0,0,.81,.932,R*.989,R,Brass,0,10);
        Basin.Flare(0,0,.925,.934,R,0,0xa36b48,0,10);
        if(Near)Basin.Drift(.04,-.05,.941,R*.584);
    }
    P.Basis(Origin,Axis,Datum,Follow);
}
