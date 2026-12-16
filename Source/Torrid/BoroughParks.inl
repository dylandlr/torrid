// Shared civic planting and paving, with a separate working use at each centre.
// The municipal survey seed is a multiple of 27 on these sites. Mix it again
// before picking a plan so all gardens, colours and orientations can occur.
void Park(FPen& P,int Seed,int Tier,double Radius)
{
    if(Tier<1 || Radius<1.)return;
    const bool Near=Tier>=2;
    const V Origin=P.Base,Axis=P.XAxis;
    const double Datum=P.Alt;
    const bool Follow=P.Contour;
    constexpr double Turn=6.283185307179586;
    auto Dir=[](double A){return V(FMath::Cos(A),FMath::Sin(A));};
    const int Id=Key(Seed,79,324);
    const int Plan=Radius<13.?0:Seed==Key(-12,4,1103)?3:Id%4;
    V U=Dir(((Id/7)%131)*Turn/131.),W=Left(U);
    constexpr uint32 Iron=0x304248, Gold=0xbc8d54, Glass=0x88b8b6, Parchment=0xe0c9a2;
    const uint32 Shades[]={0x365e66,0x415c4b,0x752e34,0x356363};
    const uint32 Paint=Shades[Plan];
    const double Ring=Radius*.691;
    auto Reset=[&](){P.Basis(Origin,Axis,Datum,Follow);};
    if(Radius<5.)
    {
        if(Radius>3.6) FKerbDetail(P,Seed).Tree(0,0);
        else P.Quad({-.59,0,.166},{0,-.59,.166},{.59,0,.166},{0,.59,.166},Gold,1);
        return;
    }

    // Follow the crown of the street with a circular promenade and four
    // unbroken approaches. Keep the solid objects out of these approach axes.
    P.Basis(Origin,U,0,true);
    const int Slices=Near?64:28;
    const double Half=FMath::Min(1.49,Radius*.104);
    for(int I=0;I<Slices;++I)
    {
        V A=Dir(Turn*I/Slices),B=Dir(Turn*(I+1)/Slices);
        auto Band=[&](double R1,double R2,double H,uint32 C,int Mat)
        {
            P.Quad(Z(A*R1,H),Z(A*R2,H),Z(B*R2,H),Z(B*R1,H),C,Mat);
        };
        Band(Ring-Half,Ring+Half,.187,I%4?0x9b8a74:0xab9b85,7);
        if(Near)
        {
            Band(Ring+Half, Ring+Half+.157,.185,Iron,7);
            Band(Ring-Half-.099,Ring-Half,.185,Gold,1);
            if(Radius>13.) Band(Ring+Half+.16,Radius-.19,.167,I%9?0xaf7956:0xba8967,6);
        }
    }
    for(double S:{-1.,1.})
    {
        for(int J=0;J<2;++J)
        {
            V A=J?V(0,S):V(S,0), Lft=Left(A);
            double R0=FMath::Min(1.55,Half*1.24);
            int N=Near?FMath::CeilToInt(Radius/2.):4;
            for(int I=0;I<N;++I)
            {
                V C=A*(R0+(Radius-R0)*I/N);
                V D=A*(R0+(Radius-R0)*(I+1)/N);
                auto Strip=[&](double Side,double Width,double H,uint32 Col)
                {
                    V E=Lft*(Side-Width*.5),F=Lft*(Side+Width*.5);
                    P.Quad(Z(C+E,H),Z(D+E,H),Z(D+F,H),Z(C+F,H),Col,7);
                };
                Strip(0,2*R0,.203,I%3?0x897e70:0x998977);
                if(Near)for(double T:{-1.,1.})Strip(T*(R0-.12),.064,.21,Parchment);
            }
        }
    }
    if(Radius>=10.)
    {
        int Count=Radius>=26.?16:Radius>=15.?8:4;
        for(int I=0;I<Count;++I)
        {
            int K=Key(Seed,I,1007);
            V Normal=Dir((I+.5)*Turn/Count), Tangent(Normal.Y,-Normal.X);
            double Reach=Radius>=15.?Radius*.863:Radius-2.84;
            P.Basis(Origin+(U*Normal.X+W*Normal.Y)*Reach,U*Tangent.X+W*Tangent.Y,0,true);
            FKerbDetail Arbor(P,K);
            if(K%5>1)Arbor.Tree(0,1+(K%3),Near);
            if(Near)Arbor.Drift(-1.1,.166,.183,1.416);
            // Inward facing seats and gas lamps look across the walk.
            if(Near && Radius>18. && I%2==0)
            {
                P.Basis(Origin+(U*Normal.X+W*Normal.Y)*(Ring-Half-1.29),
                        U*Tangent.X+W*Tangent.Y,0,true);
                Arbor.Seat(0);
                if(K%3)Arbor.Signal(1.64,false,1);
            }
        }
    }

    // The plinth and basin water remain level, unlike the surrounding paths.
    P.Basis(Origin,U,Height(Origin),false);
    FKerbDetail Foundry(P,Id);
    if(Plan==0)
    {
        // A tide clock retired from service. A large vertical meridian,
        // counter-rotated ecliptic and twelve brass hour marks on its base.
        const double R=FMath::Min(2.72,Radius*.324);
        P.Block(0,0,2*R,2*R);
        P.Box(0,0,.134,2*R,2*R,.99,0x394b50,7);
        P.Box(0,0,.643,2*R+.07,2*R+.07,.109,Gold,1);
        P.Box(0,0,.841,1.89*R,1.89*R,.333,Paint,1);
        Foundry.Flare(0,0,1.007,1.198,R*.741,R*.696,0x477667);
        Foundry.Flare(0,0,1.196,1.207,R*.698,0,0x315459,0,16);
        P.Box(0,0,1.167,1.14,1.14,.383,Gold,1);
        const Z Centre(0,0,R+1.273);
        P.Beam({0,0,1.201},Centre+Z(0,0,R+.42),.168,Iron);
        Foundry.Flare(0,0,Centre.Z+R+.36,Centre.Z+R+.971,.196,0,Gold);
        P.Box(0,0,Centre.Z,.737,.737,.741,0xffbc69,2,1.8);
        for(int J=0;J<3;++J)
        {
            const int N=Near?32:12;
            Z A=J==1?Z(0,1,0):Z(1,0,0);
            Z B=J==2?Z(0,.863,.505):Z::UpVector;
            auto At=[&](double T){return Centre+(A*FMath::Cos(T)+B*FMath::Sin(T))*(R-.096*J);};
            for(int I=0;I<N;++I)
                P.Beam(At(Turn*I/N),At(Turn*(I+1)/N),J==2?.154:.104,J==1?Iron:Gold);
        }
        if(Near)for(int J=0;J<12;++J)
        {
            Z T(Dir(Turn*J/12)*R*.796,1.049);
            P.Box(T.X,T.Y,T.Z,.162,.162,.122,J%3?Gold:0xffc886,1,J%3?0.:.98);
            if(J%3==0)P.Beam(T,Centre,.058,Gold);
            // A gauge records the crest of the Last Rain in the eastern rim.
            double Rise=J==9?.583:.114+.039*(J%3);
            P.Box(T.X,T.Y,1.083+Rise*.5,.062,.062,Rise,J==9?0xffb759:0x55756c,1,J==9?1.25:0.);
        }
    }
    else if(Plan==1)
    {
        // The surviving glass ribs of the conservatory shelter kitchen plots.
        // Two unglazed central bays on each side remain open to the public.
        for(double S:{-1.,1.})
        {
            for(double T:{-1.,1.})
            {
                double X=S*3.097,Y=T*2.934;
                P.Block(X,Y,2.317,3.43);
                P.Box(X,Y,.171,2.29,3.41,1.079,0x685441,4);
                P.Box(X,Y,.74,2.35,3.46,.117,Gold,1);
                P.Box(X,Y,.81,2.172,3.303,.078,0x905c40,6);
                if(!Near)P.Box(X,Y,1.034,1.727,1.921,.373,0x8d804e,6);
                else
                {
                    FKerbDetail Plants(P,Key(Seed,int(S),int(T)));
                    for(int J=-2;J<=2;++J)for(double B:{-1.,1.})
                    {
                        double CX=X+.487*B,CY=Y+J*.609;
                        if(Plants.R.FRand()>.31f)
                        {
                            Plants.Drift(CX,CY,.853,.251);
                            continue;
                        }
                        double H=Plants.Pick(.211,.414);
                        Plants.Crown(CX,CY,.84+H*.57,.297,H,0x5a5835,
                                     T<0?0x81904f:S>0?0x777738:0x7d823e);
                        if(J%2)P.Box(CX,CY,.84+1.414*H,.098,.089,.104,S>0?0xc04726:0xf2bd46,0);
                    }
                    for(int J=-1;J<=1;++J)P.Box(X+S*1.149,Y+J*1.373,.49,.087,.116,.819,Iron,1);
                }
            }
            for(int J=-2;J<=2;++J)
            {
                double Y=J*2.326;
                if(J!=0)
                {
                    P.Box(S*4.151,Y,1.65,.121,.122,3.941,Iron,1);
                    P.Block(S*4.151,Y,.121,.122);
                }
                P.Beam({S*4.244,Y,3.54},{0,Y,5.65},.119,Paint);
                if(Near)P.Beam({S*4.151,Y,3.43},{S*2.12,Y,4.061},.063,Gold);
            }
            P.Box(S*4.151,0,3.524,.182,9.42,.164,Gold,1);
            // Gutters drain to two riveted cisterns inset into the planting
            // beds. Their pipes end above the soil, keeping both aisles clear.
            double BX=S*3.723,BY=S*4.041;
            Foundry.Flare(BX,BY,.818,2.096,.421,.417,0x497b72,0,10);
            Foundry.Flare(BX,BY,2.095,2.387,.422,.112,Gold,0,10);
            P.Beam({BX,BY,2.341},{BX,BY,3.508},.164,0x8d5d42);
            P.Beam({BX,BY,3.482},{4.16*S,BY,3.482},.171,0x8d5d42);
            if(Near)
            {
                for(int J=0;J<3;++J)
                    Foundry.Flare(BX,BY,.947+J*.496,1.011+J*.496,.438,.438,Gold,0,10);
                P.Beam({BX,BY,1.34},{BX-.794*S,BY,1.34},.096,Gold);
                P.Beam({BX-.794*S,BY,1.375},{BX-.794*S,BY,1.081},.102,0x427269);
            }
            if(Near)P.Box(S*2.104,0,4.6,.067,9.41,.078,Iron,1);
            for(int J=-2;J<=1;++J)
            {
                double Y=J*2.326;
                if((J==0 && S>0)||(J==-1 && S<0))continue;
                Z A(0,Y,5.65),B(4.186*S,Y,3.563),D(0,2.326,0);
                P.Quad(A,B,B+D,A+D,Glass,2,.064);
                P.Quad(A+D,B+D,B,A,0x6a9392,2);
            }
        }
        P.Box(0,0,5.652,.177,9.537,.151,Iron,1);
        if(Near)for(int J=-1;J<=1;++J)
        {
            P.Box(0,2.326*J,4.64,.029,.03,2.04,Gold,1);
            P.Box(0,2.326*J,3.516,.26,.292,.451,0xffcb78,2,1.56);
        }
    }
    else if(Plan==2)
    {
        // The neighbourhood cloth exchange. A slack woven roof, hanging lamps
        // and four open counters leave the two central aisles free.
        for(double S:{-1.,1.})for(double T:{-1.,1.})
        {
            P.Box(S*4.34,T*4.34,2.471,.204,.204,5.702,Iron,1);
            P.Block(S*4.34,T*4.34,.204,.204);
            double X=3.099*S,Y=2.66*T;
            P.Block(X,Y,1.47,2.459);
            P.Box(X,Y,.342,1.34,2.362,1.296,0x78533b,4);
            P.Box(X,Y,1.012,1.452,2.452,.142,Gold,1);
            for(int J=-2;J<=2;++J)
            {
                uint32 Dye[]={0x8e3935,0x245665,0xba7a38,0x785769,0x546550};
                double H=1.212+((J+3)%3)*.078;
                P.Box(X,Y+.421*J,H,1.262,.384,(H-1.073)*2,Dye[J+2],5);
                if(Near)P.Box(X,Y+.421*J,H+.008,.181,.394,(H-1.069)*2,Parchment,5);
            }
            P.Beam({4.34*S,4.34*T,5.02},{0,0,3.799},.081,Gold);
            if(Near)
            {
                P.Box(X,Y,3.941,.039,.039,1.417,Gold,1);
                P.Box(X,Y,3.193,.325,.318,.637,0xffb575,2,1.214);
            }
        }
        for(double S:{-1.,1.})P.Beam({4.34*S,-4.34,5.02},{4.34*S,4.34,5.02},.087,Gold);
        Foundry.Bell(0,0,3.819,.993);
        const int N=Near?12:6;
        auto Cloth=[&](int I,int J)
        {
            double X=2.*I/N-1.,Y=2.*J/N-1.;
            return Z(4.34*X,4.34*Y,3.84+.604*(X*X+Y*Y));
        };
        for(int I=0;I<N;++I)for(int J=0;J<N;++J)
        {
            Z A=Cloth(I,J),B=Cloth(I+1,J),C=Cloth(I+1,J+1),D=Cloth(I,J+1);
            uint32 Dye=(I/(N/6))%2?Paint:Parchment;
            P.Quad(A,B,C,D,Dye,5);
            P.Quad(D,C,B,A,Dye,5);
        }
    }
    else
    {
        // Two evaporated cisterns now expose the bed of a buried station.
        // A white salt line runs down both tracks under the pressure arches.
        for(double S:{-1.,1.})
        {
            double X=3.265*S;
            P.Block(X,0,2.72,10.63);
            P.Box(X,0,.066,2.709,10.612,.886,Iron,7);
            P.Box(X,0,.526,2.492,10.408,.067,0x9c6448,6);
            for(double T:{-1.,1.})
            {
                P.Box(X+1.282*T,0,.601,.142,10.637,.191,0x8a8c7c,7);
                P.Box(X,5.23*T,.601,2.587,.156,.193,0x8a8c7c,7);
                P.Box(X+.693*T,0,.584,.083,10.382,.089,Gold,1);
            }
            if(Near)
            {
                FKerbDetail Reeds(P,Key(Seed,int(S),776));
                for(int J=-8;J<=8;++J)
                {
                    P.Box(X,.584*J,.56,1.86,.111,.025,0x563a2e,4);
                    double CX=X+Reeds.Pick(-.511,.511);
                    if(J%4)Reeds.Tile(CX,.587*J+.133,.574,Reeds.Pick(.1,.35),.044,0xe2c9a6,6);
                    else for(int I=0;I<6;++I)
                    {
                        double A=X+S*Reeds.Pick(.811,1.122),B=.584*J+Reeds.Pick(-.26,.26);
                        P.Beam({A,B,.556},{A+Reeds.Pick(-.122,.122),B+.078,Reeds.Pick(.688,1.074)},.032,0xc79662,6);
                    }
                }
            }
        }
        for(int J=-1;J<=1;++J)
        {
            double Y=J*4.87;
            for(double S:{-1.,1.})
            {
                P.Box(4.457*S,Y,2.704,.221,.221,4.634,Paint,1);
                // Pointed arch ribs sit above the two buried service rails.
                P.Beam({4.457*S,Y,2.687},{3.896*S,Y,3.979},.227,Gold);
                P.Beam({3.896*S,Y,3.979},{2.128*S,Y,4.951},.192,Gold);
                P.Box(4.457*S,Y,4.955,.443,.391,.677,Iron,1);
                Foundry.Flare(4.457*S,Y,5.284,6.419,.198,0,0x46766d);
                if(Near)for(int K=0;K<11;++K)
                    P.Face(4.457*S,Y-.116,.792+K*.168,K%4?.084:.183,.033,K==8?0xf29641:Parchment,1,K==8?.81:0);
            }
            P.Box(0,Y,4.953,9.77,.41,.272,Iron,1);
            if(J!=0)Foundry.Bell(0,Y,4.787,1.485);
            if(Near)P.Box(0,Y,4.802,7.881,.116,.061,0xffd091,2,1.08);
        }
        for(double S:{-1.,1.})
        {
            // Paired high pressure return pipes tie all three arches together.
            P.Box(4.457*S,0,5.104,.238,10.168,.226,0x558577,1);
            if(Near)for(int K=-4;K<=4;++K)
                P.Box(4.457*S,K*1.086,5.106,.294,.089,.271,Gold,1);
        }
        P.Box(0,0,4.406,.114,.148,1.164,Gold,1);
        P.Box(0,0,3.813,1.487,.326,1.457,Gold,1);
        for(double S:{-1.,1.})
        {
            P.Box(0,S*.174,3.813,1.29,.034,1.292,Parchment,2,.38);
            if(Near)
            {
                for(int J=0;J<12;++J)
                {
                    V D=Dir(J*Turn/12.)*.529;
                    P.Box(D.X,.201*S,3.813+D.Y,.073,.031,.071,Iron,1);
                }
                P.Beam({0,.212*S,3.813},{.171,.212*S,4.219},.057,Iron);
                P.Beam({0,.212*S,3.813},{-.309,.212*S,3.723},.046,Iron);
            }
        }
    }
    Reset();
}
