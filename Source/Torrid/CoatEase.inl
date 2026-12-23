    // Part of FRigger. Gives the worn coat evener weights around the armpits (CoatEase.h) through the component's own weight
    // override, so the asset stays as it was. -HardArmpit keeps the authored weights. The outfit runs in editor builds only.
    struct FEased { TWeakObjectPtr<USkeletalMeshComponent> Worn; int32 Level; TArray<FSkelMeshSkinWeightInfo> Weights; };
    TArray<FEased> Eased;
#if WITH_EDITOR
    static bool EaseWeights(USkeletalMeshComponent* C,int32 Level,TArray<FSkelMeshSkinWeightInfo>& Out)
    {
        const auto* Mesh=C->GetSkeletalMeshAsset();
        const auto* Render=Mesh?Mesh->GetResourceForRendering():nullptr;
        if(!Render||!Render->LODRenderData.IsValidIndex(Level))return false;
        const auto& L=Render->LODRenderData[Level];
        const auto* W=L.GetSkinWeightVertexBuffer();
        const auto* Indices=L.MultiSizeIndexContainer.GetIndexBuffer();
        if(!W||!Indices||!W->GetDataVertexBuffer()->IsWeightDataValid())return false;
        const auto& Ref=Mesh->GetRefSkeleton();
        std::vector<CoatEase::FArm> Arms;
        for(const TCHAR* Name:{TEXT("upper_L"),TEXT("upper_R")})
        {
            int32 Bone=Ref.FindBoneIndex(FName(Name));if(Bone<0)return false;
            FTransform T=FTransform::Identity;
            for(;Bone!=INDEX_NONE;Bone=Ref.GetParentIndex(Bone))T=T*Ref.GetRefBonePose()[Bone];
            Arms.push_back({{T.GetLocation().X,T.GetLocation().Y,T.GetLocation().Z}});
        }
        const int32 Count=L.GetNumVertices(),Bones=Ref.GetNum();
        std::vector<double> Point;std::vector<uint32_t> Tri;std::vector<float> Weight;
        TArray<int32> Vertex;                 // the render vertex behind each row below
        TArray<const FSkelMeshRenderSection*> Drawn;
        Out.Reset();Out.SetNumZeroed(Count);
        std::vector<std::pair<int,int>> Row;
        auto Write=[&](const float* Values,int32 K){CoatEase::Steps(Values,Bones,Row);auto& I=Out[K];I=FSkelMeshSkinWeightInfo{};
            for(size_t J=0;J<Row.size()&&J<MAX_TOTAL_INFLUENCES;++J){I.Bones[J]=Row[J].first;I.Weights[J]=uint8(Row[J].second);}};
        for(const auto& S:L.RenderSections)
        {
            const bool Coat=Mesh->GetMaterials()[S.MaterialIndex].MaterialSlotName.ToString().StartsWith(TEXT("OL_Sable"));
            const int32 Base=int32(Point.size()/3);
            for(uint32 J=0;J<S.NumVertices;++J)
            {
                const uint32 K=S.BaseVertexIndex+J;
                std::vector<float> Own(Bones,0.f);float Sum=0.f;
                for(uint32 I=0;I<W->GetMaxBoneInfluences();++I)if(const float M=W->GetBoneWeight(K,I)){Own[S.BoneMap[W->GetBoneIndex(K,I)]]+=M;Sum+=M;}
                if(Sum<=0.f)return false;
                for(float& M:Own)M/=Sum;
                Write(Own.data(),K);
                if(!Coat)continue;
                const FVector3f P=L.StaticVertexBuffers.PositionVertexBuffer.VertexPosition(K);
                Point.insert(Point.end(),{P.X,P.Y,P.Z});Weight.insert(Weight.end(),Own.begin(),Own.end());
                Vertex.Add(K);Drawn.Add(&S);
            }
            if(Coat)for(uint32 J=0;J<S.NumTriangles*3;++J)Tri.push_back(Base+Indices->Get(S.BaseIndex+J)-S.BaseVertexIndex);
        }
        if(Vertex.IsEmpty())return false;
        const auto Authored=Weight;const double Start=FPlatformTime::Seconds();
        const int32 Changed=CoatEase::Smooth(Point,Tri,Bones,Arms,Weight);
        int32 Foreign=0;
        for(int32 I=0;I<Vertex.Num();++I)
        {
            float* Now=&Weight[size_t(I)*Bones];
            if(!FMemory::Memcmp(Now,&Authored[size_t(I)*Bones],sizeof(float)*Bones))continue;
            // A section draws only with the bones in its own list. The others' share goes to the bones it has.
            float Kept=0.f;
            for(int32 B=0;B<Bones;++B)if(Now[B]>0.f){if(Drawn[I]->BoneMap.Contains(FBoneIndexType(B)))Kept+=Now[B];else{Now[B]=0.f;++Foreign;}}
            if(Kept<=0.f)return false;
            for(int32 B=0;B<Bones;++B)Now[B]/=Kept;
            Write(Now,Vertex[I]);
        }
        UE_LOG(LogTemp,Display,TEXT("COATEASE %s level %d vertices %d of %d changed, %d weights dropped for bones the section lacks, %.0f ms"),
            *Mesh->GetName(),Level,Changed,Count,Foreign,1000.*(FPlatformTime::Seconds()-Start));
        return Changed>0;
    }
#endif
    void EaseCoat()
    {
#if WITH_EDITOR
        if(FParse::Param(FCommandLine::Get(),TEXT("HardArmpit")))return;
        TArray<USkeletalMeshComponent*> Worn{Foundation.Get()};
        for(const auto& Layer:Layers)Worn.Add(Layer.Get());
        for(auto* C:Worn)
        {
            if(!C||!C->GetMaterialSlotNames().ContainsByPredicate([](FName N){return N.ToString().StartsWith(TEXT("OL_Sable"));}))continue;
            const auto* Render=C->GetSkeletalMeshAsset()->GetResourceForRendering();
            for(int32 Level=0;Render&&Level<Render->LODRenderData.Num();++Level)
            {
                FEased E{C,Level,{}};
                if(!EaseWeights(C,Level,E.Weights)){UE_LOG(LogTemp,Warning,TEXT("COATEASE left %s level %d as it was"),*C->GetSkeletalMeshAsset()->GetName(),Level);continue;}
                Eased.Add(MoveTemp(E));
            }
        }
        CoatHard(false);
#endif
    }
    // The still recorder compares both shapes in one run.
    void CoatHard(bool Hard)
    {
#if WITH_EDITOR
        for(const auto& E:Eased)if(auto* C=E.Worn.Get()){if(Hard)C->ClearSkinWeightOverride(E.Level);else C->SetSkinWeightOverride(E.Level,E.Weights);}
        if(Eased.Num())UE_LOG(LogTemp,Display,TEXT("COATEASE %s"),Hard?TEXT("off"):TEXT("on"));
#endif
    }
