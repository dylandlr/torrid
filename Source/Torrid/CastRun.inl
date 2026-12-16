// Two residents share the counter position during review. In play Sef works here.
    bool CastTest=FParse::Param(FCommandLine::Get(),TEXT("CastCheck"));
    bool CastFilm=FParse::Param(FCommandLine::Get(),TEXT("CastFilm"));
    FString CastResident;
    float CastEyes=0.f,CastBlink=0.f;
    int CastView=0,CastPhase=0,CastShot=0;
    void CastSurvey()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        if(!CastView&&!CastPhase&&!CastFilm)
        {
            FParse::Value(FCommandLine::Get(),TEXT("CastResident="),CastResident);
            FParse::Value(FCommandLine::Get(),TEXT("CastEyes="),CastEyes);
            FParse::Value(FCommandLine::Get(),TEXT("CastBlink="),CastBlink);
        }
        const bool bAudition=!CastResident.IsEmpty();
        if(CastView>=(CastFilm?2:bAudition?4:8))
        {
            if(CastPhase++==4)
            {
                UE_LOG(LogTemp,Display,TEXT("CAST reviewed %d shots"),CastShot);
                FPlatformMisc::RequestExit(false);
            }
            return;
        }
        auto Fail=[](const TCHAR* Msg){UE_LOG(LogTemp,Error,TEXT("CAST failure %s"),Msg);FPlatformMisc::RequestExit(false);};
        if(!CastPhase&&!CastView)
        {
            if(!ReedSite(5,2.32)){Fail(TEXT("street"));return;}
            const auto* L=Door();
            if(!L||L->Arcade!=5){Fail(TEXT("door"));return;}
            const V Threshold=L->Front-Left(L->X)*1.14;
            Step(Threshold-Here);
            if((Threshold-Here).Size()>.08){Fail(TEXT("blocked"));return;}
            UseDoor();
            if(Floor!=0 || Home.Arcade!=5 || ReedCast.Num()!=2){Fail(TEXT("shop"));return;}
            In=V(0,1.71);Look=FRotator(-9,90,0);
        }
        const int Subject=CastFilm?CastView:CastView/4;
        const int Angle=CastFilm?0:CastView%4;
        auto* C=ReedCast.Last();
        if(CastPhase==0)
        {
            if(bAudition)
            {
                if(CastResident.Len()>40 || !(CastEyes>100.f && CastEyes<210.f && CastBlink>0.f && CastBlink<8.f))
                {Fail(TEXT("invalid measurements"));return;}
                for(TCHAR Ch:CastResident)
                    if(!FChar::IsAlnum(Ch)&&Ch!=TEXT('_')){Fail(TEXT("invalid cast id"));return;}
            }
            const TCHAR* Id=bAudition?*CastResident:(Subject?TEXT("Mara"):TEXT("Sef"));
            if((Subject||bAudition)&&Angle==0)
            {
                auto* Guest=LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Cast/SK_%s.SK_%s"),Id,Id));
                if(!Guest){Fail(TEXT("guest"));return;}
                C->SetSkeletalMesh(Guest);
            }
            auto* Take=CastAction(Id,CastFilm);
            if(!Take || !C->GetSkeletalMeshAsset() || C->GetSkeletalMeshAsset()->GetSkeleton()!=Take->GetSkeleton() ||
               C->GetNumBones()!=61 || C->GetBoneIndex(TEXT("jaw"))==INDEX_NONE || C->GetNumMaterials()!=3)
            {Fail(TEXT("binding"));return;}
            C->PlayAnimation(Take,false);
            C->SetPlayRate(0.f);
            C->PrestreamTextures(24.f,false);
            UE_LOG(LogTemp,Display,TEXT("CAST subject %s angle %d duration %.3f"),Id,Angle,Take->GetPlayLength());
        }
        // Allow the skeletal render resources, texture mips and first-use PSOs to finish.
        const int Warmup=Angle==0?240:64;
        const int Frame=FMath::Max(CastPhase-Warmup,0);
        const double Seconds=CastFilm?Frame/24.:(Angle==2?(bAudition?CastBlink:(Subject?1.42:.83)):.28);
        C->SetPosition(float(Seconds),false);
        C->RefreshBoneTransforms();
        const double Pan=CastFilm?(-9.+Frame*.08):(Angle==1?48.:0.);
        const Z Target=Anchor+Z(-155.,438.,(bAudition?CastEyes:(Subject?155.:167.))-(Angle==3?32.:0.));
        ReviewEye=Target+Z(0.,Angle==3?-206.:-107.,Angle==3?8.:4.).RotateAngleAxis(15.+Pan,Z::UpVector);
        ReviewAim=(Target-ReviewEye).Rotation();ReviewFov=Angle==3?61.f:42.f;
        ++CastPhase;
        if(CastPhase<=Warmup)return;
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Cast%04d.png"),CastShot++),true,false);
        if(!CastFilm||Frame+1>=(Subject?174:207)){++CastView;CastPhase=0;}
    }
