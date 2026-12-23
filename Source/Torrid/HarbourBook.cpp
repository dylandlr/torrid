#include "Tide.h"
#include "VeyUI.h"

namespace HarbourInk
{
    const auto White=VeyUI::Bone,Gold=VeyUI::Brass,Jade=VeyUI::Active,
        Dull=VeyUI::Mute,Slate=VeyUI::Steel,Sea=VeyUI::Night,Rule=VeyUI::Fade(Gold,.42f);
    FString First(const FString& Full)
    {
        const int Slash=Full.Find(TEXT("/"));
        return (Slash<0?Full:Full.Left(Slash)).TrimStartAndEnd();
    }
    FString UpperNumber(int N){return FString::Printf(TEXT("%02d"),N);}
}
void ATideHUD::HarbourBook(float X,float Y)
{
    using namespace HarbourInk;
    const int Page=P->ChartPage, K=P->ChartCursor;
    const VeyUI::Instrument Trim{*this,Unit};
    const FLinearColor Soot(.007f,.009f,.009f);
    const TCHAR* Titles[]={TEXT("ISLANDS"),TEXT("ADDRESSES"),TEXT("PEOPLE"),TEXT("FAVOURS")};
    const int Objects[]={2,5,4,0};
    Trim.Brush(X-132,Y-39,810,98,VeyUI::Fade(Soot,.85f),-1.4f);
    for(int I=0;I<4;I++)
    {
        const float CX=X+12+160*I;
        const bool Active=I==Page;
        if(Active)
        {
            Trim.Brush(CX-98,Y-14,196,59,VeyUI::Paper,-1.5f,1);
            Trim.Brush(CX-69,Y+36,139,9,VeyUI::Fade(Jade,.8f),-1.f);
        }
        Trim.Icon(Objects[I],CX,Y-53,Active?104.f:78.f,Active?1.f:.68f,I%2?7:-6);
        Text(Titles[I],CX,Y+1,24,Active?Soot:White,3,.5f);
    }
    Trim.Brush(X-123,Y+602,1355,77,VeyUI::Fade(Soot,.84f),-.35f,1);
    const float Left=X+18;
    Text(FString::Printf(TEXT("CROWS   %d        HOUNDS   %d        ·        %d COPPER"),P->Influence(TEXT("crow")),P->Influence(TEXT("hound")),P->Funds()),X+1083,Y+3,22,Jade,3,1);
    const int N=Page==1?24:Page==2?22:Page==3?7:8;
    const int At=FMath::Clamp(K,0,N-1);
    const int FirstRow=(At/8)*8;
    int Goal=Page==1?VeyResidents+At:Page==3 && At==6?6:At;
    auto FullName=[&](int I){return First(P->Stations[19+I].Name);};
    auto ActorName=[&](int I){return P->IslandRounds.IsValidIndex(I)?P->IslandRounds[I].Name:FullName(I);};
    if(Page==3)
    {
        if(At==6)Goal=P->Has(TEXT("duetasked"))&&!P->Has(TEXT("duetreply"))?7:6;
        else if(P->Ties.IsValidIndex(At))
        {
            const auto& T=P->Ties[At];
            const int Room=T->GetIntegerField(TEXT("room"));
            const auto Tag=FString::FromInt(At);
            if(P->Has(TEXT("thread")+Tag) && !P->Has(TEXT("settled")+Tag))
                Goal=!P->Has(TEXT("witness")+Tag)?T->GetIntegerField(TEXT("witness")):
                     !P->Has(TEXT("proof")+FString::FromInt(Room))?VeyResidents+Room:At;
        }
    }
    auto Current=[&](int I){return I<VeyResidents?P->HarbourDistrict(I):(I-VeyResidents)/4;};
    auto Place=[&](int I){return I<VeyResidents?P->Stations[19+I].At:P->Uppers[P->ShopStart+I-VeyResidents].StreetDoor;};
    auto Map=[&](FVector V){return FVector2D(X+826+(V.Y-24000)*.045,Y+326-(V.X-35000)*.045);};
    Trim.Chart(X+567,Y+62,516,524);
    for(int I=0;I<6;I++)
    {
        const auto C=Map(ATidePawn::Pier(I));
        const bool Target=I==Current(Goal);
        Trim.Brush(C.X-115,C.Y-70,230,140,Target?VeyUI::Fade(Gold,.26f):VeyUI::Fade(White,.115f),I%2?1.5f:-1.2f,I%2);
        if(!(I%2))Rect(C.X+94,C.Y-10,46,20,Slate);
        if(I<4)Rect(C.X-10,C.Y+62,20,29,Slate);
        Line(C.X-94,C.Y,C.X+94,C.Y,Rule,2);
        // The street stops below the island name.
        Line(C.X,C.Y-29,C.X,C.Y+61,Rule,2);
        Text(ATidePawn::IslandName(I).ToUpper(),C.X,C.Y-54,19,Target?Gold:White,3,.5);
    }
    for(int I=0;I<(Page==1?24:Page==2?22:8);I++)
    {
        const int Id=Page==1?I+VeyResidents:I;
        const auto C=Map(Place(Id));
        const bool Clear=Page==1 && P->Has(P->Uppers[P->ShopStart+I].Proof());
        if(Id!=Goal)Jewel(C.X,C.Y,Page==1?4:3,Clear?Jade:Dull,true);
    }
    const auto A=Map(Place(Goal));
    Jewel(A.X,A.Y,11,Gold);Jewel(A.X,A.Y,5,Gold,true);
    const auto Dot=Map(P->Position);
    Jewel(Dot.X,Dot.Y,7,Jade,true);
    Line(Dot.X,Dot.Y,Dot.X+P->View.Vector().Y*17,Dot.Y-P->View.Vector().X*17,Jade,2);
    const auto Legend=Page==0?TEXT("THE OLD TRAM DEPOT"):Page==1?TEXT("COUNTERS & ROOMS"):Page==2?TEXT("THE EVENING WATCH"):TEXT("CREW BUSINESS");
    Text(Legend,Left,Y+57,22,Gold,3);
    Text(FString::Printf(TEXT("%02d   /   %02d"),At+1,N),X+524,Y+58,20,Dull,3,1);
    for(int I=FirstRow;I<FMath::Min(FirstRow+8,N);I++)
    {
        const float Top=Y+100+43*(I-FirstRow);
        FString What,Detail;
        if(Page==1)
        {
            const auto& Shop=P->Uppers[P->ShopStart+I];
            What=UpperNumber(I+1)+TEXT("    ")+Shop.Name;
            Detail=P->Has(Shop.Proof())?FString(TEXT("Examined")):ATidePawn::IslandName(I/4);
        }
        else if(Page==3)
        {
            What=I==6?TEXT("The Blue Score"):P->Ties[I]->GetStringField(TEXT("name"));
            const auto S=FString::FromInt(I);
            Detail=I==6?(P->Has(TEXT("duetdone"))?FString(TEXT("Settled")):FString(TEXT("Ludo + Viri"))):
                P->Has(TEXT("crow")+S)?FString(TEXT("Gilt Crows")):P->Has(TEXT("hound")+S)?FString(TEXT("Tide Hounds")):ActorName(I);
        }
        else
        {
            What=ActorName(I);
            Detail=ATidePawn::IslandName(Current(I));
            if(Page==0 && P->Has(FString::Printf(TEXT("island%d"),I)))What+=TEXT("    ·    Signed");
        }
        if(At==I){Trim.Selection(Left,Top-5,517,42);Trim.Plate(Left+4,Top,512,32,VeyUI::Paper);}
        float FontSize=25;
        const float Room=462-Text(Detail,0,0,18,Dull,0,0,true);
        while(FontSize>16 && Text(What,0,0,FontSize,White,2,0,true)>Room)--FontSize;
        Text(What,Left+13,Top+(25-FontSize)*.6f,FontSize,At==I?Soot:White,2);
        Text(Detail,X+510,Top+5,18,At==I?Soot:Dull,0,1);
    }
    Line(Left,Y+453,X+523,Y+453,Rule);
    FString Heading,Note;
    if(Page==0)
    {
        Heading=FString::Printf(TEXT("%d of 5 signatures"),P->Signatures());
        Note=P->Has(TEXT("depotbeds"))?TEXT("The depot is a night house. Look for the key at the old tram office."):
            P->Has(TEXT("depotwork"))?TEXT("Repairs pay for the beds above the old depot."):
            P->Has(TEXT("islandvote"))?TEXT("Take the petition to Vale at City Hall."):
            TEXT("Bring three names to Vale. Talk to the first six neighbours about their own troubles, too.");
    }
    else if(Page==1)
    {
        const auto& Shop=P->Uppers[P->ShopStart+At];
        Heading=Shop.Title;
        Note=ATidePawn::IslandName(At/4)+TEXT("    /    ")+(P->Has(Shop.Proof())?TEXT("Evidence copied"):TEXT("Read the counter record"));
        if(const auto* Offer=P->Stock.Find(At))Note+=TEXT("\n")+*Offer+(P->Has(TEXT("stock")+FString::FromInt(At))?TEXT("   ·   Paid"):TEXT("   ·   1 copper"));
        if(At==21 || At==23)Note+=TEXT("\nEarn two favours for this crew to claim a vehicle upgrade.");
    }
    else if(Page==2)
    {
        Heading=P->HarbourActivity(At);Note=P->HarbourBond(At);
    }
    else if(At==6)
    {
        Heading=ActorName(Goal);Note=P->Has(TEXT("duetdone"))?P->HarbourBond(6):TEXT("Follow the ribbon score between the Crows and the Hounds.");
    }
    else
    {
        const auto& T=P->Ties[At];const auto S=FString::FromInt(At);
        Heading=ATidePawn::IslandName(Current(Goal));
        Note=P->Has(TEXT("settled")+S)?P->HarbourBond(At):!P->Has(TEXT("thread")+S)?TEXT("Ask ")+ActorName(At)+TEXT(" about work."):
            T->GetStringField(!P->Has(TEXT("witness")+S)?TEXT("before"):Goal>=VeyResidents?TEXT("middle"):TEXT("finish"));
    }
    float HeadingSize=30;
    while(HeadingSize>17 && Text(Heading,0,0,HeadingSize,Jade,2,0,true)>516)--HeadingSize;
    Text(Heading,Left,Y+463,HeadingSize,Jade,2);
    Wrap(Note,Left,Y+505,518,21,White,2,1.20f);
    Text(P->bPad?TEXT("D-pad   Browse       A   Track       B   Close"):TEXT("A D   Section        W S   Browse        Enter   Track        J   Close"),Left,Y+622,18,Gold);
    Jewel(X+879,Y+635,7,Gold);
    Jewel(X+879,Y+635,3,Gold,true);
    Text(TEXT("TARGET"),X+894,Y+622,20,White,3);
    Jewel(X+1023,Y+635,6,Jade,true);
    Text(TEXT("YOU"),X+1038,Y+622,20,White,3);
}

void ATideHUD::WheelHUD()
{
    const VeyUI::Instrument Trim{*this,Unit};
    const auto Ivory=VeyUI::Paper,Brass=VeyUI::Brass,Glass=VeyUI::Active,Night=VeyUI::Deep;
    const bool Boat=P->Sailing();
    const float C=W*.5f;
    Wash(0,0,W,166,Night,.65f,0,true);
    Wash(0,H-208,W,208,Night,0,.86f,true);
    Trim.Brush(-141,15,699,131,VeyUI::Fade(Night,.90f),-2,1);
    Trim.Icon(3,76,81,97,1,-14);
    Text(P->StreetName(),136,32,37,Ivory,2);
    Text(FString::Printf(TEXT("%d COPPER"),P->Funds()),138,83,22,Glass,3);
    if(P->NotifyTime>0)
    {
        Trim.Brush(C-374,25,748,62,VeyUI::Fade(Night,.83f),1);
        Text(P->Notification,C,41,22,Ivory,2,.5f);
    }
    if(P->SaveFlash>0)Text(P->bSaveError?TEXT("SAVE FAILED"):TEXT("SAVED"),W-54,42,20,Ivory,3,1);

    // The launch and cab use distinct scales, including headroom for their upgraded engines.
    const float Kmh=FMath::Abs(P->DriveSpeed)*.036f;
    const int Top=Boat?40:50;
    const float DX=152,DY=H-166;
    constexpr int Rad=107;
    Trim.Brush(-114,DY-84,464,204,VeyUI::Fade(Night,.68f),-9,1);
    // A spun brass bezel and a recessed enamel face. Keep marks in logical pixels.
    const auto InkBlack=FLinearColor(.004f,.008f,.011f),Bronze=FLinearColor(.23f,.10f,.036f);
    const auto Glint=FLinearColor(.98f,.81f,.45f),Scarlet=FLinearColor(.97f,.085f,.032f);
    auto Bearing=[](float Degrees)
    {
        const float Radians=FMath::DegreesToRadians(Degrees);
        return FVector2f(FMath::Cos(Radians),FMath::Sin(Radians));
    };
    auto Spoke=[&](float Degrees,float Start,float Finish,FLinearColor Tint,float Weight)
    {
        const auto A=Bearing(Degrees);
        Line(DX+A.X*Start,DY+A.Y*Start,DX+A.X*Finish,DY+A.Y*Finish,Tint,Weight);
    };
    auto Arc=[&](float Radius,float Start,float Finish,FLinearColor Tint,float Weight)
    {
        if(Finish<=Start)return;
        const int Segments=FMath::Max(2,FMath::CeilToInt((Finish-Start)*Radius/295.f));
        auto A=Bearing(Start);
        for(int I=1;I<=Segments;++I)
        {
            const auto D=Bearing(Start+(Finish-Start)*I/Segments);
            Line(DX+A.X*Radius,DY+A.Y*Radius,DX+D.X*Radius,DY+D.Y*Radius,Tint,Weight);
            A=D;
        }
    };
    // Each horizontal strip is a different shade of enamel under the glass.
    for(int I=-Rad;I<=Rad;++I)
    {
        const float Extent=FMath::Sqrt(float(Rad*Rad-I*I));
        const float T=(Rad-I)/float(2*Rad);
        Rect(DX-Extent,DY+I,2*Extent,1.2f,InkBlack+(VeyUI::Steel-InkBlack)*(T*T*.82f));
    }
    Arc(Rad,0,360,InkBlack,11);
    Arc(Rad,0,360,Bronze,7);
    Arc(Rad+2,178,356,VeyUI::Brass,2);
    Arc(Rad+2,203,276,Glint,2);
    Arc(Rad-2,8,145,VeyUI::Brass,2);
    Arc(Rad-5,0,360,InkBlack,3);
    Arc(Rad-6,0,360,VeyUI::Fade(Glint,.52f),1);
    for(float Angle:{47.f,137.f,227.f,317.f})
    {
        Spoke(Angle,Rad-3,Rad+3,InkBlack,7);
        Spoke(Angle,Rad-2,Rad+2,VeyUI::Brass,5);
        Spoke(Angle,Rad-2,Rad+2,Bronze,1);
    }
    Arc(91,140,400,Bronze,4);
    Arc(91,140,350,Glass,2);
    Arc(91,350,400,Scarlet,4);
    for(int I=0;I<=Top;++I)
    {
        const float Degrees=140+260.f*I/Top;
        Spoke(Degrees,I%5?83:76,89,I%5?Brass:Ivory,I%5?1.25f:2.5f);
        if(I%5==0)
        {
            const auto A=Bearing(Degrees);
            Text(FString::FromInt(I),DX+63*A.X,DY+63*A.Y-11,17,Ivory,3,.5f);
        }
    }
    const float Needle=140+260*FMath::Clamp(Kmh/Top,0.f,1.f);
    Spoke(Needle,-16,80,InkBlack,7);
    Spoke(Needle,-15,78,Scarlet,4);
    Spoke(Needle,53,80,Glint,1);
    Arc(7,0,360,Bronze,8);
    Arc(7,0,360,Brass,3);
    Jewel(DX,DY,4,Glint,true);
    Text(FString::Printf(TEXT("%02d"),FMath::RoundToInt(Kmh)),DX,DY+19,40,Ivory,3,.5f);
    Text(P->DriveSpeed<-1?TEXT("R   KM/H"):TEXT("KM/H"),DX,DY+65,18,P->DriveSpeed<-1?Scarlet:Glass,3,.5f);
    Text(Boat?TEXT("Canal launch"):TEXT("Steam cab"),DX,H-49,26,Ivory,2,.5f);

    // Miniature of the six islands. Brass piers turn sea green and fill after a paid run.
    const float CX=W-152,CY=H-154;
    Trim.Brush(CX-155,CY-122,363,244,VeyUI::Fade(Night,.98f),-7,1);
    for(int I=0;I<6;++I)
    {
        const float X=CX+(I%2?48:-48),Y=CY+(I/2-1)*64;
        const bool Paid=P->Has(FString(Boat?TEXT("boatfare"):TEXT("cabfare"))+FString::FromInt(I));
        const auto Edge=Paid?Glass:Brass;
        if(!(I%2))Line(X+38,Y,X+58,Y,Ivory,3);
        if(I<4)Line(X,Y+25,X,Y+39,Ivory,3);
        for(int J=-24;J<=24;J+=2)
        {
            const float Span=38-FMath::Max(0,FMath::Abs(J)-17);
            Line(X-Span,Y+J,X+Span,Y+J,Paid?VeyUI::Steel:VeyUI::Panel,2);
        }
        for(int S:{-1,1})
        {
            Line(X-31,Y+24*S,X+31,Y+24*S,Edge);
            Line(X+38*S,Y-17,X+38*S,Y+17,Edge);
            for(int T:{-1,1})Line(X+31*T,Y+24*S,X+38*T,Y+17*S,Edge);
        }
        Jewel(X,Y,6,Edge,Paid);
    }
    const float X=CX+(P->Position.Y-24000)*.0185f,Y=CY-(P->Position.X-35000)*.0185f;
    const auto Forward=P->View.Vector();
    Line(X,Y,X+Forward.Y*19,Y-Forward.X*19,InkBlack,7);
    Line(X,Y,X+Forward.Y*19,Y-Forward.X*19,Ivory,3);
    Jewel(X,Y,10,InkBlack,true);
    Jewel(X,Y,7,Ivory,true);
    Trim.Brush(C-280,H-120,560,44,VeyUI::Fade(Night,.85f),0,1);
    Text(TEXT("Earn one copper for each new destination."),C,H-109,24,Ivory,2,.5f);
    const FString Hints=P->bPad?TEXT("LS   STEER / THROTTLE      RB   BRAKE      A   ARRIVE      RS   VIEW      Y   MAP"):
        TEXT("W S   THROTTLE / REVERSE      A D   STEER      SPACE   BRAKE      E   ARRIVE      P   VIEW      Q   HORN      J   MAP");
    Trim.Brush(C-586,H-78,1172,62,VeyUI::Fade(Night,.85f),0);
    Text(Hints,C,H-62,20,Ivory,3,.5f);
}
