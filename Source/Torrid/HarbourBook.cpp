#include "Tide.h"

namespace HarbourInk
{
    const FLinearColor White(.95f,.914f,.818f),Gold(1.f,.64f,.245f),Jade(.35f,.85f,.81f),
        Dull(.54f,.63f,.63f),Slate(.045f,.073f,.082f),Sea(.01f,.025f,.033f),Rule(.22f,.32f,.34f,.64f);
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
    const TCHAR* Titles[]={TEXT("Islands"),TEXT("Addresses"),TEXT("People"),TEXT("Favours")};
    for(int I=0;I<4;I++)
    {
        Text(Titles[I],X+19+132*I,Y+6,26,I==Page?Gold:Dull,2);
        if(I==Page)Line(X+19+132*I,Y+44,X+115+132*I,Y+44,Gold,2);
    }
    const float Left=X+18;
    Text(FString::Printf(TEXT("Crows  %d      Hounds  %d      ·      %d copper"),P->Influence(TEXT("crow")),P->Influence(TEXT("hound")),P->Funds()),X+1083,Y+13,19,Jade,0,1);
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
    Rect(X+567,Y+62,516,524,Sea);
    for(int I=0;I<6;I++)
    {
        const auto C=Map(ATidePawn::Pier(I));
        Rect(C.X-94,C.Y-62,188,124,I==Current(Goal)?FLinearColor(.113,.158,.161):Slate);
        if(!(I%2))Rect(C.X+94,C.Y-10,46,20,Slate);
        if(I<4)Rect(C.X-10,C.Y+62,20,29,Slate);
        Line(C.X-94,C.Y,C.X+94,C.Y,Rule,2);Line(C.X,C.Y-61,C.X,C.Y+61,Rule,2);
        Text(ATidePawn::IslandName(I),C.X,C.Y-52,20,I==Current(Goal)?Gold:White,2,.5);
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
    Text(Legend,Left,Y+64,16,Gold);
    Text(FString::Printf(TEXT("%02d   /   %02d"),At+1,N),X+524,Y+64,17,Dull,0,1);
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
        if(At==I)Line(Left,Top+5,Left,Top+26,Gold,3);
        Text(What,Left+13,Top,25,At==I?Gold:White,2);
        Text(Detail,X+523,Top+5,18,At==I?Gold:Dull,0,1);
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
    Text(Heading,Left,Y+471,25,Jade,2);
    Wrap(Note,Left,Y+511,510,21,White,2,1.24);
    Text(P->bPad?TEXT("D-pad   Browse       A   Track       B   Close"):TEXT("A D   Section        W S   Browse        Enter   Track        J   Close"),Left,Y+622,18,Gold);
    Text(TEXT("Gold    Target        Blue    You"),X+1082,Y+621,18,Dull,0,1);
}

void ATideHUD::WheelHUD()
{
    using namespace HarbourInk;
    const bool Boat=P->Sailing();
    const FLinearColor Shade(.004,.009,.013,.94);
    Wash(0,H-228,W,228,Shade,0,.98,true);
    Wash(0,0,W,142,Shade,.77,0,true);
    Text(Boat?TEXT("Canal launch"):TEXT("Steam cab"),51,H-145,32,White,2);
    const float Kmh=FMath::Abs(P->DriveSpeed)*.036f;
    Text(FString::Printf(TEXT("%s%02d   km/h"),P->DriveSpeed<-1?TEXT("R   "):TEXT(""),FMath::RoundToInt(Kmh)),53,H-94,23,Gold);
    Line(52,H-45,252,H-45,Rule,2);
    Line(52,H-45,52+FMath::Min(200.f,Kmh*4.1f),H-45,Gold,3);
    Text(P->StreetName(),50,29,31,White,2);
    Text(FString::Printf(TEXT("%d copper"),P->Funds()),51,74,18,Jade);
    if(P->NotifyTime>0)Text(P->Notification,W*.5,39,20,Gold,0,.5);
    if(P->SaveFlash>0)Text(P->bSaveError?TEXT("SAVE FAILED"):TEXT("Saved"),W-55,40,18,White,0,1);
    const float CX=W-162,CY=H-156;
    Rect(CX-114,CY-116,228,232,Shade);
    for(int I=0;I<6;I++)
    {
        const int XX=I%2?52:-52,YY=(I/2-1)*68;
        Rect(CX+XX-42,CY+YY-28,84,56,FLinearColor(.072,.115,.118));
        if(!(I%2))Rect(CX-10,CY+YY-4,20,8,Dull);
        if(I<4)Rect(CX+XX-4,CY+YY+28,8,12,Dull);
        const bool Delivered=P->Has(FString(Boat?TEXT("boatfare"):TEXT("cabfare"))+FString::FromInt(I));
        Jewel(CX+XX,CY+YY,4,Delivered?Jade:Gold,true);
    }
    const auto Here=P->Position;
    const float X=CX+(Here.Y-24000)*.02,Y=CY-(Here.X-35000)*.02;
    Jewel(X,Y,7,White,true);Line(X,Y,X+P->View.Vector().Y*16,Y-P->View.Vector().X*16,White,3);
    Text(P->bPad?TEXT("LS   Steer / throttle      RB   Brake      A   Arrive      RS   View      Y   Map"):TEXT("W S   Throttle / reverse      A D   Steer      Space   Brake      E   Arrive      P   View      Q   Horn      J   Map"),W*.5,H-66,19,White,0,.5);
    Text(TEXT("Earn one copper for each new destination."),W*.5,H-112,21,Dull,2,.5);
}

