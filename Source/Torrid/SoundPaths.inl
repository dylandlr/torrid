// How sound travels in the city: round corners, late over a distance, higher as it comes and lower as it goes, with the echo of
// the place. SoundPath.h does the sums. Included by TideAudio.cpp. Only with -NewSounds, and only while Walls() is being called.
//
// A voice that is followed isn't attached to its source. It is put where it is heard from: at the source when nothing is in the
// way, otherwise towards the first corner, as far away as the way round is long. What the corner takes off the level is added as
// distance too, so that callers can go on setting their own volume.

bool UTideAudio::PathsOn() const
{
    static const bool bNever = FParse::Param(FCommandLine::Get(), TEXT("NoSoundPaths"));
    return NewSounds() && !bNever && !bPathsOff && FPlatformTime::Seconds() - WallsSeen < 3.;
}

void UTideAudio::SetOutput(int32 Wanted) { OutputWanted = Wanted; }

// Unreal's own headphone mode adds the time between the ears to the level between them. It sounds wrong on speakers.
bool UTideAudio::Headphones()
{
    static const int32 Forced = []
    {
        FString Out;
        FParse::Value(FCommandLine::Get(), TEXT("SoundOut="), Out);
        return Out == TEXT("Headphones") ? 1 : Out == TEXT("Speakers") ? 2 : 0;
    }();
    const int32 Wanted = Forced ? Forced : OutputWanted;
    const bool bOn = Wanted == 1 || (Wanted == 0 && SoundOut::OnHeadphones());
    if (OutputTold != int32(bOn))
    {
        OutputTold = int32(bOn);
        UE_LOG(LogTemp, Display, TEXT("TORRID SOUND OUT headphones=%d wanted=%d"), int32(bOn), Wanted);
        // The engine's head is 34 cm wide, 1 ms from ear to ear. A real one gives .66 ms (Woodworth, 8.75 cm radius).
        if (IConsoleVariable* Head = bOn ? IConsoleManager::Get().FindConsoleVariable(TEXT("au.itd.SetHeadWidth")) : nullptr) Head->Set(22.5f);
        else if (bOn) UE_LOG(LogTemp, Warning, TEXT("TORRID SOUND OUT found no head width to set"));
    }
    return bOn;
}

// Without this the engine only delays the far ear and leaves it as loud as the near one. Reached by name, because the plugin is optional.
UObject* UTideAudio::EarSet()
{
    const int32 Key = FMath::RoundToInt32(EarLevel * 100.f);
    if (const TObjectPtr<UObject>* Known = EarSets.Find(Key)) return Known->Get();
    UObject* Set = nullptr;
    if (UClass* Class = FindObject<UClass>(nullptr, TEXT("/Script/Spatialization.ITDSpatializationSourceSettings")))
    {
        const auto* Curve = FindFProperty<FStructProperty>(Class, TEXT("PanningIntensityOverDistance"));
        const auto* Level = FindFProperty<FBoolProperty>(Class, TEXT("bEnableILD"));
        if (Curve && Level && Curve->Struct && Curve->Struct->GetName() == TEXT("RuntimeFloatCurve"))
        {
            Set = NewObject<UObject>(this, Class);
            Level->SetPropertyValue_InContainer(Set, true);
            FRichCurve* Keys = Curve->ContainerPtrToValuePtr<FRuntimeFloatCurve>(Set)->GetRichCurve();
            Keys->Reset();
            Keys->AddKey(0.f, EarLevel);
            Keys->AddKey(100000.f, EarLevel);
        }
    }
    EarSets.Add(Key, Set);
    UE_LOG(LogTemp, Display, TEXT("TORRID SOUND OUT ear level=%.2f found=%d"), EarLevel, int32(Set != nullptr));
    return Set;
}

FVector UTideAudio::EarNow(FVector* Facing) const
{
    FVector Ear = FVector::ZeroVector, Ahead = FVector::ForwardVector, Right;
    if (const APlayerController* Player = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr) Player->GetAudioListenerPosition(Ear, Ahead, Right);
    if (Facing) *Facing = Ahead;
    return Ear;
}

void UTideAudio::Follow(FTravel& T, const FVector& Ear, double Dt, bool bFirst)
{
    const FVector SourceWas = T.Source, EarWas = T.Ear;
    if (!T.bAttached) T.Source = T.At;
    else if (const USceneComponent* Parent = T.Parent.Get()) T.Source = Parent->GetComponentTransform().TransformPosition(T.At);
    T.Ear = Ear;
    T.Straight = FVector::Dist(T.Source, Ear) / 100.;
    const double Now = FPlatformTime::Seconds();
    if (T.bFar) { T.bClear = true; }
    else if (bFirst || Now >= T.Due)
    {
        // Ten looks a second, not all in the same frame.
        T.Due = Now + FMath::FRandRange(.08, .12);
        const auto Heard = SoundPath::Trace(Houses, {T.Source.X / 100., T.Source.Y / 100., T.Source.Z / 100.}, {Ear.X / 100., Ear.Y / 100., Ear.Z / 100.});
        T.bClear = Heard.Clear;
        T.Corner = FVector(Heard.From.X, Heard.From.Y, Heard.From.Z) * 100.;
        T.Rest = Heard.Clear ? 0. : FMath::Max(0., Heard.Metres - FVector::Dist(T.Corner, Ear) / 100.);
        T.Gain = Heard.Gain; T.Cutoff = Heard.Cutoff;
    }
    const FVector Mouth = T.bClear ? T.Source : T.Corner;
    T.Metres = FVector::Dist(Mouth, Ear) / 100. + (T.bClear ? 0. : T.Rest);
    const FVector Way = (Mouth - Ear).GetSafeNormal();
    // A corner changes a sound within a step, not between two frames.
    const double Ease = bFirst ? 1. : 1. - FMath::Exp(-Dt / .09);
    T.GainNow += (T.Gain - T.GainNow) * Ease;
    T.CutoffNow *= FMath::Pow(T.Cutoff / T.CutoffNow, Ease);
    const double Span = T.Outer - T.Inner, Cm = T.Metres * 100.;
    const double Like = T.GainNow > .995 ? Cm : FMath::Max(Cm, T.Inner + Span * SoundPath::Unfade(SoundPath::Fade((Cm - T.Inner) / Span) * T.GainNow));
    if (bFirst) T.Shade = T.CutoffNow;
    T.Heard = bFirst ? Like / 100. : T.Heard + (Like / 100. - T.Heard) * Ease;
    T.Way = bFirst ? Way : (T.Way + (Way - T.Way) * Ease).GetSafeNormal(UE_SMALL_NUMBER, Way);
    T.Eased = bFirst ? (T.bClear ? 1. : 0.) : T.bClear ? FMath::Min(1., T.Eased + Dt / .3) : 0.;
    if (bFirst || Dt <= 0.) return;
    // How fast the way gets shorter, seen from the same corner in both frames, so that a new corner is not mistaken for speed.
    const double Before = T.bClear ? FVector::Dist(SourceWas, EarWas) : FVector::Dist(SourceWas, Mouth) + FVector::Dist(Mouth, EarWas);
    const double After = T.bClear ? FVector::Dist(T.Source, Ear) : FVector::Dist(T.Source, Mouth) + FVector::Dist(Mouth, Ear);
    const double Closing = (Before - After) / 100. / Dt;
    if (FMath::Abs(Closing) < 60.) T.Closing += (Closing - T.Closing) * (1. - FMath::Exp(-Dt / .06)); // faster is a jump, not a journey
}

void UTideAudio::TendTravel()
{
    Travels.RemoveAllSwap([](const FTravel& T) { return !T.Voice.IsValid(); });
    if (Travels.IsEmpty()) return;
    FVector Ahead;
    const FVector Ear = EarNow(&Ahead);
    const double Dt = GetWorld() ? FMath::Min(double(GetWorld()->GetDeltaSeconds()), .1) : 0.;
    for (FTravel& T : Travels)
    {
        UAudioComponent* Voice = T.Voice.Get();
        Follow(T, Ear, Dt, false);
        Voice->SetWorldLocation(FMath::Lerp(Ear + T.Way * T.Heard * 100., T.Source, T.Eased));
        // The ears point forwards, so what is behind is duller. Two speakers have no other way to tell front from back.
        const double Rear = T.bFar ? 0. : FMath::Max(0., -FVector::DotProduct(T.Way, Ahead)) * FMath::Clamp((T.Straight - .7) / 1.3, 0., 1.);
        T.Shade = FMath::Min(T.CutoffNow, 20000. * FMath::Pow(.35, Rear));
        Voice->SetLowPassFilterEnabled(T.Shade < 19000.);
        Voice->SetLowPassFilterFrequency(float(T.Shade));
        // Whoever plays a loop may set its pitch at any time. That is then the pitch the movement works on.
        if (Voice->PitchMultiplier != T.PitchSet) T.Pitch = Voice->PitchMultiplier;
        const float Pitch = T.Pitch * float(SoundPath::Doppler(T.bFar ? 0. : T.Closing));
        if (FMath::Abs(Pitch - Voice->PitchMultiplier) > .0004f) Voice->SetPitchMultiplier(Pitch);
        T.PitchSet = Voice->PitchMultiplier;
    }
}

void UTideAudio::Rebase(const FVector& Move)
{
    if (Move.IsNearlyZero()) return;
    for (auto& H : Houses) { H.X += Move.X / 100.; H.Y += Move.Y / 100.; }
    for (FTravel& T : Travels)
    {
        if (!T.bAttached) T.At += Move;
        T.Source += Move; T.Ear += Move; T.Corner += Move;
        if (UAudioComponent* Voice = T.Voice.Get()) Voice->AddWorldOffset(Move);
    }
}

void UTideAudio::Walls(std::vector<SoundPath::FHouse>&& Near, EPlace Place)
{
    if (!NewSounds()) return;
    Houses = MoveTemp(Near);
    WallsSeen = FPlatformTime::Seconds();
    // The market has its own room (MarketAudio.inl).
    if (Place == EPlace::Market || !PathsOn()) return;
    SoundPath::FEcho Echo{.45, .007, .2};
    if (Place == EPlace::Tunnel) Echo = {2.1, .02, .5};
    else if (Place == EPlace::Street)
    {
        const FVector Ear = EarNow();
        Echo = SoundPath::Echo(Houses, {Ear.X / 100., Ear.Y / 100., Ear.Z / 100.});
    }
    if (EchoNow.Decay > 0. && FMath::Abs(Echo.Decay - EchoNow.Decay) < .12 && FMath::Abs(Echo.Wet - EchoNow.Wet) < .035) return;
    EchoNow = Echo;
    // The engine takes a new echo only with a new object, so two take turns.
    if (Echoes.IsEmpty()) { Echoes.Add(NewObject<UReverbEffect>(this)); Echoes.Add(NewObject<UReverbEffect>(this)); }
    EchoTurn ^= 1;
    UReverbEffect* Effect = Echoes[EchoTurn];
    Effect->DecayTime = float(Echo.Decay);
    Effect->ReflectionsDelay = float(Echo.Delay);
    Effect->DecayHFRatio = .64f;
    UGameplayStatics::ActivateReverbEffect(this, Effect, TidePcm::RoomTag, 0.f, float(Echo.Wet), .65f);
    UE_LOG(LogTemp, Display, TEXT("TORRID ECHO place=%d decay=%.2f delay=%.3f wet=%.2f houses=%d"), int32(Place), Echo.Decay, Echo.Delay, Echo.Wet, int32(Houses.size()));
}

#if !UE_BUILD_SHIPPING
bool UTideAudio::Testing()
{
    static const bool bTest = FParse::Param(FCommandLine::Get(), TEXT("SoundWalk"));
    return bTest;
}

// Noise and a 1 kHz tone that run on, and a 4 ms click. Made here, so they are exactly known.
UAudioComponent* UTideAudio::TestSound(const TCHAR* Kind, USceneComponent* Source, bool bPaths, float Level, float Ear)
{
    const FString Name = FString(TEXT("Test")) + Kind;
    const bool bClick = Name == TEXT("TestClick"), bTone = Name == TEXT("TestTone");
    if (!Clips.Contains(Name))
    {
        const int32 Frames = bClick ? TidePcm::Rate / 2 : TidePcm::Rate * 2;
        auto Bytes = MakeShared<TArray<uint8>, ESPMode::ThreadSafe>();
        Bytes->SetNumZeroed(TidePcm::HeaderBytes + Frames * TidePcm::FrameBytes);
        auto* Out = reinterpret_cast<int16*>(Bytes->GetData() + TidePcm::HeaderBytes);
        FRandomStream Dice(1905);
        for (int32 I = 0; I < Frames; ++I)
        {
            const double V = bTone ? .5 * FMath::Sin(UE_DOUBLE_TWO_PI * 1000. * I / TidePcm::Rate) :
                bClick && I >= TidePcm::Rate / 250 ? 0. : (bClick ? .9 : .5) * (2. * Dice.GetFraction() - 1.);
            Out[2*I] = Out[2*I+1] = int16(V * 32767.);
        }
        Clips.Add(Name, Bytes);
    }
    TGuardValue<float> Ears(EarLevel, Ear < 0.f ? EarLevel : Ear);
    bTestVoice = true; bPathsOff = !bPaths;
    USoundWaveProcedural* Wave = MakeWave(Name, !bClick, Source != nullptr);
    UAudioComponent* Voice = Source ? Emit(Wave, ESpace::Bell, FVector::ZeroVector, Source, Level) : UGameplayStatics::SpawnSound2D(this, Wave, Level);
    bTestVoice = false; bPathsOff = false;
    if (Voice && bClick) Voice->StopDelayed(Wave->Duration + .08f);
    return Voice;
}
#endif
