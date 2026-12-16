// Nine bells divide one reservoir allotment. The pointer and filled witness
// dots show the same fraction as the graduated cylinders on either side.
void Allotment(double X,double Y,double H)const
{
    constexpr uint32 Iron=0x1b282d, Teal=0x226161, Edge=0xdfab64, Light=0xf9dfb4;
    auto At=[&](double Phase,double R,double D)
    {return Z(X+FMath::Cos(Phase)*R,Y-D,H+FMath::Sin(Phase)*R);};
    auto Disc=[&](double D,double Radius,double End,double Outer,uint32 C,int Segments=56,int M=1)
    {Turn({X,Y-D,H},{X,Y-End,H},Radius,Outer,C,Segments,M);};
    Disc(.166,.766,.193,.766,Iron);
    Disc(.193,.754,.21,.725,Copper);
    Disc(.21,.724,.214,.704,Edge);
    Disc(.214,.704,.216,.686,0x663c28);
    Disc(.216,.676,.218,.676,Iron,56,2);
    Disc(.218,.472,.221,.463,Gold);
    Disc(.221,.451,.223,.449,Iron,48,2);
    Disc(.223,.418,.228,.403,Copper,48);
    // The edge of the plate tucks under the rolled copper. Project once,
    // centered on the pivot, with the grain following the face tangent.
    Disc(.228,.388,.229,.388,Teal,64,1);
    {
        auto& Glaze=P.B[FPen::FiredPlate];
        const Z Middle=At(0.,0.,.231);
        const Z Radial(P.XAxis,0.);
        for(int I=0;I<96;++I)
        {
            const Z A0=At(I*UE_TWO_PI/96.,.392,.231);
            const Z A1=At((I+1)*UE_TWO_PI/96.,.392,.231);
            const int First=Glaze.Points.Num();
            P.Quad(A0,A1,Middle,Middle,Teal,FPen::FiredPlate);
            for(int J=First;J<Glaze.Points.Num();++J)
            {
                const Z D=Glaze.Points[J]*.01-P.World(Middle);
                Glaze.UV[J]=V(.5,.5)+V(D|Radial,-D.Z)/.784;
                Glaze.Tangents[J]=FProcMeshTangent(Radial,true);
            }
        }
    }
    // Rolled lips are open on the buried side. Follow the arc with a single
    // strip of oxide, including continuous normals and phase at the join.
    auto Bead=[&](double Radius,double Depth,double Wire,int Count,bool Gilt)
    {
        constexpr int Steps=5;
        auto& Metal=P.B[1];
        const double Turns=FMath::Max(1.,FMath::RoundToDouble(UE_TWO_PI*Radius/1.22));
        const Z EastAxis(P.XAxis,0.),Outward(-Left(P.XAxis),0.);
        struct FSample { Z Point,Normal,Tangent; V UV,Finish; FColor Tint; };
        auto Sample=[&](int I,int J)
        {
            const double U=double(I)/Count, A0=(I==Count?0.:U)*UE_TWO_PI;
            const double Arc=UE_PI*J/Steps;
            const double Sn=FMath::Sin(A0),Cs=FMath::Cos(A0);
            const double Rise=FMath::Sin(Arc),Slope=FMath::Cos(Arc);
            const Z Normal=Slope*(EastAxis*Cs+Z::UpVector*Sn)+Outward*Rise;
            // Retain warmth along the rubbed crown. Verdigris collects in
            // sheltered recesses with irregular patches near the lower edge.
            const double Grain=.51+.24*FMath::Sin(7.*A0+Radius*12.)+.17*FMath::Sin(17.*A0-1.2)+.13*FMath::Sin(31.*A0);
            const float Tarnish=float(FMath::Clamp((Grain-.38-.24*Rise-.09*Sn)*1.73,0.,.86))*(Gilt?.19f:1.f);
            const FLinearColor Bright=Gilt?FLinearColor(.88,.526,.185):FLinearColor(.69,.226,.073);
            FLinearColor Shade=FMath::Lerp(Bright,FLinearColor(.038,.217,.175),Tarnish);
            Shade*=float(.34+.66*Rise);
            return FSample{At(A0,Radius+Wire*Slope,Depth+Wire*Rise),Normal,
                Z::UpVector*Cs-EastAxis*Sn,V(U*Turns,Arc*Wire/1.22+.4),
                V(.19+.52*Tarnish,.87-.66*Tarnish),Shade.ToFColor(false)};
        };
        FSample Row[2][Steps+1];
        for(int I=0;I<=Count;++I)
        {
            auto& Current=Row[I%2];auto& Previous=Row[1-I%2];
            for(int J=0;J<=Steps;++J)Current[J]=Sample(I,J);
            if(!I)continue;
            for(int J=0;J<Steps;++J)
            {
                const FSample* Set[]={&Previous[J],&Current[J],&Current[J+1],&Previous[J+1]};
                const int Begin=Metal.Points.Num();
                P.Quad(Set[0]->Point,Set[1]->Point,Set[2]->Point,Set[3]->Point,Copper,1);
                for(int K=Begin;K<Metal.Points.Num();++K)
                {
                    const auto& S=*Set[K-Begin];
                    Metal.Normals[K]=S.Normal;Metal.Tangents[K]=FProcMeshTangent(S.Tangent,false);
                    Metal.Colors[K]=S.Tint;Metal.Surface[K]=S.Finish;Metal.UV[K]=S.UV;
                }
            }
        }
    };
    Bead(.673,.214,.019,96,false);
    Bead(.704,.211,.006,96,true);
    Bead(.454,.222,.007,80,true);
    Bead(.404,.227,.013,80,false);

    for(int J=0;J<36;++J)
    {
        const double A=J*UE_TWO_PI/36.;
        const bool Major=!(J%4);
        P.Beam(At(A,.646,.227),At(A,Major?.482:.594,.227),Major?.039:.017,Light,2,.36);
        if(J%2==0)
        {
            const double B=A+UE_PI/18.;
            Turn(At(B,.731,.203),At(B,.731,.224),.014,.012,Iron,7);
            Turn(At(B,.731,.225),At(B,.731,.229),.008,.008,Edge,6);
        }
        if(!Major)continue;
        P.Beam(At(A,.089,.236),At(A,.381,.236),.018,Copper,1);
        Turn(At(A,.375,.23),At(A,.375,.249),.033,.028,Gold,12);
        Turn(At(A,.375,.249),At(A,.375,.253),.022,.021,0x59362a,16,1);
    }
    // Fixed guide bed behind the piston, clear of both rotating rims.
    P.Box(X+.234,Y-.264,H-.190,.053,.035,.14,Iron,1);
    for(double Side:{-.030,.030})P.Box(X+.234+Side,Y-.288,H-.19,.008,.014,.155,Gold,1);
    Disc(.234,.036,.257,.036,Iron,24);
    Turn({X+.234,Y-.238,H},{X+.234,Y-.257,H},.016,.016,Iron,16,1);
}

// The pneumatic rain office. Routed tubes converge on a shuttered tariff
// sorter. The housing fits over the existing blocker at the head of the island.
void Sorter(double X,double End,double Span,double Height,uint32 Paint,int Seed)const
{
    constexpr uint32 Iron=0x1d3639,Edge=0xe3ad64,Glass=0xaadbd2,Oak=0x5c3523;
    const double Z0=Height-.201;
    for(int Side:{-1,1})
    {
        const double At=X+.706*Side;
        Turn({At,End+.026,.911},{At,End+.026,2.495},.097,.099,Iron,12);
        for(double H:{.946,1.043,1.814,2.31,2.406})
            Turn({At,End+.026,H},{At,End+.026,H+.05},.119,.116,Gold,12);
        // An articulated elbow has three swept sections and a pressure collar.
        for(int K=0;K<2;++K)
        {
            const double U=At+Side*.087*K,V=End+.09+K*.257;
            const double W=K?.039:.055;
            const double Top=Z0-.128*K;
            Turn({U,V,1.083},{U,V,Top-.315},W,W,K?Gold:Copper,12);
            auto Elbow=[&](int I)
            {
                double T=UE_PI*I/16.;
                return Z(U,V+.315*(1.-FMath::Cos(T)),Top-.315+.315*FMath::Sin(T));
            };
            for(int I=0;I<8;++I)Turn(Elbow(I),Elbow(I+1),W,W,K?Gold:Copper,10,1,0.,false);
            const Z Exit(X+Side*(1.712+K*.36),V+.82,Top);
            Turn(Elbow(8),Exit,W,W,K?Gold:Copper,12);
            Turn(Exit,{Exit.X,Exit.Y,Height},W,W,K?Gold:Copper,10);
            Turn({Exit.X,Exit.Y,Height-.086},{Exit.X,Exit.Y,Height},W*1.94,W*1.94,Iron,12);
            for(double H:{2.521,2.753})
                Turn({U,V,H},{U,V,H+.057},W*1.42,W*1.42,Iron,12);
            if(!K)Turn({U,V,2.578},{U,V,2.748},.067,.067,Glass,12,3,.58);
        }
        P.Box(At,End-.082,1.525,.084,.041,.84,Edge,1);
        P.Box(At,End-.107,1.536,.04,.019,.68,Glass,3,.78);
    }
    // Hood and rolling ticket counter. Leave the three letter slots readable.
    for(int Side:{-1,1})
    {
        P.Beam({X+Side*.835,End-.097,2.372},{X+Side*.424,End-.097,2.728},.077,Oak,4);
        P.Beam({X+Side*.813,End-.138,2.383},{X+Side*.415,End-.138,2.727},.024,Edge,1);
    }
    P.Box(X,End-.086,2.413,1.628,.192,.075,Oak,4);
    P.Box(X,End-.174,2.458,1.677,.045,.031,Gold,1);
    P.Box(X,End-.074,2.601,.882,.174,.302,Iron,1);
    for(int J=-2;J<=2;++J)
    {
        const double U=X+.164*J;
        P.Box(U,End-.168,2.606,.143,.034,.194,0xecd19a,2,.34);
        Type(P,FString::FromInt(((Seed&127)+J*J+13*J+37)%10),3,U,End-.193,2.607,.105,.157,Iron,0.);
    }
    for(int J=0;J<3;++J)
    {
        const double H=1.23+.293*J;
        for(int K:{-1,1})
            P.Box(X+.482*K,End-.084,H,.054,.057,.144,Gold,1);
        if(J!=1)
        {
            const double U=X+(J==0?-.172:.11);
            P.Box(U,End-.146,H-.034,.208,.058,.101,Porcelain,8);
            P.Box(U-.043,End-.181,H-.029,.047,.018,.053,Paint,8);
        }
    }
    const int Courses=FMath::Clamp(int(Span/.58),2,12);
    for(int J=0;J<Courses;++J)
    {
        const double V=End+Span*(J+.5)/Courses;
        for(int Side:{-1,1})
            P.Box(X+Side*.754,V,.434,.036,Span/Courses-.06,.606,Oak,4);
    }
    P.Box(X,End-.02,.458,1.623,.041,.655,Oak,4);
    P.Box(X,End-.049,.458,1.521,.018,.564,Iron,1);
    for(int J=-7;J<=7;++J)
        P.Box(X+.093*J,End-.078,.447,.037,.055,.443,Gold,1);
}

