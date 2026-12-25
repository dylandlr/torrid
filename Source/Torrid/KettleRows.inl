// The Kettle Mile rows: Hall Lane's rules laid over the twelve blocks round it.
// Off unless the game starts with -VeyStreets and -VeyRows. Rules in Docs/Streets/DesignSystem.md.
//
// The generator runs first and ComposeLane second. ComposeRows then takes the ordinary houses off
// the pavement line and sets narrower ones there that touch, turn the corners and leave one way in
// on each long side. Halls, hand-made fronts, landmarks and the houses behind keep their ground.
static bool VeyRows(){return VeyStreets() && FParse::Param(FCommandLine::Get(),TEXT("VeyRows"));}

namespace KettleRow
{
    enum EType{Shop=1,Home,Works,Office,Corner};                  // the lowest three bits of FLot::Row
    enum ERoof{Cloth,Mansard,Steep,Teeth,Fins,Gable,Hip,Roofs};   // the next three
    enum EMark{OpenLeft=1<<10,OpenRight=1<<11,Bridge=1<<12,Lit=1<<13,Shade=1<<14};
    enum EBays{Single,Pairs,Lofty,Broad};                          // two more bits: how the windows upstairs stand
    constexpr double Way=2.1,Least=7.6,Turned=10.;                // passage, least depth, depth of a corner house
    static int Type(const FLot& L){return L.Row&7;}
    static int Roof(const FLot& L){return (L.Row>>3)&7;}
    static int Coat(const FLot& L){return (L.Row>>6)&15;}
    static int Bays(const FLot& L){return (L.Row>>15)&3;}
    // What lights a front at pavement height is the sky, not the sun: the houses opposite stop the low sun, and the sky
    // picture is bright on one side only, about yaw -110. Read off the film at fifteen places, see Docs/Streets/Rows.md.
    static bool Dark(V X){return Dot(-Left(X),V(-.342,-.940))<.3;}
    static int Across(const FLot& L,double A)
    {
        const double Wish=2.15+.12*(L.Seed%997%7);
        return FMath::Max(1,FMath::RoundToInt(2.*A/(Wish*(Bays(L)==Pairs?1.42:Bays(L)==Broad?1.3:1.))));
    }

    // A house's ground as a rectangle: middle of the front, direction, half width and depth.
    struct FGround{V Front,X;double Half,Depth;};
    static bool Meets(const FGround& A,const FGround& B,double Air)
    {
        const V Pa=A.Front+Left(A.X)*(A.Depth*.5),Pb=B.Front+Left(B.X)*(B.Depth*.5);
        for(V Axis:{A.X,Left(A.X),B.X,Left(B.X)})
        {
            auto Reach=[&](const FGround& G){return FMath::Abs(Dot(Axis,G.X))*G.Half+FMath::Abs(Dot(Axis,Left(G.X)))*G.Depth*.5;};
            if(FMath::Abs(Dot(Pb-Pa,Axis))>Reach(A)+Reach(B)+Air)return false;
        }
        return true;
    }
    // A corner house in its own metres. Arm runs from the corner down each street, Turn is half the bend.
    static TArray<V> CornerRing(const FLot& L)
    {
        const double S=FMath::Sin(L.Turn),C=FMath::Cos(L.Turn),Cut=L.Width*.5/C;
        const V At(0,-Cut*S),U(C,-S),W(C,S);
        const double Deep=L.Arm*C/S;
        TArray<V> Ring;
        Ring.Add(At-U*L.Arm);Ring.Add(At-U*Cut);Ring.Add(At+W*Cut);Ring.Add(At+W*L.Arm);
        if(Deep<Turned+.4)Ring.Add(V(0,(At+W*L.Arm).Y+Deep*C));
        else{Ring.Add(At+W*L.Arm+Left(W)*Turned);Ring.Add(At-U*L.Arm+Left(U)*Turned);}
        return Ring;
    }
}

// Where a person stands before a row house's drawn door. Homes and workshops have theirs to one side.
static V RowStep(const FLot& L)
{
    const int T=KettleRow::Type(L);const double S=(L.Seed%997)%2?1.:-1.;
    const double X=T==KettleRow::Home?S*(L.Width*.5-1.55):T==KettleRow::Works?S*(L.Width*.5-2.6):0.;
    return L.Front+L.X*X-Left(L.X)*1.6;
}
// How far a meter bridge moves along its street so that its foot stands before no row door.
static double RowGate(const FBrick& B,V Foot,V X)
{
    for(double Move:{0.,1.3,-1.3,2.,-2.,2.7,-2.7,3.4,-3.4})
    {
        bool Clear=true;
        for(const auto& L:B.Lots)if(L.Row && (RowStep(L)-Foot-X*Move).SizeSquared()<1.75*1.75){Clear=false;break;}
        if(Clear)return Move;
    }
    return 0.;
}

static void ComposeRows(FBrick& B,const TArray<FWay>& Routes,const TArray<V>& Form,int I,int J,int Salt)
{
    using namespace KettleRow;
    if(!VeyRows() || I<-1 || I>1 || J<0 || J>3 || !B.Lots.Num())return;
    FRandomStream Rand(Key(Salt,I+7,5501));
    const int Plot=((I+310)*640+(J+320))*48,Count=Form.Num();

    // 1. What stays. Nothing with a name moves, nor does a landmark.
    TArray<FGround> Fixed;TArray<int> Behind,Spare;
    for(int N=0;N<B.Lots.Num();++N)
    {
        const FLot& L=B.Lots[N];
        if(L.Arcade || L.Lane || L.Floors>7)Fixed.Add({L.Front,L.X,L.Width*.5,L.Depth});
        else if(L.Number==900+N)Behind.Add(N);
        else Spare.Add(N);
    }
    auto Clear=[&](int N)
    {
        const FLot& L=B.Lots[N];const V Mid=L.Front+Left(L.X)*(L.Depth*.5);
        for(int K=B.Solid.Num()-1;K>=0;--K)if((B.Solid[K].Mid-Mid).SizeSquared()<.0001)B.Solid.RemoveAt(K);
    };
    for(int N:Spare)Clear(N);

    // 2. The building line: each pavement edge moved in by the pavement and a step.
    struct FEdge{V A,X;double Len,From,To;int Rank,Id;};
    TArray<FEdge> Edges;TArray<V> Line;
    auto Off=[&](int K){return On(Routes,(Form[K]+Form[(K+1)%Count])*.5,true).Walk+.3;};
    for(int K=0;K<Count;++K)
    {
        const int Q=(K+Count-1)%Count;
        const V Xa=(Form[K]-Form[Q]).GetSafeNormal(),Xb=(Form[(K+1)%Count]-Form[K]).GetSafeNormal();
        const V Pa=Form[K]+Left(Xa)*Off(Q),Pb=Form[K]+Left(Xb)*Off(K);
        const double Bend=Dot(Left(Xa),Xb);
        Line.Add(FMath::Abs(Bend)<.02?Pb+B.Site:Pa+Xa*(Dot(Pb-Pa,Left(Xb))/Dot(Xa,Left(Xb)))+B.Site);
    }
    for(int K=0;K<Count;++K)
    {
        const V X=(Form[(K+1)%Count]-Form[K]).GetSafeNormal();
        const auto& R=On(Routes,(Form[K]+Form[(K+1)%Count])*.5,true);
        const double Len=Dot(Line[(K+1)%Count]-Line[K],X);
        Edges.Add({Line[K],X,Len,0.,Len,R.Rank,R.Id});
    }
    // Every new house stays behind every street's building line.
    auto Inside=[&](const FGround& G)
    {
        for(const auto& St:Routes)
        {
            const V C=G.Front+Left(G.X)*(G.Depth*.5)-B.Site;
            if(Dot(C,St.Normal)+G.Half*FMath::Abs(Dot(G.X,St.Normal))+G.Depth*.5*FMath::Abs(Dot(Left(G.X),St.Normal))>St.Plane-St.Road-St.Walk-.2)return false;
        }
        return true;
    };
    auto Free=[&](const FGround& G,double Air)
    {
        for(const auto& F:Fixed)if(Meets(G,F,Air))return false;
        return true;
    };

    // 3. Corners first. A corner house has two street walls and a door across the cut.
    struct FNew{FLot L;double Order;int Rank;TArray<FGround> Ground,Walls;};
    TArray<FNew> Fresh;
    for(int K=0;K<Count;++K)
    {
        const int Q=(K+Count-1)%Count;FEdge& In=Edges[Q];FEdge& Out=Edges[K];
        const double Turn=.5*FMath::Atan2(Dot(Left(In.X),Out.X),Dot(In.X,Out.X));
        const double Arm=FMath::Min(double(Rand.FRandRange(7.4,9.6)),FMath::Min(In.Len,Out.Len)*.5);
        if(Turn<.12 || Turn>1.05 || Arm<4.6)continue;
        const double S=FMath::Sin(Turn),C=FMath::Cos(Turn),Cut=.98/C,Deep=FMath::Min(Turned,Arm*C/S);
        FNew N{};N.Order=K*1000.;N.Rank=FMath::Max(In.Rank,Out.Rank);
        N.L.X=(In.X+Out.X).GetSafeNormal();N.L.Front=Line[K]+Left(N.L.X)*(Cut*S);
        N.L.Width=Cut*C*2.;N.L.Arm=Arm;N.L.Turn=Turn;N.L.Row=Corner;
        N.L.Depth=(Arm*C/S<Turned+.4?Arm/S:Arm*S+Deep*C)-Cut*S;
        // Three boxes stand in for the bent plan: one along each street and one behind the door.
        const double Lost=Turn>UE_PI*.25?Deep/FMath::Tan(UE_PI-2.*Turn):0.,Run=Arm-Lost;
        N.Ground.Add({Line[K]-In.X*(Lost+Run*.5),In.X,Run*.5,Deep});
        N.Ground.Add({Line[K]+Out.X*(Lost+Run*.5),Out.X,Run*.5,Deep});
        N.Ground.Add({N.L.Front,N.L.X,N.L.Width*.5,FMath::Min(4.,N.L.Depth*.6)});
        bool Fits=true;
        for(const auto& G:N.Ground)Fits=Fits && Free(G,0.) && Inside(G);
        if(!Fits)continue;
        // What stops a walker follows the drawn plan: the street boxes start at the cut, so nothing unseen
        // stands before the door, and one box fills the notch between them at the back.
        const double Open=FMath::Max(Lost,Cut),Meet=C*C*Open/S,Half=N.L.Width*.5;
        N.Walls.Add({Line[K]-In.X*((Open+Arm)*.5),In.X,(Arm-Open)*.5,Deep});
        N.Walls.Add({Line[K]+Out.X*((Open+Arm)*.5),Out.X,(Arm-Open)*.5,Deep});
        N.Walls.Add({N.L.Front,N.L.X,Half,FMath::Min(Meet+.3,N.L.Depth*.8)});
        if(Arm*C/S>=Turned+.4)
        {
            const double Wide=C*Arm-S*Turned,From=FMath::Max(0.,N.L.Depth-S*Arm);
            if(Wide>.3)N.Walls.Add({N.L.Front+Left(N.L.X)*From,N.L.X,Wide,N.L.Depth-From});
        }
        Fresh.Add(N);In.To=In.Len-Arm;Out.From=Arm;
    }
    for(const auto& N:Fresh)for(const auto& G:N.Ground)Fixed.Add(G);

    // 4. The rows. Each free run of a street is cut into whole houses, so the last one ends where it should.
    for(int K=0;K<Count;++K)
    {
        const FEdge& E=Edges[K];
        auto Fits=[&](double T,double Half,double Deep){const FGround G{E.A+E.X*T,E.X,Half,Deep};return Inside(G) && Free(G,-.03);};
        double T=E.From;
        while(T<E.To-4.4)
        {
            if(!Fits(T+.05,.05,Least)){T+=.1;continue;}
            double End=T+.1;
            while(End+.1<=E.To+.001 && Fits(End+.05,.05,Least))End+=.1;
            if(E.To-End<.11)End=E.To;
            const double Long=End-T;
            if(Long<4.4){T=End+.1;continue;}
            // One way through to the ground behind, on any side long enough to spare it.
            const bool Pass=Long>30.;const double Room=Long-(Pass?Way:0.);
            TArray<int> Kinds;TArray<double> Wide;double Sum=0.;int Last=0;
            for(int Guard=0;Guard<24;++Guard)
            {
                const double Roll=Rand.FRand();
                static constexpr double Shops[]={.34,.38,.62,.56},Homes[]={.82,.84,.84,.80};
                int Kind=Roll<Shops[E.Rank]?Shop:Roll<Homes[E.Rank]?Home:E.Rank>1 && Rand.FRand()<.6?Office:Works;
                if(Kind==Last && Kind>Home)Kind=Home;
                const double W=Kind==Shop?Rand.FRandRange(7.8,10.6):Kind==Home?Rand.FRandRange(6.8,8.8):Kind==Works?Rand.FRandRange(9.4,12.):Rand.FRandRange(10.,12.5);
                if(Sum>0. && FMath::Abs(Sum-Room)<=FMath::Abs(Sum+W-Room))break;
                Kinds.Add(Kind);Wide.Add(W);Sum+=W;Last=Kind;
            }
            const double Fit=Room/Sum;const int After=Pass?FMath::Clamp(Kinds.Num()/2-1+Rand.RandRange(0,1),0,Kinds.Num()-2):-1;
            double At=T;
            for(int N=0;N<Kinds.Num();++N)
            {
                const double W=Wide[N]*Fit;
                FNew F{};F.Order=K*1000.+At+1.;F.Rank=E.Rank;
                const double Step=.1*Rand.RandRange(0,3);
                F.L.X=E.X;F.L.Front=E.A+E.X*(At+W*.5)+Left(E.X)*Step;F.L.Width=W;F.L.Row=Kinds[N];
                if(W<5.6 && Kinds[N]!=Home)F.L.Row=Home;
                if(N==After)F.L.Row|=Bridge;
                if(N==0 && T>E.From+.2)F.L.Row|=OpenLeft;
                if(N==Kinds.Num()-1 && End<E.To-.2)F.L.Row|=OpenRight;
                const double Want=Rand.FRandRange(10.,16.);bool Set=false;
                // As deep as it likes, less if a house behind needs its alley. A house behind goes only if it stands in the way.
                for(double D=Want;D>=Least && !Set;D-=.6)
                {
                    const FGround G{F.L.Front,E.X,W*.5,D};
                    if(!Inside(G) || !Free(G,-.03))continue;
                    bool Alley=true;
                    for(int M:Behind){const FLot& L=B.Lots[M];Alley=Alley && !Meets(G,{L.Front,L.X,L.Width*.5,L.Depth},1.7);}
                    if(Alley){F.L.Depth=D;Set=true;}
                }
                if(!Set)for(double D=Want;D>=Least-.31 && !Set;D-=.3)if(Inside({F.L.Front,E.X,W*.5,D}) && Free({F.L.Front,E.X,W*.5,D},-.03)){F.L.Depth=D;Set=true;}
                At+=W+(N==After?Way:0.);
                if(!Set)continue;
                const FGround G{F.L.Front,E.X,W*.5,F.L.Depth};
                for(int Q=Behind.Num()-1;Q>=0;--Q)
                {
                    const FLot& L=B.Lots[Behind[Q]];
                    if(Meets(G,{L.Front,L.X,L.Width*.5,L.Depth},1.2)){Clear(Behind[Q]);Spare.Add(Behind[Q]);Behind.RemoveAt(Q);}
                }
                Fixed.Add(G);F.Ground.Add(G);Fresh.Add(F);
            }
            T=End+.1;
        }
    }
    Fresh.Sort([](const FNew& A,const FNew& C){return A.Order<C.Order;});
    // A block holds 48 doors. Houses behind give way first, the last built before the oldest.
    while(B.Lots.Num()-Spare.Num()+Fresh.Num()>48 && Behind.Num()){const int N=Behind.Last();Clear(N);Spare.Add(N);Behind.RemoveAt(Behind.Num()-1);}
    Spare.Sort();

    // 5. Who lives there. A new house takes over an old one's place in the list, so it keeps its seed and its
    // name in the Directory. The word over a door goes with the place, so each house with a sign looks for a place
    // whose word belongs to this block: six sets, dealt so that no two blocks side by side share one.
    TArray<int> Trades,Tops,Coats,Tall,Places;
    auto Seen=[](const TArray<int>& A,int V0,int Most){for(int N=FMath::Max(0,A.Num()-Most);N<A.Num();++N)if(A[N]==V0)return true;return false;};
    const TArray<FLot> Kept=B.Lots;const int Set=(I+1)*2+(J&1),Turned0=Key(Salt,I+J*7,6204);
    for(int N=0;N<Fresh.Num();++N)Places.Add(N<Spare.Num()?Spare[N]:Kept.Num()+N-Spare.Num());
    for(int N=Spare.Num();N<Fresh.Num();++N)B.Lots.Add(FLot{});
    TArray<int> Slots;Slots.SetNumZeroed(Fresh.Num());
    for(int Pass=0;Pass<2;++Pass)for(int N=0;N<Fresh.Num();++N)
    {
        // Homes carry no sign and take what is left.
        FLot& L=Fresh[N].L;const int What=Type(L);if((What==Home)!=(Pass==1))continue;
        static constexpr int Uses[6][3]={{0,0,0},{6,1,4},{0,0,0},{2,2,2},{3,5,3},{1,7,6}};
        int Best=-1,Kind=0,Mark=-1;
        for(int M=0;M<Places.Num() && Mark<3;++M)for(int Q=0;Q<3 && Mark<3;++Q)
        {
            FLot Try=L;Try.Directory=Plot+Places[M];Try.Kind=Uses[What][(N+Q)%3];
            const int Word=Try.Kind*16+TradeOf(Try),Score=What==Home?3:(Seen(Trades,Word,48)?0:2)+(Key(Word,5,95)%6==Set?1:0);
            if(Score>Mark){Mark=Score;Best=M;Kind=Try.Kind;}
        }
        Slots[N]=Places[Best];L.Kind=Kind;L.Directory=Plot+Slots[N];if(What!=Home)Trades.Add(Kind*16+TradeOf(L));
        Places.RemoveAt(Best);
    }
    for(int N=0;N<Fresh.Num();++N)
    {
        FLot& L=Fresh[N].L;const int Slot=Slots[N],Edge=int(Fresh[N].Order/1000.),Rank=Fresh[N].Rank;
        const int What=Type(L);
        L.Seed=Slot<Kept.Num()?Kept[Slot].Seed:Key(Salt,Slot,6203);
        L.Number=(Edges[Edge].Id%87)*10+Slot+1;
        static constexpr int Low[]={3,3,4,4},High[]={4,5,6,7};
        L.Floors=Low[Rank]+Key(L.Seed,Slot,92)%(High[Rank]-Low[Rank]+1);
        if(What==Corner)L.Floors=FMath::Min(High[Rank],L.Floors+1);
        if(What==Works)L.Floors=FMath::Min(L.Floors,4);
        if(Seen(Tall,L.Floors,1))L.Floors+=L.Floors<High[Rank] && What!=Works?1:-1;
        L.Floors=FMath::Clamp(L.Floors,3,7);Tall.Add(L.Floors);
        static constexpr int Fits[6][4]={{0,0,0,0},{Mansard,Steep,Fins,Hip},{Cloth,Gable,Hip,Steep},{Teeth,Fins,Gable,Hip},{Fins,Mansard,Hip,Cloth},{Mansard,Fins,Steep,Hip}};
        int Top=-1;const int Turn0=Key(L.Seed,What,93);
        for(int Q=0;Q<4 && Top<0;++Q){const int R=Fits[What][(Turn0+Q)%4];if(!Seen(Tops,R,4))Top=R;}
        for(int Q=0;Q<Roofs && Top<0;++Q){const int R=(Turn0+Q)%Roofs;if(!Seen(Tops,R,4) && !(What==Corner && (R==Teeth || R==Gable)))Top=R;}
        if(Top<0)Top=Hip;
        Tops.Add(Top);
        int Tone=Key(L.Seed,Slot,94)%10;for(int Q=0;Q<10 && Seen(Coats,Tone,4);++Q)Tone=(Tone+3)%10;
        Coats.Add(Tone);L.Row|=(Top<<3)|(Tone<<6);
        // Neighbours never share a window rhythm. A home's balcony door needs a bay to itself.
        const int Rhythm=(N+Turned0)%4;L.Row|=(Rhythm==Pairs && What==Home?Single:Rhythm)<<15;
        // Every lamp is real. A glowing box that leaves its own wall black looks broken.
        L.Row|=Lit;if(Dark(L.X))L.Row|=Shade;
        for(const auto& G:Fresh[N].Walls.Num()?Fresh[N].Walls:Fresh[N].Ground)B.Solid.Add(FObstacle{G.Front+Left(G.X)*(G.Depth*.5),G.X,V(G.Half+.22,G.Depth*.5+.22)});
    }
    for(int N=0;N<Fresh.Num();++N)B.Lots[Slots[N]]=Fresh[N].L;
    // Fewer houses than before is possible in a small block. An unused place is closed up, last first.
    for(int N=Spare.Num()-1;N>=Fresh.Num();--N)B.Lots.RemoveAt(Spare[N]);
}

// ---- What the fronts share. ----
// The word over the door comes from the same table as the name in the Directory.
static FString RowTrade(const FLot& L){return ANSI_TO_TCHAR(RegisterNames::Trades[L.Kind][TradeOf(L)]);}
static double RowGround(const FLot& L){using namespace KettleRow;const int T=Type(L);return T==Home?3.75:T==Works?4.8:T==Office?5.:4.2;}
static double RowTop(const FLot& L){return RowGround(L)+3.6*(L.Floors-1);}
// How far the walls run up behind the cornice to meet each roof.
static double RowLift(const FLot& L){using namespace KettleRow;const int R=Roof(L);return R==Teeth?.1:R==Gable?.05:.3;}

// A ledge above eye level: its face and the shaded side below. Nobody in the street sees the top.
static void RowLedge(const FLaneWall& W,double X0,double X1,double Z0,double Z1,double Out)
{
    W.Face(X0,X1,Z0,Z1,Out,W.C.Trim);W.F.P.Quad(W.F.V(X0,Z0,0),W.F.V(X1,Z0,0),W.F.V(X1,Z0,Out),W.F.V(X0,Z0,Out),W.C.Trim,0);
}
// A window too high to look at closely: the hole, the light, a sill, a head and one bar, or a blind.
static void RowPane(const FLaneWall& W,const FLaneHole& O,double Deep,double Drawn,double Glow,int Id)
{
    const double X=(O.X0+O.X1)*.5,Q=O.Z0+(O.Z1-O.Z0)*.52;
    W.Jambs(O,-Deep,0,W.C.Trim,0);
    W.F.Lantern(X,(O.Z0+O.Z1)*.5,O.X1-O.X0,O.Z1-O.Z0,-Deep,Glow>0.?FLaneWall::Lamp:FLaneWall::Glass,Glow,Key(W.Seed,Id,33));
    if(!W.Near)return;
    RowLedge(W,O.X0-.2,O.X1+.2,O.Z0-.12,O.Z0,.15);RowLedge(W,O.X0-.17,O.X1+.17,O.Z1,O.Z1+.2,.07);
    W.Face(O.X0,O.X1,Q-.035,Q+.035,-Deep+.07,W.C.Wood,4);W.Face(X-.022,X+.022,O.Z0,O.Z1,-Deep+.05,W.C.Wood,4);
    // From the third floor up the thin outer frame is less than a pixel from the pavement.
    if(O.Z0<6.6)for(int S:{-1,1})W.Face(X+S*(O.X1-X-.03)-.03,X+S*(O.X1-X-.03)+.03,O.Z0,O.Z1,-Deep+.05,W.C.Wood,4);
    if(Drawn>0.)W.Face(O.X0+.05,O.X1-.05,O.Z0+(O.Z1-O.Z0)*Drawn,O.Z1,-Deep+.03,0xA8997A,5);
}
// A worn stone threshold. The street slopes and a porch floor doesn't, so without it the paving cuts across the step.
static void RowSill(const FLaneWall& W,double X,double Wide,double Reveal)
{
    if(W.Near)W.Bar(X-Wide*.5,X+Wide*.5,-.14,.055,-Reveal,.03,0x7A6E5C,0);
}
// Whose shop it is: the same person as in the Directory, by the same arithmetic as TradingName.
static FString RowOwner(const FLot& L)
{
    using namespace RegisterNames;
    int N=int((int64(L.Directory)*104729+59377)%(64*32*32*26*16))/16;const int G=N%64;N/=64*26;
    return (FString(Given[G])+TEXT(" ")+Roots[N%32]+Ends[N/32]).ToUpper();
}
// A sign board with a gilt line round it: the trade large, the owner small below.
static void RowBoard(const FLaneWall& W,double X0,double X1,double H,const FString& Word,const FString& Owner,uint32 Back,double Glow)
{
    W.Bar(X0,X1,H,H+.8,0,.13,Back,4);
    if(!W.Near)return;
    static constexpr uint32 Gilt=0xC98F3E;
    W.Face(X0+.06,X1-.06,H+.05,H+.08,.133,Gilt,1);W.Face(X0+.06,X1-.06,H+.72,H+.75,.133,Gilt,1);W.Face(X0+.06,X0+.09,H+.08,H+.72,.133,Gilt,1);W.Face(X1-.09,X1-.06,H+.08,H+.72,.133,Gilt,1);
    W.Mould(X0-.05,X1+.05,H+.8,{V(.13,0),V(.34,.06),V(.34,.13),V(0,.2)},W.C.Trim,4);
    // The owner's name is for whoever stands at the door: quieter, so that it doesn't break into gold specks down the street.
    W.Write(*Word.ToUpper(),(X0+X1)*.5,H+.5,X1-X0-.44,.47,.145,0xF0DDB0,Glow,3);W.Write(*Owner,(X0+X1)*.5,H+.155,X1-X0-.8,.2,.145,LaneTone(Gilt,Back,.45),Glow*.5,1);
}
// The guild's pierced sign and the number under it, lit from inside, on both sides of a hanging box.
static void RowStamp(const FLaneWall& W,double X,double Zc,int Kind,int Number,uint32 Back)
{
    constexpr double B=.6,T=1.3;const FVector Foot=W.F.V(X,0,.3);
    W.F.P.Beam(W.F.V(X,Zc+T*.5+.1,0),W.F.V(X,Zc+T*.5+.1,B+.36),.05,FLaneWall::Iron,1);
    for(int S:{-1,1})
    {
        const FStreetElevation E{W.F.P,Foot+W.F.Across*(S*.07)+W.F.Out*(B*.5),W.F.Out*double(-S),W.F.Across*double(S),B};const FLaneWall G{E,W.C,W.Seed,W.Near};
        G.Bar(-B*.5,B*.5,Zc-T*.5,Zc+T*.5,-.07,0,Back,4);
        for(int K:{-1,1})G.Bar(-B*.5-.03,B*.5+.03,Zc+K*T*.5-.035,Zc+K*T*.5+.035,-.07,.02,0xC98F3E,1);
        BoroughStamp(E,Kind,Zc+.2,.23,0xF2C98A);E.EnamelNumber(Number,0,Zc-.38,.2,.012,0xF2C98A);
    }
}
// A louvred box over a window: the Vey shutter. It keeps the salt wind out and shows one bright slot.
static void RowLouvre(const FLaneWall& W,const FLaneHole& O,uint32 Paint,int Id)
{
    const FLaneHole Q{O.X0-.14,O.X1+.14,O.Z0-.12,O.Z1+.1};const int N=W.Near?(O.Z0<8.?5:3):0,Slot=1+Id%2;
    W.Bar(Q.X0,Q.X1,Q.Z0,Q.Z1,0,N?.16:.27,N?LaneTone(Paint,0x0E0C0A,.6):Paint,4);
    if(!N)return;
    for(int S:{-1,1}){const double X=S<0?Q.X0+.035:Q.X1-.035;W.Bar(X-.035,X+.035,Q.Z0,Q.Z1,.16,.3,Paint,4);}
    // Tilted slats, so the light and the shade are theirs. One box in three has a slat out and the room shows.
    const double Pitch=(Q.Z1-Q.Z0-.06)/N;
    for(int K=0;K<N;++K)
    {
        const double Z0=Q.Z0+.03+Pitch*K,Z1=Z0+Pitch*.72;
        if(K==Slot && Id%3==0){W.Face(Q.X0+.07,Q.X1-.07,Z0+.04,Z1,.165,FLaneWall::Lamp,2,.3);continue;}
        W.F.P.Quad(W.F.V(Q.X0+.07,Z0,.29),W.F.V(Q.X1-.07,Z0,.29),W.F.V(Q.X1-.07,Z1,.17),W.F.V(Q.X0+.07,Z1,.17),Paint,4);
        W.F.P.Quad(W.F.V(Q.X0+.07,Z0,.17),W.F.V(Q.X1-.07,Z0,.17),W.F.V(Q.X1-.07,Z0,.29),W.F.V(Q.X0+.07,Z0,.29),LaneTone(Paint,0x0E0C0A,.5),4);
    }
    W.Bar(Q.X0-.05,Q.X1+.05,Q.Z1,Q.Z1+.07,0,.34,W.C.Trim);
}
// A pointed head: render closes the two upper corners of a square opening.
static void RowPoint(const FLaneWall& W,const FLaneHole& O)
{
    const double X=(O.X0+O.X1)*.5,A=O.X1-X,T=FMath::Min(A*.95,.6);const auto& F=W.F;constexpr double D=.012;
    F.P.Quad(F.V(X-A,O.Z1,D),F.V(X-A,O.Z1-T,D),F.V(X-.62*A,O.Z1-.38*T,D),F.V(X,O.Z1,D),W.C.Trim,0);
    F.P.Quad(F.V(X+A,O.Z1,D),F.V(X,O.Z1,D),F.V(X+.62*A,O.Z1-.38*T,D),F.V(X+A,O.Z1-T,D),W.C.Trim,0);
}
// The iron fan that stands in the lower half of a first floor window.
static void RowFan(const FLaneWall& W,const FLaneHole& O,uint32 Paint)
{
    const double X=(O.X0+O.X1)*.5,A=O.X1-X+.1,B=O.Z0+.05;
    for(int K=-2;K<=2;++K)W.F.Stroke(X+.05*K,B,X+A*.48*K,B+1.06-.07*K*K,.035,.1,Paint,1);
    W.Bar(X-A,X+A,B-.03,B+.03,.02,.13,Paint,1);
}
// The splayed bay window of Vey's old houses, one or two floors high, on a corbel and under a copper cap.
static void RowOriel(const FLaneWall& W,double X,double Half,double Z0,int Floors,uint32 Paint,bool On,int Id)
{
    const auto& F=W.F;auto& P=F.P;constexpr double D=.62;const double In=Half-.34,Top=Z0+3.6*Floors-.65;
    const double Xs[]={X-Half,X-In,X+In,X+Half},Ds[]={0.,D,D,0.};
    auto Band=[&](int K,double A,double B,double Pad,uint32 Tint,int M,double Glow=0.)
    {
        const double U0=Xs[K]+(K==0?-Pad:K==1?-Pad*.5:Pad*.5),U1=Xs[K+1]+(K==0?-Pad*.5:K==1?Pad*.5:Pad);
        P.Quad(F.V(U0,A,Ds[K]+(K?Pad:0.)),F.V(U1,A,Ds[K+1]+(K<2?Pad:0.)),F.V(U1,B,Ds[K+1]+(K<2?Pad:0.)),F.V(U0,B,Ds[K]+(K?Pad:0.)),Tint,M,Glow);
    };
    for(int K=0;K<3;++K)
    {
        P.Quad(F.V(X+(K-1.5)*.2,Z0-.42,.02),F.V(X+(K-.5)*.2,Z0-.42,.02),F.V(Xs[K+1],Z0,Ds[K+1]),F.V(Xs[K],Z0,Ds[K]),Paint,4);
        Band(K,Top,Top+.16,.07,W.C.Trim,4);
        P.Quad(F.V(Xs[K]+(K==0?-.07:0.),Top+.16,Ds[K]+(K?.07:0.)),F.V(Xs[K+1]+(K==2?.07:0.),Top+.16,Ds[K+1]+(K<2?.07:0.)),F.V(X+(K-.5)*In*.7,Top+.62,.02),F.V(X+(K-1.5)*In*.7,Top+.62,.02),0x4C7A6C,1);
        for(int S=0;S<Floors;++S)
        {
            const double Q=Z0+3.6*S,G0=Q+.85,G1=S==Floors-1?Top:Q+2.95;
            Band(K,Q,G0,0.,Paint,4);
            if(G1<Q+3.)Band(K,G1,Q+3.6,0.,Paint,4);
            const bool Lamp=On && S==Id%Floors;
            if(K==1)F.Lantern(X,(G0+G1)*.5,2.*In,G1-G0,D,Lamp?FLaneWall::Lamp:FLaneWall::Glass,Lamp?.6:0.,Id+S);
            else
            {
                // The splayed sides are windows like the front, not lit boards.
                const FVector A0=F.V(Xs[K],0,Ds[K]),B0=F.V(Xs[K+1],0,Ds[K+1]);const double DX=Xs[K+1]-Xs[K],DD=Ds[K+1]-Ds[K],Long=FMath::Sqrt(DX*DX+DD*DD);
                const FStreetElevation E{P,(A0+B0)*.5,(F.Across*DX+F.Out*DD)*(1./Long),(F.Out*DX-F.Across*DD)*(1./Long),Long};
                E.Lantern(0,(G0+G1)*.5,Long,G1-G0,0,Lamp?FLaneWall::Lamp:FLaneWall::Glass,Lamp?.6:0.,Id+S+(K?407:211));
            }
            Band(K,G0-.05,G0+.03,.05,W.C.Trim,4);Band(K,G1-.62,G1-.56,.02,W.C.Trim,4);
        }
    }
    for(int S:{-1,1})W.Face(X+S*In-.05,X+S*In+.05,Z0,Top,D+.03,W.C.Trim,4);
    W.Face(X-.03,X+.03,Z0+.85,Top,D+.025,W.C.Trim,4);
}
// The floors above the street door: one bay width to a house, one odd bay in five, one lit window in six at most.
static void RowUpper(const FLaneHouse& H,const FLaneWall& W,double A,double G,int Floors,TArray<FLaneHole>& Holes,int Salt,bool Main)
{
    using namespace KettleRow;
    const int What=Type(H.L),Id=H.L.Seed%997,Form=Bays(H.L),N=Across(H.L,A),From=Holes.Num(),Per=Form==Pairs?2:1;const double Bay=2.*A/N;
    const double Half=Form==Pairs?FMath::Min(Bay*.25-.2,.4):Form==Lofty?FMath::Min(Bay*.5-.46,.42+.03*(Id%5)):Form==Broad?FMath::Min(Bay*.5-.45,.78+.05*(Id%4)):FMath::Min(Bay*.5-.42,.46+.05*(Id%5));
    const int Odd=Main && N>2?Id%N:-1;const bool Shutters=What==Home && Id%3==0 && Bay-2.*Half>1.1 && Half<.75;
    for(int F=0;F<Floors;++F)
    {
        const bool Attic=F==Floors-1 && Floors>2,Sign=F==0 && What==Shop;
        const double Z0=G+3.6*F+(Attic || Sign?1.12:Form==Lofty && What!=Corner?.55:Form==Broad?1.:.85),Tall=Attic?(Form==Broad?1.2:1.45):Form==Lofty?(Sign || What==Corner?1.95:2.25):Form==Broad?1.6:F==0 && !Sign?2.05:1.8;
        for(int K=0;K<N;++K)for(int U=0;U<Per;++U)
        {
            const double X=(K+.5)*Bay-A+(Per==2?(U?1.:-1.)*(Half+.1):0.);const bool Door=What==Home && K==(Id/7)%N && F==1 && Main;
            const double Side=Door?FMath::Min(Half,.62):Half;
            Holes.Add({X-Side,X+Side,Door?G+3.6*F+.15:Z0,Door?G+3.6*F+.15+2.5:Z0+Tall});
        }
    }
    W.Wall(-A,A,G,G+3.6*Floors,Holes,H.C.Wall,What==Office?7:0);
    // Every other house has a bay window in its odd column instead. Not where a balcony or a blade sign is.
    const int Foot=What==Shop?1:0,High=FMath::Min(2,Floors-1-Foot);
    const bool Oriel=Odd>=0 && Id%2==0 && Bay>1.7 && High>0 && (What==Home?Odd!=(Id/7)%N:What==Shop && Odd<N-1 && (Odd+.5)*Bay>3.2);
    // One column of louvred boxes to a house, painted, and never the same paint as the wall.
    static constexpr uint32 Paints[]={0x2E6154,0x7A2E22,0x2E6F68,0x8A4A24};const uint32 Paint=Paints[(Id/3+Coat(H.L))%4];
    for(int K=From;K<Holes.Num();++K)
    {
        const bool Tallest=Holes[K].Z1-Holes[K].Z0>2.3;
        if(Oriel && (K-From)%(N*Per)/Per==Odd && (K-From)/(N*Per)>=Foot && (K-From)/(N*Per)<Foot+High)
        {
            if((K-From)/(N*Per)==Foot && (K-From)%Per==0)RowOriel(W,(Odd+.5)*Bay-A,FMath::Min(Bay*.5-.12,1.35),G+3.6*Foot+.42,High,Paint,Id%3==0 || (H.L.Row&Shade)!=0,Id);
            continue;
        }
        if((K-From)%(N*Per)/Per==Odd && What!=Office && !Tallest)
        {
            if(Per==1 || (K-From)%2==0)RowLouvre(W,Per==1?Holes[K]:FLaneHole{Holes[K].X0,Holes[K+1].X1,Holes[K].Z0,Holes[K].Z1},Paint,Id+(K-From)/(N*Per));
            continue;
        }
        if(W.Near && (Form==Lofty || (What==Office && K-From<N*Per)) && !Tallest)RowPoint(W,Holes[K]);
        if(W.Near && What==Home && Main && Id%3==1 && (K-From)/(N*Per)==0)RowFan(W,Holes[K],Paint==0x7A2E22?0x8E5B36:0x3C8A7C);
        const int F=(K-From)/(N*Per),C=(K-From)%(N*Per)/Per,D=W.Dice(K+Salt,17);const double Glow=D==8 || D==13 || (D==16 && H.L.Row&Shade)?.6:0.;
        const FLaneWall::EPane Pane=What==Office?FLaneWall::Casement:D<5?FLaneWall::Blind:D==5?FLaneWall::Boarded:Id%2?FLaneWall::Casement:FLaneWall::Sash;
        // Full joinery only on the first floor of a home, a workshop or an office. An awning or a board hides a shop's.
        if(F>0 || !Main || What==Shop){RowPane(W,Holes[K],What==Office?.5:What==Home?.35:.27,D<5?.2+.13*(D%4):0.,Glow,K+Salt);
            if(D==5 && W.Near)for(int M=0;M<4;++M){const FLaneHole& O=Holes[K];const double Q=O.Z0+(O.Z1-O.Z0)*(.13+.235*M);W.Face(O.X0-.08,O.X1+.08,Q-.12,Q+.1,.03,M%2?0x5A4632:0x6B553C,FPen::RawWood);}
            if(Shutters && W.Near)for(int S:{-1,1}){const FLaneHole& O=Holes[K];const double E=S<0?O.X0-.09-Half*.9:O.X1+.09;W.Face(E,E+Half*.9,O.Z0,O.Z1,.05,H.C.Wood,4);W.Face(E+.06,E+Half*.9-.06,O.Z0+.1,O.Z1-.1,.055,LaneTone(H.C.Wood,0x14110E,.35),4);}
            continue;}
        W.Window(Holes[K],What==Office?.5:What==Home?.35:.27,Pane,Glow,K+Salt,Id%4!=1);
    }
}
// Party walls: nothing where a neighbour stands, a few small lights where one does not.
static void RowParty(const FLaneHouse& H,int Side,double Top,bool Open)
{
    const double T=Top+RowLift(H.L);
    const FLaneWall W{H.Sides[Side],H.C,H.L.Seed+Side*7,false};const double A=W.F.Width*.5;TArray<FLaneHole> Holes;
    if(Open && H.Tier>0)for(double Q=.6;Q+2.2<T;Q+=3.6)for(double X:{-A*.5,A*.5})Holes.Add({X-.42,X+.42,Q+.9,Q+2.3});
    W.Wall(-A,A,0,T,Holes,H.C.Wall);
    for(int K=0;K<Holes.Num();++K)RowPane(W,Holes[K],.22,0.,W.Dice(K+50,9)==0?.6:0.,K);
}

static void RowRoof(const FLaneHouse& H,double T)
{
    using namespace KettleRow;
    const FLaneRoof R{H.P,H.C,H.Near()};const FLot& L=H.L;auto& P=H.P;
    const bool Bent=Type(L)==Corner;const double A=Bent?2.6:L.Width*.5,D=L.Depth,Side=L.Seed%2?1.:-1.;
    if(H.Tier==0)
    {
        // A quarter of a kilometre off only the outline is left.
        const auto In=FLaneRoof::Inset(H.Ring,1.1);const double Up=Roof(L)==Steep || Roof(L)==Gable?2.6:Roof(L)==Mansard || Roof(L)==Hip?1.6:.7;
        R.Skirt(H.Ring,T+RowLift(L),In,T+Up,0x3A3F45,FPen::SlateTile);R.Lid(In,T+Up,FLaneRoof::Tar,0);P.Box(Side*(A-1.6),D*.6,T+Up+.6,1.,.7,1.4,H.C.Wall,0);return;
    }
    static constexpr uint32 Slates[]={0x34423F,0x4B3B34,0x3A3F45,0x4A4038};const uint32 Slate=Slates[(L.Seed/5)%4];
    const uint32 Skin=0x5C4A3A;
    switch(Roof(L))
    {
        case Cloth:
        {
            R.Parapet(H.Ring,T+.2,.75,H.C.Wall);
            if(Bent){R.Condenser(0,D*.5,T+.3,2.6,1.1,1.3);R.Stack(-1.8,D*.7,T+.3,1.8,2,H.C.Wall);break;}
            const double Z0=T+.3,E=A-.6,Y0=.8,Y1=D*.55;
            for(double X:{-E,E})for(double Y:{Y0,Y1})P.Beam({X,Y,Z0},{X,Y,Z0+(Y<1.?2.3:2.9)},.07,0x4A3A2A,4);
            for(int K=0;K<4;++K)
            {
                const double X0=-E+K*E*.5,X1=X0+E*.5;const uint32 Hue=(K+L.Seed)%4==3?0x8B8069:K%2?0x6E3A2C:0x9A6B3C;
                auto At=[&](double X,double U){return Z(X,Y0+(Y1-Y0)*U,Z0+2.3+.6*U-.3*FMath::Sin(UE_PI*U)-.1*FMath::Cos(X*1.3));};
                for(int M=0;M<3;++M){P.Quad(At(X0,M/3.),At(X1,M/3.),At(X1,(M+1)/3.),At(X0,(M+1)/3.),Hue,5);if(H.Near())P.Quad(At(X0,(M+1)/3.),At(X1,(M+1)/3.),At(X1,M/3.),At(X0,M/3.),Hue,5);}
                P.Quad(At(X0,0)-Z(0,0,.35),At(X1,0)-Z(0,0,.35),At(X1,0),At(X0,0),Hue,5);
            }
            R.Stack(Side*(A-1.1),D-1.3,Z0,1.9,2,H.C.Wall);break;
        }
        case Mansard:case Steep:case Hip:
        {
            const int Which=Roof(L);const double By=Which==Mansard?1.2:Which==Steep?1.1:FMath::Min(2.3,(Bent?4.:A)-.9),Up=Which==Mansard?1.9:Which==Steep?3.:1.6;
            const auto In=FLaneRoof::Inset(H.Ring,By);const double Z1=T+.25+Up;
            R.Skirt(H.Ring,T+.25,In,Z1,Slate,FPen::SlateTile);R.Lid(In,Z1,FLaneRoof::Tar,0);
            if(H.Near())for(int K=0;K<In.Num();++K)P.Beam(Z(In[K],Z1),Z(In[(K+1)%In.Num()],Z1),.12,FLaneRoof::Copper,1);
            if(Which==Steep && !Bent && H.Tier>0)
            {
                const int N=A>3.9?2:1;
                for(int K=0;K<N;++K)
                {
                    const double X=N==1?0.:(K?1.:-1.)*A*.48,Y=.3;
                    const FStreetElevation E{P,FVector(X,Y,0),FVector(1,0,0),FVector(0,-1,0),1.5};const FLaneWall Q{E,H.C,L.Seed+K,H.Near()};
                    TArray<FLaneHole> G;G.Add({-.42,.42,T+.7,T+2.1});
                    Q.Wall(-.75,.75,T+.3,T+2.4,G,H.C.Trim);Q.Window(G[0],.12,FLaneWall::Sash,K==0 && L.Seed%5==0?.6:0.,K);
                    for(int S:{-1,1})P.Quad({X+S*.75,S>0?Y:1.4,T+.3},{X+S*.75,S>0?1.4:Y,T+.3},{X+S*.75,S>0?1.4:Y,T+2.4},{X+S*.75,S>0?Y:1.4,T+2.4},Slate,FPen::SlateTile);
                    P.Quad({X-.9,Y-.2,T+2.35},{X,Y-.2,T+3.},{X,1.5,T+3.},{X-.9,1.5,T+2.35},0x4C6A5F,FPen::SheetCopper);P.Quad({X,Y-.2,T+3.},{X+.9,Y-.2,T+2.35},{X+.9,1.5,T+2.35},{X,1.5,T+3.},0x4C6A5F,FPen::SheetCopper);
                    P.Quad({X-.82,Y,T+2.38},{X+.82,Y,T+2.38},{X,Y,T+2.98},{X,Y,T+2.98},H.C.Trim,0);
                }
            }
            if(Which==Mansard)R.Scoop(-Side*A*.25,D*.4,Z1-.15,FMath::Min(1.9,A*.55),2.1,Skin);
            R.Stack(Side*(A-By-.8),D*.66,Z1-.2,1.7,Which==Hip?3:2,H.C.Wall);break;
        }
        case Teeth:
        {
            R.Lid(H.Ring,T,FLaneRoof::Tar,0);const int N=FMath::Max(2,FMath::RoundToInt(D/3.6));const double Step=(D-.1)/N;
            for(int K=0;K<N;++K)
            {
                const double Y=.05+K*Step,E=Y+Step,Up=T+2.1;
                P.Quad({-A,Y,T+.1},{A,Y,T+.1},{A,Y+.55,Up},{-A,Y+.55,Up},K==0?0x3E4644:0x3B4B4C,K==0?4:2);
                P.Quad({-A,Y+.55,Up},{A,Y+.55,Up},{A,E,T+.1},{-A,E,T+.1},0x4A4038,1);
                P.Quad({-A,E,T+.1},{-A,Y,T+.1},{-A,Y+.55,Up},{-A,Y+.55,Up},H.C.Wall,0);P.Quad({A,Y,T+.1},{A,E,T+.1},{A,Y+.55,Up},{A,Y+.55,Up},H.C.Wall,0);
            }
            R.Tube({Side*(A-.9),D*.4,T},{Side*(A-.9),D*.4,T+5.2},.32,0x4E3A30,1,H.Near()?10:6);break;
        }
        case Gable:
        {
            // The ridge runs back from the street, so the front ends in a point.
            const double Up=FMath::Min(3.6,A*.86),Z0=T+.05,Lap=.12;
            for(int S:{-1,1})
            {
                const Z E0(S*A,-Lap,Z0),E1(S*A,D,Z0),R0(0,-Lap,Z0+Up),R1(0,D,Z0+Up);
                if(S>0)P.Quad(E0,E1,R1,R0,Slate,FPen::SlateTile);else P.Quad(E1,E0,R0,R1,Slate,FPen::SlateTile);
                if(H.Near())P.Beam(E0,R0,.2,H.C.Trim,4);
            }
            P.Quad({-A,0,Z0},{A,0,Z0},{0,0,Z0+Up},{0,0,Z0+Up},H.C.Wall,0);P.Quad({A,D,Z0},{-A,D,Z0},{0,D,Z0+Up},{0,D,Z0+Up},H.C.Wall,0);
            const FLaneWall W=H.On(0);const FLaneHole Eye{-.36,.36,Z0+Up*.2,Z0+Up*.2+1.};
            W.F.Lantern(0,(Eye.Z0+Eye.Z1)*.5,.72,1.,.012,FLaneWall::Glass,0.,L.Seed);
            if(H.Near()){for(int S:{-1,1})W.Bar(S*.42-.06,S*.42+.06,Eye.Z0,Eye.Z1,0,.07,H.C.Trim);W.Bar(-.52,.52,Eye.Z1,Eye.Z1+.14,0,.09,H.C.Trim);W.Bar(-.52,.52,Eye.Z0-.1,Eye.Z0,0,.12,H.C.Trim);}
            R.Stack(Side*A*.45,D*.7,Z0+Up*.35,2.3,2,H.C.Wall);break;
        }
        default:
            R.Parapet(H.Ring,T+.25,.8,H.C.Wall);
            R.Condenser(Bent?0.:-Side*A*.2,D*.4,T+.35,FMath::Min(3.,A*.9),1.1,1.4);
            if(H.Near() || L.Seed%2)R.Tank(Side*(A-1.5),D*.74,T+.35,1.05,1.5);
    }
}
// The rooms over a passage. They belong to the house on the left and hold the row together.
static void RowBridge(const FLaneHouse& H,double T)
{
    using namespace KettleRow;
    if(!(H.L.Row&Bridge))return;
    const double X=H.L.Width*.5+Way*.5,B=Way*.5,Low=3.5,Top=FMath::Min(T,RowGround(H.L)+3.6*2.)-.4,Back=5.2;auto& P=H.P;
    const FStreetElevation Fr{P,FVector(X,.18,0),FVector(1,0,0),FVector(0,-1,0),Way},Re{P,FVector(X,Back,0),FVector(-1,0,0),FVector(0,1,0),Way};
    const FLaneWall W{Fr,H.C,H.L.Seed+31,H.Near()},Q{Re,H.C,H.L.Seed+32,H.Near()};
    TArray<FLaneHole> Holes;Holes.Add({-.42,.42,Low+1.1,Low+2.6});if(Top>Low+5.)Holes.Add({-.42,.42,Low+4.2,Low+5.6});
    W.Wall(-B,B,Low,Top,Holes,H.C.Wall);Q.Wall(-B,B,Low,Top,Holes,H.C.Wall);
    for(int K=0;K<Holes.Num();++K){W.Window(Holes[K],.2,K?FLaneWall::Blind:FLaneWall::Sash,K?0.:.6,700+K);Q.Window(Holes[K],.2,FLaneWall::Sash,0.,710+K);}
    P.Quad({X-B,Back,Low},{X+B,Back,Low},{X+B,.18,Low},{X-B,.18,Low},H.C.Wood,FPen::RawWood);
    P.Quad({X-B,-.05,Top+.5},{X+B,-.05,Top+.5},{X+B,Back,Top+.1},{X-B,Back,Top+.1},0x3E4644,FPen::SheetCopper);W.Bar(-B,B,Top,Top+.5,0,.2,H.C.Trim);
    if(H.Near())
    {
        for(double Y:{.5,1.9,3.3,4.7})P.Beam({X-B,Y,Low-.09},{X+B,Y,Low-.09},.18,H.C.Wood,FPen::RawWood);
        W.Bar(-B,B,Low-.12,Low+.12,0,.1,FLaneWall::Iron,1);
    }
}

// ---- The fronts. ----
// What stands on the shelves says the trade when the sign is hidden. The wares are the city's own: bottles, books,
// pears, loaves, candles, casks, cloth and tea. They are drawn with the block's other shelves and fill in close up.
static FShopCounter::EKind RowWare(const FLot& L)
{
    const int T=TradeOf(L);
    if(L.Kind==4)return FShopCounter::Clinic;
    if(L.Kind==6)return T==1 || T==3 || T==5 || T==9?FShopCounter::Fruit:T==15?FShopCounter::Bread:T==7 || T==13?FShopCounter::Cloth:T==0 || T==4 || T==6 || T==8 || T==11?FShopCounter::Casks:FShopCounter::Tea;
    // A hotel shows its reading room, its candles or, over the steam rooms, its towels.
    if(L.Kind!=1)return T==13?FShopCounter::Cloth:L.Seed%2?FShopCounter::Library:FShopCounter::Candles;
    return T==2 || T==9?FShopCounter::Candles:T==4 || T==5 || T==12?FShopCounter::Cloth:T==0?FShopCounter::Casks:T==3?FShopCounter::Tea:FShopCounter::Library;
}
static void RowGoods(const FLaneHouse& H,const FLaneWall& W,double X0,double X1,double Sill)
{
    if(!H.Near() || X1-X0<.9)return;
    auto& P=H.P;const FShopCounter::EKind Ware=RowWare(H.L);const double Wide=X1-X0,Mid=(X0+X1)*.5;
    // The shelves keep a place and a direction of their own: the back of the window, looking out.
    const V Foot=P.Map(V(W.F.V(Mid,0,-.62))),Along=P.XAxis*W.F.Across.X+Left(P.XAxis)*W.F.Across.Y;
    for(int S=0;S<2;++S)
    {
        const double Q=Sill+S*.98;if(S)W.Bar(X0,X1,Q-.05,Q,-.95,-.36,0x4B3524,4);
        const bool Heavy=Ware==FShopCounter::Casks || Ware==FShopCounter::Fruit || Ware==FShopCounter::Bread;
        const FShopCounter::EKind Kind=!S || !Heavy?Ware:Ware==FShopCounter::Fruit?FShopCounter::Bread:H.L.Seed%2?FShopCounter::Fruit:FShopCounter::Tea;
        // Only crates and casks fill a wide window. Everything else takes two lots below and one above, the books close enough to share a rail.
        const int N=Wide>2.1 && (S==0 || Kind==FShopCounter::Library) && !(Kind==FShopCounter::Casks || Kind==FShopCounter::Fruit || Kind==FShopCounter::Bread)?2:1;
        const double Apart=Kind==FShopCounter::Library?9.3*FMath::Min(.147,Wide*.05):Wide*.5;
        for(int K=0;K<N;++K)P.BlockData.Counters.Add(FShopCounter{Foot,Along,P.Alt,N==2?(K-.5)*Apart:0.,Q,Wide/N,H.L.Seed%997+S*3+K*5+(Mid>0.?11:0),Kind,P.Contour,false});
    }
}
static void RowShop(const FLaneHouse& H)
{
    const FLot& L=H.L;const bool Dim=(L.Row&KettleRow::Shade)!=0;const FLaneWall W=H.On(0);W.Burns=(L.Row&KettleRow::Lit)!=0;W.Throw=.55;W.Warm=Dim?.85:.32;const double A=L.Width*.5,G=4.2,T=RowTop(L),Post=.26;const int Id=L.Seed%997;
    static constexpr uint32 Backs[]={0x1D3532,0x3A2A1C,0x3B1F1A,0x20303A,0x2E3322},Cloths[5][2]={{0x8C3B2A,0xB9A47C},{0x5F6B4E,0xA8946B},{0x4A5A60,0xB3A27E},{0x9A6B3C,0x6E3A2C},{0x7F715A,0xA08A60}};
    const uint32 Back=Backs[Id%5];const FString Word=RowTrade(L);
    for(int S:{-1,1})W.Bar(S*(A-Post*.5)-Post*.5,S*(A-Post*.5)+Post*.5,0,G,-.9,.09,H.C.Trim);
    W.Front(-A+Post,A-Post,G,0,1.6,L.Number,Back);RowSill(W,0,1.6,.95);
    for(int S:{-1,1})RowGoods(H,W,S<0?-A+Post+.06:1.02,S<0?-1.02:A-Post-.06,.63);
    const uint32 C0=Cloths[(Id/5)%5][0],C1=Cloths[(Id/5)%5][1];
    // Never over the door: its hood, its lamp and its number are there.
    W.Awning(-A+.32,-1.5,3.62,1.4,C0,C1,Id%5);if(Id%3!=2)W.Awning(1.5,A-.32,3.62,1.4,C0,C1,-1);
    RowBoard(W,-A+.08,A-.08,G,Word,RowOwner(L),Back,Dim?.3:.08);
    TArray<FLaneHole> Holes;RowUpper(H,W,A,G,L.Floors-1,Holes,20,true);
    if(H.Near())
    {
        W.Soot(-A,A,T-.2,.6,H.C.Wall);W.Age(-A,A,G+.95,T-.4,Holes,0,1,2);
        // The first word again on a blade, for whoever comes along the wall.
        const FString Lead=Word.Left(FMath::Max(0,Word.Find(TEXT(" "))));const FString Say=(Lead.Len()?Lead:Word).ToUpper();
        if(Id%5>2)RowStamp(W,(Id%2?1.:-1.)*(A-.25),6.5,L.Kind,L.Number,Back);
        else if(Say.Len()<8 && Id%5<2)W.Blade((Id%2?1.:-1.)*(A-.25),6.4,.52,FMath::Max(1.2,.34*Say.Len()),*Say,Back,0xE8C98E,3);
    }
    W.Mould(-A,A,T-.22,{V(0,0),V(.12,.07),V(.12,.22),V(.38,.34),V(.38,.47),V(0,.55)},H.C.Trim);
}
static void RowHome(const FLaneHouse& H)
{
    const FLot& L=H.L;const bool Dim=(L.Row&KettleRow::Shade)!=0;const FLaneWall W=H.On(0);W.Burns=(L.Row&KettleRow::Lit)!=0;W.Throw=.55;W.Warm=Dim?.85:.32;const double A=L.Width*.5,G=3.75,T=RowTop(L);const int Id=L.Seed%997;double S=Id%2?1.:-1.;
    // The tram hall's porch columns reach past its own front. The door goes to the other side of one.
    for(const auto& O:H.P.BlockData.Solid)if(O.Contains(RowStep(L))){S=-S;break;}
    const double Dx=S*(A-1.55);TArray<FLaneHole> Low;Low.Add({Dx-.6,Dx+.6,0,3.05});
    const double From=S>0?-A+.6:Dx+1.35,To=S>0?Dx-1.35:A-.6;const int N=To-From>3.1?2:1;
    for(int K=0;K<N;++K){const double X=From+(To-From)*(K+.5)/N;Low.Add({X-.55,X+.55,1.2,2.85});}
    W.Wall(-A,A,0,G,Low,H.C.Wall);
    W.Door(Dx,1.2,3.05,.95,H.C.Wood,3,false,L.Number);RowSill(W,Dx,1.2,.95);
    for(int K=1;K<Low.Num();++K)W.Window(Low[K],.35,(Id+K)%3?FLaneWall::Barred:FLaneWall::Blind,(Dim?K==1+Id%(Low.Num()-1):(Id+K)%7==0)?.55:0.,K);
    TArray<FLaneHole> Holes;RowUpper(H,W,A,G,L.Floors-1,Holes,40,true);
    // The one balcony stands before the one tall window. Half the houses have the long gallery, with washing on the rail.
    const double Bay=2.*A/KettleRow::Across(L,A);const FStreetLivery Vey{H.C.Wall,H.C.Trim,H.C.Wood,FLaneWall::Glass,FLaneWall::Lamp};
    for(const auto& O:Holes)if(O.Z1-O.Z0>2.3){const double Bx=(O.X0+O.X1)*.5;
        if(Id%2){const double Long=FMath::Min(2.*Bay-.3,2.*A-.8);VeyGallery(W.F,L,Vey,FMath::Clamp(Bx,-A+.4+Long*.5,A-.4-Long*.5),Long,O.Z0-.14,H.Near(),Id/2);}
        else W.Balcony(Bx,O.Z0-.05,FMath::Min(FMath::Min(2.1,Bay-.1),2.*(A-FMath::Abs(Bx)-.38)),.9,.42);}
    if(H.Near())
    {
        const double L0=S>0?-A:Dx+.8,L1=S>0?Dx-.8:A;
        W.Bar(L0,L1,0,.62,0,.09,H.C.Base);W.Vent((From+To)*.5,.36,.5,.2);
        W.Mould(-A,A,G-.32,{V(0,0),V(.1,.05),V(.1,.2),V(0,.26)},H.C.Trim);
        W.Soot(-A,A,T-.3,.8,H.C.Wall);W.Age(-A,A,G+.2,T-.5,Holes,0,1,2);
        if(Id%3!=1)W.Fallen(L0+.05,L1-.05,.63,1.9,S>0?-1:1,Low,1);
        // Water comes down one pipe to one tank with a gauge. A house without one queues.
        if(Id%3){const double Px=-S*(A-.2);W.Down(Px,1.4,T+.3,.06,FLaneWall::Copper);W.Bar(Px-(S<0?.5:0.),Px+(S<0?0.:.5),.63,1.4,0,.32,FLaneWall::Verdigris,1);}
        static const TCHAR* Says[4][3]={{TEXT("ROOMS"),TEXT("NO CUPS"),TEXT("NO DOGS")},{TEXT("TAP SHUT"),TEXT("UNTIL"),TEXT("FURTHER NOTICE")},{TEXT("QUIET"),TEXT("NIGHT SHIFT"),TEXT("SLEEPS HERE")},{TEXT("TO LET"),TEXT("THIRD FLOOR"),TEXT("WATER EXTRA")}};
        if(Id%7==2 && To-From>1.5){const auto& Q=Says[(Id/7)%4];W.Bill(Dx-S*1.18,1.9,.4,.56,Q[0],Q[1],Q[2],Id%9,3);}
    }
    W.Mould(-A,A,T-.3,{V(0,0),V(.1,.06),V(.16,.2),V(.42,.3),V(.42,.44),V(0,.5)},H.C.Trim);
}
static void RowWorks(const FLaneHouse& H)
{
    const FLot& L=H.L;const bool Dim=(L.Row&KettleRow::Shade)!=0;const FLaneWall W=H.On(0);W.Burns=(L.Row&KettleRow::Lit)!=0;W.Throw=.55;W.Warm=Dim?.85:.32;const double A=L.Width*.5,G=4.8,T=RowTop(L);const int Id=L.Seed%997;const double S=Id%2?1.:-1.;
    const double Cx=S*(A-2.6),X0=Cx-1.6,X1=Cx+1.6;TArray<FLaneHole> Holes;
    Holes.Add({X0,X1,0,3.75});
    const double From=S>0?-A+.5:X1+.6,To=S>0?X0-.6:A-.5;const int N=FMath::Max(1,FMath::RoundToInt((To-From)/2.2));
    for(int K=0;K<N;++K){const double X=From+(To-From)*(K+.5)/N;Holes.Add({X-.62,X+.62,1.5,3.2});}
    const int First=Holes.Num();
    for(int F=0;F<L.Floors-1;++F)
    {
        const double Q=G+.35+3.6*F;Holes.Add({Cx-.8,Cx+.8,Q,Q+2.35});
        for(int K=0;K<N;++K){const double X=From+(To-From)*(K+.5)/N;Holes.Add({X-.78,X+.78,Q+.7,Q+2.3});}
    }
    W.Wall(-A,A,0,T,Holes,H.C.Wall);
    W.Jambs(Holes[0],-.55,0,H.C.Base,0);W.Face(X0,X1,0,3.75,-.55,0x120F0D,4);W.Face(Cx-.06,Cx+.06,0,3.6,-.54,FLaneWall::Lamp,2,.9);
    for(int K:{0,1})
    {
        const double B0=K?Cx+.06:X0,B1=K?X1:Cx-.06;W.Bar(B0,B1,.04,3.7,-.5,-.42,H.C.Wood,4);
        if(H.Near()){for(int M=1;M<5;++M){const double X=B0+(B1-B0)*M/5.;W.Bar(X-.012,X+.012,.04,3.7,-.42,-.405,0x15120F,4);}for(double Q:{.5,1.9,3.2})W.Bar(B0,B1,Q-.06,Q+.06,-.42,-.39,FLaneWall::Iron,1);}
    }
    for(int K=1;K<First;++K)W.Window(Holes[K],.15,FLaneWall::Barred,K==1?.5:0.,K);
    for(int K=First;K<Holes.Num();++K)
    {
        const auto& O=Holes[K];const int C=(K-First)%(N+1);
        if(C){W.Window(O,.15,W.Dice(K,7)==0?FLaneWall::Boarded:FLaneWall::Casement,W.Dice(K+30,8)==0?.5:0.,K);continue;}
        W.Jambs(O,-.25,0,H.C.Base,0);W.Face(O.X0,O.X1,O.Z0,O.Z1,-.25,H.C.Wood,4);
        if(!H.Near())continue;
        W.Bar(Cx-.02,Cx+.02,O.Z0,O.Z1,-.25,-.21,FLaneWall::Iron,1);for(double Q:{.5,1.85})W.Bar(O.X0+.05,O.X1-.05,O.Z0+Q-.05,O.Z0+Q+.05,-.25,-.2,FLaneWall::Iron,1);
        W.Bar(O.X0-.12,O.X1+.12,O.Z0-.14,O.Z0,0,.3,H.C.Base);W.Bar(O.X0-.12,O.X1+.12,O.Z1,O.Z1+.2,0,.08,H.C.Trim);
    }
    W.Bar(X0-.4,X1+.4,3.75,4.12,0,.14,FLaneWall::Iron,1);
    if(H.Near())W.LampOn(S>0?X0-.32:X1+.32,3.3,.6);
    const auto& F=W.F;
    if(H.Near())
    {
        for(int S0:{-1,1})W.Bar(Cx+S0*1.75-.13,Cx+S0*1.75+.13,0,.8,0,.3,H.C.Base);      // wheel guards
        W.Bar(S>0?-A:X1+.3,S>0?X0-.3:A,0,.9,0,.1,H.C.Base);
        // Painted on a dark band: straight on the render the letters fade as soon as the wall is a light one.
        W.Face(-A+.3,A-.3,4.15,4.72,.014,LaneTone(H.C.Base,0x14110E,.35),0);W.Write(*RowTrade(L).ToUpper(),0,4.42,2.*A-1.,.46,.03,0xD9C9A0,0.,2);
        W.Soot(-A,A,T-.12,1.,H.C.Wall);W.Soot(-A,A,3.7,.35,H.C.Wall);W.Age(-A,A,4.95,T-.4,Holes,0,2,2);
        // The hot and the cold main, copper and gone green, side by side up the edge.
        W.Down(-S*(A-.17),.1,T,.08,0x99512A);W.Tube(F.V(-S*(A-.38),.1,.1),F.V(-S*(A-.38),G+3.2,.1),.045,FLaneWall::Verdigris,1,5);
    }
    if(Id%3==0 && H.Near())
    {
        // One works in three shows the pressure instead of a wheel, on the city's own dial.
        auto& P=H.P;const V Base=P.Base,Axis=P.XAxis;P.Basis(P.Map(V((From+To)*.5,0)),Axis,P.Alt);
        BoroughDial(FStreetElevation{P,FVector(0,0,0),FVector(1,0,0),FVector(0,-1,0),1.6},G+3.69,.72,L.Number);P.Basis(Base,Axis,P.Alt);
    }
    else if(H.Near() || H.Tier==1)
    {
        // The wheel over the gate says works before the letters can be read.
        const double Wx=(From+To)*.5,Wz=G+3.69,R=.66;const int M=16;const uint32 Paint=Id%2?0x2E6F54:0x8A4A24;
        for(int K=0;K<M;++K)
        {
            const double O=UE_TWO_PI*K/M,E=UE_TWO_PI*(K+1)/M,C0=FMath::Cos(O),S0=FMath::Sin(O),C1=FMath::Cos(E),S1=FMath::Sin(E);
            auto At=[&](double Q,double Cq,double Sq,double D){return F.V(Wx+R*Q*Cq,Wz+R*Q*Sq,D);};
            H.P.Quad(F.V(Wx,Wz,.02),At(1.04,C0,S0,.02),At(1.04,C1,S1,.02),F.V(Wx,Wz,.02),LaneTone(H.C.Wall,0x14110E,.6),0);
            H.P.Quad(At(.8,C0,S0,.34),At(1.,C0,S0,.34),At(1.,C1,S1,.34),At(.8,C1,S1,.34),Paint,1);
            H.P.Quad(At(1.,C0,S0,.02),At(1.,C1,S1,.02),At(1.,C1,S1,.34),At(1.,C0,S0,.34),Paint,1);
            H.P.Quad(At(.8,C1,S1,.02),At(.8,C0,S0,.02),At(.8,C0,S0,.34),At(.8,C1,S1,.34),Paint,1);
            if(K%2==0)F.Stroke(Wx+R*.12*C0,Wz+R*.12*S0,Wx+R*.84*C0,Wz+R*.84*S0,.075,.28,Paint,1);
        }
        W.Bar(Wx-.16,Wx+.16,Wz-.16,Wz+.16,.02,.38,FLaneWall::Copper,1);
    }
    H.P.Beam(F.V(Cx,T+.25,-1.2),F.V(Cx,T+.25,1.35),.2,FLaneWall::Iron,1);H.P.Beam(F.V(Cx,T-.6,.05),F.V(Cx,T+.15,1.),.1,FLaneWall::Iron,1);
    H.P.Beam(F.V(Cx,T,1.15),F.V(Cx,5.6,1.15),.035,FLaneWall::Iron,1);H.P.Beam(F.V(Cx,5.15,1.15),F.V(Cx,5.6,1.15),.12,FLaneWall::Copper,1);
    W.Mould(-A,A,T-.12,{V(0,0),V(.12,.05),V(.12,.22),V(0,.28)},H.C.Trim);
}
static void RowOffice(const FLaneHouse& H)
{
    const FLot& L=H.L;const bool Dim=(L.Row&KettleRow::Shade)!=0;const FLaneWall W=H.On(0);W.Burns=(L.Row&KettleRow::Lit)!=0;W.Throw=.55;W.Warm=Dim?.85:.32;const double A=L.Width*.5,G=5.,T=RowTop(L);
    TArray<FLaneHole> Low;Low.Add({-.85,.85,0,3.5});
    for(int S:{-1,1})for(int K=0;K<(A>5.2?2:1);++K){const double X=S*(A>5.2?2.35+K*1.9:(A+1.25)*.5);Low.Add({X-.32,X+.32,1.9,3.7});}
    W.Wall(-A,A,0,G,Low,H.C.Base,7);W.Door(0,1.7,3.5,1.15,0x23282A,2,true,L.Number);RowSill(W,0,1.7,1.15);
    for(int K=1;K<Low.Num();++K)W.Window(Low[K],.5,FLaneWall::Barred,0.,K);
    TArray<FLaneHole> Holes;RowUpper(H,W,A,G,L.Floors-1,Holes,60,true);
    W.Mould(-A,A,G-.1,{V(0,0),V(.2,.05),V(.42,.2),V(.42,.36),V(0,.46)},H.C.Trim);
    if(H.Near())
    {
        W.Bar(-A,-1.2,0,1.1,0,.14,H.C.Trim);W.Bar(1.2,A,0,1.1,0,.14,H.C.Trim);
        W.Write(*RowTrade(L).ToUpper(),0,4.4,2.*A-1.4,.42,.03,0xC9B47E,0.,2);
        for(int S:{-1,1})W.Bar(S*(A-.35)-.3,S*(A-.35)+.3,G+.4,T-.6,0,.15,H.C.Base);
        W.Soot(-A,A,T-.65,.8,H.C.Wall);
    }
    W.Mould(-A,A,T-.62,{V(0,0),V(.2,.05),V(.2,.4),V(.6,.62),V(.6,.86),V(.46,.98),V(0,1.04)},H.C.Trim);
}
// Two street walls and a cut corner with the door. The corner carries a clock, a cap or a hanging sign.
static void RowCorner(const FLaneHouse& H)
{
    using namespace KettleRow;
    const FLot& L=H.L;const double G=4.2,T=RowTop(L);const int Id=L.Seed%997,Mark=Id%3;const FString Word=RowTrade(L);
    static constexpr uint32 Backs[]={0x1D3532,0x3A2A1C,0x3B1F1A,0x20303A};const uint32 Back=Backs[Id%4];
    for(int S=0;S<3;++S)
    {
        const FLaneWall W=H.On(S);W.Burns=false;const bool Dim=Dark(L.X*FMath::Cos(L.Turn)+Left(L.X)*((S-1)*FMath::Sin(L.Turn)));const double A=W.F.Width*.5;TArray<FLaneHole> Holes;
        if(S==1)
        {
            TArray<FLaneHole> Low;Low.Add({-.68,.68,0,3.1});W.Wall(-A,A,0,G,Low,H.C.Wall);
            W.Burns=(L.Row&Lit)!=0;W.Throw=.55;W.Door(0,1.36,3.1,.8,Back,2,true,L.Number);RowSill(W,0,1.36,.8);
            for(int F=0;F<L.Floors-1;++F)if(!(Mark==0 && F==1))Holes.Add({-.5,.5,G+3.6*F+.85,G+3.6*F+2.75});
            W.Wall(-A,A,G,T,Holes,H.C.Wall);for(int K=0;K<Holes.Num();++K)W.Window(Holes[K],.3,FLaneWall::Sash,K==0?.6:0.,K+80,K==0);
        }
        else
        {
            // Show windows on the side where the door is nearest, barred lights further back.
            TArray<FLaneHole> Low;const double Near0=S==0?A-2.9:-A+.45,Near1=S==0?A-.45:-A+2.9;const bool Pane=A>1.8;
            if(Pane)Low.Add({Near0,Near1,.75,3.3});
            const double R0=S==0?-A+.5:-A+3.3,R1=S==0?A-3.3:A-.5;const int N=Pane?FMath::FloorToInt((R1-R0)/1.5):1;
            for(int K=0;K<N;++K){const double X=Pane?R0+(R1-R0)*(K+.5)/N:0.;Low.Add({X-.45,X+.45,1.35,3.05});}
            W.Wall(-A,A,0,G,Low,H.C.Wall);
            for(int K=0;K<Low.Num();++K)
            {
                if(K || !Pane){W.Window(Low[K],.3,FLaneWall::Barred,Dim && K%2==1?.5:0.,K+90);continue;}
                const FLaneHole& O=Low[0];W.Jambs(O,-1.05,0,0x5A4028,4);W.Face(O.X0,O.X1,O.Z0,O.Z1,-1.05,0x8A6238,2,Dim?.85:.32);
                if(H.Near())for(int M=0;M<=3;++M){const double X=O.X0+(O.X1-O.X0)*M/3.;W.Bar(X-.03,X+.03,O.Z0,O.Z1,-.2,-.1,H.C.Wood,4);}
                if(H.Near()){W.Bar(O.X0,O.X1,2.6,2.68,-.2,-.09,H.C.Wood,4);W.Bar(O.X0-.12,O.X1+.12,O.Z0-.12,O.Z0,0,.16,H.C.Trim);W.Bar(O.X0-.1,O.X1+.1,O.Z1,O.Z1+.2,0,.08,H.C.Trim);}
            }
            if(Pane)RowGoods(H,W,Near0+.06,Near1-.06,.76);
            RowUpper(H,W,A,G,L.Floors-1,Holes,100+S*40,false);
            if(Pane)W.Awning(Near0-.15,Near1+.15,3.75,1.2,Id%2?0x8C3B2A:0x5F6B4E,0xB3A27E,Id%5);
            if(H.Near())
            {
                W.Bar(-A,A,0,.6,0,.08,H.C.Base);W.Soot(-A,A,T-.3,.8,H.C.Wall);W.Age(-A,A,G+.9,T-.5,Holes,0,1,2);
                if(A>2.3)W.Write(*Word.ToUpper(),0,G+.33,2.*A-.8,.44,.125,0xE2C58B,Dim?.22:0.,3);
            }
        }
        W.Bar(-A,A,G+.02,G+.64,0,.11,Back,4);W.Mould(-A,A,G+.64,{V(.11,0),V(.28,.07),V(.28,.14),V(0,.22)},H.C.Trim);
        W.Mould(-A,A,T-.4,{V(0,0),V(.12,.08),V(.12,.28),V(.46,.42),V(.46,.58),V(0,.68)},H.C.Trim);
        if(S==1 && Mark==0 && L.Floors>2)
        {
            BoroughDial(W.F,G+5.4,.78,L.Number);        // the tide dial that hangs on today's streets
        }
        // It hangs from the solid wall beside the corner, never across the window over the door.
        if(S==0 && Mark==2 && H.Near()){const FString Lead=Word.Left(FMath::Max(0,Word.Find(TEXT(" "))));const FString Say=(Lead.Len()?Lead:Word).ToUpper();if(Say.Len()<9)W.Blade(A-.16,G+4.5,.6,.36*Say.Len()+.3,*Say,Back,0xEAD9AE,3);}
    }
    if(Mark==1)
    {
        // A copper cap over the cut, to be seen down both streets.
        const FLaneRoof R{H.P,H.C,H.Near()};const int N=H.Near()?12:6;const double Y=1.5,Z0=T+.2;
        R.Tube({0,Y,Z0},{0,Y,Z0+2.2},1.25,H.C.Wall,0,N);R.Tube({0,Y,Z0+2.15},{0,Y,Z0+2.4},1.45,H.C.Trim,0,N);
        static constexpr double Rs[]={1.46,1.18,.8,.34,.1,0.},Hs[]={2.4,3.2,4.,4.9,5.7,6.4};
        for(int K=0;K<5;++K)R.Tube({0,Y,Z0+Hs[K]},{0,Y,Z0+Hs[K+1]},Rs[K],0x4C7A6C,FPen::SheetCopper,N,Rs[K+1]);
    }
}
// Past 155 metres: walls, panes laid flat on them, a lit band for a shop and a cornice.
static void RowFar(const FLaneHouse& H,double T)
{
    using namespace KettleRow;
    const FLot& L=H.L;const int What=Type(L),Id=L.Seed%997;const double G=RowGround(L);const bool Bent=What==Corner;
    for(int S=0;S<H.Sides.Num();++S)
    {
        const FLaneWall W=H.On(S);const double A=W.F.Width*.5;const bool Street=Bent?S<3:S==0;
        W.Face(-A,A,0,T+RowLift(L),0,H.C.Wall);
        if(!Street)continue;
        W.Face(-A,A,T-.3,T+.25,.4,H.C.Trim);W.F.P.Quad(W.F.V(-A,T-.3,0),W.F.V(A,T-.3,0),W.F.V(A,T-.3,.4),W.F.V(-A,T-.3,.4),H.C.Trim,0);
        const bool Sells=What==Shop || Bent;
        if(Sells){W.Face(-A,A,G,G+.6,.05,0x26302C,4);W.Face(-A+.3,A-.3,.7,3.2,.02,S==1?FLaneWall::Dark:0x8A6238,2,S==1?0.:.32);}
        else W.Face(What==Works?-1.6:-.6,What==Works?1.6:.6,0,3.1,.02,FLaneWall::Dark,4);
        const int N=Across(L,A);const double Bay=2.*A/N;
        for(int F=0;F<L.Floors-1;++F)
        {
            if(H.Tier==0){W.Face(-A+Bay*.28,A-Bay*.28,G+3.6*F+1.1,G+3.6*F+2.5,.012,LaneTone(H.C.Wall,FLaneWall::Glass,.55),0);continue;}
            for(int K=0;K<N;++K)
            {
                const double X=(K+.5)*Bay-A;const bool On=W.Dice(K+F*N+20,9)==0;
                W.Face(X-.5,X+.5,G+3.6*F+.9,G+3.6*F+2.7,.012,On?FLaneWall::Lamp:FLaneWall::Glass,2,On?.6:0.);
            }
        }
    }
    if(L.Row&Bridge){const double X=L.Width*.5+Way*.5,Top=FMath::Min(T,G+7.2)-.2;H.P.Box(X,2.6,(3.5+Top)*.5,Way,5.,Top-3.5,H.C.Wall,0);}
}
static void RowFront(FPen& P,const FLot& L,int Tier)
{
    using namespace KettleRow;
    // Ten coats: wall, base, trim, joinery, metal. Vey paints its dressings, so half of them are green, oxblood or ochre
    // instead of stone. Light, middle and dark, so neighbours part at 50 m.
    static constexpr FLaneCoat Coats[]={
        {0x98623E,0x23443F,0x35564B,0x7A2E22,0x8E5B36},{0x7A3426,0x23443F,0xC9B07A,0x2E6154,0x8E5B36},{0xB39B72,0x5B3A2C,0x7E3526,0x2E6154,0x8E5B36},
        {0x3F4A4A,0x2A302F,0xB07A38,0x2E7A6C,0x8E5B36,1},{0x96683F,0x2B443F,0x35584C,0x6E2A20,0x8E5B36},{0x8D8677,0x2B443F,0xC9BC98,0x7A2E22,0x8E5B36,2},
        {0xA67A4A,0x3A342E,0x6E2F24,0x2E6154,0x8E5B36,1},{0xBFAE88,0x2B443F,0x35584C,0x7A2E22,0x8E5B36},{0x5A2E28,0x2E3330,0xC6A868,0x2E7A6C,0x8E5B36,1},{0x4E6458,0x33302B,0xBE9A58,0x6E2A20,0x8E5B36,2}};
    P.Basis(L.Front,L.X,.14+Height(L.Front));
    const int What=Type(L);const double T=RowTop(L);
    // Render on a front away from the light is painted a shade lighter, as people do in a dark street.
    FLaneCoat Mine=Coats[Coat(L)];if(L.Row&Shade)
    {
        // Lighter in its own colour. Mixed with lime, the reds and rusts turned brown.
        // The two reds take less, or a lamp beside the door makes them glow.
        const double More=((Mine.Wall>>16)&255)>1.9*((Mine.Wall>>8)&255)?1.14:1.34;
        uint32 Own=0;for(int K=0;K<24;K+=8)Own|=uint32(FMath::Min(225.,((Mine.Wall>>K)&255)*More+4.))<<K;
        Mine.Wall=Own;
    }
    const FLaneHouse H=What==Corner?FLaneHouse(P,L,Tier,Mine,CornerRing(L)):FLaneHouse(P,L,Tier,Mine);
    const FLaneDress Dressed(P,Mine,What==Works,What==Office);
    H.Foot();
    if(Tier<2){RowFar(H,T);RowRoof(H,T);return;}
    switch(What)
    {
        case Shop:RowShop(H);break;case Home:RowHome(H);break;case Works:RowWorks(H);break;case Office:RowOffice(H);break;default:RowCorner(H);
    }
    for(int S=0;S<(What==Corner?3:1);++S){const double A=H.Sides[S].Width*.5;H.On(S).Face(-A,A,T,T+RowLift(L),0,H.C.Wall);}
    if(What==Corner)for(int S=3;S<H.Sides.Num();++S)RowParty(H,S,T,false);
    else{RowParty(H,1,T,(L.Row&OpenRight)!=0);RowParty(H,2,T,Tier>0);RowParty(H,3,T,(L.Row&OpenLeft)!=0);RowBridge(H,T);}
    RowRoof(H,T);
}
