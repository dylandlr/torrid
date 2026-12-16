// Ground-floor solar control in the arid wards. Fit the extension to the
// existing eave below the lettering. All joints stay above the walking lane.
static void VeySunbreak(FPen& P,const FLot& L,const FStreetLivery& C,const FVeyShopBays& Grid,int Guild)
{
    const int Kind=L.Kind,Trade=TradeOf(L);
    const bool Shop=Kind==1,Market=Kind==6,Stage=Kind==5,Inn=Kind==7;
    const bool Paper=Shop && (Trade==1 || Trade==6 || Trade==7 || Trade==8 ||
                            Trade==10 || Trade==11 || Trade>=13);
    const bool Light=(Shop && (Trade==2 || Trade==3 || Trade==14)) ||
                     (Market && (Trade==7 || Trade==10 || Trade==12)) || Stage;
    const bool Works=Kind==2;
    // Residential and account offices keep their open sky. Quieter inns
    // and dispensaries have a single reed blind instead of a paired hood.
    if(Kind==0 || Kind==3 || L.Arcade || L.Width<8.)return;
    const int Style=int((uint32(L.Seed)/113u+uint32(Trade)+uint32(Guild))%6u);
    const int First=Grid.ServiceSide?-Grid.ServiceSide:(L.Number%2?-1:1);
    const double Lip=Stage || Inn?1.49:Shop || Market?1.24:.74;
    const double Edge=FMath::Min(L.Width*.5-1.217,Works || Kind==4?4.51:6.13);
    const double Width=Edge-1.664;
    constexpr uint32 Dyes[]={0x38615B,0xAA492B,0x315666,0xAA6C39,0x803740,0x6F7044};
    const uint32 Dye=Stage?0x8D2C36:Paper?0x304B54:Dyes[Style];
    constexpr uint32 Flax=0xDDBD85,Bronze=0xBD8446,Carbon=0x24252B;
    const bool Slats=Works || Kind==4 || (Inn && Style%2==0);
    const bool Pair=(Stage || Market || (Shop && Style%2)) && !Grid.ServiceSide;
    for(int Wing=0;Wing<(Pair?2:1);++Wing)
    {
        const int Side=Wing?-First:First;
        const double Mid=Side*(Edge-Width*.5);
        const double HalfWidth=Width*.5;
        const double Reach=Lip+(Slats?.553:Stage?.821:.47+.071*Style);
        // A pinned pair of outriggers and a dark bronze wind bar.
        for(int End:{-1,1})
        {
            const double Pin=Mid+End*(HalfWidth-.031);
            P.Beam({Pin,-Lip+.041,2.802},{Pin,-Reach,2.551},.043,Bronze,1);
            P.Beam({Pin,-Lip+.042,2.991},{Pin,-Reach,2.551},.023,Carbon,1);
        }
        P.Box(Mid,-Reach,2.55,Width+.088,.051,.047,Bronze,1);
        if(Slats)
        {
            // Tilted blades screen the afternoon sun but let steam out.
            for(int Blade=0;Blade<6;++Blade)
            {
                const double T=(Blade+.5)/6.;
                const double D=Lip+(Reach-Lip)*T,H=2.824-T*.25;
                const double A=Mid-HalfWidth,B=Mid+HalfWidth;
                const uint32 Slat=Works?(Blade%2?0x995235:0x6B3931):Blade%2?Flax:C.Enamel;
                P.Quad({A,-D-.034,H-.046},{B,-D-.034,H-.046},{B,-D+.034,H+.046},{A,-D+.034,H+.046},Slat,Works?1:4);
                P.Quad({A,-D+.034,H+.046},{B,-D+.034,H+.046},{B,-D-.034,H-.046},{A,-D-.034,H-.046},Slat,Works?1:4);
            }
            continue;
        }
        // A bound edge beneath two runs of taut canvas. Paper shops fold
        // the hem in accordion pleats, produce stalls cut it in scallops.
        const int Panels=Width>3.4?12:8;
        auto Cloth=[&](int Seam,int Line)
        {
            const double U=double(Seam)/Panels;
            const double Fold=(Seam%2?.029:0.);
            const double Scallop=Market || Stage?.098*FMath::Abs(FMath::Sin(.25*Seam*UE_PI)):0.;
            const double Drop=Paper?(.051+.128*(Seam%2)):Inn?.074:.106+Scallop;
            const double Sag=.036*FMath::Sin(U*UE_PI);
            const double D=Line==0?Lip-.018:Line==1?(Lip+Reach)*.5:Reach+.024;
            const double H=Line==0?2.821:Line==1?2.634+Fold-Sag:Line==2?2.567:2.55-Drop+(Line==3?.034:0.);
            return Z(Mid+Width*(U-.5),-D-(Line>2?Fold:0.),H);
        };
        for(int Panel=0;Panel<Panels;++Panel)
        {
            const uint32 Stripe=Stage?Dye:((Panel/2+Trade)%3==0?Flax:Dye);
            for(int Line=0;Line<4;++Line)
            {
                const Z A=Cloth(Panel,Line),B=Cloth(Panel+1,Line);
                const Z D=Cloth(Panel,Line+1),E=Cloth(Panel+1,Line+1);
                const uint32 Film=Line==3?(Stripe==Flax?C.Enamel:Flax):Stripe;
                P.Quad(D,E,B,A,Film,5);
                P.Quad(A,B,E,D,Film,5);
            }
        }
        if(!Light || Wing)continue;
        // Spun paper shade on a stub at the outboard seam. The brass rim
        // and faceted diffuser sit in front of the fabric, clear of stock.
        const double X=Mid+Side*(HalfWidth-.23),Y=-Reach-.254;
        P.Beam({X,-Reach,2.55},{X,Y,2.55},.034,Bronze);
        const double Rad=Stage?.163:.124;
        auto Shell=[&](int K,int Ring)
        {
            constexpr double Profile[]={.41,.46,1.,.91,.49,.37};
            constexpr double Levels[]={2.562,2.515,2.448,2.309,2.258,2.227};
            const double A=K*UE_TWO_PI/8.,R=Rad*Profile[Ring];
            return Z(X+R*FMath::Cos(A),Y+R*FMath::Sin(A),Levels[Ring]);
        };
        for(int K=0;K<8;++K)
        {
            for(int Ring=0;Ring<5;++Ring)
            {
                const bool Cap=Ring==0 || Ring==4;
                P.Quad(Shell(K,Ring+1),Shell(K+1,Ring+1),Shell(K+1,Ring),Shell(K,Ring),
                       Cap?Bronze:Stage?0xFF7836:0xFFCC80,Cap?1:3,Cap?0.:K%2?1.36:1.07);
            }
            const Z Hub(X,Y,2.227);
            P.Quad(Shell(K+1,5),Shell(K,5),Hub,Hub,C.Lamp,3,1.17);
        }
    }
}
