#include "Tide.h"
#include "VeyUI.h"
#include "ImageUtils.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "TideCinema.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "CanvasItem.h"
#include "Framework/Application/SlateApplication.h"
#include "Fonts/FontMeasure.h"
#include "Fonts/CompositeFont.h"
#include "Rendering/SlateRenderer.h"
#include "GameFramework/PlayerController.h"

#include "UObject/StrongObjectPtr.h"

// Shared between all canvas views. Load once and hold the texture across travel.
UTexture2D* VeyUI::Instrument::Texture(int Id)
{
    static const TCHAR* Names[]={TEXT("Descent"),TEXT("Soundings"),TEXT("Mercy"),TEXT("Logotype"),TEXT("Keepsakes"),TEXT("Swipes")};
    if(Id<0 || Id>=int(UE_ARRAY_COUNT(Names)))return nullptr;
    static TStrongObjectPtr<UTexture2D> Pictures[UE_ARRAY_COUNT(Names)];
    static bool Attempted[UE_ARRAY_COUNT(Names)]={};
    if(!Attempted[Id])
    {
        Attempted[Id]=true;
        const FString File=FPaths::ProjectContentDir()/TEXT("Story/Ink")/(FString(Names[Id])+TEXT(".png"));
        Pictures[Id].Reset(FImageUtils::ImportFileAsTexture2D(File));
        if(!Pictures[Id].Get())UE_LOG(LogTemp,Error,TEXT("Torrid UI missing art %s"),*File);
    }
    return Pictures[Id].Get();
}

namespace Ink
{
    const auto Paper=VeyUI::Bone, Brass=VeyUI::Brass, Teal=VeyUI::Active;
    const auto Light=VeyUI::Paper, Muted=VeyUI::Mute, Dark=VeyUI::Night;
    const auto Stroke=VeyUI::Fade(Brass,.33f), Shade=VeyUI::Fade(VeyUI::Deep,.66f);
    // Notes can remain open while the player changes input devices.
    FString Hint(const FString& LineText,bool OnPad)
    {
        if(!OnPad) return LineText;
        FString Result=LineText;
        Result.ReplaceInline(TEXT("Hold Ctrl "),TEXT("Hold LS "),ESearchCase::CaseSensitive);
        Result.ReplaceInline(TEXT("Q dampens"),TEXT("LB dampens"),ESearchCase::CaseSensitive);
        Result.ReplaceInline(TEXT("HOLD Q"),TEXT("HOLD LB"),ESearchCase::CaseSensitive);
        return Result;
    }
    FLinearColor Alpha(FLinearColor C,float A){ C.A=A; return C; }
}


void ATideHUD::Rect(float X,float Y,float Width,float Height,FLinearColor Color)
{
    using namespace Ink;
    DrawRect(Color,X*Unit,Y*Unit,Width*Unit,Height*Unit);
}
void ATideHUD::Line(float X,float Y,float U,float V,FLinearColor Color,float Width)
{
    using namespace Ink;
    DrawLine(X*Unit,Y*Unit,U*Unit,V*Unit,Color,FMath::Max(1.f,Width*Unit));
}
void ATideHUD::Jewel(float X,float Y,float Radius,FLinearColor Color,bool Fill)
{
    using namespace Ink;
    if(Fill)
    {
        for(int i=-FMath::FloorToInt(Radius*Unit);i<=FMath::FloorToInt(Radius*Unit);++i)
        {
            float Ext=Radius*Unit-FMath::Abs(i);
            DrawRect(Color,X*Unit-Ext,Y*Unit+i,Ext*2,1);
        }
    }
    Line(X,Y-Radius,X+Radius,Y,Color,1.4f);
    Line(X+Radius,Y,X,Y+Radius,Color,1.4f);
    Line(X,Y+Radius,X-Radius,Y,Color,1.4f);
    Line(X-Radius,Y,X,Y-Radius,Color,1.4f);
}
float ATideHUD::Text(const FString& Str,float X,float Y,float Size,FLinearColor Color,int Face,float Align,bool Measure)
{
    using namespace Ink;
    FSlateFontInfo Font(Fonts[Face].Get(),FMath::Max(8.f,FMath::RoundToFloat(Size*Unit*.75f)));
    const auto& Service=FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
    const float Width=Service->Measure(Str,Font).X;
    if(!Measure)
    {
        FCanvasTextItem Item(FVector2D(FMath::RoundToFloat(X*Unit-Width*Align),FMath::RoundToFloat(Y*Unit)),
            FText::FromString(Str), Font, Color);
        if(Color.GetLuminance()>.042f)Item.EnableShadow(FLinearColor(0,0,0,.7f),FVector2D(1,1));
        Canvas->DrawItem(Item);
    }
    return Width/Unit;
}

float ATideHUD::Wrap(const FString& Str,float X,float Y,float Width,float Size,FLinearColor Color,int Face,float Gap)
{
    using namespace Ink;
    TArray<FString> Words;
    Str.ParseIntoArrayWS(Words);
    FString Row;
    for(const auto& Word:Words)
    {
        FString Test=Row.IsEmpty()?Word:Row+TEXT(" ")+Word;
        if(!Row.IsEmpty() && Text(Test,0,0,Size,Color,Face,0,true)>Width)
        {
            Text(Row,X,Y,Size,Color,Face);
            Y+=Size*Gap;
            Row=Word;
        }
        else Row=Test;
    }
    Text(Row,X,Y,Size,Color,Face);
    return Y+Size*Gap;
}

// Pixel-aligned washes follow the art at any DPI, including fractional UI scales.
void ATideHUD::Wash(float X,float Y,float Width,float Height,FLinearColor Tint,float From,float To,bool Vertical)
{
    using namespace Ink;
    int Steps=FMath::Clamp(FMath::CeilToInt((Vertical?Height:Width)*Unit),1,256);
    for(int i=0;i<Steps;i++)
    {
        float T=float(i)/Steps,U=float(i+1)/Steps;
        float A=FMath::Lerp(From,To,FMath::SmoothStep(0.f,1.f,(T+U)*.5f));
        float L=FMath::RoundToFloat((X+(Vertical?0:T)*Width)*Unit);
        float R=FMath::RoundToFloat((X+(Vertical?1:U)*Width)*Unit);
        float Top=FMath::RoundToFloat((Y+(Vertical?T:0)*Height)*Unit);
        float Bottom=FMath::RoundToFloat((Y+(Vertical?U:1)*Height)*Unit);
        DrawRect(Alpha(Tint,A),L,Top,R-L,Bottom-Top);
    }
}

void ATideHUD::Choices(float X,float Y,float Width,float Spacing,bool Numbered)
{
    using namespace Ink;
    float MX=0,MY=0;
    bool Mouse=PlayerOwner->GetMousePosition(MX,MY)&&!P->bTest;
#if !UE_BUILD_SHIPPING
    // Offscreen input journeys share the OS cursor with the foreground app.
    // A real mouse move must not steal selection from a simulated gamepad.
    if(!P->Journey.IsEmpty()) Mouse=false;
#endif
    FVector2D Pointer(MX/Unit,MY/Unit);
    bool Moved=(LastMouse-Pointer).SizeSquared()>1;
    LastMouse=Pointer;
    P->Hover=INDEX_NONE;
    P->ChoiceBounds.Reset();
    for(int i=0;i<P->Options.Num();++i)
    {
        const FString& Str=P->Options[i];
        float V=Y+i*Spacing;
        P->ChoiceBounds.Emplace(FVector2D(X*Unit,V*Unit),FVector2D((X+Width)*Unit,(V+Spacing)*Unit));
        if(Mouse && Pointer.X>=X && Pointer.X<X+Width && Pointer.Y>=V && Pointer.Y<V+Spacing)
        {
            if(Moved) P->Select(i);
            P->Hover=i;
        }
        const bool Hot=i==P->Selected;
        const bool Title=P->State==EPage::Title;
        const bool Speak=P->State==EPage::Speak;
        const bool Primary=Title || P->State==EPage::Pause;
        const bool Pref=P->State==EPage::Settings;
        const float Mid=V+Spacing*.5f;
        const VeyUI::Instrument Trim{*this,Unit};
        const FLinearColor Black(.009f,.012f,.014f);
        const FLinearColor Vermilion(.62f,.041f,.014f);
        const int Font=Primary || Pref?3:Speak?2:0;
        float Size=Primary?36:Pref?25:Speak?28:Spacing<44?22:25;
        FString Label=Str,Value;
        if(Pref)Str.Split(TEXT("|"),&Label,&Value);
        if(Primary || Pref)Label=Label.ToUpper();
        float Space=Width-(Numbered?78:45);
        if(Value.Len())Space-=Text(Value,0,0,24,Paper,0,0,true)+42;
        while(Size>15 && Text(Label,0,0,Size,Light,Font,0,true)>Space)--Size;
        const float Inset=Primary?(Hot?54:30):Numbered?55:21;
        if(Hot)
        {
            const float Angle=Title?-1.1f:Speak?-.48f:-.24f;
            const float Wide=Primary?Width+16:Width+140;
            const float Left=Primary?X-33:X-66;
            Trim.Brush(Left-3,V+6,Wide+8,Spacing-3,Alpha(Black,.74f),Angle,0);
            Trim.Brush(Left,V+1,Wide,Spacing-2,Paper,Angle,1);
            // Preserve the painterly silhouette without putting a bristle through a glyph.
            if(!Primary)Trim.Plate(X+9,V+Spacing*.13f,Width-17,Spacing*.72f,Paper);
            Trim.Brush(X-5,Mid-Spacing*.34f,Primary?39:14,Spacing*.70f,Vermilion,-6,2);
            if(Primary)
            {
                Line(X+8,Mid-6,X+20,Mid,Paper,2);
                Line(X+8,Mid+6,X+20,Mid,Paper,2);
            }
        }
        else if(!Primary)
        {
            if(Speak || Pref)Trim.Brush(X-38,V+3,Width+80,Spacing-5,Alpha(Black,.52f),-.3f,i%3);
            Line(X+16,V+Spacing-.5f,X+Width-4,V+Spacing-.5f,Alpha(Light,.14f));
        }
        if(Numbered)Text(FString::FromInt(i+1),X+23,Mid-14,22,Hot?Vermilion:Brass,3);
        if(!Value.IsEmpty())Text(Value,X+Width-30,Mid-15,24,Hot?Black:Brass,0,1);
        Text(Label,X+Inset,Mid-Size*(Font==3?.62f:.64f),Size,Hot?Black:(Primary?Paper:Light),Font);
    }
}

void ATideHUD::Compass()
{
    using namespace Ink;
    const VeyUI::Instrument Trim{*this,Unit};
    const float C=W*.5f;
    bool Guided=(P->bCity && (P->FollowCitizen>=0 || P->Errand>=0 || P->Upstairs())) || P->Echo>.1f || P->Prefs[5]==1 || (P->Prefs[5]==0 && (P->Tip>0 || P->NotifyTime>0));
    if(Guided)
    {
    // Bearing follows the player's view. Nearby points of interest only appear when listening.
    Wash(0,0,W,174,Dark,.74f,0,true);
    for(int I=0;I<72;I++)
    {
        float Diff=FMath::UnwindDegrees(I*5.f-float(P->View.Yaw));
        if(FMath::Abs(Diff)>55) continue;
        float X=C+Diff*5;
        float Fade=FMath::Clamp((55-FMath::Abs(Diff))*.095f,0.f,1.f);
        if(I%18==0)
        {
            const TCHAR* Marks[]={TEXT("N"),TEXT("E"),TEXT("S"),TEXT("W")};
            Text(Marks[I/18],X,21,21,Alpha(Paper,Fade),1,.5f);
        }
        else Line(X,38,X,38-(I%3?4:8),Alpha(Paper,Fade*.6f));
    }
    Line(C-248,47,C+248,47,Alpha(Brass,.53f));
    Line(C-8,53,C,61,Teal,1.5f);
    Line(C,61,C+8,53,Teal,1.5f);
    for(float Side:{-1.f,1.f}) Jewel(C+Side*253,47,3.4f,Brass);
    Jewel(C,47,4,Paper,true);
    FVector Location;
    FRotator Rotation;
    PlayerOwner->GetPlayerViewPoint(Location,Rotation);
    for(int i=0;i<P->Stations.Num();i++)
    {
        if(!P->CityStationActive(i))continue;
        const auto& S=P->Stations[i];
        bool Goal=P->IsCurrent(S.Id);
        if(!Goal && P->Echo<.1f && i!=P->Focus) continue;
        if(P->bCity && !Goal && (S.At-Location).Size2D()>(P->Islands() && P->Has(TEXT("stock15"))?1300:i>=19?455:1120))continue;
        const bool Bend=Goal && P->bCity && P->WalkLine.Num()>2;
        const FVector Point=Bend?P->WalkLine[1]:S.At;
        auto Delta=Point-Location;
        float Yaw=FMath::UnwindDegrees(float(Delta.Rotation().Yaw-Rotation.Yaw));
        float D=Delta.Size2D()*.01f;
        FLinearColor Hue=Goal?Brass:Teal;
        if(Goal)
        {
            float X=C+FMath::Clamp(Yaw,-56.f,56.f)*5;
            Jewel(X,47,8,Brass,true);
            if(FMath::Abs(Yaw)>56) Text(Yaw<0?TEXT("<"):TEXT(">"),X+FMath::Sign(Yaw)*19,31,23,Paper,0,.5f);
        }
        if(i==P->Focus || (P->Prefs[5]>0 && P->Echo<=.1f)) continue;
        FVector2D Co;
        if(!PlayerOwner->ProjectWorldLocationToScreen(Point+FVector(0,0,Bend?-66:81),Co,true)) continue;
        Co/=Unit;
        if(Co.Y<100||Co.Y>H-105||Co.X<65||Co.X>W-65) continue;
        float Alpha=Goal?1.f:P->Echo;
        float X=Co.X,Y=Co.Y;
        Jewel(X,Y,12,Alpha>0?Ink::Alpha(Shade,Alpha):Shade,true);
        Jewel(X,Y,11,Ink::Alpha(Hue,Alpha));
        Jewel(X,Y,4,Ink::Alpha(Hue,Alpha),true);
        FString Tag=Bend?FString::Printf(TEXT("Next turn   %.1f m"),D):P->Echo>.3f?S.Name:FString::Printf(TEXT("%.0f m"),D);
        float L=Text(Tag,0,0,19,Paper,0,0,true)+22;
        Trim.Brush(X-L*.58f-10,Y+13,L*1.16f+20,35,Ink::Alpha(Dark,.94f*Alpha),-.42f);
        Text(Tag,X,Y+17,19,Ink::Alpha(Light,Alpha),0,.5f);
    }
    if(P->Prefs[5]!=1 || P->Echo>.1f)
    {
        const FString LocationName=P->bCity?P->StreetName():P->QuestName(false);
        float NameSize=31;
        while(NameSize>17 && Text(LocationName.ToUpper(),0,0,NameSize,Paper,3,0,true)>360)--NameSize;
        Trim.Brush(-170,8,692,115,Alpha(VeyUI::Deep,.89f),-1.1f,2);
        Trim.Brush(-57,60,258,13,FLinearColor(.60f,.044f,.017f),-1.6f);
        Trim.Icon(P->bCity?2:3,64,64,94,1,-9);
        Text(LocationName.ToUpper(),121,21,NameSize,Paper,3);
        Wrap(P->Task,122,67,359,22,Light,2,1.15f);
    }
    }
    if(P->bMarket || P->bVault || P->Tip>0 || P->bDeck || P->Echo>.1f) Wash(0,H-205,W,205,Dark,0,.81f,true);
    if(P->bMarket)
    {
        Trim.Brush(-40,H-146,300,52,VeyUI::Fade(VeyUI::Night,.85f),0,1);
        Trim.Icon(5,53,H-122,58,1,-6);
        Text(FString::Printf(TEXT("%d  COPPER"),P->Funds()),94,H-133,24,Brass,3);
        if(P->Vigil>.02f || P->Alert>0)
        {
            bool Loud=P->Alert>0;
            FLinearColor Tone=Loud?FLinearColor(1,.27f,.14f):P->Quiet>.55f?Teal:Brass;
            VeyUI::Instrument{*this,Unit}.Case(C-196,82,392,58,.92f);
            Text(Loud?TEXT("Archive locked"):P->Quiet>.55f?TEXT("Crouched"):P->bPad?TEXT("Heron nearby      LS   Crouch"):TEXT("Heron nearby      CTRL   Crouch"),C,89,17,Tone,0,.5f);
            Rect(C-174,123,348,4,Alpha(Light,.18f));
            Rect(C-174,123,348*(Loud?P->Alert/5.5f:P->Attention),4,Tone);
        }
    }
    if(P->NotifyTime>0)
    {
        const FString Notice=Hint(P->Notification,P->bPad);
        float Length=Text(Notice,0,0,17,Teal,0,0,true)+42;
        const float NoteFade=FMath::Min(1.f,P->NotifyTime*1.5f);
        Rect(W-47-Length,81,Length,36,Alpha(Dark,NoteFade*.9f));
        Line(W-47-Length,81,W-47-Length,117,Alpha(Brass,NoteFade),2);
        Text(Notice,W-68,87,17,Alpha(Teal,FMath::Min(1.f,P->NotifyTime*1.5f)),0,1);
    }
    if(P->bVault)
    {

        Text(P->Advice,65,H-126,18,Teal);
    }
    if(P->SaveFlash>0)
    {
        const auto Tint=P->bSaveError?Brass:Teal;
        VeyUI::Instrument{*this,Unit}.Case(W-231,23,184,45,.92f);
        Jewel(W-206,45,4,Tint,true);
        Text(P->bSaveError?TEXT("SAVE FAILED"):TEXT("Story saved"),W-68,35,17,Tint,0,1);
    }
    if(P->Stations.IsValidIndex(P->Focus))
    {
        const auto& S=P->Stations[P->Focus];
        Trim.Brush(C-283,H*.69f-5,566,85,Alpha(VeyUI::Deep,.94f),-1.4f,2);
        Trim.Brush(C-219,H*.69f+6,78,65,Paper,-4,1);
        Text(P->bPad?TEXT("A"):TEXT("E"),C-179,H*.69f+16,32,VeyUI::Deep,3,.5f);
        float PromptSize=26;
        while(PromptSize>15 && Text(S.Name,0,0,PromptSize,Paper,2,0,true)>314) --PromptSize;
        Text(S.Name,C-121,H*.69f+34-PromptSize*.70f,PromptSize,Paper,2);
        Jewel(C,H/2,7,Paper);
    }
    else
    {
        if(P->Echo>.1f || P->Tip>0) Rect(C-1.5f,H/2-1.5f,3,3,Light);
    }
    if(P->Tip<=0 && P->Echo<.1f && !P->bDeck) return;
    FString Keys=P->bPad?TEXT("LS   Walk      RB   Run      A   Interact      LB   Listen      Y   Journal"):TEXT("WASD   Walk       Shift   Run       E   Interact       Q   Listen       J   Journal");
    if(P->Echo>.1f) Keys=P->bPad?TEXT("Y   Journal      X   Inventory      RS   Camera"):TEXT("J   Journal       I   Inventory       P   Camera");
    if(P->bDeck) Keys=P->bPad?TEXT("View   Return to Vey       A   Interact"):TEXT("Tab   Return to Vey       E   Interact");
    if(P->bCity)
    {
        FString Verb=TEXT("Interact");
        if(P->Stations.IsValidIndex(P->Focus))
            Verb=P->Focus>=19 && P->Focus<VeyLiftStart?TEXT("Talk"):P->Focus==18 || P->Stations[P->Focus].Id.StartsWith(TEXT("hoist"))?TEXT("Take lift"):TEXT("Read");
        Keys=FString(P->bPad?TEXT("A   "):TEXT("E   "))+Verb+(P->bPad?
            TEXT("     Y   Map     D-pad up   House lift     D-pad right   Track     D-pad left   Return"):
            TEXT("       J   Map       L   House lift       R   Track next       C   Return"));
    }
    else if(!P->bMarket && !P->bDeck && !P->bVault) Keys+=P->bPad?TEXT("      D-pad up   Ninth Bell      D-pad left   City"):TEXT("       V   Ninth Bell       C   Six Wards");
    if(P->HarbourRoom())Keys=P->bPad?TEXT("A   Inspect     Y   Floor plan     D-pad left   Leave"):TEXT("E   Inspect       J   Floor plan       C   Back outside");
    else if(P->Islands())Keys=P->bPad?TEXT("A   Interact     Y   Chart     D-pad up   Cab     View   Boat     D-pad down   Ferry"):TEXT("E   Interact      J   Chart      F   Cab      H   Boat      R   Track      B   Ferry");
    else if((P->bCity && !P->Upstairs()) || (!P->bCity && !P->bDeck && !P->bMarket && !P->bVault))
        Keys+=P->bPad?TEXT("    D-pad down   Port"):TEXT("      B   Port");
    if(P->WorkshopTrial())Keys+=P->bPad?TEXT("     View   Trial"):TEXT("       V   Trial");
    if(!P->bDeck && !P->bVault && !P->bMarket && !P->Upstairs() && !P->Islands())
        Keys+=P->bPad?TEXT("    RS + Y   Greater Vey"):TEXT("      M   Greater Vey");
    float KeySize=19;
    while(KeySize>13 && Text(Keys,0,0,KeySize,Light,0,0,true)>W-118) KeySize-=1;
    FString Labels=Keys.ToUpper();
    KeySize=20;
    while(KeySize>14 && Text(Labels,0,0,KeySize,Light,3,0,true)>W-150)--KeySize;
    const float Bar=Text(Labels,0,0,KeySize,Light,3,0,true)+175;
    Trim.Brush(C-Bar*.5f,H-80,Bar,58,Alpha(VeyUI::Deep,.85f),-.31f,2);
    Text(Labels,C,H-63,KeySize,Light,3,.5f);
}

void ATideHUD::Notebook()
{
    using namespace Ink;
    const VeyUI::Instrument Trim{*this,Unit};
    const float X=W*.5f-550.f,Y=H*.5f-325.f;
    const FLinearColor Soot(.007f,.009f,.009f),Rust(.61f,.19f,.11f);
    Trim.Art(1,0,0,W,H);
    Wash(0,0,W,H,Soot,.52f,.16f);
    if(P->bCity && !P->bInventory){StreetMap(X,Y);return;}

    // The book and the bag are the two actual states of the same control.
    const bool Bag=P->bInventory;
    const float Left=X-75.f,Right=X+1175.f,Axis=X+550.f;
    const auto Rules=Alpha(Paper,.29f);
    Trim.Brush(Left-90,Y-63,1430,110,Alpha(Soot,.82f),-.6f);
    Line(Left,Y+6,Axis-340,Y+6,Rules);
    Line(Axis+340,Y+6,Right,Y+6,Rules);
    auto Tab=[&](float C,int Id,const TCHAR* Name,bool Active)
    {
        if(Active)
        {
            Trim.Brush(C-157,Y-13,314,63,Paper,-1.5f,1);
            Trim.Brush(C-112,Y+40,212,10,Alpha(Teal,.8f),-1.f);
        }
        Trim.Icon(Id,C,Y-57,Active?109.f:85.f,Active?1.f:.67f,Id==0?-7.f:6.f);
        Text(Name,C,Y+1,26,Active?Soot:Light,3,.5f);
    };
    Tab(Axis-154,P->bCity?2:0,P->bCity?TEXT("DISTRICT MAP"):TEXT("FIELD JOURNAL"),!Bag);
    Tab(Axis+154,1,TEXT("PERSONAL EFFECTS"),Bag);
    Text(P->bPad?TEXT("X   SWITCH"):TEXT("I   SWITCH"),Right,Y-25,18,Muted,3,1);
    Trim.Brush(Left-86,Y+664,1422,71,Alpha(Soot,.83f),-.3f,1);
    Line(Left,Y+657,Right,Y+657,Rules);

    if(Bag)
    {
        const bool Horse=!P->Has(TEXT("gift")),Stone=P->Has(TEXT("seed")),Spent=P->Has(TEXT("shelter"));
        const bool Warrant=P->Has(TEXT("warrant"));
        const TCHAR* Occupation=P->Has(TEXT("medic"))?TEXT("WARD MEDIC"):P->Has(TEXT("clerk"))?TEXT("CITY CLERK"):TEXT("CANAL RIGGER");
        Text(Occupation,Left,Y+74,23,Brass,3);
        const float CX=X+934;
        auto Print=[&](UTexture2D* Image,float Mid,bool Carried,float Angle)
        {
            if(!Image || !Image->GetResource())return;
            const float Ratio=float(Image->GetSizeX())/FMath::Max(1,Image->GetSizeY());
            const float Wid=FMath::Min(344.f,212.f*Ratio),Ht=Wid/Ratio;
            const float X0=CX-Wid*.5f,Y0=Mid-Ht*.5f;
            const float K=Carried?1.f:.36f;
            Trim.Brush(X0-85,Y0-29,Wid+170,Ht+58,Alpha(Soot,.92f),Angle-4);
            Trim.Brush(X0-74,Y0-19,Wid+148,Ht+38,Alpha(Paper,.81f*K),Angle,1);
            DrawTexture(Image,X0*Unit,Y0*Unit,Wid*Unit,Ht*Unit,0,0,1,1,
                FLinearColor(1.f,.94f,.81f,1.f)*K,BLEND_Opaque,1.f,false,Angle,FVector2D(.5f,.5f));
        };
        Print(P->HorseIcon,Y+210,Horse,-4.f);
        if(Stone) Print(P->SeedIcon,Y+470,true,4.f);
        else
        {
            Trim.Icon(5,CX,Y+447,135,Spent?.31f:.59f,-14);
            Trim.Brush(CX-134,Y+508,268,44,Alpha(Soot,.84f),-1.f);
            Text(Spent?TEXT("SPENT"):TEXT("UNCLAIMED"),CX,Y+516,22,Spent?Rust:Muted,3,.5f);
        }
        const float Body=Left+30;
        Trim.Brush(Left-61,Y+111,803,88,Horse?Paper:Alpha(Soot,.8f),-.9f,1);
        Text(TEXT("The three-legged horse"),Body,Y+120,48,Horse?Soot:Muted,2);
        Wrap(!Horse?TEXT("Given to Sef. His father has his fare at last. The orrery will no longer grant me a stay of sale."):
            P->Has(TEXT("stay"))?TEXT("An unused fare. The orrery will buy this little horse for a cup of water a day for every citizen. It will take seventeen years of my life in change."):
            TEXT("An old brass charm on a loop of blue thread. One leg has been filed away. Once, when I was small, I thought it could get me home."),
            Body,Y+207,666,27,Horse?Light:Muted,2,1.21f);
        Line(Left,Y+344,X+631,Y+344,Rules);
        Trim.Brush(Left-61,Y+363,803,82,Alpha(Soot,.82f),.7f);
        Text(Stone?TEXT("Pear stone"):TEXT("Cistern seal"),Body,Y+371,46,Stone?Paper:Muted,2);
        Wrap(Stone?TEXT("The Keeper's promise. Choose the lower sluice at the orrery to give the entire storm to a forest that may someday find fresh water."):
            Spent?TEXT("Spent for the good of the crossing. The pump is primed, the pilot signalled, and the Mercy can land."):
            TEXT("A pear is stamped on the grille of the old lift in the southwest corner of the Exchange. The same mark occurs in the city water accounts."),
            Body,Y+454,666,27,Stone?Light:Muted,2,1.21f);
        Jewel(Left+9,Y+609,6,Warrant?Teal:Brass,Warrant);
        Text(Warrant?TEXT("SIGNED WARRANT    /    Authority to settle the auction"):TEXT("NO WARRANT    /    Speak to Iona"),Body,Y+596,21,Brass);
        if(Horse)Text(P->bPad?TEXT("A   Inspect horse"):TEXT("ENTER   Inspect horse"),Left,Y+684,21,Teal);
        Text(P->bPad?TEXT("X   Switch      B   Close"):TEXT("I   Switch      ESC   Close"),Right,Y+684,21,Paper,0,1);
        return;
    }

    // Every chart is registered to the original live station and player coordinates.
    const float CX=X+938,CY=Y+350,Zoom=1.36f;
    const float RX=161*Zoom,RY=175*Zoom;
    auto Map=[&](double A,double B)
    {
        if(P->bMarket)return FVector2D(CX+Zoom*(B+200)*.078,CY-Zoom*(A+34900)*.054);
        if(P->bVault)return FVector2D(CX+Zoom*(B+100)*.076,CY-Zoom*(A+565)*.067);
        if(P->bDeck)return FVector2D(CX+Zoom*(B-1100)*.17,CY-Zoom*(A-3900)*.38);
        return FVector2D(CX+Zoom*B*.134,CY-Zoom*(A+300)*.134);
    };
    Trim.Brush(CX-347,CY-256,694,519,Alpha(Soot,.8f),-4.f);
    Trim.Brush(CX-332,CY-240,668,503,Alpha(Soot,.62f),4.f,1);
    for(int I=-4;I<=4;++I)
    {
        const auto Grid=Alpha(Paper,I==0?.25f:.1f);
        Rect(CX+RX*I/5,CY-RY,1.3f,2*RY,Grid);
        Rect(CX-RX,CY+RY*I/5,2*RX,1.3f,Grid);
    }
    for(float S:{-1.f,1.f})
    {
        const float Edge=CX+RX*S;
        Line(Edge,CY-RY,Edge,CY+RY,Rules);
        Line(CX-RX,CY+RY*S,CX+RX,CY+RY*S,Rules);
        for(float T:{-1.f,1.f})
        {
            const float End=CY+RY*T;
            Line(Edge,End,Edge-S*23,End,Brass,2);
            Line(Edge,End,Edge,End-T*23,Brass,2);
        }
    }
    if(P->bMarket)
    {
        for(const auto& Road:P->Streets)
        {
            const FVector2D L=Map(Road[1]-35000,Road[0]),U=Map(Road[3]-35000,Road[2]);
            Rect(L.X,U.Y,U.X-L.X,L.Y-U.Y,Alpha(Teal,.16f));
        }
    }
    if(P->bVault)
    {
        auto Path=[&](float A,float B,float R,float S)
        {
            const FVector2D L=Map(R*100-300,A*100),U=Map(S*100-300,B*100);
            Rect(L.X,U.Y,U.X-L.X,L.Y-U.Y,Alpha(Teal,.15f));
        };
        Path(-16,16,-19,-13);Path(-3,3,-26,-19);Path(-15,-9,-13,6);Path(9,15,-13,6);
        Path(-3,3,-13,-4);Path(-6,6,8,20);if(P->Has(TEXT("span"))) Path(-2,2,-4,8);
        if(P->Has(TEXT("bookread"))) {Path(-19,-16,-12,-1);Path(-16,-15,-12,-9);Path(-16,-15,-4,-1);}
    }
    Trim.Icon(3,CX-RX+16,Y+78,70,1.f);
    Text(TEXT("N"),CX,Y+74,22,Brass,1,.5f);
    Text(P->bMarket?TEXT("DRY QUAY"):P->bVault?TEXT("UNDERCROFT"):P->bDeck?TEXT("LITTLE MERCY"):TEXT("EXCHANGE"),CX+RX,Y+77,20,Brass,3,1);
    const auto Pin=Map(P->Position.X,P->Position.Y);
    for(const auto& Station:P->Stations)
    {
        const auto Loc=Map(Station.At.X,Station.At.Y);
        const bool Target=P->IsCurrent(Station.Id);
        if(Target)Jewel(Loc.X,Loc.Y,13,Brass);
        Jewel(Loc.X,Loc.Y,Target?8.f:5.f,Target?Brass:Muted,true);
        auto Label=Station.Id;
        if(!Label.IsEmpty())Label[0]=FChar::ToUpper(Label[0]);
        if(P->bMarket)
        {
            Label=Station.Name;
            if(Station.Id==TEXT("winch")) Label=TEXT("Winch");
            if(Station.Id==TEXT("quay_ledger")) Label=TEXT("Ledger");
            if(Station.Id==TEXT("shrine")) Label=TEXT("Shrine");
            if(Station.Id==TEXT("signet")) Label=TEXT("Seal");
        }
        const bool Above=Station.Id==TEXT("winch") || (FMath::Abs(Loc.X-Pin.X)<39 && Pin.Y>Loc.Y && Pin.Y-Loc.Y<47);
        Text(Label,Loc.X,Loc.Y+(Above?-32:10),P->bMarket?18:19,Target?Brass:Light,0,.5f);
    }
    Jewel(Pin.X,Pin.Y,8,Teal);
    const auto Direction=P->View.Vector();
    Line(Pin.X,Pin.Y,Pin.X+Direction.Y*21,Pin.Y-Direction.X*21,Teal,2);
    Trim.Brush(CX-179,Y+599,376,45,Alpha(Soot,.86f),-.3f,1);
    Jewel(CX-131,Y+621,6,Teal);
    Text(TEXT("YOU"),CX-111,Y+609,19,Teal,3);
    Jewel(CX+18,Y+621,6,Brass,true);
    Text(TEXT("OBJECTIVE"),CX+38,Y+609,19,Brass,3);

    Trim.Brush(Left-74,Y+85,837,83,Paper,-1.f,1);
    Text(P->QuestName(false),Left+26,Y+102,34,Soot,3);
    if(!P->bMarket && !P->bVault && !P->bDeck)
        Text(P->bPad?TEXT("D-PAD RIGHT   CHANGE QUEST"):TEXT("R   CHANGE QUEST"),Left+655,Y+113,18,Soot,3,1);
    Wrap(P->Task,Left+25,Y+183,670,30,Light,2,1.17f);
    for(int I=P->Leaf*4;I<FMath::Min(P->Leaf*4+4,P->Notes.Num());++I)
    {
        const float Top=Y+276+(I%4)*90;
        Line(Left+25,Top-9,Left+685,Top-9,Alpha(Paper,.18f));
        Jewel(Left+11,Top+14,5,Teal,true);
        Wrap(Hint(P->Notes[I],P->bPad),Left+33,Top,666,21,Light,0,1.2f);
    }
    Text(FString::Printf(TEXT("PAGE   %d / %d     ·     %s   Turn page"),P->Leaf+1,1+(P->Notes.Num()-1)/4,P->bPad?TEXT("D-pad up / down"):TEXT("A / D")),Left,Y+684,20,Muted);
    Text(P->bPad?TEXT("X   Inventory     Y   Close journal"):TEXT("I   Inventory      J   Close journal"),Right,Y+684,20,Paper,0,1);
}

void ATideHUD::Dialogue()
{
    using namespace Ink;
    const VeyUI::Instrument Trim{*this,Unit};
    const bool Live=P->TalkingCitizen>=0 || P->Speaker==TEXT("Iona") || P->Speaker==TEXT("Sef") ||
        P->Speaker==TEXT("Mara") || P->Speaker==TEXT("Keeper");
    const float L=W*.48f, Width=FMath::Min(W-L-104,850.f);
    const int Count=P->Options.Num();
    const FLinearColor Black(.005f,.009f,.011f);
    if(!Live)
    {
        Trim.Art(1,0,0,W,H);
        int Item=P->Has(TEXT("medic"))?8:P->Has(TEXT("rigger"))?3:0;
        if(P->Node!=TEXT("intro") && P->Speaker.Len()>16)Item=5;
        Trim.Brush(L*.47f-393,H*.53f-99,798,220,Alpha(Black,.8f),-19);
        Trim.Brush(L*.48f-211,H*.54f+152,480,23,Alpha(VeyUI::Rust,.67f),-14,2);
        Trim.Icon(Item,L*.46f,H*.49f,478,1,-9);
    }
    // The ink reaches into the scene but leaves the actor's face unobstructed.
    Wash(L-280,0,485,H,Black,0,.95f);
    Rect(L+205,0,W-L-205,H,Alpha(Black,.95f));
    Wash(0,H-185,W,185,Black,0,.63f,true);
    Trim.Brush(L-110,H*.13f,Width+260,H*.73f,Alpha(Black,.75f),-2,2);
    const float Top=FMath::Max(76.f,H*.5f-293-FMath::Max(0,Count-3)*32);
    float S=73;
    while(S>32 && Text(P->Speaker,0,0,S,Paper,2,0,true)>Width)--S;
    Trim.Brush(L-17,Top+88,Width*.45f,12,FLinearColor(.63f,.051f,.016f),-2);
    Text(P->Speaker,L,Top+71-S,S,Paper,2);
    const float BodySize=P->Body.Len()>340?25.f:31.f;
    const float End=Wrap(P->Body,L,Top+126,Width,BodySize,Light,2,1.22f);
    const float Spacing=FMath::Min(66.f,(H-End-126)/FMath::Max(1,Count));
    Choices(L-11,End+48,Width+17,Spacing);
    if(P->bSaveError)Text(TEXT("Unable to save progress"),L+Width,H-64,18,Brass,0,1);
    Text(P->bPad?TEXT("A    CONFIRM          B    LEAVE"):TEXT("ENTER    CONFIRM          ESC    LEAVE"),L,H-62,21,Muted,3);
}

void ATideHUD::DrawHUD()
{
    using namespace Ink;
    Super::DrawHUD();
    if(!Canvas || !PlayerOwner) return;
    P=Cast<ATidePawn>(PlayerOwner->GetPawn());
    if(!P || !P->Story) return;
    if(Fonts.IsEmpty())
    {
        for(int Portrait=0;Portrait<6;++Portrait)VeyUI::Instrument::Texture(Portrait);
        for(const TCHAR* Name:{TEXT("ExchangeSans.ttf"),TEXT("cinzel.ttf"),TEXT("crimsonpro.ttf"),TEXT("Ink/BarlowCondensed-SemiBold.ttf")})
            {
                auto* Face=NewObject<UFont>(this);
                Face->FontCacheType=EFontCacheType::Runtime;
                Face->GetMutableInternalCompositeFont()=FCompositeFont(NAME_None,FPaths::ProjectContentDir()/TEXT("Story")/Name,EFontHinting::Default,EFontLoadingPolicy::LazyLoad);
                Fonts.Add(Face);
            }
    }
    Unit=FMath::Min(Canvas->SizeX/1510.f, Canvas->SizeY/900.f);
    if(Unit<=0) return;
    W=Canvas->SizeX/Unit; H=Canvas->SizeY/Unit;
    float C=W*.5f, M=H*.5f;
    const VeyUI::Instrument Trim{*this,Unit};
    if(P->bFilm)
    {
        Rect(0,0,W,H,FLinearColor::Black);
        if(auto* Frame=P->Cinema->GetFrame())
        {
            float Width=FMath::Min(W,H*16/9),Height=Width*9/16;
            DrawTexture(Frame,(W-Width)*Unit*.5f,(H-Height)*Unit*.5f,Width*Unit,Height*Unit,0,0,1,1,FLinearColor::White,BLEND_Opaque);
            float Fade=FMath::Clamp(1-P->FilmTime*2,0.f,1.f);
            if(Fade>.01f) Rect(0,0,W,H,Alpha(FLinearColor::Black,Fade));
        }
        if(P->FilmTime>1 && P->FilmTime<4)
        {
            Trim.Brush(W-233,H-84,255,58,Alpha(VeyUI::Deep,.91f),-2);
            Text(P->bPad?TEXT("A   Skip"):TEXT("SPACE   Skip"),W-74,H-71,18,Paper,0,1);
        }
        return;
    }
    if(P->Bell.Active){BellHUD();return;}
    if(P->State==EPage::Album) {Album();return;}
    if(P->bCamera) {if(!FScreenshotRequest::IsScreenshotRequested() || P->bShotDone) Finder();return;}
    if(P->bClean && P->State==EPage::Walk) return;
    if(P->State==EPage::Walk && P->Region){BoroughHUD(); return;}
    if(P->State==EPage::Walk) { if(P->Driving() || P->Sailing())WheelHUD();else Compass(); return; }
    if(P->State==EPage::Speak)
    {
        if(P->Node==TEXT("origin") && P->Origins && P->Options.Num()==3) OriginCards();
        else Dialogue();
        return;
    }
    const FLinearColor Soot(.004f,.008f,.011f);
    const FLinearColor Red(.59f,.035f,.012f);
    const float Left=FMath::Min(W*.084f,183.f);
    auto Banner=[&](const FString& Name,float X,float Y,float Extent)
    {
        Trim.Brush(X-105,Y-1,Extent+184,88,Alpha(Soot,.77f),-1.4f,0);
        Trim.Brush(X-40,Y+66,Extent*.72f,16,Red,-1.4f,2);
        Text(Name.ToUpper(),X,Y-8,61,Paper,3);
    };
    auto Footer=[&](const FString& Help)
    {
        Wash(0,H-128,W,128,Soot,0,.86f,true);
        Trim.Brush(Left-110,H-89,Text(Help,0,0,21,Light,3,0,true)+254,57,Alpha(Soot,.84f),-.4f,2);
        Text(Help,Left,H-75,21,Light,3);
    };
    if(P->State==EPage::Title)
    {
        bool Closing=false;
#if WITH_EDITOR
        Closing=P->Shot==TEXT("Reel") && !FParse::Param(FCommandLine::Get(),TEXT("Walkthrough"));
#endif
        const float LogoW=FMath::Min(W*.365f,645.f);
        const float Top=M-(Closing?150.f:358.f);
        Trim.Art(0,0,0,W,H);
        Wash(0,0,Left+LogoW+62,H,Soot,.7f,0);
        Trim.Brush(-146,Top+36,LogoW+343,135,Alpha(Soot,.54f),-6);
        if(Trim.Texture(3))Trim.Art(3,Left-33,Top,LogoW,LogoW*.35f);
        else Text(TEXT("TORRID"),Left,Top+8,113,Paper,1);
        const float Axis=Left-33+LogoW*.5f;
        const float Under=Top+LogoW*.35f+10;
        Trim.Brush(Axis-240,Under+13,118,5,Red,-1);
        Trim.Brush(Axis+122,Under+13,118,5,Red,-1);
        Text(TEXT("T H E   L A S T   R A I N"),Axis,Under-5,30,Paper,3,.5f);
        if(Closing)return;
        const float T=M+4-(P->Options.Num()==6?34:0);
        Trim.Brush(-99,T-8,Left+540,P->Options.Num()*61+20,Alpha(Soot,.67f),-2,2);
        Choices(Left,T,415,61,false);
        Footer(P->bPad?TEXT("A   SELECT          D-PAD   NAVIGATE"):TEXT("ENTER   SELECT          W / S   NAVIGATE"));
        if(P->bSaveError)
        {
            Trim.Brush(W-365,35,396,60,Red,-1);
            Text(TEXT("SAVE UNAVAILABLE"),W-65,48,26,Paper,3,1);
        }
        return;
    }
    if(P->State==EPage::Book){Notebook();return;}
    if(P->State==EPage::Archive)
    {
        Trim.Art(1,0,0,W,H);
        Rect(0,0,W,H,Alpha(Soot,.41f));
        float X=C-638,Y=M-383;
        Banner(TEXT("Collected endings"),X,Y,494);
        Trim.Icon(4,X+1171,Y+70,158,1,11);
        Text(FString::Printf(TEXT("%d / 7    ENDINGS           %d / 12    MEMORIES"),P->EndCount,P->Memories.Num()),X+1039,Y+42,22,Brass,3,1);
        Trim.Brush(X-87,Y+125,740,563,Alpha(Soot,.78f),-1.3f,2);
        Choices(X,Y+146,559,FMath::Min(66.f,544.f/P->Options.Num()),false);
        float TX=X+682;
        Line(TX-64,Y+168,TX-64,Y+657,Stroke);
        Trim.Brush(TX-21,Y+237,270,9,Red,-1.9f);
        if(P->Memories.IsValidIndex(P->Selected))
        {
            auto Entry=P->Story->GetObjectField(TEXT("nodes"))->GetObjectField(P->Memories[P->Selected]);
            Text(Entry->GetStringField(TEXT("speaker")),TX,Y+169,47,Paper,2);
            Wrap(Entry->GetStringField(TEXT("text")),TX,Y+273,561,29,Light,2,1.23f);
        }
        else
        {
            Text(TEXT("The sale of the rain"),TX,Y+169,46,Paper,2);
            Wrap(TEXT("Each ending you reach is kept here across all three files. Some memories change when a brass horse finds its way home."),TX,Y+273,555,29,Paper,2);
        }
        Footer(P->bPad?TEXT("D-PAD   BROWSE         A   SELECT         B   RETURN"):TEXT("W / S   BROWSE         ENTER   SELECT OR REPLAY FILM         ESC   RETURN"));
        return;
    }
    if(P->State==EPage::Files)
    {
        Trim.Art(2,0,0,W,H);
        Wash(0,0,1135,H,Soot,.94f,0);
        const float T=M-315;
        Banner(TEXT("Story files"),Left,T,320);
        Text(TEXT("Choose the file used by Continue and New story."),Left,T+116,27,Light,2);
        Trim.Brush(Left-175,T+196,995,408,Alpha(Soot,.9f),-2,2);
        Choices(Left,T+214,687,73);
        Footer(P->bPad?TEXT("D-PAD   CHOOSE       A   SELECT       B   RETURN"):TEXT("1 – 3   CHOOSE FILE        ENTER   SELECT        ESC   RETURN"));
        return;
    }
    if(P->State==EPage::Settings)
    {
        Trim.Art(1,0,0,W,H);
        Wash(0,0,W,H,Soot,.65f,.05f);
        const float T=M-363;
        Banner(TEXT("Settings"),Left,T,274);
        Trim.Brush(Left-110,T+123,986,558,Alpha(Soot,.54f),-.9f,0);
        Choices(Left,T+141,762,58,false);
        const int Token[]={3,6,3,3,7,2,6,5,0};
        const float PX=Left+1090;
        Trim.Brush(PX-227,M+100,451,41,Red,-11.f);
        Trim.Icon(Token[FMath::Clamp(P->Selected,0,8)],PX,M-18,366,1,-11);
        Footer(P->bPad?TEXT("D-PAD UP / DOWN   CHOOSE        LEFT / RIGHT   CHANGE        B   RETURN"):TEXT("W / S   CHOOSE        A / D   CHANGE        ENTER   SELECT        ESC   RETURN"));
        return;
    }
    if(P->State==EPage::Vision)
    {
        Trim.Brush(-120,0,725,97,Soot,-1.2f);
        Trim.Icon(6,66,52,84,1,-13);
        Text(TEXT("THROUGH THE LENS"),131,23,38,Paper,3);
        Wash(0,H-178,W,178,Soot,0,.96f,true);
        Trim.Brush(36,H-124,850,87,Alpha(Soot,.82f),-1);
        Text(TEXT("THE LITTLE MERCY      /      NOON, SEVENTEEN YEARS AGO"),96,H-93,23,Paper,3);
        Choices(W-419,H-113,313,62,false);
        return;
    }
    if(P->State==EPage::End)
    {
        if(P->Age<2.8f){Rect(0,0,W,72,Soot);Rect(0,H-72,W,72,Soot);return;}
        float X=Left+12,Y=M-337;
        Wash(0,0,W*.80f,H,Soot,1,0);
        Trim.Brush(-195,-90,1218,H+200,Alpha(Soot,.94f),-4,0);
        Text(TEXT("AFTER THE SALE"),X,Y,23,Brass,3);
        float Size=86;
        while(Size>48 && Text(P->Ending,0,0,Size,Light,2,0,true)>680)--Size;
        Text(P->Ending,X,Y+39,Size,Paper,2);
        Trim.Brush(X-17,Y+151,420,10,Red,-2);
        float End=Wrap(P->Body,X,Y+194,661,28,Light,2,1.19f);
        FString Coda=P->Afterword();
        if(!Coda.IsEmpty())
        {
            Text(TEXT("A LETTER FROM THE QUAY"),X,End+33,19,Brass,3);
            Wrap(Coda,X,End+71,665,23,Light,2,1.12f);
        }
        Choices(X,Y+568,596,63);
        return;
    }
    if(P->State==EPage::Pause)
    {
        Rect(0,0,W,H,Alpha(Soot,.47f));
        Wash(0,0,W,H,Soot,.8f,0);
        Trim.Brush(-164,M-328,929,658,Alpha(Soot,.89f),-6,2);
        Banner(TEXT("Intermission"),Left,M-252,410);
        Choices(Left,M-106,492,64,false);
        if(P->bSaveError)Text(TEXT("Save failed. Your story is still open."),Left,M+252,22,Brass);
        Footer(P->bPad?TEXT("A   SELECT        B   RESUME"):TEXT("ENTER   SELECT        ESC   RESUME"));
        return;
    }
    Rect(0,0,W,H,Alpha(Soot,.56f));
    Trim.Brush(-200,M-251,W+400,534,Alpha(Soot,.94f),-2,1);
    Trim.Icon(5,C-401,M,314,1,8);
    Banner(TEXT("Start over?"),C-157,M-176,318);
    Wrap(TEXT("Choosing a new background replaces your current save. You can still go back."),C-157,M-61,568,26,Light,2);
    Choices(C-157,M+54,474,58,false);
}
