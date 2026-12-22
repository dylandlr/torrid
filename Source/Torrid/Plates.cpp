#include "Tide.h"
#include "VeyUI.h"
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
    const VeyUI::Instrument Trim{*this,Unit};
    const auto Night=VeyUI::Deep,Ivory=VeyUI::Paper,Gold=VeyUI::Brass,Glass=VeyUI::Active;
    const bool City=P->bCity;
    const int Id=P->Subject();
    const bool Ready=!City && P->Framed();
    const auto Tone=Ready?Glass:Gold;
    const float X=W*.5f,Y=H*.5f;
    Wash(0,0,W,191,Night,.91f,0,true);
    Wash(0,H-209,W,209,Night,0,.93f,true);
    Wash(0,0,151,H,Night,.51f,0);
    Wash(W-151,0,151,H,Night,0,.51f);
    Trim.Icon(6,90,74,106,.98f,-9);
    Text(City?TEXT("VEY    /    POSTCARDS"):TEXT("VEY    /    GLASS PLATES"),154,48,22,Gold,3);
    Text(City?P->StreetName():FString(Survey::Names[Id]),X,29,46,Ivory,2,.5f);
    if(!City)
    {
        Text(FString::Printf(TEXT("%d OF 4    ARCHIVED"),P->PrintCount()),W-60,42,22,Ivory,3,1);
        for(int I=0;I<Survey::Fields;++I)
            Jewel(W-70-(3-I)*32,87,6,Id==I?Ivory:Tone,P->Has(Survey::IDs[I]));
    }

    // Registration corners leave the photograph itself clear.
    for(int U:{-1,1})for(int V:{-1,1})
    {
        const float A=X+U*(X-75),B=Y+V*(Y-142);
        Line(A,B,A-69*U,B,Night,4);
        Line(A,B,A,B-55*V,Night,4);
        Line(A,B,A-69*U,B,Ivory,1.5f);
        Line(A,B,A,B-55*V,Ivory,1.5f);
        Line(A-9*U,B-9*V,A-33*U,B-9*V,Tone,2);
        Line(A-9*U,B-9*V,A-9*U,B-29*V,Tone,2);
        Jewel(A,B,4,Tone,true);
    }
    if(!City)
    {
        // Split brass collar. The jaws close only when the live exposure test passes.
        const float Radius=Ready?79.f:103.f;
        auto Ring=[&](float R,float Start,float End,FLinearColor Colour,float Width)
        {
            float LastX=X+R*FMath::Cos(Start),LastY=Y+R*FMath::Sin(Start);
            for(int I=1;I<=18;++I)
            {
                const float Angle=Start+(End-Start)*I/18;
                const float NextX=X+R*FMath::Cos(Angle),NextY=Y+R*FMath::Sin(Angle);
                Line(LastX,LastY,NextX,NextY,Colour,Width);
                LastX=NextX;LastY=NextY;
            }
        };
        for(int I=0;I<4;++I)
        {
            const float Start=I*UE_HALF_PI+.16f,End=(I+1)*UE_HALF_PI-.16f;
            Ring(Radius,Start,End,VeyUI::Fade(Night,.88f),7);
            Ring(Radius,Start,End,Tone,3.3f);
            Ring(Radius-1,Start,Start+.56f,Ivory,1);
            Ring(Radius+13,Start+.19f,End-.19f,VeyUI::Fade(Ivory,.77f),1);
            for(int J=0;J<=8;++J)
            {
                const float A=Start+(End-Start)*J/8;
                const float Cos=FMath::Cos(A),Sin=FMath::Sin(A),R=Radius-(J%4?7:12);
                Line(X+Cos*R,Y+Sin*R,X+Cos*Radius,Y+Sin*Radius,Night,3);
                Line(X+Cos*R,Y+Sin*R,X+Cos*Radius,Y+Sin*Radius,Tone,1.25f);
            }
            const float DX=FMath::Cos(I*UE_HALF_PI),DY=FMath::Sin(I*UE_HALF_PI);
            Line(X+DX*(Radius-24),Y+DY*(Radius-24),X+DX*(Radius+31),Y+DY*(Radius+31),Night,4);
            Line(X+DX*(Radius-24),Y+DY*(Radius-24),X+DX*(Radius+31),Y+DY*(Radius+31),Ivory,1.5f);
        }
        Jewel(X,Y,7,Night);
        Jewel(X,Y,5,Tone,Ready);
        if(!Ready && P->Vantage())
        {
            const auto Aim=(Survey::Target(Id)-P->Position).Rotation();
            const float DX=FMath::Clamp(FMath::UnwindDegrees(float(Aim.Yaw-P->View.Yaw)),-26.f,26.f)*13;
            const float DY=FMath::Clamp(float(P->View.Pitch-Aim.Pitch),-17.f,17.f)*13;
            Jewel(X+DX,Y+DY,12,Night,true);
            Jewel(X+DX,Y+DY,9,Gold,true);
        }
        const FString Help=Ready?(P->Has(Survey::IDs[Id])?TEXT("Plate recorded. You can take it again."):TEXT("In focus")):Survey::Hints[Id];
        const float Span=Text(Help,0,0,25,Tone,2,0,true)*1.29f+126;
        Trim.Brush(X-Span*.5f,H-129,Span,64,VeyUI::Fade(Night,.86f),0);
        Text(Help,X,H-113,25,Ready?Glass:Ivory,2,.5f);
    }
    const FString Controls=City?(P->bPad?TEXT("A    SAVE POSTCARD        B    LOWER"):TEXT("E    SAVE POSTCARD        P    LOWER")):
        P->bPad?TEXT("A    EXPOSE        Y    ALBUM        B    LEAVE"):TEXT("E    EXPOSE        J    ALBUM        P    LOWER CAMERA");
    Text(Controls,X,H-56,22,Ivory,3,.5f);
    if(P->Shutter>.1f)Rect(0,0,W,H,FLinearColor(1,.92f,.76f,FMath::Pow(P->Shutter,6.f)));
}

void ATideHUD::Album()
{
    const VeyUI::Instrument Trim{*this,Unit};
    const auto Night=VeyUI::Deep,Ivory=VeyUI::Paper,Gold=VeyUI::Brass,Glass=VeyUI::Active;
    const int Id=P->PrintIndex,Count=P->PrintCount();
    const bool Taken=P->Has(Survey::IDs[Id]);
    const float X=W*.059f,Column=W*.66f,Measure=W-Column-X;
    const float CentreY=H*.515f;
    Trim.Art(1,0,0,W,H);
    Wash(0,0,W,H,Night,.16f,.79f);
    Trim.Brush(X-132,29,792,136,VeyUI::Fade(Night,.88f),-1.f,1);
    Text(TEXT("Four views of Vey"),X-5,42,69,Ivory,2);
    Text(TEXT("PHOTOGRAPHIC SURVEY    /    VEY"),X,128,21,Gold,3);
    Text(FString::Printf(TEXT("%d OF 4 PLATES FOUND"),Count),W-X,70,22,Glass,3,1);
    for(int I=0;I<Survey::Fields;++I)
    {
        const float At=W-X-12-(3-I)*45;
        Jewel(At,123,7,Id==I?Ivory:Glass,P->Has(Survey::IDs[I]));
        if(I==Id)Line(At-12,141,At+12,141,Ivory,2);
    }

    // A print on deckled stock. Keep the original field of view, including ultrawide captures.
    const bool Loaded=P->Print && P->Print->GetSizeX()>0 && P->Print->GetSizeY()>0;
    const float Ratio=Loaded?P->Print->GetSizeX()/float(P->Print->GetSizeY()):16.f/9.f;
    const float PrintW=FMath::Min(W*.539f,H*.548f*Ratio),PrintH=PrintW/Ratio;
    const float Left=X+(W*.539f-PrintW)*.5f,Top=CentreY-PrintH*.5f;
    const float Right=Left+PrintW,Bottom=Top+PrintH;
    const auto Sheet=FLinearColor(.839f,.747f,.574f);
    Rect(Left-12,Top-5,PrintW+44,PrintH+69,VeyUI::Fade(FLinearColor::Black,.46f));
    Rect(Left-20,Top-20,PrintW+40,PrintH+64,Sheet);
    // Fixed paper fibres do not shimmer between frames.
    for(int I=0;I<93;++I)
    {
        const float A=Left-21+(PrintW+42)*I/93,B=Left-21+(PrintW+42)*(I+1)/93;
        const float Fray=1.35f*FMath::Cos(I*3.77f)+.92f*FMath::Sin(I*1.13f);
        Line(A,Top-20+Fray,B,Top-20-Fray*.56f,Sheet,3.6f);
        Line(A,Bottom+44-Fray,B,Bottom+44+Fray*.63f,Sheet,3.6f);
    }
    for(int I=0;I<48;++I)
    {
        const float A=Top-19+(PrintH+62)*I/48,B=Top-19+(PrintH+62)*(I+1)/48;
        const float Fray=1.72f*FMath::Sin(I*3.15f+I*.31f);
        Line(Left-20+Fray,A,Left-20,B,Sheet,4);
        Line(Right+20-Fray,A,Right+20,B,Sheet,4);
    }
    Rect(Left-2,Top-2,PrintW+4,PrintH+4,VeyUI::Ink);
    if(Loaded)
        DrawTexture(P->Print,Left*Unit,Top*Unit,PrintW*Unit,PrintH*Unit,0,0,1,1,FLinearColor::White,BLEND_Opaque);
    else
    {
        Trim.Art(1,Left,Top,PrintW,PrintH,.87f);
        Trim.Icon(6,Left+PrintW*.5f,CentreY-31,PrintH*.54f,.82f,-11);
        Text(Taken?TEXT("PRINT UNAVAILABLE"):TEXT("UNEXPOSED"),Left+PrintW*.5f,CentreY+PrintH*.24f,27,Ivory,3,.5f);
    }
    Text(FString::Printf(TEXT("No. 0%d"),Id+1),Left,Bottom+7,22,VeyUI::Ink,2);
    Text(TEXT("VEY"),Right,Bottom+9,18,VeyUI::Ink,3,1);
    Trim.Brush(Column-44,CentreY-236,252,51,Ivory,-2,1);
    Text(FString::Printf(TEXT("PLATE    0%d"),Id+1),Column+10,CentreY-224,22,Night,3);
    const FString Title=Survey::Names[Id];
    const float TitleW=Text(Title,0,0,62,Ivory,2,0,true);
    Text(Title,Column-2,CentreY-162,62*FMath::Min(1.f,Measure/FMath::Max(1.f,TitleW)),Ivory,2);
    const float EndY=Wrap(Taken?Survey::Captions[Id]:Survey::Hints[Id],Column,CentreY-66,Measure,27,Ivory,2,1.23f);
    const float NoteY=FMath::Max(EndY+31,CentreY+112);
    Text(TEXT("THE FERRY CONTRACT"),Column,NoteY,19,Gold,3);
    Line(Column+188,NoteY+12,Column+Measure,NoteY+12,VeyUI::Fade(Gold,.44f));
    Wrap(Count==4?P->Has(TEXT("gift"))?TEXT("The rider takes a brass horse. You gave yours to Sef."):
        TEXT("The four plates reveal the rider. You can offer the brass horse and seventeen years at the orrery."):
        TEXT("A fragment of the ferry contract appears in each print. Find all four to read the rider."),Column,NoteY+38,Measure,21,Glass,2,1.24f);
    Text(P->bPad?TEXT("D-PAD    TURN PAGE        B    CLOSE"):TEXT("A  /  D    TURN PAGE        ESC    CLOSE"),W-X,H-68,23,Ivory,3,1);
}
