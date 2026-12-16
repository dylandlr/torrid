// FRoomCraft. Units are metres. Fit the checkout to the existing public stand
// footprint. Keep a single machine on the occupied shop floor, even in bazaars
// with many tenants. All variation here is independent of the layout RNG.
void SettlementBay(int Kind,double Edge,double Y,uint32 Paint,int Trade,int Arcade,int Floor,FInside& Room)const
{
    const bool Market=Kind==6;
    const double X=Edge+.279,Mid=Y-.765,W=Market?1.692:1.485;
    Room.Block(X,Mid,W,.771);
    // The auctioneer's stand abuts the post of her full-height sample case.
    const double Half=W*.5-(Arcade==2 && !Floor?.052:.008);
    const uint32 Lacquer=Arcade==2?0x215250:Market?0x1b4549:Paint;
    const uint32 Oak=Market?0x965536:0x663121;
    constexpr uint32 Dark=0x322125,EdgeGold=0xe8ac63;
    // Bullnose worktop. A continuous metal band follows the curved corners
    // between a dark lower bead and a bevelled upper lip.
    auto Rim=[&](int K,double Inset,double H)
    {
        const int Corner=(K%28)/7;
        const double T=(Corner+(K%7)/6.)*UE_DOUBLE_PI*.5;
        const double A=Corner==1||Corner==2?-1.:1.,B=Corner>=2?-1.:1.;
        return Z(X+A*(Half-.117)+(.117-Inset)*FMath::Cos(T),
                 Mid+B*.268+(.117-Inset)*FMath::Sin(T),H);
    };
    for(int K=0;K<28;++K)
    {
        auto Band=[&](double H0,double H1,double In,double Out,uint32 Tint,int Mat)
        {P.Quad(Rim(K,In,H0),Rim(K+1,In,H0),Rim(K+1,Out,H1),Rim(K,Out,H1),Tint,Mat);};
        Band(.878,.911,.029,.004,Dark,4);
        Band(.911,.932,.004,0,EdgeGold,1);
        Band(.932,.976,0,0,Oak,4);
        Band(.976,.985,0,.012,Gold,1);
        Band(.985,.985,.012,.034,Oak,4);
        Band(.985,.985,.034,.041,EdgeGold,1);
    }
    // Cap with long continuous grain across the flat, and round out the ends.
    for(int K=0;K<28;++K)
        P.Quad(Rim(K+1,.029,.878),Rim(K,.029,.878),{X,Mid,.878},{X,Mid,.878},Dark,4);
    P.Quad(Rim(7,.041,.985),Rim(13,.041,.985),Rim(14,.041,.985),Rim(20,.041,.985),Oak,4);
    P.Quad(Rim(20,.041,.985),Rim(21,.041,.985),Rim(6,.041,.985),Rim(7,.041,.985),Oak,4);
    P.Quad(Rim(21,.041,.985),Rim(27,.041,.985),Rim(0,.041,.985),Rim(6,.041,.985),Oak,4);
    for(int K=0;K<28;++K)if(K%7<6)
    {
        const int DeskAnchor=K-K%7+(K/7%2?6:0);
        if(K==DeskAnchor || K+1==DeskAnchor)continue;
        const Z Corner=Rim(DeskAnchor,.041,.985);
        P.Quad(Rim(K,.041,.985),Rim(K+1,.041,.985),Corner,Corner,Oak,4);
    }
    P.Box(X,Mid,.039,2*Half-.138,.685,.078,Dark,4);
    P.Box(X,Mid,.076,2*Half-.127,.697,.017,Gold,1);
    P.Box(X,Mid,.451,2*Half-.154,.646,.854,Dark,4);
    const double Front=Mid-.33;
    for(int S:{-1,1})
    {
        const double U=X+S*(Half-.111);
        Turn({U,Front,.041},{U,Front,.877},.052,.039,Oak,16,4);
        for(double H:{.094,.143,.782,.819})Turn({U,Front,H},{U,Front,H+.024},.055,.055,Gold,16,1);
        P.Box(U+S*.043,Mid,.451,.032,.519,.699,Lacquer,4);
    }
    const double Pitch=(2*Half-.335)/3.;
    for(int J=-1;J<=1;++J)for(int K=0;K<3;++K)
    {
        const double U=X+Pitch*J,H=.223+.232*K;
        P.Box(U,Front,H,Pitch-.009,.033,.225,Oak,4);
        P.Box(U,Front-.022,H,Pitch-.056,.018,.165,Lacquer,4);
        P.Box(U,Front-.037,H,.137,.014,.042,Gold,1);
        P.Box(U,Front-.045,H,.114,.004,.027,Porcelain,5);
        for(int S:{-1,1})P.Box(U+S*.067,Front-.042,H-.048,.014,.023,.024,Gold,1);
        P.Box(U,Front-.054,H-.048,.144,.009,.009,EdgeGold,1);
    }
    // The clerk works from the aisle. Place the cast feet directly on wood.
    if(!P.Made(TEXT("Registry"),Z(X,Mid,.985),.50,.40,.48,90.))
        Daybook(X,Mid,.985,Lacquer);
    // Books of stubs with hand-cut edges and a punched brass seal.
    const double Book=X-.432;
    for(int K=0;K<3;++K)
    {
        const double U=Book-.017*(K%2),H=.985+.034*K;
        P.Box(U,Mid,H+.017,.206,.343,.034,K==1?Oak:Lacquer,8);
        P.Box(U+.005,Mid,H+.017,.201,.347,.024,Porcelain,5);
        P.Box(U-.079,Mid,H+.034,.014,.332,.004,Gold,1);
    }
    Turn({Book,Mid,1.087},{Book,Mid,1.095},.05,.05,EdgeGold,24,1);
    Turn({Book,Mid,1.095},{Book,Mid,1.098},.033,.033,Coal,20,1);
    // Receipts on a spindle and a grooved coin tray.
    const double Spike=X+.443;
    Turn({Spike,Mid+.144,.985},{Spike,Mid+.144,1.021},.093,.057,Gold,18,1);
    for(int K=0;K<9;++K)
    {
        double T=K*.37;
        P.Prism({Spike,Mid+.144,1.023+.004*K},{.054*FMath::Cos(T),.054*FMath::Sin(T),0},
            {-.085*FMath::Sin(T),.085*FMath::Cos(T),0},{0,0,.002},K%3?Porcelain:0xca8651,5,0.);
    }
    Turn({Spike,Mid+.144,1.056},{Spike,Mid+.144,1.254},.007,.002,Gold,10,1);
    P.Box(Spike,Mid-.138,.996,.265,.194,.022,Dark,4);
    for(int J=-2;J<=2;++J)
    {
        const double U=Spike+.049*J;
        P.Box(U+.024,Mid-.138,1.011,.004,.18,.008,Gold,1);
        for(int K=0;K<1+((Trade+J+Floor+4)%4);++K)
            Turn({U,Mid-.138,1.007+.005*K},{U,Mid-.138,1.012+.005*K},.021,.021,J%2?Copper:Gold,14,1);
    }

    // Wall of bonded stock. Rail and slips sit beside the existing fluted
    // portal. Weigh houses use sliding brass tallies, arcades keep claim cards.
    const double Rack=Edge+.95,Wall=Y-.153;
    P.Box(Rack,Y-.112,1.42,1.591,.084,2.614,Dark,4);
    P.Box(Rack,Wall,1.462,1.488,.028,2.421,Lacquer,8);
    for(int S:{-1,1})P.Box(Rack+.767*S,Wall-.019,1.42,.055,.053,2.614,Oak,4);
    for(double H:{.355,.989,2.275,2.664})
    {
        P.Box(Rack,Wall-.037,H,1.611,.069,.057,Oak,4);
        P.Box(Rack,Wall-.073,H+.014,1.588,.006,.012,EdgeGold,1);
    }
    for(int K=0;K<5;++K)
    {
        const double H=1.077+.241*K;
        if(Market)
        {
            Turn({Rack-.751,Wall-.049,H+.06},{Rack+.751,Wall-.049,H+.06},.011,.011,Gold,10,1);
            int Taken=(Trade*3+Floor+K*7)%11;
            for(int J=0;J<10;++J)
            {
                const double U=Rack-.676+.087*J+(J>=Taken?.569:0.);
                Turn({U-.039,Wall-.049,H+.06},{U+.039,Wall-.049,H+.06},.034,.034,J==4?Copper:Porcelain,10,J==4?1:2);
            }
            continue;
        }
        for(int J=-3;J<=3;++J)
        {
            const double U=Rack+.206*J;
            const int N=(K*5+J+Trade+Floor+7)%9;
            const int Batch=(N*13+J*11+K*7+52)%17;
            P.Box(U,Wall-.024,H,.202,.041,.098,N%2?Oak:0x804938,4);
            P.Box(U,Wall-.047,H+.042,.199,.008,.005,EdgeGold,1);
            P.Box(U,Wall-.049,H,.081,.012,.028,Gold,1);
            P.Box(U,Wall-.056,H,.058,.003,.017,0x573B24,4);
            for(int T:{-1,1})P.Box(U+T*.035,Wall-.057,H,.004,.005,.004,EdgeGold,1);
            if(N<3)continue;
            const double Slip=.087+.011*N;
            const double Skew=(Batch-8)*.0019;
            const double Card=U+.008*(Batch%4-1);
            auto Ink=[&](double L,double A,double Span,double Rise,double Depth,uint32 Tint,int Finish)
            {
                P.Prism({Card+L+A*Skew*5.,Wall-Depth,H+.042+A-L*Skew*5.},
                    {Span*.5,0.,-Span*Skew*2.5},{0.,.001,0.},{Rise*Skew*2.5,0.,Rise*.5},Tint,Finish,0.);
            };
            if(Batch%3)P.Box(U-.014,Wall-.019,H+.04+.5*Slip,.129,.005,Slip+.007,0xAD8558,5);
            Ink(0.,Slip*.5,.139,Slip,.031,N%3?(Batch%2?0xD7BD8B:0xE1D3AD):0xBB8056,5);
            Ink(0.,Slip-.017,.122,.003,.033,0x9E4026,4);
            for(int I=0;I<4;++I)
            {
                const double StrokeLength=.022+.003*((Batch+I*5)%12);
                Ink(-.053+StrokeLength*.5,Slip-.038-.014*I,StrokeLength,.002,.034,0x36312A,4);
                Ink(.017,Slip-.038-.014*I,.019+.005*(I%2),.0017,.034,0x594331,4);
            }
            if(Batch%2)Turn({Card+.04,Wall-.033,H+.079},{Card+.04,Wall-.038,H+.079},.011,.012,0x832D1B,10,4);
        }
    }
    const TCHAR* Label=Floor?TEXT("Dispatch"):Arcade==2?TEXT("Auction slips"):Arcade==1?TEXT("Salt weights"):
        Market?(Trade==8?TEXT("Bids"):TEXT("Weigh house")):Trade==9?TEXT("Repairs"):TEXT("Hold orders");
    Type(P,Label,(Trade+1)%4,Rack,Wall-.03,2.461,1.374,.208,Porcelain,.34);
    P.Box(Rack,Wall-.039,2.636,1.36,.034,.021,0xffc079,3,1.28);
}

void LobbyReturn(int Kind,double X,double Y,uint32 Paint)const
{
    // On the return wing, clear of the quill, chit bundles and tube run.
    if((Kind==7 || Kind==3) && !P.Made(TEXT("Registry"),Z(X+1.917,Y+1.04,1.1665),.50,.40,.48,180.))
        Daybook(X+1.917,Y+1.04,1.1665,Paint);
    for(int J=-4;J<4;++J)
    {
        const double U=X+(J+.5)*.471;
        P.Box(U,Y-.468,.489,.384,.027,.71,0x472f23,4);
        P.Box(U,Y-.484,.489,.335,.019,.659,Paint,8);
        for(int K:{-1,1})
        {
            P.Beam({U,Y-.50,.712},{U+.121*K,Y-.50,.489},.011,Gold,1);
            P.Beam({U,Y-.50,.266},{U+.121*K,Y-.50,.489},.011,Gold,1);
        }
        Turn({U,Y-.495,.489},{U,Y-.504,.489},.041,.032,Gold,10,1);
    }
    for(double H:{.085,.889,1.031})P.Box(X,Y-.482,H,4.44,.042,.026,Gold,1);
}

// Unmechanised tellers keep their columns by hand.
void Daybook(double X,double Y,double Base,uint32 Paint)const
{
    P.Box(X,Y,Base+.009,.461,.314,.018,Paint,8);
    for(int S:{-1,1})
    {
        const double U=X+.108*S;
        P.Box(U,Y,Base+.036,.209,.302,.045,Porcelain,5);
        P.Box(U+.038*S,Y,Base+.059,.002,.274,.002,Copper,4);
        for(int J=-5;J<=5;++J)
        {
            P.Box(U,Y+.022*J,Base+.059,.193,.002,.002,0xaa9372,4);
            if(J%3)P.Box(U-.029*S,Y+.022*J+.009,Base+.06,.087+.006*J,.004,.002,Coal,4);
        }
    }
    P.Box(X+.073,Y,Base+.062,.022,.331,.003,0x942820,8);
}

// Carve the three existing cupboard leaves without widening their footprint.
// The old pulls are at .8705 m. The new relief stops at .855 m.
void CounterDoors(double X,double Y,double Face,double Len,int Kind,uint32 Dye,int Pattern)const
{
    const double Span=Len/3.-.127;
    const uint32 Ground=Kind==4?0xcbd2bf:Kind==6?0x273a37:0x3b241b;
    for(int J=-1;J<=1;++J)
    {
        const double U=X+Len*J/3.;
        P.Box(U,Y+.006*Face,.461,Span,.014,.542,Ground,4);
        P.Box(U,Y+.014*Face,.461,Span-.038,.008,.493,Kind==4?0x408174:Dye,Kind==4?2:8);
        for(double H:{.184,.745})P.Box(U,Y+.018*Face,H,Span+.039,.012,.011,Gold,1);
        if(Kind==4)
        {
            // A glazed sanatorium cupboard with pierced ceramic vents.
            for(int K=-2;K<=2;++K)
                P.Box(U,Y+.021*Face,.461+.069*K,Span*.61,.007,.021,Coal,1);
        }
        else if((Kind==1 || Kind==6) && (Pattern+J)%2)
        {
            // Bias-cut grille below the scales.
            for(int K:{-1,1})
                P.Beam({U-K*Span*.44,Y+.021*Face,.24},{U+K*Span*.44,Y+.021*Face,.679},.008,Gold,1);
        }
        else
        {
            int N=FMath::Max(2,int(Span/.162));
            for(int K=1;K<N;++K)
                P.Box(U+Span*(double(K)/N-.5),Y+.02*Face,.461,.019,.01,.474,Ground,4);
        }
    }
    // Tinned edge and the lip of a stepped wooden plinth.
    P.Box(X,Y+.022*Face,.887,Len-.019,.005,.017,Gold,1);
    P.Box(X,Y-.011*Face,.094,Len-.024,.06,.074,Ground,4);
}

// Desktop fitting and wall rack behind each bed. Work in suite coordinates so
// an east-west mirror or a reversed room also reverses all of the fittings.
void LodgerBench(double X,double Y,int Side,int Face,int Role,uint32 Dye)const
{
    auto At=[&](double U,double V,double H){return Z(X+Side*U,Y+Face*V,H);};
    auto Panel=[&](double U,double V,double H,double W,double D,double Tall,uint32 Tint,int Mat=4)
    {P.Box(X+Side*U,Y+Face*V,H,W,D,Tall,Tint,Mat);};
    constexpr uint32 Chestnut=0x693722;
    Panel(0,.111,1.86,1.71,.081,1.064,Chestnut);
    Panel(0,.16,1.86,1.62,.034,.979,Role==3?0x1a4352:Dye,8);
    for(double H:{1.331,2.39})
    {
        Panel(0,.164,H,1.787,.194,.063,Chestnut);
        Panel(0,.261,H,1.747,.012,.015,Gold,1);
    }
    // A screened reading strip attached to the underside of the case.
    Panel(0,.212,1.282,.776,.067,.041,Coal,1);
    P.Box(X,Y+Face*.222,1.259,.701,.056,.012,0xffcd8a,3,1.15);
    if(Role==0)
    {
        // A tent maker's reclaimed threads. Spools stand in a row above
        // hanging samples of sailcloth, each with a separate cut and selvage.
        Panel(0,.253,1.953,1.561,.171,.046,Chestnut);
        for(int J=-3;J<=3;++J)
        {
            const double U=.212*J;
            const uint32 Tone=J%3==0?0x91452e:(J+3)%3==1?0x35717a:J%2?Porcelain:0xcca45e;
            const double H=2.151+.04*(J%2);
            Turn(At(U,.259,1.976),At(U,.259,H+.028),.041,.041,Chestnut,8,4);
            Turn(At(U,.259,1.997),At(U,.259,H),.071,.071,Tone,12,5);
            for(double A:{1.976,H})Turn(At(U,.259,A),At(U,.259,A+.02),.078,.078,Gold,12,1);
            const double Drop=.305+.047*(J%3);
            Panel(U,.198,1.857-.5*Drop,.172,.014,Drop,Tone,5);
            Panel(U,.209,1.885-Drop,.172,.009,.014,Porcelain,8);
            Panel(U,.216,1.858,.038,.078,.042,Gold,1);
        }
    }
    else if(Role==1)
    {
        // Canal dispatch operator's wax-wire recorder. Two flanged reels,
        // punched hubs and a taut strand between a pair of guide rollers.
        for(int J:{-1,1})
        {
            const double U=.405*J;
            const double R=J<0?.231:.137;
            Turn(At(U,.17,1.944),At(U,.249,1.944),.294,.294,Coal,24,1);
            Turn(At(U,.249,1.944),At(U,.333,1.944),R,R,Copper,24,1);
            Turn(At(U,.333,1.944),At(U,.359,1.944),.104,.084,Gold,16,1);
            auto RimPoint=[&](int K)
            {
                const double T=K*UE_TWO_PI/24.;
                return At(U+.283*FMath::Cos(T),.348,1.944+.283*FMath::Sin(T));
            };
            for(int K=0;K<24;++K)P.Beam(RimPoint(K),RimPoint(K+1),.019,Gold,1);
            for(int K=0;K<5;++K)
            {
                const double T=K*UE_TWO_PI/5.;
                P.Beam(At(U,.348,1.944),At(U+.286*FMath::Cos(T),.348,1.944+.286*FMath::Sin(T)),.024,Gold,1);
            }
            Turn(At(U,.174,1.486),At(U,.351,1.486),.054,.054,Porcelain,12);
            P.Beam(At(U+J*R,.298,1.944),At(U+J*.05,.298,1.486),.011,Copper,1);
        }
        P.Beam(At(-.41,.298,1.436),At(.41,.298,1.436),.011,Copper,1);
        Panel(0,.238,1.475,.231,.145,.143,Coal,1);
    }
    else if(Role==2)
    {
        // Chartmaker's brass dividers over an elevation survey. Pinned
        // contours are joined by a fine route line, behind the tool rack.
        Panel(-.197,.192,1.862,1.071,.021,.839,Porcelain,5);
        for(int K=-5;K<=5;++K)
            Panel(-.197+K*.09,.205,1.862,.004,.004,.78,0xab8c61);
        for(int J=0;J<3;++J)
        {
            auto Ridge=[&](int N)
            {return At(-.68+.08*N,.213,1.603+.172*J+.081*FMath::Sin(.69*N+.51*J)+.007*N);};
            for(int K=0;K<12;++K)P.Beam(Ridge(K),Ridge(K+1),.008,J==2?0x8d311b:Coal,4);
        }
        for(int J:{-1,1})P.Beam(At(.554,.246,2.128),At(.554+.157*J,.246,1.525),.027,Gold,1);
        Turn(At(.554,.176,2.128),At(.554,.297,2.128),.063,.051,Gold,16,1);
    }
    else
    {
        // Hotel call box. A resonator bell, cord with a hardwood pull and a
        // slotted brass rack for folded ferry timetables.
        Turn(At(-.39,.175,1.925),At(-.39,.221,1.925),.272,.272,Coal,24,1);
        Turn(At(-.39,.221,1.925),At(-.39,.331,1.925),.235,.151,Gold,24,1);
        Turn(At(-.39,.331,1.925),At(-.39,.369,1.925),.151,.046,Copper,24,1);
        P.Beam(At(-.39,.277,1.742),At(-.39,.277,1.431),.016,Porcelain,5);
        Turn(At(-.39,.277,1.387),At(-.39,.277,1.501),.049,.027,Chestnut,12,4);
        for(int K=0;K<3;++K)
        {
            const double H=1.463+.266*K;
            Panel(.314,.202,H+.101,.498,.044,.231,K==1?0xcf934e:Porcelain,5);
            Panel(.314,.24,H,.637,.103,.081,Chestnut);
            Panel(.314,.292,H,.644,.009,.021,Gold,1);
            for(int J=0;J<3;++J)Panel(.314,.227,H+.173-.039*J,.327-.032*J,.007,.009,Coal);
        }
    }
}

void RoutingDesk(double X,double Y,int Face,bool Hotel,int Shift,uint32 Paint)const
{
    // Receipts sent up from collections are held in the receiving tubes.
    // Inns use the same wall bay for keys and luggage tokens.
    auto Depth=[&](double D){return Y+Face*D;};
    P.Box(X,Depth(.116),2.023,1.503,.101,1.266,0x5b3421,4);
    P.Box(X,Depth(.17),2.023,1.411,.033,1.174,Paint,8);
    if(Hotel)
    {
        for(int J=-2;J<=2;++J)for(int K=0;K<3;++K)
        {
            const double U=X+.262*J,H=1.761+.353*K;
            Turn({U,Depth(.18),H},{U,Depth(.251),H},.028,.028,Gold,8,1);
            if((Shift+J+2*K)%4==0)continue;
            P.Box(U,Depth(.22),H-.103,.028,.024,.213,Gold,1);
            P.Box(U,Depth(.233),H-.072,.102,.019,.096,K%2?Porcelain:0x975336,2);
            P.Box(U+.023,Depth(.22),H-.177,.068,.021,.034,Gold,1);
        }
        return;
    }
    for(int J=-1;J<=1;++J)
    {
        const double U=X+.442*J;
        auto Axis=[&](double H){return Z(U,Depth(.302),H);};
        Turn(Axis(1.451),Axis(3.46),.103,.103,Copper,16,1);
        Turn(Axis(1.598),Axis(2.292),.123,.123,Coal,16,1);
        for(double H:{1.492,2.278,2.574,3.312})
            Turn(Axis(H),Axis(H+.062),.141,.141,Gold,16,1);
        if((Shift+J)%3)
        {
            Turn(Axis(1.609),Axis(2.157),.127,.127,0x4b9388,16,3,.43);
            for(double H:{1.616,2.094})Turn(Axis(H),Axis(H+.042),.135,.135,Copper,16,1);
        }
    }
}

void MillBearing(double X,double Y,int Face,uint32 Paint)const
{
    // A tapered oil housing covers the square stub of the shop's flywheel.
    // Keep the nose inside the machine bed, even in a reversed workshop.
    auto Axis=[&](double D){return Z(X,Y+Face*D,1.529);};
    Turn(Axis(-.083),Axis(.133),.34,.34,Paint,32,1);
    Turn(Axis(.133),Axis(.168),.351,.33,Gold,32,1);
    Turn(Axis(.168),Axis(.298),.252,.211,Coal,28,1);
    Turn(Axis(.298),Axis(.383),.207,.124,Copper,28,1);
    Turn(Axis(.383),Axis(.429),.097,.097,Gold,8,1);
    for(int J=0;J<8;++J)
    {
        double T=J*UE_TWO_PI/8.;
        const Z Bolt(.292*FMath::Cos(T),0,.292*FMath::Sin(T));
        Turn(Axis(.168)+Bolt,Axis(.211)+Bolt,.024,.024,Coal,6,1);
    }
}
