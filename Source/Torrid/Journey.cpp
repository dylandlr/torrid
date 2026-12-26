#include "Tide.h"
#if !UE_BUILD_SHIPPING
#include "TideAudio.h"
#include "TideCinema.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "ProceduralMeshComponent.h"

// The test driver can observe state but only acts through player input.
// It runs in a disposable -UserDir, with bTest false, real films, sound, saves and collision.
void ATidePawn::RunJourney(APlayerController* PC)
{
    if(bShotDone || Clock<.85f) return;
    // This unattended, disposable process accepts simulated controller events.
    // Do not mix in key presses or mouse axes forwarded by the desktop viewport.
    if(auto* Viewport=GetWorld()->GetGameViewport()) Viewport->SetIgnoreInput(true);
    TSet<FKey> Desired;
    auto Apply=[&]()
    {
        for(const FKey& K:JourneyKeys)
            if(!Desired.Contains(K)) PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,IE_Released,0.f));
        for(const FKey& K:Desired)
            if(!JourneyKeys.Contains(K)) PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,IE_Pressed,1.f));
        JourneyKeys=Desired;
    };
    if(Clock<InputTime) {Apply();return;}
    float Elapsed=Clock-JourneySince;
    auto Finish=[&](bool Good)
    {
        UE_LOG(LogTemp,Display,TEXT("TORRID JOURNEY %s %s step=%d state=%d selected=%d node=%s focus=%d pos=%s view=%s bell=%d kills=%d hp=%.0f"),
            Good?TEXT("PASS"):TEXT("FAIL"),*Journey,InputStep,int(State),Selected,*Node,Focus,*Position.ToString(),*View.ToString(),Bell.Result,Bell.Kills,Bell.Life);
        bShotDone=true;
        FPlatformMisc::RequestExit(false);
    };
    auto Next=[&](const FKey& K=EKeys::Invalid,float Delay=.12f)
    {
        if(K.IsValid()) Desired.Add(K);
        UE_LOG(LogTemp,Display,TEXT("TORRID STEP %s %d %s state=%d node=%s x=%.0f y=%.0f"),
            *Journey,InputStep,*K.ToString(),int(State),*Node,Position.X,Position.Y);
        ++InputStep;
        JourneySince=Clock;
        InputTime=Clock+Delay;
    };
    auto Tap=[&](bool Expected,const FKey& K=EKeys::Enter,float Delay=.12f)
    {
        if(Expected) Next(K,Delay);
        else if(Elapsed>2) Finish(false);
    };
    auto AimAt=[&](FVector Point)
    {
        FRotator Delta=((Point-Position).Rotation()-View).GetNormalized();
        if(FMath::Abs(Delta.Yaw)>4) Desired.Add(Delta.Yaw>0?EKeys::Right:EKeys::Left);
        if(FMath::Abs(Delta.Pitch)>3.7) Desired.Add(Delta.Pitch>0?EKeys::Up:EKeys::Down);
    };
    auto WalkTo=[&](double X,double Y)
    {
        FVector2D To=FVector2D(X,Y)-FVector2D(Position);
        if(To.Size()<34) { Next(EKeys::Invalid,.26f);return; }
        // Keep to the middle of the lane on long straight approaches. Without a
        // lookahead limit the eight keyboard directions cause metres of drift.
        if(Journey==TEXT("City") && To.Size()>570.)
        {
            Desired.Add(EKeys::LeftShift);
            To.X=FMath::Clamp(To.X,-110.,110.);
            To.Y=FMath::Clamp(To.Y,-110.,110.);
        }
        else if(Journey==TEXT("City") && To.Size()>160.)
        {
            To.X=FMath::Clamp(To.X,-88.,88.);
            To.Y=FMath::Clamp(To.Y,-88.,88.);
        }
        auto D=To.GetRotated(-View.Yaw).GetSafeNormal();
        if(FMath::Abs(D.X)>.39) Desired.Add(D.X>0?EKeys::W:EKeys::S);
        if(FMath::Abs(D.Y)>.39) Desired.Add(D.Y>0?EKeys::D:EKeys::A);
    };
    auto Use=[&](int Id)
    {
        if(!Stations.IsValidIndex(Id)) {Finish(false);return;}
        if(Focus==Id) Next(EKeys::E);
        else AimAt(Stations[Id].At);
    };
    auto Skip=[&]()
    {
        if(bFilm && FilmTime>.42f && Cinema->GetFrame()) Next(EKeys::Escape,.21f);
    };
    auto NoKit=[&]()
    {
        if(!Shapes.Contains(TEXT("Warden0"))) return false;
        for(const auto& Part:Shapes)
            if(Part.Value && Part.Value->ComponentHasTag(TEXT("NinthBell")) && Part.Value->IsVisible()) return false;
        return true;
    };
    bool Title=State==EPage::Title, Walk=State==EPage::Walk, Settings=State==EPage::Settings;
    if(Elapsed>(Journey==TEXT("City")?32:60) || Clock>(Journey==TEXT("City")?595:145)) { Finish(false);return; }
    if(Journey==TEXT("Start"))
    {
        switch(InputStep)
        {
        case 0: Tap(Title && !HasSave() && NoKit(),EKeys::Three);break;
        case 1: Tap(Settings && Selected==0,EKeys::Gamepad_DPad_Right);break;
        case 2: Tap(Prefs[0]==3 && bPad,EKeys::Escape);break;
        case 3: Tap(Title && Selected==2 && !bPad);break;
        case 4: Tap(Settings,EKeys::Five);break;
        case 5: Tap(bMuted,EKeys::Five);break;
        case 6: Tap(!bMuted,EKeys::Escape);break;
        case 7: Tap(Title,EKeys::Four);break;
        case 8: Tap(Bell.Practice && Bell.Active,EKeys::Gamepad_FaceButton_Top);break;
        case 9: Tap(Bell.Weapon==1,EKeys::Three);break;
        case 10: Tap(Bell.Weapon==2,EKeys::MouseScrollUp);break;
        case 11: Tap(Bell.Weapon==3,EKeys::Escape,.4f);break;
        case 12: Tap(Bell.Paused,EKeys::Gamepad_Special_Right);break;
        case 13: Tap(!Bell.Paused,EKeys::Gamepad_FaceButton_Left);break;
        case 14: Tap(Bell.Freeze>0 && Bell.Flux<75,EKeys::G);break;
        case 15: Tap(Bell.Drops==1 && Bell.Flux>95,EKeys::V);break;
        case 16: Tap(Title && NoKit() && !HasSave(),EKeys::Two);break;
        case 17: Tap(State==EPage::Files,EKeys::Two);break;
        case 18: Tap(Title && Profile==1 && !HasSave(),EKeys::One);break;
        // A new story opens on the street, with no film and no question. M leads to the auction hall.
        case 19: Tap(Walk && Region && !bFilm && Node.IsEmpty(),EKeys::F5);break;
        case 20: Tap(Has(TEXT("rigger")) && Marks.Num()==1 && HasSave() && !bSaveError,EKeys::Invalid,1.5f);break;
        case 21: Tap(Walk && Region && Dawn<=0,EKeys::M,.5f);break;
        case 22: Tap(Walk && !Region && !bCity && Position.X<-1290,EKeys::Invalid);break;
        case 23: Tap(Walk,EKeys::P);break;
        case 24: Tap(bCamera && Framed(),EKeys::E,.55f);break;
        case 25: Tap(PrintCount()==1,EKeys::J);break;
        case 26: Tap(State==EPage::Album && Print,EKeys::Gamepad_DPad_Left);break;
        case 27: Tap(PrintIndex==3 && !Print,EKeys::Gamepad_DPad_Right);break;
        case 28: Tap(PrintIndex==0 && Print,EKeys::Escape);break;
        case 29: Tap(Walk && bCamera,EKeys::Escape);break;
        case 30: Tap(!bCamera,EKeys::R);break;
        case 31: Tap(Trail==1 && Aim==TEXT("quay"),EKeys::J);break;
        case 32: Tap(State==EPage::Book,EKeys::I);break;
        case 33: Tap(bInventory);break;
        case 34: Skip();break;
        case 35: Tap(bInventory && !bFilm,EKeys::Gamepad_FaceButton_Right);break;
        case 36: Tap(Walk,EKeys::Gamepad_DPad_Up);break;
        case 37: Tap(Bell.Active && !Bell.Practice && Bell.Life==120,EKeys::Two,.8f);break;
        case 38:
            if(Bell.Result!=0){Tap(Bell.Result==1 && Bell.Kills==9);break;}
            if(Bell.Next>0) break;
            for(const auto& M:Bell.Moths)
                if(M.Health>0){AimAt(M.At);break;}
            Desired.Add(EKeys::LeftMouseButton);
            if(Bell.Flux>=55 && Bell.Cast==0 && !JourneyKeys.Contains(EKeys::RightMouseButton))
                Desired.Add(EKeys::RightMouseButton);
            break;
        case 39: Tap(Walk && !Bell.Active && NoKit() && Has(TEXT("ninth")) && Has(TEXT("primed")),EKeys::F5);break;
        case 40: WalkTo(-986,-163);break;
        case 41: Use(0);break;
        case 42:
            if(Node==TEXT("iona") && Sound->Articulation(Node,Age)>.05f) Next(EKeys::One);
            break;
        case 43: Tap(Node==TEXT("summons"));break;
        case 44: Tap(Node==TEXT("seal") && Has(TEXT("warrant")));break;
        case 45: Tap(Walk && !bSaveError,EKeys::Escape);break;
        case 46: Tap(State==EPage::Pause,EKeys::Four);break;
        default: Finish(Title && bCanResume && HasSave() && !bSaveError && NoKit());break;
        }
    }
    else if(Journey==TEXT("Streets"))
    {
        // An ordinary first launch: on the street at once, able to walk.
        static FVector2D From;
        switch(InputStep)
        {
        case 0:
            if(LastChoice)From=LastChoice->BoroughAt;
            Tap(Walk && Region && !bFilm && Node.IsEmpty() && Has(TEXT("rigger")) && LastChoice && LastChoice->InBorough && HasSave(),EKeys::Invalid);
            break;
        case 1: if(Elapsed<1.6f)Desired.Add(EKeys::W);else Next(EKeys::F5,.4f);break;
        case 2: Tap(LastChoice && (LastChoice->BoroughAt-From).Size()>1. && Dawn<=0 && !bSaveError,EKeys::Escape);break;
        case 3: Tap(State==EPage::Pause,EKeys::Escape);break;
        default: Finish(Walk && Region && !bSaveError);break;
        }
    }
    else if(Journey==TEXT("StreetsKept"))
    {
        // A launch on the file that Start left in the auction hall: on the street, with everything it had earned.
        switch(InputStep)
        {
        case 0: Tap(Walk && Region && !bFilm && Node.IsEmpty() && Profile==1 && Has(TEXT("warrant")) && Has(TEXT("ninth")) && PrintCount()==1,EKeys::M,.5f);break;
        default: Finish(Walk && !Region && !bCity && !bSaveError && Has(TEXT("warrant")));break;
        }
    }
    else if(Journey==TEXT("Finish"))
    {
        switch(InputStep)
        {
        case 0: Tap(Title && Profile==1 && bCanResume && Prefs[0]==3,EKeys::Four);break;
        case 1: Tap(Settings,EKeys::Up);break;
        case 2: Tap(Selected==8,EKeys::Up);break;
        case 3: Tap(Selected==7);break;
        case 4: Tap(Prefs[0]==2 && !bMuted,EKeys::Escape);break;
        case 5: Tap(Title && Selected==3,EKeys::Two);break;
        case 6: Tap(State==EPage::Confirm);break;
        case 7: Tap(Title && bCanResume);break;
        case 8: Tap(Walk && Has(TEXT("warrant")) && Has(TEXT("ninth")) && Has(TEXT("primed")) &&
                    Trail==1 && PrintCount()==1 && Position.X>-1100,EKeys::P);break;
        case 9: Tap(bCamera,EKeys::J);break;
        case 10: Tap(State==EPage::Album && Print,EKeys::J);break;
        case 11: Tap(bCamera,EKeys::P);break;
        case 12: WalkTo(-867,135);break;
        case 13: WalkTo(-760,500);break;
        case 14: WalkTo(-317,500);break;
        case 15: WalkTo(216,504);break;
        case 16: Use(6);break;
        case 17: Tap(Node==TEXT("lens"));break;
        case 18: Skip();break;
        case 19: Tap(State==EPage::Vision && Has(TEXT("seen")));break;
        case 20: Tap(Node==TEXT("ferry"),EKeys::Three);break;
        case 21: Tap(Walk && bDeck,EKeys::F5);break;
        case 22: Tap(bDeck,EKeys::F9);break;
        case 23: Tap(bDeck && !bSaveError,EKeys::Tab);break;
        case 24: WalkTo(135,328);break;
        case 25: Use(7);break;
        case 26: Tap(Node==TEXT("orrery"),EKeys::Two);break;
        case 27: Tap(Node==TEXT("direct"));break;
        case 28: Tap(Node==TEXT("upper"));break;
        case 29: Skip();break;
        case 30: if(Age>2.9f) Tap(State==EPage::End && Ending==TEXT("White Linen"));break;
        case 31: Tap(Node==TEXT("upper") && !Has(TEXT("clinic")),EKeys::Two);break;
        case 32: Tap(Node==TEXT("orrery"),EKeys::Escape);break;
        case 33: Tap(Walk,EKeys::Escape);break;
        case 34: Tap(State==EPage::Pause,EKeys::Four);break;
        case 35: Tap(Title && bCanResume,EKeys::Three);break;
        case 36: Tap(State==EPage::Files,EKeys::Four);break;
        case 37: Tap(State==EPage::Archive && EndCount==1 && Memories.Contains(TEXT("white")));break;
        case 38: Skip();break;
        case 39: Tap(State==EPage::Archive && !bFilm,EKeys::Escape);break;
        default: Finish(State==EPage::Files && Selected==3 && !bSaveError);break;
        }
    }
    else if(Journey==TEXT("Meet"))
    {
        switch(InputStep)
        {
        case 0: Tap(Title && bCanResume && Profile==1);break;
        case 1: Tap(Walk,EKeys::C,.65f);break;
        case 2: WalkTo(31332,110);break;
        case 3:
            if(StreetPeople.Num()!=VeyResidents || Stations.Num()!=VeyLiftStart+Landings.Num())Finish(false);
            else Use(19+13);
            break;
        case 4:
            if(TalkingCitizen==13 && Node==TEXT("neighbor13") && Sound->Articulation(Node,Age)>.08f) Next(EKeys::One);
            break;
        case 5: Tap(TalkingCitizen==13 && Node==TEXT("neighbor13a") && Options.Num()==3,EKeys::Three);break;
        case 6: Tap(Walk && TalkingCitizen<0 && Has(TEXT("met13")),EKeys::C);break;
        default: Finish(!bCity && Has(TEXT("met13")) && !bSaveError);break;
        }
    }
    else if(Journey==TEXT("Directory"))
    {
        switch(InputStep)
        {
        case 0: Tap(Title && bCanResume && Profile==1);break;
        case 1: Tap(Walk,EKeys::C,.48f);break;
        case 2: Tap(Walk && bCity && CheckRounds(),EKeys::J);break;
        case 3: Tap(State==EPage::Book && !bDirectory,EKeys::Tab);break;
        case 4: Tap(bDirectory && PersonIndex==0,EKeys::Up);break;
        case 5: Tap(PersonIndex==VeyResidents-1,EKeys::Gamepad_DPad_Down);break;
        case 6: Tap(PersonIndex==0,EKeys::S);break;
        case 7: Tap(PersonIndex==1 && OnDuty.Num()==VeyResidents,EKeys::Gamepad_FaceButton_Bottom);break;
        case 8: Tap(FollowCitizen==1 && Aim==TEXT("neighbor01") && WalkLine.Num()>=2,EKeys::J);break;
        case 9: Tap(Walk,EKeys::F5,.66f);break;
        case 10: Tap(bCanResume && !bSaveError && LastChoice && LastChoice->RoundTimes.Num()==VeyResidents &&
                    LastChoice->FollowCitizen==1 && RoundTimes[1]>LastChoice->RoundTimes[1]+.34f,EKeys::F9);break;
        case 11: Tap(Walk && FollowCitizen==1 && LastChoice &&
                     FMath::Abs(RoundTimes[1]-LastChoice->RoundTimes[1])<.44f,EKeys::J);break;
        case 12: Tap(!bDirectory,EKeys::Gamepad_FaceButton_Top);break;
        case 13: Tap(bDirectory && PersonIndex==1,EKeys::Enter);break;
        case 14: Tap(FollowCitizen<0,EKeys::R);break;
        case 15: Tap(!bDirectory && Record>=0,EKeys::Gamepad_FaceButton_Right);break;
        case 16: Tap(Walk,EKeys::C);break;
        default: Finish(!bCity && !bSaveError);break;
        }
    }
    else if(Journey==TEXT("City"))
    {
        // Walk a continuous route. No position, look, mission or equipment mutations.
        if(InputStep==0) Tap(Title && bCanResume && Profile==1);
        else if(InputStep==1) Tap(Walk,EKeys::C,.55f);
        else if(InputStep==2) Tap(bCity && Homes.Num()==18 && StreetLights.Num()>0,EKeys::J);
        else if(InputStep==3) Tap(State==EPage::Book,EKeys::R);
        else if(InputStep==4) Tap(Homes.IsValidIndex(Record),EKeys::J);
        else if(InputStep<5+18*10)
        {
            static constexpr int Tour[]={13,12,14,15,16,17,11,10,9,6,7,8,2,0,1,3,4,5};
            int Stage=(InputStep-5)/10;
            int Id=Tour[Stage];
            auto Door=Doorways[Id];
            auto Desk=Homes[Id].At;
            double Street=35000+3200*(1-Id/6);
            double Side=Door.X>Street?1.:-1.;
            switch((InputStep-5)%10)
            {
                case 0: WalkTo(Street,0);break;
                case 1: WalkTo(Street,Door.Y);break;
                case 2: WalkTo(Door.X,Door.Y);break;
                case 3: WalkTo(Desk.X-113*Side,Desk.Y);break;
                case 4: Use(Id);break;
                case 5: Tap(State==EPage::Speak && Node==Homes[Id].Id);break;
                case 6: Tap(Walk && Traces()==Stage+1 && !bSaveError,EKeys::F9,.20f);break;
                case 7:
                    if(bCity && Traces()==Stage+1) WalkTo(Door.X,Door.Y);
                    else Finish(false);
                    break;
                case 8: WalkTo(Street,Door.Y);break;
                // Reach Bell Street before crossing to the next block.
                case 9: WalkTo(Street,0);break;
            }
        }
        else if(InputStep==185) Tap(WardCount()==6 && Traces()==18 && Record==INDEX_NONE,EKeys::Gamepad_DPad_Left);
        else Finish(!bCity && Walk && Traces()==18 && NoKit() && !bSaveError);
    }
    else if(Journey==TEXT("Guard"))
    {
        switch(InputStep)
        {
        case 0: Tap(Title && Profile==1 && bSaveError && !bCanResume && HasSave(),EKeys::Two);break;
        case 1: Tap(State==EPage::Files && Options[1].Contains(TEXT("Unavailable")),EKeys::Two);break;
        case 2: Tap(Title && !bCanResume && HasSave(),EKeys::One);break;
        case 3: Tap(State==EPage::Confirm,EKeys::Escape);break;
        default: Finish(Title && !bCanResume && HasSave());break;
        }
    }
    else Finish(false);
    Apply();
}
#endif
