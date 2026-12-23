#pragma once

// Writes down what the game itself plays while the guns are filmed, so that a film can carry the real mix.
//   -TideTest=Bell -LacquerShots [-Capstan] -GunTape
// The same steps as the film, but against the clock on the wall and without pictures. Leave out -UseFixedTimeStep and -NoSound.
// The result is Saved/Screenshots/GunTape.wav, 16 bit stereo, and it starts with the film's first picture.
#include "CoreMinimal.h"
#include "AudioDevice.h"
#include "HAL/PlatformTime.h"
#include "ISubmixBufferListener.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeLock.h"

class FGunTape final : public ISubmixBufferListener
{
public:
    static constexpr double Longest=20; // s
    void Begin(FAudioDevice* From)
    {
        Began=FPlatformTime::Seconds();
        Pcm.Reserve(int32(Longest*48000)*2);
        FApp::SetUnfocusedVolumeMultiplier(1.f); // a window without the focus is muted by default
        Open=true;
        if(From)From->RegisterSubmixBufferListener(AsShared_(),From->GetMainSubmixObject());
        else UE_LOG(LogTemp,Error,TEXT("TORRID GUN TAPE no audio device"));
    }
    // True once the wall clock has reached this step of a film with 60 a second.
    bool Due(int32 Step)const{return FPlatformTime::Seconds()-Began>=Step/60.;}
    void End(FAudioDevice* From)
    {
        if(From)From->UnregisterSubmixBufferListener(AsShared_(),From->GetMainSubmixObject());
        FScopeLock Only(&Gate);
        Open=false;
        double Sum=0;float Top=0;
        for(const float V:Pcm){Sum+=double(V)*V;Top=FMath::Max(Top,FMath::Abs(V));}
        TArray<uint8> File;
        auto Put=[&](uint32 V,int32 Bytes){for(int32 I=0;I<Bytes;++I)File.Add(uint8(V>>(8*I)));};
        auto Tag=[&](const ANSICHAR* Four){for(int32 I=0;I<4;++I)File.Add(uint8(Four[I]));};
        const uint32 Size=uint32(Pcm.Num())*2;
        File.Reserve(44+Size);
        Tag("RIFF");Put(36+Size,4);Tag("WAVE");Tag("fmt ");Put(16,4);Put(1,2);Put(2,2);Put(Rate,4);Put(Rate*4,4);Put(4,2);Put(16,2);Tag("data");Put(Size,4);
        for(const float V:Pcm)Put(uint16(int16(FMath::RoundToInt(FMath::Clamp(V,-1.f,1.f)*32767.f))),2);
        const FString To=FPaths::ProjectSavedDir()/TEXT("Screenshots/GunTape.wav");
        const bool Kept=FFileHelper::SaveArrayToFile(File,*To);
        UE_LOG(LogTemp,Display,TEXT("TORRID GUN TAPE saved=%d seconds=%.3f clock=%.3f rate=%d channels=%d peak=%.3f level=%.5f"),
            int32(Kept),Pcm.Num()/2./FMath::Max(1,Rate),FPlatformTime::Seconds()-Began,Rate,Heard,Top,Pcm.Num()?FMath::Sqrt(Sum/Pcm.Num()):0.);
    }
    virtual void OnNewSubmixBuffer(const USoundSubmix*,float* Data,int32 Count,int32 Channels,int32 SampleRate,double) override
    {
        FScopeLock Only(&Gate);
        if(!Open || Channels<1 || Pcm.Num()>=int32(Longest*48000)*2)return;
        Rate=SampleRate;Heard=Channels;
        for(int32 I=0;I+Channels<=Count;I+=Channels)
        {
            float L=Data[I],R=Channels>1?Data[I+1]:L;
            // Fold a surround output down: centre, then the pairs beside and behind. The fourth channel is the deep one and is left out.
            if(Channels>2){L+=.707f*Data[I+2];R+=.707f*Data[I+2];}
            for(int32 C=4;C+1<Channels;C+=2){L+=.707f*Data[I+C];R+=.707f*Data[I+C+1];}
            Pcm.Add(L);Pcm.Add(R);
        }
    }
    virtual const FString& GetListenerName() const override {static const FString Name(TEXT("GunTape"));return Name;}
    static TSharedPtr<FGunTape,ESPMode::ThreadSafe>& Only_(){static TSharedPtr<FGunTape,ESPMode::ThreadSafe> Tape;return Tape;}
private:
    TSharedRef<ISubmixBufferListener,ESPMode::ThreadSafe> AsShared_()const{return Only_().ToSharedRef();}
    TArray<float> Pcm;
    FCriticalSection Gate;
    double Began=0;
    int32 Rate=48000,Heard=0;
    bool Open=false;
};
