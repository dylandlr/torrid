// Rear joinery leaves two aisles through to the trading rooms. Local y=0
// is the worktop centre. All dimensions are metres.
static void AshJoinery(FPen& P,FInside& Room,int Shop)
{
    constexpr uint32 Gilt=0xdba65a,Brass=0xb77c3b,Mahogany=0x532b1f,Oak=0x885136,Black=0x1d1d1d,
        Ochre=0xe6ca94,Enamel=0x134744,Ink=0x1f2b33,Lime=0x90a797;
    Room.Block(0,4.18,2.92,.32);
    const double High=Shop==1?2.87:Shop==2?3.03:2.68;
    P.Box(0,.912,High*.5,2.856,.105,High,Mahogany,4);
    // Milled rails, warm recessed lamps and split columns.
    for(double S:{-1.,1.})
    {
        P.Box(S*1.405,.787,High*.5,.148,.236,High,Shop==2?Black:Oak,4);
        P.Box(S*1.405,.663,1.45,.049,.017,2.26,Gilt,2);
        for(double H:{.18,.315,2.355,2.423})P.Box(S*1.405,.789,H,.188,.287,.051,Brass,2);
        P.Box(S*1.405,.762,.165,.207,.312,.31,Black,4);
        P.Box(S*1.405,.797,High-.19,.216,.309,.156,Mahogany,4);
        P.Beam({1.32*S,.75,2.07},{.955*S,.75,2.44},.064,Brass,2);
        P.Box(.79*S,.575,2.49,.412,.28,.108,Ink,2);
        P.Box(.79*S,.571,2.415,.318,.143,.047,0xffbf6a,2,2.6);
    }
    P.Box(0,.745,High,3.18,.58,.114,Black,4);
    P.Box(0,.732,High-.071,3.083,.554,.034,Gilt,2);
    P.Box(0,.731,High-.149,3.014,.532,.123,Shop==1?Enamel:Mahogany,4);
    P.Box(0,.698,.537,2.806,.36,1.058,Shop==1?Enamel:Black,4);
    P.Box(0,.641,1.083,2.807,.478,.074,Oak,4);
    auto Disk=[&](double X,double Y,double H,double R,double Inside,uint32 Tint,int Style)
    {
        auto Q=[&](int N,double W){double A=N*UE_TWO_PI/64.;return Z(X+FMath::Sin(A)*W,Y,H+FMath::Cos(A)*W);};
        for(int K=0;K<64;K++)P.Quad(Q(K,R),Q(K+1,R),Q(K+1,Inside),Q(K,Inside),Tint,Style);
    };
    auto Arc=[&](double X,double Y,double H,double R,double Angle)
    {
        return Z(X+R*FMath::Sin(Angle),Y,H+R*FMath::Cos(Angle));
    };
    if(Shop==1)
    {
        // Two ranks of numbered miner samples and a graduated brine column.
        for(int X=-6;X<=6;X++)for(int K=0;K<6;K++)
            P.Box(X*.203,.837,1.215+.213*K,.199,.028,.21,(X+K)%3?0x427369:0x32625c,2);
        for(int J=0;J<3;J++)for(int S:{-1,1})
        {
            double H=1.121+.404*J;
            P.Box(.817*S,.663,H,.968,.351,.034,Mahogany,4);
            P.Box(.817*S,.482,H,.976,.021,.022,Gilt,2);
            for(int K=0;K<5;K++)
            {
                if((J==0&&K==2&&S<0)||(J==1&&K==3&&S>0))continue;
                double X=S*(.457+.181*K);
                double T=.18+.019*((K*3+J+S+2)%5);
                P.Box(X,.638,H+.017+T*.5,.132,.138,T,(K+J)%2?0xae6f3e:0x295457,2);
                P.Box(X,.638,H+.037+T,.091,.095,.041,Brass,2);
                P.Box(X,.638,H+.062+T,.119,.118,.019,Black,4);
                P.Box(X,.564,H+.124,.096,.013,.084,Ochre,0);
                for(int I=0;I<=K%3;I++)P.Box(X-.024+.022*I,.554,H+.126,.009,.011,.045,Black,4);
            }
        }
        for(double S:{-1.,1.})
        {
            P.Box(.25*S,.696,1.76,.051,.056,1.308,Brass,2);
            P.Box(.216*S,.705,2.193,.019,.043,.506,Gilt,2);
        }
        P.Box(0,.594,1.544,.113,.142,.84,0x479c94,2,.42);
        for(int I=0;I<20;I++)P.Box(0,.516,1.181+.037*I,I%5?.062:.132,.022,.01,Gilt,2);
        Disk(0,.535,2.104,.203,0,Gilt,2);Disk(0,.529,2.104,.178,0,Ochre,0);
        P.Beam({0,.507,2.104},{-.09,.507,2.212},.013,Black,4);
    }
    else if(Shop==2)
    {
        // Pleated red auction curtain. Each side is drawn through one tie.
        P.Box(0.,.822,1.878,2.63,.036,1.62,0x351d22,8);
        for(double S:{-1.,1.})for(int J=0;J<40;J++)
        {
            auto Fold=[&](int I,double Z0,double Pull)
            {
                double T=I/40.;
                return Z(S*(1.338-(.773-Pull)*T),.718-.061*FMath::Cos(UE_TWO_PI*T*6)-.15*Pull,Z0);
            };
            P.Quad(Fold(J,1.12,.02),Fold(J+1,1.12,.02),Fold(J+1,1.638,.358),Fold(J,1.638,.358),0x902c26,8);
            P.Quad(Fold(J,1.638,.358),Fold(J+1,1.638,.358),Fold(J+1,2.701,-.163),Fold(J,2.701,-.163),0xa13928,8);
            if(J==0)P.Box(S*1.124,.53,1.638,.461,.043,.071,Gilt,5);
        }
        Disk(0,.754,1.91,.447,.436,Gilt,2);
        Disk(0,.753,1.91,.384,.381,Brass,2);
        for(int J=0;J<18;J++)
        {
            double A=J*UE_TWO_PI/18.;
            P.Beam(Arc(0,.747,1.91,.398,A),Arc(0,.747,1.91,J%3?.433:.471,A),.01,J==17?Black:Gilt,2);
        }
        Type(P,TEXT("XVIII"),0,0.,.74,1.949,.446,.182,Ochre,.29);
    }
    else
    {
        // One clock has its minute hand removed. The donor hangs beside it.
        for(int I=-12;I<=12;I++)P.Box(I*.106,.781,1.777,.103,.097,1.394,I%4?Ink:0x2e3e46,4);
        for(int K=-1;K<=1;K++)
        {
            double X=.803*K,H=K?1.948:1.852,R=K?.258:.398;
            Disk(X,.71,H,R+.052,0,Mahogany,4);
            Disk(X,.68,H,R+.018,0,Gilt,2);
            Disk(X,.67,H,R,0,K==-1?Enamel:Ochre,2);
            for(int J=0;J<60;J++)
            {
                double A=J*UE_TWO_PI/60.;
                P.Beam(Arc(X,.644,H,R*.937,A),Arc(X,.644,H,R*(J%5?.902:.801),A),J%5?.005:.015,K==-1?Ochre:Ink,2);
            }
            P.Beam({X,.619,H},Arc(X,.619,H,R*.61,K*1.3+.69),.026,K==-1?Ochre:Black,2);
            if(K!=1)P.Beam({X,.61,H},Arc(X,.61,H,R*.81,K-.92),.014,K==-1?Ochre:Black,2);
            Disk(X,.59,H,.025,0,Brass,2);
            if(K)
            {
                P.Box(X,.64,1.492,.018,.025,.33,Gilt,2);
                Disk(X,.607,1.34,.084,0,Gilt,2);
            }
        }
    }
}

// Display furniture made to fit the individual object and its trade.
// U grows to the viewer's left. All measurements are in metres.
static void AshFitting(FPen& P,int Trade,double U)
{
    const double Y=-1.09;
    constexpr uint32 Gold=0xd99f58,Dark=0x281e1a,Wood=0x693d29,Green=0x173c3c;
    auto Ring=[&](double Level,double Start,double End,double Rise,uint32 C,int Style=2)
    {
        for(int J=0;J<48;J++)
        {
            auto At=[&](int K,double R,double H)
            {
                double A=K*UE_TWO_PI/48.;
                return Z(U+R*FMath::Cos(A),Y+R*FMath::Sin(A),H);
            };
            P.Quad(At(J,Start,Level),At(J+1,Start,Level),At(J+1,End,Level+Rise),At(J,End,Level+Rise),C,Style);
        }
    };
    if(Trade==0)
    {
        // A fishmonger's folding trestle. Scraped slats and a red binding.
        for(double D:{-.246,.246})
        {
            for(double S:{-1.,1.})P.Beam({U+D,Y+S*.198,-.016},{U+D,Y-S*.145,.88},.052,Wood,4);
            P.Box(U+D,Y,.84,.078,.483,.061,Dark,4);
            P.Box(U+D,Y,.474,.097,.076,.051,Gold,2);
        }
        P.Box(U,Y,.465,.586,.041,.074,0x986441,4);
        for(int K=-3;K<=3;K++)
            P.Box(U,Y+.076*K,.906,.69+.005*(K%3),.072,.066,K%2?0xa0754e:0x935f3d,4);
        for(int K:{-1,1})
        {
            P.Box(U+.284*K,Y,.947,.022,.537,.017,0xb33f24,5);
            P.Box(U+.284*K,Y-.265,.909,.023,.012,.077,0x92351e,5);
            double X=U+K*.117;
            P.Box(X,Y,1.059,.014,.019,.242,Gold,2);
            P.Box(X,Y,.95,.064,.064,.023,0x92602f,2);
            P.Box(X,Y,.979,.033,.033,.04,Gold,2);
            P.Box(X,Y,1.115,.036,.035,.027,0xaa692d,2);
        }
    }
    else if(Trade==1)
    {
        // The water shop weighs even its cracked stock. A turned enamel
        // scale, concentric brass collars and a linen seat for the vessel.
        Ring(-.04,.289,.285,.142,Dark,4);
        Ring(.102,.285,.197,.072,Gold);
        Ring(.174,.197,.144,.47,Green);
        Ring(.644,.144,.167,.025,Gold);
        Ring(.669,.167,.127,.079,Green);
        Ring(.748,.127,.1,.052,Gold);
        Ring(.8,.10,.31,.071,Wood,4);
        Ring(.871,.31,.31,.051,Gold);
        Ring(.922,.31,.303,.017,0xe2ae6a);
        Ring(.939,.303,0,0,0xd3ab80,5);
        for(int K=0;K<28;K++)
        {
            double A=UE_TWO_PI*K/28.;
            auto Pt=[&](double R,double H){return Z(U+R*FMath::Cos(A),Y+R*FMath::Sin(A),H);};
            P.Beam(Pt(.198,.175),Pt(.147,.644),.009,K%7?0x35625e:Gold,2);
            P.Beam(Pt(.311,.876),Pt(.311,K%7?.894:.915),.006,Dark,4);
        }
        P.Box(U,Y-.192,.448,.168,.031,.204,Gold,2);
        P.Box(U,Y-.211,.448,.148,.013,.186,0xe6cf98,0);
        for(int K=-3;K<=3;K++)P.Box(U+.014,Y-.22,.445+.023*K,K==0?.092:.051,.004,.004,Dark,4);
        P.Beam({U-.07,Y-.226,.37},{U+.024,Y-.226,.49},.007,0x96331d,5);
    }
    else
    {
        // A wall fountain on a tile pier. Two copper supply pipes run to
        // the paving. Water can collect only inside the winged cup.
        P.Box(U,Y+.236,.629,.608,.19,1.42,0x352c2a,7);
        for(int R=0;R<8;R++)for(int K=-1;K<=1;K++)
            P.Box(U+K*.197,Y+.142,.074+.166*R,.192,.024,.161,(K+R)%3?Green:0x245458,2);
        P.Box(U,Y+.23,1.398,.692,.322,.059,0x9a6735,2);
        P.Box(U,Y+.173,.936,.644,.288,.07,0xada28a,0);
        for(double S:{-1.,1.})
        {
            P.Beam({U+S*.273,Y+.109,-.054},{U+S*.273,Y+.109,1.38},.036,0xad6439,2);
            for(double H:{.2,.665,.889,1.328})P.Box(U+S*.273,Y+.109,H,.061,.064,.048,Gold,2);
        }
        P.Beam({U,Y+.158,1.347},{U,Y-.047,1.347},.025,Gold,2);
        P.Beam({U,Y-.047,1.347},{U,Y-.047,1.293},.026,0xb47334,2);
        P.Box(U,Y-.047,1.294,.044,.044,.018,Gold,2);
    }
    P.Block(U,Y,.68,.63);
}

// Three open work stations at the shop thresholds. The salt assay is lit
// from below, the auction pear hangs in slings and the bell has a bench.
static void AshTrade(FPen& P,FInside& Room,int Shop)
{
    P.Basis(V(0.,3.36),V(1.,0.));
    const TCHAR* File=Shop==1?TEXT("Commissions/A08.study"):Shop==2?TEXT("Commissions/S10.study"):TEXT("Commissions/S07.study");
    double Floor=Shop==1?1.098:Shop==2?1.208:.931;
    if(!AshAsset(P,File,V(0.,0.),Floor))return;
    AshJoinery(P,Room,Shop);
    Room.Block(0.,3.36,1.49,.716);
    constexpr uint32 Gold=0xd49845,Ink=0x222424,Walnut=0x603524,Oak=0x8c5634,Slate=0x28413e;
    for(double S:{-1.,1.})for(double T:{-1.,1.})
    {
        P.Box(.636*S,.278*T,.428,.084,.087,.856,Walnut,4);
        P.Box(.636*S,.278*T,.066,.105,.104,.132,Gold,2);
        P.Box(.636*S,.278*T,.711,.108,.105,.047,Gold,2);
    }
    P.Box(0.,0.,.871,1.494,.717,.12,Shop==1?0xbeb09b:Oak,Shop==1?7:4);
    P.Box(0.,-.311,.705,1.377,.069,.219,Shop==2?Slate:Walnut,4);
    P.Box(0.,-.35,.687,1.106,.018,.154,Ink,2);
    Type(P,Shop==1?TEXT("SALT TEST"):Shop==2?TEXT("THE LAST LOT"):TEXT("BELL REPAIR"),0,0.,-.363,.701,.97,.105,0xf2d799,.42);
    if(Shop==1)
    {
        P.Box(0,0,1.,.33,.33,.138,Ink,4);
        P.Box(0,0,1.083,.283,.282,.03,0xf2cc9d,2,1.2);
        for(int I=0;I<8;I++)
        {
            double X=.46*(I<4?-1:1)+.083*(I%2);
            double Y=(I%4)/2*.189-.118;
            P.Box(X,Y,.981,.069,.068,.10,0x84614b+0x040305*I,2);
            P.Box(X,Y,1.041,.054,.055,.02,Gold,2);
            P.Box(X,Y-.035,.977,.043,.004,.04,0xeece9d,0);
        }
    }
    else if(Shop==2)
    {
        for(double S:{-1.,1.})
        {
            P.Box(S*.265,0.,1.24,.037,.047,.61,Gold,2);
            P.Box(S*.265,0.,.97,.138,.161,.078,Slate,2);
        }
        P.Box(0,0,1.553,.77,.053,.043,Gold,2);
        for(double D:{-.066,.066})for(double S:{-1.,1.})
            P.Beam({S*.192,0,1.55},{S*.096,D,1.198},.009,Ink,4);
        P.Box(0,0,1.194,.247,.197,.028,Gold,2);
        P.Box(0,0,.378,1.26,.52,.059,Oak,4);
        for(int I=0;I<10;I++)
        {
            double X=I*.123-.565;
            P.Box(X,.02,.55,.103,.29,.288+.03*(I%3),I%3?Slate:Walnut,4);
            P.Box(X,-.128,.618,.079,.006,.026,Gold,2);
        }
    }
    else
    {
        for(int I=0;I<5;I++)
        {
            double X=.338+.073*I;
            P.Beam({X,-.251,.948},{X-.06,.103,.948},.018,Ink,2);
            P.Beam({X,-.226,.956},{X-.012,-.117,.956},.042,Oak,4);
            P.Box(-X,.061,.976,.061,.132,.09,Gold,2);
        }
        for(int J=0;J<3;J++)P.Box(0,.02,.317+.181*J,1.24,.524,.168,Walnut,4);
    }
    Room.Lamps.Add(Z(-.39,3.02,2.295));
    P.Basis(V(0.,0.),V(1.,0.));
}
