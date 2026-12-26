#include "Tide.h"
#include "TideWeld.h"
#include "Async/ParallelFor.h"
#include "ViewHands.h"
#include "ThirdPersonView.h"
#include "TideAudio.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureCube.h"
#if WITH_EDITOR
#include "StaticMeshCompiler.h"
#include "TextureCompiler.h"
#endif
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Compression.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/MemoryReader.h"

namespace Court
{
    template<class T>
    T* New(ATidePawn* Owner, FVector P=FVector::ZeroVector)
    {
        T* C=NewObject<T>(Owner);
        C->SetupAttachment(Owner->GetRootComponent());
        C->SetMobility(EComponentMobility::Movable);
        C->SetRelativeLocation(P);
        return C;
    }

    UPointLightComponent* Local(ATidePawn* A,FVector Position,FLinearColor Hue,float Power,float Reach)
    {
        auto* C=New<UPointLightComponent>(A,Position);
        C->SetLightColor(Hue);
        C->SetCastShadows(false);
        C->SetIntensity(Power);
        C->SetAttenuationRadius(Reach);
        C->SetSourceRadius(18);
        C->RegisterComponent();
        return C;
    }

    // The Dryhand's cloth, dyed and faded. Linear, over the slate blue it was painted in.
    const FLinearColor Dyes[]={{1.5f,1.6f,1.7f},{3.9f,2.2f,.7f},{3.9f,.95f,.7f},{.75f,.6f,.52f},{1.5f,2.3f,1.1f},{3.9f,3.3f,2.8f}};

    // One body in the packet, 22 walkers in the street. Weld the corners once and dress everyone in the result.
    void Dress(ATidePawn* A,const FString& Part,const TArray<float>& Buffer,UMaterialInterface* Skin)
    {
        const int32 N=Buffer.Num()/18;
        TArray<FVector> V,Normals;
        TArray<int32> Index;
        TArray<FVector2D> UV,Weave;
        TArray<FProcMeshTangent> Tangents;
        TArray<float> Dye;
        TMultiMap<uint32,int32> Seen;
        TArray<int32> First;
        Index.Reserve(N);
        for(int32 I=0;I<N;++I)
        {
            const float* P=Buffer.GetData()+18*I;
            const uint32 Hash=FCrc::MemCrc32(P,72);
            int32 Found=INDEX_NONE;
            for(auto It=Seen.CreateConstKeyIterator(Hash);It && Found<0;++It)
                if(!FMemory::Memcmp(P,Buffer.GetData()+18*First[It.Value()],72))Found=It.Value();
            if(Found<0)
            {
                Found=V.Emplace(P[0],P[1],P[2]);
                Normals.Emplace(P[3],P[4],P[5]);
                Tangents.Emplace(FVector(P[6],P[7],P[8]),false);
                UV.Emplace(P[9],P[10]);
                Weave.Emplace(P[11],P[12]);
                Dye.Add(P[17]);
                First.Add(I);
                Seen.Add(Hash,Found);
            }
            Index.Add(Found);
        }
        if(Part==TEXT("Skirt"))
        {
            A->WinderCoat.Reset(V.Num());
            for(int32 I=0;I<V.Num();++I)
                A->WinderCoat.Add({V[I],Normals[I],Tangents[I].TangentX,FMath::SmoothStep(-11.,3.,V[I].X),
                    FMath::SmoothStep(-9.,9.,V[I].Y),1.-FMath::SmoothStep(-16.,5.,V[I].Z)});
        }
        TArray<FLinearColor> Colors;
        Colors.SetNum(V.Num());
        for(int32 Who=0;Who<VeyResidents;++Who)
        {
            // Neighbours on the round never share a coat. Stored at quarter strength,
            // because a vertex colour stops at one; the Dryhand materials multiply it back.
            const FLinearColor Tint=Dyes[Who%UE_ARRAY_COUNT(Dyes)];
            for(int32 I=0;I<V.Num();++I)Colors[I]=FMath::Lerp(FLinearColor::White,Tint,Dye[I])*.25f;
            auto& C=A->Shapes.FindOrAdd(FString::Printf(TEXT("Win%d%s"),Who,*Part));
            if(C)continue;
            C=New<UProceduralMeshComponent>(A,FVector::ZeroVector);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCanEverAffectNavigation(false);
            C->ComponentTags.Add(TEXT("Citizen"));
            C->SetVisibility(false);
            C->RegisterComponent();
            // Each head has a lamp of its own to dim.
            if(Part==TEXT("H"))C->SetMaterial(0,UMaterialInstanceDynamic::Create(Skin,C));
            else C->SetMaterial(0,Skin);
            C->CreateMeshSection_LinearColor(0,V,Index,Normals,UV,Weave,{},{},Colors,Tangents,false,false);
        }
    }

    // One part of a file, unpacked and ready to show. Everything here can be made on any thread.
    struct FPart
    {
        FString Key;
        int32 Style=0,Size=0,Packed=0;
        FVector3f Pivot;
        int64 At=0;
        bool Ready=false;
        FProcMeshSection Mesh;
    };
    void Unpack(FPart& Part,const TArray<uint8>& Data)
    {
        TArray<float> Buffer;
        Buffer.SetNumUninitialized(Part.Size/4);
        if(!FCompression::UncompressMemory(NAME_Zlib,Buffer.GetData(),Part.Size,Data.GetData()+Part.At,Part.Packed))return;
        const int32 N=Part.Size/72;
        TArray<int32> First;
        First.SetNumUninitialized(N);
        auto& Mesh=Part.Mesh;
        Mesh.ProcIndexBuffer.SetNumUninitialized(N);
        int32 Kept=N;
        // District::Pennants takes the banners' corners three by three, so theirs stay apart.
        if(Part.Key==TEXT("WdsPennants"))for(int32 I=0;I<N;++I){First[I]=I;Mesh.ProcIndexBuffer[I]=I;}
        else
        {
            TArray<int32> Table;
            Table.Init(INDEX_NONE,int32(FMath::RoundUpToPowerOfTwo(uint32(N)*2)));
            Kept=TideWeld::Merge(reinterpret_cast<const uint8*>(Buffer.GetData()),N,Table.GetData(),Table.Num(),Mesh.ProcIndexBuffer.GetData(),First.GetData());
        }
        Mesh.ProcVertexBuffer.SetNum(Kept);
        for(int32 I=0;I<Kept;++I)
        {
            const float* P=Buffer.GetData()+18*First[I];
            auto& V=Mesh.ProcVertexBuffer[I];
            V.Position=FVector(P[0],P[1],P[2]);
            V.Normal=FVector(P[3],P[4],P[5]);
            V.Tangent=FProcMeshTangent(FVector(P[6],P[7],P[8]),false);
            V.UV0=FVector2D(P[9],P[10]);
            V.UV1=FVector2D(P[11],P[12]);
            V.UV2=FVector2D(P[13],0);
            V.Color=FLinearColor(P[14],P[15],P[16],P[17]).ToFColor(false);
            Mesh.SectionLocalBox+=V.Position;
        }
        Part.Ready=true;
    }

    // Blender writes independent triangle corners to retain hard normals and UV seams.
    bool Load(ATidePawn* A,bool Kit=false,const TCHAR* StreetAsset=nullptr,bool Citizen=false)
    {
        const double Began=FPlatformTime::Seconds();
        TArray<uint8> Data;
        if(!FFileHelper::LoadFileToArray(Data,*(FPaths::ProjectContentDir()/(StreetAsset?StreetAsset:Kit?TEXT("Models/Ninth.tide"):TEXT("Models/Vey.tide"))))||Data.Num()<8) return false;
        FMemoryReader In(Data);
        uint32 Tag=0;
        int32 Parts=0;
        In << Tag << Parts;
        if(Tag!=0x31594556 || Parts>1200 || Parts<1) return false;
        TArray<UMaterialInterface*> Mats;
        for(const auto* Key:{TEXT("M_Stone"),TEXT("M_Metal"),TEXT("M_Marble"),TEXT("M_Light"),TEXT("M_Wood"),TEXT("M_Brocade"),TEXT("M_Crag"),TEXT("M_Granite"),TEXT("M_Velvet")})
        {
            auto* M=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Court/%s.%s"),Key,Key));
            if (!M) return false;
            Mats.Add(M);
        }
        // Styles 9 to 11 are the Dryhand's head, coat and limbs. Without all three that packet is refused and the streets stay human.
        for(const auto* Key:{TEXT("M_DryhandHead"),TEXT("M_DryhandCoat"),TEXT("M_DryhandLimbs")})
        {
            auto* M=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Winders/%s.%s"),Key,Key),nullptr,LOAD_NoWarn|LOAD_Quiet);
            if(!M)break;
            Mats.Add(M);
        }
        int Total=0;
        auto Holder=[&](const FString& Key,const FVector3f& Pivot)
        {
            auto& C=A->Shapes.FindOrAdd(Key);
            if(!C)
            {
                C=New<UProceduralMeshComponent>(A,FVector(Pivot));
                C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                C->SetCanEverAffectNavigation(false);
                C->SetCastShadow(Key!=TEXT("City"));
                if(StreetAsset)
                {
                    C->ComponentTags.Add(Citizen?TEXT("Citizen"):TEXT("Ward"));
                    C->SetVisibility(false);
                }
                if(Kit)
                {
                    C->ComponentTags.Add(TEXT("NinthBell"));
                    C->SetVisibility(false);
                    C->SetCastShadow(false);
                }
                C->RegisterComponent();
            }
            return C.Get();
        };
        // Unpack the parts on all cores and keep each set of identical corners once. The picture is the same. -NoQuickCity goes back.
        static const bool Quick=!FParse::Param(FCommandLine::Get(),TEXT("NoQuickCity"));
        TArray<FPart> Ahead;
        if(Quick)
        {
            Ahead.SetNum(Parts);
            for(auto& Part:Ahead)
            {
                ANSICHAR Id[17]={};
                In.Serialize(Id,16);
                In << Part.Style << Part.Pivot.X << Part.Pivot.Y << Part.Pivot.Z << Part.Size << Part.Packed;
                Part.At=In.Tell();
                if(In.IsError() || !Mats.IsValidIndex(Part.Style) || Part.Size<=0 || Part.Size>128*1024*1024 || Part.Size%216 || Part.Packed<=0 || Part.At+Part.Packed>In.TotalSize()) return false;
                In.Seek(Part.At+Part.Packed);
                Part.Key=ANSI_TO_TCHAR(Id);
            }
            // The Dryhands' parts weld themselves in Dress, so that file goes the usual way.
            if(Ahead.ContainsByPredicate([](const FPart& Part){return Part.Style>=9;})){Ahead.Reset();In.Seek(8);}
        }
        // A group at a time, so that the unpacked copies never all sit in memory together.
        constexpr int32 Group=64;
        for(int32 From=0;From<Ahead.Num();From+=Group)
        {
            const int32 Count=FMath::Min(Group,Ahead.Num()-From);
            ParallelFor(Count,[&](int32 I){Unpack(Ahead[From+I],Data);},EParallelForFlags::Unbalanced);
            for(int32 I=From;I<From+Count;++I)
            {
                auto& Part=Ahead[I];
                if(!Part.Ready)return false;
                auto* C=Holder(Part.Key,Part.Pivot);
                const int32 Section=C->GetNumSections();
                C->SetMaterial(Section,Mats[Part.Style]);
                // The component copies what it is given. Hand over the size first and move the rest in; it draws at the end of the frame.
                FProcMeshSection Outline;
                Outline.SectionLocalBox=Part.Mesh.SectionLocalBox;
                C->SetProcMeshSection(Section,Outline);
                auto* Kept=C->GetProcMeshSection(Section);
                Total+=Part.Mesh.ProcIndexBuffer.Num()/3;
                Kept->ProcVertexBuffer=MoveTemp(Part.Mesh.ProcVertexBuffer);
                Kept->ProcIndexBuffer=MoveTemp(Part.Mesh.ProcIndexBuffer);
            }
        }
        for(int k=Ahead.Num();k<Parts;++k)
        {
            ANSICHAR Id[17]={};
            int32 Style=0,Size=0,Packed=0;
            FVector3f Pivot;
            In.Serialize(Id,16);
            In << Style << Pivot.X << Pivot.Y << Pivot.Z << Size << Packed;
            if(In.IsError() || !Mats.IsValidIndex(Style) || Size<=0 || Size>128*1024*1024 || Size%216 || Packed<=0 || In.Tell()+Packed>In.TotalSize()) return false;
            TArray<float> Buffer;
            Buffer.SetNumUninitialized(Size/4);
            if(!FCompression::UncompressMemory(NAME_Zlib,Buffer.GetData(),Size,Data.GetData()+In.Tell(),Packed)) return false;
            In.Seek(In.Tell()+Packed);
            FString Key(ANSI_TO_TCHAR(Id));
            if(Style>=9)
            {
                if(!Key.RemoveFromStart(TEXT("Dry")))return false;
                Dress(A,Key,Buffer,Mats[Style]);
                Total+=Size/216;
                continue;
            }
            auto* C=Holder(Key,Pivot);
            int32 N=Size/72;
            TArray<FVector> V,Normals;
            TArray<int32> Index;
            TArray<FVector2D> UV,Surface,Emissive;
            TArray<FProcMeshTangent> Tangents;
            TArray<FLinearColor> Colors;
            V.Reserve(N); Normals.Reserve(N); Index.Reserve(N);
            UV.Reserve(N); Surface.Reserve(N); Emissive.Reserve(N);
            Tangents.Reserve(N); Colors.Reserve(N);
            for(int32 i=0;i<N;++i)
            {
                const float* P=Buffer.GetData()+18*i;
                V.Emplace(P[0],P[1],P[2]);
                Normals.Emplace(P[3],P[4],P[5]);
                Tangents.Emplace(FVector(P[6],P[7],P[8]),false);
                UV.Emplace(P[9],P[10]);
                Surface.Emplace(P[11],P[12]);
                Emissive.Emplace(P[13],0);
                Colors.Emplace(P[14],P[15],P[16],P[17]);
                Index.Add(i);
            }
            const int32 Section=C->GetNumSections();
            C->SetMaterial(Section,Mats[Style]);
            C->CreateMeshSection_LinearColor(Section,V,Index,Normals,UV,Surface,Emissive,{},Colors,Tangents,false,false);
            Total+=N/3;
        }
        UE_LOG(LogTemp,Display,TEXT("TORRID CITY FILE %s took %.0f ms quick %d"),StreetAsset?StreetAsset:Kit?TEXT("Models/Ninth.tide"):TEXT("Models/Vey.tide"),
            (FPlatformTime::Seconds()-Began)*1000.,int(Ahead.Num()>0));
        if(StreetAsset) {UE_LOG(LogTemp,Display,TEXT("TORRID DISTRICT %s %d triangles in %d sections"),StreetAsset,Total,Parts);return true;}
        if(Kit) { UE_LOG(LogTemp,Display,TEXT("TORRID KIT %d triangles"),Total);return true; }
        UE_LOG(LogTemp,Display,TEXT("TORRID COURT %d triangles in %d sections"),Total,Parts);
        return true;
    }
}

bool ATidePawn::LoadStreets()
{
    return Court::Load(this,false,TEXT("Models/Streets.tide")) &&
           Court::Load(this,false,TEXT("Models/Citizens.tide"),true) &&
           Court::Load(this,false,TEXT("Models/Waterfolk.tide"),true);
}

void ATidePawn::LoadWinders()
{
    // Twenty-two Dryhands that only Greater Vey needs, so read them on the first visit.
    // -HumanStreets keeps the old walkers, and so does a build without the packet.
    if(bWindersTried)return;
    bWindersTried=true;
    if(FParse::Param(FCommandLine::Get(),TEXT("HumanStreets")))return;
    const double Start=FPlatformTime::Seconds();
    const uint64 Before=FPlatformMemory::GetStats().UsedPhysical;
    bWinders=Court::Load(this,false,TEXT("Models/Winders.tide"),true);
    for(int32 I=0;I<VeyResidents && bWinders;++I)
        bWinders=Shapes.Contains(FString::Printf(TEXT("Win%dT"),I)) && Shapes.Contains(FString::Printf(TEXT("Win%dKey"),I)) &&
            Shapes.Contains(FString::Printf(TEXT("Win%dJaw"),I));
    bWinders=bWinders && !WinderCoat.IsEmpty();
    // Read the recordings now, so that the first word does not cost a frame. Without them the jaw stays shut.
    int32 Heard=0;
    static constexpr struct {const TCHAR* Name;int Takes;} Sounds[]={{TEXT("Hello"),9},{TEXT("Stop"),3},{TEXT("Wake"),4},{TEXT("Wind"),3},
        {TEXT("Tick"),3},{TEXT("Stop"),0},{TEXT("Wake"),0},{TEXT("Lid"),0}};
    if(bWinders)for(const auto& Kind:Sounds)for(int K=FMath::Min(1,Kind.Takes);K<=Kind.Takes;++K)
        Heard+=Sound->ClipLength(FString(TEXT("DH_"))+Kind.Name+(K?FString::FromInt(K):FString()))>0.f;
    bWinderVoice=Heard>0;
    UE_LOG(LogTemp,Display,TEXT("TORRID WINDERS %d of 25 recordings"),Heard);
    UE_LOG(LogTemp,Display,TEXT("TORRID WINDERS %s"),bWinders?TEXT("loaded 22"):TEXT("missing, the streets stay human"));
    UE_LOG(LogTemp,Display,TEXT("TORRID WINDERS took %.2f s and %.0f MB"),FPlatformTime::Seconds()-Start,
        (double(FPlatformMemory::GetStats().UsedPhysical)-double(Before))/1048576.);
}

void ATidePawn::InitCourt()
{
    SetActorLocationAndRotation(FVector::ZeroVector,FRotator::ZeroRotator);
    if(!Court::Load(this))
    {
        UE_LOG(LogTemp,Error,TEXT("Invalid court geometry or materials"));
        return;
    }
    if(!Court::Load(this,true)) UE_LOG(LogTemp,Error,TEXT("Ninth Bell kit unavailable"));
    FlashLight=Court::Local(this,FVector::ZeroVector,FLinearColor(.22f,.82f,1),0,325);
    InitFigures();
    PortraitKey=Court::Local(this,FVector::ZeroVector,FLinearColor(1,.77f,.57f),0,178);
    PortraitRim=Court::Local(this,FVector::ZeroVector,FLinearColor(.37f,.69f,1),0,134);
    PortraitFill=Court::Local(this,FVector::ZeroVector,FLinearColor(.76f,.827f,1.f),0,161);
    InitOptics();
    auto* Dome=Court::New<UStaticMeshComponent>(this);
    BoroughSky=Dome;
    auto* SphereMesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    auto* SkySurface=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Court/M_Sky.M_Sky"));
    auto* Sunset=LoadObject<UTextureCube>(nullptr,TEXT("/Game/Court/qwantani_sunset_puresky_4k.qwantani_sunset_puresky_4k"));
#if WITH_EDITOR
    // The sky pass skips the ordinary fallback material. Finish only the dome's
    // assets before publishing its scene proxy, even on a cold editor launch.
    UStaticMesh* Meshes[]={SphereMesh};
    UTexture* Maps[]={Sunset};
    if(SphereMesh) FStaticMeshCompilingManager::Get().FinishCompilation(Meshes);
    if(Sunset) FTextureCompilingManager::Get().FinishCompilation(Maps);
    if(SkySurface) SkySurface->EnsureIsComplete();
    if(!SphereMesh || !Sunset || !SkySurface || !SkySurface->IsComplete())
        UE_LOG(LogTemp,Error,TEXT("TORRID SKY Missing dome asset or incomplete M_Sky shader"));
#endif
    Dome->SetStaticMesh(SphereMesh);
    Dome->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Dome->SetCastShadow(false);
    Dome->SetReverseCulling(true);
    Dome->SetRelativeScale3D(FVector(2000));
    Sky=UMaterialInstanceDynamic::Create(SkySurface,this);
    Dome->SetMaterial(0,Sky);
    Dome->RegisterComponent();
    Sky->SetScalarParameterValue(TEXT("Yaw"),72);
    Sun=Court::New<UDirectionalLightComponent>(this);
    Sun->SetRelativeRotation(FRotator(-13,198,0));
    Sun->SetLightColor(FLinearColor(1,.60f,.32f));
    Sun->SetIntensity(7.8f);
    Sun->DynamicShadowDistanceMovableLight=5100;
    Sun->DynamicShadowCascades=4;
    Sun->LightSourceAngle=2.1f;
    Sun->SetVolumetricScatteringIntensity(1.5f);
    Sun->RegisterComponent();

    auto* Air=Court::New<USkyLightComponent>(this);
    Ambient=Air;
    Air->SourceType=SLS_SpecifiedCubemap;
    Air->SetCubemap(Sunset);
    Air->SetSourceCubemapAngle(72);
    Air->SetLightColor(FLinearColor(.53f,.72f,1));
    Air->SetIntensity(.48f);
    Air->SetCastShadows(false);
    Air->RegisterComponent();

    Mist=Court::New<UExponentialHeightFogComponent>(this,FVector(0,0,-450));
    Mist->SetFogDensity(.032f);
    Mist->SetFogInscatteringColor(FLinearColor(.74f,.48f,.35f));
    Mist->SetFogHeightFalloff(.153f);
    Mist->SetFogMaxOpacity(.94f);
    Mist->SetStartDistance(200);
    Mist->SetVolumetricFog(true);
    Mist->SetVolumetricFogDistance(9000);
    Mist->SetVolumetricFogScatteringDistribution(.6f);
    Mist->SetVolumetricFogAlbedo(FColor(235,217,186));
    Mist->RegisterComponent();

    Core=Court::Local(this,FVector(-124,0,331),FLinearColor(.14f,.78f,1),4300,690);
    Court::Local(this,FVector(24,130,682),FLinearColor(1,.41f,.09f),4800,570);
    for(int i:{-1,1})
    {
        for(int j:{-1175,-475})
            Court::Local(this,FVector(j,347*i,148),FLinearColor(1,.30f,.07f),1250,381);
        for(int j:{-1275,-625,25,675})
            Court::Local(this,FVector(j,1175*i,143),FLinearColor(1,.32f,.07f),860,330);
    }
    for(const auto& S: Stations)
        if (S.Id!=TEXT("orrery"))
            Court::Local(this,S.At+FVector(-44,0,62),FLinearColor(1,.57f,.25f),430,220);

    Court::Local(this,FVector(3780,745,842),FLinearColor(.18f,.7f,1),4700,730);
    Court::Local(this,FVector(4020,1530,827),FLinearColor(1,.32f,.07f),3900,670);
    Airborne=Court::New<UProceduralMeshComponent>(this);
    Airborne->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Airborne->SetCanEverAffectNavigation(false);
    Airborne->SetCastShadow(false);
    Airborne->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Court/M_Light.M_Light")));
    Airborne->RegisterComponent();
    auto& Fx=Eye->PostProcessSettings;
    Fx.bOverride_AutoExposureBias=true;
    Fx.AutoExposureBias=-.90f;
    Fx.bOverride_BloomIntensity=true;
    Fx.BloomIntensity=.48f;
    Fx.bOverride_VignetteIntensity=true;
    Fx.VignetteIntensity=.44f;
    Fx.bOverride_MotionBlurAmount=true;
    Fx.MotionBlurAmount=0;
    Fx.bOverride_AmbientOcclusionIntensity=true;
    Fx.AmbientOcclusionIntensity=.94f;
    Fx.bOverride_AmbientOcclusionRadius=true;
    Fx.AmbientOcclusionRadius=53;
}

void ATidePawn::Animate(float Dt)
{
    PoseFigures(Dt);
    PoseEyes(Dt);
    const bool Ended=State==EPage::End;
    bool Reverse=Ended && Has(TEXT("rewind"));
    bool Rain=Ended && !Has(TEXT("watch")) && !Reverse;
    Storm=FMath::FInterpTo(Storm,Rain?1.f:0.f,Dt,1.1f);
    float Flow=Has(TEXT("primed"))?1:0;
    Wheel=FMath::FInterpTo(Wheel,Flow,Dt,3.4f);
    Lift=FMath::FInterpTo(Lift,Has(TEXT("seen"))?1.f:0.f,Dt,2.f);
    Speed+=(Reverse?-1.f:1.f)*Dt*((Ended?18:0)+1.f+Wheel*1.8f);
    auto Rotate=[this](const TCHAR* Id,float Roll){
        if(auto* Shape=Shapes.FindRef(Id).Get()) Shape->SetRelativeRotation(FRotator(0,0,Roll));
    };
    Rotate(TEXT("Clock"),Speed*1.1f);
    Rotate(TEXT("Dial"),-Speed*4.1f);
    Rotate(TEXT("Heart"),Speed*2.8f);
    Rotate(TEXT("Wheel"),Wheel*224.f);
    if(auto* Ship=Shapes.FindRef(TEXT("Mercy")).Get())
    {
        Ship->SetVisibility(!bVault && !bMarket && Lift>.025f && State!=EPage::Title && State!=EPage::Confirm);
        float Sink=Rain?FMath::Clamp((Age-1)*.24f,0.f,1.f):0.f;
        float ShipZ=620+16*FMath::Sin(Clock*.51f)-1750*(1-Lift)-Sink*(Has(TEXT("rescue"))?1280:3500);
        Ship->SetRelativeLocation(FVector(3900,1100,bDeck?620:ShipZ));
        Ship->SetRelativeRotation(bDeck?FRotator::ZeroRotator:FRotator(0,-10,2*FMath::Sin(.6f*Clock)+Sink*(Has(TEXT("rescue"))?1:56)));
    }
    if(auto* Courier=Shapes.FindRef(TEXT("Courier")).Get())
    {
        float Bearing=-.20f-.035f*Clock;
        Courier->SetVisibility(!bVault && !bMarket);
        Courier->SetRelativeLocationAndRotation(FVector((bCity?35000:0)+12800*FMath::Cos(Bearing),12800*FMath::Sin(Bearing),5100+174*FMath::Sin(Clock*.13f)),
            FRotator(2+1.4f*FMath::Sin(Clock*.25f),FMath::RadiansToDegrees(Bearing),1.7f*FMath::Cos(Clock*.31f)));
    }
    if(Core)
    {
        Core->SetIntensity(4400+560*FMath::Sin(Clock*1.52f)+Wheel*2300+Storm*5000);
        Core->SetLightColor(Has(TEXT("answered"))?FLinearColor(.1f,1,.61f):FLinearColor(.14f,.70f,1));
    }
    if(Sky)
    {
        float BlueHour=bDeck?1.f:Echo;
        // NightHour is the visitor's market night (Moth.inl); zero for the story game.
        Sky->SetScalarParameterValue(TEXT("Intensity"),FMath::Lerp(.54f-Storm*.21f-BlueHour*.13f,.065f,NightHour));
        Sky->SetVectorParameterValue(TEXT("Tint"),FMath::Lerp(FMath::Lerp(FLinearColor(.82f-.47f*BlueHour,.91f,1.20f+.6f*BlueHour),FLinearColor(.34f,.64f,1),Storm),FLinearColor(.19f,.29f,.66f),NightHour));
        Sun->SetIntensity(FMath::Lerp(5.7f-Storm*4.3f-BlueHour*2.4f,.42f,NightHour));
        if(Region)Mist->SetFogInscatteringColor(FMath::Lerp(FLinearColor(.505f,.499f,.462f),FLinearColor(.045f,.058f,.098f),NightHour));
        else if(!bVault) Mist->SetFogInscatteringColor(FMath::Lerp(FLinearColor(.74f,.49f,.36f),FLinearColor(.21f,.37f,.56f),Storm));
    }
    FVector At=Position;
    FRotator Angle=View;
    float Fov=82;
    if(State==EPage::Title||State==EPage::Confirm)
    {
        At=FVector(-1350+42*FMath::Sin(Clock*.12f),-135+70*FMath::Sin(Clock*.09f),169+7*FMath::Sin(Clock*.18f));
        Angle=FRotator(11.8f,-9,0);
        Fov=71;
    }
    else if(State==EPage::Vision || (Ended && !Has(TEXT("watch"))))
    {
        At=FVector(1070,482,428+FMath::Sin(Age*.4f)*8);
        Angle=(FVector(3900,1100,840-(Ended?FMath::Clamp((Age-1.f)/4.f,0.f,1.f)*1000:0))-At).Rotation();
        Fov=State==EPage::Vision?59:68;
    }
    else if(Ended)
    {
        At=FVector(-830,282,150);
        Angle=(FVector(0,0,465)-At).Rotation();
        Fov=69;
    }
    else if(State==EPage::Walk)
    {
        static const bool OldView=FParse::Param(FCommandLine::Get(),TEXT("LegacyView"));
        if(OldView)
        {
            if(!Prefs[3]) At.Z+=FMath::Sin(Distance*.038f)*FMath::Min(Momentum.Size()*.004f,2.);
            Fov=70+6*Prefs[1]+(Prefs[3]?0:Momentum.Size()*.009f)-Echo*11;
        }
        else
        {
            Fov=ViewHands::WorldFov(Prefs[1])-Echo*11;
            // The street has its own call, in BoroughCamera.
            if(!Region)
            {
                ViewHands::FWalk Now;
                Now.Dt=Dt;Now.Pitch=View.Pitch;Now.Yaw=View.Yaw;
                const FVector2D Pace=Momentum.GetRotated(-View.Yaw)*.01;
                // A step sounds every 152 cm here.
                Now.Ahead=Pace.X;Now.Right=Pace.Y;Now.Walked=Distance/152.*ViewHands::Stride;Now.Step=ViewHands::Stride;
                Now.Still=Prefs[3]!=0;
                const ViewHands::FEye& Stride=ViewHands::Player().Step(Now);
                At+=FRotator(0.,View.Yaw,0.).RotateVector(FVector(0.,Stride.Right,0.))+FVector(0.,0.,Stride.Up);
                // In the bell trial the picture must stay on the line of fire.
                if(!Bell.Active)
                {
                    Angle.Pitch+=Stride.Pitch;Angle.Yaw+=Stride.Yaw;Angle.Roll+=Stride.Roll;
                    Fov+=Stride.Fov;
                }
            }
        }
    }
    else Fov=68;
    if(Driving() || Sailing())DriverEye(At,Angle,Fov);
    PortraitCamera(At,Angle,Fov);
    if(bCamera) Fov=60;
#if !UE_BUILD_SHIPPING || WITH_EDITOR
    if(Shot==TEXT("Reel")) ReelCamera(At,Angle,Fov);
#endif
    UpdateVault(Dt);
    MarketShift(Dt);
    StreetUpdate(Dt);
    if(Bell.Active && !Bell.Street)
    {
        Fov=70+6*Prefs[1];
        if(!Prefs[3])
        {
            Fov+=Bell.Dodge*36;
            Angle.Roll+=Bell.Damage*6+Bell.Dodge*9;
            Angle.Pitch+=Bell.Shot*(Bell.Weapon==1?6:2);
        }
    }
    // The region has its own call, in BoroughCamera. The trial is drawn from the player's eye, wherever the camera is.
    FVector Seat=At;FRotator Gaze=Angle;
    const bool Over=!Region&&ThirdPerson::Camera(this,Seat,Gaze,Fov);
    if(Bell.Active && !Bell.Street)BellRender(At,Angle);
    if(Over){At=Seat;Angle=Gaze;}
    if(Airborne) Airborne->SetVisibility(!bCity);
    if(!bCity) UpdateAir(Dt,At,Angle);
    if(Region)BoroughCamera(At,Angle,Fov);
    if(Bell.Active && Bell.Street)
    {
        // The same lens and kick as in the square, on the street's own camera.
        Fov=70+6*Prefs[1];
        // From the player's eye, not from the shoulder camera.
        Seat=At;Gaze=Angle;
        Fov+=ThirdPerson::Sight(this,Seat,Gaze);
        if(!Prefs[3]){Angle.Pitch+=Bell.Shot*2;Gaze.Pitch+=Bell.Shot*2;}
        BellRender(Seat,Gaze);
    }
    Eye->SetWorldLocationAndRotation(At,Angle);
    Eye->SetFieldOfView(FMath::FInterpTo(Eye->FieldOfView,Fov,Dt,6));
}

// World-space ribbons. Keep suspended drops in the same places while time is stopped.
void ATidePawn::UpdateAir(float Dt,const FVector& At,const FRotator& Angle)
{
    if(!Airborne) return;
    TArray<FVector> Points,Normals;
    TArray<FVector2D> UV;
    TArray<FProcMeshTangent> Tangents;
    TArray<int32> Indices;
    TArray<FLinearColor> Tints;
    FRandomStream Rng(539);
    const int N=1250;
    const bool Init=Airborne->GetNumSections()==0;
    Points.Reserve(N*4); Tints.Reserve(N*4);
    const FVector Right=FRotationMatrix(Angle).GetUnitAxis(EAxis::Y);
    FVector Up=FRotationMatrix(Angle).GetUnitAxis(EAxis::Z);
    const bool Finale=State==EPage::End && !Has(TEXT("watch"));
    const bool Rewind=Finale && Has(TEXT("rewind"));
    for(int i=0;i<N;++i)
    {
        const bool Drop=i>220;
        const float A=Rng.FRand()*UE_TWO_PI;
        const float Phase=Rng.FRand();
        const float Bright=Rng.FRand();
        const float Depth=Rng.FRand();
        const float Radius=FMath::Sqrt(Depth)*(Drop?1410:1290);
        const bool AtSea=bDeck || State==EPage::Vision;
        FVector Center;
        FVector Offset;
        FLinearColor Hue;
        float Size;
        if(Drop)
        {
            const bool Flow=Finale;
            float Fall=Flow?Age*(Rewind?-1.f:1.f)*(.42f+.15f*Bright):0;
            FVector Pivot=AtSea?FVector(3900,1100,590):FVector(2000,661,-530);
            float Life=Phase-Fall;
            Life-=FMath::FloorToFloat(Life);
            Center=Pivot+FVector(Radius*FMath::Cos(A),Radius*FMath::Sin(A),1750*Life);
            if(Flow) Center.X+=119*(1-Life);
            Size=.084f+Bright*.115f;
            if(!AtSea && !Flow) Size=0;
            Offset=FVector(Flow?-1.04f:0,0,Flow?7+9*Phase:.32f+.57f*Bright);
            Hue=Flow?FLinearColor(.14f,.24f,.31f):FLinearColor(.32f,.40f,.45f);
        }
        else
        {
            const float T=Clock*.08f+Phase*17;
            Center=FVector(Radius*FMath::Cos(A)+43*FMath::Sin(T*2.4f)-200,
                Radius*FMath::Sin(A)+71*FMath::Cos(T),310+268*FMath::Cos(T*.9f+A));
            Size=.47f+Bright*.68f;
            Offset=Up*(Size*1.15f);
            Hue=FLinearColor(.90f,.51f,.145f)*(.32f+.28f*FMath::Cos(Clock*1.7f+A));
        }
        if(bMarket) Center+=FVector(-35000,0,110);
        if(bVault)
        {
            float Life=Phase-Clock*(.018f+Bright*.017f);
            Life-=FMath::FloorToFloat(Life);
            Center=FVector(-300+Radius*1.74f*FMath::Cos(A),Radius*1.30f*FMath::Sin(A),-6870+1210*Life);
            Size=.25f+Bright*.64f;
            Offset=Up*(Size*(Drop?4.f:1.2f));
            Hue=Drop?FLinearColor(.035f,.132f,.157f):FLinearColor(.71f,.25f,.068f);
        }
        double Fade=FMath::Clamp((FVector::Dist(Center,At)-74.)/145.,0.,1.);
        FVector Side=Right*(Size*Fade);
        if(i>220 && Size==0) Offset=FVector::ZeroVector;
        Offset*=Fade;
        Points.Add(Center-Side);Points.Add(Center-Offset);Points.Add(Center+Side);Points.Add(Center+Offset);
        for(int j=0;j<4;j++) Tints.Add(Hue);
        if(Init)
        {
            int V=4*i;
            Indices.Append({V,V+1,V+2,V,V+2,V+3});
        }
    }
    if(Init) Airborne->CreateMeshSection_LinearColor(0,Points,Indices,Normals,UV,Tints,Tangents,false,false);
    else Airborne->UpdateMeshSection_LinearColor(0,Points,Normals,UV,Tints,Tangents,false);
}
