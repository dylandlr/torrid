#include "TideAudio.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"

#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundWaveProcedural.h"

namespace TidePcm
{
    constexpr int32 HeaderBytes = 44;
    constexpr int32 FrameBytes = 4;
    constexpr int32 Rate = 44100;

    // A single table keeps the score, listening cue and three contacts on
    // the same surface, including transitions restored from a save.
    struct FLocationMix
    {
        const TCHAR* Music;
        const TCHAR* Listen;
        const TCHAR* Steps[3];
        float Level;
    };
    constexpr FLocationMix Locations[] = {
        {TEXT("Eclipse"), TEXT("Pulse"), {TEXT("Step"), TEXT("StepCourt2"), TEXT("StepCourt3")}, .70f},
        {TEXT("Deck"), TEXT("PulseDeck"), {TEXT("StepDeck"), TEXT("StepDeck2"), TEXT("StepDeck3")}, .65f},
        {TEXT("Undercroft"), TEXT("PulseStone"), {TEXT("StepStone"), TEXT("StepStone2"), TEXT("StepStone3")}, .58f},
        {TEXT("Quay"), TEXT("PulseQuay"), {TEXT("StepQuay"), TEXT("StepQuay2"), TEXT("StepQuay3")}, .625f},
        {TEXT("StreetSong"), TEXT("PulseQuay"), {TEXT("StepCourt3"),TEXT("StepQuay2"),TEXT("StepCourt2")}, .67f}
    };

    bool IsLoop(const FString& Name)
    {
        for (const auto& Mix : Locations)
        {
            if (Name == Mix.Music)
            {
                return true;
            }
        }
        return Name == TEXT("Rain");
    }

    const FName MarketTag(TEXT("TorridMarket"));
    const FName FinaleTag(TEXT("TorridFinale"));
    const FName ListenTag(TEXT("TorridListen"));
    const FName BellTag(TEXT("TorridBell"));
    const FName LiftTag(TEXT("TorridLift"));
    const FName StreetTag(TEXT("VeyContact"));

    struct FResidentSound
    {
        const TCHAR* Sole;
        const TCHAR* Trade;
        float Pitch;
    };
    // Match the route and dialogue indices in Citizens.cpp and neighbors.json.
    constexpr FResidentSound Residents[] = {
        { TEXT("Heel"),  TEXT("Ledger"),  .967f }, // Tovan
        { TEXT("Soft"),  TEXT("Parcel"), 1.062f }, // Della
        { TEXT("Boot"),  TEXT("Rinse"),   .943f }, // Ossa
        { TEXT("Heel"),  TEXT("Tick"),   1.038f }, // Bero
        { TEXT("Boot"),  TEXT("Copper"),  .918f }, // Kelm
        { TEXT("Cloth"), TEXT("Chalk"),   .982f }, // Anet
        { TEXT("Boot"),  TEXT("Rowlock"), .981f }, // Ludo
        { TEXT("Soft"),  TEXT("Shuttle"), .953f }, // Viri
        { TEXT("Heel"),  TEXT("Spool"),  1.014f }, // Bessa
        { TEXT("Soft"),  TEXT("Polish"), 1.028f }, // Yan
        { TEXT("Boot"),  TEXT("Casters"),1.032f }, // Rem
        { TEXT("Cloth"), TEXT("Clasp"),  1.051f }, // Tess
        { TEXT("Boot"),  TEXT("Wick"),    .930f }, // Aren
        { TEXT("Heel"),  TEXT("Ticket"),  .987f }, // Leni
        { TEXT("Cloth"), TEXT("Needle"), 1.022f }, // Marit
        { TEXT("Soft"),  TEXT("Seal"),    .964f }, // Osric
        { TEXT("Cloth"), TEXT("Clasp"),   .978f }, // Nessa
        { TEXT("Boot"),  TEXT("Spool"),   .935f }, // Pavi
        { TEXT("Heel"),  TEXT("Tick"),   1.013f }, // Corin
        { TEXT("Soft"),  TEXT("Shuttle"), .986f }, // Elva
        { TEXT("Boot"),  TEXT("Rowlock"), .958f }, // Rusk
        { TEXT("Heel"),  TEXT("Seal"),   1.047f }, // Sela
    };

    void FadeGroup(const TArray<TWeakObjectPtr<UAudioComponent>>& Voices, FName Group, float Duration)
    {
        for (const auto& Item : Voices)
        {
            if (UAudioComponent* Voice = Item.Get(); Voice && Voice->ComponentHasTag(Group))
            {
                Voice->FadeOut(Duration, 0.f);
            }
        }
    }

    // Treat the mono delivery of each speaking tube once, before caching it.
    // Retain the original files. The mixer callback only queues preprocessed sample blocks.
    void SpeakingTube(TArray<uint8>& Bytes)
    {
        int16* Samples = reinterpret_cast<int16*>(Bytes.GetData() + HeaderBytes);
        const int32 Frames = (Bytes.Num() - HeaderBytes) / FrameBytes;
        auto Mono = [Samples](int32 I)
        {
            return (Samples[2*I] + Samples[2*I+1]) / 65536.f;
        };

        // The voices vary in level by nearly 10 dB. Match them gently, without
        // pumping the gain during breaths or amplifying long silences.
        double Energy = 0.0;
        for (int32 I = 0; I < Frames; ++I)
        {
            Energy += FMath::Square(Mono(I));
        }
        const float Gain = FMath::Clamp(.134f / FMath::Sqrt(float(Energy / Frames) + 1.e-7f), .76f, 2.26f);
        TArray<float> Ring;
        Ring.SetNumZeroed(4096);
        float Rumble = 0.f, Treble = 0.f, Upper = 0.f, Lower = 0.f, Wall = 0.f;
        for (int32 I = 0; I < Frames; ++I)
        {
            // Narrow the extremes, lift consonants and round off peaks.
            const float Source = Mono(I);
            Rumble += .010f * (Source - Rumble);
            const float Body = Source - Rumble;
            Treble += .489f * (Body - Treble);
            Upper += .356f * (Body - Upper);
            Lower += .111f * (Body - Lower);
            const float Drive = Gain * (.76f*Body + .27f*Treble + .13f*(Upper - Lower));
            const float Voice = Drive / FMath::Sqrt(1.f + 1.4f*Drive*Drive);

            // Short resonances inside the brass followed by diffuse, darker
            // reflections off the left and right walls of the exchange.
            auto Tap = [&Ring, I](int32 Delay) { return Ring[(I - Delay) & 4095]; };
            Wall += .311f * (Voice - Wall);
            Ring[I & 4095] = Wall + .33f*Tap(1869) + .21f*Tap(2425);
            const float Left = Voice + .025f*Tap(221) + .057f*Tap(1163) + .036f*Tap(2593);
            const float Right = Voice + .022f*Tap(237) + .051f*Tap(1491) + .032f*Tap(3009);
            const float Tail = FMath::Min(1.f, float(Frames-1-I)/661.f);
            Samples[2*I] = int16(FMath::Clamp(Left, -.96f, .96f) * Tail * 32767.f);
            Samples[2*I+1] = int16(FMath::Clamp(Right, -.96f, .96f) * Tail * 32767.f);
        }
    }

    // Tools/score.py writes canonical 16-bit little-endian stereo RIFF files.
    bool IsClip(const TArray<uint8>& Bytes)
    {
        static constexpr uint8 Format[] = {
            'W','A','V','E','f','m','t',' ', 16,0,0,0, 1,0, 2,0,
            0x44,0xac,0,0, 0x10,0xb1,2,0, 4,0, 16,0, 'd','a','t','a'
        };
        if (Bytes.Num() <= HeaderBytes || (Bytes.Num() - HeaderBytes) % FrameBytes != 0)
        {
            return false;
        }
        uint32 DataBytes;
        FMemory::Memcpy(&DataBytes, Bytes.GetData() + 40, sizeof(DataBytes));
        return FMemory::Memcmp(Bytes.GetData(), "RIFF", 4) == 0
            && FMemory::Memcmp(Bytes.GetData() + 8, Format, sizeof(Format)) == 0
            && DataBytes == static_cast<uint32>(Bytes.Num() - HeaderBytes);
    }
}

// Sample an overlapping window from the same PCM used by the voice.
// Animation follows dialogue age even on a muted or headless client. Tracks
// are baked once from the delivered masters and start with the original lead-in.
void UTideAudio::LoadGestures()
{
    FString Raw;
    TSharedPtr<FJsonObject> Data;
    const TSharedPtr<FJsonObject>* Lines=nullptr;
    double Rate=0, Stride=0;
    if(!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectContentDir()/TEXT("Story/articulation.json"))) ||
       !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw),Data) || !Data.IsValid() ||
       !Data->TryGetNumberField(TEXT("fps"),Rate) || Rate!=50 ||
       !Data->TryGetNumberField(TEXT("stride"),Stride) || Stride!=4 ||
       !Data->TryGetObjectField(TEXT("lines"),Lines))
    {
        UE_LOG(LogTemp,Warning,TEXT("No speech tracks. Using recorded amplitude."));
        return;
    }
    for(const auto& Pair:(*Lines)->Values)
    {
        const TArray<TSharedPtr<FJsonValue>>* Samples=nullptr;
        if(!Pair.Value->TryGetArray(Samples) || !Samples->Num() || Samples->Num()%4 || Samples->Num()>24000) continue;
        TArray<FVector4f> Track;
        Track.Reserve(Samples->Num()/4);
        for(int32 J=0;J<Samples->Num();J+=4)
        {
            FVector4f V(0,0,0,0);
            for(int C=0;C<4;++C)
            {
                double Sample=0;
                if((*Samples)[J+C]->TryGetNumber(Sample))
                    V[C]=float(FMath::Clamp(Sample,C==1?-1.:0.,1.));
            }
            Track.Add(V);
        }
        Gestures.Add(FString(Pair.Key),MoveTemp(Track));
    }
    UE_LOG(LogTemp,Display,TEXT("TORRID PERFORMANCE %d speech tracks"),Gestures.Num());
}

FVector4 UTideAudio::MouthPose(const FString& Node,float Seconds) const
{
    if(!(Seconds>=0 && Seconds<120)) return FVector4(0,0,0,0);
    const auto* Line=Gestures.Find(Node);
    if(!Line) return FVector4(VolumePose(Node,Seconds),0,0,0);
    const float T=Seconds*50;
    const int32 I=int32(T);
    if(!Line->IsValidIndex(I)) return FVector4(0,0,0,0);
    const FVector4f A=(*Line)[I];
    const FVector4f B=Line->IsValidIndex(I+1)?(*Line)[I+1]:FVector4f(0,0,0,0);
    return FVector4(A+(B-A)*(T-I));
}

float UTideAudio::Articulation(const FString& Node,float Seconds) const
{
    return float(MouthPose(Node,Seconds).X);
}

float UTideAudio::VolumePose(const FString& Node,float Seconds) const
{
    const auto* Clip=Clips.Find(TEXT("VO_")+Node);
    if(!Clip || !Clip->IsValid() || Seconds<0 || Seconds>=120.f) return 0;
    const auto& Bytes=**Clip;
    int32 Start=FMath::Max(0,int32(Seconds*44100)-950);
    int32 End=FMath::Min((Bytes.Num()-44)/4,Start+2650);
    if(End<=Start) return 0;
    const int16* Data=reinterpret_cast<const int16*>(Bytes.GetData()+44);
    float Sum=0, Edge=0;
    for(int i=Start;i<End;i+=4)
    {
        const float Sample=Data[2*i]/32768.f;
        Sum+=Sample*Sample;
        if(i>=Start+4) Edge+=FMath::Square(Sample-Data[2*i-8]/32768.f);
    }
    // Fricatives carry high-frequency energy with much less jaw excursion.
    float Vowel=1-.72f*FMath::SmoothStep(.11f,.82f,Edge/(Sum+.0001f));
    return Vowel*FMath::SmoothStep(.012f,.167f,FMath::Sqrt(4*Sum/(End-Start)));
}

USoundWaveProcedural* UTideAudio::MakeWave(const FString& Name, bool bRepeat, float Pan, float Damping)
{
    auto& Clip = Clips.FindOrAdd(Name);
    if (!Clip)
    {
        const FString Path = FPaths::ProjectContentDir() / TEXT("AudioSource") / (Name + TEXT(".wav"));
        auto Bytes = MakeShared<TArray<uint8>, ESPMode::ThreadSafe>();
        if (!FFileHelper::LoadFileToArray(*Bytes, *Path) || !TidePcm::IsClip(*Bytes))
        {
            UE_LOG(LogTemp, Warning, TEXT("Torrid audio could not load stereo PCM from %s"), *Path);
            return nullptr;
        }
        if (Name.StartsWith(TEXT("VO_")))
        {
            TidePcm::SpeakingTube(*Bytes);
        }
        Clip = Bytes;
    }

    const int32 Frames = (Clip->Num() - TidePcm::HeaderBytes) / TidePcm::FrameBytes;
    // Never pan a cached master. Two walkers may trigger the same take
    // from opposite directions while a previous instance is still playing.
    auto Data = Clip;
    if (Pan != 0.f || Damping != 0.f)
    {
        auto Positioned = MakeShared<TArray<uint8>, ESPMode::ThreadSafe>(*Clip);
        int16* PCM = reinterpret_cast<int16*>(Positioned->GetData() + TidePcm::HeaderBytes);
        const float GainL = FMath::Sqrt(1.f - Pan);
        const float GainR = FMath::Sqrt(1.f + Pan);
        float Sample = 0.f;
        for (int32 I = 0; I < Frames; ++I)
        {
            // Walk files are dual-mono. Attenuate high frequencies gradually
            // as the contact recedes across the square.
            Sample += (1.f - Damping) * (float(PCM[2*I]) - Sample);
            PCM[2*I]   = int16(FMath::Clamp(Sample * GainL, -32767.f, 32767.f));
            PCM[2*I+1] = int16(FMath::Clamp(Sample * GainR, -32767.f, 32767.f));
        }
        Data = Positioned;
    }
    USoundWaveProcedural* Wave = NewObject<USoundWaveProcedural>();
    Wave->NumChannels = 2;
    Wave->SetSampleRate(TidePcm::Rate);
    Wave->SetNumFrames(Frames);
    Wave->Duration = static_cast<float>(Frames) / TidePcm::Rate;
    Wave->bLooping = bRepeat;
    if (bRepeat)
    {
        Wave->VirtualizationMode = EVirtualizationMode::PlayWhenSilent;
    }

    // The FIFO shifts its remaining bytes on every callback. Feed a small block at a
    // time and wrap within the same request, even halfway through a render buffer.
    // No file access or game-thread object references on the audio render thread.
    Wave->OnSoundWaveProceduralUnderflow.BindLambda(
        [Data, Offset = TidePcm::HeaderBytes, bRepeat]
        (USoundWaveProcedural* Stream, int32 Samples) mutable
        {
            int32 Remaining = FMath::Max(8192, Samples * 2);
            while (Remaining > 0)
            {
                if (Offset == Data->Num())
                {
                    if (!bRepeat)
                    {
                        return;
                    }
                    Offset = TidePcm::HeaderBytes;
                }
                const int32 Count = FMath::Min(Remaining, Data->Num() - Offset);
                Stream->QueueAudio(Data->GetData() + Offset, Count);
                Remaining -= Count;
                Offset += Count;
            }
        });
    return Wave;
}

UAudioComponent* UTideAudio::StartLoop(const FString& Name, float Level, float Duration)
{
    USoundWaveProcedural* Wave = MakeWave(Name, true);
    if (!Wave)
    {
        return nullptr;
    }
    UAudioComponent* Loop = UGameplayStatics::CreateSound2D(this, Wave, bMasterMuted ? 0.f : 1.f);
    if (Loop)
    {
        Loop->FadeIn(Duration, Level, 0.f, EAudioFaderCurve::Sin);
    }
    return Loop;
}

void UTideAudio::RetireLoop(TWeakObjectPtr<UAudioComponent>& Loop, float Duration)
{
    if (UAudioComponent* Old = Loop.Get())
    {
        // Keep the fading track reachable for a master mute or map shutdown.
        Old->FadeOut(Duration, 0.f, EAudioFaderCurve::SCurve);
        Cues.Emplace(Old);
    }
    Loop.Reset();
}

void UTideAudio::SetTrialPaused(bool Paused)
{
    for (const auto& Item : Cues)
        if (auto* Voice=Item.Get(); Voice && Voice->ComponentHasTag(TEXT("TrialAudio")))
            Voice->SetPaused(Paused);
}

void UTideAudio::SetTrial(bool Active)
{
    // Leaving via View/V while paused must release the paused voices as well.
    SetTrialPaused(false);
    TidePcm::FadeGroup(Cues,TEXT("TrialAudio"),.18f);
    if (Active) TidePcm::FadeGroup(Cues, TidePcm::StreetTag, .095f);
    bTrial=Active;
    Mix(.35f);
}

float UTideAudio::ScoreLevel() const
{
    if(bTrial) return .055f;
    // Match the separately mastered beds, then make room for voices.
    const float Level = TidePcm::Locations[Area].Level;
    if (bEnding)
    {
        return Level * .28f;
    }
    return Level * (Speech.IsValid() ? .33f : (bDialogueQuiet ? .58f : 1.f));
}

void UTideAudio::Mix(float Duration)
{
    if (Score.IsValid())
    {
        // A portal often closes a dialogue on the very same tick. Do not
        // turn its crossfade into a short dialogue gain change.
        Duration = FMath::Max(Duration, float(FadeUntil - FPlatformTime::Seconds()));
        Score->AdjustVolume(Duration, ScoreLevel(), EAudioFaderCurve::SCurve);
    }
}

void UTideAudio::StartScore()
{
    LoadGestures();
    SetLocation(Area);
}

void UTideAudio::SetLocation(int32 InLocation)
{
    const int32 Next = FMath::Clamp(InLocation, 0, int32(UE_ARRAY_COUNT(TidePcm::Locations))-1);
    if (Next == Area && Score.IsValid() && Score->IsPlaying())
    {
        return;
    }

    TidePcm::FadeGroup(Cues,TEXT("Trade"),.28f);
    TidePcm::FadeGroup(Cues, TidePcm::StreetTag, .095f);
    Area = Next;
    InterruptSpeech();
    TidePcm::FadeGroup(Cues, TidePcm::ListenTag, .21f);
    const float Duration = 1.26f;
    UAudioComponent* Incoming = StartLoop(TidePcm::Locations[Area].Music, ScoreLevel(), Duration);
    if (!Incoming)
    {
        // The original score is still audible if an optional track is missing.
        if (!Score.IsValid() && Area != 0)
        {
            Score = StartLoop(TidePcm::Locations[0].Music, ScoreLevel(), Duration);
        }
        return;
    }
    Cues.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& Item) { return !Item.IsValid(); });
    RetireLoop(Score, 1.61f);
    Score = Incoming;
    FadeUntil = FPlatformTime::Seconds() + Duration;
}

void UTideAudio::InterruptSpeech()
{
    if (UAudioComponent* Voice = Speech.Get())
    {
        Speech.Reset();
        Voice->FadeOut(.053f, 0.f);
    }
}

void UTideAudio::SpeechFinished(UAudioComponent* Finished)
{
    if (Speech.Get() == Finished)
    {
        Speech.Reset();
        Mix(.64f);
    }
}

void UTideAudio::Cue(const FString& Name)
{
    if (bMasterMuted || Name.IsEmpty() || FPaths::GetCleanFilename(Name) != Name ||
        TidePcm::IsLoop(Name))
    {
        return;
    }

    const bool bSpeech = Name.StartsWith(TEXT("VO_"));
    const bool bStep = Name == TEXT("Step");
    const bool bPulse = Name == TEXT("Pulse");
    FString Id = Name;
    if (Name == TEXT("KeeperBell")) Id = TEXT("BellCall");
    if (bSpeech)
    {
        const bool bWasSpeaking = Speech.IsValid();
        InterruptSpeech();
        // Several pages intentionally have no spoken line. Leaving a horn
        // should release the dialogue duck even when the next page is silent.
        if (!Clips.Contains(Name) && !FPaths::FileExists(FPaths::ProjectContentDir() / TEXT("AudioSource") / (Name + TEXT(".wav"))))
        {
            if (bWasSpeaking)
            {
                Mix(.48f);
            }
            return;
        }
    }
    else if (bStep)
    {
        Foot = (Foot + FMath::RandRange(1, 2)) % 3;
        Id = TidePcm::Locations[Area].Steps[Foot];
    }
    else if (bPulse)
    {
        Id = TidePcm::Locations[Area].Listen;
    }

    USoundWaveProcedural* Wave = MakeWave(Id, false);
    if (!Wave && Id != Name)
    {
        Wave = MakeWave(Name, false);
    }
    if (!Wave)
    {
        if (bSpeech)
        {
            Mix(.42f);
        }
        return;
    }

    FName Group = NAME_None;
    float Level = .88f;
    if (bSpeech) { Level = .94f; }
    else if (Name.StartsWith(TEXT("Ward"))) { Level=.56f; Group=TEXT("Trade"); }
    else if (bStep) { Level = .57f; }
    else if (bPulse) { Group = TidePcm::ListenTag; Level = .73f; }
    else if (Name == TEXT("Select")) { Level = .76f; }
    else if (Name == TEXT("Alarm")) { Group = TidePcm::MarketTag; Level = .81f; }
    else if (Name == TEXT("Find")) { Group = TidePcm::MarketTag; Level = .76f; }
    else if (Name == TEXT("Lift")) { Group = TidePcm::LiftTag; Level = .75f; }
    else if (Name == TEXT("End")) { Group = TidePcm::FinaleTag; Level = .80f; }
    else if (Name == TEXT("BellDrive")) { Group=TEXT("TrialMusic"); Level=.55f; }
    else if (Name.StartsWith(TEXT("Trial"))) { Group=TEXT("TrialCall"); Level=.96f; }
    else if (Name == TEXT("KeeperBell")) { Group = TidePcm::BellTag; Level = .39f; }
    else if (Name.StartsWith(TEXT("Bell"))) { Group = TidePcm::BellTag; }

    Cues.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& Item) { return !Item.IsValid(); });
    if (!Group.IsNone())
    {
        TidePcm::FadeGroup(Cues, Group, .11f);
    }
    const float Pitch = bStep ? FMath::FRandRange(.922f, 1.078f) : 1.f;
    if (UAudioComponent* Voice = UGameplayStatics::SpawnSound2D(this, Wave, Level, Pitch))
    {
        if (bTrial || Group==TEXT("TrialCall"))
            Voice->ComponentTags.Add(TEXT("TrialAudio"));
        if (!Group.IsNone())
        {
            Voice->ComponentTags.Add(Group);
        }
        if (bSpeech)
        {
            Speech = Voice;
            Voice->OnAudioFinishedNative.AddUObject(this, &UTideAudio::SpeechFinished);
        }
        // A finite procedural voice otherwise keeps returning silence after
        // its final PCM frame. Stop against the audio clock, including the tail.
        Voice->StopDelayed(Wave->Duration / Pitch + .08f);
        Cues.Emplace(Voice);
    }
    if (bSpeech)
    {
        Mix(.19f);
    }
}

void UTideAudio::StormCall(bool Start,float Distance)
{
    if(StormVoice.IsValid())StormVoice->FadeOut(.22f,0.f);
    StormVoice.Reset();
    if(!Start || bMasterMuted || bDialogueQuiet || Speech.IsValid() || Area!=4)return;
    if(auto* Wave=MakeWave(TEXT("StormWings"),false))
    {
        const float Gain=.47f*(1.f-.64f*FMath::Clamp(Distance/25.f,0.f,1.f));
        if(auto* Voice=UGameplayStatics::SpawnSound2D(this,Wave,Gain))
        {
            Voice->ComponentTags.Add(TidePcm::StreetTag);
            Voice->StopDelayed(Wave->Duration+.08f);
            Cues.Emplace(Voice);
            StormVoice=Voice;
            UE_LOG(LogTemp,Display,TEXT("VEY flight audio %.2f"),Wave->Duration);
        }
    }
}
void UTideAudio::StreetFoley(int32 Resident, bool AtWork, bool Left, float Meters, float Pan)
{
    static_assert(StreetCount == UE_ARRAY_COUNT(TidePcm::Residents));
    const float Reach = AtWork ? 9.f : 8.f;
    if (bMasterMuted || Area != 4 || bTrial || bEnding || bDialogueQuiet || Speech.IsValid() ||
        Resident < 0 || Resident >= int32(UE_ARRAY_COUNT(TidePcm::Residents)) ||
        !(Meters >= 0.f && Meters < Reach) || !FMath::IsFinite(Pan))
    {
        return;
    }

    // Debounce repeated planted frames per person. Work gestures must never
    // suppress a correctly timed footfall, or interrupt the ward sound bed.
    const double Now = FPlatformTime::Seconds();
    double& Due = AtWork ? StreetWorkDue[Resident] : StreetStepDue[Resident];
    if (Now < Due)
    {
        return;
    }
    Due = Now + (AtWork ? 1.65 : .22);
    Cues.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& Item) { return !Item.IsValid(); });
    int32 Active = 0;
    for (const auto& Item : Cues)
    {
        if (UAudioComponent* Voice = Item.Get();
            Voice && Voice->ComponentHasTag(TidePcm::StreetTag) && Voice->IsPlaying())
        {
            ++Active;
        }
    }
    // Reserve the last two slots for walkers passing within arm's reach.
    if (Active >= (Meters < 2.5f ? 5 : 3))
    {
        return;
    }

    const auto& Profile = TidePcm::Residents[Resident];
    uint8& Counter = StreetTakes[3*Resident + (AtWork ? 2 : (Left ? 0 : 1))];
    const int32 Alternate = (Counter++ + Resident) & 1;
    const int32 Take = AtWork ? Alternate + 1 : 2*Alternate + (Left ? 1 : 2);
    const FString Id = FString::Printf(TEXT("Walk%s%d"), AtWork ? Profile.Trade : Profile.Sole, Take);
    const float Distance = FMath::Max(0.f, Meters - .8f);
    const float RollOff = (1.f - FMath::SmoothStep(Reach*.55f, Reach, Meters)) /
                          FMath::Sqrt(1.f + .275f * Distance * Distance);
    const float Level = (AtWork ? .351f : .312f) * RollOff;
    if (Level < .009f)
    {
        return;
    }
    USoundWaveProcedural* Wave = MakeWave(Id, false, FMath::Clamp(Pan, -1.f, 1.f),
                                          .58f * Distance / Reach);
    if (Wave)
    {
        const float Pitch = (AtWork ? 1.f : Profile.Pitch) * FMath::FRandRange(.979f, 1.021f);
        if (UAudioComponent* Voice = UGameplayStatics::SpawnSound2D(this, Wave, Level, Pitch))
        {
            Voice->ComponentTags.Add(TidePcm::StreetTag);
            Voice->StopDelayed(Wave->Duration / Pitch + .08f);
            Cues.Emplace(Voice);
        }
    }
}

void UTideAudio::SetQuiet(bool bQuiet)
{
    if (bQuiet && !bDialogueQuiet)
    {
        TidePcm::FadeGroup(Cues, TidePcm::StreetTag, .075f);
    }
    const bool bWasSpeaking = Speech.IsValid();
    if (!bQuiet)
    {
        InterruptSpeech();
    }
    if (bDialogueQuiet != bQuiet || (bWasSpeaking && !bQuiet))
    {
        bDialogueQuiet = bQuiet;
        Mix(bQuiet ? .32f : .53f);
    }
}

void UTideAudio::SetFinale(bool bFinale, bool bRain)
{
    if (bEnding != bFinale)
    {
        bEnding = bFinale;
        if (bEnding) TidePcm::FadeGroup(Cues, TidePcm::StreetTag, .095f);
        if (!bEnding)
        {
            TidePcm::FadeGroup(Cues, TidePcm::FinaleTag, .46f);
        }
        Mix(.81f);
    }
    if (bEnding && bRain)
    {
        if (!Weather.IsValid())
        {
            Weather = StartLoop(TEXT("Rain"), .84f, 1.14f);
        }
    }
    else
    {
        RetireLoop(Weather, .91f);
    }
}

void UTideAudio::StopCues()
{
    Speech.Reset();
    for (const auto& Item : Cues)
    {
        if (UAudioComponent* Voice = Item.Get())
        {
            Voice->Stop();
        }
    }
    Cues.Reset();
}

void UTideAudio::SetMuted(bool bMuted)
{
    bMasterMuted = bMuted;
    if (bMasterMuted)
    {
        StopCues();
        Mix(.29f);
    }
    if (Score.IsValid())
    {
        Score->SetVolumeMultiplier(bMasterMuted ? 0.f : 1.f);
    }
    if (Weather.IsValid())
    {
        Weather->SetVolumeMultiplier(bMasterMuted ? 0.f : 1.f);
    }
}

void UTideAudio::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    StopCues();
    if (Score.IsValid())
    {
        Score->Stop();
    }
    if (Weather.IsValid())
    {
        Weather->Stop();
    }
    Score.Reset();
    Weather.Reset();
    Clips.Reset();
    Super::EndPlay(EndPlayReason);
}
