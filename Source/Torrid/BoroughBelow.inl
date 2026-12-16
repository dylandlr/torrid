// Four linked walks beneath the Exchange. Included inside VeyMetro, in metres.
// +Y leads away from the return gate. The blue lamp marks a descent, amber
// marks the way back. The final cage meets the old pear shafts.
void Below(FPen& P,const FLot& L,int Depth,FInside& Room)
{
    const int Zone=FMath::Clamp(Depth,1,4);
    static constexpr double Width[]={7.2,9.6,8.,10.};
    static constexpr double Length[]={24.,24.,25.,28.};
    static constexpr double Roof[]={5.24,4.84,3.18,7.83};
    const double W=Width[Zone-1],D=Length[Zone-1],H=Roof[Zone-1];
    constexpr uint32 Iron=0x293336,Dark=0x252122,Timber=0x794A2D,Brick=0x724B39;
    constexpr uint32 Jade=0x316A63,Teal=0x58CEBA,Brass=0xCE9753,Copper=0xA55732;
    constexpr uint32 Sand=0xBA9571,Bone=0xEED3A1,Salt=0xDBDFCE,Amber=0xFFB663;
    constexpr uint32 Plum=0x643249,Blue=0x275165,Red=0x993F31;
    FRandomStream Dice(L.Seed^(Zone*147151));
    auto Pick=[&](double A,double B){return A+Dice.FRand()*(B-A);};
    Room.Spawn=V(0,1.6);Room.Yaw=90.;
    Room.Exit=V(0,.13);Room.Lift=V(4.1,D-.15);
    Room.Bounds=FBox2D(V(-W,0),V(W,D));
    auto Solid=[&](double X,double Y,double A,double B,double Tall,uint32 C,int M)
    {
        Room.Block(X,Y,A,B);
        P.Box(X,Y,Tall*.5,A,B,Tall,C,M);
    };
    // Horizontal courses of turned metal, ceramic, salt or milk glass.
    auto Round=[&](double X,double Y,double Base,double R,double Top,double Tall,uint32 C,int M,double Lit=0.,int N=10)
    {
        auto Pt=[&](int J,double Radius,double Rise)
        {
            const double T=2.*UE_DOUBLE_PI*J/N;
            return Z(X+Radius*FMath::Cos(T),Y+Radius*FMath::Sin(T),Base+Rise);
        };
        for(int J=0;J<N;++J)
        {
            P.Quad(Pt(J,R,0),Pt(J+1,R,0),Pt(J+1,Top,Tall),Pt(J,Top,Tall),C,M,Lit);
            P.Quad(Pt(J,Top,Tall),Pt(J+1,Top,Tall),Pt(0,0,Tall),Pt(0,0,Tall),C,M,Lit);
        }
    };
    auto Gas=[&](double X,double Y,double Level,uint32 C)
    {
        P.Box(X,Y,(H+Level)*.5,.029,.029,H-Level,Iron,1);
        Round(X,Y,Level-.17,.078,.174,.28,C,2,2.7);
        Round(X,Y,Level+.109,.238,.046,.143,Copper,1);
        Round(X,Y,Level-.207,.108,.108,.053,Brass,1);
        for(int T:{-1,1})for(int J:{-1,1})
            P.Beam({X+T*.061,Y+J*.061,Level-.176},{X+T*.139,Y+J*.139,Level+.136},.019,Iron,1);
        if(Room.Lamps.Num()<12)Room.Lamps.Add(Z(X,Y,Level-.22));
    };
    auto Dial=[&](double X,double Y,double Base,double R,uint32 C)
    {
        auto Rim=[&](int N,double Radius)
        {
            const double T=UE_DOUBLE_PI*N/12.;
            return Z(X+Radius*FMath::Cos(T),Y,Base+Radius*FMath::Sin(T));
        };
        for(int J=0;J<24;++J)
        {
            P.Beam(Rim(J,R),Rim(J+1,R),R*.115,C,1);
            if(J%4==0)P.Beam(Rim(J,R),Rim(J,0.),R*.068,C,1);
        }
        P.Box(X,Y,Base,R*.29,.185,R*.29,Brass,1);
    };
    auto Drum=[&](double X,double Y,double R,double Tall)
    {
        Room.Block(X,Y,R*2.16,R*2.16);
        Round(X,Y,0.,R*.92,R*1.06,Tall*.51,Timber,4);
        Round(X,Y,Tall*.51,R*1.06,R*.92,Tall*.49,Timber,4);
        for(double F:{.12,.44,.82})Round(X,Y,Tall*F,R*1.053,R*1.053,.056,Iron,1);
        Round(X+.316*R,Y,Tall,.056,.056,.038,Brass,1);
    };
    auto Gate=[&](double Y,double X,uint32 C)
    {
        for(int S:{-1,1})
        {
            const double A=X+1.35*S,B=S*W;
            Solid((A+B)*.5,Y,FMath::Abs(B-A),.29,H,C,0);
            P.Box(A,Y,1.235,.192,.423,2.47,Iron,1);
            for(double Q:{.26,1.94,2.37})P.Box(A,Y,Q,.234,.475,.106,Brass,1);
            P.Box((A+B)*.5,Y,.875,FMath::Abs(B-A),.346,.109,Zone==3?Red:Jade,1);
        }
        P.Box(X,Y,(H+2.445)*.5,2.706,.29,H-2.445,C,0);
        P.Box(X,Y,2.456,2.91,.454,.177,Iron,1);
        P.Box(X,Y,2.543,1.083,.478,.084,Teal,2,1.24);
    };
    // A deep dry foundation continues beneath the sewer's recessed channel.
    P.Box(0,D*.5,-.83,W*2+.4,D+.4,.31,Dark,6);
    if(Zone!=1)P.Box(0,D*.5,-.12,W*2,D,.24,Zone==4?0x514036:0x706755,Zone==4?6:7);
    P.Box(0,D*.5,H+.156,W*2+.4,D+.4,.31,Zone==4?0x503D34:Dark,Zone==4?6:0);
    for(int S:{-1,1})
    {
        const uint32 Wall=Zone==1?Brick:Zone==2?0x6A5143:Zone==3?0x8D8874:0x654537;
        Solid(S*(W+.123),D*.5,.246,D,H,Wall,Zone==4?6:0);
        Solid(0,S>0?D+.123:-.123,W*2+.48,.246,H,Wall,Zone==4?6:0);
    }
    for(int I=0;I<2;++I)
    {
        const double X=I?Room.Lift.X:Room.Exit.X,Y=I?D-.087:.087,S=I?-1.:1.;
        const uint32 C=I?Teal:Amber;
        P.Box(X,Y,1.297,2.59,.166,2.595,Iron,1);
        for(int T:{-1,1})
        {
            P.Box(X+1.19*T,Y+.053*S,1.31,.16,.238,2.62,Copper,1);
            P.Box(X+.554*T,Y+.073*S,1.187,1.011,.056,2.303,Jade,1);
            P.Beam({X+.253*T,Y+.18*S,1.93},{X,Y+.18*S,1.93+.275*S},.051,C,2,2.);
        }
        for(int J=-6;J<=6;++J)
            P.Box(X+J*.169,Y+.131*S,1.174,.043,.041,2.313,Iron,1);
        P.Box(X,Y+.115*S,2.424,2.334,.115,.093,C,2,1.625);
        P.Box(X-1.49,Y+.049*S,1.294,.266,.195,.511,Brass,1);
        P.Box(X-1.49,Y+.163*S,1.294,.133,.043,.159,C,2,2.6);
    }
    Gas(0,1.511,2.597,Amber);
    Gas(4.1,D-1.22,2.618,Teal);

    if(Zone==1)
    {
        Room.Label=TEXT("01    /    The dry intercept");
        Room.Find=V(-4.65,17.9);
        Room.Clue=TEXT("A collector's tally. Eighteen cups entered the drain at noon. The city has been dry for seventeen years. Someone is paying the sewer a ration.");
        // Two service walks above the last salt runnel. The iron grates are
        // flush with the paths. Both sluice partitions force a change of bank.
        for(int S:{-1,1})
        {
            P.Box(S*4.4,12,-.291,5.6,24,.582,0x6E6051,7);
            P.Box(S*1.612,12,-.298,.163,24,.587,Brick,0);
            for(double Z0:{1.043,1.512,2.03})
            {
                P.Box(S*(W-.21),12,Z0,.31,24,.287,Z0<1.5?Jade:Copper,1);
                for(int J=0;J<11;++J)
                    P.Box(S*(W-.225),.85+2.16*J,Z0,.389,.148,.394,Brass,1);
            }
            Room.Block(S*(W-.218),12,.437,24);
            Solid(S*4.4,S<0?5.17:11.32,5.61,.47,H,Brick,0);
            P.Box(S*4.4,S<0?4.896:11.043,1.49,3.67,.172,1.833,Iron,1);
            Dial(S*4.4,S<0?4.752:10.905,1.565,.767,Copper);
            for(int K=0;K<3;++K)
            {
                const double Min=K==0?3.54:K==1?8.53:16.51;
                const double Max=K==0?6.07:K==1?14.09:20.48;
                const double Mid=(Min+Max)*.5;
                if(S==1)Room.Block(0.,Mid,3.421,Max-Min);
                P.Box(S*1.669,Mid,.926,.076,Max-Min,.071,Brass,1);
                P.Box(S*1.669,Mid,.436,.049,Max-Min,.049,Iron,1);
                for(int J=0;J<=5;++J)
                    P.Box(S*1.669,Min+(Max-Min)*J/5.,.47,.076,.095,.939,Iron,1);
            }
        }
        P.Box(0,12,-.49,3.167,24,.085,0x285053,2,.14);
        for(double Y:{1.77,22.24})P.Box(0,Y,-.263,3.216,3.548,.526,0x766D55,7);
        for(double Y:{7.3,15.3})
        {
            for(int I=-10;I<=10;++I)P.Box(0,Y+.119*I,-.046,3.262,.082,.099,Iron,1);
            for(int J=-3;J<=3;++J)P.Box(.449*J,Y,-.128,.082,2.478,.11,Brass,1);
            Gas(0,Y,3.05,Teal);
        }
        // A series of ribbed brick vaults, with a brass crown course.
        auto Arch=[](double Y,int J,double Offset)
        {
            const double T=J*UE_DOUBLE_PI/24.;
            return Z((7.205-Offset)*FMath::Cos(T),Y,2.361+(2.848-Offset)*FMath::Sin(T));
        };
        for(int J=0;J<24;++J)
        {
            P.Quad(Arch(0,J,0.),Arch(D,J,0.),Arch(D,J+1,0.),Arch(0,J+1,0.),Brick,0);
            for(int K=0;K<9;++K)
            {
                double Y=.812+2.807*K;
                P.Beam(Arch(Y,J,.081),Arch(Y,J+1,.081),.192,J==12?Brass:0xA08268,7);
            }
        }
        for(int J=0;J<86;++J)
            P.Box(Pick(-1.33,1.33),Pick(3.73,20.28),-.441,Pick(.085,.576),.021,.012,0x6AA092,2,.129);
        Gas(3.92,4.27,2.842,Amber);
        Gas(-4.18,10.51,2.814,Amber);
        Gas(-3.81,15.046,2.88,Teal);
        Gas(-2.86,21.57,2.744,Amber);
        Gas(4.94,16.736,2.755,Amber);
    }
    else if(Zone==2)
    {
        Room.Label=TEXT("02    /    The nameless market");
        Room.Find=V(0.,20.58);
        Room.Clue=TEXT("A dealer's receipt, wrapped round a tin cup. Eighteen issue slips exchanged for one sack of pears. Each slip bears the same address. Nobody below has a door number.");
        Gate(5.21,-4.5,0x734C39);
        Gate(17.56,4.5,0x734C39);
        // Goods circulate around the old weigh house. The centre crossing is
        // an unbroken public lane with a line of pennants threaded overhead.
        for(int S:{-1,1})
        {
            for(int J=0;J<4;++J)Drum(S*(7.55+.783*(J%2)),1.337+1.408*(J/2),.344,.872);
            Drum(S*7.62,21.22,.527,1.24);
            Drum(S*8.21,22.67,.396,.88);
        }
        auto Stall=[&](double X,double Y,int Stock)
        {
            static constexpr uint32 Cloth[]={Plum,Jade,Red,Blue,0xB47335,0x42644B};
            uint32 Stripe=Cloth[Stock];
            Solid(X,Y,3.819,1.446,.869,Timber,4);
            P.Box(X,Y,.903,3.965,1.558,.112,Brass,1);
            for(int J=-5;J<=5;++J)
            {
                double U=X+J*.367;
                P.Box(U,Y,.427,.294,1.462,.731,Stripe,8);
                for(int S:{-1,1})
                {
                    const double B=Y+S*1.027;
                    P.Quad({U-.184,Y,3.052},{U+.184,Y,3.052},{U+.184,B,2.59},{U-.184,B,2.59},
                           J%2?Stripe:Sand,8);
                    P.Box(U,B,2.484,.367,.032,.236,J%2?Stripe:Sand,8);
                    P.Box(U,B,2.386,.373,.045,.046,Brass,1);
                }
            }
            for(int J:{-1,1})for(int S:{-1,1})
                P.Box(X+J*1.823,Y+S*.658,1.417,.086,.092,2.831,Dark,4);
            for(int J=-3;J<=3;++J)
            {
                double U=X+J*.461;
                if(Stock==0 || Stock==5)
                {
                    // Distilled water beside a row of green glass measures.
                    double Tall=Pick(.206,.501);
                    Round(U,Y,.96,.129,.108,Tall,Stripe,2,.31);
                    Round(U,Y,.96+Tall,.113,.052,.084,Stripe,2);
                    Round(U,Y,1.041+Tall,.051,.051,.091,Brass,1);
                    P.Box(U,Y-.111,1.074,.139,.033,.091,Bone,0);
                }
                else if(Stock==2 || Stock==4)
                {
                    // Brass fare blanks and bundles of unstamped vouchers.
                    for(int K=0;K<3;++K)
                    {
                        P.Box(U,Y-.021*K,.998+K*.081,.342,.553,.076,K%2?Bone:Sand,0);
                        P.Box(U,Y-.021*K,1.+K*.081,.049,.568,.085,Plum,8);
                    }
                    Round(U,Y-.439,.96,.113,.113,.05*(J+4),Brass,1);
                }
                else
                {
                    Round(U,Y,.96,.107,.194,.173,Copper,1);
                    Round(U,Y,1.133,.166,.018,.182,J%2?Salt:0xBA783C,6);
                    P.Beam({U,Y,1.231},{U+.112,Y+.149,1.434},.031,Brass,1);
                }
            }
            // A rack of emptied medicine flasks or copper weights behind
            // the counter. Working light hangs in the lane-facing valance.
            Gas(X,Y+(Y<11.?1.12:-1.12),2.196,Stock%2?Teal:Amber);
        };
        for(int J=-1;J<=1;++J)
        {
            Stall(J*6.67,7.865,J+1);
            Stall(J*6.67,14.761,J+4);
        }
        P.Box(0,11.286,.015,18.64,2.256,.03,Plum,8);
        for(int S:{-1,1})
        {
            P.Box(0,11.286+S*.946,.036,18.626,.044,.012,Bone,4);
            P.Box(0,11.286+S*.851,.035,18.626,.033,.012,Brass,1);
            for(int J=-12;J<=12;++J)
            {
                const double X=.739*J,Y=11.286+.62*S;
                P.Quad({X-.172,Y,.035},{X,Y-.12,.035},{X+.172,Y,.035},{X,Y+.12,.035},Sand,8);
            }
        }
        for(int K=0;K<3;++K)
        {
            double Y=6.27+4.849*K;
            for(int J=-12;J<12;++J)
            {
                double X=J*.8,A=3.44+.0065*X*X,B=3.44+.0065*(X+.8)*(X+.8);
                P.Beam({X,Y,A},{X+.8,Y,B},.032,Dark,4);
                Z Tip(X+.4,Y+.087,A-Pick(.31,.63));
                P.Quad({X+.08,Y,A},{X+.72,Y,B},Tip,Tip,J%2?0xBC673C:Blue,8);
            }
        }
        Solid(-4.89,21.21,2.219,1.23,1.17,Timber,4);
        P.Beam({-4.89,21.21,1.15},{-4.89,21.21,2.462},.117,Brass,1);
        P.Beam({-5.78,21.21,2.435},{-4.,21.21,2.435},.079,Brass,1);
        for(int S:{-1,1})
        {
            const double X=-4.89+S*.761;
            Round(X,21.21,1.535,.138,.299,.189,Copper,1);
            for(int T:{-1,1})P.Beam({X+.24*T,21.21,1.717},{X,21.21,2.435},.022,Brass,1);
        }
        Gas(-4.5,3.45,2.662,Amber);
        Gas(4.49,18.724,2.649,Teal);
        Gas(-5.143,20.36,2.942,Amber);
    }
    else if(Zone==3)
    {
        Room.Label=TEXT("03    /    Shelter for the unlisted");
        Room.Find=V(2.8,15.4);
        Room.Clue=TEXT("A linen roll gives eighteen names. Each name has a cup sewn beside it. The shelter steward registered the children as a drain when the Exchange refused to count people without an address.");
        Gate(5.15,4.5,0x7C7969);
        Gate(12.2,-4.5,0x7C7969);
        Gate(18.,-4.5,0x7C7969);
        for(int S:{-1,1})
        {
            P.Box(S*3.62,D*.5,H-.253,.478,D,.437,Jade,1);
            P.Box(S*3.105,D*.5,H-.319,.231,D,.185,Copper,1);
            for(int J=0;J<12;++J)
            {
                P.Box(S*3.62,1.+J*2.043,H-.278,.564,.089,.51,Brass,1);
                P.Box(S*(W-.041),1.+J*2.043,1.633,.081,1.966,3.11,J%3?0x69695C:0x848075,0);
                P.Box(S*(W-.123),1.+J*2.043,.788,.163,1.932,1.49,Blue,1);
                P.Box(S*(W-.184),1.+J*2.043,1.21,.093,1.98,.047,Brass,1);
            }
            Room.Block(S*(W-.088),D*.5,.198,D);
        }
        // The civil store has become a dormitory. Nine double bunks. Each
        // footboard has a pair of numbered copper tabs and a shoe shelf.
        auto Bunk=[&](double X,double Y,int N)
        {
            Room.Block(X,Y,2.176,1.041);
            for(int S:{-1,1})for(int J:{-1,1})
                P.Box(X+S*1.038,Y+.465*J,1.126,.067,.067,2.252,Iron,1);
            for(int J=0;J<2;++J)
            {
                double A=.398+1.243*J;
                P.Box(X,Y,A,2.111,.964,.092,Iron,1);
                P.Box(X,Y,A+.113,2.026,.908,.166,Sand,8);
                P.Box(X-.221,Y,A+.209,1.561,.924,.093,(J+N)%3?Jade:Blue,8);
                P.Box(X+.721,Y,A+.246,.511,.774,.142,Bone,8);
                P.Box(X-.742,Y,A+.26,.062,.928,.018,Salt,8);
                P.Box(X-1.041,Y,A+.351,.057,.98,.165,Iron,1);
                P.Box(X-1.084,Y,A+.351,.035,.32,.125,Brass,1);
                for(int K=0;K<5;++K)if((2*N+J+1)&(1<<K))
                    P.Box(X-1.103,Y+.047*(K-2),A+.351,.012,.021,.083,Dark,1);
            }
            P.Box(X,Y,.159,1.629,.816,.208,Timber,4);
            for(int J=0;J<4;++J)P.Box(X+1.052,Y,1.024+.245*J,.053,.881,.041,Copper,1);
        };
        for(int I=0;I<3;++I)
        {
            Bunk(-1.592+I*3.723,6.451,I);
            Bunk(-1.592+I*3.723,10.838,I+3);
            Bunk(-1.592+I*3.723,16.845,I+6);
        }
        // Evacuation roster, lost-and-found lockers and a hand wash trough.
        Solid(-1.124,4.614,5.661,.68,2.535,Blue,1);
        for(int J=-4;J<=4;++J)
        {
            const double X=-1.124+.609*J;
            P.Box(X,4.239,1.342,.573,.084,2.24,0x45605C,1);
            for(int K=0;K<4;++K)P.Box(X,4.183,2.045-.093*K,.348,.041,.039,Dark,1);
            P.Box(X+.187,4.144,1.02,.043,.162,.238,Brass,1);
            P.Box(X,4.181,1.464,.268,.049,.117,Sand,0);
        }
        Solid(.126,19.224,4.358,1.196,.88,Salt,7);
        for(int J=-1;J<=1;++J)
        {
            const double X=J*1.327;
            Round(X,19.224,.882,.472,.396,.123,Iron,1);
            P.Beam({X,18.716,.88},{X,18.716,1.461},.081,Brass,1);
            P.Beam({X,18.716,1.461},{X,19.118,1.461},.081,Brass,1);
        }
        for(int J=0;J<3;++J)
        {
            Drum(-6.281+1.201*J,23.421,.476,1.41);
            Dial(-6.281+1.201*J,22.912,.882,.276,Copper);
        }
        for(double Y:{3.25,8.538,14.325,21.673})
        {
            Gas(-4.474,Y,2.316,Teal);
            Gas(4.47,Y,2.342,Amber);
        }
        Gas(0.,8.535,2.52,Amber);
    }
    else
    {
        Room.Label=TEXT("04    /    The forgotten pear cut");
        Room.Find=V(-6.1,20.4);
        Room.Clue=TEXT("Eighteen heights scratched into a pear root. A miner pinned the children's measure here each winter. The oldest line lies under a tide stain. Once, the water came this high.");
        // A rectangular collision hull contains each irregular crystal reef.
        auto Reef=[&](double X,double Y,double A,double B,double Tall,int N)
        {
            Room.Block(X,Y,A,B);
            for(int J=0;J<N;++J)
            {
                const double R=Pick(.141,.242)*FMath::Min(A,B);
                const double T=Pick(.29,1.)*Tall;
                const double U=X+Pick(-.25,.25)*A,Q=Y+Pick(-.25,.25)*B;
                const uint32 C=J%3==0?0xBD826C:J%3==1?0xA0BEAF:Salt;
                auto Point=[&](int K,double F)
                {
                    const double Angle=K*UE_DOUBLE_PI/3.;
                    return Z(U+R*FMath::Cos(Angle),Q+R*FMath::Sin(Angle),F*T);
                };
                const Z Peak(U+.38*R,Q-.16*R,T);
                for(int K=0;K<6;++K)
                {
                    P.Quad(Point(K,0),Point(K+1,0),Point(K+1,.76),Point(K,.76),C,6,.12);
                    P.Quad(Point(K,.76),Point(K+1,.76),Peak,Peak,C,2,J%3?.32:.13);
                }
            }
        };
        // A low adit opens onto the original root forest. Rails run on to a
        // salt cart abandoned before the last ferries were commissioned.
        for(int S:{-1,1})
        {
            Solid(S*6.18,4.385,7.65,8.77,H,0x6E5342,6);
            for(int J=0;J<4;++J)
            {
                double Y=1.133+J*2.283;
                Solid(S*2.128,Y,.291,.302,3.615,Timber,4);
                P.Beam({S*2.09,Y,2.433},{S*1.083,Y,3.599},.186,Timber,4);
                P.Box(S*2.128,Y,.51,.341,.373,.22,Iron,1);
                if(S==1)P.Box(0,Y,3.592,4.702,.316,.253,Timber,4);
            }
            for(int J=0;J<7;++J)
            {
                const double Y=10.235+J*2.614;
                const double R=Pick(1.22,2.29);
                Solid(S*(W-R*.5),Y,R,2.682,Pick(5.72,7.48),0x735748,6);
                Reef(S*(W-R-.314),Y,1.332,2.013,Pick(1.471,3.421),7);
                P.Beam({S*9.64,Y,5.265},{S*6.37,Y+.38,7.57},1.873,0x5E463F,6);
            }
            P.Box(S*.536,6.524,.057,.082,13.048,.069,Iron,1);
        }
        P.Box(0,4.384,4.07,4.772,8.78,.693,0x534239,6);
        for(int J=0;J<24;++J)P.Box(0,.189+.543*J,.018,1.722,.182,.038,Timber,4);
        Solid(0,12.038,1.509,1.803,.443,Iron,1);
        for(int J=0;J<4;++J)
        {
            double R=.675+.049*J;
            P.Box(0,12.038,.563+.194*J,R*2.,R*2.+.308,.178,Timber,4);
        }
        Reef(0,12.04,1.211,1.583,1.883,12);
        for(int S:{-1,1})
        {
            P.Box(S*.536,12.038,.367,.093,1.992,.124,Brass,1);
            Dial(S*.509,11.176,.419,.351,Iron);
        }
        // The bark has gone, leaving ferryman's tally cuts in the sapwood.
        // An old shaft of pale green glass survives above the stump.
        Room.Block(0,16.991,6.24,5.532);
        Round(.11,17.,0.,2.62,1.415,1.143,0x533429,6,0.,17);
        Round(.11,17.,1.142,1.413,1.006,3.466,0x7B5135,4,0.,17);
        Round(.11,17.,4.61,.995,.964,.164,0xAF8455,4,0.,17);
        for(int J=0;J<16;++J)
        {
            const double T=J*UE_DOUBLE_PI*.125,C=FMath::Cos(T),S=FMath::Sin(T);
            const Z Joint(1.806*C,17.+1.806*S,Pick(.534,1.376));
            P.Beam({1.012*C,17.+1.012*S,Pick(1.833,4.571)},Joint,.319,Timber,4);
            P.Beam(Joint,{2.897*C,17.+2.498*S,.042},.281,0x9C6C46,4);
            P.Beam({3.613*C,17+3.613*S,H-.27},{3.12*C,17+3.12*S,Pick(5.476,7.479)},.192,Dark,4);
        }
        Round(0,17.,H-.587,2.425,2.124,.268,Jade,1,0.,24);
        Round(0,17.,H-.643,2.154,2.154,.073,Teal,2,1.53,24);
        P.Box(0,17.,H-.67,4.112,.136,.103,Iron,1);
        P.Box(0,17.,H-.68,.136,4.112,.103,Iron,1);
        for(int J=0;J<18;++J)
            P.Box(0,15.546,1.224+.063*J,Pick(.19,.57),.073,.026,Brass,1);
        Reef(4.59,21.41,2.618,2.536,2.643,16);
        Reef(-1.033,24.256,2.109,3.105,3.048,18);
        Gas(0,6.833,2.661,Amber);
        Gas(-4.595,10.963,2.781,Amber);
        Gas(4.63,12.51,3.373,Teal);
        Gas(-4.87,16.388,3.097,Teal);
        Gas(5.524,17.422,3.213,Amber);
        Gas(.047,20.951,3.451,Teal);
        Gas(-5.64,24.21,3.292,Amber);
        Gas(2.125,24.163,2.751,Amber);
        Room.Lamps.Add(Z(.1,16.9,5.174));
    }

    // A surveyor's coffer is the common visual sign for a recoverable cache.
    // Its lifted lid, brass ribs, bright seal and open papers face the approach.
    const double X=Room.Find.X,Y=Room.Find.Y;
    Solid(X,Y,1.754,1.049,.664,Zone==4?0x765440:Timber,Zone==4?6:4);
    P.Box(X,Y,.686,1.797,1.087,.087,Dark,4);
    P.Box(X,Y,.846,1.529,.927,.244,Jade,1);
    P.Box(X,Y,.979,1.568,.966,.057,Brass,1);
    P.Box(X,Y+.427,1.389,1.574,.113,.847,Timber,4);
    P.Box(X,Y+.359,1.388,1.406,.047,.681,Blue,8);
    for(int S:{-1,1})
    {
        P.Box(X+S*.661,Y,.86,.066,.953,.307,Brass,1);
        P.Box(X+S*.747,Y+.426,1.387,.063,.159,.9,Brass,1);
        P.Box(X,Y+.438,1.385+S*.418,1.523,.149,.068,Brass,1);
        P.Beam({X+S*.703,Y+.326,1.357},{X+S*.703,Y-.217,1.019},.032,Brass,1);
    }
    Dial(X,Y+.255,1.388,.238,Brass);
    P.Box(X,Y-.496,.866,.217,.061,.187,Teal,2,2.);
    P.Box(X-.126,Y-.092,1.032,.857,.483,.052,Plum,4);
    for(int S:{-1,1})
    {
        P.Box(X-.126+S*.204,Y-.092,1.083,.389,.453,.067,Bone,0,.37);
        for(int J=-3;J<=3;++J)
            P.Box(X-.126+S*.204,Y-.084+J*.043,1.121,.298,.008,.009,Dark,1);
    }
    if(Zone==1 || Zone==2)
    {
        Round(X+.476,Y-.106,1.012,.115,.149,.237,Zone==2?0x899EA2:Copper,1);
        Round(X+.476,Y-.106,1.25,.117,.117,.006,Dark,1);
        P.Box(X+.629,Y-.106,1.131,.071,.051,.129,Brass,1);
    }
    else if(Zone==3)
    {
        for(int J=0;J<4;++J)Round(X+.464,Y-.16,1.014+J*.057,.134,.134,.054,J%2?Salt:Sand,8);
    }
    else
    {
        Round(X+.473,Y-.14,1.013,.136,.159,.162,0xA28139,6);
        Round(X+.473,Y-.14,1.175,.159,.063,.189,0xBD934D,6);
        P.Beam({X+.473,Y-.14,1.348},{X+.523,Y-.136,1.477},.027,Timber,4);
    }
    Gas(X,Y-.521,2.33,Amber);
}
