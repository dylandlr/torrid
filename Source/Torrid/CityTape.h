#pragma once

// -CityTape with -PlaySpeed: writes down what the game itself plays on the 60 second walk, so its real mix can be heard and measured.
// Leave out -NoSound. The result is Saved/Screenshots/CityTape.wav, 16 bit stereo.
#include "CoreMinimal.h"
#include "AudioDevice.h"
#include "ISubmixBufferListener.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeLock.h"

class FCityTape final : public ISubmixBufferListener
{
public:
    static constexpr int32 Longest=62*48000*2; // samples
    static void Begin(FAudioDevice* From)
    {
        if(!From){UE_LOG(LogTemp,Error,TEXT("CITYTAPE no audio device"));return;}
        FApp::SetUnfocusedVolumeMultiplier(1.f); // a window without the focus is muted by default
        Only()=MakeShared<FCityTape,ESPMode::ThreadSafe>();
        Only()->Pcm.Reserve(Longest);
        From->RegisterSubmixBufferListener(Only().ToSharedRef(),From->GetMainSubmixObject());
    }
    static void End(FAudioDevice* From)
    {
        if(!Only())return;
        if(From)From->UnregisterSubmixBufferListener(Only().ToSharedRef(),From->GetMainSubmixObject());
        Only()->Save();
        Only().Reset();
    }
    virtual void OnNewSubmixBuffer(const USoundSubmix*,float* Data,int32 Count,int32 Channels,int32 SampleRate,double) override
    {
        FScopeLock Guard(&Gate);
        if(Done || Channels<1 || Pcm.Num()>=Longest)return;
        Rate=SampleRate;Wide=Channels;
        for(int32 I=0;I+Channels<=Count;I+=Channels)
        {
            float L=Data[I],R=Channels>1?Data[I+1]:L;
            // Fold a surround output down: centre, then the pairs beside and behind. The fourth channel is the deep one and is left out.
            if(Channels>2){L+=.707f*Data[I+2];R+=.707f*Data[I+2];}
            for(int32 C=4;C+1<Channels;C+=2){L+=.707f*Data[I+C];R+=.707f*Data[I+C+1];}
            Pcm.Add(L);Pcm.Add(R);
        }
    }
    virtual const FString& GetListenerName() const override {static const FString Name(TEXT("CityTape"));return Name;}
private:
    static TSharedPtr<FCityTape,ESPMode::ThreadSafe>& Only(){static TSharedPtr<FCityTape,ESPMode::ThreadSafe> Tape;return Tape;}
    void Save()
    {
        FScopeLock Guard(&Gate);
        Done=true;
        float Top=0.f;
        for(const float V:Pcm)Top=FMath::Max(Top,FMath::Abs(V));
        TArray<uint8> File;
        auto Put=[&File](uint32 V,int32 Bytes){for(int32 I=0;I<Bytes;++I)File.Add(uint8(V>>(8*I)));};
        auto Tag=[&File](const ANSICHAR* Four){for(int32 I=0;I<4;++I)File.Add(uint8(Four[I]));};
        const uint32 Size=uint32(Pcm.Num())*2;
        File.Reserve(int32(44+Size));
        Tag("RIFF");Put(36+Size,4);Tag("WAVE");Tag("fmt ");Put(16,4);Put(1,2);Put(2,2);Put(uint32(Rate),4);Put(uint32(Rate)*4,4);Put(4,2);Put(16,2);Tag("data");Put(Size,4);
        for(const float V:Pcm)Put(uint16(int16(FMath::RoundToInt(FMath::Clamp(V,-1.f,1.f)*32767.f))),2);
        const bool Kept=FFileHelper::SaveArrayToFile(File,*(FPaths::ProjectSavedDir()/TEXT("Screenshots/CityTape.wav")));
        UE_LOG(LogTemp,Display,TEXT("CITYTAPE saved %d seconds %.2f rate %d channels %d peak %.3f"),Kept?1:0,Pcm.Num()/2./FMath::Max(1,Rate),Rate,Wide,Top);
    }
    TArray<float> Pcm;
    FCriticalSection Gate;
    int32 Rate=48000,Wide=0;
    bool Done=false;
};
