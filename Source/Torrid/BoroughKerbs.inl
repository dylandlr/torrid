// Local metres. The kerb runs along X, the carriageway is at negative Y.
// Ground inlays are individual polygons so long runs follow the street grade.
static bool VeyStreets();
static bool VeyRows();
// Painted crossings go where Hall Lane is: this city has no cars to stop.
static bool KerbPlain(const FVector2D& At){static const double Far=VeyRows()?340.:120.;return VeyStreets() && (At-FVector2D(-20.,69.)).SizeSquared()<Far*Far;}
struct FKerbDetail
{
    FPen& P;
    FRandomStream R;
    uint32 Enamel, Timber, Lamp;
    const uint32 Mark;
    static constexpr uint32 Iron=0x344249, Brass=0xb18a53, Dark=0x20282e;
    FKerbDetail(FPen& Pen,int Seed) : P(Pen), R(Seed), Mark(Mix(uint32(Seed)^0xb781105bu))
    {
        static const uint32 Paint[]={0x366861,0x294552,0x8b4036,0x506649,0x675159,0x997040,0x39486b};
        Enamel=Paint[R.RandRange(0,6)];
        Timber=R.RandRange(0,1)?0x8c573d:0x714d39;
        Lamp=R.RandRange(0,3)?0xffb65d:0xffdc99;
    }
    double Pick(double A,double B) { return A+(B-A)*R.FRand(); }
    void Tile(double X,double Y,double Z,double W,double D,uint32 C,int Style=0)
    {
        W*=.5; D*=.5;
        P.Quad({X-W,Y-D,Z},{X+W,Y-D,Z},{X+W,Y+D,Z},{X-W,Y+D,Z},C,Style);
    }
    #include "BoroughFinishes.inl"
    void Street(double L,double Road,double Walk,int Rank,bool Corner)
    {
        Roadbed(L,Road,Walk,Rank,Corner);
        const double Left=-L*.5;
        const uint32 Chalk=R.RandRange(0,2)?0xb09369:0x9c8361;
        // A stone gutter with inset iron slots. Drain covers and repairs occur
        // independently of the utility or stall occupying this stretch.
        const bool Plain=KerbPlain(P.Base);
        Tile(0,-.144,.009,L-.035,.272,Plain?0x67584B:0x424d51,Plain?9:7);
        int Cuts=FMath::Max(1,FMath::RoundToInt(L/1.35));
        for(int I=0;I<Cuts;++I)
            Tile(Left+(I+.5)*L/Cuts,-.157,.013,.026,.242,Plain?0x3A322B:Dark,Plain?9:7);
        double X=Pick(-.21,.37)*L;
        Sump(X);
        const double Seam=Pick(-.12,.23)*L;
        if(R.FRand()<.78f)Drift(Left+.922,.479,.161,.93);
        if(R.FRand()<.41f)Drift(-Left-1.131,.377,.159,.761);
        Tile(Seam,.463,.163,.63,.47,0x63645d,7);
        Tile(Seam,.46,.166,.555,.395,0x454c4b,7);
        for(double S:{-1.,1.}) Tile(Seam+S*.194,.46,.169,.027,.188,Brass,7);
        for(int I=0;I<7;++I)
        {
            double U=Pick(-.46,.46)*L, V=Pick(.09,.71);
            // Torn leaves, grit and receipts, in broken clusters along the gutter.
            double A=Pick(.021,.085);
            uint32 Ink=I%3==0?0xb99963:I%3==1?0x687049:0x928364;
            P.Quad({U-A,V,.165},{U+.02,V-.4*A,.163},{U+A,V-.13*A,.168},{U,V+.53*A,.174},Ink);
        }
        if(Rank>0)
        {
            // Two pressure mains rise out of a dark rebate. The pale clips are
            // proud by less than a thumb, flush enough for cart wheels.
            Tile(0,-.536,.014,L-.02,.269,Plain?0x3A322B:Dark,Plain?9:7);
            // Roll the exposed crown into the trench. Saddles follow the
            // actual copper profile and return into the rebate at both feet.
            auto Shell=[&](double Vane,double U,double W,bool Saddle)
            {
                constexpr double Crown[][2]={{-.052,.015},{-.047,.031},{-.027,.046},{0,.051},
                                               {.027,.046},{.047,.031},{.052,.015}};
                for(int I=0;I<6;++I)
                {
                    auto Point=[&](int J,double T)
                    {
                        return FVector(T,Vane+Crown[J][0]*(Saddle?1.09:1.),Crown[J][1]+(Saddle?.004:0.));
                    };
                    const uint32 Tone=Saddle?Brass:(I<2?0x426e65:I==2?0x6b9082:I==3?0xa67854:0x764636);
                    P.Quad(Point(I,U-W),Point(I,U+W),Point(I+1,U+W),Point(I+1,U-W),Tone,1);
                }
            };
            for(double Vane:{-.602,-.471})
            {
                Shell(Vane,0.,-Left,false);
                for(int J=-2;J<=2;++J)Shell(Vane,J*L*.196,.0345,true);
            }
            for(int J=-2;J<=2;++J)
                Tile(J*L*.196,-.5365,.021,.069,.027,Brass,1);
            if(Road>5.3)
            {
                const int N=FMath::Max(2,FMath::RoundToInt(L/3.6));
                for(int J=Corner?1:0;J<N;++J)
                    Tile(Left+(J+.5)*L/N,-Road*.54,.016,L/N*.53,.128,Chalk);
            }
            if(Corner)
            {
                const int Steps=FMath::Max(4,FMath::RoundToInt((Road-.61)*2/.644));
                for(int J=0;J<Steps;++J)
                {
                    double Y=-.61-(J+.5)*(Road-.61)*2/Steps;
                    const double Wide=Pick(1.69,1.78);
                    if(!KerbPlain(P.Base))Tile(Left+1.29,Y,.026,Wide,.491,J%4?Chalk:0x70695b,7);
                }
                if(!KerbPlain(P.Base))Tile(Left+2.49,-Road*.5-.18,.022,.073,Road-.79,Brass,7);
                for(int I=0;I<6;++I)
                    Tile(Left+.635+I*.255,.227,.16,.182,.314,0xbb904b,7);
            }
        }
        // Narrow brass joints set in the nosing mark the tram survey.
        for(int J=-1;J<=1;++J) Tile(J*L*.337,.083,.164,.066,.132,Brass,7);
    }
    // Turned copper, flared bells and hexagonal gas mantles share a profile.
    void Flare(double X,double Y,double Low,double High,double R0,double R1,
               uint32 Colour,double Glow=0,int N=6)
    {
        auto Point=[&](int I,double A,double H)
        {
            double T=6.28318530718*I/N;
            return FVector(X+A*FMath::Cos(T),Y+A*FMath::Sin(T),H);
        };
        for(int I=0;I<N;++I)
            P.Quad(Point(I,R0,Low),Point(I+1,R0,Low),Point(I+1,R1,High),
                   Point(I,R1,High),Colour,Glow>0.?2:7,Glow);
    }
    void Bell(double X,double Y,double Hook,double Scale)
    {
        double H=Hook-Scale;
        P.Box(X,Y,Hook-.112*Scale,.111*Scale,.111*Scale,.231*Scale,Iron,7);
        Flare(X,Y,H+.573*Scale,H+.861*Scale,.289*Scale,.043*Scale,0x68857a);
        Flare(X,Y,H+.226*Scale,H+.573*Scale,.349*Scale,.289*Scale,Brass);
        Flare(X,Y,H+.112*Scale,H+.226*Scale,.506*Scale,.349*Scale,0xaf693e);
        Flare(X,Y,H+.331*Scale,H+.112*Scale,.018*Scale,.506*Scale,Dark);
        P.Box(X,Y,H+.122*Scale,.136*Scale,.136*Scale,.393*Scale,Iron,7);
    }
    // Turn a profile between arbitrary pivots. Clockwise winding is
    // supplied by the street batch, including the two beveled end caps.
    void Spun(Z A,Z B,double R0,double R1,uint32 C,int Style=1,double Glow=0.)
    {
        const Z D=(B-A).GetSafeNormal();
        const Z U=(D ^ (FMath::Abs(D.Z)<.93?Z::UpVector:Z::ForwardVector)).GetSafeNormal(),W=D^U;
        for(int J=0;J<20;J++)
        {
            auto Radial=[&](double A0){return U*FMath::Cos(A0)+W*FMath::Sin(A0);};
            const Z L=Radial(J*UE_PI/10.),R0v=Radial((J+1)*UE_PI/10.);
            P.Quad(A+L*R0,A+R0v*R0,B+R0v*R1,B+L*R1,C,Style,Glow);
            P.Quad(A,A+R0v*R0,A+L*R0,A+L*R0,C,Style,Glow);
            P.Quad(B,B+L*R1,B+R0v*R1,B+R0v*R1,C,Style,Glow);
        }
    }
    void CallGauge(double X,double Y,double Lift)
    {
        constexpr double Centre=2.473;
        auto Rim=[&](double D,double T,double Radius,uint32 Tint,int Style=1,double Glow=0.)
        {Spun({X,Y-D,Centre},{X,Y-D-T,Centre},Radius,Radius,Tint,Style,Glow);};
        Rim(-.11,.237,.223,Enamel,7);
        Rim(.107,.032,.231,Brass);
        Rim(.139,.012,.203,Dark,7);
        Rim(.151,.012,.166,0x986238);
        Rim(.163,.01,.149,Enamel,7);
        for(int I=-6;I<=6;I++)
        {
            const double T=I*.106;
            const Z Q(-FMath::Cos(T),0,FMath::Sin(T));
            const Z Hub(X,Y-.166,Centre);
            Brace(Hub+Q*(I%3?.16:.137),Hub+Q*.194,.009,0xf8d29a,1);
        }
        const Z Pin(X,Y-.21,Centre),Point=Pin+Z(-.545,0,Lift);
        Spun(Pin,Point,.038,.016,Brass);
        Rim(.176,.086,.079,Brass);Rim(.262,.02,.039,0xe09346,2,.77);
        Spun(Point+Z(0,.081,0),Point-Z(0,.042,0),.08,.069,Dark,7);
        Spun(Point-Z(0,.042,0),Point-Z(0,.061,0),.062,.046,Lift<0?0xff7541:0xfbc479,2,1.63);
    }
    void Signal(double X,bool Crossing,int Rank)
    {
        constexpr double Y=.34;
        const double H=Crossing?5.63:Pick(4.56,5.33);
        P.Block(X,Y,.336,.336);
        Flare(X,Y,.008,.69,.169,.114,Iron);
        Flare(X,Y,.68,.879,.136,.06,Brass);
        P.Box(X,Y,H*.5,.104,.104,H,0x41665d,7);
        P.Box(X,Y,H-.101,.185,.185,.209,Brass,7);
        Flare(X,Y,H-.017,H+.483,.142,0,0x488276);
        // Swan-neck standards carry a warm gas mantle beneath a peaked cap.
        const double Reach=Crossing && Rank>=2?1.48:1.044;
        const double Bow=((Mark>>7)%4u)==1?.514:1.343;
        auto Curve=[&](int J)
        {
            double T=J*.25;
            return FVector(X,Y-Reach*T,H-.966+.846*T+Bow*T*(1.-T));
        };
        for(int I=0;I<4;++I)Brace(Curve(I),Curve(I+1),.078,Iron);
        Brace({X,Y,H-.057},Curve(2),.052,Brass);
        Standard(X,Y,H,Reach,Rank);
        if(!Crossing) return;
        // The flood warning bell hangs from a short arm on the landward side.
        auto& Chime=P.BlockData.Bells.AddDefaulted_GetRef();
        const double Perch=3.21;
        Chime.Pivot=FTransform(Z(P.XAxis,0).Rotation(),P.World({X+.43,Y,Perch})*100.);
        if(FParse::Param(FCommandLine::Get(),TEXT("PlainBells")))
        {
            Brace({X,Y,3.631},{X+.747,Y,3.631},.107,Iron);
            Brace({X,Y,3.147},{X+.448,Y,3.616},.061,Brass);
            Bell(X+.613,Y,3.62,.722);
        }
        else
        {
            // Keep the platform level over the sloping kerb. The bronze
            // stand and perch have independent landings on one bracket.
            const double H0=Chime.Pivot.GetLocation().Z*.01;
            auto Grade=[&](double DX,double DY,double DZ)
            {
                Z A(X+DX,Y+DY,0);
                A.Z=H0-P.World(A).Z+DZ;
                return A;
            };
            auto Rail=[&](double From,double To,double Z0,double W,uint32 C)
            {Brace(Grade(From,0,Z0),Grade(To,0,Z0),W,C);};
            Rail(0.,1.05,-.359,.092,Iron);
            Rail(.04,1.056,-.308,.019,Brass);
            Spun(Grade(.28,0,-.035),Grade(.532,0,-.035),.035,.035,Iron,7);
            for(double End:{.276,.51})
            {
                Spun(Grade(End,0,-.035),Grade(End+.028,0,-.035),.045,.045,Brass);
                Spun(Grade(End+.007,0,-.035),Grade(End+.017,0,-.035),.047,.047,Enamel,7);
            }
            for(double Post:{.327,.487})
            {
                auto Pivot=[&](double H1){return Grade(Post,0,H1);};
                Spun(Pivot(-.303),Pivot(-.054),.036,.022,Enamel,7);
                Spun(Pivot(-.302),Pivot(-.26),.059,.041,Brass);
                Spun(Pivot(-.257),Pivot(-.24),.041,.043,Brass);
                Spun(Pivot(-.1),Pivot(-.052),.024,.045,Brass);
                Spun(Pivot(-.13),Pivot(-.116),.034,.034,Brass);
            }

            for(double Side:{-1.,1.})
            {
                for(double A:{.634,.795,.956})Brace(Grade(A,0,-.328),Grade(A,.195*Side,-.328),.035,Iron);
                Brace(Grade(.616,.17*Side,-.329),Grade(.986,.17*Side,-.329),.032,Brass);
                Brace(Grade(.04,0,-.769),Grade(.847,.09*Side,-.381),.034,Brass);
                Spun(Grade(.325,.034*Side,-.259),Grade(.491,.034*Side,-.094),.009,.009,Brass);
                Spun(Grade(.493,.034*Side,-.262),Grade(.326,.034*Side,-.094),.009,.009,Brass);
            }
            for(double Z0:{-.78,-.36})Flare(X,Y,Perch+Z0-.059,Perch+Z0+.059,.11,.11,Brass,0,18);
        }
        // A three-position pressure telegraph. A brass pointer reads off
        // available head, its two luminous tips visible over the dust.
        Chime.Head=R.RandRange(0,2)-1;
        double Lift=.231*Chime.Head;
        if(FParse::Param(FCommandLine::Get(),TEXT("PlainBells")))
        {
            P.Box(X,Y,2.473,.398,.267,.412,Iron,7);
            Brace({X,Y-.178,2.473},{X-.545,Y-.178,2.473+Lift},.089,Brass);
            P.Box(X-.536,Y-.178,2.473+Lift,.131,.166,.154,Lift<0?0xff7541:0xfbc479,2,1.63);
            P.Box(X,Y-.181,2.473,.117,.147,.117,0xe09346,2,.77);
        }
        else CallGauge(X,Y,Lift);
        P.Box(X,Y-.079,1.726,.261,.069,.723,Enamel,7);
        for(int J=0;J<7;++J)
            P.Face(X-.025,Y-.117,1.431+.09*J,J%3?.067:.154,.022,0xe1bd77,7);
    }
    void Umbrella(double X,double Y)
    {
        P.Box(X,Y,1.812,.054,.054,2.249,Brass,7);
        auto Rim=[&](int I)
        {
            double T=.628318531*I;
            return FVector(X+1.187*FMath::Cos(T),Y+.707*FMath::Sin(T),2.353);
        };
        FVector Tip(X,Y,2.897), Drop(0,0,.139);
        for(int I=0;I<10;++I)
        {
            FVector A=Rim(I),B=Rim(I+1);
            uint32 Canvas=I%2?0xc5ab79:Enamel;
            P.Quad(A,B,Tip,Tip,Canvas,5);
            P.Quad(B,A,Tip,Tip,Canvas,5);
            P.Quad(A-Drop,B-Drop,B,A,Canvas,5);
        }
        Flare(X,Y,2.87,3.118,.091,0,Brass);
    }
    void ArcadeSeat(double X)
    {
        // The slat ends have a rolled arris. The side casting follows a
        // continuous curve from the foot up to the back and the scroll grip.
        P.Block(X,.474,1.81,.7);
        auto Board=[&](double Y,double H,double Slope)
        {
            const Z Axis(0,FMath::Cos(Slope),FMath::Sin(Slope));
            const Z Above(0,-Axis.Z,Axis.Y);
            const Z Mid(X,Y,H);
            const V Profile[]={{-.052,-.018},{-.041,-.029},{.041,-.029},{.052,-.018},
                               {.052,.018},{.041,.029},{-.041,.029},{-.052,.018}};
            auto End=[&](int J,double S)
            {return Mid+Z(S*.901,0,0)+Axis*Profile[J].X+Above*Profile[J].Y;};
            for(int I=0;I<8;++I)
            {
                const int J=(I+1)%8;
                P.Quad(End(I,-1),End(J,-1),End(J,1),End(I,1),I%2?0xa76b45:Timber,4);
                for(double S:{-1.,1.})
                {
                    const Z Cap=Mid+Z(S*.901,0,0);
                    P.Quad(Cap,End(S>0?I:J,S),End(S>0?J:I,S),End(S>0?J:I,S),0x583426,4);
                }
            }
        };
        for(int J=0;J<4;++J)Board(.246+.119*J,.589-.012*FMath::Sin(J*1.047),.055*(J-1.5));
        for(int J=0;J<3;++J)Board(.641+.041*J,.761+.131*J,1.27);
        for(double S:{-1.,1.})
        {
            const double A=X+.688*S;
            for(double D:{-1.,1.})
            {
                const double Y=.435+D*.195;
                Flare(A,Y,.111,.203,.081,.062,Iron,0,10);
                Flare(A,Y,.203,.234,.063,.056,Brass,0,10);
                Brace({A,Y,.231},{A,Y-D*.077,.546},.072,Enamel);
            }
            Brace({A,.191,.513},{A,.664,.52},.071,Iron);
            Brace({A,.598,.48},{A,.811,1.119},.065,Enamel);
            Flare(A,.806,1.065,1.137,.056,.033,Brass,0,10);
            Flare(A,.806,1.137,1.16,.033,0.,Brass,0,10);
            Z Last(A,.385,.524);
            for(int K=0;K<=16;++K)
            {
                const double T=K/16.,Theta=UE_TWO_PI*(.51+T*.79),R0=.053+.102*T;
                const Z V0(A,.31+R0*FMath::Cos(Theta),.712+R0*FMath::Sin(Theta));
                if(K>0)Brace(Last,V0,.035,K<4?Brass:Enamel);
                Last=V0;
            }
            Brace({A,.319,.531},{A,.309,.685},.052,Iron);
            Brace(Last,{A,.722,.866},.052,Brass);
            Brace({A,.361,.647},{A,.588,.532},.038,Enamel);
            Brace({A,.306,.73},{A,.35,.83},.039,Enamel);
        }
        if(R.FRand()<.42f)
        {
            P.Box(X-.41,.398,.625,.304,.211,.021,0xd6c8a1);
            for(int J=0;J<3;++J)Tile(X-.42,.336+.026*J,.638,.206,.008,Iron);
        }
    }
    void Seat(double X)
    {
        if(!FParse::Param(FCommandLine::Get(),TEXT("BareGardens"))){ArcadeSeat(X);return;}
        // Two cast end frames and replaceable hardwood slats.
        P.Block(X,.474,1.81,.7);
        for(double S:{-1.,1.})
        {
            double U=X+S*.683;
            P.Box(U,.457,.284,.094,.401,.55,Iron,7);
            Brace({U,.617,.521},{U,.809,1.084},.064,Iron);
            P.Box(U,.248,.676,.055,.061,.25,Iron,7);
            P.Box(U,.443,.812,.065,.469,.053,Brass,7);
        }
        for(int J=0;J<4;++J) P.Box(X,.244+.119*J,.576,1.816,.108,.056,Timber,4);
        for(int J=0;J<3;++J) P.Box(X,.641+.043*J,.768+.131*J,1.789,.062,.114,Timber,4);
        if(R.FRand()<.42f)
        {
            P.Box(X-.41,.398,.616,.304,.211,.021,0xd6c8a1);
            for(int J=0;J<3;++J) Tile(X-.42,.336+.026*J,.628,.206,.008,Iron);
        }
    }
    void Cabinet(double X)
    {
        P.Block(X,.408,1.138,.554);
        P.Box(X,.41,.17,1.135,.549,.35,Iron,7);
        P.Box(X,.41,.795,1.036,.469,.947,Enamel,7);
        P.Box(X,.41,1.286,1.162,.564,.091,Iron,7);
        P.Face(X,.17,.797,.012,.912,Dark,7);
        for(double S:{-1.,1.})
        {
            for(int J=0;J<4;++J) P.Face(X+S*.25,.169,.462+J*.052,.321,.02,Dark,7);
            P.Box(X+S*.082,.154,.84,.026,.062,.14,Brass,7);
        }
        GaugePanel(X);
        P.Face(X-.25,.169,1.059,.237,.127,0xdeb568,7);
        for(int J=0;J<2;++J)
            Brace({X-.275+.054*J,.163,1.023},{X-.222+.054*J,.163,1.097},.014,Dark);
    }
    void Crown(double X,double Y,double Z,double A,double H,uint32 Shade,uint32 Leaf)
    {
        // Three uneven rings preserve an irregular outer silhouette at street height.
        FVector Ring[3][6];
        const double Twist=Pick(0.,3.);
        for(int I=0;I<6;++I)
        {
            for(int J=0;J<3;++J)
            {
                double T=Twist+I*1.04719755+Pick(-.16,.16);
                double W=A*(J==1?1.:.68)*Pick(.78,1.18);
                Ring[J][I]=FVector(X+W*FMath::Cos(T),Y+.76*W*FMath::Sin(T),
                                    Z+H*((J-1)*.563+Pick(-.14,.14)));
            }
        }
        for(int I=0;I<6;++I)
        {
            int K=(I+1)%6;
            for(int J=0;J<2;++J)
                P.Quad(Ring[J][I],Ring[J][K],Ring[J+1][K],Ring[J+1][I],J==0?Shade:Leaf,6);
            if(I%2==0)
            {
                P.Quad({X,Y,Z+.948*H},Ring[2][I],Ring[2][K],Ring[2][(I+2)%6],Leaf,6);
                P.Quad({X,Y,Z-.812*H},Ring[0][(I+2)%6],Ring[0][K],Ring[0][I],Shade,6);
            }
        }
    }
    // Wind-scoured tails of clinker, with salt crusts left by the last seep.
    void Drift(double X,double Y,double Ground,double Size)
    {
        for(int J=0;J<8;++J)
        {
            double Scale=Size*(J==0?1.:Pick(.091,.364));
            double A=X+(J==0?0.:Pick(-.66,1.031)*Size);
            double B=Y+(J==0?0.:Pick(-.227,.221)*Size);
            uint32 Hue=J%3?J%2?0xb4724f:0xa65535:0xd8c49f;
            FVector L(A-Scale*.656,B,Ground), T(A+Scale*.981,B+.051*Scale,Ground);
            FVector C(A-.197*Scale,B-.20*Scale,Ground),D(A-.33*Scale,B+.22*Scale,Ground);
            FVector Peak(A-.26*Scale,B,Ground+Scale*(J?.178:.079));
            P.Quad(L,C,Peak,Peak,Hue,6);
            P.Quad(C,T,Peak,Peak,J?Hue:0xaf6744,6);
            P.Quad(T,D,Peak,Peak,J?Hue:0xc17b4e,6);
            P.Quad(D,L,Peak,Peak,Hue,6);
        }
    }
    void Fronds(FVector Root,double Size,bool Palm,int Count)
    {
        double Twist=Pick(0.,6.2);
        for(int J=0;J<Count;++J)
        {
            double T=Twist+2.39996*J;
            FVector Out(FMath::Cos(T),FMath::Sin(T),0),Up(0,0,1);
            FVector Edge(-Out.Y,Out.X,0);
            double Radius=Size*Pick(.544,1.038), H=Size*Pick(.379,.852);
            FVector Bend=Root+Out*(Radius*.42)+Up*H;
            FVector Tip=Root+Out*Radius+Up*(Palm?H-Size*Pick(.24,1.157):H*Pick(.77,1.83));
            FVector W=Edge*(Radius*Pick(.074,.144));
            uint32 Hue=J%4==0?0xb58a49:J%3==0?0x9b995f:Palm?0x736e43:0x707955;
            P.Quad(Root,Bend-W,Tip,Bend+W,Hue,6);
            P.Quad(Bend+W,Tip,Bend-W,Root,J%3?0x685c3e:0x81804e,6);
        }
    }
    void Tree(double X,int Rank,bool Near=true)
    {
        const double Y=.574;
        int Kind=R.RandRange(0,6);
        const double H=Pick(3.14,4.751)+Rank*.464+(Kind==1?1.53:0.);
        const double Lean=Pick(-.753,.754);
        P.Block(X,Y,1.43,.951);
        P.Box(X,Y,.181,1.442,.963,.343,0x955939,7);
        if(Near)
        {
            Tile(X,Y,.361,1.303,.866,0xb6845a,6);
            Drift(X-.079,Y,.364,.559);
            Drift(X-.35,1.228,.159,.604);
        }
        FVector Root(X,Y,.349);
        if(Kind>=4)
        {
            Fronds(Root,.54,false,Near?19:7);
            if(Near)
            {
                Fronds(Root+FVector(.428,.174,0),.294,false,9);
                Brace(Root,Root+FVector(.137,0,1.616),.042,0x9a703f,4);
                for(int J=0;J<5;++J)
                    Brace(Root+FVector(.106,0,1.249+.068*J),
                           Root+FVector(.124+.101*(J%2?1:-1),0,1.361+.066*J),.071,0xbc5f31,6);
            }
            return;
        }
        FVector Elbow(X+Lean*.202,Y,H*.552),Top(X+Lean,Y,H);
        Brace(Root,Elbow,.181,0x674231,4);
        Brace(Elbow,Top,.126,0x895938,4);
        if(Kind==1)
        {
            Fronds(Top,1.861,true,Near?21:9);
            if(Near)for(int J=0;J<7;++J)
            {
                FVector Collar=Elbow+(Top-Elbow)*(.381+J*.091);
                P.Box(Collar.X,Collar.Y,Collar.Z,.184,.184,.063,0xa2764d,4);
            }
            return;
        }
        // A bare salt thorn or a forked candle tree, its buds at the tips.
        for(int J=0;J<4;++J)
        {
            double T=2.4*J+Lean;
            FVector Base=Elbow+(Top-Elbow)*(.08+.154*J);
            FVector Fork=Base+FVector(1.033*FMath::Cos(T),.556*FMath::Sin(T),.398);
            FVector End=Fork+FVector(.313*FMath::Cos(T),.159*FMath::Sin(T),.795);
            Brace(Base,Fork,.103,0x724833,4);
            Brace(Fork,End,.076,0x704832,4);
            if(Kind==0)
            {
                if(Near)Brace(Fork,End+FVector(.473,-.137,-.399),.037,0x795036,4);
            }
            else Fronds(End,.501,false,Near?8:3);
        }
        if(Kind) Fronds(Top,.731,false,Near?10:4);
    }
    void Wheel(double X,double Y)
    {
        // Open iron hoop, brass nave and opposing spokes on a vendor's handcart.
        FVector Outer[10], Inner[10];
        for(int I=0;I<10;++I)
        {
            double T=I*.62831853+.31415927;
            FVector D(FMath::Cos(T),0,FMath::Sin(T));
            Outer[I]=FVector(X,Y,.481)+D*.362;
            Inner[I]=FVector(X,Y,.481)+D*.315;
        }
        for(int I=0;I<10;++I)
        {
            int K=(I+1)%10;
            FVector D(0,.054,0);
            P.Quad(Outer[I],Outer[K],Inner[K],Inner[I],Iron,7);
            P.Quad(Outer[I],Outer[I]+D,Outer[K]+D,Outer[K],Dark,7);
            P.Quad(Inner[I]+D,Inner[K]+D,Outer[K]+D,Outer[I]+D,Iron,7);
            if(I%2==0) Brace(Inner[I]+D*.5,Inner[(I+5)%10]+D*.5,.027,Timber,4);
        }
        P.Box(X,Y+.027,.481,.118,.138,.118,Brass,7);
    }
    void Handcart(double X)
    {
        P.Block(X,.613,2.927,1.113);
        const double U=X-.346;
        const bool Covered=R.FRand()<.81f;
        if(Covered)Umbrella(U,.619);
        P.Box(U,.618,.592,1.994,.869,.143,Timber,4);
        P.Box(U,.618,.48,.104,1.081,.093,Iron,7);
        for(double S:{-1.,1.})
        {
            Wheel(U,.586+.486*S);
            P.Box(U,.618+.403*S,.861,1.968,.061,.406,Enamel,4);
            P.Box(U+.967*S,.618,.861,.058,.761,.406,Timber,4);
            Brace({U+.791,.618+S*.296,.555},{X+1.426,.618+S*.296,.906},.058,Timber,4);
        }
        P.Box(U+.791,.618,.314,.069,.326,.451,Iron,7);
        P.Box(U,.618,.872,1.876,.729,.286,0x674732,4);
        for(int J=0;J<3;++J)
        {
            double W=U+.604*(J-1), H=Pick(.147,.372);
            Stock(W,H,J);
        }
        Counter(U,Covered);
    }
    void Kiosk(double X)
    {
        // The rain office issues water chits under a peaked copper hood.
        P.Block(X,.547,1.181,.821);
        P.Box(X,.542,.194,1.162,.802,.362,Iron,7);
        P.Box(X,.542,.754,1.024,.683,.804,Enamel,7);
        P.Box(X,.524,1.168,1.174,.817,.083,Timber,4);
        for(double S:{-1.,1.}) P.Box(X+.466*S,.767,1.748,.063,.064,1.159,Brass,7);
        P.Box(X,.481,2.31,1.383,.934,.145,0x456f62,7);
        for(double S:{-1.,1.})
        {
            FVector A(X+.684*S,.014,2.382),B(X,.014,2.968),Span(0,.938,0);
            P.Quad(A,B,B+Span,A+Span,0x416b60,7);
            P.Quad(A+Span,B+Span,B,A,0x416b60,7);
            Brace(A,B,.068,Brass);
            Brace(A+Span,B+Span,.068,Brass);
        }
        Brace({X,-.026,2.969},{X,.987,2.969},.076,Iron);
        P.Quad({X-.682,.022,2.381},{X+.682,.022,2.381},
               {X,.022,2.966},{X,.022,2.966},Enamel,7);
        P.Quad({X-.116,.018,2.545},{X,.018,2.419},
               {X+.116,.018,2.545},{X,.018,2.785},Lamp,2,.81);
        Flare(X,.017,2.968,3.286,.085,0,Brass);
        P.Box(X,.164,2.232,.931,.054,.061,Lamp,2,1.32);
        P.Box(X,.714,1.77,.862,.061,.92,Dark,7);
        for(double S:{-1.,1.})
        {
            P.Face(X+.207*S,.678,1.778,.369,.684,S>0?0xb3935a:0xd8c8a3);
            for(int J=0;J<6;++J)
                P.Face(X+.207*S,.672,1.99-.089*J,Pick(.14,.291),J==0?.042:.017,Enamel);
        }
        P.Box(X-.201,.404,1.302,.32,.263,.186,Iron,7);
        P.Face(X-.201,.265,1.305,.204,.041,0x151e25,7);
        IssueDesk(X);
        // A short line of worn brass shoe marks, then a second issue slot
        // beneath the desk and an unmarked chit wedged in the wrong place.
        for(int I=0;I<3;++I)for(double S:{-1.,1.})
            Tile(X+.918+I*.617+S*.036,.456+S*.12,.176,.184,.088,0xb79868,7);
        if(R.FRand()<.56f)
        {
            P.Face(X+.292,.194,.588,.246,.047,Dark,7);
            P.Box(X+.291,.157,.581,.119,.091,.017,0xdebd88);
            P.Box(X+.394,.438,1.219,.126,.082,.021,Brass,7);
        }
    }
};

void Kerb(FPen& P,double Length,double Road,double Walk,int Seed,int Rank,bool Corner)
{
    FKerbDetail D(P,Seed);
    D.Street(Length,Road,Walk,Rank,Corner);
    // The landward 1.25 m stays open, including the pawn collision margin.
    if(Walk<1.99) return;
    bool Crossing=Corner && Rank>0;
    bool Post=Crossing || D.R.FRand()<.402f;
    // The Kettle Mile rows set their doors after the posts were planned. A post gives way to a door.
    const V Foot=P.Map(V(-Length*.5+(Crossing?2.45:1.018),.34));
    for(const auto& L:P.BlockData.Lots)
        if(L.Row && (RowStep(L)-Foot).SizeSquared()<.81)Post=false;
    if(Post) D.Signal(-Length*.5+(Crossing?2.45:1.018),Crossing,Rank);
    const double X=D.Pick(Post?.035:-.19,.132)*Length;
    const double Lot=D.R.FRand();
    if(Walk>=2.53 && Lot<(Rank>=2?.30:.221)) D.Tree(X,Rank);
    else if(Walk>=2.67 && Lot<.394) D.Handcart(X);
    else if(Walk>=2.46 && Lot<.529) D.Kiosk(X);
    else if(Walk>=2.32 && Lot<.751) D.Seat(X);
    else if(Walk>=2.17 && Lot<.907) D.Cabinet(X);
    if(Crossing && Walk>2.23 && Lot>.31 && D.R.FRand()<.71f)
    {
        double A=-Length*.5+2.45,B=Length*.419;
        P.Block(B,.34,.242,.242);
        P.Box(B,.34,2.46,.093,.093,4.941,FKerbDetail::Iron,7);
        D.Flare(B,.34,.01,.688,.122,.069,FKerbDetail::Brass);
        D.Flare(B,.34,4.88,5.21,.112,0,0x527b71);
        auto At=[&](int I)
        {
            double T=.16666666667*I;
            return FVector(A+(B-A)*T,.34,4.871-1.94*T*(1.-T));
        };
        D.Brace({A,.34,4.939},{B,.34,4.939},.047,FKerbDetail::Brass);
        for(int J=0;J<6;++J)
        {
            D.Brace(At(J),At(J+1),.028,FKerbDetail::Iron);
            if(J%2)D.Brace(At(J),{At(J).X,.34,4.939},.018,FKerbDetail::Iron);
        }
        for(int J=2;J<=4;++J)
        {
            FVector M=At(J);
            D.Flare(M.X,M.Y,M.Z-.139,M.Z,.13,.025,FKerbDetail::Brass);
            D.Flare(M.X,M.Y,M.Z-.387,M.Z-.134,.064,.107,D.Lamp,1.25);
        }
    }
    else if(Walk>=2.1 && D.R.FRand()<.38f)
    {
        // Capped water take-off with a stop valve and contrasting service collar.
        double U=Length*.419;
        P.Block(U,.38,.464,.339);
        P.Box(U,.38,.188,.284,.312,.39,FKerbDetail::Iron,7);
        P.Box(U,.38,.568,.193,.193,.493,D.Enamel,7);
        P.Box(U,.38,.636,.467,.113,.123,FKerbDetail::Brass,7);
        P.Box(U,.38,.789,.242,.242,.078,FKerbDetail::Iron,7);
        P.Box(U,.38,.861,.071,.071,.123,FKerbDetail::Brass,7);
        P.Box(U,.38,.927,.211,.056,.04,0x9d3e2b,7);
    }
}
