#include "Tide.h"
#include "ViewHands.h"
#include "TideAudio.h"
#include "Misc/ConfigCacheIni.h"

namespace Comfort
{
    constexpr auto Group=TEXT("Torrid.Preferences");
    constexpr int Number=7;
    constexpr int Range[Number]={6,7,2,2,2,3,2};
    // With the new sounds the Audio row also says what the game is heard through. 1 has always been off.
    int Choices(int Index){return Index==4 && UTideAudio::NewSounds()?4:Range[Index];}
    const TCHAR* const Heard[]={TEXT("On"),TEXT("Off"),TEXT("Headphones"),TEXT("Speakers")};
    const TCHAR* Names[Number]={TEXT("Look"),TEXT("FieldOfView"),TEXT("Invert"),TEXT("Bobbing"),TEXT("Audio"),TEXT("Guide"),TEXT("Film")};
}

void ATidePawn::ReadPreferences()
{
    if(!bTest)
        for(int i=0;i<Comfort::Number;i++)
        {
            int32 Read=0;
            if(GConfig->GetInt(Comfort::Group,Comfort::Names[i],Read,GGameUserSettingsIni)) Prefs[i]=Read>=0 && Read<Comfort::Choices(i)?Read:i==4?0:FMath::Clamp(Read,0,Comfort::Range[i]-1);
        }
    bMuted=Prefs[4]==1;
    Sound->SetMuted(bMuted);Sound->SetOutput(FMath::Max(0,Prefs[4]-1));
}

void ATidePawn::PreferenceRows()
{
    const TCHAR* Guides[]={TEXT("Full"),TEXT("Compass only"),TEXT("Minimal")};
    Options={
        FString::Printf(TEXT("Look sensitivity|%d%%"),50+Prefs[0]*25),
        FString::Printf(TEXT("Field of view|%d degrees"),ViewHands::WorldFov(Prefs[1])),
        FString::Printf(TEXT("Vertical look|%s"),Prefs[2]?TEXT("Inverted"):TEXT("Standard")),
        FString::Printf(TEXT("Head movement|%s"),Prefs[3]?TEXT("Still"):TEXT("Natural")),
        FString::Printf(TEXT("Audio|%s"),Comfort::Heard[Prefs[4]]),
        FString::Printf(TEXT("Navigation|%s"),Guides[Prefs[5]]),
        FString::Printf(TEXT("Cinematics|%s"),Prefs[6]?TEXT("Skip"):TEXT("Play")),
        TEXT("Restore defaults"),
        TEXT("Back")
    };
}

void ATidePawn::Tune(int32 Index,int32 Step)
{
    if(Index<0||Index>=Options.Num()) return;
    if(Index==8) { Back(); return; }
    if(Index==7)
    {
        int Defaults[]={2,2,0,0,0,0,0};
        for(int i=0;i<Comfort::Number;i++) Prefs[i]=Defaults[i];
    }
    else Prefs[Index]=(Prefs[Index]+Comfort::Choices(Index)+Step)%Comfort::Choices(Index);
    bMuted=Prefs[4]==1;
    Sound->SetMuted(bMuted);Sound->SetOutput(FMath::Max(0,Prefs[4]-1));
    if(!bTest)
    {
        for(int i=0;i<Comfort::Number;i++)
            GConfig->SetInt(Comfort::Group,Comfort::Names[i],Prefs[i],GGameUserSettingsIni);
        GConfig->Flush(false,GGameUserSettingsIni);
    }
    PreferenceRows(); Selected=Index;
}

void ATidePawn::InputDevice(APlayerController* PC)
{
    // Only real edges and intentional analog motion should switch the hints.
    // Check button edges first so a resting stick cannot mask a keyboard press.
    static const FKey PadButtons[]={
        EKeys::Gamepad_FaceButton_Bottom,EKeys::Gamepad_FaceButton_Right,
        EKeys::Gamepad_FaceButton_Top,EKeys::Gamepad_FaceButton_Left,
        EKeys::Gamepad_DPad_Up,EKeys::Gamepad_DPad_Down,EKeys::Gamepad_DPad_Left,EKeys::Gamepad_DPad_Right,
        EKeys::Gamepad_LeftShoulder,EKeys::Gamepad_RightShoulder,EKeys::Gamepad_LeftTrigger,EKeys::Gamepad_RightTrigger,
        EKeys::Gamepad_LeftThumbstick,EKeys::Gamepad_RightThumbstick,EKeys::Gamepad_Special_Left,EKeys::Gamepad_Special_Right
    };
    static const FKey DeskButtons[]={
        EKeys::W,EKeys::A,EKeys::S,EKeys::D,EKeys::Up,EKeys::Down,EKeys::Left,EKeys::Right,
        EKeys::LeftControl,EKeys::LeftShift,EKeys::E,EKeys::Q,EKeys::J,EKeys::I,EKeys::P,EKeys::R,
        EKeys::C,EKeys::V,EKeys::F,EKeys::G,EKeys::H,EKeys::Escape,EKeys::Enter,EKeys::SpaceBar,EKeys::Tab,
        EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::F2,EKeys::F5,EKeys::F9,EKeys::F10,
        EKeys::LeftMouseButton,EKeys::RightMouseButton,EKeys::MouseScrollUp,EKeys::MouseScrollDown
    };
    for(const FKey& Key:PadButtons)
        if(PC->WasInputKeyJustPressed(Key)) { bPad=true;return; }
    for(const FKey& Key:DeskButtons)
        if(PC->WasInputKeyJustPressed(Key)) { bPad=false;return; }
    static const FKey Axes[]={
        EKeys::Gamepad_LeftX,EKeys::Gamepad_LeftY,EKeys::Gamepad_RightX,EKeys::Gamepad_RightY,
        EKeys::Gamepad_LeftTriggerAxis,EKeys::Gamepad_RightTriggerAxis
    };
    for(const FKey& Axis:Axes)
        if(FMath::Abs(PC->GetInputAnalogKeyState(Axis))>.2f) { bPad=true;return; }
    if(bPad)
    {
        float DX=0,DY=0;
        PC->GetInputMouseDelta(DX,DY);
        if(FMath::Abs(DX)+FMath::Abs(DY)>.01f) bPad=false;
    }
}
