// Count actual generated parcels across the travel envelope without asking
// the renderer to hold every district at once. This is not a navigation test.
static bool Census()
{
    int Cells=0,Buildings=0,ParkCount=0,Retail=0,Towers=0,Highest=0,MaxDoors=0;
    int64 Floors=0;
    TSet<FString> BusinessNames;
    int Duplicates=0;
    for(int I=-298;I<=298;I++)for(int J=-307;J<=307;J++)
    {
        V Origin=Survey(I,J);
        if(FMath::Abs(Origin.X)>East || FMath::Abs(Origin.Y)>North)continue;
        if(Outwash(Origin))continue;
        ++Cells;
        auto Route=Streets(I,J,Origin);
        auto Polygon=Footprint(Route,true);
        if(Polygon.Num()<3)return false;
        int Salt=Key(I,J,1103);
        if(Salt%27==0){++ParkCount;continue;}
        FBrick B;B.Site=Origin;Subdivide(B,Route,Polygon,Salt);
        int Plot=((I+310)*640+(J+320))*48;
        MaxDoors=FMath::Max(MaxDoors,int(B.Lots.Num()));
        for(auto& L:B.Lots)
        {
            L.Directory=Plot++;
            if(FMath::Abs(L.Front.X)>East-.9 || FMath::Abs(L.Front.Y)>North-.9)continue;
            ++Buildings;Floors+=L.Floors;
            if(L.Floors>=20)++Towers;
            Highest=FMath::Max(Highest,L.Floors);
            if(L.Kind==1 || L.Kind==6)
            {
                ++Retail;
                bool Duplicate=false;
                FString Sign=TradingName(L);
                BusinessNames.Add(Sign,&Duplicate);
                if(Duplicate)
                {
                    if(Duplicates<6)UE_LOG(LogTemp,Warning,TEXT("TORRID CENSUS duplicate %s"),*Sign);
                    ++Duplicates;
                }
            }
        }
    }
    UE_LOG(LogTemp,Display,TEXT("TORRID CENSUS sites=%d parks=%d buildings=%d floors=%lld towers=%d highest=%d retail=%d distinct=%d duplicates=%d maxLots=%d"),
        Cells,ParkCount,Buildings,Floors,Towers,Highest,Retail,BusinessNames.Num(),Duplicates,MaxDoors);
    return Duplicates==0 && MaxDoors<=48 && Cells>300000 && Highest>65;
}
