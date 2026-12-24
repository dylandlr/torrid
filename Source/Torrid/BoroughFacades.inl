// Local metres. The footprint and its setbacks are identical at all three distances.
// The door is always on the pavement axis. Upper projections start above the awning.
struct FStreetElevation
{
    FPen& P;
    FVector Origin,Across,Out;
    double Width;

    FVector V(double X,double Z,double D) const { return Origin+Across*X+Out*D+FVector(0,0,Z); }

    void Plane(double X,double Z,double W,double H,double D,uint32 Tint,int Mat=0,double Glow=0.) const
    {
        const double A=X-W*.5,B=X+W*.5,C=Z-H*.5,E=Z+H*.5;
        P.Quad(V(A,C,D),V(B,C,D),V(B,E,D),V(A,E,D),Tint,Mat,Glow);
    }

    // Reuse the exact sash or pointed arch geometry. All pieces of one opening
    // use the same local rectangle. UV1 is the number of bays and storeys on
    // distant elevations. UV2 selects a room and records the original lamp.
    void Lantern(double X,double Z,double W,double H,double D,uint32 Paint,double Lamp,
                 int Seed,int Bays=1,int Floors=1,double Head=0.) const
    {
        auto& Batch=P.B[FPen::Oriel];
        const int Begin=Batch.Points.Num();
        const double R=W*.5,Top=Z+.5*H,Foot=Z-.5*H;
        const int Style=P.FlatPanes?2:FPen::Oriel;
        Plane(X,Z,W,H,D,Paint,Style,Lamp);
        if(Head>0.)
        {
            const double K=.643*R;
            const FVector Peak=V(X,Top+Head,D);
            P.Quad(V(X-R,Top,D),V(X+R,Top,D),V(X+K,Top+K,D),V(X-K,Top+K,D),Paint,Style,Lamp);
            P.Quad(V(X-K,Top+K,D),V(X+K,Top+K,D),Peak,Peak,Paint,Style,Lamp);
        }
        if(P.FlatPanes)return;
        const FVector Start=P.World(V(X-R,Foot,D));
        const FVector Right=P.World(V(X+R,Foot,D))-Start;
        for(int J=Begin;J<Batch.Points.Num();++J)
        {
            const FVector Delta=Batch.Points[J]*.01-Start;
            Batch.UV[J]=FVector2D((Delta|Right)/Right.SizeSquared(),1.-Delta.Z/(H+Head));
            Batch.Surface[J]=FVector2D(Bays,Floors);
            Batch.Light[J]=FVector2D(Seed%1024,Lamp);
        }
    }

    // Flat enamel or iron inlay. Each stroke costs just a single quad.
    void Stroke(double X,double Z,double Y,double T,double W,double D,uint32 Tint,int Mat=4,double Glow=0.) const
    {
        const double A=Y-X,B=T-Z;
        const double K=.5*W/FMath::Sqrt(A*A+B*B);
        P.Quad(V(X+B*K,Z-A*K,D),V(Y+B*K,T-A*K,D),V(Y-B*K,T+A*K,D),V(X-B*K,Z+A*K,D),Tint,Mat,Glow);
    }

    void EnamelNumber(int N,double X,double Z,double H,double D,uint32 Ink) const
    {
        // Looking into +Y, Unreal's screen right is local -X. Reverse both
        // the order of columns and the stroke offsets within each numeral.
        static constexpr int Dies[10][5]={
            {7,5,5,5,7},{7,2,2,6,2},{7,4,7,1,7},{7,1,7,1,7},{1,1,7,5,5},
            {7,1,7,4,7},{7,5,7,4,7},{2,2,1,1,7},{7,5,7,5,7},{7,1,7,5,7}};
        const double S=H*.2;
        const int Digits=N>99?3:N>9?2:1;
        for(int Column=0;Column<Digits;++Column)
        {
            const double U=X+(Column-(Digits-1)*.5)*4*S;
            const int Digit=N%10;
            N/=10;
            for(int J=0;J<5;++J)
            {
                const int Bits=Dies[Digit][J];
                const double Y=Z+(J-2)*S;
                if(Bits==7) Plane(U,Y,3*S,S,D,Ink,2,.8);
                else if(Bits==6) Plane(U+.5*S,Y,2*S,S,D,Ink,2,.8);
                else for(int T=0;T<3;++T) if(Bits&(4>>T)) Plane(U+(1-T)*S,Y,S,S,D,Ink,2,.8);
            }
        }
    }
};

struct FStreetLivery
{
    uint32 Wall,Stone,Enamel,Glass,Lamp;
};

#include "BoroughFrontage.inl"

// Small pierced symbols on the projecting shop blades. These read from both
// directions along a street, even if the player is very close to the wall.
static void BoroughStamp(const FStreetElevation& F,int Kind,double Z,double R,uint32 Ink)
{
    auto Bar=[&](double X,double Y,double U,double V,double W=.13)
    {
        F.Stroke(X*R,Z+Y*R,U*R,Z+V*R,W*R,.011,Ink,2,2.25);
    };
    switch(Kind)
    {
        case 0: // A gable over a pair of landing doors.
            Bar(-.87,.17,0,.87); Bar(0,.87,.87,.17);
            Bar(-.54,.19,-.54,-.75); Bar(.54,.19,.54,-.75); Bar(0,.02,0,-.72); break;
        case 1: // A paper lantern.
            for(int S:{-1,1})
            {
                Bar(-.46,.68*S,.46,.68*S);
                Bar(.38*S,.65,.69*S,0); Bar(.69*S,0,.38*S,-.65);
            }
            Bar(0,.47,0,-.46,.26); break;
        case 2: // Three teeth of the sawtooth works roof.
            for(int I=-1;I<=1;++I)
            {
                Bar(.51*I-.26,-.23,.51*I+.18,.58);
                Bar(.51*I+.18,.58,.51*I+.18,-.31);
            }
            Bar(-.84,-.62,.79,-.62); break;
        case 3:
            for(int I=-1;I<=1;++I) Bar(.47*I,-.78,.47*I,I?.35:.88,.26);
            break;
        case 4: Bar(-.8,0,.8,0,.45); Bar(0,-.81,0,.81,.45); break;
        case 5: // Split diamond of the picture houses.
            for(int S:{-1,1})
            {
                Bar(0,.95,S*.72,0); Bar(S*.72,0,0,-.95);
            }
            Bar(0,.42,0,-.42,.25); break;
        case 6:
            for(int S:{-1,1})
            {
                Bar(-.68,.61*S,.68,.61*S);
                Bar(.63*S,-.55,.63*S,.55);
            }
            Bar(-.58,.09,.58,.09); Bar(0,.08,0,-.62); break;
        default: // A key on its bow.
            Bar(-.38,.3,0,.79); Bar(0,.79,.38,.3); Bar(.38,.3,0,-.1); Bar(0,-.1,-.38,.3);
            Bar(0,-.08,0,-.88); Bar(0,-.41,.42,-.41); Bar(0,-.78,.29,-.78); break;
    }
}

static void BoroughDoor(const FStreetElevation& F,const FLot& L,const FStreetLivery& C,int Leaf,int Guild)
{
    const double X=(L.Number%2?-1.:1.)*1.436;
    // A wall-mounted residents' buzzer or ticket brass with its paper label.
    F.P.Box(X,-.066,1.377,.397,.14,.612,0x332B26,4);
    F.Plane(X,1.387,.324,.532,.148,0xA97448,4);
    F.Plane(X,1.528,.229,.141,.152,0xE6CF9E,4);
    for(int J=0;J<3;++J)
    {
        F.Plane(X-.041,1.219+J*.082,.144,.046,.159,0x33251C,4);
        F.Plane(X+.094,1.219+J*.082,.046,.046,.159,J?0x62432B:C.Lamp,2,J?0.:.8);
    }
    if(Leaf==0)for(int S:{-1,1})
    {
        F.Plane(.524*S,.392,.818,.284,.063,0x3C312A,4);
        F.Plane(.524*S,.392,.742,.221,.068,C.Stone,4);
        F.Plane(.524*S,1.861,.802,.037,.079,0xAF8348,4);
        F.Plane(.524*S,1.291,.034,1.134,.08,0x987046,4);
        for(int J=-1;J<=1;++J)
            F.Plane(.524*S+.186*J,2.114,.031,.359,.079,0x413933,4);
        if(L.Kind==0 || L.Kind==4)
        {
            F.Plane(.524*S,1.486,.383,.201,.083,0xE3CCA8,0);
            for(int J=0;J<3;++J)F.Plane(.524*S,1.442+.046*J,.21+.043*J,.012,.086,0x57493F);
        }
    }
    // Overhead wiring and brackets for the porter lamps.
    for(int S:{-1,1})
    {
        VeyLampStay(F,S,Guild);
        F.Plane(1.297*S,1.302,.033,2.261,.047,0x72442F,4);
    }
}

// Each pointed head springs from its stone jambs. The infill uses a small
// number of broad facets, so the gold reveal reads even in the next street.
static void BoroughArch(const FStreetElevation& F,double X,double Sill,double R,double Spring,
                        const FStreetLivery& C,uint32 Pane,bool Lit,bool Shutters)
{
    auto Head=[&](double Width,double Foot,double D,uint32 Paint,int Mat,double Glow)
    {
        const double K=.643*Width;
        F.Plane(X,(Spring+Foot)*.5,2*Width,Spring-Foot,D,Paint,Mat,Glow);
        F.P.Quad(F.V(X-Width,Spring,D),F.V(X+Width,Spring,D),
                 F.V(X+K,Spring+K,D),F.V(X-K,Spring+K,D),Paint,Mat,Glow);
        const FVector Crown=F.V(X,Spring+1.018*Width,D);
        F.P.Quad(F.V(X-K,Spring+K,D),F.V(X+K,Spring+K,D),Crown,Crown,Paint,Mat,Glow);
    };
    Head(R+.112,Sill-.076,.062,C.Stone,7,0.);
    F.Lantern(X,(Spring+Sill)*.5,2*R,Spring-Sill,.087,Pane,Lit?.77:0.,
              Key(FMath::RoundToInt(X*173),FMath::RoundToInt(Sill*59),int(C.Wall)),1,1,1.018*R);
    F.Plane(X,Spring-.159,2*R,.072,.113,0x77442B,4);
    F.Plane(X,(Spring+Sill)*.5+.362*R,.059,Spring-Sill+.724*R,.106,0x63391D,4);
    if(Sill<1. && Lit)
    {
        // Closed timber shutters show as dark silhouettes behind the glass.
        const double Height=Spring-Sill;
        const double Sign=X>0.?1.:-1.;
        F.Plane(X+Sign*R*.707,Sill+.5*Height,.438*R,Height,.094,0x60462E,4);
        F.Plane(X,Sill+.263*Height,1.941*R,.079,.099,0x432F25,4);
        F.Plane(X-Sign*.62*R,Sill+.459*Height,.071,Height*.898,.096,0x58472C,4);
    }
    if(Shutters)
    {
        for(int S:{-1,1})
        {
            F.Plane(X+(R+.28)*S,(Spring+Sill)*.5,.263,Spring-Sill,.075,C.Enamel,4);
            F.Plane(X+(R+.28)*S,Spring-.37,.278,.068,.092,0xBE7B39,4);
        }
    }
}

static void BoroughRiser(const FStreetElevation& F,const FLot& L,double Height,int Side)
{
    // Parallel hot and cold mains, cast collars and a leaking lower union.
    const double X=(F.Width*.5-.315)*(Side%2?-1.:1.);
    const double H=FMath::Min(Height-.45,13.93);
    F.P.Beam(F.V(X,.08,.091),F.V(X,H,.091),.183,0x99512A,4);
    F.Plane(X-.031,H*.5,.043,H-.11,.188,0xE8A457,4);
    for(double Z0:{.41,2.18,3.27,H-.17})
        F.Plane(X,Z0,.262,.144,.205,0xE5AB56,4);
    F.P.Beam(F.V(X,H,.091),F.V(X,H,-.062),.214,0x32807B,4);
    for(int J=0;J<5;++J)
    {
        const double U=X+(Side%2?1.:-1.)*(.152+.047*J);
        const double Drop=.221+.047*((L.Seed%23+J*7)%11);
        F.Plane(U,2.108-Drop*.5,.067,Drop,.023, J%2?0x496849:0x47796C,0);
    }
}

static void BoroughDial(const FStreetElevation& F,double Z0,double Radius,int Number)
{
    constexpr double Turn=6.28318530718;
    const double R=Radius;
    F.P.Box(0,-.072,Z0,1.269*R,.171,1.269*R,0x683626,4);
    auto Point=[&](int J,double K,double D)
    {
        return F.V(R*K*FMath::Cos(Turn*J/16.),Z0+R*K*FMath::Sin(Turn*J/16.),D);
    };
    // A porcelain tide dial in a blackened brass case, hands set to the
    // harbour offset cast into the street's gauge, rather than game time.
    for(int J=0;J<16;++J)
    {
        F.P.Quad(Point(J,1.,.074),Point(J+1,1.,.074),Point(J+1,1.,.352),Point(J,1.,.352),0x75462B,4);
        F.P.Quad(Point(J,1.,.352),Point(J+1,1.,.352),Point(J+1,.869,.352),Point(J,.869,.352),
                 J%4?0xCC8C42:0xF2D393,4);
        const FVector Hub=F.V(0,Z0,.351);
        F.P.Quad(Hub,Point(J,.87,.351),Point(J+1,.87,.351),Hub,0xFFE3A4,2,.91);
        const double A=Turn*J/16.;
        const double K=J%4?.713:.57;
        F.Stroke(FMath::Cos(A)*K*R,Z0+FMath::Sin(A)*K*R,FMath::Cos(A)*.842*R,Z0+FMath::Sin(A)*.842*R,
                 J%4?.039*R:.079*R,.365,0x50352B);
    }
    const double A=Turn*(Number%59)/59.;
    F.Stroke(0,Z0,.739*R*FMath::Cos(A),Z0+.739*R*FMath::Sin(A),.057*R,.379,0x362B23);
    F.Stroke(0,Z0,-.405*R,Z0+.352*R,.087*R,.387,0x732A1B);
}

// A metal skirt over every setback hides the pressure gallery below. Each
// run of sheet copper has a folded standing seam and a leaded ridge.
static void BoroughSlope(FPen& P,double Y,double A,double B,double W,double V0,
                        double W1,double V1,int Detail,uint32 Patina,double ShiftX=0.,double ShiftY=0.)
{
    const FVector Outer[]={{-W*.5,Y-V0*.5,A},{W*.5,Y-V0*.5,A},{W*.5,Y+V0*.5,A},{-W*.5,Y+V0*.5,A}};
    FVector Inner[]={{-W1*.5,Y-V1*.5,B},{W1*.5,Y-V1*.5,B},{W1*.5,Y+V1*.5,B},{-W1*.5,Y+V1*.5,B}};
    for(FVector& Q:Inner)Q+=FVector(ShiftX,ShiftY,0.);
    for(int S=0;S<4;++S)
    {
        const int T=(S+1)%4;
        P.Quad(Outer[S],Outer[T],Inner[T],Inner[S],S%2?0x346C63:Patina,4);
        if(Detail<2)continue;
        const int Seams=FMath::Clamp(int((S%2?V0:W)/1.75),3,13);
        const FVector Rise(0,0,.026);
        for(int J=0;J<Seams;++J)
        {
            const double Q=double(J)/Seams;
            const FVector A0=Outer[S]+(Outer[T]-Outer[S])*Q+Rise;
            const FVector A1=Inner[S]+(Inner[T]-Inner[S])*Q+Rise;
            const FVector Fold=(Outer[T]-Outer[S])*(.084/(S%2?V0:W));
            P.Quad(A0,A0+Fold,A1+Fold,A1, J%4?0x6C9E81:0xCB8841,4);
        }
    }
}

static void BoroughLantern(FPen& P,double X,double Y,double Base,double R,int Detail,bool Needle)
{
    // At distance a four-sided silhouette replaces the octagonal lantern.
    const int N=Detail==0?4:8;
    auto Spoke=[&](int J,double Width,double Z0)
    {
        const double A=6.28318530718*J/N;
        return FVector(X+Width*R*FMath::Cos(A),Y+Width*R*FMath::Sin(A),Base+R*Z0);
    };
    auto Course=[&](double B,double T,double H0,double H1,uint32 Paint,bool Lit=false)
    {
        for(int J=0;J<N;++J)
            P.Quad(Spoke(J,B,H0),Spoke(J+1,B,H0),Spoke(J+1,T,H1),Spoke(J,T,H1),
                   Lit && J%2?0x4A3729:Paint,Lit?2:4,Lit && !(J%2)?.94:0.);
    };
    const double Top=Needle?3.83:2.23;
    if(Detail==0){Course(1.,0.,0,Top,0x285C59);return;}
    Course(.81,.81,-.047,.781,0xFFC884,true);
    Course(.81,1.,.781,.904,0xBA743C);
    Course(1.,.747,.904,1.561,0x247362);
    Course(.747,0.,1.561,Top,0x396860);
    if(Detail==2)
    {
        P.Box(X,Y,Base+Top*R,.103,.103,1.361,0xE0A64C,4);
        P.Box(X,Y,Base+Top*R+.683,.166,.166,.211,0xFFDF9D,2,1.63);
    }
}

// Nearby props use full profiles. Portrait bays use
// glazed copper arches. Open market counters have a much wider, lower sill.
#include "BoroughCaseStock.inl"
static void TradeWindow(const FStreetElevation& F,const FStreetLivery& C,
                        bool Market,int Trade,double X,double Pitch,int Bay)
{
    const double Shelf=Market?.696:.834;
    const double Width=Pitch-.269;
    const int Sample=Trade+Bay*7;
    const uint32 Gold=0xD09044,Ink=0x292221;
    const bool Candles=!Market && Trade==2;
    const bool Folios=!Market && (Trade==1 || Trade==6 || Trade==8 || Trade==11 || Trade==14);
    const bool Chart=!Market && (Trade==7 || Trade==10 || Trade==13 || Trade==15);
    F.P.Box(X,-.065,Shelf-.069,Width+.139,.226,.133,C.Enamel,4);
    F.Plane(X,Shelf-.087,Width+.087,.036,.188,Gold,4);
    F.P.Box(X,-.136,Shelf-.017,Width+.116,.252,.034,0x77432b,4);
    F.Plane(X,Shelf-.02,Width+.108,.011,.263,Gold,1,.09);
    if(Market)
    {
        // Folded canvas flaps, brass rings, louvers propped open for the night.
        F.P.Box(X,-.228,2.406,Width+.088,.465,.118,C.Enamel,4);
        for(int J=0;J<5;++J)
        {
            const double H=.169+.13*((Sample+J)%2);
            F.Plane(X+Width*(J-2)*.2,2.347-H*.5,Width*.193,H,.448,
                    (J+Trade)%2?C.Stone:0x88532E,4);
        }
        F.Plane(X,2.027,Width-.136,.053,.069,C.Lamp,2,1.);
    }
    else
    {
        if(Candles || Folios)
            BoroughArch(F,X,Shelf+.017,FMath::Min(.869,Width*.41),1.936,C,
                        Candles?0x643422:0x342B25,false,false);
        else
            F.Plane(X,2.383,Width,.274,.051,C.Lamp,2,.62);
    }
    if(Candles)
    {
        VeyOrder(F,FShopCounter::Candles,X,Shelf,Width,Sample);
    }
    else if(Folios)
    {
        VeyOrder(F,FShopCounter::Library,X,Shelf,Width,Sample);
    }
    else if(Chart)
    {
        for(int J:{-1,1})
        {
            const double U=X+J*Width*.201;
            F.Plane(U,1.535,Width*.339,1.132,.071,J<0?0xD5BA84:0xB5A07B);
            for(int T:{-1,1})
                F.Plane(U,1.535+T*.575,Width*.38,.047,.084,Gold,4);
            for(int M=0;M<5;++M)
            {
                const double A=M*1.257;
                F.Stroke(U,1.53,U+.253*FMath::Cos(A),1.53+.317*FMath::Sin(A),.021,.09,0x674431);
            }
        }
    }
    else if(Market && (Trade==0 || Trade==4 || Trade==6 || Trade==8 || Trade==14))
    {
        VeyOrder(F,FShopCounter::Casks,X,Shelf,Width,Sample);
    }
    else if(!Market && Trade==9)
    {
        // A miniature pressure exchanger with twin charged sight tubes.
        F.Plane(X,1.176,1.113,.726,.088,Ink,4);
        F.Plane(X,1.158,.966,.534,.098,0x34786C,4);
        for(int J:{-1,1})
        {
            F.Plane(X+J*.311,1.757,.211,.681,.105,Gold,4);
            F.Plane(X+J*.311,1.746,.126,.547,.118,0x9AECC0,2,1.3);
        }
        for(int J=-3;J<=3;++J)F.Plane(X+J*.107,1.172,.056,.362,.107,Ink,4);
    }
    else if(Market && (Trade==1 || Trade==3 || Trade==5 || Trade==15))
    {
        VeyOrder(F,Trade==15?FShopCounter::Bread:FShopCounter::Fruit,X,Shelf,Width,Sample);
    }
    else if(!Market && (Trade==5 || Trade==4 || Trade==12))
    {
        VeyOrder(F,FShopCounter::Cloth,X,Shelf,Width,Sample);
    }
    else
    {
        VeyOrder(F,FShopCounter::Tea,X,Shelf,Width,Sample);
    }

}


// Pressure telegrams arrive under the eaves. A capillary runs down to a
// glazed split-flap register beside the lit bell. All fixtures above the
// pavement are thinner than the player's setback from the wall.
static void PressureLink(FPen& P,const FLot& L,const FStreetLivery& C)
{
    const double W=L.Width;
    const int S=L.Number%2?-1:1; // Opposite the projecting trade blade.
    const double End=S*(W*.5-.347),X=S*(W*.5-1.397);
    const double Height=L.Floors*3.6;
    const double Top=FMath::Min(Height-.323,10.367);
    const uint32 Copper=0xA55632,Ink=0x242B28,Brass=0xDD9945;
    P.Box(End,-.104,Top*.5,.164,.17,Top,Copper,4);
    P.Face(End+S*.041,-.196,Top*.5,.027,Top-.098,Brass,4);
    P.Box(0,-.15,3.731,W-.56,.153,.144,Copper,4);
    P.Face(0,-.234,3.756,W-.555,.043,0xE3A254,4);
    for(int K=-3;K<=3;++K)
    {
        const double U=K*(W-.833)/6.;
        P.Face(U,-.248,3.732,.158,.238,Brass,4);
        P.Face(U,-.252,3.732,.061,.241,Ink,4);
    }
    for(double H:{.397,1.924,2.194,Top-.153})
        P.Face(End,-.213,H,.229,.099,Brass,4);
    if(L.Kind!=6 && L.Kind!=3 && L.Kind!=2 && L.Number%3!=0)return;
    P.Box((End+X)*.5,-.094,2.194,FMath::Abs(End-X),.117,.087,Copper,4);
    P.Box(X,-.123,1.846,1.178,.127,.825,Ink,4);
    P.Face(X,-.192,1.852,1.122,.736,Brass,4);
    P.Face(X,-.197,1.852,1.069,.677,0x142223,4);
    const FStreetElevation F{P,{X,-.202,0},{1,0,0},{0,-1,0},1.2};
    F.EnamelNumber(L.Number,0,1.979,.186,.008,C.Lamp);
    for(int J=-3;J<=3;++J)
    {
        const double H=.054+.031*((L.Number+J*3+14)%6);
        F.Plane(J*.116,1.582+H*.5,.077,H,.015,J==2?0xFF7248:0x69DFB1,2,1.16);
    }
    F.Plane(0,1.719,1.062,.027,.022,Ink,4);
}

// A desert air intake faces the street. Cool air is drawn past the pressure
// tank through a bank of copper fins into the attic vents.
static void SaltCooler(FPen& P,const FLot& L,double Width,double Depth,double Deck,bool Bell)
{
    if(Width<4.81 || Depth<3.87)return;
    const double S=FMath::Min(1.,Width*.094);
    const double Y=L.Depth*.5-Depth*.363;
    const double X=(Bell?-.314:.22)*Width;
    const double Rise=1.573+.416*(L.Number%4);
    const double H=Deck+Rise;
    const uint32 Paint=0x437F70,Brass=0xC68143,Iron=0x202F2C;
    if(L.Kind==2 || L.Kind==3 || L.Number%2)
    {
        P.Box(X,Y,Deck+.5*Rise,1.353*S,1.134*S,Rise,Paint,4);
        P.Box(X,Y,H+.336,1.672*S,1.276*S,.761,Iron,4);
        P.Box(X,Y-.201,H+.771,1.917*S,1.823*S,.15,Brass,4);
        for(int J=-3;J<=3;++J)
            P.Face(X+J*.21*S,Y-.641*S,H+.317,.119*S,.607,J%2?Paint:Brass,4);
        const double U=X+1.081*S;
        P.Box(U,Y,Deck+.425,.371*S,.474*S,.859,Iron,4);
        P.Beam({X,Y,H-.132},{U,Y,Deck+.812},.151,Brass,4);
    }
    else
    {
        // A salt-filter cistern with a conical cover and two strap hoops.
        auto Point=[&](int J,double R,double Z0)
        {
            const double A=.78539816339*J;
            return FVector(X+S*R*FMath::Cos(A),Y+S*R*FMath::Sin(A),Z0);
        };
        for(int I=0;I<8;++I)
        {
            P.Quad(Point(I,.812,Deck),Point(I+1,.812,Deck),Point(I+1,.812,H),Point(I,.812,H),
                   I%2?0x527368:0x426A65,4);
            const FVector Pin(X,Y,H+.625);
            P.Quad(Point(I,.947,H),Point(I+1,.947,H),Pin,Pin,Brass,4);
            for(double Z0:{Deck+.226,H-.246})
                P.Quad(Point(I,.831,Z0),Point(I+1,.831,Z0),Point(I+1,.831,Z0+.115),Point(I,.831,Z0+.115),Iron,4);
        }
        P.Box(X+.887*S,Y,Deck+.44*Rise,.13,.13,.88*Rise,Brass,4);
    }
}


// Porous salt screens throw a second shadow over the occupied gallery.
// The brass arms pin back to the first-floor cornice above the shop board.
static void BoroughShade(FPen& P,const FLot& L,const FStreetLivery& C)
{
    if(L.Kind==2 || L.Kind==5 || (L.Seed/17)%4==3)return;
    if(L.Kind!=1 && L.Kind!=6 && L.Number%3!=0)return;
    const double W=L.Width-1.408,Z0=6.871;
    const int Count=FMath::Clamp(int(W/1.332),6,16);
    const double D=.738+.129*(L.Number%4);
    for(int J=0;J<Count;++J)
    {
        const double A=W*(double(J)/Count-.5),B=A+W/Count-.033;
        const uint32 Cloth=(J+L.Number)%4?0xC6AB7F:C.Enamel;
        P.Quad({A,-D,Z0-.466},{B,-D,Z0-.466},{B,-.11,Z0},{A,-.11,Z0},Cloth);
        P.Quad({A,-.11,Z0},{B,-.11,Z0},{B,-D,Z0-.466},{A,-D,Z0-.466},Cloth);
        P.Face((A+B)*.5,-D,Z0-.548,B-A,.168,Cloth);
    }
    P.Box(0,-D+.043,Z0-.477,W,.092,.079,0x7C4228,4);
    for(int S:{-1,1})
    {
        const double X=W*.477*S;
        P.Beam({X,-.069,Z0-1.286},{X,-D,Z0-.509},.071,0xA66B41,4);
    }
}

static void BoroughShop(FPen& P,const FLot& L,const FStreetLivery& C,const FVeyShopBays& Grid,int Guild)
{
    const double W=L.Width;
    const int K=L.Kind;
    const uint32 Iron=0x202830,Brass=0xBA8755;
    const bool Arcade=K==1 || K==6,Show=K==5 || K==7;
    const double D=Show?1.49:Arcade?1.24:.74;
    const double Fascia=Arcade || Show?W-.52:FMath::Min(9.23,W-1.27);
    const int Trade=TradeOf(L);
    const int Scheme=(L.Seed/11+Trade)%4;
    const int Leaf=K==6?2:K==1?(Trade==2 || Trade%3==1?1:0):K==2?2:K==4 && Scheme<2?1:0;
    P.Box(0,-D*.45,2.887,Fascia,D*.9,.124,C.Enamel,4);
    P.Box(0,-D*.93,2.943,Fascia,.14,.47,Iron,4);
    P.Face(0,-D*.93-.081,2.951,Fascia-.102,.337,C.Enamel,4);
    P.Face(0,-D*.93-.086,2.782,Fascia-.08,.031,C.Lamp,2,1.5);
    if(Arcade)
    {
        // Alternating lengths of dyed duck, from the wall plate to the valance.
        const int Strips=FMath::Clamp(int(Fascia/.67),9,23);
        for(int J=0;J<Strips;++J)
        {
            const double X=Fascia*(double(J)/Strips-.5),B=X+Fascia/Strips;
            const uint32 Cloth=J%(Scheme+2)==0?0xE4CC9D:C.Enamel;
            P.Quad({X,-D,3.182},{B,-D,3.182},{B,0,3.526},{X,0,3.526},Cloth,0);
            if(J%(Scheme+2)==0)P.Face((X+B)*.5,-D*.93-.092,2.978,B-X,.282,Cloth);
        }
    }
    if(!Arcade && K!=2)
    {
        P.Quad({-Fascia*.5,-D,3.18},{Fascia*.5,-D,3.18},{Fascia*.5,0,3.56},{-Fascia*.5,0,3.56},
               Show?0x8D2938:0x25675F,4);
    }
    // Eave brackets and a paired, oil-lit shade on the long arcade frontage.
    if(Show || Arcade || K==4)
    {
        for(int S:{-1,1})
        {
            const double U=S*(Fascia*.5-.49);
            P.Beam({U,-.032,2.236},{U,-.766,2.849},.074,Brass,4);
            P.Box(U,-.632,2.453,.237,.246,.411,C.Lamp,2,1.74);
            for(int T:{-1,1})
            {
                P.Box(U,-.632,2.453+.204*T,.294,.307,.055,Iron,4);
                P.Face(U+.074*T,-.764,2.453,.021,.412,Iron,4);
            }
        }
    }
    if(Show) for(int J=-9;J<=9;++J)
        P.Face(Fascia*.05*J,-D*.93-.099,2.974,.109,.108,C.Lamp,2,3.2);

    const FStreetElevation Front{P,{0,0,0},{1,0,0},{0,-1,0},W};
    BoroughDoor(Front,L,C,Leaf,Guild);
    P.Face(0,-.024,1.332,2.471,2.664,Iron,4);
    // A single hinged brass door for narrow specialist shops, a sliding
    // double gate on provision halls, or the glazed paired doors of a lobby.
    if(Leaf==1)
    {
        P.Box(0,-.067,1.24,1.157,.109,2.47,0x6D3826,4);
        P.Face(0,-.129,1.48,.971,1.791,0xC4904F,4);
        P.Face(0,-.138,1.48,.882,1.702,C.Glass,2,.27);
        for(int T:{-1,1})
        {
            P.Face(.231*T,-.149,1.49,.041,1.697,Brass,4);
            P.Face(.814*T,-.062,1.37,.316,1.978,C.Lamp,2,.51);
            for(int J=0;J<6;++J)
                P.Face(.814*T,-.072,.576+J*.324,.327,.052,C.Enamel,4);
        }
        P.Face(0,-.148,.361,.899,.253,Brass,4);
        P.Face(0,-.157,.361,.803,.151,Iron,4);
        P.Box(.437,-.158,1.092,.092,.099,.349,Brass,4);
    }
    if(Leaf==2)
    {
        P.Box(0,-.096,2.437,2.191,.086,.113,Brass,4);
        for(int J=-3;J<=3;++J)
            P.Face(.273*J,-.163,2.293,.154,.149,0xE5CA8F,2,.67);
        for(int T:{-1,1})
        {
            const double U=.526*T;
            P.Face(U,-.057,1.117,1.003,2.146,0x683A27,4);
            P.Face(U,-.069,1.607,.831,.96,0x45605A,2,.34);
            P.Face(U,-.082,1.615,.846,.057,Brass,4);
            Front.Stroke(U-.434,.142,U+.434,1.019,.081,.085,Brass);
            Front.Stroke(U+.434,.142,U-.434,1.019,.081,.086,Brass);
            P.Box(T*.114,-.111,1.058,.073,.098,.542,Iron,4);
        }
    }
    for(int S:{-1,1})
    {
        if(Leaf==0)
        {
            P.Face(S*.524,-.04,1.25,.995,2.494,C.Enamel,4);
            P.Face(S*.524,-.054,1.543,.796,1.633,C.Glass,2,.13);
            P.Face(S*.524,-.066,2.14,.796,.34,C.Lamp,2,.53);
            P.Box(S*.174,-.092,1.153,.043,.088,.438,Brass,4);
        }
        P.Face(S*1.143,-.167,1.341,.161,2.682,C.Stone,7);
        for(int Side:{-1,1})
        {
            const double U=S*1.143+.08*Side,Y=Side==1?-.167:0.;
            P.Quad({U,Y,0.},{U,-.167-Y,0.},{U,-.167-Y,2.682},{U,Y,2.682},C.Stone,7);
        }
        P.Box(S*1.223,-.097,2.396,.124,.185,.359,Iron,4);
        P.Face(S*1.223,-.198,2.395,.085,.303,C.Lamp,2,2.);
        const int Bays=Grid.Count;
        const double Pitch=Grid.Pitch;
        for(int B=0;B<Bays;++B)
        {
            if(Grid.Reserved(S,B))
            {
                if(B==0)VeyWaterPoint(Front,C,Grid,Guild);
                continue;
            }
            const double X=S*(1.471+(B+.5)*Pitch);
            const bool Closed=K==2 || (!Arcade && (L.Seed%13+B+S)==4 && !Show);
            if(!Closed && (K==0 || K==4 || K==7))
            {
                const double R=FMath::Min(.887,Pitch*.333);
                const bool Lit=(B+S+L.Number)%3!=0;
                BoroughArch(Front,X,.661,R,2.184,C,Lit?C.Lamp:C.Glass,Lit,Pitch>2.62);
                VeyArchSill(Front,C,X,Pitch,R);
                continue;
            }
            P.Face(X,-.017,1.458,Pitch-.039,2.416,Iron,4);
            P.Face(X,-.029,1.533,Pitch-.176,2.038,Closed?C.Enamel:C.Glass,Closed?4:2);
            // Deep awning runners and a stone stall-riser.
            VeyShopReveal(Front,C,X,Pitch,Guild);
            Front.Plane(X,.237,Pitch-.107,.421,.113,C.Stone,7);
            P.Quad({X-Pitch*.5+.053,-.113,.447},{X+Pitch*.5-.053,-.113,.447},
                   {X+Pitch*.5-.053,0.,.447},{X-Pitch*.5+.053,0.,.447},C.Stone,7);
            if((Scheme==0 && !Arcade) || K==3)for(int J=-1;J<=1;J+=2)
                P.Face(X+J*Pitch*.299,-.068,1.563,.052,2.017,Brass,4);
            if(Arcade)
            {
                TradeWindow(Front,C,K==6,Trade,X,Pitch,B+(S<0?Bays:0));
            }
            else if(Closed)
            {
                for(int J=0;J<8;++J)P.Face(X,-.038,.599+.25*J,Pitch-.185,.023,Iron,4);
            }
            else
            {
                // Lit transom, dropped blinds and objects of varying height on the display shelf.
                P.Face(X,-.041,2.358,Pitch-.231,.315,C.Lamp,2,.35);
                P.Box(X,-.073,.751,Pitch-.178,.164,.089,Brass,4);
                P.Face(X,-.052,1.542,.048,2.016,Iron,4);
                if(Show)
                {
                    // A silk-backed lithograph with angled rays and a gilded keyline.
                    const double M=FMath::Min(1.075,Pitch*.44);
                    P.Face(X,-.061,1.487,M,1.298,0xD5A55E,4);
                    P.Face(X,-.071,1.487,M-.088,1.211,B%2?0x232629:C.Enamel,4);
                    const FStreetElevation FrontAt{P,{X,-.072,0},{1,0,0},{0,-1,0},M};
                    BoroughStamp(FrontAt,K,1.592,.415,C.Lamp);
                    for(int J=0;J<3;++J)P.Face(X,-.093,1.112-.061*J,M*(.52-.083*J),.024,0xD6B48B,4);
                }
                else for(int J=0;J<4;++J)
                    P.Face(X,-.062,2.092-J*.113,Pitch-.18,.048,C.Stone,4);
            }
            P.Face(X,-.067,.463,Pitch-.03,.091,C.Stone,7);
        }
    }
    // A vitreous street number beneath the shade and a perpendicular tram-side marker.
    P.Face(0,-.083,2.615,1.043,.21,Iron,4);
    Front.EnamelNumber(L.Number,0,2.616,.176,.091,C.Lamp);
    // Six blade silhouettes, all cast from the same pair of wall stays.
    // Brackets meet the metal housing. The die for the number stays legible
    // on both faces, including when the shopkeeper uses a separate lamp.
    const double SignX=(W*.5-.467)*(L.Number%2?1:-1);
    const int Pattern=(L.Seed/123+K)%6;
    const double H=(K==1?3.278:K==5?3.672:2.425)+.113*(Pattern%3);
    const double BaseZ=3.354,Top=BaseZ+H;
    const double Width=Pattern==0?.883:Pattern==3?1.171:.961;
    const double MidY=-1.117;
    const uint32 Plate=Pattern==2?0x7C352A:Pattern==4?0x244A54:C.Enamel;
    for(double Z:{BaseZ+.337,Top-.268})P.Box(SignX,-.511,Z,.078,1.069,.084,Brass,4);
    const bool Split=Pattern==0 || Pattern==4;
    const double BreakZ=Top-1.166;
    if(Split)
    {
        P.Box(SignX,MidY,Top-.549,.201,Width+.094,1.114,Iron,4);
        P.Box(SignX,MidY,(BreakZ+BaseZ)*.5,.165,Width,BreakZ-BaseZ,Plate,4);
        P.Box(SignX,MidY,BreakZ+.027,.092,.517,.155,Brass,4);
    }
    else P.Box(SignX,MidY,Top-H*.5,.165,Width,H,Iron,4);
    if(Pattern==1 || Pattern==3)
    {
        // The two cut edges of a hanging palace pennant.
        const double Drop=Pattern==3?.574:.37;
        for(int S:{-1,1})
        {
            const double X=SignX+S*.082;
            const FVector Tip(X,MidY,BaseZ-Drop);
            P.Quad({X,MidY+S*Width*.5,BaseZ},{X,MidY-S*Width*.5,BaseZ},Tip,Tip,Plate,4);
            const double Y=MidY+Width*.5*S;
            P.Quad({SignX-.082*S,Y,BaseZ},{SignX+.082*S,Y,BaseZ},
                   {SignX+.082*S,MidY,BaseZ-Drop},{SignX-.082*S,MidY,BaseZ-Drop},Brass,4);
        }
    }
    if(Pattern==2 || Pattern==4)
    {
        P.Box(SignX,MidY,Top+.032,.313,Width+.163,.105,Brass,4);
        P.Box(SignX,MidY,BaseZ,.253,Width+.147,.079,Brass,4);
    }
    for(int S:{-1,1})
    {
        const FStreetElevation Board{P,{.085*S+SignX,MidY,0},{0.,double(S),0},{double(S),0,0},Width};
        if(Split)
        {
            const FStreetElevation Crest{P,{.103*S+SignX,MidY,0},{0.,double(S),0},{double(S),0,0},Width};
            Crest.Plane(0,Top-.551,Width+.015,1.034,.002,Brass,4);
            Crest.Plane(0,Top-.551,Width-.076,.941,.007,Plate,4);
            BoroughStamp(Crest,K,Top-.551,.414,C.Lamp);
            Board.Plane(0,(BreakZ+BaseZ)*.5,Width-.089,BreakZ-BaseZ-.114,.006,Iron,4);
            for(int J=0;J<3;J++)
                Board.Plane(0,BreakZ-.142-.107*J,Width-.106-.163*J,.046,.014,Brass,4);
        }
        else
        {
            Board.Plane(0,Top-H*.5,Width-.075,H-.081,.001,C.Lamp,2,.79);
            Board.Plane(0,Top-H*.5,Width-.147,H-.174,.006,Plate,4);
            BoroughStamp(Board,K,Top-.667,.377,C.Lamp);
            if(Pattern==2)
                Board.Plane(0,Top-H*.5-.083,Width-.195,.048,.022,Brass,4);
            else
                for(int J=0;J<3;++J)
                    Board.Plane((J-1)*.139,Top-H*.5-.043,.031,H-1.997,.013,Brass,4);
        }
        Board.EnamelNumber(L.Number,0,3.931,.291,.019,C.Lamp);
    }
}

// Each rear lane has a separate service shutter, delivery lamp and rainwater stack.
// On brick tenements the zigzag stair folds against the first landings.
static void BoroughLane(FPen& P,const FLot& L,const FStreetLivery& C,double Height)
{
    const double D=L.Depth,W=L.Width;
    const uint32 Iron=0x242B2C;
    const FStreetElevation F{P,{0,D,0},{-1,0,0},{0,1,0},W};
    const double X=W*.21;
    F.Plane(X,1.465,3.19,2.93,.024,Iron,4);
    F.Plane(X,1.39,2.84,2.78,.036,C.Enamel,4);
    for(int J=0;J<14;++J)F.Plane(X,.1+J*.193,2.821,.024,.047,Iron,4);
    P.Box(-X,D+.227,3.,3.335,.519,.102,Iron,4);
    F.Plane(X,2.832,1.91,.093,.072,C.Lamp,2,1.25);
    P.Box(W*.5-.237,D+.054,Height*.5,.11,.108,Height,0x825436,4);
    for(int J=0;J<3;++J)
    {
        F.Plane(-X,1.56+.38*J,1.702,.312,.031,Iron,4);
        F.Plane(-X,1.56+.38*J,1.636,.053,.043,C.Stone,4);
    }
    if(L.Kind!=0 && L.Kind!=7)return;
    const int Flights=FMath::Min(3,int(Height/3.6+.01)-1);
    for(int J=0;J<Flights;++J)
    {
        const double Z=3.6*(J+1);
        const double S=(J%2)?-1.:1.;
        P.Box(0,D+.443,Z,4.587,.932,.112,0x394345,4);
        P.Box(0,D+.884,Z+.975,4.588,.06,.076,Iron,4);
        for(int T=-3;T<=3;++T)F.Plane(T*.752,Z+.463,.048,.985,.889,Iron,4);
        if(J+1<Flights)
        {
            P.Beam({-1.61*S,D+.322,Z},{1.61*S,D+.322,Z+3.6},.13,Iron,4);
            P.Beam({-1.61*S,D+.699,Z},{1.61*S,D+.699,Z+3.6},.13,Iron,4);
            F.Stroke(-1.61*S,Z+.878,1.61*S,Z+4.478,.068,.736,Iron);
            for(int T=1;T<14;++T)
            {
                const double Y=Z+3.6*T/14.;
                const double A=S*(-1.61+3.22*T/14.);
                F.Plane(A,Y,.329,.078,.722,C.Stone,4);
            }
        }
    }
}

// A lattice of slack power lines across the shop lintels. The supports are
// attached to the two return walls, so no pole occupies the walking space.
static void BoroughLines(FPen& P,const FLot& L)
{
    const double X=L.Width*.5-.193,H=6.954+.024*(L.Number%5);
    for(int S:{-1,1})
    {
        P.Box(S*X,-.363,H,.092,.815,.093,0x482C24,4);
        P.Face(S*X,-.731,H+.148,.117,.322,0x87A398,2);
    }
    for(int J=0;J<2;++J)
    {
        const double Y=-.634-.09*J;
        const FVector Rise(0,.017,.037);
        FVector A(-X,Y,H+.103*J);
        for(int I=1;I<=6;++I)
        {
            const double T=I/6.;
            const FVector B((2*T-1)*X,Y,H+.103*J-T*(1-T)*(1.06+.22*J));
            P.Quad(A,B,B+Rise,A+Rise,0x222A2D,4);
            P.Quad(B,A,A+Rise,B+Rise,0x222A2D,4);
            A=B;
        }
    }
}


static void VeyLedge(const FStreetElevation& F,double X,double H,double Width,double Depth,
                     double Thick,uint32 Colour,bool Returns);
#include "BoroughScreens.inl"
#include "BoroughCrowns.inl"
#include "BoroughTrade.inl"
#include "BoroughSunbreak.inl"

// Two to three floors of glazed bays and corniced pilasters, then narrow
// banks of recessed glazing between continuous stone piers. Even a very high
// wall still carries a band for each real, accessible storey in the building.
#include "BoroughTowers.inl"
static void BoroughLights(const FStreetElevation& F,const FLot& L,const FStreetLivery& C,
                           int Start,int Stop,int Side,int Detail,int Guild)
{
    const double W=F.Width;
    const bool Front=Side==0;
    int First=FMath::Max(1,Start);
    if(First>=Stop)return;
    int Count=FMath::Clamp(int(W/(2.16+.213*(L.Number%4))),3,Front?7:5);
    // Tower trades read in their windows: paired slots on a condenser,
    // porthole bands on a pressure head, blank banded walls on a store.
    const int Family=VeyTowerFamily(L);
    if(Family==TowerCondenser)Count=FMath::Clamp(int(W/1.25),6,12);
    else if(Family==TowerPressure)Count=FMath::Clamp(int(W/1.7),4,9);
    else if(Family==TowerStore)Count=FMath::Clamp(int(W/4.3),2,4);
    const double Pitch=(W-1.06)/Count;
    const int Variant=(L.Seed/17)%4;
    // The rail is a real projection at both street distances. One offset stack
    // leaves the trade sign at either corner and the central gauge unobstructed.
    const bool Mechanism=L.Kind==2 || L.Kind==5 || (L.Kind==3 && Variant==1);
    const bool Dial=Mechanism || (Variant==3 && L.Number%3==0);
    const int Craft=VeyWardCraft(L);
    const bool Fins=Start>0 && Side!=2 && (L.Kind==3 || L.Kind==4 || (Craft+Side+L.Seed%4)%3==0);
    if(Front && Start==0)
    {
        const bool Narrow=Dial || (L.Seed/47)%3==0;
        const double X=(L.Number%2?-1.:1.)*W*(Narrow?.284:.219);
        const double Run=FMath::Min(W*(Narrow?.244:.347),6.439);
        if((L.Seed/31)%5!=2 || L.Kind==0)
            VeyGallery(F,L,C,X,Run,4.033,Detail==2,L.Number);
        if(Detail==2 && Stop>=3 && (L.Seed/7)%4!=0)
            VeyGallery(F,L,C,L.Kind==0?X:-X,Run,7.633,true,L.Number+1);
    }
    const double Z=First*3.6,Height=(Stop-First)*3.6;
    if(Detail==1)
    {
        F.Lantern(0,Z+Height*.5,W*.793,Height-.878,.024,C.Glass,0.,Key(L.Seed,First,Side),Count,Stop-First);
        if(Start==0)
        {
            const double Band=W*.787;
            F.Lantern(0,5.245,Band,1.388,.032,C.Lamp,.293,Key(L.Seed,Side),Count);
            // A silhouette for the ground-floor return survives across the street.
            if(!Front)
            {
                F.Plane(0,1.447,Band,2.19,.037,C.Enamel,4);
                F.Plane(0,2.249,Band,.349,.051,C.Lamp,2,.318);
            }
            F.Plane(0,5.423,W*.814,.11,.041,C.Enamel,4);
            if(Stop>2)F.Plane(0,7.194,W-.062,.557,.071,C.Wall);
        }
        for(int S:{-1,1})F.Plane(W*.201*S,Z+Height*.5,W*.091,Height-.328,.046,C.Stone);
        F.Plane(0,Z+Height*.5,W*.048,Height-.24,.061,C.Enamel,4);
        // Broad storey bands interrupt unbroken black glazing on the skyline.
        const int Step=FMath::Max(1,(Stop-First+5)/6);
        for(int Floor=First+Step;Floor<Stop;Floor+=Step)
        {
            const double At=Floor*3.6;
            F.Plane(0,At,W*.898,.881,.081,C.Wall);
            if((Floor+Side)%3==0)
                F.Plane(((Floor+L.Number)%3-1)*W*.27,At+1.686,W*.138,1.673,.068,C.Lamp,2,.41);
        }
        if(Family==TowerStore)for(int Floor=First;Floor<Stop;++Floor)
            if(Floor%4)F.Plane(0,Floor*3.6+1.8,W*.9,3.55,.083,C.Wall);
        if(Family==TowerPressure)for(int Floor=First;Floor<Stop;++Floor)
            if(Floor%3)F.Plane(0,Floor*3.6+1.8,W*.9,3.55,.083,C.Stone,7);
        if(Fins)VeyFins(F,C,Z,Height,Side%2?-1:1,false);
        if(Front || Side==1)F.Plane(0,Stop*3.6-.163,W,.296,.286,C.Enamel,4);
        if(Start==0)F.Plane(0,3.524,W,.205,.083,0xC07C39,4);
        return;
    }

    if(Start==0)
    {
        const int End=FMath::Min(Front && L.Kind!=2?4:3,Stop);
        for(int I=First;I<End;++I)
        {
            const double H=3.6*I;
            F.Plane(0,H+.067,W,.317,.091,C.Enamel,4);
            F.Plane(0,H+.243,W,.133,.101,C.Stone,7);
            for(int J=0;J<Count;++J)
            {
                const double X=(J+.5-Count*.5)*Pitch;
                const double Radius=FMath::Min(.878,Pitch*(.286+.016*Variant));
                // Close the blind or fit a cooling screen according to the
                // exposure of the row. Preserve the mechanical medallion bay.
                if(Front && Dial && I==1 && FMath::Abs(X)<1.166)continue;
                const bool Shade=(L.Kind==0 || L.Kind==1 || L.Kind==7 || Craft==6 || Craft==4);
                const int Exposure=(Craft+I+L.Number)%4;
                if(Shade && (Front || (Side!=2 && I==1)) &&
                   (Exposure==0 || (J+Side+L.Number)%4==0))
                {
                    VeyScreen(F,C,Side,Key(L.Seed,I,J),X,H+.621,Pitch,(L.Kind+Craft+I)%3!=0,Guild);
                    continue;
                }
                const bool Bright=((J*7+L.Number+I*3+Side)%11)<4;
                const uint32 Pane=Bright?((J+I)%3?C.Lamp:0xE5C497):C.Glass;
                VeyWindow(F,L,C,Side,I,J,X,Pitch,Radius,Bright,Pane);
            }
        }
        First=End;
        if(Front || Side==2)
            for(int S:{-1,1})
            {
                const double X=(W*.5-.239)*S,Y=F.Origin.Y+F.Out.Y*.073;
                F.P.Box(X,Y,Stop*1.8,.393,.258,Stop*3.6,C.Stone,7);
                F.Plane(X,Stop*1.8,.182,Stop*3.6-.337,.213,C.Enamel,4);
                F.Plane(X,Stop*1.8,.046,Stop*3.6-.386,.228,0xDE9E4C,4);
            }
        if(!Front && Side!=2)
        {
            // Cast gallery sills and iron shoes, set into the existing wall.
            for(int J=1;J<=End;++J)
                VeyLedge(F,0,J*3.6-.091,W+.084,.198,.192,C.Enamel,false);
            for(int J=1;J<Count;++J)
            {
                const double X=(J-Count*.5)*Pitch;
                F.Plane(X,1.503,.312,3.006,.044,C.Stone,7);
                for(int T=0;T<4;++T)
                    F.Plane(X,.564+T*.437,.316,.026,.053,0x764C33);
            }
        }
        if(Front && Dial)
        {
            if(Mechanism)VeyBreather(F,L,C);
            else BoroughDial(F,5.387,1.172,L.Number);
        }
    }
    if(First>=Stop)return;
    const double Base=First*3.6,Span=(Stop-First)*3.6;
    F.Lantern(0,Base+Span*.5,W-.884,Span-.554,.026,C.Glass,0.,Key(L.Seed,First,Side),Count,Stop-First);
    for(int J=0;J<=Count;++J)
    {
        const double X=Pitch*(J-Count*.5);
        const bool Edge=J==0 || J==Count;
        const double Post=Edge?.547:Pitch*(J%2?.291:.363);
        F.Plane(X,Base+Span*.5,Post,Span,.058,Edge?C.Stone:C.Wall,Edge?7:0);
        F.Plane(X-Post*.29,Base+Span*.5,.078,Span,.076,0x98502C,4);
        if(Front && !Fins && (Edge || Variant==2))
            F.P.Box(X,F.Origin.Y-.104,Base+Span*.5,Post*.639,.281,Span,C.Stone,7);
    }
    const bool Ribbed=!Fins && (Front || Side==1 || Variant==3);
    if(Fins)VeyFins(F,C,Base,Span,Side%2?-1:1,true);
    // Splayed stone piers and secondary mullions extend over all upper floors.
    // Their count is proportional to frontage, independent of floor count.
    for(int J=0;J<Count;++J)
    {
        const double X=(J+.5-Count*.5)*Pitch;
        F.Plane(X,Base+Span*.5,Pitch>.8?.077:.049,Span-.6,.044,0x38302B,4);
        if(Ribbed)
        {
            const double EdgeX=X-Pitch*.354;
            F.P.Quad(F.V(EdgeX-.126,Base,.199),F.V(EdgeX,Base,.054),
                     F.V(EdgeX,Base+Span,.054),F.V(EdgeX-.126,Base+Span,.199),0x714830,4);
            F.Plane(EdgeX-.179,Base+Span*.5,.114,Span,.2,C.Stone,7);
        }
    }
    for(int Floor=First;Floor<Stop;++Floor)
    {
        const double H=Floor*3.6;
        F.Plane(0,H+.121,W-.014,1.183,.049,C.Wall);
        if(Family==TowerStore && Floor%4){F.Plane(0,H+1.8,W-.9,3.55,.06,C.Wall);continue;}
        if(Family==TowerPressure && Floor%3){F.Plane(0,H+1.8,W-.9,3.55,.06,C.Stone,7);continue;}
        const int Bay=(L.Number+Floor*19+Side*13)%Count;
        if((Floor+Side)%4==0 || Floor<17)
        {
            const double Blind=.903+.272*((Floor+Bay)%5);
            F.Lantern((Bay+.5-Count*.5)*Pitch,H+2.797-Blind*.5,Pitch*.61,Blind,.037,
                      C.Lamp,.39+.193*((Floor+Side)%4),Key(L.Seed,Floor*7+Bay,Side));
        }
        if(Floor%4==0 || Floor==First)
            VeyLedge(F,0,H+.347,W+.015,Front?.445:.31,.218,C.Enamel,false);
        else if(Ribbed && (Floor-First<6 || Floor%3==0))
            F.Plane(0,H+2.552,W-.906,.077,.046,0x302C29,4);
        if(Front && !Fins && Floor==First && Floor<13 && (Variant==2 || L.Kind==0))
            VeyGallery(F,L,C,0,FMath::Min(5.673,W*.496),H+.676,true,Floor+L.Number);
    }
}

void Facade(FPen& P,const FLot& L,int Detail)
{
    static constexpr FStreetLivery Palettes[]={
        {0x9C5036,0xD4A87A,0x30574A,0x242426,0xFFC375},
        {0xCA9160,0xF0CE96,0x923439,0x233330,0xFFC879},
        {0x6A4030,0xBB7442,0x34615F,0x282C32,0xFFAC49},
        {0xA86140,0xE0B281,0x224849,0x232831,0xABD5CA},
        {0xC0A47C,0xEACCA4,0x1F655E,0x253C40,0xA5E2CE},
        {0x723D38,0xCD9857,0x762139,0x261B23,0xFFA466},
        {0xAA5D3A,0xDBAB70,0x215451,0x1E342E,0xFFE0A2},
        {0x8C4730,0xC89661,0x4C2C36,0x2A2229,0xFFC572}
    };
    FStreetLivery C=Palettes[L.Kind];
    FRandomStream Dice(L.Seed);
    if(Dice.FRand()<.38f)C.Wall=Palettes[(L.Kind+2)%8].Wall;
    if(Dice.FRand()<.24f)C.Enamel=Palettes[(L.Kind+5)%8].Enamel;
    const int Craft=VeyWardCraft(L);
    const int Guild=Detail==2?VeyHallCraft(L):0;
    // Common local clay and trim tie the street together without grouping
    // every house of the same trade under one colour.
    static constexpr uint32 Plaster[]={0xC08F59,0xCE9369,0x7D533F,0x996247,0xC8A77C,0x995040,0xBD693B,0xAC7548};
    static constexpr uint32 Trim[]={0x584437,0x216360,0x363E43,0x274C50,0x347160,0x802F30,0x684030,0x373646};
    if(L.Seed%5<2)C.Wall=Plaster[Craft];
    if((L.Seed/31)%5<2)C.Enamel=Trim[Craft];
    const double W=L.Width,D=L.Depth,H=L.Floors*3.6;
    int Tiers=L.Floors>=24?3:L.Floors>=8?2:1;
    int Base=Tiers==1?L.Floors:FMath::Min(L.Floors-2,4+L.Seed%4);
    int Crown=L.Floors-FMath::Max(3,L.Floors/6),Spire=L.Floors;
    double Setback=1.;
    // The tower trades set the massing: a slender stepped condenser, one
    // high setback to a pressure shaft, a solid store, a bell top climbing
    // in four light steps. Each trade keeps its own tier count and setback.
    const int Family=VeyTowerFamily(L);
    if(Family==TowerCondenser){Tiers=3;Base=FMath::Min(L.Floors-7,6+L.Seed%3);Crown=L.Floors-FMath::Max(4,L.Floors/4);Setback=1.45;}
    else if(Family==TowerPressure){Tiers=2;Base=L.Floors-FMath::Max(5,L.Floors/3);Setback=1.25;}
    else if(Family==TowerStore){Tiers=1;Base=L.Floors;}
    else if(Family==TowerBell){Tiers=4;Base=L.Floors-9;Crown=L.Floors-6;Spire=L.Floors-3;Setback=.55;}
    const int Form=VeyRoofForm(L);
    const bool HighWorks=(L.Kind==2 && L.Seed%3!=0) || (L.Floors>=12 && (L.Seed/7)%3==0)
                          || (L.Kind==4 && L.Seed%4==0);
    const bool Reservoir=HighWorks && (L.Kind==0 || L.Kind==4 || (L.Seed/13)%2==0);
    const int Offset=(Craft+L.Seed%6)%6;
    const FVector2D StreetOrigin=P.Base;
    const double Inset=(.072+.012*Form+.026*Dice.FRand())*Setback;
    static constexpr uint32 RoofPaint[]={0x286258,0x783F32,0x4E675F,0x95734D,0x42675D,0x7D533A};
    const uint32 Patina=RoofPaint[(L.Seed/131)%6];
    double LastWidth=W,LastDepth=D;
    for(int T=0;T<Tiers;++T)
    {
        const int Start=T==0?0:T==1?Base:T==2?Crown:Spire;
        const int Stop=T==Tiers-1?L.Floors:T==0?Base:T==1?Crown:Spire;
        const double A=Start*3.6,B=Stop*3.6;
        const double U=W*(1.-T*Inset*1.62),V=D*(1.-T*Inset*1.7);
        if(T!=0)
        {
            // A shifted crown leaves one broad service terrace and a narrower
            // coped edge opposite. No tier overhangs the original footprint.
            const double DX=(LastWidth-U)*(Offset==0?0.:Offset%2?.354:-.354);
            const double DY=(LastDepth-V)*(Offset<2?0.:Offset<=3?.324:-.324);
            BoroughSlope(P,D*.5,A-.179,A+.471,LastWidth+.31,LastDepth+.31,U,V,Detail,Patina,DX,DY);
            P.Base=P.Map({DX,DY});
        }
        LastWidth=U; LastDepth=V;
        const double Back=(D+V)*.5,NearY=(D-V)*.5;
        const FStreetElevation Walls[]={
            {P,{0,NearY,0},{1,0,0},{0,-1,0},U},
            {P,{U*.5,D*.5,0},{0,1,0},{1,0,0},V},
            {P,{0,Back,0},{-1,0,0},{0,1,0},U},
            {P,{-U*.5,D*.5,0},{0,-1,0},{-1,0,0},V}};
        for(int Side=0;Side<4;++Side)
        {
            const FStreetElevation& F=Walls[Side];
            F.Plane(0,(A+B)*.5,F.Width,B-A,0,T>0 && Detail==0?C.Enamel:C.Wall);
            if(Detail==0)
            {
                if(Stop-Start>=5)
                {
                    const double S=Start==0?3.61:A+.57,Span=B-S-.61;
                    F.Plane(0,S+Span*.5,F.Width*.68,Span,.102,C.Glass,2);
                    if(L.Floors>=14)
                        F.Plane(F.Width*.084*(Offset%3-1),S+Span*.5,F.Width*.135,Span,.163,C.Stone,7);
                }
                continue;
            }
            BoroughLights(F,L,C,Start,Stop,Side,Detail,Guild);
            if(Detail==2)
            {
                F.Plane(0,B-.181,F.Width,.273,.104,C.Enamel,4);
                if(T==0 && Side!=0)
                {
                    F.Plane(0,.449,F.Width,.898,.018,C.Stone,7);
                    if(Side!=2)
                    {
                        BoroughRiser(F,L,B,Side);
                        if(L.Kind==2 || L.Kind==3 || L.Kind==6 || (L.Seed%2+Side+Craft)%3==0)
                        {
                            VeyServiceBays(F,L,C,Side);
                            continue;
                        }
                        const int Arches=FMath::Clamp(int(D/2.63),2,6);
                        for(int J=0;J<Arches;++J)
                        {
                            const double X=((J+.5)/Arches-.5)*D;
                            const bool Lit=(J+L.Number+Side)%3==0;
                            BoroughArch(F,X,.828,FMath::Min(.911,D/Arches*.286),2.281,C,Lit?C.Lamp:C.Glass,Lit,D/Arches>2.49);
                        }
                    }
                }
            }
        }
        P.Quad({-U*.5,NearY,B},{U*.5,NearY,B},{U*.5,Back,B},{-U*.5,Back,B},C.Enamel,4);
        if(Detail==2)
        {
            P.Box(0,D*.5,B-.031,U+.271,V+.271,.137,C.Stone,7);
            if(T>0 && L.Kind==3)
                for(int S:{-1,1})
                    P.Box(.336*U*S,NearY-.137,(A+B)*.5,.276,.318,B-A+.729,0xAF8555,4);
        }
    }
    // Each silhouette is preserved at the far tier as a folded shell. Salt
    // strata and building trade set the rake, depth and roof service type.
    const double Shoulder=FMath::Min(LastWidth,LastDepth);
    const double Rise=FMath::Min(5.7,Shoulder*(.161+.022*(L.Number%5)));
    const bool Ridges=!HighWorks && (Form==1 || Form==2);
    const double UpperW=LastWidth*(Ridges?.953:Form==0?.636:.819);
    const double UpperD=LastDepth*(Ridges?.941:Form==0?.531:.746);
    const double Deck=H+Rise*(Ridges?.118:Form==0?1.:Form==4?.239:.438);
    BoroughSlope(P,D*.5,H-.019,Deck,LastWidth+.36,LastDepth+.36,UpperW,UpperD,Detail,Patina);
    const double A0=(D-UpperD)*.5,A1=(D+UpperD)*.5;
    P.Quad({-UpperW*.5,A0,Deck},{UpperW*.5,A0,Deck},{UpperW*.5,A1,Deck},{-UpperW*.5,A1,Deck},Patina,4);
    const bool Bell=!HighWorks && (Form==0 || Form==5);
    const double R=FMath::Min(UpperW,UpperD);
    if(Family!=TowerNone)
    {
        VeyTowerCrown(P,L,C,Patina,UpperW,UpperD,Deck,Detail,Family);
        if(Detail==2)VeyTowerEntrance(P,L,C,W,Family);
    }
    else if(HighWorks)
    {
        VeyHighWorks(P,L,C,Patina,UpperW,UpperD,Deck,Detail,Reservoir);
    }
    else if(Ridges)
    {
        VeyRidges(P,L,C,UpperW,UpperD,Deck,FMath::Min(Rise,UpperW*.328),Detail,Form==2,Patina);
    }
    else if(Form==4)
    {
        VeyLoft(P,L,C,UpperW,UpperD,Deck,Rise,Detail);
    }
    else if(Form==3)
    {
        const double Shaft=FMath::Min(R*.337,3.217);
        VeyScoop(P,L,C,-UpperW*.237,D*.5,Deck,Shaft,Rise+3.157,Detail);
        if(UpperW>8. || (L.Seed/37)%2)
            VeyScoop(P,L,C,UpperW*.221,D*.5+UpperD*.201,Deck,Shaft*.688,Rise+1.323,Detail);
    }
    else
    {
        const double Radius=FMath::Min(R*(Form==5?.228:.366),3.8);
        const double U=Form==5?UpperW*.195:0.;
        const double Shaft=Form==5?Rise+1.331:0.;
        if(Form==5)
        {
            VeyScoop(P,L,C,U,D*.5,Deck,Radius*1.913,Shaft,Detail);
            if(Detail>0)
                P.Box(U,D*.5,Deck+Shaft+.164,Radius*2.206,Radius*1.904,.274,Patina,4);
        }
        BoroughLantern(P,U,D*.5,Deck+Shaft,Radius,Detail,L.Number%3!=0);
    }
    const FVector2D RoofOrigin=P.Base;
    P.Base=StreetOrigin;
    if(Detail==0)return;
    if(Detail==1)
    {
        P.Face(0,-.036,1.437,W-.67,2.612,C.Glass,2);
        P.Face(0,-.048,2.912,W-.51,.294,C.Lamp,2,.64);
        P.Face(0,-.061,1.271,1.967,2.542,C.Enamel,4);
        return;
    }

    const FVeyShopBays Grid(L,VeyVentSide(P,L));
    BoroughShop(P,L,C,Grid,Guild);
    ShopBoard(P,L,C.Wall);
    PressureLink(P,L,C);
    BoroughTrade(P,L,C,Grid,Guild);
    VeySunbreak(P,L,C,Grid,Guild);
    BoroughShade(P,L,C);
    BoroughLane(P,L,C,Base*3.6);
    if(L.Kind==1 || L.Kind==6 || L.Number%6==0) BoroughLines(P,L);

    if(HighWorks || Family!=TowerNone)return;
    P.Base=RoofOrigin;
    if(Bell && UpperW>7.6 && UpperD>6.3)SaltCooler(P,L,UpperW,UpperD,Deck,true);
    for(int S:{-1,1})
        P.Box(0,D*.5+S*UpperD*.5,Deck,UpperW+.133,.133,.173,0xAE6932,4);
    if(Form==4){P.Base=StreetOrigin;return;}
    const int Flues=Form==2?3:Form==1?2:1;
    for(int J=0;J<Flues;++J)
    {
        const double Stack=1.671+1.051*((L.Seed%4+J*3)%4)+(Ridges?Rise*.963:0.);
        const double U=UpperW*(Form==2?-.389+.123*J:Form==1?.314+.091*J:Form==3?.065:-.377);
        const double Y=D*.5+UpperD*(Form==1?.192+.137*J:.314);
        const double Size=FMath::Min(.651,UpperW*.084);
        P.Box(U,Y,Deck+Stack*.5,Size,Size,Stack,C.Wall,7);
        P.Box(U,Y,Deck+Stack,Size+.16,Size+.16,.269,C.Enamel,4);
        P.Box(U,Y,Deck+Stack-.341,Size+.081,Size+.081,.113,0xBE7139,4);
    }
    P.Base=StreetOrigin;
}
