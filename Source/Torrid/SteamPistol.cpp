// The Black Lacquer steam pistol in the player's hands: weapon slot 0 of the clock trial.
//
// The rules (six ampoules, reload, damage) live in ATidePawn::BellStep. This file only draws them, so a build
// without the pistol's assets keeps the older floating shape and plays the same. The arms are a second pair in
// their own component. The everyday hands hide themselves during the trial and are only read here, never changed.
#include "SteamPistol.h"
#include "Tide.h"
#include "TidePhysics.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "UObject/StrongObjectPtr.h"

namespace SteamPistol
{
    const TCHAR* const Folder=TEXT("/Game/Workshop/Armoury/BlackLacquer/");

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

    struct FView
    {
        TWeakObjectPtr<ATidePawn> Owner;
        TWeakObjectPtr<USkeletalMeshComponent> Gun;
        TWeakObjectPtr<UPoseableMeshComponent> Arms;
        TArray<TWeakObjectPtr<USkeletalMeshComponent>> Sleeves;
        TMap<FName,TStrongObjectPtr<UAnimSequence>> Clips;
        TArray<FTransform> GunBind,ArmBind;
        FQuat GunFix=FQuat::Identity,Facing=FQuat::Identity;
        int32 ClipBone=INDEX_NONE,Steam=-1;
        // Which move each arm bone follows. Fingers and arm segments first, then whatever hangs from them.
        TArray<int32> Follows;
        SteamGun::FKick Kick;
        float Time=0,Shot=9;
        int32 Left=SteamGun::Shots;
        bool FromPlayer=false,Matte=false,HadMirror=false;
        float Mirror=0;
        static constexpr int32 ArmParts=6,PerSide=ArmParts+SteamGun::FingerCount;

        bool Begin(ATidePawn* P)
        {
            if(!FPackageName::DoesPackageExist(FString(Folder)+TEXT("SK_BlackLacquer")))return false;
            auto* Mesh=LoadObject<USkeletalMesh>(nullptr,*(FString(Folder)+TEXT("SK_BlackLacquer.SK_BlackLacquer")));
            if(!Mesh)return false;
            TArray<FString> Names={TEXT("Idle"),TEXT("Dry")};
            for(int32 I=1;I<=SteamGun::Shots;++I){Names.Add(FString::Printf(TEXT("Fire_%d"),I));Names.Add(FString::Printf(TEXT("Reload_%d"),I));}
            for(const FString& Name:Names)
            {
                auto* Clip=LoadObject<UAnimSequence>(nullptr,*FString::Printf(TEXT("%sA_BlackLacquer_%s.A_BlackLacquer_%s"),Folder,*Name,*Name));
                if(!Clip || Clip->GetSkeleton()!=Mesh->GetSkeleton())
                {
                    UE_LOG(LogTemp,Error,TEXT("TORRID PISTOL clip %s is missing or has another skeleton"),*Name);
                    return false;
                }
                Clips.Add(FName(*Name),TStrongObjectPtr<UAnimSequence>(Clip));
            }
            // Read the barrel's direction and length from the bind pose, so a wrong import axis or scale is caught here.
            const auto& Ref=Mesh->GetRefSkeleton();
            const int32 Front=Ref.FindBoneIndex(TEXT("muzzle")),Rear=Ref.FindBoneIndex(TEXT("striker"));
            ClipBone=Ref.FindBoneIndex(TEXT("clip"));
            if(Front<0 || Rear<0 || ClipBone<0)return false;
            GunBind=BindPose(Mesh);
            const FVector Along=GunBind[Front].GetLocation()-GunBind[Rear].GetLocation();
            if(FMath::Abs(Along.Size()-22.55)>.2 || FMath::Abs(Along.Z)>.2 || FMath::Abs(GunBind[Front].GetLocation().Size()-18.)>.2)
            {
                UE_LOG(LogTemp,Error,TEXT("TORRID PISTOL barrel is %s cm from striker to muzzle, expected 22.55 level"),*Along.ToString());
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
            Gun=Part;
            if(P->Physics)Steam=P->Physics->Bind(TEXT("SK_BlackLacquer"),Part,Part);
            if(Steam>=0)
            {
                // The steam layer hides vapour within 60 cm of the eye and thins it out to 2.5 m, so the jet at the
                // muzzle hardly shows. This wider puff opens just past that, where the player can see the shot.
                TideRig::FPort Puff;Puff.Kind=TideRig::FPort::Exhaust;
                Puff.At=FVector(.5,0,0);Puff.Dir=FVector::ForwardVector;
                Puff.Rate=46;Puff.Size=.08;Puff.Speed=6.5;Puff.Life=.75;Puff.Spread=.2;
                P->Physics->AddPort(Steam,Puff);
            }
            FQuat Tilt;double Lift;
            if(Steam>=0)P->Physics->Sway(Steam,Tilt,Lift); // this file places the gun; the steam layer must not
            Reach(P);
            UE_LOG(LogTemp,Display,TEXT("TORRID PISTOL %d bones %d clips yaw %.1f steam %d arms %d sleeves %d"),
                Part->GetNumBones(),Clips.Num(),GunFix.Rotator().Yaw,Steam,int(Arms.IsValid()),Sleeves.Num());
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
            for(const TCHAR* Name:{TEXT("Nacre"),TEXT("Ember")})
                if(const FString Path=FString::Printf(TEXT("/Game/Workshop/Rill/%s/SK_%s"),Name,Name);!Skin && FPackageName::DoesPackageExist(Path))
                    Skin=LoadObject<USkeletalMesh>(nullptr,*(Path+TEXT(".SK_")+Name));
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
            Pair->SetRelativeLocationAndRotation(FVector::ZeroVector,Facing);
            Pair->RegisterComponent();
            if(Pair->BoneSpaceTransforms.Num()!=Ref.GetNum()){Pair->DestroyComponent();return;}
            if(Worn)for(int32 I=0;I<Worn->GetNumMaterials();++I)Pair->SetMaterial(I,Worn->GetMaterial(I));
            Pair->PrestreamTextures(30.f,false);
            Arms=Pair;FromPlayer=Worn!=nullptr;
            auto Sleeve=[&](USkeletalMesh* Mesh,const USkeletalMeshComponent* Source)
            {
                if(!Mesh || Mesh->GetSkeleton()!=Skin->GetSkeleton())return;
                auto* Piece=NewObject<USkeletalMeshComponent>(P);
                Piece->SetupAttachment(Pair);
                Piece->SetSkeletalMesh(Mesh);
                Dress(Piece);
                Piece->RegisterComponent();
                if(Source)for(int32 I=0;I<Source->GetNumMaterials();++I)Piece->SetMaterial(I,Source->GetMaterial(I));
                Piece->SetLeaderPoseComponent(Pair);
                Sleeves.Add(Piece);
            };
            if(Worn)
            {
                TArray<USkeletalMeshComponent*> Pieces;P->GetComponents(Pieces);
                for(auto* C:Pieces)if(C->LeaderPoseComponent.Get()==Worn)Sleeve(C->GetSkeletalMeshAsset(),C);
            }
            else if(FPackageName::DoesPackageExist(TEXT("/Game/Workshop/Tessera/SK_Tessera")))
                Sleeve(LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Tessera/SK_Tessera.SK_Tessera")),nullptr);
        }
        void DropArms()
        {
            for(auto& C:Sleeves)if(C.IsValid())C->DestroyComponent();
            Sleeves.Reset();
            if(Arms.IsValid())Arms->DestroyComponent();
            Arms.Reset();
        }
        void Show(bool On)
        {
            auto Set=[On](USceneComponent* C){if(C && C->IsVisible()!=On)C->SetVisibility(On);};
            Set(Gun.Get());Set(Arms.Get());
            for(auto& C:Sleeves)Set(C.Get());
            // Screen reflections drag streaks of the floor across the polished barrel. Nothing else in the square shows
            // them, so they rest while the pistol is up and the camera gets its own setting back afterwards.
            if(auto* Eye=Owner.IsValid()?Owner->Eye.Get():nullptr;Eye && On!=Matte)
            {
                auto& Lens=Eye->PostProcessSettings;
                if(On){HadMirror=Lens.bOverride_ScreenSpaceReflectionIntensity;Mirror=Lens.ScreenSpaceReflectionIntensity;}
                Lens.bOverride_ScreenSpaceReflectionIntensity=On||HadMirror;
                Lens.ScreenSpaceReflectionIntensity=On?0.f:Mirror;
                Matte=On;
            }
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
            const M Near=Grip*Mix(GripHand,PressHand,Press),Far=LeftHand(Grip,Rail,Load);
            const FArm Solved[]={Arm(Bind_R,Near,true),Arm(Bind_L,Far,false)};
            for(int32 Side=0;Side<2;++Side)
            {
                const FArm& A=Solved[Side];
                const M* const Parts[]={&A.Clavicle,&A.Upper,&A.Lower,&A.Twist1,&A.Twist2,&A.Hand};
                for(int32 I=0;I<ArmParts;++I)Move[Side*PerSide+I]=Flip(*Parts[I]);
                for(int32 I=0;I<FingerCount;++I)
                    Move[Side*PerSide+ArmParts+I]=Flip(A.Hand*(Side?PinchFingers[I]:Mix(GripFingers[I],PressFingers[I],Press)));
            }
            // No reload, no left arm: park it behind the eye.
            if(Load<=0 || Load>LoadSeconds)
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
        bool Draw(ATidePawn* P,const FVector& At,const FRotator& Angle,double Bob,FVector& Muzzle)
        {
            using namespace SteamGun;
            const auto& B=P->Bell;
            const bool On=B.Active && B.Result==0 && B.Weapon==0;
            // A new trial starts its own clock.
            if(B.Time<Time){Time=B.Time;Kick=FKick();Shot=9;Left=B.Clip;if(Arms.IsValid() && !FromPlayer){DropArms();Reach(P);}}
            const double Dt=FMath::Clamp(double(B.Time-Time),0.,.25);
            Time=B.Time;
            Shot=FMath::Min(9.f,Shot+float(Dt));
            Kick.Step(Dt);
            Show(On);
            if(B.Clip<Left)
            {
                Kick.Shot();Shot=0;
                if(P->Physics && Steam>=0 && On)P->Physics->Pulse(Steam,1.);
            }
            Left=B.Clip;
            if(!On)return false;
            const double Load=B.Load,Seconds=ClipTime(Load);
            const bool Dry=Load>LoadSeconds;
            const int32 Used=Shots-B.Clip;
            double Press=0;
            if(Dry)
            {
                const double T=LoadSeconds+ClickSeconds-Load;
                Play(TEXT("Dry"),T);Press=Ease(T,0,.035)*(1-Ease(T,.12,.2));
            }
            else if(Load>0)Play(FString::Printf(TEXT("Reload_%d"),FMath::Clamp(Used,1,Shots)),FMath::Max(0.,Seconds));
            else if(Used>0)
            {
                // The clip pulls the trigger first; the rules fire at once, so start at the shot. It ends holding the spent glass.
                Play(FString::Printf(TEXT("Fire_%d"),Used),FireLead+Shot);Press=1-Ease(FireLead+Shot,.16,.24);
            }
            else Play(TEXT("Idle"),FMath::Fmod(double(B.Time),2.));
            const M Grip=SteamGun::Gun(Load,Kick,Ease(B.Swap,0,.24),{Bob*.35,0,Bob*.5});
            const FTransform Held=Flip(Grip);
            auto* C=Gun.Get();
            C->SetRelativeTransform(FTransform(GunFix)*Held);
            // How far the clip has carried the ampoule rail from its seat, in the gun's own frame.
            const FTransform Fix(GunFix);
            const FTransform Rail=Fix.Inverse()*GunBind[ClipBone].Inverse()*C->GetSocketTransform(TEXT("clip"),RTS_Component)*Fix;
            Pose(Grip,Flip(Rail),Press,Load);
            Muzzle=FTransform(Angle,At).TransformPosition(Held.TransformPosition(FVector(18,0,0)));
            if(P->Physics && Steam>=0)
            {
                TideRig::FDrive Drive;Drive.Work=.6; // steady below the relief valve, see Config/TidePhysics.json
                P->Physics->Drive(Steam,Drive);
            }
            return true;
        }
    };
    TUniquePtr<FView> View;
    TWeakObjectPtr<ATidePawn> Refused;
}

bool TorridSteamPistol(ATidePawn* P,const FVector& At,const FRotator& Angle,double Bob,FVector& Muzzle)
{
    using namespace SteamPistol;
    if(View && View->Owner.Get()==P && View->Gun.IsValid())return View->Draw(P,At,Angle,Bob,Muzzle);
    if(!P->Bell.Active || Refused.Get()==P)return false;
    static const bool Older=FParse::Param(FCommandLine::Get(),TEXT("OldStarling"));
    // The clips are held strongly, so let go before the engine takes its objects down.
    [[maybe_unused]] static const FDelegateHandle Closing=FCoreDelegates::OnPreExit.AddLambda([](){View.Reset();});
    View=MakeUnique<FView>();
    if(Older || !P->Eye || !View->Begin(P))
    {
        View.Reset();Refused=P;
        return false;
    }
    return View->Draw(P,At,Angle,Bob,Muzzle);
}
