// The gun test. It stands in the city streets, by a hall with municipal cicadas, and the targets are the cicadas that already
// fly there. Included by Borough.cpp. NinthBell.cpp keeps the guns' rules: rate of fire, loads, shots in the air, hits.
bool TorridSteamVoice(const ATidePawn* P,int32 Weapon); // SteamPistol.cpp
#include "SteamMove.h"
namespace VeyMetro
{
    // A cicada is 8 cm across, which is a few pixels at the far end of a hall. They fly larger while they are targets.
    static double TargetScale()
    {
        static const double Scale=[]{float S=5;FParse::Value(FCommandLine::Get(),TEXT("CicadaScale="),S);return double(FMath::Clamp(S,1.f,8.f));}();
        return Scale;
    }
    constexpr double CicadaMass=.06; // kg, of brass and spring
    static const Z CicadaHeart(0.,0.,93.993);
    static FBrick* Roost(FRun& R)
    {
        FBrick* Best=nullptr;double Near=24.;
        for(auto& Pair:R.Blocks)
        {
            auto& B=Pair.Value;
            if(!B.Storm || !B.Storm->Ready)continue;
            if(const double Away=(B.Site+V(B.Storm->Centre)*.01-R.Here).Size();Away<Near){Near=Away;Best=&B;}
        }
        return Best;
    }
    // Out in the street before the hall's mouth, looking at the roost. The flock flies 13.5 m out along the hall and back. From 16 m it turns
    // 2.5 m before the player and stays in front; from 11.6 m it passed overhead and spent two seconds behind them.
    static bool StandBefore(FRun& R,int Stop)
    {
        R.Ride(Stop);
        const auto* B=R.Blocks.Find(FIntPoint(Stops[Stop].I,Stops[Stop].J));
        if(!B || !B->Storm || !B->Storm->Ready || B->VaultHalf<=0.)return false;
        const V Nest=B->Site+V(B->Storm->Centre)*.01;
        const double Top=B->Storm->Centre.Z*.01,Mouth=B->VaultHalf;const V Middle=B->VaultMid; // Stream below can move the block
        const V Out=Dot(Nest-B->VaultMid,B->VaultAxis)<0?-B->VaultAxis:B->VaultAxis;
        for(double Range=Mouth+10.5;Range>2.;Range-=.75)for(double Side:{0.,1.2,-1.2})
        {
            const V Spot=Middle+Out*Range+Left(Out)*Side;
            if(!R.Allowed(Spot,false) || (Spot-Nest).Size()>16.2)continue;
            R.Here=Spot;R.Stream(true);
            R.Ground=Height(Spot)+(R.OnWalk(Spot)?.14:0.);
            const double Up=Top-R.Ground-1.64;
            R.Look=Z(Nest-Spot,Up*.75).Rotation();
            return Roost(R)!=nullptr;
        }
        return false;
    }
    static Z EyeOf(const FRun& R){return Anchor+Z(R.Here-R.Shift,1.64+R.Ground)*100.;}
}

bool ATidePawn::StartGuns()
{
    using namespace VeyMetro;
    if(Bell.Active || !Shapes.Contains(TEXT("Warden0")))return false;
    const bool FromTitle=State==EPage::Title,Came=!Region.IsValid();
    if(Came)EnterRegion();
    if(!Region)return false;
    auto& R=*Region;
    if(R.Floor>=0 || R.Cab){if(Came)LeaveRegion();return false;}
    const V Corner=R.Here;const FRotator Faced=R.Look;
    if(Came || !Roost(R))
    {
        // The nearest of the four halls that keep cicadas, then the others.
        TArray<int> Halls={0,6,10,11};
        Halls.Sort([&](int A,int B){return (Survey(Stops[A].I,Stops[A].J)-Corner).SizeSquared()<(Survey(Stops[B].I,Stops[B].J)-Corner).SizeSquared();});
        bool Found=false;
        for(int Stop:Halls)if((Found=StandBefore(R,Stop)))break;
        if(!Found)
        {
            UE_LOG(LogTemp,Error,TEXT("TORRID GUN TEST found no hall with cicadas"));
            if(Came)LeaveRegion();
            else{R.Here=Corner;R.Look=Faced;R.Stream(true);}
            return false;
        }
    }
    const FVector Home=Position;const FRotator Facing=View;
    Bell=FBellRun();
    Bell.Active=Bell.Street=Bell.Practice=true;
    Bell.FromTitle=FromTitle;Bell.Came=Came;Bell.Next=0;Bell.Swap=float(SteamMove::Rise(0));
    Bell.Baker=BakerVoice::FVoice(uint32(Clock*977)+1);
    Bell.Home=Home;Bell.Facing=Facing;Bell.Corner=Corner;Bell.Outlook=Faced;Bell.Origin=R.Shift;
    R.Watch=R.MapOpen=R.HoldLift=R.Deliberate=false;
    Focus=INDEX_NONE;Tip=0;Quiet=0;
    Page(EPage::Walk);
    if(!TorridSteamVoice(this,0))BellSound(TEXT("LacquerDraw"));
    Bell.Hint=TEXT("Shoot the cicadas. The flock leaves its roost every few seconds.");
    Bell.HintTime=5;
    StreetGuns(0);
    const FBrick* Nested=Roost(R);
    UE_LOG(LogTemp,Display,TEXT("TORRID GUN TEST at %.1f %.1f, cicadas at %.1f times their size, roost %.1f m away"),R.Here.X,R.Here.Y,TargetScale(),
        Nested?(Nested->Site+V(Nested->Storm->Centre)*.01-R.Here).Size():-1.);
    return true;
}

void ATidePawn::StopGuns()
{
    using namespace VeyMetro;
    const FBellRun Was=Bell;
    Bell.Active=false;
    BellRender(Position,View);
    Position=Was.Home;View=Was.Facing;
    Momentum=FVector2D::ZeroVector;
    if(Region)
    {
        auto& R=*Region;
        for(auto& Pair:R.Blocks)if(auto& Rig=Pair.Value.Storm)
        {
            Rig->Grow=1.;
            for(auto& M:Rig->Flock)M.Down=false;
            if(Rig->Ready)Rig->Rest();
        }
        if(Was.Came)LeaveRegion();
        else if(!R.Here.Equals(Was.Corner,30.))
        {
            R.Here=Was.Corner;R.Look=Was.Outlook;R.Stream(true);
            R.Ground=Height(R.Here)+(R.OnWalk(R.Here)?.14:0.);
        }
    }
    Page(Was.FromTitle?EPage::Title:EPage::Walk);
}

// One step of the street round the guns: the city's own movement, the fallen cicadas, and where the flying ones are now.
// Returns the flock's time since it left the roost, or -1.
double ATidePawn::StreetGuns(float Dt,const FRotator* Sight)
{
    using namespace VeyMetro;
    if(!Region)return -1.;
    auto& R=*Region;auto& B=Bell;
    if(Sight)R.Look=*Sight;
    // The streamed blocks are rebased together now and then. Carry everything in the air with them.
    if(!R.Shift.Equals(B.Origin,.01))
    {
        const Z Move(Z(B.Origin-R.Shift,0.)*100.);
        const SteamShot::V Metres{Move.X*.01,Move.Y*.01,0};
        for(auto& S:B.Shots){S.At=S.At+Metres;S.Stop=S.Stop+Metres;}
        for(auto& C:B.Cicadas){C.At+=Move;C.Was+=Move;}
        B.Impact+=Move;B.Burst+=Move;B.Origin=R.Shift;
    }
    FBrick* Block=Roost(R);
    for(auto& Pair:R.Blocks)if(Pair.Value.Storm)Pair.Value.Storm->Grow=&Pair.Value==Block?TargetScale():1.;
    if(!Block)
    {
        R.TickStorm(Dt);
        for(auto& C:B.Cicadas)C.Up=false;
        Position=EyeOf(R);View=R.Look;B.Walked=R.Walk;
        return -1.;
    }
    auto& Rig=*Block->Storm;
    const FTransform Town=Block->Mesh->GetComponentTransform();
    static_assert(int(UE_ARRAY_COUNT(FBellRun::Cicadas))==FStormRig::Count);
    // Those that were hit since the last step leave the flock where they are.
    for(int N=0;N<FStormRig::Count;++N)
    {
        auto& M=Rig.Flock[N];auto& C=B.Cicadas[N];
        if(C.Fell && !M.Down)
        {
            const FTransform Shell=M.Body->GetComponentTransform();
            M.Down=true;M.Still=M.Landed=false;
            M.LieAt=Town.InverseTransformPosition(Shell.TransformPosition(CicadaHeart));
            M.LieTurn=Town.InverseTransformRotation(Shell.GetRotation());
            M.LieSize=Shell.GetScale3D().X;
            M.LieHigh=M.LieSize*94.;
            M.Speed=C.Go+C.Push;
            M.Spin=C.Spin;
        }
        C.Fell=false;
        if(!M.Down || M.Still)continue;
        // Free fall with drag (12 m/s at the most), a dull bounce, then it lies on its back or its face.
        // It tumbles as a ball of half its length, then settles down onto its claws or its back.
        const double Low=M.LieSize*(Town.TransformRotation(M.LieTurn).GetAxisX().Z<0?Rig.Spine:Rig.Hang);
        if(M.Landed)M.LieHigh=FMath::FInterpConstantTo(M.LieHigh,Low,double(Dt),M.LieSize*250.);
        if(M.Landed)
        {
            auto* Fly=Rig.Clips[FStormRig::Fly].Get();
            M.Act(Fly,FMath::FInterpConstantTo(M.Clip==Fly?double(M.Bug->GetPosition()):0.,Rig.Limp,double(Dt),1.6));
        }
        const double Half=M.LieHigh;
        Z At=Town.TransformPosition(M.LieAt);
        const Z Pull=Z(0,0,-981.)-M.Speed*(M.Speed.Size()*981./FMath::Square(1200.));
        M.Speed+=Pull*Dt;
        Z To=At+M.Speed*Dt;
        const Z Way=M.Speed.GetSafeNormal();
        FVector Spot,Face;
        const V Below=R.Shift+V(To-Anchor)*.01;
        const double Floor=Anchor.Z+100.*(Height(Below)+(R.OnWalk(Below)?.14:0.));
        bool Touch=Dt>0 && ShotWall(At,To+Way*Half,Spot,Face);
        if(Touch)To=Spot+Face*Half;
        else if(To.Z<Floor+Half){Touch=true;Face=Z::UpVector;To.Z=Floor+Half;}
        if(Touch)
        {
            const double Into=FVector::DotProduct(M.Speed,Face);
            if(Into<0)M.Speed=(M.Speed-Face*Into)*.66-Face*Into*.27;
            M.Spin*=.5;
            if(!M.Landed && Into<-90.)BellSound(TEXT("Shard"),&To);
            if(Face.Z>.6){M.Landed=true;if(M.Speed.Size()<34. && FMath::IsNearlyEqual(M.LieHigh,Low,.01) && FMath::IsNearlyEqual(double(M.Bug->GetPosition()),Rig.Limp,.001))M.Still=true;}
        }
        FQuat Turn=Town.TransformRotation(M.LieTurn);
        if(const double Rate=M.Spin.Size();Rate>1.e-3)Turn=FQuat(M.Spin/Rate,Rate*Dt)*Turn;
        if(M.Landed)
        {
            // Local X runs through the back, so it ends up or down, whichever is nearer.
            const Z Up=Turn.GetAxisX().Z<0?-Z::UpVector:Z::UpVector;
            const FQuat Flat=FRotationMatrix::MakeFromXZ(Up,Turn.GetAxisZ()+Turn.GetAxisX()*.001).ToQuat();
            Turn=M.Still?Flat:FQuat::Slerp(Turn,Flat,FMath::Min(1.,Dt*11.));
        }
        M.LieAt=Town.InverseTransformPosition(To);
        M.LieTurn=Town.InverseTransformRotation(Turn.GetNormalized());
    }
    // No minute's wait between flights here, and no waiting for a flock that is already on the ground.
    if(Rig.Elapsed<0.)Rig.Delay=FMath::Min(Rig.Delay,2.5);
    else if(Rig.Elapsed>4. && Rig.Elapsed<9.)
    {
        bool Any=false;
        for(const auto& M:Rig.Flock)Any|=M.Shown && !M.Down;
        if(!Any)Rig.Elapsed=9.;
    }
    R.TickStorm(Dt);
    R.UpdateServices(Dt);
    R.ParkedCoach();
    R.TickCopper(Dt);
    R.TickBells(Dt);
    if(B.Sortie!=Rig.Cycle || B.Site!=Rig.Site)
    {
        B.Sortie=Rig.Cycle;B.Site=Rig.Site;
        for(int N=0;N<FStormRig::Count;++N){B.Cicadas[N]=FBellMark();B.Cicadas[N].Health=N<2?50:25;} // a leader falls to one ball or two capsules
    }
    for(int N=0;N<FStormRig::Count;++N)
    {
        const auto& M=Rig.Flock[N];auto& C=B.Cicadas[N];
        const bool Up=M.Shown && !M.Down && C.Health>0;
        const FTransform Shell=M.Body->GetComponentTransform();
        const FVector At=Shell.TransformPosition(CicadaHeart);
        C.Was=C.Up && Up?C.At:At;
        C.At=At;C.Up=Up;C.Rests=Rig.Elapsed<0.;
        if(Dt>0)C.Go=(C.At-C.Was)*(1./Dt);
        // Shell and wing roots. The thin wing tips do not stop a shot.
        C.Radius=Shell.GetScale3D().X*144.+1.5;
    }
    Position=EyeOf(R);View=R.Look;B.Walked=R.Walk;
    return Rig.Elapsed;
}

#if !UE_BUILD_SHIPPING
// -LacquerShots -StrideShots: walk toward the roost, then run, to see the gun sway with the steps. Once the flock is back, two shots at the
// bare side of the copper globe and one at the leader that rests on the near side. Moves the player, aims, and says when to fire.
bool ATidePawn::StrideGuns(int Step,FRotator& Sight)
{
    using namespace VeyMetro;
    if(!Region)return false;
    auto& R=*Region;
    FBrick* Block=Roost(R);
    if(!Block)return false;
    const auto& Rig=*Block->Storm;
    const FTransform Town=Block->Mesh->GetComponentTransform();
    const FVector Globe=Town.TransformPosition(Rig.Centre);
    const V Nest=Block->Site+V(Rig.Centre)*.01;
    static V Onward(1.,0.);
    if(!Step)Onward=(Nest-R.Here).GetSafeNormal();
    const double Pace=(Nest-R.Here).Size()<4.8?0.:Step>=30&&Step<210?1.5:Step>=240&&Step<312?5.96:0.;
    R.CamMove=FMath::Vector2DInterpTo(R.CamMove,Onward*Pace,1.f/60,13.f);
    R.Step(R.CamMove/60.);
    const FVector Stand=EyeOf(R),Gap=Globe-Stand;
    const int Close=FVector::DistSquared(Bell.Cicadas[0].At,Stand)<FVector::DistSquared(Bell.Cicadas[1].At,Stand)?0:1;
    if(Step<330)Sight=FRotator(2.,Z(Onward,0.).Rotation().Yaw,0.);
    else if(Step<410)Sight=(Gap+Z(-Gap.Y,Gap.X,0.).GetSafeNormal()*34.+Z(0.,0.,Close?-12.:12.)).Rotation();
    else Sight=(Bell.Cicadas[Close].At-Stand).Rotation();
    static int Counted=0;
    if(!Step)Counted=Bell.Serial;
    else if(Bell.Serial!=Counted)
    {
        const auto& S=Bell.Shots[Counted%UE_ARRAY_COUNT(Bell.Shots)];Counted=Bell.Serial;
        UE_LOG(LogTemp,Display,TEXT("TORRID STRIDE step %d shot %d meets a wall %d, %.1f cm from the middle of the roost"),Step,Counted,int(S.End<1e8),
            (FVector(S.Stop.X,S.Stop.Y,S.Stop.Z)*100.-Globe).Size());
    }
    for(int N=0;N<2;++N)
    {
        const auto& M=Rig.Flock[N];
        if(!M.Down || Step%5)continue;
        const FVector Fallen=Town.TransformPosition(M.LieAt)-Globe;
        UE_LOG(LogTemp,Display,TEXT("TORRID STRIDE step %d leader %d down, %.1f cm out and %.1f cm up from the middle of the roost"),Step,N,Fallen.Size2D(),Fallen.Z);
    }
    return Step==385 || Step==400 || Step==450;
}

// -LacquerShots -DownShots: time stands still while the camera goes round every cicada on the ground, 30 frames each, and the log
// says how far its lowest point is from the floor. False when all have been seen.
bool ATidePawn::ShowFallen(int Look_)
{
    using namespace VeyMetro;
    if(!Region)return false;
    auto& R=*Region;
    FBrick* Block=Roost(R);
    TArray<int> Lying;
    if(Block)for(int N=0;N<FStormRig::Count;++N)if(Block->Storm->Flock[N].Down)Lying.Add(N);
    if(!Lying.IsValidIndex(Look_/30)){R.ReviewFov=0;return false;}
    const int N=Lying[Look_/30];
    const auto& M=Block->Storm->Flock[N];
    const Z At=M.Body->GetComponentTransform().TransformPosition(CicadaHeart);
    const V Here=R.Shift+V(At-Anchor)*.01;
    const double Floor=Anchor.Z+100.*(Height(Here)+(R.OnWalk(Here)?.14:0.));
    if(!Look_)for(int K=0;K<FStormRig::Acts;++K)for(int I=0;I<(K==FStormRig::Fly?20:2);++I)
    {
        // How far each pose reaches below and above the middle of the body, in the units of FStormRig::Stand.
        auto& Probe=Block->Storm->Flock[N];
        auto* Was=Probe.Clip;const double At0=Probe.Bug->GetPosition();
        Probe.Act(Block->Storm->Clips[K].Get(),I*.05);
        Probe.Bug->TickAnimation(0.f,false);Probe.Bug->RefreshBoneTransforms();
        TArray<FVector3f> Points;TArray<FMatrix44f> Bones;
        Probe.Bug->CacheRefToLocalMatrices(Bones);
        USkinnedMeshComponent::ComputeSkinnedPositions(Probe.Bug,Points,Bones,Probe.Bug->GetSkeletalMeshRenderData()->LODRenderData[1],*Probe.Bug->GetSkinWeightBuffer(1));
        double Under=0.,Over=0.,Slim=0.,Legs=0.;
        for(const auto& P:Points)
        {
            const Z L=Probe.Bug->GetRelativeTransform().TransformPosition(Z(P));
            Under=FMath::Min(Under,L.X);Over=FMath::Max(Over,L.X);
            if(FMath::Abs(L.Y)<28.)Slim=FMath::Max(Slim,L.X);
            if(FMath::Abs(L.Y)<60.)Legs=FMath::Min(Legs,L.X);
        }
        UE_LOG(LogTemp,Display,TEXT("TORRID FALLEN pose %d at %.2f under %.1f (near the body %.1f) over %.1f (near the body %.1f)"),K,I*.05,-Under,-Legs,Over,Slim);
        Probe.Act(Was,At0);Probe.Bug->TickAnimation(0.f,false);Probe.Bug->RefreshBoneTransforms();
    }
    if(Look_%30==20)
    {
        const auto& Level=M.Bug->GetSkeletalMeshRenderData()->LODRenderData[1];
        TArray<FVector3f> Points;TArray<FMatrix44f> Bones;
        M.Bug->CacheRefToLocalMatrices(Bones);
        USkinnedMeshComponent::ComputeSkinnedPositions(M.Bug,Points,Bones,Level,*M.Bug->GetSkinWeightBuffer(1));
        const FTransform To=M.Bug->GetComponentTransform();
        double Low=1.e9,Out=0.;
        for(const auto& P:Points)
        {
            const Z W=To.TransformPosition(Z(P));
            const double Gap=W.Z-Floor;
            Low=FMath::Min(Low,Gap);Out=FMath::Max(Out,(W-At).Size());
        }
        UE_LOG(LogTemp,Display,TEXT("TORRID FALLEN %d %s still=%d heart %.2f lowest %.2f cm size %.4f reach %.1f points %d"),N,
            M.Body->GetComponentQuat().GetAxisX().Z<0?TEXT("on its back"):TEXT("on its claws"),M.Still,At.Z-Floor,Low,M.LieSize,Out,Points.Num());
    }
    const Z Off=Z(FMath::Cos(N*1.3),FMath::Sin(N*1.3),.16)*78.;
    R.ReviewEye=At+Off;R.ReviewAim=(-Off).Rotation()+FRotator(-6.,11.,0.);R.ReviewFov=45.f;
    return true;
}
#endif
