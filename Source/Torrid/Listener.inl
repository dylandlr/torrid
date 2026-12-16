// Six-shoe pressure courier. The shaft travels 28 cm per revolution
// before scaling, the same distance baked out of the Blender root.
TWeakObjectPtr<USkeletalMeshComponent> Listener;
double Transfer=0.;
int32 CourierFrame=0;
static constexpr double CourierScale=.245;
static constexpr double Stroke=7.*28.*CourierScale;
void MountListener()
{
    auto* Model=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Listener/SK_Listener.SK_Listener"));
    auto* Cycle=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Workshop/Listener/A_Listener.A_Listener"));
    if(!Model||!Cycle||Model->GetSkeleton()!=Cycle->GetSkeleton())return;
    const auto& Ref=Model->GetRefSkeleton();
    if(Ref.GetNum()!=19 || !FMath::IsNearlyEqual(Cycle->GetPlayLength(),1.f,.001f))return;
    auto At=[&](const TCHAR* Key)
    {
        int32 I=Ref.FindBoneIndex(FName(Key));
        FTransform Bind=FTransform::Identity;
        for(;I!=INDEX_NONE;I=Ref.GetParentIndex(I))Bind=Bind*Ref.GetRefBonePose()[I];
        return Bind.GetLocation();
    };
    const Z Nose=At(TEXT("Shoe_Fore_L"))-At(TEXT("Shoe_Hind_L"));
    if(Nose.Size2D()<100.||Nose.Size2D()>160.)
    {
        UE_LOG(LogTemp,Error,TEXT("LISTENER scale %s"),*Nose.ToString());
        return;
    }
    auto* Unit=NewObject<USkeletalMeshComponent>(Pawn);
    Unit->SetupAttachment(Suite.Mesh);
    Unit->SetSkeletalMesh(Model);
    Unit->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Unit->SetGenerateOverlapEvents(false);
    Unit->SetCanEverAffectNavigation(false);
    Unit->SetCastShadow(true);
    Unit->SetRelativeScale3D(Z(CourierScale));
    Unit->SetRelativeRotation(FRotator(0.,-Nose.Rotation().Yaw,0.));
    Unit->RegisterComponent();
    Unit->PlayAnimation(Cycle,true);
    Unit->SetPlayRate(0.f);
    Unit->PrestreamTextures(15.f,false);
    Listener=Unit;
    Transfer=Claim>=2?Stroke:0.;
    DriveListener(0.);
    UE_LOG(LogTemp,Display,TEXT("LISTENER ready %d %.2f %s"),Ref.GetNum(),Stroke,*Nose.ToString());
}
void DriveListener(double Delta)
{
    if(!Listener.IsValid())return;
    // A stamped claim sends the instrument out. Handing over the phial
    // reverses the escapement. Reuse the same footfalls in reverse order.
    const double Goal=Claim==1?Stroke:0.;
    const double Next=FMath::FInterpConstantTo(Transfer,Goal,Delta,28.*CourierScale*1.36);
    if(Next==Transfer&&Delta>0.)return;
    Transfer=Next;
    Listener->SetRelativeLocation(Z(6.+Transfer,354.,67.+52.63*CourierScale));
    Listener->SetPosition(float(FMath::Frac(Transfer/(28.*CourierScale))),false);
}
bool ReviewListener(int Cut,int Phase)
{
    if(Cut!=5||Phase!=12||CourierFrame>=144||!FParse::Param(FCommandLine::Get(),TEXT("ListenerTest")))return false;
    if(!Listener.IsValid()){UE_LOG(LogTemp,Error,TEXT("LISTENER missing"));FPlatformMisc::RequestExit(false);return true;}
    const Z AimPoint(6.+Transfer,354.,78.);
    ReviewEye=Anchor+Z(98,256,117);
    ReviewAim=(Anchor+AimPoint-ReviewEye).Rotation();
    ReviewFov=43.;
    UE_LOG(LogTemp,Display,TEXT("LISTENER sample %d %.4f %.5f %s"),CourierFrame,Transfer,Listener->GetPosition(),*Listener->GetSocketLocation(TEXT("Shoe_Waist_R")).ToString());
    FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Listener%04d.png"),CourierFrame),true,false);
    ++CourierFrame;
    return true;
}
