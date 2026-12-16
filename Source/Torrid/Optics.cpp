#include "Tide.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

namespace VeyEyes
{
    // Pixel landmarks in each of the four registered 1024 x 1536 portraits.
    struct FFit { double Left,Right,Top,Half,Upper,Lower,Radius; FLinearColor Iris; FVector Center; };
    const FFit Fits[]={
        {486.5,540.8,157.8,11.6,3.4,4.,4.55,{.078f,.135f,.136f},{-11,.8,154.4}},
        {487.3,536.6,123.7,11.3,3.1,3.1,4.38,{.134f,.068f,.030f},{-7.6,-.2,167.9}},
        {489.4,545.,132.2,12.3,3.9,4.,4.92,{.173f,.102f,.032f},{-10.2,1.9,153.3}},
        {483.7,540.3,170.5,14.9,6.3,5.45,6.9,{.018f,.542f,.92f},{-15.,.2,231.6}}
    };
    constexpr int32 Across=48,Down=16;
    constexpr int32 Count=(Across+1)*(Down+1);
    struct FTri
    {
        FVector2D Root,S,T;
        FVector P,DS,DT;
        double Det;
    };
    // Trace along the registered projection. A folded UV island can offer
    // several hits, so keep the one nearest the front of the face.
    bool Patch(ATidePawn* Owner,int Id,int Side,TArray<FVector>& Bind)
    {
        const auto& Fit=Fits[Id];
        // Bind to precisely the same section as the triangle indices. The
        // animation solver owns a separate set of caches and may resize it.
        const auto& Section=*Owner->People[Id]->GetProcMeshSection(1);
        const auto& V=Section.ProcVertexBuffer;
        const auto& Faces=Section.ProcIndexBuffer;
        if(Faces.Num()%3 || V.IsEmpty())return false;
        auto Pixel=[&](int I){return FVector2D(V[I].UV1.X*1024,V[I].UV1.Y*1536);};
        double Center=Side?Fit.Right:Fit.Left;
        TArray<FTri> Candidates;
        for(int J=0;J<Faces.Num();J+=3)
        {
            int A=Faces[J],B=Faces[J+1],C=Faces[J+2];
            if(!V.IsValidIndex(A) || !V.IsValidIndex(B) || !V.IsValidIndex(C))return false;
            if(V[A].Color.A<76 || V[B].Color.A<76 || V[C].Color.A<76) continue;
            const FVector2D Point=Pixel(A);
            if(FMath::Abs(Point.X-Center)>54 || FMath::Abs(Point.Y-Fit.Top)>45) continue;
            const FVector2D S=Pixel(B)-Point,T=Pixel(C)-Point;
            const double Det=S.X*T.Y-S.Y*T.X;
            if(FMath::Abs(Det)>.00001) Candidates.Add(FTri{Point,S,T,V[A].Position,V[B].Position-V[A].Position,V[C].Position-V[A].Position,Det});
        }
        for(int J=0;J<=Down;++J)for(int I=0;I<=Across;++I)
        {
            const double U=2.*I/Across-1., R=double(J)/Down;
            const double Arc=FMath::Pow(FMath::Max(.002,1.-U*U),.74);
            const double Y=Arc*FMath::Lerp(-Fit.Upper,Fit.Lower,R)+.87*U*(Side?-1.:1.);
            const FVector2D Target(Center+Fit.Half*U,Fit.Top+Y);
            FVector Hit(1.e4,0,0);
            for(const auto& F:Candidates)
            {
                FVector2D D=Target-F.Root;
                double X=(D.X*F.T.Y-D.Y*F.T.X)/F.Det;
                double Z=(D.Y*F.S.X-D.X*F.S.Y)/F.Det;
                if(X<-.0001||Z<-.0001||X+Z>1.0001) continue;
                FVector Q=F.P+F.DS*X+F.DT*Z;
                if(Q.X<Hit.X) Hit=Q;
            }
            if(Hit.X>100) return false;
            Hit.X-=.050+.108*Arc*(.67+1.32*R*(1.-R));
            Bind.Add(Hit);
        }
        return true;
    }
    FVector Param(UMaterialInstanceDynamic* M,const FName& N)
    {
        FLinearColor V=M->K2_GetVectorParameterValue(N);
        return FVector(V.R,V.G,V.B);
    }
}
void ATidePawn::InitOptics()
{
    using namespace VeyEyes;
    Corneas.SetNum(4);EyeBind.SetNum(4);
    auto* Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Court/M_Marble.M_Marble"));
    for(int Id=0;Id<4;++Id)
    {
        auto& Bind=EyeBind[Id];
        if(!Material || !People.IsValidIndex(Id) || !People[Id] ||
           !People[Id]->GetProcMeshSection(1) || !Patch(this,Id,0,Bind) || !Patch(this,Id,1,Bind))
        {
            UE_LOG(LogTemp,Warning,TEXT("TORRID cornea registration skipped %d"),Id);
            continue;
        }
        TArray<FVector> Norm;
        TArray<FProcMeshTangent> Tangent;
        TArray<FVector2D> UV,Pbr,Light;
        TArray<int32> Index;
        TArray<FColor> Tint;
        for(int K=0;K<2*Count;++K)
        {
            int I=K%(Across+1),J=(K%Count)/(Across+1);
            const FVector N=FVector(-1.,.60*(2.*I/Across-1.),.31*(1.-2.*J/Down)).GetSafeNormal();
            Norm.Add(N);
            Tangent.Emplace(FVector::CrossProduct(N,FVector::UpVector).GetSafeNormal(),false);
            UV.Emplace(.36,.46);Pbr.Emplace(.30,0);
            Light.Emplace(.12,0); Tint.Emplace(7,7,7,255);
            int L=K+Across+1;
            if(I<Across&&J<Down) Index.Append({K,L,K+1,K+1,L,L+1});
        }
        auto* C=NewObject<UProceduralMeshComponent>(this);
        C->SetupAttachment(GetRootComponent());
        C->SetMobility(EComponentMobility::Movable);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCastShadow(false);
        C->SetCanEverAffectNavigation(false);
        C->SetMaterial(0,Material);
        C->CreateMeshSection(0,Bind,Index,Norm,UV,Pbr,Light,{},Tint,Tangent,false);
        C->SetVisibility(false); C->RegisterComponent();Corneas[Id]=C;
        UE_LOG(LogTemp,Display,TEXT("TORRID fitted corneas %d vertices=%d"),Id,Bind.Num());
    }
}

void ATidePawn::PoseEyes(float Dt)
{
    using namespace VeyEyes;
    for(int Id=0;Id<Corneas.Num();++Id)
    {
        auto* Lens=Corneas[Id].Get();
        if(!Lens) continue;
        auto* FigureMesh=People[Id].Get();
        const bool Visible=!bCity&&!bDeck&&!bMarket&&((Id==3)==bVault)&&FigureMesh->IsVisible() &&
            (State==EPage::Speak || FVector::DistSquared2D(Position,FigureMesh->GetComponentLocation())<550*550);
        bool Reveal=Visible&&!Lens->IsVisible();
        if(Visible!=Lens->IsVisible()) Lens->SetVisibility(Visible);
        if(!Visible) continue;
        auto* M=Actors[Id].Get();
        const FVector Axis=Param(M,TEXT("Axis")).GetSafeNormal();
        const FVector Pivot=Param(M,TEXT("Pivot"));
        const float Turn=M->K2_GetScalarParameterValue(TEXT("Turn"));
        const FQuat Q=Axis.IsNearlyZero()?FQuat::Identity:FQuat(Axis,FMath::DegreesToRadians(Turn));
        const FVector P=Pivot+Q.RotateVector(FigureMesh->GetComponentLocation()-Pivot)+Param(M,TEXT("Breathe"));
        Lens->SetWorldTransform(FTransform(Q*FigureMesh->GetComponentQuat(),P,FigureMesh->GetComponentScale()));
        const auto& Fit=Fits[Id];
        const double Blink=FMath::Clamp(-Param(M,TEXT("Lids")).Z/.32,0.,1.);
        const double T=Clock+Id*7.14;
        if(!Reveal && Blink==0 && FMath::FloorToInt(T*36)==FMath::FloorToInt((T-Dt)*36))continue;
        const FVector Look=Lens->GetComponentTransform().InverseTransformPosition(Position)-Fit.Center;
        const double Gaze=State==EPage::Speak?.37+Turn*.081:FMath::Clamp(Look.Y/FMath::Max(45.,-Look.X)*7.,-3.,3.);
        const double Dart=FMath::Sin(T*1.63+.29*Id);
        const double DX=Gaze+.73*(FMath::SmoothStep(.62,.72,Dart)-FMath::SmoothStep(.70,.78,-Dart))+.12*FMath::Sin(T*4.38);
        const double DY=.29*FMath::Sin(T*1.17)+.56*FMath::SmoothStep(.89,.95,FMath::Sin(T*1.67));
        TArray<FVector> V=EyeBind[Id];
        TArray<FColor> Tint;
        TArray<FVector2D> Glow;
        Tint.Reserve(V.Num()); Glow.Reserve(V.Num());
        for(int K=0;K<V.Num();++K)
        {
            const double U=2.*(K%(Across+1))/Across-1.;
            const double Row=double(K%Count/(Across+1))/Down;
            const double Side=K>=Count?-1.:1.;
            const double Arc=FMath::Pow(FMath::Max(.002,1.-U*U),.74);
            const double Y=Arc*FMath::Lerp(-Fit.Upper,Fit.Lower,Row)+.87*U*Side;
            const double X=(Fit.Half*U-DX-.16*Side)/Fit.Radius;
            const double Z=(Y-DY)/Fit.Radius;
            const double R2=X*X+Z*Z;
            const double Open=FMath::SmoothStep(Blink-.03,Blink+.095,Row);
            const float Shade=float((.36+.64*Arc)*(.37+.63*FMath::SmoothStep(.05,.64,Row)));
            const float Line=FMath::SmoothStep(.89,1.13,R2);
            const float Pupil=FMath::SmoothStep(.113,.213,R2);
            const float Border=1.f-.81f*FMath::SmoothStep(.56,.93,R2);
            const float Fiber=.87f+.11f*FMath::Sin(X*42+Z*31)+.08f*FMath::Sin(39*Z-24*X);
            FLinearColor Iris=FMath::Lerp(FLinearColor(.004f,.006f,.008f),Fit.Iris*(Border*Fiber),Pupil);
            FLinearColor Sclera=Id==3?FLinearColor(.035f,.042f,.051f):FLinearColor(.192f,.175f,.152f);
            FLinearColor Color=FMath::Lerp(Iris,Sclera,Line)*Shade;
            const double Dot=FMath::Square(X+.32)+FMath::Square(Z+.28);
            const float Catch=1.f-FMath::SmoothStep(.007,.038,Dot);
            Color+=FLinearColor(.8f,.94f,1.f)*Catch;
            const float Lash=FMath::SmoothStep(.80,.97,Row);
            Color+=FLinearColor(.045f,.035f,.025f)*Lash;
            const auto Lid=Id==3?FLinearColor(.39f,.29f,.18f):Id==0?FLinearColor(.16f,.069f,.041f):FLinearColor(.079f,.032f,.021f);
            Color=FMath::Lerp(Lid*(1.f-.85f*Lash),Color,float(Open));
            V[K].X-=Blink*(.16+.12*Arc);
            V[K].Z-=Blink*(.21-.09*Row)*Arc;
            Tint.Add(Color.ToFColor(false));
            Glow.Emplace(.093+Open*(1.23*Catch+(Id==3?1.75*(1.-Line):0.)),0);
        }
        Lens->UpdateMeshSection(0,V,{},{},{},Glow,{},Tint,{});
    }
}

void ATidePawn::PortraitCamera(FVector& At,FRotator& Angle,float& Fov)
{
    bool bFrameFace=false;
    FVector Eyes=FVector::ZeroVector;
    if(State==EPage::Speak && !Bell.Active)
    {
        const int Face=Speaker==TEXT("Iona")?0:Speaker==TEXT("Sef")?1:Speaker==TEXT("Mara")?2:Speaker==TEXT("Keeper")?3:-1;
        if(bCity && StreetPeople.IsValidIndex(TalkingCitizen))
        {
            Eyes=StreetPeople[TalkingCitizen];
            FVector Dir=(Eyes-Position).GetSafeNormal2D();
            if(Dir.IsNearlyZero())Dir=FRotator(0,View.Yaw,0).Vector();
            const FVector Right=FVector::CrossProduct(FVector::UpVector,Dir);
            double Range=FMath::Clamp((Eyes-Position).Size2D(),97.,148.);
            // Test the entire short dolly, including the portion beyond the
            // player's capsule if they came right up to a doorway.
            for(double D=22.;D<=Range;D+=6.)
            {
                const FVector2D Sample(Eyes-Dir*D);
                if(Walls.ContainsByPredicate([&](const FBox2D& B){return B.IsInside(Sample);}))
                { Range=FMath::Max(54.,D-7.); break; }
            }
            const double Shoulder=FMath::Sin(TalkingCitizen*2.364+.48)*.115*Range;
            At=Eyes-Dir*Range+FVector(0,0,2.1);
            if(VisibleAcrossStreet(At+Right*Shoulder) &&
                !Walls.ContainsByPredicate([&](const FBox2D& B){return B.IsInside(FVector2D(At+Right*Shoulder));}))
                At+=Right*Shoulder;
            double Width=FMath::Min(Range*1.51,115.);
            Angle=(Eyes+Right*(.195*Width)-FVector(0,0,Width*.062)-At).Rotation();
            Fov=FMath::RadiansToDegrees(2.*FMath::Atan(.5*Width/Range));
            bFrameFace=true;
        }
        else if(People.IsValidIndex(Face)&&People[Face]&&(Face==3)==bVault&&!bMarket&&!bDeck&&!bCity)
        {
            auto* FigureMesh=People[Face].Get();
            FVector Front=-FigureMesh->GetForwardVector(), Right=FigureMesh->GetRightVector();
            Eyes=FigureMesh->GetComponentTransform().TransformPosition(VeyEyes::Fits[Face].Center);
            const double Size=Face==3?1.49:1.;
            At=Eyes+(Front*143.+Right*(Face==1?7.:16.)+FVector(0,0,1.8))*Size;
            Angle=(Eyes+(Right*23.5-FVector(0,0,7.4))*Size-At).Rotation();
            Fov=42.5f;
            bFrameFace=true;
        }
    }
    auto& Lens=Eye->PostProcessSettings;
    if(bFrameFace)
    {
        FVector Front=(At-Eyes).GetSafeNormal2D();
        FVector Right=FVector::CrossProduct(Front,FVector::UpVector);
        PortraitKey->SetWorldLocation(Eyes+Front*86.-Right*55.+FVector(0,0,38));
        PortraitRim->SetWorldLocation(Eyes-Front*46.+Right*53.+FVector(0,0,24));
        // Open the shadows under visors without bleaching the sunward side.
        PortraitFill->SetWorldLocation(Eyes+Front*65.+Right*32.+FVector(0,0,5));
        PortraitFill->SetIntensity(bCity?122:0);
        PortraitKey->SetIntensity(bCity?457:152);
        PortraitRim->SetIntensity(bCity?312:191);
        Lens.bOverride_DepthOfFieldFocalDistance=true;
        Lens.bOverride_DepthOfFieldFstop=true;
        Lens.bOverride_DepthOfFieldSensorWidth=true;
        Lens.DepthOfFieldFocalDistance=FVector::Distance(Eyes,At);
        Lens.DepthOfFieldFstop=bCity?2.3f:1.85f;
        Lens.DepthOfFieldSensorWidth=42;
        Eye->SetFieldOfView(Fov);
    }
    else if(bFocusedPortrait)
    {
        PortraitFill->SetIntensity(0);
        PortraitKey->SetIntensity(0);
        PortraitRim->SetIntensity(0);
        Lens.bOverride_DepthOfFieldFocalDistance=false;
        Lens.bOverride_DepthOfFieldFstop=false;
        Lens.bOverride_DepthOfFieldSensorWidth=false;
    }
    bFocusedPortrait=bFrameFace;
}
