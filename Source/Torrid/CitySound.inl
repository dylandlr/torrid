    // What the city sounds like where the player stands: one bed for the place, a low layer under the narrow and buried
    // places, and single far-off sounds that say somebody lives here. Docs/Sound/Study.md gives the reasons.
    // Nothing here plays without -NewSounds.
    double PlaceDue=0.,SpotDue=0.;
    int LastSpot=-1;
    bool Tight=false,ChartOpen=false;
    FString AirHeard,AirSeen;
    int AirHeld=0;
    // Walls close by on most sides make a back street.
    bool Hemmed()const
    {
        int Shut=0;
        for(int N=0;N<12;++N)
        {
            const V Way=V(1.,0.).GetRotated(30.*N);
            for(double Far=2.;Far<=10.;Far+=2.)if(!Allowed(Here+Way*Far,false)){++Shut;break;}
        }
        return Shut>=6;
    }
    bool InHall()const
    {
        for(const auto& Pair:Blocks)
        {
            const FBrick& B=Pair.Value;
            if(B.VaultHalf<=0.)continue;
            const V Off=Here-B.VaultMid;
            if(FMath::Abs(Dot(Off,B.VaultAxis))<B.VaultHalf+3. && FMath::Abs(Dot(Off,Left(B.VaultAxis)))<14.)return true;
        }
        return false;
    }
    // The houses a sound near the player could have to go round, in metres of the world. None indoors or under the street.
    std::vector<SoundPath::FHouse> HousesNear()const
    {
        std::vector<SoundPath::FHouse> Out;
        if(Floor>=0 || Under())return Out;
        const V Move=V(Anchor)*.01-Shift;
        for(const auto& Pair:Blocks)
        {
            if((Pair.Value.Site-Here).Size()>190.)continue;
            for(const FLot& L:Pair.Value.Lots)
            {
                const V Mid=L.Front+Left(L.X)*(L.Depth*.5);
                if((Mid-Here).Size()>90.)continue;
                const V At=Mid+Move;
                Out.push_back({At.X,At.Y,L.X.X,L.X.Y,L.Width*.5,L.Depth*.5,Anchor.Z*.01+Height(L.Front)+L.Floors*3.6});
            }
        }
        return Out;
    }
    FString Underfoot()const
    {
        if(Under())return TEXT("FT_CobbleWet");
        if(Floor>=0)return TEXT("FT_Wood");
        return OnWalk(Here)?TEXT("FT_Flag"):TEXT("FT_Cobble");
    }
    // Returns false when the bank isn't there, and the old step plays.
    bool Tread(bool Running)
    {
        return Pawn->Sound->Footfall(Underfoot(),Running);
    }
    // A sound at a height over the roofs or low in the next street, out of sight, on any side.
    void FarSound()
    {
        struct FSpot { const TCHAR* Name; int Street,Alley; double Up; };
        static constexpr FSpot Spots[]={
            {TEXT("SP_BellFar"),1,1,14.},{TEXT("SP_ShoutFar"),3,1,3.},{TEXT("SP_DoorFar"),2,3,2.},{TEXT("SP_PipeKnock"),1,4,1.},
            {TEXT("SP_IronGroan"),1,2,12.},{TEXT("SP_BirdBig"),2,1,16.},{TEXT("SP_BirdSmall"),2,2,8.},{TEXT("SP_HornFar"),2,1,10.},
            {TEXT("SP_SteamFar"),3,2,10.},{TEXT("SP_HammerFar"),3,2,3.},{TEXT("SP_Gust"),1,3,4.},{TEXT("SP_Speaker"),2,1,8.},
            {TEXT("SP_Cough"),1,3,2.},{TEXT("SP_Hum"),0,3,4.},{TEXT("SP_Laugh"),1,2,5.},{TEXT("SP_TramFar"),3,1,3.}};
        int Total=0;
        for(int N=0;N<int(UE_ARRAY_COUNT(Spots));++N)if(N!=LastSpot)Total+=Tight?Spots[N].Alley:Spots[N].Street;
        int Draw=FMath::RandRange(0,Total-1);
        for(int N=0;N<int(UE_ARRAY_COUNT(Spots));++N)
        {
            if(N==LastSpot)continue;
            Draw-=Tight?Spots[N].Alley:Spots[N].Street;
            if(Draw>=0)continue;
            LastSpot=N;
            const V Side=V(FMath::FRandRange(9.,15.),0.).GetRotated(FMath::FRandRange(0.,360.));
            const Z At=CopperEye()+Z(Side,Spots[N].Up)*100.;
            Pawn->Sound->Shot(Spots[N].Name,&At);
            return;
        }
    }
    void TendCitySound()
    {
        auto* Audio=Pawn->Sound.Get();
        if(!UTideAudio::NewSounds() || !Audio)return;
        if(FPlatformTime::Seconds()>=PlaceDue)Audio->Walls(HousesNear(),Under()?UTideAudio::EPlace::Tunnel:Floor>=0?UTideAudio::EPlace::Room:
            MarketRoom?UTideAudio::EPlace::Market:UTideAudio::EPlace::Street);
        Audio->TendBank();
        if(MapOpen!=ChartOpen)
        {
            ChartOpen=MapOpen;
            Audio->Shot(ChartOpen?TEXT("UI_Map"):TEXT("UI_Close"));
        }
        const double Now=FPlatformTime::Seconds();
        if(Now>=PlaceDue)
        {
            PlaceDue=Now+.7;
            FString Air=TEXT("AM_Street"),Low;
            if(Under()){Air=Floor==101?TEXT("AM_Tunnel"):TEXT("AM_Undercroft");Low=TEXT("DR_Deep");}
            else if(Floor>=0)Air=TEXT("AM_Hotel");
            else if(MarketRoom)Air=TEXT("AM_Market");
            else if(InHall())Air=TEXT("AM_TramHall");
            else
            {
                Tight=Hemmed();
                if(Tight){Air=TEXT("AM_BackStreet");Low=TEXT("DR_Deep");}
            }
            // The mouth of a side street is not a place. A new air has to hold for three looks, two seconds, before it is let in.
            AirHeld=Air==AirSeen?AirHeld+1:1;
            AirSeen=Air;
            if(AirHeard.IsEmpty() || AirHeld>=3){AirHeard=Air;Audio->Bed(Air,Low);}
        }
        if(Floor>=0 || Cab || MapOpen)return;
        if(SpotDue==0.)SpotDue=Now+4.;
        if(Now<SpotDue)return;
        // Long enough that no far sound becomes a pattern.
        SpotDue=Now+FMath::FRandRange(Tight?9.:6.,Tight?24.:17.);
        FarSound();
    }
