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
    // Between her clips the old pose fades into the new one, and she comes round to a new heading (StoryAnim.h). -StorySnap
    // changes both at once, for holding one against the other on film.
    const bool StorySoft=!FParse::Param(FCommandLine::Get(),TEXT("StorySnap"));
    TWeakObjectPtr<UStoryAnim> PorterAnim;
    double PorterStep=0.,PorterStepAt=-1.,PorterFaced=0.;    // how far through a stride she was, and when; her heading
    bool PorterTurns=false;
    // From here on she plays through StoryAnim. Hang the ice first: that takes the carrying clip's first pose.
    bool PorterSoftly(USkeletalMeshComponent* C)
    {
        C->SetAnimInstanceClass(UStoryAnim::StaticClass());
        PorterAnim=Cast<UStoryAnim>(C->GetAnimInstance());
        PorterStep=0.;PorterStepAt=-1.;PorterTurns=false;PorterPlays=nullptr;PorterStride=1.;
        if(PorterAnim.IsValid())return true;
        UE_LOG(LogTemp,Error,TEXT("STORY porter cannot play through StoryAnim: the old movement plays"));
        C->SetAnimationMode(EAnimationMode::AnimationSingleNode);
        return false;
    }
    // Where her clip is, for the film's log.
    double PorterClipAt(const USkeletalMeshComponent* C)const{return PorterAnim.IsValid()?PorterAnim->Time:C->GetPosition();}
    // What she plays: Pace is how fast she moves over the ground, m/s, and 0 when she stands. The clip's own speed follows
    // it, so her boots stay where she puts them. Heading is her schedule's yaw, which changes at once at a corner.
    // With the thaw cart's bar in her hands she goes as fast as the cart lets her (CartWorks.inl), which on the flat is Pace.
    // PorterStride is then the share of her full step she takes.
    double PorterStride=1.,PorterMoved=0.;
    static FHaulBody::FGait StoryGait(int Chosen){return Chosen==StoryCarry?FHaulBody::CarryIce():FHaulBody::Walk();}
    void PorterMoves(USkeletalMeshComponent* C,double Pace,bool Pulls,bool Carries,double Heading,double Now)
    {
        auto* Anim=PorterAnim.Get();
        if(!Anim)return;
        const bool Drags=Pulls && ThawRig.IsValid();
        if(Drags)Pace=FMath::Max(0.,Thaw.HerSpeed);
        const bool Walks=Pace>(Drags?.12:.01);
        const int Chosen=Walks?(Pulls?StoryPull:Carries?StoryCarry:StoryWalk):(Pulls?StoryWaitPull:Carries?StoryWaitCarry:StoryStand);
        auto* Want=PorterClip[Chosen].Get();
        const double Stride=Chosen==StoryCarry?1.0916:1.1945;    // metres a clip
        bool Fresh=false;
        if(PorterPlays!=Want)
        {
            Fresh=true;
            const bool Walked=PorterPlays && PorterPlays!=PorterClip[StoryWaitPull].Get() && PorterPlays!=PorterClip[StoryWaitCarry].Get() && PorterPlays!=PorterClip[StoryStand].Get();
            if(Walked){PorterStep=Anim->Time/FMath::Max(.1,double(PorterPlays->GetPlayLength()));PorterStepAt=Now;}
            // Her walks are one person's stride with the same foot down at the same share of the clip, so she goes on from
            // there, also after a hold too short to have put her feet together. At the counter she shows Orso the block
            // soon after she has come to a stop: the gesture begins at 7 s.
            const bool Goes=Walks && PorterStepAt>=0. && Now-PorterStepAt<.5;
            // From standing she sets off with one foot under her, not in the middle of a stride.
            const double At=Goes?PorterStep*Want->GetPlayLength():Walks && PorterPlays?FHaulBody::SetOff(StoryGait(Chosen))*Want->GetPlayLength():Chosen==StoryStand?6.4:0.;
            const bool Lifts=PorterPlays && !Pulls && Carries && (PorterPlays==PorterClip[StoryPull].Get() || PorterPlays==PorterClip[StoryWaitPull].Get());
            // The ice is in her arms at once when she lets go of the bar, so her hands get there sooner.
            Anim->Play(Want,At,!StorySoft || !PorterPlays?0.:Lifts?.2:.35);
            PorterPlays=Want;
        }
        // The cart's bar is where her heading is, so with it in her hands she does not lag behind.
        const double Round=PorterTurns?FMath::FindDeltaAngleDegrees(PorterFaced,Heading):0.;
        if(StorySoft && !Pulls && FMath::Abs(Round)>1.){Anim->Swing(Round);Fresh=true;}
        if(Pulls)Anim->Turn=Anim->TurnRate=0.;
        PorterFaced=Heading;PorterTurns=true;
        const double Dt=FMath::Clamp(Now-PorterMoved,0.,.1);
        PorterMoved=Now;
        if(Drags)FHaulBody::Steps(PorterStride,Pace,Dt);else PorterStride+=(1.-PorterStride)*(1.-FMath::Exp(-3.*Dt));
        Anim->Rate=Walks?Pace*Want->GetPlayLength()/(Stride*PorterStride):1.;
        Anim->Street.Walks=Walks;
        Anim->Street.Gait=StoryGait(Chosen);
        Anim->Street.Heading=Heading;
        Anim->Street.Now.Step=PorterStride;
        // On the same frame: otherwise one picture shows the ice on arms that still hold the bar, or a new heading unturned.
        if(Fresh){C->TickAnimation(0.f,false);C->RefreshBoneTransforms();}
    }
