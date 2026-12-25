    // Permanent vendors for the other fifteen charter pitches on the main
    // parcel. Background tier: the two fitted street rigs, Sef and Mara,
    // alternate by lease, each named from the sign, standing behind the
    // counter with an idle and turning to a customer at the counter.
    // Orso Moth stays the one unique face. No new sculpts.
    struct FVendor
    {
        TWeakObjectPtr<USkeletalMeshComponent> Body;
        TArray<USkeletalMeshComponent*> Clothes;
        FSpindle Pitch;
        V Foot;
        double Face=0.,Yaw=0.,Spin=0.;
    };
    TArray<FVendor> Vendors;
    UPrimitiveComponent* VendorStand=nullptr;
    bool VendorsFailed=false;
    double VendorLast=0.;
    int VendorTriangles=0,VendorNear=0,VendorFull=0;
    static double FacingYaw(V Direction){return Z(-Left(Direction),0).Rotation().Yaw;}
    // Background tier: the reduction LODs from Tools/vendor_lods.py pick by
    // screen size (LOD1 from about 6 m, LOD2 from about 15 m), and texture
    // requests run as if the figure stood four times farther away. No
    // prestream, so the counter stock keeps the streaming pool at arrival.
    static void BackgroundTier(USkeletalMeshComponent* C)
    {
        C->StreamingDistanceMultiplier=.25f;
    }
    static int Faces(const USkeletalMesh* Mesh,int Lod)
    {
        const auto* Render=Mesh?Mesh->GetResourceForRendering():nullptr;
        if(!Render || !Render->LODRenderData.IsValidIndex(Lod))return 0;
        return Render->LODRenderData[Lod].GetTotalFaces();
    }
    void RetireVendors()
    {
        for(auto& Vendor:Vendors)
        {
            for(auto* Layer:Vendor.Clothes)if(Layer)Layer->DestroyComponent();
            if(Vendor.Body.IsValid())Vendor.Body->DestroyComponent();
        }
        Vendors.Reset();VendorStand=nullptr;VendorTriangles=VendorNear=VendorFull=0;
    }
    void SeatVendors()
    {
        if(EmptyFair || VendorsFailed)return;
        const auto* B=Blocks.Find({-12,4});
        if(!B || B->LOD!=2 || !B->Mesh){if(Vendors.Num() || VendorStand)RetireVendors();return;}
        if(VendorStand==B->Mesh)return;
        RetireVendors();
        auto* Sef=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/SK_EX_Sef.SK_EX_Sef"));
        auto* SefIdle=ShopIdle();
        auto* Mara=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/SK_EX_Mara.SK_EX_Mara"));
        auto* MaraIdle=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/A_EX_Mara_indicate.A_EX_Mara_indicate"));
        // With -HumanStory: two stands each, from captured people who wait (StoryMotion.inl).
        UAnimSequence *SefStands[2]={},*MaraStands[2]={};
        if(HumanStory)
        {
            SefStands[0]=StoryClip(TEXT("Sef_human_stand_a"),Sef);SefStands[1]=StoryClip(TEXT("Sef_human_stand_b"),Sef);
            MaraStands[0]=StoryClip(TEXT("Mara_human_stand_a"),Mara);MaraStands[1]=StoryClip(TEXT("Mara_human_stand_b"),Mara);
        }
        TArray<UTexture*> Maps;
        int Count=0;
        for(const auto& Item:B->Pitches)
        {
            if(Item.Title.StartsWith(TEXT("Moth Salt Fish")))continue;
            const bool Her=Mara && MaraIdle && ((Item.Seed/7)%2==1);
            USkeletalMesh* Body=Her?Mara:Sef;
            UAnimSequence* Clip=Her?MaraIdle:SefIdle;
            // Along the row the two stands take turns within each of the two people.
            if(auto* Human=(Her?MaraStands:SefStands)[(Vendors.Num()/2)%2])Clip=Human;
            // Derived heads (Tools/vendor_heads.py): four builds of each face, chosen by pitch,
            // so no two neighbours along the row share one. A missing head keeps the source rig.
            static const TCHAR* Heads[]={TEXT("V1"),TEXT("V2"),TEXT("V4"),TEXT("V5")};
            const int Head=int((Item.Seed/13+Vendors.Num())%5)-1;
            FString HeadName=Her?TEXT("Mara"):TEXT("Sef");
            if(Head>=0)
            {
                const FString Key=FString::Printf(TEXT("SK_EX_%s%s"),Her?TEXT("Mara"):TEXT("Sef"),Heads[Head]);
                if(auto* Variant=LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Motion/Editions/Gait/%s.%s"),*Key,*Key)))
                    if(Variant->GetSkeleton()==Body->GetSkeleton()){Body=Variant;HeadName=Key.RightChop(6);}
            }
            // A derived Sef carries the sculpt's own coat, so the loom garments stay off him.
            const bool Dressed=!Her && HeadName==TEXT("Sef");
            if(!Body || !Clip || Body->GetSkeleton()!=Clip->GetSkeleton())
            {
                VendorsFailed=true;
                UE_LOG(LogTemp,Error,TEXT("MOTH vendors failed binding %s"),*Item.Title);
                RetireVendors();
                return;
            }
            FVendor& Vendor=Vendors.AddDefaulted_GetRef();
            Vendor.Pitch=Item;
            const V Inward=Left(Item.Axis);
            Vendor.Foot=Item.Centre+Inward*1.02;
            Vendor.Face=Vendor.Yaw=FacingYaw(-Inward);
            auto* C=NewObject<USkeletalMeshComponent>(Pawn);
            C->SetupAttachment(B->Mesh);
            C->SetRelativeLocationAndRotation(Z(Vendor.Foot-B->Site,Height(Vendor.Foot))*100.,FRotator(0,Vendor.Yaw,0));
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCanEverAffectNavigation(false);
            C->SetSkeletalMesh(Body);
            C->SetCastShadow(true);
            C->RegisterComponent();
            BackgroundTier(C);
            if(Dressed)for(const TCHAR* Part:{TEXT("Boots"),TEXT("Breeches"),TEXT("Jacket"),TEXT("Belt"),TEXT("Silk")})
            {
                const FString Name=FString(TEXT("SK_EX_Sef_"))+Part;
                auto* Asset=LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Motion/Editions/Gait/%s.%s"),*Name,*Name));
                if(!Asset || Asset->GetSkeleton()!=Body->GetSkeleton())
                {
                    VendorsFailed=true;
                    UE_LOG(LogTemp,Error,TEXT("MOTH vendors failed clothes %s"),*Item.Title);
                    RetireVendors();
                    return;
                }
                auto* Layer=NewObject<USkeletalMeshComponent>(Pawn);
                Layer->SetupAttachment(C);
                Layer->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Layer->SetCanEverAffectNavigation(false);
                Layer->SetSkeletalMesh(Asset);
                Layer->RegisterComponent();Layer->SetLeaderPoseComponent(C);
                BackgroundTier(Layer);
                Vendor.Clothes.Add(Layer);
            }
            C->PlayAnimation(Clip,true);
            C->SetPosition(float(FMath::Fmod(double(Key(Item.Seed,11,3)%97)*.173,double(Clip->GetPlayLength()))),false);
            Vendor.Body=C;
            TArray<USkeletalMeshComponent*> Parts=Vendor.Clothes;Parts.Add(C);
            int Tier[3]={};
            for(auto* Part:Parts)
            {
                const auto* Asset=Part->GetSkeletalMeshAsset();
                for(int Lod=0;Lod<3;++Lod)Tier[Lod]+=Faces(Asset,FMath::Min(Lod,FMath::Max(0,Part->GetNumLODs()-1)));
            }
            VendorTriangles+=Tier[2];
            VendorNear+=Tier[1];VendorFull+=Tier[0];
            UE_LOG(LogTemp,Display,TEXT("MOTH vendor %s %s lods %d faces %d/%d/%d"),*Item.Title,*HeadName,C->GetNumLODs(),Tier[0],Tier[1],Tier[2]);
            for(auto* Part:Parts)for(int I=0;I<Part->GetNumMaterials();++I)if(auto* Material=Part->GetMaterial(I))
            {
                TArray<UTexture*> Tiles;
                Material->GetUsedTextures(Tiles);
                for(auto* Tile:Tiles)Maps.AddUnique(Tile);
            }
            ++Count;
        }
        VendorStand=B->Mesh;
        VendorLast=FPlatformTime::Seconds();
        int64 Bytes=0;
        for(auto* Tex:Maps)if(auto* Map=Cast<UTexture2D>(Tex))
        {
            Bytes+=Map->CalcTextureMemorySizeEnum(TMC_AllMips);
            // The gate reads the map line. It logs the smaller of the source and built sizes, so a map reaches the floor
            // only if both the imported pixels and the built top mip that renders do. A packaged game has no source and
            // logs the built top mip. The mips line keeps source, built and resident apart, with the asset path, so the
            // cause of a gap between them can be found.
#if WITH_EDITOR
            // Rule out compile timing before reading the size: an editor texture whose platform data is still being
            // built can report placeholder data. Finish its build, then log before and after with its settings.
            const int PreX=Map->GetSizeX(),PreY=Map->GetSizeY(),PreMips=Map->GetNumMips();
            const bool Pending=Map->IsDefaultTexture() || !Map->IsAsyncCacheComplete();
            FTextureCompilingManager::Get().FinishCompilation({Map});
            UE_LOG(LogTemp,Display,TEXT("MOTH vendor build %s before %dx%d %d mips pending %d after %dx%d %d mips group %d max %d bias %d cached %d mipgen %d compress %d source %d format %d"),
                *Map->GetName(),PreX,PreY,PreMips,int(Pending),Map->GetSizeX(),Map->GetSizeY(),Map->GetNumMips(),int(Map->LODGroup),Map->MaxTextureSize,Map->LODBias,
                Map->GetCachedLODBias(),int(Map->MipGenSettings),int(Map->CompressionSettings),int(Map->Source.IsValid()),int(Map->Source.GetFormat()));
#endif
#if WITH_EDITORONLY_DATA
            const int SourceX=int(Map->Source.GetSizeX()),SourceY=int(Map->Source.GetSizeY());
#else
            const int SourceX=Map->GetSizeX(),SourceY=Map->GetSizeY();
#endif
            UE_LOG(LogTemp,Display,TEXT("MOTH vendor map %s %dx%d"),*Map->GetName(),FMath::Min(SourceX,Map->GetSizeX()),FMath::Min(SourceY,Map->GetSizeY()));
            const int Dropped=FMath::Max(0,Map->GetNumMips()-Map->GetNumResidentMips());
            UE_LOG(LogTemp,Display,TEXT("MOTH vendor mips %s source %dx%d built %dx%d resident %dx%d %d/%d %s"),*Map->GetName(),SourceX,SourceY,Map->GetSizeX(),Map->GetSizeY(),
                FMath::Max(1,Map->GetSizeX()>>Dropped),FMath::Max(1,Map->GetSizeY()>>Dropped),Map->GetNumResidentMips(),Map->GetNumMips(),*Map->GetPathName());
        }
        UE_LOG(LogTemp,Display,TEXT("MOTH vendors %d triangles %d maps %d bytes %lld near %d full %d"),Count,VendorTriangles,Maps.Num(),Bytes,VendorNear,VendorFull);
    }
    void TendVendors()
    {
        SeatVendors();
        if(Vendors.IsEmpty())return;
        const double Now=FPlatformTime::Seconds(),Dt=FMath::Min(Now-VendorLast,.25);
        VendorLast=Now;
        const FSpindle* Near=NearPitch();
        for(auto& Vendor:Vendors)
        {
            if(!Vendor.Body.IsValid())continue;
            double Want=Vendor.Face;
            if(Near && Near->Title==Vendor.Pitch.Title)
            {
                const V To=Here-Vendor.Foot;
                if(To.Size()>.3)Want=FacingYaw(To.GetSafeNormal());
            }
            const double Next=HumanStory?StoryTurn(Vendor.Yaw,Want,Vendor.Spin,Dt):FMath::FixedTurn(float(Vendor.Yaw),float(Want),float(Dt*140.));
            if(!HumanStory && FMath::IsNearlyEqual(Next,Vendor.Yaw,.01))continue;
            Vendor.Yaw=Next;
            Vendor.Body->SetRelativeRotation(FRotator(0,Vendor.Yaw,0));
        }
    }
