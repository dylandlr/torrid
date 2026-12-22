void ABellMode::Station()
{
    UWorld* W=GetWorld();
    using namespace Yard;
    FString Key;
    bool Lab=FParse::Value(FCommandLine::Get(),TEXT("BKReview="),Key) && Key!=TEXT("Route") && Key!=TEXT("Film") && Key!=TEXT("Service") && Key!=TEXT("Pilot");
    auto Wall=[&](FVector P,FVector Size)
    {
        auto* C=Part<UBoxComponent>(W,P);
        C->SetBoxExtent(Size*.5);
        C->SetCollisionObjectType(ECC_WorldStatic);
        C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        C->SetCollisionResponseToAllChannels(ECR_Block);
        if(Size.Z>200)C->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
        C->SetHiddenInGame(true);
        C->RegisterComponent();
    };
    Wall(FVector(725,430,-20),FVector(2750,2650,40));
    for(float I:{-1.f,1.f})
    {
        Wall(FVector(725+I*1300,430,234),FVector(74,2770,548));
        Wall(FVector(725,430+I*1250,234),FVector(2740,74,548));
    }
    // Sky material and irradiance share one high dynamic range source.
    float Mult=.204f,Ambient=1.14f;
    if(Lab){FParse::Value(FCommandLine::Get(), TEXT("BKKey="),Mult); FParse::Value(FCommandLine::Get(),TEXT("BKFill="),Ambient);}
    auto* SkyMap=Asset<UTextureCube>(TEXT("T_Worklight"));
    if(SkyMap)
    {
        auto* Bounce=Part<USkyLightComponent>(W,{0,0,310});
        Bounce->SourceType=SLS_SpecifiedCubemap;
        Bounce->Cubemap=SkyMap;
        Bounce->bLowerHemisphereIsBlack=false;
        Bounce->SetIntensity(Lab?Ambient:.83f);
        Bounce->SetLightColor(Lab?FLinearColor(.83f,.93f,1):FLinearColor(.87f,.92f,1));
        Bounce->SetCastShadows(false);
        Bounce->RegisterComponent();
    }
    auto Sun=[&](FRotator Rot,FLinearColor Color,float Intensity,bool Shadows)
    {
        auto* Lamp=Part<UDirectionalLightComponent>(W,{0,0,548},Rot);
        Lamp->SetIntensity(Intensity);
        Lamp->SetLightColor(Color);
        Lamp->SetCastShadows(Shadows);
        Lamp->SetDynamicShadowDistanceMovableLight(3950);
        Lamp->SetDynamicShadowCascades(4);
        Lamp->SetLightSourceAngle(2.2f);
        Lamp->SetShadowBias(.45f);
        Lamp->RegisterComponent();
    };
    if(Lab)
    {
        auto Card=[W,Mult](FVector P,FVector Aim,FVector2D Size,FLinearColor C,float Power)
        {
            auto* L=Part<URectLightComponent>(W,P,(Aim-P).Rotation());
            L->SetIntensityUnits(ELightUnits::Candelas);
            L->SetIntensity(Power*Mult);
            L->SetLightColor(C);
            L->SetSourceWidth(Size.X);
            L->SetSourceHeight(Size.Y);
            L->SetAttenuationRadius(1600);
            L->SetCastShadows(true);
            L->RegisterComponent();
        };
        Card({264,220,356},{0,0,142},{172,221},{1,.83f,.68f},158);
        Card({168,-226,219},{0,0,124},{60,300},{.64f,.83f,1},78);
        Card({-178,-146,266},{0,0,165},{132,222},{1,.68f,.42f},167);
        Card({-155,165,186},{0,0,108},{91,230},{.49f,.77f,1},106);
        Card({222,0,58},{0,0,110},{160,32},{1,.94f,.77f},28);
        return;
    }
    Sun({-30,32,0},{1,.713f,.456f},5.3f,true);
    Sun({-22,-133,0},{.46f,.73f,1},1.24f,false);
    auto* Dome=Place(W,LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")),
                     {725,430,0},FVector(780),Asset<UMaterialInterface>(TEXT("M_CopperSky")));
    Dome->SetCastShadow(false);
    auto* Fog=Part<UExponentialHeightFogComponent>(W,FVector(0,0,230));
    Fog->SetFogDensity(.086f);
    Fog->SetFogHeightFalloff(.158f);
    Fog->SetStartDistance(830);
    Fog->SetFogInscatteringColor({.82f,.563f,.356f});
    Fog->RegisterComponent();
    auto* Deck=Asset<UStaticMesh>(TEXT("SM_Station"));
    if(Deck)
    {
        auto* Scenery=Place(W,Deck,FVector::ZeroVector);
        UE_LOG(LogTemp,Display,TEXT("BK06_YARD %s"),*Scenery->Bounds.Origin.ToString());
    }
    else UE_LOG(LogTemp,Error,TEXT("BK06_NO_STATION"));
}
void ABellPilot::Collect()
{
    using namespace Yard;
    if (bCompare)return;
    auto* Bell=Asset<UStaticMesh>(TEXT("SM_Junction"));
    auto* Signal=Asset<UMaterialInterface>(TEXT("M_Signal"));
    auto* Vapour=Asset<UMaterialInterface>(TEXT("M_Vapour"));
    auto* Face=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane"));
    if(!Bell || !Signal || !Vapour || !Face){UE_LOG(LogTemp,Error,TEXT("BK06_MISSING_FIXTURE"));return;}
    for(int i=0;i<3;i++)
    {
        auto* Socket=Place(GetWorld(),Bell,Sockets[i]);
        int Slot=Socket->GetMaterialIndex(TEXT("Signal"));
        if(Slot==INDEX_NONE)
        {
            UE_LOG(LogTemp,Error,TEXT("BK06_SLOT_INVALID"));return;
        }
        auto* LED=Socket->CreateDynamicMaterialInstance(Slot,Signal);
        Signals.Add(LED);
        Beacons.Add(Socket);
    }
    for(int i=0;i<34;i++)
    {
        auto* Drop=Place(GetWorld(),Face,FVector::ZeroVector,FVector::OneVector,Vapour);
        Drop->SetCastShadow(false);
        Drop->SetVisibility(false);
        Wisps.Add(Drop->CreateDynamicMaterialInstance(0,Vapour));
        Steam.Add(Drop);
    }
    bOperational=true;
}
