static void SaltRoad(FPen& P,int Seed,int I0,int J0)
{
    auto& B=P.BlockData;
    FRandomStream R(Seed);
    V Site=B.Site;P.Basis(Site,{1,0},0,true);
    int Detail=B.LOD;
    for(int K=0;K<B.Edge.Num();K++)
    {
        V U=B.Edge[K],T=B.Edge[(K+1)%B.Edge.Num()];
        Fan(P,U,T,Detail==2?10:Detail==1?5:2,0xca8754,6,0);
    }
    // Exposed salt, rounded wind-stones, abandoned condenser pylons.
    auto Butte=[&](V At,double Radius,double H,int N)
    {
        const double Shade[]={1.25,1.08,.92,.76,.69,.64,.53,.48};
        const double Rise[]={-.29,.11,.24,.29,.32,.78,.87,1.};
        const uint32 Rock[]={0xa45333,0xb96842,0x733b2b,0xe5b982,0x88432e,0x9a5131,0xc88857};
        auto Corner=[&](int J,int I)
        {
            J%=N;
            double A=UE_TWO_PI*J/N;
            double Ripple=.80+.009*(Key(Seed,J,19)%32);
            V XY=At+V(FMath::Cos(A),FMath::Sin(A))*(Radius*Shade[I]*Ripple);
            return Z(XY,H*(Rise[I]+.006*(Key(Seed,J,I)%11)));
        };
        for(int J=0;J<N;J++)
        {
            for(int K=0;K<7;K++)
                P.Quad(Corner(J,K),Corner(J+1,K),Corner(J+1,K+1),Corner(J,K+1),Rock[K],6);
            auto Q=Corner(J+1,7);
            P.Quad(Z(At,H*1.02),Corner(J,7),Q,Q,0xcd905b,6);
        }
    };
    const double Depth=FMath::Max(FMath::Abs(Site.X)-East,FMath::Abs(Site.Y)-North);
    if(Depth>81.)
    {
        Butte(V(0,0),R.FRandRange(37,78),R.FRandRange(34,106)+.12*Depth,14);
        return;
    }
    if(Detail==0)return;
    int N=Detail==2?68:23;
    for(int K=0;K<N;K++)
    {
        V At(R.FRandRange(-42,42),R.FRandRange(-34,34));
        double Radius=R.FRandRange(.08,.42);
        if(K<3 && (Site-Landing(I0,J0)+At).Size()>10)
        {
            Radius=R.FRandRange(.8,2.6);
            Butte(At,Radius,R.FRandRange(.59,2.07),7);
            P.Block(At.X,At.Y,2.47*Radius,2.47*Radius);
        }
        else
        {
            for(int J=0;J<5;J++)
            {
                V A=At+V(R.FRandRange(-1.1,1.1),R.FRandRange(-.61,.61));
                double W=Radius*(1.-J*.14);
                P.Quad(Z(A+V(-W,-W),.013),Z(A+V(2.7*W,0),.019),Z(A+V(.7*W,.6*W),.031),Z(A+V(-W,.56*W),.023),K%3?0xb57149:0xdcb380,6);
            }
        }
    }
    if(Seed%3==1 || (Site-Survey(294,-1)).Size()<.2)
    {
        for(double Y:{-7.,7.})
        {
            P.Box(0,Y,8.86,1.23,1.05,19.9,0x5d3e2c,1);P.Block(0,Y,1.27,1.07);
            for(int I=0;I<8;I++)P.Box(0,Y,1.1+I*2.44,1.45,1.39,.31,0xb68947,1);
            P.Beam({0,Y,12.4},{0,Y*.46,17.},.43,0x327270);
        }
        P.Box(0,0,17.43,1.76,16.9,1.2,0x274f53,1);
        P.Box(0,0,18.17,1.91,17.4,.18,0xc69251,1);
        for(int I=-5;I<=5;I++)
        {
            double Drop=12.7+1.3*FMath::Cos(I*1.7);
            P.Box(0,I*1.1,(Drop+17)*.5,.087,.087,17-Drop,0x342729,1);
            P.Box(0,I*1.1,Drop,.393,.403,1.514,0x856440,1);
        }
    }
}
