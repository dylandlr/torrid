    // Captured people's movement for the story people of the row: the stallholders' stands and the ice porter's walks.
    // On by default; with -LegacyStory nothing here is loaded and the old clips play. They are
    // made by Tools/human_motion (story_walk.py, story_stand.py) and imported by Tools/ImportStoryClips.ps1. Her route,
    // stages and times stay as they are: only what she plays on the way changes.
    const bool HumanStory=!FParse::Param(FCommandLine::Get(),TEXT("LegacyStory"));
    // The clock of the ice porter, the stallholders and the exchange: the computer's, except while StoryFilm.inl films
    // them, when every frame of the film is a thirtieth of a second for them however long it takes to draw.
    double StoryClock=0.;
    double StoryNow()const{return StoryClock>0.?StoryClock:FPlatformTime::Seconds();}
    // The imported files are not in git, so a checkout may lack them. That is no fault: it is said once, and the old movement plays.
    static bool StoryHas(const FString& Package)
    {
        if(FPackageName::DoesPackageExist(Package))return true;
        static bool Told=false;
        if(!Told)
        {
            UE_LOG(LogTemp,Warning,TEXT("STORY %s is not in this checkout: the old movement plays (Tools/ImportStoryClips.ps1)"),*Package);
        }
        Told=true;
        return false;
    }
    static UAnimSequence* StoryClip(const TCHAR* Name,const USkeletalMesh* Body)
    {
        if(!StoryHas(FString::Printf(TEXT("/StoryMotion/A_EX_%s"),Name)))return nullptr;
        auto* Clip=LoadObject<UAnimSequence>(nullptr,*FString::Printf(TEXT("/StoryMotion/A_EX_%s.A_EX_%s"),Name,Name));
        if(Clip && Body && Clip->GetSkeleton()==Body->GetSkeleton())return Clip;
        UE_LOG(LogTemp,Error,TEXT("STORY clip %s cannot be loaded or is on another skeleton: the old one plays"),Name);
        return nullptr;
    }
    // A stallholder comes round to a customer the way a body does, gathering speed and losing it, instead of at one speed
    // from the first frame to the last. Rate is in degrees a second.
    static double StoryTurn(double Yaw,double Want,double& Rate,double Dt)
    {
        constexpr double Ease=3.;    // 90 degrees take about 1.3 s, at most 100 degrees a second
        const double Off=FMath::FindDeltaAngleDegrees(Want,Yaw),Go=(Rate+Ease*Off)*Dt,Fade=FMath::Exp(-Ease*Dt);
        const double Left_=(Off+Go)*Fade;
        Rate=(Rate-Ease*Go)*Fade;
        if(FMath::Abs(Left_)<.05 && FMath::Abs(Rate)<.5){Rate=0.;return Want;}
        return Want+Left_;
    }
    // The ice porter's clips: walking empty, pulling the cart with both hands on its bar (DrawCart), carrying the ice on
    // her palms (DrawIce, which rides on her chest), and waiting with either, or with nothing.
    enum{StoryWalk,StoryPull,StoryCarry,StoryWaitPull,StoryWaitCarry,StoryStand,StoryPorterClips};
    TStrongObjectPtr<UAnimSequence> PorterClip[StoryPorterClips];
    bool PorterHuman=false;
    // The clip she plays. PlayAnimation leaves AnimationData.AnimToPlay as it was, so asking that would start the clip
    // again on every frame and hold her in its first pose.
    const UAnimSequence* PorterPlays=nullptr;
    double PorterStopped=0.;
    bool LoadPorterClips(const USkeletalMesh* Body)
    {
        static const TCHAR* Names[]={TEXT("Mara_human_walk"),TEXT("Mara_human_pull"),TEXT("Mara_human_carry"),TEXT("Mara_human_wait_pull"),TEXT("Mara_human_wait_carry"),TEXT("Mara_human_stand_a")};
        bool Whole=true;
        for(int I=0;I<StoryPorterClips;++I){PorterClip[I].Reset(StoryClip(Names[I],Body));Whole&=PorterClip[I].IsValid();}
        return Whole;
    }
    // Hangs the ice on her chest where the carrying clip begins, so that it sways with her and stays on her hands.
    static void HangIce(USkeletalMeshComponent* C,USceneComponent* Ice,UAnimSequence* Carry)
    {
        C->PlayAnimation(Carry,true);
        C->SetPosition(0.f,false);
        C->TickAnimation(0.f,false);
        C->RefreshBoneTransforms();
        Ice->AttachToComponent(C,FAttachmentTransformRules::KeepWorldTransform,TEXT("chest"));
    }
    // What she plays: Pace is how fast she moves over the ground, m/s, and 0 when she stands. The clip's own speed follows
    // it, so her boots stay where she puts them.
    void PorterMoves(USkeletalMeshComponent* C,double Pace,bool Pulls,bool Carries,double Now)
    {
        if(C->GetAnimationMode()!=EAnimationMode::AnimationSingleNode)return;
        const bool Walks=Pace>.01;
        // A hold of a few frames only pauses her step.
        if(Walks)PorterStopped=0.;
        else if(PorterStopped<=0.)PorterStopped=Now;
        if(!Walks && Now-PorterStopped<.15){C->SetPlayRate(0.f);return;}
        const int Chosen=Walks?(Pulls?StoryPull:Carries?StoryCarry:StoryWalk):(Pulls?StoryWaitPull:Carries?StoryWaitCarry:StoryStand);
        auto* Want=PorterClip[Chosen].Get();
        if(PorterPlays!=Want)
        {
            PorterPlays=Want;
            C->PlayAnimation(Want,true);
            // At the counter she shows Orso the block soon after she has come to a stop: the gesture begins at 7 s.
            if(Chosen==StoryStand)C->SetPosition(6.4f,false);
            // Into the new pose at once: otherwise the ice is seen for one picture on arms that still hold the bar.
            C->TickAnimation(0.f,false);
            C->RefreshBoneTransforms();
        }
        const double Stride=Chosen==StoryCarry?1.0916:1.1945;    // metres a clip
        C->SetPlayRate(Walks?float(Pace*Want->GetPlayLength()/Stride):1.f);
    }
