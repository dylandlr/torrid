    // Opt-in game-viewport acceptance run, no file writes or sampling during play.
    bool OakumProof=FParse::Param(FCommandLine::Get(),TEXT("OakumCheck"));
    bool OakumDump=FParse::Param(FCommandLine::Get(),TEXT("OakumGeometry"));
    bool OakumFilm=FParse::Param(FCommandLine::Get(),TEXT("OakumFilm"));
    bool OakumQuick=FParse::Param(FCommandLine::Get(),TEXT("OakumQuick"));
    bool OakumRear=FParse::Param(FCommandLine::Get(),TEXT("OakumRear"));
    bool OakumStress=FParse::Param(FCommandLine::Get(),TEXT("OakumStress"));
    bool OakumSweep=FParse::Param(FCommandLine::Get(),TEXT("OakumSweep"));
    bool OakumTour=FParse::Param(FCommandLine::Get(),TEXT("OakumTour"));
    bool OakumKeepOutfit=false;
    FString OakumFolder()const{return FPaths::ProjectSavedDir()/TEXT("Oakum");}
#if WITH_EDITOR
    // Export the actual model bound to the runtime component, after UE's
    // weight quantization and vertex splits. Complete records are checked offline.
    void SaveSurface(USkeletalMeshComponent* C,const FString& Tag)
    {
        const auto* Mesh=C->GetSkeletalMeshAsset();
        auto* Render=Mesh->GetResourceForRendering();
        if(!Render||!Render->LODRenderData.Num())return;
        auto& L=Render->LODRenderData[0];
        const auto* W=L.GetSkinWeightVertexBuffer();
        const auto* Indices=L.MultiSizeIndexContainer.GetIndexBuffer();
        if(!W||!Indices||!W->GetNeedsCPUAccess())
        {
            UE_LOG(LogTemp,Warning,TEXT("OAKUM CPU data unavailable %s"),*Tag);return;
        }
        TUniquePtr<FArchive> Out(IFileManager::Get().CreateFileWriter(*(OakumFolder()/(Tag+TEXT(".mesh")))));
        if(!Out)return;
        auto Int=[&](int32 N){*Out<<N;};
        auto Label=[&](const FString& S){FTCHARToUTF8 Utf(*S);Int(Utf.Length());Out->Serialize((void*)Utf.Get(),Utf.Length());};
        Int(1);Int(Mesh->GetRefSkeleton().GetNum());
        for(int J=0;J<Mesh->GetRefSkeleton().GetNum();++J)Label(Mesh->GetRefSkeleton().GetBoneName(J).ToString());
        Int(L.RenderSections.Num());
        int N=0;
        for(const auto& Section:L.RenderSections)
        {
            const auto& Mat=Mesh->GetMaterials()[Section.MaterialIndex];
            Label(Mat.MaterialSlotName.ToString());Int(Section.BaseVertexIndex);
            Int(Section.NumVertices);Int(Section.NumTriangles);
            struct FVertex {FVector3f Point;uint16 Index[4],Weight[4];};
            static_assert(sizeof(FVertex)==28);
            TArray<FVertex> V;V.SetNumZeroed(Section.NumVertices);
            TArray<uint32> F;F.SetNumUninitialized(Section.NumTriangles*3);
            for(uint32 J=0;J<Section.NumVertices;++J)
            {
                const uint32 K=Section.BaseVertexIndex+J;
                auto& A=V[J];A.Point=L.StaticVertexBuffers.PositionVertexBuffer.VertexPosition(K);
                for(uint32 I=0;I<W->GetMaxBoneInfluences();++I)
                {
                    const uint16 Mass=W->GetBoneWeight(K,I);if(!Mass)continue;
                    if(I>=4){UE_LOG(LogTemp,Error,TEXT("OAKUM extra weight %s %d"),*Tag,K);return;}
                    A.Index[I]=Section.BoneMap[W->GetBoneIndex(K,I)];A.Weight[I]=Mass;
                }
            }
            for(int J=0;J<F.Num();++J)F[J]=Indices->Get(Section.BaseIndex+J);
            Out->Serialize(V.GetData(),sizeof(FVertex)*V.Num());
            Out->Serialize(F.GetData(),4*F.Num());N+=V.Num();
        }
        Int(Mesh->GetMorphTargets().Num());
        for(const auto& Shape:Mesh->GetMorphTargets())
        {
            Label(Shape->GetName());
            const auto D=Shape->GetMorphTargetDeltas(0);Int(D.Num());
            struct FOffset {uint32 Id;FVector3f Delta;};
            static_assert(sizeof(FOffset)==16);
            TArray<FOffset> P;P.Reserve(D.Num());
            for(const auto& A:D)P.Add(FOffset{A.SourceIdx,A.PositionDelta});
            if(P.Num())Out->Serialize(P.GetData(),sizeof(FOffset)*P.Num());
        }
        Out->Close();
        UE_LOG(LogTemp,Display,TEXT("OAKUM buffer %s %d"),*Tag,N);
    }
#endif
    void ReportLeather(USkeletalMeshComponent* C,const TCHAR* Name)
    {
        if(!C||!C->IsVisible())return;
        FString Row;
        for(const auto& It:C->ActiveMorphTargets)
        {
            if(C->MorphTargetWeights.IsValidIndex(It.Value))
                Row+=FString::Printf(TEXT(" %s=%.7f"),*It.Key->GetName(),C->MorphTargetWeights[It.Value]);
        }
        UE_LOG(LogTemp,Display,TEXT("OAKUM weights %d %s %d%s"),Frame,Name,C->GetPredictedLODLevel(),*Row);
        if(Frame%30==0||Frame==2||Frame==164||Frame==292)
        {
            for(int S=0;S<C->GetNumMaterials();++S)
            {
                auto* Material=C->GetMaterial(S);if(!Material)continue;
                UE_LOG(LogTemp,Display,TEXT("OAKUM slot %d %s %d %s"),Frame,Name,S,*Material->GetPathName());
                TArray<UTexture*> Used;Material->GetUsedTextures(Used);
                for(auto* Map:Used)if(auto* Tex=Cast<UTexture2D>(Map))
                    UE_LOG(LogTemp,Display,TEXT("OAKUM map %d %s %d %s %d %d %d %d"),Frame,Name,S,*Tex->GetName(),
                        Tex->GetSizeX(),Tex->GetSizeY(),Tex->GetNumResidentMips(),Tex->GetNumMips());
            }
        }
    }
    void RecordLeather(ATidePawn* P,APlayerController* PC)
    {
        if(!Leather.Live){UE_LOG(LogTemp,Error,TEXT("OAKUM test requires Live"));FPlatformMisc::RequestExit(false);return;}
        if(FScreenshotRequest::IsScreenshotRequested())return;
        const int End=OakumQuick?85:OakumSweep?960:OakumStress?600:OakumTour?600:360;
        if(Frame>=End)
        {
            UE_LOG(LogTemp,Display,TEXT("OAKUM complete %d steps %d projected %d"),Frame,Leather.Sim.Steps,Leather.Sim.Presses);
            FPlatformMisc::RequestExit(false);return;
        }
        if(Frame==-59)
        {
            IFileManager::Get().MakeDirectory(*OakumFolder(),true);
            // Re-run the same input sequence in any single outfit. Do this after
            // loading the player and before the first recorded frame.
            UE_LOG(LogTemp,Display,TEXT("OAKUM recorder 3 full panels %d fixed dt %.9f"),int(OakumDump),P->GetWorld()->GetDeltaSeconds());
            FString Fit;
            if(FParse::Value(FCommandLine::Get(),TEXT("OakumFit="),Fit))
            {
                OakumKeepOutfit=true;
                if(Fit==TEXT("helmet"))Dress=0;
                else if(Fit==TEXT("bare"))Dress=1;
                else if(Fit==TEXT("vesper"))Dress=2;
                else {UE_LOG(LogTemp,Error,TEXT("OAKUM invalid fixed outfit"));FPlatformMisc::RequestExit(false);return;}
                UE_LOG(LogTemp,Display,TEXT("OAKUM fit %d"),Dress);
            }
#if WITH_EDITOR
            if(OakumDump)
            {
                SaveSurface(Foundation.Get(),TEXT("Base"));SaveSurface(Layers[8].Get(),TEXT("Hood"));
                SaveSurface(Portrait.Get(),TEXT("Face"));SaveSurface(Layers[4].Get(),TEXT("Trim"));
                SaveSurface(Layers[5].Get(),TEXT("Mantle"));SaveSurface(Layers[3].Get(),TEXT("Coat"));
                SaveSurface(Layers[1].Get(),TEXT("Hide"));SaveSurface(Layers[2].Get(),TEXT("Jacket"));
                SaveSurface(Layers[6].Get(),TEXT("Sleeves"));SaveSurface(Layers[7].Get(),TEXT("Gloves"));
            }
#endif
        }
        auto Held=[&](int From,int To,FKey K)
        {
            if(OakumKeepOutfit&&K==EKeys::F4)return;
            if(Frame==From||Frame==To)PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Frame==From?IE_Pressed:IE_Released,Frame==From?1.f:0.f));
        };
        if(OakumSweep)
        {
            // Test both diagonals and simultaneous inputs, including the opposite
            // sign combinations to the fast reversals in OakumStress.
            for(int T=0;T<900;T+=90)
            {
                const bool Swap=(T/90)%2==0;
                Held(T,T+30,EKeys::X);Held(T+24,T+56,EKeys::Z);Held(T+50,T+86,EKeys::N);
                Held(T,T+48,Swap?EKeys::Period:EKeys::Comma);
                Held(T+48,T+88,Swap?EKeys::Comma:EKeys::Period);
                Held(T,T+19,EKeys::Equals);Held(T+20,T+69,EKeys::Hyphen);Held(T+70,T+89,EKeys::Equals);
            }
            for(int I:{24,112,126,172,255,273,362,405,458,520,583,647,668,764,791,845})Held(I,I+2,EKeys::F4);
            for(int I:{10,171,389,697,810})Held(I,I+2,EKeys::F7);
            for(int I:{91,290,492,740,887})Held(I,I+2,EKeys::F3);
            Held(30,101,EKeys::Backslash);Held(156,207,EKeys::RightMouseButton);
            Held(201,266,EKeys::RightBracket);Held(275,312,EKeys::LeftBracket);
            Held(323,325,EKeys::O);Held(339,640,EKeys::W);Held(348,601,EKeys::LeftShift);
            Held(342,445,EKeys::Left);Held(449,541,EKeys::Right);Held(544,590,EKeys::Left);
            Held(630,676,EKeys::S);Held(683,685,EKeys::O);
            Held(726,760,EKeys::Backslash);Held(841,913,EKeys::MiddleMouseButton);
            Held(914,930,EKeys::X);Held(914,930,EKeys::Z);Held(914,930,EKeys::N);
        }
        else if(OakumTour)
        {
            Held(-10,92,EKeys::RightMouseButton);
            Held(10,32,EKeys::N);Held(42,65,EKeys::X);Held(75,106,EKeys::Z);
            Held(102,127,EKeys::Comma);Held(121,148,EKeys::N);
            Held(129,160,EKeys::Period);Held(133,166,EKeys::RightBracket);
            Held(168,221,EKeys::Backslash);Held(168,221,EKeys::RightMouseButton);
            Held(169,189,EKeys::Comma);Held(190,213,EKeys::Period);
            Held(222,224,EKeys::F4);Held(230,257,EKeys::Period);Held(249,274,EKeys::Hyphen);
            Held(270,359,EKeys::Backslash);Held(270,359,EKeys::RightMouseButton);
            Held(274,304,EKeys::Comma);Held(277,303,EKeys::Equals);
            Held(305,340,EKeys::Period);Held(308,335,EKeys::Hyphen);
            Held(342,353,EKeys::Comma);
            Held(360,362,EKeys::F4);Held(365,385,EKeys::N);Held(391,410,EKeys::Z);
            Held(415,417,EKeys::F4);Held(418,439,EKeys::Period);
            Held(431,452,EKeys::X);Held(440,461,EKeys::Comma);Held(456,466,EKeys::N);
            Held(465,554,EKeys::RightMouseButton);Held(465,554,EKeys::MiddleMouseButton);
            Held(468,470,EKeys::F7);Held(473,502,EKeys::Comma);Held(480,514,EKeys::Hyphen);
            Held(503,540,EKeys::Period);Held(513,515,EKeys::F3);
            Held(552,575,EKeys::LeftBracket);Held(561,582,EKeys::Z);
        }
        else if(OakumStress)
        {
            for(int T=0;T<540;T+=60)
            {
                Held(T,T+14,EKeys::N);Held(T+11,T+27,EKeys::X);Held(T+26,T+48,EKeys::Z);
                Held(T,T+29,EKeys::Comma);Held(T+29,T+59,EKeys::Period);
                Held(T+2,T+38,EKeys::Hyphen);Held(T+39,T+56,EKeys::Equals);
            }
            for(int I:{66,128,190,230,304,368,430,476,530})Held(I,I+2,EKeys::F4);
            Held(98,100,EKeys::F7);Held(188,190,EKeys::F3);
            Held(255,257,EKeys::O);Held(279,395,EKeys::W);Held(313,381,EKeys::LeftShift);
            Held(291,329,EKeys::Left);Held(330,375,EKeys::Right);
            Held(391,393,EKeys::O);Held(416,418,EKeys::F7);Held(496,498,EKeys::F3);
        }
        else
        {
            Held(9,31,EKeys::N);Held(39,61,EKeys::X);Held(68,94,EKeys::Z);
            Held(83,111,EKeys::Comma);Held(111,143,EKeys::Period);Held(115,133,EKeys::N);
            Held(154,156,EKeys::F4);Held(171,204,EKeys::Period);Held(181,203,EKeys::Hyphen);
            Held(205,236,EKeys::Comma);Held(211,233,EKeys::Equals);
            Held(244,246,EKeys::F4);Held(249,266,EKeys::N);Held(268,285,EKeys::Z);
            Held(288,290,EKeys::F4);Held(295,314,EKeys::Z);
            Held(304,322,EKeys::Period);Held(323,344,EKeys::Comma);Held(330,345,EKeys::X);
        }
        if(Frame>=0)
        {
            const auto& A=Leather;
            UE_LOG(LogTemp,Display,TEXT("OAKUM tick %d %d %d %.5f %.5f %.5f %.5f %.5f %.5f %.5f %.4f %d %d %.5f %.5f %.5f %d"),
              Frame,Dress,P->RiggerView,A.Yaw,A.Nod,A.Rate,A.DipRate,A.Accel,A.DipAccel,A.Sim.LastClearance,A.SolverUS,A.Sim.Steps,A.Sim.Presses,Move,Run,GestureWeight,int(Rebase));
            ReportLeather(Foundation.Get(),TEXT("Base"));ReportLeather(Layers[8].Get(),TEXT("Hood"));
            ReportLeather(Portrait.Get(),TEXT("Face"));ReportLeather(Layers[4].Get(),TEXT("Trim"));ReportLeather(Layers[5].Get(),TEXT("Mantle"));
            TArray<FMatrix44f> Matrices;Legs->CacheRefToLocalMatrices(Matrices);
            FString Buffer;
            for(const auto& Q:Matrices)
                for(int I=0;I<4;++I)Buffer+=FString::Printf(TEXT("%.8g %.8g %.8g "),Q.M[I][0],Q.M[I][1],Q.M[I][2]);
            FFileHelper::SaveStringToFile(Buffer,*(OakumFolder()/FString::Printf(TEXT("Pose%04d.dat"),Frame)),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
            const bool Capture=OakumFilm||Frame==2||Frame==24||Frame==51||Frame==79||Frame==103||Frame==128||Frame==164||
                Frame==198||Frame==224||Frame==259||Frame==279||Frame==300||Frame==311||Frame==340||Frame==358||Frame==395||Frame==473||Frame==549;
            if(Capture||(OakumTour&&Frame%15==0)||(OakumSweep&&Frame%43==0))
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Motion%04d.png"),Frame),true,false);
        }
        ++Frame;
    }

