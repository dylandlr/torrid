#include "BoroughRoomCraft.inl"
// Included inside VeyMetro. Local metres, looking north (+Y) from the lobby.
// Generate only the occupied storey. All permanent obstacles and their meshes
// come from the same dimensions. Room.Block supplies the player's clearance.
void Interior(FPen& P,const FLot& L,int Floor,FInside& Room)
{
    FRandomStream Dice(L.Seed^(Floor*114853));
    auto Roll=[&](double A,double B){return A+(B-A)*Dice.FRand();};
    const int Kind=FMath::Clamp(L.Kind,0,7);
    const bool Tower=Kind==0 || Kind==3 || Kind==7;
    const bool Lobby=Tower && Floor==0;
    // Leave the lift core in the same place on every floor. Office buildings
    // and broad residential towers have perimeter walks returning to the core.
    const double Gallery=Tower && (Kind==3 || L.Width>=21.5)?2.24:0.;
    const double W=FMath::Clamp(L.Width*.5,Tower?9.97+Gallery:8.7,14.5);
    const double Usable=W-Gallery;
    const double Hall=Tower?(Lobby?7.97:6.68):4.5;
    const double Common=Tower?(Lobby?4.51:3.89):0.;
    const double Return=Tower?3.02:0.;
    const double D=FMath::Clamp(L.Depth,Tower?Hall+Common+Return+12.70:17.6,35.8);
    const double Occupied=D-Hall-Return-Common;
    const int Rows=FMath::Clamp(int(Occupied/6.25),2,4);
    const int Bend=Tower?((Rows==3 && (L.Seed&1))?2:1):Rows;
    const double Landing=Hall+Occupied*Bend/Rows;
    const double Hand=(L.Seed^(Floor/3))&1?1.:-1.;
    // Apartments turn across a shared parlour. Offices split around records
    // stacks. Hotels have a winter garden opening onto a quieter sleeping wing.
    const double Centre[2]={Hand*(Kind==0?1.94:Kind==3?.47:0.),
                            -Hand*(Kind==0?1.97:Kind==3?.54:1.93)};
    const double Half[2]={Kind==0?1.50:Kind==3?3.12:3.61,Kind==3?3.08:1.54};
    const double Height=L.Kind==5?4.25:(L.Kind==2 || L.Kind==6)?3.93:3.46;
    constexpr uint32 Plaster=0xCBBA9C,Porcelain=0xE7DABF,Bone=0xF5D59E;
    constexpr uint32 Walnut=0x69442E,Dark=0x322628,Ink=0x232D35,Brass=0xBE8D4E;
    constexpr uint32 Lamp=0xFFC57E,Paper=0xF3D7A6,Jade=0x387976;
    static constexpr uint32 Enamel[]={0x355C61,0x783745,0x385561,0x344E48,0x396E6E,0x822F38,0x386456,0x46455A};
    static constexpr uint32 Fabric[]={0xA74A38,0x5C7958,0x365768,0xA16D39,0x346762,0x914455};
    static const TCHAR* Ground[]={TEXT("Residents' cistern"),TEXT("Street arcade"),TEXT("Pump house"),TEXT("Rain bureau"),
        TEXT("Receiving ward"),TEXT("Lantern theatre"),TEXT("Exchange market"),TEXT("Travellers' court")};
    static const TCHAR* Upper[]={TEXT("Household gallery"),TEXT("Showrooms"),TEXT("Valve workshops"),TEXT("Rain accounts"),
        TEXT("Recovery ward"),TEXT("Lantern galleries"),TEXT("Trade galleries"),TEXT("Guest chambers")};
    const uint32 Paint=Enamel[Kind];
    static constexpr uint32 Paths[]={0x8e442c,0x84455a,0x5b5550,0x275552,0xa8c2b7,0x8f2336,0xb06331,0x283b64};
    static constexpr uint32 Walls[]={0xb5946c,0xb98661,0x576766,0x9d9d8d,0xc4d8ca,0x602135,0xc6974b,0x705850};
    static constexpr uint32 Deck[]={0x875f40,0x9d805e,0x574e44,0x68787a,0xafd0c7,0x623239,0x86644c,0x644934};
    const uint32 Runner=Paths[Kind];
    Room.Bounds=FBox2D(V(-W,0.),V(W,D));
    Room.Spawn=FVector2D(0.,1.6);
    Room.Yaw=90.;
    Room.Exit=FVector2D(0.,.13);
    Room.Lift=FVector2D(3.8,.14);
    Room.Label=FString::Printf(TEXT("%s   /   %02d"),Floor==0?Ground[Kind]:Upper[Kind],Floor+1);

    auto Solid=[&](double X,double Y,double Z,double A,double B,double H,uint32 C,int M)
    {
        P.Box(X,Y,Z,A,B,H,C,M);
        Room.Block(X,Y,A,B);
    };
    // Brass numeral in a floating dark plate. Side zero reads from the lobby
    // looking south. Otherwise the viewer faces the left/right branch.
    auto Number=[&](double X,double Y,double Z,int Side,int Value,double S)
    {
        static constexpr int Bits[]={63,6,91,79,102,109,125,7,127,111};
        auto Stroke=[&](double U,double V,double A,double H,double Rise,uint32 C,double Lit)
        {
            P.Box(X+(Side?-Side*Rise:S*U),Y+(Side?Side*S*U:Rise),Z+S*V,
                Side?.018:S*A,Side?S*A:.018,S*H,C,2,Lit);
        };
        Stroke(0.,0.,1.57,1.36,0.,Brass,0.);
        Stroke(0.,0.,1.48,1.27,.014,Ink,0.);
        for(int N=0;N<2;++N)
        {
            const int Mask=Bits[(N?Value:Value/10)%10];
            const double Bias=N?.33:-.33;
            for(int I=0;I<7;++I)if(Mask&(1<<I))
            {
                const bool Bar=I==0 || I==3 || I==6;
                const double U=Bar?0.:(I<3?.22:-.22);
                const double V=I==0?.46:I==3?-.46:I==6?0.:(I==1 || I==5)?.23:-.23;
                Stroke(Bias+U,V,Bar?.39:.056,Bar?.056:.39,.027,Bone,1.2);
            }
        }
    };
    FRoomCraft Joinery{P};
    auto Pendant=[&](double X,double Y,double H)
    {
        const double Drop=Height-H;
        P.Box(X,Y,Height-.035,.38,.38,.07,Dark,4);
        P.Box(X,Y,H+Drop*.5,.031,.031,Drop,Brass,2);
        if(Kind==4 || Kind==2 || Kind==5 || Kind==6)
        {
            const bool Drape=Kind==5 || Kind==6;
            const double R=Drape?.144:Kind==4?.377:.289;
            Joinery.Turn({X,Y,H-.189},{X,Y,H+.133},R*.89,R,Drape?0xff983a:0xc5e3dd,Drape?8:20,3,Drape?.92:1.19);
            Joinery.Turn({X,Y,H+.127},{X,Y,H+.231},R*1.232,.071,Paint);
            Joinery.Turn({X,Y,H-.217},{X,Y,H-.187},R*.902,R*.919,Brass);
            if(Room.Lamps.Num()<12)Room.Lamps.Add(FVector(X,Y,H-.23));
            return;
        }
        // The ward gaslight has a spun cap and tapered milk-glass diffuser.
        auto Point=[&](int I,double R,double Rise)
        {
            const double T=UE_DOUBLE_PI*I/6.;
            return FVector(X+R*FMath::Cos(T),Y+R*FMath::Sin(T),H+Rise);
        };
        for(int I=0;I<12;++I)
        {
            auto Ring=[&](double R,double Lo,double Out,double Hi,uint32 C,int M,double G)
            {
                P.Quad(Point(I,R,Lo),Point(I+1,R,Lo),Point(I+1,Out,Hi),Point(I,Out,Hi),C,M,G);
            };
            Ring(.044,-.253,.186,-.031,Lamp,2,2.52);
            Ring(.186,-.031,.201,.097,Bone,2,1.95);
            Ring(.336,.097,.336,.136,Brass,2,0.);
            Ring(.336,.136,.048,.244,0xA06036,2,0.);
            Ring(.203,.097,.336,.097,Brass,2,0.);
            if(I%3==0)P.Beam(Point(I,.188,-.04),Point(I,.203,.098),.019,Brass,2);
        }
        P.Box(X,Y,H-.252,.091,.091,.055,Brass,2);
        if(Room.Lamps.Num()<12)Room.Lamps.Add(FVector(X,Y,H-.23));
    };

    // Closed envelope. Suspended beams and window frames are above the player
    // or recessed within the wall clearance. No invisible door planes.
    P.Box(0,D*.5,-.085,W*2+.36,D+.36,.17,Deck[Kind],Kind==0 || Kind==5 || Kind==7?4:7);
    const bool Factory=Kind==2 || Kind==6;
    const double WellX=Tower?Centre[0]*.53:0.;
    const double WellEnd=Tower?Landing+Common-.39:D-1.893;
    if(Kind==2 || Kind==4 || Kind==5)
    {
        // The ward has a milky strip ceiling. The pump room and the theatre
        // keep the sun off the moving machinery and the projection wall.
        P.Box(0,D*.5,Height+.086,2*W+.36,D+.36,.172,Kind==4?0xb4cdbe:Kind==5?0x391727:Ink,Kind==4?2:4);
        for(int S:{-1,1})
        {
            if(Kind==2)for(int K=0;K<3;++K)
                Joinery.Pipe({S*(.727+.252*K),.147,Height-.473},{S*(.727+.252*K),D-.15,Height-.473},
                    K==0?.121:.069,K==1?0x347573:0x9f5933);
            for(double Y=Hall-1.;Y<D-1.1;Y+=2.13)
            {
                if(Kind==4)
                {
                    P.Box(S*.812,Y,Height-.037,.712,1.927,.074,Paint,2);
                    P.Box(S*.812,Y,Height-.089,.594,1.805,.052,0xacd6d5,3,.96);
                }
                else if(Kind==5)Joinery.Drapery(S*1.577,Y,Height-.091,-S,1.457,2.128,0x842132,false);
                else P.Box(S*.976,Y,Height-.26,.86,.087,.541,Ink,2);
            }
        }
    }
    else
    {
        Joinery.Lantern(W,D,Height,WellX,(WellEnd+1.22)*.5,Kind==7?2.894:Kind==3?1.249:Kind==1?.733:Kind==6?1.397:1.034,
            (WellEnd-1.22)*.5,Kind==7?0x634738:Factory?0x695947:0x836546,Factory);
        if(Kind==6)for(int S:{-1,1})for(double Y=Hall+.361;Y<D-1.3;Y+=2.84)
            Joinery.Drapery(S*1.523,Y,Height-.37,-S,.937,2.57,S>0?0xae4428:0x2c6d65,true);
    }
    for(int S:{-1,1})
    {
        const double U=S*(W-.725);
        if(Factory || Kind==4)
            Joinery.Pipe({U,.17,Height-.385},{U,D-.121,Height-.385},.071,Paint);
        for(int J=0;J<=Rows;++J)
        {
            const double Y=.53+(D-1.06)*J/Rows;
            P.Beam({S*(W-.107),Y,Height-.868},{S*(W-1.32),Y,Height-.093},.126,Factory?Ink:Walnut,4);
            P.Box(S*(W-.092),Y,Height-.612,.19,.184,.933,Paint,4);
            P.Box(S*(W-.111),Y,Height-.897,.217,.23,.104,Brass,2);
        }
    }
    for(int S:{-1,1})
    {
        Solid(S*(W+.08),D*.5,Height*.5,.16,D+.32,Height,Walls[Kind],0);
        Solid(0,S>0?D+.08:-.08,Height*.5,W*2,.16,Height,Plaster,0);
        P.Box(S*(W-.028),D*.5,.45,.055,D,.90,Paint,4);
        P.Box(S*(W-.036),D*.5,.914,.072,D,.036,Brass,2);
        P.Box(S*(W-.13),D*.5,Height-.115,.26,D,.23,Walnut,4);
        P.Box(0,S>0?D-.03:.03,.45,W*2,.06,.9,Paint,4);
        P.Box(0,S>0?D-.037:.037,.92,W*2,.074,.04,Brass,2);
    }
    // Cool, backlit end window. Silhouettes and leaded panes give a view
    // down the hall even when the corridor changes width.
    const bool Machinery=Kind==2 || Kind==4 || Kind==5;
    if(Machinery)Joinery.Backlight(Kind,D,L.Seed,Paint);
    else P.Box(0,D-.052,1.91,2.18,.072,2.16,0x8EBCC7,2,1.12);
    for(int I=-5;I<=5;++I)
    {
        // Preserve the old stream position for the fixtures beyond the lobby.
        double H=Roll(.23,.95);
        if(Machinery)continue;
        P.Box(I*.182,D-.098,.86+H*.5,.182,.021,H,0x49636C,1,.31);
        if(I%2==0)P.Box(I*.182,D-.124,1.+H,.04,.03,.37,0x40525E,1,.25);
    }
    if(!Machinery)
    {
        for(int I=-2;I<=2;++I)P.Box(I*.536,D-.14,1.91,.051,.076,2.22,Dark,2);
        for(int I=0;I<=3;++I)P.Box(0,D-.134,.84+I*.712,2.20,.085,.061,Dark,2);
        P.Box(0,D-.118,.82,2.41,.218,.10,Porcelain,2);
    }

    // Two distinct portals. A glazed street door and a brass cage lift.
    for(int I=0;I<2;++I)
    {
        const double X=I?3.8:0.;
        P.Box(X,.078,1.31,2.27,.114,2.62,Dark,4);
        P.Box(X,.112,1.25,1.93,.09,2.48,I?Ink:Paint,2);
        P.Box(X,.129,2.54,2.37,.123,.12,Brass,2);
        P.Box(X,.23,.015,2.15,.43,.03,Brass,2);
        for(int S:{-1,1})
        {
            P.Box(X+S*1.03,.135,1.23,.113,.112,2.46,I?Brass:Walnut,I?1:4);
            P.Box(X+S*.46,.165,1.69,.707,.032,1.12,I?0x485960:0x9DBCC3,2,I?.16:.98);
            P.Box(X+S*.46,.163,.58,.71,.036,.77,Walnut,4);
            P.Box(X+S*.075,.193,1.02,.028,.063,.43,Brass,2);
            for(int J=0;J<3;++J)P.Box(X+S*.46,.196,1.36+.33*J,.728,.045,.031,Brass,2);
        }
        if(I)
        {
            Number(X,.141,2.84,0,Floor+1,.302);
            P.Box(X-1.34,.105,1.27,.23,.13,.56,Ink,2);
            for(int S:{-1,1})P.Box(X-1.34,.182,1.27+.12*S,.112,.046,.11,S<0?Lamp:0x6FD3B6,2,2.2);
            for(int J=0;J<10;++J)for(int S:{-1,1})
                P.Beam(FVector(X-.937+.187*J,.217,1.67+.55*S),FVector(X-.75+.187*J,.217,1.67-.55*S),.019,Brass,2);
        }
        else
        {
            P.Box(X,.135,2.82,.78,.13,.26,Ink,2);
            for(int S:{-1,1})P.Beam(FVector(X,.23,2.743),FVector(X+S*.107,.23,2.89),.04,0x75E6B3,2,2.);
        }
    }
    // Letter boxes, individual labels, brass slots and a parcel bench.
    const double Mail=FMath::Min(4.1,W*.37);
    Solid(-Mail,.248,1.1,3.42,.45,2.2,Walnut,4);
    for(int I=0;I<7;++I)for(int J=0;J<5;++J)
    {
        const double X=-Mail+.461*(I-3),Z=.502+.334*J;
        P.Box(X,.485,Z,.435,.056,.30,Paint,2);
        P.Box(X,.518,Z+.047,.273,.022,.034,Ink,2);
        P.Box(X-.059,.517,Z-.057,.154,.02,.065,Paper,0);
        P.Box(X+.126,.537,Z-.063,.042,.046,.045,Brass,2);
    }
    for(int S:{-1,1})
    {
        const double X=S*(W-1.36);
        // When a gallery returns to the foyer, keep a full-length promenade
        // along the perimeter. Move the seats under the painted wall frieze.
        const double Seat=S*(Usable-1.36);
        Solid(Seat,2.19,.28,.75,2.75,.56,Dark,4);
        P.Box(Seat,2.19,.515,.782,2.81,.152,Runner,4);
        P.Box(Seat+.34*S,2.19,.851,.11,2.81,.55,Walnut,4);
        for(int J=-3;J<=3;++J)P.Box(Seat+.275*S,2.19+.387*J,.851,.071,.027,.42,Brass,2);
        P.Box(X+S*1.29,2.22,1.97,.063,2.14,1.22,Dark,4);
        P.Box(X+S*1.25,2.22,1.97,.04,2.,1.09,0x5F8183,0);
        for(int J=-5;J<=5;++J)
        {
            double H=Roll(.21,.8);
            P.Box(X+S*1.219,2.22+.168*J,1.473+H*.5,.035,.166,H,Paint,0);
        }
    }
    // An occupied storey uses one inlay batch. UV0 is in physical units,
    // UV1 fits the full border and repeats the central device end to end.
    const bool Plain=FParse::Param(FCommandLine::Get(),TEXT("PlainRun"));
    P.InlayKind=Kind;
    auto Inlaid=[&](double X,double Y,double Z0,double Width,double Len,double Thick)
    {
        if(Plain)
        {
            P.Box(X,Y,Z0,Width,Len,Thick,Runner,(Factory && Width>3.) || Kind==2 || Kind==4?7:8);
            return;
        }
        auto& Batch=P.B[FPen::Inlay];
        const int Start=Batch.Points.Num();
        P.Box(X,Y,Z0,Width,Len,Thick,Runner,FPen::Inlay);
        const double Warp=Kind==4?1.25:Kind==2?1.22:1.35;
        const int Bays=FMath::Max(1,FMath::RoundToInt(Len/Width));
        const double Shift=double((uint32(L.Seed)+uint32(Floor)*91u)%131)/131.;
        for(int J=Start;J<Batch.Points.Num();++J)
        {
            const int K=(J-Start)%4;
            const bool Field=(J-Start)<4;
            const double U=K==1 || K==2?1.:0., T=K>=2?1.:0.;
            const double Size=Field?Width:(J-Start<8?Len:Width);
            Batch.UV[J]=V(U*Size/Warp+Shift,T*(Field?Len:Thick)/Warp);
            // Cut the ward tile on the grout line rather than through a cross.
            const double Grout=Kind==4?1./16.:0.;
            Batch.Surface[J]=Field?V(U,Grout+(1.-T)*Bays):V(.008,.017);
            Batch.Light[J]=V(Field?(Width>3. || Kind==1 || Kind==4 || Kind==5?1.:.94):.35,0.);
        }
    };
    Inlaid(0,Hall*.5,.009,3.12,Hall-.68,.018);
    for(int S:{-1,1})for(double X:{1.409,1.488})
        P.Box(S*X,Hall*.5,.021,.026,Hall-.684,.006,Kind==4?Paint:Brass,2);
    auto Carpet=[&](double X,double Y,double Len,double Width)
    {
        Inlaid(X,Y,.012,Width,Len,.024);
        for(int S:{-1,1})P.Box(X+S*(Width*.5-.08),Y,.027,.034,Len-.03,.007,Brass,2);
        if(Kind==2 || Kind==4)
        {
            if(Kind==2)
            {
                P.Box(X,Y,.032,.841,Len-.092,.018,Ink,7);
                const int Slots=FMath::Max(4,int(Len/.118));
                for(int K=0;K<Slots;K++)
                {
                    double At=Y-Len*.5+.059+(Len-.118)*(K+.5)/Slots;
                    P.Box(X,At,.051,.887,.048,.024,K%11?0x6c6252:Brass,2);
                }
                for(int T:{-1,1})P.Box(X+.455*T,Y,.052,.042,Len-.058,.048,Ink,7);
            }
            for(int S:{-1,1})P.Box(X+S*(Width*.5-.171),Y,.029,.093,Len-.03,.009,Kind==2?0xcca040:Paint,2);
            return;
        }
        const int Motifs=FMath::Max(1,int(Len/1.14));
        for(int J=0;J<Motifs;++J)
        {
            const double Q=Y-Len*.5+Len*(J+.5)/Motifs;
            for(int T:{-1,1})
            {
                const double U=X+T*(Width*.5-.233);
                P.Quad({U-.092,Q,.026},{U,Q-.156,.026},{U+.092,Q,.026},{U,Q+.156,.026},Bone,4);
                P.Quad({U-.045,Q,.028},{U,Q-.082,.028},{U+.045,Q,.028},{U,Q+.082,.028},Ink,4);
            }
        }
    };
    Pendant(0,2.72,2.72);
    Pendant(0,D-1.25,2.73);

    if(Tower)
    {
        // The nine bell divisions on the collector gauge count water, not
        // hours. Brass feed from above, witness glass and a weighted float.
        auto Collector=[&](double X,double Y,int Station)
        {
            if(Kind!=0)
            {
                P.Box(X,Y-.117,1.68,2.119,.116,3.119,Paint,4);
                Type(P,Kind==7?TEXT("ROOM KEYS"):TEXT("RAIN TAX"),0,X,Y-.199,2.923,1.807,.231,Paper,.24);
                for(int J=0;J<5;++J)for(int K=-2;K<=2;++K)
                {
                    const double U=X+.381*K,H=.588+.454*J;
                    if(Kind==7)
                    {
                        P.Box(U,Y-.185,H,.356,.036,.416,Dark,4);
                        P.Box(U,Y-.223,H+.104,.131,.047,.058,Brass,2);
                        if((J+K+Station)%3)
                        {
                            P.Box(U,Y-.245,H-.039,.041,.042,.235,Brass,2);
                            P.Box(U,Y-.245,H-.08,.114,.041,.083,Paper,2);
                        }
                    }
                    else
                    {
                        P.Box(U,Y-.206,H,.354,.069,.401,Ink,2);
                        Type(P,FString::FromInt(1+(K+2+5*J+Station*11)%91),3,U,Y-.246,H,.29,.16,Paper,.35);
                    }
                }
                return;
            }
            const double Z0=2.107;
            P.Box(X,Y-.104,1.65,2.104,.081,3.11,Walnut,4);
            P.Box(X,Y-.156,1.65,1.952,.035,2.99,0x175456,2);
            const double Ratio=.21+.51*(((L.Seed%9+Station+Floor)%9+9)%9)/8.;
            Room.WellSites.Emplace(Z(X,Y,Z0),Ratio);
            for(int S:{-1,1})
            {
                const double Q=X+S*.876;
                P.Box(Q,Y-.201,Height*.5,.081,.094,Height,Brass,2);
                P.Box(Q,Y-.23,1.183,.164,.092,1.465,0x142628,1);
                P.Box(Q,Y-.278,1.183,.106,.017,1.36,0x6a9c90,2,.19);
                // Paired brass rulers, rolled sealing feet and an enamel glint.
                for(int Edge:{-1,1})
                {
                    const double R=Q+Edge*.064;
                    Joinery.Turn({R,Y-.301,.497},{R,Y-.301,1.87},.012,.012,Brass,16,1);
                    for(double H:{.534,1.829})
                        Joinery.Turn({R,Y-.301,H-.02},{R,Y-.301,H+.02},.018,.018,Ink,12,1);
                }
                P.Box(Q-.037,Y-.326,1.18,.005,.005,1.329,0xe6f5de,3,.53);
                // A moving fill hangs from the lower end of each sight glass.
                for(int K=1;K<9;++K)P.Box(Q+.042*S,Y-.329,.501+K*(1.36/9.),.041,.009,.009,Paper,1);
                for(double H:{.47,1.921,2.85})
                {
                    P.Box(Q,Y-.246,H,.199,.156,.074,0x9a5232,1);
                    P.Box(Q,Y-.326,H,.163,.018,.038,Ink,1);
                    for(double Offset:{-.066,.066})Joinery.Turn({Q+Offset,Y-.333,H},{Q+Offset,Y-.35,H},.011,.008,Brass,8,1);
                }
            }
            Joinery.Allotment(X,Y,Z0);
            if(Lobby && Station==0)Room.CaseLight=FVector(X-.591,Y-1.05,2.54);
            P.Box(X,Y-.221,.966,.048,.052,.855,Brass,2);
            P.Box(X,Y-.235,.643,.422,.099,.164,0x74412e,1);
            P.Box(X,Y-.289,.643,.394,.013,.137,Ink,2);
            Type(P,TEXT("BLEED"),2,X,Y-.299,.643,.342,.082,Paper,.15);
            Joinery.Turn({X,Y-.204,1.085},{X,Y-.312,1.085},.096,.064,Brass,24,1);
            Joinery.Turn({X,Y-.311,1.085},{X,Y-.368,1.085},.033,.033,Ink,16,1);
        };
        // Cross gallery and rear landing connect both outside walks. A pair
        // of open thresholds joins these circulation loops to the suites.
        const double Mid=Landing+Common*.5;
        for(double Y:{Mid,D-Return*.5})
        {
            P.Box(0,Y,.009,Usable*2+.35,1.68,.018,Paint,7);
            for(int S:{-1,1})P.Box(0,Y+S*.674,.021,Usable*2+.26,.045,.012,Brass,2);
        }
        if(Gallery>0.)for(int S:{-1,1})
        {
            Carpet(S*(W-Gallery*.5),D*.5,D-.56,1.46);
            for(int J=0;J<Rows+2;++J)
            {
                const double Y=Hall+(D-Hall-1.5)*(J+.5)/(Rows+2);
                Joinery.Sash(S,W,Y,2.672,(J+Floor+Kind)%9,Kind==3,false);
            }
        }

        auto Fern=[&](double X,double Y,double Radius)
        {
            Solid(X,Y,.284,Radius,Radius,.57,Jade,2);
            P.Box(X,Y,.532,Radius+.06,Radius+.06,.097,Brass,2);
            P.Box(X,Y,.588,Radius-.06,Radius-.06,.041,Dark,6);
            for(int K=0;K<13;++K)
            {
                double T=K*2.398,Breadth=Roll(.28,.54);
                FVector Tip(X+Breadth*FMath::Cos(T),Y+Breadth*FMath::Sin(T),Roll(1.08,1.87));
                FVector Root(X,Y,.606),Elbow=Root+(Tip-Root)*.68+FVector(0,0,.18);
                FVector Fin(-FMath::Sin(T)*.094,FMath::Cos(T)*.094,0);
                P.Quad(Root,Elbow+Fin,Tip,Elbow-Fin,K%2?0x456645:0x719153,4);
                P.Beam(Root,Elbow,.018,0x82733E,4);
            }
        };
        // Shared amenities at the bend. A reading island in residential
        // buildings, a records desk in offices and tea service in hotels.
        const double Nook=6.56*Hand;
        Solid(Nook,Mid,.428,3.21,1.21,.856,Walnut,4);
        P.Box(Nook,Mid,.888,3.295,1.308,.097,Porcelain,2);
        P.Box(Nook,Mid,.19,3.238,1.24,.041,Brass,2);
        for(int K=-2;K<=2;++K)
        {
            double X=Nook+.55*K;
            if(Kind==7)
            {
                P.Box(X,Mid,.956,.34,.29,.033,Bone,2);
                P.Box(X,Mid,1.041,.145,.145,.161,Paint,2);
                P.Box(X+.086,Mid,1.052,.06,.042,.056,Brass,2);
            }
            else for(int J=0;J<3+(K+2)%3;++J)
            {
                P.Box(X+.021*(J%2),Mid,.957+J*.054,.359,.477,.052,Kind==3?Paper:Fabric[(K+2+J)%6],4);
            }
        }
        Fern(-Nook-1.27*Hand,Mid,.895);
        Solid(-Nook+1.08*Hand,Mid,.235,2.37,.755,.47,Walnut,4);
        P.Box(-Nook+1.08*Hand,Mid,.486,2.38,.79,.132,Runner,4);
        Pendant(0,Mid,2.71);

        if(Lobby)
        {
            // Check-in occupies one side of the foyer, with a return counter
            // on the clerk's side. The exit-to-lift line stays clear.
            const double X=Kind==0?-4.17:4.15;
            Solid(X,4.62,.556,4.43,.921,1.112,Paint,4);
            Solid(X+1.917,5.63,.554,.596,1.113,1.108,Paint,4);
            P.Box(X,4.62,1.123,4.538,1.012,.087,Porcelain,2);
            P.Box(X+1.917,5.66,1.123,.643,1.164,.087,Porcelain,2);
            for(int K=-4;K<=4;++K)
                P.Box(X+K*.471,4.147,.486,.047,.039,.804,Brass,2);
            P.Box(X,4.627,1.185,.633,.421,.042,Dark,4);
            for(int T:{-1,1})
            {
                P.Box(X+.147*T,4.627,1.216,.274,.398,.023,Paper,0);
                const double Stand=X+T*1.66;
                auto Spun=[&](double H0,double H1,double R0,double R1,uint32 Hue,int Metal,double Glow=0.)
                {
                    Joinery.Turn({Stand,4.61,H0},{Stand,4.61,H1},R0,R1,Hue,18,Metal,Glow);
                };
                Spun(1.166,1.187,.144,.14,Dark,1);
                Spun(1.187,1.237,.13,.062,Brass,1);
                Spun(1.237,1.556,.033,.018,Walnut,4);
                Spun(1.468,1.562,.026,.052,Brass,1);
                Spun(1.558,1.673,.126,.146,0xffcd85,3,.93);
                Spun(1.673,1.689,.201,.204,Brass,1);
                Spun(1.689,1.784,.203,.146,Kind==7?0x803a32:Paint,2);
                Spun(1.784,1.837,.146,.059,Kind==7?0x803a32:Paint,2);
                Spun(1.837,1.851,.063,.061,Brass,1);
                Spun(1.851,1.911,.022,.012,Dark,1);
            }
            Joinery.Concierge(Kind,X,4.62,Paint,L.Seed);
            Joinery.LobbyReturn(Kind,X,4.62,Paint);
            Joinery.Dispatch(Kind,X,4.62,Paint);
            Fern(-X,5.72,.927);
            Pendant(X,4.71,2.724);
        }
        else
        {
            for(int T:{-1,1})Fern(T*5.74,4.85,.743);
        }

        for(int F=0;F<2;++F)
        {
            const double Y0=F?Landing+Common:Hall,Y1=F?D-Return:Landing;
            const double MidY=(Y0+Y1)*.5,Len=Y1-Y0,Core=Centre[F],Side=Half[F];
            const double Facing=Core>0?-1.:1.;
            Collector(Core+Facing*(Side+1.44),Y0,F);
            // Enamel board with clipped rain chits in the opposite bay.
            const double Board=Core-Facing*(Side+2.54);
            P.Box(Board,Y0-.117,1.957,3.188,.115,1.719,Walnut,4);
            P.Box(Board,Y0-.184,1.957,3.026,.064,1.551,0x254A48,4);
            for(int K=-2;K<=2;++K)
            {
                const double X=Board+K*.559,H=1.984+.103*(K%2);
                P.Box(X,Y0-.229,H,.475,.028,.794,Paper,0);
                P.Box(X,Y0-.258,H+.359,.143,.043,.076,Brass,2);
                for(int J=0;J<5;++J)P.Box(X,Y0-.251,H+.133-.071*J,J==0?.207:.324,.016,.027,J?Ink:Runner,4);
            }
            for(int S:{-1,1})
            {
                // The perimeter walk is separated from the suites even at
                // the rear windows. Each wing closes at the common rooms.
                if(Gallery>0.)Solid(S*Usable,MidY,Height*.5,.14,Len,Height,Plaster,0);
                const double Tip=Core+S*Side;
                const double Span=Usable-S*Tip;
                Solid(Tip+S*Span*.5,Y1,Height*.5,Span,.144,Height,Paint,4);
                P.Box(Tip+S*Span*.5,Y1+.094,1.11,Span,.05,.064,Brass,2);
                P.Box(Tip+S*Span*.5,Y1+.093,2.84,Span,.051,.082,Brass,2);
                const double Pipe=Tip-.211*S;
                P.Box(Pipe,MidY,Height-.54,.087,Len,.087,Jade,2);
                for(int J=1;J<Len;++J)P.Box(Pipe,Y0+J,Height-.54,.136,.062,.136,Brass,2);
                // Segmented eyebrow arches over the two entrance galleries.
                for(int K=0;K<10;++K)
                {
                    auto Arch=[&](int J)
                    {
                        const double T=UE_DOUBLE_PI*J/20.;
                        return FVector(Core+S*Side*FMath::Cos(T),Y0-.112,2.242+.849*FMath::Sin(T));
                    };
                    P.Beam(Arch(K),Arch(K+1),.132,Walnut,4);
                    if(K%2==0)P.Beam(Arch(K),Arch(K)+FVector(0,0,Height-.12-Arch(K).Z),.045,Brass,2);
                }
                P.Box(Tip,Y0-.124,1.117,.17,.178,2.235,Paint,4);
                P.Box(Tip,Y0-.124,2.215,.295,.226,.133,Brass,2);
            }
            if(Kind==0)
            {
                const double U=Core+Facing*(Side+3.882);
                for(int J=-2;J<=2;++J)
                {
                    double Q=U+.621*J;
                    P.Box(Q,Y0-.131,1.65,.554,.091,2.729,Paint,4);
                    Joinery.Pipe({Q,Y0-.212,.441},{Q,Y0-.212,2.836},.055);
                    Joinery.Dial({Q,Y0-.281,1.949},.211,8.+J*2.);
                    P.Box(Q,Y0-.234,1.085,.272,.086,.16,Paper,2);
                }
            }
            if(Kind==0 || (Kind==7 && F==1))
            {
                Carpet(Core,MidY,Len-.08,1.884);
                Pendant(Core,MidY,2.713);
            }
            else
            {
                // Two independent ways round a long island. Clear the ends
                // so guests can cross over without entering a tenant's room.
                const double R=Kind==7?1.18:.87;
                const double Run=Len-3.32;
                for(int S:{-1,1})Carpet(Core+S*(R+Side)*.5,MidY,Len-.08,1.381);
                Solid(Core,MidY,.422,R*2,Run,.844,Paint,4);
                P.Box(Core,MidY,.846,R*2+.086,Run+.064,.081,Brass,2);
                if(Kind==7)
                {
                    P.Box(Core,MidY,.903,R*2-.134,Run-.16,.074,0x997351,7);
                    Joinery.Century(Core,MidY,.94,.752,.803,L.Seed);
                    for(int J=0;J<int(Run);++J)
                    {
                        double Y=MidY+J-(int(Run)-1)*.5;
                        for(int T:{-1,1})
                        {
                            const double High=Roll(1.313,1.936);
                            if(FMath::Abs(Y-MidY)>.529 && Y>MidY-Run*.5+.97)
                                Joinery.Century(Core+.529*T,Y,.941,.361,(High-1.)*.658,L.Seed%31+J);
                        }
                    }
                }
                else
                {
                    P.Box(Core,MidY,1.688,1.28,Run-.06,1.612,Walnut,4);
                    const double End=MidY-Run*.5;
                    P.Box(Core,End,1.682,1.192,.082,1.464,Paint,2);
                    Type(P,TEXT("RECEIPTS"),0,Core,End-.047,2.16,1.025,.194,Paper,.29);
                    for(int J=0;J<3;++J)
                    {
                        P.Box(Core,End-.075,1.227+.293*J,.841,.071,.109,Brass,2);
                        P.Box(Core,End-.118,1.236+.293*J,.724,.017,.046,Ink,2);
                    }
                    const int Bays=FMath::Max(2,int(Run/.69));
                    for(int T:{-1,1})for(int J=0;J<Bays;++J)for(int K=0;K<4;++K)
                    {
                        const double Y=MidY-Run*.5+Run*(J+.5)/Bays;
                        P.Box(Core+.658*T,Y,1.111+K*.388,.054,Run/Bays-.058,.331,Ink,2);
                        P.Box(Core+.695*T,Y,1.111+K*.388,.064,.214,.069,Brass,2);
                    }
                }
                if(Lobby && !F)Room.CaseLight=FVector(Core+.72,MidY-Run*.5-1.064,2.59);
                if(Kind==7)Joinery.HotelCourt(Core,MidY,Run,Height,L.Seed,Paint);
                else
                {
                    Joinery.Atrium(Kind,Core,MidY,Run,Height,L.Seed,Paint);
                    Joinery.Sorter(Core,MidY-Run*.5,Run,Height,Paint,L.Seed);
                }
                Pendant(Core-1.95,MidY,2.769);
            }
        }
    }
    else Carpet(0,(D+Hall)*.5,D-Hall-.32,1.93);
    for(int I=0;I<Rows;++I)
    {
        double Y=Hall+Occupied*I/Rows+(I>=Bend?Common:0.);
        P.Box(0,Y,Height-.136,2*W,.22,.27,Walnut,4);
        P.Box(0,Y,Height-.278,2*W,.16,.034,Brass,2);
        if(!Tower && (I==0 || I==Rows-1))Pendant(0,Y+1.03,2.77);
    }
    for(int S:{-1,1})
    {
        double Near=Hall,Previous=Kind==6?2.19:Kind==2?1.74:Kind==4?1.99:Kind==1?1.923:1.644;
        for(int I=0;I<Rows;++I)
        {
            const int Wing=I>=Bend?1:0;
            if(I==Bend)Near=Landing+Common;
            const double Far=I+1==Rows?D-Return:I+1==Bend?Landing:
                Hall+Occupied*(I+1)/Rows+Wing*Common+Roll(-.28,.28);
            // Independent tenancy depths. Keep the same random draw as the old
            // corridor while opening alternating commercial bays on either side.
            const double BaseEdge=Tower?Half[Wing]+S*Centre[Wing]:Roll(1.42,2.38)+(I==0?.28:0.);
            const double Recess=I%2==(S>0?0:1)?.389:0.;
            const double Edge=Tower?BaseEdge:Kind==6?2.38+BaseEdge*.214+Recess:
                Kind==1?1.971+BaseEdge*.229+Recess:Kind==4?2.272+BaseEdge*.137:
                Kind==2?1.669+BaseEdge*.244+Recess:1.789+BaseEdge*.225;

            const double A=Usable-Edge,B=Far-Near;
            const int Suite=1+I*2+int(S>0);
            const bool Flip=Dice.FRand()<.5;
            const double Cut=A*Roll(.47,.555);
            const double Door=B*Roll(.36,.52);
            const uint32 Cloth=Fabric[Dice.RandRange(0,5)];
            const uint32 Finish=Dice.FRand()<.5?0xDFCFB5:0xC2B799;
            // U runs outwards from the corridor. V runs between demising
            // walls, mirrored separately for each lease. Both transforms
            // apply to furniture, collision, lights and hand-painted trim.
            auto MX=[&](double U){return S*(Edge+U);};
            auto MY=[&](double V){return Flip?Far-V:Near+V;};
            auto Box=[&](double U,double V,double Z,double Du,double Dv,double H,uint32 C,int M=0,double G=0.)
            { P.Box(MX(U),MY(V),Z,Du,Dv,H,C,M,G); };
            auto Block=[&](double U,double V,double Du,double Dv)
            { Room.Block(MX(U),MY(V),Du,Dv); };
            auto Rail=[&](double U,double V,double Z,double U1,double V1,double Z1,double T,uint32 C)
            { P.Beam(FVector(MX(U),MY(V),Z),FVector(MX(U1),MY(V1),Z1),T,C,2); };
            const double Start=Tower?Edge:FMath::Min(Previous,Edge);
            Solid(S*(Usable+Start)*.5,Near,Height*.5,Usable-Start,.144,Height,Walls[Kind],Kind==4?2:Kind==5?8:0);
            if(!Tower)
            {
                // The first bay has room for a public stand. The later thresholds
                // carry only an overhead truss, leaving the suite doors unblocked.
                if(!I)
                {
                    if(S>0 && (Kind==1 || Kind==6))
                        Joinery.SettlementBay(Kind,Start,Near,Paint,TradeOf(L),L.Arcade,Floor,Room);
                    else
                    {
                        Joinery.TradeWall(Kind,S,Start,Near,Height,Paint,TradeOf(L),I);
                        if(Kind==1 || Kind==6 || (Kind==4 && S<0))
                            Joinery.Gathering(Kind,S,Start,Near,TradeOf(L)+(S>0?3:0),Paint,Room);
                    }
                }
                Joinery.Threshold(Kind,S,Start,Near,Height,I,L.Seed,Paint);
            }
            P.Box(S*(Usable+Start)*.5,Near,.117,Usable-Start,.197,.23,Walnut,4);
            Previous=Edge;
            const bool Open=(Kind==6 || Kind==1 || Kind==2 || (Kind==7 && !Floor));
            const double ShopGap=FMath::Min(2.23,FMath::Min(Door,B-Door)-.388);
            const double Gate=(Kind==6 || Kind==1)?ShopGap:Open?1.28:.765;
            if(FParse::Param(FCommandLine::Get(),TEXT("GuildAudit")))
                UE_LOG(LogTemp,Display,TEXT("VEY Portal %d %d %.5f %.5f %.5f"),Kind,Suite,MX(0.),MY(Door),Gate);
            if(!Tower && (I==0 || ((I+Suite+Floor)&1)==0))
            {
                // Cabinet goes on the first clear section, with the door jamb
                // and its projecting lamp excluded regardless of the flip.
                const double Jamb=MY(Door);
                const double FrontEnd=Jamb-Gate-(Flip?.45:.155);
                const double BackStart=Jamb+Gate+(Flip?.155:.45);
                const bool Front=FrontEnd-Near>=1.19 || FrontEnd-Near>Far-BackStart;
                Joinery.Stall(Kind,S,Edge,Front?Near+.39:BackStart,Front?FrontEnd:Far-.39,Suite,L.Seed,Paint,Room);
            }
            const double Top=Open?2.79:2.34;
            auto Pier=[&](double V0,double V1)
            {
                const double V=(V0+V1)*.5,Len=V1-V0;
                Box(0,V,Height*.5,.144,Len,Height,Kind==0?Finish:Walls[Kind],Kind==4?2:Kind==5?8:0);
                for(double H0:{1.231,Height-.349})
                    Box(-.089,V,H0,.064,Len,.067,Kind==2?0xc17b36:Kind==4?Paint:Brass,2);
                Block(0,V,.144,Len);
                Box(-.083,V,.52,.047,Len,1.04,Paint,4);
                Box(-.097,V,1.055,.062,Len,.04,Brass,2);
                Box(-.106,V,.081,.075,Len,.162,Dark,4);
                Box(-.139,V,1.026,.071,Len,.071,Brass,2);
                // Carry the floor UVs under a fourteen-centimetre contact falloff.
                const int Stone=Kind==0 || Kind==5 || Kind==7?4:7;
                const double AX=MX(-.144),BX=MX(-.284);
                const double X0=FMath::Min(AX,BX),X1=FMath::Max(AX,BX);
                const double Y0=FMath::Min(MY(V0),MY(V1)),Y1=FMath::Max(MY(V0),MY(V1));
                if(X1-X0>.01 && Y1-Y0>.01)
                {
                    FBatch& Mesh=P.B[Stone];
                    const int Begin=Mesh.Colors.Num();
                    P.Quad({X0,Y0,.002},{X1,Y0,.002},{X1,Y1,.002},{X0,Y1,.002},Deck[Kind],Stone);
                    for(int K=0;K<4;++K)
                    {
                        const double X=K==0 || K==3?X0:X1;
                        const double Y=K<2?Y0:Y1;
                        const double Repeat=Stone==4?1.4:2.65;
                        Mesh.UV[Begin+K]=FVector2D((X+W+.18)/Repeat,(Y+.18)/Repeat);
                        if(X==AX)
                        {
                            const uint32 Dye=Deck[Kind];
                            FLinearColor Tint=FLinearColor::FromSRGBColor(FColor((Dye>>16)&255,(Dye>>8)&255,Dye&255))*.66f+
                                FLinearColor(.411f,.223f,.107f)*.058f;
                            Tint.A=1.f;Mesh.Colors[Begin+K]=Tint.ToFColor(false);
                        }
                    }
                }
                Box(-.144,V,.152,.022,Len,.021,0x81623e,1);
                Box(-.148,V,.024,.012,Len,.012,0x987048,1);
                const int Slats=FMath::Max(1,int(Len/.53));
                for(int J=0;J<Slats;++J)
                {
                    const double At=V0+Len*(J+.5)/Slats;
                    Box(-.119,At,.58,.036,.052,.828,Walnut,4);
                    if((J+Suite)%2)continue;
                    Box(-.145,At,.082,.004,.065,.067,0x68503b,1);
                    for(int Stud:{-1,1})Box(-.148,At+.014*Stud,.082,.008,.011,.011,Brass,1);
                }
            };
            Pier(0,Door-Gate);
            Pier(Door+Gate,B);
            Box(0,Door,(Top+Height)*.5,.146,Gate*2,Height-Top,Kind==0?Finish:Walls[Kind],Kind==4?2:Kind==5?8:0);
            for(int T:{-1,1})
            {
                Box(0,Door+T*Gate,Top*.5,.243,.122,Top,Walnut,4);
                Box(-.127,Door+T*(Gate+.018),Top*.5,.021,.036,Top,Brass,2);
            }
            Box(0,Door,Top,.25,Gate*2+.37,.165,Walnut,4);
            for(int J=0;J<12;++J)
            {
                const double T=J*UE_DOUBLE_PI/12.,U=(J+1)*UE_DOUBLE_PI/12.;
                Rail(-.15,Door+Gate*FMath::Cos(T),Top-.365+.35*FMath::Sin(T),
                     -.15,Door+Gate*FMath::Cos(U),Top-.365+.35*FMath::Sin(U),.058,Brass);
            }
            Box(0,Door,.026,.36,Gate*2,.052,Brass,2);
            Number(MX(-.10),MY(Door),Top+.30,S,Suite,.254);
            Box(-.14,Door+Gate+.275,1.83,.19,.12,.37,Ink,2);
            Box(-.229,Door+Gate+.275,1.83,.087,.092,.283,Lamp,2,1.82);
            Box(A*.5,B*.5,.012,A-.16,B-.17,.024,(Kind==4 || Kind==2)?0x938D7C:Walnut,Kind==4 || Kind==2?7:4);
            Box(A*.5,B*.5,Height-.08,A-.24,.128,.16,Dark,4);
            Pendant(MX(A*.454),MY(Door),2.66);

            // Side windows have a deep sill, central casement, coloured
            // transom, a lowered blind and folded fabric on either edge.
            const double Glass=B*.50,Span=FMath::Min(3.64,B-.94);
            Box(A-.056,Glass,1.91,.066,Span+.15,2.27,Dark,4);
            Joinery.Sash(S,Usable,MY(Glass),Span,Suite+Floor,Factory,false);
            Box(A-.162,Glass,1.034,.079,Span,.277,Paint,4);
            Box(A-.146,Glass,.787,.273,Span+.41,.097,Porcelain,2);
            for(int T:{-1,1})for(int J=0;J<5;++J)
                Box(A-.219-.024*(J%2),Glass+T*(Span*.5+.147-.086*J),1.916,.136,.095,2.438,Cloth,4);
            const int Blinds=Dice.RandRange(2,7);
            // Keep this room's random draw in sequence so later door cuts
            // remain unchanged. The winding drum sits on the selected side.
            const double Cord=Glass+(Blinds%2?1.:-1.)*(Span*.5-.169);
            Rail(A-.289,Cord,1.962,A-.289,Cord,3.036,.012,Brass);
            Box(A-.289,Cord,1.926,.032,.031,.081,Brass,2);

            // Private suites have a second, offset opening into the sleeping
            // room. Workshops keep an open span between their bays.
            if(Kind==0 || Kind==4 || (Kind==7 && Floor>0))
            {
                const double Gap=Roll(.45,.60)*B;
                for(int T:{-1,1})
                {
                    const double Len=(T>0?B-Gap:Gap)-.81;
                    const double V=T>0?B-Len*.5:Len*.5;
                    Block(Cut,V,.14,Len);
                    Box(Cut,V,Height*.5,.14,Len,Height,Finish);
                    Box(Cut,V,.145,.194,Len,.29,Walnut,4);
                    Box(Cut,Gap+T*.81,1.162,.216,.124,2.324,Paint,4);
                }
                Box(Cut,Gap,Height*.5+1.16,.14,1.62,Height-2.32,Finish);
                Box(Cut,Gap,2.324,.254,1.87,.15,Walnut,4);
                Box(Cut,Gap,2.594,.163,1.52,.395,0x709992,2,.35);
                for(int J=-2;J<=2;++J)Box(Cut,Gap+.311*J,2.594,.183,.025,.431,Brass,2);
            }

            // Reusable joinery. Solid footprints include chair legs, worktops
            // and projecting pulls so the camera cannot clip through them.
            auto Table=[&](double U,double V,double Du,double Dv,double H,uint32 C)
            {
                Block(U,V,Du,Dv);
                Box(U,V,H-.049,Du,Dv,.098,C,4);
                Box(U,V,H-.159,Du-.09,Dv-.084,.132,Dark,4);
                for(int T:{-1,1})for(int J:{-1,1})
                    {
                        const double X0=MX(U+T*(Du*.5-.085)),Y0=MY(V+J*(Dv*.5-.085));
                        Joinery.Turn({X0,Y0,0},{X0,Y0,H-.194},.038,.063,Walnut,8,4);
                        Joinery.Turn({X0,Y0,.036},{X0,Y0,.099},.056,.052,Brass,8);
                    }
                Box(U,V,H-.103,Du-.012,Dv-.012,.023,Brass,2);
            };
            auto Books=[&](double U,double V,double Z,int N)
            {
                for(int J=0;J<N;++J)
                {
                    const double H=Roll(.154,.32);
                    const double K=U+.071*(J-(N-1)*.5);
                    Box(K,V,Z+H*.5,.068,.155,H,(J%3==0)?Dark:(J%3==1)?Cloth:Paint,4);
                    Box(K,V,Z+H*.72,.069,.161,.018,Brass,2);
                }
            };
            auto Sofa=[&](double U,double V,double Len)
            {
                Block(U,V,Len,.834);
                Box(U,V,.216,Len,.81,.31,Dark,4);
                const int Pads=FMath::Max(2,int(Len/.739));
                for(int K=0;K<Pads;++K)
                {
                    double SpanU=(Len-.218)/Pads;
                    const double X0=U+(K-(Pads-1)*.5)*SpanU;
                    Box(X0,V-.112,.435,SpanU-.013,.611,.188,Cloth,8);
                    Box(X0,V-.413,.462,SpanU-.013,.027,.018,Paper,8);
                }
                Box(U,V+.294,.673,Len-.17,.205,.687,Cloth,4);
                for(int J:{-1,1})Box(U+J*(Len*.5-.073),V,.526,.146,.841,.44,Walnut,4);
                for(int J=-2;J<=2;++J)Box(U+.137*Len*J,V+.183,.756,.028,.044,.026,Brass,2);
            };
            auto Counter=[&](double U,double Len,uint32 FinishTop)
            {
                Block(U,.471,Len,.76);
                Box(U,.455,.471,Len-.051,.68,.89,Paint,4);
                Box(U,.471,.926,Len,.76,.084,FinishTop,7);
                Box(U,.086,1.211,Len,.055,.48,FinishTop,7);
                for(int J=-1;J<=1;++J)
                {
                    Box(U+J*Len/3.,.799,.487,Len/3.-.055,.063,.697,Walnut,4);
                    Box(U+J*Len/3.,.842,.724,.167,.057,.026,Brass,2);
                }
                Box(U,.227,1.69,Len,.31,.056,Walnut,4);
                Box(U,.227,1.644,Len-.16,.08,.037,Lamp,2,1.33);
                Joinery.CounterDoors(MX(U),MY(.83),Flip?-1.:1.,Len,Kind,Cloth,TradeOf(L)+Suite+Floor);
            };
            auto Cot=[&](double U,double V,double Len,bool Hospital)
            {
                const double Wide=Hospital?1.02:1.41;
                const uint32 Post=Hospital?Porcelain:Walnut;
                Block(U,V,Len,Wide);
                Box(U,V,.324,Len,Wide,.285,Post,Hospital?2:4);
                Box(U,V,.543,Len-.11,Wide-.046,.183,Paper,4);
                Box(U-.252,V,.633,Len-.65,Wide+.046,.087,Hospital?Jade:Cloth,4);
                Box(U-.163,V,.684,.069,Wide+.048,.022,Paper,4);
                Box(U+Len*.5-.354,V,.71,.426,Wide-.29,.151,Porcelain,4);
                Box(U+Len*.5-.05,V,.689,.103,Wide,.977,Post,4);
                for(int T:{-1,1})for(int J:{-1,1})
                    Box(U+T*(Len*.5-.04),V+J*(Wide*.5-.053),.442,.095,.103,.839,Post,2);
            };

            const double Front=Cut*.5,Back=(A+Cut)*.5;
            if(Kind==0 || (Kind==7 && Floor>0))
            {
                // Fitted kitchen, reading seat and a sleeping alcove. Some
                // households keep cuttings on the shelf, others keep books.
                Counter(Front,Cut-.54,Porcelain);
                Box(Front-.422,.49,.983,.65,.446,.032,Ink,2);
                Box(Front-.422,.49,1.002,.532,.342,.022,0x799190,2);
                Rail(Front-.422,.266,.967,Front-.422,.266,1.293,.049,Brass);
                Rail(Front-.422,.266,1.293,Front-.422,.51,1.293,.049,Brass);
                for(int J=0;J<3;++J)
                {
                    double U=Front+.13+.184*J;
                    Box(U,.513,1.092,.121,.123,.252,Cloth,2);
                    Box(U,.513,1.224,.13,.132,.044,Brass,2);
                }
                if(Suite%3==1)
                {
                    Box(Front,.232,1.849,.307,.232,.249,Cloth,2);
                    for(int J=-3;J<=3;++J)Rail(Front,.215,1.95,Front+.095*J,.239,Roll(2.11,2.42),.049,0x608252);
                }
                else Books(Front,.218,1.722,13);
                Sofa(Front,B-.666,FMath::Min(Cut-.65,2.53));
                Box(Front,B*.59,.032,Cut-.66,B*.373,.013,Cloth,4);
                Cot(Back,.996,2.093,false);
                Table(Back,B-.544,2.05,.781,.798,Walnut);
                Books(Back+.422,B-.487,.798,9);
                Box(Back-.444,B-.62,.814,.437,.276,.031,Paper);
                // Every household owns a different woven memory of the sea.
                // Local U,V keeps it behind the settee on both mirrored plans.
                const int Family=(Suite+L.Seed%17+Floor)%6;
                Joinery.LodgerBench(MX(Back),MY(B),S,Flip?1:-1,Kind==7?3:Family%3,Cloth);
                const double Loom=FMath::Min(Cut-.46,2.183);
                Box(Front,B-.164,2.634,Loom+.108,.075,.059,Brass,2);
                for(int K=-8;K<=8;K++)
                {
                    const double U=Front+Loom*K/17.,SpanU=Loom/17.;
                    const double Hem=1.283+.069*FMath::Cos(K*.721+Family);
                    const double Ridge=1.797+.263*FMath::Sin(K*.631+Family);
                    Box(U,B-.156,(Hem+2.623)*.5,SpanU,.028,2.623-Hem,Fabric[Family],8);
                    Box(U,B-.181,(Hem+Ridge)*.5,SpanU,.025,Ridge-Hem,Paint,8);
                    Box(U,B-.184,Ridge,SpanU,.036,.067,Bone,8);
                    Box(U,B-.187,Hem+.123,SpanU,.031,.048,Brass,8);
                    for(int T:{-1,1})Box(U+.247*SpanU*T,B-.161,Hem-.063,.021,.023,.139,Paper,8);
                    const double Q=K-(Family%2?4.:-4.);
                    if(FMath::Abs(Q)<2.65)Box(U,B-.192,2.286,SpanU,.029,.183*FMath::Sqrt(6.96-Q*Q),Paper,8);
                }
                const double Bottle=MX(Back-.842),Depth=MY(B-.52);
                const uint32 Tint=Family%2?0x688276:0x91513a;
                Joinery.Turn({Bottle,Depth,.798},{Bottle,Depth,1.019},.085,.131,Tint,12);
                Joinery.Turn({Bottle,Depth,1.019},{Bottle,Depth,1.137},.131,.046,Tint,12);
                Joinery.Turn({Bottle,Depth,1.137},{Bottle,Depth,1.221},.046,.051,Brass,12);
                Joinery.Turn({Bottle,Depth,1.221},{Bottle,Depth,1.26},.044,.042,Walnut,12,4);
                for(int T=-2;T<=2;++T)
                    Box(Back-.444,B-.616+.036*T,.833,.234+.042*(T%2),.008,.004,Ink,2);

                if(Kind==7)
                {
                    Block(A-.756,B-1.59,.72,.55);
                    for(int J=0;J<2;++J)
                    {
                        Box(A-.756,B-1.59,.18+.314*J,.72,.55,.304,Cloth,4);
                        for(int T:{-1,1})Box(A-.756+.232*T,B-1.59,.18+.314*J,.042,.562,.313,Brass,2);
                    }
                }
            }
            else if(Kind==4)
            {
                Counter(Front,Cut-.58,Porcelain);
                for(int J=-4;J<=4;++J)
                {
                    double H=Roll(.112,.259);
                    Box(Front+.184*J,.21,1.72+H*.5,.126,.144,H,J%2?Jade:0x8A582B,2);
                    Box(Front+.184*J,.21,1.73+H,.073,.078,.075,Porcelain,2);
                }
                Sofa(Front,B-.66,1.91);
                Cot(Back,.875,2.15,true);
                Cot(Back,B-.875,2.15,true);
                for(int T:{-1,1})
                {
                    const double V=T>0?B-1.53:1.53;
                    Box(Back,V,2.72,2.27,.045,.063,Brass,2);
                    Block(Back+.786,V,.581,.121);
                    for(int J=0;J<6;++J)Box(Back+.552+J*.084,V+.038*(J%2),1.69,.099,.072,2.04,J%2?Jade:0x79AA94,4);
                }
                Box(Front,B-.112,1.95,.68,.12,.214,0xA43532,2);
                Box(Front,B-.119,1.95,.214,.12,.68,0xA43532,2);
            }
            else if(Kind==2)
            {
                // A flywheel, boiler, pressure pipes and a tool bench.
                const double U=A*.615;
                Table(Front,.627,2.36,.958,.878,Walnut);
                for(int J=-2;J<=2;++J)
                    Box(Front+.356*J,.55,1.06,.169,.46,.364,J%2?Brass:Ink,2);
                Block(U,B-1.124,2.665,1.784);
                Box(U,B-1.124,.366,2.665,1.784,.693,Ink,2);
                Box(U,B-.737,1.35,1.62,.913,1.61,Paint,2);
                for(int J=0;J<16;++J)
                {
                    double T=2.*PI*J/16.,T1=2.*PI*(J+1)/16.;
                    double Q=U+.945*FMath::Cos(T),Z=1.529+.945*FMath::Sin(T);
                    Rail(Q,B-1.53,Z,U+.945*FMath::Cos(T1),B-1.53,1.529+.945*FMath::Sin(T1),.115,Brass);
                    if(J%2==0)Rail(U,B-1.53,1.529,Q,B-1.53,Z,.065,Ink);
                }
                Box(U,B-1.44,1.529,.273,.72,.273,Brass,2);
                Joinery.MillBearing(MX(U),MY(B-1.53),Flip?1:-1,Paint);
                for(int J=0;J<3;++J)
                {
                    double X=U-.734+J*.734;
                    Box(X,B-.48,Height*.5,.178,.178,Height,0xA56535,2);
                    Box(X,B-.48,2.72,.26,.26,.13,Ink,2);
                }
            }
            else if(Kind==5)
            {
                // A central aisle with two banks of seats facing a proscenium.
                const double Mid=A*.5;
                Box(Mid,.141,1.88,A-.79,.116,3.21,Dark,4);
                Box(Mid,.218,1.97,A-.99,.044,2.681,0xECD7AE,2,.43);
                for(int T:{-1,1})for(int J=0;J<6;++J)
                {
                    Box(Mid+T*(Mid-.29-.112*J),.29+.057*(J%2),1.96,.143,.153,3.71,Paint,4);
                }
                for(int J=0;J<3;++J)for(int T:{-1,1})
                    Sofa(Mid+T*(A*.25+.106),B-.963-1.547*J,FMath::Min(3.273,Mid-1.968));
            }
            else if(!Floor && (Kind==1 || Kind==6))
            {
                // Match the least significant digit of BoroughLetters' mixed
                // radix address. The two directories occupy distinct ranges.
                const int Trade=TradeOf(L);
                const int Shop=Trade+(Kind==6?16:0);
                static constexpr uint32 StockTint[]={0xB67238,0x73904A,0xCE9343,0xAC4131,0xB4BA58,0x538050,0x86B4AC,0xAB475A,
                    0xA67449,0xB65331,0x794931,0x567779,0x638553,0xCC9955,0x79953A,0xDB903F};
                const uint32 Dye=StockTint[Trade];
                // Small turned objects use circular profiles, with a closed
                // top. Each ring is measured up from the display surface.
                auto Vessel=[&](double U,double V,double Base,double Bottom,double Rim,double H,uint32 C,int M,double G=0.)
                {
                    auto Pt=[&](int J,double R,double Z)
                    {
                        double T=UE_DOUBLE_PI*J*.25*S*(Flip?-1.:1.);
                        return FVector(MX(U+R*FMath::Cos(T)),MY(V+R*FMath::Sin(T)),Base+Z);
                    };
                    for(int J=0;J<8;++J)
                    {
                        P.Quad(Pt(J,Bottom,0),Pt(J+1,Bottom,0),Pt(J+1,Rim,H),Pt(J,Rim,H),C,M,G);
                        if(Rim>.0001)P.Quad(Pt(J,Rim,H),Pt(J+1,Rim,H),Pt(0,0,H),Pt(0,0,H),C,M,G);
                    }
                };
                auto Jar=[&](double U,double V,double Z,uint32 C,double H)
                {
                    Vessel(U,V,Z,.082,.109,H*.77,C,2);
                    Vessel(U,V,Z+H*.77,.109,.061,H*.23,C,2);
                    Vessel(U,V,Z+H,.069,.072,.037,Brass,2);
                    Box(U,V-.105,Z+H*.46,.117,.017,.087,Paper,0);
                };
                auto Tea=[&](double U,double V,double Z)
                {
                    Vessel(U,V,Z,.124,.132,.023,Jade,2);
                    Vessel(U,V,Z+.023,.053,.089,.119,Porcelain,2);
                    Vessel(U,V,Z+.142,.076,.076,.004,0x6D341B,2);
                    Box(U+.098,V,Z+.09,.055,.027,.067,Brass,2);
                };
                auto Dial=[&](double U,double V,double Z)
                {
                    Box(U,V,Z+.136,.263,.269,.273,Jade,2);
                    for(int J=0;J<12;++J)
                    {
                        const double T=UE_DOUBLE_PI*J/6.,E=T+UE_DOUBLE_PI/6.;
                        Rail(U+.174*FMath::Cos(T),V,Z+.32+.174*FMath::Sin(T),
                             U+.174*FMath::Cos(E),V,Z+.32+.174*FMath::Sin(E),.028,Brass);
                    }
                    Rail(U,V,Z+.32,U+.113,V,Z+.41,.023,Bone);
                    Box(U,V,Z+.32,.066,.159,.066,Brass,2);
                };
                auto Display=[&](double U,double V,double Z,int N)
                {
                    uint32 C=Fabric[(Suite+N)%6];
                    switch(Shop)
                    {
                    case 1: case 6: case 11: case 14: // new books, tide tables, bindings and lamp-lit folios
                        if(Shop==6 && !(N%2))Dial(U,V,Z);
                        else if(Shop==11)
                        {
                            for(int J=0;J<3+(N%3);++J)
                            {
                                const double Q=U+.027*(J%2);
                                Box(Q,V,Z+.041+.081*J,.324,.258,.075,J%2?C:Dark,4);
                                Box(Q,V-.127,Z+.041+.081*J,.304,.017,.044,Paper);
                            }
                        }
                        else Books(U,V,Z,4+N%2);
                        break;
                    case 2: // chandlery. Bound beeswax tapers on copper trays.
                        Vessel(U,V,Z,.17,.191,.038,Brass,2);
                        for(int J=-1;J<=1;++J)
                        {
                            const double H=.214+.053*((J+N+1)%4);
                            Vessel(U+J*.102,V,Z+.038,.046,.043,H,Bone,2);
                            Box(U+J*.102,V,Z+H+.058,.012,.012,.041,Dark,4);
                            if(!J && N%2)Vessel(U,V,Z+H+.064,.023,.003,.086,Lamp,2,2.6);
                        }
                        break;
                    case 3: case 26: case 28: // tea rooms, roasters and tea merchants
                        if(Shop==28 && N%2)Jar(U,V,Z,Jade,.296);
                        else if(Shop==26 && N%2)
                        {
                            Box(U,V,Z+.122,.244,.227,.244,Walnut,4);
                            Vessel(U,V,Z+.245,.064,.172,.177,Brass,2);
                            Rail(U,V,Z+.445,U+.166,V,Z+.445,.024,Ink);
                            Box(U+.17,V,Z+.478,.037,.037,.119,Dark,4);
                        }
                        else Tea(U,V,Z);
                        break;
                    case 5: // dry goods. Woven bolts with contrasting end bands.
                        for(int J=0;J<4;++J)
                        {
                            Box(U,V,Z+.037+.073*J,.389,.303,.072,Fabric[(J+N)%6],8);
                            Box(U-.108,V,Z+.037+.073*J,.041,.312,.076,Bone,4);
                        }
                        break;
                    case 7: case 13:
                        for(int J=0;J<(Shop==13?4:1);++J)
                            Box(U+.013*J,V,Z+.014+.028*J,.334,.352,.027,Paper);
                        Vessel(U-.04,V,Z+(Shop==13?.112:.028),.074,.057,.126,Ink,2);
                        Rail(U-.04,V,Z+.136,U+.12,V,Z+.521,.016,Brass);
                        Rail(U+.058,V,Z+.396,U+.143,V,Z+.558,.056,C);
                        break;
                    case 8: // split open reading copy
                        Box(U,V,Z+.025,.459,.315,.051,Walnut,4);
                        for(int T:{-1,1})
                        {
                            Box(U+.109*T,V,Z+.067,.207,.296,.042,Bone);
                            for(int J=-2;J<=2;++J)
                                Box(U+.109*T,V+.042*J,Z+.09,.149,.009,.005,Ink);
                        }
                        break;
                    case 9: // twin piston hand pumps
                        Dial(U,V,Z);
                        for(int T:{-1,1})
                        {
                            Vessel(U+.156*T,V+.084,Z,.042,.042,.476,0x548680,2);
                            Vessel(U+.156*T,V+.084,Z+.398,.067,.067,.04,Brass,2);
                        }
                        break;
                    case 10: case 15: // chart drawers. A rolled folio and survey pins.
                        Box(U,V,Z+.021,.417,.367,.042,Paper);
                        Box(U+.174,V,Z+.073,.066,.391,.066,Porcelain);
                        Rail(U-.119,V-.139,Z+.052,U+.093,V+.118,Z+.052,.021,Jade);
                        for(int J=-1;J<=1;++J)Box(U+.085*J,V+.087*J,Z+.065,.041,.041,.044,Brass,2);
                        break;
                    case 12: case 29: // calibrated assay weights on a hanging beam
                        Rail(U,V,Z,U,V,Z+.439,.035,Brass);
                        Rail(U-.215,V,Z+.417,U+.215,V,Z+.417,.024,Brass);
                        for(int T:{-1,1})
                        {
                            Rail(U+T*.147,V,Z+.218,U+T*.147,V,Z+.414,.012,Brass);
                            Vessel(U+T*.147,V,Z+.154,.039,.093,.064,Brass,2);
                        }
                        break;
                    case 17: case 19: case 21: // roots, citrus pyramids and wrapped greens
                        Box(U,V,Z+.067,.437,.41,.134,Walnut,4);
                        for(int J=0;J<5;++J)
                        {
                            double X=U+(J==4?0.:(J%2?.096:-.096));
                            double Y=V+(J==4?0.:(J>1?.096:-.096));
                            double Level=Z+.132+(J==4?.113:0.);
                            uint32 Skin=Shop==17?0xC87935:Shop==19?(N%2?0xA43A23:0xD89727):0x598D3D;
                            Vessel(X,Y,Level,.051,.093,.059,Skin,0);
                            Vessel(X,Y,Level+.059,.093,Shop==21?.016:.061,Shop==21?.161:.068,Skin,0);
                            if(Shop==21)Rail(X,Y,Level+.115,X+.06,Y,Level+.266,.034,0x8DA947);
                        }
                        break;
                    case 18:
                        Vessel(U,V,Z,.134,.181,.129,0xAB6942,2);
                        Vessel(U,V,Z+.129,.167,.019,.165,N%2?0xBC4222:0xC89728,6);
                        Rail(U+.046,V,Z+.226,U+.153,V,Z+.374,.023,Brass);
                        break;
                    case 20:
                        Vessel(U,V,Z,.134,.134,.293,0xBE9A51,2);
                        Vessel(U,V,Z+.292,.143,.143,.033,Ink,2);
                        Box(U,V-.134,Z+.157,.171,.018,.139,Paper);
                        Box(U,V-.147,Z+.147,.071,.012,.084,0x8D9638);
                        break;
                    case 22: // fish laid on beds of salt
                        Box(U,V,Z+.062,.46,.428,.125,Porcelain,6);
                        for(int T:{-1,1})
                        {
                            double Y=V+T*.081;
                            Rail(U-.112,Y,Z+.178,U+.131,Y,Z+.178,.104,0x8CB1AE);
                            for(int J:{-1,1})Rail(U-.107,Y,Z+.183,U-.203,Y+.057*J,Z+.183,.034,Ink);
                            Box(U+.089,Y,Z+.234,.027,.027,.014,Ink);
                        }
                        break;
                    case 23:
                        Vessel(U,V,Z,.132,.099,.053,Brass,2);
                        Vessel(U,V,Z+.052,.083,.121,.231,N%2?Lamp:0x70C8B4,2,1.526);
                        Vessel(U,V,Z+.284,.139,.025,.083,Brass,2);
                        break;
                    case 24: // auction gavel and numbered lot
                        if(N==0)
                        {
                            Vessel(U,V,Z,.179,.179,.061,Dark,4);
                            Rail(U-.112,V,Z+.106,U+.112,V,Z+.106,.037,Walnut);
                            Box(U+.103,V,Z+.128,.087,.193,.116,Brass,2);
                        }
                        else Jar(U,V,Z,C,.271+.036*N);
                        break;
                    case 27: case 16:
                        Vessel(U,V,Z,.138,.18,.239,Walnut,4);
                        Vessel(U,V,Z+.239,.18,.138,.239,Walnut,4);
                        for(double H:{.103,.337})Vessel(U,V,Z+H,.169,.167,.044,Ink,2);
                        if(Shop==27)Vessel(U,V,Z+.479,.127,.127,.061,Brass,2);
                        break;
                    case 30:
                        Jar(U,V,Z,0x66813F,.332);
                        Box(U,V-.119,Z+.158,.039,.021,.052,Jade,2);
                        break;
                    case 31:
                        Vessel(U,V,Z,.201,.221,.029,Porcelain,2);
                        for(int J=-1;J<=1;++J)
                        {
                            Vessel(U,V+.108*J,Z+.028,.061,.09,.048,0xAF5626,4);
                            Vessel(U,V+.108*J,Z+.076,.09,.044,.062,0xD49C49,4);
                        }
                        break;
                    default: // mixed grocers, sundries and unassigned stalls
                        if((N+Suite)%2)Jar(U,V,Z,C,Shop==4?.193:.314);
                        else
                        {
                            Box(U,V,Z+.109,.324,.284,.217,Dye,4);
                            Box(U,V,Z+.112,.043,.29,.228,Paper,4);
                        }
                    }
                };
                // Each room has a service side and a public side. Keep the
                // diagonal from the surveyed doorway to the window open.
                const bool Sitting=Shop==3 || Shop==8 || Shop==26;
                const bool Library=Shop==1 || Shop==6 || Shop==11 || Shop==14;
                const bool Cartography=Shop==10 || Shop==15;
                const bool Bazaar=Shop==17 || Shop==19 || Shop==21 || Shop==23 || Shop==25;
                const bool Twin=Shop==4 || Shop==7 || Shop==12 || Shop==18 || Shop==28 || Shop==30 || Shop==31;
                const bool Lectern=Shop==24 || Shop==29;
                const bool TallCase=Shop==5 || Shop==13 || Shop==20;
                const double Cash=A*(Lectern?.50:Cartography?.639:Shop%2?.38:.548);
                const double Length=FMath::Min(A*(Sitting?.40:Lectern?.299:Library?.525:.597),5.24);
                const uint32 Trim=(Trade%3==0)?Brass:(Trade%3==1)?Jade:Walnut;
                Counter(Cash,Length,Shop==22 || Shop==31?Porcelain:Trim);
                const int Samples=FMath::Clamp(int((Length-.16)/.566),2,6);
                for(int J=0;J<Samples;++J)
                {
                    double U=Cash+(J-(Samples-1)*.5)*.566;
                    Display(U,.539,.971,J);
                    if(Library)Books(U,.223,1.723,6);
                    else if(Shop==13 || Shop==7 || Shop==4 || Shop==30 || Shop==20)
                        Jar(U,.236,1.721,J%2?Dye:Ink,.228);
                }
                if(!Lectern && (Trade==0 || Trade==5 || Trade==9 || Trade==12))
                {
                    const double U=Cash+Length*.5-.314;
                    Table(U,1.307,.612,.897,.97,Trim);
                    Display(U,1.31,.974,1);
                }
                if(Sitting)
                {
                    // Pair of booths facing individual tea or reading tables.
                    for(int J:{-1,1})
                    {
                        const double U=A*(J<0?.286:.739);
                        Sofa(U,B-.635,Shop==8?1.35:1.924);
                        Table(U,B-1.75,1.42,.669,.736,Walnut);
                        Display(U-.279,B-1.75,.737,0);
                        Display(U+.324,B-1.75,.737,1);
                        if(Shop==8)
                        {
                            Box(U,B-1.913,1.003,.026,.026,.545,Brass,2);
                            Vessel(U,B-1.913,1.27,.148,.051,.144,Jade,2,.878);
                        }
                    }
                }
                else if(Library || TallCase)
                {
                    // Brass-edged shelving. Books and cloth bolts are packed
                    // at different heights. Open an aisle to the repair table.
                    const int Count=Library?3:2;
                    const double Bay=FMath::Min(2.64,(A-1.04)/Count);
                    for(int J=0;J<Count;++J)
                    {
                        double U=A*.5+Bay*(J-(Count-1)*.5);
                        Block(U,B-.421,Bay,.664);
                        Box(U,B-.161,1.366,Bay,.164,2.708,Dark,4);
                        for(int T:{-1,1})Box(U+T*(Bay*.5-.037),B-.412,1.366,.071,.641,2.708,Walnut,4);
                        for(int K=0;K<4;++K)
                        {
                            double Z=.329+.566*K;
                            Box(U,B-.425,Z,Bay-.074,.625,.067,Walnut,4);
                            Box(U,B-.74,Z,Bay-.08,.032,.036,Brass,2);
                            if(Library && Shop!=11 && (Shop!=6 || K%2))
                                Books(U,B-.501,Z+.034,FMath::Min(26,int((Bay-.27)/.071)));
                            else for(int T=-1;T<=1;++T)Display(U+T*(Bay-.648)*.5,B-.473,Z+.034,T+K+1);
                        }
                        if(Shop==14 || Shop==6)
                            Box(U,B-.684,2.59,Bay-.215,.064,.089,Shop==14?0x74D2BB:Lamp,2,1.912);
                    }
                    Table(A*(Suite%2?.34:.68),B-1.663,2.041,.754,.836,Walnut);
                    for(int J=-1;J<=1;++J)
                        Display(A*(Suite%2?.34:.68)+J*.543,B-1.663,.837,J+1);
                }
                else if(Cartography)
                {
                    // Coastal chart with a pinned shipping route and graduated
                    // brass borders. The drawers hold rolled district plans.
                    const double U=A*.52;
                    Box(U,B-.137,1.966,4.198,.114,2.193,Walnut,4);
                    Box(U,B-.211,1.966,4.058,.065,2.048,Paper,0);
                    for(int J=-7;J<=7;++J)
                    {
                        const double X=U+J*.245;
                        const double Z=1.99+.56*FMath::Sin(.628*J+Suite);
                        const double Next=1.99+.56*FMath::Sin(.628*(J+1)+Suite);
                        Box(X,B-.256,1.949,.014,.019,1.884,0xAC8C64);
                        Box(X,B-.281,Z,.078,.075,.074,Brass,2);
                        if(J<7)Rail(X,B-.277,Z,X+.245,B-.277,Next,.037,Jade);
                    }
                    const double Len=Shop==10?3.48:4.26;
                    Table(U,B-1.193,Len,1.298,.922,Walnut);
                    if(Shop==15)for(int J=0;J<4;++J)
                    {
                        Box(U,B-1.182,.154+J*.159,Len-.175,1.343,.148,Dark,4);
                        for(int T:{-1,1})Box(U+T*.811,B-1.869,.154+J*.159,.273,.074,.044,Brass,2);
                    }
                    for(int J=-2;J<=2;++J)Display(U+J*.562,B-1.389,.923,J+2);
                }
                else if(Lectern)
                {
                    // Auction rostrum and floor benches. Merchants confer at
                    // two short balance tables instead of the auction rows.
                    Table(Cash,1.405,1.35,.943,1.093,Trim);
                    Display(Cash,1.405,1.096,0);
                    for(int J:{-1,1})
                    {
                        double U=A*(J>0?.739:.262);
                        if(Shop==24)
                        {
                            Sofa(U,B-.651,1.976);
                            Sofa(U,B-1.838,1.976);
                        }
                        else
                        {
                            Table(U,B-1.091,2.214,1.29,.94,Walnut);
                            for(int K=-1;K<=1;++K)Display(U+K*.664,B-1.091,.941,K+1);
                        }
                    }
                }
                else
                {
                    // Some stalls share a long canopy, others have parallel
                    // trestles with a cut-through to the far shutters.
                    int Count=(Twin || (Bazaar && Suite%2==0))?2:1;
                    const double SpanU=FMath::Min(A*(Count==2?.338:.737),5.721);
                    for(int J=0;J<Count;++J)
                    {
                        const double U=Count==1?A*.52:A*(J?.745:.257);
                        const double V=B-(J?.914:1.188);
                        const double H=Shop==22?.744:Shop==9?.935:.857;
                        Table(U,V,SpanU,1.307,H,Walnut);
                        const int Slots=FMath::Max(2,int((SpanU-.29)/.574));
                        if(Bazaar || Shop==22 || Shop==31)
                        {
                            for(int K=-4;K<=4;++K)
                            {
                                const double X=U+SpanU*K/9.;
                                Box(X,V,2.605,SpanU/9.,1.544,.092,K%2?Dye:Paper,8);
                                Box(X,V-.748,2.476,SpanU/9.,.072,.189,K%2?Dye:Paper,8);
                            }
                            for(int T:{-1,1})for(int K:{-1,1})
                                Box(U+T*(SpanU*.5-.049),V+K*.592,(2.585+H)*.5,.072,.072,2.585-H,Brass,2);
                        }
                        for(int K=0;K<Slots;++K)
                        {
                            double X=U+.574*(K-(Slots-1)*.5);
                            Display(X,V-.253,H+.002,K+J);
                            if(Shop!=9 && Shop!=2 && Shop!=23)Display(X,V+.274,H+.002,K+J+2);
                        }
                        if(Shop==2 || Shop==23 || Shop==9)
                        {
                            Box(U,V+.383,2.418,SpanU,.064,.064,Brass,2);
                            for(int K:{-1,0,1})
                            {
                                const double X=U+K*(SpanU*.322);
                                const double Level=1.827+.082*K;
                                Box(X,V+.383,(2.418+Level)*.5,.033,.033,2.418-Level,Ink,2);
                                Vessel(X,V+.383,Level-.283,.116,.148,.284,Shop==9?Jade:Lamp,2,1.4);
                                Vessel(X,V+.383,Level,.184,.04,.099,Brass,2);
                            }
                        }
                    }
                }
            }
            else if(Kind==1 || Kind==6)
            {
                // Market awnings run perpendicular to the shop fronts. Leave
                // a trading aisle between the stock and the wrapping desk.
                Counter(A*.586,A*.59,Porcelain);
                const double U=A*.61;
                Table(U,B-1.084,A*.588,1.481,.89,Walnut);
                for(int J=-5;J<=5;++J)
                    Box(U+J*A*.054,B-1.084,2.568,A*.054,1.635,.136,J%2?Cloth:Bone,4);
                for(int T:{-1,1})for(int J:{-1,1})
                    Box(U+T*A*.274,B-1.084+J*.628,1.726,.071,.072,1.69,Brass,2);
                for(int J=-3;J<=3;++J)
                {
                    double X=U+J*A*.072;
                    if(Kind==1)Books(X,B-1.45,.89,4);
                    else
                    {
                        const double H=Roll(.18,.46);
                        Box(X,B-1.44,.89+H*.5,.297,.386,H,Cloth,4);
                        Box(X,B-1.44,.898+H,.306,.392,.034,Bone);
                    }
                    Box(X,.372,1.128,.172,.217,.315,J%2?Jade:Cloth,2);
                }
            }
            else
            {
                // Counting rooms and the hotel's ground-floor concierge.
                Table(A*.539,1.035,A*.69,1.069,.947,Walnut);
                Joinery.RoutingDesk(MX(A*.315),MY(0.),Flip?-1:1,Kind==7,Suite+Floor,Paint);
                for(int J=-1;J<=1;++J)
                {
                    double U=A*(.539+.193*J);
                    Books(U,.862,.947,5);
                    Box(U,1.263,.961,.54,.28,.027,Paper);
                    Box(U+.285,1.146,1.203,.042,.042,.496,Brass,2);
                    Box(U+.285,1.146,1.466,.40,.315,.142,0x75B59C,2,.625);
                }
                Sofa(A*.315,B-.814,2.306);
                Box(Back,.108,1.96,2.22,.071,1.295,Walnut,4);
                Box(Back,.151,1.96,2.102,.029,1.173,Paint,4);
                for(int J=-2;J<=2;++J)
                    Box(Back+.362*J,.171,1.94+.08*(J%2),.274,.022,.416,Paper);
                Box(Back,B-.182,1.262,2.687,.307,2.467,Walnut,4);
                Block(Back,B-.238,2.687,.489);
                for(int J=0;J<5;++J)
                {
                    double Z=.504+.394*J;
                    Box(Back,B-.307,Z,2.682,.378,.058,Dark,4);
                    Books(Back,B-.378,Z+.029,Dice.RandRange(11,28));
                }
            }
            Near=Far;
        }
    }
}
