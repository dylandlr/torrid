// A salt caravan's bearing rose refitted as the guest court lantern.
// All feet, luggage and hanging hardware remain above the blocked island.
void HotelCourt(double X,double Y,double Run,double Height,int Seed,uint32 Paint)const
{
    const double Front=Y-Run*.5;
    const double Stop=Front+FMath::Min(2.54,Run-.195);
    const double Rail=Front+.296;
    constexpr uint32 Walnut=0x46291f,Teal=0x215356,Jade=0x4b998b,Ember=0xffbe65;
    const uint32 Hide=(Seed&4)?0x934928:0x7f3426;
    // The planter is also the hotel's baggage counter. Recess an indigo
    // name plate between six fluted stiles and fit a bronze trolley rail.
    P.Box(X,Front-.022,.438,2.231,.051,.629,Walnut,4);
    P.Box(X,Front-.054,.434,2.16,.024,.55,0x1a3439,2);
    for(int S:{-1,1})
    {
        for(double Offset:{.692,.911,1.122})
        {
            const double U=X+S*Offset;
            Turn({U,Front-.084,.114},{U,Front-.084,.774},.036,.032,Gold,10,1);
            for(double H:{.13,.697})
                Turn({U,Front-.084,H},{U,Front-.084,H+.05},.051,.052,Copper,10,1);
        }
    }
    for(double H:{.131,.737})P.Box(X,Front-.072,H,2.246,.062,.038,Gold,1);
    P.Box(X,Front-.085,.43,1.279,.033,.36,Gold,1);
    P.Box(X,Front-.112,.43,1.229,.034,.312,0x512d28,4);
    Type(P,TEXT("BAGGAGE"),0,X,Front-.134,.434,1.11,.192,Porcelain,.28);
    Turn({X-1.111,Front-.154,.14},{X+1.111,Front-.154,.14},.019,.019,Gold,12,1);
    // The canopy hangs from the longitudinal ridge beam of the glazed roof.
    for(double D:{Rail,Stop})
    {
        Turn({X,D,Height-.264},{X,D,Height+.659},.029,.029,Coal,10);
        Turn({X,D,Height+.558},{X,D,Height+.656},.114,.086,Gold,12);
        Turn({X,D,Height-.263},{X,D,Height-.175},.109,.086,Copper,12);
        for(int Side:{-1,1})
            P.Beam({X,D,Height+.159},{X+Side*1.072,D,Height-.548},.033,Gold,1);
    }
    for(int Side:{-1,1})
    {
        const double U=X+Side*1.072;
        P.Beam({U,Rail,Height-.548},{U,Stop,Height-.548},.062,Walnut,4);
        P.Beam({U,Rail,Height-.548},{X,Rail,Height-.258},.053,Gold,1);
        P.Beam({U,Stop,Height-.548},{X,Stop,Height-.258},.053,Gold,1);
        for(double D:{Rail,Stop})
        {
            const double Base=Height-.548;
            Turn({U,D,Base-.373},{U,D,Base},.015,.019,Gold,8);
            Turn({U,D,Base-.443},{U,D,Base-.373},.083,.021,Copper,10);
            Turn({U,D,Base-.625},{U,D,Base-.443},.096,.074,Ember,10,3,1.32);
            Turn({U,D,Base-.696},{U,D,Base-.625},.019,.096,Gold,10);
        }
    }
    // Alternating indigo and salt-gold cloth over the porter racks. The
    // heaviest scallops fall halfway between the front and rear stretchers.
    for(int K=0;K<16;++K)
    {
        auto Cloth=[&](int I,int J)
        {
            const double T=(I-8)*.125,F=J*.25;
            return Z(X+T*1.072,FMath::Lerp(Rail,Stop,F),
                Height-.258-.29*FMath::Abs(T)-FMath::Sin(UE_PI*F)*(.091+.021*(I%2)));
        };
        const uint32 Hue=(K%4==0 || K%4==3)?Paint:K%4==1?0xc58949:0xb86437;
        for(int J=0;J<4;++J)
        {
            const Z A=Cloth(K,J),B=Cloth(K+1,J),C=Cloth(K+1,J+1),D=Cloth(K,J+1);
            P.Quad(A,B,C,D,Hue,8);
            P.Quad(D,C,B,A,Hue,8);
        }
        const Z A=Cloth(K,0),B=Cloth(K+1,0),Tip=(A+B)*.5-Z(0,.021,.127);
        P.Quad(A,B,Tip,Tip,Hue,8);
        P.Quad(B,A,Tip,Tip,Hue,8);
        P.Beam(A,Tip,.012,Gold,1);
        P.Beam(Tip,B,.012,Gold,1);
    }
    // Enamel wind card, annular gear, engraved divisions and raised vanes.
    const Z Hub(X,Rail,2.299);
    const Z Face(0,-1,0);
    auto At=[&](double A,double Radius,double D)
    {return Hub+Z(FMath::Sin(A)*Radius,-D,FMath::Cos(A)*Radius);};
    Turn(Hub-.076*Face,Hub+.019*Face,.704,.753,Copper,48,1);
    Turn(Hub+.019*Face,Hub+.044*Face,.751,.713,Gold,48,1);
    Turn(Hub+.044*Face,Hub+.049*Face,.689,.689,Teal,48,2);
    for(int K=0;K<48;++K)
    {
        const double A=UE_TWO_PI*K/48.;
        P.Beam(At(A,.667,.056),At(A,K%3?.621:.573,.056),K%3?.014:.028,Porcelain,2,.34);
        P.Beam(At(A,.539,.055),At(A+UE_TWO_PI/48.,.539,.055),.024,Gold,1);
        P.Beam(At(A,.733,.003),At(A,.789,.003),.043,Gold,1);
    }
    for(int K=0;K<8;++K)
    {
        const double A=UE_TWO_PI*K/8.;
        const Z Root=Hub+.089*Face,Tip=At(A,K%2?.365:.541,.079);
        const Z Left=At(A-.401,.174,.071),Right=At(A+.401,.174,.071);
        P.Quad(Root,Tip,Left,Left,K%2?Jade:Ember,3,K%2?.27:.85);
        P.Quad(Root,Right,Tip,Tip,K%2?Coal:Copper,1);
    }
    const double Bearing=((Seed&15)+1)*.317;
    P.Beam(At(Bearing,-.327,.141),At(Bearing,.579,.141),.034,Porcelain,2,.46);
    Turn(Hub+.107*Face,Hub+.182*Face,.139,.105,Gold,20);
    Turn(Hub+.182*Face,Hub+.211*Face,.086,.055,Ember,16,3,1.38);
    // Side pinions ride on a common axle. The front mounting bolts are
    // flush with the rim of the suspended instrument.
    for(int Side:{-1,1})
    {
        const Z Pin=Hub+Z(.926*Side,.0,-.348);
        P.Beam(Hub-.068*Face,Pin-.068*Face,.099,Walnut,1);
        P.Beam(Pin-.068*Face,{X+Side*1.072,Rail,Height-.548},.027,Gold,1);
        Turn(Pin-.073*Face,Pin+.016*Face,.176,.176,Gold,24,1);
        Turn(Pin+.016*Face,Pin+.024*Face,.139,.139,Coal,24,1);
        Turn(Pin+.024*Face,Pin+.091*Face,.063,.049,Copper,10);
        for(int I=0;I<12;++I)
        {
            const double A=I*UE_TWO_PI/12.;
            const Z Ray(FMath::Cos(A),0.,FMath::Sin(A));
            P.Beam(Pin+Ray*.16,Pin+Ray*.213,.047,Gold,1);
            if(I%2==0)P.Beam(Pin+.036*Face,Pin+.036*Face+Ray*.142,.019,Gold,1);
        }
    }
    // Split baggage shelf, leather cases, copper corner shoes and a
    // luggage chit. The central desert plant has an uninterrupted opening.
    auto Case=[&](double Offset,double Base,double W,double H,uint32 Leather)
    {
        const double U=X+Offset,D=Front+.319;
        P.Box(U,D,Base+.5*H,W,.393,H,Leather,8);
        P.Box(U,D,Base+.67*H,W+.014,.409,.024,Walnut,4);
        for(int Side:{-1,1})
        {
            P.Box(U+W*.307*Side,D,Base+.5*H,.047,.425,H+.008,Walnut,4);
            P.Box(U+W*.307*Side,D-.217,Base+.61*H,.059,.019,.064,Gold,1);
            for(double Level:{.077,.918})
                P.Box(U+Side*(W*.5-.043),D-.184,Base+Level*H,.092,.061,.048,Copper,1);
            P.Box(U+Side*.061,D-.227,Base+.425*H,.025,.059,.034,Gold,1);
        }
        P.Box(U,D-.248,Base+.425*H,.137,.024,.024,Coal,4);
        P.Box(U-.087,D-.214,Base+.783*H,.093,.012,.067,Porcelain,8);
    };
    for(int Side:{-1,1})
    {
        P.Box(X+Side*.659,Front+.32,.97,.867,.488,.061,Walnut,4);
        P.Box(X+Side*.659,Front+.084,.958,.862,.035,.028,Gold,1);
    }
    Case(-.659,1.001,.801,.318,Hide);
    Case(-.618,1.324,.57,.241,Teal);
    Case(.659,1.001,.733,.382,0x9c6131);
}

