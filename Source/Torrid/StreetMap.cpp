#include "Tide.h"

void ATideHUD::StreetMap(float X,float Y)
{
    const FLinearColor Grey(.49f,.54f,.56f),White(.97f,.91f,.78f),Gold(1,.62f,.21f),Aqua(.26f,.86f,.82f);
    const FLinearColor PaperBlack(.006f,.008f,.012f),Rule(.48f,.55f,.55f,.3f);
    const bool Directory=P->bDirectory;
    constexpr int32 Residents=VeyResidents;
    const int32 SelectedPerson=FMath::Clamp(P->PersonIndex,0,Residents-1);
    const bool Tracking=P->FollowCitizen==SelectedPerson;
    if(P->Islands()){IslandMap(X,Y);return;}
    if(!Directory && P->OnBridge())
    {
        const auto& Sky=P->Uppers[P->FloorIndex];
        Text(Sky.Name,X+18,Y-16,44,White,2);
        Text(TEXT("SERVICE BRIDGE"),X+21,Y+58,19,Gold);
        Text(P->Homes[Sky.Home].Name,X+160,Y+303,22,White,2,.5f);
        Text(P->Homes[Sky.Other].Name,X+936,Y+303,22,White,2,.5f);
        Line(X+277,Y+316,X+804,Y+316,Gold,3);
        const double Step=(P->Position.X-Sky.Lift.X)/(Sky.Desk.X-Sky.Lift.X);
        Jewel(X+277+527*FMath::Clamp(Step,0.,1.),Y+316,9,Aqua,true);
        Text(TEXT("Cross the walkway to the opposite lift. Each side serves a different building."),X+21,Y+537,22,White);
        Text(P->bPad?TEXT("B   Close"):TEXT("J   Close"),X+19,Y+638,18,Gold);
        return;
    }
    if(!Directory && P->Upstairs())
    {
        const auto& Room=P->Uppers[P->FloorIndex];
        const auto Middle=Room.Bounds.GetCenter();
        const auto Size=Room.Bounds.GetSize();
        const double Scale=449./FMath::Max(Size.X,Size.Y);
        const auto Plan=[=](FVector2D Place){const auto D=Place-Middle;return FVector2D(X+842+D.Y*Scale,Y+315-D.X*Scale);};
        const auto TopLeft=Plan(FVector2D(Room.Bounds.Max.X,Room.Bounds.Min.Y));
        Rect(TopLeft.X,TopLeft.Y,Size.Y*Scale,Size.X*Scale,FLinearColor(.045f,.064f,.071f,.85f));
        for(const auto& Wall:Room.Walls)
        {
            const auto Box=Wall.ExpandBy(-23.);
            auto A=Plan(Box.Min),B=Plan(Box.Max);
            Rect(A.X,B.Y,B.X-A.X,A.Y-B.Y,FLinearColor(.28f,.33f,.33f,.8f));
        }
        const auto Dot=Plan(FVector2D(P->Position));
        const auto Tray=Plan(FVector2D(Room.Desk));
        const auto Gate=Plan(FVector2D(Room.Lift));
        Jewel(Tray.X,Tray.Y,9,Gold,true);
        Jewel(Gate.X,Gate.Y,9,White,true);
        Jewel(Dot.X,Dot.Y,7,Aqua,true);
        Line(Dot.X,Dot.Y,Dot.X+P->View.Vector().Y*18,Dot.Y-P->View.Vector().X*18,Aqua,3);
        Text(Room.Name,X+18,Y-16,44,White,2);
        Text(P->HarbourRoom()?ATidePawn::IslandName(Room.Other):FString::Printf(TEXT("%s    /    Floor %d"),*P->Homes[Room.Home].Name,Room.Level),X+19,Y+52,22,Gold);
        Line(X+19,Y+99,X+545,Y+99,Rule);
        const bool Found=P->Has(Room.Proof());
        Text(Found?TEXT("EXAMINED"):TEXT("STILL TO FIND"),X+19,Y+135,16,Grey);
        Text(P->Stations.Last().Name,X+19,Y+168,32,White,2);
        if(Found)
        {
            const auto& Row=P->Story->GetObjectField(TEXT("nodes"))->GetObjectField(Room.Id);
            Wrap(Row->GetStringField(TEXT("text")),X+19,Y+221,505,23,White,2,1.26f);
        }
        else Wrap(TEXT("Follow the gold mark to the far side of the room."),X+19,Y+225,500,22,White,0,1.2f);
        if(P->HarbourRoom())
        {
            Text(FString::Printf(TEXT("Purse     %d copper"),P->Funds()),X+19,Y+496,22,Gold);
            Text(TEXT("Check the counter for goods and exhibits."),X+19,Y+535,20,White);
        }
        else if(P->WorkshopTrial())
        {
            const TCHAR* Labels[]={TEXT(""),TEXT("Counterpoint"),TEXT("The spindle"),TEXT("Lost seconds")};
            const bool Won=P->Has(FString::Printf(TEXT("chime%d"),P->WorkshopTrial()));
            Text(Labels[P->WorkshopTrial()],X+19,Y+471,30,Gold,2);
            Text(Won?TEXT("Trial complete   /   Ninth Bell bonus earned"):P->bPad?TEXT("Press View to enter the trial."):TEXT("Press V to enter the trial."),X+19,Y+519,19,White);
        }
        else if(Room.Resident>=0 && P->KnowsCitizen(Room.Resident))
        {
            Text(Room.Title,X+19,Y+471,30,Gold,2);
            Text(P->Rounds[Room.Resident].Name,X+19,Y+519,19,White);
        }
        Text(TEXT("N"),X+842,Y+22,17,Grey,0,.5f);
        Jewel(X+649,Y+592,6,Aqua,true);Text(TEXT("You"),X+664,Y+580,18,White);
        Jewel(X+763,Y+592,6,Gold,true);Text(TEXT("Discovery"),X+779,Y+580,18,White);
        Jewel(X+932,Y+592,6,White,true);Text(P->HarbourRoom()?TEXT("Door"):TEXT("House lift"),X+947,Y+580,18,White);
        Text(P->HarbourRoom()?(P->bPad?TEXT("B   Close"):TEXT("J   Close")):P->bPad?TEXT("Y   Residents        X   Inventory        B   Close"):TEXT("Tab   Residents        I   Inventory        J   Close"),X+19,Y+638,18,Gold);
        return;
    }
    const auto Project=[=](FVector Place){return FVector2D(X+848+Place.Y*.053,Y+341-(Place.X-35000)*.053);};
    const FVector2D Pin=Project(P->Position);
    for(const auto& Wall:P->Walls)
    {
        auto A=Project(FVector(Wall.Min,0)),B=Project(FVector(Wall.Max,0));
        Rect(A.X+1,B.Y+1,FMath::Max(1.,B.X-A.X-2),FMath::Max(1.,A.Y-B.Y-2),FLinearColor(.35f,.39f,.38f,.56f));
    }
    // Never present a route to a different resident as the selected person's route.
    if(!Directory || Tracking)
    {
        for(int i=1;i<P->WalkLine.Num();++i)
        {
            const auto A=Project(P->WalkLine[i-1]),B=Project(P->WalkLine[i]);
            Line(A.X,A.Y,B.X,B.Y,Gold,2.4f);
        }
    }
    if(Directory)
    {
        Text(TEXT("Residents of Vey"),X+18,Y-19,52,White,2);
        Text(FString::Printf(TEXT("%02d   /   %d"),SelectedPerson+1,Residents),X+556,Y+12,18,Grey,0,1);
        Text(TEXT("NAME"),X+40,Y+54,15,Grey);
        Text(TEXT("TRADE"),X+192,Y+54,15,Grey);
        Text(TEXT("STATUS"),X+556,Y+54,15,Grey,0,1);
        Line(X+19,Y+79,X+556,Y+79,Rule);
        FString Chosen;
        int32 Met=0;
        for(int32 i=0;i<Residents;++i)
        {
            // The first eighteen stations are records. Station 18 is the lift.
            if(!P->Stations.IsValidIndex(19+i))continue;
            FString Person,Trade;
            const auto& Label=P->Stations[19+i].Name;
            if(!Label.Split(TEXT("/"),&Person,&Trade))Person=Label;
            Person.TrimStartAndEndInline();
            Trade.TrimStartAndEndInline();
            const bool Known=P->KnowsCitizen(i),Active=i==SelectedPerson;
            if(Known)++Met;
            const int First=FMath::Clamp(SelectedPerson-9,0,Residents-16);
            if(i<First || i>=First+16)continue;
            const float Row=Y+85+26*(i-First);
            if(Active)
            {
                Chosen=Person;
                Line(X+20,Row+4,X+20,Row+22,Gold,3);
            }
            Text(Person,X+40,Row,22,Active?Gold:White,2);
            Text(Trade,X+192,Row+2,18,Active?Gold:White);
            if(P->FollowCitizen==i) Text(TEXT("Tracking"),X+396,Row+2,17,Gold);
            const bool Solved=P->Has(FString::Printf(TEXT("solved%d"),i));
            const bool Open=P->Has(FString::Printf(TEXT("case%d"),i));
            Text(Solved?TEXT("Closed"):Open?TEXT("Open"):i>=16?TEXT("Enquiry"):Known?TEXT("Met"):TEXT("Unmet"),X+556,Row+2,17,Open&&!Solved?Gold:Known?Aqua:Grey,0,1);
        }
        Text(FString::Printf(TEXT("%d / %d   MET"),Met,Residents),X+1068,Y+12,19,Gold,0,1);
        Jewel(X+644,Y+23,5,Aqua,true);
        Text(TEXT("You"),X+658,Y+11,18,White);
        Rect(X+720,Y+20,6,6,White);
        Text(TEXT("Resident"),X+735,Y+11,18,White);

        Line(X+19,Y+512,X+556,Y+512,Rule);
        Text(Chosen,X+19,Y+518,30,White,2);
        if(P->StreetFeet.IsValidIndex(SelectedPerson))
        {
            const double Metres=(P->StreetFeet[SelectedPerson]-P->Position).Size2D()/100.;
            Text(FString::Printf(TEXT("%d m"),FMath::RoundToInt32(Metres)),X+556,Y+527,19,Gold,0,1);
        }
        const FString Tag=FString::FromInt(SelectedPerson);
        const bool ActiveCase=P->Has(TEXT("case")+Tag) && !P->Has(TEXT("solved")+Tag);
        if(ActiveCase)
        {
            for(const auto& Room:P->Uppers)if(Room.Resident==SelectedPerson)
            {
                FString Message=Room.Title+TEXT("   /   ");
                Message+=P->Has(Room.Proof())?TEXT("Return with the evidence"):FString::Printf(TEXT("%s, floor %d"),*P->Homes[Room.Home].Name,Room.Level);
                Wrap(Message,X+19,Y+557,540,18,Gold,0,1.15f);
            }
        }
        else if(P->Occupations.IsValidIndex(SelectedPerson))
            Wrap(P->Occupations[SelectedPerson],X+19,Y+557,540,19,White,0,1.18f);
        const int32 Stop=P->Workplace.IsValidIndex(SelectedPerson)?P->Workplace[SelectedPerson]:INDEX_NONE;
        if(P->Homes.IsValidIndex(Stop))
        {
            const bool Inside=P->OnDuty.IsValidIndex(SelectedPerson) && P->OnDuty[SelectedPerson];
            Text(Inside?TEXT("On duty"):TEXT("Next stop"),X+19,Y+602,18,Grey);
            Text(P->Homes[Stop].Name,X+122,Y+602,18,White);
        }
        for(int32 i=0;i<P->Doorways.Num();++i)
        {
            const auto D=Project(P->Doorways[i]);
            Line(D.X-4,D.Y,D.X+4,D.Y,i==Stop?Gold:Rule,i==Stop?3.f:1.5f);
        }

        // Use the actual ground contact even after a resident crosses a threshold.
        const int32 Count=FMath::Min(Residents,P->StreetFeet.Num());
        for(int32 i=0;i<Count;++i)
        {
            if(i==SelectedPerson) continue;
            const auto Dot=Project(P->StreetFeet[i]);
            Rect(Dot.X-3.5,Dot.Y-3.5,7,7,PaperBlack);
            Rect(Dot.X-2.25,Dot.Y-2.25,4.5,4.5,White);
        }
        if(SelectedPerson<Count)
        {
            const auto Dot=Project(P->StreetFeet[SelectedPerson]);
            const double LabelWidth=Text(Chosen,0,0,20,Gold,0,0,true);
            // Prefer the empty side of a street. Score four label positions
            // against the map bounds, nearby residents and the player's pin.
            FVector2D Arm(1,-1);
            int Best=MAX_int32;
            for(int DX:{1,-1})for(int DY:{-1,1})
            {
                double CX=Dot.X+DX*(48+LabelWidth*.5), CY=Dot.Y+DY*36;
                if(CX-LabelWidth*.5<X+602 || CX+LabelWidth*.5>X+1085 || CY<Y+85 || CY>Y+582) continue;
                auto Covers=[&](FVector2D Q){return FMath::Abs(Q.X-CX)<LabelWidth*.5+11 && FMath::Abs(Q.Y-CY)<20;};
                int Cost=Covers(Pin)?20:0;
                for(int32 i=0;i<Count;++i) if(Covers(Project(P->StreetFeet[i]))) ++Cost;
                if(Cost<Best){Best=Cost;Arm=FVector2D(DX,DY);}
            }
            const auto Elbow=Dot+Arm*36.;
            Line(Dot.X+Arm.X*8,Dot.Y+Arm.Y*8,Elbow.X,Elbow.Y,Gold,1.6f);
            Line(Elbow.X,Elbow.Y,Elbow.X+Arm.X*8,Elbow.Y,Gold,1.6f);
            const double Left=Elbow.X+(Arm.X>0?12:-12-LabelWidth);
            Rect(Left-4,Elbow.Y-13,LabelWidth+8,26,PaperBlack);
            Text(Chosen,Left,Elbow.Y-13,20,Gold);
            for(int i=0;i<24;++i)
            {
                const double A=i*UE_PI/12.,B=(i+1)*UE_PI/12.;
                Line(Dot.X+11*FMath::Cos(A),Dot.Y+11*FMath::Sin(A),
                     Dot.X+11*FMath::Cos(B),Dot.Y+11*FMath::Sin(B),Gold,2);
            }
            Jewel(Dot.X,Dot.Y,4,Gold,true);
        }
        FString Keys=P->bPad?TEXT("D-pad up / down   Select       A   "):TEXT("W / S   Select        Enter   ");
        Keys+=Tracking?TEXT("Stop tracking"):TEXT("Track resident");
        if(ActiveCase) Keys+=P->bPad?TEXT("    LB   Enquiry    Y   Records    B   Close"):TEXT("     G   Track enquiry     Tab   Records     J   Close");
        else Keys+=P->bPad?TEXT("       Y   Records       D-pad right   Track record       X   Inventory       B   Close"):
                      TEXT("        Tab   Records        R   Track record        I   Inventory        J   Close");
        Text(Keys,X+19,Y+638,Text(Keys,0,0,18,Gold,0,0,true)>1050?16:18,Gold);
    }
    else
    {
        Text(TEXT("The Empty Seat"),X+18,Y-19,52,White,2);
        Text(FString::Printf(TEXT("%d / 6  WARDS        %d / 18  RECORDS"),P->WardCount(),P->Traces()),X+1068,Y+12,19,Gold,0,1);
        int32 Solved=0,Examined=0;
        for(const auto& Room:P->Uppers)
        {
            if(P->Has(Room.Proof()))Examined++;
            if(Room.Resident>=0 && P->Has(FString::Printf(TEXT("solved%d"),Room.Resident)))Solved++;
        }
        Text(FString::Printf(TEXT("%d / 19  UPSTAIRS        %d / 6  ENQUIRIES"),Examined,Solved),X+1068,Y+42,16,Grey,0,1);
        if(P->Errand>=0 && P->FollowCitizen<0)Text(P->Task,X+19,Y+50,17,Gold);
        else if(P->FollowCitizen>=0 && P->Stations.IsValidIndex(19+P->FollowCitizen))
        {
            FString TrackedName;
            P->Stations[19+P->FollowCitizen].Name.Split(TEXT("/"),&TrackedName,nullptr);
            Text(FString(TEXT("Tracking   ")) + TrackedName.TrimStartAndEnd(),X+19,Y+50,18,Gold);
        }
        for(int i=0;i<6;i++)
        {
            float L=X+19+288*(i%2),Top=Y+87+135*(i/2);
            Text(P->Wards[i],L,Top,24,White,2);
            for(int j=0;j<3;j++)
            {
                int n=i*3+j;
                bool Found=P->Has(FString::Printf(TEXT("read%02d"),n)), Active=P->Record==n && P->FollowCitizen<0;
                auto Color=Found?Aqua:Active?Gold:Grey;
                auto Place=Project(P->Homes[n].At);
                FString Num=FString::Printf(TEXT("%02d"),n+1);
                Text(Num,L,Top+39+26*j,16,Color);
                Text(P->Homes[n].Name,L+34,Top+36+26*j,18,Active?Gold:White);
                Rect(Place.X-12,Place.Y-10,24,22,PaperBlack);
                Text(Num,Place.X,Place.Y-10,17,Color,0,.5f);
                auto Door=Project(P->Doorways[n]);
                Line(Door.X-4,Door.Y,Door.X+4,Door.Y,Color,3);
            }
        }
        Wrap(P->WardCount()==6?TEXT("The six entries add up to a pilot's day rate. Once a week my mother gave up her pay to keep a seat for a child without papers. Odo wrote a zero where the name should go."):
            TEXT("Look for a blue zero in one house record in each ward. The numbers on the survey match the index. The small bars mark open doors."),X+19,Y+500,554,22,White,2,1.19f);
        Text(P->bPad?TEXT("Y   Residents       D-pad right   Track next record       X   Inventory       B   Close"):
            TEXT("Tab   Residents        R   Track next record        I   Inventory        J   Close"),X+19,Y+638,18,Gold);
    }
    Jewel(Pin.X,Pin.Y,7,Aqua,true);
    Line(Pin.X,Pin.Y,Pin.X+P->View.Vector().Y*16,Pin.Y-P->View.Vector().X*16,Aqua,3);
    Text(TEXT("N"),X+848,Y+42,17,Gold,0,.5f);
    Text(TEXT("EXCHANGE"),X+848,Y+610,16,Gold,0,.5f);
}
