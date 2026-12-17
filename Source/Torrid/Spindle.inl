// Spindle. Shaded concessions occupy the unused corners of garden blocks.
// Local X follows the kerb, negative Y looks out to the street. Metres.
static void DressPitch(FPen& P,const FSpindle& Pitch)
{
    const int Kind=Pitch.Trade,Seed=Pitch.Seed;
    const bool Near=P.BlockData.LOD==2;
    const V Origin=Pitch.Centre,U=Pitch.Axis;
    constexpr uint32 Coal=0x242837,Brass=0xbd8540,Cream=0xf5dda2,Oak=0x663822;
    const uint32 Colours[]={0x21566a,0x83372a,0x215749,0x522539};
    const uint32 Awnings[]={0x3b817a,0xb5522b,0xcd973f,0x994642};
    const uint32 Hue=Colours[Kind],Silk=Awnings[Kind];
    const double Level=Height(Origin),Eave=2.91+.059*(Seed%5);
    FKerbDetail D(P,Seed);
    // Inlaid service aprons follow the fall of the square. The shelving stays level.
    P.Basis(Origin,U,0,true);
    if(Near)
    {
        for(int Column=-4;Column<=4;++Column)for(int Row=-4;Row<=4;++Row)
        {
            if(FMath::Abs(Column)+FMath::Abs(Row)==8)continue;
            const int Edge=FMath::Max(FMath::Abs(Column),FMath::Abs(Row));
            const uint32 C=Edge==4?((Row+Column)%2?Hue:0xbba47c):Edge==3?0x695641:0x9c775b;
            D.Tile(Column*.576,Row*.524,.166,.568,.516,C,7);
        }
        for(double S:{-1.,1.})D.Tile(0,1.841*S,.17,4.03,.036,Brass,1);
    }
    P.Basis(Origin,U,Level);
    auto Post=[&](double X,double Y,double A,double B,double R,double T,uint32 C)
    {D.Flare(X,Y,A,B,R,T,C,0.,Near?12:6);};
    // Textile runs in two bolts under a standing seam. Four roof profiles
    // identify the porters, fruit dealers, potters and instrument makers.
    const double Rise[]={.98,1.54,1.11,1.38};
    auto H=[&](double X)
    {
        const double T=FMath::Abs(X/2.37);
        const double Fall=Kind==0?T*T:Kind==1?FMath::Sqrt(T):Kind==2?T:1.-FMath::Cos(1.570796*T);
        return Eave+Rise[Kind]*(1.-Fall);
    };
    const int Steps=Near?16:8;
    for(int K=0;K<Steps;++K)
    {
        const double A=K*2./Steps-1.,B=(K+1)*2./Steps-1.;
        const double X=A*2.37,T=B*2.37;
        for(double S:{-1.,1.})
        {
            const double Y=S<0?-1.95:.0;
            ShadeBolt(P,{X,Y,H(X)},{T,Y,H(T)},1.95,(A+1.)*.5,(B+1.)*.5,5.65,Kind,
                (K% (Steps/4)==0 && Kind!=3)?0xe1bf80:Silk,.77,.153,(Seed%29)*.73);
            const double Front=S*1.95;
            P.Beam({X,Front,H(X)},{T,Front,H(T)},.063,Brass);
            if(Near)
            {
                const double Drop=.174+((K+Kind)%4==0?.21:0.);
                Z L(X,Front,H(X)),R(T,Front,H(T)),Tip=(L+R)*.5-Z(0,0,Drop);
                auto Valance=[&](Z A0,Z B0,Z C0){P.Quad(A0,B0,C0,C0,K%2?Silk:Cream,5);};
                Valance(L,R,Tip);Valance(R,L,Tip);
                P.Beam(L,Tip,.018,Brass);P.Beam(Tip,R,.018,Brass);
            }
        }
        P.Beam({X,0,H(X)-.034},{T,0,H(T)-.034},.068,Coal);
    }
    for(double S:{-1.,1.})
    {
        const double Side=2.17*S;
        P.Beam({Side,-1.95,H(Side)-.066},{Side,1.95,H(Side)-.066},.102,Hue);
        P.Beam({2.37*S,-1.95,Eave},{2.37*S,1.95,Eave},.054,Brass);
        for(double T:{-1.,1.})
        {
            const double Y=1.38*T;
            Post(Side,Y,-.045,H(Side),.084,.056,Hue);
            Post(Side,Y,-.042,.364,.167,.149,Coal);
            P.Block(Side,Y,.294,.294);
            if(!Near)continue;
            Post(Side,Y,.364,.453,.154,.084,Brass);
            for(double Z0:{.51,2.14,H(Side)-.18})Post(Side,Y,Z0,Z0+.071,.102,.098,Brass);
            // Curved braces spring from the collars, leaving headroom in the aisle.
            Z Foot(Side,Y,2.18);
            for(int N=1;N<=6;++N)
            {
                const double Angle=N*UE_PI/12.;
                Z Next(Side,Y-T*.77*(1.-FMath::Cos(Angle)),2.18+(H(Side)-2.26)*FMath::Sin(Angle));
                P.Beam(Foot,Next,.055,Brass);Foot=Next;
            }

        }
        const double Apex=H(0.);
        Post(0,1.95*S,Apex-.075,Apex+.31,.115,.012,Brass);
        P.Beam({0.,1.95*S,Apex},{0.,1.95*S,2.826},.043,Coal);
        if(!Near)continue;
        P.Beam({Side,0,H(Side)},{Side,0,2.52},.029,Brass);
        ShadeLight(P,Side,0,1.949,Kind,Hue);
        P.BlockData.Lanterns.Add(P.World({Side,0,2.08}));
    }
    P.Beam({0.,-1.95,H(0.)},{0.,1.95,H(0.)},.084,Hue);
    // Stepped hanging enamel with cut brass lettering on both approaches.
    for(int S:{-1,1})
    {
        const double Y=S*1.951;
        P.Box(0,Y,2.674,2.524,.082,.391,Hue,7);
        for(double T:{-1.,1.})
        {
            P.Box(0,Y,2.674+T*.199,2.552,.102,.023,Brass,1);
            if(Near)
            {
                P.Beam({T*.99,Y,H(.99)},{T*.99,Y,2.874},.016,Brass);
                D.Spun({T*1.25,Y-.052,2.674},{T*1.25,Y+.052,2.674},.146,.146,Brass);
            }
        }
        if(Near)
        {
            P.Basis(Origin,U*(-S),Level);
            Type(P,Pitch.Title,Kind,0,-1.999,2.674,2.12,.293,Cream,.36);
            P.Basis(Origin,U,Level);
        }
    }
    // Double-ended counter. A turned oval lower drum carries the walnut rim.
    const double Tall=Kind==0?.938:Kind==1?1.019:1.096;
    auto Rail=[&](double X,double Y,double Z0,double Width,double Depth,double High,uint32 C,int Material)
    {
        P.Box(X,Y,Z0,Width,Depth,High,C,Material);
        for(double S:{-1.,1.})
        {
            const double End=X+S*.5*Width,Top=Z0+High*.5;
            D.Flare(End,Y,Z0-High*.5,Top,Depth*.5,Depth*.5,C,0,Near?24:8);
            D.Flare(End,Y,Top,Top+.001,Depth*.5,0.,C,0,Near?24:8);
        }
    };
    Rail(0,0,.5*Tall,2.49,.95,Tall,Hue,7);
    Rail(0,0,Tall-.048,2.49,1.16,.096,Oak,4);
    P.Block(0,0,3.65,1.17);
    if(!Near)return;
    for(double Base:{.25,Tall-.147,Tall-.031})Rail(0,0,Base,2.495,Base>Tall-.044?1.17:1.01,.024,Brass,1);
    for(int K=-6;K<=6;++K)for(int S:{-1,1})
    {
        const double X=.19*K,Y=.481*S;
        P.Box(X,Y,(Tall+.1)*.5,.162,.034,Tall-.453,K%2?Hue:Coal,4);
        if(K%3==0)P.Box(X,Y+.022*S,(Tall+.1)*.5,.021,.017,Tall-.347,Brass,1);
    }
    // A docket hangs on either side of the clamping rail. The folded
    // lower edge lifts away from the cabinet. Red wax marks the guild.
    for(double S:{-1.,1.})
    {
        P.Basis(Origin,U*S,Level);
        const double X=Seed%2?.42:-.42,Top=Tall-.057;
        P.Box(X,-.602,Top,.367,.068,.055,Brass,1);
        P.Box(X,-.567,Top+.013,.047,.136,.039,Coal,1);
        P.Face(X,-.635,Top-.18,.292,.357,0xe4ca94,8);
        P.Quad({X-.146,-.635,Top-.357},{X-.127,-.69,Top-.392},
               {X+.146,-.68,Top-.391},{X+.146,-.635,Top-.357},0xb09363,8);
        P.Face(X,-.638,Top-.058,.249,.024,Hue,8);
        for(int Row=0;Row<7;++Row)
        {
            const double Width=.109+.012*((Row+Kind*2)%6);
            const double H0=Top-.097-Row*.023;
            P.Face(X-.116+Width*.5,-.638,H0,Width,.007,Coal,8);
            P.Face(X+.092,-.638,H0,.054,.008,Coal,8);
        }
        P.Face(X-.027,-.638,Top-.289,.181,.011,0x843c22,8);
        D.Spun({X+.081,-.638,Top-.306},{X+.081,-.65,Top-.306},.047,.044,0x9d3020,2);
        D.Spun({X+.081,-.651,Top-.306},{X+.081,-.654,Top-.306},.028,.029,0xc3572a,2);
    }
    P.Basis(Origin,U,Level);
    // Ground the imported fal castings by measured bounds. Preserve aspect,
    // normals, original UVs and native materials. All shelves share the block.
    auto Stock=[&](const TCHAR* ID,double X,double Y,double Z0,double Scale,double Angle)
    {
        UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Exhibits/SM_Vey_%s.SM_Vey_%s"),ID,ID));
        if(!Mesh || !Mesh->GetMaterial(0) || Mesh->GetMaterial(0)->GetName()!=FString(TEXT("M_Vey_"))+ID)
        {
            UE_LOG(LogTemp,Error,TEXT("SPINDLE missing goods %s"),ID);
            return;
        }
        const auto Bounds=Mesh->GetBounds();
        const Z Foot=Bounds.Origin-Z(0,0,Bounds.BoxExtent.Z);
        const FRotator Rotation(0,Z(Left(U),0).Rotation().Yaw+Angle,0);
        const Z Pin=P.World({X,Y,Z0})*100.-Rotation.RotateVector(Foot*Scale);
        P.Exhibits.Add({Mesh,FTransform(Rotation,Pin,Z(Scale)),false});
    };
    // Capped trays with a rolled rim. Alternate enamel scales with small goods.
    auto Tray=[&](double X,double R,uint32 C)
    {
        D.Spun({X,0,Tall},{X,0,Tall+.061},R*.83,R,C,7);
        D.Flare(X,0,Tall+.059,Tall+.084,R,R+.011,Brass,0.,20);
        D.Flare(X,0,Tall+.084,Tall+.06,R+.011,R-.009,C,0.,20);
    };
    const double Hand=Seed%2?-1.:1.;
    const double Twist=(Seed%33)-16.;
    if(Kind==0)
    {
        // Shallow zinc trays with pairs of upright brined fish.
        for(int N=-1;N<=1;++N)
        {
            Tray(N*.844,.388,0x668284);
            Stock(TEXT("S02"),N*.844,0,Tall+.061,1.21-.12*N,Twist+N*24.+(N==1?180.:0.));
        }
    }
    else if(Kind==1)
    {
        for(int N=-1;N<=1;++N)Tray(N*.81,.352,Oak);
        Stock(TEXT("S10"),-.81,0,Tall+.061,1.6,Twist);
        Stock(TEXT("S03"),0,0,Tall+.061,1.32,Twist-55.);
        Stock(TEXT("S10"),.81,0,Tall+.061,1.97,Twist+161.);
    }
    else if(Kind==2)
    {
        Stock(TEXT("S03"),Hand*.914,0,Tall,1.39,Twist+13.);
        Stock(TEXT("S01"),0,0,Tall,1.48,Twist);
        Stock(TEXT("S03"),-Hand*.882,0,Tall,1.11,Twist-86.);
    }
    else
    {
        Stock(TEXT("S05"),-.815*Hand,0,Tall,1.12,Twist);
        Stock(TEXT("S09"),0,0,Tall,1.05,Twist+10.);
        Stock(TEXT("S07"),Hand*.87,0,Tall,1.34,Twist-29.);
    }
    // The tin measure rack is common to all four guilds.
    for(int S:{-1,1})
    {
        const double X=S*1.46;
        Tray(X,.144,Hue);
        for(int K=0;K<5+Seed%4;++K)
        {
            const double Base=Tall+.061+.045*K;
            Post(X,0,Base,Base+.055,.091,.117,K%2?Brass:Hue);
            if(K==4+Seed%4)Post(X,0,Base+.055,Base+.005,.117,.083,Coal);
        }
    }
}
// The green ceramic funnels condense the last moisture of the night into
// a stem tank. Bronze ribs and a rolled lip throw shade over the public tap.
static void DewFan(FPen& P,V Place,V Axis,int Seed)
{
    const bool Near=P.BlockData.LOD==2;
    const double Radius=3.24+(Seed%6)*.192,Base=4.06+((Seed/11)%8)*.222;
    const int Sides=Near?48:24;
    const int Ribs=Seed%2?12:8;
    constexpr uint32 Gold=0xd19245,Ink=0x242e33,Green=0x315a55,Light=0xa6c2ab;
    P.Basis(Place,Axis,0,true);
    FKerbDetail D(P,Seed);
    const double Grade=Height(Place);
    auto Radial=[&](int J,double R,double H)
    {
        const double A=J*UE_TWO_PI/Sides;
        return Z(R*FMath::Cos(A),R*FMath::Sin(A),H);
    };
    for(int I=0;I<Sides;I++)
    {
        auto Band=[&](double A,double B,uint32 C,int M)
        {P.Quad(Radial(I,A,.168),Radial(I,B,.168),Radial(I+1,B,.168),Radial(I+1,A,.168),C,M);};
        Band(.3,2.76,0x897463,7);
        Band(2.76,2.87,Gold,1);
        Band(2.87,3.21,I%2?Green:0xba976d,7);
        if(Near)Band(3.21,3.24,Ink,7);
    }
    P.Basis(Place,Axis,Grade);
    P.Block(0,0,1.55,1.55);
    auto Turn=[&](double H,double Top,double A,double B,uint32 C)
    {D.Flare(0,0,H,Top,A,B,C,0.,Near?24:12);};
    Turn(-.1,.339,.76,.68,Ink);Turn(.339,.44,.68,.44,Gold);
    Turn(.44,2.54,.44,.389,Green);Turn(2.54,2.83,.389,.636,Gold);
    Turn(2.83,Base,.636,.327,Green);
    for(double S:{2.46,2.9,Base-.15})Turn(S,S+.082,S<2.5?.472:.67,S<2.5?.472:.67,Ink);
    if(Near)
    {
        P.Made(TEXT("Font"),{0,-.779,.165},.62,.53,1.58,90.);
        P.Block(0,-.779,.75,.57);
        P.Made(TEXT("Ornament"),{0,-.463,1.895},.57,.124,.57,90.);
        for(int K=0;K<8;++K)
        {
            const int T=K*Sides/8;
            P.Beam(Radial(T,.578,2.98),Radial(T,.47,Base),.071,Gold);
        }
        for(double S:{-1.,1.})
        {
            P.Basis(Place+Axis*(S*1.88),Left(Axis)*S,0,true);
            D.Seat(0.);
        }
        P.Basis(Place,Axis,Grade);
    }
    // Curved lobes taper into the throat. Give the underside its own enamel.
    const int Steps=Near?6:3;
    auto Leaf=[&](int I,int K)
    {
        const double T=double(K)/Steps;
        const double Flute=.5+.5*FMath::Cos(I*Ribs*UE_TWO_PI/Sides);
        return Radial(I,.34+(Radius-.34)*T,Base+1.42*FMath::Sqrt(T)+(.17*Flute+.34*T)*T);
    };
    for(int I=0;I<Sides;++I)
    {
        const bool Seam=I%(Sides/Ribs)==0;
        for(int K=0;K<Steps;++K)
        {
            Z A=Leaf(I,K),B=Leaf(I,K+1),C=Leaf(I+1,K+1),E=Leaf(I+1,K);
            P.Quad(A,B,C,E,Green,1);
            const Z Drop(0,0,.066);
            P.Quad(E-Drop,C-Drop,B-Drop,A-Drop,(I/(Sides/Ribs))%2?Light:0xe2be86,2);
            if(Seam)P.Beam(A-Drop,B-Drop,.103,Gold);
        }
        Z A=Leaf(I,Steps),B=Leaf(I+1,Steps);
        P.Beam(A,B,.16,Ink);P.Beam(A+Z(0,0,.083),B+Z(0,0,.083),.043,Gold);
        if(Seam)
        {
            P.Beam(Radial(I,.419,Base-.43),Leaf(I,Steps/2)-Z(0,0,.062),.105,Green);
            if(Near && (I/(Sides/Ribs))%3==0)
            {
                P.Beam(A,A-Z(0,0,.52),.032,Gold);
                ShadeLight(P,A.X,A.Y,A.Z-1.091,3,Ink);
            }
        }
    }
    Turn(Base,Base+2.12,.319,.16,Ink);Turn(Base+2.12,Base+2.51,.23,.062,Gold);
    Turn(Base+2.51,Base+3.01,.062,0.,Green);
}
static void SpindleRows(FPen& P,const TArray<FWay>& Ways,const TArray<V>& Plan,int Salt,double Radius,int ParcelI,int ParcelJ)
{
    FBrick& Block=P.BlockData;
    const V Centre=Block.Site;
    // The same concessions exist at both street LODs. Placement never
    // depends on decorative obstacles that stream in and out at 155 m.
    const bool Control=FParse::Param(FCommandLine::Get(),TEXT("BareGardens"));
    // One parcel in each group of 64 holds the neighborhood concession.
    // Only a garden can exercise it. Old Chimes has a three-parcel charter.
    const bool Main=ParcelI==-12 && ParcelJ==4;
    const bool Chartered=Main || (ParcelJ==3 && (ParcelI==-12 || ParcelI==-11));
    const int Parcel=(ParcelI+310)*640+ParcelJ+320;
    const bool Local=Parcel%64==Key(Parcel/64,97,531)%64;
    const int Limit=Main?16:Chartered?9:Local?4+(Salt/27)%5:0;
    const int Fans=Chartered?6:Local?2:Key(ParcelI,ParcelJ,371)%6==0?1:0;
    if(!Limit && !Fans)return;
    const TCHAR* Houses[]={TEXT("Moth"),TEXT("Rill"),TEXT("Dora"),TEXT("Ibis"),TEXT("Toll"),TEXT("Kite"),TEXT("Oda"),TEXT("Sable"),
        TEXT("Brass"),TEXT("Zinn"),TEXT("Kell"),TEXT("Asha"),TEXT("Hush"),TEXT("Red"),TEXT("Elm"),TEXT("Tern")};
    const TCHAR* Trades[]={TEXT("Salt Fish"),TEXT("Pear House"),TEXT("Pottery"),TEXT("Instruments")};
    const int Edges=Plan.Num();
    // The ice porters enter the southern exchange from the western gate.
    // Fill that frontage first or the short eastern street takes every permit.
    int StartAt=Salt%Edges;
    if(ParcelI==-12 && ParcelJ==3)
    {
        double West=1.e9;
        for(int E=0;E<Edges;++E)
        {
            const V End=Plan[(E+1)%Edges];
            const double Mid=(Plan[E].X+End.X)*.5;
            if((Plan[E]-End).Size()>30. && Mid<West){StartAt=E;West=Mid;}
        }
    }
    TArray<FObstacle> Taken;
    for(int Row=0;Limit && Row<2;++Row)for(int J=0;J<Edges;++J)
    {
        const int I=(StartAt+J)%Edges;
        const V A=Plan[I],B=Plan[(I+1)%Edges],U=(B-A).GetSafeNormal(),Inward=Left(U);
        const auto& Way=On(Ways,(A+B)*.5,true);
        const double Length=(B-A).Size();
        const int Count=FMath::FloorToInt((Length-6.)/7.);
        for(int M=0;M<Count && Taken.Num()<Limit;M++)
        {
            const int Seed=Key(Salt,I,70+M+Row*101);
            // Leave public crossings through the row every three pitches.
            if((M+I)%4==3)continue;
            const V Offset=A+U*(Length*.5+(M-(Count-1)*.5)*7.)+Inward*(Way.Walk+4.08+Row*8.9+(Seed%6)*.139);
            if(Offset.Size()<Radius+5.05 || Offset.Size()>90.)continue;
            FObstacle Room{Centre+Offset,U,V(2.91,2.97)};
            bool Fits=true;
            for(const auto& W:Ways)
                if(Dot(Offset,W.Normal)+2.91*FMath::Abs(Dot(U,W.Normal))+2.97*FMath::Abs(Dot(Inward,W.Normal))
                    >W.Plane-W.Road-W.Walk-.96){Fits=false;break;}
            if(!Fits)continue;
            for(const auto& O:Taken)if(Overlaps(Room,O)){Fits=false;break;}
            if(!Fits)continue;
            const int Serial=Taken.Num();
            const int Trade=(Salt%4+Serial)%4;
            Taken.Add(Room);
            // A coprime permutation assigns a unique proprietor to each permit.
            // Reserve two extra charter rows above the city survey range.
            const int Book=Chartered?6300+(ParcelI+12):Parcel/64;
            const int Folio=(Book*10+Serial)*997+7159;
            const int Page=Folio%65536;
            const FString Sign=Main?
                FString::Printf(TEXT("%s %s"),Houses[(Serial*7+(Salt/7)%16)%16],Trades[Trade]):
                FString::Printf(TEXT("%s %s%s  /  %s"),RegisterNames::Given[Page%64],RegisterNames::Roots[(Page/64)%32],
                    RegisterNames::Ends[Page/2048],Trades[Trade]);
            FSpindle Lease{Room.Mid,U,Trade,Seed,Sign};
            Block.Pitches.Add(Lease);
            if(Control)continue;
            DressPitch(P,Lease);
            if(Block.LOD==2)for(double S:{-1.,1.})
            {
                const V Path=Room.Mid+Inward*(S*2.47);
                Block.Pavements.Emplace(Path-U*(S*2.86),Path+U*(S*2.86));
            }
        }
    }
    // Pick the deepest unsheltered part of each garden apron first.
    // Farthest placement keeps the gutters clear of the canvas and each other.
    for(int Fan=0;Fan<Fans;++Fan)
    {
        double Best=5.21;
        V Choice=V::ZeroVector;
        for(int J=-17;J<=17;++J)for(int K=-17;K<=17;++K)
        {
            const V Spot=V(4.8*J,4.8*K);
            double Space=Spot.Size()-Radius-1.2;
            if(Space<=Best)continue;
            for(const auto& W:Ways)
            {
                Space=FMath::Min(Space,W.Plane-W.Road-W.Walk-1.2-Dot(Spot,W.Normal));
                if(Space<=Best)break;
            }
            for(const auto& O:Taken)
            {
                if(Space<=Best)break;
                Space=FMath::Min(Space,(Spot+Centre-O.Mid).Size()-O.Half.Size());
            }
            if(Space>Best){Best=Space;Choice=Spot;}
        }
        if(Choice.IsNearlyZero())break;
        const V U=Left(Choice.GetSafeNormal());
        Taken.Add({Centre+Choice,U,V(4.16,4.16)});
        Block.Fans.Add(Centre+Choice);
        if(!Control)DewFan(P,Centre+Choice,U,Key(Salt,Fan,113));
    }
    P.Basis(Centre,{1,0},0,true);
}
