// Small goods are built on the existing first-floor window pitches.
// Each stand faces the street and is clipped to the 22 cm wall setback.
// Facets nearest the glass are omitted. No new lighting components or actors.
static void VeyPhial(const FStreetElevation& F,double X,double Z0,double W,double H,
                     uint32 Glass,uint32 Seal)
{
    // Faceted shoulders, dark and light returns and a narrow brass stopper.
    // The footprint sits behind the lip of the case at D=.215.
    const double R=W*.5,T=Z0+H*.719;
    for(int S:{-1,1})
    {
        const double A=X+(S<0?-R:R*.62),B=X+(S<0?-.62*R:R);
        const double DA=S<0?.121:.188,DB=.309-DA;
        F.P.Quad(F.V(A,Z0,DA),F.V(B,Z0,DB),F.V(B,T,DB),F.V(A,T,DA),
                 S<0?0x372D28:Glass,2,S<0?0.:.116);
    }
    F.Plane(X,(T+Z0)*.5,W*.62,T-Z0,.188,Glass,2,.057);
    F.P.Quad(F.V(X-R,T,.181),F.V(X+R,T,.181),F.V(X+W*.163,Z0+.891*H,.177),
             F.V(X-W*.163,Z0+.891*H,.177),Glass,2,.072);
    F.Plane(X,Z0+.925*H,W*.363,.153*H,.174,Seal,4);
    F.Plane(X,Z0+.344*H,W*.769,.289*H,.194,0xD8BE8B,4);
    F.Plane(X,Z0+.344*H,W*.418,.067*H,.201,Seal,4);
    F.Plane(X+.231*W,Z0+.58*H,.019,H*.231,.207,0xECDBAD,2,.33);
}

static void VeyLedger(const FStreetElevation& F,double X,double Z0,double W,int Index)
{
    constexpr uint32 Binding[]={0x91452D,0x397061,0x745129,0xA08256,0x3E3546};
    const int Count=4+Index%3;
    const double Step=W/Count;
    for(int J=0;J<Count;++J)
    {
        const double U=X+(J+.5-Count*.5)*Step;
        const double H=.337+.081*((Index+3*J)%5);
        const double D=.164+.007*(J%3);
        F.Plane(U,Z0+H*.5,Step*.931,H,D,Binding[(Index+J)%5],4);
        F.Plane(U,Z0+.71*H,Step*.802,.087,D+.009,0xD9B170,4);
        F.Plane(U,Z0+.075,Step*.858,.024,D+.007,0xC49551,2);
    }
}

// Beam, crossed hangers and spun copper pans at two different heights.
static void VeyTradeBalance(const FStreetElevation& F,double X,double Z0,double W,int Hand)
{
    constexpr uint32 Brass=0xDF9B50,Walnut=0x482F22;
    const double Pivot=Z0+.842;
    F.Plane(X,Z0+.529,.061,1.058,.167,Walnut,4);
    F.Plane(X,Z0+.067,W*.393,.136,.18,Walnut,4);
    F.Plane(X,Z0+.142,W*.352,.037,.183,Brass,2);
    F.Stroke(X-.41*W,Pivot-.094*Hand,X+.41*W,Pivot+.094*Hand,.045,.19,Brass,2);
    for(int S:{-1,1})
    {
        const double U=X+S*.364*W,H=Pivot+.084*Hand*S;
        for(int K:{-1,1})
            F.Stroke(U,H,U+K*.121*W,H-.364,.019,.187,0xA86D3B,4);
        F.P.Quad(F.V(U-.072*W,H-.472,.174),F.V(U+.072*W,H-.472,.174),
                 F.V(U+.127*W,H-.364,.196),F.V(U-.127*W,H-.364,.196),0xA86139,4);
        F.Plane(U,H-.364,W*.268,.038,.2,Brass,2);
        if(S*Hand<0)F.Plane(U,H-.293,W*.129,.104,.185,0xAD7862,4);
    }
    F.Plane(X,Pivot,.099,.117,.203,0xF9D689,2,.3);
}

static void VeyInspectionGlass(const FStreetElevation& F,double X,double Z0,double W,int Reading)
{
    // A pressure dial in an octagonal case with a punched witness scale.
    const double R=FMath::Min(.379,W*.28),H=Z0+.709;
    const FVector Hub=F.V(X,H,.182);
    auto Rim=[&](int J,double Scale,double D)
    {
        const double A=.7853981634*(J+.5);
        return F.V(X+R*Scale*FMath::Cos(A),H+R*Scale*FMath::Sin(A),D);
    };
    F.Plane(X,Z0+.246,.119,.492,.133,0xB46938,4);
    for(int J=0;J<8;++J)
    {
        F.P.Quad(Hub,Rim(J,.837,.182),Rim(J+1,.837,.182),Hub,0xFFE0AF,2,.51);
        F.P.Quad(Rim(J,1.,.151),Rim(J+1,1.,.151),Rim(J+1,.837,.187),Rim(J,.837,.187),
                 J%2?0x9B542C:0xDFA050,4);
        const double A=.7853981634*(J+.5);
        F.Stroke(X+R*.593*FMath::Cos(A),H+R*.593*FMath::Sin(A),
                 X+R*.755*FMath::Cos(A),H+R*.755*FMath::Sin(A),.026,.193,0x3F2722,4);
    }
    const double Angle=.349*(1+Reading%8);
    F.Stroke(X,H,X+R*.682*FMath::Cos(Angle),H+R*.682*FMath::Sin(Angle),.033,.203,0x992D24,4);
    for(int S:{-1,1})
    {
        const double U=X+S*W*.377;
        F.Plane(U,Z0+.507,.127,1.014,.138,0xAC7745,4);
        F.Plane(U,Z0+.508,.063,.753,.159,0x5ECCC3,2,.87);
        F.Plane(U,Z0+.219+.066*((Reading+S+2)%7),.117,.046,.163,0x492A22,4);
    }
}

static void VeyCanopy(const FStreetElevation& F,const FLot& L,const FStreetLivery& C,int Trade,int Guild)
{
    // Suspended at the original eave. The sloping stitching stays above 2.5m
    // and ends inside the reach of the main board, clear of the arcade posts.
    const bool Show=L.Kind==5 || L.Kind==7;
    const bool Arcade=L.Kind==1 || L.Kind==6;
    const double D=Show?1.433:Arcade?1.171:.703;
    const int Count=3+((L.Seed/13)%3);
    const double W=FMath::Min(L.Width*.5-2.191,5.337);
    for(int S:{-1,1})
    {
        const double U=S*(1.671+W*.5);
        for(int J=0;J<Count;++J)
        {
            const double Pitch=W/Count,A=U-W*.5+Pitch*J,B=A+Pitch-.019;
            // Dyers cut deep pennants. Exchange shades step towards the
            // architrave. On the bell walk each cut slopes to the next join.
            const double Step=FMath::Abs(2.*(J+.5)/Count-1.);
            const double Z0=2.511+(Guild==4?.177*Step:Guild==2?.113*(J%2):.038*((Trade+J)%3));
            const double Inset=(B-A)*(Guild==2?.269:Guild==3?.133:Guild==1?.018:.061);
            const double A0=A+Inset,B0=B-Inset;
            const double Low=Z0+(Guild==5 && J%2?.106:0.);
            const double High=Z0+(Guild==5 && !(J%2)?.106:0.);
            const uint32 Tint=Show?(J%2?0x6B2931:0x9B422B):
                (Trade+J)%3?C.Enamel:0xD1AC72;
            F.P.Quad(F.V(A,2.816,.081),F.V(B,2.816,.081),F.V(B,2.789,D),F.V(A,2.789,D),Tint,4);
            F.P.Quad(F.V(A0,Low,D+.027),F.V(B0,High,D+.027),
                     F.V(B,2.8,D),F.V(A,2.8,D),Tint,4);
            F.Stroke(A0,Low+.046,B0,High+.046,.037,D+.037,Show?C.Lamp:0xDEAE60,2,Show?.83:.116);
        }
        F.Plane(U,2.785,W+.042,.063,D+.051,0xA66A37,4);
    }
}

static void BoroughTrade(FPen& P,const FLot& L,const FStreetLivery& C,const FVeyShopBays& Grid,int Guild)
{
    const int K=L.Kind,Trade=TradeOf(L);
    const FStreetElevation F{P,{0,0,0},{1,0,0},{0,-1,0},L.Width};
    const bool Market=K==1 || K==6;
    if(Market || K==5 || K==7 || L.Seed%3==1)VeyCanopy(F,L,C,Trade,Guild);
    // Detail the first pair on each side, excluding the public water point.
    const int Bays=Grid.Count;
    const double Pitch=Grid.Pitch;
    const double W=FMath::Min(1.681,Pitch*.766);
    constexpr uint32 Glaze[]={0x26726A,0x72262A,0xC6722F,0x376181,0x9E6345};
    for(int S:{-1,1})for(int J=0;J<FMath::Min(Bays,2);++J)
    {
        if(Grid.Reserved(S,J))continue;
        const double X=S*(1.471+(J+.5)*Pitch);
        const int Pick=(L.Seed/53+Trade+J*7+S+1)%23;
        const double Z0=K==0 || K==4 || K==7?.741:.866;
        if(Market || K==5)
        {
            // The counter is already stocked. Tie a row of coloured paper
            // lamp shades beneath the canopy instead of covering its stock.
            for(int I=-1;I<=1;++I)
            {
                const double U=X+I*W*.318,D=.109+.008*I;
                const double H=(K==6?1.892:2.184)+.075*((Pick+I+1)%2),R=.134;
                F.Plane(U,(2.786+H)*.5,.024,2.786-H,D,0x362A26,4);
                for(int T:{-1,1})
                {
                    const double A=U+(T<0?-R:0),B=A+R;
                    const double D0=D+(T<0?0:.097),D1=D+(T<0?.097:0);
                    F.P.Quad(F.V(A,H-.155,D0),F.V(B,H-.155,D1),F.V(B,H+.155,D1),F.V(A,H+.155,D0),
                             T<0?0xBC6237:C.Lamp,2,T<0?.29:.816);
                    F.Plane(U,H+.161*T,.276,.041,D+.101,0x6B4028,4);
                }
            }
            continue;
        }
        VeyLedge(F,X,Z0-.059,W+.107,.215,.117,C.Enamel);
        F.Plane(X,Z0-.039,W+.091,.031,.218,0xD29751,2);
        if(K==4)
        {
            VeyOrder(F,FShopCounter::Clinic,X,Z0,W,Pick);
            F.Plane(X,Z0+1.077,W,.063,.188,0x544034,4);
            F.Plane(X,Z0+1.291,.119,.407,.193,0x3F8676,4);
            F.Plane(X,Z0+1.291,.411,.12,.198,0x3F8676,4);
        }
        else if(K==2)VeyInspectionGlass(F,X,Z0,W,Pick);
        else if(K==3 && (J+S+1)%3==0)VeyTradeBalance(F,X,Z0,W,S);
        else
        {
            VeyLedger(F,X-W*.178,Z0,W*.547,Pick);
            VeyPhial(F,X+W*.281,Z0,W*.227,.342+.072*(Pick%4),Glaze[Pick%5],0x684432);
            if(K!=3 && Pick%3)
            {
                // Pressed salt grass in the earthenware vase.
                const double H=Z0+.342+.072*(Pick%4);
                for(int I=-2;I<=2;++I)
                    F.Stroke(X+W*.281,H-.029,X+W*.281+I*.113,H+.449-.081*FMath::Abs(I),.029,.168,
                             I%2?0x807744:0xB69953,4);
            }
        }
    }
}
