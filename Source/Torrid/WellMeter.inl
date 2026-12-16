// Nine Wells. Distances in metres. Only rigid transforms change after construction.
// A 26-tooth collector drives a 13-tooth crank with a 170 mm connecting rod.
struct FWellMeter
{
    using Mesh=UProceduralMeshComponent;
    Z Hub=Z::ZeroVector;
    double Base=0.,Time=0.,Age=10.,Level=0.,Throw=0.;
    int Lit=-1;
    TArray<Mesh*> Parts;
    Mesh *Wheel=nullptr,*Pinion=nullptr,*Arm=nullptr,*Rod=nullptr,*Slide=nullptr,*Water=nullptr;
    Mesh *FloatBar=nullptr,*Valve=nullptr;
    Mesh* Witness[9]={};
    static constexpr uint32 Brass=0xd79a51,Ink=0x152527,Patina=0xb96236;
    static constexpr double Radius=.032,Length=.17;
    static Z At(double A,double R,double Depth){return {R*FMath::Cos(A),-Depth,R*FMath::Sin(A)};}
    static FQuat Spin(double A){return FQuat(Z(0,-1,0),A);}
    static void Gear(FPen& P,FRoomCraft& J,int N)
    {
        const bool Big=N==26;
        const double Pitch=.006*N,Pressure=25.*UE_PI/180.,BaseCircle=Pitch*FMath::Cos(Pressure);
        const double Root=Pitch-.015,Tip=Pitch+.011,Inside=Big?.109:.047;
        const double Inv=FMath::Tan(Pressure)-Pressure;
        TArray<V> Profile;
        for(int I=0;I<N;++I)for(int Sign:{-1,1})for(int S=0;S<=6;++S)
        {
            const int K=Sign<0?S:6-S;
            const double R=K?FMath::Lerp(BaseCircle,Tip,(K-1)/5.):Root;
            const double A=FMath::Acos(FMath::Min(1.,BaseCircle/R));
            const double Half=UE_PI/(2*N)+Inv-FMath::Tan(A)+A-.00065/Pitch;
            Profile.Emplace(I*UE_TWO_PI/N+Sign*Half,R);
        }
        // The open ring has two faces, a continuous tooth edge and a bore.
        for(int I=0;I<Profile.Num();++I)
        {
            const V L=Profile[I],R=Profile[(I+1)%Profile.Num()];
            auto Face=[&](V Q,double D,double W){return At(Q.X,W,D);};
            const Z A=Face(L,.278,L.Y),B=Face(R,.278,R.Y),C=Face(R,.278,Inside),D=Face(L,.278,Inside);
            const Z Back(0.,.020,0.);
            P.Quad(A,B,C,D,Big?Brass:Patina,1);
            P.Quad(D+Back,C+Back,B+Back,A+Back,0x6d4124,1);
            P.Quad(A+Back,B+Back,B,A,0x956038,1);
            P.Quad(D,C,C+Back,D,0x603720,1);
        }
        for(int I=0;I<(Big?6:4);++I)
        {
            const double A=I*UE_TWO_PI/(Big?6:4);
            P.Beam(At(A,.009,.268),At(A,Inside+.008,.268),Big?.017:.01,Big?Patina:Brass,1);
            if(Big)J.Turn(At(A,.126,.278),At(A,.126,.283),.005,.004,Ink,8,1);
        }
        const double R=Big?.064:.024;
        J.Turn({0,-.246,0},{0,-.285,0},R,R*.94,Patina,32,1);
        J.Turn({0,-.285,0},{0,-.293,0},R*.78,R*.73,Brass,32,1);
        if(!Big)
        {
            // Eccentric journal carried on one web.
            J.Turn({Radius,-.266,0},{Radius,-.309,0},.009,.009,Brass,16,1);
            J.Turn({0,-.293,0},{0,-.298,0},.012,.011,Ink,8,1);
        }
    }
    void Mount(ATidePawn* Pawn,FBrick& RoomMesh,const TPair<Z,double>& Site)
    {
        Hub=Site.Key;Base=Site.Value;
        auto Part=[&](auto Draw)
        {
            FBrick Local;FPen Pen(Local);FRoomCraft J{Pen};
            Draw(Pen,J);
            Mesh* Piece=NewObject<Mesh>(Pawn);
            Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Piece->SetCanEverAffectNavigation(false);
            Piece->SetupAttachment(RoomMesh.Mesh);
            Piece->SetRelativeLocation(Hub*100.);
            int Section=0;
            for(int K=0;K<UE_ARRAY_COUNT(Pen.B);++K)
            {
                const auto& G=Pen.B[K];
                if(!G.Points.Num())continue;
                RoomMesh.Count+=G.Indices.Num()/3;
                Piece->SetMaterial(Section,Pawn->BoroughMaterials[K]);
                Piece->CreateMeshSection(Section++,G.Points,G.Indices,G.Normals,G.UV,G.Surface,G.Light,{},G.Colors,G.Tangents,false);
            }
            Piece->RegisterComponent();Parts.Add(Piece);
            return Piece;
        };
        Wheel=Part([](FPen& P,FRoomCraft& J){Gear(P,J,26);});
        Pinion=Part([](FPen& P,FRoomCraft& J){Gear(P,J,13);});
        Pinion->SetRelativeLocation((Hub+Z(.234,0.,0.))*100.);
        Arm=Part([](FPen& P,FRoomCraft& J)
        {
            P.Beam({-.204,-.353,0},{.622,-.353,0},.041,0xf0b561,1);
            P.Beam({.121,-.375,0},{.589,-.375,0},.010,Ink,1);
            J.Turn({-.196,-.354,0},{-.196,-.377,0},.054,.051,Patina,28,1);
            J.Turn({-.196,-.377,0},{-.196,-.382,0},.045,.04,Brass,24,1);
            J.Turn({-.196,-.382,0},{-.196,-.385,0},.023,.022,Ink,20,1);
            J.Turn({0,-.291,0},{0,-.338,0},.048,.048,Patina,28,1);
            J.Turn({0,-.336,0},{0,-.379,0},.083,.071,Brass,32,1);
            J.Turn({0,-.379,0},{0,-.389,0},.056,.047,0x733820,10,1);
            J.Turn({0,-.389,0},{0,-.395,0},.031,.023,Brass,20,1);
            P.Beam({-.021,-.395,0},{.021,-.395,0},.005,Ink,1);
        });
        Rod=Part([](FPen& P,FRoomCraft& J)
        {
            P.Beam({0,0,0},{0,0,-Length},.014,Brass,1);
            for(double End:{0.,-Length})
            {
                J.Turn({0,.008,End},{0,-.008,End},.016,.015,Patina,20,1);
                J.Turn({0,-.008,End},{0,-.014,End},.009,.007,Brass,12,1);
            }
        });
        Slide=Part([](FPen& P,FRoomCraft&){P.Box(0,0,0,.046,.013,.034,Patina,1);});
        Water=Part([](FPen& P,FRoomCraft&)
        {
            for(double Side:{-.876,.876})P.Box(Side,0,.68,.104,.025,1.36,0x2baf9e,2,.82);
        });
        Water->SetRelativeLocation((Hub+Z(0,-.302,.501-Hub.Z))*100.);
        FloatBar=Part([](FPen& P,FRoomCraft&)
        {
            for(double X:{-.876,.876})
            {
                P.Box(X,0.,0.,.102,.008,.032,Brass,1);
                P.Box(X,-.005,.002,.077,.006,.011,Ink,1);
            }
        });
        Valve=Part([](FPen& P,FRoomCraft& J)
        {
            constexpr uint32 Red=0xad3720;
            for(int I=0;I<40;++I)
            {
                const Z From=At(UE_TWO_PI*I/40.,.138,0.),To=At(UE_TWO_PI*(I+1)/40.,.138,0.);
                const Z Extra=(To-From).GetSafeNormal()*.0016;
                J.Turn(From-Extra,To+Extra,.014,.014,Red,12,1,0.,false);
                if(!(I%8))
                {
                    P.Beam(At(UE_TWO_PI*I/40.,.022,0.),From,.016,Brass,1);
                    J.Turn(From+Z(0,.014,0),From-Z(0,.016,0),.018,.018,Red,16,1);
                }
            }
            J.Turn({0,.022,0},{0,-.022,0},.042,.035,Red,24,1);
            J.Turn({0,-.022,0},{0,-.034,0},.018,.017,Brass,6,1);
            J.Turn({.138,0,0},{.138,-.058,0},.009,.009,Brass,12,1);
            J.Turn({.138,-.043,0},{.138,-.105,0},.014,.019,0xefd4a3,16,2);
            J.Turn({.138,-.105,0},{.138,-.113,0},.019,.012,Brass,16,1);
        });
        Valve->SetRelativeLocation((Hub+Z(0,-.373,1.085-Hub.Z))*100.);
        for(int I=0;I<9;++I)
        {
            Witness[I]=Part([I](FPen&,FRoomCraft& J)
            {
                const double A=I*UE_TWO_PI/9.;
                J.Turn(At(A,.375,.253),At(A,.375,.255),.021,.020,0x5abcbb,16,3,.43);
            });
        }
        Update(0.);
    }
    static double Step(double T)
    {
        if(T<=0.)return 0.;
        return 1.-FMath::Exp(-5.*T)*(FMath::Cos(7.5*T)+2.*FMath::Sin(7.5*T)/3.);
    }
    void Update(double Dt)
    {
        Time+=Dt;Age+=Dt;
        const double Bleed=FMath::Min(.255,Base-.083);
        Level=Base+.013*FMath::Sin(1.8*Time)+.005*FMath::Sin(3.6*Time)-Bleed*(Step(Age)-Step(Age-.9));
        const double A=UE_TWO_PI*Level,B=-2.*A;
        Wheel->SetRelativeRotation(Spin(A));Arm->SetRelativeRotation(Spin(A));
        Pinion->SetRelativeRotation(Spin(B));
        const double U=Radius*FMath::Cos(B),W=Radius*FMath::Sin(B);
        const double Drop=FMath::Sqrt(Length*Length-U*U);
        Throw=W-Drop;
        Rod->SetRelativeLocationAndRotation((Hub+Z(.234+U,-.306,W))*100.,Spin(-FMath::Atan2(U,Drop)));
        Slide->SetRelativeLocation((Hub+Z(.234,-.291,Throw))*100.);
        Water->SetRelativeScale3D(Z(1.,1.,Level));
        FloatBar->SetRelativeLocation((Hub+Z(0,-.318,.501+1.36*Level-Hub.Z))*100.);
        // Open before the gauge falls. The sprung valve seats as the line refills.
        const double Open=FMath::SmoothStep(0.,.18,Age)-FMath::SmoothStep(.86,1.11,Age);
        Valve->SetRelativeRotation(Spin(-2.35*Open));
        const int Lights=FMath::RoundToInt(Level*9.);
        if(Lit!=Lights)
        {
            for(int I=0;I<9;++I)Witness[I]->SetVisibility(I<Lights);
            Lit=Lights;
        }
    }
    void Clear(){for(auto* Piece:Parts)Piece->DestroyComponent();Parts.Reset();}
};
