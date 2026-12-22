FVector ABellPilot::Destination() const
{
    return Yard::Sockets[FMath::Clamp(ActivePads,0,2)];
}
bool ABellPilot::VisibleHud() const
{
    return bHUD && (!bReview|| bReviewHUD) && TimeSince>=2.3f;
}
void ABellPilot::ResetRoute()
{
    if (bPurging)return;
    GetCharacterMovement()->StopMovementImmediately();
    SetActorLocationAndRotation(SpawnAt, FRotator::ZeroRotator, false,nullptr,ETeleportType::TeleportPhysics);
    Orbit=0;Range=532;Lift=-11;Charge=100;Purge=0;ActivePads=0;Elapsed=FinishTime=0;
    bComplete=bLatched=bSprinting=bInspect=bFreeze=bExpanded=false;
    Phase=ClockS=Movement=Fast=Act=Showcase=Exhibit=Explode=0;
    TimeSince=4;
    Message=Arrival=DispatchBlend=0;DispatchTime=-1;
    Working=Floor=-1;
    PadFrame=0;
    TargetDistance=FVector::Dist2D(Destination(),GetActorLocation());
}
void ABellPilot::StartVent()
{
    if (bPurging || bInspect || (!InRange() && Charge>=99.9f))return;
    bPurging=true;
    Working=InRange()?ActivePads:-1;
    Purge=0;
    Trips++;
    GetCharacterMovement()->StopMovementImmediately();
}
void ABellPilot::Control(float Dt)
{
    auto* PC=Cast<APlayerController>(Controller);
    if(!PC)return;
    auto Down=[PC](FKey K){return PC->IsInputKeyDown(K);};
    auto Tap=[PC](FKey K){return PC->WasInputKeyJustPressed(K);};
    if(Arrival>0)Arrival=FMath::Max(0.f,Arrival-Dt);
    if(Message>0)Message=FMath::Max(0.f,Message-Dt);
    TargetDistance=FVector::Dist2D(Destination(),GetActorLocation());
    FVector Move=FVector::ZeroVector;
    bool Boost=false;
    if(!bReview || bKeys)
    {
        if(Tap(EKeys::Escape))FPlatformMisc::RequestExit(false);
        if(Tap(EKeys::H))bHUD=!bHUD;
        if(Tap(EKeys::V))bSentry=!bSentry;
        if(Tap(EKeys::C))CycleTool();
        if(Tap(EKeys::B))CycleHelmet();
        if(Tap(EKeys::G))Chassis=(Chassis+1)%3;
        if(Tap(EKeys::BackSpace))ResetRoute();
        float DX=0,DY=0;
        PC->GetInputMouseDelta(DX,DY);
        float Walk=float(Down(EKeys::W))-Down(EKeys::S);
        float Strafe=float(Down(EKeys::D))-Down(EKeys::A);
        if(Walk || Strafe || Down(EKeys::Left) || Down(EKeys::Right) || Down(EKeys::Down) || Down(EKeys::Up) || Tap(EKeys::MouseScrollDown) || Tap(EKeys::MouseScrollUp) || Tap(EKeys::Tab) || FMath::Abs(DX)+FMath::Abs(DY)>1.5f)TimeSince=4;
        if(Tap(EKeys::Tab) && !bPurging)
        {
            bInspect=!bInspect;
            if(bInspect)
            {
                GetCharacterMovement()->StopMovementImmediately();
                Orbit=GetActorRotation().Yaw+160;
                InspectRange=473; InspectOffset=-5;
                bExpanded=bFreeze=false;Showcase=0;Exhibit=0;
                Lift=-3;
            }
            else
            {
                Orbit=GetActorRotation().Yaw;
                bExpanded=bFreeze=false;Showcase=0;Explode=0;
                Lift=-11;
            }
        }
        if(Tap(EKeys::R))StartVent();
        if(Tap(EKeys::F) && !bInspect && !bPurging && DispatchTime<0 && DispatchBlend<.005f && !Walk && !Strafe && GetVelocity().Size2D()<5)
        {
            TimeSince=4;
            DispatchTime=0;
        }
        float Scroll=float(Tap(EKeys::MouseScrollDown))-Tap(EKeys::MouseScrollUp);
        if(bInspect)
        {
            if(Tap(EKeys::E))
            {
                bExpanded=!bExpanded;
                if(bExpanded){InspectRange=716;InspectOffset=45;}
                else {InspectRange=473;InspectOffset=-5;}
            }
            if(Tap(EKeys::Q)){Showcase=(Showcase+1)%Clips.Num();Exhibit=0;}
            if(Tap(EKeys::SpaceBar))bFreeze=!bFreeze;
            InspectRange=FMath::Clamp(InspectRange+Scroll*20.f,93.f,875.f);
            InspectOffset=FMath::Clamp(InspectOffset+Walk*Dt*149.f,-91.f,159.f);
        }
        else Range=FMath::Clamp(Range+Scroll*36.f,295.f,690.f);
        Orbit+=DX*.155f+((float(Down(EKeys::Right))-Down(EKeys::Left))*85.f+(bInspect?Strafe*88.f:0.f))*Dt;
        Lift=FMath::Clamp(Lift+DY*.13f+(float(Down(EKeys::Up))-Down(EKeys::Down))*65.f*Dt,-58.f,bInspect?33.f:12.f);
        TimeSince+=Dt;
        if(TimeSince<3.2f)
        {
            Orbit=157*(1-Yard::Smooth((TimeSince-.74f)/2.45f));
            Lift=-2.1f-Yard::Smooth(TimeSince/3.19f)*7.9f;
        }
        Move=FRotator(0,Orbit,0).RotateVector(FVector(Walk,Strafe,0)).GetSafeNormal();
        Boost=Down(EKeys::LeftShift)||Down(EKeys::RightShift);
    }
    else if(bBench)BenchInput(Dt);
    else if (bRoll && !bComplete)
    {
        ++PadFrame;
        const float Yaw=(Destination()-GetActorLocation()).Rotation().Yaw;
        Orbit=FMath::FixedTurn(Orbit,Yaw,Dt*125);
        if(Frame>=96 && !bPurging && (PadFrame>17 || ActivePads==0))
        {
            if(TargetDistance>25)
            {
                Move=(Destination()-GetActorLocation()).GetSafeNormal2D();
                Boost=(Frame>=152 && TargetDistance>70);
            }
            else StartVent();
        }
    }
    if(DispatchTime>=0)
    {
        if(!Move.IsZero() || bPurging || bInspect)DispatchTime=-1;
        else if((DispatchTime+=Dt)>=Clips[4]->GetPlayLength())DispatchTime=-1;
        else DispatchPhase=DispatchTime/Clips[4]->GetPlayLength();
    }
    DispatchBlend=FMath::FInterpConstantTo(DispatchBlend,DispatchTime>=0?1.f:0.f,Dt,5.f);
    if(!bComplete && !bInspect && (Elapsed>0 || !Move.IsZero()))Elapsed+=Dt;
    if(Charge<=1)bLatched=true;
    if(Charge>36)bLatched=false;
    bSprinting=!bInspect && !bPurging && !bLatched && Boost && !Move.IsZero();
    GetCharacterMovement()->MaxWalkSpeed=bSprinting?294:134;
    if(!bPurging && !bInspect)AddMovementInput(Move);
    Charge=FMath::Clamp(Charge+Dt*(bPurging?57.f:bSprinting?-17.f:2.6f),0.f,100.f);
    MinCharge=FMath::Min(MinCharge,Charge);
    if (bPurging)
    {
        Purge=FMath::Min(Purge+Dt/1.6f,1.f);
        if(Purge>=1)
        {
            bPurging=false;
            if(Working==ActivePads && InRange())
            {
                ++ActivePads;
                PadFrame=0;Arrival=1.6f;
                if(ActivePads==3)
                {
                    bComplete=true;
                    FinishTime=Elapsed;
                    Floor=Frame;
                }
                TargetDistance=FVector::Dist2D(Destination(),GetActorLocation());
                UE_LOG(LogTemp,Display,TEXT("BK06_RELAY %d at frame %d"),ActivePads,Frame);
            }
            Working=-1;
        }
    }
    if(bInspect)
    {
        Explode=FMath::FInterpConstantTo(Explode,float(bExpanded),Dt,1.64f);
        if(!bFreeze)Exhibit=FMath::Fmod(Exhibit+Dt*(Showcase==2?.6f:.84f)/Clips[Showcase]->GetPlayLength(),1.f);
    }
    FieldView();
}
void ABellPilot::Effects(float Dt)
{
    if(!bOperational)return;
    float V=bPurging ? Yard::Smooth((Purge-.235f)*14.f)*(1-Yard::Smooth((Purge-.62f)*5.f)) : 0;
    Flash->SetIntensity(V*17.f);
    for(int I=0;I<Signals.Num();++I)
    {
        const float Pulse=1.2f+.66f*FMath::Sin(ClockS*3.8f);
        auto Col=I<ActivePads ? FLinearColor(.13f,3.2f,2.f) : I==ActivePads ? FLinearColor(3.5f,1.32f,.18f)*(Pulse+V) : FLinearColor(.18f,.11f,.075f);
        Signals[I]->SetVectorParameterValue(TEXT("Filament"),Col);
    }
    for(int i=0; i<Steam.Num();i++)
    {
        auto* P=Steam[i].Get();
        int J=i/2;float Sign=i%2?1.f:-1.f;
        float T=(Purge-.245f-.40f*(J/16.f))/.355f;
        bool bShow=bPurging && T>=0 && T<=1;
        P->SetVisibility(bShow);
        if(!bShow)continue;
        const FVector Base=Rig->GetSocketLocation(i%2?TEXT("exhaust_r"):TEXT("exhaust_l"));
        float Drift=FMath::Sin(1.71f*J+Sign);
        float Width=16+T*(67+Drift*15);
        FVector Pos=Base+GetActorRotation().RotateVector(FVector(-12-T*54,Sign*T*(22+9*Drift),-5+T*T*74+13*T*Drift));
        auto Rot=FRotationMatrix::MakeFromZ((Eye->GetComponentLocation()-Pos).GetSafeNormal()).ToQuat();
        P->SetWorldLocationAndRotation(Pos,Rot*FQuat(FVector::UpVector,Drift*3+T*Sign));
        P->SetWorldScale3D({Width*.01,Width*.01,1});
        Wisps[i]->SetScalarParameterValue(TEXT("Density"),.73f*Yard::Smooth(T*12)*(1-Yard::Smooth(T)));
    }
}

void ABellPilot::FieldView()
{
    if (bInspect)
    {
        Boom->SetWorldRotation(FRotator(Lift,Orbit,0));
        Boom->TargetArmLength=InspectRange;
        Boom->TargetOffset=FVector(0,0,InspectOffset);
        Eye->SetFieldOfView(61);
        return;
    }
    const float D=Yard::Smooth((TimeSince-1.65f)/1.6f);
    const float Yaw=Orbit-9.4f*D;
    const float Slide=Range*.204f*D;
    const FVector Right=FRotator(0,Yaw,0).RotateVector(FVector::RightVector);
    Boom->SetWorldRotation(FRotator(Lift,Yaw,0));
    Boom->TargetArmLength=Range;
    Boom->TargetOffset=Right*Slide+FVector(0,0,9.f*D);
    Eye->SetFieldOfView(61);
}
void ABellPilot::BenchInput(float Dt)
{
    bInspect=true;
    Orbit=159;Lift=-1;InspectOffset=-5;InspectRange=473;
    if (Frame>=36 && Frame<70){InspectRange=125;InspectOffset=77;Orbit=165;Lift=-8;}
    if (Frame>=70 && Frame<98){InspectRange=132;InspectOffset=71;Orbit=-12;Lift=-8;}
    if (Frame>=98 && Frame<133){InspectRange=134;InspectOffset=-42;Orbit=98;Showcase=2;}
    if (Frame>=133 && Frame<180){InspectRange=716;InspectOffset=45;Orbit=164; bExpanded=true;Showcase=0;}
    if (Frame>=180 && Frame<219){InspectRange=734;InspectOffset=45;Orbit=33; bExpanded=true;Showcase=1;bFreeze=true;}
    if (Frame>=219){InspectRange=473;InspectOffset=-5;Orbit=138;bExpanded=false;Showcase=3;bFreeze=false;}
}
void ABellPilot::Pose(float Dt)
{
    auto* Suit=Cast<USkeletalMesh>(Rig->GetSkinnedAsset());
    if(!Suit||Clips.Num()!=5)return;
    float Speed=GetVelocity().Size2D();
    Movement=FMath::FInterpTo(Movement,FMath::Min(Speed/134.f,1.f),Dt,11.f);
    Fast=FMath::FInterpTo(Fast,FMath::Clamp((Speed-134.f)/161.f,0.f,1.f),Dt,9.f);
    Phase=FMath::Fmod(Phase+Speed*Dt/FMath::Lerp(134.f,196.f,Fast),1.f);
    Act=FMath::FInterpTo(Act,(float)bPurging,Dt,18.f);
    Wheel=FMath::Fmod(Wheel+Dt*(2.25f+.75f*Movement+3.f*Fast+2.65f*Act),9.f);
    const float Times[5]={FMath::Fmod(ClockS/4,1.f),Phase,Phase,Purge,DispatchPhase};
    const auto& Ref=Suit->GetRefSkeleton();
    auto PoseFor=[&](int32 Clip,int32 Bone){
        int32 SKIndex=Clips[Clip]->GetSkeleton()->GetReferenceSkeleton().FindBoneIndex(Ref.GetBoneName(Bone));
        FTransform Out=Ref.GetRefBonePose()[Bone];
        if(SKIndex!=INDEX_NONE) Clips[Clip]->GetBoneTransform(Out,FSkeletonPoseBoneIndex(SKIndex),FAnimExtractContext((double)Times[Clip]*Clips[Clip]->GetPlayLength(),false),false);
        return Out;
    };
    for (int32 Bone=0;Bone<Rig->BoneSpaceTransforms.Num();++Bone)
    {
        FTransform A=PoseFor(0,Bone);
        if(Movement>.001f)
        {
            FTransform B=PoseFor(1,Bone);
            if(Fast>.001f)B.BlendWith(PoseFor(2,Bone),Fast);
            A.BlendWith(B,Movement);
        }
        if(DispatchBlend>.001f)A.BlendWith(PoseFor(4,Bone),DispatchBlend);
        if(Act>.001f)A.BlendWith(PoseFor(3,Bone),Act);
        const FName Key=Ref.GetBoneName(Bone);
        if(Key==TEXT("condenser"))
        {
            // Sample an uninterrupted turbine revolution across state changes.
            int32 Index=Clips[0]->GetSkeleton()->GetReferenceSkeleton().FindBoneIndex(Key);
            Clips[0]->GetBoneTransform(A,FSkeletonPoseBoneIndex(Index),FAnimExtractContext((double)Wheel*4/9,false),false);
        }
        if(Key==TEXT("manometer"))
        {
            // Derive the gauge axis from its animated local rotation relative to the bind.
            const FQuat Bind=Ref.GetRefBonePose()[Bone].GetRotation();
            FQuat Delta=Bind.Inverse()*PoseFor(0,Bone).GetRotation();
            if(Delta.W<0) Delta=Delta*-1;
            const FVector Axis=Delta.GetRotationAxis();
            float Amount=FMath::Lerp(-66.f,112.f,Charge*.01f)+2.1f*FMath::Sin(ClockS*8);
            if (!bPurging) A.SetRotation((Bind*FQuat(Axis,FMath::DegreesToRadians(Amount))).GetNormalized());
        }
        if (bInspect)
        {
            int32 S=Clips[Showcase]->GetSkeleton()->GetReferenceSkeleton().FindBoneIndex(Key);
            Clips[Showcase]->GetBoneTransform(A,FSkeletonPoseBoneIndex(S),FAnimExtractContext((double)Exhibit*Clips[Showcase]->GetPlayLength(),false),false);
        }
        if (bCompare && !bPlate)
        {
            int Plate=(Shot==TEXT("Studio")?FMath::Clamp((Frame-1)/28,0,8):0);
            if(Plate<4) A=Ref.GetRefBonePose()[Bone];
            else
            {
                const int Motion[5]={1,2,0,3,4}, At[5]={15,28,42,43,55};
                int Level=Motion[Plate-4];
                int32 SK=Clips[Level]->GetSkeleton()->GetReferenceSkeleton().FindBoneIndex(Key);
                Clips[Level]->GetBoneTransform(A,FSkeletonPoseBoneIndex(SK),FAnimExtractContext((double)At[Plate-4]/60.,false),false);
            }
        }
        Rig->BoneSpaceTransforms[Bone]=A;
    }
    // Align both clevises after animation blending. Blending endpoint quaternions alone can skew a telescoping rod.
    TArray<FTransform,TInlineAllocator<76>> World;
    TArray<FTransform,TInlineAllocator<76>> Bind;
    for(int i=0;i<Rig->BoneSpaceTransforms.Num();++i)
    {
        const int Par=Ref.GetParentIndex(i);
        const auto& T=Rig->BoneSpaceTransforms[i];
        const auto& U=Ref.GetRefBonePose()[i];
        if(Par>=0 && Ref.GetBoneName(i)==TEXT("head"))
            Rig->BoneSpaceTransforms[i].AddToTranslation(World[Par].InverseTransformVectorNoScale(FVector(0,0,-10.5f*Carriage)));
        World.Add(Par<0?T:T*World[Par]);Bind.Add(Par<0?U:U*Bind[Par]);
    }
    for (const TCHAR* Suffix : {TEXT("_l"), TEXT("_r")})
    {
        const int A=Ref.FindBoneIndex(FName(*(FString(TEXT("cylinder"))+Suffix)));
        const int B=Ref.FindBoneIndex(FName(*(FString(TEXT("plunger"))+Suffix)));
        if(A<0||B<0)continue;
        FVector V0=Bind[B].GetTranslation()-Bind[A].GetTranslation();
        FVector V1=World[B].GetTranslation()-World[A].GetTranslation();
        FQuat Turn=FQuat::FindBetweenNormals(V0.GetSafeNormal(),V1.GetSafeNormal());
        if (!bCompare || bPlate)
        {
            for (int I : {A,B})
            {
                FQuat Aim=(Turn*Bind[I].GetRotation()).GetNormalized();
                World[I].SetRotation(Aim);
                Rig->BoneSpaceTransforms[I].SetRotation((World[Ref.GetParentIndex(I)].GetRotation().Inverse()*Aim).GetNormalized());
            }
        }
        if(bReview)
        {
            FVector Line=(World[A].GetRotation()*Bind[A].GetRotation().Inverse()).RotateVector(V0.GetSafeNormal());
            RamOff=FMath::Max(RamOff,(float)FVector::CrossProduct(Line,V1).Size());
        }
    }
    // Workbench offsets are in component space. Each joint inherits only its parent's offset
    // unless explicitly listed. Rigid assemblies and the two ends of each ram remain paired.
    if(bInspect && Explode>.001f)
    {
        float T=Yard::Smooth(Explode);
        TArray<FVector,TInlineAllocator<76>> Push;
        for(int I=0;I<World.Num();++I)
        {
            int P=Ref.GetParentIndex(I);
            FString K=Ref.GetBoneName(I).ToString().ToLower();
            FVector Prior=P<0?FVector::ZeroVector:Push[P];
            FVector Sep=Prior;
            float Side=K.EndsWith(TEXT("_l"))?1:-1;
            if(K==TEXT("pelvis"))Sep={0,0,34};
            if(K==TEXT("spine_01"))Sep={0,0,50};
            if(K==TEXT("spine_02"))Sep={0,0,68};
            if(K==TEXT("head"))Sep={0,0,109};
            if(K==TEXT("condenser"))Sep={0,-37,68};
            if(K.StartsWith(TEXT("exhaust_")))Sep={Side*17,-28,68};
            if(K.StartsWith(TEXT("thigh_")))Sep={Side*12,0,22};
            if(K.StartsWith(TEXT("patella_")))Sep={Side*12,25,22};
            if(K.StartsWith(TEXT("calf_")))Sep={Side*12,0,11};
            if(K.StartsWith(TEXT("foot_")))Sep={Side*12,0,0};
            if(K.StartsWith(TEXT("cylinder_"))||K.StartsWith(TEXT("plunger_")))Sep={Side*40,0,17};
            if(K.StartsWith(TEXT("upperarm_")))Sep={Side*39,0,66};
            if(K.StartsWith(TEXT("shoulder_cap_")))Sep={Side*63,-5,100};
            if(K.StartsWith(TEXT("lowerarm_")))Sep={Side*53,0,53};
            if(K.StartsWith(TEXT("hand_")))Sep={Side*65,0,38};
            if(P>=0)Rig->BoneSpaceTransforms[I].AddToTranslation(World[P].GetRotation().UnrotateVector((Sep-Prior)*T));
            Push.Add(Sep);
        }
    }
    if(bCompare && !bPlate && Frame%28==22)
    {
        FString Data=TEXT("key,x,y,z,qx,qy,qz,qw\n");
        for(int i=0;i<World.Num();++i)
        {
            FVector P=World[i].GetTranslation();
            FQuat Q=(World[i].GetRotation()*Bind[i].GetRotation().Inverse()).GetNormalized();
            Data+=FString::Printf(TEXT("%s,%.7f,%.7f,%.7f,%.8f,%.8f,%.8f,%.8f\n"),*Ref.GetBoneName(i).ToString(),P.X,P.Y,P.Z,Q.X,Q.Y,Q.Z,Q.W);
        }
        FFileHelper::SaveStringToFile(Data,*(FramePath/FString::Printf(TEXT("joint_%d.csv"),Frame/28)),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }
    Rig->MarkRefreshTransformDirty();
}
void ABellPilot::Tick(float Dt)
{
    Super::Tick(Dt);
    ++Await;
    if(!bReady){if(bReview && Await>120)FPlatformMisc::RequestExit(false);return;}
    if(!bLoaded)
    {
        if(Await==1)WaitStart=FPlatformTime::Seconds();
        if(Await==1 || Await%60==0) InspectState();
        if(!bReview)
        {
            if(auto* PC=Cast<APlayerController>(Controller); PC && PC->WasInputKeyJustPressed(EKeys::Escape))FPlatformMisc::RequestExit(false);
        }
        if(!bLoaded && FPlatformTime::Seconds()-WaitStart>480){UE_LOG(LogTemp,Error,TEXT("BK06_RENDER_TIMEOUT"));FPlatformMisc::RequestExit(false);}
        return;
    }
    if(bReview)Dt=1.f/30;
    ++Frame;
    ClockS+=Dt;
    RunDistance+=FVector::Dist2D(GetActorLocation(),LastAt);
    TopSpeed=FMath::Max(TopSpeed,(float)GetVelocity().Size2D());
    LastAt=GetActorLocation();
    Control(Dt);
    if(bPlate) PlateView();
    UpdateFoundry(Dt);
    Pose(Dt);
    Effects(Dt);
    Gas(Dt);
    if(Shot==TEXT("Foundry")){ReviewFoundry();return;}
    if(bPlate)RollCheck();
    else if(bKeys)PilotCheck();
    else if(bReview){SetShot(Dt);Review(Dt);}
}
