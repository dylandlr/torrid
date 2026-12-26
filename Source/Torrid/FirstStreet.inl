// Hall Lane, the first finished street of Vey. Off unless the game starts with -VeyStreets.
// Docs/Streets/FirstStreet.md is the drawing this follows. The lane runs west from the
// Kettle Mile tram hall between blocks (0,0) and (0,1) and ends on the Playhouse in (-1,1).
//
// The generator runs first and unchanged. ComposeLane then swaps the lots that stand on
// the lane's ground, so every other door keeps its place, number and seed.
static bool VeyStreets(){return FParse::Param(FCommandLine::Get(),TEXT("VeyStreets"));}

namespace HallLane
{
    // Survey line of the shared block edge, in world metres. U runs along it from the
    // hall, positive R into block (0,0). A front stands R metres off the line.
    static const V From(52.72,56.56),To(-48.97,71.28);
    enum EHouse{Rake=1,Tea,Valve,Candle,Crew,Meter,Dose,Spout,Playhouse};
    struct FPlot{int House;double U,W,R,D;int Floors,Kind,Number;};
    static constexpr FPlot Plots[]={
        {Rake,  64.2,6.4, 4.9,15. ,4,0,21},{Tea,   70.6,9.4, 4.9,15. ,3,6,23},
        {Valve, 80.0,6.4, 4.9,15. ,4,2,25},{Candle,86.4,7.4, 4.9,15. ,3,1,27},
        {Crew,  93.8,6.0, 4.9,15. ,5,7,29},
        {Meter, 66.4,6.6,-5.0,14. ,4,3,22},{Dose,  74.8,7.6,-5.0,11.5,3,4,24},
        {Spout, 82.4,7.0,-5.0, 8.5,4,0,26}};
    constexpr double PassageU=73.,PassageW=1.8;
    // Every scoop in Vey faces the same dry wind off the salt.
    static const V Wind(.6018,-.7986);
    static V Run(){return (To-From).GetSafeNormal();}
    static V At(double U,double R){return From+Run()*U+Left(Run())*R;}
}

static void ComposeLane(FBrick& B,int I,int J)
{
    using namespace HallLane;
    // Ordinary buildings are three to seven storeys in every block the lane can see.
    if(!VeyStreets() || I<-4 || I>1 || J<-1 || J>3)return;
    // Towers stand alone: the tallest lot beside the hall, and one far off on each side.
    int Tall=-1;
    if((I==0 && J==1) || (I==-3 && J==-1) || (I==-2 && J==3))for(int N=0;N<B.Lots.Num();++N)
        if(!B.Lots[N].Arcade && (Tall<0 || B.Lots[N].Floors>B.Lots[Tall].Floors))Tall=N;
    for(int N=0;N<B.Lots.Num();++N)
    {
        FLot& L=B.Lots[N];
        if(!L.Arcade && N!=Tall && L.Floors>7)L.Floors=3+(L.Seed/8)%5;
    }
    if(!((I==0 && (J==0 || J==1)) || (I==-1 && J==1)))return;
    if(I==-1)
    {
        // The Playhouse keeps its ground. It is the lot the lane looks at.
        for(auto& L:B.Lots)if(L.Kind==5 && (L.Front-At(118.,0.)).Size()<16.){L.Lane=Playhouse;L.Floors=4;}
        return;
    }
    TArray<FLot> Fresh;
    TArray<FObstacle> Ground;
    for(const FPlot& S:Plots)if((S.R>0.)==(J==0))
    {
        FLot L{};
        const V Along=S.R>0.?Run():-Run();
        L.Front=At(S.U+S.W*.5,S.R);L.X=Along;L.Width=S.W;L.Depth=S.D;
        L.Floors=S.Floors;L.Kind=S.Kind;L.Seed=Key(S.House,S.Number,4127);L.Number=S.Number;L.Directory=0;L.Lane=S.House;
        Fresh.Add(L);
        Ground.Add(FObstacle{L.Front+Left(Along)*(S.D*.5),Along,V(S.W*.5+.22,S.D*.5+.22)});
    }
    int Next=0;
    for(int N=B.Lots.Num()-1;N>=0;--N)
    {
        const FLot Old=B.Lots[N];
        if(Old.Arcade)continue;
        const FObstacle Box{Old.Front+Left(Old.X)*(Old.Depth*.5),Old.X,V(Old.Width*.5-1.,Old.Depth*.5-1.)};
        bool Taken=false;
        for(const auto& G:Ground)Taken=Taken || Overlaps(Box,G);
        if(!Taken)continue;
        for(int K=B.Solid.Num()-1;K>=0;--K)
            if((B.Solid[K].Mid-Box.Mid).SizeSquared()<.0001)B.Solid.RemoveAt(K);
        // The first new front takes over the old lot's place in the list.
        if(Next<Fresh.Num())B.Lots[N]=Fresh[Next++];
    }
    while(Next<Fresh.Num() && B.Lots.Num()<48)B.Lots.Add(Fresh[Next++]);
    for(const auto& G:Ground)B.Solid.Add(G);
}

// ---- The pieces. Metres along the wall, above the step and out from the wall. ----
struct FLaneCoat{uint32 Wall,Base,Trim,Wood,Metal;int Frame=0;};   // Frame: 0 dressed all round, 1 head and sill, 2 thin
static uint32 LaneTone(uint32 A,uint32 B,double T)
{
    uint32 Out=0;
    for(int K=0;K<24;K+=8)Out|=uint32(((A>>K)&255)*(1.-T)+((B>>K)&255)*T+.5)<<K;
    return Out;
}
// While a house is drawn the pen knows its paints, and picks the stone, wood and render that go with them.
struct FLaneDress
{
    FPen& P;
    FLaneDress(FPen& Pen,const FLaneCoat& C,bool Works,bool Ashlar=false):P(Pen)
    {
        P.Dress.On=P.Skins && P.BlockData.LOD>0;P.Dress.Works=Works;P.Dress.Ashlar=Ashlar;
        P.Dress.Wall=C.Wall;P.Dress.Base=C.Base;P.Dress.Trim=C.Trim;P.Dress.Wood=C.Wood;
    }
    ~FLaneDress(){P.Dress.On=false;}
};
struct FLaneHole{double X0,X1,Z0,Z1;};
struct FLaneWall
{
    const FStreetElevation& F;
    const FLaneCoat& C;
    int Seed;
    bool Near;
    mutable bool Burns=true;   // its lamps light the street, not only themselves
    mutable double Throw=0.;   // how far in front of the lamp its light stands, so it washes the wall and does not burn a spot
    mutable double Warm=.32;   // how bright the case behind a shop window is
    static constexpr uint32 Dark=0x17191A,Glass=0x2B3A3C,Lamp=0xF2B566,Iron=0x23282A,Copper=0x8E5B36,Verdigris=0x4C7A6C;
    int Dice(int N,int Of)const{return Key(Seed,N,611)%Of;}
    void Face(double X0,double X1,double Z0,double Z1,double D,uint32 Tint,int Mat=0,double Glow=0.)const
    {
        if(X1-X0>.004 && Z1-Z0>.004)F.Plane((X0+X1)*.5,(Z0+Z1)*.5,X1-X0,Z1-Z0,D,Tint,Mat,Glow);
    }
    // A block that stands off the wall. The hidden back is left out.
    void Bar(double X0,double X1,double Z0,double Z1,double D0,double D1,uint32 Tint,int Mat=0)const
    {
        auto& P=F.P;
        if(Z0==0. && D1>0.)Z0=-.5;   // stands on the pavement: go below it, so a slope shows no gap
        Face(X0,X1,Z0,Z1,D1,Tint,Mat);
        P.Quad(F.V(X0,Z1,D1),F.V(X1,Z1,D1),F.V(X1,Z1,D0),F.V(X0,Z1,D0),Tint,Mat);
        P.Quad(F.V(X0,Z0,D0),F.V(X1,Z0,D0),F.V(X1,Z0,D1),F.V(X0,Z0,D1),Tint,Mat);
        P.Quad(F.V(X0,Z0,D0),F.V(X0,Z0,D1),F.V(X0,Z1,D1),F.V(X0,Z1,D0),Tint,Mat);
        P.Quad(F.V(X1,Z0,D1),F.V(X1,Z0,D0),F.V(X1,Z1,D0),F.V(X1,Z1,D1),Tint,Mat);
    }
    // The four inner faces of an opening.
    void Jambs(const FLaneHole& H,double D0,double D1,uint32 Tint,int Mat=0)const
    {
        auto& P=F.P;
        P.Quad(F.V(H.X0,H.Z0,D1),F.V(H.X0,H.Z0,D0),F.V(H.X0,H.Z1,D0),F.V(H.X0,H.Z1,D1),Tint,Mat);
        P.Quad(F.V(H.X1,H.Z0,D0),F.V(H.X1,H.Z0,D1),F.V(H.X1,H.Z1,D1),F.V(H.X1,H.Z1,D0),Tint,Mat);
        P.Quad(F.V(H.X0,H.Z0,D1),F.V(H.X1,H.Z0,D1),F.V(H.X1,H.Z0,D0),F.V(H.X0,H.Z0,D0),Tint,Mat);
        P.Quad(F.V(H.X0,H.Z1,D0),F.V(H.X1,H.Z1,D0),F.V(H.X1,H.Z1,D1),F.V(H.X0,H.Z1,D1),Tint,Mat);
    }
    // Real holes: the wall is cut into strips round them instead of painting windows on it.
    void Wall(double X0,double X1,double Z0,double Z1,const TArray<FLaneHole>& Holes,uint32 Tint,int Mat=0)const
    {
        TArray<double> Zs;Zs.Add(Z0);Zs.Add(Z1);
        for(const auto& H:Holes){if(H.Z0>Z0 && H.Z0<Z1)Zs.Add(H.Z0);if(H.Z1>Z0 && H.Z1<Z1)Zs.Add(H.Z1);}
        for(int A=1;A<Zs.Num();++A)for(int B=A;B>0 && Zs[B]<Zs[B-1];--B){const double T=Zs[B];Zs[B]=Zs[B-1];Zs[B-1]=T;}
        for(int A=0;A+1<Zs.Num();++A)
        {
            const double Lo=Zs[A],Hi=Zs[A+1],Mid=(Lo+Hi)*.5;
            if(Hi-Lo<.004)continue;
            double X=X0;
            while(X<X1-.004)
            {
                // The next hole to the right on this strip.
                double Stop=X1,Past=X1;
                for(const auto& H:Holes)if(H.Z0<Mid && H.Z1>Mid && H.X1>X+.002 && H.X0<Stop){Stop=H.X0;Past=H.X1;}
                Face(X,Stop,Lo,Hi,0,Tint,Mat==7?0:Mat);
                if(Near && Mat==7)Courses(X,Stop,Lo,Hi,Z0,Tint);
                if(Near && Lo<.01 && Hi>.5 && Stop-X>.5)Tide(X,Stop,FMath::Min(Hi-.05,.95),Tint);
                X=FMath::Max(Past,X+.001);
            }
        }
    }
    // Ashlar: real joints at a real size, cut to the stretch of wall they lie on. Mat 7 on Wall() asks for it.
    void Courses(double X0,double X1,double Lo,double Hi,double From,uint32 Tint)const
    {
        constexpr double High=.56,Long=1.12,Half=.011;const uint32 Joint=LaneTone(Tint,0x14110E,.5);
        for(int K=FMath::FloorToInt((Lo-From)/High);From+K*High<Hi;++K)
        {
            const double Z0=From+K*High,A=FMath::Max(Lo,Z0),B=FMath::Min(Hi,Z0+High);
            if(Z0>Lo+.03 && Z0<Hi-.03)Face(X0,X1,Z0-Half,Z0+Half,.004,Joint,F.P.Under(Tint));
            if(B-A<.1)continue;
            for(double X=(FMath::FloorToDouble(X0/Long)+(K&1?.5:0.))*Long;X<X1-.12;X+=Long)if(X>X0+.12)Face(X-Half,X+Half,A,B,.004,Joint,F.P.Under(Tint));
        }
    }
    // Damp drawn up from the paving: five thin layers, each fainter and higher, with a trace of salt at the top.
    void Tide(double X0,double X1,double Most,uint32 Tint)const
    {
        const int N=FMath::Max(2,FMath::RoundToInt((X1-X0)/.3));const double S=Dice(77,100)*.31;
        auto Rise=[&](double X){return Most*(.6+.2*FMath::Sin(X*1.3+S)+.1*FMath::Sin(X*3.1+S*2.)+.05*FMath::Sin(X*7.3+S));};
        static constexpr double Up[]={0.,.3,.52,.7,.85,1.},Deep[]={.3,.22,.15,.09,.05};
        for(int K=0;K<N;++K)
        {
            const double A=X0+(X1-X0)*K/N,B=X0+(X1-X0)*(K+1)/N,Ha=Rise(A),Hb=Rise(B);
            for(int M=0;M<5;++M)F.P.Quad(F.V(A,Ha*Up[M],.006),F.V(B,Hb*Up[M],.006),F.V(B,Hb*Up[M+1],.006),F.V(A,Ha*Up[M+1],.006),
                M==4?LaneTone(Tint,0xD8CDB4,Deep[M]):LaneTone(Tint,0x1C1A18,Deep[M]),F.P.Under(Tint));
        }
    }
    // Two runs of dust and rust from the ends of a sill, longer on the side the wind leaves.
    void Weep(const FLaneHole& H,int Id)const
    {
        for(int S:{0,1})
        {
            if(Dice(Id*5+S+900,4)==0)continue;
            const double X=S?H.X1+.02:H.X0-.02,Top=H.Z0-.12,Long=.3+.45*Dice(Id*7+S+950,100)/100.,W=.07+.05*Dice(Id*3+S+970,100)/100.;
            const uint32 Tone=Dice(Id+S+990,3)?0x1C1814:0x7A4424;static constexpr double Deep[]={.26,.18,.11,.05};
            for(int M=0;M<4;++M)
            {
                const double A=Top-Long*M/4.,B=Top-Long*(M+1)/4.,Wa=W*(1.-.13*M),Wb=W*(.87-.13*M);
                F.P.Quad(F.V(X-Wb,B,.007),F.V(X+Wb,B,.007),F.V(X+Wa,A,.007),F.V(X-Wa,A,.007),LaneTone(C.Wall,Tone,Deep[M]),F.P.Under(C.Wall));
            }
        }
    }
    // Smoke and dust under a ledge: the same thin layers, hung from the top. Longer over a hole than over plain wall.
    void Soot(double X0,double X1,double Top,double Most,uint32 Tint)const
    {
        const int N=FMath::Max(2,FMath::RoundToInt((X1-X0)/.45));const double S=Dice(78,100)*.37;
        auto Fall=[&](double X){return Most*(.55+.22*FMath::Sin(X*1.7+S)+.14*FMath::Sin(X*4.3+S*3.)+.09*FMath::Sin(X*9.1+S));};
        static constexpr double Up[]={0.,.35,.68,1.},Deep[]={.46,.28,.12};
        for(int K=0;K<N;++K)
        {
            const double A=X0+(X1-X0)*K/N,B=X0+(X1-X0)*(K+1)/N,Ha=Fall(A),Hb=Fall(B);
            for(int M=0;M<3;++M)F.P.Quad(F.V(A,Top-Ha*Up[M+1],.006),F.V(B,Top-Hb*Up[M+1],.006),F.V(B,Top-Hb*Up[M],.006),F.V(A,Top-Ha*Up[M],.006),LaneTone(Tint,0x1A1612,Deep[M]),F.P.Under(Tint));
        }
    }
    // Bricks laid in courses wherever In says the wall is bare. A few are missing.
    template<class F2> void Brick(double X0,double X1,double Z0,double Z1,int Id,F2 In,double Sooted=0.)const
    {
        if(F.P.Skins)return;   // the surface behind the torn render already shows its courses
        static constexpr uint32 Clay[]={0x7C4531,0x6B3B2C,0x87513A,0x5C3529,0x744333};
        constexpr double Long=.235,High=.084,Joint=.011;
        for(int Row=FMath::FloorToInt(Z0/High);Row*High<Z1;++Row)
        {
            const double Lo=Row*High+Joint*.5,Hi=Lo+High-Joint;
            for(int K=FMath::FloorToInt(X0/Long)-1;K*Long<X1;++K)
            {
                double A=(K+(Row&1?.5:0.))*Long+Joint*.5,B=A+Long-Joint;
                while(A<B && !(In(A,Lo) && In(A,Hi)))A+=.03;
                while(B>A && !(In(B,Lo) && In(B,Hi)))B-=.03;
                const int Pick=Key(Row,K,Seed+Id)%23;
                if(B-A>.035 && Pick!=7)Face(A,B,Lo,Hi,.014,LaneTone(Clay[Pick%5],0x1C1713,Sooted),0);
            }
        }
    }
    // The foot of a wall, where damp has thrown the render off: one torn line, tall at the end Lean points to,
    // low under the windows, and broken off steeply where sound render begins.
    void Fallen(double X0,double X1,double Z0,double Most,int Lean,const TArray<FLaneHole>& Holes,int Id)const
    {
        if(!Near)return;
        const int N=FMath::Max(6,FMath::RoundToInt((X1-X0)/.12));TArray<double> Up;
        const double S=Dice(Id+3700,100)*.13;
        for(int K=0;K<=N;++K)
        {
            const double T=double(K)/N,Q=X0+(X1-X0)*T,Tall=Lean>0?T:1.-T;
            double H=Most*(.3+.7*Tall*Tall)*(.86+.14*FMath::Sin(Q*2.1+S))+(Dice(Id*13+K/2+3800,100)-50)*.0022+(Dice(Id*7+K+3850,100)-50)*.0009;
            H*=FMath::SmoothStep(0.,.05,1.-Tall<.02?1.:Tall)*FMath::Min(1.,.15+Tall*7.);
            for(const auto& O:Holes)if(Q>O.X0-.3 && Q<O.X1+.3 && Z0<O.Z1)H=FMath::Min(H,O.Z0-.1-Z0-.02*(Dice(K+Id+3870,3)));
            // Two windows close together hold the render between them.
            double Lw=9.,Rw=9.,Sill=99.;for(const auto& O:Holes)if(Z0<O.Z1){if(Q>=O.X1 && Q-O.X1<Lw){Lw=Q-O.X1;Sill=FMath::Min(Sill,O.Z0);}if(Q<=O.X0 && O.X0-Q<Rw)Rw=O.X0-Q;}
            if(Lw+Rw<1.7)H=FMath::Min(H,Sill-.1-Z0-.02*(Dice(K+Id+3880,3)));
            Up.Add(FMath::Max(.02,H));
        }
        // It breaks at a slope, never in a spike.
        const double Climb=1.15*(X1-X0)/N;
        for(int K=1;K<=N;++K)Up[K]=FMath::Min(Up[K],Up[K-1]+Climb);
        for(int K=N-1;K>=0;--K)Up[K]=FMath::Min(Up[K],Up[K+1]+Climb);
        {const TArray<double> Raw=Up;for(int K=1;K<N;++K)Up[K]=FMath::Min(Raw[K]+.012,(Raw[K-1]+Raw[K]+Raw[K+1])/3.);}
        auto X=[&](int K){return X0+(X1-X0)*K/N;};
        const uint32 Lip=LaneTone(C.Wall,0xD8CDB4,.04),Under=LaneTone(0x5E5244,0x1E1814,.62);
        for(int K=0;K<N;++K)
        {
            const double E=.018+.02*Dice(Id+K+3900,100)/100.,G=.018+.02*Dice(Id+K+3901,100)/100.;
            F.P.Quad(F.V(X(K),Z0,.011),F.V(X(K+1),Z0,.011),F.V(X(K+1),Z0+Up[K+1],.011),F.V(X(K),Z0+Up[K],.011),F.P.Skins?LaneTone(0x744333,0x1C1713,.08):0x5E5244,FPen::BareBrick);
            if(F.P.Skins)
            {
                // The render is a skin over the brick: a broken face, then the lifted edge falling back to the wall.
                const double Ea=Up[K]+.012,Eb=Up[K+1]+.012,Wa=.02+.045*Dice(Id+K+3940,100)/100.,Wb=.02+.045*Dice(Id+K+3941,100)/100.;
                F.P.Quad(F.V(X(K),Z0+Up[K],.011),F.V(X(K+1),Z0+Up[K+1],.011),F.V(X(K+1),Z0+Eb,.027),F.V(X(K),Z0+Ea,.027),LaneTone(C.Wall,0x6E6250,.45),FPen::WornRender);
                F.P.Quad(F.V(X(K),Z0+Ea,.027),F.V(X(K+1),Z0+Eb,.027),F.V(X(K+1),Z0+Eb+Wb,.001),F.V(X(K),Z0+Ea+Wa,.001),C.Wall,F.P.Under(C.Wall));
                continue;
            }
            F.P.Quad(F.V(X(K),Z0+Up[K]-.024,.017),F.V(X(K+1),Z0+Up[K+1]-.024,.017),F.V(X(K+1),Z0+Up[K+1],.017),F.V(X(K),Z0+Up[K],.017),Under,0);
            F.P.Quad(F.V(X(K),Z0+Up[K],.008),F.V(X(K+1),Z0+Up[K+1],.008),F.V(X(K+1),Z0+Up[K+1]+G,.008),F.V(X(K),Z0+Up[K]+E,.008),Lip,F.P.Under(C.Wall));
        }
        Brick(X0,X1,Z0,Z0+Most,Id,[&](double Px,double Pz)
        {
            const double O=(Px-X0)/(X1-X0)*N;if(O<=0. || O>=N || Pz<Z0)return false;const int K=FMath::FloorToInt(O);
            return Pz<Z0+Up[K]+(Up[K+1]-Up[K])*(O-K)-.02;
        });
    }
    // Render that has come away under a sill, where the water runs. It hangs from the sill and thins out to nothing
    // at both ends, so there is no closed outline. Behind red render the brick is sooted, or nothing would tell the two apart.
    void Bare(double X0,double X1,double Top,double Most,int Id)const
    {
        const int N=FMath::Max(8,FMath::RoundToInt((X1-X0)/.07));TArray<double> Dn;
        const double Lean=.35+.3*Dice(Id+3000,100)/100.,Pa=Dice(Id+3010,628)*.01;
        for(int K=0;K<=N;++K)
        {
            const double T=double(K)/N,Rise=T<Lean?T/Lean:(1.-T)/(1.-Lean);
            Dn.Add(FMath::Max(0.,Most*FMath::Sqrt(Rise)*(.74+.2*FMath::Sin(T*9.+Pa))+(Dice(Id*17+K+3030,100)-50)*.0012*FMath::Min(1.,Rise*4.)));
        }
        auto X=[&](int K){return X0+(X1-X0)*K/N;};
        const bool Red=int((C.Wall>>16)&255)-int(C.Wall&255)>0x38 && int((C.Wall>>16)&255)<0x80;
        const uint32 Bed=LaneTone(0x5E5244,C.Wall,.35),Lip=LaneTone(C.Wall,0xD8CDB4,.1);
        for(int K=0;K<N;++K)
        {
            F.P.Quad(F.V(X(K),Top-Dn[K],.008),F.V(X(K+1),Top-Dn[K+1],.008),F.V(X(K+1),Top,.008),F.V(X(K),Top,.008),F.P.Skins?LaneTone(0x744333,0x1C1713,Red?.5:.12):Bed,FPen::BareBrick);
            if(F.P.Skins)
            {
                // Thickest where most has fallen, nothing at both ends.
                const double Sa=FMath::Min(1.,Dn[K]*8.),Sb=FMath::Min(1.,Dn[K+1]*8.),Ea=Top-Dn[K]-.012*Sa,Eb=Top-Dn[K+1]-.012*Sb;
                F.P.Quad(F.V(X(K),Ea,.009+.024*Sa),F.V(X(K+1),Eb,.009+.024*Sb),F.V(X(K+1),Top-Dn[K+1],.008),F.V(X(K),Top-Dn[K],.008),LaneTone(C.Wall,0x6E6250,.45),FPen::WornRender);
                F.P.Quad(F.V(X(K),Ea-.085*Sa,.001),F.V(X(K+1),Eb-.085*Sb,.001),F.V(X(K+1),Eb,.009+.024*Sb),F.V(X(K),Ea,.009+.024*Sa),C.Wall,F.P.Under(C.Wall));
                continue;
            }
            const double A=.02*FMath::Min(1.,Dn[K]*8.),B=.02*FMath::Min(1.,Dn[K+1]*8.);
            F.P.Quad(F.V(X(K),Top-Dn[K]-A,.009),F.V(X(K+1),Top-Dn[K+1]-B,.009),F.V(X(K+1),Top-Dn[K+1],.009),F.V(X(K),Top-Dn[K],.009),Lip,F.P.Under(C.Wall));
        }
        Brick(X0,X1,Top-Most*1.05,Top,Id,[&](double Px,double Pz)
        {
            const double O=(Px-X0)/(X1-X0)*N;if(O<=0. || O>=N || Pz>Top)return false;const int K=FMath::FloorToInt(O);
            return Pz>Top-(Dn[K]+(Dn[K+1]-Dn[K])*(O-K))+.015;
        },Red?.5:.12);
    }
    // A repair in whatever lime was to hand, floated on square and never painted.
    void Mend(double X,double Zc,double W,double T,int Id)const
    {
        const uint32 Tint=LaneTone(C.Wall,Dice(Id+3300,2)?0x9A9688:0x6E6250,int((C.Wall>>16)&255)-int(C.Wall&255)>0x38?.08:.16);auto J=[&](int K){return (Dice(Id*9+K+3400,100)-50)*.0005;};
        F.P.Quad(F.V(X-W*.5+J(0),Zc-T*.5+J(1),.009),F.V(X+W*.5+J(2),Zc-T*.5+J(3),.009),F.V(X+W*.5+J(4),Zc+T*.5+J(5),.009),F.V(X-W*.5+J(6),Zc+T*.5+J(7),.009),Tint,0);
        F.P.Quad(F.V(X-W*.5+J(0),Zc-T*.5+J(1)-.02,.0095),F.V(X+W*.5+J(2),Zc-T*.5+J(3)-.02,.0095),F.V(X+W*.5+J(2),Zc-T*.5+J(3),.0095),F.V(X-W*.5+J(0),Zc-T*.5+J(1),.0095),LaneTone(Tint,0x14110E,.45),0);
    }
    // A crack that starts at a corner and wanders down.
    void Crack(double X,double Top,double Long,int Id)const
    {
        const uint32 Tint=LaneTone(C.Wall,0x100E0C,.62);double A=X,Zs=Top,W=.011;const double Drift=(Dice(Id+3500,3)-1)*.05;
        for(int K=0;K<7;++K)
        {
            const double B=A+Drift+(Dice(Id*11+K+3600,100)-50)*.0024,E=Zs-Long/7.,Wn=W*.84;
            F.P.Quad(F.V(B-Wn,E,.0075),F.V(B+Wn,E,.0075),F.V(A+W,Zs,.0075),F.V(A-W,Zs,.0075),Tint,F.P.Under(C.Wall));A=B;Zs=E;W=Wn;
        }
    }
    // Puts the three above where walls really fail: below sills, beside pipes, low down. Never over an opening.
    void Age(double X0,double X1,double Z0,double Z1,const TArray<FLaneHole>& Holes,int Bares,int Mends,int Cracks)const
    {
        if(!Near)return;
        TArray<FLaneHole> Taken=Holes;
        auto Free=[&](double A,double B,double C0,double D)
        {
            if(A<X0+.06 || B>X1-.06 || C0<Z0 || D>Z1)return false;
            for(const auto& H:Taken)if(A<H.X1+.12 && B>H.X0-.12 && C0<H.Z1+.2 && D>H.Z0-.13)return false;
            return true;
        };
        for(int K=0,Done=0;K<Holes.Num() && Done<Bares;++K)
        {
            const auto& H=Holes[(K+Dice(2000,FMath::Max(1,Holes.Num())))%Holes.Num()];const double Wide=H.X1-H.X0;
            if(H.Z0-1.<Z0 || Wide<.5 || Wide>2.2 || Dice(K+2100,3)==0)continue;
            const double Off=(Dice(K+2200,100)-50)*.004*Wide,A=FMath::Max(X0+.08,H.X0-.05*Wide+Off),B=FMath::Min(X1-.08,H.X1+.05*Wide+Off),Most=.38+.42*Dice(K+2300,100)/100.;
            bool Clear=true;for(const auto& O:Holes)if(&O!=&H && A<O.X1+.05 && B>O.X0-.05 && O.Z1>H.Z0-Most-.35 && O.Z0<H.Z0)Clear=false;
            if(!Clear)continue;
            Bare(A,B,H.Z0-.04,Most,K+Dice(2400,40)*31);Taken.Add({A,B,H.Z0-Most,H.Z0});++Done;
        }
        for(int Done=0,Try=0;Try<110 && Done<Mends;++Try)
        {
            const int Id=500+Try;const double Big=.55*(1.-Try/200.),Rx=(.42+.75*Dice(Id+2000,100)/100.)*Big,Rz=(.34+.6*Dice(Id+2100,100)/100.)*Big;
            double X=X0+(X1-X0)*Dice(Id+2200,1000)/1000.,Zc=Z0+(Z1-Z0)*Dice(Id+2300,1000)/1000.;
            if(Holes.Num() && Try%2==0){const auto& H=Holes[Dice(Id+2400,Holes.Num())];X=(Dice(Id+2500,2)?H.X0-.15-Rx:H.X1+.15+Rx);Zc=H.Z0-.5+1.6*Dice(Id+2300,1000)/1000.;}
            if(!Free(X-Rx,X+Rx,Zc-Rz,Zc+Rz))continue;
            Mend(X,Zc,Rx*1.7,Rz*1.7,Id);Taken.Add({X-Rx+.2,X+Rx-.2,Zc-Rz+.1,Zc+Rz-.3});++Done;
        }
        for(int K=0,Done=0;K<Holes.Num()*2 && Done<Cracks;++K)
        {
            const auto& H=Holes[(K*3+Dice(2600,7))%Holes.Num()];const double X=K&1?H.X1+.3:H.X0-.3,Long=.7+.6*Dice(K+2700,100)/100.;
            if(H.Z0<1.2 || !Free(X-.1,X+.1,H.Z0-.25-Long,H.Z0-.3))continue;
            Crack(X,H.Z0-.2,Long,K);++Done;
        }
    }
    // A bill pasted over older bills. Three short lines, the lowest torn or not.
    void Bill(double X,double Zc,double W,double T,const TCHAR* A,const TCHAR* B,const TCHAR* D,int Id,int Font=0)const
    {
        if(!Near)return;
        const uint32 Paper=Dice(Id+2800,3)?0xB9AA84:0x9E8D68,Ink=Dice(Id+2801,2)?0x2A1C14:0x5A1F18;const double Tip=(Dice(Id+2802,9)-4)*.006;
        Face(X-W*.5-.05,X+W*.44,Zc-T*.55,Zc+T*.42,.013,LaneTone(Paper,0x3A3024,.35),5);
        F.P.Quad(F.V(X-W*.5,Zc-T*.5+Tip,.018),F.V(X+W*.3,Zc-T*.5-Tip,.018),F.V(X+W*.5,Zc+T*.5-Tip,.018),F.V(X-W*.5,Zc+T*.5+Tip,.018),Paper,5);
        F.P.Quad(F.V(X+W*.3,Zc-T*.5-Tip,.018),F.V(X+W*.5,Zc-T*.32,.018),F.V(X+W*.5,Zc+T*.5-Tip,.018),F.V(X+W*.3,Zc-T*.5-Tip,.018),Paper,5);
        Write(A,X,Zc+T*.3,W*.86,T*.24,.022,Ink,0.,Font);Write(B,X,Zc+T*.02,W*.86,T*.24,.022,Ink,0.,Font);Write(D,X-W*.03,Zc-T*.26,W*.74,T*.2,.022,Ink,0.,Font);
    }
    // An iron grille in the plinth with the dark of the cellar behind it.
    void Vent(double X,double Zc,double W,double T,double D=.09)const
    {
        if(!Near)return;
        Face(X-W*.5,X+W*.5,Zc-T*.5,Zc+T*.5,D+.006,Dark,4);
        for(int K=0;K<6;++K){const double Q=Zc-T*.5+T*(K+.5)/6.;Bar(X-W*.5,X+W*.5,Q-.012,Q+.012,D,D+.035,Iron,1);}
        for(int S:{-1,1})Bar(X+S*(W*.5+.02)-.02,X+S*(W*.5+.02)+.02,Zc-T*.5-.04,Zc+T*.5+.04,D-.01,D+.04,Iron,1);
    }
    // A service pipe along the wall: brackets, a wheel, and drops where a house has paid for one.
    void Feed(double X0,double X1,double Zc,double Wheel,std::initializer_list<double> Drops,double To)const
    {
        if(!Near)return;
        Tube(F.V(X0,Zc,.13),F.V(X1,Zc,.13),.042,Copper);Tube(F.V(X0,Zc-.13,.11),F.V(X1,Zc-.13,.11),.026,Verdigris,1,6);
        for(double X=X0+.35;X<X1;X+=1.45)Bar(X-.025,X+.025,Zc-.19,Zc+.07,0,.18,Iron,1);
        Tube(F.V(Wheel,Zc,.17),F.V(Wheel,Zc,.27),.02,Iron,1,6);Tube(F.V(Wheel,Zc,.26),F.V(Wheel,Zc,.285),.12,0x7C2F24,1,12);
        for(double X:Drops)
        {
            Tube(F.V(X,To,.13),F.V(X,Zc,.13),.03,Copper,1,6);Tube(F.V(X,Zc-.06,.13),F.V(X,Zc+.06,.13),.06,Iron);
            Bar(X-.1,X+.1,To-.02,To+.24,0,.17,Iron,1);Face(X-.06,X+.06,To+.08,To+.19,.175,0xCBBE96,2,.06);
            // Green where it has wept for years.
            F.P.Quad(F.V(X-.03,FMath::Max(.05,To-.85),.009),F.V(X+.04,FMath::Max(.05,To-.85),.009),F.V(X+.08,To-.02,.009),F.V(X-.08,To-.02,.009),LaneTone(C.Wall,0x3F5A4C,.45),0);
        }
    }
    // A moulding: a run of (out, up) steps swept along the wall and closed at both ends.
    void Mould(double X0,double X1,double Z,std::initializer_list<V> Steps,uint32 Tint,int Mat=0)const
    {
        V Was(0,0);bool First=true;
        for(V S:Steps)
        {
            if(!First)
            {
                F.P.Quad(F.V(X0,Z+Was.Y,Was.X),F.V(X1,Z+Was.Y,Was.X),F.V(X1,Z+S.Y,S.X),F.V(X0,Z+S.Y,S.X),Tint,Mat);
                F.P.Quad(F.V(X0,Z+Was.Y,0),F.V(X0,Z+Was.Y,Was.X),F.V(X0,Z+S.Y,S.X),F.V(X0,Z+S.Y,0),Tint,Mat);
                F.P.Quad(F.V(X1,Z+Was.Y,Was.X),F.V(X1,Z+Was.Y,0),F.V(X1,Z+S.Y,0),F.V(X1,Z+S.Y,S.X),Tint,Mat);
            }
            Was=S;First=false;
        }
    }
    void Tube(Z A,Z B,double R,uint32 Tint,int Mat=1,int N=8)const
    {
        const Z U=(B-A).GetSafeNormal(),S=Z::CrossProduct(U,FMath::Abs(U.Z)<.9?Z::UpVector:Z::ForwardVector).GetSafeNormal(),T=Z::CrossProduct(U,S);
        auto Ring=[&](int K){const double O=UE_TWO_PI*K/N;return S*(FMath::Cos(O)*R)+T*(FMath::Sin(O)*R);};
        for(int K=0;K<N;++K)F.P.Quad(A+Ring(K),A+Ring(K+1),B+Ring(K+1),B+Ring(K),Tint,Mat);
    }
    // Pipe on the wall between heights, with a collar at every joint.
    void Down(double X,double Z0,double Z1,double R,uint32 Tint)const
    {
        const double D=R+.09;
        Tube(F.V(X,Z0,D),F.V(X,Z1,D),R,Tint);
        if(Near)for(double H=Z0+.5;H<Z1;H+=2.1)
        {
            Tube(F.V(X,H-.06,D),F.V(X,H+.06,D),R*1.45,Iron);
            Bar(X-R*1.8,X+R*1.8,H-.035,H+.035,0,.09,Iron,1);
        }
    }

    enum EPane{Sash,Casement,Blind,Barred,Boarded};
    // One window. Reveal is how thick the wall reads. Lit is the lamp behind it.
    void Window(const FLaneHole& H,double Reveal,EPane Kind,double Lit,int Id,bool Hood=false,bool Shutters=false)const
    {
        const double W=H.X1-H.X0,X=(H.X0+H.X1)*.5,Z=(H.Z0+H.Z1)*.5,T=H.Z1-H.Z0,D=-Reveal;
        Jambs(H,D,0,C.Trim,0);
        F.Lantern(X,Z,W,T,D,Lit>0.?Lamp:Glass,Lit,Key(Seed,Id,33));
        if(!Near)return;
        if(H.Z0>3.)Weep(H,Id);
        // Dressed frame, heavier at the head, with a sill that throws a shadow.
        const double J=.15;
        if(C.Frame==0){Bar(H.X0-J,H.X0,H.Z0,H.Z1,0,.055,C.Trim);Bar(H.X1,H.X1+J,H.Z0,H.Z1,0,.055,C.Trim);}
        if(C.Frame==2){for(int S:{-1,1})Bar(X+S*(W*.5+.03)-.03,X+S*(W*.5+.03)+.03,H.Z0,H.Z1+.06,0,.03,C.Trim,4);Bar(H.X0,H.X1,H.Z1,H.Z1+.06,0,.03,C.Trim,4);}
        else if(C.Frame==1)
        {
            // Splayed stone head in five pieces, the middle one proud.
            for(int K=-2;K<=2;++K)
            {
                const double A0=X+(K-.5)*W/5.,A1=X+(K+.5)*W/5.,Sp=.055,Zt=H.Z1+(K?.3:.38),O=K?.05:.09;
                F.P.Quad(F.V(A0+.008,H.Z1,O),F.V(A1-.008,H.Z1,O),F.V(A1-.008+Sp*(K+.5),Zt,O),F.V(A0+.008+Sp*(K-.5),Zt,O),C.Trim,0);
                F.P.Quad(F.V(A0,H.Z1,0),F.V(A1,H.Z1,0),F.V(A1,H.Z1,O),F.V(A0,H.Z1,O),C.Trim,0);
                F.P.Quad(F.V(A0+Sp*(K-.5),Zt,O),F.V(A1+Sp*(K+.5),Zt,O),F.V(A1+Sp*(K+.5),Zt,0),F.V(A0+Sp*(K-.5),Zt,0),C.Trim,0);
            }
        }
        else Bar(H.X0-J-.05,H.X1+J+.05,H.Z1,H.Z1+.23,0,.085,C.Trim);
        Bar(H.X0-J-.09,H.X1+J+.09,H.Z0-.12,H.Z0,0,.17,C.Trim);
        if(Hood)Mould(H.X0-J-.12,H.X1+J+.12,H.Z1+.23,{V(.05,0),V(.24,.05),V(.24,.12),V(0,.2)},C.Trim);
        const double B=.055,O=D+.06;
        Bar(H.X0,H.X0+B,H.Z0,H.Z1,D,O,C.Wood,4);Bar(H.X1-B,H.X1,H.Z0,H.Z1,D,O,C.Wood,4);
        Bar(H.X0+B,H.X1-B,H.Z1-B,H.Z1,D,O,C.Wood,4);Bar(H.X0+B,H.X1-B,H.Z0,H.Z0+B*1.4,D,O,C.Wood,4);
        if(Kind==Casement)
        {
            Bar(X-.04,X+.04,H.Z0+B,H.Z1-B,D,O,C.Wood,4);
            for(int K=1;K<3;++K){const double Q=H.Z0+T*K/3.;Bar(H.X0+B,H.X1-B,Q-.014,Q+.014,D,D+.03,C.Wood,4);}
        }
        else
        {
            const double Q=H.Z0+T*.52;
            Bar(H.X0+B,H.X1-B,Q-.035,Q+.035,D,O+.03,C.Wood,4);
            Bar(X-.014,X+.014,Q,H.Z1-B,D,D+.03,C.Wood,4);
        }
        if(Kind==Blind)
        {
            // A salt blind pulled part way: somebody is hiding from the light.
            const double Q=H.Z0+T*(.18+.13*Dice(Id,4));
            Face(H.X0+B,H.X1-B,Q,H.Z1-B,D+.018,0xA8997A,5);
            Bar(H.X0+B,H.X1-B,Q-.03,Q,D,D+.04,0x5B4B38,4);
        }
        if(Kind==Barred)
        {
            const int N=FMath::Max(3,int(W/.17));
            for(int K=1;K<N;++K){const double Q=H.X0+W*K/N;Bar(Q-.013,Q+.013,H.Z0,H.Z1,-.09,-.06,Iron,1);}
            for(double Q:{H.Z0+T*.25,H.Z0+T*.75})Bar(H.X0,H.X1,Q-.02,Q+.02,-.1,-.05,Iron,1);
        }
        if(Kind==Boarded)for(int K=0;K<4;++K)
        {
            const double Q=H.Z0+T*(.13+.235*K),Tip=.04*(Dice(Id+K,5)-2);
            F.P.Quad(F.V(H.X0-.08,Q-.13+Tip,.03),F.V(H.X1+.08,Q-.13-Tip,.03),F.V(H.X1+.08,Q+.11-Tip,.03),F.V(H.X0-.08,Q+.11+Tip,.03),K%2?0x5A4632:0x6B553C,4);
        }
        if(Shutters)for(int S:{-1,1})
        {
            const double Edge=S<0?H.X0-J-.02:H.X1+J+.02,Leaf=W*.46,A=S<0?Edge-Leaf:Edge,E=S<0?Edge:Edge+Leaf;
            Bar(A,E,H.Z0-.02,H.Z1+.02,.02,.055,C.Wood,4);
            for(int K=0;K<7;++K){const double Q=H.Z0+.12+(T-.24)*(K+.5)/7.;Bar(A+.05,E-.05,Q-.05,Q+.03,.055,.085,C.Wood,4);}
        }
    }
    // Panelled door in a deep porch, up its own steps, with a lamp over it.
    void Door(double X,double W,double T,double Reveal,uint32 Leaf,int Steps,bool Double,int Number)const
    {
        const FLaneHole H{X-W*.5,X+W*.5,0,T};
        const double D=-Reveal,Light=T-.52;
        Jambs(H,D,0,C.Base,0);
        Face(H.X0,H.X1,Light,H.Z1,D,Lamp,2,.5);
        Bar(H.X0,H.X1,Light-.05,Light+.05,D,D+.09,C.Trim,4);
        const int Leaves=Double?2:1;
        for(int K=0;K<Leaves;++K)
        {
            const double A=H.X0+W*K/Leaves,B=H.X0+W*(K+1)/Leaves;
            Face(A,B,0,Light,D+.01,Leaf,4);
            if(!Near)continue;
            Bar(A+.02,A+.12,.02,Light-.05,D,D+.05,Leaf,4);Bar(B-.12,B-.02,.02,Light-.05,D,D+.05,Leaf,4);
            for(double Q:{.02,.92,1.62,Light-.17})Bar(A+.12,B-.12,Q,Q+.13,D,D+.05,Leaf,4);
            Bar(A+.12,B-.12,.15,.36,D+.01,D+.03,Copper,1);
            const double Pull=Double?(K?A+.16:B-.16):B-.17;
            // Thirty years of hands round the pull, and boots below it.
            Face(Pull-.055,Pull+.055,.7,1.66,D+.0515,LaneTone(Leaf,0x14110E,.3),4);Face(Pull-.055,Pull+.055,.84,1.5,D+.053,LaneTone(Leaf,0x14110E,.6),4);
            Face(A+.13,B-.13,.37,.6,D+.012,LaneTone(Leaf,0x6A5E4C,.4),4);
            Bar(Pull-.025,Pull+.025,.95,1.35,D+.055,D+.11,0xC08A4E,1);
        }
        if(!Near)return;
        for(int S=0;S<Steps;++S)
        {
            // Steps climb inside the porch. The pavement stays clear.
            const double Q=Reveal*S/FMath::Max(1,Steps);
            Bar(H.X0,H.X1,-.14,-.14+.14*(S+1)/Steps,D,-Q+.12,C.Base);
        }
        Bar(H.X0-.2,H.X0,0,T,0,.1,C.Trim);Bar(H.X1,H.X1+.2,0,T,0,.1,C.Trim);
        // Shoulders and sleeves have greased the posts.
        for(double Q:{H.X0-.1,H.X1+.1}){Face(Q-.085,Q+.085,.55,1.62,.102,LaneTone(C.Trim,0x2A241C,.1),0);Face(Q-.07,Q+.07,.8,1.42,.104,LaneTone(C.Trim,0x2A241C,.2),0);}
        Mould(H.X0-.34,H.X1+.34,T,{V(.1,0),V(.13,.18),V(.34,.26),V(.34,.36),V(0,.44)},C.Trim);
        F.EnamelNumber(Number,X,T-.26,.2,D+.02,Iron);
        LampOn(H.X1+.42,T-.35);
    }
    void LampOn(double X,double Z,double Reach=.42)const
    {
        Bar(X-.05,X+.05,Z-.12,Z+.12,0,.04,Iron,1);
        F.P.Beam(F.V(X,Z,.02),F.V(X,Z+.2,Reach),.035,Iron,1);
        // Soot where the flame has licked the wall for years.
        if(Near)F.P.Quad(F.V(X-.13,Z+.22,.008),F.V(X+.13,Z+.22,.008),F.V(X+.05,Z+.85,.008),F.V(X-.09,Z+.85,.008),LaneTone(C.Wall,0x14110E,.6),0);
        const FVector At=F.V(X,Z-.02,Reach);
        F.P.Beam(F.V(X,Z-.16,Reach),F.V(X,Z+.12,Reach),.16,Lamp,2,2.2);
        F.P.Beam(F.V(X,Z+.12,Reach),F.V(X,Z+.2,Reach),.23,Iron,1);
        F.P.Beam(F.V(X,Z-.2,Reach),F.V(X,Z-.16,Reach),.19,Iron,1);
        if(Burns)F.P.BlockData.Lanterns.Add(F.P.World(At+F.Out*Throw));
    }
    // Sagging cloth on two arms. Shade is bought, so a poor house patches it.
    void Awning(double X0,double X1,double Z,double Out,uint32 A,uint32 B,int Patch)const
    {
        const int N=FMath::Max(4,int((X1-X0)/.55)),M=4;
        auto At=[&](int I,int K)
        {
            const double T=double(K)/M,S=double(I)/N;
            const double Sag=.16*T*(1.-T)*4.*(.55+.45*FMath::Cos((S-.5)*6.))+.05*FMath::Sin(S*UE_PI*3.)*T;
            return F.V(X0+(X1-X0)*S,Z-.62*T-Sag,.03+Out*T);
        };
        for(int I=0;I<N;++I)
        {
            const uint32 Hue=I==Patch?0x7F715A:I%2?A:B;
            for(int K=0;K<M;++K)
            {
                F.P.Quad(At(I,K+1),At(I+1,K+1),At(I+1,K),At(I,K),Hue,5);
                if(Near)F.P.Quad(At(I,K),At(I+1,K),At(I+1,K+1),At(I,K+1),Hue,5);
            }
            const FVector L=At(I,M),R=At(I+1,M),Drop(0,0,.2+.05*(I%2)),Tip(0,0,.3+.05*(I%2));
            F.P.Quad(L-Drop,(L+R)*.5-Tip,(L+R)*.5,L,Hue,5);F.P.Quad((L+R)*.5-Tip,R-Drop,R,(L+R)*.5,Hue,5);
            if(Near){F.P.Quad(L,(L+R)*.5,(L+R)*.5-Tip,L-Drop,Hue,5);F.P.Quad((L+R)*.5,R,R-Drop,(L+R)*.5-Tip,Hue,5);}
        }
        F.P.Beam(At(0,M),At(N,M),.045,Iron,1);
        for(double X:{X0+.04,X1-.04})F.P.Beam(F.V(X,Z-1.1,.02),F.V(X,Z-.62,Out),.035,Iron,1);
    }
    // Shopfront: stall riser, slim bars, transom lights and a sign board with a lip.
    void Front(double X0,double X1,double T,double DoorX,double DoorW,int Number,uint32 Leaf)const
    {
        const double D=-.25,Riser=.62,Transom=T-1.05,Board=T-.62;
        TArray<FLaneHole> Lights;
        if(DoorX-DoorW*.5-.16>X0+.3)Lights.Add({X0,DoorX-DoorW*.5-.16,Riser,Board});
        if(DoorX+DoorW*.5+.16<X1-.3)Lights.Add({DoorX+DoorW*.5+.16,X1,Riser,Board});
        for(const auto& H:Lights)
        {
            Bar(H.X0,H.X1,0,Riser-.08,D,-.02,C.Base,2);
            Bar(H.X0,H.X1,Riser-.08,Riser,D,.1,C.Trim,4);
            // A shallow lit case behind the glass, so there is something to look into.
            const FLaneHole In{H.X0+.02,H.X1-.02,Riser,Transom};   // clear of the posts, or the two sides fight for the same place
            Jambs(In,-1.05,D,0x5A4028,4);
            Face(H.X0,H.X1,Riser,Transom,-1.05,0x8A6238,2,Warm);
            F.Lantern((H.X0+H.X1)*.5,(Transom+Board)*.5,H.X1-H.X0,Board-Transom,D,Lamp,.7,Key(Seed,int(H.X0*10),5),FMath::Max(2,int((H.X1-H.X0)/.6)));
            if(!Near)continue;
            const int N=FMath::Max(1,FMath::RoundToInt((H.X1-H.X0)/1.15));
            for(int K=0;K<=N;++K){const double Q=H.X0+(H.X1-H.X0)*K/N;Bar(Q-.028,Q+.028,Riser,Board,D-.02,D+.07,C.Wood,4);}
            Bar(H.X0,H.X1,Transom-.04,Transom+.04,D-.02,D+.08,C.Wood,4);
        }
        Door(DoorX,DoorW,T-.72,.95,Leaf,1,true,Number);
        Bar(X0,X1,Board,T,D,.05,C.Wood,4);
        // Posts either side of the door close the front to the pavement.
        for(int S:{-1,1})Bar(DoorX+S*(DoorW*.5+.08)-.09,DoorX+S*(DoorW*.5+.08)+.09,0,Board,D,.02,C.Wood,4);
    }
    void Board(double X0,double X1,double Z,double Tall,const TCHAR* Name,uint32 Back,uint32 Ink)const
    {
        Bar(X0,X1,Z,Z+Tall,0,.11,Back,4);
        if(Near)Mould(X0-.05,X1+.05,Z+Tall,{V(.11,0),V(.3,.07),V(.3,.14),V(0,.22)},C.Trim,4);
        Write(Name,(X0+X1)*.5,Z+Tall*.5,X1-X0-.4,Tall*.86,.135,Ink,.0,1);
    }
    // Letters on any wall, not only the one that faces the street.
    void Write(const TCHAR* Text,double X,double Z,double Width,double Size,double D,uint32 Ink,double Glow=0.,int Font=0)const
    {
        if(!Near)return;
        auto& P=F.P;const V Base=P.Base,Axis=P.XAxis;
        const FVector At=F.V(X,0,D);
        const V Foot=P.Map(V(At)),To=P.Map(V(At+F.Across));
        P.Base=Foot;P.XAxis=To-Foot;
        Type(P,Text,Font,0,0,Z,Width,Size,Ink,Glow);
        P.Base=Base;P.XAxis=Axis;
    }
    // Hanging sign, square to the wall, read at 25 m from both ends of the lane.
    void Blade(double X,double Z,double W,double T,const TCHAR* Word,uint32 Back,uint32 Ink,int Font=0)const
    {
        const FVector Foot=F.V(X,0,.32);
        F.P.Beam(F.V(X,Z+T*.5+.12,0),F.V(X,Z+T*.5+.12,W+.42),.05,Iron,1);
        F.P.Beam(F.V(X,Z+T*.5+.62,0),F.V(X,Z+T*.5+.12,W+.2),.03,Iron,1);
        for(int S:{-1,1})
        {
            const FStreetElevation E{F.P,Foot+F.Across*(S*.045)+F.Out*(W*.5),F.Out*double(-S),F.Across*double(S),W};
            const FLaneWall G{E,C,Seed,Near};
            G.Bar(-W*.5,W*.5,Z-T*.5,Z+T*.5,-.045,0,Back,4);
            G.Bar(-W*.5-.03,W*.5+.03,Z+T*.5-.04,Z+T*.5+.03,-.045,.02,Copper,1);
            G.Bar(-W*.5-.03,W*.5+.03,Z-T*.5-.03,Z-T*.5+.04,-.045,.02,Copper,1);
            // Down the blade, one letter over another.
            int N=0;for(const TCHAR* Q=Word;*Q;++Q)++N;
            for(int K=0;K<N;++K)
            {
                TCHAR One[2]={Word[K],0};
                G.Write(One,0,Z+T*.5-.1-(T-.2)*(K+.5)/N,W*.86,(T-.2)/N*1.05,.012,Ink,.25,Font);
            }
        }
    }
    void Balcony(double X,double Z,double W,double Out,double Knee=.75)const
    {
        Bar(X-W*.5,X+W*.5,Z-.16,Z,0,Out,C.Trim);
        for(double Q:{X-W*.5+.2,X+W*.5-.2})
            F.P.Quad(F.V(Q-.07,Z-.16,Out*.85),F.V(Q-.07,Z-Knee,.0),F.V(Q+.07,Z-Knee,.0),F.V(Q+.07,Z-.16,Out*.85),C.Trim,0);
        if(!Near)return;
        const int N=int(W/.13);
        for(int K=0;K<=N;++K){const double Q=X-W*.5+W*K/N;F.P.Beam(F.V(Q,Z,Out-.04),F.V(Q,Z+.95,Out-.04),.018,Iron,1);}
        for(int S:{-1,1})for(int K=0;K<4;++K)F.P.Beam(F.V(X+S*W*.5,Z,Out*K/4.),F.V(X+S*W*.5,Z+.95,Out*K/4.),.018,Iron,1);
        F.P.Beam(F.V(X-W*.5,Z+.97,Out-.04),F.V(X+W*.5,Z+.97,Out-.04),.05,Iron,1);
        for(int S:{-1,1})F.P.Beam(F.V(X+S*W*.5,Z+.97,0),F.V(X+S*W*.5,Z+.97,Out-.04),.05,Iron,1);
    }
};

// ---- Roofs. Local metres of the lot, as in FPen: X along the front, Y into the block. ----
struct FLaneRoof
{
    FPen& P;
    const FLaneCoat& C;
    bool Near;
    static constexpr uint32 Iron=0x23282A,Copper=0x8E5B36,Tar=0x26282A;
    void Tube(Z A,Z B,double R,uint32 Tint,int Mat=1,int N=8,double R2=-1.)const
    {
        if(R2<0.)R2=R;
        const Z U=(B-A).GetSafeNormal(),S=Z::CrossProduct(U,FMath::Abs(U.Z)<.9?Z::UpVector:Z::ForwardVector).GetSafeNormal(),T=Z::CrossProduct(U,S);
        auto Ring=[&](int K,double Q){const double O=UE_TWO_PI*K/N;return S*(FMath::Cos(O)*Q)+T*(FMath::Sin(O)*Q);};
        for(int K=0;K<N;++K)
        {
            if(R2<.001)P.Quad(A+Ring(K,R),A+Ring(K+1,R),B,B,Tint,Mat);
            else P.Quad(A+Ring(K,R),A+Ring(K+1,R),B+Ring(K+1,R2),B+Ring(K,R2),Tint,Mat);
        }
    }
    void Lid(const TArray<V>& Ring,double H,uint32 Tint,int Mat)const
    {
        for(int K=1;K+1<Ring.Num();K+=2)
        {
            const V E=K+2<Ring.Num()?Ring[K+2]:Ring[K+1];
            P.Quad(Z(Ring[0],H),Z(Ring[K],H),Z(Ring[K+1],H),Z(E,H),Tint,Mat);
        }
    }
    static TArray<V> Inset(const TArray<V>& Ring,double By)
    {
        // Every corner moves along its bisector so each edge comes in by the same amount.
        TArray<V> Out;
        for(int K=0;K<Ring.Num();++K)
        {
            const V A=Ring[(K+Ring.Num()-1)%Ring.Num()],B=Ring[K],D=Ring[(K+1)%Ring.Num()];
            const V N0=Left((B-A).GetSafeNormal()),N1=Left((D-B).GetSafeNormal());
            Out.Add(B+(N0+N1)*(By/(1.+Dot(N0,N1))));
        }
        return Out;
    }
    void Skirt(const TArray<V>& A,double H0,const TArray<V>& B,double H1,uint32 Tint,int Mat)const
    {
        for(int K=0;K<A.Num();++K){const int M=(K+1)%A.Num();P.Quad(Z(A[K],H0),Z(A[M],H0),Z(B[M],H1),Z(B[K],H1),Tint,Mat);}
    }
    // Low wall round a flat roof, with a coping.
    void Parapet(const TArray<V>& Ring,double H,double Tall,uint32 Wall)const
    {
        const auto In=Inset(Ring,.24),Lip=Inset(Ring,-.09),Back=Inset(Ring,.33);
        Skirt(Ring,H,Ring,H+Tall,Wall,0);
        for(int K=0;K<In.Num();++K){const int M=(K+1)%In.Num();P.Quad(Z(In[M],H),Z(In[K],H),Z(In[K],H+Tall),Z(In[M],H+Tall),Wall,0);}
        Skirt(Lip,H+Tall,Lip,H+Tall+.13,C.Trim,0);
        Skirt(Lip,H+Tall+.13,Back,H+Tall+.17,C.Trim,0);
        for(int K=0;K<In.Num();++K){const int M=(K+1)%In.Num();P.Quad(Z(Back[M],H+Tall),Z(Back[K],H+Tall),Z(Back[K],H+Tall+.17),Z(Back[M],H+Tall+.17),C.Trim,0);
            P.Quad(Z(Ring[M],H+Tall),Z(Ring[K],H+Tall),Z(Lip[K],H+Tall),Z(Lip[M],H+Tall),C.Trim,0);}
        Lid(Ring,H+.02,Tar,0);
    }
    // Wind scoop: a shaft with a hooded mouth. All of them face the same way.
    void Scoop(double X,double Y,double H,double W,double Tall,uint32 Skin)const
    {
        const V World=HallLane::Wind,D(Dot(World,P.XAxis),Dot(World,Left(P.XAxis))),S=Left(D);
        const V O(X,Y);
        auto Q=[&](double Along,double Side,double Up){return Z(O+D*Along+S*Side,H+Up);};
        const double R=W*.5;
        // Shaft.
        for(int K=0;K<4;++K)
        {
            const V A(K==0||K==3?R:-R,K<2?R:-R),B((K+1)%4==0||(K+1)%4==3?R:-R,(K+1)%4<2?R:-R);
            P.Quad(Q(A.X,A.Y,0),Q(B.X,B.Y,0),Q(B.X,B.Y,Tall),Q(A.X,A.Y,Tall),Skin,4);
        }
        // Hood: the back wall climbs and curls forward over the mouth.
        const V Curl[]={V(-R,0),V(-R*1.05,W*.55),V(-R*.55,W*1.0),V(R*.35,W*1.2),V(R*1.5,W*1.12)};
        for(int K=0;K<4;++K)
        {
            const V A=Curl[K],B=Curl[K+1];
            P.Quad(Q(A.X,R*1.08,Tall+A.Y),Q(A.X,-R*1.08,Tall+A.Y),Q(B.X,-R*1.08,Tall+B.Y),Q(B.X,R*1.08,Tall+B.Y),Skin,4);
            P.Quad(Q(A.X,-R*1.02,Tall+A.Y),Q(A.X,R*1.02,Tall+A.Y),Q(B.X,R*1.02,Tall+B.Y),Q(B.X,-R*1.02,Tall+B.Y),0x1B1D1E,4);
            for(int T:{-1,1})
            {
                const Z Low0=Q(A.X,T*R*1.05,Tall),Low1=Q(FMath::Min(B.X,R),T*R*1.05,Tall),Top1=Q(B.X,T*R*1.05,Tall+B.Y),Top0=Q(A.X,T*R*1.05,Tall+A.Y);
                if(T>0)P.Quad(Low0,Top0,Top1,Low1,Skin,4);else P.Quad(Low0,Low1,Top1,Top0,Skin,4);
                if(T>0)P.Quad(Low0,Low1,Top1,Top0,0x1B1D1E,4);else P.Quad(Low0,Top0,Top1,Low1,0x1B1D1E,4);
            }
        }
        if(!Near)return;
        for(double U:{.04,Tall*.5,Tall-.04})for(int K=0;K<4;++K)
        {
            const double G=R+.03;const V A(K==0||K==3?G:-G,K<2?G:-G),B((K+1)%4==0||(K+1)%4==3?G:-G,(K+1)%4<2?G:-G);
            P.Beam(Q(A.X,A.Y,U),Q(B.X,B.Y,U),.07,Copper,1);
        }
    }
    void Stack(double X,double Y,double H,double Tall,int Pots,uint32 Tint)const
    {
        const double W=.42+.34*Pots;
        P.Box(X,Y,H+Tall*.5,W,.62,Tall,P.Skins?LaneTone(0x6B3B2C,0x1C1713,.35):Tint,FPen::BareBrick);P.Box(X,Y,H+Tall-.12,W+.16,.78,.2,C.Trim,0);
        for(int K=0;K<Pots;++K)
        {
            const double U=X+(K-(Pots-1)*.5)*.36;
            Tube(Z(U,Y,H+Tall-.02),Z(U,Y,H+Tall+.55+.12*(K%2)),.13,0x7A4A34,0,8,.1);
        }
    }
    // Condenser: a row of fins over a drip tray, where the street's water starts.
    void Condenser(double X,double Y,double H,double W,double D,double Tall)const
    {
        P.Box(X,Y,H+.28,W+.2,D+.2,.12,Iron,1);
        for(int A:{-1,1})for(int B:{-1,1})P.Box(X+A*W*.45,Y+B*D*.42,H+.12,.09,.09,.26,Iron,1);
        const int N=Near?FMath::Max(5,int(W/.2)):4;
        for(int K=0;K<N;++K)P.Box(X+W*((K+.5)/N-.5),Y,H+.34+Tall*.5,Near?.045:W/N*.6,D,Tall,K%5==3?0x6E4B34:0x5E7A70,1);
        Tube(Z(X-W*.5-.1,Y,H+.4+Tall),Z(X+W*.5+.1,Y,H+.4+Tall),.11,Copper);
    }
    void Tank(double X,double Y,double H,double R,double Tall)const
    {
        for(int K=0;K<4;++K)P.Box(X+(K%2?R:-R)*.62,Y+(K/2?R:-R)*.62,H+.6,.12,.12,1.2,Iron,1);
        const int N=Near?16:8;
        Tube(Z(X,Y,H+1.1),Z(X,Y,H+1.1+Tall),R,0x5B4A38,4,N);
        Tube(Z(X,Y,H+1.1+Tall),Z(X,Y,H+1.5+Tall),R*1.06,0x3C4643,1,N,0.);
        TArray<V> Ring;for(int K=0;K<N;++K)Ring.Add(V(X+R*FMath::Cos(-UE_TWO_PI*K/N),Y+R*FMath::Sin(-UE_TWO_PI*K/N)));
        Lid(Ring,H+1.1,0x2A2622,4);
        if(Near)for(double U:{.15,.5,.85})Tube(Z(X,Y,H+1.08+Tall*U),Z(X,Y,H+1.13+Tall*U),R*1.02,Iron,1,N);
    }
};

struct FLaneHouse
{
    FPen& P;const FLot& L;int Tier;
    FLaneCoat C;
    TArray<V> Ring;       // footprint, walls outward to the right of travel
    TArray<FStreetElevation> Sides;
    bool Near()const{return Tier==2;}
    FLaneHouse(FPen& Pen,const FLot& Lot,int Detail,FLaneCoat Coat,double CutRight=0.,double CutLeft=0.):P(Pen),L(Lot),Tier(Detail),C(Coat)
    {
        const double A=L.Width*.5,D=L.Depth;
        if(CutLeft>0.){Ring.Add(V(-A,CutLeft));Ring.Add(V(-A+CutLeft,0));}else Ring.Add(V(-A,0));
        if(CutRight>0.){Ring.Add(V(A-CutRight,0));Ring.Add(V(A,CutRight));}else Ring.Add(V(A,0));
        Ring.Add(V(A,D));Ring.Add(V(-A,D));Walls();
    }
    FLaneHouse(FPen& Pen,const FLot& Lot,int Detail,FLaneCoat Coat,const TArray<V>& Shape):P(Pen),L(Lot),Tier(Detail),C(Coat),Ring(Shape){Walls();}
    void Walls()
    {
        for(int K=0;K<Ring.Num();++K)
        {
            const V S=Ring[K],E=Ring[(K+1)%Ring.Num()],X=(E-S).GetSafeNormal();
            Sides.Add(FStreetElevation{P,FVector((S+E)*.5,0.),FVector(X,0.),FVector(-Left(X),0.),(E-S).Size()});
        }
    }
    // Footing below the pavement on a slope. It follows the walls, cut corners included.
    void Foot()const{for(const auto& E:Sides)P.Quad(E.V(-E.Width*.5,-2.1,0),E.V(E.Width*.5,-2.1,0),E.V(E.Width*.5,0,0),E.V(-E.Width*.5,0,0),0x3C3833,0);}
    FLaneWall On(int Side)const{return FLaneWall{Sides[Side],C,L.Seed+Side*7,Near()};}
    // A plain party or back wall with a few small windows above the neighbour.
    void Plain(int Side,double H,double Above,int Columns,uint32 Tint)const
    {
        const FLaneWall W=On(Side);const double A=Sides[Side].Width*.5;
        TArray<FLaneHole> Holes;
        for(double Q=Above;Q+2.2<H && Columns>0;Q+=3.6)for(int K=0;K<Columns;++K)
        {
            const double X=(K+.5-Columns*.5)*(2.*A/Columns);
            Holes.Add({X-.42,X+.42,Q+.9,Q+2.3});
        }
        W.Wall(-A,A,0,H,Holes,Tint,0);
        for(int K=0;K<Holes.Num();++K)W.Window(Holes[K],.22,K%4==1?FLaneWall::Boarded:FLaneWall::Sash,W.Dice(K+50,9)==0?.7:0.,K+50);
    }
};

// ---- The fronts. Rows on the page in Docs/Streets/FirstStreet.md, in order. ----
// 21, a tenement. Three steps up into a deep porch, one balcony, shade cloth on the roof.
static void LaneRake(const FLaneHouse& H)
{
    const FLaneWall W=H.On(0);const double T=3.75+3.6*3.;
    TArray<FLaneHole> Holes;
    Holes.Add({-1.95,-.75,0,3.05});                       // porch
    Holes.Add({.65,2.05,1.15,2.75});
    Holes.Add({-1.95,-.85,4.55,6.45});Holes.Add({.7,1.95,3.95,6.45});   // balcony door
    Holes.Add({-1.95,-.85,8.15,9.95});Holes.Add({.75,1.85,8.15,9.95});
    Holes.Add({-1.95,-.85,11.75,13.35});Holes.Add({.75,1.85,11.75,13.35});
    W.Wall(-3.2,3.2,0,T,Holes,H.C.Wall);
    W.Door(-1.35,1.2,3.05,.95,H.C.Wood,3,false,H.L.Number);
    W.Window(Holes[1],.36,FLaneWall::Barred,0,1);
    W.Window(Holes[2],.36,FLaneWall::Blind,0,2,true);W.Window(Holes[3],.36,FLaneWall::Casement,.55,3);
    W.Window(Holes[4],.36,FLaneWall::Sash,0,4,false,true);W.Window(Holes[5],.36,FLaneWall::Blind,0,5,false,true);
    W.Window(Holes[6],.36,FLaneWall::Boarded,0,6);W.Window(Holes[7],.36,FLaneWall::Sash,0,7);
    if(H.Near())
    {
        W.Bar(-3.2,-2.15,0,.62,0,.09,H.C.Base);W.Bar(-.55,3.2,0,.62,0,.09,H.C.Base);
        W.Mould(-3.2,3.2,3.42,{V(.05,0),V(.12,.05),V(.12,.24),V(0,.3)},H.C.Trim);
        W.Balcony(1.32,3.92,2.1,.95);
        W.Down(2.85,.9,T+.4,.075,FLaneWall::Copper);
        W.Soot(-3.2,3.2,T-.3,.8,H.C.Wall);W.Age(-3.2,2.55,3.9,T-.5,Holes,6,2,3);W.Fallen(-.5,2.45,.6,2.3,1,Holes,1);W.Fallen(-3.15,-2.2,.6,2.,-1,Holes,2);
        W.Bill(.12,1.95,.52,.72,TEXT("ROOMS"),TEXT("NO CUPS"),TEXT("NO DOGS"),1);W.Vent(1.3,.36,.55,.2);
        W.Tube(W.F.V(.15,-.3,.33),W.F.V(.15,.56,.33),.2,0x4A4D4A,1,12);W.Tube(W.F.V(.15,.56,.33),W.F.V(.15,.64,.33),.22,FLaneWall::Iron,1,12);W.F.P.Beam(W.F.V(.15,.64,.33),W.F.V(.15,.68,.33),.34,0x3A3F3D,1);
        // The house tank hangs where the queue can see its gauge.
        W.Bar(2.48,3.14,.55,1.35,0,.34,FLaneWall::Verdigris,1);W.Face(2.6,3.02,.85,1.15,.345,0xD9C79A,2,.12);
    }
    W.Mould(-3.2,3.2,T-.3,{V(0,0),V(.1,.06),V(.16,.2),V(.42,.3),V(.42,.44),V(0,.5)},H.C.Trim);
    H.Plain(1,T,8.4,3,H.C.Wall);H.Plain(2,T,.6,2,H.C.Wall);H.Plain(3,T,.6,3,H.C.Wall);
    const FLaneRoof R{H.P,H.C,H.Near()};
    R.Parapet(H.Ring,T+.2,.75,H.C.Wall);
    // Patched cloth over the drying floor.
    const double Z0=T+.3;
    for(double X:{-2.5,2.5})for(double Y:{.7,5.4})H.P.Beam({X,Y,Z0},{X,Y,Z0+(Y<1?2.3:2.9)},.07,0x4A3A2A,4);
    for(int K=0;K<5;++K)
    {
        const double A=-2.5+K,B=A+1.;const uint32 Hue=K==3?0x8B8069:K%2?0x6E3A2C:0x9A6B3C;
        auto Q=[&](double X,double Y){return Z(X,Y,Z0+2.3+.6*(Y-.7)/4.7-.28*FMath::Sin(UE_PI*(Y-.7)/4.7)-.1*FMath::Cos(X*1.3));};
        for(int J=0;J<4;++J){const double Y0=.7+4.7*J/4,Y1=.7+4.7*(J+1)/4;
            H.P.Quad(Q(A,Y0),Q(B,Y0),Q(B,Y1),Q(A,Y1),Hue,5);if(H.Near())H.P.Quad(Q(A,Y1),Q(B,Y1),Q(B,Y0),Q(A,Y0),Hue,5);}
        H.P.Quad(Q(A,.7)-Z(0,0,.35),Q(B,.7)-Z(0,0,.35),Q(B,.7),Q(A,.7),Hue,5);
    }
    R.Condenser(.9,9.2,Z0,2.8,1.1,1.25);R.Stack(-2.4,8.2,Z0,1.9,2,H.C.Wall);
}
// 23, tea by the cup. The widest front, an awning, and a great scoop to cool the urns.
static void LaneTea(const FLaneHouse& H)
{
    const FLaneWall W=H.On(0);const double G=4.2,T=G+.1+3.6*2.;
    W.Bar(-4.7,-4.42,0,G,-.9,.1,H.C.Trim,2);W.Bar(4.42,4.7,0,G,-.9,.1,H.C.Trim,2);
    W.Front(-4.42,4.42,G,0,1.7,H.L.Number,0x3B1F1A);
    W.Awning(-4.35,-1.05,3.62,1.45,0x8C3B2A,0xB9A47C,3);W.Awning(1.05,4.35,3.62,1.45,0x8C3B2A,0xB9A47C,-1);
    W.Board(-4.6,4.6,G,.62,TEXT("TEA BY THE CUP"),0x1D3532,0xE2C58B);
    TArray<FLaneHole> Holes;
    Holes.Add({-1.7,1.7,5.75,7.75});Holes.Add({-3.75,-2.65,5.75,7.65});Holes.Add({2.65,3.75,5.75,7.65});
    Holes.Add({-1.3,1.3,9.2,10.75});Holes.Add({-3.7,-2.7,9.2,10.65});Holes.Add({2.7,3.7,9.2,10.65});
    W.Wall(-4.7,4.7,G,T,Holes,H.C.Wall);
    W.Window(Holes[0],.3,FLaneWall::Casement,.6,1,true);W.Window(Holes[1],.3,FLaneWall::Sash,0,2);W.Window(Holes[2],.3,FLaneWall::Blind,0,3);
    W.Window(Holes[3],.3,FLaneWall::Casement,0,4);W.Window(Holes[4],.3,FLaneWall::Sash,0,5,false,true);W.Window(Holes[5],.3,FLaneWall::Sash,0,6,false,true);
    if(H.Near())
    {
        W.Bar(-4.7,-4.35,G+.7,T-.3,0,.09,H.C.Trim);W.Bar(4.35,4.7,G+.7,T-.3,0,.09,H.C.Trim);
        W.Mould(-4.7,4.7,8.35,{V(0,0),V(.1,.04),V(.1,.2),V(0,.26)},H.C.Trim);
        W.Soot(-4.35,4.35,T-.25,.6,H.C.Wall);W.Age(-4.35,4.35,G+.95,T-.45,Holes,4,1,3);
        // Urns in the window and cups on two shelves. One gap: today's ration is short.
        for(int S:{-1,1})
        {
            for(int K=0;K<3;++K)
            {
                const double X=S*(1.75+K*.95);
                W.Tube(W.F.V(X,.66,-.62),W.F.V(X,1.12,-.62),.2,FLaneWall::Copper,1,10);W.Tube(W.F.V(X,1.12,-.62),W.F.V(X,1.22,-.62),.1,FLaneWall::Copper,1,8);
                W.F.P.Beam(W.F.V(X,.82,-.44),W.F.V(X,.82,-.32),.05,FLaneWall::Copper,1);
            }
            for(double Q:{1.62,2.12})
            {
                W.Bar(S<0?-4.4:1.05,S<0?-1.05:4.4,Q-.04,Q,-.95,-.62,0x4B3524,4);
                for(int K=0;K<13;++K)if(!(S>0 && Q>2. && K>6 && K<11))
                    W.Tube(W.F.V(S*(1.25+K*.25),Q,-.75),W.F.V(S*(1.25+K*.25),Q+.13,-.75),.06,K%4?0xC9BFA6:0x4C7A6C,2,6);
            }
        }
        W.Blade(-4.5,6.6,.62,2.1,TEXT("TEA"),0x1D3532,0xE8C98E);
    }
    W.Mould(-4.7,4.7,T-.25,{V(0,0),V(.12,.08),V(.12,.24),V(.4,.36),V(.4,.5),V(0,.58)},H.C.Trim);
    H.Plain(1,T,.6,0,H.C.Wall);H.Plain(2,T,.6,3,H.C.Wall);H.Plain(3,T,.6,0,H.C.Wall);
    const FLaneRoof R{H.P,H.C,H.Near()};
    const auto In=FLaneRoof::Inset(H.Ring,1.25);
    R.Skirt(H.Ring,T+.3,In,T+2.1,0x34423F,FPen::SlateTile);R.Lid(In,T+2.1,FLaneRoof::Tar,0);
    for(int K=0;K<4;++K)H.P.Beam(Z(In[K],T+2.1),Z(In[(K+1)%4],T+2.1),.13,FLaneRoof::Copper,1);
    R.Scoop(-.2,3.2,T+1.9,2.1,2.3,0x5C4A3A);
    R.Stack(3.1,7.5,T+1.9,1.7,3,H.C.Wall);R.Tank(-2.4,8.6,T+2.1,1.05,1.5);
}
// 25, the valve mender. The cart door decided the front. A hoist climbs over it.
static void LaneValve(const FLaneHouse& H)
{
    const FLaneWall W=H.On(0);const double G=4.8,T=G+3.4*3.;
    TArray<FLaneHole> Holes;
    Holes.Add({-1.05,2.15,0,3.75});Holes.Add({-2.75,-1.75,1.5,3.1});
    for(int K=0;K<3;++K){const double Q=G+.35+3.4*K;Holes.Add({-.25,1.35,Q,Q+2.35});Holes.Add({-2.7,-1.6,Q+.75,Q+2.25});}
    W.Wall(-3.2,3.2,0,T,Holes,H.C.Wall);
    W.Jambs(Holes[0],-.55,0,H.C.Base,0);
    // Two strap-hinged leaves, one standing open a hand's breadth on a lit floor.
    W.Face(-1.05,2.15,0,3.75,-.55,0x120F0D,4);W.Face(.5,.62,0,3.6,-.54,FLaneWall::Lamp,2,.9);
    for(int S:{0,1})
    {
        const double A=S?.62:-1.05,B=S?2.15:.5;
        W.Bar(A,B,.04,3.7,-.5,-.42,H.C.Wood,4);
        if(H.Near())
        {
            for(int K=1;K<6;++K){const double X=A+(B-A)*K/6.;W.Bar(X-.012,X+.012,.04,3.7,-.42,-.405,0x15120F,4);}
            for(double Q:{.5,1.9,3.2})W.Bar(A,B,Q-.06,Q+.06,-.42,-.39,FLaneWall::Iron,1);
        }
    }
    W.Window(Holes[1],.18,FLaneWall::Barred,.5,1);
    for(int K=0;K<3;++K)
    {
        const auto& D=Holes[2+K*2];
        W.Jambs(D,-.25,0,H.C.Base,0);W.Face(D.X0,D.X1,D.Z0,D.Z1,-.25,H.C.Wood,4);
        if(H.Near())
        {
            W.Bar(.53,.57,D.Z0,D.Z1,-.25,-.21,FLaneWall::Iron,1);
            for(double Q:{.5,1.85})W.Bar(D.X0+.05,D.X1-.05,D.Z0+Q-.05,D.Z0+Q+.05,-.25,-.2,FLaneWall::Iron,1);
            W.Bar(D.X0-.12,D.X1+.12,D.Z0-.14,D.Z0,0,.3,H.C.Base);W.Bar(D.X0-.12,D.X1+.12,D.Z1,D.Z1+.2,0,.08,H.C.Trim);
        }
        W.Window(Holes[3+K*2],.18,K==1?FLaneWall::Boarded:FLaneWall::Casement,K==2?.5:0.,3+K);
    }
    // Iron beam over the door, the reason the wall above can be stone.
    W.Bar(-1.5,2.6,3.75,4.15,0,.14,FLaneWall::Iron,1);
    if(H.Near())
    {
        for(int K=0;K<11;++K)W.Bar(-1.4+K*.39,-1.34+K*.39,3.92,3.98,.14,.17,FLaneWall::Copper,1);
        W.Bar(-3.2,-1.2,0,.9,0,.1,H.C.Base);W.Bar(2.3,3.2,0,.9,0,.1,H.C.Base);
        W.Bar(-1.3,-1.05,0,.8,0,.3,H.C.Base);W.Bar(2.15,2.4,0,.8,0,.3,H.C.Base);   // wheel guards
        // Patched sheet iron over the worst of the damp.
        for(int K=0;K<9;++K)W.Bar(1.6+K*.17,1.7+K*.17,G+3.9,G+6.6,0,.07,K%4==2?0x6B4632:0x555B58,1);
        W.Soot(-3.2,3.2,T-.12,1.,H.C.Wall);W.Soot(-3.2,3.2,3.7,.35,H.C.Wall);W.Age(-2.85,3.2,4.9,T-.4,Holes,5,3,3);
        W.Bill(2.72,2.05,.5,.7,TEXT("HANDS"),TEXT("WANTED"),TEXT("BOTH OF THEM"),2);
        // Bodies waiting to be seated, stacked where a cart cannot reach.
        for(int K=0;K<5;++K){const double X=-2.75+(K%3)*.34+(K>2?.17:0.),Q=.02+(K>2?.3:0.);W.Tube(W.F.V(X,Q,.32),W.F.V(X,Q+.28,.32),.13,K%2?0x6B4632:0x555B58,1,10);W.Tube(W.F.V(X,Q+.11,.14),W.F.V(X,Q+.11,.5),.06,FLaneWall::Copper,1,8);}
        W.LampOn(2.5,3.3,.6);      // the cart door had none, and the front was black
        W.Write(TEXT("VALVES SEATED"),.55,4.47,5.6,.5,.02,0xC7B78F);
        W.Blade(-2.95,5.9,.5,1.9,TEXT("VALVE"),0x3A2A20,0xD6B273);
        W.Down(-3.02,.2,T,.06,FLaneWall::Copper);
    }
    // Hoist beam, block and chain.
    const FStreetElevation& F=W.F;
    H.P.Beam(F.V(.55,T+.3,-1.2),F.V(.55,T+.3,1.35),.2,FLaneWall::Iron,1);H.P.Beam(F.V(.55,T-.6,.05),F.V(.55,T+.2,1.),.1,FLaneWall::Iron,1);
    W.Tube(F.V(.43,T+.02,1.15),F.V(.67,T+.02,1.15),.2,FLaneWall::Copper,1,10);
    H.P.Beam(F.V(.55,T,1.15),F.V(.55,5.6,1.15),.035,FLaneWall::Iron,1);H.P.Beam(F.V(.55,5.15,1.15),F.V(.55,5.6,1.15),.12,FLaneWall::Copper,1);
    W.Mould(-3.2,3.2,T-.12,{V(0,0),V(.12,.05),V(.12,.22),V(0,.28)},H.C.Trim);
    H.Plain(1,T,8.4,2,H.C.Wall);H.Plain(2,T,.6,2,H.C.Wall);H.Plain(3,T,8.4,2,H.C.Wall);
    // North lights: glass on the shade side, sheet on the sun side.
    const FLaneRoof R{H.P,H.C,H.Near()};
    R.Lid(H.Ring,T,FLaneRoof::Tar,0);
    for(int K=0;K<4;++K)
    {
        const double Y=.05+K*3.7,E=Y+3.7,X=3.2,Up=T+2.1;
        H.P.Quad({-X,Y,T+.1},{X,Y,T+.1},{X,Y+.55,Up},{-X,Y+.55,Up},K==0?0x3E4644:0x3B4B4C,K==0?4:2);
        H.P.Quad({-X,Y+.55,Up},{X,Y+.55,Up},{X,E,T+.1},{-X,E,T+.1},0x4A4038,1);
        H.P.Quad({-X,E,T+.1},{-X,Y,T+.1},{-X,Y+.55,Up},{-X,Y+.55,Up},H.C.Wall,0);H.P.Quad({X,Y,T+.1},{X,E,T+.1},{X,Y+.55,Up},{X,Y+.55,Up},H.C.Wall,0);
        if(H.Near())for(int J=0;J<=5;++J)H.P.Beam({-X+J*2.*X/5.,Y-.02,T+.1},{-X+J*2.*X/5.,Y+.53,Up},.07,FLaneWall::Iron,1);
    }
    R.Tube({2.35,4.2,T},{2.35,4.2,T+5.6},.34,0x4E3A30,1,10);R.Tube({2.35,4.2,T+5.5},{2.35,4.2,T+5.9},.46,FLaneWall::Iron,1,10);
}
// 27, lamp oil and candles. A bay window hangs over the shop.
static void LaneCandle(const FLaneHouse& H)
{
    const FLaneWall W=H.On(0);const double G=4.2,T=G+.1+3.6*2.;
    W.Bar(-3.7,-3.45,0,G,-.9,.09,H.C.Trim);W.Bar(3.45,3.7,0,G,-.9,.09,H.C.Trim);
    W.Front(-3.45,3.45,G,1.75,1.4,H.L.Number,0x2C3E3B);
    W.Awning(-3.35,.8,3.62,1.25,0x5F6B4E,0xA8946B,5);
    W.Board(-3.6,3.6,G,.55,TEXT("OIL & CANDLES"),0x3A2A1C,0xE2C58B);
    TArray<FLaneHole> Holes;
    Holes.Add({-2.6,.6,5.15,10.6});Holes.Add({1.65,2.75,5.6,7.5});Holes.Add({1.65,2.75,9.1,10.7});
    W.Wall(-3.7,3.7,G,T,Holes,H.C.Wall);
    W.Window(Holes[1],.28,FLaneWall::Sash,0,1,true);W.Window(Holes[2],.28,FLaneWall::Blind,0,2);
    // The bay: two floors, three faces, on a stepped corbel.
    const double X0=-2.6,X1=.6,Out=.78,Cut=.62;
    const V Foot[]={V(X0,0),V(X0+Cut,-Out),V(X1-Cut,-Out),V(X1,0)};
    for(int K=0;K<3;++K)
    {
        const V A=Foot[K],B=Foot[K+1],X=(B-A).GetSafeNormal();const double Half=(B-A).Size()*.5;
        const FStreetElevation E{H.P,FVector((A+B)*.5,0.),FVector(X,0.),FVector(-Left(X),0.),Half*2.};
        const FLaneWall Q{E,H.C,H.L.Seed+K,H.Near()};
        const int N=K==1?2:1;TArray<FLaneHole> Lights;
        for(int J=0;J<2;++J)for(int M=0;M<N;++M){const double C0=(M+.5)/N*2.*Half-Half,R=Half/N-.13;Lights.Add({C0-R,C0+R,5.75+J*3.,7.6+J*3.});}
        Q.Wall(-Half,Half,5.2,11.0,Lights,H.C.Wood,4);
        for(int J=0;J<Lights.Num();++J){Q.Jambs(Lights[J],-.08,0,H.C.Trim,4);const auto& D=Lights[J];
            const double Lit=(K==1 && J==1)?.7:0.;Q.F.Lantern((D.X0+D.X1)*.5,(D.Z0+D.Z1)*.5,D.X1-D.X0,D.Z1-D.Z0,-.08,Lit>0.?FLaneWall::Lamp:FLaneWall::Glass,Lit,Key(H.L.Seed,J,K));
            if(H.Near()){Q.Bar((D.X0+D.X1)*.5-.02,(D.X0+D.X1)*.5+.02,D.Z0,D.Z1,-.08,-.03,H.C.Trim,4);Q.Bar(D.X0,D.X1,D.Z1-.5,D.Z1-.46,-.08,-.03,H.C.Trim,4);}}
        for(double Z0:{5.15,8.05,10.85})Q.Bar(-Half-.04,Half+.04,Z0,Z0+.2,0,.07,H.C.Trim,4);
        const V M=(Foot[0]+Foot[3])*.5;
        H.P.Quad(Z(A*.5+M*.5,4.85),Z(B*.5+M*.5,4.85),Z(B,5.17),Z(A,5.17),H.C.Trim,4);
        H.P.Quad(Z(A+X*0.,11.05),Z(B,11.05),Z(B.X*.7+M.X*.3,.05,11.7),Z(A.X*.7+M.X*.3,.05,11.7),0x4C6A5F,FPen::SheetCopper);
    }
    if(H.Near())
    {
        W.Soot(-3.7,3.7,T-.2,.6,H.C.Wall);W.Age(-3.7,3.7,G+.85,T-.4,Holes,4,1,2);
        // Hanks of candles on rails, tins below.
        for(int R=0;R<2;++R){W.Bar(-3.4,.8,2.55-R*.72,2.58-R*.72,-.8,-.76,FLaneWall::Copper,1);
            for(int K=0;K<17;++K)if(!(R==0 && K>10 && K<15))W.Tube(W.F.V(-3.2+K*.24,2.1-R*.72,-.78),W.F.V(-3.2+K*.24,2.53-R*.72,-.78),.035,K%6==4?0x8C3B2A:0xD8CBA4,0,5);}
        for(int K=0;K<9;++K)W.Bar(-3.2+K*.45,-2.9+K*.45,.62,.98+.1*(K%3),-.85,-.5,K%3?0x4C7A6C:0x8E5B36,1);
        W.Blade(3.5,5.9,.55,1.7,TEXT("OIL"),0x3A2A1C,0xE8C98E);
    }
    W.Mould(-3.7,3.7,T-.2,{V(0,0),V(.1,.06),V(.1,.18),V(.34,.28),V(.34,.4),V(0,.48)},H.C.Trim);
    H.Plain(1,T,.6,0,H.C.Wall);H.Plain(2,T,.6,2,H.C.Wall);H.Plain(3,T,.6,0,H.C.Wall);
    const FLaneRoof R{H.P,H.C,H.Near()};
    const auto In=FLaneRoof::Inset(H.Ring,1.1);
    R.Skirt(H.Ring,T+.25,In,T+3.1,0x4B3B34,FPen::SlateTile);R.Lid(In,T+3.1,FLaneRoof::Tar,0);
    for(double X:{-1.75,1.75})
    {
        const FStreetElevation E{H.P,FVector(X,.28,0),FVector(1,0,0),FVector(0,-1,0),1.5};const FLaneWall Q{E,H.C,H.L.Seed+int(X*9),H.Near()};
        TArray<FLaneHole> D;D.Add({-.42,.42,T+.75,T+2.15});
        Q.Wall(-.75,.75,T+.3,T+2.45,D,H.C.Trim,7);Q.Window(D[0],.12,FLaneWall::Sash,X>0?.6:0.,int(X*7));
        for(int S:{-1,1})H.P.Quad({X+S*.75,S>0?.28:1.3,T+.3},{X+S*.75,S>0?1.3:.28,T+.3},{X+S*.75,S>0?1.3:.28,T+2.45},{X+S*.75,S>0?.28:1.3,T+2.45},0x4B3B34,4);
        H.P.Quad({X-.9,.1,T+2.4},{X,.1,T+3.05},{X,1.4,T+3.05},{X-.9,1.4,T+2.4},0x4C6A5F,FPen::SheetCopper);H.P.Quad({X,.1,T+3.05},{X+.9,.1,T+2.4},{X+.9,1.4,T+2.4},{X,1.4,T+3.05},0x4C6A5F,FPen::SheetCopper);
        H.P.Quad({X-.8,.2,T+2.42},{X+.8,.2,T+2.42},{X,.2,T+3.},{X,.2,T+3.},H.C.Trim,0);
    }
    R.Stack(-2.6,7.,T+2.9,1.6,2,H.C.Wall);R.Scoop(1.9,8.5,T+2.9,1.1,1.6,0x5C4A3A);
}
// 29, the tram crews' boarding house. It turns the corner with a clock and a copper cap.
static void LaneCrew(const FLaneHouse& H)
{
    const double G=4.2,T=G+3.6*4.;
    for(int S=0;S<3;++S)
    {
        const FLaneWall W=H.On(S);const double A=W.F.Width*.5;
        TArray<FLaneHole> Holes;
        const int N=S==0?2:S==1?1:5;const double Bay=2.*A/N;
        for(int F=0;F<5;++F)for(int K=0;K<N;++K)
        {
            const double X=(K+.5)*Bay-A,Q=F?G+3.6*(F-1):0.;
            if(F==0){if(S==1)Holes.Add({-.7,.7,0,3.1});else Holes.Add({X-.62,X+.62,1.2,3.15});}
            else if(S==1 && F==3)continue;
            else Holes.Add({X-.52,X+.52,Q+.95,Q+2.75});
        }
        W.Wall(-A,A,0,T,Holes,H.C.Wall);
        for(int K=0;K<Holes.Num();++K)
        {
            if(S==1 && K==0){W.Door(0,1.4,3.1,.8,0x3C2A22,2,true,H.L.Number);continue;}
            const int Id=K+S*40,D=W.Dice(Id,13);
            W.Window(Holes[K],.32,Holes[K].Z0<2.?FLaneWall::Barred:D<4?FLaneWall::Blind:D==5?FLaneWall::Boarded:FLaneWall::Sash,D==7 || D==11?.65:0.,Id,Holes[K].Z0>4. && Holes[K].Z0<6.);
        }
        if(H.Near())
        {
            if(S!=1)W.Bar(-A,A,0,.7,0,.09,H.C.Base);
            W.Soot(-A,A,T-.42,.9,H.C.Wall);W.Soot(-A,A,3.62,.4,H.C.Wall);
            if(S==2){W.Fallen(-A+.05,-A+Bay*2.1,.68,2.4,-1,Holes,1);W.Fallen(-A+Bay*3.3,A-.05,.68,2.6,1,Holes,3);}
            if(S==0)W.Fallen(-A+.05,A*.7,.68,2.2,-1,Holes,4);
            if(S!=1)W.Age(-A,A,4.3,T-.6,Holes,S==2?8:4,S==2?3:1,S==2?5:3);
            if(S==2)
            {
                W.Feed(-A+.2,A-.2,3.36,-A+1.1,{-A+Bay,-A+Bay*3.},1.55);
                W.Bill(-A+Bay*2.-.02,1.95,.56,.78,TEXT("BED BY"),TEXT("THE SHIFT"),TEXT("OWN BLANKET"),3);W.Bill(-A+Bay*2.+.16,1.62,.42,.5,TEXT("BOOTS"),TEXT("OFF"),TEXT("AT THE DOOR"),4);
                W.Bill(-A+Bay*4.,2.,.56,.78,TEXT("THE LAST"),TEXT("TRAM"),TEXT("DOES NOT WAIT"),5);
                for(int K=0;K<N;++K)if(K!=2)W.Vent((K+.5)*Bay-A,.4,.5,.2);
            }
            if(S==0){W.Vent(-A+Bay*.5,.4,.5,.2);}
            W.Mould(-A,A,3.62,{V(0,0),V(.1,.05),V(.1,.2),V(.26,.3),V(.26,.4),V(0,.46)},H.C.Trim);
            W.Bar(-A,A,G+3.55,G+3.72,0,.07,H.C.Trim);W.Bar(-A,A,G+10.6,G+10.8,0,.07,H.C.Trim);
        }
        W.Mould(-A-(S==1?.1:0.),A+(S==1?.1:0.),T-.42,{V(0,0),V(.12,.08),V(.12,.3),V(.5,.45),V(.5,.62),V(0,.72)},H.C.Trim);
        if(S==1)
        {
            // Clock, stopped by nobody: the crews wind it.
            const double Q=G+9.0;
            W.Tube(W.F.V(0,Q,0),W.F.V(0,Q,.22),.98,FLaneWall::Copper,1,24);
            for(int K=0;K<24;++K){const double O=UE_TWO_PI*K/24.,E=O+UE_TWO_PI/24.;
                H.P.Quad(W.F.V(0,Q,.2),W.F.V(.96*FMath::Cos(O),Q+.96*FMath::Sin(O),.2),W.F.V(.96*FMath::Cos(E),Q+.96*FMath::Sin(E),.2),W.F.V(.96*FMath::Cos(E),Q+.96*FMath::Sin(E),.2),0xE6D6AE,2,.5);}
            for(int K=0;K<12;++K){const double O=UE_TWO_PI*K/12.;W.F.Stroke(.72*FMath::Cos(O),Q+.72*FMath::Sin(O),.86*FMath::Cos(O),Q+.86*FMath::Sin(O),.05,.21,FLaneWall::Iron);}
            W.F.Stroke(0,Q,.42,Q+.3,.07,.22,FLaneWall::Iron);W.F.Stroke(0,Q,-.12,Q+.74,.05,.225,FLaneWall::Iron);
        }
        if(S==2)W.Write(TEXT("CREW BEDS"),0,G+7.05,10.,.9,.012,0x3A2C22);
        if(S==0)W.Blade(-.05,G+5.4,.6,2.6,TEXT("BEDS"),0x6E2A22,0xEAD9AE);
    }
    H.Plain(3,T,.6,2,H.C.Wall);H.Plain(4,T,12.,3,H.C.Wall);
    const FLaneRoof R{H.P,H.C,H.Near()};
    R.Parapet(H.Ring,T+.25,.7,H.C.Wall);
    // The turret stands on the cut corner.
    const double Cx=H.L.Width*.5-1.75,Cy=1.75,Z0=T+.2;const int N=H.Near()?12:6;
    R.Tube({Cx,Cy,Z0},{Cx,Cy,Z0+2.5},1.5,H.C.Wall,0,N);R.Tube({Cx,Cy,Z0+2.45},{Cx,Cy,Z0+2.75},1.72,H.C.Trim,0,N);
    if(H.Near())for(int K=0;K<N;++K)
    {
        const double O=UE_TWO_PI*(K+.5)/N;const V D(FMath::Cos(O),FMath::Sin(O));
        H.P.Beam({Cx+D.X*1.4,Cy+D.Y*1.4,Z0+.9},{Cx+D.X*1.4,Cy+D.Y*1.4,Z0+2.2},.32,K%5==2?FLaneWall::Lamp:FLaneWall::Glass,2,K%5==2?.7:0.);
    }
    const double Rs[]={1.74,1.42,.98,.42,.12,.0},Hs[]={2.75,3.7,4.7,5.8,6.8,7.6};
    for(int K=0;K<5;++K)R.Tube({Cx,Cy,Z0+Hs[K]},{Cx,Cy,Z0+Hs[K+1]},Rs[K],0x4C7A6C,FPen::SheetCopper,N,Rs[K+1]);
    R.Stack(-1.6,8.,T+.3,2.2,3,H.C.Wall);R.Condenser(.8,11.4,T+.3,3.0,1.2,1.4);
}
// 22, the Valve Office. Nothing for sale and nowhere to wait.
static void LaneMeter(const FLaneHouse& H)
{
    const FLaneWall W=H.On(0);const double T=15.;
    TArray<FLaneHole> Holes;
    Holes.Add({-.85,.85,0,3.5});
    for(int S:{-1,1})Holes.Add({S*2.25-.3,S*2.25+.3,1.9,3.7});
    for(int K=-1;K<=1;++K)Holes.Add({K*1.95-.36,K*1.95+.36,8.35,11.3});
    for(int K=-1;K<=1;++K)Holes.Add({K*1.95-.3,K*1.95+.3,12.5,13.6});
    W.Wall(-3.3,3.3,0,T,Holes,H.C.Wall,7);
    W.Door(0,1.7,3.5,1.15,0x23282A,2,true,H.L.Number);
    for(int K=1;K<Holes.Num();++K)W.Window(Holes[K],.5,FLaneWall::Barred,K==4?.45:0.,K);
    if(H.Near())
    {
        // Courses of dressed block, cut back at the joints.
        for(int K=0;K<9;++K)
        {
            const double Q=.06+K*.54;
            for(int S:{-1,1})
            {
                const double A=S<0?-3.3:1.25,B=S<0?-1.25:3.3;
                if(Q+.5>1.75 && Q<3.95){W.Bar(S<0?A:2.78,S<0?-2.78:B,Q,Q+.48,0,.16,H.C.Base);W.Bar(S<0?-1.72:A,S<0?B:1.72,Q,Q+.48,0,.16,H.C.Base);}
                else W.Bar(A,B,Q,Q+.48,0,.16,H.C.Base);
            }
        }
        W.Bar(-1.25,1.25,3.95,4.86,0,.16,H.C.Base);
        W.Write(TEXT("VALVE OFFICE"),0,4.42,2.3,.42,.17,0xC9B47E,0.,0);
        // The hatch where a chit goes in and nothing comes out.
        W.Bar(1.38,1.7,1.05,1.4,0,.24,FLaneWall::Copper,1);W.Face(1.42,1.66,1.24,1.3,.245,0x0E0E0E,4);
    }
    W.Mould(-3.3,3.3,4.95,{V(.16,0),V(.2,.05),V(.42,.2),V(.42,.36),V(0,.46)},H.C.Trim);
    // District pressure, for everybody to see.
    BoroughDial(W.F,6.9,1.02,H.L.Number);
    for(int S:{-1,1}){W.Bar(S*2.95-.28,S*2.95+.28,5.4,T-.6,0,.18,H.C.Base);W.Bar(S*.98-.16,S*.98+.16,8.05,T-.6,0,.13,H.C.Base);}
    W.Mould(-3.3,3.3,T-.62,{V(0,0),V(.2,.05),V(.2,.4),V(.66,.62),V(.66,.86),V(.5,.98),V(0,1.04)},H.C.Trim);
    H.Plain(1,T,.6,3,H.C.Wall);H.Plain(2,T,.6,2,H.C.Wall);H.Plain(3,T,8.6,3,H.C.Wall);
    const FLaneRoof R{H.P,H.C,H.Near()};
    // A blind attic and the bleed pipe of the district main.
    const auto In=FLaneRoof::Inset(H.Ring,.55),Hi=FLaneRoof::Inset(H.Ring,1.3);
    R.Lid(H.Ring,T+.05,FLaneRoof::Tar,0);R.Skirt(In,T+.05,In,T+1.9,H.C.Wall,0);R.Skirt(In,T+1.9,Hi,T+2.9,0x3C4643,1);R.Lid(Hi,T+2.9,FLaneRoof::Tar,0);
    R.Tube({-1.6,4.,T+2.6},{-1.6,4.,T+5.4},.42,FLaneRoof::Copper,1,12);R.Tube({-1.6,4.,T+5.3},{-1.6,4.,T+5.6},.6,FLaneRoof::Iron,1,12);
    R.Tube({1.4,6.,T+2.6},{1.4,6.,T+4.3},.3,FLaneRoof::Copper,1,12);
    // The room over the passage belongs to this office: it watches the way through.
    const double Px=-3.3-HallLane::PassageW*.5,Hw=HallLane::PassageW*.5,Y0=.55,Y1=5.2;
    const FStreetElevation F{H.P,{Px,Y0,0},{1,0,0},{0,-1,0},Hw*2.},Bk{H.P,{Px,Y1,0},{-1,0,0},{0,1,0},Hw*2.};
    const FLaneWall Q{F,H.C,H.L.Seed+91,H.Near()},K{Bk,H.C,H.L.Seed+92,H.Near()};
    TArray<FLaneHole> Eye;Eye.Add({-.5,.5,4.75,6.35});
    Q.Wall(-Hw,Hw,3.6,7.2,Eye,0x5B4838,4);Q.Window(Eye[0],.12,FLaneWall::Casement,.6,1);K.Wall(-Hw,Hw,3.6,7.2,{},0x5B4838,4);
    H.P.Quad({Px-Hw,Y1,3.6},{Px+Hw,Y1,3.6},{Px+Hw,Y0,3.6},{Px-Hw,Y0,3.6},0x3A2C20,4);
    H.P.Quad({Px-Hw,Y0-.25,7.15},{Px+Hw,Y0-.25,7.15},{Px+Hw,Y1+.2,8.},{Px-Hw,Y1+.2,8.},0x4C6A5F,FPen::SheetCopper);
    if(H.Near())
    {
        for(int J=0;J<5;++J)H.P.Box(Px,Y0+.2+J*1.05,3.5,Hw*2.,.16,.24,0x2C221A,4);
        Q.Bar(-Hw,Hw,3.42,3.66,0,.12,H.C.Base,4);
        const Z Lamp=Z(Px,2.6,2.95);H.P.Beam({Px,2.6,3.4},Lamp,.03,FLaneWall::Iron,1);H.P.Beam(Lamp-Z(0,0,.26),Lamp,.17,FLaneWall::Lamp,2,2.4);H.P.BlockData.Lanterns.Add(H.P.World(Lamp));
        // Mains cross above it to the dispensary.
        for(int J=0;J<3;++J)Q.Tube(F.V(-Hw,8.6+J*.34,-1.2-J*.2),F.V(Hw,8.6+J*.34,-1.2-J*.2),.12-.02*J,J==1?0x4C7A6C:FLaneWall::Copper,1);
    }
}
// 24, the dispensary. Shade side, so no awning: tile, bars and a rail for the queue.
static void LaneDose(const FLaneHouse& H)
{
    const FLaneWall W=H.On(0);const double G=4.2,T=G+.1+3.6*2.;
    W.Bar(-3.8,-3.5,0,G,-.9,.09,0x2B443F,2);W.Bar(3.5,3.8,0,G,-.9,.09,0x2B443F,2);
    W.Front(-3.5,3.5,G,-1.6,1.4,H.L.Number,0x23443F);
    W.Board(-3.7,3.7,G,.56,TEXT("DISPENSARY"),0x1B2F2C,0xBFD0B4);
    TArray<FLaneHole> Holes;
    for(int F=0;F<2;++F)for(int K=0;K<4;++K){const double X=-2.7+K*1.8,Q=5.65+F*3.45;Holes.Add({X-.48,X+.48,Q,Q+1.85});}
    W.Wall(-3.8,3.8,G,T,Holes,H.C.Wall);
    for(int K=0;K<8;++K)W.Window(Holes[K],.28,K==2?FLaneWall::Boarded:K==5||K==0?FLaneWall::Blind:FLaneWall::Casement,K==3?.6:0.,K,K<4,K>=4);
    if(H.Near())
    {
        // Jars in ranks, coloured by what they are for. The bottom shelf is empty.
        for(int R=0;R<3;++R)
        {
            const double Q=1.0+R*.62;W.Bar(-.6,3.45,Q-.04,Q,-.98,-.6,0x4B3524,4);
            for(int K=0;K<15;++K)if(R>0 || K<3)
            {
                const double X=-.42+K*.26;const uint32 Hue=(K+R*2)%5==0?0x8C3B2A:(K+R)%3?0x4C7A6C:0xC9A45A;
                W.Tube(W.F.V(X,Q,-.76),W.F.V(X,Q+.3,-.76),.085,Hue,2,7);W.Tube(W.F.V(X,Q+.3,-.76),W.F.V(X,Q+.37,-.76),.05,0x3A2C20,4,6);
            }
        }
        for(int K=0;K<19;++K)W.Bar(-.62+K*.22,-.6+K*.22,.62,3.15,-.17,-.15,FLaneWall::Iron,1);
        // Queue rail, polished by hands in the middle.
        for(double X:{-.4,1.3,3.})W.F.P.Beam(W.F.V(X,0,.62),W.F.V(X,.98,.62),.05,FLaneWall::Iron,1);
        W.F.P.Beam(W.F.V(-.4,.98,.62),W.F.V(3.,.98,.62),.055,0xB98A4C,1);
        W.Blade(3.55,6.5,.55,2.3,TEXT("DOSES"),0x1B2F2C,0xC7D6BA);
        W.Soot(-3.8,3.8,T-.25,.55,H.C.Wall);W.Age(-3.5,3.8,G+.85,T-.4,Holes,3,2,3);
        W.Mould(-3.8,3.8,8.25,{V(0,0),V(.09,.04),V(.09,.16),V(0,.22)},H.C.Trim);
        W.Down(-3.62,.3,T+.6,.07,FLaneWall::Copper);
    }
    W.Mould(-3.8,3.8,T-.25,{V(0,0),V(.1,.06),V(.1,.24),V(.36,.36),V(.36,.48),V(0,.56)},H.C.Trim);
    H.Plain(1,T,.6,2,H.C.Wall);H.Plain(2,T,.6,2,H.C.Wall);H.Plain(3,T,.6,0,H.C.Wall);
    const FLaneRoof R{H.P,H.C,H.Near()};
    R.Parapet(H.Ring,T+.2,.9,H.C.Wall);
    // Roof letters on a frame, read from the tram hall.
    const FStreetElevation E{H.P,{0,.5,0},{1,0,0},{0,-1,0},7.};const FLaneWall Q{E,H.C,1,H.Near()};
    if(H.Near()){for(int K=0;K<5;++K)H.P.Beam({-2.8+K*1.4,.55,T+.3},{-2.8+K*1.4,.55,T+2.6},.06,FLaneWall::Iron,1);
        for(double Z0:{1.35,2.55})H.P.Beam({-3.,.55,T+Z0},{3.,.55,T+Z0},.05,FLaneWall::Iron,1);Q.Write(TEXT("SALTS"),0,T+1.95,5.8,1.35,.03,0xD9C79A,.15,0);}
    R.Condenser(-1.2,4.6,T+.3,3.2,1.3,1.4);R.Scoop(2.1,6.,T+.3,1.25,2.1,0x4F5C57);R.Stack(-2.7,8.,T+.3,1.7,2,H.C.Wall);
}
// 26, a tenement over the public tap. Upper floors step out over the corner.
static void LaneSpout(const FLaneHouse& H)
{
    const double G=3.9,T=G+3.5*3.;
    for(int S:{0,1,4})
    {
        const FLaneWall W=H.On(S);const double A=W.F.Width*.5;TArray<FLaneHole> Holes;
        if(S==0)Holes.Add({-.8,.8,0,2.9});
        if(S==1){Holes.Add({.95,2.15,0,2.95});Holes.Add({-1.9,-.5,1.15,2.7});}
        if(S==4)for(int K=0;K<2;++K)Holes.Add({K*3.1-2.1,K*3.1-1.,1.3,2.75});
        W.Wall(-A,A,0,G,Holes,H.C.Base,7);
        if(S==1){W.Door(1.55,1.2,2.95,.8,H.C.Wood,2,false,H.L.Number);W.Window(Holes[1],.35,FLaneWall::Barred,0,1);}
        if(S==4)for(int K=0;K<2;++K)W.Window(Holes[K],.35,FLaneWall::Barred,0,2+K);
        if(S && H.Near())
        {
            W.Soot(-A,A,G,.7,H.C.Base);
            if(S==1)
            {
                W.Bill(.3,1.95,.54,.74,TEXT("ONE CUP"),TEXT("EACH"),TEXT("BY ORDER"),7);
                // A pail holds your place. The number on it is yours until the bell.
                for(int K=0;K<4;++K)
                {
                    const double X=-.55-K*.42,D=.24+.03*(K%2);const uint32 Tin=K%2?0x6E736C:0x59605C;const FStreetElevation& E=W.F;const FLaneRoof R{H.P,H.C,true};
                    R.Tube(E.V(X,-.2,D),E.V(X,.3,D),.1,Tin,1,12,.15);R.Tube(E.V(X,.285,D),E.V(X,.305,D),.155,FLaneWall::Iron,1,12);R.Tube(E.V(X,.24,D),E.V(X,.25,D),.135,0x16211F,2,12,.0);
                    for(int M=0;M<6;++M){const double P0=UE_PI*M/6.,P1=UE_PI*(M+1)/6.;H.P.Beam(E.V(X+.15*FMath::Cos(P0),.3+.13*FMath::Sin(P0),D),E.V(X+.15*FMath::Cos(P1),.3+.13*FMath::Sin(P1),D),.012,FLaneWall::Iron,1);}
                    TCHAR No[2]={TCHAR('4'+K),0};W.Write(No,X,.14,.12,.13,D+.142,0xE6DFC8);
                }
            }
            else
            {
                W.Feed(-A+.2,A-.2,3.2,A-.7,{.15},1.7);W.Bill(-A+.55,1.95,.5,.7,TEXT("WASH"),TEXT("AT HOME"),TEXT("NOT HERE"),8);
            }
        }
        else if(H.Near())
        {
            // Slime where the water has always gone: down the trough, along its lip, up the tiles.
            // Fading layers with a wandering top, the way damp is drawn everywhere else on the lane.
            auto Damp=[&](double A0,double A1,double Low,double Most,double Dm,uint32 Skin,int Mat)
            {
                constexpr int N=14;static constexpr double Up[]={0.,.34,.62,.84,1.},Deep[]={.42,.28,.16,.07};
                auto Rise=[&](double X){return Most*(.45+.3*FMath::Exp(-X*X*7.)+.13*FMath::Sin(X*5.3+1.)+.08*FMath::Sin(X*13.+2.));};
                for(int K=0;K<N;++K)for(int M=0;M<4;++M)
                {
                    const double Qa=A0+(A1-A0)*K/N,Qb=A0+(A1-A0)*(K+1)/N,Ha=Rise(Qa),Hb=Rise(Qb);
                    W.F.P.Quad(W.F.V(Qa,Low+Ha*Up[M],Dm),W.F.V(Qb,Low+Hb*Up[M],Dm),W.F.V(Qb,Low+Hb*Up[M+1],Dm),W.F.V(Qa,Low+Ha*Up[M+1],Dm),LaneTone(Skin,0x26352B,Deep[M]),Mat);
                }
            };
            Damp(-.715,.715,0.,.62,.343,H.C.Trim,0);Damp(-.78,.78,.66,.95,-.544,0x274039,2);
        }
        if(S==0)
        {
            // The tap: a tiled niche, a locked wheel, a trough and a cup measure.
            W.Jambs(Holes[0],-.55,0,0x274039,2);W.Face(-.8,.8,0,2.9,-.55,0x274039,2);
            W.Bar(-.72,.72,0,.62,-.55,.34,H.C.Trim);W.Bar(-.6,.6,.62,.66,-.4,.24,0x1C2A2B,2);
            W.Tube(W.F.V(0,1.25,-.55),W.F.V(0,1.25,-.12),.07,FLaneWall::Copper,1);W.Tube(W.F.V(0,1.27,-.14),W.F.V(0,1.,-.14),.055,FLaneWall::Copper,1);
            W.Tube(W.F.V(0,1.72,-.55),W.F.V(0,1.72,-.4),.03,FLaneWall::Iron,1,8);
            for(int K=0;K<12;++K)
            {
                const double Qa=UE_TWO_PI*K/12.,Qb=UE_TWO_PI*(K+1)/12.;auto Rim=[&](double O,double Of){return W.F.V(.24*Of*FMath::Cos(O),1.72+.24*Of*FMath::Sin(O),-.42);};
                H.P.Beam(Rim(Qa,1.),Rim(Qb,1.),.04,0x7C2F24,1);if(K%3==0)H.P.Beam(Rim(Qa,0.),Rim(Qa,1.),.028,0x7C2F24,1);
            }
            W.Bar(-1.,-.8,0,2.9,0,.1,H.C.Trim);W.Bar(.8,1.,0,2.9,0,.1,H.C.Trim);W.LampOn(0,3.25,.5);
        }
    }
    H.Plain(2,G,.6,0,H.C.Wall);H.Plain(3,G,.6,1,H.C.Wall);
    // Jetty on timber knees.
    TArray<V> Up;const double J=.5,Hx=H.L.Width*.5,D=H.L.Depth,Cut=1.8;
    Up.Add(V(-Hx-J,Cut-J*.42));Up.Add(V(-Hx+Cut-J*.42,-J));Up.Add(V(Hx,-J));Up.Add(V(Hx,D));Up.Add(V(-Hx-J,D));
    TArray<V> Down=Up;
    H.P.Quad(Z(Up[4],G),Z(Up[3],G),Z(Up[2],G),Z(Up[1],G),0x3A2C20,4);H.P.Quad(Z(Up[4],G),Z(Up[1],G),Z(Up[0],G),Z(Up[0],G),0x3A2C20,4);
    for(int S:{0,1,2,3,4})
    {
        const V A0=Up[S],B0=Up[(S+1)%5],X=(B0-A0).GetSafeNormal();const double A=(B0-A0).Size()*.5;
        const FStreetElevation E{H.P,FVector((A0+B0)*.5,0.),FVector(X,0.),FVector(-Left(X),0.),A*2.};const FLaneWall W{E,H.C,H.L.Seed+S*11,H.Near()};
        const int N=S==0?1:S==1?3:S==4?3:0;TArray<FLaneHole> Holes;
        for(int F=0;F<3;++F)for(int K=0;K<N;++K){const double Q=(K+.5)*2.*A/N-A;Holes.Add({Q-.5,Q+.5,G+.85+F*3.5,G+2.65+F*3.5});}
        W.Wall(-A,A,G,T,Holes,H.C.Wall);
        if(N && H.Near()){W.Soot(-A,A,T-.2,.7,H.C.Wall);W.Age(-A,A,G+.3,T-.35,Holes,S==0?2:5,S==0?0:2,S==0?1:4);}
        for(int K=0;K<Holes.Num();++K){const int Dn=W.Dice(K,11);W.Window(Holes[K],.24,Dn<3?FLaneWall::Blind:Dn==4?FLaneWall::Boarded:FLaneWall::Casement,Dn==6?.6:0.,K,false,K/N==1);}
        if(N && H.Near())
        {
            W.Bar(-A,A,G-.14,G+.16,-.1,.07,0x2C221A,4);
            const int M=FMath::Max(2,int(A*2./1.1));
            for(int K=0;K<=M;++K){const double Q=-A+.12+(2.*A-.24)*K/M;H.P.Beam(E.V(Q,G-.95,-J),E.V(Q,G-.1,-.06),.13,0x2C221A,4);}
            for(int F=1;F<3;++F)W.Bar(-A,A,G+F*3.5-.1,G+F*3.5+.1,0,.06,0x2C221A,4);
        }
        W.Mould(-A,A,T-.2,{V(0,0),V(.1,.05),V(.38,.24),V(.38,.36),V(0,.44)},H.C.Trim);
        if(S==1){W.Balcony(-1.5,G+3.5,1.9,.75);W.Blade(3.0,6.1,.5,1.7,TEXT("TAP"),0x2F5A4E,0xE8DDB8);}
        if(S==4)W.Write(TEXT("ONE CUP EACH"),0,G+3.2,6.,.36,.012,0xD8C8A0);
    }
    const FLaneRoof R{H.P,H.C,H.Near()};
    const auto In=FLaneRoof::Inset(Up,1.35);
    R.Skirt(Up,T+.24,In,T+2.3,0x3E4A47,FPen::SlateTile);R.Lid(In,T+2.3,FLaneRoof::Tar,0);
    R.Tank(-.6,4.3,T+2.2,1.7,2.7);R.Stack(2.6,6.4,T+1.4,2.3,2,H.C.Wall);
}
// The Playhouse. The lane looks at it from a hundred metres, so it has to read as one shape.
static void LanePlayhouse(const FLaneHouse& H)
{
    const FLot& L=H.L;const double A=L.Width*.5,G=8.6;const bool Near=H.Near();
    const FLaneWall W=H.On(0);TArray<FLaneHole> Holes;
    const int N=7;const double Bay=2.*A/N;
    for(int K=0;K<N;++K){const double X=(K+.5)*Bay-A;Holes.Add({X-1.05,X+1.05,.0,4.9});Holes.Add({X-.62,X+.62,5.9,7.5});}
    W.Wall(-A,A,0,G,Holes,H.C.Wall,7);
    for(int K=0;K<N;++K)
    {
        const auto& D=Holes[K*2];W.Jambs(D,-1.1,0,H.C.Base,0);
        W.Face(D.X0,D.X1,0,3.4,-1.1,K%2?0x3C2620:0x1B1716,4);W.Face(D.X0,D.X1,3.4,4.9,-1.1,FLaneWall::Lamp,2,.9);
        W.Window(Holes[K*2+1],.3,FLaneWall::Casement,K%3==1?.7:0.,K);
        W.Bar(D.X0-.42,D.X0-.05,0,G-.4,0,.3,H.C.Trim);
    }
    W.Bar(A-.42,A,0,G-.4,0,.3,H.C.Trim);
    W.Bar(-A,A,4.94,5.84,0,.36,0x5A221C,4);W.Write(TEXT("THE LANTERN PLAYHOUSE"),0,5.39,2.*A-3.,.72,.375,0xEAD9AE,.4,0);
    for(int S=0;S<4;++S){const FLaneWall Q=H.On(S);const double B=Q.F.Width*.5;Q.Mould(-B,B,G-.5,{V(0,0),V(.3,.1),V(.3,.4),V(.8,.65),V(.8,.95),V(0,1.1)},H.C.Trim);}
    H.Plain(1,G,.6,4,H.C.Wall);H.Plain(2,G,.6,3,H.C.Wall);H.Plain(3,G,.6,4,H.C.Wall);
    const FLaneRoof R{H.P,H.C,Near};
    R.Parapet(H.Ring,G+.3,1.,H.C.Wall);
    // Put the drum on the lane's own axis, wherever that crosses the lot.
    const V Axis=HallLane::Run(),Local(Dot(Axis,L.X),Dot(Axis,Left(L.X))),O=HallLane::At(0,0)-L.Front;
    const V Start(Dot(O,L.X),Dot(O,Left(L.X)));
    const double Cy=9.2,T=(Cy-Start.Y)/Local.Y,Cx=FMath::Clamp(Start.X+Local.X*T,-A+7.6,A-7.6);
    const int M=Near?32:16;const double Z0=G+.3;
    R.Tube({Cx,Cy,Z0},{Cx,Cy,Z0+1.4},7.3,H.C.Base,0,M);R.Tube({Cx,Cy,Z0+1.4},{Cx,Cy,Z0+6.4},6.3,H.C.Wall,0,M);
    for(int K=0;K<16;++K)
    {
        const double Q=UE_TWO_PI*K/16.;const V D(FMath::Cos(Q),FMath::Sin(Q));const V E=V(Cx,Cy)+D*6.55;
        H.P.Beam({E.X,E.Y,Z0+1.4},{E.X,E.Y,Z0+6.4},.55,H.C.Trim,0);
        const double B=Q+UE_PI/16.;const V S(FMath::Cos(B),FMath::Sin(B));const V F=V(Cx,Cy)+S*6.1;
        H.P.Beam({F.X,F.Y,Z0+2.2},{F.X,F.Y,Z0+5.5},.95,K%3?FLaneWall::Glass:FLaneWall::Lamp,2,K%3?0.:.8);
    }
    R.Tube({Cx,Cy,Z0+6.3},{Cx,Cy,Z0+7.1},7.05,H.C.Trim,0,M,7.3);R.Tube({Cx,Cy,Z0+7.1},{Cx,Cy,Z0+7.6},7.3,H.C.Trim,0,M,6.6);
    const int Rings=8;
    for(int K=0;K<Rings;++K)
    {
        const double A0=UE_PI*.5*K/Rings*.9,A1=UE_PI*.5*(K+1)/Rings*.9;
        R.Tube({Cx,Cy,Z0+7.5+7.4*FMath::Sin(A0)},{Cx,Cy,Z0+7.5+7.4*FMath::Sin(A1)},6.5*FMath::Cos(A0),0x4F8A78,FPen::SheetCopper,M,6.5*FMath::Cos(A1));
        for(int J=0;J<16;++J)
        {
            const double Q=UE_TWO_PI*J/16.;const V D(FMath::Cos(Q),FMath::Sin(Q));
            H.P.Beam({Cx+D.X*6.55*FMath::Cos(A0),Cy+D.Y*6.55*FMath::Cos(A0),Z0+7.5+7.45*FMath::Sin(A0)},{Cx+D.X*6.55*FMath::Cos(A1),Cy+D.Y*6.55*FMath::Cos(A1),Z0+7.5+7.45*FMath::Sin(A1)},.22,0x2C5247,1);
        }
    }
    const double Q=Z0+14.7;
    R.Tube({Cx,Cy,Q},{Cx,Cy,Q+.4},1.6,H.C.Trim,0,16);R.Tube({Cx,Cy,Q+.4},{Cx,Cy,Q+3.},1.05,FLaneWall::Lamp,2,12);
    for(int J=0;J<8;++J){const double B=UE_TWO_PI*J/8.;H.P.Beam({Cx+1.15*FMath::Cos(B),Cy+1.15*FMath::Sin(B),Q+.4},{Cx+1.15*FMath::Cos(B),Cy+1.15*FMath::Sin(B),Q+3.},.2,FLaneRoof::Iron,1);}
    R.Tube({Cx,Cy,Q+3.},{Cx,Cy,Q+3.4},1.5,H.C.Trim,0,16);R.Tube({Cx,Cy,Q+3.4},{Cx,Cy,Q+5.2},1.35,0x4F8A78,FPen::SheetCopper,16,.1);R.Tube({Cx,Cy,Q+5.},{Cx,Cy,Q+8.},.07,FLaneRoof::Copper,1,6);
}

// What crosses the lane and what is set in its floor. Drawn with block (0,0).
static void LaneFloor(FPen& P,int Tier)
{
    if(!VeyStreets() || Tier<1)return;
    using namespace HallLane;
    const bool Near=Tier==2;constexpr uint32 Iron=0x23282A,Copper=0x8E5B36;
    // Lane frame: X from the hall, Y into block (0,0).
    P.Basis(From,Run(),Height(At(84.,0)),false);
    const FLaneCoat C{0x5B4838,0x4A453E,0xC6B28A,0x3B2C20,Copper};const FLaneRoof R{P,C,Near};
    // The dispensary's main crosses to the valve mender on a light truss.
    const double U=83.6,Z0=7.1,Z1=7.95;
    for(double D:{-.42,.42})
    {
        P.Beam({U+D,-5.,Z0},{U+D,4.9,Z0},.1,Iron,1);P.Beam({U+D,-5.,Z1},{U+D,4.9,Z1},.1,Iron,1);
        const int N=8;for(int K=0;K<N;++K){const double A=-5.+9.9*K/N,B=-5.+9.9*(K+1)/N;P.Beam({U+D,A,K%2?Z1:Z0},{U+D,B,K%2?Z0:Z1},.06,Iron,1);}
    }
    R.Tube({U-.15,-5.,Z0+.32},{U-.15,4.9,Z0+.32},.2,Copper,1,Near?10:6);R.Tube({U+.22,-5.,Z0+.24},{U+.22,4.9,Z0+.24},.12,0x4C7A6C,1,Near?8:5);
    if(Near)
    {
        for(double Y:{-3.4,-.6,2.3})R.Tube({U-.15,Y-.07,Z0+.32},{U-.15,Y+.07,Z0+.32},.27,Iron,1,10);
        const double Y=-2.1;P.Beam({U,Y,Z0},{U,Y,Z0-1.5},.025,Iron,1);R.Tube({U,Y,Z0-1.75},{U,Y,Z0-1.45},.34,Iron,1,12,.08);P.Beam({U,Y,Z0-1.9},{U,Y,Z0-1.7},.2,0xF2B566,2,2.4);
        P.BlockData.Lanterns.Add(P.World({U,Y,Z0-1.95}));
    }
    // Shade strung over the tap queue: two cloths, one of them mended.
    for(int S=0;S<2;++S)
    {
        const double U0=S?95.4:91.,W=S?2.2:3.2,H0=S?12.1:11.5;const int N=8;
        auto Q=[&](double A,double B){return Z(U0+W*A,-4.9+9.7*B,H0+.7*B-1.1*4.*B*(1.-B)*.5-.12*FMath::Sin(A*UE_PI));};
        for(int K=0;K<N;++K)for(int M=0;M<3;++M)
        {
            const uint32 Hue=(K==5 && M==1)?0x8B8069:(S?0x9A6B3C:0x6E3A2C);const double A=M/3.,E=(M+1)/3.,B=double(K)/N,D=double(K+1)/N;
            P.Quad(Q(A,B),Q(E,B),Q(E,D),Q(A,D),Hue,5);if(Near)P.Quad(Q(A,D),Q(E,D),Q(E,B),Q(A,B),Hue,5);
        }
        for(double A:{0.,1.})for(int K=0;K<N;++K)P.Beam(Q(A,double(K)/N),Q(A,double(K+1)/N),.03,Iron,1);
    }
    if(!Near)return;
    // The floor follows its use. All of it lies on the paving and follows the slope.
    P.Basis(From,Run(),0,true);
    auto Slab=[&](double U0,double U1,double Y0,double Y1,double H,uint32 Tint,int Mat){P.Quad({U0,Y0,H},{U1,Y0,H},{U1,Y1,H},{U0,Y1,H},Tint,Mat);};
    // A stone channel down the middle takes the tap's waste to three gratings.
    // The bed is the road's own setts, wetter. A row of dressed stones on each side lies level with the road, or it reads
    // as a stain. Each run between two gratings is cut into whole stones, so both sides end where the iron begins.
    for(int S:{-1,1})
    {
        static constexpr double Ends[]={72.6,75.67,76.73,86.87,87.93,96.47,97.53,101.},Taps[]={72.6,75.67,76.73,86.87,87.93,88.56,89.,96.47,97.53,101.};
        for(int Span=0;Span<(S<0?10:8);Span+=2)
        {
            const double A=S<0?Taps[Span]:Ends[Span],Long=(S<0?Taps[Span+1]:Ends[Span+1])-A;const int N=FMath::Max(1,FMath::RoundToInt(Long/1.42));
            for(int K=0;K<N;++K)P.Box(A+Long*(K+.5)/N,S*.31,-.012,Long/N-.025,.17,.05,LaneTone(0x7A7061,0x4A4238,.55*(Key(int(A*10.)+K,S+5,733)%100)/100.),0);
        }
    }
    for(double A=72.6;A<101.;A+=1.42)Slab(A,A+1.42,-.225,.225,.008,0x54493E,9);
    for(double A:{76.2,87.4,97.})
    {
        Slab(A-.5,A+.5,-.42,.42,.04,0x141516,1);for(int K=0;K<9;++K)P.Box(A-.44+K*.11,0,.055,.045,.84,.03,Iron,1);
    }
    // The gutters: silt and standing wet against both kerbs, and what the wind has left in them.
    // Wet and dirt take the stone's own pattern, a shade darker each ring, so the paving reads through.
    auto Blot=[&](double Mu,double Y,double Ru,double Ry,bool Road,double Deep,int Id)
    {
        constexpr int N=18;const double Pa=Key(Id,1,733)%628*.01,Pb=Key(Id,2,733)%628*.01,H0=Road?.005:.1605;const int Rings=Ru>.2?3:1;
        for(int M=0;M<Rings;++M)
        {
            const double Of=1.-.24*M,H=H0+.0016*M;
            auto Q=[&](int K){const double O=UE_TWO_PI*(K%N)/N,S=Of*(.8+.13*FMath::Sin(2.*O+Pa)+.07*FMath::Sin(5.*O+Pb+M));return Z(Mu+Ru*S*FMath::Cos(O),Y+Ry*S*FMath::Sin(O),H);};
            for(int K=0;K<N;++K)P.Quad({Mu,Y,H},Q(K),Q(K+1),{Mu,Y,H},LaneTone(Road?0x67584B:0x9A7358,0x15120F,Deep*(M+1.)/Rings),Road?9:10);
        }
    };
    for(int S:{-1,1})
    {
        // It gathers and thins out; the edge is uneven at the size of a sett and each ring is only a little darker.
        auto Wide=[&](int I,int M){const double Q=I*.22;const double Heap=.5+.5*FMath::Sin(Q*.55+S*1.3)*FMath::Sin(Q*1.31+S);
            return (.05+.5*Heap)*(1.-.24*M)*(.72+.56*(Key(I,S*7+M+40,811)%100)/100.);};
        const int Steps=int(((S>0?100.:92.4)-62.)/.22);
        for(int M=0;M<4;++M)for(int I=0;I<Steps;++I)
        {
            const double A=62.+I*.22,B=A+.22,E=S*2.62,Fa=E-S*Wide(I,M),Fb=E-S*Wide(I+1,M),H=.003+.0014*M,K=.022+.0014*M;const uint32 Tint=LaneTone(0x67584B,0x15120F,.11*(M+1));   // flat on the road at its edge, or it casts a line of shadow
            if(S>0)P.Quad({A,Fa,H},{B,Fb,H},{B,E,K},{A,E,K},Tint,9);else P.Quad({A,E,K},{B,E,K},{B,Fb,H},{A,Fa,H},Tint,9);
        }
        for(int K=0;K<34;++K)
        {
            // Paper, straw and rag: half of it in the gutter, half against the walls.
            const int Q=Key(K,S+5,811);const bool Wall=K%2!=0;const double Go=62.+(S>0?37.5:30.)*(Q%1000)/1000.,Y=S*(Wall?4.62-.25*(Q/1000%10)/10.:2.5-.3*(Q/1000%10)/10.),H=Wall?.162:.034,A=Q/7%628*.01,L=.04+.05*(Q/13%10)/10.,B=L*(K%3?.6:.16);
            const V X(FMath::Cos(A)*L,FMath::Sin(A)*L),W=Left(X.GetSafeNormal())*B,O(Go,Y);static constexpr uint32 Tints[]={0xA8997A,0x8C7A54,0x5E4A38,0x9A8F78};
            P.Quad(Z(O-X-W,H),Z(O+X-W,H+.012),Z(O+X+W,H+.02),Z(O-X+W,H),Tints[Q%4],5);
        }
    }
    // The tap has a wet half circle, and a trail of drips goes wherever the cups go.
    Blot(89.1,-5.35,1.4,1.05,false,.55,1);
    for(int K=0;K<22;++K)
    {
        const double T=K/21.;const int Q=Key(K,9,821);const V A=T<.5?V(89.4+4.2*T,-5.3-1.*T):V(91.5+.2*(T-.5),-5.8-5.4*(T-.5));
        Blot(A.X+(Q%60-30)*.01,A.Y+(Q/60%60-30)*.01,.03+.06*(Q%7)/7.,.03+.05*(Q%5)/5.,false,.4,K+20);
    }
    // Oil by the valve mender's plates, and the grey fan that boots leave in front of the tea shop.
    Blot(83.7,1.2,.5,.34,true,.6,60);Blot(82.6,3.8,.42,.3,false,.5,61);Blot(84.9,3.5,.25,.2,false,.5,62);Blot(75.3,3.35,1.5,.55,false,.2,63);
    // Thresholds: worn slabs where the doors are, wider for the shops.
    for(const FPlot& S:Plots)
    {
        const double D=S.R>0?1.:-1.,Mid=S.U+S.W*.5,Shift=S.House==Rake?-1.35:S.House==Valve?.55:S.House==Candle?1.75:S.House==Dose?1.6:S.House==Spout?-1.55:0.;
        if(S.House==Crew)continue;
        const double Half=S.House==Valve?1.75:S.House==Tea?1.5:.95,Y0=S.R-D*.02,Y1=S.R-D*1.05;
        for(int K=0;K<3;++K){const double A=Mid+Shift-Half+2.*Half*K/3.;Slab(A+.015,A+2.*Half/3.-.015,FMath::Min(Y0,Y1),FMath::Max(Y0,Y1),.162,K==1?0x9D927C:0x8B8370,10);}
    }
    // Cart plates from the lane up to the valve mender's door.
    for(double A:{82.95,84.55}){Slab(A-.13,A+.13,.42,2.2,.045,0x3A3632,0);Slab(A-.13,A+.13,3.0,4.85,.162,0x3A3632,0);
        for(int K=0;K<15;++K){const bool Low=K<8;P.Box(A,Low?.55+K*.21:3.15+(K-8)*.25,Low?.05:.167,.2,.045,.014,0x6B665C,0);}
        P.Quad({A-.2,2.2,.045},{A+.2,2.2,.045},{A+.2,3.0,.165},{A-.2,3.0,.165},0x47433D,0);}
    // Waste from the trough, a wet line in a gutter that has a reason to be wet.
    // It crosses the pavement, runs down the kerb and on over the setts.
    {
        const V Site=Survey(0,1);const auto Kerb=Footprint(Streets(0,1,Site),true);const V Mid=At(88.81,0)-Site,Down=Left(Run());
        auto Inside=[&](const V& Q){bool In=false;for(int A=0,B=Kerb.Num()-1;A<Kerb.Num();B=A++)
            if((Kerb[A].Y>Q.Y)!=(Kerb[B].Y>Q.Y) && Q.X<(Kerb[B].X-Kerb[A].X)*(Q.Y-Kerb[A].Y)/(Kerb[B].Y-Kerb[A].Y)+Kerb[A].X)In=!In;return In;};
        double Edge=-5.5;while(Edge<-.6 && Inside(Mid+Down*Edge))Edge+=.02;
        // A stone runnel: two kerbs of setts and a wet bed between them, from the trough's foot to the channel.
        for(int K=0;K<3;++K)
        {
            const double A=88.62+(K?K==1?.08:.3:0.),B=A+(K==1?.22:.08);const uint32 Tint=K==1?0x463F38:0x746C5F;
            Slab(A,B,-5.5,Edge,.1665,Tint,10);
            P.Quad({A,Edge+.03,.1665},{A,Edge+.03,0},{B,Edge+.03,0},{B,Edge+.03,.1665},Tint,0);
            Slab(A,B,Edge+.03,-.45,.032,Tint,10);
        }
    }
}

static void LaneFront(FPen& P,const FLot& L,int Tier,double Alt)
{
    using namespace HallLane;
    // Wall, base, trim, joinery, metal. Three wall values that part at 50 m.
    static constexpr FLaneCoat Coats[]={{},
        {0x9A7C56,0x55504A,0xC6B28A,0x3B4A3E,0x8E5B36},{0x6E3A2C,0x23443F,0xBFAA80,0x2A211B,0x8E5B36},
        {0x6C5B4A,0x3E3A32,0xA8956F,0x6A3A28,0x8E5B36,1},{0x8A6847,0x4A453E,0xC6B28A,0x2C3E3B,0x8E5B36},
        {0xAE9A78,0x5B5750,0xD6C7A0,0x3C2A22,0x8E5B36},{0x4A4A46,0x5A5953,0x8B8672,0x23282A,0x8E5B36},
        {0x8D8677,0x2B443F,0xB9AF93,0x2F4A44,0x8E5B36,2},{0x6A3D2E,0x4A443D,0xA8956F,0x33291F,0x8E5B36,1},
        {0xBBAA86,0x6A6459,0xDCCDA6,0x3C2A22,0x8E5B36}};
    P.Basis(L.Front,L.X,Alt);
    const FLaneHouse H(P,L,Tier,Coats[L.Lane],L.Lane==Crew?2.:0.,L.Lane==Spout?1.8:0.);
    const FLaneDress Dressed(P,H.C,L.Lane==Valve || L.Lane==Crew);
    H.Foot();
    switch(L.Lane)
    {
        case Rake:LaneRake(H);break;case Tea:LaneTea(H);break;case Valve:LaneValve(H);break;case Candle:LaneCandle(H);break;case Crew:LaneCrew(H);break;
        case Meter:LaneMeter(H);break;case Dose:LaneDose(H);break;case Spout:LaneSpout(H);break;case Playhouse:LanePlayhouse(H);break;
    }
}
static void LaneFront(FPen& P,const FLot& L,int Tier){LaneFront(P,L,Tier,.14+Height(L.Front));}

// ---- Behind the doors. ----
// A front is either a room you can walk into or a locked house. Only the tea shop and the
// Playhouse open. The other seven are homes and workplaces, not empty halls behind a sign.
// In the Kettle Mile rows homes and workshops are locked, and shops, offices and corner houses open.
static bool LaneShut(const FLot& L){return (L.Lane && L.Lane!=HallLane::Tea && L.Lane!=HallLane::Playhouse) || (L.Row&7)==2 || (L.Row&7)==3;}
static const TCHAR* LaneName(const FLot& L)
{
    static const TCHAR* Names[]={TEXT(""),TEXT("21 Hall Lane"),TEXT("Tea by the Cup"),TEXT("Valves Seated"),TEXT("Oil and Candles"),TEXT("Crew Beds"),
        TEXT("The Valve Office"),TEXT("The Dispensary"),TEXT("26 Hall Lane"),TEXT("The Lantern Playhouse")};
    return Names[L.Lane];
}
// 23, Tea by the Cup. As wide and as deep as the house is outside, with the lane in its windows.
// Goods come in at the floor hatch, water at the ceiling, people at the door. The three meet at the counter.
static void LaneTeaRoom(FPen& P,FInside& Room)
{
    using namespace HallLane;
    constexpr double W=4.4,D=13.6,T=4.,Part=9.6;
    constexpr uint32 Oak=0x4B3524,Dado=0x23403A,Lime=0xA58E66,Smoke=0x7B6748,Copper=0x9A5F38,Iron=0x23282A,Brass=0xB88B4A,Bone=0xCFC4A6,Lamp=0xF2B566,Red=0x6E3A2C,Dark=0x17140F;
    Room.Bounds=FBox2D(V(-W,.08),V(W,D-.1));Room.Spawn=V(0,1.5);Room.Exit=V(0,.13);
    Room.Lift=V(0,-1000.);                      // the stair is the family's, behind a chain
    Room.Yaw=82.;Room.Label=TEXT("Tea by the Cup   /   23 Hall Lane");
    P.Basis(V::ZeroVector,V(1,0));
    const FLaneCoat C{Lime,Dado,Oak,Oak,Copper};const FLaneRoof R{P,C,true};
    auto Side=[&](Z At,Z Across,Z Out,double Wide,int Seed){return FStreetElevation{P,At,Across,Out,Wide};};
    const FStreetElevation FrontF=Side({0,0,0},{-1,0,0},{0,1,0},2*W,1),LeftF=Side({-W,0,0},{0,1,0},{1,0,0},D,2),RightF=Side({W,0,0},{0,-1,0},{-1,0,0},D,3),BackF=Side({0,D,0},{1,0,0},{0,-1,0},2*W,4),PartF=Side({0,Part,0},{1,0,0},{0,-1,0},2*W,5);
    const FLaneWall Fr{FrontF,C,101,true},Le{LeftF,C,102,true},Ri{RightF,C,103,true},Ba{BackF,C,104,true},Pa{PartF,C,105,true};
    auto Solid=[&](double X,double Y,double H,double A,double B,double Tall,uint32 Tint,int M){P.Box(X,Y,H,A,B,Tall,Tint,M);Room.Block(X,Y,A,B);};
    auto Cup=[&](double X,double Y,double H,uint32 Tint){R.Tube({X,Y,H},{X,Y,H+.085},.031,Tint,2,8,.043);};

    // The lane outside. The same two fronts that stand there, not a painted sheet.
    for(const FPlot& S:Plots)if(S.House==Meter || S.House==Dose || S.House==Spout)
    {
        FLot L{};L.Front=V(S.U+S.W*.5-75.3,S.R-4.9);L.X=V(-1,0);L.Width=S.W;L.Depth=S.D;L.Floors=S.Floors;L.Seed=Key(S.House,S.Number,4127);L.Number=S.Number;L.Lane=S.House;
        LaneFront(P,L,1,-.05);
    }
    P.Basis(V::ZeroVector,V(1,0));
    P.Box(0,-1.2,-.13,30.,2.3,.1,0x6B6154,10);P.Box(0,-4.9,-.23,30.,5.1,.1,0x4A443E,9);P.Box(0,-8.7,-.13,30.,2.5,.1,0x6B6154,10);
    // The house above and behind this room keeps the sun off the lane, as it does outside.
    P.Box(0,D+.7,8.,34.,.3,20.,Dark,7);

    // Floor: boards, and a run of worn flags where thirty years of queues have stood.
    for(int K=0;K<22;++K){const double X=-W+.2+K*.4;P.Box(X,D*.5,-.06,.39,D,.12,K%5==2?0x5A3F2A:K%3?0x4F3826:0x483222,4);}
    for(int K=0;K<11;++K)for(int M=0;M<2;++M)P.Box(.02+M*.86-.0,.5+K*.82,-.028,.84,.8,.07,(K+M)%3?0x7F7663:0x90866F,10);
    for(int K=0;K<4;++K)P.Box(.45+K*.02,9.5+K*.82,-.028,1.5,.8,.07,K%2?0x7F7663:0x6F6756,10);

    // Front wall from inside. The case backs stay open, so the shop sees the street and the street sees the shop.
    TArray<FLaneHole> Lights;Lights.Add({-4.2,-1.01,.62,3.6});Lights.Add({1.01,4.2,.62,3.6});Lights.Add({-.85,.85,0,3.45});
    Fr.Wall(-W,W,0,T,Lights,Lime);
    for(int S:{0,1})
    {
        const FLaneHole& H=Lights[S];Fr.Jambs(H,-.25,0,Oak,4);
        Fr.Bar(H.X0-.1,H.X1+.1,.1,.62,0,.05,Dado,4);Fr.Bar(H.X0-.1,H.X1+.1,.56,.62,-.25,.62,Oak,4);
        for(int K=0;K<=3;++K){const double Q=H.X0+(H.X1-H.X0)*K/3;Fr.Bar(Q-.028,Q+.028,.62,3.6,-.25,-.18,Oak,4);}
        for(double Q:{1.9,3.15})Fr.Bar(H.X0,H.X1,Q-.03,Q+.03,-.25,-.18,Oak,4);
        // Urns and cups stand where they stand from outside.
        for(int K=0;K<3;++K)
        {
            const double X=(S?-1.:1.)*(1.75+K*.95);
            R.Tube({X,.37,.66},{X,.37,1.12},.2,Copper,1,12);R.Tube({X,.37,1.12},{X,.37,1.22},.2,Copper,1,12,.05);R.Tube({X,.37,1.22},{X,.37,1.27},.04,Brass,1,8);
        }
        const double Mid=(H.X0+H.X1)*.5;
        // Half curtain on a rail: the sitters are seen from the chest up.
        Fr.Tube(FrontF.V(H.X0,2.62,.07),FrontF.V(H.X1,2.62,.07),.018,Brass,1,6);
        for(int K=0;K<6;++K){const double A=S?H.X1-.62+K*.1:H.X0+.02+K*.1;Fr.Bar(A,A+.09,.7,2.6,.05+(K%2)*.035,.07+(K%2)*.035,K%2?0x7C4232:Red,5);}
        P.Box(-Mid,.03,3.86,3.3,.1,.1,Oak,4);
    }
    Fr.Jambs(Lights[2],-.95,0,Oak,4);
    for(int S:{-1,1})
    {
        const double X=S*.43;P.Box(X,-.06,1.2,.8,.06,2.3,Dado,4);P.Box(X,-.02,.55,.56,.03,.7,0x1B322E,4);P.Box(X,-.02,1.72,.56,.03,1.,Bone,2,.35);
        for(int K=-1;K<2;++K)P.Box(X+K*.19,.0,1.72,.025,.02,1.,Oak,4);
        R.Tube({S*.09,.0,1.05},{S*.09,.07,1.05},.02,Brass,1,8);R.Tube({S*.09,.07,.93},{S*.09,.07,1.17},.018,Brass,1,8);
    }
    P.Box(0,-.05,1.2,.07,.09,2.3,Oak,4);P.Box(0,-.05,2.42,1.7,.12,.1,Oak,4);P.Box(0,-.06,2.95,1.66,.02,.95,Bone,2,.4);for(int K=-1;K<2;++K)P.Box(K*.42,-.03,2.95,.03,.03,.95,Oak,4);
    Fr.Bar(-.95,.95,3.45,3.55,0,.08,Oak,4);

    // Side and back walls: dado, rail, limewash browned by steam towards the ceiling.
    auto Clothe=[&](const FLaneWall& E,double X0,double X1,const TArray<FLaneHole>& Holes)
    {
        E.Wall(X0,X1,0,3.05,Holes,Lime);E.Wall(X0,X1,3.05,T,Holes,Smoke);
        double A=X0;
        auto Run=[&](double B){if(B-A<.1)return;E.Bar(A,B,0,1.22,0,.035,Dado,4);E.Bar(A,B,1.22,1.29,0,.07,Oak,4);E.Bar(A,B,0,.16,.035,.06,Oak,4);
            const int N=FMath::Max(1,FMath::RoundToInt((B-A)/.62));for(int K=0;K<=N;++K){const double Q=A+(B-A)*K/N;E.Bar(FMath::Max(A,Q-.035),FMath::Min(B,Q+.035),.16,1.22,.035,.055,Dado,4);}};
        for(const auto& H:Holes)if(H.Z0<1.2){Run(H.X0-.08);A=H.X1+.08;}
        Run(X1);
    };
    const TArray<FLaneHole> None;
    Clothe(Le,0,D,None);Clothe(Ri,-D,0,None);
    TArray<FLaneHole> Yard;Yard.Add({-3.6,-2.2,2.,3.2});Ba.Wall(-W,W,0,T,Yard,0x6D6455,7);Ba.Window(Yard[0],.2,FLaneWall::Barred,.8,1);
    TArray<FLaneHole> Arch;Arch.Add({-.55,1.45,0,2.75});Clothe(Pa,-3.2,W,Arch);
    Pa.Jambs(Arch[0],-.3,0,Oak,4);for(int S:{0,1})Pa.Bar(S?1.45:-.71,S?1.61:-.55,0,2.75,0,.07,Oak,4);Pa.Bar(-.78,1.68,2.75,2.95,0,.1,Oak,4);
    // Its far face, seen on the way back out.
    const FStreetElevation RearF=Side({0,Part+.3,0},{-1,0,0},{0,1,0},2*W,6);const FLaneWall Re{RearF,C,106,true};
    TArray<FLaneHole> Back;Back.Add({-1.45,.55,0,2.75});Re.Wall(-W,W,0,T,Back,0x6D6455,7);
    Room.Block(-2.6,Part+.15,3.7,.3);Room.Block(3.,Part+.15,2.8,.3);

    // Ceiling: boards on five beams, with the well over the stair left open and dark.
    for(int K=0;K<11;++K)
    {
        const double X=-W+.4+K*.8,Y1=X< -3.25?6.9:D;P.Box(X,Y1*.5-.15,T+.03+.012*(K%2),.82,Y1+.3,.06,K%2?0x6B583E:0x62513A,4);
    }
    P.Box(-3.85,8.2,T+2.4,1.2,2.8,.06,Dark,4);P.Box(-3.2,8.2,T+1.2,.06,2.8,2.4,0x3B3226,4);P.Box(-3.8,Part,T+1.2,1.3,.06,2.4,0x3B3226,4);P.Box(-3.8,6.85,T+1.2,1.3,.06,2.4,0x3B3226,4);P.Box(-W-.03,8.2,T+1.2,.06,2.8,2.4,0x3B3226,4);
    for(double Y:{1.75,3.7,5.65,7.6})P.Box(Y>7.?.62:0,Y,T-.13,Y>7.?7.55:8.8,.2,.26,Oak,4);

    // Counter: a stone top on panelled legs, cut by the flap. It bends the queue to the right hand.
    constexpr double Cx=1.95,Cy=5.35,Cl=5.9;
    Solid(Cx,Cy,.5,.62,Cl,1.,Dado,4);P.Box(Cx-.02,Cy,1.035,.82,Cl+.12,.07,0x3A3834,0);P.Box(Cx-.42,Cy,1.035,.02,Cl+.12,.05,Copper,1);
    for(int K=0;K<9;++K){const double Y=Cy-Cl*.5+.33+K*.655;P.Box(Cx-.325,Y,.55,.03,.5,.68,0x2B4D46,4);P.Box(Cx-.345,Y,.55,.02,.36,.54,0x1B322E,4);}
    R.Tube({Cx-.5,Cy-Cl*.5+.1,.17},{Cx-.5,Cy+Cl*.5-.1,.17},.024,Brass,1,8);for(int K=0;K<5;++K)P.Beam({Cx-.5,Cy-2.7+K*1.35,.17},{Cx-.31,Cy-2.7+K*1.35,.17},.022,Brass,1);
    // Three pressure urns on the counter, fed from the ceiling. The middle one is cold.
    for(int K=0;K<3;++K)
    {
        const double Y=5.+K*.85,X=2.08;const uint32 Skin=K==1?0x6D6A5C:Copper;
        R.Tube({X,Y,1.07},{X,Y,1.16},.27,Iron,1,14,.23);R.Tube({X,Y,1.16},{X,Y,1.82},.24,Skin,1,16,.27);R.Tube({X,Y,1.82},{X,Y,2.02},.27,Skin,1,16,.07);
        for(double Q:{1.3,1.7})R.Tube({X,Y,Q},{X,Y,Q+.035},.275,Brass,1,16);
        R.Tube({X,Y,2.02},{X,Y,3.3},.032,K==1?0x4C7A6C:Copper,1,8);R.Tube({X,Y,2.35},{X,Y,2.45},.06,Brass,1,8);
        P.Beam({X-.25,Y,1.34},{X-.42,Y,1.34},.045,Brass,1);P.Beam({X-.42,Y,1.36},{X-.42,Y,1.26},.04,Brass,1);P.Beam({X-.4,Y-.07,1.4},{X-.4,Y+.07,1.4},.025,Iron,1);
        R.Tube({X-.26,Y,1.62},{X-.3,Y,1.62},.075,Brass,1,12);R.Tube({X-.3,Y,1.62},{X-.301,Y,1.62},.06,Bone,2,12,.0);
        if(K==1){P.Box(X-.29,Y,1.5,.02,.34,.17,Bone,5);}
    }
    // Feed main: in from the lane, over the counter, through the partition, to the boiler.
    R.Tube({2.08,.0,3.3},{2.08,Part+1.9,3.3},.07,Copper,1,12);for(double Y:{1.2,3.2,5.8,8.2,10.4}){R.Tube({2.08,Y,3.3},{2.08,Y+.1,3.3},.105,Iron,1,12);P.Beam({2.08,Y+.05,3.4},{2.08,Y+.05,3.9},.03,Iron,1);}
    // The day's cups: thirty hooks over the counter, and what is left on them.
    P.Box(1.5,5.25,2.62,.05,3.4,.1,Oak,4);for(double Y:{3.65,6.85})P.Beam({1.5,Y,2.65},{1.5,Y,3.75},.03,Iron,1);
    for(int K=0;K<15;++K){const double Y=3.75+K*.215;P.Beam({1.5,Y,2.57},{1.5,Y,2.52},.012,Brass,1);if(K<4 || K==7 || K==12)Cup(1.5,Y,2.435,K%3?Bone:0x4C7A6C);}
    for(int K=0;K<9;++K)Cup(1.72+(K%3)*.1,2.75+(K/3)*.11,1.07,K%4?Bone:0x4C7A6C);
    // Till, slate and the spike of ration slips, at the end by the door: nobody leaves without passing it.
    P.Box(1.98,3.85,1.24,.4,.46,.34,0x3A2418,4);P.Box(1.86,3.85,1.45,.2,.42,.1,Brass,1);P.Box(1.77,3.85,1.52,.03,.3,.14,Bone,2,.2);
    P.Beam({1.76,3.4,1.07},{1.76,3.4,1.32},.012,Iron,1);for(int K=0;K<6;++K)P.Box(1.76,3.4,1.09+K*.022,.12+.01*(K%3),.09,.006,K%2?Bone:0xB9A47C,5);

    // Back shelves: tins to the beam, thinning out as they go up.
    for(int K=0;K<4;++K)P.Box(4.22,2.3+K*2.05,1.72,.32,.06,2.9,Oak,4);
    Solid(4.14,5.37,.46,.46,6.2,.92,0x33261B,4);P.Box(4.12,5.37,.94,.52,6.26,.05,Oak,4);
    for(int Q=0;Q<4;++Q)
    {
        const double Z=1.36+Q*.5;P.Box(4.22,5.37,Z,.32,6.15,.035,Oak,4);
        for(int K=0;K<26;++K)
        {
            const int Pick=Key(K,Q,77)%12;const double Y=2.48+K*.232;
            if(FMath::Abs(Y-4.35)<.09 || FMath::Abs(Y-6.4)<.09 || Pick<Q*3)continue;
            static constexpr uint32 Tins[]={0x6E3A2C,0x2F5A4E,0x8E6A34,0x33433F,0x8A8264};
            if(Pick%3)R.Tube({4.2,Y,Z+.02},{4.2,Y,Z+.27+.02*(Pick%4)},.088,Tins[Pick%5],1,10);else P.Box(4.2,Y,Z+.16,.17,.17,.28,Tins[Pick%5],1);
            if(Pick%3==1)P.Box(4.105,Y,Z+.16,.008,.09,.1,Bone,5);
        }
    }
    Ri.Bar(-6.9,-3.9,3.33,3.86,.02,.07,0x1B1E1D,4);Ri.Write(TEXT("ONE CUP EACH"),-5.4,3.67,2.7,.27,.08,0xE8DDBE);Ri.Write(TEXT("TODAY   TILL THE BELL"),-5.4,3.43,2.7,.16,.08,0xB9A47C);

    // Left: a bench on the wall, three tables, coats that belong to somebody.
    Solid(-4.16,2.85,.24,.44,3.9,.46,Oak,4);P.Box(-4.14,2.85,.49,.5,3.94,.05,0x5E422C,4);
    for(int K=0;K<3;++K)
    {
        const double Y=K==2?5.2:1.55+K*1.35,X=K==2?-2.75:-3.35;
        R.Tube({X,Y,.02},{X,Y,.06},.24,Iron,1,12,.2);R.Tube({X,Y,.06},{X,Y,.7},.035,Iron,1,8);R.Tube({X,Y,.7},{X,Y,.735},.33,0x5E422C,4,16);TArray<V> Disc;for(int M=0;M<12;++M)Disc.Add(V(X+.33*FMath::Cos(UE_TWO_PI*M/12.),Y+.33*FMath::Sin(UE_TWO_PI*M/12.)));R.Lid(Disc,.735,0x6B4C33,4);
        Room.Block(X,Y,.5,.5);
        if(K!=1)Cup(X-.1,Y+.08,.737,Bone);if(K==2)Cup(X+.13,Y-.1,.737,0x4C7A6C);
        if(K<2){const double Sx=X+.68;R.Tube({Sx,Y,.42},{Sx,Y,.46},.17,0x5E422C,4,12);TArray<V> Seat;for(int M=0;M<12;++M)Seat.Add(V(Sx+.17*FMath::Cos(UE_TWO_PI*M/12.),Y+.17*FMath::Sin(UE_TWO_PI*M/12.)));R.Lid(Seat,.46,0x6B4C33,4);
            for(int M=0;M<3;++M){const double A=M*2.094+.4;P.Beam({Sx+.09*FMath::Cos(A),Y+.09*FMath::Sin(A),.43},{Sx+.18*FMath::Cos(A),Y+.18*FMath::Sin(A),.0},.03,Iron,1);}Room.Block(Sx,Y,.2,.2);}
    }
    Le.Bar(.9,4.8,1.92,2.02,0,.04,Oak,4);
    for(int K=0;K<9;++K){const double Y=1.1+K*.43;P.Beam({-W+.03,Y,1.97},{-W+.12,Y,2.01},.02,Brass,1);
        if(K==1 || K==4 || K==5){const uint32 Coat=K==1?0x2C3331:K==4?0x4A3527:0x3D2C2C;P.Prism({-W+.1,Y,1.5},{.055,0,.0},{0,.17,0},{0,0,.46},Coat,5,0.);P.Prism({-W+.13,Y,1.22},{.05,0,0},{0,.22,0},{0,0,.3},Coat,5,0.);}}
    // Notices, one pasted over the last. Nobody took the old one down.
    Le.Bar(5.0,5.62,1.55,2.4,0,.006,0xA89C7E,5);Le.Bar(5.1,5.74,1.42,2.2,.006,.012,Bone,5);Le.Write(TEXT("NO CUP"),5.42,2.02,.56,.13,.016,0x3A2418);Le.Write(TEXT("LEAVES THE"),5.42,1.84,.56,.1,.016,0x3A2418);Le.Write(TEXT("HOUSE"),5.42,1.66,.56,.13,.016,0x3A2418);

    // The family's stair, chained at the foot.
    for(int K=0;K<19;++K){const double Y=5.95+K*.19;P.Box(-3.85,Y+.1,.1+K*.1055,1.04,.2,.2+K*.211,K%2?0x5E422C:0x553B28,4);P.Box(-3.85,Y+.0,.205+K*.211,1.08,.05,.03,Oak,4);}
    Room.Block(-3.85,7.75,1.1,3.7);
    P.Box(-3.28,5.92,.62,.1,.1,1.24,Oak,4);R.Tube({-3.28,5.92,1.24},{-3.28,5.92,1.34},.06,Brass,1,8,.02);P.Beam({-3.28,5.92,1.1},{-3.28,8.55,4.},.06,Oak,4);
    for(int K=1;K<12;++K){const double Y=5.92+K*.219;const double A=.19+K*.243;P.Beam({-3.28,Y,FMath::Min(A,3.)},{-3.28,Y,1.1+K*.2415},.022,Iron,1);}
    for(int K=0;K<7;++K){const double A=K/7.,B=(K+1)/7.;auto Sag=[](double Q){return .92-.5*Q*(1.-Q);};P.Beam({-3.28-1.1*A,5.9,Sag(A)},{-3.28-1.1*B,5.9,Sag(B)},.022,Brass,1);}
    P.Box(-3.83,5.88,.66,.34,.012,.17,Bone,5);

    // Boiler room: the drum, its glow, and the tap in a cage with the Valve Office seal on it.
    R.Tube({2.9,11.7,.32},{2.9,11.7,2.5},.72,0x7A4A2C,1,22);R.Tube({2.9,11.7,2.5},{2.9,11.7,2.85},.72,0x7A4A2C,1,22,.16);R.Tube({2.9,11.7,0.},{2.9,11.7,.32},.82,0x4A3A30,0,22,.78);
    for(double Q:{.5,1.2,1.9,2.42})R.Tube({2.9,11.7,Q},{2.9,11.7,Q+.06},.735,Iron,1,22);Room.Block(2.9,11.7,1.5,1.5);
    R.Tube({2.08,11.5,3.3},{2.9,11.7,3.3},.07,Copper,1,12);R.Tube({2.9,11.7,2.85},{2.9,11.7,3.36},.07,Copper,1,12);R.Tube({3.3,12.1,2.6},{3.3,12.1,T},.14,Iron,1,12);
    P.Box(2.2,11.35,.78,.12,.5,.42,Iron,1);P.Box(2.13,11.35,.78,.02,.36,.26,0xF08A3A,2,2.2);for(int K=0;K<5;++K)P.Box(2.115,11.2+K*.075,.78,.02,.02,.28,Iron,1);
    R.Tube({2.21,11.9,1.75},{2.14,11.9,1.75},.13,Brass,1,16);R.Tube({2.14,11.9,1.75},{2.139,11.9,1.75},.11,Bone,2,16,.0);P.Beam({2.13,11.9,1.75},{2.13,11.96,1.83},.012,Red,1);
    Ba.Down(.7,0,T,.055,0x4C7A6C);P.Beam({.7,D-.16,1.05},{.7,D-.42,1.05},.06,Brass,1);P.Beam({.7,D-.42,1.06},{.7,D-.42,.93},.05,Brass,1);
    for(int K=0;K<6;++K){P.Beam({.4+K*.12,D-.55,.72},{.4+K*.12,D-.55,1.42},.016,Iron,1);if(K<5)for(int S:{-1,1})P.Beam({.7+S*.3,D-.05-K*.12,.72},{.7+S*.3,D-.05-K*.12,1.42},.016,Iron,1);}
    for(double Q:{.72,1.42}){P.Beam({.4,D-.55,Q},{1.,D-.55,Q},.03,Iron,1);for(int S:{-1,1})P.Beam({.7+S*.3,D,Q},{.7+S*.3,D-.55,Q},.03,Iron,1);}
    P.Box(.7,D-.58,1.05,.1,.03,.12,Brass,1);P.Box(.7,D-.6,.86,.16,.012,.2,Bone,5);R.Tube({.7,D-.608,.82},{.7,D-.62,.82},.035,0x9C2E22,1,10);
    P.Box(.7,D-.35,.2,.7,.55,.06,0x6A6459,0);P.Box(.7,D-.62,.3,.7,.06,.26,0x6A6459,0);Room.Block(.7,D-.3,.7,.6);
    for(int K=0;K<7;++K){const double X=-3.9+.52*(K%3)+.1*(K/3),Y=12.9-.5*(K/3);P.Prism({X,Y,.2+.36*(K>4)},{.24,.05,0},{-.04,.19,0},{0,.02,.2},K%2?0x7A6A4C:0x6B5C42,5,0.);}
    Room.Block(-3.3,12.7,2.,1.4);
    // Goods: the hatch in the boards behind the counter, one leaf up, and a sling on the beam.
    P.Box(3.05,8.75,.012,1.1,1.1,.03,Iron,1);P.Box(3.05,8.75,.03,.98,.98,.012,Dark,4);P.Prism({3.05,9.28,.48},{.5,0,0},{0,.02,.0},{0,.06,.46},0x5E422C,4,0.);Room.Block(3.05,8.8,1.1,1.1);
    P.Beam({3.05,8.75,3.95},{3.05,8.75,2.6},.018,Iron,1);R.Tube({3.05,8.7,3.7},{3.05,8.8,3.7},.11,Iron,1,12);P.Beam({3.05,8.75,2.6},{3.05,8.82,2.48},.03,Iron,1);

    // The three customers of LanePeople.inl are not to be walked through.
    Room.Block(1.16,4.1,.36,.36);Room.Block(.3,5.9,.36,.36);Room.Block(-2.1,5.2,.36,.36);
    // Four shaded lamps carry the room, everything else is spill: window, boiler, a low lamp by the stair.
    for(const V& At:{V(.95,4.4),V(-1.55,2.7),V(1.5,8.3),V(-2.2,6.)})
    {
        const double X=At.X,Y=At.Y;
        P.Beam({X,Y,T},{X,Y,2.72},.02,Iron,1);R.Tube({X,Y,2.46},{X,Y,2.74},.36,0x1D3532,1,18,.07);R.Tube({X,Y,2.44},{X,Y,2.46},.36,Brass,1,18);R.Tube({X,Y,2.36},{X,Y,2.5},.08,Lamp,2,10,.06);
        P.Quad({X-.07,Y-.07,2.36},{X-.07,Y+.07,2.36},{X+.07,Y+.07,2.36},{X+.07,Y-.07,2.36},Lamp,2,2.4);
        Room.Lamps.Add({X,Y,2.28});
    }
    Room.Lamps.Add({-W+.42,5.33,2.6});Room.Lamps.Add({1.75,11.35,1.15});Room.Lamps.Add({-1.2,12.2,3.});
    P.Beam({-1.2,12.2,T},{-1.2,12.2,3.3},.02,Iron,1);R.Tube({-1.2,12.2,3.1},{-1.2,12.2,3.3},.26,Iron,1,12,.06);P.Beam({-1.2,12.2,3.02},{-1.2,12.2,3.16},.1,Lamp,2,1.8);
    Le.Bar(5.3,5.36,2.6,2.9,0,.2,Iron,1);P.Box(-W+.27,5.33,2.62,.13,.13,.2,Lamp,2,1.6);
}
