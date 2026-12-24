    // GASP in the real game (test branch only). Three command-line modes for the Old Chimes bench, nothing runs
    // without one. -GASPTest spawns the Game Animation Sample's character from the GASPTest content plugin, dresses
    // it with the Oakum visual override and walks it to the ground point the bench camera looks at, so motion
    // matching is filmed and timed inside Torrid's own -game run. -GASPBaseline stands the current procedural
    // Oakum Rigger at the same point for a like-for-like frame: the plain bench never grounds the Rigger, so
    // earlier bench numbers had no Oakum body in frame. -GASPFace=<stop> turns the camera onto the figure's face
    // for one screenshot during that stop's hold. -GASPPawn= and -GASPVisual= override the two class paths.
    const bool GaspTest=FParse::Param(FCommandLine::Get(),TEXT("GASPTest"));
    const bool GaspBaseline=FParse::Param(FCommandLine::Get(),TEXT("GASPBaseline"));
    // -GASPNoShots keeps one bench still in sixty, so the frame profile measures the game and not PNG encoding.
    const bool GaspNoShots=FParse::Param(FCommandLine::Get(),TEXT("GASPNoShots"));
    int GaspShotFrame=-1;
    bool GaspSkipShot(int Frame) const { return Frame==GaspShotFrame||(GaspNoShots&&Frame%60!=0); }
    TWeakObjectPtr<ACharacter> GaspPawn;
    TWeakObjectPtr<AStaticMeshActor> GaspTile;  // a hidden 4 m collision tile that follows the figure at height-field level
    int GaspFrames=0,GaspFaceStop=-1,GaspLastIndex=-1;
    bool GaspBound=false,GaspMarked=false,GaspShot=false,GaspSpawnTried=false;
    Z GaspMark=Z::ZeroVector;
    // 2.3 m ahead and 0.7 m to the camera's right: inside the frame, beside the vendor the stop looks at rather than behind them.
    static constexpr double GaspAhead=230.,GaspSide=70.,GaspHalfHeight=96.;
    // The ground under the point a few metres in front of the camera, or eye height below it when nothing is hit.
    // The streets have no collision floor for a capsule, so ground comes from the region's height field, exactly as
    // ATidePawn::RiggerFloorZ grounds the player and BoroughWalkers place the walkers: World = Anchor + (Q - Shift, H) * 100.
    double GaspGroundZ(const Z& World) const
    {
        const V Q=Shift+V(World-Anchor)*.01;
        return Anchor.Z+100.*(Height(Q)+(OnWalk(Q)?.14:0.));
    }
    void GaspPlaceTile(const Z& Foot)
    {
        if(!GaspTile.IsValid())
        {
            FActorSpawnParameters S;S.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
            auto* T=Pawn->GetWorld()->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Foot,FRotator::ZeroRotator,S);
            if(!T){UE_LOG(LogTemp,Error,TEXT("GASP tile spawn failed"));return;}
            auto* M=T->GetStaticMeshComponent();
            M->SetMobility(EComponentMobility::Movable);
            M->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
            M->SetCollisionProfileName(TEXT("BlockAll"));
            T->SetActorScale3D(Z(4.,4.,.1));        // 400 x 400 x 10 cm
            T->SetActorHiddenInGame(true);
            GaspTile=T;
        }
        GaspTile->SetActorLocation(Foot-Z(0,0,5.));  // top face at the feet
    }
    Z GaspViewPoint() const
    {
        Z P=ReviewEye+ReviewAim.Vector()*GaspAhead+FRotationMatrix(ReviewAim).GetUnitAxis(EAxis::Y)*GaspSide;
        P.Z=GaspGroundZ(P);
        return P;
    }
    USkeletalMeshComponent* GaspBaseMesh() const
    {
        auto* C=GaspPawn.Get();if(!C)return nullptr;
        TInlineComponentArray<UChildActorComponent*> Children(C);
        AActor* Child=Children.Num()?Children[0]->GetChildActor():nullptr;
        if(!Child)return nullptr;
        TInlineComponentArray<USkeletalMeshComponent*> Meshes(Child);
        for(auto* M:Meshes)if(M->GetName().StartsWith(TEXT("Manny")))return M;
        return Meshes.Num()?Meshes[0]:nullptr;
    }
    void GaspSpawn()
    {
        GaspSpawnTried=true;
        FString PawnPath=TEXT("/GASPTest/Blueprints/SandboxCharacter_CMC.SandboxCharacter_CMC_C");
        FString VisualPath=TEXT("/GASPTest/Oakum/BP_Oakum.BP_Oakum_C");
        FParse::Value(FCommandLine::Get(),TEXT("GASPPawn="),PawnPath);
        FParse::Value(FCommandLine::Get(),TEXT("GASPVisual="),VisualPath);
        UClass* PawnClass=LoadClass<ACharacter>(nullptr,*PawnPath);
        UClass* Visual=VisualPath==TEXT("none")?nullptr:LoadClass<AActor>(nullptr,*VisualPath);
        if(!PawnClass){UE_LOG(LogTemp,Error,TEXT("GASP pawn class missing %s"),*PawnPath);return;}
        if(!Visual&&VisualPath!=TEXT("none"))UE_LOG(LogTemp,Error,TEXT("GASP visual class missing %s, running the sample's own figure"),*VisualPath);
        const Z At=GaspViewPoint();
        FActorSpawnParameters S;S.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        auto* C=Pawn->GetWorld()->SpawnActor<ACharacter>(PawnClass,At+Z(0,0,GaspHalfHeight),FRotator(0,ReviewAim.Yaw+180.,0),S);
        if(!C){UE_LOG(LogTemp,Error,TEXT("GASP spawn failed"));return;}
        // No capsule floor on the streets, and the sample's AnimBP reads OnGround/InAir from the movement component, so
        // the character must really walk: a hidden collision tile rides under it at height-field level (GaspPlaceTile),
        // ordinary MOVE_Walking with gravity stays, and the motion-matching chooser sees the same state as in the sample.
        GaspPlaceTile(At);
        // The sample leaves an unpossessed character in MOVE_None; it must walk from the first frame.
        if(auto* Move=C->GetCharacterMovement()){Move->bRunPhysicsWithNoController=true;Move->SetMovementMode(MOVE_Walking);}
        if(Visual)
        {
            TInlineComponentArray<UChildActorComponent*> Children(C);
            if(Children.Num())Children[0]->SetChildActorClass(Visual);
            else UE_LOG(LogTemp,Error,TEXT("GASP pawn has no child actor slot for the visual override"));
        }
        GaspPawn=C;GaspMark=At;GaspMarked=true;
        UE_LOG(LogTemp,Display,TEXT("GASP spawned %s visual %s at %s"),*PawnPath,*VisualPath,*At.ToString());
    }
    // Garment layers follow the live base a few frames after the child actor swap; the pawn's own mesh is hidden.
    void GaspBind()
    {
        auto* C=GaspPawn.Get();if(!C)return;
        auto* Base=GaspBaseMesh();if(!Base)return;
        AActor* Child=Base->GetOwner();
        TInlineComponentArray<USkeletalMeshComponent*> Meshes(Child);
        Base->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        int Parts=0;
        for(auto* M:Meshes)if(M!=Base){M->SetLeaderPoseComponent(Base,true);M->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;Parts++;}
        if(auto* Own=C->GetMesh()){Own->SetVisibility(false,false);Own->SetHiddenInGame(true,false);Own->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;}
        GaspBound=true;
        UE_LOG(LogTemp,Display,TEXT("GASP bound %d garment layers to %s (%s)"),Parts,*Base->GetName(),Base->GetSkeletalMeshAsset()?*Base->GetSkeletalMeshAsset()->GetName():TEXT("no mesh"));
    }
    // Walks toward the view point; when the camera settles at a stop and the figure is still far (blocked by a counter,
    // or the stop was a long way off), it is set down at the point so every stop films the figure.
    void GaspDrive(int Index,double Hold)
    {
        auto* C=GaspPawn.Get();if(!C)return;
        const Z Target=GaspViewPoint();
        Z To=Target-C->GetActorLocation();To.Z=0;
        const double D=To.Size();
        const bool Settled=Index!=GaspLastIndex&&Hold>=0.;
        if(Settled)GaspLastIndex=Index;
        auto* Move=C->GetCharacterMovement();
        if(Settled)UE_LOG(LogTemp,Display,TEXT("GASP settle stop %d figure %s target %s dist %.0f speed %.0f mode %d"),Index,*C->GetActorLocation().ToString(),*Target.ToString(),D,C->GetVelocity().Size2D(),Move?int(Move->MovementMode.GetValue()):-1);
        // A stop further than a sprint can cover in the travel is a hop; everything nearer is walked.
        if(D>2500.)
        {
            UE_LOG(LogTemp,Display,TEXT("GASP hop to %s"),*Target.ToString());
            GaspPlaceTile(Target);
            C->SetActorLocationAndRotation(Target+Z(0,0,GaspHalfHeight+2.),FRotator(0,ReviewAim.Yaw+180.,0),false,nullptr,ETeleportType::TeleportPhysics);
            if(Move){Move->StopMovementImmediately();Move->SetMovementMode(MOVE_Walking);}
            return;
        }
        // Walking only: the sample sets None when unpossessed, and a tile step can leave the capsule falling.
        if(Move&&Move->MovementMode!=MOVE_Walking){Move->SetMovementMode(MOVE_Walking);Move->Velocity.Z=0.;}
        if(D>60.)C->AddMovementInput(To/D,FMath::Clamp(D/400.,.25,1.));
        // The tile keeps up with the feet, so the floor sweep always finds ground where the height field says it is.
        Z At=C->GetActorLocation();At.Z=GaspGroundZ(At);
        GaspPlaceTile(At);
        // Lost the floor anyway (a step the tile could not follow in one frame): set the figure back on it.
        if(C->GetActorLocation().Z<At.Z+GaspHalfHeight-60.)
        {
            C->SetActorLocation(At+Z(0,0,GaspHalfHeight+2.),false,nullptr,ETeleportType::TeleportPhysics);
            if(Move){Move->Velocity.Z=0.;Move->SetMovementMode(MOVE_Walking);}
        }
        GaspClipLog(C);
    }
    // The procedural Rigger: its origin walks toward the view point, so FPlayerJoints strides from the displacement.
    void GaspStand(double Dt)
    {
        const Z Target=GaspViewPoint();
        if(!GaspMarked){GaspMark=Target;GaspMarked=true;}
        Z To=Target-GaspMark;To.Z=0;
        const double D=To.Size();
        if(D>2500.)GaspMark=Target;
        else if(D>1.)GaspMark+=To/D*FMath::Min(D,Dt*260.);
        GaspMark.Z=Target.Z;
        GaspYaw=D>60.?To.Rotation().Yaw:ReviewAim.Yaw+180.;
    }
    double GaspYaw=0.;
    // Called from the camera every frame while the review camera holds, after the plain path has cleared the flag.
    void GaspPlaceRigger()
    {
        if(!GaspBaseline||!GaspMarked)return;
        Pawn->RiggerGrounded=true;Pawn->RiggerView=2;
        Pawn->RiggerOrigin=GaspMark;Pawn->RiggerYaw=GaspYaw;
    }
    // Proof of what motion matching chose: the sample's AnimBP keeps no plain variables, so this walks the reflected
    // state of its MotionMatching node (blend-stack players, their sequence or blend space, the database) and logs
    // every animation asset and pose-search database it finds, once a second, with the pawn's speed and movement mode.
    static void GaspCollect(const UStruct* Type,const void* Data,const FString& Path,int Depth,TArray<FString>& Out)
    {
        if(!Type||!Data||Depth>6||Out.Num()>=8)return;
        auto Note=[&](const FString& Name,UObject* V){if(V&&(V->IsA<UAnimationAsset>()||V->GetClass()->GetName().Contains(TEXT("PoseSearchDatabase"))))Out.Add(Name+TEXT("=")+V->GetName());};
        for(TFieldIterator<FProperty> It(Type);It;++It)
        {
            const FProperty* P=*It;const FString Name=Path+TEXT(".")+P->GetName();
            if(auto* O=CastField<FObjectPropertyBase>(P))Note(Name,O->GetObjectPropertyValue_InContainer(Data));
            else if(auto* S=CastField<FStructProperty>(P))GaspCollect(S->Struct,S->ContainerPtrToValuePtr<void>(Data),Name,Depth+1,Out);
            else if(auto* A=CastField<FArrayProperty>(P))
            {
                FScriptArrayHelper H(A,A->ContainerPtrToValuePtr<void>(Data));
                for(int i=0;i<FMath::Min(H.Num(),2);i++)
                {
                    const FString Item=Name+FString::Printf(TEXT("[%d]"),i);
                    if(auto* IS=CastField<FStructProperty>(A->Inner))GaspCollect(IS->Struct,H.GetRawPtr(i),Item,Depth+1,Out);
                    else if(auto* IO=CastField<FObjectPropertyBase>(A->Inner))Note(Item,IO->GetObjectPropertyValue(H.GetRawPtr(i)));
                }
            }
        }
    }
    void GaspClipLog(ACharacter* C)
    {
        if(GaspFrames%12!=0)return;
        auto* Mesh=C->GetMesh();UAnimInstance* Anim=Mesh?Mesh->GetAnimInstance():nullptr;
        if(!Anim)return;
        TArray<FString> Found;
        if(auto* Node=CastField<FStructProperty>(Anim->GetClass()->FindPropertyByName(TEXT("AnimGraphNode_MotionMatching"))))
            GaspCollect(Node->Struct,Node->ContainerPtrToValuePtr<void>(Anim),TEXT("MM"),0,Found);
        auto* Move=C->GetCharacterMovement();
        UE_LOG(LogTemp,Display,TEXT("GASP clip frame %d speed %.0f mode %d %s"),GaspFrames,C->GetVelocity().Size2D(),Move?int(Move->MovementMode.GetValue()):-1,Found.Num()?*FString::Join(Found,TEXT(" ")):TEXT("(no asset found in the node state)"));
    }
    void GaspFace(int Index,double Hold)
    {
        if(Index!=GaspFaceStop||Hold<6.||Hold>9.5)return;
        Z Head;double Yaw;
        if(GaspTest)
        {
            auto* Base=GaspBaseMesh();if(!Base||!GaspPawn.IsValid())return;
            Head=Base->DoesSocketExist(TEXT("head"))?Base->GetSocketLocation(TEXT("head")):Base->GetComponentLocation()+Z(0,0,158.);
            Yaw=GaspPawn->GetActorRotation().Yaw;
        }
        else
        {
            TInlineComponentArray<UPoseableMeshComponent*> Leads(Pawn);
            Head=Pawn->RiggerOrigin+Z(0,0,158.);Yaw=Pawn->RiggerYaw;
            for(auto* L:Leads)
            {
                const USkinnedAsset* A=L->GetSkinnedAsset();
                if(A&&A->GetName()==TEXT("SK_Rigger_Legs")&&L->GetBoneIndex(TEXT("head"))!=INDEX_NONE){Head=L->GetBoneLocationByName(TEXT("head"),EBoneSpaces::WorldSpace);break;}
            }
        }
        const Z Face=FRotator(0,Yaw,0).Vector();
        ReviewEye=Head+Face*70.+Z(0,0,2.);ReviewAim=(Head-ReviewEye).Rotation();ReviewFov=28.f;
        if(!GaspShot&&Hold>=7.5&&!FScreenshotRequest::IsScreenshotRequested())
        {
            GaspShot=true;GaspShotFrame=GaspFrames-1;  // the bench frame index this call was made for
            FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("GASPFace_%s_%d.png"),GaspTest?TEXT("GASP"):TEXT("Rigger"),Index),true,false);
            UE_LOG(LogTemp,Display,TEXT("GASP face shot at stop %d head %s"),Index,*Head.ToString());
        }
    }
    // One call per bench frame, once the camera for the frame is known. Hold is seconds since the camera settled, or negative in travel.
    void GaspBench(int Frame,int Index,double Hold,double Dt)
    {
        if(!GaspTest&&!GaspBaseline)return;
        if(Frame==0)FParse::Value(FCommandLine::Get(),TEXT("GASPFace="),GaspFaceStop);
        GaspFrames++;
        if(GaspTest)
        {
            if(!GaspSpawnTried)GaspSpawn();
            if(GaspPawn.IsValid()&&!GaspBound&&GaspFrames>=5)GaspBind();
            GaspDrive(Index,Hold);
        }
        else GaspStand(Dt);
        GaspFace(Index,Hold);
    }
