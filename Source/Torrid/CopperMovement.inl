void FCopperFixture::Mount(ATidePawn* Pawn,UProceduralMeshComponent* Parent)
{
    Body=NewObject<UStaticMeshComponent>(Pawn);
    Body->SetMobility(EComponentMobility::Movable);
    Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Body->SetCanEverAffectNavigation(false);
    Body->SetupAttachment(Parent);
    Body->SetRelativeTransform(Local);
    Body->SetStaticMesh(Asset);
    Body->RegisterComponent();
    const double Span=(Asset->GetBounds().BoxExtent*Local.GetScale3D()).GetMax()*2.;
    Fill=NewObject<UPointLightComponent>(Pawn);
    Fill->SetupAttachment(Body);
    Fill->SetRelativeLocation(Asset->GetBounds().Origin+Z(-.99,.44,.43)*Span/Local.GetScale3D());
    Fill->SetCastShadows(false);
    Fill->SetIntensityUnits(ELightUnits::Candelas);
    Fill->SetIntensity((Code==TEXT("Registry")?5.1:2.55)*Span*Span/10000.);
    Fill->SetLightColor(FLinearColor(.90,.95,1.));
    Fill->SetAttenuationRadius(2.25*Span);
    Fill->SetSourceRadius(.41*Span);
    Fill->RegisterComponent();
    auto Make=[&](auto Geometry)
    {
        FBrick Unit;Unit.LOD=1;
        FPen P(Unit);
        Geometry(P);
        P.Finish(Pawn,V::ZeroVector);
        Detail+=Unit.Count;
        Unit.Mesh->AttachToComponent(Body,FAttachmentTransformRules::SnapToTargetIncludingScale);
        return Unit.Mesh;
    };
    using Lathe=FServiceChassis::FLathe;
    if(Code==TEXT("Font"))
    {
        // Three-lobed stopcock. The stream runs from the measured spout to the collecting bowl.
        Motion=Make([](FPen& P){
            Lathe(P,Z::ZeroVector,Z::UpVector,16).Solid(-.037,.013,.017,0x8F4A26);
            for(int I=0;I<3;++I)
            {
                const Z D=Z::ForwardVector.RotateAngleAxis(I*120.,Z::UpVector);
                FServiceChassis::Pipe(P,Z::ZeroVector,D*.055,.006,0xDEAE62);
                Lathe(P,D*.052,Z::UpVector,10).Solid(-.012,.012,.011,0xF0BD6F);
            }
        });
        Flow=Make([](FPen& P){
            Lathe(P,Z::ZeroVector,Z::UpVector,10).Solid(-.172,0.,.006,0x9CCEDD,.55);
            Lathe(P,Z(0,-.003,0),Z::UpVector,6).Solid(-.17,0.,.004,0xDDF9F5,.86);
        });
        Flow->SetCastShadow(false);
    }
    else if(Code==TEXT("Registry"))
    {
        // Sliding brass till with walnut partitions, individual stacks of change and a pull.
        Motion=Make([](FPen& P){
            P.Box(.085,0.,.004,.18,.382,.008,0x211816,4);
            for(int J=-3;J<=3;J++)P.Box(.085,.062*J,.022,.166,.006,.04,0x743D26,4);
            P.Box(0,0,.032,.013,.389,.068,0x5A2C1A,4);
            for(int J:{-1,1})P.Box(-.007,0,.032+J*.028,.004,.383,.004,0xC68E48,1);
            P.Box(-.014,0,.034,.023,.069,.018,0xE5BA72,1);
            for(int J=0;J<6;++J)for(int K=0;K<3;++K)
                Lathe(P,Z(.035+K*.042,(J-2.5)*.062,0),Z::UpVector,10).Solid(.008,.012+.005*((J*7+K)%6),.018,J%2?0xCE9945:0xABA99A);
        });
    }
    else
    {
        // Rear impeller behind the slots of the pierced casting.
        Motion=Make([](FPen& P){
            for(int J=0;J<9;++J)
            {
                P.Basis(V::ZeroVector,V(1.,0.));
                auto Ray=[](double A){return Z(0,FMath::Cos(A),FMath::Sin(A));};
                double T=J*UE_TWO_PI/9.;
                Z A=Ray(T)*.082,B=Ray(T+.17)*.39,C=Ray(T+.48)*.379,D=Ray(T+.26)*.082;
                P.Quad(A,B,C,D,0xA67541,1);P.Quad(A,D,C,B,0xA67541,1);
            }
        });
    }
    Tick(0.,false);
    UE_LOG(LogTemp,Display,TEXT("VEY Copper mounted %s body=%d detail=%d"),*Code,Asset->GetNumTriangles(0),Detail);
}
void FCopperFixture::Tick(double Dt,bool Close)
{
    Age+=Dt;Cycle+=Dt;Refresh-=Dt;
    if(!Body || !Motion)return;
    if(Refresh<=0. && Close){Body->PrestreamTextures(12.f,false);Refresh=6.;}
    const auto Ease=[](double X){X=FMath::Clamp(X,0.,1.);return X*X*(3.-2.*X);};
    const double Gate=Ease(Cycle*4.)*Ease((2.36-Cycle)*3.1);
    if(Flow)
    {
        Motion->SetRelativeLocationAndRotation(Z(-15.1,0,79.8),FRotator(0.,Gate*110.,0.));
        Flow->SetRelativeLocation(Z(-23.7,0.,64.8));
        const double R=Gate*(.89+.11*FMath::Sin(31.*Age));
        Flow->SetRelativeScale3D(Z(R,R,Ease((Cycle-.11)*6.)));
        Flow->SetVisibility(Gate>.06);
    }
    else if(Code==TEXT("Registry"))Motion->SetRelativeLocation(Z(-20.2-14.7*Gate,0.,1.));
    else Motion->SetRelativeLocationAndRotation(Z(4.68,0,45.),FRotator(0,0,FMath::Fmod(Age*112.,360.)));
}
