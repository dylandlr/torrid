    // Runs in the normal region and uses the live resident animation pass at
    // the end of Pawn::Tick. Hold the exchange for a frame before measuring it.
    const bool ServiceFilm=FParse::Param(FCommandLine::Get(),TEXT("ServiceFilm"));
    const bool ServiceTest=ServiceFilm || FParse::Param(FCommandLine::Get(),TEXT("ServiceCheck"));
    int ServiceFrame=0;
    int ServiceTown=-1;
    FTransform ServiceIdle[4];
    V ServiceOrigin[4]{};

    static int DetailTriangles(UProceduralMeshComponent* Mesh)
    {
        int N=0;
        if(Mesh)for(int I=0;I<Mesh->GetNumSections();I++)
            if(auto* Section=Mesh->GetProcMeshSection(I))N+=Section->ProcIndexBuffer.Num()/3;
        return N;
    }
    void MeasureDetail()
    {
        for(auto& J:Jobs)if(J.Active)
        {
            int Tri=FMath::Max(0,J.Drive.Exterior-50000)+DetailTriangles(J.Pipe)+DetailTriangles(J.Float);
            for(auto& Slot:J.Chassis.Parts)Tri+=DetailTriangles(Slot.Get());
            UE_LOG(LogTemp,Display,TEXT("VEY detail rig %d tris %d"),J.Kind,Tri);
        }
        for(auto& Pair:Blocks)if(Pair.Value.Storm)
        {
            // The cicada's works are part of its skinned mesh.
            const auto* Bug=Pair.Value.Storm->Flock[0].Bug;
            const auto* Data=Bug?Bug->GetSkeletalMeshRenderData():nullptr;
            UE_LOG(LogTemp,Display,TEXT("VEY detail rig 4 tris %d"),Data && Data->LODRenderData.Num()>1?int(Data->LODRenderData[1].GetTotalFaces()):0);
            break;
        }
    }
    bool ServiceDescent(int Level)
    {
        if(Level==101)
        {
            Ride(0);
            UpdateServices(0.);
            const auto* Block=Blocks.Find(FIntPoint(0,0));
            if(!Block || !Block->Hatch)return false;
            Here=Block->Lid;
            Ground=Height(Here)+(OnWalk(Here)?.14:0.);
            if(!AtGrate())return false;
        }
        else if(Floor!=Level-1 || !Approach(Room.Lift,true) || !NearLift())return false;
        UseDoor();
        UpdateServices(0.);
        return Floor==Level && Allowed(In,true);
    }
    // Return a reason for a malformed active service. A missing reservation
    // is reported separately and never presented as a successful encounter.
    const TCHAR* InspectService(int K,bool CheckPerson)
    {
        auto& J=Jobs[K];
        if(!J.Active || K!=J.Kind || !(J.Period>0.) || !FMath::IsFinite(J.Time)
            || !FMath::IsFinite(J.Work) || J.Position.ContainsNaN())return TEXT("invalid assignment");
        if(!IsValid(J.Root) || !IsValid(J.Body) || !J.Body->IsRegistered() ||
            !J.Body->GetStaticMesh() || !J.Body->GetMaterial(0))return TEXT("missing body or finish");
        if(!J.Root->IsVisible() || J.Body->IsVisible() || !J.Drive.Detailed || J.Root->GetComponentTransform().ContainsNaN() ||
           J.Body->GetComponentTransform().ContainsNaN())return TEXT("body visibility or transform");
        constexpr const TCHAR* Names[]={TEXT("Dew"),TEXT("Sweep"),TEXT("Porter"),TEXT("Mole")};
        if(J.Body->GetStaticMesh()->GetName()!=FString(TEXT("SM_Vey_"))+Names[K])return TEXT("wrong casting");
        if(!J.Body->GetMaterial(0)->GetName().StartsWith(TEXT("M_Foundry_")))return TEXT("wrong paint");
        int Moving=0,Cogs=0;
        for(auto& L:J.Drive.Links)
        {
            if(!IsValid(L.Mesh) || !L.Mesh->IsRegistered() || L.Mesh->IsVisible()!=(L.Kind!=2) ||
               L.Mesh->GetRelativeTransform().ContainsNaN() || L.Mesh->GetAttachParent()!=J.Body)return TEXT("rig link");
            if(!L.Track.IsEmpty() && !L.Mesh->GetRelativeTransform().Equals(L.Track[0],1.e-6))
            {
                if(L.Kind==2)++Cogs;else if(!L.Kind)++Moving;
            }
        }
        if(Moving<1 || Cogs<4 || J.Drive.Velocity<=0.)return TEXT("idle gear train");
        if(J.Chassis.Model!=K || J.Chassis.Parent.Get()!=J.Root)return TEXT("chassis mount");
        int Parts=0;
        for(auto& Slot:J.Chassis.Parts)
        {
            auto* Piece=Slot.Get();
            if(!Piece)continue;
            ++Parts;
            if(!Piece->IsVisible() || !Piece->IsRegistered() || !Piece->GetNumSections() ||
               Piece->GetRelativeTransform().ContainsNaN() || Piece->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)
                return TEXT("chassis section");
        }
        constexpr int Expected[]={2,4,4,5};
        if(Parts!=Expected[K] || !J.Chassis.Parts[FServiceChassis::Tool].IsValid())return TEXT("incomplete underframe");
        if(K==3 && (!J.Chassis.Lens.IsValid() || !J.Chassis.Lens->IsVisible()))return TEXT("inspection lamp");
        if(Pawn->Physics && Pawn->Physics->Ready() && (J.Rig<0 || !Pawn->Physics->Healthy(J.Rig)))return TEXT("rig physics");
        if(CheckPerson && (K!=3 || Floor==102))
        {
            constexpr int Attendants[]={15,18,6,3};
            if(J.Person!=Attendants[K])return TEXT("attendant identity");
            const auto Id=FString::Printf(TEXT("Pil%dT"),J.Person);
            auto* Body=Pawn->Shapes.FindRef(Id).Get();
            if(!Body || !Body->IsVisible() || Body->GetComponentTransform().ContainsNaN())return TEXT("missing attendant");
            const Z Desk=Anchor+Z(Floor<0?J.Desk-Shift:J.Desk,0.)*100.;
            if((Body->GetComponentLocation()-Desk).Size2D()>68.)return TEXT("attendant missed meeting");
        }
        return nullptr;
    }

    void ServiceCamera(int K,double T)
    {
        const auto& J=Jobs[K];
        const double Pan=FMath::SmoothStep(0.,1.,T);
        const Z Zero=Floor<0?Anchor-Z(Shift,0.)*100.:Anchor;
        const V Mid=(J.Desk+J.B)*.5;
        const V Axis=(J.Desk-J.B).GetSafeNormal();
        const double Z0=Floor<0?Height(Mid)+.14:0.;
        V EyeAt,Target=Mid;
        double EyeH=1.23,TargetH=.91;
        if(K==3)
        {
            // Look along the clear inspection lane beside the last market
            // counter. The camera stays on the near side of the gate wall.
            EyeAt=V(-7.52+.625*Pan,17.19);
            EyeH=1.82+.17*Pan;TargetH=.93;
            Target=Mid+V(.21,0.);
            ReviewFov=96.;
        }
        else
        {
            const auto& Path=Paths[J.Person];
            const V Outward=-Left((Path.Value-Path.Key).GetSafeNormal());
            if(K==0)
            {
                // Include the roof collector and the attendant at its tap.
                EyeAt=Mid+Outward*(1.19+Pan*.26)+Axis*(-2.31-Pan*.18);
                Target=FMath::Lerp(Mid,J.Roof,Pan);
                TargetH=FMath::Lerp(1.09,J.RoofZ-Z0+1.45,Pan);
                EyeH=1.29+Pan*3.86;ReviewFov=77.;
            }
            else
            {
                EyeAt=Mid+Outward*(K==1?2.92-.24*Pan:3.25-.37*Pan)+Axis*(K==1?-2.22+.39*Pan:1.355-.88*Pan);
                Target=Mid-Axis*(K==1?.104:.137);
                EyeH=(K==1?.778:1.236)+.139*Pan;
                TargetH=K==1?.831:.928;
                ReviewFov=71.;
            }
        }
        ReviewEye=Zero+Z(EyeAt,Z0+EyeH)*100.;
        ReviewAim=(Z(Target-EyeAt,TargetH-EyeH)).Rotation();
    }

    void SurveyServices()
    {
        if(FScreenshotRequest::IsScreenshotRequested())return;
        constexpr int Warm=30,Length=120,Probe=9;
        const int Cycle=ServiceFilm?Warm+Length:Probe;
        const int Cut=ServiceFrame/Cycle,F=ServiceFrame%Cycle;
        ++ServiceFrame;
        auto Fail=[&](const TCHAR* Why)
        {
            UE_LOG(LogTemp,Error,TEXT("VEY service fail cut=%d frame=%d floor=%d %s"),Cut,F,Floor,Why);
            FPlatformMisc::RequestExit(false);
        };
        if(Cut>=(ServiceFilm?4:19))
        {
            if(!ServiceFilm)
            {
                if(!Approach(Room.Lift,true) || !NearLift()){Fail(TEXT("exit from shaft"));return;}
                UseDoor();
                UpdateServices(0.);
                if(Floor!=-1 || Jobs[3].Active){Fail(TEXT("unload service below"));return;}
            }
            UE_LOG(LogTemp,Display,TEXT("VEY service pass %d"),Cut);
            FPlatformMisc::RequestExit(false);
            return;
        }
        if(ServiceFilm)
        {
            if(!F)
            {
                if(Cut==3)
                {
                    ServiceTown=-1;
                    if(!ServiceDescent(101) || !ServiceDescent(102)){Fail(TEXT("market access"));return;}
                }
                else
                {
                    // Named stop overrides allow re-framing beside another
                    // street. Default to the first viable reservation.
                    constexpr const TCHAR* Keys[]={TEXT("DewStop="),TEXT("SweepStop="),TEXT("PorterStop=")};
                    constexpr int Preferred[]={0,2,3};
                    int First=Preferred[Cut];
                    FParse::Value(FCommandLine::Get(),Keys[Cut],First);
                    if(First<0 || First>=15){Fail(TEXT("invalid stop override"));return;}
                    for(int Try=0;Try<15;++Try)
                    {
                        ServiceTown=(First+Try)%15;
                        if(!HallView(ServiceTown,0)){Fail(TEXT("arrival"));return;}
                        UpdateServices(0.);
                        if(Jobs[Cut].Active)break;
                    }
                }
                if(!Jobs[Cut].Active){Fail(TEXT("no encounter to film"));return;}
                UE_LOG(LogTemp,Display,TEXT("VEY service film %d stop=%d person=%d"),Cut,ServiceTown,Jobs[Cut].Person);
            }
            auto& J=Jobs[Cut];
            if(!J.Active || !(J.Period>0.)){Fail(TEXT("lost reservation"));return;}
            // Run four real seconds centred on the exchange. Set the service
            // clock only. The camera never relocates a machine or its worker.
            J.Time=J.Period*.46+(F-Warm-59.5)/30.;
            UpdateServices(0.);
            if(const TCHAR* Reason=InspectService(Cut,F==Warm+60)){Fail(Reason);return;}
            ServiceCamera(Cut,FMath::Clamp((F-Warm)/119.,0.,1.));
            if(F>=Warm)
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/
                    FString::Printf(TEXT("Service%04d.png"),Cut*Length+F-Warm),true,false);
            return;
        }

        const bool BelowGround=Cut>=15;
        if(!F)
        {
            if(BelowGround)
            {
                if(!ServiceDescent(101+Cut-15)){Fail(TEXT("descent"));return;}
            }
            else
            {
                if(!HallView(Cut,0)){Fail(TEXT("station"));return;}
                UpdateServices(0.);
            }
        }
        const double Phase=F<2?.075:F<6?.46:.863;
        for(auto& J:Jobs)if(J.Active)J.Time=J.Period*Phase;
        UpdateServices(0.);
        for(int K=0;K<4;K++)
        {
            auto& J=Jobs[K];
            if(BelowGround!=(K==3))
            {
                if(J.Active){Fail(TEXT("wrong district layer"));return;}
                continue;
            }
            if(!J.Active)
            {
                if(!F){UE_LOG(LogTemp,Display,TEXT("VEY service gap %d %d"),Cut,K);}
                continue;
            }
            if(const TCHAR* Reason=InspectService(K,F==4)){Fail(Reason);return;}
            auto* Gear=J.Chassis.Parts[FServiceChassis::Tool].Get();
            if(!F)
            {
                ServiceIdle[K]=Gear->GetRelativeTransform();
                ServiceOrigin[K]=J.Position;
            }
            if(F==4)
            {
                if(ServiceIdle[K].Equals(Gear->GetRelativeTransform(),1.e-5)){Fail(TEXT("no articulated motion"));return;}
                if(K && (J.Position-ServiceOrigin[K]).Size()<.21){Fail(TEXT("stationary transport"));return;}
                UE_LOG(LogTemp,Display,TEXT("VEY service route %d %d person=%d work=%.3f"),Cut,K,J.Person,J.Work);
                if(Pawn->Physics && J.Rig>=0)UE_LOG(LogTemp,Display,TEXT("VEY service rig %d %d %s"),Cut,K,*Pawn->Physics->Report(J.Rig));
            }
        }
        if(F==Probe-1)
        {
            MeasureDetail();
            for(auto& J:Jobs)if(J.Active)
            {
                J.Time=J.Period*.46;
                RequestService(J.Kind);
            }
            UpdateServices(.23);
            for(auto& J:Jobs)if(J.Active && (J.Priority || !(Signed&(1u<<J.Kind)))){Fail(TEXT("priority"));return;}
            UE_LOG(LogTemp,Display,TEXT("VEY service visited %d floor=%d"),Cut,Floor);
        }
    }
