#include "Tide.h"
#include "TideAudio.h"
#include "Kismet/GameplayStatics.h"

// Separate from the active story so revisiting a decision cannot erase a memory.
void ATidePawn::ArchiveEnding()
{
    if(Ending.IsEmpty() || (bTest && Shot!=TEXT("Archive"))) return;
    FString Collection=bTest?TEXT("Torrid_TestCollection"):TEXT("Torrid_Collection");
    auto* Book=Cast<UTideSlot>(UGameplayStatics::LoadGameFromSlot(Collection,0));
    if(!Book) Book=CastChecked<UTideSlot>(UGameplayStatics::CreateSaveGameObject(UTideSlot::StaticClass()));
    if(Book->Marks.Contains(Node)) return;
    Book->Marks.Add(Node);
    if(!UGameplayStatics::SaveGameToSlot(Book,Collection,0))
        UE_LOG(LogTemp,Warning,TEXT("Torrid could not record this ending in the collection"));
}

void ATidePawn::ArchiveRows()
{
    FString Collection=bTest?TEXT("Torrid_TestCollection"):TEXT("Torrid_Collection");
    auto* Book=Cast<UTideSlot>(UGameplayStatics::LoadGameFromSlot(Collection,0));
    TSet<FString> Titles;
    Memories.Reset();
    for(const TCHAR* Name:{TEXT("white"),TEXT("river"),TEXT("soundings"),TEXT("kitchens"),
        TEXT("watch"),TEXT("childhood"),TEXT("roots")})
    {
        for(int Fare=0;Fare<2;Fare++)
        {
            FString Id=FString(Name)+(Fare?TEXT("_fare"):TEXT(""));
            if(!Book || !Book->Marks.Contains(Id)) continue;
            const FTideRow* Row=nullptr;
            if(!Story->GetObjectField(TEXT("nodes"))->TryGetObjectField(Id,Row)) continue;
            auto Label=(*Row)->GetStringField(TEXT("ending"));
            Titles.Add(Label);
            Options.Add(Label+(Fare?TEXT("    ·    Odo"):TEXT("")));
            Memories.Add(Id);
        }
    }
    EndCount=Titles.Num();
    Options.Add(TEXT("Back to files"));
}

void ATidePawn::WatchMemory(int32 Index)
{
    if(!Memories.IsValidIndex(Index)) {Page(EPage::Files); Selected=3;return;}
    const FString& Id=Memories[Index];
    FString Film=Id.Replace(TEXT("_fare"),TEXT(""));
    Film[0]=FChar::ToUpper(Film[0]);
    PlayFilms(TEXT("Storm"),Film);
    if(bFilm)
    {
        Sound->SetFinale(true,Film!=TEXT("Watch") && Film!=TEXT("Childhood"));
        Sound->Cue(TEXT("End"));
    }
}

FString ATidePawn::Afterword() const
{
    if(!Has(TEXT("qclosed"))) return FString();
    if(Has(TEXT("rewind")))
        return TEXT("On the quay a girl with ink on her fingers waves. For a moment you almost remember her name.");
    if(Has(TEXT("qpost")))
        return Has(TEXT("rescue"))?
            TEXT("The petition comes back with forty-three new signatures. Your mother has signed once for each of her passengers."):
            TEXT("The sky coach brings a letter for Pip. It takes fifteen children a whole morning to open it fairly.");
    if(Has(TEXT("qregister")))
        return Has(TEXT("canal"))?
            TEXT("Iri goes to trial. In the public gardens, fifteen little plots bear fifteen different names."):
            TEXT("At Iri's hearing the clerk calls the first witness. Fifteen children rise. Each gives a different name.");
    if(Has(TEXT("qhide")))
        return Has(TEXT("clinic"))?
            TEXT("Mara sends the dyer a bale of used bandages. By autumn every child has a school shirt the colour of plums."):
            TEXT("Behind the dyeworks Iri calls the roll. Fifteen voices answer to Pip, then give their real names for practice.");
    return FString();
}

