    // Each piece follows the body pose on its own mesh. The silk chain is baked on the leader.
    TArray<USkeletalMeshComponent*> ShopClothes,ExClothes;
    bool DressSef(USkeletalMeshComponent* Body,TArray<USkeletalMeshComponent*>& Clothes)
    {
        Body->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        for(const TCHAR* Part:{TEXT("Boots"),TEXT("Breeches"),TEXT("Jacket"),TEXT("Belt"),TEXT("Silk")})
        {
            const FString Name=FString(TEXT("SK_EX_Sef_"))+Part;
            auto* Asset=LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Motion/Editions/Gait/%s.%s"),*Name,*Name));
            if(!Asset||Asset->GetSkeleton()!=Body->GetSkeletalMeshAsset()->GetSkeleton())return false;
            auto* Layer=NewObject<USkeletalMeshComponent>(Pawn);
            Layer->SetupAttachment(Body);
            Layer->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Layer->SetCanEverAffectNavigation(false);
            Layer->SetSkeletalMesh(Asset);
            Layer->RegisterComponent();Layer->SetLeaderPoseComponent(Body);
            Layer->PrestreamTextures(45.f,false);
            Clothes.Add(Layer);
            UE_LOG(LogTemp,Display,TEXT("LOOM fitted %s %d"),Part,Layer->GetNumBones());
        }
        return true;
    }
    static UAnimSequence* ShopIdle()
    {
        return LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/A_EX_Sef_idle.A_EX_Sef_idle"));
    }
// Attached to the room, with a single animation player per active worker.
    TArray<USkeletalMeshComponent*> ReedCast;
    int Claim=0;
    double StampTime=0;
    int ReedTestFrame=0,ReelFrames=0,ReelPhase=0;
    static UAnimSequence* CastAction(const TCHAR* Id,bool bSpeaking)
    {
        const FString Name=FString(bSpeaking?TEXT("A_Reply_"):TEXT("A_"))+Id;
        return LoadObject<UAnimSequence>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Cast/%s.%s"),*Name,*Name));
    }
#include "Listener.inl"
    double ReplyLeft=0.,QueueDelay=-1.;
    int32 StreetTake=0;
    // Sef is talking down the queue as the player enters. Counter dialogue
    // owns the voice channel from the moment the player asks for a reading.
    void StreetVoice(double Delta)
    {
        if(QueueDelay<0.)return;
        if(Floor!=0||Home.Arcade!=5||ReedCast.Num()!=2||AtWorks()||Receipt>0.||ReplyLeft>0.)
        {
            QueueDelay=-1.;
            return;
        }
        if(MapOpen||HoldLift||Deliberate)return;
        QueueDelay-=Delta;
        if(QueueDelay>0.)return;
        QueueDelay=-1.;
        if(Pawn->Sound->HasSpeech())return;
        const TCHAR* Clips[]={TEXT("VO_EX_SefQueue"),TEXT("VO_EX_SefTap"),TEXT("VO_EX_SefPail")};
        const TCHAR* Lines[]={TEXT("Keep your place. I'll come down the line."),TEXT("Two knocks. Hear it? Air in the pipe."),TEXT("Leave the pail. She's coming back for it.")};
        const int32 N=StreetTake;
        StreetTake=(StreetTake+1)%3;
        Pawn->Sound->CueOn(Clips[N],ReedCast[1],Z(6.,0.,154.));
        Report=FString(TEXT("Sef Linn    /    "))+Lines[N];
        Receipt=3.6;
        UE_LOG(LogTemp,Display,TEXT("VELUM queue %s"),Clips[N]);
    }
    void ReedPlayer(const TCHAR* KeyName,double X,double Y,double Yaw)
    {
        const bool bFitted=FCString::Strcmp(KeyName,TEXT("Sef"))==0;
        const TCHAR* Group=bFitted?TEXT("Cast"):TEXT("Reeds");
        auto* Body=LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/%s/SK_%s.SK_%s"),Group,KeyName,KeyName));
        if(bFitted&&!CastTest)Body=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Motion/Editions/Gait/SK_EX_Sef.SK_EX_Sef"));
        auto* Clip=bFitted?(CastTest?CastAction(KeyName,false):ShopIdle()):LoadObject<UAnimSequence>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Reeds/A_%s.A_%s"),KeyName,KeyName));
        ReplyLeft=0.;
        if(!Body||!Clip||Body->GetSkeleton()!=Clip->GetSkeleton()){UE_LOG(LogTemp,Error,TEXT("REEDS failed binding %s"),KeyName);return;}
        auto* C=NewObject<USkeletalMeshComponent>(Pawn);
        C->SetupAttachment(Suite.Mesh);
        C->SetRelativeLocationAndRotation(Z(X*100.,Y*100.,2.5),FRotator(0,Yaw,0));
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCanEverAffectNavigation(false);
        C->SetSkeletalMesh(Body);
        C->SetCastShadow(true);
        C->RegisterComponent();
        if(bFitted)C->PrestreamTextures(12.f,false);
        if(bFitted&&!CastTest&&!DressSef(C,ShopClothes)){UE_LOG(LogTemp,Error,TEXT("LOOM failed shop"));return;}
        C->PlayAnimation(Clip,true);
        ReedCast.Add(C);
        if(bFitted&&!CastTest)QueueDelay=.72;
        UE_LOG(LogTemp,Display,TEXT("REEDS rig %s bones %d duration %.2f"),KeyName,C->GetNumBones(),Clip->GetPlayLength());
    }
    bool ReedSite(int Site,double Range=8.)
    {
        Ride(0);ReviewFov=0;
        auto* Block=Blocks.Find(FIntPoint(0,0));
        if(Block)for(const auto& L:Block->Lots)if(L.Arcade==Site)
        {
            for(int N=0;N<19;++N)
            {
                const V At=L.Front-Left(L.X)*(Range-N*.37);
                if(!Allowed(At,false))continue;
                Here=At;Ground=Height(Here)+(OnWalk(Here)?.14:0.);
                Look=Z(L.Front-Here,Range>6.?3.45:.10).Rotation();
                UE_LOG(LogTemp,Display,TEXT("REEDS approach %d %s"),Site,*At.ToString());
                return true;
            }
        }
        UE_LOG(LogTemp,Error,TEXT("REEDS could not reach %d"),Site);
        return false;
    }
    bool AtWorks()const{return Floor==0 && Home.Arcade>=4 && (In-V(0,4.25)).Size()<=2.14;}
    FString ReedPrompt()const
    {
        if(Home.Arcade==4)
        {
            if(Claim==0)return TEXT("Lift the numbered claim");
            if(Claim==1)return TEXT("Ask Nib about the seal");
            if(Claim==2)return TEXT("Return the sealed sample");
            return TEXT("Read the correction");
        }
        if(Claim==0)return TEXT("Ask for a test");
        if(Claim==1)return TEXT("Trade the claim for the pressure phial");
        return TEXT("Ask Sef about the reading");
    }
    void Stamp()
    {
        QueueDelay=-1.;
        const int Before=Claim;
        if(Home.Arcade==4)
        {
            if(Claim==0)
            {Claim=1;Report=TEXT("Nib stamps the claim twice. Two identical numbers. One fee. Take it next door to Nine Reeds.");}
            else if(Claim==1)Report=TEXT("Nib folds the blank half over the name. The second mark is a pressure test. Nine Reeds can read it.");
            else
            {Claim=3;Report=TEXT("Nib scratches the missing litre off the tenants’ bill and stamps the difference against the pump house. For once the books balance.");}
        }
        else if(Claim==0)Report=TEXT("Sef Linn    /    I can test a line for free. Getting them to believe me takes a stamp from Orr & Finch.");
        else if(Claim==1)
        {Claim=2;Report=TEXT("Sef Linn    /    See that bubble? They weighed a litre of air. Take this phial back to Nib before the pressure drops.");}
        else Report=TEXT("Sef Linn    /    A dry pump still turns the meter. Tell me that was an accident.");
        if(Before!=Claim)
        {
            Pawn->Sound->Cue(TEXT("PulseQuay"));
            if(Claim<3)StampTime=.64;
        }
        if(Home.Arcade==5 && ReedCast.Num()==2)
        {
            const int Line=FMath::Clamp(Before,0,2);
            const FString Key=FString::Printf(TEXT("A_EX_Sef%d"),Line);
            if(auto* Reply=LoadObject<UAnimSequence>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Motion/Editions/Gait/%s.%s"),*Key,*Key)))
            {
                ReedCast.Last()->PlayAnimation(Reply,false);
                ReplyLeft=Reply->GetPlayLength();
                Pawn->Sound->Cue(FString::Printf(TEXT("VO_EX_Gait_Sef%d"),Line));
                UE_LOG(LogTemp,Display,TEXT("EXCHANGE spoken %d %.3f"),Line,ReplyLeft);
            }
        }
        Receipt=8.;
        UE_LOG(LogTemp,Display,TEXT("REEDS claim %d -> %d"),Before,Claim);
    }
    void UpdateItem(double Delta)
    {
        StreetVoice(Delta);
        DriveListener(Delta);
        if(ReplyLeft>0. && (ReplyLeft-=Delta)<=0. && Home.Arcade==5 && ReedCast.Num()==2)
            if(auto* Idle=ShopIdle())ReedCast.Last()->PlayAnimation(Idle,true);
        if(StampTime<=0 || Floor!=0 || Home.Arcade<4 || Suite.Exhibits.Num()<2)return;
        StampTime=FMath::Max(0.,StampTime-Delta);
        auto* Piece=Suite.Exhibits[1];
        const bool Coin=Home.Arcade==4;
        const double T=1.-StampTime/.64;
        const double Rise=FMath::SmoothStep(0.,.22,T);
        const double Pull=FMath::SmoothStep(.21,.64,T);
        const double Lift=FMath::SmoothStep(.56,1.,T);
        const Z Base=Coin?Z(0,-22,90.5):Z(-34.5,-16.9594,89.5);
        Piece->SetRelativeLocationAndRotation(Base+Z(0,425.-32*Pull,4*Rise+Lift*22),FRotator(0,180.+Lift*58.,0));
        if(StampTime<=0)Piece->SetVisibility(false);
    }
    void ReedCheck()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        const int Cut=ReedTestFrame/68,Phase=ReedTestFrame%68;
        if(ReviewListener(Cut,Phase))return;
        ++ReedTestFrame;
        const bool Rolling=FParse::Param(FCommandLine::Get(),TEXT("ReedMotion"));
        const int Length=Cut==3?96:Cut==6?144:Cut==7?192:0;
        if(Rolling && Phase==22 && Length && ReelPhase<Length)
        {
            --ReedTestFrame;
            // A complete animation cycle for each worker, sampled in the actual room.
            for(auto* C:ReedCast)
            {
                C->SetPosition(ReelPhase/24.f,false);
                C->RefreshBoneTransforms();
            }
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Keeper%04d.png"),ReelFrames++),true,false);
            ++ReelPhase;
            return;
        }
        if(Phase==23)ReelPhase=0;
        auto Failed=[](const TCHAR* Message){UE_LOG(LogTemp,Error,TEXT("REEDS check failed %s"),Message);FPlatformMisc::RequestExit(false);};
        auto Into=[&](int Shop)
        {
            ReviewFov=0;
            if(!ReedSite(Shop,2.32))return false;
            const auto* L=Door();
            if(!L||L->Arcade!=Shop)return false;
            const V Threshold=L->Front-Left(L->X)*1.14;
            Step(Threshold-Here);
            if((Threshold-Here).Size()>.08)return false;
            UseDoor();
            if(Floor!=0 || Home.Arcade!=Shop || ReedCast.Num()!=(Shop==4?1:2))return false;
            In=V(0,1.71);Look=FRotator(-9,90,0);
            return true;
        };
        if(Phase==0)
        {
            ReviewFov=0;
            if(Cut==0 || Cut==1)
            {
                const int Shop=Cut+4;
                if(!ReedSite(Shop,Shop==4?14.:19.)){Failed(TEXT("facade"));return;}
                const V Focus=Here+V(Look.Vector()).GetSafeNormal()*(Shop==4?13.:12.);
                Look=Z(Focus-Here,Shop==4?4.2:5.45).Rotation();
            }
            if(Cut==2 && !Into(4)){Failed(TEXT("Exchange door"));return;}
            if(Cut==5 && !Into(5)){Failed(TEXT("Workshop door"));return;}
            if(Cut==3||Cut==4||Cut==6||Cut==7||Cut==8)
            {
                const Z Targets[]={Z(142,454,79),Z(0,403,96),Z(142,454,141),Z(-157,445,148),Z(-34,408,101)};
                const Z Target=Targets[Cut<5?Cut-3:Cut-4];
                ReviewEye=Anchor+Target+Z(Cut==3||Cut==6?-39:Cut==7?38:10,-(Cut==4||Cut==8?54:174),Cut==4||Cut==8?14:5);
                ReviewAim=(Anchor+Target-ReviewEye).Rotation();ReviewFov=Cut==4?32:Cut==8?51:Cut==7?46:78;
            }
            if(Cut==9)
            {
                if(!Into(4)){Failed(TEXT("return"));return;}
                Step(V(0,.95));if(!AtWorks()){Failed(TEXT("return counter"));return;}
                UseDoor();if(Claim!=3){Failed(TEXT("return claim"));return;}
            }
            if(Cut>=10 && Cut<=15)
            {
                if(Cut==12 && !Into(5)){Failed(TEXT("return to Reeds"));return;}
                if(!Approach(Room.Lift)||!NearLift()){Failed(TEXT("lift reach"));return;}
                UseDoor();if(!HoldLift){Failed(TEXT("call"));return;}UseDoor();
                if(Floor!=Cut-(Cut<12?9:11)){Failed(TEXT("floor"));return;}
                In=Room.Spawn;Look=FRotator(-3,90,0);
                UE_LOG(LogTemp,Display,TEXT("REEDS level %s %d"),*Address(Home),Floor+1);
            }
            if(Cut==16)
            {
                if(!Approach(Room.Exit)||!NearExit()){Failed(TEXT("exit"));return;}UseDoor();
                if(Floor!=0){Failed(TEXT("ground"));return;}
                UseDoor();if(Floor!=-1){Failed(TEXT("street"));return;}
                UE_LOG(LogTemp,Display,TEXT("REEDS PASS 2 doors 8 floors 3 workers 2 items claim 3"));
                FPlatformMisc::RequestExit(false);return;
            }
        }
        if((Cut==4||Cut==8) && Phase==61)
        {
            Step(V(0,.96));
            if(!AtWorks()){Failed(TEXT("counter"));return;}
            UseDoor();
            if(Claim!=(Cut==4?1:2)){Failed(TEXT("item"));return;}
        }
        if((Cut==3||Cut==6||Cut==7) && Phase==44)
        {
            for(auto* Worker:ReedCast)
            {
                if(!Worker->IsPlaying() || Worker->GetPosition()<=0.){Failed(TEXT("animation"));return;}
                UE_LOG(LogTemp,Display,TEXT("REEDS playing %.3f"),Worker->GetPosition());
            }
        }
        if(Phase==53 && !Rolling)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Reed%02d.png"),Cut),true,false);
    }
