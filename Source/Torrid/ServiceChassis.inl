// Underframes for the four service castings. The root is the centre of the
// machine's contact patch. The cast body is mounted separately on that root.
// All design dimensions are metres. Only component translations use cm.
struct FServiceChassis
{
    static constexpr uint32 Iron=0x323938,Black=0x1C211F,Brass=0xC78A45,
        Gold=0xE7BA70,Copper=0xA15934,Patina=0x2D7168,Oxide=0x80402F,
        Ivory=0xE1CCA0,Opal=0xA0E0C3;
    static constexpr double Tyre[]={0.,.097,.207,.166};
    static constexpr double WheelBase[]={0.,-.194,.283,.219};
    static constexpr double Track[]={0.,.289,.475,.467};
    static constexpr double BrushGap=.293;
    static constexpr double RotorHeight=2.697;

    enum EUnit { Bed, Rear, Front, Tool, Other, Units };
    TWeakObjectPtr<UProceduralMeshComponent> Parts[Units];
    TWeakObjectPtr<UPointLightComponent> Lens;
    TWeakObjectPtr<USceneComponent> Parent;
    int Model=-1;

    // A turned profile with a common cylindrical UV seam and interpolated
    // bevel normals. Each animated casting uses a single oxide material.
    struct FLathe
    {
        FPen& P;
        Z O,N,U,W;
        int Sides;
        FLathe(FPen& Pen,Z Origin,Z Axis,int Slices)
            : P(Pen),O(Origin),N(Axis.GetSafeNormal()),Sides(Slices)
        {
            U=Z::CrossProduct(FMath::Abs(N.Z)>.9?Z::RightVector:Z::UpVector,N).GetSafeNormal();
            W=Z::CrossProduct(N,U);
        }
        Z Ray(int K)const
        {
            const double Phase=UE_TWO_PI*K/Sides;
            return U*FMath::Cos(Phase)+W*FMath::Sin(Phase);
        }
        // The profile runs from the first collar to the second. Traversing a
        // horizontal segment from a larger to a smaller radius makes a cap.
        void Turn(double A,double R,double B,double S,uint32 Paint,double Glow=0.)const
        {
            const double Rise=B-A,Run=S-R;
            const double Length=FMath::Sqrt(Rise*Rise+Run*Run);
            if(Length<1.e-7 || R<=0.)return;
            FBatch& G=P.B[1];
            Z L=U;
            const double Arc=UE_TWO_PI*(R+S)*.5/Sides;
            for(int K=0;K<Sides;K++)
            {
                Z D=Ray(K+1);
                const int Base=G.Points.Num();
                P.Quad(O+N*A+L*R,O+N*A+D*R,O+N*B+D*S,O+N*B+L*S,Paint,1,Glow);
                const Z Tangent=(D-L).GetSafeNormal();
                for(int I=Base;I<G.Points.Num();I++)
                {
                    const int J=I-Base;
                    const bool Right=J==1 || J==2,Upper=J>=2;
                    const Z Radial=Right?D:L;
                    G.UV[I]=V(Arc*(K+(Right?1:0)),A+(Upper?Length:0.))*1.72;
                    if(Sides>=12)
                    {
                        G.Normals[I]=(Radial*Rise-N*Run)/Length;
                        G.Tangents[I]=FProcMeshTangent(S>0.?Z::CrossProduct(N,Radial):Tangent,false);
                    }
                    if(Glow>0.)G.Surface[I]=V(.19,.11);
                    else if(Paint==Black)G.Surface[I]=V(.66,.21);
                    else if(Paint==Gold || Paint==Brass)G.Surface[I]=V(.24,.92);
                }
                L=D;
            }
        }
        void Solid(double A,double B,double Radius,uint32 Paint,double Glow=0.)const
        {
            Turn(A,Radius,B,Radius,Paint,Glow);
            FLathe(P,O,-N,Sides).Turn(-A,Radius,-A,0.,Paint,Glow);
            Turn(B,Radius,B,0.,Paint,Glow);
        }
    };

    static void Pipe(FPen& P,Z A,Z B,double Radius,uint32 Paint,int Slices=8)
    {
        FLathe(P,A,B-A,Slices).Turn(0.,Radius,(B-A).Size(),Radius,Paint);
    }

    // Each wheel pair has one shared pivot on the axle. The iron and rubber
    // bands are hollow to silhouette the spokes, bosses and crank.
    static void WheelPair(FPen& P,int Kind)
    {
        const double R=Tyre[Kind],Gap=Track[Kind];
        const double Half=Kind==3?.052:Kind==2?.038:.033;
        const int Segments=Kind==1?18:28;
        const uint32 Rim=Kind==1?Oxide:Kind==2?Patina:Iron;
        Pipe(P,{0.,-Gap,0.},{0.,Gap,0.},R*.173,Brass);
        for(int Side:{-1,1})
        {
            const Z O(0.,Side*Gap,0.),Axis(0.,double(Side),0.);
            FLathe Hub(P,O,Axis,Segments);
            const double OD=Kind==3?.933*R:R;
            Hub.Turn(-Half,OD*.93,-Half*.57,OD,Iron);
            Hub.Turn(-Half*.57,OD,Half*.57,OD,Black);
            Hub.Turn(Half*.57,OD,Half,OD*.93,Iron);
            Hub.Turn(Half,OD*.93,Half,OD*.816,Brass);
            Hub.Turn(Half,OD*.816,Half*.84,OD*.714,Rim);
            Hub.Turn(Half*.84,OD*.714,-Half,OD*.714,Iron);
            Hub.Turn(-Half,OD*.714,-Half,OD*.93,Rim);
            FLathe Boss(P,O,Axis,12);
            Boss.Solid(-Half*1.26,Half*1.14,R*.292,Rim);
            Boss.Turn(Half*1.14,R*.298,Half*1.43,R*.192,Brass);
            FLathe(P,O,Axis,6).Solid(Half*1.41,Half*1.71,R*.19,Gold);
            const int Count=Kind==2?10:6;
            for(int I=0;I<Count;I++)
            {
                const double Phase=UE_TWO_PI*I/Count;
                const Z D(FMath::Cos(Phase),0.,FMath::Sin(Phase));
                const Z Across=Z::CrossProduct(Axis,D);
                const Z Mid=O+D*(OD*.494);
                P.Prism(Mid,D*(OD*.255),Across*(OD*(Kind==2?.057:.103)),Axis*(Half*.56),
                        I==0?Gold:Kind==2?Copper:Rim,1,0.);
                if(Kind!=1)
                    P.Prism(O+D*(OD*.865)+Axis*Half,D*(R*.037),Across*(R*.037),Axis*.005,Gold,1,0.);
            }
            if(Kind==3)
            {
                // Separate raised cleats bite into salt and soft aggregate.
                for(int I=0;I<18;I++)
                {
                    const double Phase=UE_TWO_PI*I/18.;
                    const Z D(FMath::Cos(Phase),0.,FMath::Sin(Phase));
                    P.Prism(O+D*(R*.953),D*(R*.047),Axis*Half,Z::CrossProduct(D,Axis)*.016,
                            I%3?Black:Iron,1,0.);
                }
            }
        }
    }

    static void Condenser(FPen& P)
    {
        FLathe Plinth(P,Z::ZeroVector,Z::UpVector,32);
        Plinth.Turn(.016,.742,.062,.772,Iron);
        Plinth.Turn(.062,.772,.106,.772,Brass);
        Plinth.Turn(.106,.772,.159,.674,Copper);
        Plinth.Turn(.159,.674,.287,.674,Patina);
        Plinth.Turn(.287,.674,.324,.734,Brass);
        Plinth.Turn(.324,.734,.369,.734,Iron);
        Plinth.Turn(.369,.734,.369,0.,Patina);
        FLathe(P,Z::ZeroVector,-Z::UpVector,28).Turn(-.016,.742,-.016,0.,Black);
        for(int J=0;J<24;J++)
        {
            const double A=J*UE_TWO_PI/24.;
            const Z D(FMath::Cos(A),FMath::Sin(A),0.),Right=Z::CrossProduct(Z::UpVector,D);
            P.Prism(D*.679+Z(0.,0.,.221),D*.013,Right*.047,Z(0.,0.,.037),Black,1,0.);
            if(J%2==0)
                P.Prism(D*.692+Z(0.,0.,.221),D*.006,Right*.037,Z(0.,0.,.011),Opal,1,.76);
            if(J%4)continue;
            P.Prism(D*.749+Z(0.,0.,.063),D*.128,Right*.11,Z(0.,0.,.063),Iron,1,0.);
            P.Prism(D*.744+Z(0.,0.,.137),D*.13,Right*.103,Z(0.,0.,.019),Brass,1,0.);
            FLathe(P,D*.826,Z::UpVector,6).Solid(.153,.193,.037,Gold);
            if(J<8 || J>16)continue;
            // Three external tie rods carry the weather head. Each is bowed
            // away from the condenser shell. The inlet stays open to the wind.
            const Z Shoe=D*.814+Z(0.,0.,.141);
            const Z Low=D*.979+Z(0.,0.,.61);
            const Z High=D*.979+Z(0.,0.,2.151);
            const Z Bend=D*.772+Z(-.166,0.,2.521);
            const Z Peak=D*.108+Z(-.49,0.,2.613);
            Pipe(P,Shoe,Low,.036,Copper);
            Pipe(P,Low,High,.032,Copper);
            Pipe(P,High,Bend,.032,Copper);
            Pipe(P,Bend,Peak,.032,Copper);
            for(const Z& Pin:{Low,High,Bend})
                FLathe(P,Pin,Z::UpVector,10).Solid(-.052,.052,.053,Brass);
            for(int K=0;K<4;K++)
            {
                const double HeightM=.769+K*.394;
                FLathe(P,D*.979,Z::UpVector,8).Solid(HeightM,HeightM+.056,.042,Patina);
            }
        }
        // The heron occupies the centre of the plinth. Offset the crown
        // aft so the long neck is entirely clear of the spindle.
        FLathe Crown(P,{-.49,0.,0.},Z::UpVector,20);
        FLathe(P,{-.49,0.,0.},-Z::UpVector,20).Turn(-2.563,.194,-2.563,0.,Iron);
        Crown.Turn(2.563,.194,2.6,.237,Brass);
        Crown.Turn(2.6,.237,2.645,.227,Patina);
        Crown.Turn(2.645,.227,2.681,.106,Brass);
        Crown.Turn(2.681,.106,2.736,.106,Iron);
    }

    // A three-cup vertical-axis rotor. Curved blades overlap the shaft in
    // projection but leave an air gap at the root. The upper ring advances
    // by 31 degrees along the helix.
    static void WindCups(FPen& P)
    {
        FLathe Shaft(P,Z::ZeroVector,Z::UpVector,20);
        Shaft.Turn(0.,.119,.097,.077,Brass);
        Shaft.Turn(.097,.077,.854,.077,Iron);
        Shaft.Turn(.854,.077,.946,.126,Brass);
        Shaft.Turn(.946,.126,1.047,.055,Patina);
        Shaft.Turn(1.047,.055,1.137,0.,Gold);
        for(double H:{.041,.87})
        {
            Shaft.Turn(H,.66,H+.033,.66,Brass);
            Shaft.Turn(H+.033,.66,H+.033,.625,Gold);
            Shaft.Turn(H+.033,.625,H,.625,Iron);
            Shaft.Turn(H,.625,H,.66,Copper);
        }
        for(int K=0;K<3;K++)
        {
            const double Azimuth=UE_TWO_PI*K/3.;
            auto Cup=[&](double U,double H,double R)
            {
                const double A=Azimuth+.541*H,B=(U-1.)*UE_PI;
                const double X=.38+R*FMath::Cos(B),Y=R*FMath::Sin(B);
                return Z(X*FMath::Cos(A)-Y*FMath::Sin(A),X*FMath::Sin(A)+Y*FMath::Cos(A),.061+.823*H);
            };
            for(double H:{0.,1.})
            {
                const Z Root(0.,0.,.061+.823*H);
                Pipe(P,Root,Cup(1.,H,.265),.024,Brass);
            }
            for(int I=0;I<12;I++)
            {
                const double U=I/12.,D=(I+1)/12.;
                for(int J=0;J<6;J++)
                {
                    const double A=J/6.,B=(J+1)/6.;
                    const uint32 Paint=I==0 || I==11?Gold:J==0 || J==5?Brass:K==1?Oxide:Patina;
                    P.Quad(Cup(U,A,.263),Cup(D,A,.263),Cup(D,B,.263),Cup(U,B,.263),Paint,1);
                    P.Quad(Cup(D,A,.254),Cup(U,A,.254),Cup(U,B,.254),Cup(D,B,.254),Copper,1);
                    if(I==0 || I==11)
                    {
                        const double Edge=I==0?U:D;
                        Pipe(P,Cup(Edge,A,.265),Cup(Edge,B,.265),.015,Gold,5);
                    }
                }
                for(double H:{0.,1.})
                    Pipe(P,Cup(U,H,.263),Cup(D,H,.263),.015,Brass,5);
            }
        }
    }

    static void Bedplate(FPen& P,int Kind)
    {
        const bool Sweep=Kind==1,Freight=Kind==2;
        const double HeightM=Sweep?.19:Freight?.31:.24;
        const double HalfWidth=Sweep?.214:Freight?.369:.338;
        const double HalfDepth=Sweep?.292:Freight?.397:.407;
        const double Floor=HeightM-.015;
        const uint32 Paint=Sweep?0x26556A:Freight?Oxide:0xB88136;
        P.Box(0.,0.,Floor-.047,HalfDepth*2.,HalfWidth*2.,.131,Iron,1);
        P.Box(0.,0.,Floor+.025,HalfDepth*2.+.029,HalfWidth*2.+.039,.042,Brass,1);
        P.Box(0.,0.,Floor+.054,HalfDepth*1.95,HalfWidth*1.97,.037,Paint,1);
        for(int Side:{-1,1})
        {
            const double Y=(HalfWidth+.019)*Side;
            P.Box(0.,Y,Floor-.032,HalfDepth*1.988,.044,.081,Paint,1);
            P.Box(0.,Y*1.017,Floor-.079,HalfDepth*2.044,.048,.022,Copper,1);
            for(int K=-2;K<=2;K++)
                FLathe(P,{K*.407*HalfDepth,Y,Floor-.033},{0.,double(Side),0.},6).Solid(.016,.031,.013,Gold);
            // The brush tender uses a single axle behind the sweep heads.
            for(int Axle:{-1,1})
            {
                const double X=WheelBase[Kind]*Axle;
                if(Sweep && X>0.)continue;
                P.Box(X,Y*.849,Tyre[Kind]+.024,.105,.088,.109,Black,1);
                Pipe(P,{X,Y*.769,Tyre[Kind]},{X,Side*Track[Kind]*.927,Tyre[Kind]},
                     Tyre[Kind]*.243,Iron);
            }
            // Marker glints under the bumper, inset in a pair of cast bezels.
            FLathe Eye(P,{HalfDepth,Side*HalfWidth*.785,Floor-.034},Z::ForwardVector,10);
            Eye.Solid(-.014,.029,.033,Brass);
            Eye.Turn(.028,.026,.047,.019,Sweep?Opal:Gold,1.66);
            Eye.Turn(.047,.019,.05,0.,Sweep?Opal:Gold,1.66);
        }
        // A pressure accumulator tucked into the rear return.
        const double XBack=-HalfDepth-.032,H=Floor-.034;
        FLathe Drum(P,{XBack,0.,H},Z::RightVector,16);
        Drum.Solid(-HalfWidth*.821,HalfWidth*.821,.055,Copper);
        for(int K=-2;K<=2;K++)
        {
            const double Y=HalfWidth*.36*K;
            Drum.Turn(Y-.014,.056,Y-.008,.064,Gold);
            Drum.Turn(Y-.008,.064,Y+.008,.064,K%2?Iron:Brass);
            Drum.Turn(Y+.008,.064,Y+.014,.056,Copper);
        }
        if(Sweep)
        {
            for(int Side:{-1,1})
            {
                const double Y=BrushGap*Side;
                const Z Axis(.341,Y,.161);
                P.Beam({.132,Side*.113,.136},Axis,.057,Patina,1);
                P.Beam({.214,Side*.093,.128},Axis,.029,Gold,1);
                FLathe Spindle(P,Axis,Z::UpVector,12);
                Spindle.Solid(-.074,.022,.038,Iron);
                Spindle.Solid(-.029,.008,.068,Copper);
                Spindle.Turn(.008,.069,.038,.049,Brass);
                Spindle.Turn(.038,.049,.038,0.,Gold);
            }
        }
        else if(Freight)
        {
            // Fixed fork sleeves. The inner sections move with the package.
            for(int Side:{-1,1})
            {
                const double Y=Side*.226;
                P.Beam({.302,Y,.258},{.482,Y,.465},.051,Patina,1);
                P.Beam({.409,Y,.231},{.482,Y,.465},.031,Brass,1);
                FLathe Sleeve(P,{0.,Y,.461},Z::ForwardVector,12);
                Sleeve.Solid(.321,.501,.04,Iron);
                Sleeve.Turn(.501,.042,.527,.042,Brass);
                Sleeve.Turn(.527,.042,.527,.025,Gold);
            }
        }
        else
        {
            P.Beam({.265,-.243,.162},{.449,-.309,.292},.088,Patina,1);
            P.Beam({.365,-.146,.197},{.449,-.309,.292},.051,Copper,1);
            FLathe Socket(P,{.449,-.309,.292},Z::RightVector,14);
            Socket.Solid(-.071,.071,.067,Iron);
            for(int S:{-1,1})
                FLathe(P,{.449,-.309,.292},{0.,double(S),0.},8).Solid(.071,.081,.058,Gold);
        }
    }

    // Two concentric rows of bent copper bristles with an interleaved rake.
    // They turn in opposite directions to carry grit towards the centre.
    static void Broom(FPen& P,int Side)
    {
        FLathe Spindle(P,Z::ZeroVector,Z::UpVector,24);
        Spindle.Turn(.071,.149,.086,.149,Iron);
        Spindle.Turn(.086,.149,.092,.143,Brass);
        Spindle.Turn(.092,.143,.118,.067,Patina);
        Spindle.Turn(.118,.067,.129,.049,Brass);
        FLathe(P,Z::ZeroVector,-Z::UpVector,24).Turn(-.071,.149,-.071,0.,Black);
        for(int I=0;I<32;I++)
        {
            const double A=UE_TWO_PI*I/32.;
            const Z D(FMath::Cos(A),FMath::Sin(A),0.),W=Z::CrossProduct(Z::UpVector,D);
            if(I%4==0)P.Beam(D*.138+Z(0.,0.,.094),D*.058+Z(0.,0.,.126),.011,Gold,1);
            for(int J=0;J<2;J++)
            {
                const Z Head=D*(.131-J*.041)+Z(0.,0.,.078);
                const Z Foot=D*(.176-J*.064)+W*(Side*.027+J*.011)+Z(0.,0.,.004);
                P.Beam(Head,Foot,.014,J==1?Iron:I%3?Copper:Brass,1);
            }
        }
    }

    static void Parcel(FPen& P)
    {
        // The crate is wrapped in waxed canvas. Its dark leather straps pass
        // around the bottom skid and secure the pressure-sealed lid.
        constexpr uint32 Leather=0x60321F;
        P.Box(0.,0.,.493,.381,.621,.042,Patina,1);
        P.Box(.181,0.,.508,.032,.634,.053,Brass,1);
        P.Box(.193,0.,.513,.016,.574,.029,Iron,1);
        for(int S:{-1,1})
        {
            const double Y=S*.226;
            Pipe(P,{-.397,Y,.461},{.147,Y,.461},.024,Brass,12);
            P.Box(.112,Y,.461,.092,.077,.061,Iron,1);
            P.Box(0.,S*.295,.547,.351,.025,.083,Brass,1);
        }
        P.Box(0.,0.,.626,.294,.491,.218,0xB87948,4);
        P.Box(0.,0.,.737,.302,.499,.037,0xD2A86F,4);
        for(int S:{-1,1})
        {
            const double Y=S*.157;
            for(double X:{-.15,.15})
                P.Box(X,Y,.635,.014,.041,.244,Leather,1);
            P.Box(0.,Y,.753,.309,.041,.017,Leather,1);
            P.Box(.158,Y,.695,.014,.058,.047,Gold,1);
            P.Box(.167,Y,.695,.006,.039,.027,Iron,1);
            P.Box(.169,Y,.695,.006,.009,.029,Brass,1);
            for(double X:{-.139,.139})
            {
                const double End=S*.239;
                P.Box(X,End,.546,.027,.031,.064,Brass,1);
                P.Box(X,End,.703,.027,.031,.064,Brass,1);
            }
        }
        // Stencilled cargo slip and an embossed ochre wax seal.
        P.Box(.15,-.023,.647,.008,.135,.078,Ivory,4);
        for(int I=0;I<4;I++)
            P.Box(.155,-.029,.625+I*.014,.003,.069+.01*(I%3),.004,Iron,1);
        FLathe Stamp(P,{.147,.049,.627},Z::ForwardVector,14);
        Stamp.Solid(.005,.017,.031,0x9D2E26);
        Stamp.Turn(.017,.023,.019,.015,Gold);
    }

    // The reader pivots on two brass bearings. Its carriage and the lamp
    // head use separate transforms to keep the lens aimed at the stonework.
    static void Reader(FPen& P)
    {
        const Z End(.158,0.,.292);
        const Z Post(.079,0.,.146);
        for(int S:{-1,1})
        {
            const Z Delta(0.,.045*S,0.);
            Pipe(P,Delta,End+Delta,.016,Brass,10);
            Pipe(P,Delta,Post+Delta+Z(-.048,0.,.011),.011,Iron,8);
            Pipe(P,Post+Delta+Z(-.048,0.,.011),End+Delta,.011,Iron,8);
        }
        Pipe(P,Z::ZeroVector,End,.019,Iron);
        const Z D=End.GetSafeNormal();
        FLathe(P,Post,D,12).Solid(-.104,.047,.032,Oxide);
        FLathe(P,Post,D,12).Solid(.043,.052,.033,Gold);
        FLathe Hinge(P,End,Z::RightVector,14);
        Hinge.Solid(-.085,.085,.041,Brass);
        for(int S:{-1,1})
            FLathe(P,End,{0.,double(S),0.},6).Solid(.085,.094,.027,Iron);
    }
    static void Searchlight(FPen& P)
    {
        FLathe Shade(P,Z::ZeroVector,Z::ForwardVector,22);
        Shade.Turn(-.104,.022,-.047,.068,Iron);
        Shade.Turn(-.047,.068,-.025,.068,Brass);
        Shade.Turn(-.025,.068,.059,.109,0xA46D2B);
        Shade.Turn(.059,.109,.074,.111,Gold);
        Shade.Turn(.074,.111,.084,.093,Iron);
        Shade.Turn(.084,.093,.098,.066,Opal,1.91);
        Shade.Turn(.098,.066,.105,0.,0xD0FFEA,4.6);
        FLathe(P,Z::ZeroVector,Z::ForwardVector,8).Solid(-.113,-.096,.026,Copper);
        for(int I=-1;I<=1;I++)
        {
            const double H=I*.053,W=FMath::Sqrt(.108*.108-H*H);
            P.Beam({.085,-W,H},{.111,-.46*W,H},.009,Iron,1);
            P.Beam({.111,-.46*W,H},{.111,.46*W,H},.009,Iron,1);
            P.Beam({.111,.46*W,H},{.085,W,H},.009,Iron,1);
        }
    }

    void Clear()
    {
        if(auto* Light=Lens.Get())Light->DestroyComponent();
        Lens.Reset();
        for(auto& Part:Parts)
        {
            if(auto* C=Part.Get())C->DestroyComponent();
            Part.Reset();
        }
        Parent.Reset();
        Model=-1;
    }

    void Build(int Kind,ATidePawn* Pawn,USceneComponent* Root)
    {
        Clear();
        if(!Pawn || !Root || Kind<0 || Kind>3 || Pawn->BoroughMaterials.Num()<=4)return;
        Parent=Root;
        Model=Kind;
        auto Add=[&](int Unit,auto Draw)
        {
            // Build directly into the root's local frame. No block origin,
            // collision cook, per-frame geometry updates or temporary actor.
            FBrick Empty;
            FPen Pen(Empty);
            Draw(Pen);
            auto* C=NewObject<UProceduralMeshComponent>(Pawn);
            C->SetMobility(EComponentMobility::Movable);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCanEverAffectNavigation(false);
            C->SetupAttachment(Root);
            C->SetCastShadow(true);
            C->SetVisibility(Root->IsVisible());
            int Section=0;
            for(int I:{1,4})
            {
                FBatch& G=Pen.B[I];
                if(!G.Points.Num())continue;
                C->SetMaterial(Section,Pawn->BoroughMaterials[I]);
                C->CreateMeshSection(Section++,G.Points,G.Indices,G.Normals,G.UV,G.Surface,G.Light,{},G.Colors,G.Tangents,false);
            }
            C->RegisterComponent();
            Parts[Unit]=C;
        };
        if(!Kind)
        {
            Add(Bed,Condenser);
            Add(Tool,WindCups);
        }
        else
        {
            Add(Bed,[&](FPen& P){Bedplate(P,Kind);});
            auto Pair=[&](FPen& P){WheelPair(P,Kind);};
            Add(Rear,Pair);
            if(Kind!=1)Add(Front,Pair);
            if(Kind==1)
            {
                Add(Tool,[](FPen& P){Broom(P,-1);});
                Add(Other,[](FPen& P){Broom(P,1);});
            }
            if(Kind==2)Add(Tool,Parcel);
            if(Kind==3)
            {
                Add(Tool,Reader);
                Add(Other,Searchlight);
                auto* Light=NewObject<UPointLightComponent>(Pawn);
                Light->SetMobility(EComponentMobility::Movable);
                Light->SetupAttachment(Parts[Other].Get());
                Light->SetRelativeLocation(Z(18.,0.,0.));
                Light->SetLightColor(FLinearColor(.456f,1.f,.806f));
                Light->SetIntensityUnits(ELightUnits::Candelas);
                Light->SetIntensity(7.f);
                Light->SetAttenuationRadius(95.f);
                Light->SetSourceRadius(8.f);
                Light->SetCastShadows(false);
                Light->SetVolumetricScatteringIntensity(.13f);
                Light->SetVisibility(Root->IsVisible());
                Light->RegisterComponent();
                Lens=Light;
            }
        }
        Pose(0.,0.,0.);
    }

    void Pose(double T,double Work,double Distance)
    {
        const auto* Root=Parent.Get();
        if(!Root || Model<0)return;
        const bool Show=Root->IsVisible();
        for(auto& Piece:Parts)if(auto* C=Piece.Get())
            if(C->IsVisible()!=Show)C->SetVisibility(Show);
        if(auto* Light=Lens.Get())if(Light->IsVisible()!=Show)Light->SetVisibility(Show);
        if(!Show)return;
        auto Set=[&](int Unit,Z At,FQuat Q)
        {
            if(auto* C=Parts[Unit].Get())C->SetRelativeTransform(FTransform(Q,At*100.));
        };
        const double Engage=FMath::SmoothStep(0.,1.,FMath::Clamp(Work,0.,1.));
        if(Model==0)
        {
            // Gusts affect angular velocity continuously. Keep phase
            // independent of Work to avoid discontinuities on transitions.
            const double Phase=T*1.74+.42*FMath::Sin(.619*T)+.141*FMath::Sin(2.73*T);
            Set(Tool,{-.49,0.,RotorHeight},FQuat(Z::UpVector,Phase));
            return;
        }
        const double R=Tyre[Model],Half=FMath::Abs(WheelBase[Model]);
        const FQuat Roll(Z::RightVector,FMath::Fmod(Distance/R,UE_TWO_PI));
        Set(Rear,{-Half,0.,R},Roll);
        if(Model!=1)Set(Front,{Half,0.,R},Roll);
        if(Model==1)
        {
            const double Phase=T*6.81+Distance*3.13;
            for(int S:{-1,1})
                Set(S<0?Tool:Other,{.341,BrushGap*S,.017*(1.-Engage)},FQuat(Z::UpVector,Phase*(-S)));
        }
        else if(Model==2)
        {
            Set(Tool,{.652+.19*Engage,0.,0.},FQuat::Identity);
        }
        else
        {
            const Z Base(.449,-.309,.292);
            const FQuat Arm(Z::RightVector,-.19+Engage*(.426+.099*FMath::Sin(T*3.658)));
            Set(Tool,Base,Arm);
            const FQuat Pan(Z::UpVector,(.24+Engage*.49)*FMath::Sin(T*1.94)-.14);
            const FQuat Tilt(Z::RightVector,.43+Engage*.289+.112*FMath::Sin(T*2.64));
            Set(Other,Base+Arm.RotateVector(Z(.158,0.,.292)),Pan*Tilt);
        }
    }
};

