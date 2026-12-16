// Façade pieces are part of the block mesh. Coordinates here are metres along
// the elevation, above grade and out from the wall. Avoid props in the street.
static int VeyRoofForm(const FLot& L)
{
    // Roof services follow tenancy. A block's own salt breaks up the district
    // run while preserving the same roof every time a lot changes distance.
    static constexpr int Forms[8][5]={
        {1,4,1,3,0}, {4,1,5,3,1}, {2,2,3,2,5}, {3,5,0,2,3},
        {0,4,0,5,4}, {0,1,4,0,5}, {2,4,1,3,2}, {5,1,3,0,4}};
    return Forms[L.Kind][(L.Seed/97)%5];
}

// The sill, its shadowed underside and corner returns. No hidden back face.
static void VeyLedge(const FStreetElevation& F,double X,double H,double Width,double Depth,
                     double Thick,uint32 Colour,bool Returns=true)
{
    const double U=X-Width*.5,V1=X+Width*.5,T=H+Thick*.5,B=H-Thick*.5;
    F.Plane(X,H,Width,Thick,Depth,Colour,4);
    F.P.Quad(F.V(U,B,0),F.V(V1,B,0),F.V(V1,B,Depth),F.V(U,B,Depth),0x392D28,4);
    F.P.Quad(F.V(U,T,Depth),F.V(V1,T,Depth),F.V(V1,T,0),F.V(U,T,0),Colour,4);
    if(Returns)for(int S:{-1,1})
    {
        const double A=X+S*Width*.5,D0=S<0?0:Depth,D1=Depth-D0;
        F.P.Quad(F.V(A,B,D0),F.V(A,B,D1),F.V(A,T,D1),F.V(A,T,D0),Colour,4);
    }
}

// Splayed glazed bays, steel sash windows and masonry arcades share pitches,
// so a single set of balconies and gallery beams fits all three elevations.
static void VeyWindow(const FStreetElevation& F,const FLot& L,const FStreetLivery& C,
                      int Side,int Row,int Bay,double X,double Pitch,double Radius,bool Lit,uint32 Pane)
{
    const int Seed=Key(L.Seed,Row*11+Bay,Side);
    const bool Works=L.Kind==2 || L.Kind==3;
    const bool Arch=!Works && (L.Kind==4 || L.Kind==5 || (L.Seed/73)%3==1);
    const bool Rich=Side==0 || (Row==1 && Side!=2);
    const double H=3.6*Row;
    constexpr uint32 Iron=0x272D2D,Gold=0xBD8643;
    if(Arch)
    {
        BoroughArch(F,X,H+.673,Radius,H+2.323,C,Pane,Lit,false);
        if(!Rich)return;
        // Inner faces of the projecting architrave and golden spring blocks.
        for(int S:{-1,1})
        {
            const double A=X+S*Radius,D0=S>0?.092:.278,D1=.370-D0;
            F.P.Quad(F.V(A,H+.667,D0),F.V(A,H+.667,D1),F.V(A,H+2.32,D1),F.V(A,H+2.32,D0),0x68432C,4);
            F.Plane(A+S*.064,H+1.49,.139,1.673,.277,C.Stone,7);
            F.Plane(A+S*.045,H+2.308,.222,.132,.295,Gold,2);
        }
        VeyLedge(F,X,H+.608,2*Radius+.39,.356,.128,C.Enamel,false);
        if(Side==0)for(int J=-1;J<=1;J+=2)
            F.Stroke(X,H+2.16,X+J*.603*Radius,H+2.323+.613*Radius,.043,.119,Gold,2);
        return;
    }

    const bool GaugeRow=Row==1 && Side==0 && (L.Seed/17)%4==3;
    const bool BayWindow=Rich && !Works && !GaugeRow && (L.Kind==0 || (L.Seed/37)%2);
    const double R=FMath::Min(Pitch*(Works?.414:.368),Works?2.26:1.63);
    const double Sill=H+(Works?.835:.635),Top=H+(Works?2.987:2.822);
    const double Half=BayWindow?.783*R:R;
    const double Depth=BayWindow?.418:Rich?.137:.074;
    const double Mid=.5*(Sill+Top),Span=Top-Sill;
    const uint32 Frame=Works?Iron:C.Enamel;
    F.Plane(X,Mid,2*R+.167,Span+.224,.036,Frame,4);
    F.Lantern(X,Mid,2*Half,Span,Depth,Pane,Lit?.54:0.,Seed);
    if(BayWindow)
    {
        for(int S:{-1,1})
        {
            const double A=X+(S<0?-R:Half),B=X+(S<0?-Half:R);
            const double D0=S<0?.043:Depth,D1=Depth+.043-D0;
            F.P.Quad(F.V(A,Sill,D0),F.V(B,Sill,D1),F.V(B,Top,D1),F.V(A,Top,D0),
                     Lit?0xAC7854:0x2C4240,2,Lit?.26:0.);
            F.Plane(X+S*Half,Mid,.079,Span+.037,Depth+.024,Frame,4);
        }
    }
    F.Plane(X,Top-.493,2*Half,.061,Depth+.022,Frame,4);
    const int Divisions=Works?4:Half>.921?3:2;
    for(int K=1;K<Divisions;++K)
        F.Plane(X+Half*(K*2./Divisions-1.),Mid,.059,Span,Depth+.027,Frame,4);
    if(!Rich)
    {
        F.Plane(X,Sill-.075,2*R+.201,.165,.126,C.Stone,7);
        return;
    }
    // Separate lower and upper housings shade the projecting sides.
    VeyLedge(F,X,Sill-.075,2*R+.273,Depth+.095,.147,C.Stone,false);
    VeyLedge(F,X,Top+.071,2*R+.268,Depth+.153,.139,Frame,false);
    if(!Works && Seed%4<2)
    {
        const double Draw=.318+.106*((Seed/11)%5);
        F.Plane(X,Top-Draw*.5,2*Half-.06,Draw,Depth+.011,Seed%2?0xB18A64:0x905041,4);
        F.Plane(X,Top-Draw,2*Half,.044,Depth+.016,Gold,2);
    }
    if(Works && Seed%3==0)
        for(int J=0;J<4;++J)F.Plane(X,Top-.077-J*.107,2*Half,.069,Depth+.045,0x97603E,4);
    if(Side!=0 || Seed%3==0)return;
    // Dark silhouettes on the sill, a shaded reading light or bound ledgers.
    if(Seed%3==1)
    {
        const double U=X-Half*.52;
        F.Plane(U,Top-.412,.022,.819,Depth+.033,Iron,4);
        F.P.Quad(F.V(U-.182,Top-.988,Depth+.037),F.V(U+.182,Top-.988,Depth+.037),
                 F.V(U+.083,Top-.799,Depth+.037),F.V(U-.083,Top-.799,Depth+.037),C.Lamp,2,.93);
    }
    else for(int J=0;J<3;++J)
    {
        const double Rise=.184+.057*((Seed/13+J*2)%4);
        F.Plane(X+Half*.18+.104*J,Sill+Rise*.5,.092,Rise,Depth+.037,J?0x493326:0x763C31,4);
    }
}

// A narrow residential drying gallery or an industrial inspection platform.
// Only the front projects over the pavement. The first brackets start above
// the sign housings and the centered public dial remains visible.
static void VeyGallery(const FStreetElevation& F,const FLot& L,const FStreetLivery& C,
                       double X,double W,double H,bool Close,int Salt)
{
    const bool Industrial=L.Kind==2 || L.Kind==3;
    const uint32 Iron=0x262E2F,Cap=Industrial?0xC88A41:C.Enamel;
    const double D=.826+.093*((L.Seed/43)%3);
    const double A=X-W*.5,B=X+W*.5;
    VeyLedge(F,X,H,W,D+.049,.183,Cap,Close);
    F.Plane(X,H+.887,W,.087,D,0xB3844D,4);
    if(!Close)return;
    F.Plane(X,H+.201,W,.077,D,Iron,4);
    const int Bars=FMath::Clamp(int(W/(Industrial?.631:.338)),5,14);
    for(int J=0;J<=Bars;++J)
        F.Plane(A+W*J/Bars,H+.484,J%3?.049:.084,.817,D+.005,Iron,4);
    for(int S:{-1,1})
    {
        const double U=S<0?A:B;
        const double D0=S<0?0:D,D1=D-D0;
        F.P.Quad(F.V(U,H+.842,D0),F.V(U,H+.842,D1),F.V(U,H+.931,D1),F.V(U,H+.931,D0),Cap,4);
        // Solid knee brackets with their outward face visible from the alley.
        const double T=U-S*.092;
        const FVector Foot=F.V(T,H-.422,.065);
        F.P.Quad(F.V(T,H-.082,D0),F.V(T,H-.082,D1),Foot,Foot,Iron,4);
    }
    if(Industrial)
    {
        for(int S:{-1,1})F.Stroke(A,H+.506+S*.26,B,H+.506-S*.26,.067,D+.018,0xBF7840,4);
    }
    else if(Salt%3!=1)
    {
        // Faded lengths of canvas folded over the rail.
        for(int J=0;J<2;++J)
        {
            const double U=X+W*(.183*J-.21);
            const double Drop=.413+.073*((Salt+J)%3);
            F.Plane(U,H+.912-Drop*.5,.151*W,Drop,D+.038,J?0xAE6F44:0xD5B785,4);
            F.Plane(U,H+.966-Drop,.15*W,.044,D+.045,C.Enamel,4);
        }
    }
}

// A whole clerestory is four faces. Sawtooth lights have a vertical north
// cheek. On dwellings the same framework carries a steep gable.
static void VeyRidges(FPen& P,const FLot& L,const FStreetLivery& C,double W,double D,
                      double Deck,double Rise,int Detail,bool Saw,uint32 Patina)
{
    const int N=Saw?(W>13?3:2):1;
    const double Step=.973*W/N;
    const double A=(L.Depth-D*.952)*.5,B=L.Depth-A;
    for(int J=0;J<N;++J)
    {
        const double X=Step*(J-N*.5),Y=X+Step;
        const double Peak=X+Step*(Saw?.921:.461);
        const double H=Deck+Rise*(Saw?1.+.127*(J%2):1.36);
        const FVector Ridge(Peak,A,H),Back(Peak,B,H);
        P.Quad({X,A,Deck},Ridge,Back,{X,B,Deck},Patina,4);
        P.Quad(Ridge,{Y,A,Deck},{Y,B,Deck},Back,Saw?0x629484:0x854C32,Saw?2:4,Saw?.26:0.);
        P.Quad({X,A,Deck},{Y,A,Deck},Ridge,Ridge,C.Enamel,4);
        P.Quad({Y,B,Deck},{X,B,Deck},Back,Back,C.Wall);
        if(!Detail)continue;
        const FStreetElevation G{P,{0,A,0},{1,0,0},{0,-1,0},Step};
        G.Stroke(X,Deck,Peak,H,.139,.022,0xCD9048,4);
        G.Stroke(Peak,H,Y,Deck,.127,.023,C.Stone,4);
        const double U=(X+Y+Peak)/3.;
        G.Plane(U,Deck+(H-Deck)*.265,.244*Step,.229*(H-Deck),.029,C.Lamp,2,.49);
        if(Detail<2)continue;
        for(int K=-1;K<=1;++K)
            G.Plane(U+K*.066*Step,Deck+(H-Deck)*.265,.079,.242*(H-Deck),.043,0x292C31,4);
        P.Box(Peak,L.Depth*.5,H,.137,B-A+.116,.113,0xBA7B42,4);
        for(int K=1;K<5;++K)
        {
            const double Q=A+(B-A)*K*.2;
            P.Quad({X,Q,Deck+.026},{Peak,Q,H+.026},{Peak,Q+.072,H+.026},{X,Q+.072,Deck+.026},0x88A18A,4);
        }
    }
}

// A stepped windcatcher overlooks the still yard. Each head has a shaded
// side intake, a flashed coping and a tall partition to steer the air below.
static void VeyScoop(FPen& P,const FLot& L,const FStreetLivery& C,double X,double Y,
                     double Deck,double W,double H,int Detail)
{
    P.Box(X,Y,Deck+H*.5,W,W*.754,H,C.Stone,7);
    const double Z0=Deck+H;
    if(Detail==0)return;
    const double Top=FMath::Min(2.92,H*.49);
    const uint32 Ink=0x272F30;
    P.Box(X,Y,Z0,W+.381,W*.754+.384,.223,C.Enamel,4);
    P.Face(X,Y-.377*W-.022,Z0-Top*.5-.113,W*.773,Top,Ink,4);
    P.Face(X,Y-.377*W-.037,Z0-Top*.5-.113,W*.106,Top,0xC48348,4);
    if(Detail==1)return;
    for(int S:{-1,1})
    {
        const FStreetElevation Side{P,{X+W*.5*S,Y,0},{0.,double(S),0},{double(S),0,0},W*.754};
        Side.Plane(0,Z0-Top*.5-.117,W*.526,Top,.021,Ink,4);
        Side.Stroke(-W*.249,Z0-.119,W*.249,Z0-Top-.117,.117,.038,0xBE8548,4);
    }
    for(int J=1;J<=4;++J)
        P.Face(X,Y-.377*W-.053,Z0-.113-Top*J*.2,W*.814,.091,0x87634C,4);
    P.Box(X,Y,Z0-Top-.217,W+.186,W*.754+.189,.151,0xAB7343,4);
    P.Box(X,Y,Z0+.17,W+.113,W*.754+.134,.174,C.Stone,7);
}

// Raised storage loft with a shallow pitched rain hood and cantilevered rail.
// The roof hopper has a clear gap on the opposite side of the loft.
static void VeyLoft(FPen& P,const FLot& L,const FStreetLivery& C,double W,double D,
                    double Deck,double Rise,int Detail)
{
    const double S=L.Seed%2?1.:-1.,X=W*.177*S,Y=L.Depth*.5+D*.038;
    const double U=W*.609,V0=D*.735,H=FMath::Min(4.1,1.413+Rise*.701);
    const double Foot=Y-V0*.5,Top=Deck+H;
    P.Box(X,Y,Deck+H*.5,U,V0,H,C.Wall,0);
    P.Box(X,Y,Top,U+.311,V0+.311,.214,C.Enamel,4);
    if(Detail==0)return;
    const FStreetElevation G{P,{X,Foot,0},{1,0,0},{0,-1,0},U};
    G.Plane(0,Deck+H*.538,U*.883,H*.611,.035,0x263B39,2);
    G.Plane(.164*U,Deck+H*.538,U*.192,H*.603,.051,C.Lamp,2,.55);
    for(int J=-2;J<=2;++J)
        G.Plane(J*.17*U,Deck+H*.527,.105,H*.687,.067,C.Stone,7);
    if(Detail<2)return;
    VeyLedge(G,0,Top-.186,U+.166,.548,.107,0x9C6440);
    for(int J=-1;J<=1;++J)
        G.Plane(0,Top-.324-.072*J,U*.949,.045,.153,C.Enamel,4);
    // A pair of cloth screens on a raised drying frame.
    for(int J:{-1,1})P.Box(X+U*.41*J,Y,Top+.582,.062,.074,1.376,0x333230,4);
    P.Box(X,Y,Top+1.216,U*.829,.091,.074,0x493428,4);
    for(int J=-1;J<=1;++J)
        P.Face(X+U*.214*J,Y-.055,Top+.809,U*.195,.781,J?0xDEA365:0x893C33,4);
}
