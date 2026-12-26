#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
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
    // The brine helper's loop has no master: make it once, kept as the clip
    // Name, so LoopOn plays it like any other. Nothing is read or written.
    void MakeBrineDrum(const FString& Name);
    // A linear gain on the score only, for places whose own sounds should lead (1 restores it).
    void DuckScore(float Linear);
    // For the benchmark's duck reading: a gain on the score alone, on top of
    // the mix and applied at once, so the meter can hear the mix without it (1 restores it).
    void BenchScoreGain(float Linear);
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
    void StreetFoley(int32 Resident, bool AtWork, bool Left, float Meters, const FVector& Contact);
    void SetQuiet(bool bQuiet, bool bConversation = false);
    void SetMuted(bool bMuted);
    void SetTrial(bool Active);
    void SetTrialPaused(bool Paused);
    void SetFinale(bool bFinale, bool bRain = false);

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
    enum class ESpace : uint8 { Step, Work, Machine, Bell, Swarm, Battle, Voice, Gun, Count };
    UAudioComponent* Emit(USoundWaveProcedural* Wave, ESpace Space, const FVector& Position,
                          USceneComponent* Parent, float Level, float Pitch = 1.f, FName Bone = NAME_None);
    UPROPERTY(Transient) TArray<TObjectPtr<USoundAttenuation>> Profiles;
    UPROPERTY(Transient) TArray<TObjectPtr<UReverbEffect>> Rooms;
    UAudioComponent* StartLoop(const FString& Name, float Level, float Duration);
    void RetireLoop(TWeakObjectPtr<UAudioComponent>& Loop, float Duration);
    float ScoreLevel() const;
    bool StartOrchestra();
    TSharedPtr<class FTideOrchestra, ESPMode::ThreadSafe> Orchestra;
    TWeakObjectPtr<UAudioComponent> TrialVoice;
    uint8 Flight = 0;
    bool bConversationPage = false;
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
    int32 Area = 0;
    int32 Foot = 2;
    bool bDialogueQuiet = false;
    float ScoreDuck = 1.f;
    float BenchScore = 1.f;
    bool bMasterMuted = false;
    bool bTrial = false;
    bool bEnding = false;
};
