// Oakum's new upper coat and trousers. They hang on the body's bones like his other garments; OakumFolds.h picks the folds.
// Part of the cloth coat (-CoatCloth): worn when its two meshes are imported, otherwise the coat keeps the supplied parts.
// -OldOutfit keeps the supplied parts too, for comparing.
#include "OakumFolds.h"
struct FPlayerOutfit
{
    struct FPiece
    {
        TWeakObjectPtr<USkeletalMeshComponent> Mesh;
        OakumFolds::FGarment Folds;
        TMap<FName,float> Shapes;     // the morph targets by name, with this frame's amounts
        TArray<float*> Amount;        // the same amounts in the file's order
        TArray<TStrongObjectPtr<UMaterialInterface>> Belly;   // for looking down: each slot without the arms
    };
    FPiece Coat,Trousers;
    // Bones whose turns the folds follow: parent, child. The order is the one the folds were taught in.
    int32 Bone[13];FQuat Bind[13];
    enum{Pelvis,Spine,Chest,ClavicleL,UpperL,LowerL,ClavicleR,UpperR,LowerR,ThighL,ShinL,ThighR,ShinR};

    bool Worn()const{return Coat.Mesh.IsValid()&&Trousers.Mesh.IsValid();}
    static bool Wear(FPiece& Piece,AActor* Owner,UPoseableMeshComponent* Legs,const TCHAR* Name,const TCHAR* Folds)
    {
        const FString Path=FString(TEXT("/OakumClockHelmet/Outfit/"))+Name;
        auto* Mesh=FPackageName::DoesPackageExist(Path)?LoadObject<USkeletalMesh>(nullptr,*(Path+TEXT(".")+Name)):nullptr;
        TArray<uint8> Data;
        if(!Mesh)return false;
        if(!FFileHelper::LoadFileToArray(Data,*(FPaths::ProjectPluginsDir()/TEXT("OakumClockHelmet/Content/Outfit")/Folds))||!Piece.Folds.Load(Data.GetData(),Data.Num()))
        {
            UE_LOG(LogTemp,Error,TEXT("OUTFIT %s has no folds beside it"),Name);return false;
        }
        for(int32 S=0;S<Piece.Folds.Sides;++S)for(int32 K=0;K<Piece.Folds.Shapes;++K)
        {
            const FName Key(*FString::Printf(TEXT("F%d_%02d"),S,K));
            if(!Mesh->FindMorphTarget(Key)){UE_LOG(LogTemp,Error,TEXT("OUTFIT %s lacks the shape %s"),Name,*Key.ToString());return false;}
            Piece.Shapes.Add(Key,0.f);
        }
        for(auto& Shape:Piece.Shapes)Piece.Amount.Add(&Shape.Value);   // the map doesn't grow after this
        auto* Worn=NewObject<USkeletalMeshComponent>(Owner);
        Worn->SetupAttachment(Legs);
        Worn->bUseAttachParentBound=true;
        Worn->SetSkeletalMesh(Mesh);
        Worn->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Worn->SetGenerateOverlapEvents(false);Worn->SetCanEverAffectNavigation(false);
        Worn->SetCastShadow(false);Worn->RegisterComponent();
        Worn->SetLeaderPoseComponent(Legs);
        for(const FName& Slot:Worn->GetMaterialSlotNames())
        {
            const FString M=TEXT("/OakumClockHelmet/Outfit/MI_")+Slot.ToString()+TEXT("_Belly");
            Piece.Belly.Emplace(FPackageName::DoesPackageExist(M)?LoadObject<UMaterialInterface>(nullptr,*(M+TEXT(".MI_")+Slot.ToString()+TEXT("_Belly"))):nullptr);
        }
        Piece.Mesh=Worn;
        return true;
    }
    bool Init(AActor* Owner,UPoseableMeshComponent* Legs)
    {
        if(FParse::Param(FCommandLine::Get(),TEXT("OldOutfit")))return false;
        const TCHAR* Names[13]={TEXT("pelvis"),TEXT("spine"),TEXT("chest"),TEXT("clavicle_L"),TEXT("upper_L"),TEXT("lower_L"),TEXT("clavicle_R"),
            TEXT("upper_R"),TEXT("lower_R"),TEXT("thigh_L"),TEXT("shin_L"),TEXT("thigh_R"),TEXT("shin_R")};
        const auto& Ref=Legs->GetSkinnedAsset()->GetRefSkeleton();
        for(int32 I=0;I<13;++I)
        {
            Bone[I]=Ref.FindBoneIndex(FName(Names[I]));
            if(Bone[I]<0)return false;
            Bind[I]=Turned(Ref.GetRefBonePose(),Ref,Bone[I]);
        }
        // The skirt that goes with it leaves out the supplied parts, so without it nothing of the outfit is worn.
        const bool Both=FPackageName::DoesPackageExist(Skirt())&&Wear(Coat,Owner,Legs,TEXT("SK_Rigger_CoatUpper"),TEXT("OakumCoatFolds.ofld"))
            &&Wear(Trousers,Owner,Legs,TEXT("SK_Rigger_Trousers"),TEXT("OakumTrouserFolds.ofld"))&&Coat.Folds.Inputs==24&&Trousers.Folds.Inputs==12;
        if(!Both){Drop();return false;}
        UE_LOG(LogTemp,Display,TEXT("OUTFIT new coat and trousers worn, %d and %d fold shapes"),Coat.Amount.Num(),Trousers.Amount.Num());
        return true;
    }
    static const TCHAR* Skirt(){return TEXT("/OakumClockHelmet/Outfit/SK_Rigger_CoatSkirt");}
    void Drop()
    {
        for(FPiece* Piece:{&Coat,&Trousers})if(Piece->Mesh.IsValid()){Piece->Mesh->DestroyComponent();Piece->Mesh=nullptr;}
    }
    static FQuat Turned(const TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,int32 I)
    {
        FQuat Q=Pose[I].GetRotation();
        for(int32 J=Ref.GetParentIndex(I);J>=0;J=Ref.GetParentIndex(J))Q=Pose[J].GetRotation()*Q;
        return Q.GetNormalized();
    }
    static void Fold(FPiece& Piece,const float* Pose,double Dt,bool Reset)
    {
        if(Reset)Piece.Folds.Restart();
        Piece.Folds.Step(Pose,float(Dt));
        for(int32 I=0;I<Piece.Amount.Num();++I)*Piece.Amount[I]=Piece.Folds.Amount[I];
        auto* Mesh=Piece.Mesh.Get();
        static_cast<USkinnedMeshComponent*>(Mesh)->UpdateFollowerComponent();
        Mesh->ApplyAnimationCurvesToComponent(nullptr,&Piece.Shapes);
        Mesh->MarkRenderDynamicDataDirty();
    }
    // After the body's pose is final.
    void Solve(UPoseableMeshComponent* Legs,double Dt,bool Reset)
    {
        if(!Worn()||!Coat.Mesh->IsVisible())return;
        const auto& Ref=Legs->GetSkinnedAsset()->GetRefSkeleton();
        OakumFolds::FTurn T[13];
        for(int32 I=0;I<13;++I)
        {
            // How far the bone has turned since the garments were cut, in Blender's handedness (y mirrored).
            const FQuat Q=(Turned(Legs->BoneSpaceTransforms,Ref,Bone[I])*Bind[I].Inverse()).GetNormalized();
            T[I]={-Q.X,Q.Y,-Q.Z,Q.W};
        }
        float C[24],P[12];
        const int32 Up[8][2]={{Pelvis,Spine},{Spine,Chest},{Chest,ClavicleL},{ClavicleL,UpperL},{UpperL,LowerL},{Chest,ClavicleR},{ClavicleR,UpperR},{UpperR,LowerR}};
        const int32 Down[4][2]={{Pelvis,ThighL},{ThighL,ShinL},{Pelvis,ThighR},{ThighR,ShinR}};
        for(int32 I=0;I<8;++I)OakumFolds::Vector(T[Up[I][0]],T[Up[I][1]],C+I*3);
        for(int32 I=0;I<4;++I)OakumFolds::Vector(T[Down[I][0]],T[Down[I][1]],P+I*3);
        Fold(Coat,C,Dt,Reset);Fold(Trousers,P,Dt,Reset);
        // Fine creases: how far the elbows bend, the arms lift and the waist turns. The coat's material reads these five numbers.
        const auto Bent=[&T](int32 A,int32 B,double From,double To)
        {
            float V[3];OakumFolds::Vector(T[A],T[B],V);
            return float(FMath::SmoothStep(From,To,FMath::RadiansToDegrees(FMath::Sqrt(double(V[0]*V[0]+V[1]*V[1]+V[2]*V[2])))));
        };
        const float Crease[5]={.12f+.88f*Bent(UpperL,LowerL,20.,100.),.12f+.88f*Bent(UpperR,LowerR,20.,100.),
            .1f+.9f*Bent(Chest,UpperL,15.,80.),.1f+.9f*Bent(Chest,UpperR,15.,80.),.2f+.8f*Bent(Pelvis,Chest,4.,20.)};
        for(int32 I=0;I<5;++I)Coat.Mesh->SetCustomPrimitiveDataFloat(I,Crease[I]);
    }
    // Looking down in first person the arms are the player's own, so only the trunk is drawn.
    void Show(bool On,bool Upper,bool Shadow)
    {
        for(FPiece* Piece:{&Coat,&Trousers})
        {
            auto* Mesh=Piece->Mesh.Get();if(!Mesh)continue;
            Mesh->SetVisibility(On);Mesh->SetCastShadow(On&&Shadow);
            for(int32 I=0;I<Piece->Belly.Num();++I)Mesh->SetMaterial(I,Upper?nullptr:Piece->Belly[I].Get());
        }
    }
};
