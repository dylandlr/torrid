// Meter bridges occupy the narrow cuts between survey blocks. Each carries a
// shared two-sided brass sign, but its freight and hydraulic fittings vary.
static FString LaneName(int Id)
{
    const TCHAR* Who[]={TEXT("Hessa"),TEXT("Pip"),TEXT("Linn"),TEXT("Keeper"),TEXT("Heron"),TEXT("Tallow"),TEXT("Bell"),TEXT("Lost Fare"),TEXT("Odo"),TEXT("Quince"),TEXT("Jasper"),TEXT("Milk"),TEXT("Warrant"),TEXT("Pilots"),TEXT("Pollen"),TEXT("Splint"),TEXT("Returned"),TEXT("Dyewater"),TEXT("Ash"),TEXT("Penny"),TEXT("Glass"),TEXT("Counterfoil"),TEXT("Dry Ferry"),TEXT("Sable"),TEXT("Iri"),TEXT("Overtime"),TEXT("Clerk"),TEXT("Gull"),TEXT("Last Cup"),TEXT("Freight"),TEXT("Key"),TEXT("Reed")};
    const TCHAR* What[]={TEXT("Lane"),TEXT("Cut"),TEXT("Steps"),TEXT("Passage"),TEXT("Walk"),TEXT("Row"),TEXT("Mews"),TEXT("Arch"),TEXT("Gates"),TEXT("Hill"),TEXT("Turn"),TEXT("Alley"),TEXT("Court"),TEXT("Yard"),TEXT("Stairs"),TEXT("Way")};
    return FString(Who[Id%32])+TEXT(" ")+What[(Id/32)%16];
}
static void WaterGate(FPen& P,double Road,int Id,int Tier)
{
    double W=Road+.32,H=5.73+(Id%6)*.316;
    int TypeId=(Id/143)%6;
    const uint32 C[]={0x1e4944,0x762c25,0x346270,0x753426,0x2c3342,0x596741};
    const uint32 Verdigris=C[TypeId],Bronze=0xa35c34,Gold=0xd5a052,Dark=0x262632,Light=0xffd39c;
    // Footing on the near pavement. Reverse loads are cantilevered so
    // services on the opposite bank remain unobstructed.
    for(int S:{-1,1})
    {
        P.Box(.48*S,.35,H*.5,.17,.2,H,Dark,1);
        P.Box(.48*S,.35,1,.25,.26,1.96,Bronze,1);
        P.Box(.48*S,.35,1.87,.31,.32,.097,Gold,1);
        P.Beam({S*.48,.35,H-1.76},{S*.48,-W*.66,H},.14,Bronze,1);
        P.Box(S*.48,-W+.3,H,.19,W*2,.29,Verdigris,1);
    }
    P.Block(0,.35,1.2,.29);
    P.Box(0,-Road,H+.139,1.26,2*W,.205,Bronze,1);
    P.Box(0,-Road,H+.256,1.3,2*W,.063,Gold,1);
    if(Tier<2)return;
    for(int J=0;J<10;J++)
    {
        double Y=-.2-(W*2-.48)*J/9.;
        P.Box(0,Y,H-.127,1.23,.127,.095,Gold,1);
        if(TypeId==0 || TypeId==3)
        {
            P.Box(0,Y,H+.76,1.46,.07,1.23,Bronze,1);
            P.Box(0,Y,H+1.39,1.56,.087,.12,Gold,1);
            P.Beam({-.76,Y,H+1.43},{0,Y,H+1.89},.094,Verdigris);
            P.Beam({.76,Y,H+1.43},{0,Y,H+1.89},.094,Verdigris);
        }
    }
    if(TypeId==0 || TypeId==3)
    {
        P.Box(0,-Road,H+.803,1.21,W*1.94,1.05,TypeId==0?0xd99a56:0x66a195,2,.48);
        for(int S:{-1,1})
            P.Quad({0,-Road-S*W,H+1.89},{S*.85,-Road-S*W,H+1.43},{S*.85,-Road+S*W,H+1.43},{0,-Road+S*W,H+1.89},Verdigris,1);
    }
    else if(TypeId==1 || TypeId==5)
    {
        for(int K=-1;K<=1;K++)
        {
            double X=.341*K;
            P.Beam({X,-W*2,H+.54},{X,.4,H+.54},.284,K?Bronze:Dark,1);
            for(int J=0;J<5;J++)P.Box(X,-Road+(J-2)*W*.441,H+.54,.322,.129,.322,Gold,1);
        }
        for(int J=0;J<13;J++)
        {
            double T=J*UE_TWO_PI/13.;
            double Q=(J+1)*UE_TWO_PI/13.;
            auto Spoke=[&](double A){return Z(.07,-Road+.849*FMath::Cos(A),H+1.49+.849*FMath::Sin(A));};
            P.Beam(Spoke(T),Spoke(Q),.093,Bronze);
            P.Beam(Spoke(T),{.07,-Road,H+1.49},.041,Gold);
            P.Box(.07,Spoke(T).Y,Spoke(T).Z,.28,.18,.163,Bronze,1);
        }
    }
    else
    {
        for(int K=0;K<6;K++)
        {
            const double U=-W*2+(.53+K)*W/3.;
            const double Lift=H+.58+.26*FMath::Sin(K*1.88);
            P.Box(0,U,Lift,.67,W*.27,.48,Bronze,4);
            for(int J=0;J<6;J++)P.Beam({0,U,Lift+.19},{.37*FMath::Sin(J*3.6),U+.32*FMath::Cos(J*2.37),Lift+.45+.22*FMath::Cos(J*3.12)},.174,J%2?0x818036:0x45552e,0);
        }
    }
    double Sgn=FMath::Min(5.4,1.49*Road);
    V B=P.Base,X=P.XAxis;
    for(int S:{-1,1})
    {
        P.Box(0,-Road+S*Sgn*.41,H-.46,.054,.054,.942,Gold,1);
        P.Box(S*.574,-Road,H-.75,.135,Sgn,.741,Verdigris,2);
        for(int Side:{-1,1})P.Box(S*.574,-Road,H-.75+.34*Side,.172,Sgn,.054,Gold,1);
        P.Basis(B-Road*Left(X),-double(S)*Left(X),0,true);
        Type(P,LaneName(Id),Id%4,0,-.658,H-.748,Sgn-.221,.531,Light,1.2);
        P.Basis(B,X,0,true);
    }
}

