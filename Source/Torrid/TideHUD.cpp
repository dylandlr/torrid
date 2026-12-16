#include "Tide.h"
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

namespace Ink
{
    const FLinearColor Paper(.94f,.91f,.84f);
    const FLinearColor Brass(.90f,.64f,.38f);
    const FLinearColor Teal(.60f,.73f,.72f);
    const FLinearColor Light(.93f,.90f,.80f);
    const FLinearColor Muted(.65f,.67f,.62f);
    const FLinearColor Dark(.0034f,.0043f,.0062f,.98f);
    const FLinearColor Stroke(.66f,.63f,.58f,.25f);
    const FLinearColor Shade(.001f,.004f,.006f,.58f);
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
        Item.EnableShadow(FLinearColor(0,0,0,.7f),FVector2D(1,1));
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
        bool Hot=i==P->Selected;
        const bool Title=P->State==EPage::Title;
        float Mid=V+Spacing*.5f;
        if(Hot)
        {
            Line(X-9,Mid,X+11,Mid,Brass,2.1f);
            Line(X-18,Mid,X-13,Mid,Brass,2.1f);
        }
        if(Numbered) Text(FString::FromInt(i+1),X+27,Mid-14,21,Hot?Brass:Muted,2);
        FString Label=Str, Value;
        if(P->State==EPage::Settings && Str.Split(TEXT("|"),&Label,&Value))
            Text(Value,X+Width-12,Mid-17,24,Hot?Paper:Brass,0,1);
        float Size=Title?34:Numbered?25:26;
        int Font=Title?2:0;
        while(Size>16 && Text(Label,0,0,Size,Light,Font,0,true)>Width-64) Size-=1;
        Text(Label,X+(Numbered?57:26),Mid-Size*.66f,Size,Hot?Brass:Light,Font);
    }
}

void ATideHUD::Compass()
{
    using namespace Ink;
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
    Line(C-248,47,C+248,47,Alpha(Paper,.32f));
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
        Rect(X-L/2,Y+16,L,29,Ink::Alpha(Dark,.78f*Alpha));
        Text(Tag,X,Y+17,19,Ink::Alpha(Light,Alpha),0,.5f);
    }
    if(P->Prefs[5]!=1 || P->Echo>.1f)
    {
        Text(P->bCity?P->StreetName():P->QuestName(false),48,25,20,Brass,1);
        Wrap(P->Task,48,55,422,22,Light);
    }
    }
    if(P->bMarket || P->bVault || P->Tip>0 || P->bDeck || P->Echo>.1f) Wash(0,H-205,W,205,Dark,0,.81f,true);
    if(P->bMarket)
    {
        Jewel(68,H-114,7,Brass);
        Text(FString::Printf(TEXT("%d copper"),P->Funds()),91,H-126,18,Brass);
        if(P->Vigil>.02f || P->Alert>0)
        {
            bool Loud=P->Alert>0;
            FLinearColor Tone=Loud?FLinearColor(1,.27f,.14f):P->Quiet>.55f?Teal:Brass;
            Rect(C-196,82,392,58,Alpha(Dark,.89f));
            Text(Loud?TEXT("Archive locked"):P->Quiet>.55f?TEXT("Crouched"):P->bPad?TEXT("Heron nearby      LS   Crouch"):TEXT("Heron nearby      CTRL   Crouch"),C,89,17,Tone,0,.5f);
            Rect(C-174,123,348,4,Alpha(Light,.18f));
            Rect(C-174,123,348*(Loud?P->Alert/5.5f:P->Attention),4,Tone);
        }
    }
    if(P->NotifyTime>0)
    {
        const FString Notice=Hint(P->Notification,P->bPad);
        float Length=Text(Notice,0,0,17,Teal,0,0,true)+42;
        Rect(W-47-Length,81,Length,36,Alpha(Dark,FMath::Min(1.f,P->NotifyTime*1.5f)*.85f));
        Text(Notice,W-68,87,17,Alpha(Teal,FMath::Min(1.f,P->NotifyTime*1.5f)),0,1);
    }
    if(P->bVault)
    {

        Text(P->Advice,65,H-126,18,Teal);
    }
    if(P->SaveFlash>0)
        Text(P->bSaveError?TEXT("SAVE FAILED"):TEXT("Story saved"),W-47,36,16,Paper,0,1);
    if(P->Stations.IsValidIndex(P->Focus))
    {
        const auto& S=P->Stations[P->Focus];
        Wash(C-285,H*.69f,174,74,Dark,0,.85f);
        Rect(C-111,H*.69f,222,74,Alpha(Dark,.85f));
        Wash(C+111,H*.69f,174,74,Dark,.85f,0);
        Text(P->bPad?TEXT("A"):TEXT("E"),C-179,H*.69f+18,27,Brass,1,.5f);
        Line(C-146,H*.69f+16,C-146,H*.69f+58,Stroke);
        Text(S.Name,C-121,H*.69f+16,S.Name.Len()>26?20:26,Paper,2);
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
    Text(Keys,C,H-62,19,Light,0,.5f);
}

void ATideHUD::Notebook()
{
    using namespace Ink;
    Rect(0,0,W,H,Shade);
    float X=W*.5f-550,Y=H*.5f-325;
    Rect(0,0,W,H,Alpha(Dark,.94f));
    if(P->bInventory)
    {
        Text(TEXT("Personal effects"),X+55,Y+18,59,Paper,2);
        FString Origin=P->Has(TEXT("medic"))?TEXT("WARD MEDIC"):P->Has(TEXT("clerk"))?TEXT("CITY CLERK"):TEXT("CANAL RIGGER");
        Text(Origin,X+1042,Y+61,18,Brass,0,1);
        Line(X+55,Y+120,X+1045,Y+120,Stroke);
        auto Item=[&](UTexture2D* Icon,float Top,bool Owned,const TCHAR* Name,const TCHAR* Note)
        {
            if(Icon)
            {
                float Ratio=float(Icon->GetSizeX())/FMath::Max(1,Icon->GetSizeY());
                float Wd=FMath::Min(224.f,173*Ratio);
                float Ht=Wd/Ratio;
                float Left=X+174-Wd*.5f,T=Top+88-Ht*.5f;

                DrawTexture(Icon,Left*Unit,T*Unit,Wd*Unit,Ht*Unit,0,0,1,1,Owned?FLinearColor(.9f,.82f,.72f):FLinearColor(.09f,.091f,.087f),BLEND_Opaque);
            }

            Text(Name,X+350,Top+6,35,Owned?Paper:Muted,2);
            Wrap(Note,X+350,Top+60,680,25,Light,2,1.24f);
        };
        Item(P->HorseIcon,Y+145,!P->Has(TEXT("gift")),TEXT("The three-legged horse"),
            P->Has(TEXT("gift"))?TEXT("Given to Sef. His father has his fare at last. The orrery will no longer grant me a stay of sale."):
            P->Has(TEXT("stay"))?TEXT("An unused fare. The orrery will buy this little horse for a cup of water a day for every citizen. It will take seventeen years of my life in change."):
            TEXT("An old brass charm on a loop of blue thread. One leg has been filed away. Once, when I was small, I thought it could get me home."));
        Line(X+55,Y+342,X+1045,Y+342,Stroke);
        Item(P->Has(TEXT("seed"))?P->SeedIcon:nullptr,Y+355,P->Has(TEXT("seed")),P->Has(TEXT("seed"))?TEXT("Pear stone"):TEXT("Cistern seal"),
            P->Has(TEXT("seed"))?TEXT("The Keeper's promise. Choose the lower sluice at the orrery to give the entire storm to a forest that may someday find fresh water."):
            P->Has(TEXT("shelter"))?TEXT("Spent for the good of the crossing. The pump is primed, the pilot signalled, and the Mercy can land."):
            TEXT("A pear is stamped on the grille of the old lift in the southwest corner of the Exchange. The same mark occurs in the city water accounts."));
        if(!P->Has(TEXT("seed"))) Text(P->Has(TEXT("shelter"))?TEXT("Spent"):TEXT("Unclaimed"),X+174,Y+425,24,Muted,2,.5f);
        Line(X+55,Y+549,X+1045,Y+549,Stroke);
        Text(P->Has(TEXT("warrant"))?TEXT("SIGNED WARRANT    /    Authority to settle the auction"):TEXT("NO WARRANT    /    Speak to Iona"),X+55,Y+581,18,Brass);
        if(!P->Has(TEXT("gift"))) Text(P->bPad?TEXT("A   Inspect horse"):TEXT("ENTER   Inspect horse"),X+670,Y+581,18,Teal,0,.5f);
        Text(P->bPad?TEXT("X   Journal     B   Close"):TEXT("I   Journal      ESC   Close"),X+1045,Y+581,18,Light,0,1);
        return;
    }
    if(P->bCity){ StreetMap(X,Y);return; }
    Text(TEXT("Field journal"),X+55,Y+18,59,Paper,2);
    Text(P->bMarket?TEXT("VEY   /   THE DRY QUAY"):P->bVault?TEXT("VEY   /   THE UNDERCROFT"):P->bDeck?TEXT("THE LITTLE MERCY"):TEXT("VEY   /   THE EXCHANGE"),X+1042,Y+61,18,Brass,0,1);
    Line(X+55,Y+120,X+1045,Y+120,Stroke);
    Text(P->QuestName(false),X+55,Y+145,20,Brass);
    if(!P->bMarket && !P->bVault && !P->bDeck)
        Text(P->bPad?TEXT("D-PAD RIGHT   Change quest"):TEXT("R   Change quest"),X+626,Y+146,18,Teal,0,1);
    Wrap(P->Task,X+55,Y+180,578,26,Light,2);
    for(int i=P->Leaf*4;i<FMath::Min(P->Leaf*4+4,P->Notes.Num());i++)
    {
        float V=Y+260+(i%4)*78;
        Line(X+56,V+14,X+69,V+14,Muted);
        Wrap(Hint(P->Notes[i],P->bPad),X+87,V,554,20,Light,0,1.23f);
    }
    Line(X+668,Y+145,X+668,Y+560,Stroke);
    float CX=X+857,CY=Y+360;
    auto Map=[&](double A,double B){return P->bMarket?FVector2D(CX+(B+200)*.078f,CY-(A+34900)*.054f):P->bVault?FVector2D(CX+(B+100)*.076f,CY-(A+565)*.067f):P->bDeck?FVector2D(CX+(B-1100)*.17f,CY-(A-3900)*.38f):FVector2D(CX+B*.134f,CY-(A+300)*.134f);};
    for(int i:{-1,1})
    {
        Line(CX+i*161,CY-175,CX+i*161,CY+175,Stroke);
        Line(CX-161,CY+i*175,CX+161,CY+i*175,Stroke);
    }
    if(P->bMarket)
    {
        for(const auto& Road:P->Streets)
        {
            FVector2D L=Map(Road[1]-35000,Road[0]),V=Map(Road[3]-35000,Road[2]);
            Rect(L.X,V.Y,V.X-L.X,L.Y-V.Y,Alpha(Teal,.16f));
        }
    }
    if(P->bVault)
    {
        auto Path=[&](float A,float B,float R,float S){
            FVector2D L=Map(R*100-300,A*100),V=Map(S*100-300,B*100);
            Rect(L.X,V.Y,V.X-L.X,L.Y-V.Y,Alpha(Teal,.11f));
        };
        Path(-16,16,-19,-13);Path(-3,3,-26,-19);Path(-15,-9,-13,6);Path(9,15,-13,6);
        Path(-3,3,-13,-4);Path(-6,6,8,20); if(P->Has(TEXT("span"))) Path(-2,2,-4,8);
        if(P->Has(TEXT("bookread"))) { Path(-19,-16,-12,-1); Path(-16,-15,-12,-9); Path(-16,-15,-4,-1); }
    }
    Text(TEXT("N"),CX,Y+142,20,Brass,1,.5f);
    for(const auto& S:P->Stations)
    {
        auto Loc=Map(S.At.X,S.At.Y);
        bool Target=P->IsCurrent(S.Id);
        Jewel(Loc.X,Loc.Y,Target?9.f:5.f,Target?Brass:Muted,true);
        auto Label=S.Id;Label[0]=FChar::ToUpper(Label[0]);
        if(P->bMarket)
        {
            Label=S.Name;
            if(S.Id==TEXT("winch")) Label=TEXT("Winch");
            if(S.Id==TEXT("quay_ledger")) Label=TEXT("Ledger");
            if(S.Id==TEXT("shrine")) Label=TEXT("Shrine");
            if(S.Id==TEXT("signet")) Label=TEXT("Seal");
        }
        Text(Label,Loc.X,Loc.Y+(S.Id==TEXT("winch")?-26:10),P->bMarket?15:17,Target?Brass:Light,0,.5f);
    }
    auto Pin=Map(P->Position.X,P->Position.Y);
    Jewel(Pin.X,Pin.Y,7,Teal);
    auto V=P->View.Vector();
    Line(Pin.X,Pin.Y,Pin.X+V.Y*17,Pin.Y-V.X*17,Teal,2);
    Line(X+55,Y+576,X+1045,Y+576,Stroke);
    Text(FString::Printf(TEXT("PAGE   %d / %d     ·     %s   Turn page"),P->Leaf+1,1+(P->Notes.Num()-1)/4,P->bPad?TEXT("D-pad up / down"):TEXT("A / D")),X+55,Y+591,19,Muted);
    Text(P->bPad?TEXT("X   Inventory     Y   Close journal"):TEXT("I   Inventory      J   Close journal"),X+1045,Y+591,19,Paper,0,1);
}

void ATideHUD::Dialogue()
{
    using namespace Ink;
    const bool Live=P->TalkingCitizen>=0 || P->Speaker==TEXT("Iona") || P->Speaker==TEXT("Sef") ||
        P->Speaker==TEXT("Mara") || P->Speaker==TEXT("Keeper");
    const float L=Live?W*.5f-44:W*.5f-69, Width=FMath::Min(W-L-92,796.f);
    const int Count=P->Options.Num();
    float Top=H*.5f-234-FMath::Max(0,Count-3)*29;
    // Keep the speaker visible. Only darken the side where the text sits.
    Wash(L-315,0,386,H,Dark,0,.92f);
    Rect(L+71,0,W-L-71,H,Alpha(Dark,.92f));
    Wash(0,H-200,W,200,Dark,0,.46f,true);
    Text(P->Speaker,L,Top-26,38,Brass,2);
    float End=Wrap(P->Body,L,Top+47,Width,31,Light,2,1.19f);
    float Spacing=FMath::Min(59.f,(H-End-126)/FMath::Max(1,Count));
    Choices(L-16,End+38,Width+16,Spacing);
    if(P->bSaveError) Text(TEXT("Unable to save progress"),W-65,H-61,18,Brass,0,1);
    Text(P->bPad?TEXT("A   Confirm       B   Leave"):TEXT("Enter   Confirm       Esc   Leave"),L,H-61,18,Muted);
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
        for(const TCHAR* Name:{TEXT("ExchangeSans.ttf"),TEXT("cinzel.ttf"),TEXT("crimsonpro.ttf")})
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
            Text(P->bPad?TEXT("A   Skip"):TEXT("SPACE   Skip"),W-70,H-69,18,Alpha(Paper,.8f),0,1);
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
    if(P->State==EPage::Archive)
    {
        Rect(0,0,W,H,Shade);
        float X=C-575,Y=M-378;
        Rect(0,0,W,H,Alpha(Dark,.944f));
        Text(TEXT("Collected endings"),X+51,Y+17,59,Paper,2);
        Text(FString::Printf(TEXT("%d / 7   ENDINGS       %d / 12   MEMORIES"),P->EndCount,P->Memories.Num()),X+1097,Y+58,18,Brass,0,1);
        Line(X+52,Y+117,X+1098,Y+117,Stroke);
        Line(X+534,Y+149,X+534,Y+670,Stroke);
        Choices(X+49,Y+145,448,FMath::Min(54.f,526.f/P->Options.Num()),false);

        if(P->Memories.IsValidIndex(P->Selected))
        {
            auto Entry=P->Story->GetObjectField(TEXT("nodes"))->GetObjectField(P->Memories[P->Selected]);
            Text(Entry->GetStringField(TEXT("speaker")),X+580,Y+166,37,Brass,2);
            Wrap(Entry->GetStringField(TEXT("text")),X+580,Y+246,513,27,Paper,2,1.25f);
        }
        else
        {
            Text(TEXT("The sale of the rain"),X+580,Y+166,37,Brass,2);
            Wrap(TEXT("Each ending you reach is kept here across all three files. Some memories change when a brass horse finds its way home."),X+580,Y+246,513,27,Paper,2,1.25f);
        }
        Line(X+52,Y+687,X+1098,Y+687,Stroke);
        Text(P->bPad?TEXT("D-PAD   Browse      A   Select      B   Return"):TEXT("W  /  S   Browse       ENTER   Select or replay film       ESC   Return"),C,Y+706,18,Light,0,.5f);
        return;
    }
    if(P->State==EPage::Files)
    {
        Rect(0,0,W,H,Shade);
        float X=C-395,Y=M-282;
        Wash(0,0,W,H,Dark,.98f,.14f);
        X=W*.079f;
        Text(TEXT("Story files"),X+90,Y+25,62,Paper,2);
        Text(TEXT("Choose the file used by Continue and New story."),X+90,Y+134,26,Light,2);
        Choices(X+65,Y+213,660,57);
        Text(P->bPad?TEXT("D-PAD   Choose      A   Select      B   Return"):TEXT("1 – 3   Choose file      ENTER   Select      ESC   Return"),X+90,Y+530,18,Muted);
        return;
    }
    if(P->State==EPage::Settings)
    {
        Rect(0,0,W,H,Shade);
        float X=C-379,Y=M-362;
        Wash(0,0,W,H,Dark,.97f,.1f);
        X=W*.079f;
        Text(TEXT("Settings"),X+83,Y+46,62,Paper,2);
        Choices(X+66,Y+189,626,51,false);
        Text(P->bPad?TEXT("D-pad up / down   Choose      Left / right   Change      B   Return"):TEXT("W / S   Choose      A / D   Change      Enter   Select      Esc   Return"),X+90,Y+672,18,Muted);
        return;
    }
    if(P->State==EPage::Book) { Notebook(); return; }
    if(P->State==EPage::Title)
    {
        bool Closing=false;
#if WITH_EDITOR
        Closing=P->Shot==TEXT("Reel") && !FParse::Param(FCommandLine::Get(),TEXT("Walkthrough"));
#endif
        float L=FMath::Min(W*.082f,179.f), T=M-(Closing?116:262);
        Wash(0,0,L+694,H,Dark,.95f,0);
        Wash(0,H-370,W,370,Dark,0,.68f,true);
        Text(TEXT("TORRID"),L-7,T,144,Light,1);
        Text(TEXT("The Last Rain"),L,T+180,39,Paper,2);
        if(Closing) return;
        Choices(L-26,T+284,425,51,false);
        Text(P->bPad?TEXT("A   Select         D-pad   Navigate"):TEXT("Enter   Select         W / S   Navigate"),L,H-55,18,Muted);
        if(P->bSaveError) Text(TEXT("Save unavailable"),L,H-93,19,Brass);
        return;
    }
    if(P->State==EPage::Vision)
    {
        Rect(0,0,W,89,Dark);
        Rect(0,H-125,W,125,Dark);
        Text(TEXT("Through the lens"),C,22,28,Paper,1,.5f);
        Text(TEXT("THE LITTLE MERCY     /     NOON, SEVENTEEN YEARS AGO"),67,H-74,18,Brass);
        Choices(W-373,H-89,300,57,false);
        return;
    }
    if(P->State==EPage::End)
    {
        if(P->Age<2.8f)
        {
            Rect(0,0,W,72,Dark);
            Rect(0,H-72,W,72,Dark);
            return;
        }
        float X=C-500,Y=H-456;
        Wash(0,Y-315,W,255,Dark,0,.92f,true);
        Rect(0,Y-60,W,H-Y+60,Alpha(Dark,.92f));
        FString Coda=P->Afterword();
        if(!Coda.IsEmpty())
        {

            Text(TEXT("A LETTER FROM THE QUAY"),X+49,Y-116,16,Brass);
            Wrap(Coda,X+49,Y-88,902,23,Light,2,1.12f);
        }

        Text(TEXT("After the sale"),X+50,Y+28,17,Brass);
        Text(P->Ending,X+50,Y+50,51,Paper,2);
        Wrap(P->Body,X+50,Y+133,900,26,Light,2,1.19f);
        Choices(X+41,Y+273,913,50);
        return;
    }
    Rect(0,0,W,H,Shade);
    bool Pause=P->State==EPage::Pause;
    float X=C-325,Y=M-270;
    Wash(0,0,W,H,Dark,.99f,.08f);
    X=W*.079f;
    Text(Pause?TEXT("Intermission"):TEXT("Start over?"),X+89,Y+73,59,Paper,2);
    if(!Pause)
        Wrap(TEXT("Choosing a new background replaces your current save. You can still go back."),X+71,Y+214,513,26,Light,2);
    Choices(X+64,Y+(Pause?205:335),522,54,false);
    if(Pause && P->bSaveError) Text(TEXT("Save failed. Your story is still open."),X+89,Y+508,19,Brass);
}
