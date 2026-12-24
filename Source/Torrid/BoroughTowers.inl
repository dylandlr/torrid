// Tower families. Every tall lot in Greater Vey belongs to one of four
// trades that only a dry city builds high: condensers that drink the night
// air, pressure heads that push the mains uphill, salt and grain stores
// that keep the rations, and bell houses that ring the ration hours. The
// family sets the massing, the window rhythm and the roofline. Each crown
// keeps a silhouette at the far tier and adds pieces only when near.
enum EVeyTower { TowerNone=-1, TowerCondenser, TowerPressure, TowerStore, TowerBell };
// -PlainTowers keeps the old roofs for a matched control capture.
static int VeyTowerFamily(const FLot& L)
{
    static const bool Plain=FParse::Param(FCommandLine::Get(),TEXT("PlainTowers"));
    if(Plain || L.Floors<17)return TowerNone;
    // The neighbour conflict pass below may move a tall lot off the family
    // its seed gives, so that it never matches a tall lot beside it.
    if(L.NeighbourFamily>=0)return L.NeighbourFamily;
    return (L.Seed/53)%4;
}
// Ninety-six styles of crown, read from the lot's place on a 45 m lattice
// (index = column + 10 rows, mod 96). The nearest two cells that repeat a
// style have centres 452 m apart, but lots near their facing corners can
// stand about 405 m apart, inside the 420 m a street view takes in, and two
// lots in one cell share a style. The neighbour conflict pass keeps such
// pairs within a block from also sharing a trade. The style splits into the
// build (three per trade), a height step, a radius step and an accent.
static int VeyTowerStyle(const FLot& L)
{
    const int Ix=FMath::FloorToInt(L.Front.X/45.),Iy=FMath::FloorToInt(L.Front.Y/45.);
    return ((Ix+10*Iy+L.NeighbourStyle)%96+96)%96;
}
// Neighbour conflict pass, run once a block is laid out. In the block's own
// lot order, each tall lot looks at the tall lots before it whose fronts
// stand within 120 m. If one of them already has its seed trade, it takes
// the next trade none of them has. If all four trades are taken it takes
// the trade whose nearest holder stands farthest off, so the lot next door
// never shares its trade while a farther one could, then steps its crown
// style until no such neighbour shares both trade and crown. It reads only
// seeds and fronts, so it is seed-stable.
static void VeyTowerNeighbours(TArray<FLot>& Lots)
{
    for(auto& L:Lots){L.NeighbourFamily=-1;L.NeighbourStyle=0;}
    for(int I=0;I<Lots.Num();++I)
    {
        FLot& L=Lots[I];
        const int Own=VeyTowerFamily(L);
        if(Own==TowerNone)continue;
        // Distance to the nearest earlier tall lot of each trade, 120 m or
        // more when no such lot stands within reach.
        double Nearest[4]={120.,120.,120.,120.};
        for(int J=0;J<I;++J)
        {
            const int Other=VeyTowerFamily(Lots[J]);
            if(Other!=TowerNone)Nearest[Other]=FMath::Min(Nearest[Other],(Lots[J].Front-L.Front).Size());
        }
        // A free trade has 120 m and wins; ties keep the seed trade, then
        // the next in order, exactly as a first-free search would.
        int Pick=Own;
        for(int K=1;K<4;++K)if(Nearest[(Own+K)%4]>Nearest[Pick])Pick=(Own+K)%4;
        L.NeighbourFamily=Pick;
        if(Nearest[Pick]>=120.)continue;
        for(int Step=0;Step<96;++Step)
        {
            bool Clash=false;
            for(int J=0;J<I && !Clash;++J)
                Clash=VeyTowerFamily(Lots[J])==Pick && (Lots[J].Front-L.Front).Size()<120.
                      && VeyTowerStyle(Lots[J])==VeyTowerStyle(L);
            if(!Clash)break;
            ++L.NeighbourStyle;
        }
    }
}
static int VeyTowerVariant(const FLot& L){return VeyTowerStyle(L)%3;}
static double VeyTowerTall(const FLot& L){static const double Steps[4]={.86,.95,1.05,1.17};return Steps[(VeyTowerStyle(L)/3)%4];}
static double VeyTowerGirth(const FLot& L){static const double Steps[4]={.9,.97,1.04,1.12};return Steps[(VeyTowerStyle(L)/12)%4];}
static bool VeyTowerAccent(const FLot& L){return (VeyTowerStyle(L)/48)%2==1;}
// Street level: the trade shows at the door. Condensers carry a wet-stone
// gauge porch, pressure heads a riveted valve house, stores a loading dock
// with a hoist eye, bell houses a stepped portico with the municipal red.
static void VeyTowerEntrance(FPen& P,const FLot& L,const FStreetLivery& C,double W,int Family)
{
    constexpr uint32 Ink=0x27292A,Brass=0xCA8847,Red=0x9b2d24,Salt=0xe3dccb;
    const int Variant=VeyTowerVariant(L);
    const double X=(Variant-1)*W*.22;
    if(Family==TowerCondenser)
    {
        for(double S:{-1.,1.})P.Beam(Z(X+S*1.3,-.9,0.),Z(X+S*1.3,-.9,3.1),.16,Ink,7);
        P.Box(X,-.5,3.2,3.1,1.1,.2,0x315a55,7);
        P.Box(X,-.95,1.5,1.0,.08,1.0,Salt,7);
    }
    else if(Family==TowerPressure)
    {
        P.Box(X,-.6,1.4,2.6,1.2,2.8,C.Stone,7);
        P.Box(X,-1.22,1.4,2.2,.04,2.2,Ink,7);
        for(int K=0;K<6;++K)P.Box(X-1.1+K*.44,-1.24,2.7,.08,.04,.08,Brass,1);
        P.Beam(Z(X-1.6,-.4,.2),Z(X-1.6,-.4,2.9),.14,Brass);
    }
    else if(Family==TowerStore)
    {
        P.Box(X,-.7,.45,4.2,1.4,.9,C.Stone,7);
        P.Box(X,-.4,2.6,3.6,.3,3.2,Ink,7);
        P.Beam(Z(X,-.2,5.6),Z(X,-1.9,5.4),.18,Ink,7);
        P.Box(X,-1.9,4.9,.26,.26,.4,Brass,1);
    }
    else
    {
        for(int K=0;K<3;++K)P.Box(X,-.5-K*.3,.15*(K+1),3.4-K*.4,.6,.3,C.Stone,7);
        for(double S:{-1.,1.})P.Beam(Z(X+S*1.4,-1.1,.9),Z(X+S*1.4,-1.1,3.6),.22,C.Stone,7);
        P.Box(X,-1.1,3.8,3.3,.5,.4,C.Stone,7);
        P.Quad({X-.6,-1.38,3.6},{X+.6,-1.38,3.6},{X+.6,-1.42,1.2},{X-.6,-1.42,1.2},Red,5);
    }
}
static void VeyTowerCrown(FPen& P,const FLot& L,const FStreetLivery& C,uint32 Patina,
                          double W,double D,double Deck,int Detail,int Family)
{
    constexpr uint32 Ink=0x27292A,Brass=0xCA8847,Green=0x315a55,Light=0xa6c2ab,Gold=0xd19245,Red=0x9b2d24,Salt=0xe3dccb;
    const double Y=L.Depth*.5,R=FMath::Min(W,D)*.5*VeyTowerGirth(L),Tall=VeyTowerTall(L);
    const int Variant=VeyTowerVariant(L);
    // The accent swaps the brass trim for the municipal green on half the styles.
    const uint32 Trim=VeyTowerAccent(L)?Green:Brass;
    auto Ring=[&](int N,double Radius,double H)
    {
        TArray<Z> Out;
        for(int I=0;I<N;++I)
        {
            const double A=UE_TWO_PI*I/N;
            Out.Add(Z(Radius*FMath::Cos(A),Y+Radius*FMath::Sin(A),H));
        }
        return Out;
    };
    auto Band=[&](int N,double R0,double H0,double R1,double H1,uint32 Paint,int Mat)
    {
        const auto A=Ring(N,R0,H0),B=Ring(N,R1,H1);
        for(int I=0;I<N;++I)P.Quad(A[I],A[(I+1)%N],B[(I+1)%N],B[I],Paint,Mat);
    };
    auto Cap=[&](int N,double Radius,double H,double Apex,uint32 Paint,int Mat)
    {
        const auto A=Ring(N,Radius,H);
        const Z Top(0,Y,Apex);
        for(int I=0;I<N;++I)P.Quad(A[I],A[(I+1)%N],Top,Top,Paint,Mat);
    };
    if(Family==TowerCondenser)
    {
        // A stem tank under a ring of ceramic lobes that catch the dew.
        const int N=Detail==2?16:Detail?10:6;
        const double Stem=FMath::Clamp(R*(Variant==1?.55:Variant==2?.34:.42),1.2,3.6),Rise=Tall*FMath::Clamp(R*(Variant==2?1.25:Variant==1?.7:.9),2.6,9.);
        Band(N,Stem*1.15,Deck,Stem,Deck+.6,Ink,7);
        Band(N,Stem,Deck+.6,Stem*.92,Deck+Rise,Green,7);
        Band(N,Stem*.92,Deck+Rise,Stem*1.3,Deck+Rise+.5,VeyTowerAccent(L)?Light:Gold,1);
        const double Lobe=FMath::Min(R*(Variant==1?.8:.96),Stem+5.5);
        const int Lobes=(Detail==2?12:Detail?8:6)-(Variant==2?4:0)+(Variant==1?4:0);
        for(int I=0;I<Lobes;++I)
        {
            const double A0=UE_TWO_PI*I/Lobes,A1=UE_TWO_PI*(I+1)/Lobes,Am=(A0+A1)*.5;
            const Z Root(Stem*1.3*FMath::Cos(A0),Y+Stem*1.3*FMath::Sin(A0),Deck+Rise+.5);
            const Z Next(Stem*1.3*FMath::Cos(A1),Y+Stem*1.3*FMath::Sin(A1),Deck+Rise+.5);
            const Z Tip(Lobe*FMath::Cos(Am),Y+Lobe*FMath::Sin(Am),Deck+Rise+2.1+.35*(I%2));
            const Z Drop(0,0,.1);
            P.Quad(Root,Next,Tip,Tip,I%2?Green:0x3f6f68,1);
            P.Quad(Tip-Drop,Next-Drop,Root-Drop,Root-Drop,Light,2);
            if(Detail>=1)P.Beam(Root,Tip,.12,Gold);
        }
        if(Detail==2)
        {
            for(int I=0;I<N;I+=2)
            {
                const double A=UE_TWO_PI*I/N;
                P.Beam(Z(Stem*1.1*FMath::Cos(A),Y+Stem*1.1*FMath::Sin(A),Deck),Z(Stem*.98*FMath::Cos(A),Y+Stem*.98*FMath::Sin(A),Deck+Rise),.09,Trim);
            }
            Cap(N,Stem*.6,Deck+Rise+.5,Deck+Rise+2.4,Green,7);
            P.Beam(Z(0,Y,Deck+Rise+2.3),Z(0,Y,Deck+Rise+3.6),.07,Gold);
        }
        else Cap(N,Stem*.6,Deck+Rise+.5,Deck+Rise+2.,Green,7);
        return;
    }
    if(Family==TowerPressure)
    {
        // A riveted drum on four raking struts with its standpipe down the shaft.
        const int N=Detail==2?16:Detail?10:6;
        const double Lift=Tall*FMath::Clamp(R*(Variant==1?1.1:.7),3.,8.),Rt=FMath::Clamp(R*(Variant==1?.55:Variant==2?.5:.78),2.,6.5),Ht=Rt*(Variant==1?1.7:1.05);
        for(int S=0;S<4;++S)
        {
            const double SX=(S%2?1.:-1.)*W*.36,SY=Y+(S<2?-1.:1.)*D*.36;
            P.Beam(Z(SX,SY,Deck),Z(SX*.62,Y+(SY-Y)*.62,Deck+Lift+.3),.26,Ink,7);
        }
        if(Detail>=1)for(int S:{-1,1})P.Beam(Z(-W*.36,Y+S*D*.36,Deck+Lift*.5),Z(W*.36,Y+S*D*.36,Deck+Lift*.5),.13,Ink,7);
        if(Variant==2)
        {
            // Twin drums side by side on the same struts, a bridge pipe between them.
            for(double S:{-1.,1.})
            {
                auto Side=[&](int K,double Radius,double H){const double A=UE_TWO_PI*K/N;return Z(S*Rt*1.15+Radius*FMath::Cos(A),Y+Radius*FMath::Sin(A),H);};
                for(int I=0;I<N;++I){P.Quad(Side(I,Rt,Deck+Lift+.35),Side(I+1,Rt,Deck+Lift+.35),Side(I+1,Rt,Deck+Lift+Ht),Side(I,Rt,Deck+Lift+Ht),Patina,4);
                    P.Quad(Side(I,Rt,Deck+Lift+Ht),Side(I+1,Rt,Deck+Lift+Ht),Z(S*Rt*1.15,Y,Deck+Lift+Ht+Rt*.4),Z(S*Rt*1.15,Y,Deck+Lift+Ht+Rt*.4),C.Stone,7);}
            }
            P.Beam(Z(-Rt*1.15,Y,Deck+Lift+Ht*.6),Z(Rt*1.15,Y,Deck+Lift+Ht*.6),.22,Trim);
        }
        else
        {
            Band(N,Rt*.55,Deck+Lift-.1,Rt,Deck+Lift+.35,Ink,7);
            Band(N,Rt,Deck+Lift+.35,Rt,Deck+Lift+Ht,Patina,4);
            Cap(N,Rt,Deck+Lift+Ht,Deck+Lift+Ht+Rt*(Variant==1?.9:.45),C.Stone,7);
        }
        P.Beam(Z(0,Y,Deck-.5),Z(0,Y,Deck+Lift),.32,Trim);
        if(Detail>=1)
        {
            for(double T:{.3,.68})Band(N,Rt*1.015,Deck+Lift+.35+Ht*T,Rt*1.015,Deck+Lift+.35+Ht*T+.22,Trim,1);
            P.Beam(Z(0,Y,Deck+Lift+Ht+Rt*.45),Z(0,Y,Deck+Lift+Ht+Rt*.45+1.6),.09,Trim);
        }
        if(Detail==2)
        {
            const FStreetElevation G{P,{0,Y-Rt-.02,Deck+Lift+.35+Ht*.5},{1,0,0},{0,-1,0},Rt};
            BoroughDial(G,0.,FMath::Min(Ht*.3,1.4),L.Number);
            P.Box(0,Y-Rt-.1,Deck+Lift+.35+Ht*.5-Ht*.3-.9,.5,.3,1.2,Salt,7);
        }
        return;
    }
    if(Family==TowerStore)
    {
        // A long stepped ridge with ventilator cowls and the hoist over the street.
        const double Ridge=Tall*FMath::Clamp(R*(Variant==2?.8:.5),1.6,4.4);
        if(Variant==1)
        {
            for(double S:{-1.,1.}){P.Box(S*W*.24,Y,Deck+Ridge*.5,W*.44,D*.62,Ridge,C.Wall,7);P.Box(S*W*.24,Y,Deck+Ridge+.4,W*.3,D*.38,.8,Patina,4);}
        }
        else
        {
            P.Box(0,Y,Deck+Ridge*.5,W*.92,D*.62,Ridge,C.Wall,7);
            P.Box(0,Y,Deck+Ridge+.45,W*.7,D*.38,.9,Patina,4);
        }
        const int Cowls=Detail?(Variant==2?2:Variant==1?4:3):0;
        for(int I=0;I<Cowls;++I)
        {
            const double X=(I-1)*W*.28;
            P.Box(X,Y,Deck+Ridge+1.6,.9,.9,1.4,Ink,7);
            P.Quad({X-.75,Y-.75,Deck+Ridge+2.3},{X+.75,Y-.75,Deck+Ridge+2.3},{X+.45,Y+.1,Deck+Ridge+3.1},{X-.45,Y+.1,Deck+Ridge+3.1},Patina,4);
        }
        P.Beam(Z(W*.33,Y-D*.5+.3,Deck-1.2),Z(W*.33,Y-D*.5+.3,Deck+Ridge+3.4),.3,Ink,7);
        P.Beam(Z(W*.33,Y-D*.5+.3,Deck+Ridge+3.4),Z(W*.33,Y-D*.5-1.9,Deck+Ridge+3.2),.22,Ink,7);
        if(Detail==1)
        {
            P.Beam(Z(W*.33,Y-D*.5-1.9,Deck+Ridge+3.2),Z(W*.33,Y-D*.5-1.9,Deck+Ridge+1.4),.04,Trim);
            P.Box(W*.33,Y-D*.5-1.9,Deck+Ridge+1.2,.3,.3,.4,Trim,1);
        }
        if(Detail>=1)P.Face(W*.33,-.06,Deck-1.9,2.4,3.2,Ink,7);
#if !UE_BUILD_SHIPPING
        // Near the market the load hangs from a live rope (TowerLife.inl).
        if(Detail==2)P.BlockData.Review.Add(FString::Printf(TEXT("Hoist%d"),L.Number),FTransform(FRotator(0,Z(P.XAxis,0).Rotation().Yaw,0),P.World(Z(W*.33,Y-D*.5-1.9,Deck+Ridge+3.2))*100.,Z(Deck+Ridge+3.2,0,0)));
#endif
        if(Detail==2)for(int S:{-1,1})P.Box(S*W*.3,Y+D*.2,Deck+Ridge+.9,W*.2,.4,.08,Salt,7);
        return;
    }
    // Bell house. An open cage under a pyramid cap, the ration bell inside,
    // the municipal red cloth down the front and the pale dial beneath.
    const double Cage=Tall*FMath::Clamp(R*(Variant==1?1.5:Variant==2?.8:1.1),3.6,9.),Half=FMath::Min(W,D)*(Variant==2?.38:.3);
    for(int S=0;S<4;++S)
    {
        const double SX=(S%2?1.:-1.)*Half,SY=Y+(S<2?-1.:1.)*Half;
        P.Beam(Z(SX,SY,Deck),Z(SX,SY,Deck+Cage),.3,Ink,7);
    }
    for(int S=0;S<4;++S)
    {
        const double AX=(S%2?1.:-1.)*Half,AY=Y+(S<2?-1.:1.)*Half;
        const int T=(S+1)%4;
        const double BX=(T%2?1.:-1.)*Half,BY=Y+(T<2?-1.:1.)*Half;
        P.Beam(Z(AX,AY,Deck+Cage),Z(BX,BY,Deck+Cage),.2,Brass,1);
        if(Detail>=1)P.Beam(Z(AX,AY,Deck+Cage*.45),Z(BX,BY,Deck+Cage*.45),.12,Brass,1);
    }
    const Z Corners[]={{-Half,Y-Half,Deck+Cage},{Half,Y-Half,Deck+Cage},{Half,Y+Half,Deck+Cage},{-Half,Y+Half,Deck+Cage}};
    const Z Apex(0,Y,Deck+Cage+Half*(Variant==2?.25:Variant==1?1.6:1.1));
    for(int S=0;S<4;++S)P.Quad(Corners[S],Corners[(S+1)%4],Apex,Apex,Patina,4);
    if(Variant==1 && Detail>=1)for(int K=1;K<4;++K)for(int S=0;S<4;++S)
    {
        const double AX=(S%2?1.:-1.)*Half,AY=Y+(S<2?-1.:1.)*Half;const int T=(S+1)%4;
        const double BX=(T%2?1.:-1.)*Half,BY=Y+(T<2?-1.:1.)*Half;
        P.Beam(Z(AX,AY,Deck+Cage*K/4.),Z(BX,BY,Deck+Cage*K/4.),.09,Ink,7);
    }
    P.Beam(Apex,Apex+Z(0,0,1.8),.08,Gold);
#if !UE_BUILD_SHIPPING
    if(Detail==2)
    {
        const double S=FMath::Clamp(Half*.9,1.2,2.2),Hook=Deck+Cage-.3;
        P.BlockData.Review.Add(FString::Printf(TEXT("Bell%d"),L.Number),FTransform(FRotator(0,Z(P.XAxis,0).Rotation().Yaw,0),P.World(Z(0,Y,Hook))*100.,Z(S,0,0)));
        P.BlockData.Review.Add(FString::Printf(TEXT("Cloth%d"),L.Number),FTransform(FRotator(0,Z(P.XAxis,0).Rotation().Yaw,0),P.World(Z(0,Y-Half-.1,Deck+Cage*.4))*100.,Z(Half*1.2,Cage*.4+3.4,0)));
    }
#endif
    if(Detail==1)
    {
        // The ration bell: iron hanger, brass waist, bronze lip, dark mouth.
        const double S=FMath::Clamp(Half*.9,1.2,2.2),Hook=Deck+Cage-.3,B0=Hook-S;
        P.Box(0,Y,Hook-.112*S,.111*S,.111*S,.231*S,Ink,7);
        const int Nb=Detail==2?12:8;
        Band(Nb,.043*S,B0+.861*S,.289*S,B0+.573*S,0x68857a,7);
        Band(Nb,.289*S,B0+.573*S,.349*S,B0+.226*S,Brass,1);
        Band(Nb,.349*S,B0+.226*S,.506*S,B0+.112*S,0xaf693e,1);
        Band(Nb,.506*S,B0+.112*S,.018*S,B0+.331*S,Ink,7);
        P.Box(0,Y,B0+.122*S,.136*S,.136*S,.393*S,Ink,7);
        P.Quad({-Half*.6,Y-Half-.08,Deck+Cage*.4},{Half*.6,Y-Half-.08,Deck+Cage*.4},{Half*.6,Y-Half-.12,Deck-3.4},{-Half*.6,Y-Half-.12,Deck-3.4},Red,5);
    }
    if(Detail==0)
    {
        const double S=FMath::Clamp(Half*.9,1.2,2.2),Hook=Deck+Cage-.3,B0=Hook-S;
        Band(8,.349*S,B0+.573*S,.506*S,B0+.112*S,Brass,1);
        P.Quad({-Half*.6,Y-Half-.08,Deck+Cage*.4},{Half*.6,Y-Half-.08,Deck+Cage*.4},{Half*.6,Y-Half-.12,Deck-3.4},{-Half*.6,Y-Half-.12,Deck-3.4},Red,5);
    }
    if(Detail==2)
    {
        const FStreetElevation G{P,{0,Y-Half-.14,Deck-4.6},{1,0,0},{0,-1,0},Half*2.};
        BoroughDial(G,0.,FMath::Min(Half*.45,1.3),L.Number);
        for(int S:{-1,1})P.Beam(Z(S*Half*.6,Y-Half-.1,Deck+Cage*.4),Z(S*Half*.6,Y-Half-.1,Deck+Cage*.4+.6),.06,Brass);
    }
}
