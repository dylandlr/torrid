#if !UE_BUILD_SHIPPING
    // -SoundWalk with -PlaySpeed, -CityTape and -NewSounds: the player is taken past one known sound in the real street, turned round,
    // walked away, and put behind a corner and behind a house, with the physics on and off. Everything else is silent.
    // Tools/soundbank/walk.py reads the tape and this log and says whether each thing was really heard.
    struct FSoundStop { const TCHAR* Name; double From,To; int Where; double Turn; int Kind; bool On; float Ear=-1.f; };
    struct FSoundWalk
    {
        bool Ready=false,Failed=false;
        V Source=V::ZeroVector,Line=V(1.,0.);
        V Corner=V::ZeroVector,House=V::ZeroVector,Narrow=V::ZeroVector;
        double Far=0.,Pass=0.,Start=0.;
        int Stop=-1;
        TStrongObjectPtr<USceneComponent> Mount;
        TWeakObjectPtr<UAudioComponent> Voice;
    } Listening;
    SoundPath::FPoint WorldMetres(V P,double Up)const
    {
        const V At=P+V(Anchor)*.01-Shift;
        return {At.X,At.Y,Anchor.Z*.01+Height(P)+Up};
    }
    bool PlanSoundWalk()
    {
        const auto Near=HousesNear();
        auto Look2=[&](V From,V To){return SoundPath::Trace(Near,WorldMetres(From,1.5),WorldMetres(To,1.7));};
        auto Free=[&](V P){return Allowed(P,false);};
        double Best=0.;
        const V Origin=Here;
        for(double X=-24.;X<=24.;X+=6.)for(double Y=-24.;Y<=24.;Y+=6.)
        {
            const V S=Origin+V(X,Y);
            if(!Free(S) || Best>18.)continue; // good enough: looking takes time and the tape is running
            FSoundWalk Try;
            Try.Source=S;
            // The longest open line past the source, up to 20 m each way.
            for(int N=0;N<24;++N)
            {
                const V D=V(1.,0.).GetRotated(N*15.);
                double Out=0.,Back=0.;
                while(Out<20. && Free(S+D*(Out+2.)) && Look2(S,S+D*(Out+2.)).Clear)Out+=2.;
                while(Back<20. && Free(S-D*(Back+2.)) && Look2(S,S-D*(Back+2.)).Clear)Back+=2.;
                if(FMath::Min(Out,14.)+FMath::Min(Back,8.)+.1*Out>FMath::Min(Try.Far,14.)+FMath::Min(Try.Pass,8.)+.1*Try.Far){Try.Far=Out;Try.Pass=Back;Try.Line=D;}
            }
            if(Try.Far<14. || Try.Pass<6.)continue;
            double Bend=1.e9,Behind=1.e9;
            for(double A=-18.;A<=18.;A+=2.)for(double B=-18.;B<=18.;B+=2.)
            {
                const V P=S+V(A,B);
                if((P-S).Size()<4. || !Free(P))continue;
                const auto H=Look2(S,P);
                if(H.Clear || H.Metres>21.)continue;
                const double Miss=FMath::Abs(H.Detour-.8)+.05*H.Metres;
                if(H.Detour<2. && Miss<Bend){Bend=Miss;Try.Corner=P;}
                if(H.Detour>4. && H.Metres<Behind){Behind=H.Metres;Try.House=P;}
            }
            if(Bend>1.e8 || Behind>1.e8)continue;
            const double Score=Try.Far+.5*Try.Pass-.3*(Behind-10.);
            if(Score>Best || Best==0.){Best=Score;Listening.Source=S;Listening.Line=Try.Line;Listening.Far=Try.Far;Listening.Pass=Try.Pass;Listening.Corner=Try.Corner;Listening.House=Try.House;Listening.Ready=true;}
        }
        if(!Listening.Ready)return false;
        // The place near by with the strongest echo.
        double Wet=0.;
        Listening.Narrow=Listening.Source;
        for(double X=-50.;X<=50.;X+=2.5)for(double Y=-50.;Y<=50.;Y+=2.5)
        {
            const V P=Listening.Source+V(X,Y);
            if(!Free(P))continue;
            const auto E=SoundPath::Echo(Near,WorldMetres(P,1.7));
            if(E.Wet>Wet){Wet=E.Wet;Listening.Narrow=P;}
        }
        UE_LOG(LogTemp,Display,TEXT("TORRID SOUNDWALK plan source %s line %s far %.0f pass %.0f corner %s house %s narrow %s houses %d"),*Listening.Source.ToString(),
            *Listening.Line.ToString(),Listening.Far,Listening.Pass,*Listening.Corner.ToString(),*Listening.House.ToString(),*Listening.Narrow.ToString(),int(Near.size()));
        return true;
    }
    void TakeSoundWalk()
    {
        // Where: 0 to 3 are 4, 8, 12 m and as far as it goes on the line, 4 walks along it, 5 the corner, 6 behind the house, 7 the narrow place.
        // Turn: degrees the head is turned to the right of the source. Kind: 0 nothing, 1 noise, 2 a tone that passes, 3 a click there and one
        // in the ear at once, 4 a click at arm's length.
        static constexpr FSoundStop Course[]={
            {TEXT("silence"),0.,1.,0,0.,0,true},
            {TEXT("ahead"),1.,3.,0,0.,1,true},{TEXT("left"),3.,5.,0,90.,1,true},{TEXT("right"),5.,7.,0,-90.,1,true},{TEXT("behind"),7.,9.,0,180.,1,true},
            // On headphones: how much quieter the far ear gets with each setting.
            {TEXT("ear25"),9.,10.,0,90.,1,true,.25f},{TEXT("ear50"),10.,11.,0,90.,1,true,.5f},{TEXT("ear75"),11.,12.,0,90.,1,true,.75f},{TEXT("ear100"),12.,13.,0,90.,1,true,1.f},
            {TEXT("near8"),13.,15.,1,0.,1,true},{TEXT("near12"),15.,17.,2,0.,1,true},{TEXT("farthest"),17.,19.,3,0.,1,true},
            {TEXT("walkaway"),19.,26.,4,180.,1,true},
            {TEXT("corner"),26.5,29.5,5,0.,1,true},{TEXT("corner_off"),29.5,32.5,5,0.,1,false},
            {TEXT("house"),33.,36.,6,0.,1,true},{TEXT("house_off"),36.,39.,6,0.,1,false},
            {TEXT("pass"),40.,43.,0,0.,2,true},{TEXT("pass_off"),44.,47.,0,0.,2,false},
            {TEXT("late"),48.,49.,3,-90.,3,true},{TEXT("late"),49.,50.,3,-90.,3,true},{TEXT("late_off"),50.,51.,3,-90.,3,false},{TEXT("late_off"),51.,52.,3,-90.,3,false},
            {TEXT("echo_wide"),53.5,55.,0,0.,4,true},{TEXT("echo_wide"),55.,56.5,0,0.,4,true},
            {TEXT("echo_narrow"),58.,59.,7,0.,4,true},{TEXT("echo_narrow"),59.,60.,7,0.,4,true}};
        auto& L=Listening;
        auto* Audio=Pawn->Sound.Get();
        if(L.Failed || !Audio)return;
        const double Now=FPlatformTime::Seconds();
        if(!L.Ready)
        {
            L.Start=Now;
            if(!PlanSoundWalk()){L.Failed=true;UE_LOG(LogTemp,Error,TEXT("TORRID SOUNDWALK found no place for it"));return;}
            L.Mount.Reset(NewObject<USceneComponent>(Pawn));
            L.Mount->RegisterComponent();
        }
        const double T=Now-L.Start;
        int Next=-1;
        for(int I=0;I<int(UE_ARRAY_COUNT(Course));++I)if(T>=Course[I].From && T<Course[I].To)Next=I;
        // Between two stops the player is already at the coming one, so the echo has time to change.
        int Where=Next;
        if(Where<0)for(int I=int(UE_ARRAY_COUNT(Course))-1;I>=0;--I)if(T<Course[I].To)Where=I;
        if(Where<0)Where=int(UE_ARRAY_COUNT(Course))-1;
        const auto& At=Course[Where];
        const double Along=At.Where==0?4.:At.Where==1?8.:At.Where==2?12.:At.Where==3?L.Far:FMath::Clamp(4.+1.5*(T-At.From),4.,L.Far);
        Here=At.Where==5?L.Corner:At.Where==6?L.House:At.Where==7?L.Narrow:L.Source+L.Line*Along;
        V Spot=L.Source;
        if(At.Kind==2)
        {
            // Past the ear at 15 m/s, 2 m to the side.
            const double Half=FMath::Min3(L.Far-4.,L.Pass+4.,20.);
            Spot=Here+L.Line*FMath::Clamp((T-At.From-.1)*15.-Half,-Half-2.,Half);
            Spot+=Left(L.Line)*2.;
        }
        else if(At.Kind==4)Spot=Here+V(1.5,0.);
        const V To=At.Kind==2?Left(L.Line):Spot-Here;
        Look=FRotator(0.,FMath::RadiansToDegrees(FMath::Atan2(To.Y,To.X))+At.Turn,0.);
        CamMove=V::ZeroVector;Ground=Height(Here);
        const auto From=WorldMetres(Spot,1.5);
        L.Mount->SetWorldLocation(Z(From.X,From.Y,From.Z)*100.);
        // The player arrives with the first frame of a stop. The sound starts a moment later, when the ear is there too.
        if(Next!=L.Stop && (Next<0 || T>=Course[Next].From+.1))
        {
            if(auto* Old=L.Voice.Get())Old->Stop();
            L.Voice.Reset();
            L.Stop=Next;
            if(Next<0)return;
            const auto H=SoundPath::Trace(HousesNear(),From,WorldMetres(Here,1.7));
            const double Aim=FMath::DegreesToRadians(Look.Yaw);
            const V Ear=V(WorldMetres(Here,1.7).X,WorldMetres(Here,1.7).Y),Way=(V(H.From.X,H.From.Y)-Ear).GetSafeNormal();
            const double Side=FMath::Cos(Aim)*Way.Y-FMath::Sin(Aim)*Way.X;
            const double Straight=(V(From.X,From.Y)-Ear).Size();
            if(At.Kind==1)L.Voice=Audio->TestSound(TEXT("Noise"),L.Mount.Get(),At.On,.5f,At.Ear);
            else if(At.Kind==2)L.Voice=Audio->TestSound(TEXT("Tone"),L.Mount.Get(),At.On,.5f);
            else if(At.Kind>=3)
            {
                L.Voice=Audio->TestSound(TEXT("Click"),L.Mount.Get(),At.On,.9f);
                if(At.Kind==3)Audio->TestSound(TEXT("Click"),nullptr,At.On,.3f);
            }
            UE_LOG(LogTemp,Display,TEXT("TORRID SOUNDWALK stop %s from %.3f to %.3f on %d clear %d straight %.2f way %.2f gain %.3f cutoff %.0f side %.2f voice %d"),
                At.Name,T,At.To,At.On,H.Clear,Straight,H.Metres,H.Gain,H.Cutoff,Side,L.Voice.IsValid());
        }
    }
#endif
