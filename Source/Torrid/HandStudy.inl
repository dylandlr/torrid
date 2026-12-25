// Opt-in movement and contact study. No saved progress or story events.
#include "Tide.h"
#include "SettleSteps.h"
#include "BodyTurn.h"
#include "Misc/PackageName.h"
#include "GroomComponent.h"
#include "GroomAsset.h"
#include "GroomBindingAsset.h"
#include "TideAudio.h"
#include "ViewHands.h"
#include "ViewTorso.h"
#include "InputKeyEventArgs.h"
#include "ProceduralMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundWaveProcedural.h"
#include "Serialization/MemoryReader.h"
#include "Misc/FileHelper.h"
#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#if WITH_EDITOR
#include "Animation/AnimData/IAnimationDataModel.h"
#endif
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/MorphTarget.h"
#if WITH_EDITOR
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "Rendering/SkinWeightVertexBuffer.h"
#endif
#include "Engine/Texture2D.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "UnrealClient.h"

bool TorridThroughLoupe(const ATidePawn* P);
void TorridFrameArcade(ATidePawn* P,int T);
void TorridCheckSites(ATidePawn* P,int N);
void TorridReviewProp(ATidePawn* P,int N);
namespace VeyHands
{
#include "HandProps.inl"
#include "ClockworkStudy.inl"

static const FString& PlayerEdition()
{
    static const FString Edition=[](){
        FString Key;
        if(FParse::Value(FCommandLine::Get(),TEXT("RiggerEdition="),Key)&&Key.Len()>=2&&Key.Len()<=32&&FChar::IsAlpha(Key[0]))
        {
            for(const TCHAR Char:Key)if(!FChar::IsAlnum(Char)&&Char!=TEXT('_'))return FString(TEXT("Rigger"));
            return Key;
        }
        // The default canal rigger can be redirected to a later cut of the same character
        // by a one-line Models/RiggerDefault.txt, so launchers without an edition keep working.
        FString Redirect;
        if(FFileHelper::LoadFileToString(Redirect,*(FPaths::ProjectContentDir()/TEXT("Models/RiggerDefault.txt"))))
        {
            Redirect.TrimStartAndEndInline();
            if(Redirect.Len()>=2&&Redirect.Len()<=32&&FChar::IsAlpha(Redirect[0]))
            {
                bool Clean=true;
                for(const TCHAR Char:Redirect)if(!FChar::IsAlnum(Char)&&Char!=TEXT('_'))Clean=false;
                if(Clean)return Redirect;
            }
        }
        return FString(TEXT("Rigger"));
    }();
    return Edition;
}

// The plain sleeve fitted to the Thenar hand, or null when this edition has none. OakumLeather wears the strapped bracer
// his coat has when that sleeve is imported; -PlainCuffs keeps the corduroy one.
static const TCHAR* FittedCloth()
{
    static const TCHAR* Cloth=[]()->const TCHAR*{
        const bool Leather=PlayerEdition()==TEXT("OakumLeather");
        if(!Leather&&PlayerEdition()!=TEXT("OakumClock"))return nullptr;
        const TCHAR* Bracer=TEXT("/ThenarHands/Bracer/SK_CuffsBracer");
        if(Leather&&!FParse::Param(FCommandLine::Get(),TEXT("PlainCuffs"))&&FPackageName::DoesPackageExist(Bracer))return Bracer;
        return TEXT("/ThenarHands/Sleeve/SK_CuffsThenar");
    }();
    return Cloth;
}

struct FTake
{
    TArray<TArray<FTransform>> Tracks;
    int Frames=0;
    double End() const {return (Frames-1)/60.;}
    // Package names a clip that lives outside the edition's own folder.
    bool Read(USkeletalMesh* Mesh,const TCHAR* Name,bool Player=false,const TCHAR* Package=nullptr)
    {
        const FString Path=Package?FString::Printf(TEXT("%s.%s"),Package,*FPackageName::GetShortName(Package)):Player?FString::Printf(TEXT("/Game/Workshop/Player/%s/A_Rigger_%s.A_Rigger_%s"),*PlayerEdition(),Name,Name):FString::Printf(TEXT("/Game/Workshop/FirstPerson/A_FP_%s.A_FP_%s"),Name,Name);
        auto* Sequence=LoadObject<UAnimSequence>(nullptr,*Path);
        if(!Sequence || Sequence->GetSkeleton()!=Mesh->GetSkeleton())return false;
#if WITH_EDITOR
        const auto* Model=Sequence->GetDataModel();
        if(!Model)return false;
        Frames=Model->GetNumberOfKeys();
        TArray<FName> Names;
        Model->GetBoneTrackNames(Names);
        const auto& Ref=Mesh->GetRefSkeleton();
        if(Frames<2 || Names.Num()<30)return false;
        for(int I=0;I<Ref.GetNum();I++)
        {
            const auto Bone=Ref.GetBoneName(I);
            auto& Track=Tracks.AddDefaulted_GetRef();
            if(Names.Contains(Bone))Model->GetBoneTrackTransforms(Bone,Track);
            if(!Track.Num())Track.Add(Ref.GetRefBonePose()[I]);
            if(Track.Num()!=1 && Track.Num()!=Frames)return false;
            for(const auto& T:Track)if(T.ContainsNaN())return false;
        }
#else
        // The packaged game has compressed tracks, without the source model.
        // Reconstruct the 60 Hz authoring timeline also used by the prop cues.
        const auto& Ref=Mesh->GetRefSkeleton();
        const auto& Skeleton=Sequence->GetSkeleton()->GetReferenceSkeleton();
        const double Length=Sequence->GetPlayLength();
        Frames=FMath::RoundToInt(60.*Length)+1;
        if(Frames<2 || Frames>3600)return false;
        for(int I=0;I<Ref.GetNum();I++)
        {
            int32 Index=Skeleton.FindBoneIndex(Ref.GetBoneName(I));
            if(Index==INDEX_NONE)return false;
            auto& Track=Tracks.AddDefaulted_GetRef();
            Track.Reserve(Frames);
            for(int K=0;K<Frames;++K)
            {
                FTransform T=Ref.GetRefBonePose()[I];
                FAnimExtractContext Time(Length*K/(Frames-1),false);
                Sequence->GetBoneTransform(T,FSkeletonPoseBoneIndex(Index),Time,false);
                if(T.ContainsNaN() || !T.GetRotation().IsNormalized())return false;
                Track.Add(T);
            }
        }
#endif
        UE_LOG(LogTemp,Display,TEXT("TORRID STUDY clip %s %d frames, %d tracks"),Name,Frames,Tracks.Num());
        return true;
    }
    FTransform At(int Joint,double Seconds) const
    {
        const auto& T=Tracks[Joint];
        if(T.Num()==1)return T[0];
        double F=FMath::Clamp(Seconds*60.,0.,double(Frames-1));
        int A=FMath::FloorToInt(F);
        FTransform R;
        R.Blend(T[A],T[FMath::Min(A+1,Frames-1)],float(F-A));
        return R;
    }
};

#include "PlayerRigger.inl"
#include "WristTwist.inl"
// At rest the hands lie some 40 cm under the eye, and the engine leaves out whatever has its box outside the view. A lens narrower
// than about 65 degrees, such as the street magnifier, passes over that box and drops the hands although they are raised in front of it.
// This makes the box reach past the eye on every side, so the hands are always drawn. They are always in the picture, so nothing was gained by the check.
static float ReachEye(const USkinnedAsset* Mesh)
{
    if(!Mesh)return 3.f;
    const FBoxSphereBounds Rest=Mesh->GetBounds();
    double Scale=3.;
    for(int32 A=0;A<3;++A)Scale=FMath::Max(Scale,(FMath::Abs(Rest.Origin[A])+20.)/FMath::Max(Rest.BoxExtent[A],1.));
    return float(FMath::Min(Scale,80.));
}
#if __has_include("FlexHand.inl")
#include "FlexHand.inl"
#define TORRID_FLEX 1
#endif
#ifdef TORRID_SLEEVE
#include "SleeveArm.inl"
#include "SleeveWear.inl"
#endif
#include "ViewArms.inl"
#include "ViewBlade.inl"
struct FViewer
{
    FRigger Rigger;
    TWeakObjectPtr<ATidePawn> Owner;
    TWeakObjectPtr<UPoseableMeshComponent> Body;
    TWeakObjectPtr<UStaticMeshComponent> Seed,Bead;
    TWeakObjectPtr<UPointLightComponent> Fill;
    TWeakObjectPtr<UPointLightComponent> SkylightBounce;
    float SkyStrength=28.f,LastBounce=0.f;
    TStrongObjectPtr<UTideSlot> Scratch;
    const bool Focus=!FParse::Param(FCommandLine::Get(),TEXT("LegacyFocus"));
    FWristTwist Forearm;
#ifdef TORRID_FLEX
    FFlexWear Flex;
#endif
#ifdef TORRID_SLEEVE
    FSleeveWear Sleeve;
#endif
    const bool Twist=!FParse::Param(FCommandLine::Get(),TEXT("LegacyTwist"));
    double StreamTime=0.,Lift=0.,Turn=0.;
    void DressCuffs()
    {
        if(!Rigger.Patina||!Rigger.Cuffs.IsValid())return;
        auto* Cuff=Rigger.Cuffs.Get();
        for(int32 Slot=0;Slot<Cuff->GetNumMaterials();++Slot)
        {
            auto* Old=Cuff->GetMaterial(Slot);
            if(!Old)continue;
            const FString Label=Old->GetName();
            const TCHAR* Kind=Label==TEXT("M_FP_Leather")?TEXT("Leather"):Label==TEXT("M_FP_Brass")?TEXT("Brass"):nullptr;
            if(!Kind)continue;
            const FString Path=FString::Printf(TEXT("/Game/Workshop/Player/%s/M_Patina_%s.M_Patina_%s"),*PlayerEdition(),Kind,Kind);
            if(auto* Surface=LoadObject<UMaterialInterface>(nullptr,*Path))Cuff->SetMaterial(Slot,Surface);
        }
    }
    // Only during player setup. Queue the camera-facing maps before waiting on
    // any one of them. Leave city streaming and the gameplay tick asynchronous.
    void PrimeFirstPerson()
    {
        if (!Rigger.Patina || FParse::Param(FCommandLine::Get(),TEXT("LegacyWarmup")))return;
        const double Started=FPlatformTime::Seconds();
        TArray<UTexture2D*> NearMaps;
        for(USkinnedMeshComponent* Piece:{static_cast<USkinnedMeshComponent*>(Body.Get()),static_cast<USkinnedMeshComponent*>(Rigger.Cuffs.Get())})
        {
            if(!Piece)continue;
            for(UMaterialInterface* Material:Piece->GetMaterials())
            {
                if(!Material)continue;
                TArray<UTexture*> UsedMaps;
                Material->GetUsedTextures(UsedMaps);
                for(UTexture* Tex:UsedMaps)
                    if(auto* Map=Cast<UTexture2D>(Tex))NearMaps.AddUnique(Map);
            }
        }
        for(UTexture2D* Map:NearMaps)
        {
            Map->SetForceMipLevelsToBeResident(30.f);
            if(Map->IsStreamable() && !Map->HasPendingInitOrStreaming() && !Map->IsFullyStreamedIn())
                Map->StreamIn(Map->GetNumMips(),true);
        }
        int32 Ready=0;
        for(UTexture2D* Map:NearMaps)
        {
            if(!Map->IsFullyStreamedIn())Map->WaitForStreaming();
            if(Map->GetNumResidentMips()==Map->GetNumMips())++Ready;
        }
        UE_LOG(LogTemp,Display,TEXT("GLINT warm %d/%d maps in %.1f ms"),Ready,NearMaps.Num(),(FPlatformTime::Seconds()-Started)*1000.);
    }
    void ReportFocus() const
    {
        for(USkinnedMeshComponent* Piece:{static_cast<USkinnedMeshComponent*>(Body.Get()),static_cast<USkinnedMeshComponent*>(Rigger.Cuffs.Get())})
        {
            if(!Piece)continue;
            for(auto* M:Piece->GetMaterials())
            {
                if(!M)continue;
                TArray<UTexture*> Maps;
                M->GetUsedTextures(Maps);
                for(auto* Tex:Maps)if(auto* T=Cast<UTexture2D>(Tex))
                    UE_LOG(LogTemp,Display,TEXT("VELUM map %d %s %s %dx%d mips %d/%d srgb %d format %d"),
                        Rigger.Frame,*M->GetName(),*T->GetName(),T->GetSizeX(),T->GetSizeY(),T->GetNumResidentMips(),T->GetNumMips(),int(T->SRGB),int(T->GetPixelFormat()));
            }
        }
    }
    FTake Takes[13];
    FInspector Inspector;
    TArray<FTransform> Before;
    // First-person framing: each arm plays its own clip. See ViewHands.h.
    const bool OldView=FParse::Param(FCommandLine::Get(),TEXT("LegacyView"));
    FViewArms Arms;
    FViewBlade Sword;
    int32 Loco=0;
    double LocoAge=0.;
    FVector Last=FVector::ZeroVector;
    FQuat Facing=FQuat::Identity;
    FVector Shift=FVector(5,0,-5);
    FQuat Tilt=FQuat::Identity;
    bool Film=false;
    int LastTake=-1;
    FVector FirstAt=FVector::ZeroVector;
    int Used=0;
    double Travel=0.;
    bool Failed=false,Check=false,Enabled=true;
    double Age=0,Blend=1;
    int Which=0,Step=0;
    const TCHAR* Name(int I)const
    {
        static const TCHAR* Labels[]={TEXT("breath"),TEXT("walk"),TEXT("run"),TEXT("listen_open"),TEXT("listen_wait"),
            TEXT("listen_release"),TEXT("seed"),TEXT("bell_rest"),TEXT("still"),TEXT("toll"),TEXT("slip")};
        if(I==11)return TEXT("examine");
        if(I==12)return TEXT("reach");
        return Labels[I];
    }
    bool Begin(ATidePawn* P)
    {
        Check=FParse::Param(FCommandLine::Get(),TEXT("HandsQA"));
        Film=FParse::Param(FCommandLine::Get(),TEXT("HandsFilm"));
        ViewHands::Player().Tendons=FParse::Param(FCommandLine::Get(),TEXT("TendonHands"));
        Owner=P;
        auto* Mesh=Rigger.Active?FRigger::Asset(TEXT("Hands")):LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/FirstPerson/SK_Hands.SK_Hands"));
        // The archive supplies one mesh for both sleeves. No changes to the
        // existing skeleton, authored prop sockets or third-person wardrobe.
        if(Rigger.Active && Mesh && !FParse::Param(FCommandLine::Get(),TEXT("OriginalHands")))
        {
            // Thenar when the sleeve that will be worn has a copy fitted to it, else Nacre, else Ember: its forearm cuts through
            // the other sleeves. PaceMeter.inl picks the sleeve by the same rule, so keep the two in step.
            // -NacreHands and -EmberHands ask for the older pairs. -ThenarHands wears Thenar with any sleeve, for tests.
            const bool Wanted=Rigger.Patina&&!FParse::Param(FCommandLine::Get(),TEXT("LegacyCuffs"));
            const TCHAR* Fitted=Wanted?TEXT("/ThenarHands/Sleeve/SK_TesseraThenar"):FittedCloth();
            const bool Matched=Fitted&&FPackageName::DoesPackageExist(Fitted);
            const bool Forced=FParse::Param(FCommandLine::Get(),TEXT("ThenarHands"));
            const bool UseEmber=FParse::Param(FCommandLine::Get(),TEXT("EmberHands"));
            const bool UseThenar=!UseEmber&&!FParse::Param(FCommandLine::Get(),TEXT("NacreHands"))
                && (Matched||Forced) && FPackageName::DoesPackageExist(TEXT("/ThenarHands/Hand/SK_Thenar"));
            const bool UseNacre=!UseEmber&&!UseThenar
                && FPackageName::DoesPackageExist(TEXT("/Game/Workshop/Rill/Nacre/SK_Nacre"));
            const FString Model(UseThenar?TEXT("Thenar"):UseNacre?TEXT("Nacre"):TEXT("Ember"));
            const FString Root=UseThenar?FString(TEXT("/ThenarHands/Hand/SK_Thenar")):FString::Printf(TEXT("/Game/Workshop/Rill/%s/SK_%s"),*Model,*Model);
            if(FPackageName::DoesPackageExist(Root))
            {
                const FString Path=Root+TEXT(".SK_")+Model;
                USkeletalMesh* Pair=LoadObject<USkeletalMesh>(nullptr,*Path);
                if(!Pair || Mesh->GetSkeleton()!=Pair->GetSkeleton())return false;
                const auto& Former=Mesh->GetRefSkeleton();
                const auto& Current=Pair->GetRefSkeleton();
                if(Current.GetNum()!=Former.GetNum() || Pair->GetMaterials().Num()!=1 || !Pair->GetMaterials()[0].MaterialInterface)return false;
                for(int32 I=0;I<Former.GetNum();++I)
                {
                    if(Former.GetBoneName(I)!=Current.GetBoneName(I)||Former.GetParentIndex(I)!=Current.GetParentIndex(I)
                        || !Former.GetRefBonePose()[I].Equals(Current.GetRefBonePose()[I],.001))
                    {
                        UE_LOG(LogTemp,Error,TEXT("RILL bind mismatch at %s"),*Former.GetBoneName(I).ToString());
                        return false;
                    }
                }
                Mesh=Pair;
                UE_LOG(LogTemp,Display,TEXT("RILL HANDS pair %s with %s%s"),*Model,UseThenar&&Matched?Fitted:TEXT("the edition's own sleeve"),UseThenar&&!Matched?TEXT(", forced by -ThenarHands"):TEXT(""));
                UE_LOG(LogTemp,Display,TEXT("RILL HANDS %s paired bind %d / %s"),*Model,Current.GetNum(),*Pair->GetMaterials()[0].MaterialInterface->GetName());
            }
        }
        if(!Mesh)return false;
        const auto& Ref=Mesh->GetRefSkeleton();
        int L=Ref.FindBoneIndex(TEXT("hand_L")),R=Ref.FindBoneIndex(TEXT("hand_R"));
        if(L<0||R<0||Ref.GetNum()!=51)return false;
        if(Twist&&Mesh->GetName()==TEXT("SK_Thenar")&&!Forearm.Bind(Ref))UE_LOG(LogTemp,Warning,TEXT("TORRID STUDY forearm twist not bound"));
        StudyWrist=L;
        StudyShoulder=Ref.FindBoneIndex(TEXT("clavicle_L"));
        for(int I=0;I<(Rigger.Active?13:11);I++)
        {
            const TCHAR* Gait[]={TEXT("rest"),TEXT("stride"),TEXT("dash")};
            bool Fresh=Rigger.Active&&(I<3||I>=11);
            if(!Takes[I].Read(Mesh,Fresh&&I<3?Gait[I]:Name(I),Fresh))return false;
        }
        auto Bind=[&](int I)
        {
            FTransform M=Ref.GetRefBonePose()[I];
            while((I=Ref.GetParentIndex(I))!=INDEX_NONE)M=M*Ref.GetRefBonePose()[I];
            return M.GetLocation();
        };
        FVector Across=Bind(R)-Bind(L);
        Facing=FQuat(FVector::UpVector,UE_DOUBLE_HALF_PI-FMath::Atan2(Across.Y,Across.X));
        UE_LOG(LogTemp,Display,TEXT("TORRID STUDY bind %s %s yaw %.2f"),*Bind(L).ToString(),*Bind(R).ToString(),Facing.Rotator().Yaw);
        if(!Arms.Bind(Ref,Facing))UE_LOG(LogTemp,Error,TEXT("VIEW HANDS arms not bound"));
        UE_LOG(LogTemp,Display,TEXT("VIEW HANDS a closed finger lifts %.2f cm%s"),Arms.Lifted,Arms.Lifted>0.?TEXT(""):TEXT(": WRONG WAY"));
        auto* Rig=NewObject<UPoseableMeshComponent>(P,TEXT("WorkshopHands"));
        Body=Rig;
        Rig->SetSkinnedAssetAndUpdate(Mesh);
        Rig->SetupAttachment(P->Eye);
        Rig->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Rig->SetCastShadow(false);
        Rig->SetBoundsScale(ReachEye(Mesh)); // the sleeve goes by this box too
        Rig->SetRelativeLocationAndRotation(Shift,Facing);
        Rig->SetGenerateOverlapEvents(false);
        Rig->RegisterComponent();
        if(Rig->BoneSpaceTransforms.Num()!=Ref.GetNum())return false;
        if(Rigger.Active)Rig->PrestreamTextures(30.f,false);
        if(Rigger.Active&&!Rigger.Init(P,Rig))return false;
        if(Rigger.Active&&Focus){DressCuffs();PrimeFirstPerson();}
#ifdef TORRID_SLEEVE
        if(Rigger.Active)Sleeve.Begin(P,Rig,Rigger.Cuffs.Get());
#endif
#ifdef TORRID_FLEX
        if(Rigger.Active)Flex.Begin(P,Rig);
#endif
        auto Prop=[&](const TCHAR* Key,const TCHAR* Surface)
        {
            auto* Obj=NewObject<UStaticMeshComponent>(P,FName(Key));
            Obj->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));
            Obj->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,Surface));
            Obj->SetupAttachment(P->Eye);
            Obj->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Obj->SetGenerateOverlapEvents(false);
            Obj->SetCastShadow(false);Obj->SetVisibility(false);Obj->RegisterComponent();
            return Obj;
        };
        Seed=Prop(TEXT("PearPip"),TEXT("/Game/Workshop/Drought/M_Drought_Scion.M_Drought_Scion"));
        Bead=Prop(TEXT("Sweat"),TEXT("/Game/Workshop/Drought/M_Drought_Kiln.M_Drought_Kiln"));
        auto* Source=NewObject<UPointLightComponent>(P,TEXT("WorkshopBounce"));
        Source->SetupAttachment(P->Eye);
        Source->SetRelativeLocation(FVector(25,-26,19));
        Source->SetAttenuationRadius(83.f);
        Source->SetCastShadows(false);
        Source->SetIntensity(65);
        Source->SetLightColor(FLinearColor(1,.84f,.7f));
        Source->RegisterComponent();Fill=Source;
        if(Rigger.Active&&Focus&&WristArc)
        {
            // Short-range sky reflection on the raised hand. Keep the market
            // exposure and the authored ambient light unchanged.
            FParse::Value(FCommandLine::Get(),TEXT("FolioSky="),SkyStrength);
            SkyStrength=FMath::Clamp(SkyStrength,0.f,36.f);
            auto* Sky=NewObject<UPointLightComponent>(P,TEXT("HandSkyBounce"));
            Sky->SetupAttachment(P->Eye);
            Sky->SetRelativeLocation(FVector(7,-8,-2.5));
            Sky->SetAttenuationRadius(37.f);
            Sky->SetCastShadows(false);
            Sky->SetSpecularScale(.18f);
            Sky->SetLightColor(FLinearColor(.09f,.26f,1.f));
            Sky->SetIntensity(0.f);
            Sky->RegisterComponent();
            SkylightBounce=Sky;
            UE_LOG(LogTemp,Display,TEXT("FOLIO sky %.3f"),SkyStrength);
        }
        if(!OldView&&Rigger.Active)Sword.Begin(P,Rig,Ref,Facing,Rigger.Tailored&&Rigger.Layers.Num()>7);
        // The hands keep one lens whatever the player sets for the city, so they never stretch or shrink.
        if(!OldView&&!FParse::Param(FCommandLine::Get(),TEXT("WorldHandFov")))
        {
            P->Eye->SetEnableFirstPersonFieldOfView(true);
            P->Eye->SetFirstPersonFieldOfView(float(ViewHands::HandFov));
            // Drawn smaller and nearer, the hands look the same but stay out of walls. Too small, and the near plane cuts the sleeves.
            float Scale=float(ViewHands::HandScale);
            FParse::Value(FCommandLine::Get(),TEXT("HandScale="),Scale);
            P->Eye->SetEnableFirstPersonScale(Scale<1.f);
            P->Eye->SetFirstPersonScale(FMath::Clamp(Scale,.2f,1.f));
            for(UPrimitiveComponent* Piece:{static_cast<UPrimitiveComponent*>(Rig),static_cast<UPrimitiveComponent*>(Rigger.Cuffs.Get()),
                static_cast<UPrimitiveComponent*>(Seed.Get()),static_cast<UPrimitiveComponent*>(Bead.Get()),static_cast<UPrimitiveComponent*>(Sword.Part.Get())})
                if(Piece)Piece->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
        }
        Scratch.Reset(NewObject<UTideSlot>());
        Last=P->Eye->GetComponentLocation();
        return true;
    }
    void Play(int I)
    {
        if(I==Which)return;
        if(OldView)Before=Body->BoneSpaceTransforms;
        Which=I;Age=0;Blend=0;
    }
    // Draw the left hand back toward neutral as the fingers open. The action
    // already contains the individual finger keys and the forearm twist.
    int32 StudyWrist=INDEX_NONE,StudyShoulder=INDEX_NONE;
    const bool WristArc=!FParse::Param(FCommandLine::Get(),TEXT("LegacyWrist"));
    void InspectWrist(double Seconds,const FQuat& View,bool Study)
    {
        if(!WristArc||StudyWrist==INDEX_NONE||StudyShoulder==INDEX_NONE)return;
        const double Key=1.+60.*Seconds;
        const double Weight=Study?FMath::SmoothStep(95.,121.,Key)*FMath::SmoothStep(0.,23.,157.-Key):0.;
        if(SkylightBounce.IsValid())
        {
            // Ease out with the pose when an input interrupts inspection.
            const float Bounce=Study?float(Weight):LastBounce;
            if(Study)LastBounce=Bounce;
            const float T=float(Blend);
            SkylightBounce->SetIntensity(Bounce*SkyStrength*(Study?1.f:1.f-T*T*(3.f-2.f*T)));
            if(!Study&&T>=1.f)LastBounce=0.f;
        }
        if(Weight<=0.)return;
        auto& Local=Body->BoneSpaceTransforms;
        const auto& Bones=Body->GetSkinnedAsset()->GetRefSkeleton();
        auto ParentView=[&](int32 Joint)
        {
            FQuat Q=FQuat::Identity;
            for(int32 I=Bones.GetParentIndex(Joint);I!=INDEX_NONE;I=Bones.GetParentIndex(I))
                Q=Local[I].GetRotation()*Q;
            return (View*Q).GetNormalized();
        };
        // Express the pitch in the animated parent's frame, preserving the
        // wrist pivot and every child's local key. Lower the shoulder slightly
        // as the near fingertips rise. Leave the other arm and lens alone.
        const FQuat Basis=ParentView(StudyWrist);
        const FQuat Tip=FRotator(30.*Weight,0.,0.).Quaternion();
        auto& WristPose=Local[StudyWrist];
        WristPose.SetRotation((Basis.Inverse()*Tip*Basis*WristPose.GetRotation()).GetNormalized());
        Local[StudyShoulder].AddToTranslation(ParentView(StudyShoulder).UnrotateVector(FVector(0.,0.,-1.8*Weight)));
        if(Rigger.Review&&Rigger.Frame%2==0)
            UE_LOG(LogTemp,Display,TEXT("FOLIO wrist %d key %.3f pitch %.3f"),Rigger.Frame,Key,30.*Weight);
    }
    // How long an action takes. The seed's own motion is longer than its clip.
    double Lasts(int32 Action) const {return !OldView&&Action==ViewHands::Seed?ViewHands::FSeed::End:Takes[Action].End();}
    void Draw(int Action,double Seconds,float Dt)
    {
        auto& Pose=Body->BoneSpaceTransforms;
        if(!OldView)
        {
            auto& View=ViewHands::Player();
            View.Play(Action,Seconds,Lasts(Action));
            // A walk holds the resting pose and only bobs. The stride clip swings each hand through a third of the picture.
            const int32 Under=View.Eased()?ViewHands::Rest:ViewHands::Carried(Loco);
            View.Hands(Dt,Check,Under==ViewHands::Run);
            Arms.Play(Pose,Action,Under,Dt,Check,[&](int32 Clip,int32 Bone){return Takes[Clip].At(Bone,Clip==0&&!Check?0.: /* its first pose only: the clip is a 3.6 s loop, the same for both hands. ViewHands::FIdle moves them */ Clip==Action?ViewHands::ClipTime(Action,Seconds):LocoAge);});
            Blend=FMath::Min(1.,Blend+double(Dt)/ViewHands::Cross);
        }
        else for(int I=0;I<Pose.Num();I++)
        {
            const auto M=Takes[Action].At(I,Seconds);
            if(Blend>=1. || Before.Num()!=Pose.Num())Pose[I]=M;
            else Pose[I].Blend(Before[I],M,float(Blend*Blend*(3.-2.*Blend)));
        }
        if(OldView)Blend=FMath::Min(1.,Blend+double(Dt)*8.5);
        // The first-person clips own these wrists. The Atelier layer is keyed for the body rig, whose hand bones have another
        // bind pose, and only the two hand bones share a name with this rig: copied over, they bend the wrists far back.
        // -AtelierArms brings that copy back, for comparison only.
        static const bool RawCopy=FParse::Param(FCommandLine::Get(),TEXT("AtelierArms"));
        if(RawCopy&&Rigger.Atelier.Frames&&Rigger.AtelierWeight>0.)
        {
            const auto& Ref=Body->GetSkinnedAsset()->GetRefSkeleton();
            int32 Shared=0;
            for(int32 K=0;K<Rigger.HandChain.Num();++K)
            {
                const int32 J=Ref.FindBoneIndex(Rigger.HandNames[K]);
                if(J==INDEX_NONE||J>=Pose.Num())continue;
                ++Shared;
                Pose[J].SetRotation(FQuat::Slerp(Pose[J].GetRotation(),Rigger.Atelier.At(Rigger.HandChain[K],Rigger.AtelierTime).GetRotation(),float(Rigger.AtelierWeight)).GetNormalized());
            }
            static bool Told=false;
            if(!Told){Told=true;UE_LOG(LogTemp,Display,TEXT("ATELIER raw copy on the first-person arms, %d of %d bones share a name"),Shared,Rigger.HandChain.Num());}
        }
        Rigger.HandTake=Action;Rigger.HandAge=Seconds;
        // Hands enter the frame on deliberate actions. Bring the eye above the palm
        // to show the seed, leaving the forward sight line clear during traversal.
        float Load=float(FMath::Clamp(FMath::Min(Seconds,Takes[Action].End()-Seconds)*3.,0.,1.));
        Load=Load*Load*(3.f-2.f*Load);
        double Inspect=OldView&&Action==6?Load:0.; // ViewFlow.h places the hands on the seed by itself
        double Lower=Action==0?8.9:Action==1?7.8:Action==2?6.8:0.;
        if(Rigger.Active&&Action<3)
        {
            const double LookDown=FMath::SmoothStep(43.,81.,-Body->GetAttachParent()->GetComponentRotation().Pitch);
            Lower=(Action==0?6.4:Action==1?4.4:2.85)+4.6*LookDown;
        }
        if(!OldView)Lower=0.; // each arm has its own height
        const FVector Aim(5.-Inspect*4.,0.,3.-Lower-Inspect*10.2-(Action==11?4.:0.));
        FQuat Angle=FRotator(14.*Inspect,0,0).Quaternion();
        const double Amount=Check?1.:1.-FMath::Exp(-16.*double(Dt));
        Shift=FMath::Lerp(Shift,Aim,Amount);
        Tilt=FQuat::Slerp(Tilt,Angle,Amount);
        // The movement is performed about the wrist, not the camera origin.
        // Preserve the authored relative finger and cuff transforms.
        // Let the turn lead the finger release. Ease out even if another
        // action interrupts the examination midway through its arc.
        const bool Study=Focus&&Action==11;
        auto Envelope=[&](double Start,double End,double Out)
        {
            return Study?FMath::SmoothStep(Start,End,Seconds)*FMath::SmoothStep(0.,Out,Takes[11].End()-Seconds):0.;
        };
        const double Response=Check?1.:1.-FMath::Exp(-29.*double(Dt));
        Lift=FMath::Lerp(Lift,Envelope(.04,.67,.58),Response);
        Turn=FMath::Lerp(Turn,Envelope(1.53,2.01,.56),Response);
        const FVector Wrist(31.,-7.,-7.);
        const FQuat Raise=FRotator(38.*Lift+22.*Turn,-27.*Turn,0.).Quaternion();
        const FVector Offset=Wrist-Raise.RotateVector(Wrist)+FVector(-12.,2.7,.45)*Lift+FVector(-1.,.4,-.45)*Turn;
        if(Rigger.Active)InspectWrist(Seconds,Raise*Tilt*Facing,Study&&Body->IsVisible());
        FTransform LeftMove=FTransform::Identity;
        if(!OldView)
        {
            const auto& Ref=Body->GetSkinnedAsset()->GetRefSkeleton();
            LeftMove=Arms.Place(Pose,Ref,ViewHands::Player(),FTransform(Raise*Tilt,Shift+Offset));
            // For comparison only: the arms as they were, with nothing at their upper end.
            static const bool Loose=FParse::Param(FCommandLine::Get(),TEXT("LooseArms"));
            if(!Loose)LeftMove=LeftMove*Arms.Hang(Pose,Ref,FTransform(Raise*Tilt,Shift+Offset));
        }
        if(Twist)Forearm.Solve(Pose);
        Body->SetRelativeLocationAndRotation(Shift+Offset,Raise*Tilt*Facing);
        Body->MarkRefreshTransformDirty();
        Body->RefreshBoneTransforms();
        Body->MarkRenderDynamicDataDirty();
        Sword.Tick(Body.Get(),Body->IsVisible());
#ifdef TORRID_SLEEVE
        Sleeve.Tick(Body.Get(),Dt);
#endif
        FVector Centre=FVector::ZeroVector,Axis=FVector::UpVector;
        double Radius=0,Half=0;
        bool Show=Action<11 && SampleHandProp(Action,FMath::RoundToInt((OldView?Seconds:ViewHands::ClipTime(Action,Seconds))*60.),Centre,Axis,Radius,Half) && Blend>=.95;
        // It comes up in the closed left hand and leaves in the right one's fingers.
        const bool Taking=!OldView&&Action==6;
        if(Taking)Show=Show&&Seconds>ViewHands::FSeed::Shown&&Seconds<ViewHands::FSeed::End;
        Seed->SetVisibility(Show && Action==6);
        Bead->SetVisibility(Show && Action!=6);
        if(Show)
        {
            auto* Obj=Action==6?Seed.Get():Bead.Get();
            if(Taking)
            {
                const FTransform Held=Body->GetRelativeTransform();
                const FTransform Hands[2]={Body->GetBoneTransformByName(TEXT("hand_L"),EBoneSpaces::ComponentSpace)*Held,Body->GetBoneTransformByName(TEXT("hand_R"),EBoneSpaces::ComponentSpace)*Held};
                Arms.Carry(Hands,ViewHands::FSeed::Taken(Seconds),Centre,Axis);
                Obj->SetRelativeLocationAndRotation(Centre,FQuat::FindBetweenNormals(FVector::UpVector,Axis));
            }
            else Obj->SetRelativeLocationAndRotation(Tilt.RotateVector(LeftMove.TransformPosition(Centre))+Shift,Tilt*LeftMove.GetRotation()*FQuat::FindBetweenNormals(FVector::UpVector,Axis.GetSafeNormal()));
            Obj->SetRelativeScale3D(FVector(Radius,Radius,Half)*.02);
        }
    }
    void Test(ATidePawn* P,float Dt)
    {
        // Deterministic poses in the running district. Let auto exposure settle.
        P->bClean=true;
        if(Step<75){++Step;Draw(0,.25,Dt);return;}
        const int Shot=(Step-75)/7;
        if(Shot>=11 && Step<75+7*11+8*16 && FParse::Param(FCommandLine::Get(),TEXT("AshCheck")))
        {
            int Cut=Step-(75+7*11);
            int N=Cut/16<5?(1+Cut/16)%5:Cut/16;
            if(N<5)
            {
                auto* PC=P->GetWorld()->GetFirstPlayerController();
                const FKey Keys[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five};
                const int Phase=Cut%16;
                if(PC && (Phase==0 || Phase==1 || Phase==5 || Phase==8))
                {
                    const bool Down=Phase==0 || Phase==5;
                    PC->InputKey(FInputKeyEventArgs::CreateSimulated(Phase<=1?Keys[N]:EKeys::Q,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
                }
                if(Phase==11 && N==0)TorridCheckSites(P,0);
            }
            else if(Cut%16==0)TorridCheckSites(P,N);
            Draw(0,1.,Dt);
            if(Cut%16==12)
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Site%d.png"),N),true,false);
            ++Step;
            return;
        }
        constexpr int DetailStart=75+7*11+8*16;
        if(Step>=DetailStart && Step<DetailStart+12*60 && FParse::Param(FCommandLine::Get(),TEXT("AshDetails")))
        {
            const int N=(Step-DetailStart)/60;
            const int Phase=(Step-DetailStart)%60;
            if(Phase==0)TorridReviewProp(P,N);
            if(N==0 && (Phase==4 || Phase==18))
                P->GetWorld()->GetFirstPlayerController()->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::RightMouseButton,Phase==4?IE_Pressed:IE_Released,Phase==4?1.f:0.f));
            Body->SetVisibility(false);Fill->SetVisibility(false);Seed->SetVisibility(false);Bead->SetVisibility(false);
            if(Phase==56)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Detail%02d.png"),N),true,false);
            ++Step;return;
        }
        if(Shot>=11)
        {
            if(!FScreenshotRequest::IsScreenshotRequested())
            {
                UE_LOG(LogTemp,Display,TEXT("TORRID STUDY PASS 11 camera poses"));
                FPlatformMisc::RequestExit(false);
            }
            return;
        }
        if(Shot<3){Loco=Shot;LocoAge=Shot==0?1.:Shot==1?.28:.15;}else Loco=0;
        const double Times[]={1.,.28,.15,.275,1.35,.11,.8333,1.2,.25,.25,.25};
        Draw(Shot,Times[Shot],Dt);
        if((Step-75)%7==5)
        {
            if(FScreenshotRequest::IsScreenshotRequested())return;
            auto L=Body->GetBoneTransformByName(TEXT("hand_L"),EBoneSpaces::ComponentSpace).GetLocation();
            FVector Local=(Tilt*Facing).RotateVector(L)+Shift;
            UE_LOG(LogTemp,Display,TEXT("TORRID STUDY shot %s wrist %s"),Name(Shot),*Local.ToString());
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Hands_%s.png"),Name(Shot)),true,false);
        }
        ++Step;
    }
    void Record(ATidePawn* P,APlayerController* PC)
    {
        P->bClean=true;
        const int Index=Step-60;
        auto Sim=[&](int N,FKey K,bool Down)
        {
            if(Index==N)PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
        };
        const bool Gallery=FParse::Param(FCommandLine::Get(),TEXT("AshStairs"));
        const int End=Gallery?408:276;
        if(Gallery)
        {
            if(Index>=-57)TorridFrameArcade(P,FMath::Clamp(Index+1,0,407));
            Sim(37,EKeys::H,true);Sim(39,EKeys::H,false);
            Sim(332,EKeys::Q,true);Sim(391,EKeys::Q,false);
        }
        else
        {
        // The normal movement and preview controls consume these events.
        Sim(3,EKeys::W,true);Sim(25,EKeys::LeftShift,true);Sim(44,EKeys::LeftShift,false);Sim(52,EKeys::W,false);
        Sim(53,EKeys::Right,true);Sim(60,EKeys::Right,false);
        Sim(53,EKeys::Down,true);Sim(65,EKeys::Down,false);
        Sim(58,EKeys::Q,true);Sim(107,EKeys::Q,false);
        Sim(126,EKeys::H,true);Sim(128,EKeys::H,false);
        Sim(176,EKeys::Seven,true);Sim(178,EKeys::Seven,false);
        Sim(199,EKeys::Eight,true);Sim(201,EKeys::Eight,false);
        Sim(224,EKeys::Nine,true);Sim(226,EKeys::Nine,false);
        Sim(247,EKeys::Zero,true);Sim(249,EKeys::Zero,false);
        }
        if(Index==0)FirstAt=P->Eye->GetComponentLocation();
        if(Index>=0 && Index<End)
        {
            Used|=1<<Which;
            Travel=FMath::Max(Travel,FVector::Dist2D(FirstAt,P->Eye->GetComponentLocation()));
            if(LastTake!=Which)
            {
                UE_LOG(LogTemp,Display,TEXT("TORRID HAND MOTION frame %d %s"),Index,Name(Which));
                LastTake=Which;
            }
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Motion%04d.png"),Index),true,false);
        }
        if(Index>=End && !FScreenshotRequest::IsScreenshotRequested())
        {
            UE_LOG(LogTemp,Display,TEXT("TORRID HAND MOTION finished mask %d travel %.1f cm"),Used,Travel);
            FPlatformMisc::RequestExit(false);
        }
        ++Step;
    }
#include "ViewFilm.inl"
    void Update(ATidePawn* P,APlayerController* PC,float Dt)
    {
        if(!Body.IsValid() || !Fill.IsValid() || !Seed.IsValid() || !Bead.IsValid())return;
        if(Film&&ViewWalk){RecordWalk(P,PC);Dt=1.f/60.f;}
        else if(Film){Record(P,PC);Dt=1.f/24.f;}
        const FVector At=P->Eye->GetComponentLocation();
        double Speed=FVector::Dist2D(At,Last)/FMath::Max(double(Dt),.001);
        Last=At;
        bool Cab=false;
        if(P->Region){P->SaveRegion(Scratch.Get());Cab=Scratch->BoroughCab>=0;}
        Inspector.Animate(P,Scratch.Get(),Dt);
        auto Press=[PC](FKey K){return PC->WasInputKeyJustPressed(K);};
        // Play Torrid passes -NoTestKeys, so a player can't set these off by accident. E, the reach, stays.
        static const bool Trials=!FParse::Param(FCommandLine::Get(),TEXT("NoTestKeys"));
        auto Trial=[&Press](FKey K){return Trials&&Press(K);};
        if(Trial(EKeys::F8))Enabled=!Enabled;
        bool Visible=Enabled && !TorridThroughLoupe(P) && P->State==EPage::Walk && !P->bCamera && !P->bInventory && !P->bFilm && !P->Bell.Active && !P->Driving() && !P->Sailing() && !Cab;
        bool Full=false;
        if(Rigger.Active)
        {
            Rigger.Leather.Start(P,Visible,Rigger.Dress);
            if(Rigger.Tailored&&Trial(EKeys::F4)&&P->RiggerView)Rigger.Dress=(Rigger.Dress+1)%3;
            // In the game itself F4 changes his headgear; the test key above goes through all the fitting outfits.
            if(!Trials&&Rigger.Headgear.Has())
            {
                if(Visible&&Press(EKeys::F4)&&Rigger.Headgear.Switch()&&P->Sound)P->Sound->Cue(TEXT("Select"));
                Rigger.Headgear.Update(Dt);
                Rigger.Dress=Rigger.Headgear.Fit();
            }
            if(Rigger.Tailored&&Visible&&P->RiggerView==3&&!Rigger.Leather.Live)Rigger.Dress=1;
            if(Rigger.Tailored&&Visible&&Trial(EKeys::N))Rigger.Expression.Speak(P);
            if(Rigger.Iris&&Rigger.Tailored&&Visible&&Trial(EKeys::X))Rigger.Expression.Speak(P,true);
            if(Rigger.Livery&&Rigger.Tailored&&Visible&&Trial(EKeys::Z)&&Rigger.Expression.Age<0.)
            {
                Rigger.Expression.Speak(P,false,true);
                if(Rigger.Expression.Age==0.)Rigger.CueAge=0.;
            }
            const double Feet=Rigger.Travel(P,Dt,Visible);
            if(P->Region&&P->RiggerGrounded)Speed=Feet;
            Full=Rigger.Located&&P->RiggerView!=0;
        }
        // With the blade put away the hands are under the picture, and the body's own arms are the ones to be seen.
        const bool Shown=Visible&&!Full&&!ViewHands::Player().Sunk();
        Body->SetVisibility(Shown);if(!Visible)Sword.Hide();Fill->SetVisibility(Shown);
        if(SkylightBounce.IsValid())SkylightBounce->SetVisibility(Shown);
        if(!Visible){Seed->SetVisibility(false);Bead->SetVisibility(false);Which=0;Age=0;Blend=1;return;}
        if(Check){Test(P,Dt);return;}
        // Puts the blade away and takes it out again.
        if(Sword.Part.IsValid()&&!Full&&Press(EKeys::CapsLock))ViewHands::Player().Armed=!ViewHands::Player().Armed;
        // Changes over between the two sets of finger motion.
        if(!Full&&Press(EKeys::Semicolon))ViewHands::Player().Tendons=!ViewHands::Player().Tendons;
        const bool Listen=PC->IsInputKeyDown(EKeys::Q)||PC->IsInputKeyDown(EKeys::Gamepad_LeftShoulder);
        const bool Move=Speed>8. && Speed<900.;
        const int Locomotion=Move?(Speed>399.?2:1):0;
        if(Rigger.Active&&Trial(EKeys::F7)){Play(11);}
        else if(Rigger.Active&&(Press(EKeys::E)||(Rigger.Tailored&&Trial(EKeys::F3)))){Play(12);}
        else if(Trial(EKeys::H))Play(6);
        else if(Trial(EKeys::Seven))Play(8);
        else if(Trial(EKeys::Eight))Play(9);
        else if(Trial(EKeys::Nine))Play(10);
        else if(Trial(EKeys::Zero))Play(7);
        else if(Which>=6 && Age<Lasts(Which) && !Listen){}
        else if(Listen)
        {
            if(Which!=3 && Which!=4)Play(3);
            if(Which==3 && Age>=Takes[3].End())Play(4);
        }
        else if(Which==3 || Which==4)Play(5);
        else if(Which!=5 || Age>=Takes[5].End())Play(Locomotion);
        Age+=FMath::Min(.08,double(Dt));
        if(Which<3 || Which==4)Age=FMath::Fmod(Age,Takes[Which].End());
        if(Rigger.Active&&Rigger.Located&&Which>=1&&Which<=2)
            Age=Rigger.Phase*Takes[Which].End();
        // In first person the arms swing on the same two steps as the eye.
        if(!OldView&&!Full&&(Which==1||Which==2))
            Age=FMath::Frac(ViewHands::Player().Steps*.5)*Takes[Which].End();
        // The arm that is not acting goes on with the walk.
        if(Which<3){Loco=Which;LocoAge=Age;}
        else
        {
            Loco=Locomotion;
            LocoAge=Loco?FMath::Frac(ViewHands::Player().Steps*.5)*Takes[Loco].End():FMath::Fmod(LocoAge+FMath::Min(.08,double(Dt)),Takes[0].End());
        }
        if(Rigger.Active&&Rigger.Located)Rigger.Pose(P,Which,Age,Dt);
        if(Focus&&Rigger.Active&&!Full&&(StreamTime-=Dt)<=0.)
        {
            StreamTime=10.;
            Body->PrestreamTextures(22.f,false);
#ifdef TORRID_FLEX
            if(Flex.Worn.IsValid())Flex.Worn->PrestreamTextures(22.f,false);
#endif
            if(Rigger.Cuffs.IsValid())Rigger.Cuffs->PrestreamTextures(22.f,false);
        }
        Draw(Which,Age,Dt);
        if(Rigger.Active)Rigger.PaceTick(Dt);
        if(Rigger.Review&&(Rigger.Frame==96||Rigger.Frame==126||Rigger.Frame==464))ReportFocus();
        if(Full){Seed->SetVisibility(false);Bead->SetVisibility(false);}
        if(Rigger.Active&&Rigger.Review)Rigger.Proof(P,PC,Which);
    }
};
static TUniquePtr<FViewer> Preview;
static void Tick(UWorld* World,ELevelTick Type,float Delta)
{
    if(!World||World->WorldType!=EWorldType::Game||Type==LEVELTICK_PauseTick)return;
    auto* PC=World->GetFirstPlayerController();
    auto* P=PC?Cast<ATidePawn>(PC->GetPawn()):nullptr;
    if(!P||!P->HasActorBegunPlay()||!P->Eye)return;
    if(!Preview || Preview->Owner.Get()!=P)
    {
        Preview=MakeUnique<FViewer>();
        if(Preview->Rigger.Active&&Preview->Rigger.Review)
        {
            // Only the offscreen capture drives the controller directly. Don't record desktop input.
            if(auto* Viewport=World->GetGameViewport())Viewport->SetIgnoreInput(true);
            PC->FlushPressedKeys();
        }
        if(!Preview->Begin(P))
        {
            Preview->Failed=true;
            UE_LOG(LogTemp,Error,TEXT("TORRID STUDY failed to load paired hand assets"));
            if(Preview->Check||Preview->Rigger.Review)FPlatformMisc::RequestExit(false);
        }
    }
    if(Preview->Failed)return;
    Preview->Update(P,PC,Delta);
#ifdef TORRID_FLEX
    // Out here, because Update returns early wherever the hands are hidden, and the drawn hand has to go with them.
    Preview->Flex.Tick(Preview->Body.Get());
#endif
}
}
