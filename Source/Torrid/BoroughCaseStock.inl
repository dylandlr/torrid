// Mercer. All dimensions in metres in the elevation's own coordinate system.
// The same turns drive the Blender proof and every display along the street.
struct FCaseStock
{
    struct FTurn{double H,R;int Finish;};
    #include "ShopProfiles.inl"
    const FStreetElevation& F;
    bool Distant;
    static constexpr uint32 Gilt=0xe0a356,Timber=0x623622,Ink=0x212d31,Paper=0xe6ca92;
    template<int N> void Vessel(const FTurn (&Style)[N],double X,double Bottom,double Radius,double Deep,
        double Tall,double Centre,uint32 Body,int Material,int Sides,int Index,double Lean=0.)const
    {
        const bool Stave=&Style[0]==&Cask[0],Stem=&Style[0]==&Taper[0];
        if(Distant)
        {
            for(int K=1;K<N;++K)
            {
                const auto A=Style[K-1],B=Style[K];
                auto End=[&](FTurn Q,double Side){return F.V(X+Lean*Q.H+Side*Radius*Q.R,Bottom+Tall*Q.H,Centre+Deep*.68);};
                const bool Band=B.Finish==1;
                F.P.Quad(End(A,-1),End(A,1),End(B,1),End(B,-1),Band?(Stave?0x42413a:Gilt):Body,Band?1:Material,Stem?.32:.078);
            }
            return;
        }
        const double Step=UE_TWO_PI/Sides;
        // Continuous polar UVs. Share radial normals around the wall. Keep
        // the crease at a rolled brass edge or the top of a lid.
        const Z Along(F.P.XAxis,0.),Forward(Left(F.P.XAxis),0.);
        for(int J=0;J<Sides;++J)
        {
            const double A=(J-.5)*Step,B=A+Step;
            double Sn[]={FMath::Sin(A),FMath::Sin(B)},Cs[]={FMath::Cos(A),FMath::Cos(B)};
            auto At=[&](int K,int Side)
            {
                const FTurn U=Style[K];
                return F.V(X+Radius*U.R*Sn[Side]+Lean*U.H,Bottom+Tall*U.H,Centre+Deep*U.R*Cs[Side]);
            };
            for(int K=1;K<N;++K)
            {
                const int Role=Style[K].Finish;
                const int M=Role==1?1:Role==2?4:Material;
                const bool Band=Role==1;
                const uint32 Colour=Band?(Stave?0x42413a:Gilt):Role==2?(&Style[0]==&Loaf[0]?0xe5ae62:0x975235):
                    Stave?((J+Index)%3?0x9d5b37:0xc18051):Body;
                const double Glow=Band?.098:Stem?.32:Stave?.031:.078;
                FBatch& G=F.P.B[M];
                const int First=G.Points.Num();
                F.P.Quad(At(K-1,0),At(K-1,1),At(K,1),At(K,0),Colour,M,Glow);
                if(G.Points.Num()!=First+4)continue;
                const double Slope=Style[K].R-Style[K-1].R,Gain=Tall*(Style[K].H-Style[K-1].H);
                for(int L=0;L<4;L++)
                {
                    const int Q=First+L,Side=L==0||L==3?0:1,Level=K-(L<2);
                    const Z Tan=(Along*(Cs[Side]*Radius)+Forward*(Sn[Side]*Deep)).GetSafeNormal();
                    const Z Up=Along*(Sn[Side]*Radius*Slope+Lean*(Style[K].H-Style[K-1].H))
                        -Forward*(Cs[Side]*Deep*Slope)+Z(0,0,Gain);
                    if(!Stave)
                    {
                        G.Normals[Q]=Z::CrossProduct(Tan,Up).GetSafeNormal();
                        G.Tangents[Q]=FProcMeshTangent(Tan,false);
                    }
                    // The atlas is not stretched over the entire object.
                    G.UV[Q]=V(.169*Index+(J+Side)*Step*Radius*.55,.127*Index+Style[Level].H*Tall*.57);
                    const double AO=(Level==0?.45:Level==1?.76:1.)*(.74+.26*Cs[Side]);
                    const FLinearColor Dye=FLinearColor::FromSRGBColor(FColor((Colour>>16)&255,(Colour>>8)&255,Colour&255));
                    G.Colors[Q]=(Dye*float(AO)).ToFColor(false);
                }
            }
            const Z Lid=F.V(X+Lean,Bottom+Tall,Centre);
            F.P.Quad(Lid,At(N-1,0),At(N-1,1),Lid,Stave?Timber:Stem?Body:Style[N-1].Finish?0x9d693a:Body,Stave?4:Material,.055);
        }
    }
    // A local imprint. The small diamond sits on the tangent at the label centre.
    void Seal(double X,double Z0,double H,double D,int Id,uint32 Dye,bool Apothecary=false)const
    {
        auto Diamond=[&](double W,double Size,double Depth,uint32 Tint)
        {
            F.P.Quad(F.V(X-W,Z0,Depth),F.V(X,Z0-Size,Depth),F.V(X+W,Z0,Depth),F.V(X,Z0+Size,Depth),Tint,5,.17);
        };
        Diamond(H*.78,H,D,Dye);
        Diamond(H*.62,H*.80,D+.001,Gilt);
        Diamond(H*.51,H*.66,D+.002,Dye);
        if(Apothecary)
        {
            F.Plane(X,Z0,H*.56,H*.142,D+.003,Paper,5,.23);
            F.Plane(X,Z0,H*.142,H*.80,D+.0032,Paper,5,.23);
        }
        else
        {
            Diamond(H*.23,H*.39,D+.003,Paper);
            for(double S:{-1.,1.})
                for(double B:{-1.,1.})F.Plane(X+S*H*.61,Z0+B*H*.489,H*(Id%2?.243:.31),H*.059,D+.002,Dye,5,.12);
        }
    }
    // The label wraps onto both sides. Its narrow line follows the same radius.
    void Ticket(double X,double Z0,double R,double D,double C,double H,int Number,uint32 Colour,bool Apothecary=false)const
    {
        if(Distant){F.Plane(X,Z0,R*1.6,H*2.,C+D,Paper,5,.11);return;}
        for(int J=-2;J<2;++J)
        {
            auto Band=[&](double Low,double High,double Pad,uint32 Tint)
            {
                auto Vtx=[&](int K,double V0){return F.V(X+(R+Pad)*FMath::Sin(K*.462),Z0+V0,C+(D+Pad)*FMath::Cos(K*.462));};
                F.P.Quad(Vtx(J,Low),Vtx(J+1,Low),Vtx(J+1,High),Vtx(J,High),Tint,5,.11);
            };
            Band(-H,H,.006,Paper);
            Band(H*.73,H*.85,.008,Colour);
            Band(-H*.85,-H*.73,.008,Colour);
        }
        Seal(X,Z0,H*.65,C+D+.011,Number,Colour,Apothecary);
    }
    void Chemist(double X,double Base,double Width,int Pick)const
    {
        constexpr uint32 Dye[]={0x207c72,0x8e371f,0x326281,0x487459,0xb55e26,0x593052};
        for(int J=0;J<5;J++)
        {
            const int Id=Pick+J*7;
            const double U=X+(J-2)*Width*.172;
            const double H=.365+.063*(Id%4)+(J==2?.182:0.);
            const double R=FMath::Min(.087,Width*.071)*(J==2?1.15:.94);
            const double D=.046,C=.162+.005*(Id%2);
            if(J%2)Vessel(Broad,U,Base,R,D,H,C,Dye[Id%6],2,12,Id);
            else Vessel(Flask,U,Base,R,D,H,C,Dye[Id%6],2,12,Id);
            Ticket(U,Base+.329*H,R,D,C,.066,Id,0x933927,true);
        }
    }
    void Books(double X,double Base,double W,int Seed)const
    {
        constexpr uint32 Binding[]={0x944127,0x326861,0x85532c,0x436274,0x7d3340,0x825d38,0x344233};
        const double Gap=FMath::Min(.147,W/10.);
        for(int J=0;J<9;++J)
        {
            const int Id=J+Seed;
            const double U=X+(J-4)*Gap,H=.382+.034*((Id*3+J*2+J*J)%7);
            const double Spine=.188+.008*(Id%4),B=Base+.006;
            const uint32 Dye=Binding[Id%7];
            if(Distant)
            {
                F.Plane(U,B+H*.5,Gap*.97,H,Spine,Dye,8,.23);
                F.Plane(U,B+H-.06,Gap,.017,Spine+.015,Gilt,1,.13);
                continue;
            }
            F.P.Box(U,-(Spine+.114)*.5,B+H*.5,Gap*.92,Spine-.114,H,Paper,5,.09);
            for(double Sign:{-1.,1.})
                F.P.Box(U+Sign*Gap*.445,-(Spine+.111)*.5,B+H*.5,.009,Spine-.111,H+.012,Dye,8,.067);
            for(int K=0;K<4;++K)
            {
                auto Vtx=[&](int L,double V0){const double T=L*.25;return F.V(U+Gap*(T-.5)*.96,B+V0,Spine+.02*FMath::Sin(T*UE_PI));};
                F.P.Quad(Vtx(K,-.004),Vtx(K+1,-.004),Vtx(K+1,H+.004),Vtx(K,H+.004),Dye,8,.29);
            }
            for(double V0:{.061,H-.06,H-.182})
                F.P.Box(U,-Spine-.012,B+V0,Gap*.973,.024,.011,Gilt,1,.131);
            F.Plane(U,B+H-.12,Gap*.74,.084,Spine+.021,Id%2?0x37221c:Ink,4,.041);
            Seal(U,B+H-.119,.038,Spine+.025,Id,Gilt);
            F.Plane(U,B+.089,Gap*.68,.005,Spine+.022,Gilt,1,.22);
            F.Plane(U,B+.114,Gap*.52,.006,Spine+.022,Gilt,1,.22);
        }
        if(!Distant)F.P.Box(X,-.164,Base+.718,Gap*9.3,.112,.045,Timber,4);
        F.Plane(X,Base+.717,Gap*9.3,.012,.222,Gilt,1,.11);
    }
    void Produce(double X,double Base,double Width,int Id,bool Bread)const
    {
        const double Span=FMath::Min(Width*.93,2.38);
        const double Pitch=Span/12.5;
        if(Distant)F.Plane(X,Base+.15,Span,.30,.214,0x92552b,4);
        else F.P.Box(X,-.121,Base+.151,Span,.166,.284,0x4c2f1e,4);
        for(int J=0;J<3;++J)
        {
            const int K=J-1;
            const double Mid=X+K*4.1*Pitch;
            if(!Distant){
            for(int S:{-1,1})F.P.Box(Mid+S*Pitch*1.95,-.15,Base+.167,.022,.207,.331,0xcb8a42,4);
            for(int I=0;I<3;I++)F.P.Box(Mid,-.215,Base+.061+.111*I,Pitch*3.94,.033,.083,I==1?0x854626:0xaa6835,4);
            F.Plane(Mid,Base+.187,.174,.09,.233,Paper,5,.121);
            F.EnamelNumber((Id+J)%7+1,Mid,Base+.187,.066,.236,Ink);
            }
            for(int I=0;I<4;++I)
            {
                const double H=Pitch*(Bread?.7:1.11+.055*((Id+I+J)%3));
                const double U=Mid+(I-1.5)*Pitch,Lift=Base+.293;
                if(Bread)Vessel(Loaf,U,Lift,Pitch*.488,.076,H,.141,0xd89a47,5,8,I+Id);
                else
                {
                    const uint32 Dye=J==0?(I%2?0xcc4420:0xdd6824):J==1?(I%2?0xc5b145:0xe7b954):I%2?0x90a039:0x728f3e;
                    Vessel(Pear,U,Lift,Pitch*.465,.071,H,.134,Dye,0,8,I+Id);
                    if(Distant)continue;
                    const double S=I%2?1.:-1.;
                    F.P.Beam(F.V(U,Lift+H-.009,.134),F.V(U+.016*S,Lift+H+.041,.132),.009,Timber,4);
                    F.P.Quad(F.V(U,Lift+H,.143),F.V(U+.043*S,Lift+H+.024,.166),F.V(U+.085*S,Lift+H+.02,.135),F.V(U+.041*S,Lift+H+.003,.125),0x628038,5,.051);
                }
            }
        }
    }
    void Candles(double X,double Base,double W,int Id)const
    {
        const double Pitch=FMath::Min(.201,W*.16);
        F.P.Box(X,-.166,Base+.045,5.71*Pitch,.127,.09,Timber,4);
        F.Plane(X,Base+.031,5.68*Pitch,.018,.231,Gilt,1,.11);
        for(int J=-2;J<=2;++J)
        {
            const double U=X+J*Pitch,H=.635-.134*FMath::Abs(J)+.043*((Id+2+J)%3);
            const double T=Base+.09;
            Vessel(Taper,U,T,.072,.049,H,.165,J%2?0xffd78a:0xfce5b6,5,10,J+2);
            if(Distant){F.Plane(U,T+H+.048,.031,.098,.166,0xffd06a,3,2.49);continue;}
            F.P.Beam(F.V(U,T+H,.165),F.V(U,T+H+.048,.165),.008,Ink,4);
            for(int K=0;K<6;++K)
            {
                auto Tip=[&](int M,double H0,double R){return F.V(U+R*FMath::Cos(M*UE_TWO_PI/6.)+.01*H0,T+H+.023+.097*H0,.166+R*FMath::Sin(M*UE_TWO_PI/6.));};
                F.P.Quad(Tip(K,0.,.007),Tip(K+1,0.,.007),Tip(K+1,.32,.021),Tip(K,.32,.021),0xff9236,3,1.92);
                const Z Apex=Tip(0,1.,0.);
                F.P.Quad(Tip(K,.32,.021),Tip(K+1,.32,.021),Apex,Apex,0xffd06a,3,2.49);
            }
        }
    }
    void Barrels(double X,double Base,double W,int Id)const
    {
        const double Gap=FMath::Min(.712,W*.293);
        for(int J=-1;J<=1;++J)
        {
            const int N=Id+J+1;
            const double U=X+J*Gap,H=.612+.068*(N%3),R=FMath::Min(.223,Gap*.444);
            Vessel(Cask,U,Base,R,.095,H,.137,0xa35825,4,14,N);
            if(Distant)continue;
            const double Centre=Base+.501*H;
            F.P.Box(U,-.235,Centre,.183,.019,.137,0xb7753e,1);
            F.Plane(U,Centre,.163,.12,.246,Paper,5,.089);
            F.EnamelNumber(14+N%71,U,Centre,.078,.251,Ink);
            for(double A:{.035,.301,.72,.964})
                for(int I=-2;I<=2;++I)
                {
                    const double S=I*UE_TWO_PI/14.;
                    F.Plane(U+R*FMath::Sin(S)*(A<.1||A>.9?.84:.967),Base+H*A,.013,.013,.141+.095*FMath::Cos(S)*(A<.1||A>.9?.86:.98),Gilt,1,.1);
                }
        }
    }
    void Bolts(double X,double Base,double W,int Id)const
    {
        constexpr uint32 Dyes[]={0x9b4335,0x3b6748,0xe5ad51,0x762e3f,0x42797f};
        const double Step=FMath::Min(.218,W*.154);
        for(int I=-2;I<=2;++I)
        {
            const double Tilt=I*.071,U=X+I*Step,H=.639+.049*((I+Id+2)%4);
            const double R=Step*.45;
            Vessel(Roll,U,Base,R,.043,H,.167,Dyes[I+2],8,10,I+2,Tilt);
            if(Distant)continue;
            for(int K=0;K<4;++K)
            {
                auto Edge=[&](int J,double T){const double A=(J-2)*.626;return F.V(U+T*Tilt+(R+.006)*FMath::Sin(A),Base+H*T,.167+.051*FMath::Cos(A));};
                F.P.Quad(Edge(K,.403),Edge(K+1,.403),Edge(K+1,.538),Edge(K,.538),Paper,5,.124);
            }
            Seal(U+Tilt*.473,Base+H*.467,.037,.221,Id,Dyes[I+2]);
        }
    }
    void Jars(double X,double Base,double W,int Id)const
    {
        constexpr uint32 Dyes[]={0x174d4b,0xb45428,0x23485b,0x9c2d26,0x557348};
        const double Step=FMath::Min(.349,W*.179);
        for(int I=-2;I<=2;++I)
        {
            const int N=Id+I+2;
            const double U=X+Step*I,R=FMath::Min(.136,Step*.402),H=.38+.063*((N*3+I*I)%5);
            Vessel(BellJar,U,Base,R,.081,H,.143,Dyes[N%5],2,12,N);
            Ticket(U,Base+H*.359,R*.93,.075,.143,.077,N,Dyes[N%5]);
        }
    }
};
static void VeyOrder(const FStreetElevation& E,FShopCounter::EKind Kind,double X,double H,double W,int Id)
{
    FPen& P=E.P;
    P.BlockData.Counters.Add(FShopCounter{P.Base,P.XAxis,P.Alt,X,H,W,Id,Kind,P.Contour,false});
}

// Distant counters retain the same profile stations and placement. Only update
// the affected parcel when a display crosses the near or far threshold.
static void VeyRestock(FBrick& Block,ATidePawn* Pawn,V Eye)
{
    if(!Block.Counters.Num() || !Block.Mesh)return;
    bool Dirty=Block.StockStart<0;
    for(auto& Shelf:Block.Counters)
    {
        const double Range=Shelf.Close?36.:28.;
        const bool Detail=(Shelf.Origin+Shelf.Axis*Shelf.X-Eye).SizeSquared()<Range*Range;
        Dirty|=Shelf.Close!=Detail;
        Shelf.Close=Detail;
    }
    if(!Dirty)return;
    // Changing one section makes the engine copy the whole mesh again, which for a detailed block means a long frame.
    // So the shelves have a small mesh of their own. -NoOwnStock puts them back in the block.
    static const bool OwnStock=!FParse::Param(FCommandLine::Get(),TEXT("NoOwnStock"));
    if(OwnStock && !Block.Stock)
    {
        auto* Shelves=NewObject<UProceduralMeshComponent>(Pawn);
        Shelves->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Shelves->SetCanEverAffectNavigation(false);
        Shelves->SetCastShadow(Block.LOD>=1);
        Shelves->SetupAttachment(Block.Mesh);
        Shelves->RegisterComponent();
        Block.Pieces.Add(Shelves);
        Block.Stock=Shelves;
        Block.StockStart=Block.StockEnd=0;
    }
    auto* Holder=OwnStock?Block.Stock:Block.Mesh;
    if(Block.StockStart<0)Block.StockStart=Holder->GetNumSections();
    FPen P(Block);
    for(const auto& S:Block.Counters)
    {
        P.Basis(S.Origin,S.Axis,S.Alt,S.Contour);
        const FStreetElevation E{P,{0,0,0},{1,0,0},{0,-1,0},S.Width};
        const FCaseStock Stock{E,!S.Close};
        const double U=S.X,B=S.Bottom,W=S.Width;
        const int N=S.Seed;
        switch(S.Kind)
        {
            case FShopCounter::Clinic:Stock.Chemist(U,B,W,N);break;
            case FShopCounter::Library:Stock.Books(U,B,W,N);break;
            case FShopCounter::Fruit:case FShopCounter::Bread:Stock.Produce(U,B,W,N,S.Kind==FShopCounter::Bread);break;
            case FShopCounter::Candles:Stock.Candles(U,B,W,N);break;
            case FShopCounter::Casks:Stock.Barrels(U,B,W,N);break;
            case FShopCounter::Cloth:Stock.Bolts(U,B,W,N);break;
            case FShopCounter::Tea:Stock.Jars(U,B,W,N);break;
        }
    }
    Block.Count-=Block.StockFaces;
    Block.StockFaces=0;
    int Section=Block.StockStart;
    for(int I=0;I<UE_ARRAY_COUNT(P.B);++I)
    {
        auto& A=P.B[I];
        if(!A.Points.Num())continue;
        Block.StockFaces+=A.Indices.Num()/3;
        Holder->SetMaterial(Section,Pawn->BoroughMaterials[I]);
        Holder->CreateMeshSection(Section++,A.Points,A.Indices,A.Normals,A.UV,A.Surface,A.Light,{},A.Colors,A.Tangents,false);
    }
    for(;Section<Block.StockEnd;++Section)Holder->ClearMeshSection(Section);
    Block.StockEnd=Holder->GetNumSections();
    Block.Count+=Block.StockFaces;
    static const bool Clocks=FParse::Param(FCommandLine::Get(),TEXT("PlaySpeed"));
    if(Clocks)UE_LOG(LogTemp,Display,TEXT("PLAYSPEED restock clock %.3f site %.0f %.0f lod %d block triangles %d shelf triangles %d"),
        FPlatformTime::Seconds(),Block.Site.X,Block.Site.Y,Block.LOD,Block.Count,Block.StockFaces);
}

