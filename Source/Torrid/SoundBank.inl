// The sound bank made for the city (Docs/Sound). Included by TideAudio.cpp.
// Off until -NewSounds is given and the WAVs are installed, so the sounds the game has today stay as they are.
// SoundBankTable.inl is written by Tools/soundbank/build.py from bank.json.

namespace TideBank
{
    // What a sound is for decides what gives way to what. A line of dialogue lowers everything below Voice,
    // a fight or a power lowers the city, and the city never lowers anything.
    enum class ERank : uint8 { City, Body, World, Signal, Fight };
    struct FEntry { const TCHAR* Name; int32 Takes; float Level; ERank Rank; bool Stereo; bool Loop; };
    constexpr FEntry Table[] = {
#include "SoundBankTable.inl"
    };
    const FEntry* Find(const FString& Name)
    {
        static const TMap<FString, const FEntry*> Index = []
        {
            TMap<FString, const FEntry*> M;
            for (const auto& E : Table) M.Add(E.Name, &E);
            return M;
        }();
        const auto* E = Index.Find(Name);
        return E ? *E : nullptr;
    }
    const FName BedTag(TEXT("CityBed"));
    const FName ShotTag(TEXT("BankShot"));
}

bool UTideAudio::NewSounds()
{
    static const bool On = FParse::Param(FCommandLine::Get(), TEXT("NewSounds"));
    return On;
}

bool UTideAudio::HasBank(const FString& Name)
{
    if (!NewSounds()) return false;
    if (const bool* Known = Installed.Find(Name)) return *Known;
    const auto* Entry = TideBank::Find(Name);
    const FString File = Entry && !Entry->Loop ? Name + TEXT("1") : Name;
    const bool Here = Entry && FPaths::FileExists(FPaths::ProjectContentDir() / TEXT("AudioSource") / (File + TEXT(".wav")));
    if (!Here) UE_LOG(LogTemp, Warning, TEXT("TORRID BANK %s is not installed"), *Name);
    return Installed.Add(Name, Here);
}

// A take that is neither of the last two, so a sound heard often does not repeat itself.
FString UTideAudio::NextTake(const FString& Name, int32 Takes)
{
    FIntPoint& Recent = RecentTakes.FindOrAdd(Name, FIntPoint(0, 0));
    int32 Take = 1;
    if (Takes == 2) Take = Recent.X == 1 ? 2 : 1;
    else if (Takes > 2) do { Take = FMath::RandRange(1, Takes); } while (Take == Recent.X || (Takes > 3 && Take == Recent.Y));
    Recent = FIntPoint(Take, Recent.X);
    return Name + FString::FromInt(Take);
}

int32 UTideAudio::ShotsPlaying() const
{
    int32 Busy = 0;
    for (const auto& Item : Cues) if (Item.IsValid() && Item->ComponentHasTag(TideBank::ShotTag)) ++Busy;
    return Busy;
}

// Played on Parent, at a point in the world, or in the player's own ears when neither is given.
bool UTideAudio::Shot(const FString& Name, const FVector* At, USceneComponent* Parent, float Level, float Spread)
{
    if (!HasBank(Name)) return false;
#if !UE_BUILD_SHIPPING
    if (Testing()) return true;
#endif
    const auto& Entry = *TideBank::Find(Name);
    if (Entry.Loop) return false;
    if (bMasterMuted || bEnding || (Parent && (!IsValid(Parent) || !Parent->IsRegistered()))) return true;
    const bool Talk = bDialogueQuiet || Speech.IsValid();
    if (Talk && Entry.Rank == TideBank::ERank::City) return true;
    Cues.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& Item) { return !Item.IsValid(); });
    const int32 Busy = ShotsPlaying();
    // The city gives up its voices first, then the player's own cloth and leather.
    if (Busy >= (Entry.Rank == TideBank::ERank::City ? 8 : Entry.Rank == TideBank::ERank::Body ? 14 : 24))
    {
        UE_LOG(LogTemp, Display, TEXT("TORRID BANK full %s busy=%d"), *Name, Busy);
        return true;
    }
    const bool InWorld = At || Parent;
    const FString Take = NextTake(Name, Entry.Takes);
    USoundWaveProcedural* Wave = MakeWave(Take, false, InWorld);
    if (!Wave) return false;
    const float Pitch = FMath::FRandRange(1.f - Spread, 1.f + Spread);
    const float Volume = Entry.Level * Level * FMath::FRandRange(.9f, 1.f) * (Talk ? .5f : 1.f);
    const ESpace Space = Entry.Rank == TideBank::ERank::City ? ESpace::Far : Name == TEXT("DH_Step") ? ESpace::Machine : Entry.Rank == TideBank::ERank::Body ? ESpace::Step :
        Entry.Rank == TideBank::ERank::Fight ? ESpace::Battle : ESpace::Machine;
    UAudioComponent* Voice = InWorld ? Emit(Wave, Space, At ? *At : FVector::ZeroVector, Parent, Volume, Pitch)
                                     : UGameplayStatics::SpawnSound2D(this, Wave, Volume, Pitch);
    // One line for every sound asked for, so a tape can be checked against what the game meant to play.
    FVector Ear = FVector::ZeroVector, Ahead, Right;
    if (const APlayerController* Player = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr) Player->GetAudioListenerPosition(Ear, Ahead, Right);
    const FVector Spot = Parent ? Parent->GetComponentLocation() : At ? *At : Ear;
    FString Went;
    if (Voice && Travels.Num() && Travels.Last().Voice.Get() == Voice)
    {
        const FTravel& T = Travels.Last();
        Went = FString::Printf(TEXT(" way=%.1f clear=%d gain=%.2f cutoff=%.0f"), T.Metres, T.bClear, T.Gain, T.Cutoff);
    }
    UE_LOG(LogTemp, Display, TEXT("TORRID BANK play %s volume=%.3f pitch=%.3f metres=%.1f voice=%d busy=%d%s"),
        *Take, Volume, Pitch, FVector::Dist(Spot, Ear) / 100., Voice != nullptr, Busy, *Went);
    if (!Voice) return true;
    Voice->ComponentTags.Add(TideBank::ShotTag);
    Voice->StopDelayed(Wave->Duration / Pitch + .08f);
    Cues.Emplace(Voice);
    if (Entry.Rank >= TideBank::ERank::Signal)
        BedDuckUntil = FMath::Max(BedDuckUntil, FPlatformTime::Seconds() + FMath::Min(double(Wave->Duration), 3.));
    return true;
}

// One step of the player: the sole on its surface, and on a separate layer the coat, the leather and the gear.
bool UTideAudio::Footfall(const FString& Surface, bool Running)
{
    const FString Run = Surface + TEXT("Run");
    const bool OwnRun = Running && TideBank::Find(Run) && HasBank(Run);
    if (!Shot(OwnRun ? Run : Surface, nullptr, nullptr, OwnRun || !Running ? 1.f : 1.25f, .035f)) return false;
    ++Strides;
    Shot(Running ? TEXT("FO_CoatRun") : TEXT("FO_Coat"), nullptr, nullptr, 1.f, .05f);
    if (Strides % 4 == 1) Shot(TEXT("FO_Buckle"), nullptr, nullptr, Running ? 1.2f : .8f, .06f);
    if (Strides % 7 == 3) Shot(TEXT("FO_Leather"), nullptr, nullptr, .8f, .05f);
    return true;
}

// The place's own air. A new place fades in under the old one. An empty name fades the city out.
void UTideAudio::Bed(const FString& Name, const FString& Under)
{
#if !UE_BUILD_SHIPPING
    if (Testing()) return;
#endif
    const FString* Wanted[] = {&Name, &Under};
    for (int32 I = 0; I < 2; ++I)
    {
        if (BedName[I] == *Wanted[I]) continue;
        if (UAudioComponent* Old = Beds[I].Get())
        {
            Old->FadeOut(3.2f, 0.f, EAudioFaderCurve::SCurve);
            FadingBeds.Emplace(Old);
        }
        Beds[I].Reset();
        BedName[I] = *Wanted[I];
        if (Wanted[I]->IsEmpty() || !HasBank(*Wanted[I]) || !TideBank::Find(*Wanted[I])->Loop) continue;
        if (UAudioComponent* Fresh = StartLoop(*Wanted[I], TideBank::Find(*Wanted[I])->Level * BedGain, 2.6f))
        {
            Fresh->ComponentTags.Add(TideBank::BedTag);
            Beds[I] = Fresh;
            UE_LOG(LogTemp, Display, TEXT("TORRID BANK bed %s layer=%d volume=%.3f"), **Wanted[I], I, TideBank::Find(*Wanted[I])->Level * BedGain);
            BedReady = FPlatformTime::Seconds() + 2.6;
        }
    }
}

void UTideAudio::TendBank()
{
    if (!NewSounds()) return;
    TendTravel();
    FadingBeds.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& Item) { return !Item.IsValid(); });
    const double Now = FPlatformTime::Seconds();
    const float Wanted = bMasterMuted || bEnding ? 0.f : Speech.IsValid() || bConversationPage ? .3f : bDialogueQuiet ? .45f : bTrial ? .35f :
        Now < BedDuckUntil ? .5f : 1.f;
    if (FMath::IsNearlyEqual(Wanted, BedGain) || Now < BedReady) return;
    // Down quickly, so the word or the blow is clear, and back slowly, so nobody hears the city return.
    const float Time = Wanted < BedGain ? .18f : 1.6f;
    BedGain = Wanted;
    for (int32 I = 0; I < 2; ++I)
        if (UAudioComponent* Voice = Beds[I].Get())
            Voice->AdjustVolume(Time, TideBank::Find(BedName[I])->Level * BedGain, EAudioFaderCurve::SCurve);
    if (Wanted < 1.f) BedReady = Now + Time;
}
