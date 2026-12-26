// Oakum's coat worn as real cloth. The solver is OakumCoatCloth.h, which holds no engine types.
// This file only carries poses in and bones out. Off unless the game is started with -CoatCloth.
//
// The coat is its own skinned mesh: the body's bones by name, then coat_000 to coat_NNN, one for each particle.
// Its measured cage, OakumCoat.cage, lies beside it in the content-only plugin, because both are made from the art.
#include "OakumCoatCloth.h"
#include "PlayerOutfit.inl"
struct FPlayerCoat
{
    TWeakObjectPtr<UPoseableMeshComponent> Skirt;
    TStrongObjectPtr<UMaterialInterface> Waist;   // the torso without sleeves, for looking down
    TUniquePtr<OakumCoat::Cloth> Cloth;
    FPlayerOutfit Outfit;         // the new upper coat and trousers, when they are imported
    TArray<int32> Body;           // for each bone of the coat: the same bone on the body, or -1
    TArray<int32> Particle;       // for each particle: its bone on the coat
    TArray<FTransform> Rest;      // component space, the pose the coat was cut in
    int32 Part[6]={-1,-1,-1,-1,-1,-1},Lower[2]={-1,-1},Hand[2]={-1,-1},Tip[2]={-1,-1};
    FTransform Cut[6];
    bool Outside=false,Fresh=false;   // Fresh: the view went in or out of him, where the body jumps to the game's position
    double Spent=0.,Worst=0.,Told=0.;int32 Frames=0;   // seconds, for speed runs

    static bool Asked(){return FParse::Param(FCommandLine::Get(),TEXT("CoatCloth"));}
    // The cage was measured in Blender, where the other side is y. Mirror y on the way in and out.
    static OakumCoat::V3 In(const FVector& V){return {V.X,-V.Y,V.Z};}
    static FVector Out(const OakumCoat::V3& V){return FVector(V.x,-V.y,V.z);}
    static OakumCoat::Quat In(const FQuat& Q){return {-Q.X,Q.Y,-Q.Z,Q.W};}
    static FTransform Component(const TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,int32 Bone)
    {
        FTransform T=Pose[Bone];
        for(int32 J=Ref.GetParentIndex(Bone);J!=INDEX_NONE;J=Ref.GetParentIndex(J))T=T*Pose[J];
        return T;
    }
    bool Init(AActor* Owner,UPoseableMeshComponent* Legs)
    {
        if(!Asked()||!Legs)return false;
        const bool New=Outfit.Init(Owner,Legs);
        const TCHAR* Path=New?FPlayerOutfit::Skirt():TEXT("/OakumClockHelmet/Coat/SK_Rigger_CoatCloth");
        // An outfit whose skirt is cut differently, such as the long coat, brings a cage of its own.
        const FString Folder=FPaths::ProjectPluginsDir()/TEXT("OakumClockHelmet/Content"),Own=Folder/TEXT("Outfit/OakumCoat.cage");
        const FString Cage=New&&FPaths::FileExists(Own)?Own:Folder/TEXT("Coat/OakumCoat.cage");
        FString Text;
        auto* Mesh=FPackageName::DoesPackageExist(Path)?LoadObject<USkeletalMesh>(nullptr,*(FString(Path)+(New?TEXT(".SK_Rigger_CoatSkirt"):TEXT(".SK_Rigger_CoatCloth")))):nullptr;
        if(!Mesh||!FFileHelper::LoadFileToString(Text,*Cage))
        {
            UE_LOG(LogTemp,Error,TEXT("COAT cloth asked for, but its mesh or cage is missing. Keeping the old coat."));
            Outfit.Drop();
            return false;
        }
        Cloth=MakeUnique<OakumCoat::Cloth>();
        if(!Cloth->Load(TCHAR_TO_ANSI(*Text))||!Bind(Mesh->GetRefSkeleton(),Legs->GetSkinnedAsset()->GetRefSkeleton()))
        {
            UE_LOG(LogTemp,Error,TEXT("COAT cage doesn't fit its mesh or the body. Keeping the old coat."));
            Cloth.Reset();Outfit.Drop();return false;
        }
        auto* Piece=NewObject<UPoseableMeshComponent>(Owner);
        Piece->SetupAttachment(Legs);
        Piece->SetSkinnedAssetAndUpdate(Mesh);
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Piece->SetGenerateOverlapEvents(false);Piece->SetCanEverAffectNavigation(false);
        Piece->SetBoundsScale(2.f);Piece->SetCastShadow(false);Piece->RegisterComponent();
        Skirt=Piece;
        const TCHAR* Belly=TEXT("/OakumClockHelmet/Coat/M_CC_Waist");
        if(FPackageName::DoesPackageExist(Belly))Waist.Reset(LoadObject<UMaterialInterface>(nullptr,*(FString(Belly)+TEXT(".M_CC_Waist"))));
        UE_LOG(LogTemp,Display,TEXT("COAT cloth on, %d particles, %d bones"),Particle.Num(),Body.Num());
        return true;
    }
    bool Bind(const FReferenceSkeleton& Own,const FReferenceSkeleton& Lead)
    {
        const int32 Count=Own.GetNum(),Points=Cloth->Bones();
        Body.SetNum(Count);Rest.SetNum(Count);Particle.Init(-1,Points);
        for(int32 I=0;I<Count;++I)
        {
            Rest[I]=Component(Own.GetRefBonePose(),Own,I);
            const FString Name=Own.GetBoneName(I).ToString();
            Body[I]=Lead.FindBoneIndex(Own.GetBoneName(I));
            if(Body[I]>=0||!Name.StartsWith(TEXT("coat_")))continue;
            const int32 K=FCString::Atoi(*Name.Mid(5));
            // A coat bone must start where its particle does, or the wrong cage has been copied in.
            if(K<0||K>=Points||(Rest[I].GetTranslation()-Out(Cloth->RestAt(K))).Size()>.1)return false;
            Particle[K]=I;
        }
        for(int32 K:Particle)if(K<0)return false;
        const auto& Pose=Lead.GetRefBonePose();
        const TCHAR* Names[6]={TEXT("pelvis"),TEXT("spine"),TEXT("thigh_L"),TEXT("thigh_R"),TEXT("shin_L"),TEXT("shin_R")};
        for(int32 I=0;I<6;++I)
        {
            Part[I]=Lead.FindBoneIndex(FName(Names[I]));if(Part[I]<0)return false;
            Cut[I]=Component(Pose,Lead,Part[I]);
        }
        for(int32 I=0;I<2;++I)
        {
            Lower[I]=Lead.FindBoneIndex(FName(I?TEXT("lower_R"):TEXT("lower_L")));
            Hand[I]=Lead.FindBoneIndex(FName(I?TEXT("hand_R"):TEXT("hand_L")));
            Tip[I]=Lead.FindBoneIndex(FName(I?TEXT("digit2_2_R"):TEXT("digit2_2_L")));
            if(Lower[I]<0||Hand[I]<0||Tip[I]<0)return false;
        }
        return true;
    }
    // After every solver that moves the body, and after the build has resized it. Origin is where the body
    // stands in the world, which may trail the game's position (SettleSteps.h).
    void Solve(UPoseableMeshComponent* Legs,const FVector& Origin,double Dt,bool Reset,const FVector& Wind=FVector(0.,0.,0.))
    {
        if(!Cloth||!Skirt.IsValid()||!Legs)return;
        const double Start=FPlatformTime::Seconds();
        Outfit.Solve(Legs,Dt,Reset||Fresh);
        const auto& Lead=Legs->GetSkinnedAsset()->GetRefSkeleton();
        const auto& Pose=Legs->BoneSpaceTransforms;
        // The component also slides to show the boots in first person. The cloth must not feel that, so it uses the walker's own place.
        const FQuat Turn=Legs->GetComponentQuat();
        const FTransform World(Turn,Origin);
        OakumCoat::Pose Now[6];
        for(int32 I=0;I<6;++I)
        {
            const FTransform T=Component(Pose,Lead,Part[I])*World;
            const FQuat Q=(T.GetRotation()*Cut[I].GetRotation().Inverse()).GetNormalized();
            Now[I].Q=In(Q);Now[I].T=In(T.GetTranslation()-Q.RotateVector(Cut[I].GetTranslation()));
        }
        OakumCoat::V3 A[4],B[4];double Radius[4],Wide[4];
        for(int32 I=0;I<2;++I)
        {
            const FVector Elbow=(Component(Pose,Lead,Lower[I])*World).GetTranslation(),Wrist=(Component(Pose,Lead,Hand[I])*World).GetTranslation(),
                End=(Component(Pose,Lead,Tip[I])*World).GetTranslation();
            A[I*2]=In((Elbow+Wrist*2.)*(1./3.));B[I*2]=In(Wrist);Radius[I*2]=7.;Wide[I*2]=5.;   // cuff and bracer narrow towards the wrist
            A[I*2+1]=In(Wrist+(End-Wrist)*.2);B[I*2+1]=In(End);Radius[I*2+1]=Wide[I*2+1]=2.7;
        }
        Cloth->Arms(4,A,B,Radius,Wide);
        if(Reset||Fresh)Cloth->Reset(Now);else Cloth->Advance(Now,Dt,In(Wind));
        Fresh=false;

        auto& To=Skirt->BoneSpaceTransforms;
        const auto& Own=Skirt->GetSkinnedAsset()->GetRefSkeleton();
        if(To.Num()!=Body.Num())return;
        for(int32 I=0;I<Body.Num();++I)if(Body[I]>=0)To[I]=Pose[Body[I]];
        for(int32 K=0;K<Particle.Num();++K)
        {
            double M[3][3];Cloth->Turned(K,M);
            // Mirror the turn, then take it from the world to the body's own space.
            const FVector X(M[0][0],-M[1][0],M[2][0]),Y(-M[0][1],M[1][1],-M[2][1]),Z(M[0][2],-M[1][2],M[2][2]);
            const FQuat Q=(Turn.Inverse()*FQuat(FMatrix(X,Y,Z,FVector(0.,0.,0.)))).GetNormalized();
            const int32 I=Particle[K],Up=Own.GetParentIndex(I);
            const FTransform At((Q*Rest[I].GetRotation()).GetNormalized(),Turn.Inverse().RotateVector(Out(Cloth->X[K])-Origin));
            To[I]=Up<0?At:At.GetRelativeTransform(Component(To,Own,Up));
        }
        Skirt->MarkRefreshTransformDirty();Skirt->RefreshBoneTransforms();Skirt->MarkRenderDynamicDataDirty();
        static const bool Timed=FParse::Param(FCommandLine::Get(),TEXT("PlaySpeed"));
        if(!Timed)return;
        const double End=FPlatformTime::Seconds();
        Spent+=End-Start;Worst=FMath::Max(Worst,End-Start);++Frames;
        if(End-Told<5.)return;
        UE_LOG(LogTemp,Display,TEXT("PLAYSPEED coat clock %.3f frames %d average_us %.1f worst_us %.1f"),End,Frames,Spent/Frames*1.e6,Worst*1.e6);
        Spent=Worst=0.;Frames=0;Told=End;
    }
    // The supplied coat is drawn in parts by several garments, all under the slot OL_Sable. Those parts give way to this coat, which
    // holds them all. Pass the garments worn in the same view, and call it when the view changes, not every frame.
    // Upper false is for looking down in first person. The sleeves would hang beside the player's own arms, but without a torso the player sees
    // into an empty coat. So slot CC_Upper then wears a material that keeps only what lies between the arms. Without it the slot is left out.
    // Full: seen from outside. Only that change moves the body, so only then the cloth starts afresh.
    void Dress(const TArray<USkinnedMeshComponent*>& Garments,bool On,bool Upper,bool Full)
    {
        if(!Skirt.IsValid())return;
        Fresh=Fresh||Full!=Outside;Outside=Full;
        const auto Draw=[](USkinnedMeshComponent* Piece,const TCHAR* Slot,bool Drawn)
        {
            const auto Slots=Piece->GetMaterialSlotNames();
            for(int32 I=0;I<Slots.Num();++I)if(Slots[I].ToString().StartsWith(Slot))
                for(int32 Lod=0;Lod<Piece->GetNumLODs();++Lod)Piece->ShowMaterialSection(I,0,Drawn,Lod);
        };
        const bool New=Outfit.Worn();
        for(auto* Piece:Garments)if(Piece)Draw(Piece,TEXT("OL_Sable"),!On);
        if(New)
        {
            // The new outfit also brings its own belt, straps, pouches and collar. Only the cuffs on the sleeves stay.
            const TCHAR* Gone[]={TEXT("SK_Rigger_Legs"),TEXT("SK_Rigger_Belt"),TEXT("SK_Rigger_Trim"),TEXT("SK_Rigger_Mantle")};
            for(const auto& Child:Skirt->GetAttachParent()->GetAttachChildren())Hide(Cast<USkinnedMeshComponent>(Child),Gone,!On);
            Hide(Cast<USkinnedMeshComponent>(Skirt->GetAttachParent()),Gone,!On);
            Draw(Skirt.Get(),TEXT("CC_Supplied"),false);
            Outfit.Show(On,Upper,Full);
        }
        const auto Slots=Skirt->GetMaterialSlotNames();
        for(int32 I=0;I<Slots.Num();++I)if(Slots[I].ToString().StartsWith(TEXT("CC_Upper")))Skirt->SetMaterial(I,Upper?nullptr:Waist.Get());   // none: the coat's own
        Draw(Skirt.Get(),TEXT("CC_Upper"),!New&&(Upper||Waist.IsValid()));
        Show(On);
    }
    static void Hide(USkinnedMeshComponent* Piece,TConstArrayView<const TCHAR*> Names,bool Drawn)
    {
        const auto* Mesh=Piece?Piece->GetSkinnedAsset():nullptr;
        if(!Mesh||!Names.ContainsByPredicate([Mesh](const TCHAR* Name){return Mesh->GetName()==Name;}))return;
        for(int32 I=0;I<Piece->GetMaterialSlotNames().Num();++I)for(int32 Lod=0;Lod<Piece->GetNumLODs();++Lod)Piece->ShowMaterialSection(I,0,Drawn,Lod);
    }
    void Show(bool On){if(Skirt.IsValid()){Skirt->SetVisibility(On);Skirt->SetCastShadow(On);}}
};
