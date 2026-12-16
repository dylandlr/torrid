#include "Tide.h"
#include "TideCinema.h"
#include "TideAudio.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"

void ATidePawn::MergeStory(const FString& Section)
{
    FTideRow Extra;
    FString Text;
    if(!FFileHelper::LoadFileToString(Text,*(FPaths::ProjectContentDir()/TEXT("Story")/(Section+TEXT(".json"))))||
        !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Extra))
    {
        UE_LOG(LogTemp,Error,TEXT("Story supplement %s is missing"),*Section);
        return;
    }
    if(Section==TEXT("shops"))
        for(const auto& Item:Extra->GetObjectField(TEXT("stock"))->Values)Stock.Add(FCString::Atoi(*Item.Key),Item.Value->AsArray()[0]->AsString());
    if(Section==TEXT("waterfront"))
        for(const auto& Tie:Extra->GetArrayField(TEXT("ties")))Ties.Add(Tie->AsObject());
    auto Nodes=Story->GetObjectField(TEXT("nodes"));
    for(auto& Entry:Extra->GetObjectField(TEXT("nodes"))->Values)
    {
        if(!Nodes->HasField(Entry.Key)) Nodes->SetField(Entry.Key,Entry.Value);
        else UE_LOG(LogTemp,Error,TEXT("TORRID duplicate dialogue %s"),*Entry.Key);
    }
    auto Journal=Story->GetArrayField(TEXT("journal"));
    Journal.Append(Extra->GetArrayField(TEXT("journal")));
    Story->SetArrayField(TEXT("journal"),Journal);
}

void ATidePawn::PlayFilms(const FString& A,const FString& B)
{
    if((Prefs[6] && A!=TEXT("Horse") && State!=EPage::Archive) || (bTest && Shot!=TEXT("Movie") && Shot!=TEXT("PlayFilm"))) return;
    bFilm=Cinema->Play(A);
    bIntro=A==TEXT("City");
    NextFilm=B;
    FilmTime=0;
    if(bFilm && bIntro) Sound->Cue(TEXT("Overture"));
    if(!bFilm && !B.IsEmpty()) StopFilms(false);
}
void ATidePawn::StopFilms(bool Skip)
{
    Cinema->Stop();
    if(!Skip && !NextFilm.IsEmpty())
    {
        FString Film=NextFilm;
        NextFilm.Reset();
        if(Cinema->Play(Film)) { bFilm=true;return; }
    }
    NextFilm.Reset();
    if(Skip && bIntro)
    {
        Sound->SetMuted(true);
        Sound->SetMuted(bMuted);
    }
    if(State==EPage::Archive) Sound->SetFinale(false);
    bFilm=false;
    Age=0;
}


// Tracking only changes navigation. All interactions stay open to the player.
void ATidePawn::NextTrail()
{
    Trail=(Trail+1)%5;
    while(Trail!=0 && !ShowTrail()) Trail=(Trail+1)%5;
    Refresh();
    Sound->Cue(TEXT("Select"));
    Checkpoint();
}

bool ATidePawn::ShowTrail()
{
    if(Trail==1 && !(Has(TEXT("qclosed")) && Has(TEXT("qreply"))))
    {
        Aim=TEXT("quay");
        Task=TEXT("Take the southeast lift to the Dry Quay.");
        return true;
    }
    if(Trail==2 && !(Has(TEXT("shelter")) || Has(TEXT("seed"))))
    {
        Aim=TEXT("lift");
        Task=TEXT("Take the southwest lift to the Keeper's cistern.");
        return true;
    }
    if(Trail==3 && !Has(TEXT("gift")))
    {
        bool Read=Has(TEXT("fare")) && !Has(TEXT("roll"));
        Aim=Read?TEXT("ledger"):TEXT("sef");
        Task=Read?TEXT("Check the manifest for Odo Linn."):Has(TEXT("fare"))?
            TEXT("Decide whether to send the brass horse to Sef."):TEXT("Speak with Sef about the brass horse.");
        return true;
    }
    if(Trail==4 && !Has(TEXT("mercy")))
    {
        Aim=TEXT("lens");
        Task=Has(TEXT("seen"))?TEXT("Step through the lens onto the Little Mercy."):TEXT("Study the ferry through the observatory lens.");
        return true;
    }
    return false;
}

FString ATidePawn::QuestName(bool Wide) const
{
    int Id=bMarket?1:bVault?2:bDeck?4:Trail;
    const TCHAR* Names[]={TEXT("THE LAST RAIN"),TEXT("SMALL CHANGE"),TEXT("A PEAR IN WINTER"),TEXT("A PROPER FARE"),TEXT("THE WAY HOME")};
    FString Name=Names[Id];
    if(!Wide) return Name;
    FString Result;
    for(TCHAR C:Name) {Result.AppendChar(C);Result.AppendChar(' ');}
    return Result;
}
