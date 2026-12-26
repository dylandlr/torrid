// The steam guns in the player's hands: the Black Lacquer is weapon slot 0 of the clock trial, the Capstan slot 4.
//
// The rules (rounds, reload, damage) live in ATidePawn::BellStep. This file only draws them, so a build
// without a gun's assets keeps the older floating shape and plays the same. The arms are a second pair in
// their own component. The everyday hands hide themselves during the trial and are only read here, never changed.
#include "SteamPistol.h"
#include "SteamMove.h"
#include "ViewHands.h"
#include "GunFX.h"
#include "ShotSound.h"
#include "SteamSound.h"
#include "ThirdPersonView.h"
#include "Tide.h"
#include "TideAudio.h"
#include "TidePhysics.h"
#include "Animation/AnimSequence.h"
#include "Animation/MorphTarget.h"
#include "Camera/CameraComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Misc/Parse.h"
#include "UObject/StrongObjectPtr.h"
#include "ReachEye.h"

#if __has_include("SleeveCloth.h")
#include "SleeveCloth.h"
#define TORRID_SLEEVE_GUNS 1
#else
#define TORRID_SLEEVE_GUNS 0
#endif

bool TorridSteamVoice(const ATidePawn* P,int32 Weapon);

namespace SteamPistol
{
#if __has_include("FlexHand.inl")
#include "FlexHand.inl"
#define TORRID_FLEX_GUNS 1
#else
#define TORRID_FLEX_GUNS 0
#endif
#if TORRID_SLEEVE_GUNS
#include "SleeveArm.inl"
#include "SleeveWear.inl"
#endif
    struct FKind
    {
        int32 Slot;
        const TCHAR *Name,*Rear,*Carried; // the model, a bone behind the muzzle on the gun's axis, and the bone the left hand takes
        FVector Muzzle,Along;             // from the origin and from the rear bone, X ahead, cm
    };
    const FKind Kinds[]={
        {0,TEXT("BlackLacquer"),TEXT("striker"),TEXT("clip"),FVector(18,0,0),FVector(22.55,0,0)},
        {SteamGun::RotarySlot,TEXT("Capstan"),TEXT("barrels"),TEXT("hopper"),FVector(7.7,0,-1.74),FVector(7.7,0,-1.74)}};

    // Eye space here is X right, Y ahead. Unreal's is X ahead, Y right. The flip is its own inverse.
    FVector Flip(const SteamGun::V& A){return FVector(A.Y,A.X,A.Z);}
    SteamGun::V Flip(const FVector& A){return {A.Y,A.X,A.Z};}
    FTransform Flip(const SteamGun::M& A){return FTransform(FQuat(-A.R.Y,-A.R.X,-A.R.Z,A.R.W),Flip(A.T));}
    SteamGun::M Flip(const FTransform& A)
    {
        const FQuat Q=A.GetRotation();
        return {{-Q.Y,-Q.X,-Q.Z,Q.W},Flip(A.GetLocation())};
    }
    // Bind pose of every bone in component space.
    TArray<FTransform> BindPose(const USkinnedAsset* Mesh)
    {
        const auto& Ref=Mesh->GetRefSkeleton();
        TArray<FTransform> Out=Ref.GetRefBonePose();
        for(int32 I=0;I<Out.Num();++I)
            if(const int32 Up=Ref.GetParentIndex(I);Up!=INDEX_NONE)Out[I]=Out[I]*Out[Up];
        return Out;
    }

    FString Take(const SteamSound::FCue& C,int32 N){return FString::Printf(TEXT("%s_%02d"),ANSI_TO_TCHAR(C.Name),N);}
    template<class F>void EachTake(bool Rotary,F&& Do)
    {
        const auto& V=SteamSound::Voice(Rotary);
        for(const auto& L:{V.Fire,V.Dry,V.Reload,V.Equip,V.Holster})
            for(int32 I=0;I<L.Count;++I)for(int32 N=1;N<=L.Cues[I].Takes;++N)Do(Take(L.Cues[I],N));
    }
    // Hands the tracker's cues to the mixer, each on its bone.
    struct FSink
    {
        UTideAudio* Audio;
        USceneComponent* Gun;
        int32 Spent;
        bool Speaking;
        static FName Tag(SteamSound::EGroup G)
        {
            static const FName Tags[]={TEXT("GunShot"),TEXT("GunTail"),TEXT("GunMech"),TEXT("GunWork")};
            return Tags[int32(G)];
        }
        void Play(const SteamSound::FCue& C,int32 N,double Lead)
        {
            FName Bone(ANSI_TO_TCHAR(C.Bone));
            if(Bone==TEXT("fill_n"))Bone=FName(*FString::Printf(TEXT("fill_%d"),FMath::Max(0,Spent-1)));
            Audio->GunCue(Take(C,N),Gun,Bone,Tag(C.Group),float(Lead),Speaking);
        }
        void Cut(SteamSound::EGroup G,double Fade){Audio->GunStop(Tag(G),float(Fade));}
    };

    struct FView
    {
        const FKind& Kind;
        const SteamGun::FGun& Kit;
        explicit FView(const FKind& K):Kind(K),Kit(SteamGun::Kit(K.Slot)),Left(Kit.Shots){}
        TWeakObjectPtr<ATidePawn> Owner;
        TWeakObjectPtr<USkeletalMeshComponent> Gun;
        TWeakObjectPtr<UPoseableMeshComponent> Arms;
#if TORRID_FLEX_GUNS
        TUniquePtr<FFlexWear> Flex;        // the rebuilt hand drawn over Arms, which keep the pose
#endif
#if TORRID_SLEEVE_GUNS
        TUniquePtr<FSleeveWear> Cloth;     // the sleeve as cloth, when the player wears it
#endif
        // Once the arms' pose and visibility are final for the frame.
        void Follow(double Dt)
        {
#if TORRID_SLEEVE_GUNS
            if(Cloth)Cloth->Tick(Arms.Get(),Dt);
#endif
#if TORRID_FLEX_GUNS
            if(Flex)Flex->Tick(Arms.Get());
#endif
        }
        TArray<TWeakObjectPtr<USkeletalMeshComponent>> Sleeves;
        TMap<FName,TStrongObjectPtr<UAnimSequence>> Clips;
        TArray<FTransform> GunBind,ArmBind;
        FQuat GunFix=FQuat::Identity,Facing=FQuat::Identity;
        int32 ClipBone=INDEX_NONE,Steam=-1;
        // Which move each arm bone follows. Fingers and arm segments first, then whatever hangs from them.
        TArray<int32> Follows;
        SteamGun::FKick Kick;
        SteamSound::FHands Sound;
        bool Voiced=false;
        SteamMove::FCarry Carry;
        float Time=0,Shot=9;
        double Since=9; // s since it was last taken in hand
        bool Clouds=false; // GunFX draws the steam, so the plain exhaust rests
        bool Handy=false; // it was in hand a frame ago
        int32 Left;
        bool FromPlayer=false;
        static constexpr int32 ArmParts=6,PerSide=ArmParts+SteamGun::FingerCount;

        bool Begin(ATidePawn* P)
        {
            const FString Folder=FString(TEXT("/Game/Workshop/Armoury/"))+Kind.Name+TEXT("/"),Model=FString(TEXT("SK_"))+Kind.Name;
            if(!FPackageName::DoesPackageExist(Folder+Model))return false;
            auto* Mesh=LoadObject<USkeletalMesh>(nullptr,*(Folder+Model+TEXT(".")+Model));
            if(!Mesh)return false;
            TArray<FString> Names={TEXT("Idle"),TEXT("Dry")};
            for(int32 I=1;I<=Kit.Shots;++I){Names.Add(FString::Printf(TEXT("Fire_%d"),I));Names.Add(FString::Printf(TEXT("Reload_%d"),I));}
            for(int32 I=0;I<=Kit.Shots;++I)
                if(const FString Name=FString::Printf(TEXT("Equip_%d"),I);FPackageName::DoesPackageExist(FString::Printf(TEXT("%sA_%s_%s"),*Folder,Kind.Name,*Name)))Names.Add(Name);
            for(const FString& Name:Names)
            {
                auto* Clip=LoadObject<UAnimSequence>(nullptr,*FString::Printf(TEXT("%sA_%s_%s.A_%s_%s"),*Folder,Kind.Name,*Name,Kind.Name,*Name));
                if(!Clip || Clip->GetSkeleton()!=Mesh->GetSkeleton())
                {
                    UE_LOG(LogTemp,Error,TEXT("TORRID PISTOL %s clip %s is missing or has another skeleton"),Kind.Name,*Name);
                    return false;
                }
                Clips.Add(FName(*Name),TStrongObjectPtr<UAnimSequence>(Clip));
            }
            // Read the barrel's direction and length from the bind pose, so a wrong import axis or scale is caught here.
            const auto& Ref=Mesh->GetRefSkeleton();
            const int32 Front=Ref.FindBoneIndex(TEXT("muzzle")),Rear=Ref.FindBoneIndex(Kind.Rear);
            ClipBone=Ref.FindBoneIndex(Kind.Carried);
            if(Front<0 || Rear<0 || ClipBone<0)return false;
            GunBind=BindPose(Mesh);
            const FVector Along=GunBind[Front].GetLocation()-GunBind[Rear].GetLocation();
            if(FMath::Abs(Along.Size2D()-Kind.Along.X)>.2 || FMath::Abs(Along.Z-Kind.Along.Z)>.2 || FMath::Abs(GunBind[Front].GetLocation().Size()-Kind.Muzzle.Size())>.2)
            {
                UE_LOG(LogTemp,Error,TEXT("TORRID PISTOL %s barrel is %s cm from %s to muzzle, expected %s"),Kind.Name,*Along.ToString(),Kind.Rear,*Kind.Along.ToString());
                return false;
            }
            GunFix=FQuat(FVector::UpVector,-FMath::Atan2(Along.Y,Along.X));
            Owner=P;
            auto* Part=NewObject<USkeletalMeshComponent>(P);
            Part->SetupAttachment(P->Eye);
            Part->SetSkeletalMesh(Mesh);
            Dress(Part);
            Part->SetAnimationMode(EAnimationMode::AnimationSingleNode);
            Part->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
            Part->SetForcedLOD(1);
            Part->RegisterComponent();
            Part->SetComponentTickEnabled(false); // posed below, once a frame, so the hand and the clip never part
            Part->PrestreamTextures(30.f,false);
            // The small mips mix neighbouring parts of the atlas, and brass knobs turn capsule green. Wait for the sharp ones.
            const double Began=FPlatformTime::Seconds();
            for(int32 I=0;I<Part->GetNumMaterials();++I)
            {
                TArray<UTexture*> Maps;
                if(auto* Look=Part->GetMaterial(I))Look->GetUsedTextures(Maps);
                for(UTexture* Map:Maps)if(auto* Flat=Cast<UTexture2D>(Map)){Flat->SetForceMipLevelsToBeResident(30.f);Flat->WaitForStreaming();}
            }
            UE_LOG(LogTemp,Display,TEXT("TORRID PISTOL %s surface ready in %.0f ms"),Kind.Name,1000*(FPlatformTime::Seconds()-Began));
            Gun=Part;
            if(P->Physics)Steam=P->Physics->Bind(*Model,Part,Part);
            FQuat Tilt;double Lift;
            if(Steam>=0)P->Physics->Sway(Steam,Tilt,Lift); // this file places the gun; the steam layer must not
            Reach(P);
            Voiced=P->Heard() && P->Sound && TorridSteamVoice(P,Kind.Slot);
            if(Voiced)EachTake(Kind.Slot!=0,[&](const FString& Name){P->Sound->GunWarm(Name);});
            UE_LOG(LogTemp,Display,TEXT("TORRID PISTOL %s %d bones %d clips yaw %.1f steam %d arms %d sleeves %d"),
                Kind.Name,Part->GetNumBones(),Clips.Num(),GunFix.Rotator().Yaw,Steam,int(Arms.IsValid()),Sleeves.Num());
            if(auto* Pair=Arms.Get())UE_LOG(LogTemp,Display,TEXT("TORRID PISTOL hands %s%s"),*GetNameSafe(Pair->GetSkinnedAsset()),FromPlayer?TEXT(" as the player wears them"):TEXT(""));
            for(auto& C:Sleeves)if(C.IsValid())UE_LOG(LogTemp,Display,TEXT("TORRID PISTOL sleeve %s"),*GetNameSafe(C->GetSkeletalMeshAsset()));
            return true;
        }
        static void Dress(USkinnedMeshComponent* Part)
        {
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetGenerateOverlapEvents(false);
            Part->SetCanEverAffectNavigation(false);
            Part->SetCastShadow(false);
            Part->SetBoundsScale(3.f);
            Part->SetVisibility(false);
        }
        // The same skin and sleeves the player already wears, with the materials they carry now.
        void Reach(ATidePawn* P)
        {
            UPoseableMeshComponent* Worn=nullptr;
            TArray<UPoseableMeshComponent*> Posed;P->GetComponents(Posed);
            for(auto* C:Posed)if(C->GetFName()==TEXT("WorkshopHands"))Worn=C;
            USkeletalMesh* Skin=Worn?Cast<USkeletalMesh>(Worn->GetSkinnedAsset()):nullptr;
            auto Load=[](const TCHAR* Folder,const TCHAR* Name)->USkeletalMesh*
            {
                const FString Path=FString::Printf(TEXT("/%s/SK_%s"),Folder,Name);
                return FPackageName::DoesPackageExist(Path)?LoadObject<USkeletalMesh>(nullptr,*(Path+TEXT(".SK_")+Name)):nullptr;
            };
            // The grips are fitted to the Thenar hands. They share Nacre's bones and bind pose, so the older hands still
            // hold the gun, with their thinner palm a little off it.
            // Hand and sleeve come together, from their own content plugin, or not at all: Thenar's forearm cuts through a
            // sleeve that was not refitted to it.
            TArray<USkeletalMeshComponent*> Pieces;P->GetComponents(Pieces);
            // The cloth sleeve has bones the hands lack, so a copy of it leads it and hangs from the hands: see SleeveWear.inl.
            auto Clothed=[](const USkeletalMeshComponent* C){return C && C->GetSkeletalMeshAsset() && C->GetSkeletalMeshAsset()->GetName()==TEXT("SK_CuffsArm");};
            Pieces.RemoveAll([&](const USkeletalMeshComponent* C)
            {
                if(!Worn || !C->GetSkeletalMeshAsset())return true;
                const USkinnedMeshComponent* Lead=C->LeaderPoseComponent.Get();
                return Lead!=Worn && !(Lead && Clothed(C) && Lead->GetAttachParent()==Worn);
            });
            auto Fitted=[&](const USkeletalMeshComponent* C)->USkeletalMesh*
            {
                const FString Name=C?C->GetSkeletalMeshAsset()->GetName():FString(TEXT("SK_Tessera"));
                if(Name==TEXT("SK_CuffsArm"))return Load(TEXT("ThenarHands/Bracer"),TEXT("CuffsBracer")); // the same sleeve on the hands' own bones, for Cloth to replace
                if(Name.EndsWith(TEXT("Thenar")) || Name==TEXT("SK_CuffsBracer"))return C->GetSkeletalMeshAsset();
                return Name==TEXT("SK_Tessera")?Load(TEXT("ThenarHands/Sleeve"),TEXT("TesseraThenar")):Name==TEXT("SK_Rigger_Cuffs")?Load(TEXT("ThenarHands/Sleeve"),TEXT("CuffsThenar")):nullptr;
            };
            const bool Fits=Worn?!Pieces.ContainsByPredicate([&](const USkeletalMeshComponent* C){return !Fitted(C);}):Fitted(nullptr)!=nullptr;
            USkeletalMesh* const Full=Fits?Load(TEXT("ThenarHands/Hand"),TEXT("Thenar")):nullptr;
            if(Full)Skin=Full;
            if(!Skin)Skin=Load(TEXT("Game/Workshop/Rill/Nacre"),TEXT("Nacre"));
            if(!Skin)Skin=Load(TEXT("Game/Workshop/Rill/Ember"),TEXT("Ember"));
            if(!Skin)return;
            const auto& Ref=Skin->GetRefSkeleton();
            ArmBind=BindPose(Skin);
            const int32 L=Ref.FindBoneIndex(TEXT("hand_L")),R=Ref.FindBoneIndex(TEXT("hand_R"));
            if(L<0 || R<0)return;
            const FVector Across=ArmBind[R].GetLocation()-ArmBind[L].GetLocation();
            Facing=FQuat(FVector::UpVector,UE_DOUBLE_HALF_PI-FMath::Atan2(Across.Y,Across.X));
            Follows.Init(INDEX_NONE,Ref.GetNum());
            const TCHAR* const Parts[]={TEXT("clavicle"),TEXT("upperarm"),TEXT("lowerarm"),TEXT("twist_01"),TEXT("twist_02"),TEXT("hand")};
            for(int32 Side=0;Side<2;++Side)
            {
                const TCHAR* End=Side?TEXT("_L"):TEXT("_R");
                const auto& Bind=Side?SteamGun::Bind_L:SteamGun::Bind_R;
                for(int32 I=0;I<PerSide;++I)
                {
                    const FString Name=(I<ArmParts?FString(Parts[I]):FString(ANSI_TO_TCHAR(SteamGun::Fingers[I-ArmParts])))+End;
                    const int32 Bone=Ref.FindBoneIndex(FName(*Name));
                    if(Bone==INDEX_NONE){UE_LOG(LogTemp,Error,TEXT("TORRID PISTOL arms have no bone %s"),*Name);return;}
                    Follows[Bone]=Side*PerSide+I;
                    const int32 Joint=I==1?0:I==2?1:I==5?2:-1;
                    if(Joint<0)continue;
                    // The grip was fitted on this exact bind pose. Any other would put the fingers through the gun.
                    const FVector Is=Facing.RotateVector(ArmBind[Bone].GetLocation()),Was=Flip(Bind[Joint]);
                    if(!Is.Equals(Was,.3)){UE_LOG(LogTemp,Error,TEXT("TORRID PISTOL %s binds at %s, the grip expects %s"),*Name,*Is.ToString(),*Was.ToString());return;}
                }
            }
            for(int32 I=0;I<Follows.Num();++I)
                if(const int32 Up=Ref.GetParentIndex(I);Follows[I]==INDEX_NONE && Up!=INDEX_NONE)Follows[I]=Follows[Up];
            auto* Pair=NewObject<UPoseableMeshComponent>(P);
            Pair->SetSkinnedAssetAndUpdate(Skin);
            Pair->SetupAttachment(P->Eye);
            Dress(Pair);
            Pair->SetBoundsScale(ReachEye(Skin));
            Pair->SetRelativeLocationAndRotation(FVector::ZeroVector,Facing);
            Pair->RegisterComponent();
            if(Pair->BoneSpaceTransforms.Num()!=Ref.GetNum()){Pair->DestroyComponent();return;}
            // Thenar has its own normal and roughness maps. The older hands' material would put their surface on its shape.
            if(Worn && Worn->GetSkinnedAsset()==Skin)for(int32 I=0;I<Worn->GetNumMaterials();++I)Pair->SetMaterial(I,Worn->GetMaterial(I));
            Pair->PrestreamTextures(30.f,false);
            Arms=Pair;FromPlayer=Worn!=nullptr;
#if TORRID_FLEX_GUNS
            Flex=MakeUnique<FFlexWear>();
            Flex->Begin(P,Pair);           // keeps the plain hand when the mesh is missing or with -PlainHands
#endif
            auto Sleeve=[&](USkeletalMesh* Mesh,const USkeletalMeshComponent* Source)
            {
                if(!Mesh || Mesh->GetSkeleton()!=Skin->GetSkeleton())return;
                auto* Piece=NewObject<USkeletalMeshComponent>(P);
                Piece->SetupAttachment(Pair);
                Piece->SetSkeletalMesh(Mesh);
                Dress(Piece);
                Piece->bUseAttachParentBound=true; // drawn whenever the hands are, or a narrow lens leaves a bare stump
                Piece->RegisterComponent();
                auto Dye=[&](){for(int32 I=0;I<Source->GetNumMaterials();++I)Piece->SetMaterial(I,Source->GetMaterial(I));};
                if(Source && !Clothed(Source))Dye();
                Piece->SetLeaderPoseComponent(Pair);
#if TORRID_SLEEVE_GUNS
                if(Clothed(Source))
                {
                    Cloth=MakeUnique<FSleeveWear>();
                    Cloth->Begin(P,Pair,Piece); // keeps the plain bracer when it can't
                    if(Clothed(Piece))Dye();else Cloth.Reset();
                }
#endif
                Sleeves.Add(Piece);
            };
            if(Worn)for(auto* C:Pieces)Sleeve(Full?Fitted(C):C->GetSkeletalMeshAsset(),C);
            else Sleeve(Full?Fitted(nullptr):Load(TEXT("Game/Workshop/Tessera"),TEXT("Tessera")),nullptr);
        }
        // From the mesh to the gun as it is held: X ahead, and at its size.
        FTransform Sized(const FQuat& Turn)const{return FTransform(Turn,FVector::ZeroVector,FVector(Kit.Size));}
        void DropArms()
        {
            for(auto& C:Sleeves)if(C.IsValid())C->DestroyComponent();
            Sleeves.Reset();
#if TORRID_SLEEVE_GUNS
            if(Cloth && Cloth->Leader.IsValid())Cloth->Leader->DestroyComponent();
            Cloth.Reset();
#endif
#if TORRID_FLEX_GUNS
            if(Flex && Flex->Worn.IsValid())Flex->Worn->DestroyComponent();
            Flex.Reset();
#endif
            if(Arms.IsValid())Arms->DestroyComponent();
            Arms.Reset();
        }
        // The character has arms of their own in third person.
        void Show(bool On,bool Bare=false)
        {
            auto Set=[&On](USceneComponent* C){if(C && C->IsVisible()!=On)C->SetVisibility(On);};
            Set(Gun.Get());
            On=On&&!Bare;
            Set(Arms.Get());
            for(auto& C:Sleeves)Set(C.Get());
        }
        void Play(const FString& Name,double Seconds)
        {
            auto* Clip=Clips.FindChecked(FName(*Name)).Get();
            auto* C=Gun.Get();
            if(C->GetSingleNodeInstance()==nullptr || C->AnimationData.AnimToPlay!=Clip)C->SetAnimation(Clip);
            C->SetPosition(float(FMath::Clamp(Seconds,0.,double(Clip->GetPlayLength()))),false);
            C->TickAnimation(0.f,false);
            C->RefreshBoneTransforms();
        }
        void Pose(const SteamGun::M& Grip,const SteamGun::M& Rail,double Press,double Load)
        {
            using namespace SteamGun;
            auto* C=Arms.Get();
            if(!C)return;
            FTransform Move[2*PerSide];
            const M Near=Grip*Mix(Kit.Grip.Hand,Kit.Press.Hand,Press),Far=LeftHand(Kit,Grip,Rail,Load);
            const FArm Solved[]={Arm(Bind_R,Near,true,Elbow(Kit,Load)),Arm(Bind_L,Far,false,ElbowLeft)};
            for(int32 Side=0;Side<2;++Side)
            {
                const FArm& A=Solved[Side];
                const M* const Parts[]={&A.Clavicle,&A.Upper,&A.Lower,&A.Twist1,&A.Twist2,&A.Hand};
                for(int32 I=0;I<ArmParts;++I)Move[Side*PerSide+I]=Flip(*Parts[I]);
                for(int32 I=0;I<FingerCount;++I)
                    Move[Side*PerSide+ArmParts+I]=Flip(A.Hand*(Side?LeftFinger(Kit,I,Load):Mix(Kit.Grip.Fingers[I],Kit.Press.Fingers[I],Press)));
            }
            // No reload, no left arm: park it behind the eye.
            if(Load<=0 || Kit.Dry(Load))
                for(int32 I=0;I<PerSide;++I)Move[PerSide+I]=FTransform(FVector(-120,0,-80));
            const FTransform Out(Facing),In=Out.Inverse();
            const auto& Ref=C->GetSkinnedAsset()->GetRefSkeleton();
            TArray<FTransform> Whole;Whole.SetNum(ArmBind.Num());
            for(int32 I=0;I<Whole.Num();++I)
            {
                Whole[I]=Follows[I]==INDEX_NONE?ArmBind[I]:ArmBind[I]*Out*Move[Follows[I]]*In;
                const int32 Up=Ref.GetParentIndex(I);
                C->BoneSpaceTransforms[I]=Up==INDEX_NONE?Whole[I]:Whole[I].GetRelativeTransform(Whole[Up]);
            }
            C->MarkRefreshTransformDirty();
            C->RefreshBoneTransforms();
            C->MarkRenderDynamicDataDirty();
        }
        bool Draw(ATidePawn* P,const FVector& At,const FRotator& Angle,FVector& Muzzle)
        {
            using namespace SteamGun;
            const auto& B=P->Bell;
            const auto& Weight=SteamMove::Body(Kind.Slot);
            const bool Live=B.Active && B.Result==0,Mine=B.Weapon==Kind.Slot;
            // While one is put away the other waits.
            const bool On=Live && SteamMove::InHand(B.Held,B.Weapon,B.Swap)==Kind.Slot;
            const int32 Rounds=Kind.Slot?B.Drum:B.Clip;
            // A new trial starts its own clock.
            if(B.Time<Time){Time=B.Time;Kick=FKick();if(Voiced){FSink To{P->Sound,Gun.Get(),0,false};Sound.Halt(To,true);}Sound=SteamSound::FHands();Shot=9;Since=9;Handy=false;Carry=SteamMove::FCarry();Left=Rounds;if(Arms.IsValid() && !FromPlayer){DropArms();Reach(P);}}
            const double Dt=FMath::Clamp(double(B.Time-Time),0.,.25);
            Time=B.Time;
            Shot=FMath::Min(9.f,Shot+float(Dt));
            Kick.Step(Dt);
            Since=On && Mine && !Handy?(B.Swap>0?Weight.Rise-B.Swap:9.):Since+Dt;
            Handy=On && Mine;
            const bool Outside=ThirdPerson::Showing(P);
            Show(On,Outside);
            const bool Fired=Rounds<Left,Filled=Rounds>Left;
            if(Fired)
            {
                Kick.Shot(Kit);Carry.Shot(Weight);Shot=0;
                if(P->Physics && Steam>=0 && On && !Clouds)P->Physics->Pulse(Steam,1.);
            }
            Left=Rounds;
            if(Voiced)
            {
                // Silent in the automated tests, like every other sound of the trial: see Voiced in Begin.
                FSink To{P->Sound,Gun.Get(),Kit.Shots-Rounds,B.Baker.Speaking(B.Time)};
                Sound.Step(To,Kit,Kind.Slot!=0,On && Mine,Live,Fired,Filled,Dt,Shot,B.Load);
            }
            if(!On){Follow(Dt);return false;}
            const double Load=B.Load,Seconds=ClipTime(Kit,Load);
            const bool Dry=Kit.Dry(Load);
            const int32 Used=Kit.Shots-Rounds;
            double Press=0;
            if(Dry)
            {
                const double T=Kit.LoadSeconds()+Kit.ClickSeconds-Load;
                Play(TEXT("Dry"),T);Press=Ease(T,0,.035)*(1-Ease(T,.12,.2));
            }
            else if(Load>0)Play(FString::Printf(TEXT("Reload_%d"),FMath::Clamp(Used,1,Kit.Shots)),FMath::Max(0.,Seconds));
            else if(const FString Name=FString::Printf(TEXT("Equip_%d"),Used);Since<.75 && Shot>Since && Clips.Contains(FName(*Name)))Play(Name,Since);
            else if(Used>0)
            {
                // The clip pulls the trigger first; the rules fire at once, so start at the shot. It ends holding the spent glass.
                Play(FString::Printf(TEXT("Fire_%d"),Used),Kit.FireLead+Shot);Press=1-Ease(Kit.FireLead+Shot,Kit.Interval*.72,Kit.Interval+.03);
            }
            else Play(TEXT("Idle"),FMath::Fmod(double(B.Time),2.));
            SteamMove::FLook Look;
            Look.Dt=Dt;Look.Pitch=P->View.Pitch;Look.Yaw=P->View.Yaw;Look.Walked=B.Walked;Look.Steps=ViewHands::Player().Steps;Look.Still=P->Prefs[3]!=0;
            M Worn=Carry.Step(Weight,Look,Kit.Palm,Leaning(Kit,Load));
            if(Load>0 && !Dry)Worn=Worn*SteamMove::Worked(Weight,Seconds,Kit.LeanTo,Kit.Palm);
            const M Raise=Mine?SteamMove::Raised(Weight,Since):SteamMove::Lowered(Weight,1-(B.Swap-SteamMove::Rise(B.Weapon))/Weight.Drop);
            const M Grip=SteamGun::Gun(Kit,Load,Kick,Raise,Worn);
            const FTransform Held=Flip(Grip);
            auto* C=Gun.Get();
            FTransform World=Held*FTransform(Angle,At);
            if(C->IsUsingAbsoluteLocation()!=Outside){C->SetAbsolute(Outside,Outside,false);C->SetCastShadow(Outside);}
            if(!Outside)C->SetRelativeTransform(Sized(GunFix)*Held);
            // How far the clip has carried the ampoule rail from its seat, in the gun's own frame and at its size in the hand.
            const FTransform Fix(GunFix);
            FTransform Rail=Fix.Inverse()*GunBind[ClipBone].Inverse()*C->GetSocketTransform(Kind.Carried,RTS_Component)*Fix;
            Rail.ScaleTranslation(Kit.Size); // component space is the model's own size
            if(Outside)
            {
                ThirdPerson::FDrawn Now;
                Now.Held.Weapon=Kind.Slot;Now.Held.Load=Load;Now.Held.Raise=Raise;Now.Held.Worn=Worn;Now.Held.Press=Press;
                Now.Held.Kick=Kick;Now.Held.Rail=Flip(Rail);
                Now.Fired=Fired;Now.Part=C;Now.Fix=Sized(GunFix);
                ThirdPerson::Carry(P,Now,World);
                C->SetWorldTransform(Sized(GunFix)*World);
            }
            else Pose(Grip,Flip(Rail),Press,Load);
            Follow(Dt);
            Muzzle=World.TransformPosition(Kind.Muzzle*Kit.Size);
            if(P->Physics && Steam>=0)
            {
                TideRig::FDrive Drive;Drive.Work=Clouds?0:.6; // steady below the relief valve, see Config/TidePhysics.json
                P->Physics->Drive(Steam,Drive);
            }
            FGunLook Seen;
            Seen.Gun=C;Seen.Fix=GunFix;Seen.Slot=Kind.Slot;Seen.Left=Marks(Kit,Load,Rounds);Seen.Fired=Used;
            Seen.Shot=Shot;Seen.Reload=Load>0&&!Dry?Seconds:-9;Seen.Clock=B.Time;Seen.Dt=float(Dt);
            Clouds=TorridGunFX(P,Seen);
            return true;
        }
    };
    constexpr int32 Count=UE_ARRAY_COUNT(Kinds);
    TUniquePtr<FView> Views[Count];
    TWeakObjectPtr<ATidePawn> Refused[Count];
    // Screen reflections drag streaks of the floor across the polished barrel. Nothing else in the square shows them, so
    // they rest while either gun is up and the camera gets its own setting back afterwards. One switch for both guns:
    // changing from one to the other must not save the rested setting as the camera's own.
    struct FMirror
    {
        TWeakObjectPtr<ATidePawn> Owner;
        bool Rested=false,Had=false;
        float Was=0;
        void Rest(ATidePawn* P,bool On)
        {
            if(Owner.Get()!=P){Owner=P;Rested=false;}
            auto* Eye=P->Eye.Get();
            if(!Eye || On==Rested)return;
            auto& Lens=Eye->PostProcessSettings;
            if(On){Had=Lens.bOverride_ScreenSpaceReflectionIntensity;Was=Lens.ScreenSpaceReflectionIntensity;}
            Lens.bOverride_ScreenSpaceReflectionIntensity=On||Had;
            Lens.ScreenSpaceReflectionIntensity=On?0.f:Was;
            Rested=On;
        }
    } Mirror;
}

bool TorridSteamVoice(const ATidePawn* P,int32 Weapon)
{
    using namespace SteamPistol;
    static int8 Known[Count]={-1,-1};
    for(int32 I=0;I<Count;++I)
    {
        if(Kinds[I].Slot!=Weapon)continue;
        if(Refused[I].Get()==P)return false;
        if(Known[I]<0)
        {
            int32 Missing=0;
            EachTake(Weapon!=0,[&](const FString& Name){Missing+=!FPaths::FileExists(FPaths::ProjectContentDir()/TEXT("AudioSource")/(Name+TEXT(".wav")));});
            const bool Drawn=!FParse::Param(FCommandLine::Get(),TEXT("OldStarling")) && FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/Workshop/Armoury/%s/SK_%s"),Kinds[I].Name,Kinds[I].Name));
            Known[I]=Drawn && !Missing;
            UE_LOG(LogTemp,Display,TEXT("TORRID PISTOL %s sounds: %s, %d files missing"),Kinds[I].Name,Known[I]?TEXT("one for each part"):TEXT("one for each action"),Missing);
        }
        return Known[I]>0;
    }
    return false;
}

bool TorridSteamClouds(const ATidePawn* P,int32 Weapon)
{
    using namespace SteamPistol;
    for(int32 I=0;I<Count;++I)if(Kinds[I].Slot==Weapon)return Views[I] && Views[I]->Owner.Get()==P && Views[I]->Clouds;
    return false;
}

bool TorridSteamPistol(ATidePawn* P,const FVector& At,const FRotator& Angle,FVector& Muzzle)
{
    using namespace SteamPistol;
    // The clips are held strongly, so let go before the engine takes its objects down.
    [[maybe_unused]] static const FDelegateHandle Closing=FCoreDelegates::OnPreExit.AddLambda([](){for(auto& V:Views)V.Reset();});
    static const bool Older=FParse::Param(FCommandLine::Get(),TEXT("OldStarling"));
    bool Drawn=false;
    for(int32 I=0;I<Count;++I)
    {
        auto& View=Views[I];
        if(!View || View->Owner.Get()!=P || !View->Gun.IsValid())
        {
            // A gun is made when it is first picked up. Both are drawn every frame after that, so the other one hides itself.
            if(!P->Bell.Active || P->Bell.Weapon!=Kinds[I].Slot || Refused[I].Get()==P)continue;
            View=MakeUnique<FView>(Kinds[I]);
            if(Older || !P->Eye || !View->Begin(P)){View.Reset();Refused[I]=P;continue;}
            View->Time=P->Bell.Time;View->Left=Kinds[I].Slot?P->Bell.Drum:P->Bell.Clip;
        }
        Drawn|=View->Draw(P,At,Angle,Muzzle);
    }
    static float Then=0;
    TorridGunAir(P,FMath::Clamp(P->Bell.Time-Then,0.f,.1f));Then=P->Bell.Time;
    if(P->Heard())TorridShotSound(P);
    Mirror.Rest(P,Drawn);
    return Drawn;
}
