// Each address has a real street plot. The front faces the negative inward normal.
static void ReserveReeds(FBrick& B,const TArray<FWay>& Routes,const TArray<V>& Form)
{
    double Best=-1.e8;
    V Axis(1,0),Centre(0,0);
    for(int I=0;I<Form.Num();++I)
    {
        const V A=Form[I],D=Form[(I+1)%Form.Num()]-A;
        if(D.Size()<27.)continue;
        const V X=D.GetSafeNormal(),Y=Left(X);
        const auto& Way=On(Routes,A+D*.5,true);
        for(double K:{.5,.35,.65})
        {
            const V F=A+D*K+Y*(Way.Walk+.48);
            const FObstacle Box{B.Site+F+Y*5.38,X,V(11.95,5.68)};
            bool Fits=true;
            for(auto& T:Routes)
                if(Dot(F,T.Normal)+12.0*FMath::Abs(Dot(X,T.Normal))+11.4*FMath::Max(0.,Dot(Y,T.Normal))>T.Plane-T.Road-T.Walk-.05)Fits=false;
            for(auto& Other:B.Solid)if(Overlaps(Box,Other))Fits=false;
            const double Score=Way.Road*8.+D.Size()*.1-75.*FMath::Abs(Height(B.Site+F-X*11.)-Height(B.Site+F+X*11.));
            if(Fits && Score>Best){Axis=X;Centre=B.Site+F;Best=Score;}
        }
    }
    if(Best< -1.e7){UE_LOG(LogTemp,Error,TEXT("REEDS parcel failed"));return;}
    for(int K=0;K<2;++K)
    {
        const V At=Centre+Axis*(K==0?5.97:-5.97);
        B.Lots.Add({At,Axis,10.8,10.8,K==0?3:5,K==0?1:2,1905204+K,834+K,0,4+K});
        B.Solid.Add({At+Left(Axis)*5.36,Axis,V(5.60,5.62)});
    }
}
static void ReedObject(FPen& P,const TCHAR* Id,V Origin,V X,double H)
{
    auto* M=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Reeds/SM_%s.SM_%s"),Id,Id));
    if(!M){UE_LOG(LogTemp,Error,TEXT("REEDS missing %s"),Id);return;}
    // FBX facing +Y, so rotate local X onto the negative street tangent.
    P.Exhibits.Add({M,FTransform(Z(-X,0.).Rotation(),Z(Origin-P.BlockData.Site,H)*100.,Z(1.))});
}
static void ReedHouse(FPen& P,const FLot& L,int Tier)
{
    const double H=Height(L.Front)+.158;
    P.Basis(L.Front,L.X,H);
    P.Box(0,5.29,-.64,10.84,11.39,1.27,0x674633,7);
    if(Tier==2)ReedObject(P,L.Arcade==4?TEXT("Orr_V2"):TEXT("Reeds_V2"),L.Front,L.X,H);
    else
    {
        const double High=L.Floors*3.6;
        P.Box(0,5.4,High*.5,10.8,10.8,High,L.Arcade==4?0xb18a51:0x843e28,0);
        for(int N=0;N<L.Floors;++N)for(int J=-2;J<=2;++J)
            P.Box(2.*J,-.052,1.74+3.6*N,1.4,.12,1.96,0x193d40,2);
    }
}
static void ReedFloor(FPen& P,const FLot& L,int Level,FInside& Room,int Stage)
{
    const bool Orr=L.Arcade==4;
    const int Slot=Orr?Level:Level+3;
    const TCHAR* Titles[]={TEXT("Weights and claims"),TEXT("The witness gallery"),TEXT("Private assay"),TEXT("Pressure trials"),
        TEXT("Pipe fitters"),TEXT("Linen rooms"),TEXT("Night shift dormitory"),TEXT("The return tank")};
    const uint32 Dye=Orr?0x1a504c:0x873627,Brass=0xc99350,Ink=0x1b2829,Oak=0x693c24,Paper=0xe0c99e;
    Room.Label=Titles[Slot];Room.Bounds=FBox2D(V(-5.11,.08),V(5.11,10.48));
    Room.Exit=V(0,.1);Room.Spawn=V(0,1.46);Room.Lift=V(3.7,.22);
    Room.Yaw=90.;
    P.Basis(V::ZeroVector,V(1,0));
    P.Box(0,5.38,-.12,10.8,11.,.24,Orr?0x876345:0x544735,Orr?4:7);
    FRoomCraft C{P};
    const bool Works=Slot==3 || Slot==4 || Slot==7;
    constexpr uint32 Verde=0x385e59, Copper=0xa96337;
    const double Bay=Orr?1.74:Works?2.12:1.28;
    C.Lantern(5.24,10.64,3.495,Slot==2?-.89:0.,5.26,Bay,Slot==6?2.76:4.0,Orr?0x947052:0x8f8170,Works);
    for(int S:{-1,1})
    {
        const uint32 Lime=Orr?0xd2b894:Slot==5?0xc1c2ac:0xbba584;
        P.Box(0,5.4+S*5.4,1.78,10.8,.16,3.56,Lime,0);
        P.Box(S*5.31,5.4,.61,.18,10.8,1.22,Lime,0);
        P.Box(S*5.31,5.4,3.304,.18,10.8,.512,Lime,0);
        P.Box(S*5.18,5.3,.55,.105,10.6,1.1,Dye,4);
        P.Box(S*5.17,5.3,1.13,.125,10.6,.05,Brass,2);
        for(int J=0;J<5;++J)
        {
            const double B=1.1+J*2.1;
            const bool Blind=(Slot==6 && S==1) || (Works && J==3) || (Slot==2 && J%2==1);
            const double Span=Works?1.51:1.36;
            const double Pier=(2.1-Span)*.5;
            if(!Blind)C.Sash(S,5.22,B,Span,Slot+J+(S+1),Works,true);
            else
            {
                P.Box(S*5.31,B,2.13,.18,Span,1.86,Lime,0);
                P.Box(S*5.196,B,2.1,.071,Span-.18,1.49,Oak,4);
                for(int I=0;I<5;++I)
                {
                    P.Box(S*5.148,B-.477+.229*I,2.16,.049,.187,1.22,Dye,4);
                    P.Box(S*5.109,B-.477+.229*I,2.48,.048,.107,.071,Paper,2);
                }
            }
            for(int T:{-1,1})P.Box(S*5.31,B+T*(Span+Pier)*.5,2.13,.18,Pier,1.86,Lime,0);
            for(int T=-1;T<=1;++T)
            {
                P.Box(S*5.111,B+T*.665,.576,.037,.056,.963,Oak,4);
                P.Box(S*5.123,B+T*.665,.101,.05,.637,.057,Oak,4);
            }
        }
        P.Box(S*5.31,10.677,2.13,.18,.25,1.86,Lime,0);
        P.Box(S*5.31,.025,2.13,.18,.05,1.86,Lime,0);
        const double Run=S*(Works?3.86:4.67);
        if(Works || Slot==5)C.Pipe({Run,.14,3.062},{Run,10.49,3.062},.067);
        else P.Box(Run,5.32,3.283,.118,10.52,.222,Oak,4);
        for(int J=0;J<6;++J)
        {
            const double B=.26+J*2.;
            P.Box(S*5.104,B,2.088,.186,.16,2.37,Works?Verde:Oak,4);
            P.Box(S*5.051,B,2.55,.234,.251,.089,Brass,2);
            if(Works)
            {
                P.Beam({S*5.045,B,2.61},{S*4.293,B,3.31},.126,Ink,2);
                P.Beam({S*4.296,B,3.27},{S*4.341,B,2.946},.05,Brass,2);
                P.Box(S*3.86,B,3.12,.226,.108,.31,Verde,2);
            }
            else for(int K=0;K<8;++K)
            {
                auto Arch=[&](int I)
                {
                    const double Angle=I*UE_TWO_PI/32.;
                    return Z(S*(3.662+1.41*FMath::Cos(Angle)),B,2.548+.721*FMath::Sin(Angle));
                };
                P.Beam(Arch(K),Arch(K+1),.117,Dye,4);
                if(K%2==1)P.Beam(Arch(K),{Arch(K).X,B,3.32},.039,Brass,2);
            }
        }
    }
    for(int J=0;J<6;++J)
    {
        const double B=.26+J*2.;
        P.Box(0,B,3.355,10.48,.146,.255,Works?Ink:Oak,4);
        P.Box(0,B,3.221,10.41,.169,.039,Works?Verde:Brass,2);
        if(J==1 || J==3 || J==4)
        {
            C.Turn({0,B,2.94},{0,B,3.272},.018,.018,Ink);
            C.Turn({0,B,2.906},{0,B,2.998},.278,.066,Works?Verde:Brass,24);
            C.Turn({0,B,2.739},{0,B,2.912},.102,.198,0xffdea3,18,3,1.3);
            C.Turn({0,B,2.713},{0,B,2.742},.121,.128,Brass);
            Room.Lamps.Add(Z(0,B,2.53));
        }
    }
    for(double X:{0.,3.7})
    {
        P.Box(X,.12,1.19,2.09,.21,2.38,Oak,4);
        for(int S:{-1,1})P.Box(X+S*.44,.25,1.12,.844,.09,2.24,X?Ink:Dye,2);
        for(int K=0;K<7;++K)P.Box(X-.72+.24*K,.309,1.48,.029,.03,.78,Brass,2);
        Type(P,X?TEXT("LIFT"):TEXT("STREET"),0,X,.372,2.49,1.67,.19,Paper,.43);
    }
    P.Box(0,10.598,1.617,10.46,.149,3.234,Slot==6?Oak:Works?Verde:Dye,4);
    for(int J=-5;J<=5;++J)
    {
        double U=J*.915;
        P.Box(U,10.491,1.611,.071,.093,3.227,Oak,4);
        P.Box(U,10.436,2.69,.13,.069,.119,Brass,2);
        if(J==5)continue;
        P.Box(U+.457,10.503,2.23,.773,.061,1.468,Ink,4);
        for(int K=0;K<6;++K)
        {
            const double H=1.635+K*.233;
            if(Works || Slot==5)
                P.Beam({U+.095,10.442,H},{U+.824,10.442,H},.102,Works?Verde:Oak,4);
            else
            {
                P.Box(U+.457,10.442,H,.712,.085,.194,(J+K)%4?Oak:Dye,4);
                P.Box(U+.457,10.384,H,.204,.049,.063,Brass,2);
                P.Box(U+.457,10.352,H,.145,.016,.041,Paper,0);
            }
        }
    }
    for(double H:{.18,1.346,3.046})P.Box(0,10.445,H,10.36,.13,.089,Brass,2);
    auto Table=[&](double X,double Y,double W,double D,double H)
    {
        Room.Block(X,Y,W,D);
        P.Box(X,Y,H-.049,W,D,.098,Works?Verde:Oak,4);
        P.Box(X,Y,H-.104,W-.036,D-.036,.022,Brass,2);
        P.Box(X,Y,H-.152,W-.116,D-.116,.081,Ink,4);
        for(int S:{-1,1})
        {
            const double U=X+S*(W*.5-.104);
            C.Turn({U,Y-D*.419,.146},{U,Y+D*.419,.146},.032,.032,Brass);
            for(int T:{-1,1})
            {
                double Q=Y+T*(D*.5-.089);
                C.Turn({U,Q,0},{U,Q,H-.12},.049,.076,Works?Ink:Oak);
                for(double H0:{.029,H-.233})C.Turn({U,Q,H0},{U,Q,H0+.049},.075,.075,Brass,10);
            }
        }
    };
    auto Stock=[&](double X,double Y,double Base,int I)
    {
        const double Top=Base+.18+.069*(I%4);
        C.Turn({X,Y,Base},{X,Y,Top-.049},.083,.112,I%2?Verde:Ink);
        C.Turn({X,Y,Top-.049},{X,Y,Top},.112,.05,Brass);
        C.Turn({X,Y,Top},{X,Y,Top+.059},.043,.047,Paper);
        P.Box(X,Y-.096,Base+.092,.083,.021,.057,Paper,0);
    };
    if(!Level)
    {
        const V Seat(0,4.25);
        ReedObject(P,Orr?TEXT("Scale"):TEXT("Bench"),Seat,V(1,0),0.);
        if((Orr && Stage==0)||(!Orr && Stage<2))
            ReedObject(P,Orr?TEXT("Token"):TEXT("Phial"),Seat+(Orr?V(0,-.220):V(-.345,-.169594)),V(1,0),Orr?.905:.895);
        Room.Block(0,4.25,1.58,.83);
        Room.Block(1.42,4.54,1.09,1.12);
        if(!Orr)Room.Block(-1.57,4.45,.75,.76);
        P.Box(0,4.44,.011,5.04,2.7,.021,Orr?0x763627:0x244342,5);
        for(int S:{-1,1})P.Box(S*2.34,4.44,.024,.041,2.67,.01,0xc39a51,4);
        // The return ledger is visible through the cashier's screen. Retain
        // the solid lower rail so the customer cannot enter the staff aisle.
        if(Orr)P.Box(0,6.18,.442,5.76,.21,.884,Dye,4);
        else
        {
            // Return manifold behind the cashier. The pressure rail remains
            // within the staffed bay, to the right of the claim and sample.
            for(int J=-3;J<3;++J)
            {
                const double X=(J+.5)*.925;
                P.Box(X,6.21,.442,.903,.13,.884,Verde,4);
                P.Box(X,6.116,.437,.802,.072,.687,Ink,2);
                for(int K=0;K<4;++K)
                {
                    const double U=X+(K-1.5)*.183;
                    C.Turn({U,6.07,.125},{U,6.07,.77},.041,.041,K%2?Copper:Verde);
                    for(double H:{.182,.699})C.Turn({U,6.07,H},{U,6.07,H+.047},.061,.061,Brass);
                }
            }
            Table(.30,3.54,1.05,.56,.655);
            P.Box(.30,3.54,.6625,1.044,.557,.015,Ink,2);
            for(int S:{-1,1})
            {
                const double Y=3.54+.281*S;
                C.Turn({-.224,Y,.669},{.824,Y,.669},.013,.013,Brass);
                for(int K=0;K<=20;++K)
                    P.Box(-.19+K*.049,Y,.648,.009,.024,K%5?.018:.041,Paper,2);
            }
            for(int K=0;K<5;++K)
                C.Turn({.11+K*.095,3.815,.59},{.11+K*.095,3.948,.59},.022,.022,Copper);
        }
        Room.Block(0,6.18,5.76,.21);
        for(int J=-3;J<=3;++J)
        {
            const double U=J*.925;
            P.Box(U,6.18,1.38,.139,.211,2.76,Oak,4);
            for(double H:{.842,1.887,2.6})P.Box(U,6.18,H,.182,.264,.079,Brass,2);
            if(J==3)continue;
            for(int K=1;K<4;++K)
                C.Turn({U+K*.231,6.18,.883},{U+K*.231,6.18,2.03},.015,.015,Brass,8);
            P.Box(U+.46,6.18,2.639,.836,.118,.254,Orr?0xc09e57:0x638786,3,.29);
        }
        for(double H:{.868,1.972,2.541,2.817})P.Box(0,6.18,H,5.832,.312,.078,Dye,4);
        P.Box(0,6.081,2.23,5.686,.199,.508,Ink,4);
        for(double H:{2.005,2.453})P.Box(0,5.968,H,5.631,.049,.035,Brass,2);
        Type(P,Orr?TEXT("ORR & FINCH"):TEXT("NINE REEDS"),0,0,5.89,2.22,4.4,.25,Paper,.34);
        for(int S:{-1,1})
        {
            Table(S*3.88,8.69,1.29,2.,.871);
            for(int I=0;I<8;++I)
                Stock(S*3.88+.337*(I%3-1),8.17+.196*I,.871,I);
            if(!Orr)C.Dial({S*2.456,6.067,1.419},.283,S>0?14:19);
        }
        return;
    }

    // Same measured footprints as the original floor plan. Furniture and
    // equipment stay behind these edges, including the overhead work rails.
    for(int J=0;J<(Slot==7?1:3);J++)for(int S:{-1,1})
    {
        const double X=S*(Slot==1?3.4:2.68),Y=3.26+J*2.43;
        const int Pattern=J*2+(S>0);
        if(Slot==1)
        {
            // Witness desks with ruled affidavits and green enamel shades.
            Table(X,Y,2.41,1.21,.87);
            P.Box(X,Y,.887,1.84,.83,.034,Verde,8);
            P.Box(X,Y-.457,.932,2.22,.037,.121,Oak,4);
            for(int T:{-1,1})
            {
                double U=X+.34*T;
                P.Box(U,Y,.921,.501,.56,.031,Paper,0);
                for(int K=0;K<7;++K)
                    P.Box(U,Y-.165+.054*K,.94,K%3?.358:.238,.009,.006,Ink,2);
                C.Turn({U+.218,Y,.936},{U+.218,Y,.956},.034,.032,0x9a3926,10);
            }
            const double U=X+.89*S;
            C.Turn({U,Y,.902},{U,Y,.964},.133,.069,Brass);
            C.Turn({U,Y,.951},{U,Y,1.346},.025,.017,Brass);
            C.Turn({U,Y,1.305},{U,Y,1.477},.211,.108,Dye,18);
            C.Turn({U,Y,1.288},{U,Y,1.305},.172,.181,Paper,14,3,.89);
            Stock(X-.826*S,Y+.227,.904,Pattern);
        }
        else if(Slot==2)
        {
            // Private assay, a graduated sample run and balances with variable loads.
            Table(X,Y,2.41,1.21,.87);
            for(int I=0;I<5;++I)Stock(X-.801+.347*I,Y-.28,.87,I+J);
            C.Turn({X,Y+.212,.87},{X,Y+.212,.961},.254,.16,Brass);
            C.Turn({X,Y+.212,.943},{X,Y+.212,1.927},.083,.045,Verde);
            const double Tilt=.025*(Pattern-2);
            P.Beam({X-.788,Y+.212,1.79-Tilt},{X+.788,Y+.212,1.79+Tilt},.051,Brass,2);
            C.Dial({X,Y+.121,1.802},.162,Pattern+9.);
            for(int T:{-1,1})
            {
                double U=X+.714*T,H=1.186+T*Tilt;
                C.Turn({U,Y+.212,H},{U,Y+.212,H+.077},.067,.231,Brass,18);
                for(int I=0;I<3;++I)
                    P.Beam({U+.212*FMath::Cos(I*UE_TWO_PI/3.),Y+.212+.212*FMath::Sin(I*UE_TWO_PI/3.),H+.076},
                        {U,Y+.212,H+.606},.011,Ink,2);
                if(T==S)C.Turn({U,Y+.212,H+.077},{U,Y+.212,H+.218},.074,.061,Ink);
            }
        }
        else if(Slot==5)
        {
            Table(X,Y,2.56,1.53,.842);
            // Alternate packing, pressing and line-drying positions.
            if(Pattern%3==1)
            {
                for(int T:{-1,1})
                {
                    C.Turn({X+T*.893,Y,.842},{X+T*.893,Y,1.822},.062,.048,Verde);
                    P.Box(X,Y+.299*T,1.095,1.837,.157,.254,Oak,4);
                }
                for(double H:{1.126,1.437})
                    C.Turn({X-.994,Y,H},{X+.994,Y,H},.156,.156,Paper,20,8);
                P.Box(X,Y,1.766,1.97,.155,.147,Verde,4);
                C.Turn({X,Y,1.528},{X,Y,1.97},.049,.049,Brass);
                C.Turn({X-.259,Y,1.936},{X+.259,Y,1.936},.026,.026,Oak);
                P.Box(X,Y-.322,1.288,1.382,.611,.024,Paper,8);
                P.Box(X,Y-.622,1.077,1.382,.025,.437,Paper,8);
            }
            else if(Pattern%3==2)
            {
                for(int T:{-1,1})C.Turn({X+T*1.127,Y,.842},{X+T*1.127,Y,2.538},.033,.033,Brass);
                C.Turn({X-1.143,Y,2.524},{X+1.143,Y,2.524},.037,.037,Oak);
                for(int T=-1;T<=1;++T)for(int K=0;K<10;++K)
                {
                    auto Fold=[&](int I,bool Top)
                    {return Z(X+T*.676+.062*(I-5),Y+(I%2?.042:-.023)+(Top?0.:.055),Top?2.526:1.187+T*.109+.035*FMath::Cos(double(I)));};
                    const uint32 Tint=T==0?Verde:Paper;
                    P.Quad(Fold(K,false),Fold(K+1,false),Fold(K+1,true),Fold(K,true),Tint,8);
                    P.Quad(Fold(K,true),Fold(K+1,true),Fold(K+1,false),Fold(K,false),Tint,8);
                    P.Beam(Fold(K,false),Fold(K+1,false),.023,Dye,8);
                }
            }
            else for(int I=-1;I<=1;++I)for(int K=0;K<5+I;++K)
            {
                const double U=X+.709*I+.013*(K%2),H=.872+.062*K;
                P.Box(U,Y,H,.68,.927,.061,K%3?Paper:Verde,8);
                P.Box(U,Y-.462,H,.682,.034,.031,Dye,8);
            }
        }
        else if(Slot==6)
        {
            Table(X,Y,2.56,1.53,.418);
            const uint32 Cover=Pattern%3==1?Verde:Pattern%3==2?Dye:0x85634a;
            P.Box(X,Y,.501,2.45,1.39,.166,Paper,8);
            for(int T:{-1,1})
            {
                C.Turn({X+1.171*S,Y+.702*T,.27},{X+1.171*S,Y+.702*T,1.243},.041,.035,Brass);
                C.Turn({X+1.171*S,Y-.707,1.013+.187*T},{X+1.171*S,Y+.707,1.013+.187*T},.03,.03,Oak);
            }
            for(int K=-4;K<=4;++K)
                C.Turn({X+1.171*S,Y+K*.153,.501},{X+1.171*S,Y+K*.153,1.20},.019,.019,Verde,8);
            C.Turn({X+.892*S,Y-.477,.705},{X+.892*S,Y+.477,.705},.138,.138,Paper,18,8);
            const double Len=1.067+.114*Pattern;
            P.Box(X+S*(Len*.5-1.173),Y,.616,Len,1.391,.066,Cover,8);
            for(int T:{-1,1})
            {
                P.Box(X+S*(Len*.5-1.173),Y+.692*T,.507,Len,.037,.277,Cover,8);
                P.Box(X+S*(Len-1.284),Y+.388*T,.655,.054,.629,.021,Paper,8);
            }
            if(Pattern%2)
            {
                P.Box(X,Y,.151,1.604,1.305,.274,Oak,4);
                P.Box(X,Y-.676,.165,.262,.066,.054,Brass,2);
            }
        }
        else
        {
            // Twin risers terminate at a common header above the sight line.
            Table(X,Y,1.78,1.18,.49);
            C.Pipe({X-.758,Y,2.422},{X+.758,Y,2.422},.084);
            C.Pipe({X+.651*S,Y,2.422},{X+.651*S,Y,3.487},.071);
            for(int K=0;K<5;++K)
            {
                double U=X+(K-2)*.313;
                const double Read=1.063+.127*((K*3+Pattern)%7);
                C.Pipe({U,Y,.525},{U,Y,2.392},.088,(K+J)%2?Verde:Copper);
                C.Turn({U,Y-.088,.657},{U,Y-.088,2.297},.039,.039,Paper);
                C.Turn({U,Y-.104,.657},{U,Y-.104,Read},.037,.037,0x359695,12,3,.294);
                for(double H:{.649,Read,2.269})C.Turn({U,Y-.083,H},{U,Y-.083,H+.052},.052,.052,Brass,10);
            }
            C.Dial({X,Y-.145,2.411},.262,8.+Pattern*2);
            for(int K=-1;K<=1;++K)
            {
                const double U=X+.505*K;
                C.Pipe({U,Y,.613},{U,Y-.352,.613},.051);
                C.Turn({U,Y-.351,.613},{U,Y-.411,.613},.113,.102,0x943825);
                C.Turn({U,Y-.412,.613},{U,Y-.438,.613},.043,.043,Brass,8);
            }
        }
    }
    if(Slot==7)
    {
        // Rolled cistern plates, dished crown and brass hoops. Everything below
        // head height stays inside the original 5.8 x 3.5 inspection plinth.
        Room.Block(0,7.2,5.8,3.5);
        P.Box(0,7.2,.15,5.682,3.372,.3,Ink,7);
        P.Box(0,7.2,.332,5.8,3.5,.096,Verde,2);
        P.Box(0,7.2,.279,5.741,3.417,.043,Brass,2);
        auto At=[](int K,double H,double R)
        {const double T=K*UE_TWO_PI/56.;return Z(R*2.453*FMath::Cos(T),7.2+R*1.38*FMath::Sin(T),H);};
        for(int K=0;K<56;++K)
        {
            auto Course=[&](double H0,double R0,double H1,double R1,uint32 Colour)
            {P.Quad(At(K,H0,R0),At(K+1,H0,R0),At(K+1,H1,R1),At(K,H1,R1),Colour,2);};
            Course(.38,.94,.541,1.,Copper);
            Course(.541,1.,2.249,1.,(K/4)%2?0x497064:0x416458);
            Course(2.249,1.,2.428,.951,Verde);
            Course(2.428,.951,2.606,.741,Verde);
            Course(2.606,.741,2.706,.154,Copper);
            for(double H:{.501,.939,1.948,2.237})
            {
                Course(H,1.,H+.014,1.018,Brass);
                Course(H+.014,1.018,H+.079,1.018,H>2.?Ink:Brass);
                Course(H+.079,1.018,H+.091,1.,Brass);
            }
            if(K%4==0)
            {
                P.Beam(At(K,.512,1.),At(K,2.31,1.),.063,Ink,2);
                for(int J=0;J<9;++J)
                {
                    const Z Q=At(K,.644+.182*J,1.012);
                    P.Box(Q.X,Q.Y,Q.Z,.081,.069,.039,Brass,2);
                }
            }
            if(K%7==0)P.Beam(At(K,2.442,.951),At(K,2.63,.74),.088,Brass,2);
        }
        C.Turn({0,7.2,2.63},{0,7.2,2.781},.403,.403,Ink,28);
        C.Pipe({0,7.2,2.737},{0,7.2,3.036},.131);
        C.Pipe({0,7.2,3.036},{3.86,7.2,3.036},.103);
        C.Pipe({-1.814,7.2,2.49},{-1.814,7.2,2.869},.117);
        C.Pipe({-1.814,7.2,2.869},{-2.661,7.2,2.869},.121);
        C.Pipe({-2.661,7.2,2.869},{-2.661,7.2,.366},.118,Verde);
        C.Pipe({-2.661,7.2,.879},{-2.661,6.319,.879},.053);
        C.Pipe({-2.661,6.319,.879},{-2.661,6.319,.389},.049,Verde);
        C.Dial({0,5.661,1.572},.555,Stage>1?17.:21.);
        C.Turn({0,5.654,1.57},{0,5.989,1.57},.408,.461,Ink,24);
        Type(P,TEXT("CLEAN RETURN"),0,0,5.647,.777,1.37,.117,Paper,.29);
        for(int T:{-1,1})
        {
            double U=T*1.096;
            P.Box(U,5.927,1.409,.264,.203,1.211,Ink,2);
            C.Turn({U,5.781,.885},{U,5.781,1.976},.064,.064,Paper);
            C.Turn({U,5.756,.885},{U,5.756,T>0?1.662:1.402},.063,.063,0x41adab,16,3,.323);
            for(double H:{.787,1.969})C.Turn({U,5.811,H},{U,5.811,H+.125},.121,.121,Brass);
            for(int K=0;K<14;++K)P.Box(U+.099*T,5.737,.951+K*.069,K%3?.046:.085,.032,.02,Brass,2);
            // Porcelain pavers mark the inspection walk around both shoulders.
            for(int K=0;K<9;++K)
            {
                P.Box(T*3.464,5.476+K*.489,.007,.892,.457,.013,0x957e61,7);
                P.Box(T*3.071,5.476+K*.489,.016,.036,.417,.008,Paper,2);
            }
        }
    }
}
