#include "Tide.h"
#include "HAL/FileManager.h"
#include "TideAudio.h"
#include "GameFramework/PlayerController.h"
#include "ImageUtils.h"
#include "Engine/Texture2D.h"
#include "UnrealClient.h"
#include "Misc/Paths.h"

namespace Survey
{
    constexpr int Fields=4;
    const TCHAR* IDs[]={TEXT("plate_clock"),TEXT("plate_sky"),TEXT("plate_iris"),TEXT("plate_helm")};
    const TCHAR* Names[]={TEXT("The orrery"),TEXT("The sky coach"),TEXT("The great iris"),TEXT("The tiller")};
    const TCHAR* Hints[]={
        TEXT("Stand at the south end of the Exchange. Aim at the blue globe floating inside the brass rings."),
        TEXT("Stand on the south landing of the Dry Quay. Look up at the airship above the canal."),
        TEXT("Stand on the long central aisle in the Undercroft. Look up towards the glowing eye."),
        TEXT("On the Little Mercy, walk past the second mast and face the brass wheel at the bow.")};
    const TCHAR* Captions[]={
        TEXT("At the edge of the glass, a thumbprint. You put yours against it. Someone who holds a pen the way you do has stood here before."),
        TEXT("On the belly of the coach you can just read the old crossing timetable. Someone has been painting fresh departures on it every day for seventeen years."),
        TEXT("At this angle you can see what the eye is made of. A thousand spoons. A thousand little portraits of the city, all upside down."),
        TEXT("A ribbon of blue thread is wound round the spoke. The loose end on your horse must once have been tied here. On the pilot's side of the brass, a line of tiny print.")};
    FVector Target(int Id)
    {
        const FVector Points[]={{0,0,461},{-31360,-160,2230},{2042,0,-5923},{3900,1800,714}};
        return Points[Id];
    }
}

int32 ATidePawn::Subject() const {return bMarket?1:bVault?2:bDeck?3:0;}
int32 ATidePawn::PrintCount() const
{
    int Count=0;
    for(auto Key:Survey::IDs) if(Has(Key)) ++Count;
    return Count;
}
FString ATidePawn::PlatePath(int Index) const
{
    return FPaths::ProjectSavedDir()/TEXT("Screenshots")/(Slot+TEXT("_")+Survey::IDs[Index]+TEXT(".png"));
}

bool ATidePawn::Vantage() const
{
    if(bMarket) return Position.X < -37000;
    if(bVault) return FMath::Abs(Position.Y)<270 && Position.X<-780;
    if(bDeck) return Position.Y>1480 && Position.Y<1720;
    return Position.X<-650 && FMath::Abs(Position.Y)<290;
}

bool ATidePawn::Framed() const
{
    auto Toward=(Survey::Target(Subject())-Position).GetSafeNormal();
    return Vantage() && FVector::DotProduct(View.Vector(),Toward)>.991;
}

void ATidePawn::Expose()
{
    if(bCity && !FScreenshotRequest::IsScreenshotRequested())
    {
        Shutter=1;Sound->Cue(TEXT("Find"));
        FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/(Slot+TEXT("_Vey_")),false,true);
        return;
    }
    if(!Framed() || FScreenshotRequest::IsScreenshotRequested()) {Sound->Cue(TEXT("Select"));return;}
    int Id=Subject();
    Shutter=1;
    Sound->Cue(TEXT("Find"));
    IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Screenshots")),true);
    FScreenshotRequest::RequestScreenshot(PlatePath(Id),false,false);
    Marks.Add(Survey::IDs[Id]);
    if(PrintCount()==4) Marks.Add(TEXT("stay"));
    Refresh();
    Checkpoint();
}

void ATidePawn::OpenPlate(int32 Id)
{
    PrintIndex=(Id+Survey::Fields)%Survey::Fields;
    Print=nullptr;
    if(Has(Survey::IDs[PrintIndex]) && FPaths::FileExists(PlatePath(PrintIndex)))
        Print=FImageUtils::ImportFileAsTexture2D(PlatePath(PrintIndex));
}

void ATideHUD::Finder()
{
    if(P->bCity)
    {
        Text(P->StreetName(),W*.5f,58,30,FLinearColor::White,2,.5f);
        Text(P->bPad?TEXT("A   Save postcard       B   Lower"):TEXT("E   Save postcard       P   Lower"),W*.5f,H-66,20,FLinearColor::White,0,.5f);
        if(P->Shutter>.1f) Rect(0,0,W,H,FLinearColor(1,.92f,.76f,FMath::Pow(P->Shutter,6.f)));
        return;
    }
    const float X=W*.5f,Y=H*.5f;
    const int Id=P->Subject();
    bool Good=P->Framed();
    const FLinearColor Cyan(.60f,.73f,.72f),Gold(.9f,.64f,.38f),White(1,.93f,.81f),Black(.005f,.014f,.019f,.89f);
    auto Tone=Good?Cyan:Gold;
    Rect(0,0,W,92,Black);
    Rect(0,H-105,W,105,Black);
    Text(TEXT("V E Y    /    G L A S S    P L A T E S"),57,33,18,Gold);
    Text(Survey::Names[Id],X,23,34,White,1,.5f);
    Text(FString::Printf(TEXT("%d   /   4      ARCHIVED"),P->PrintCount()),W-57,33,18,Cyan,0,1);
    for(int i:{-1,1}) for(int j:{-1,1})
    {
        float A=X+i*W*.42f,B=Y+j*H*.32f;
        Line(A,B,A-46*i,B,Tone,2);
        Line(A,B,A,B-46*j,Tone,2);
    }
    Jewel(X,Y,7,Tone);
    for(int i=0;i<60;i++)
    {
        float A=i*UE_TWO_PI/60;
        float S=FMath::Sin(A),C=FMath::Cos(A);
        float R=i%5==0?70:64;
        Line(X+S*59,Y+C*59,X+S*R,Y+C*R,Tone);
    }
    auto Delta=(Survey::Target(Id)-P->Position).Rotation();
    float DX=FMath::UnwindDegrees(float(Delta.Yaw-P->View.Yaw)),DY=float(P->View.Pitch-Delta.Pitch);
    if(!Good && P->Vantage())
        Jewel(X+FMath::Clamp(DX,-26.f,26.f)*13,Y+FMath::Clamp(DY,-17.f,17.f)*13,9,Gold,true);
    if(P->Shutter>.1f) Rect(0,0,W,H,FLinearColor(1,.92f,.76f,FMath::Pow(P->Shutter,6.f)));
    FString Help=Good?(P->Has(Survey::IDs[Id])?TEXT("Plate recorded. You can take it again."):TEXT("In focus")):Survey::Hints[Id];
    Text(Help,X,H-93,24,Tone,2,.5f);
    Text(P->bPad?TEXT("A   Expose       Y   Album       B   Leave"):TEXT("E   Expose       J   Album       P   Lower camera"),X,H-49,19,White,0,.5f);
}

void ATideHUD::Album()
{
    const FLinearColor Cyan(.25f,.91f,.81f),Gold(.98f,.65f,.27f),White(1,.93f,.81f);
    float X=W*.5f-646,Y=H*.5f-323;
    int Id=P->PrintIndex;
    Rect(0,0,W,H,FLinearColor(.0034f,.0043f,.0062f,.965f));
    Text(TEXT("Four views of Vey"),X+46,Y+14,59,White,2);
    Text(FString::Printf(TEXT("PLATE   0%d     /     %d OF 4 FOUND"),Id+1,P->PrintCount()),X+1246,Y+55,19,Gold,0,1);
    Rect(X+46,Y+150,692,390,FLinearColor(.001f,.004f,.006f));
    if(P->Print)
    {
        float Ratio=P->Print->GetSizeX()/float(FMath::Max(1,P->Print->GetSizeY()));
        float Width=FMath::Min(692.f,390*Ratio),Height=Width/Ratio;
        DrawTexture(P->Print,(X+392-Width*.5f)*Unit,(Y+345-Height*.5f)*Unit,Width*Unit,Height*Unit,0,0,1,1,FLinearColor::White,BLEND_Opaque);
    }
    else {Text(P->Has(Survey::IDs[Id])?TEXT("PRINT UNAVAILABLE"):TEXT("UNEXPOSED"),X+392,Y+330,18,Gold,0,.5f);}
    Text(Survey::Names[Id],X+782,Y+153,36,White,2);
    Wrap(P->Has(Survey::IDs[Id])?Survey::Captions[Id]:Survey::Hints[Id],X+782,Y+225,456,24,White,2,1.2f);
    Wrap(P->PrintCount()==4?P->Has(TEXT("gift"))?TEXT("The rider takes a brass horse. You gave yours to Sef."):TEXT("The four plates reveal the rider. You can offer the brass horse and seventeen years at the orrery."):TEXT("A fragment of the ferry contract appears in each print. Find all four to read the rider."),X+782,Y+449,456,19,Cyan,0,1.19f);
    Text(P->bPad?TEXT("D-PAD   Turn page      B   Close"):TEXT("A  /  D   Turn page      ESC   Close"),X+646,Y+594,19,White,0,.5f);
}
