// The ears for headphones. Unreal's own "Simple ITD" was tried first and measured on 26 December: a sound straight ahead came out
// 4.4 dB louder on the right, one on the left had no level difference at all, and at 30 degrees it already sat fully to the side.
// Config/DefaultEngine.ini chooses this one by its name. TideAudio.cpp only asks for it on headphones, sound by sound.
#include "EarPlugin.h"
#include "CoreMinimal.h"
#include "EarModel.h"
#include "Features/IModularFeatures.h"
#include "IAudioExtensionPlugin.h"

namespace
{
    class FTorridEars final : public IAudioSpatialization
    {
    public:
        using IAudioSpatialization::OnInitSource;
        virtual void Initialize(const FAudioPluginInitializationParams Given) override
        {
            Rate = Given.SampleRate;
            Voices.SetNum(int32(Given.NumSources));
            for (EarModel::FVoice& Voice : Voices) Voice.Start(Rate);
        }
        virtual void Shutdown() override { Voices.Reset(); }
        virtual bool IsSpatializationEffectInitialized() const override { return Voices.Num() > 0; }
        virtual void OnInitSource(const uint32 Id, const FName& User, USpatializationPluginSourceSettingsBase* Settings) override
        {
            if (Voices.IsValidIndex(int32(Id))) Voices[int32(Id)].Start(Rate);
        }
        // The mixer may call this for several sounds at once. Each touches only its own voice.
        virtual void ProcessAudio(const FAudioPluginSourceInputData& Given, FAudioPluginSourceOutputData& Made) override
        {
            if (!Given.AudioBuffer || !Given.SpatializationParams || Given.NumChannels != 1 || !Voices.IsValidIndex(Given.SourceId)) return;
            const int32 Frames = FMath::Min(Given.AudioBuffer->Num(), Made.AudioBuffer.Num() / 2);
            if (Frames <= 0) return;
            const FSpatializationParams& Where = *Given.SpatializationParams;
            // The mixer's own axes: X up, Y right, Z backwards, length 1. Very close sounds move to the middle of the head.
            const double Side = double(Where.EmitterPosition.Y) * (1. - FMath::Clamp(double(Where.NonSpatializedAmount), 0., 1.));
            // Half in each ear is as loud as the mixer's panning straight ahead, so a sound doesn't change when headphones come in.
            Voices[Given.SourceId].Run(Given.AudioBuffer->GetData(), Made.AudioBuffer.GetData(), Frames, Side, .5);
        }
    private:
        double Rate = 48000.;
        TArray<EarModel::FVoice> Voices;
    };

    class FTorridEarsFactory final : public IAudioSpatializationFactory
    {
    public:
        virtual FString GetDisplayName() override { return TEXT("Torrid Ears"); }
        virtual bool SupportsPlatform(const FString& Platform) override { return true; }
        virtual TAudioSpatializationPtr CreateNewSpatializationPlugin(FAudioDevice* Device) override
        {
            UE_LOG(LogTemp, Display, TEXT("TORRID SOUND OUT ears made for a device"));
            return TAudioSpatializationPtr(new FTorridEars());
        }
    };
    FTorridEarsFactory TorridEarsFactory;
}

void EarPlugin::Register() { IModularFeatures::Get().RegisterModularFeature(IAudioSpatializationFactory::GetModularFeatureName(), &TorridEarsFactory); }
void EarPlugin::Unregister() { IModularFeatures::Get().UnregisterModularFeature(IAudioSpatializationFactory::GetModularFeatureName(), &TorridEarsFactory); }
