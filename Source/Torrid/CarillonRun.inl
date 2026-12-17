    const bool PlainBells=FParse::Param(FCommandLine::Get(),TEXT("PlainBells"));
    void ServiceBells(FBrick& B)
    {
        if(PlainBells||Floor>=0)return;
        for(auto& C:B.Bells)
        {
            const V Offset=B.Site+V(C.Pivot.GetLocation())*.01-Here;
            if(Offset.SizeSquared()<38.*38.)C.Fit(Pawn,B.Mesh);
            else if(Offset.SizeSquared()>47.*47.)C.Clear();
        }
    }
    void TickBells(double Dt)
    {
        if(Floor>=0 || PlainBells)return;
        const Z EyeAt=CopperEye();
        for(auto& Pair:Blocks)for(auto& C:Pair.Value.Bells)
        {
            if(!C.Bird)continue;
            const double Dist=Z::DistSquared2D(EyeAt,C.Bird->GetComponentLocation());
            if(Dist<2250000.)C.Preview();
            if(Dist>1210000.)C.Arrived=false;
            if(Cab && !C.Arrived && Dist<422500.){C.Arrived=true;C.Wind();}
            if(C.Advance(Dt) && Dist<1000000.)
            {
                Pawn->Sound->CueOn(TEXT("Chime"),C.Bird);
                if(FParse::Param(FCommandLine::Get(),TEXT("CarillonCheck")))
                    UE_LOG(LogTemp,Display,TEXT("CARILLON cue %.4f"),C.Age);
            }
        }
    }
    FCarillon* NearBell()
    {
        if(Floor>=0 || Cab || MapOpen || Watch || Deliberate || HoldLift || InspectKind>=0 || PlainBells)return nullptr;
        const Z EyeAt=CopperEye();
        double Best=455.;
        FCarillon* Found=nullptr;
        for(auto& Pair:Blocks)for(auto& C:Pair.Value.Bells)
        {
            if(!C.Bird || C.Age<3.)continue;
            const Z D=C.Bird->GetComponentLocation()-EyeAt;
            if(D.Size()<Best && (D.GetSafeNormal()|Look.Vector())>.85)
            {Found=&C;Best=D.Size();}
        }
        return Found;
    }
    bool CallBell()
    {
        FCarillon* C=NearBell();
        if(!C || !C->Wind())return false;
        Notice=C->Head<0?TEXT("Low pressure     /     Draw from the cistern"):
            C->Head>0?TEXT("High pressure     /     Keep clear of the vents"):TEXT("Steady pressure     /     Mains open");
        NoticeTime=3.;
        return true;
    }
#if !UE_BUILD_SHIPPING
    bool BellReview=FParse::Param(FCommandLine::Get(),TEXT("CarillonCheck"));
    int BellFrame=0;
    FTransform BellRoot;
    bool ToBell(int Shot)
    {
        double Best=1.e12;
        int Candidates=0;
        V At=Here;
        for(auto& Pair:Blocks)for(auto& C:Pair.Value.Bells)
        {
            ++Candidates;
            const FTransform Root=C.Pivot*Pair.Value.Mesh->GetComponentTransform();
            for(double Side:{-1.,1.})
            {
                V Position=V(Root.TransformPosition(Z(0,Side*274,0))-Anchor)*.01+Shift;
                const double Score=(Position-Here).SizeSquared();
                if(Score<Best && Allowed(Position,false))
                {At=Position;Best=Score;BellRoot=Root;}
            }
        }
        if(Best>=1.e12)return false;
        const V PreviousShift=Shift;
        Here=At;Stream(true);
        BellRoot.AddToTranslation(Z(PreviousShift-Shift,0)*100.);
        Look=(BellRoot.GetLocation()-CopperEye()).Rotation();
        UE_LOG(LogTemp,Display,TEXT("CARILLON stop %d posts %d here %s yaw %.3f"),Shot,Candidates,*Here.ToString(),Look.Yaw);
        return true;
    }
    void SurveyBells()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        auto Fail=[](const TCHAR* Why){UE_LOG(LogTemp,Error,TEXT("CARILLON fail %s"),Why);FPlatformMisc::RequestExit(false);};
        const bool Film=FParse::Param(FCommandLine::Get(),TEXT("CarillonFilm"));
        const int Warm=42,Duration=78,Period=Warm+Duration;
        const int N=BellFrame++,Shot=N/Period,F=N%Period-Warm;
        if(Shot==3)
        {
            UE_LOG(LogTemp,Display,TEXT("CARILLON PASS 3 crossings"));
            FPlatformMisc::RequestExit(false);return;
        }
        if(F==-Warm)
        {
            Ride(Shot==0?0:Shot==1?1:3);
            if(!ToBell(Shot)){Fail(TEXT("no accessible post"));return;}
        }
        FCarillon* Unit=nullptr;
        int Mounted=0;
        for(auto& Pair:Blocks)for(auto& C:Pair.Value.Bells)
        {
            if(C.Bird)Mounted++;
            FTransform Root=C.Pivot*Pair.Value.Mesh->GetComponentTransform();
            if(Z::DistSquared(Root.GetLocation(),BellRoot.GetLocation())<.01)Unit=&C;
        }
        if(!Unit){Fail(TEXT("missing rebased post"));return;}
        if(!PlainBells&&!Unit->Bird){Fail(TEXT("mount"));return;}
        if(F==0 && !PlainBells)
        {
            if(NearBell()!=Unit || !CallBell() || CallBell()){Fail(TEXT("interaction"));return;}
            UE_LOG(LogTemp,Display,TEXT("CARILLON wind %d mounted %d pressure %d surfaces %s %s %s"),Shot,Mounted,Unit->Head,
                *GetNameSafe(Unit->Bird->GetMaterial(0)),*GetNameSafe(Unit->Bird->GetMaterial(1)),*GetNameSafe(Unit->Bell->GetMaterial(0)));
        }
        TickBells(F>0?1./24.:0.);
        const double T=FMath::Clamp(F/77.,0.,1.);
        const Z Target=Shot==0?Z(10,0,11):Shot==1?Z(7,0,25):Z(4,0,-20);
        const Z From=Shot==0?Z(47.-T*57.,-165.,35.):Shot==1?Z(48.-T*52.,145.,46.):Z(126.-T*115.,-275.,-138.);
        ReviewFov=Shot==0?51.f:Shot==1?47.f:53.f;
        ReviewEye=BellRoot.TransformPosition(From);
        ReviewAim=(BellRoot.TransformPosition(Target)-ReviewEye).Rotation();
        if(F<0)return;
        if(Unit->Bird)
        {
            const Z Hammer=BellRoot.InverseTransformPosition(Unit->Bird->GetSocketLocation(TEXT("Hammer")))/FCarillon::Scale;
            UE_LOG(LogTemp,Display,TEXT("CARILLON pose %d %d %.5f %.5f %.5f %.5f"),Shot,F,Unit->Age,Hammer.X,Hammer.Y,Hammer.Z);
            if(F==24)
            {
                TArray<UTexture*> Maps;
                for(UMeshComponent* Surface:{static_cast<UMeshComponent*>(Unit->Bird),static_cast<UMeshComponent*>(Unit->Bell)})
                {
                    TArray<UTexture*> Used;
                    Surface->GetMaterial(0)->GetUsedTextures(Used);
                    for(auto* Tex:Used)Maps.AddUnique(Tex);
                }
                for(auto* Tex:Maps)if(auto* Map=Cast<UTexture2D>(Tex))
                    UE_LOG(LogTemp,Display,TEXT("CARILLON maps %d %s %dx%d %d/%d"),Shot,*Map->GetName(),Map->GetSizeX(),Map->GetSizeY(),Map->GetNumResidentMips(),Map->GetNumMips());
            }
            if(F==77 && NearBell()!=Unit){Fail(TEXT("rewind"));return;}
        }
        if(Film || F==0 || F==24 || F==36 || F==60 || F==77)
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/
               FString::Printf(TEXT("Chime%04d.png"),Shot*Duration+F),true,false);
    }
#endif
