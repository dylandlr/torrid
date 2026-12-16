// Built into FRoomCraft. The wall positions used here are measured directly
// from each suite, so adjacent trades can use different spans and reveals.
void Threshold(int Kind,int S,double Edge,double Y,double H,int Row,int Seed,uint32 Paint)const
{
    const uint32 Timber=0x533323,Glass=0x94d0bc,Ember=0xffb558;
    const double X=Edge*S;
    const double Rise=H-.32;
    if(Kind==2)
    {
        // Braced cast-iron shoes carrying the main towards the engine room.
        const double A=X-.19*S;
        P.Beam({X,Y-.157,2.08},{.52*S,Y-.157,Rise},.175,Coal,7);
        P.Beam({X,Y-.157,2.39},{.95*S,Y-.157,Rise},.068,Gold,2);
        for(int K=0;K<6;K++)
        {
            const double T=.053+.165*K;
            Z Pin(X*(1.-T)+T*.52*S,Y-.262,2.08+(Rise-2.08)*T);
            Turn(Pin,Pin-Z(0,.042,0),.046,.041,Gold,8);
        }
        P.Box(A,Y,2.27,.108,.351,.621,0x934a35,7);
        P.Box(A,Y-.192,2.27,.059,.041,.489,Ember,3,1.29);
        P.Box(.284*S,Y-.13,Rise-.069,.535,.235,.401,Paint,2);
        for(int K=0;K<4;K++)
            P.Beam({S*(.126*K+.018),Y-.254,Rise-.211},{S*(.126*K+.123),Y-.254,Rise+.063},.061,0xdca336,2);
        return;
    }
    if(Kind==5)
    {
        // Velvet gathers at the stage sides under a line of footlights.
        for(int K=0;K<8;K++)
        {
            const double T=K/8.,D0=.31+.18*FMath::Cos(T*2.37);
            const double U=FMath::Lerp(X,.0,T);
            const double Low=Rise-.32-D0;
            P.Box(U-X/16.,Y-.118,Low+.39,Edge*.128,.25-(K%2)*.091,.78,K%2?0x6d1029:0xa82834,8);
            P.Box(U-X/16.,Y-.137,Low,Edge*.128,.275,.045,Gold,2);
            Turn({U-X/16.,Y-.246,Low+.104},{U-X/16.,Y-.331,Low+.104},.045,.044,Ember,8,3,1.76);
        }
        for(int K=0;K<6;K++)
        {
            const double U=X+(.062*K+.029)*S;
            const double V=Y-.235-.026*(K%2);
            P.Beam({U,V,3.31},{U+.116*S,V,1.347},.089,0x71162d,8);
            P.Beam({U+.116*S,V,1.347},{U,V,.069},.089,0x94182f,8);
        }
        P.Box(X+.303*S,Y-.27,1.365,.401,.11,.104,Gold,2);
        return;
    }
    if(Kind==4)
    {
        const double Side=X-S*.354;
        // Projected coloured ward marker and an opal panel in the soffit.
        P.Box(Side,Y,2.633,.69,.148,.594,Paint,2);
        P.Box(Side,Y-.011,2.633,.587,.171,.483,Porcelain,3,.49);
        P.Box(Side,Y-.109,2.633,.085,.038,.332,0xad4736,2);
        P.Box(Side,Y-.109,2.633,.329,.036,.085,0xad4736,2);
        P.Box(Side,Y,2.997,.028,.036,.146,Gold,2);
        P.Box(.5*X,Y,3.073,Edge,.194,.093,Paint,2);
        P.Box(.5*X,Y,3.013,Edge-.053,.14,.032,Glass,3,.98);
        return;
    }
    if(Kind==6)
    {
        // A drooping line of dyed price pennants. The last pair fan out
        // over the aisle. All hems clear the customer and dealer routes.
        const uint32 Swatch[]={0xb34320,0x27545b,0xd18e3a,0xd9c48a};
        const int N=FMath::Max(5,int(Edge/.33));
        auto Line=[&](double T)
        {return Z(X*T,Y-.344,H-.827+.292*T*T);};
        for(int K=0;K<N;++K)
        {
            Z A=Line(double(K)/N),B=Line((K+1.)/N);
            const Z Tip=(A+B)*.5-Z(0.,.087,.26+.076*(K%3));
            const uint32 Cloth=Swatch[((Seed&3)+K+Row+(S>0?1:0))%4];
            P.Beam(A,B,.025,Gold,2);
            P.Quad(A,B,Tip,Tip,Cloth,8);
            P.Quad(B,A,Tip,Tip,Cloth,8);
        }
        return;
    }
    // A covered shopping arcade with fluted columns, tile and sunburst fans.
    P.Box(X,Y-.006,1.09,.193,.353,2.18,Paint,4);
    for(int K=-2;K<=2;K++)
        P.Box(X+.032*K,Y-.18,1.111,.018,.027,1.64,Gold,2);
    for(double Z0:{.187,.277,1.962,2.096})
        P.Box(X,Y,Z0,.23,.401,.078,Gold,2);
    auto Arch=[&](double T,double D)
    {return Z(X*FMath::Cos(T*UE_PI*.5),Y-.136,2.078+(Rise-2.078)*FMath::Sin(T*UE_PI*.5)-D);};
    for(int K=0;K<12;K++)
    {
        const double U=K/12.,V=(K+1.)/12.;
        P.Beam(Arch(U,0),Arch(V,0),.152,Timber,4);
        P.Beam(Arch(U,.136),Arch(V,.136),.034,Gold,2);
        if(K%2==0)P.Beam(Arch(U,.139),Arch(U,-.261),.038,Gold,2);
        if(K>1)Turn(Arch(U,.13),Arch(U,.13)-Z(0,.071,0),.028,.025,Ember,8,3,1.347);
    }
}
void Gathering(int Kind,int S,double Edge,double Y,int Choice,uint32 Paint,FInside& Room)const
{
    // A dedicated bay on the foyer side of the wall. Neither a passage nor
    // an opening can occur in this strip. Allow over a metre on either side
    // of the corridor centre, even for the smallest shop.
    const double X=S*(Edge+.279),V=Y-.765;
    if(Kind==4)
    {
        Room.Block(X,V,2.006,.869);
        for(int K:{-1,1})for(int J:{-1,1})
        {
            const double U=X+K*.897,T=V+J*.334;
            Pipe({U,T,.164},{U,T,.941},.034,Paint);
            Turn({U,T-.047,.131},{U,T+.047,.131},.108,.108,Coal,12);
            Turn({U,T-.054,.131},{U,T+.054,.131},.049,.049,Gold,10);
        }
        P.Box(X,V,.467,1.977,.727,.089,Paint,2);
        P.Box(X,V,.583,1.938,.694,.149,Porcelain,8);
        P.Box(X+.717*S,V,.726,.433,.61,.14,0xefe5ce,8);
        P.Box(X-.327*S,V,.679,1.184,.714,.058,0x589083,8);
        for(int K:{-1,1})
        {
            const double T=V+.331*K;
            Pipe({X-.895,T,.912},{X+.895,T,.912},.026,Paint);
            P.Box(X-.633*S,V+K*.352,.52,.584,.038,.386,Paint,8);
        }
        Turn({X-.62*S,V,.703},{X-.62*S,V,.741},.13,.13,0xe4d2b2);
        P.Box(X-.692*S,V,.764,.137,.174,.047,Porcelain,8);
        return;
    }
    const double W=Kind==6?1.692:1.485;
    Room.Block(X,V,W,.771);
    P.Box(X,V,.462,W-.087,.692,.873,Paint,4);
    P.Box(X,V,.913,W,.771,.073,Gold,2);
    P.Box(X,V,.962,W-.024,.748,.043,0x945637,4);
    for(int K=-3;K<=3;K++)P.Box(X+.197*K,V-.354,.464,.026,.041,.788,Gold,2);
    for(double Z0:{.107,.804})P.Box(X,V-.373,Z0,W-.114,.044,.043,Gold,2);
    if(Kind==6)
    {
        // Three heaped bins of rock salt, smoked peppers and dried figs.
        const uint32 Harvest[]={0xe4cfa9,0xa53f27,0x9d652e,0xc69b43,0x824031};
        for(int J=-1;J<=1;J++)
        {
            const double U=X+.507*J;
            Turn({U,V,.981},{U,V,1.129},.164,.253,0x765232,12,4);
            Turn({U,V,1.124},{U,V,1.163},.262,.26,Gold,12);
            for(int K=0;K<13;K++)
            {
                double R=K<8?.161:K<12?.083:.0,T=2.*UE_PI*(K%8)/(K<8?8.:4.);
                const Z A(U+R*FMath::Cos(T),V+R*FMath::Sin(T),K<8?1.154:K<12?1.229:1.299);
                const uint32 C=Harvest[(Choice%5+J+1)%5];
                Turn(A,A+Z(0,0,.062),.047,.071,C,6,8,0.,false);
                Turn(A+Z(0,0,.062),A+Z(0,0,.137),.071,.016,C,6,8);
            }
        }
    }
    else
    {
        // Bundled invoices, a stoppered ochre inkpot and a merchant's scale.
        for(int K=0;K<5;K++)
        {
            P.Box(X-.411+.011*K,V-.081,1.015+K*.061,.416,.342,.058,K%2?Porcelain:0xb59867,8);
            P.Box(X-.491+.011*K,V-.081,1.015+K*.061,.039,.349,.064,Coal,8);
        }
        Turn({X+.206,V,.98},{X+.206,V,1.055},.145,.127,Coal);
        Pipe({X+.206,V,1.052},{X+.206,V,1.677},.028);
        P.Beam({X-.205,V,1.693},{X+.616,V,1.653},.038,Gold,2);
        for(int K:{-1,1})
        {
            Z Pin(X+.206+.38*K,V,1.673-.019*K);
            Turn(Pin-Z(0,0,.425),Pin-Z(0,0,.363),.106,.177,Gold);
            for(int J=0;J<3;J++)
                P.Beam(Pin,Pin+Z(.17*FMath::Cos(J*2.094),.17*FMath::Sin(J*2.094),-.361),.011,Coal,2);
        }
    }
}

// Terminate the long view with the building's working apparatus. All parts
// fit the same wall rebate as the former end window. No freestanding body.
void Backlight(int Kind,double D,int Seed,uint32 Paint)const
{
    const double Y=D-.066;
    P.Box(0,Y-.029,1.736,2.638,.034,3.384,Coal,4);
    auto Rim=[&](double T,double Radius,double Offset)
    {return Z(FMath::Sin(T)*Radius,Y-Offset,1.854+FMath::Cos(T)*Radius);};
    const uint32 Tint=Kind==5?0xf3903a:Kind==4?0x9fece2:0x714631;
    Turn(Rim(0,0,.052),Rim(0,0,.065),1.197,1.197,Tint,60,3,Kind==2?.08:.75);
    for(int K=0;K<48;K++)
    {
        const double A=K*UE_TWO_PI/48.,B=(K+1.)*UE_TWO_PI/48.;
        P.Beam(Rim(A,1.218,.072),Rim(B,1.218,.072),.066,Gold,2);
        if(Kind==2)
        {
            P.Beam(Rim(A,.846,.109),Rim(B,.846,.109),.113,Copper,2);
            if(K%2==0)P.Beam(Rim(A,.875,.098),Rim(A,.996,.098),.119,Gold,2);
            if(K%6==0)P.Beam(Rim(A,.184,.104),Rim(A+.196,.83,.104),.094,Gold,2);
        }
        else if(Kind==5)
        {
            const Z A0=Rim(A,.436,.095),A1=Rim(B,.436,.095);
            const Z End=Rim((A+B)*.5,K%2?.859:1.128,.089);
            P.Quad(A1,A0,End,End,K%2?0xffcd5d:0xffe4b3,3,.91);
        }
        else
        {
            if(K%3==0)P.Beam(Rim(A,.48,.089),Rim(A,1.18,.089),.034,Paint,2);
            P.Beam(Rim(A,.486,.078),Rim(B,.486,.078),.042,Gold,2);
        }
    }
    if(Kind==4)
    {
        P.Box(0,Y-.108,1.854,.169,.034,.737,Paint,2);
        P.Box(0,Y-.106,1.854,.737,.034,.169,Paint,2);
    }
    else if(Kind==5)
    {
        Turn(Rim(0,0,.095),Rim(0,0,.104),.448,.448,0x492039,40);
        Turn(Rim(0,0,.105),Rim(0,0,.116),.347,.347,0xffe492,36,3,1.29);
        Turn(Rim((Seed%11)*.63,.112,.118),Rim((Seed%11)*.63,.112,.126),.291,.291,0x512941,36);
    }
    else
    {
        Turn(Rim(0,0,.087),Rim(0,0,.119),.249,.249,Gold,24);
        Turn(Rim(0,0,.122),Rim(0,0,.152),.112,.112,Coal,8);
    }
    for(int S:{-1,1})P.Box(S*1.264,Y-.08,1.769,.062,.071,3.391,Gold,2);
    Type(P,Kind==4?TEXT("RECOVERY"):Kind==5?TEXT("ECLIPSE"):TEXT("TURBINE"),0,0,Y-.085,.366,1.88,.237,Porcelain,.37);
}
// A relief of a thirsty century plant in a dry bed of broken basalt.
// Some fan leaves retain a stripe of yellow at their edge.
void Century(double X,double Y,double H,double Radius,double Size,int Seed)const
{
    for(int J=0;J<17;J++)
    {
        const double T=Seed%19*.313+J*2.399;
        const Z A(FMath::Cos(T),FMath::Sin(T),0.);
        const Z Across(-A.Y,A.X,0.);
        const double Sprawl=(18.-J)/18.;
        const Z Root(X,Y,H);
        const Z Tip=Root+A*(Radius*Sprawl)+Z(0.,0.,Size*(1.19-Sprawl*.814));
        const Z Mid=Root+(Tip-Root)*.522+Z(0.,0.,Sprawl*Size*.263);
        const Z Ridge=Mid+Z(0.,0.,.053);
        const Z K=Across*(.062+.074*Sprawl);
        const uint32 Face=J%3?0x537166:0x73836a;
        for(double S:{-1.,1.})
        {
            const Z Side=Mid+S*K;
            P.Quad(Root,Side,Tip,Ridge,Face,8);
            P.Quad(Root,Ridge,Tip,Side,0x405847,8);
            if(J%3==0)P.Beam(Side,Tip,.012,0xbdaa6c,8);
        }
    }
    for(int J=0;J<8;J++)
    {
        const double T=J*2.64;
        Z Base=Z(X,Y,H)+Z(FMath::Cos(T),FMath::Sin(T),0.)*Radius*.611;
        Turn(Base,Base+Z(0.,0.,.05+.017*(J%4)),.111,.054,J%2?0x66544c:0x987761,6,7);
    }
}
void Concierge(int Kind,double X,double Y,uint32 Paint,int Seed)const
{
    // A winding bell, register, quill and water chits are on the counter.
    Z Bell(X-.878,Y-.11,1.167);
    Turn(Bell,Bell+Z(0,0,.071),.117,.134,Coal);
    Turn(Bell+Z(0,0,.071),Bell+Z(0,0,.168),.127,.063,Gold);
    Turn(Bell+Z(0,0,.169),Bell+Z(0,0,.218),.019,.027,Copper);
    Turn(Bell+Z(0,0,.218),Bell+Z(0,0,.234),.04,.04,Gold);
    for(int J=0;J<7;J++)
    {
        P.Box(X+.792+.024*(J%3),Y-.095,1.189+.038*J,.368,.421,.038,J%2?Porcelain:0xd4a166,8);
        P.Box(X+.716,Y-.095,1.189+.038*J,.035,.425,.041,Paint,8);
    }
    Turn({X-.463,Y+.062,1.163},{X-.463,Y+.062,1.29},.074,.052,Coal,10);
    P.Beam({X-.463,Y+.062,1.258},{X-.577,Y+.246,1.651},.016,Gold,2);
    P.Beam({X-.544,Y+.19,1.531},{X-.608,Y+.294,1.742},.049,Porcelain,8);
    for(int J=0;J<8;J++)for(int S:{-1,1})
        P.Box(X+S*.153,Y+.121-J*.035,1.231,.215-(Seed%3)*.013,.009,.004,Coal,8);
    if(Kind==3)
    {
        // A pair of pneumatic routing tubes lead down to a clerk's grille.
        for(int K:{-1,1})
        {
            const double U=X+K*1.22;
            Pipe({U,Y+.361,1.161},{U,Y+.361,3.461},.073,Paint);
            for(int J=0;J<4;J++)
            {
                const double T=1.436+.448*J;
                Turn({U,Y+.361,T},{U,Y+.361,T+.054},.089,.091,Gold);
            }
            Turn({U,Y+.361,1.368},{U,Y+.361,1.794},.104,.104,0x6aafa8,14,3,.48);
        }
        P.Box(X,Y+.364,2.837,2.493,.148,.401,Coal,4);
        Type(P,TEXT("COLLECTIONS"),0,X,Y+.271,2.843,2.144,.242,Porcelain,.21);
        P.Box(X,Y+.364,1.979,2.437,.112,.055,Gold,2);
        for(int J=-7;J<=7;J++)
        {
            const double A=X+J*.146;
            P.Box(A,Y+.364,2.311,.021,.033,.644,Gold,2);
            if(FMath::Abs(J)>3)P.Box(A,Y+.364,1.571,.021,.033,.817,Gold,2);
        }
    }
}
void Atrium(int Kind,double Core,double Y,double Span,double H,int Seed,uint32 Paint)const
{
    if(Kind==7)
    {
        // Suspended spiral of teardrop shades. Every drop hangs over the
        // planted bed, which also keeps its lowest lamp out of the walkway.
        const Z Point(Core,Y,H+.238);
        Turn(Point,Point+Z(0.,0.,.396),.071,.071,Gold);
        Turn(Point-Z(0.,0.,.079),Point,.281,.246,Paint,18);
        for(int J=0;J<11;J++)
        {
            const double A=J*2.399+Seed%7;
            const Z Out(.85*FMath::Cos(A),FMath::Min(1.39,Span*.397)*FMath::Sin(A),0);
            const Z Pin=Point+Out;
            const Z Low=Pin-Z(0.,0.,.427+.089*J);
            P.Beam(Point,Pin,.029,Gold,2);
            P.Beam(Pin,Low,.013,Coal,2);
            Turn(Low,Low+Z(0.,0.,.071),.084,.043,Gold,10);
            Turn(Low-Z(0.,0.,.173),Low,.128,.066,J%3?0xffd58a:0x7ad5c4,12,3,1.49);
            Turn(Low-Z(0.,0.,.335),Low-Z(0.,0.,.173),.012,.128,0xffdf90,12,3,1.26);
        }
    }
    else if(Kind==3)
    {
        // Shuttered intake at the head of the file island.
        for(int T:{-1,1})
        {
            const double U=Core+.478*T;
            Pipe({U,Y-Span*.5+.38,2.496},{U,Y-Span*.5+.38,H},.069,Paint);
            for(int K=0;K<3;K++)
                P.Box(U,Y-Span*.5+.38,2.576+.304*K,.181,.184,.039,Gold,2);
        }
        P.Box(Core,Y-Span*.5+.389,2.554,1.211,.693,.123,Gold,2);
    }
}
