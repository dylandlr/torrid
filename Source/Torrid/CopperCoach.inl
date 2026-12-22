// City hire coach. Dimensions are metres in the chassis frame, nose on +X.
// The cab's solid axle centres and each side's wheel and piston retain their
// own transforms so the wheel-to-crank connection survives reverse and turns.
struct FCopperCoach
{
    using Lathe=FServiceChassis::FLathe;
    static constexpr uint32 Tyre=FServiceChassis::Black,Brass=FServiceChassis::Brass,
        Gold=FServiceChassis::Gold,Steel=0x999A8F,Oxide=0x543021,Copper=0xBC6B45,
        Rail=0x242C30,Charcoal=0x151B1D,Seal=0x541F21,Blue=0x235454,Glass=0xFFEDAC;
    static constexpr double Tail=-1.055,Nose=1.296,Base=Nose-Tail,FrontR=.327,RearR=.385;
    static constexpr double Pin=.148,Link=.637,ArmY=.889;
    static constexpr double Track(int W){return W<2?.763:.675;}
    static constexpr double Radius(int W){return W<2?RearR:FrontR;}
    static constexpr int Side(int W){return W%2?1:-1;}
    static constexpr uint32 Paints[]={0x215452,0x612428,0x243952,0x6A3720,0x415037,0x562D39};
    double Angle[4]{},Steer=0.,Pitch=0.,Bank=0.,Lift=0.,Bend=0.,Speed=0.,Governor=0.,Travel=0.;
    FQuat MountTilt=FQuat::Identity;double MountLift=0.; // the rig physics sway, cm
    bool BrakeOn=false;
    int Model=-1,Triangles=0;
    USceneComponent *Root=nullptr;
    UStaticMeshComponent *Cabin=nullptr;
    FBrick Platform,AxleBed,Rims[4],Rods[2],Pistons[2],Headlights[2],Fan,Helm;
    UPointLightComponent* Lamps[4]{};
    double TextureTime=0.;

    static void Tube(FPen& P,Z A,Z B,double R,uint32 Metal,int Sides=10)
    {
        FServiceChassis::Pipe(P,A,B,R,Metal,Sides);
    }
    static void Elbow(FPen& P,Z Centre,Z Radial,Z Other,double R,uint32 Metal)
    {
        Z A=Centre+Radial;
        for(int J=1;J<=7;++J)
        {
            const double T=J*UE_PI/14.;
            const Z D=Centre+Radial*FMath::Cos(T)+Other*FMath::Sin(T);
            Tube(P,A,D,R,Metal);A=D;
        }
    }
    static void Hub(FPen& P,int W,uint32 Colour)
    {
        const int S=Side(W);
        const double R=Radius(W),Half=W<2?.073:.066;
        const Z Axis(0.,double(S),0.);
        Lathe Rim(P,Z::ZeroVector,Axis,52);
        // Rolled iron, inset brass pinstriping, leather tyre with two grooves.
        Rim.Turn(-Half,R-.024,-Half+.015,R,Tyre);
        Rim.Turn(-Half+.015,R,-.023,R,Tyre);
        Rim.Turn(-.023,R,-.019,R-.005,Charcoal);
        Rim.Turn(-.019,R-.005,-.015,R,Tyre);
        Rim.Turn(-.015,R,.015,R,Tyre);
        Rim.Turn(.015,R,.019,R-.005,Tyre);
        Rim.Turn(.019,R-.005,.023,R,Charcoal);
        Rim.Turn(.023,R,Half-.015,R,Tyre);
        Rim.Turn(Half-.015,R,Half,R-.024,Tyre);
        Rim.Turn(Half,R-.024,Half,R-.040,Rail);
        Rim.Turn(Half,R-.040,Half+.002,R-.047,Gold);
        Rim.Turn(Half+.002,R-.047,Half-.014,R-.066,Colour);
        Rim.Turn(Half-.014,R-.066,Half-.014,R-.073,Brass);
        Rim.Turn(Half-.014,R-.073,-Half,R-.073,Rail);
        Rim.Turn(-Half,R-.073,-Half,R-.024,Rail);
        Lathe Boss(P,Z::ZeroVector,Axis,28);
        Boss.Solid(-Half*1.25,Half*.78,.096,Colour);
        Boss.Turn(Half*.78,.100,Half*.90,.094,Brass);
        Boss.Turn(Half*.90,.094,Half+.013,.068,Steel);
        Boss.Turn(Half+.013,.068,Half+.013,.041,Rail);
        Lathe(P,Z::ZeroVector,Axis,8).Solid(Half+.011,Half+.029,.045,Brass);
        const int Count=W<2?12:10;
        for(int J=0;J<Count;++J)
        {
            const double Phase=J*UE_TWO_PI/Count;
            const Z U(FMath::Cos(Phase),0.,FMath::Sin(Phase)),Vt=Z::CrossProduct(Axis,U);
            const Z Foot=U*.088,RootCap=U*(R-.066),Knuckle=Foot*.67+RootCap*.33;
            P.Beam(Foot,Knuckle,.034,Colour);
            for(int Dir:{-1,1})P.Beam(Knuckle,RootCap+Vt*(Dir*.029),.019,Colour);
            P.Beam(Foot+Axis*.019,Knuckle+Axis*.019,.009,Gold);
            Lathe(P,U*(R-.055),Axis,6).Solid(Half-.012,Half+.005,.009,Brass);
            Lathe(P,U*.079,Axis,6).Solid(.061,.082,.008,Oxide);
        }
        // Raised lugs stagger inward so neither the hub nor the track grows.
        for(int J=0;J<34;++J)
        {
            const double Phase=J*UE_TWO_PI/34.;
            const Z U(FMath::Cos(Phase),0.,FMath::Sin(Phase));
            const Z T=Z::CrossProduct(Axis,U);
            P.Prism(U*(R-.008)+Axis*Half,U*.009,T*.009,Axis*.003,Tyre,1,0.);
        }
        if(W<2)
        {
            // Opposite drive pins are quartered so only one reaches dead centre.
            const Z PinAt=W?Z(0.,0.,-Pin):Z(Pin,0.,0.);
            P.Beam(Axis*.076,PinAt+Axis*.076,.047,Colour);
            Lathe(P,PinAt,Axis,18).Solid(.060,ArmY-Track(W)+.031,.019,Steel);
        }
    }
    static void BigEnd(FPen& P,int S)
    {
        const Z N(0.,double(S),0.);
        for(double X:{0.,Link})
        {
            Lathe Cap(P,Z(X,0.,0.),N,20);
            Cap.Turn(-.018,.026,-.018,.044,Rail);
            Cap.Turn(-.018,.044,.018,.044,Brass);
            Cap.Turn(.018,.044,.023,.035,Gold);
            Cap.Turn(.023,.035,.023,.026,Rail);
            Cap.Turn(.023,.026,-.018,.026,Steel);
            Lathe(P,Z(X,0.,0.),N,6).Solid(-.020,.032,.026,Steel);
        }
        P.Box(Link*.5,0,0,Link-.062,.026,.043,Steel,1);
        P.Box(Link*.5,S*.014,0,Link-.121,.003,.018,Rail,1);
        for(int D:{-1,1})P.Box(Link*.5,0,D*.021,Link-.101,.034,.006,Brass,1);
    }
    static void Slide(FPen& P)
    {
        // Remains inside the gland even at the rear dead centre of the crank.
        Lathe(P,Z::ZeroVector,Z::ForwardVector,16).Solid(0.,.579,.021,Steel);
        P.Box(.047,0,0,.067,.057,.067,Oxide,1);
    }
    static void Lantern(FPen& P)
    {
        Lathe Outer(P,Z::ZeroVector,Z::ForwardVector,32);
        Outer.Solid(-.109,.053,.098,Rail);
        Outer.Turn(.053,.098,.059,.111,Brass);
        Outer.Turn(.059,.111,.086,.111,Gold);
        Outer.Turn(.086,.111,.086,.088,Brass);
        Outer.Turn(.086,.088,.101,.061,Glass,.50);
        Outer.Turn(.101,.061,.108,0.,Glass,.78);
        for(int I:{-1,1})P.Box(.109,0.,I*.04,.005,.166,.008,Rail,1);
        P.Box(.111,0.,0.,.006,.218,.009,Rail,1);
        P.Box(0.,0.,-.14,.049,.058,.109,Brass,1);
    }
    static void Flyball(FPen& P)
    {
        Lathe Pillar(P,Z::ZeroVector,Z::UpVector,14);
        Pillar.Solid(0.,.233,.015,Brass);
        Pillar.Solid(.196,.217,.028,Steel);
        for(int S:{-1,1})
        {
            const Z O(S*.111,0.,.089);
            Tube(P,{0.,0.,.209},O,.009,Gold);
            Tube(P,{0.,0.,.031},O,.008,Steel);
            Lathe Mass(P,O,Z::UpVector,18);
            Mass.Turn(-.043,.004,-.025,.036,Brass);
            Mass.Turn(-.025,.036,.0,.043,Gold);
            Mass.Turn(0.,.043,.025,.036,Brass);
            Mass.Turn(.025,.036,.043,.004,Brass);
            Mass.Solid(-.005,.005,.044,Rail);
        }
    }
    static void Boiler(FPen& P,uint32 Colour)
    {
        const Z O(-1.496,0.,.59);
        Lathe Drum(P,O,Z::UpVector,44);
        Drum.Solid(.06,.81,.204,Copper);
        Drum.Solid(.014,.128,.229,Rail);
        Drum.Turn(.81,.204,.856,.183,Copper);
        Drum.Turn(.856,.183,.895,.132,Copper);
        Drum.Turn(.895,.132,.907,.076,Brass);
        Drum.Solid(.898,.970,.079,Colour);
        Drum.Solid(.950,.975,.083,Gold);
        for(double Level:{.14,.38,.665,.80})
        {
            Drum.Solid(Level-.022,Level+.022,.212,Brass);
            for(int I=0;I<14;++I)
            {
                const double A=UE_PI*(.5+I/13.);
                const Z N(FMath::Cos(A),FMath::Sin(A),0.);
                Lathe(P,O+Z(0.,0.,Level),N,6).Solid(.211,.219,.009,Rail);
            }
        }
        for(int S:{-1,1})
        {
            const Z Column=O+Z(-.014,S*.368,.0);
            Lathe Reservoir(P,Column,Z::UpVector,28);
            Reservoir.Solid(.093,.503,.096,Colour);
            Reservoir.Solid(.073,.124,.109,Brass);
            Reservoir.Solid(.479,.521,.109,Brass);
            Reservoir.Turn(.521,.109,.561,.072,Copper);
            Reservoir.Solid(.547,.583,.070,Rail);
            // Return plumbing: small-radius elbows between valve chests.
            Tube(P,Column+Z(0,0,.583),Column+Z(0,0,.684),.025,Copper);
            const Z ElbowCentre=Column+Z(0,-S*.072,.684);
            Elbow(P,ElbowCentre,{0,S*.072,0},{0,0,.072},.025,Copper);
            Tube(P,ElbowCentre+Z(0,0,.072),O+Z(-.014,S*.188,.756),.025,Copper);
            Lathe(P,Column+Z(0.,0.,.756),{0.,double(S),0.},8).Solid(-.148,-.118,.036,Gold);
            // Inset water-level sight behind four ladder rungs.
            const Z Sight=Column+Z(-.1,0,.154);
            Lathe(P,Sight,Z::UpVector,16).Solid(0,.286,.017,0x8ACEC0,.36);
            for(int I=0;I<4;++I)P.Box(Sight.X-.014,Sight.Y,Sight.Z+I*.09,.007,.053,.006,Gold,1);
            Tube(P,{-.85,S*.52,.48},Column+Z(0,0,.083),.039,Rail);
            Tube(P,O+Z(-.013,S*.16,.24),Column+Z(0,0,.24),.033,Steel);
        }
        // Bourdon dial with raised ticks and a crimson pointer.
        const Z Dial=O+Z(-.193,0.,.537);
        Lathe Gauge(P,Dial,-Z::ForwardVector,36);
        Gauge.Solid(0.,.045,.106,Brass);
        Gauge.Solid(.043,.051,.095,0xE9D6AA,.16);
        for(int I=-6;I<=6;++I)
        {
            const double A=I*.363;
            const Z D(0.,FMath::Sin(A),FMath::Cos(A));
            P.Beam(Dial+Z(-.053,0,0)+D*(I%2==0?.061:.069),Dial+Z(-.053,0,0)+D*.083,.005,Rail);
        }
        P.Beam(Dial+Z(-.059,0.,0.),Dial+Z(-.059,.036,.054),.008,Seal);
        Gauge.Solid(.051,.065,.013,Rail);
        const Z Grate=O+Z(-.203,0,.251);
        Lathe(P,Grate,-Z::ForwardVector,24).Solid(-.025,.016,.09,Charcoal);
        for(int I=-2;I<=2;++I)
            P.Box(Grate.X-.017,I*.024,Grate.Z,.006,.009,.139,Oxide,1,.09);
    }
    static void RunningGear(FPen& P,uint32 Colour)
    {
        // Boxed backbone with a stripped brass edge and two posts at each
        // elliptical road spring. The axle beam clears the rotating wheels.
        for(int S:{-1,1})
        {
            for(double X:{Tail,Nose})
            {
                const double H=X==Tail?RearR:FrontR;
                for(int Leaf=0;Leaf<4;++Leaf)
                {
                    const double L=.417-.061*Leaf;
                    const auto At=[&](int K)
                    {
                        const double U=L*K*.25;
                        return Z(X+U,S*.454,H+.063+.62*U*U-.017*Leaf);
                    };
                    for(int K=-4;K<4;++K)
                    {
                        const Z A=At(K),B=At(K+1);
                        const Z Vertical=Z::CrossProduct((B-A).GetSafeNormal(),Z::RightVector);
                        P.Prism((A+B)*.5,(B-A)*.507,Z::RightVector*.035,Vertical*.007,Leaf%2?Rail:Steel,1,0.);
                    }
                }
                for(int D:{-1,1})
                {
                    P.Box(X+D*.409,S*.453,H+.164,.041,.088,.124,Colour,1);
                    Lathe(P,{X+D*.409,S*.453,H+.171},{0.,double(S),0.},8).Solid(.045,.09,.022,Brass);
                    P.Box(X+D*.056,S*.454,H+.038,.019,.095,.13,Brass,1);
                }
            }
            // Two tread plates and a side cylinder per running board.
            for(int Step=0;Step<2;++Step)
            {
                const double H=.525+.136*Step,Y=(.846-.102*Step)*S;
                P.Box(.066,Y,H,1.296,.174,.048,Rail,1);
                for(int I=-2;I<=2;++I)
                    P.Box(.066,Y+I*.028,H+.027,1.29,.018,.009,Step?Copper:Steel,1);
                P.Box(.066,Y+.087*S,H,1.296,.006,.029,Gold,1);
                for(double X:{-.47,.604})P.Beam({X,S*.523,H-.07},{X,Y,H-.04},.039,Rail);
            }
            const Z Cylinder(-.037,S*ArmY,RearR);
            Lathe Pump(P,Cylinder,Z::ForwardVector,20);
            Pump.Solid(0.,.523,.061,Colour);
            for(double C:{0.,.05,.457,.508})Pump.Solid(C,C+.022,.068,Brass);
            for(double C:{.122,.181,.24,.299,.358})Pump.Solid(C,C+.012,.063,Copper);
            Pump.Solid(.524,.552,.035,Steel);
            for(double X:{.044,.421})P.Box(X,S*.865,.456,.049,.046,.086,Rail,1);
            P.Beam({.3,S*.503,.576},{.498,S*ArmY,RearR},.043,Copper);
            // Swept forged guards over the driving tyres.
            const Z Axis(0.,double(S),0.);
            auto Arch=[&](int I,double R){const double A=.132+I*(UE_PI-.264)/26.;return Z(Tail+R*FMath::Cos(A),S*.754,RearR+R*FMath::Sin(A));};
            for(int I=0;I<26;++I)
            {
                const Z A=Arch(I,.432),B=Arch(I+1,.432);
                const Z U=Z::CrossProduct((B-A).GetSafeNormal(),Z::RightVector);
                P.Prism((A+B)*.5,(B-A)*.525,Z::RightVector*.103,U*.012,Colour,1,0.);
                Tube(P,A+Axis*.102,B+Axis*.102,.013,Brass,8);
            }
            for(int I:{4,22})P.Beam(Arch(I,.434)-Axis*.094,{Tail+(I==4?.263:-.263),S*.515,.577},.032,Steel);
        }
        Tube(P,{Nose,-.651,FrontR},{Nose,.651,FrontR},.047,Steel,18);
        Tube(P,{Tail,-.69,RearR},{Tail,.69,RearR},.062,Rail,18);
        Lathe(P,{Tail,0.,RearR},Z::RightVector,20).Solid(-.115,.115,.113,Colour);
    }
    // Open window apertures in the original cab. The cast sill runs from
    // 1.46 m to 1.53 m above the road and the clerestory starts at 2.16 m.
    static void Saloon(FPen& P)
    {
        // Ribbed damask squabs, walnut caps and brass nail heads.
        for(int End:{-1,1})
        {
            const double X=End<0?-.84:.252,Y=End<0?0.:-.256;
            const int Panels=End<0?9:5;
            const double Width=.113*Panels;
            P.Box(X,Y,1.594,.071,Width,.283,0x552E27,4);
            P.Box(X+.186,Y,1.475,.423,Width,.047,0x78392D,8);
            for(int I=0;I<Panels;++I)
            {
                const double Lane=Y+.113*(I-(Panels-1)*.5);
                P.Box(X+.049,Lane,1.59,.044,.109,.231,0x904339,8);
                Lathe(P,{X+.072,Lane,1.655},Z::ForwardVector,8).Solid(-.005,.005,.011,Brass);
            }
            Lathe(P,{X,Y,1.736},Z::RightVector,12).Solid(-Width*.5-.013,Width*.5+.013,.024,Brass);
            for(int S:{-1,1})
            {
                const double Edge=Y+S*(Width*.5+.016);
                P.Box(X+.16,Edge,1.57,.326,.037,.046,Oxide,4);
                Tube(P,{X+.309,Edge,1.46},{X+.309,Edge,1.584},.013,Brass);
            }
        }
        // Brass luggage rails carry leather loops within reach of the aisle.
        for(int S:{-1,1})
        {
            const double Y=S*.423;
            Tube(P,{-.786,Y,2.059},{.905,Y,2.059},.015,Brass);
            for(double X:{-.75,.869})
                Lathe(P,{X,Y,2.052},Z::UpVector,10).Solid(0.,.12,.014,Gold);
            for(double X:{-.397,.049,.539})
            {
                Lathe(P,{X,Y,2.059},Z::ForwardVector,10).Solid(-.016,.016,.021,Rail);
                for(int D:{-1,1})
                    P.Beam({X,Y,2.059},{X+D*.061,Y,1.909},.016,Oxide,4);
                Tube(P,{X-.068,Y,1.909},{X+.068,Y,1.909},.013,Gold);
            }
        }
        // Column and fare meter are independent of the rotating wheel.
        Tube(P,{.96,-.256,1.442},{.811,-.256,1.638},.026,Brass,14);
        P.Box(.948,.281,1.511,.119,.257,.129,Rail,1);
        P.Box(.883,.281,1.524,.014,.226,.079,Gold,1);
        for(int I=-2;I<=2;++I)
            P.Box(.871,.281+I*.042,1.524,.012,.032,.057,Charcoal,1);
        for(int S:{-1,1})Tube(P,{.953,.281+S*.098,1.569},{.953,.281+S*.098,1.633},.011,Brass);
        Lathe(P,{.953,.281,1.633},Z::RightVector,12).Solid(-.119,.119,.022,Brass);
    }
    static void SteeringWheel(FPen& P)
    {
        Lathe Wheel(P,Z::ZeroVector,Z::UpVector,32);
        Wheel.Turn(-.012,.169,-.012,.182,Oxide);
        Wheel.Turn(-.012,.182,0.,.186,Brass);
        Wheel.Turn(0.,.186,.012,.182,Oxide);
        Wheel.Turn(.012,.182,.012,.169,Oxide);
        Wheel.Turn(.012,.169,-.012,.169,Brass);
        Lathe(P,Z::ZeroVector,Z::UpVector,16).Solid(-.03,.024,.039,Gold);
        for(int I=0;I<3;++I)
        {
            const double A=I*UE_TWO_PI/3.;
            P.Beam(Z::ZeroVector,Z(.173*FMath::Cos(A),.173*FMath::Sin(A),0.),.019,Steel);
        }
    }
    static void Frame(FPen& P,uint32 Colour)
    {
        for(int S:{-1,1})
        {
            P.Box(0.,S*.503,.576,3.55,.084,.149,Rail,1);
            P.Box(.04,S*.551,.547,3.42,.013,.027,Brass,1);
            // Rear tail lamp and framed reflector.
            const Z Lamp(-1.563,S*.566,.843);
            P.Beam(Lamp,{-.989,S*.507,.608},.043,Rail);
            Lathe TailGlass(P,Lamp,-Z::ForwardVector,24);
            TailGlass.Solid(-.075,.05,.074,Colour);
            TailGlass.Solid(.052,.067,.077,Brass);
            TailGlass.Turn(.067,.067,.098,.04,0xF93713,.88);
            TailGlass.Turn(.098,.04,.11,0.,0xFF4518,.94);
            // Sidelights pivot with steering through a vertical post.
            P.Beam({1.59,S*.555,.759},{1.517,S*.52,.569},.044,Rail);
            Lathe(P,{1.59,S*.555,.693},Z::UpVector,16).Solid(0.,.059,.043,Brass);
        }
        for(double X:{-.984,.221,1.12})P.Box(X,0.,.592,.088,1.36,.092,Rail,1);
        P.Box(.069,0.,.71,2.786,1.399,.152,Colour,1);
        P.Box(.069,0.,.784,2.801,1.409,.024,Gold,1);
        P.Box(.069,0.,.805,2.746,1.382,.027,Rail,1);
        for(double X:{-1.79,1.79})
        {
            for(int S:{-1,1})P.Box(X*.92,S*.446,.529,.364,.093,.135,Rail,1);
            Lathe(P,{X,0.,.503},Z::RightVector,20).Solid(-.749,.749,.064,Rail);
            for(double Y:{-.723,-.463,.463,.723})
                Lathe(P,{X,0.,.503},Z::RightVector,14).Solid(Y-.032,Y+.032,.068,Brass);
        }
        // Forward radiator chest, cooling fins and enamel header.
        P.Box(1.55,0.,.82,.267,.677,.537,Colour,1);
        P.Box(1.682,0.,.826,.022,.62,.434,Charcoal,1);
        for(int I=-8;I<=8;++I)P.Box(1.705,I*.034,.826,.029,.011,.412,Steel,1);
        for(double H:{.596,1.055})P.Box(1.696,0,H,.041,.663,.026,Brass,1);
        P.Box(1.69,0.,1.087,.063,.65,.036,Gold,1);
        Lathe(P,{1.579,0.,1.08},Z::UpVector,20).Solid(0.,.044,.054,Brass);
        for(int S:{-1,1})Tube(P,{1.68,S*.328,.599},{1.68,S*.328,1.084},.016,Brass);
        Boiler(P,Colour);
        Saloon(P);
    }
    void Clear()
    {
        for(auto& Lamp:Lamps)if(Lamp){Lamp->DestroyComponent();Lamp=nullptr;}
        for(auto& Disc:Rims)Disc.Retire();
        for(auto& Bar:Rods)Bar.Retire();
        for(auto& SlideBlock:Pistons)SlideBlock.Retire();
        for(auto& Lamp:Headlights)Lamp.Retire();
        Fan.Retire();Helm.Retire();
        if(Cabin){Cabin->DestroyComponent();Cabin=nullptr;}
        Platform.Retire();AxleBed.Retire();
        if(Root)Root->DestroyComponent();
        *this=FCopperCoach();
    }
    bool Build(ATidePawn* Pawn,int Kind)
    {
        if(Root && Model==Kind)return true;
        if(Root)Clear();
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Workshop/Copper/SM_Cu_Coach.SM_Cu_Coach"));
        if(!Mesh)return false;
        Root=NewObject<USceneComponent>(Pawn);
        Root->SetMobility(EComponentMobility::Movable);
        Root->SetupAttachment(Pawn->GetRootComponent());
        Root->RegisterComponent();
        Model=Kind;
        const uint32 Colour=Paints[Kind%6];
        auto Bake=[&](FBrick& Unit,USceneComponent* Parent,auto Make)
        {
            Unit.LOD=2;
            FPen Pen(Unit);Make(Pen);Pen.Finish(Pawn,V::ZeroVector);
            Unit.Mesh->AttachToComponent(Parent,FAttachmentTransformRules::SnapToTargetIncludingScale);
            Triangles+=Unit.Count;
        };
        Bake(AxleBed,Root,[&](FPen& P){RunningGear(P,Colour);});
        Bake(Platform,Root,[&](FPen& P){Frame(P,Colour);});
        Cabin=NewObject<UStaticMeshComponent>(Pawn);
        Cabin->SetMobility(EComponentMobility::Movable);
        Cabin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Cabin->SetCanEverAffectNavigation(false);
        Cabin->SetupAttachment(Platform.Mesh);
        Cabin->SetStaticMesh(Mesh);
        // Imported native body has a centred floor pivot and looks down -X.
        Cabin->SetRelativeLocationAndRotation(Z(7.,0.,81.65),FRotator(0.,180.,0.));
        Cabin->SetCastShadow(true);
        Cabin->RegisterComponent();
        Cabin->PrestreamTextures(12.f,false);
        TextureTime=6.;
        Bake(Fan,Platform.Mesh,[](FPen& P){Flyball(P);});
        Bake(Helm,Platform.Mesh,[](FPen& P){SteeringWheel(P);});
        for(int W=0;W<4;++W)
        {
            Bake(Rims[W],Root,[&](FPen& P){Hub(P,W,Colour);});
            if(W<2)
            {
                Bake(Rods[W],Root,[&](FPen& P){BigEnd(P,Side(W));});
                Bake(Pistons[W],Root,[](FPen& P){Slide(P);});
                Bake(Headlights[W],Platform.Mesh,[](FPen& P){Lantern(P);});
            }
            auto* L=NewObject<UPointLightComponent>(Pawn);
            L->SetMobility(EComponentMobility::Movable);
            L->SetupAttachment(W<2?Platform.Mesh:Headlights[W-2].Mesh);
            L->SetRelativeLocation(W<2?Z(-177.,Side(W)*56.6,84.3):Z(23.,0.,0.));
            L->SetLightColor(W<2?FLinearColor(1.f,.074f,.011f):FLinearColor(1.f,.761f,.379f));
            L->SetIntensityUnits(ELightUnits::Candelas);
            L->SetIntensity(W<2?.28f:2.1f);
            L->SetSpecularScale(.18f);
            L->SetCastShadows(false);
            L->SetSourceRadius(W<2?7.f:11.f);
            L->SetAttenuationRadius(W<2?93.f:372.f);
            L->SetVolumetricScatteringIntensity(.14f);
            L->RegisterComponent();Lamps[W]=L;
        }
        UE_LOG(LogTemp,Display,TEXT("VEY coach built model=%d frame=%d cabin=%d"),Model,Triangles,Mesh->GetNumTriangles(0));
        return true;
    }
    void Roll(double Distance,double YawDelta)
    {
        const double Turn=FMath::DegreesToRadians(YawDelta);
        for(int W=0;W<4;++W)
        {
            double D=Distance-Side(W)*Track(W)*Turn;
            if(W>=2)D=FMath::Sign(D)*FMath::Sqrt(D*D+Turn*Turn*Base*Base);
            Angle[W]=FMath::Fmod(Angle[W]+D/Radius(W),UE_TWO_PI);
        }
        Travel+=Distance;
    }
    void Settle(double Dt,double Wheel,double Velocity,bool Stopping)
    {
        const double Accel=FMath::Clamp((Velocity-Speed)/FMath::Max(.00001,Dt),-19.,19.);
        Speed=Velocity;BrakeOn=Stopping;
        const double TurnRadius=FMath::Max(1./FMath::DegreesToRadians(21.),FMath::Abs(Speed)/FMath::DegreesToRadians(87.));
        Steer=FMath::FInterpTo(Steer,Wheel/TurnRadius,Dt,9.);
        Pitch=FMath::FInterpTo(Pitch,Accel*.045,Dt,7.);
        Bank=FMath::FInterpTo(Bank,-Steer*Speed*Speed*.066,Dt,7.);
        Bend=FMath::FInterpTo(Bend,FMath::Min(.009,FMath::Abs(Accel)*.00057),Dt,6.);
        Lift=.008*FMath::Sin(Travel*2.61)*FMath::Min(1.,FMath::Abs(Speed)*.21);
        Governor=FMath::Fmod(Governor+Dt*(2.11+FMath::Abs(Speed)*1.55),UE_TWO_PI);
        TextureTime-=Dt;
        if(Cabin && TextureTime<=0.){Cabin->PrestreamTextures(12.f,false);TextureTime=6.;}
    }
    void Pose(V At,V Offset,double Yaw)
    {
        if(!Root)return;
        const V X=V(1,0).GetRotated(Yaw),Y=Left(X);
        const double Long=FMath::RadiansToDegrees(FMath::Atan((Height(At+X*Nose)-Height(At+X*Tail))/Base));
        const double Across=FMath::RadiansToDegrees(FMath::Atan((Height(At+Y*.74)-Height(At-Y*.74))/1.48));
        Root->SetRelativeLocationAndRotation(Anchor+Z(At-Offset,Height(At)+.013)*100.,FRotator(Long,Yaw,-Across));
        Platform.Mesh->SetRelativeLocationAndRotation(Z(0,0,100.*(Lift-Bend)+MountLift),MountTilt*FRotator(Pitch,0.,Bank).Quaternion());
        Fan.Mesh->SetRelativeLocationAndRotation(Z(-149.6,0.,156.),FQuat(Z::UpVector,Governor));
        const FQuat Tilt(Z::RightVector,-.65);
        Helm.Mesh->SetRelativeLocationAndRotation(Z(81.1,-25.6,163.8),Tilt*FQuat(Z::UpVector,-9.*Steer));
        for(int W=0;W<4;++W)
        {
            const int S=Side(W);
            const double Turn=W<2?0.:FMath::Atan2(Base*Steer,1.-S*Track(W)*Steer);
            const FQuat Q=FQuat(Z::UpVector,Turn)*FQuat(Z::RightVector,Angle[W]);
            Rims[W].Mesh->SetRelativeLocationAndRotation(Z(W<2?Tail:Nose,S*Track(W),Radius(W))*100.,Q);
            if(W>=2)
            {
                Headlights[W-2].Mesh->SetRelativeLocationAndRotation(Z(159.,S*55.5,90.8),FQuat(Z::UpVector,Turn*.7));
                continue;
            }
            // Keep the far endpoint on the level of the piston guide. Solving
            // the hypotenuse avoids stretch even when the two rear tyres travel
            // different distances through a corner.
            // UE serialises scene rotations through pitch/yaw/roll. Very near
            // +/-90 degrees the round trip may quantise pitch. Drive the link
            // from the actual pin after that conversion, in chassis space.
            const Z Hub=W?Z(0.,0.,-Pin):Z(Pin,0.,0.);
            const Z End=Rims[W].Mesh->GetRelativeTransform().TransformPosition(
                (Hub+Z(0.,S*(ArmY-Track(W)),0.))*100.)*.01;
            const double Drop=RearR-End.Z;
            const double Reach=FMath::Sqrt(Link*Link-Drop*Drop);
            Rods[W].Mesh->SetRelativeLocationAndRotation(End*100.,FQuat(Z::RightVector,-FMath::Atan2(Drop,Reach)));
            Pistons[W].Mesh->SetRelativeLocation((End+Z(Reach,0.,Drop))*100.);
            Lamps[W]->SetIntensity(BrakeOn?2.3f:.28f);
        }
    }
};

