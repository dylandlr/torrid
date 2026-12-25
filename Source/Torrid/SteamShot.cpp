// What a steam gun's shot runs into. Torrid's streets, rooms and squares are procedural meshes without collision, so this
// looks at their triangles directly. Triangles go in runs of 64, each with its box. Neighbours in a run were built one
// after the other and stand close together, so a shot tests a few hundred of them, not a few hundred thousand.
#include "SteamShot.h"
#include "Tide.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "ProceduralMeshComponent.h"

namespace SteamWall
{
    constexpr int32 Run=64;
    struct FSection{int32 Points=0,Corners=0;TArray<FBox3f> Boxes;};
    struct FShape{TArray<FSection> Sections;};
    TMap<TWeakObjectPtr<UProceduralMeshComponent>,FShape> Known;

    // Entry point of the segment into a box, or 2 when it misses.
    double Enter(const FVector& A,const FVector& Way,const FVector& Low,const FVector& High)
    {
        double In=0,Out=1;
        for(int32 K=0;K<3;++K)
        {
            if(FMath::Abs(Way[K])<1e-12){if(A[K]<Low[K] || A[K]>High[K])return 2;continue;}
            double P=(Low[K]-A[K])/Way[K],Q=(High[K]-A[K])/Way[K];
            if(P>Q)Swap(P,Q);
            In=FMath::Max(In,P);Out=FMath::Min(Out,Q);
            if(In>Out)return 2;
        }
        return In;
    }
    const FShape& Shape(UProceduralMeshComponent* C)
    {
        FShape& S=Known.FindOrAdd(C);
        S.Sections.SetNum(C->GetNumSections());
        for(int32 N=0;N<S.Sections.Num();++N)
        {
            FSection& Mine=S.Sections[N];
            const FProcMeshSection* Real=C->GetProcMeshSection(N);
            const int32 Points=Real?Real->ProcVertexBuffer.Num():0,Corners=Real?Real->ProcIndexBuffer.Num():0;
            if(Mine.Points==Points && Mine.Corners==Corners)continue;
            Mine.Points=Points;Mine.Corners=Corners;Mine.Boxes.Reset(Corners/(3*Run)+1);
            for(int32 First=0;First+2<Corners;First+=3*Run)
            {
                FBox3f Box(ForceInit);
                for(int32 I=First;I<FMath::Min(First+3*Run,Corners);++I)Box+=FVector3f(Real->ProcVertexBuffer[Real->ProcIndexBuffer[I]].Position);
                Mine.Boxes.Add(Box);
            }
        }
        return S;
    }
}

bool ATidePawn::ShotWall(const FVector& From,const FVector& To,FVector& At,FVector& Face)
{
    using namespace SteamWall;
    for(auto It=Known.CreateIterator();It;++It)if(!It.Key().IsValid())It.RemoveCurrent();
    TArray<UProceduralMeshComponent*> All;GetComponents(All);
    double Best=2;
    for(auto* C:All)
    {
        // Not steam, the drifting drops, people, the trial's own pieces, or anything that hangs from the eye or a flying machine.
        if(!C->IsVisible() || C==Airborne || People.Contains(C) || Corneas.Contains(C) || C->ComponentHasTag(TEXT("NinthBell")) || C->ComponentHasTag(TEXT("Citizen")) || C->ComponentHasTag(TEXT("Steam")))continue;
        bool Carried=false;
        for(const USceneComponent* Up=C->GetAttachParent();Up && !Carried;Up=Up->GetAttachParent())Carried=Up==Eye || (Up->IsA<UMeshComponent>() && !Up->IsA<UProceduralMeshComponent>());
        if(Carried)continue;
        const FTransform& Place=C->GetComponentTransform();
        const FBox Whole=C->Bounds.GetBox();
        if(Enter(From,To-From,Whole.Min,Whole.Max)>=Best)continue;
        const FVector A=Place.InverseTransformPosition(From),Way=Place.InverseTransformPosition(To)-A;
        const FShape& S=Shape(C);
        for(int32 N=0;N<S.Sections.Num();++N)
        {
            FProcMeshSection* Real=C->GetProcMeshSection(N);
            if(!Real || !Real->bSectionVisible || Enter(A,Way,Real->SectionLocalBox.Min,Real->SectionLocalBox.Max)>=Best)continue;
            const auto& Boxes=S.Sections[N].Boxes;
            for(int32 K=0;K<Boxes.Num();++K)
            {
                if(Enter(A,Way,FVector(Boxes[K].Min),FVector(Boxes[K].Max))>=Best)continue;
                const int32 End=FMath::Min((K+1)*3*Run,S.Sections[N].Corners);
                for(int32 I=K*3*Run;I+2<End;I+=3)
                {
                    // Moller and Trumbore, from either side.
                    const FVector P=Real->ProcVertexBuffer[Real->ProcIndexBuffer[I]].Position;
                    const FVector U=Real->ProcVertexBuffer[Real->ProcIndexBuffer[I+1]].Position-P,V=Real->ProcVertexBuffer[Real->ProcIndexBuffer[I+2]].Position-P;
                    const FVector H=FVector::CrossProduct(Way,V);
                    const double D=FVector::DotProduct(U,H);
                    if(FMath::Abs(D)<1e-9)continue;
                    const FVector O=A-P,Q=FVector::CrossProduct(O,U);
                    const double X=FVector::DotProduct(O,H)/D,Y=FVector::DotProduct(Way,Q)/D,T=FVector::DotProduct(V,Q)/D;
                    if(X<0 || Y<0 || X+Y>1 || T<0 || T>1 || T>=Best)continue;
                    Best=T;
                    const FVector Out=Place.TransformVectorNoScale(FVector::CrossProduct(U,V)).GetSafeNormal();
                    Face=FVector::DotProduct(Out,To-From)>0?-Out:Out;
                }
            }
        }
    }
    // The cicadas' roost is a cast static mesh, not one of the street's own. Its copper globe is 46 cm in radius, just inside the skin
    // that a resting cicada clings to, so one on the near side can still be hit and one behind it cannot.
    TArray<UStaticMeshComponent*> Castings;GetComponents(Castings);
    static const FName Globe(TEXT("SM_Vey_Roost"));
    for(auto* C:Castings)
    {
        if(!C->GetStaticMesh() || C->GetStaticMesh()->GetFName()!=Globe || !C->IsVisible())continue;
        const FVector Middle=C->Bounds.Origin,Way=To-From,Off=From-Middle;
        const double Long=Way.SizeSquared(),Half=FVector::DotProduct(Off,Way),Root=Half*Half-Long*(Off.SizeSquared()-46.*46.);
        if(Long<1e-9 || Root<0)continue;
        const double T=(-Half-FMath::Sqrt(Root))/Long;
        if(T<0 || T>=FMath::Min(Best,1.))continue;
        Best=T;Face=(Off+Way*T).GetSafeNormal();
    }
    if(Best>1)return false;
    At=From+(To-From)*Best;
    return true;
}
