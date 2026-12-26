#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "SoundPath.h"
#include "TideAudio.generated.h"

class UAudioComponent;
class USoundWaveProcedural;
class USoundAttenuation;
class USceneComponent;
class UReverbEffect;

UCLASS()
class TORRID_API UTideAudio : public UActorComponent
{
    GENERATED_BODY()

public:
    FVector4 MouthPose(const FString& Node,float Seconds) const;
    float Articulation(const FString& Node,float Seconds) const;
    bool HasSpeech() const { return Speech.IsValid(); }
    void StartScore();
#if !UE_BUILD_SHIPPING
    bool VerifySpatial(const FVector& Listener);
    bool MeasureSpatial(int32 Phase, const FVector& Listener, const FVector& Right);
#endif
    // 0 exchange, 1 ferry, 2 Undercroft, 3 Quay, 4 Vey. Steps and listening follow the same index.
    void SetLocation(int32 InLocation);
    void Cue(const FString& Name);
    // World positions and component-local offsets are in Unreal centimetres.
    void CueAt(const FString& Name, const FVector& WorldPosition);
    void CueOn(const FString& Name, USceneComponent* Parent, FVector Offset = FVector::ZeroVector);
    // A looping voice on a component, spatialised like a cue in the machine or
    // the passing space. The caller keeps the component and stops it.
    UAudioComponent* LoopOn(const FString& Name, USceneComponent* Parent, FVector Offset, float Level, bool bMachine = true);
    // One part of a gun in the hands, on its bone. Files are 48 kHz 16-bit: mono on the bone, stereo (the street's echo) around
    // the player. Lead is silence before it, so the mixer times it to the sample. Warm reads the file ahead of the first use.
    bool GunWarm(const FString& Name);
    void GunCue(const FString& Name, USceneComponent* Gun, FName Bone, FName Group, float Lead, bool bSpeaking = false, bool bAway = false); // bAway: out in the street, not in the hand
    void GunStop(FName Group, float Fade);
    void StormCall(USceneComponent* Leader);
    // A Dryhand's own recordings, on the part they come from. Quiet while a story line is spoken.
    void WinderCue(const FString& Name, USceneComponent* Parent, const FVector& Offset, float Level);
    // Seconds in a recording, zero without one; and how far a jaw opens for it at that second.
    float ClipLength(const FString& Name);
    float ClipPose(const FString& Name, float Seconds) const;
    void StreetFoley(int32 Resident, bool AtWork, bool Left, float Meters, const FVector& Contact, bool Clockwork = false);
    void SetQuiet(bool bQuiet, bool bConversation = false);
    void SetMuted(bool bMuted);
    void SetTrial(bool Active);
    void SetTrialPaused(bool Paused);
    void SetFinale(bool bFinale, bool bRain = false);
    // The city's own sound bank (SoundBank.inl). Everything below does nothing without -NewSounds.
    // A call that could play returns false when its sound is missing, so the caller can fall back to the old cue.
    static bool NewSounds();
    bool HasBank(const FString& Name);
    int32 ShotsPlaying() const;
    bool Shot(const FString& Name, const FVector* At = nullptr, USceneComponent* Parent = nullptr, float Level = 1.f, float Spread = .03f);
    bool Footfall(const FString& Surface, bool Running);
    void Bed(const FString& Name, const FString& Under = FString());
    void TendBank();
    // 0 finds out by itself, 1 headphones, 2 speakers.
    void SetOutput(int32 Wanted);
    // How sound travels in the city (SoundPaths.inl). The houses round the player, in metres of the world, and the kind of place.
    enum class EPlace : uint8 { Street, Room, Tunnel, Market };
    void Walls(std::vector<SoundPath::FHouse>&& Near, EPlace Place);
    // The city was moved under the player's feet to keep its numbers small. Every sound in the air moves with it.
    void Rebase(const FVector& Move);
#if !UE_BUILD_SHIPPING
    // The measured walk (SoundWalk.inl) silences everything but its own test sounds.
    static bool Testing();
    UAudioComponent* TestSound(const TCHAR* Kind, USceneComponent* Source, bool bPaths, float Level, float Ear = -1.f);
#endif

protected:
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
#if !UE_BUILD_SHIPPING
    TSharedPtr<class FTideStereoMeter, ESPMode::ThreadSafe> StereoMeter;
#endif
    TMap<FString,TArray<FVector4f>> Gestures;
    void LoadGestures();
    float VolumePose(const FString& Node,float Seconds) const;
    USoundWaveProcedural* MakeWave(const FString& Name, bool bRepeat, bool bPointSource = false);
    void PlayCue(const FString& Name, const FVector* Position, USceneComponent* Parent);
    enum class ESpace : uint8 { Step, Work, Machine, Bell, Swarm, Battle, Voice, Gun, Far, Count };
    UAudioComponent* Emit(USoundWaveProcedural* Wave, ESpace Space, const FVector& Position,
                          USceneComponent* Parent, float Level, float Pitch = 1.f, FName Bone = NAME_None);
    UPROPERTY(Transient) TArray<TObjectPtr<USoundAttenuation>> Profiles;
    UPROPERTY(Transient) TArray<TObjectPtr<UReverbEffect>> Rooms;
    UAudioComponent* StartLoop(const FString& Name, float Level, float Duration);
    void RetireLoop(TWeakObjectPtr<UAudioComponent>& Loop, float Duration);
    static float ScoreRoom();
    float ScoreLevel() const;
    bool StartOrchestra();
    TSharedPtr<class FTideOrchestra, ESPMode::ThreadSafe> Orchestra;
    TWeakObjectPtr<UAudioComponent> TrialVoice;
    uint8 Flight = 0;
    bool bConversationPage = false;
    float ScoreDuck = 1.f;
    void Mix(float Duration);
    void SpeechFinished(UAudioComponent* Finished);
    void InterruptSpeech();
    void StopCues();

    // Each procedural voice has its own playback cursor. Voices share immutable WAV data.
    TMap<FString, TSharedPtr<const TArray<uint8>, ESPMode::ThreadSafe>> Clips, MonoClips, GunClips;
    TWeakObjectPtr<UAudioComponent> Score;
    TWeakObjectPtr<UAudioComponent> Weather;
    TWeakObjectPtr<UAudioComponent> Speech;
    TWeakObjectPtr<UAudioComponent> StormVoice;
    TArray<TWeakObjectPtr<UAudioComponent>> Cues;
    static constexpr int32 StreetCount = 22;
    double StreetStepDue[StreetCount] = {};
    double StreetWorkDue[StreetCount] = {};
    uint8 StreetTakes[StreetCount*3] = {};
    double FadeUntil = 0.0;
    FString NextTake(const FString& Name, int32 Takes);
    TMap<FString, bool> Installed;
    TMap<FString, FIntPoint> RecentTakes;
    TWeakObjectPtr<UAudioComponent> Beds[2];
    TArray<TWeakObjectPtr<UAudioComponent>> FadingBeds;
    FString BedName[2];
    float BedGain = 1.f;
    struct FTravel
    {
        TWeakObjectPtr<UAudioComponent> Voice;
        TWeakObjectPtr<USceneComponent> Parent;
        FVector At = FVector::ZeroVector;      // on Parent, or in the world
        FVector Source = FVector::ZeroVector, Ear = FVector::ZeroVector, Corner = FVector::ZeroVector;
        FVector Way = FVector::ForwardVector;  // the direction it is heard from, eased
        double Inner = 0., Outer = 0.;         // cm
        double Rest = 0., Metres = 0., Heard = 0., Straight = 0.; // metres: beyond the corner, the whole way, as loud as at, straight
        double Gain = 1., GainNow = 1., Cutoff = 20000., CutoffNow = 20000., Closing = 0., Due = 0., Shade = 20000.;
        float Pitch = 1.f, PitchSet = 1.f;
        bool bAttached = false, bClear = true, bFar = false;
        double Eased = 1.;                     // 1 when it plays from exactly where it is
    };
    TArray<FTravel> Travels;
    std::vector<SoundPath::FHouse> Houses;
    double WallsSeen = -10.;
    SoundPath::FEcho EchoNow = {-1., 0., 0.};
    int32 EchoTurn = 0;
    bool bPathsOff = false, bTestVoice = false;
    UPROPERTY(Transient) TArray<TObjectPtr<UReverbEffect>> Echoes;
    bool PathsOn() const;
    FVector EarNow(FVector* Ahead = nullptr) const;
    int32 OutputWanted = 0, OutputTold = -1;
    float EarLevel = .5f; // how much quieter the far ear is on headphones, 0 to 1; measured with the ear stops of SoundWalk.inl
    UPROPERTY(Transient) TMap<int32, TObjectPtr<UObject>> EarSets;
    UObject* EarSet();
    bool Headphones();
    void Follow(FTravel& T, const FVector& Ear, double Dt, bool bFirst);
    void TendTravel();
    double BedDuckUntil = 0.0, BedReady = 0.0;
    int32 Strides = 0;
    int32 Area = 0;
    int32 Foot = 2;
    bool bDialogueQuiet = false;
    bool bMasterMuted = false;
    bool bTrial = false;
    bool bEnding = false;
};
