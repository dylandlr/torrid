    // The morning exchange at the counter. The porter hands over the ice,
    // Orso questions the count against his tally, and the discrepancy is
    // planted without being solved. Four Fish Audio takes (Art/Moth/*Voice.json),
    // played once per morning through the positioned speech path: each line
    // is emitted at its speaker's mouth, Orso's jaw and lips follow the
    // recording through the mouth pose, the porter gets her jaw from a
    // poseable copy of her pose, and the line is shown as a notice.
    struct FExchangeLine{const TCHAR* Node;const TCHAR* Speaker;const TCHAR* Text;bool Porter;};
    static constexpr FExchangeLine ExchangeLines[]={
        {TEXT("Porter_Ice"),TEXT("Wes Claywyn"),TEXT("Morning ice, Orso. Four blocks, signed for."),true},
        {TEXT("Orso_Count"),TEXT("Orso Moth"),TEXT("Four. My tally says six left the yard."),false}};
    static constexpr int ExchangeCount=2;
    static constexpr double ExchangeGap=.55,ExchangeHold=11.;
    int ExchangeLine=-1,ExchangeMornings=0;
    double ExchangeStart=0.,ExchangeLineStart=0.;
    bool ExchangeReady=false,ExchangeChecked=false,ExchangeSpoken=false;
    float ExchangeLength[ExchangeCount]={};
    TWeakObjectPtr<UPoseableMeshComponent> PorterFace;
    // Both takes must be on disk; a half-recorded exchange stays silent.
    bool CheckExchange()
    {
        if(ExchangeChecked)return ExchangeReady;
        ExchangeChecked=true;ExchangeReady=true;
        for(int I=0;I<ExchangeCount;++I)
        {
            const FString Path=FPaths::ProjectContentDir()/TEXT("AudioSource")/(FString(TEXT("VO_"))+ExchangeLines[I].Node+TEXT(".wav"));
            TArray<uint8> Bytes;
            if(!FFileHelper::LoadFileToArray(Bytes,*Path) || Bytes.Num()<=44){ExchangeReady=false;break;}
            ExchangeLength[I]=float(Bytes.Num()-44)/(4.f*44100.f);
        }
        UE_LOG(LogTemp,Display,TEXT("MOTH exchange %s lengths %.2f %.2f"),ExchangeReady?TEXT("ready"):TEXT("missing takes"),ExchangeLength[0],ExchangeLength[1]);
        return ExchangeReady;
    }
    double ExchangeBeat(){return CheckExchange()?ExchangeHold:4.5;}
    void StartExchange()
    {
        if(!CheckExchange() || !Orso.IsValid() || !Porter.IsValid() || !Pawn->Sound)return;
        ExchangeLine=-1;ExchangeStart=FPlatformTime::Seconds();ExchangeLineStart=ExchangeStart-ExchangeGap;ExchangeSpoken=false;
        ++ExchangeMornings;
        UE_LOG(LogTemp,Display,TEXT("MOTH exchange starts, morning %d"),ExchangeMornings);
    }
    Z MouthOf(USkinnedMeshComponent* Body,const TCHAR* Bone)
    {
        const int Index=Body->GetBoneIndex(Bone);
        return Index>=0?Body->GetBoneTransform(Index).GetLocation()+Z(0,0,6.):Body->GetComponentLocation()+Z(0,0,160.);
    }
    void StopExchange()
    {
        if(PorterFace.IsValid()){PorterFace->DestroyComponent();PorterFace.Reset();}
        if(Porter.IsValid())Porter->SetVisibility(true,false);
        if(Orso.IsValid())for(const TCHAR* Key:{TEXT("Jaw"),TEXT("Round"),TEXT("Wide"),TEXT("Press")})Orso->SetMorphTarget(FName(Key),0.f);
        ExchangeLine=-1;
    }
    void TendExchange()
    {
        if(ExchangeLine<-1 || ExchangeStart<=0. || !Orso.IsValid() || !Pawn->Sound)return;
        const double Now=FPlatformTime::Seconds();
        const int Current=ExchangeLine;
        const double Spoken=Current>=0?Now-ExchangeLineStart:0.;
        if(Current<0 || Spoken>ExchangeLength[Current]+ExchangeGap)
        {
            if(Current>=ExchangeCount-1){const double Took=Now-ExchangeStart;StopExchange();ExchangeStart=0.;UE_LOG(LogTemp,Display,TEXT("MOTH exchange done after %.1f s"),Took);return;}
            if(!Porter.IsValid()){StopExchange();ExchangeStart=0.;return;}
            const int Next=Current+1;
            const FExchangeLine& L=ExchangeLines[Next];
            const Z At=L.Porter?MouthOf(Porter.Get(),TEXT("head")):MouthOf(Orso.Get(),TEXT("head"));
            Pawn->Sound->CueAt(FString(TEXT("VO_"))+L.Node,At);
            Pawn->Notification=FString::Printf(TEXT("%s:   %s"),L.Speaker,L.Text);
            Pawn->NotifyTime=float(ExchangeLength[Next]+ExchangeGap);
            ExchangeLine=Next;ExchangeLineStart=Now;ExchangeSpoken=true;
            // Side of the listener at the visitor's eye (CopperEye, as MarketAudioReport): positive is to the right.
            const FVector Eye=CopperEye();const FRotator Gaze=Pawn->GetControlRotation();
            const double Side=FVector::DotProduct(At-Eye,FRotationMatrix(Gaze).GetUnitAxis(EAxis::Y));
            UE_LOG(LogTemp,Display,TEXT("MOTH exchange line %d %s at %s speech %d side %s %.1f m from %.1f m"),Next,L.Node,*At.ToString(),Pawn->Sound->HasSpeech(),Side<0?TEXT("left"):TEXT("right"),Side/100.,(At-Eye).Size()/100.);
            return;
        }
        const FExchangeLine& L=ExchangeLines[Current];
        // Played length against the source: the speech voice ends on the audio clock, so a cut take shows here.
        if(ExchangeSpoken && !Pawn->Sound->HasSpeech())
        {
            ExchangeSpoken=false;
            UE_LOG(LogTemp,Display,TEXT("MOTH exchange played %s %.2f s of %.2f s source"),L.Node,Spoken,ExchangeLength[Current]);
        }
        const FVector4 Mouth=Pawn->Sound->MouthPose(L.Node,float(Spoken));
        if(!L.Porter)
        {
            // Orso: the Brine face shapes. Jaw from the recording's energy, a little lip from the pose channels.
            Orso->SetMorphTarget(TEXT("Jaw"),float(Mouth.X)*.85f);
            Orso->SetMorphTarget(TEXT("Round"),float(Mouth.Y));
            Orso->SetMorphTarget(TEXT("Wide"),float(Mouth.Z)+float(Mouth.X)*.12f);
            Orso->SetMorphTarget(TEXT("Press"),float(Mouth.W));
            if(PorterFace.IsValid()){PorterFace->DestroyComponent();PorterFace.Reset();if(Porter.IsValid())Porter->SetVisibility(true,false);}
            return;
        }
        for(const TCHAR* Key:{TEXT("Jaw"),TEXT("Round"),TEXT("Wide"),TEXT("Press")})Orso->SetMorphTarget(FName(Key),0.f);
        if(!Porter.IsValid())return;
        // The porter: a poseable copy follows her animation and opens the jaw bone with the recording.
        if(!PorterFace.IsValid())
        {
            auto* Face=NewObject<UPoseableMeshComponent>(Pawn);
            Face->SetupAttachment(Porter.Get());
            Face->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Face->SetCanEverAffectNavigation(false);
            Face->SetSkinnedAssetAndUpdate(Porter->GetSkeletalMeshAsset());
            Face->SetCastShadow(true);
            Face->RegisterComponent();
            Face->StreamingDistanceMultiplier=.5f;
            PorterFace=Face;
            Porter->SetVisibility(false,false);
        }
        PorterFace->CopyPoseFromSkeletalComponent(Porter.Get());
        const FName Jaw(TEXT("jaw"));
        if(PorterFace->GetBoneIndex(Jaw)>=0)
        {
            const FTransform Rest=PorterFace->GetBoneTransformByName(Jaw,EBoneSpaces::ComponentSpace);
            const FQuat Open(Rest.GetRotation().GetAxisX(),-FMath::DegreesToRadians(14.*Mouth.X));
            PorterFace->SetBoneRotationByName(Jaw,(Open*Rest.GetRotation()).Rotator(),EBoneSpaces::ComponentSpace);
        }
    }
