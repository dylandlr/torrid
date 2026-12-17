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
    return (L.Seed/53)%4;
}
static void VeyTowerCrown(FPen& P,const FLot& L,const FStreetLivery& C,uint32 Patina,
                          double W,double D,double Deck,int Detail,int Family)
{
    constexpr uint32 Ink=0x27292A,Brass=0xCA8847,Green=0x315a55,Light=0xa6c2ab,Gold=0xd19245,Red=0x9b2d24,Salt=0xe3dccb;
    const double Y=L.Depth*.5,R=FMath::Min(W,D)*.5;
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
        const double Stem=FMath::Clamp(R*.42,1.4,3.4),Rise=FMath::Clamp(R*.9,3.,7.5);
        Band(N,Stem*1.15,Deck,Stem,Deck+.6,Ink,7);
        Band(N,Stem,Deck+.6,Stem*.92,Deck+Rise,Green,7);
        Band(N,Stem*.92,Deck+Rise,Stem*1.3,Deck+Rise+.5,Gold,1);
        const double Lobe=FMath::Min(R*.96,Stem+5.5);
        const int Lobes=Detail==2?12:Detail?8:6;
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
                P.Beam(Z(Stem*1.1*FMath::Cos(A),Y+Stem*1.1*FMath::Sin(A),Deck),Z(Stem*.98*FMath::Cos(A),Y+Stem*.98*FMath::Sin(A),Deck+Rise),.09,Brass);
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
        const double Lift=FMath::Clamp(R*.7,3.,6.),Rt=FMath::Clamp(R*.78,2.5,6.5),Ht=Rt*1.05;
        for(int S=0;S<4;++S)
        {
            const double SX=(S%2?1.:-1.)*W*.36,SY=Y+(S<2?-1.:1.)*D*.36;
            P.Beam(Z(SX,SY,Deck),Z(SX*.62,Y+(SY-Y)*.62,Deck+Lift+.3),.26,Ink,7);
        }
        if(Detail>=1)for(int S:{-1,1})P.Beam(Z(-W*.36,Y+S*D*.36,Deck+Lift*.5),Z(W*.36,Y+S*D*.36,Deck+Lift*.5),.13,Ink,7);
        Band(N,Rt*.55,Deck+Lift-.1,Rt,Deck+Lift+.35,Ink,7);
        Band(N,Rt,Deck+Lift+.35,Rt,Deck+Lift+Ht,Patina,4);
        Cap(N,Rt,Deck+Lift+Ht,Deck+Lift+Ht+Rt*.45,C.Stone,7);
        P.Beam(Z(0,Y,Deck-.5),Z(0,Y,Deck+Lift),.32,Brass);
        if(Detail>=1)
        {
            for(double T:{.3,.68})Band(N,Rt*1.015,Deck+Lift+.35+Ht*T,Rt*1.015,Deck+Lift+.35+Ht*T+.22,Brass,1);
            P.Beam(Z(0,Y,Deck+Lift+Ht+Rt*.45),Z(0,Y,Deck+Lift+Ht+Rt*.45+1.6),.09,Brass);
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
        const double Ridge=FMath::Clamp(R*.5,1.6,3.2);
        P.Box(0,Y,Deck+Ridge*.5,W*.92,D*.62,Ridge,C.Wall,7);
        P.Box(0,Y,Deck+Ridge+.45,W*.7,D*.38,.9,Patina,4);
        const int Cowls=Detail?3:0;
        for(int I=0;I<Cowls;++I)
        {
            const double X=(I-1)*W*.28;
            P.Box(X,Y,Deck+Ridge+1.6,.9,.9,1.4,Ink,7);
            P.Quad({X-.75,Y-.75,Deck+Ridge+2.3},{X+.75,Y-.75,Deck+Ridge+2.3},{X+.45,Y+.1,Deck+Ridge+3.1},{X-.45,Y+.1,Deck+Ridge+3.1},Patina,4);
        }
        P.Beam(Z(W*.33,Y-D*.5+.3,Deck-1.2),Z(W*.33,Y-D*.5+.3,Deck+Ridge+3.4),.3,Ink,7);
        P.Beam(Z(W*.33,Y-D*.5+.3,Deck+Ridge+3.4),Z(W*.33,Y-D*.5-1.9,Deck+Ridge+3.2),.22,Ink,7);
        if(Detail>=1)
        {
            P.Beam(Z(W*.33,Y-D*.5-1.9,Deck+Ridge+3.2),Z(W*.33,Y-D*.5-1.9,Deck+Ridge+1.4),.04,Brass);
            P.Box(W*.33,Y-D*.5-1.9,Deck+Ridge+1.2,.3,.3,.4,Brass,1);
            P.Face(W*.33,-.06,Deck-1.9,2.4,3.2,Ink,7);
        }
        if(Detail==2)for(int S:{-1,1})P.Box(S*W*.3,Y+D*.2,Deck+Ridge+.9,W*.2,.4,.08,Salt,7);
        return;
    }
    // Bell house. An open cage under a pyramid cap, the ration bell inside,
    // the municipal red cloth down the front and the pale dial beneath.
    const double Cage=FMath::Clamp(R*1.1,4.5,7.),Half=FMath::Min(W,D)*.3;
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
    const Z Apex(0,Y,Deck+Cage+Half*1.1);
    for(int S=0;S<4;++S)P.Quad(Corners[S],Corners[(S+1)%4],Apex,Apex,Patina,4);
    P.Beam(Apex,Apex+Z(0,0,1.8),.08,Gold);
    if(Detail>=1)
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
    if(Detail==2)
    {
        const FStreetElevation G{P,{0,Y-Half-.14,Deck-4.6},{1,0,0},{0,-1,0},Half*2.};
        BoroughDial(G,0.,FMath::Min(Half*.45,1.3),L.Number);
        for(int S:{-1,1})P.Beam(Z(S*Half*.6,Y-Half-.1,Deck+Cage*.4),Z(S*Half*.6,Y-Half-.1,Deck+Cage*.4+.6),.06,Brass);
    }
}
