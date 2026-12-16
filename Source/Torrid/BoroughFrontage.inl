// One family of metalwork for each district's tram hall and its local builders.
// The small-scale ward palettes still vary from street to street.
static int Closest(V A);
static V Landing(int I,int J);
static int VeyHallCraft(const FLot& L)
{
    // Water board, foundry, dye yard, porcelain, exchange, bell works.
    static constexpr int Families[]={0,5,2,1,4,4,5,2,3,4,1,2,3,1,3,0};
    const int Stop=Closest(L.Front);
    return Stop < int(UE_ARRAY_COUNT(Families))?Families[Stop]:0;
}

static int VeyVentSide(const FPen& P,const FLot& L)
{
    const FBrick& Block=P.BlockData;
    V Target=Block.VaultMid;
    if(Block.VaultHalf<=0.)
    {
        // The two parcels along Old Chimes' tram line are both parks.
        // Its public water point is at the east end of the gardens.
        if(L.Directory/48!=(-11+310)*640+(4+320))return 0;
        Target=Landing(-12,4);
    }

    int Chosen=-1;
    double Best=1.e20;
    for(const FLot& Shop:Block.Lots)
    {
        if(Shop.Arcade)continue;
        const V ToStreet=Target-Shop.Front;
        const double Score=ToStreet.SizeSquared()+(Dot(ToStreet,Left(Shop.X))>-.4?50000.:0.);
        if(Score<Best){Chosen=Shop.Directory;Best=Score;}
    }
    // The pressure dial and the residents' buzzer occupy the opposite jamb.
    return Chosen==L.Directory?(L.Number%2?1:-1):0;
}

// Share one subdivision between the masonry, shop displays and the water board.
// Narrow window modules pair up to fit the full-size font beside the grille.
struct FVeyShopBays
{
    int Count,ServiceSide,ServiceCount;
    double Pitch;
    FVeyShopBays(const FLot& L,int Side):ServiceSide(Side)
    {
        const int Trade=TradeOf(L),Scheme=(L.Seed/11+Trade)%4;
        const double Module=L.Kind==6?3.516:L.Kind==1?2.207+.212*(Trade%3):2.09+Scheme*.292;
        Count=FMath::Clamp(int((L.Width*.5-1.4)/Module),1,L.Kind==6?3:4);
        Pitch=(L.Width*.5-1.74)/Count;
        ServiceCount=Pitch<2.48 && Count>1?2:1;
    }
    bool Reserved(int S,int Bay)const{return S==ServiceSide && Bay<ServiceCount;}
};

// Two bends of a cast lamp stay. The underside catches light from the street,
// while the side faces reveal each guild's profile when seen along the walk.
static void VeyLampStay(const FStreetElevation& F,int S,int Guild)
{
    constexpr double Bend[]={.39,.53,.27,.44,.32,.53};
    constexpr double Rise[]={2.54,2.51,2.68,2.71,2.52,2.72};
    constexpr uint32 Paint[]={0x46857A,0x9B5132,0x8E3534,0xBBA783,0x625147,0x3B655C};
    const double X=S*1.154;
    auto Band=[&](double A,double H,double B,double K)
    {
        F.P.Quad(F.V(X-.038,H,A),F.V(X+.038,H,A),F.V(X+.038,K,B),F.V(X-.038,K,B),0xC99653,1);
        for(int T:{-1,1})
        {
            const double U=X+.038*T;
            auto Point=[&](int End,double Lift)
            {
                const bool Far=T>0?End==0:End!=0;
                return F.V(U,(Far?K:H)+Lift,Far?B:A);
            };
            F.P.Quad(Point(0,0),Point(1,0),Point(1,.078),Point(0,.078),Paint[Guild],4);
        }
    };
    Band(.146,2.398,Bend[Guild],Rise[Guild]);
    Band(Bend[Guild],Rise[Guild],.625,2.827);
}

// Six facets replace the old rectangular glazing bead. Both jambs have a
// splayed, patinated return from the glass to a projecting strip of brass.
static void VeyShopReveal(const FStreetElevation& F,const FStreetLivery& C,double X,double Pitch,int Guild)
{
    constexpr double Depth[]={.175,.202,.139,.152,.205,.18};
    constexpr uint32 Lip[]={0xC49951,0x906C4F,0xAD6739,0xDFC697,0xB8884A,0x8D6948};
    const double D=Depth[Guild];
    for(int S:{-1,1})
    {
        const double Edge=X+S*(Pitch*.5-.025);
        auto Fold=[&](double A,double NearD,double B,double FarD,uint32 Paint,int Material)
        {
            const FVector U=F.V(Edge-S*A,.44,NearD),W=F.V(Edge-S*B,.44,FarD),Up(0,0,2.227);
            const FVector First=S>0?W:U,Last=S>0?U:W;
            F.P.Quad(First,Last,Last+Up,First+Up,Paint,Material);
        };
        Fold(0.,.007,.019,D,C.Enamel,4);
        Fold(.019,D,.058,D,Lip[Guild],1);
        Fold(.058,D,.119,.034,C.Enamel,4);
    }
}

// Open-backed stone sill and deep bronze soffits on the two springing jambs.
static void VeyArchSill(const FStreetElevation& F,const FStreetLivery& C,double X,double Pitch,double Radius)
{
    const double A=X-(Pitch-.131)*.5,B=X+(Pitch-.131)*.5;
    F.Plane(X,.539,B-A,.139,.197,C.Enamel,4);
    F.P.Quad(F.V(A,.609,.197),F.V(B,.609,.197),F.V(B,.609,.006),F.V(A,.609,.006),C.Stone,7);
    for(int S:{-1,1})
    {
        const double Edge=S<0?A:B;
        const double NearD=S<0?.197:.006,FarD=S<0?.006:.197;
        F.P.Quad(F.V(Edge,.469,FarD),F.V(Edge,.469,NearD),F.V(Edge,.609,NearD),F.V(Edge,.609,FarD),C.Enamel,4);
        const double Tip=X+S*(Radius+.047);
        const FVector Outer=F.V(Tip,.609,.172),Inner=F.V(X+S*(Radius-.043),.609,.088);
        const FVector First=S>0?Inner:Outer,Last=S>0?Outer:Inner,Up(0,0,1.575);
        F.P.Quad(First,Last,Last+Up,First+Up,0x956339,1);
        const FVector EdgeStone=F.V(X+S*(Radius+.111),.609,.062);
        const FVector LeftEdge=S>0?Outer:EdgeStone,RightEdge=S>0?EdgeStone:Outer;
        F.P.Quad(LeftEdge,RightEdge,RightEdge+Up,LeftEdge+Up,C.Stone,7);
    }
}

// The condenser and the street font share a service plinth. The local bay
// faces -Y, so turn the two authored meshes from -X by a positive quarter turn.
static void VeyWaterPoint(const FStreetElevation& F,const FStreetLivery& C,const FVeyShopBays& Grid,int Guild)
{
    FPen& P=F.P;
    constexpr uint32 Iron=0x202D30,Patina=0x31645C,Brass=0xC38A4B;
    const int S=Grid.ServiceSide;
    const double W=Grid.Pitch*Grid.ServiceCount;
    const double X=S*(1.471+W*.5);
    const double Size=FMath::Min(1.248,W-1.44);
    const double Vent=X-S*.477,Font=Vent+S*(.566+Size*.5);
    P.Box(X,-.01,1.352,W-.055,.082,2.692,Iron,4);
    VeyShopReveal(F,C,X,W,Guild);
    P.Box(X,-.056,.213,W-.134,.125,.407,C.Stone,7);
    P.Box(X,-.096,2.531,W-.116,.226,.145,Patina,4);
    F.Plane(X,2.523,W-.151,.027,.214,Brass,1);
    F.Plane(Vent,1.55,Size+.155,Size+.155,.061,Brass,1);
    F.Plane(Vent,1.55,Size+.117,Size+.117,.068,0x172525,4);
    // Keep the back of the relief seated inside its dark recess.
    if(!P.Made(TEXT("Ornament"),F.V(Vent,1.55-.5*Size,.123),Size,.162,Size,90.))
    {
        for(int I=0;I<10;++I)
        {
            const double A=UE_TWO_PI*I/10.;
            F.Stroke(Vent,1.55,Vent+.463*Size*FMath::Cos(A),1.55+.463*Size*FMath::Sin(A),.061,.078,Brass,1);
        }
        F.Plane(Vent,1.55,.31,.31,.089,Patina,4);
    }
    // Six sloping blades shade the condensate trough under the intake.
    for(int I=0;I<6;++I)
    {
        const double H=.478+.068*I,A=Vent-Size*.494,B=Vent+Size*.494;
        P.Quad(F.V(A,H,.163),F.V(B,H,.163),F.V(B,H+.059,.063),F.V(A,H+.059,.063),Patina,4);
    }
    for(int T:{-1,1})
    {
        const double Edge=X+T*(W*.5-.173);
        const double Inner=T==S?Font+T*.443:Vent+T*(Size*.5+.118);
        const int Ribs=FMath::FloorToInt(FMath::Abs(Edge-Inner)/.115);
        for(int I=0;I<Ribs;++I)
        {
            const double U=Edge+(Inner-Edge)*((I+.5)/Ribs);
            F.Plane(U,1.441,.048,1.917,.076,0x473B2D,1);
        }
    }

    // Avoid covering an existing post or an approach on a severely pinched lane.
    // Check the new projection beyond the block's existing 22 cm collision margin.
    for(const FObstacle& Obstacle:P.BlockData.Solid)
        for(double U:{-.39,0.,.39})for(double D:{.26,.51,.81})
            if(Obstacle.Contains(P.Map(V(Font+U,-D))))return;

    P.Box(Font,-.063,1.189,.906,.117,2.329,Patina,4);
    P.Box(Font,-.385,-.064,.771,.632,.208,Iron,7);
    for(int T:{-1,1})
    {
        // Rolled copper supply and return, each held to the board by three ferrules.
        const double U=Font+.382*T;
        auto Ring=[&](int I,double R,double H)
        {
            const double A=I*UE_TWO_PI/8.;
            return F.V(U+R*FMath::Cos(A),H,.182-R*FMath::Sin(A));
        };
        auto Tube=[&](double H,double Top,double R,uint32 Paint)
        {
            for(int I=0;I<8;++I)
                P.Quad(Ring(I,R,H),Ring(I+1,R,H),Ring(I+1,R,Top),Ring(I,R,Top),Paint,1);
        };
        Tube(.04,2.137,.044,T<0?0x924C2B:0x66917D);
        for(double H:{.083,.91,2.087})Tube(H,H+.059,.059,Brass);
    }
    P.Box(Font,-.167,2.166,.903,.184,.112,Iron,4);
    F.Plane(Font,2.166,.792,.034,.267,C.Lamp,2,.54);
    // Slotted intake, maker's number and raised seams on the removable toe plates.
    const int Serial=101+Key(FMath::RoundToInt(P.Base.X),FMath::RoundToInt(P.Base.Y),Guild)%899;
    P.Box(X,-.13,.087,W-.143,.073,.144,Iron,4);
    P.Box(X,-.142,.404,W-.13,.048,.031,Brass,1);
    F.Plane(Vent,.264,Size+.019,.207,.127,0x322D23,4);
    F.Plane(Vent,.264,Size-.004,.176,.133,Patina,4);
    for(int T:{-1,1})
    {
        const double U=Vent+T*(Size*.5-.059);
        P.Box(U,-.142,.26,.023,.025,.254,Brass,1);
        for(int J=0;J<5;++J)
        {
            const double L=Vent+T*(.184+(Size*.5-.299)*J*.25);
            F.Plane(L,.265,.027,.099,.139,Iron,4);
            F.Plane(L,.315,.027,.006,.142,Brass,1);
        }
    }
    P.Box(Vent,-.152,.262,.291,.028,.136,Brass,1);
    F.Plane(Vent,.262,.269,.114,.17,0x1D2A29,4);
    F.EnamelNumber(Serial,Vent,.262,.072,.173,0xD7C29D);
    for(int K=0;K<11;++K)
    {
        const double U=Font+.061*(K-5);
        P.Box(U,-.574,.043,.028,.153,.007,0x85705B,1);
    }
    P.Block(Font,-.385,.771,.632);
    if(!P.Made(TEXT("Font"),F.V(Font,.04,.4),.62,.53,1.58,90.))
    {
        P.Box(Font,-.327,.793,.59,.425,1.506,Patina,4);
        F.Plane(Font,.954,.41,.791,.549,Iron,4);
        F.Plane(Font,.959,.125,.737,.556,C.Lamp,2,.54);
        P.Box(Font,-.416,.487,.656,.527,.103,Brass,1);
    }
}
