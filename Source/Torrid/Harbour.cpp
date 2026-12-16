#include "Tide.h"
#include "TideAudio.h"
#include "ProceduralMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"

int32 ATidePawn::Influence(const TCHAR* Family) const
{
    int Count=0;
    for(int I=0;I<6;I++)Count+=Marks.Contains(FString(Family)+FString::FromInt(I));
    return Count;
}

int32 ATidePawn::HarbourEarnings() const
{
    int Amount=0;
    for(const auto& Key:Marks)
    {
        if(Key.StartsWith(TEXT("settled")) || Key.StartsWith(TEXT("cabfare")) || Key.StartsWith(TEXT("boatfare")) || Key==TEXT("duetdone"))++Amount;
        if(Key.StartsWith(TEXT("stock"))) --Amount;
    }
    return Amount;
}

void ATidePawn::SetHarbourMeshes()
{
    const int Active=HarbourRoom()?Uppers[FloorIndex].Shop:-1;
    for(int I=0;I<24;I++)
        if(auto* C=Shapes.FindRef(FString::Printf(TEXT("WdsParlour%d"),I)).Get())C->SetVisibility(Active==I);
    if(auto* C=Shapes.FindRef(TEXT("WdsSigns")).Get())C->SetVisibility(Islands());
    for(int I=0;I<6;I++)if(auto* C=Shapes.FindRef(FString::Printf(TEXT("WdsIsle%d"),I)).Get())C->SetVisibility(Islands());
    if(auto* C=Shapes.FindRef(TEXT("WdsCanals")).Get())C->SetVisibility(Islands());
    if(!Islands())for(auto& Pair:Shapes)
        if(Pair.Key.StartsWith(TEXT("WdsCab")) || Pair.Key.StartsWith(TEXT("WdsBoat")) || Pair.Key.StartsWith(TEXT("WdsFish")))Pair.Value->SetVisibility(false);
}

void ATidePawn::HarbourChoice(const FString& Mark)
{
    for(int I=0;I<Ties.Num();++I)
    {
        const FString S=FString::FromInt(I);
        if(Mark==TEXT("settled")+S || Mark==TEXT("thread")+S || Mark==TEXT("witness")+S ||
            (Mark==FString::Printf(TEXT("proof%d"),Ties[I]->GetIntegerField(TEXT("room"))) && Has(TEXT("thread")+S) && !Has(TEXT("settled")+S)))
        {
            const bool Done=Has(TEXT("settled")+S);
            Investigation=Done?-1:I;
            Notification=Ties[I]->GetStringField(TEXT("name"))+(Done?TEXT("     /     +1 copper"):TEXT("     /     Updated"));
            Sound->Cue(Done?TEXT("Chime"):TEXT("Find"));
            NotifyTime=4;Tip=8;
        }
    }
    if(Mark==TEXT("duetasked") || Mark==TEXT("duetreply") || Mark==TEXT("duetdone"))
    {
        Investigation=-1;
        IslandGoal=Mark==TEXT("duetasked")?7:6;
        Notification=Mark==TEXT("duetdone")?TEXT("The Blue Score    /    +1 copper"):TEXT("The Blue Score    /    Follow the crew");
        NotifyTime=5;
    }
    if(Mark.StartsWith(TEXT("stock")) || Mark.EndsWith(TEXT("kit")))
    {
        Notification=FString::Printf(TEXT("Received    /    %d copper left"),Funds());
        Sound->Cue(TEXT("Chime"));NotifyTime=4;
    }
}

void ATidePawn::OpenShop(int32 N)
{
    if(!Islands() || Vehicle>=0 || N<0 || N>=24 || !Uppers.IsValidIndex(ShopStart+N))return;
    UseHouseLift(Uppers[ShopStart+N].Id.Mid(4));
    Checkpoint();
}

void ATidePawn::StreetReturn()
{
    if(!HarbourRoom())return;
    const auto& R=Uppers[FloorIndex];
    const int Old=IslandGoal;
    UseHouseLift(TEXT("99_1"));
    Position=R.Outside;
    View=(R.Outside-R.StreetDoor).Rotation();
    View.Pitch=0;
    IslandGoal=Old;
    if(IslandGoal==VeyResidents+R.Shop && Has(R.Proof()))IslandGoal=R.Other;
    Notification=IslandName(R.Other);NotifyTime=3;Tip=10;
    StreetJournal();
    Checkpoint();
}

void ATidePawn::HarbourAction(const FString& Key)
{
    if(Key==TEXT("@portexit"))StreetReturn();
    else if(Key.StartsWith(TEXT("@port")))OpenShop(FCString::Atoi(*Key.Mid(5)));
}

void ATidePawn::ShopJournal()
{
    if(!HarbourRoom())return;
    const auto& R=Uppers[FloorIndex];
    const bool Found=Has(R.Proof());
    Aim=Found?FString(TEXT("@portexit")):R.Id;
    Task=Found?FString(TEXT("Return to "))+IslandName(R.Other):TEXT("Examine   /   ")+R.Title;
}

void ATidePawn::ChartTrack(int32 Id)
{
    IslandGoal=FMath::Clamp(Id,0,45);
    Investigation=-1;StreetJournal();Tip=10;Sound->Cue(TEXT("Select"));
}

bool ATidePawn::HarbourControl(APlayerController* PC,float Dt)
{
    auto Press=[PC](FKey K){return PC->WasInputKeyJustPressed(K);};
    const bool Book=Press(EKeys::J) || Press(EKeys::Gamepad_FaceButton_Top);
    const bool Accept=Press(EKeys::Enter) || Press(EKeys::Gamepad_FaceButton_Bottom);
    if(HarbourRoom())
    {
        if(State==EPage::Walk && !bCamera &&
           (Press(EKeys::C)||Press(EKeys::B)||Press(EKeys::L)||Press(EKeys::Gamepad_DPad_Left)||Press(EKeys::Gamepad_DPad_Down)||Press(EKeys::Gamepad_DPad_Up)))
        {StreetReturn();return true;}
        return false;
    }
    if(State==EPage::Book && !bInventory)
    {
        const bool Left=Press(EKeys::A)||Press(EKeys::Left)||Press(EKeys::Gamepad_DPad_Left);
        const bool Right=Press(EKeys::D)||Press(EKeys::Right)||Press(EKeys::Tab)||Press(EKeys::Gamepad_DPad_Right);
        const bool Up=Press(EKeys::W)||Press(EKeys::Up)||Press(EKeys::MouseScrollUp)||Press(EKeys::Gamepad_DPad_Up);
        const bool Down=Press(EKeys::S)||Press(EKeys::Down)||Press(EKeys::MouseScrollDown)||Press(EKeys::Gamepad_DPad_Down);
        if(Left || Right)
        {
            ChartPage=(ChartPage+(Left?3:1))%4;
            ChartCursor=ChartPage==0?FMath::Min(IslandGoal,7):ChartPage==1?FMath::Max(IslandGoal-VeyResidents,0):
                ChartPage==2?FMath::Min(IslandGoal,21):FMath::Max(Investigation,0);
        }
        else if(Up || Down)
        {
            const int Count=ChartPage==0?8:ChartPage==1?24:ChartPage==2?22:7;
            ChartCursor=(ChartCursor+(Up?Count-1:1))%Count;
        }
        else if(Accept || Press(EKeys::E))
        {
            if(ChartPage==3)
            {
                if(ChartCursor==6)ChartTrack(Has(TEXT("duetasked"))&&!Has(TEXT("duetreply"))?7:6);
                else
                {
                    IslandGoal=ChartCursor;
                    Investigation=Has(FString::Printf(TEXT("settled%d"),ChartCursor))?-1:ChartCursor;
                    StreetJournal();
                }
            }
            else ChartTrack(ChartCursor+(ChartPage==1?VeyResidents:0));
            Back();Tip=12;Checkpoint();return true;
        }
        else if(Press(EKeys::R)){ChartTrack((IslandGoal+1)%8);ChartCursor=IslandGoal;ChartPage=0;return true;}
        else return false;
        Sound->Cue(TEXT("Select"));return true;
    }
    if(State!=EPage::Walk || bCamera)return false;
    if(Book || Press(EKeys::Tab))
    {
        ChartPage=0;ChartCursor=FMath::Min(IslandGoal,7);
        Previous=State;Page(EPage::Book);Sound->Cue(TEXT("Select"));return true;
    }
    if(Vehicle<0)
    {
        const int N=(Position.Y>24000?1:0)+(Position.X>36700?0:Position.X>33300?2:4);
        if(Press(EKeys::F)||Press(EKeys::Gamepad_DPad_Up)){Board(N);return true;}
        if(Press(EKeys::H)||Press(EKeys::Gamepad_Special_Left)){Board(6+N/2);return true;}
        if((Press(EKeys::L)||Press(EKeys::V)) && !bCamera)
        {
            double Best=1.e20;int Id=-1;
            for(int I=0;I<24;I++)
            {
                const double Delta=(Position-Uppers[ShopStart+I].StreetDoor).Size2D();
                if(Delta<Best){Best=Delta;Id=I;}
            }
            if(Best<=234.)OpenShop(Id);
            else {ChartTrack(VeyResidents+Id);Notification=TEXT("Follow the marker to the brass sign");NotifyTime=3;}
            return true;
        }
        return false;
    }
    if(Press(EKeys::Escape)||Press(EKeys::Gamepad_Special_Right)||Press(EKeys::Gamepad_FaceButton_Right)){Back();return true;}
    if(Press(EKeys::F5)){Checkpoint();return true;}
    if(Press(EKeys::F9) && bCanResume){Resume();return true;}
    if(Press(EKeys::E)||Press(EKeys::Gamepad_FaceButton_Bottom)||Press(EKeys::F)||Press(EKeys::H)){Park();return true;}
    if(Press(EKeys::P)||Press(EKeys::Gamepad_RightThumbstick)){bBonnet=!bBonnet;SteerLook=0;}
    if(Press(EKeys::Q)||Press(EKeys::Gamepad_LeftShoulder))Sound->Cue(Sailing()?TEXT("PortHorn"):TEXT("PortWhistle"));
    auto Key=[PC](FKey K){return PC->IsInputKeyDown(K)?1.f:0.f;};
    auto Axis=[PC](FKey K){const float A=PC->GetInputAnalogKeyState(K);return FMath::Abs(A)>.15f?A:0.f;};
    const float Gas=Key(EKeys::W)-Key(EKeys::S)+Axis(EKeys::Gamepad_LeftY)+Axis(EKeys::Gamepad_RightTriggerAxis)-Axis(EKeys::Gamepad_LeftTriggerAxis);
    const float Helm=Key(EKeys::D)-Key(EKeys::A)+Axis(EKeys::Gamepad_LeftX);
    const float Look=Axis(EKeys::Gamepad_RightX)+Key(EKeys::Right)-Key(EKeys::Left);
    SteerLook=FMath::FInterpTo(SteerLook,Look*72.f,Dt,7);
    Pilot(Dt,FMath::Clamp(Gas,-1.f,1.f),FMath::Clamp(Helm,-1.f,1.f),Key(EKeys::SpaceBar)>0 || Key(EKeys::Gamepad_RightShoulder)>0);
    return true;
}

