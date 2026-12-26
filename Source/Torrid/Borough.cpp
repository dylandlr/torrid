#include "Tide.h"
#include "ViewHands.h"
#include "ThirdPersonView.h"
#include "Misc/FileHelper.h"
#include "Serialization/MemoryReader.h"
#include "VeySightCanvas.h"
#if !UE_BUILD_SHIPPING
#include "HAL/FileManager.h"
#include "ImageCore.h"
#include "InputKeyEventArgs.h"
#include "ImageUtils.h"
#include "Engine/GameViewportClient.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"
#include "HAL/PlatformMemory.h"
// Speed runs only, see PlaySpeed.inl.
extern bool GPlaySpeedFixed;
extern TArray<FVector> GPlaySpeedSteps;
extern int32 GPlaySpeedBurst;
extern bool GPlaySpeedReturn;
#endif
#include "UObject/StrongObjectPtr.h"
#include "Async/Async.h"
#include "Engine/Texture2D.h"
#if WITH_EDITOR
#include "TextureCompiler.h"
#endif
#include "Engine/StaticMesh.h"
#include "Engine/SkeletalMesh.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "TideAudio.h"
#include "StoryAnim.h"
#include "ThawCartAnim.h"
#include "TidePhysics.h"
#include "WinderGait.h"
#include "ProceduralMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "UnrealClient.h"
#include "Misc/PackageName.h"
#include "ContentStreaming.h"

namespace VeyMetro
{
using V=FVector2D;
using Z=FVector;
const Z Anchor(0.,-450000.,0.);
constexpr double East=34000.,North=27000.;
static double Dot(V A,V B){return A.X*B.X+A.Y*B.Y;}
static V Left(V D){return V(-D.Y,D.X);}
static uint32 Mix(uint32 S)
{
    S^=S>>16;S*=0x7feb352dU;S^=S>>15;S*=0x846ca68bU;
    return S^(S>>16);
}
static int Key(int I,int J,int Salt=0)
{
    return int(Mix(uint32(I)*0x8da6b343U ^ uint32(J)*0xd8163841U ^ uint32(Salt)*0xcb1ab31fU)&0x7fffffffU);
}
static double Height(V Q)
{
    // Reclaimed shore beyond a chain of undulating basalt ridges.
    return 6.6*FMath::Sin(Q.X*.0033+Q.Y*.002)+3.4*FMath::Cos(Q.Y*.0051)
           +.14*FMath::Sin(Q.X*.018-Q.Y*.027)+.042*FMath::Sin(Q.Y*.089+Q.X*.052);
}
struct FObstacle
{
    V Mid,X,Half;
    bool Contains(V A)const
    {
        A-=Mid;
        return FMath::Abs(Dot(A,X))<Half.X && FMath::Abs(Dot(A,Left(X)))<Half.Y;
    }
};
struct FLot
{
    V Front,X;
    double Width,Depth;
    int Floors,Kind,Seed,Number,Directory;
    int Arcade=0;
    // Written by VeyTowerNeighbours after the block is laid out.
    int NeighbourFamily=-1,NeighbourStyle=0;
};
struct FInside
{
    FBox2D Bounds=FBox2D(ForceInit);
    V Find=V::ZeroVector;
    FString Clue;
    V Spawn=V(0,1.6),Lift=V(3.8,.14),Exit=V(0,.13);
    double Yaw=90;
    TArray<FBox2D> Walls;
    TArray<Z> Lamps;
    TOptional<Z> CaseLight;
    TArray<TPair<Z,double>> WellSites;
    FString Label;
    void Block(double X,double Y,double W,double D)
    {
        V A(X,Y),B(W*.5+.22,D*.5+.22);
        Walls.Emplace(A-B,A+B);
    }
};
struct FBatch
{
    TArray<Z> Points,Normals;
    TArray<int32> Indices;
    TArray<V> UV,Surface,Light;
    TArray<FColor> Colors;
    TArray<FProcMeshTangent> Tangents;
};
#include "StormRig.inl"
#include "CopperFixture.inl"
#include "Carillon.inl"
struct FShopCounter
{
    enum EKind { Clinic, Library, Fruit, Bread, Candles, Casks, Cloth, Tea };
    V Origin,Axis;
    double Alt,X,Bottom,Width;
    int Seed;
    EKind Kind;
    bool Contour,Close;
};
struct FSpindle
{
    V Centre,Axis;
    int Trade,Seed;
    FString Title;
    // The permit's place in its trade's register. It picks the stock plan.
    int Order=0;
};
struct FBrick
{
    TArray<FSpindle> Pitches;
    TArray<V> Fans;
    TArray<FShopCounter> Counters;
    int StockStart=-1,StockEnd=0,StockFaces=0;
    // The mesh that holds only the shelves, unless -NoOwnStock is given. It is one of the Pieces.
    UProceduralMeshComponent* Stock=nullptr;
    TArray<FCopperFixture> Copper;
    TArray<FCarillon> Bells;
    int LOD=-1;
    V Site=V::ZeroVector;
    UProceduralMeshComponent* Mesh=nullptr;
    UProceduralMeshComponent* Occluder=nullptr;
    // A block built over several frames is several meshes. The others hang from Mesh.
    TArray<UProceduralMeshComponent*> Pieces;
    TArray<UStaticMeshComponent*> Exhibits;
    TSharedPtr<FStormRig> Storm;
    TArray<UPointLightComponent*> BounceLights;
#if !UE_BUILD_SHIPPING
    TMap<FString,FTransform> Review;
#endif
    void Retire()
    {
        for(auto& Device:Copper)Device.Clear();
        Copper.Reset();
        for(auto& C:Bells)C.Clear();
        Bells.Reset();
        if(Storm)Storm->Clear();
        Storm.Reset();
        for(auto* Exhibit:Exhibits)Exhibit->DestroyComponent();
        Exhibits.Reset();
        for(auto* Fill:BounceLights)Fill->DestroyComponent();
        BounceLights.Reset();
        for(auto* Piece:Pieces){Piece->ClearAllMeshSections();Piece->DestroyComponent();}
        Pieces.Reset();Stock=nullptr;
        if(Occluder){Occluder->DestroyComponent();Occluder=nullptr;}
        if(Mesh){Mesh->ClearAllMeshSections();Mesh->DestroyComponent();Mesh=nullptr;}
    }
    TArray<FObstacle> Solid;
    TArray<FLot> Lots;
    TArray<V> Edge,Kerbs;
    V VaultAxis=V(1,0),VaultMid=V::ZeroVector;
    double VaultHalf=0.,VaultRise=0.;
    TArray<Z> Lanterns;
    // Candelas for each lantern's light; Moth.inl swaps them at nightfall.
    // Lanterns light their own patch of wall and fade to dark (dyl's reference video, 23 Dec 2026): a small source,
    // a short reach and more power at night, instead of a soft wide glow that evened the street out.
    static constexpr double LanternDay=18.,LanternNight=66.,LanternReach=460.,LanternSource=7.;
    TArray<TPair<V,V>> Pavements,Gates;
    int Count=0;
    bool Hatch=false;
    V Lid=V::ZeroVector;
};
// A sound attached to a block mesh is owned by the pawn, and the engine's
// occlusion trace ignores the sound's owner, so the visibility-channel copy of
// each near street block lives on this separate hidden actor instead.
static AActor* OcclusionHost(ATidePawn* Pawn)
{
    static TWeakObjectPtr<AActor> OcclusionActor;
    if(!OcclusionActor.IsValid() || OcclusionActor->GetWorld()!=Pawn->GetWorld())
    {
        OcclusionActor=Pawn->GetWorld()->SpawnActor<AActor>();
        if(OcclusionActor.IsValid())OcclusionActor->SetActorHiddenInGame(true);
    }
    return OcclusionActor.Get();
}
struct FPen
{
    FBrick& BlockData;
    static constexpr int FiredPlate=15;
    static constexpr int Suncloth=16;
    static constexpr int Inlay=17;
    static constexpr int Oriel=18;
    FBatch B[Oriel+1];
    const bool FlatPanes=FParse::Param(FCommandLine::Get(),TEXT("FlatPanes"));
    int InlayKind=0;
    struct FExhibit { UStaticMesh* Asset; FTransform Local; bool FillLight=true; };
    TArray<FExhibit> Exhibits;
    int32 LastExhibitTriangles=0;
    V Base=V::ZeroVector,XAxis=V(1,0);
    double Alt=0;
    bool Contour=false;
    // Speed runs only: when Finish had its mesh sections, its registered mesh, and everything else.
    double Clocked[3]={};
    // How far Finish has got. Only a block built over several frames stops part way.
    UProceduralMeshComponent* Raw=nullptr;
    int NextSkin=0,NextIndex=0,NextLamp=0,NextExhibit=0;
    bool Placed=false;
    explicit FPen(FBrick& Bld):BlockData(Bld){}
    void Basis(V A,V U,double H=0,bool Follow=false){Base=A;XAxis=U;Alt=H;Contour=Follow;}
    V Map(V A)const{return Base+XAxis*A.X+Left(XAxis)*A.Y;}
    Z World(Z A)const
    {
        V XY=Map(V(A));
        return Z(XY-BlockData.Site,Alt+A.Z+(Contour?Height(XY):0.));
    }
    bool Made(const TCHAR* Name,Z BaseAt,double Width,double Depth,double HeightM,double Yaw)
    {
        const FString Code(Name);
        auto* Asset=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Copper/SM_Cu_%s.SM_Cu_%s"),Name,Name));
        if(!Asset){UE_LOG(LogTemp,Error,TEXT("VEY Copper missing %s"),Name);return false;}
        auto& Device=BlockData.Copper.AddDefaulted_GetRef();
        Device.Code=Code;Device.Asset=Asset;
        const double Facing=Z(XAxis,0).Rotation().Yaw+Yaw;
        Device.Local=FTransform(FRotator(0,Facing,0),World(BaseAt)*100.,Z(Depth,Width,HeightM)*100./(Asset->GetBounds().BoxExtent*2.));
        return true;
    }
    void Block(double X,double Y,double W,double D)
    {
        BlockData.Solid.Add({Map(V(X,Y)),XAxis,V(W*.5+.22,D*.5+.22)});
    }
    void Quad(Z A,Z C,Z D,Z E,uint32 RGB,int Style=0,double Glow=0)
    {
        Z Q[]={World(A),World(C),World(D),World(E)};
        Z Norm=Z::CrossProduct(Q[1]-Q[0],Q[2]-Q[0]).GetSafeNormal(1.e-24);
        if(Norm.IsNearlyZero())return;
        const bool Tri=(D==E);
        Z Tan=(Q[1]-Q[0]).GetSafeNormal();
        Z Across=Z::CrossProduct(Norm,Tan);
        const bool Paving=Contour && Norm.Z>.97 && A.Z<.17 && C.Z<.17 && D.Z<.17;
        if(Paving)Tan=(Z::ForwardVector-Norm*Norm.X).GetSafeNormal();
        FBatch& G=B[Style];
        int I=G.Points.Num();
        FColor Col=FLinearColor::FromSRGBColor(FColor((RGB>>16)&255,(RGB>>8)&255,RGB&255)).ToFColor(false);
        const double Repeat=Style==9?3.6:Style==10?2.:Style==6?3.6:Style==4?1.4:Style==1?1.22:Style==8?1.35:Style==5?1.74:2.65;
        const bool Render=Style==0 && FMath::Abs(Norm.Z)<.14 && !Contour && BlockData.LOD>=1;
        const V OriginUV=Render?V((Q[0]|Tan)/Repeat,(Q[0]|Across)/Repeat):V::ZeroVector;
        const V Phase=OriginUV-V(FMath::FloorToDouble(OriginUV.X),FMath::FloorToDouble(OriginUV.Y));
        for(int K=0;K<(Tri?3:4);K++)
        {
            G.Points.Add(Q[K]*100.);
            G.Normals.Add(Norm);
            G.Tangents.Emplace(Tan,false);
            Z Offset=Q[K]-Q[0];
            if(Paving)
            {
                V Tile=(BlockData.Site+V(Q[0]))/Repeat;
                G.UV.Add((BlockData.Site+V(Q[K]))/Repeat-V(FMath::FloorToDouble(Tile.X),FMath::FloorToDouble(Tile.Y)));
            }
            else if(Style>=11)G.UV.Emplace((K==0 || K==3)?.002:.998,K<2?.998:.002);
            else G.UV.Add(V(Offset|Tan,Offset|Across)/Repeat+Phase);
            G.Surface.Emplace(Style==1?.37:Style==2?.21:Style==6?.64:.54,Style==1?.69:Style==2?.26:.035);
            G.Light.Emplace(Glow,0.);
            if(Render && A.Z>=-.35 && Glow==0.)
            {
                // Ochre dust accumulates at the foot of limewashed walls.
                double H=K==0?A.Z:K==1?C.Z:K==2?D.Z:E.Z;
                const double Grain=.5+.5*FMath::Sin(Q[K].X*.73+Q[K].Y*1.27);
                const float Dust=float((.43+.3*Grain)*FMath::Clamp(1.-H/1.52,0.,1.));
                G.Colors.Add(FMath::Lerp(FLinearColor::FromSRGBColor(FColor((RGB>>16)&255,(RGB>>8)&255,RGB&255)),FLinearColor(.18,.088,.039),Dust*.52f).ToFColor(false));
            }
            else G.Colors.Add(Col);
        }
        // UE's winding is clockwise. These faces use outward cross products.
        G.Indices.Append({I,I+2,I+1});
        if(!Tri)G.Indices.Append({I,I+3,I+2});
    }
    void Face(double X,double Y,double H,double W,double T,uint32 RGB,int Style=0,double Glow=0)
    {
        W*=.5;T*=.5;
        Quad({X-W,Y,H-T},{X+W,Y,H-T},{X+W,Y,H+T},{X-W,Y,H+T},RGB,Style,Glow);
    }
    void Prism(Z O,Z X,Z Y,Z Up,uint32 RGB,int Style,double Glow)
    {
        auto F=[&](Z U,Z D,Z N){Quad(O+N-U-D,O+N+U-D,O+N+U+D,O+N-U+D,RGB,Style,Glow);};
        F(X,Y,Up);F(Y,X,-Up);F(Y,Up,X);F(Up,Y,-X);F(Up,X,Y);F(X,Up,-Y);
    }
    void Box(double X,double Y,double H,double W,double D,double T,uint32 RGB,int Style=0,double Glow=0)
    {
        Prism({X,Y,H},{.5*W,0,0},{0,.5*D,0},{0,0,.5*T},RGB,Style,Glow);
    }
    void Beam(Z A,Z End,double W,uint32 RGB,int Style=1,double Glow=0)
    {
        Z U=(End-A).GetSafeNormal(),R=Z::CrossProduct(U,FMath::Abs(U.Z)<.95?Z::UpVector:Z::ForwardVector).GetSafeNormal();
        Prism((End+A)*.5,R*(W*.5),Z::CrossProduct(U,R)*(W*.5),(End-A)*.5,RGB,Style,Glow);
    }
    // Copies whole triangles from index From on, up to Room points, and returns the index after the last one.
    static int Cut(const FBatch& Whole,int From,int Room,FBatch& Out)
    {
        TArray<int32> Moved;
        Moved.Init(INDEX_NONE,Whole.Points.Num());
        for(;From<Whole.Indices.Num() && Out.Points.Num()+3<=Room;From+=3)for(int K=0;K<3;K++)
        {
            const int32 Old=Whole.Indices[From+K];
            if(Moved[Old]==INDEX_NONE)
            {
                Moved[Old]=Out.Points.Add(Whole.Points[Old]);
                Out.Normals.Add(Whole.Normals[Old]);Out.UV.Add(Whole.UV[Old]);
                Out.Surface.Add(Whole.Surface[Old]);Out.Light.Add(Whole.Light[Old]);
                Out.Colors.Add(Whole.Colors[Old]);Out.Tangents.Add(Whole.Tangents[Old]);
            }
            Out.Indices.Add(Moved[Old]);
        }
        return From;
    }
    // Bit by bit, each call does one share of the work and returns false until the block is complete.
    // The shares are counts, not milliseconds, so a film with a fixed time step repeats exactly.
    // Registering a mesh copies all its points, so each share of points is a mesh of its own.
    // They stay out of sight behind a one centimetre draw distance until the last one is in.
    // Occlude: give the block its hidden sound-occlusion copy (near street blocks only, see below).
    bool Finish(ATidePawn* Pawn,V Shift,bool BitByBit=false,bool Occlude=false)
    {
        static constexpr int PiecePoints=40000;
        auto PassEmpty=[&]{while(NextSkin<UE_ARRAY_COUNT(B) && !B[NextSkin].Indices.Num())NextSkin++;};
        if(BitByBit)PassEmpty();
        auto* G=Raw;
        const bool Building=!Raw || (BitByBit && NextSkin<UE_ARRAY_COUNT(B));
        if(Building)
        {
            G=NewObject<UProceduralMeshComponent>(Pawn);
            G->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            G->SetCanEverAffectNavigation(false);
            G->SetCastShadow(BlockData.LOD>=1);
            if(Raw){G->SetupAttachment(Raw);BlockData.Pieces.Add(G);}
            else
            {
                Raw=G;
                G->SetupAttachment(Pawn->GetRootComponent());
                G->SetRelativeLocation(Anchor+Z((BlockData.Site-Shift)*100.,0));
            }
            if(BitByBit)G->SetCullDistance(1.f);
        }
        int Section=0,Spent=0;
        for(;NextSkin<UE_ARRAY_COUNT(B);NextSkin++)if(B[NextSkin].Points.Num())
        {
            const int I=NextSkin;
            auto& Part=B[I];
            // A sliver at the end of a piece is not worth a section of its own.
            if(BitByBit && Spent>PiecePoints*4/5)break;
            if(!NextIndex)BlockData.Count+=Part.Indices.Num()/3;
            // Only the cooperative needs the printed glaze. Keep the regional
            // finish table unchanged for the other blocks and shop interiors.
            UMaterialInterface* FinishMaterial=nullptr;
            if(I==Oriel)
            {
                FinishMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Workshop/Oriel/M_Lantern.M_Lantern"));
                if(!FinishMaterial)
                {
                    UE_LOG(LogTemp,Error,TEXT("VEY missing Oriel"));
                    FinishMaterial=Pawn->BoroughMaterials[2];
                }
                else if(FParse::Param(FCommandLine::Get(),TEXT("OrielAudit")))
                    UE_LOG(LogTemp,Display,TEXT("VEY ORIEL %d faces lod=%d"),Part.Indices.Num()/3,int(BlockData.LOD));
            }
            else if(I==Inlay)
            {
                const FString Print=FString::Printf(TEXT("/Game/Workshop/Inlay/M_Bolt%d.M_Bolt%d"),InlayKind,InlayKind);
                FinishMaterial=LoadObject<UMaterialInterface>(nullptr,*Print);
                if(!FinishMaterial)
                {
                    UE_LOG(LogTemp,Error,TEXT("VEY missing floor finish %d"),InlayKind);
                    FinishMaterial=Pawn->BoroughMaterials[8];
                }
                else if(FParse::Param(FCommandLine::Get(),TEXT("GuildAudit")))
                    UE_LOG(LogTemp,Display,TEXT("VEY INLAY %d %d faces"),InlayKind,Part.Indices.Num()/3);
            }
            else if(I==Suncloth)
            {
                FinishMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Workshop/Canopy/M_Suncloth.M_Suncloth"));
                if(!FinishMaterial)
                {
                    UE_LOG(LogTemp,Error,TEXT("VEY missing solar textile"));
                    FinishMaterial=Pawn->BoroughMaterials[5];
                }
                else if(FParse::Param(FCommandLine::Get(),TEXT("GuildAudit")))
                    UE_LOG(LogTemp,Display,TEXT("VEY textile %s %d faces"),*FinishMaterial->GetName(),Part.Indices.Num()/3);
            }
            else if(I==FiredPlate)
            {
                FinishMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Workshop/Lathe/M_NineWells.M_NineWells"));
                if(!FinishMaterial)
                {
                    UE_LOG(LogTemp,Error,TEXT("VEY missing Nine Wells plate"));
                    FinishMaterial=Pawn->BoroughMaterials[1];
                }
                else UE_LOG(LogTemp,Display,TEXT("VEY ceramic %s %d faces"),*FinishMaterial->GetName(),Part.Indices.Num()/3);
            }
            else FinishMaterial=Pawn->BoroughMaterials[I];
            G->SetMaterial(Section,FinishMaterial);
            if(BitByBit)
            {
                FBatch Bit;
                NextIndex=Cut(Part,NextIndex,PiecePoints-Spent,Bit);
                Spent+=Bit.Points.Num();
                G->CreateMeshSection(Section++,Bit.Points,Bit.Indices,Bit.Normals,Bit.UV,Bit.Surface,Bit.Light,{},Bit.Colors,Bit.Tangents,false);
                if(NextIndex<Part.Indices.Num())break;
                NextIndex=0;
                continue;
            }
            G->CreateMeshSection(Section++,Part.Points,Part.Indices,Part.Normals,Part.UV,Part.Surface,Part.Light,{},Part.Colors,Part.Tangents,false);
        }
        // The storm rig reads every exhibit, so a block that has one gets all its parts in one frame.
        const bool Share=BitByBit && !BlockData.Storm;
        if(!Placed)
        {
            Clocked[0]=FPlatformTime::Seconds();
            if(Building)G->RegisterComponent();
            Clocked[1]=FPlatformTime::Seconds();
            if(BitByBit)
            {
                if(Building)return false;
                // The world may have been shifted since the first piece. A far limit, not zero: zero could mean never drawn.
                G->SetRelativeLocation(Anchor+Z((BlockData.Site-Shift)*100.,0));
                G->SetCullDistance(1.e7f);
                for(auto* Piece:BlockData.Pieces)Piece->SetCullDistance(1.e7f);
            }
            BlockData.Mesh=G;
            Placed=true;
            // Near street blocks get one hidden, query-only copy of their surfaces
            // that blocks the visibility channel only, for the sound occlusion
            // traces. Only Stream asks for it: the coach parts, the rooms and the
            // bench pieces stay without one. Movement and walkability never trace,
            // so they are unchanged. One section means one cook, done off the game
            // thread. Faces within 0.3 m of the ground stay out: paving, roadbed
            // and kerbs would otherwise catch sources on the ground, such as the
            // walkers' footfalls placed at the sole.
            if(Occlude && !BlockData.Occluder)if(AActor* Host=OcclusionHost(Pawn))
            {
                TArray<Z> Silhouette;TArray<int32> SilhouetteFaces;
                auto Raised=[&](const Z& Cm){return Cm.Z*.01-Height(BlockData.Site+V(Cm)*.01)>=.3;};
                for(const FBatch& Batch:B)
                {
                    const int32 First=Silhouette.Num();
                    Silhouette.Append(Batch.Points);
                    for(int32 Tri=0;Tri+2<Batch.Indices.Num();Tri+=3)
                    {
                        const int32 P0=Batch.Indices[Tri],P1=Batch.Indices[Tri+1],P2=Batch.Indices[Tri+2];
                        if(!Raised(Batch.Points[P0]) && !Raised(Batch.Points[P1]) && !Raised(Batch.Points[P2]))continue;
                        SilhouetteFaces.Append({First+P0,First+P1,First+P2});
                    }
                }
                if(SilhouetteFaces.Num())
                {
                    auto* Copy=NewObject<UProceduralMeshComponent>(Host);
                    Copy->bUseAsyncCooking=true;
                    Copy->bUseComplexAsSimpleCollision=true;
                    Copy->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
                    Copy->SetCollisionResponseToAllChannels(ECR_Ignore);
                    Copy->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
                    Copy->SetGenerateOverlapEvents(false);
                    Copy->SetCanEverAffectNavigation(false);
                    Copy->SetCastShadow(false);
                    Copy->SetVisibility(false);
                    Copy->SetHiddenInGame(true);
                    Copy->SetupAttachment(G);
                    Copy->CreateMeshSection(0,Silhouette,SilhouetteFaces,{},{},{},{},{},{},{},true);
                    Copy->RegisterComponent();
                    BlockData.Occluder=Copy;
                }
            }
            // Everything that walks the blocks expects a copper device to be mounted already.
            if(BitByBit)for(auto& Device:BlockData.Copper)Device.Mount(Pawn,G);
            if(Share)return false;
        }
        int Pieces=0;
        for(;NextLamp<BlockData.Lanterns.Num();NextLamp++)
        {
            if(Share && Pieces++>=6)return false;
            const Z At=BlockData.Lanterns[NextLamp];
            auto* Lamp=NewObject<UPointLightComponent>(Pawn);
            Lamp->SetupAttachment(G);Lamp->SetRelativeLocation(At*100.);
            Lamp->SetIntensityUnits(ELightUnits::Candelas);
            Lamp->SetIntensity(Pawn->NightHour>0.f?FBrick::LanternNight:FBrick::LanternDay);Lamp->SetLightColor(FLinearColor(1.,.56,.225));
            Lamp->SetCastShadows(false);Lamp->SetSourceRadius(FBrick::LanternSource);
            Lamp->SetAttenuationRadius(FBrick::LanternReach);Lamp->SetVolumetricScatteringIntensity(.55);
            Lamp->RegisterComponent();BlockData.BounceLights.Add(Lamp);
        }
        // Keep authored UVs and the tangent basis in the static mesh. Parent each
        // display to its streamed block so rebasing and shop visibility agree.
        for(;NextExhibit<Exhibits.Num();NextExhibit++)
        {
            if(Share && Pieces++>=6)return false;
            const FExhibit& E=Exhibits[NextExhibit];
            auto* C=NewObject<UStaticMeshComponent>(Pawn);
            C->SetMobility(EComponentMobility::Movable);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCanEverAffectNavigation(false);
            C->SetupAttachment(G);
            C->SetRelativeTransform(E.Local);
            C->SetStaticMesh(E.Asset);
            C->SetCastShadow(true);
            C->RegisterComponent();
            BlockData.Exhibits.Add(C);
            if(BlockData.Storm && E.Asset->GetName()==TEXT("SM_Vey_Cicada"))
                BlockData.Storm->Dock.Add(C);
            // Neutral skylight bounced from the street side of each display.
            // Scale the source and its power with the exhibit, independently of the camera.
            if(E.FillLight && E.Asset->GetName().StartsWith(TEXT("SM_Vey_")))
            {
                const auto BBox=E.Asset->GetBounds();
                const Z Ext=BBox.BoxExtent*E.Local.GetScale3D();
                const double Span=FMath::Max(8.,Ext.GetMax()*2.);
                const Z Middle=E.Local.TransformPosition(BBox.Origin);
                const Z Bounce=E.Local.TransformVectorNoScale(Z(-1.12,.42,.28))*Span;
                auto* Fill=NewObject<UPointLightComponent>(Pawn);
                Fill->SetupAttachment(G);
                Fill->SetRelativeLocation(Middle+Bounce);
                Fill->SetCastShadows(false);
                Fill->SetIntensityUnits(ELightUnits::Candelas);
                Fill->SetIntensity(2.6*Span*Span/10000.);
                Fill->SetLightColor(FLinearColor(.80,.91,1.));
                Fill->SetAttenuationRadius(2.55*Span);
                Fill->SetSourceRadius(.44*Span);
                Fill->RegisterComponent();
                BlockData.BounceLights.Add(Fill);
                if(BlockData.Storm && E.Asset->GetName()==TEXT("SM_Vey_Cicada"))
                    BlockData.Storm->Reflectors.Emplace(Fill,Fill->GetRelativeLocation());
            }
            BlockData.Count+=E.Asset->GetNumTriangles(0);
            UE_LOG(LogTemp,Display,TEXT("TORRID NATIVE %s %d triangles %s"),*E.Asset->GetName(),E.Asset->GetNumTriangles(0),*GetNameSafe(C->GetMaterial(0)));
        }
        if(!BitByBit)for(auto& Device:BlockData.Copper)Device.Mount(Pawn,G);
        if(BlockData.Storm)BlockData.Storm->Mount(Pawn,G);
        Clocked[2]=FPlatformTime::Seconds();
        return true;
    }
};

#include "WorksTrain.inl"
#include "ServiceChassis.inl"
#include "CopperCoach.inl"
#include "CopperMovement.inl"
#include "BoroughLetters.inl"
#include "BoroughGates.inl"
#include "BoroughFacades.inl"
#include "BoroughRooms.inl"
#include "BoroughBelow.inl"
#include "BoroughKerbs.inl"
#include "BoroughParks.inl"
#include "BoroughCourts.inl"

// Blocks follow the bisectors of lots established around old ferry and survey
// points. Every boundary is independently reproducible on the adjacent parcel.
struct FWay
{
    V Normal;
    double Plane,Road,Walk;
    int Rank,Id;
};
static V Survey(int I,int J)
{
    int S=Key(I,J,19);
    double A=I*115.,B=J*89.;
    const double Order=.62+.36*FMath::Sin(A*.00094+B*.002);
    V Q(A+Order*((S%2001)-1000)*.032,B+Order*(((S/2001)%2001)-1000)*.025);
    Q.X+=69*FMath::Sin(B*.0041+A*.00061)+28*FMath::Sin(A*.00538-B*.0022);
    Q.Y+=64*FMath::Sin(A*.0026+B*.0012)+23*FMath::Sin(B*.0067+A*.0038);
    return Q;
}
static void Clip(TArray<V>& Poly,V D,double Plane)
{
    if(!Poly.Num())return;
    V Prev=Poly.Last();
    double Before=Dot(Prev,D)-Plane;
    TArray<V> Out;
    for(V A:Poly)
    {
        double R=Dot(A,D)-Plane;
        if((R>0)!=(Before>0))Out.Add(Prev+(A-Prev)*(Before/(Before-R)));
        if(R<=0)Out.Add(A);
        Prev=A;Before=R;
    }
    Poly=MoveTemp(Out);
}
static TArray<FWay> Streets(int I,int J,V Site)
{
    TArray<FWay> Result;
    for(int A=I-3;A<=I+3;A++)for(int B=J-3;B<=J+3;B++)
    {
        if(A==I && B==J)continue;
        V Delta=Survey(A,B)-Site;
        double Length=Delta.Size();
        if(Length>306.)continue;
        int Id=Key(FMath::Min(I,A),FMath::Min(J,B),I==A?2:J==B?3:4);
        int Rank=(I!=A && J!=B)?0:((I==A?FMath::Max(B,J):FMath::Max(A,I))%7==0?3:
            ((I==A?FMath::Max(B,J):FMath::Max(A,I))%3==0?2:Id%2));
        const double W[]={2.07,3.05,5.36,9.35}, K[]={1.51,2.13,2.96,4.14};
        double R=W[Rank]+.041*(Id%17);
        Result.Add({Delta/Length,Length*.5,R,K[Rank],Rank,Id});
    }
    return Result;
}
static TArray<V> Footprint(const TArray<FWay>& Routes,bool Curb)
{
    TArray<V> Form={{-260,-260},{260,-260},{260,260},{-260,260}};
    for(auto& R:Routes)Clip(Form,R.Normal,R.Plane-(Curb?R.Road:0.));
    for(int I=Form.Num()-1;I>=0 && Form.Num()>2;I--)
        if((Form[I]-Form[(I+1)%Form.Num()]).Size()<.0001)Form.RemoveAt(I);
    return Form;
}
static const FWay& On(const TArray<FWay>& R,V A,bool Curb)
{
    int Pick=0;
    double Best=1.e10;
    for(int I=0;I<R.Num();I++)
    {
        double Err=FMath::Abs(Dot(R[I].Normal,A)-R[I].Plane+(Curb?R[I].Road:0.));
        if(Err<Best){Best=Err;Pick=I;}
    }
    return R[Pick];
}
static bool Overlaps(const FObstacle& A,const FObstacle& B)
{
    for(V Axis:{A.X,Left(A.X),B.X,Left(B.X)})
    {
        auto Radius=[Axis](const FObstacle& O){return FMath::Abs(Dot(Axis,O.X))*O.Half.X+FMath::Abs(Dot(Axis,Left(O.X)))*O.Half.Y;};
        if(FMath::Abs(Dot(B.Mid-A.Mid,Axis))>Radius(A)+Radius(B)+.75)return false;
    }
    return true;
}
static double Density(V A)
{
    return FMath::Clamp(.39+.21*FMath::Sin(A.X*.0024+A.Y*.001)+.19*FMath::Cos(A.Y*.0033-A.X*.0008)
           +.33*FMath::Cos(A.X*.00069+A.Y*.00023),0.,1.);
}
static void Subdivide(FBrick& Brick,const TArray<FWay>& Routes,const TArray<V>& Form,int Salt)
{
    double Rich=Density(Brick.Site);
    FRandomStream Rand(Salt);
    const int District=Key(FMath::FloorToInt(Brick.Site.X/692.),FMath::FloorToInt(Brick.Site.Y/755.),100)%8;
    for(int I=0;I<Form.Num();I++)
    {
        V A=Form[I],B=Form[(I+1)%Form.Num()],X=(B-A).GetSafeNormal(),Y=Left(X);
        double Span=(B-A).Size();
        auto& R=On(Routes,(A+B)*.5,true);
        double Tail=Rand.FRandRange(2,5)+R.Walk;
        double Cursor=Tail;
        while(Span-Cursor-Tail>=9.5)
        {
            double W=FMath::Min(Span-Cursor-Tail,double(Rand.FRandRange(10.,Rich>.62?30.:22.)));
            if(Span-Cursor-Tail-W<10)W=FMath::Min(35.,Span-Cursor-Tail);
            V Front=A+X*(Cursor+W*.5)+Y*(R.Walk+Rand.FRandRange(.28f,2.3f));
            double Old=Cursor;
            Cursor+=W+Rand.FRandRange(1.31f,2.65f);
            double D=FMath::Min(double(Rand.FRandRange(14,33)),.78*FMath::Abs(Dot(Front,Y)));
            if(Salt%3==1)D=FMath::Min(D,FMath::Abs(Dot(Front,Y))-13.);
            bool Fit=true;
            for(const FWay& Street:Routes)
            {
                const double Gap=Street.Plane-Street.Road-Street.Walk-.12-Dot(Front,Street.Normal)-FMath::Abs(Dot(X,Street.Normal))*W*.5;
                if(Gap<0){Fit=false;break;}
                const double Facing=Dot(Y,Street.Normal);
                if(Facing>1.e-5)D=FMath::Min(D,Gap/Facing);
            }
            if(!Fit || D<9){Cursor=Old+4.37;continue;}
            FObstacle Test{Front+Brick.Site+Y*D*.5,X,V(W*.5+.22,D*.5+.22)};
            while(D>=9.)
            {
                Fit=true;
                Test=FObstacle{Front+Brick.Site+Y*D*.5,X,V(W*.5+.22,D*.5+.22)};
                for(auto& Other:Brick.Solid)if(Overlaps(Test,Other)){Fit=false;break;}
                if(Fit)break;
                D-=3.55;
            }
            if(!Fit){Cursor=Old+4.08;continue;}
            int Kind=Rand.FRand()<.35?District:Rand.RandRange(0,7);
            if(Rand.FRand()<.28)Kind=0;
            int Floors=Rand.RandRange(2,5)+int(Rich*Rich*Rand.RandRange(3,13));
            if(Kind==2 || Kind==5 || Kind==6)Floors=Rand.RandRange(2,5);
            else if(D>15 && W>15 && Rich>.49 && Rand.FRand()<.37)
                Floors=Rand.RandRange(17,24+int(60*Rich*Rich));
            Brick.Lots.Add({Front+Brick.Site,X,W,D,Floors,Kind,Key(Salt,I,Brick.Lots.Num()),(R.Id%87)*10+Brick.Lots.Num()+1,0});
            Brick.Solid.Add(Test);
        }
    }
    // Re-subdivide the land behind the oldest street lots along their own
    // survey bearing. A reserved central void protects the public court. A
    // second frontage between two rows remains a navigable service alley.
    const int Orientation=Salt%Form.Num();
    V X=(Form[(Orientation+1)%Form.Num()]-Form[Orientation]).GetSafeNormal();
    V Y=Left(X);
    const double KitW=9.15+(Salt%22)*.16,KitD=11.+(Salt%9)*.734;
    const double Keep=(Salt%3==1)?12.7:0.;
    for(int Row=-4;Row<=4;Row++)for(int Col=-6;Col<=6;Col++)
    {
        if(Brick.Lots.Num()>=48)return;
        int Seed=Key(Salt,Row,Col+912);
        double W=KitW+.03*(Seed%23),D=KitD+.07*(Seed%21);
        V Centre=X*((KitW+2.38)*Col+((Row&1)?2.87:0.))+Y*((KitD+4.8)*Row);
        if(Centre.SizeSquared()>99*99)continue;
        if(Keep>0 && Centre.Size()<Keep+.5*FMath::Sqrt(W*W+D*D))continue;
        bool Fits=true;
        for(auto& St:Routes)
        {
            if(Dot(Centre,St.Normal)+.5*W*FMath::Abs(Dot(St.Normal,X))+.5*D*FMath::Abs(Dot(St.Normal,Y))>St.Plane-St.Road-St.Walk-.53)
            {Fits=false;break;}
        }
        if(!Fits)continue;
        V Mid=Centre+Brick.Site;
        FObstacle Box{Mid,X,V(.5*W+.22,.5*D+.22)};
        for(auto& Other:Brick.Solid)if(Overlaps(Box,Other)){Fits=false;break;}
        if(!Fits)continue;
        V U=(Row&1)?X:-X,Front=Mid-Left(U)*(.5*D);
        int Kind=(Seed%9<5)?0:Seed%9==5?1:Seed%9==6?6:Seed%9==7?7:2;
        Brick.Lots.Add({Front,U,W,D,3+(Seed/13)%6+int(4*Rich),Kind,Seed,900+Brick.Lots.Num(),0});
        Brick.Solid.Add(Box);
    }
    // Fill gaps from the pavement after the historical lots have been numbered.
    // Never renumber an existing door or put a building in the public courtyard.
    for(int EdgeId=0;EdgeId<Form.Num() && Brick.Lots.Num()<48;EdgeId++)
    {
        const V Start=Form[EdgeId],End=Form[(EdgeId+1)%Form.Num()];
        const V Along=(End-Start).GetSafeNormal(),Inward=Left(Along);
        const auto& Way=On(Routes,(Start+End)*.5,true);
        const double Len=(End-Start).Size();
        if(Len<18.)continue;
        for(double Pos=7.35;Pos<Len-6.75 && Brick.Lots.Num()<48;Pos+=3.6)
        {
            const int Serial=Key(Salt,EdgeId,8000+FMath::RoundToInt(Pos*10));
            const double W=9.58+.18*(Serial%7),D=9.88+.25*(Serial%8);
            const V F=Start+Along*Pos+Inward*(Way.Walk+.56);
            const V Centre=F+Inward*(D*.5);
            if(Centre.Size()<Keep+8.5)continue;
            FObstacle Box{Brick.Site+Centre,Along,V(W*.5+.22,D*.5+.22)};
            bool Fits=true;
            for(auto& Other:Brick.Solid)if(Overlaps(Box,Other)){Fits=false;break;}
            if(!Fits)continue;
            for(auto& St:Routes)
            {
                const double Limit=St.Plane-St.Road-St.Walk-.25;
                if(Dot(Centre,St.Normal)+W*.5*FMath::Abs(Dot(Along,St.Normal))+D*.5*FMath::Abs(Dot(Inward,St.Normal))>Limit){Fits=false;break;}
            }
            if(!Fits)continue;
            // Leave space for a person approaching any older interior alley door.
            FObstacle Clear{Box.Mid,Box.X,Box.Half+V(.36,.36)};
            for(const auto& Old:Brick.Lots)
                if(Clear.Contains(Old.Front-Left(Old.X)*1.68)){Fits=false;break;}
            if(!Fits)continue;
            Brick.Lots.Add({Brick.Site+F,Along,W,D,3+(Serial/13)%4+int(3*Rich),Serial%3==0?0:Serial%3==1?7:1,Serial,960+Brick.Lots.Num(),0});
            Brick.Solid.Add(Box);
            Pos+=8.;
        }
    }
}
// Outside the wall a salt shelf breaks into the gulches below the furnace.
static bool Outwash(V S)
{
    return FMath::Abs(S.X)>East-242.+54*FMath::Sin(S.Y*.013)
        || FMath::Abs(S.Y)>North-211.+72*FMath::Cos(S.X*.007);
}
#include "BoroughCensus.inl"
// Project at metre scale. Intermediate vertices follow undulations instead of
// spanning the entire hillside with a flat plane.
static void Fan(FPen& P,V A,V B,int Steps,uint32 Colour,int Style,double H)
{
    int N=FMath::Max(1,FMath::CeilToInt((B-A).Size()/(Steps==1?32.:9.)));
    for(int J=0;J<N;J++)
    {
        V LeftEnd=A+(B-A)*(double(J)/N),RightEnd=A+(B-A)*(double(J+1)/N);
        for(int K=1;K<=Steps;K++)
        {
            double U=double(K-1)/Steps,T=double(K)/Steps;
            P.Quad(Z(LeftEnd*U,H),Z(LeftEnd*T,H),Z(RightEnd*T,H),Z(RightEnd*U,H),Colour,Style);
        }
    }
}
static V Landing(int I,int J);
static bool HasTram(int I,int J);
#include "BoroughHalls.inl"
#include "Spindle.inl"
#include "BoroughSands.inl"
#if !UE_BUILD_SHIPPING
#include "AshMarket.inl"
#include "AshCivic.inl"
#include "AshDry.inl"
#include "ReedFloor.inl"
#endif
// Everything but the houses. False when the block has none and is already complete.
static bool BuildGround(FPen& P,int I,int J)
{
    FBrick& Block=P.BlockData;
    V Site=Block.Site;
    int Salt=Key(I,J,1103);
    auto R=Streets(I,J,Site);
    auto Plan=Footprint(R,true);
    Block.Edge=Footprint(R,false);
    int Tier=Block.LOD;
    if(Plan.Num()<3)return false;
    if(Outwash(Site))
    {
        SaltRoad(P,Salt,I,J);
#if !UE_BUILD_SHIPPING
        if(Tier==2 && AshVisit())AshDry(P,I,J);
#endif
        return false;
    }
    bool Green=Salt%27==0;
#if !UE_BUILD_SHIPPING
    if(I==0 && J==0 && AshVisit()){Green=false;ReserveAsh(Block,R,Plan);ReserveReeds(Block,R,Plan);}
#endif
    if(!Green)Subdivide(Block,R,Plan,Salt);
    int Plot=((I+310)*640+(J+320))*48;
    for(auto& L:Block.Lots)L.Directory=Plot++;
    VeyTowerNeighbours(Block.Lots);
    if(Tier==0)
    {
        P.Basis(Site,{1,0},-.27,true);
        for(int S=0;S<Block.Edge.Num();S++)
            Fan(P,Block.Edge[S],Block.Edge[(S+1)%Block.Edge.Num()],1,0x85644d,6,0);
    }
    if(Tier>=1)
    {
        P.Basis(Site,{1,0},0,true);
        const int Steps=Tier==2?10:4;
        for(int S=0;S<Block.Edge.Num();S++)
        {
            V A=Block.Edge[S],B=Block.Edge[(S+1)%Block.Edge.Num()];
            Fan(P,A,B,Steps,0x67584b,9,0);
            const auto& Way=On(R,(A+B)*.5,false);
            // A shared edge gets a single run of paint. Leave both sides
            // of station blocks clear for the embedded track.
            if(Tier==2 && Way.Rank>0 && Way.Normal.Y>0. && !HasTram(I,J) &&
                !HasTram(I-1,J) && !HasTram(I+1,J) && !HasTram(I,J+1) && !HasTram(I,J-1))
            {
                V X=(B-A).GetSafeNormal(),Y=Left(X);
                for(double T=8;T<(B-A).Size()-7;T+=4.1)
                {
                    V U=A+T*X-Y*.048;
                    P.Quad(Z(U,.026),Z(U+X*2.3,.026),Z(U+X*2.3+Y*.096,.026),Z(U+Y*.096,.026),0xd9b16c);
                }
            }
        }
        for(int S=0;S<Plan.Num();S++)
        {
            V A=Plan[S],B=Plan[(S+1)%Plan.Num()],C=Plan[(S+Plan.Num()-1)%Plan.Num()];
            V X=(B-A).GetSafeNormal(),Y=Left(X),Prev=(A-C).GetSafeNormal();
            const auto& Way=On(R,(A+B)*.5,true);
            auto Radius=[&](int Index)
            {
                V Q=Plan[Index];
                return FMath::Min(5.4,.24*FMath::Min((Q-Plan[(Index+1)%Plan.Num()]).Size(),(Q-Plan[(Index+Plan.Num()-1)%Plan.Num()]).Size()));
            };
            double L=Radius(S),End=Radius((S+1)%Plan.Num());
            V Start=A+X*L,Stop=B-X*End;
            int Panels=FMath::Max(1,FMath::RoundToInt((Stop-Start).Size()/11.4));
            auto Edge=[&](V U,V T)
            {
                Block.Kerbs.Add(U);
                Fan(P,U,T,Steps,Green?0x997357:((Salt%3)?0xb2734a:0xb28c6b),10,.14);
                P.Quad(Z(U,-.064),Z(T,-.064),Z(T,.141),Z(U,.141),0xb1a287,7);
            };
            V Last=A-Prev*L;
            for(int K=1;K<=6;K++)
            {
                double T=K/6.;
                V Curve=A-Prev*(L*(1-T)*(1-T))+X*(L*T*T);
                Edge(Last,Curve); Last=Curve;
            }
            double Len=(Stop-Start).Size()/Panels;
            int Portal=Way.Road<5 && (Stop-Start).Size()>27 && Dot(Way.Normal,V(1,1))>0 && Way.Id%3!=0 ? Panels/2 : -1;
            if(Tier==2 && (Stop-Start).Size()>12)
            {
                if(Portal<0 && Way.Rank>0 && !HasTram(I,J) && Salt%6!=1 && Way.Normal.Y>0.)
                {
                    Telegraph(P,Site+Start,X,(Stop-Start).Size(),Way.Id,Panels);
                    P.Basis(Site,{1,0},0,true);
                }
                V Lane=Site+Y*(Way.Walk-.53);
                const double Length=(Stop-Start).Size()-1.3;
                const int Sections=FMath::Max(1,FMath::RoundToInt(Length/16.));
                for(int Section=0;Section<Sections;++Section)
                    Block.Pavements.Emplace(Lane+Start+X*(1.1+Section*Length/Sections),
                                             Lane+Start+X*(.2+(Section+1)*Length/Sections));
            }
            for(int K=0;K<Panels;K++)
            {
                V U=Start+X*(K*Len),T=U+X*Len;
                Edge(U,T);
                if(Tier==2 && Len>=7)
                {
                    P.Basis(Site+(U+T)*.5,X,0,true);
                    if(K==Portal)
                    {
                        Block.Gates.Emplace(Site+(U+T)*.5-Y*Way.Road,X);
                        WaterGate(P,Way.Road,Way.Id,Tier);
                    }
                    else Kerb(P,Len,Way.Road,Way.Walk,Key(Salt,S,K),Way.Rank,K==0 && Panels>1);
                    P.Basis(Site,{1,0},0,true);
                }
            }
        }
    }
        // Every tram stop stands over a former metering pit. A few surviving
        // access plates on other streets expose the same collector network.
        if(Tier==2)
        {
            bool AtStop=Salt%9==0;
            AtStop|=HasTram(I,J);
            if(AtStop)
            {
                V Q=Landing(I,J);
                Block.Hatch=true;Block.Lid=Q;
                P.Basis(Q,{1,0},0,true);
                for(int S=0;S<24;S++)
                {
                    double T=S*UE_TWO_PI/24.,A=T+UE_TWO_PI/24.;
                    V D(FMath::Cos(T),FMath::Sin(T)),U(FMath::Cos(A),FMath::Sin(A));
                    P.Quad({0,0,.018},Z(D*.802,.018),Z(U*.802,.018),Z(U*.802,.018),0x25272b,1);
                    P.Quad(Z(D*.695,.027),Z(D*.834,.027),Z(U*.834,.027),Z(U*.695,.027),0xb67935,1);
                    if(S%2==0)P.Box(.754*D.X,.754*D.Y,.032,.059,.059,.026,0xeabd73,1);
                }
                for(int S=-5;S<=5;S++)
                {
                    double D=.117*S;
                    P.Box(D,0,.032,.065,2.*FMath::Sqrt(.461-D*D),.032,0x396565,1);
                }
                P.Box(0,0,.05,1.38,.36,.051,0x572719,1);
                P.Box(0,0,.078,.96,.041,.016,0xfabc60,1,.75);
                P.Basis(Site,{1,0},0,true);
            }
        }
    if(Green && Tier>=1)
    {
        P.Basis(Site,{1,0},0,true);
        double Radius=100.;
        for(auto& Route:R)Radius=FMath::Min(Radius,Route.Plane-Route.Road-Route.Walk-1.);
        Park(P,Salt,Tier,Radius);
        SpindleRows(P,R,Plan,Salt,Radius,I,J);
    }
    if(!Green && Tier>=1)
    {
        double Radius=21;
        for(auto& Wall:Block.Solid)
        {
            V A=Wall.Mid-Site;
            V Gap(FMath::Max(0.,FMath::Abs(Dot(A,Wall.X))-Wall.Half.X),
                  FMath::Max(0.,FMath::Abs(Dot(A,Left(Wall.X)))-Wall.Half.Y));
            Radius=FMath::Min(Radius,Gap.Size()-1.15);
        }
        for(auto& Route:R)Radius=FMath::Min(Radius,Route.Plane-Route.Road-Route.Walk-1.);
        P.Basis(Site,{1,0},0,true);
        if(Radius>=7.)CourtLife(P,Salt,Tier,Radius);
    }
    MeterHall(P,R,I,J,Salt);
    return true;
}
// Builds up to Most houses from Next on. True when the block's shape is complete.
static bool BuildLots(FPen& P,int I,int J,int& Next,int Most)
{
    FBrick& Block=P.BlockData;
    const int Tier=Block.LOD;
    for(int Stop=FMath::Min(Block.Lots.Num(),Next+Most);Next<Stop;Next++)
    {
        auto& Lot=Block.Lots[Next];
#if !UE_BUILD_SHIPPING
        if(Lot.Arcade>=4){ReedHouse(P,Lot,Tier);continue;}
        if(Lot.Arcade){AshBuilding(P,Lot,Tier);continue;}
#endif
        P.Basis(Lot.Front,Lot.X,.14+Height(Lot.Front));
        if(Tier>=1)P.Box(0,Lot.Depth*.5,-1.045,Lot.Width,Lot.Depth,2.11,0x545050,7);
        Facade(P,Lot,Tier);
    }
    if(Next<Block.Lots.Num())return false;
#if !UE_BUILD_SHIPPING
    if(Tier==2 && AshVisit())AshCivic(P,I,J);
#endif
    return true;
}
static void BuildBlock(FPen& P,int I,int J)
{
    int Next=0;
    if(BuildGround(P,I,J))BuildLots(P,I,J,Next,P.BlockData.Lots.Num());
}
// A detailed block on its way in, a share of it each frame. The block it replaces stays up until the new one can stand.
struct FHalfBuilt
{
    FIntPoint Which;
    V Site;
    FBrick Brick;
    FPen Pen{Brick};
    int Stage=0,NextLot=0,HeldExhibits=0,HeldCopper=0;
    // The pen and its bricks hold plain pointers, which memory clean-ups between frames do not see.
    TArray<TStrongObjectPtr<UObject>> Held;
    void Hold()
    {
        if(Pen.Placed)return;
        for(;HeldExhibits<Pen.Exhibits.Num();HeldExhibits++)Held.Emplace(Pen.Exhibits[HeldExhibits].Asset);
        for(;HeldCopper<Brick.Copper.Num();HeldCopper++)Held.Emplace(Brick.Copper[HeldCopper].Asset);
    }
};
static const TCHAR* Use(int I)
{
    static const TCHAR* Names[]={TEXT("Apartments"),TEXT("Arcade"),TEXT("Works"),TEXT("Offices"),TEXT("Infirmary"),TEXT("Playhouse"),TEXT("Market"),TEXT("Hotel")};
    return Names[I];
}
struct FStop{const TCHAR* Name;int I,J;};
static const FStop Stops[]={
    {TEXT("Kettle Mile"),0,0},{TEXT("Old Chimes"),-12,4},{TEXT("The Rushes"),-26,16},
    {TEXT("Cold Foundry"),-97,51},{TEXT("Tower Exchange"),-201,104},{TEXT("High Narrows"),-290,294},
    {TEXT("Crane Orchard"),-280,-294},{TEXT("The Nine Courts"),-111,-91},{TEXT("Glass Hill"),8,-78},
    {TEXT("Toll End"),137,-165},{TEXT("Westing Yard"),290,-292},{TEXT("Tern Gardens"),277,30},
    {TEXT("Blue Hospital"),288,294},{TEXT("Kiln Bank"),166,180},{TEXT("White Steps"),31,28},{TEXT("The Salt Apron"),294,-1}
};
constexpr int NumStops=UE_ARRAY_COUNT(Stops);
static bool HasTram(int I,int J)
{
    for(auto& S:Stops)if(S.I==I && S.J==J)return true;
    return false;
}
static V Landing(int I,int J)
{
    V S=Survey(I,J);
    auto Border=Footprint(Streets(I,J,S),false);
    // Choose a long frontage. The centre of the carriageway is reserved.
    double Best=0;V At=S;
    for(int K=0;K<Border.Num();K++)
    {
        V A=Border[K],B=Border[(K+1)%Border.Num()];
        if((B-A).Size()>Best){Best=(B-A).Size();At=(A+B)*.5+S;}
    }
    return At;
}
static int Closest(V A)
{
    int Pick=0;
    for(int I=1;I<NumStops;I++)
        if((A-Survey(Stops[I].I,Stops[I].J)).SizeSquared()<(A-Survey(Stops[Pick].I,Stops[Pick].J)).SizeSquared())Pick=I;
    return Pick;
}
static FString Street(V Point)
{
    const TCHAR* First[]={TEXT("Keel"),TEXT("Alum"),TEXT("Goose"),TEXT("Black"),TEXT("West"),TEXT("Coal"),TEXT("Silver"),TEXT("Crane"),TEXT("Mason"),TEXT("Thorn"),TEXT("Fen"),TEXT("Milk"),TEXT("Dun"),TEXT("Kettle"),TEXT("Salt"),TEXT("Church")};
    const TCHAR* End[]={TEXT("bank"),TEXT("minster"),TEXT("house"),TEXT("mouth"),TEXT("ton"),TEXT("brook"),TEXT("ridge"),TEXT("fall"),TEXT("wick"),TEXT("pool"),TEXT("haven"),TEXT("gate"),TEXT("well"),TEXT("bourne"),TEXT("worth"),TEXT("leigh")};
    int S=Key(FMath::FloorToInt(Point.X/177),FMath::FloorToInt(Point.Y/149));
    return FString(First[S%16])+End[(S/16)%16];
}
struct FService
{
    bool Active=false,Priority=false;
    int Kind=0,Person=-1;
    V A=V::ZeroVector,B=V::ZeroVector,Desk=V::ZeroVector,Roof=V::ZeroVector,Face=V(1,0),Position=V::ZeroVector;
    double RoofZ=0,Time=0,Period=16,Work=0;
    USceneComponent* Root=nullptr;
    UStaticMeshComponent* Body=nullptr;
    UPointLightComponent* Bounce=nullptr;
    UProceduralMeshComponent *Pipe=nullptr,*Float=nullptr;
    FServiceChassis Chassis;
    FWorksTrain Drive;
    // Rig physics handle (UTidePhysics) and the travel the last frame reached.
    int32 Rig=-1;
    double LastRun=0.;
};
#include "WellMeter.inl"
struct FRun
{
    TArray<FWellMeter> Meters;
    FWellMeter* AtWell()
    {
        if(Floor<0 || HoldLift || NearLift() || NearExit())return nullptr;
        const V Ahead=V(Look.Vector()).GetSafeNormal();
        for(auto& Meter:Meters)
        {
            const V D=V(Meter.Hub)-In;
            if(D.Y>.30 && D.Size()<=2.55 && Dot(D.GetSafeNormal(),Ahead)>.65 && Look.Pitch>-32.)return &Meter;
        }
        return nullptr;
    }
    ATidePawn* Pawn;
    TMap<FIntPoint,FBrick> Blocks;
    V Here=V::ZeroVector,Shift=V::ZeroVector,Last=V(1.e8,1.e8),In=V::ZeroVector;
    V CamMove=V::ZeroVector;
    FRotator Look=FRotator(6,0,0);
    FInside Room;
    FBrick Suite;
    TArray<UPointLightComponent*> Lights;
    FLot Home{};
    bool MapOpen=false,HoldLift=false;
    int Floor=-1,Pick=0,Destination=0;
    double Walk=0,Paces=0,Ground=0;     // Paces: footsteps, whole as a foot lands
    int Generated=0,Evicted=0;
    TPair<V,V> Paths[VeyResidents]{};
    double ErrandStops[VeyResidents]{};
    TSet<FString> Clippings;
    FString Report;
    double Receipt=0.;
    bool Deliberate=false;
    int Decision=0;
    bool Cab=false;
    double Throttle=0;
    float Chuff=0;
    int Chassis=0;
    explicit FRun(ATidePawn* Owner):Pawn(Owner){}
#include "StormRun.inl"
#include "ServiceRoutes.inl"
#include "ServiceRun.inl"
#include "WorksBench.inl"
#include "CopperCoachRun.inl"
#include "CopperRun.inl"
#include "CarillonRun.inl"
#include "SpindleRun.inl"
#if !UE_BUILD_SHIPPING
#include "ServiceTest.inl"
#include "ReedRun.inl"
#include "CastRun.inl"
#include "ExchangeRun.inl"
#include "BoroughCameraTest.inl"
#include "WardenStreet.inl"
#include "VesperFilm.inl"
#endif
    void ClearRoom()
    {
        ClearServices();
#if !UE_BUILD_SHIPPING
        for(auto* Layer:ShopClothes)Layer->DestroyComponent();
        ShopClothes.Reset();
        for(auto* Worker:ReedCast)Worker->DestroyComponent();
        if(Listener.IsValid())Listener->DestroyComponent();
        Listener.Reset();
        ReedCast.Reset();StampTime=0.;QueueDelay=-1.;
#endif
        for(auto& Meter:Meters)Meter.Clear();
        Meters.Reset();
        Suite.Retire();
        for(auto* Light:Lights)Light->DestroyComponent();
        Lights.Reset();Room=FInside();Suite=FBrick();
        Floor=-1;HoldLift=false;Deliberate=false;Receipt=0;
    }
    void Reset()
    {
#if !UE_BUILD_SHIPPING
        ClearWarden();
#endif
        ClearCoach();
        ClearRoom();
        Pawn->Sound->StormCall(nullptr);
        for(auto& Pair:Blocks)Pair.Value.Retire();
        Blocks.Reset();
    }
    static bool Within(const TArray<V>& Hull,V Offset)
    {
        for(int I=0;I<Hull.Num();I++)
            if(Dot(Offset-Hull[I],Left(Hull[(I+1)%Hull.Num()]-Hull[I]))<0)return false;
        return Hull.Num()>2;
    }
    bool OnWalk(V Q)const
    {
        for(auto& Pair:Blocks)
        {
            const FBrick& B=Pair.Value;
            if(B.LOD==2 && Within(B.Kerbs,Q-B.Site))return true;
        }
        return false;
    }
    bool Allowed(V Q,bool Indoors,bool Posts=true)const
    {
        if(!Indoors && !Cab && CoachBlocks(Q))return false;
#if !UE_BUILD_SHIPPING
        if(!Indoors && WardenBlocks(Q))return false;
#endif
        if(Indoors)
        {
            if(!Room.Bounds.IsInside(Q))return false;
            for(auto& Wall:Room.Walls)if(Wall.IsInside(Q))return false;
            return true;
        }
        if(FMath::Abs(Q.X)>East || FMath::Abs(Q.Y)>North)return false;
        for(auto& Pair:Blocks)
        {
            const FBrick& B=Pair.Value;
            if(B.LOD<1 || (B.Site-Q).SizeSquared()>156*156)continue;
            // A post is no thicker than 48 cm, and 22 cm of room for a walker is added on each side.
            for(auto& O:B.Solid)if(O.Contains(Q) && (Posts || O.Half.GetMax()>.46))return false;
        }
        return true;
    }
    TUniquePtr<FHalfBuilt> HalfBuilt;
    void DropHalfBuilt()
    {
        if(!HalfBuilt->Pen.Placed)
        {
            HalfBuilt->Brick.Mesh=HalfBuilt->Pen.Raw;
            HalfBuilt->Brick.Retire();
        }
        HalfBuilt.Reset();
    }
    // One share of the block on its way in, or all that is left of it once it is near or AtOnce.
    void CarryOn(bool AtOnce)
    {
        if(!HalfBuilt)return;
        auto& W=*HalfBuilt;
        auto* Live=Blocks.Find(W.Which);
        if(!Live || (W.Pen.Placed?Live->Mesh!=W.Pen.Raw:AtOnce)){DropHalfBuilt();return;}
        const bool Rest=AtOnce || (W.Site-Here).Size()<=120;
        static const bool Clocks=FParse::Param(FCommandLine::Get(),TEXT("PlaySpeed"));
        bool Done=false;
        do
        {
            const double Start=Clocks?FPlatformTime::Seconds():0.;
            int Phase=W.Stage;
            if(W.Stage==0)W.Stage=BuildGround(W.Pen,W.Which.X,W.Which.Y)?1:2;
            else if(W.Stage==1){if(BuildLots(W.Pen,W.Which.X,W.Which.Y,W.NextLot,2))W.Stage=2;}
            else if(!W.Pen.Placed)
            {
                Done=W.Pen.Finish(Pawn,Shift,true,true);
                if(W.Pen.Placed)
                {
                    Phase=3;
                    Swap(*Live,W.Brick);
                    W.Brick.Retire();
                    ++Generated;
#if !UE_BUILD_SHIPPING
                    if(Clocks)GPlaySpeedBurst=8;
#endif
                }
            }
            else
            {
                // The pen writes to W.Brick, so lend it the block that is standing.
                Phase=4;
                Swap(*Live,W.Brick);
                Done=W.Pen.Finish(Pawn,Shift,true,true);
                Swap(*Live,W.Brick);
            }
            W.Hold();
            if(Clocks)UE_LOG(LogTemp,Display,TEXT("PLAYSPEED spread %d %d step %d ms %.2f"),W.Which.X,W.Which.Y,Phase,(FPlatformTime::Seconds()-Start)*1000.);
        }
        while(Rest && !Done);
        if(Done)HalfBuilt.Reset();
    }
#if !UE_BUILD_SHIPPING
    // Speed runs: once a second, the shelves the player could see up close. They turn full within 28 m and are looked at
    // again after every 4 m of walking, so none may still be plain within 24 m.
    void ShelfCheck()
    {
        static const bool Clocks=FParse::Param(FCommandLine::Get(),TEXT("PlaySpeed"));
        static double Next=0.;
        const double Now=FPlatformTime::Seconds();
        if(!Clocks || Now<Next)return;
        Next=Now+1.;
        double Plain=1.e9,Full=1.e9;
        int Count=0;
        for(const auto& Pair:Blocks)for(const auto& Shelf:Pair.Value.Counters)
        {
            const double Away=(Shelf.Origin+Shelf.Axis*Shelf.X-Here).Size();
            if(Shelf.Close){Full=FMath::Min(Full,Away);++Count;}
            else Plain=FMath::Min(Plain,Away);
        }
        UE_LOG(LogTemp,Display,TEXT("PLAYSPEED shelves clock %.3f full %d nearest full %.1f nearest plain %.1f"),Now,Count,FMath::Min(Full,9999.),FMath::Min(Plain,9999.));
    }
#endif
    void Stream(bool Instant)
    {
        CarryOn(Instant);
#if !UE_BUILD_SHIPPING
        ShelfCheck();
#endif
        if(!Instant && (Last-Here).SizeSquared()<16)return;
        if(Instant || (Here-Shift).Size()>126.)
        {
            Shift=V(FMath::RoundToDouble(Here.X/100)*100,FMath::RoundToDouble(Here.Y/100)*100);
            for(auto& Pair:Blocks)Pair.Value.Mesh->SetRelativeLocation(Anchor+Z((Pair.Value.Site-Shift)*100.,0));
        }
        // A block is responsible for its own near surfaces and distant skyline.
        // Rebuild in order of proximity, bounded work per walking frame.
        TArray<TPair<double,FIntPoint>> Requests;
        int I=FMath::RoundToInt(Here.X/115.),J=FMath::RoundToInt(Here.Y/89.);
        for(int A=I-7;A<=I+7;A++)for(int B=J-9;B<=J+9;B++)
        {
            FIntPoint Which(A,B);
            double D=(Survey(A,B)-Here).Size();
            if(D>626)continue;
            auto* Old=Blocks.Find(Which);
            int Tier=D<155?2:D<345?1:0;
            if(Old && (Old->LOD==Tier || (Old->LOD>Tier && D<(Old->LOD==2?187:386))))continue;
            Requests.Emplace(D,Which);
        }
        Requests.Sort([](const auto& A,const auto& B){return A.Key<B.Key;});
        int Total=0;
        // -BlocksPerFrame=1..8 is for speed runs (Tools/OakumMotion/PlaySpeed.py). Blocks within 120 m are never put off.
        static const int Most=[]{int N=2;FParse::Value(FCommandLine::Get(),TEXT("BlocksPerFrame="),N);return FMath::Clamp(N,1,8);}();
        static const bool Spread=!FParse::Param(FCommandLine::Get(),TEXT("NoSpreadBlocks"));
        static const bool Timed=FParse::Param(FCommandLine::Get(),TEXT("PlaySpeed"));
        const double Began=Timed?FPlatformTime::Seconds():0.;
        for(auto& R:Requests)
        {
            // A detailed block still over 120 m away replaces its plainer self over several frames. -NoSpreadBlocks builds it in one.
            if(Spread && !Instant)
            {
                if(HalfBuilt && HalfBuilt->Which==R.Value)continue;
                if(R.Key>120 && R.Key<155 && Blocks.Contains(R.Value))
                {
                    if(!HalfBuilt)
                    {
                        HalfBuilt=MakeUnique<FHalfBuilt>();
                        HalfBuilt->Which=R.Value;
                        HalfBuilt->Site=HalfBuilt->Brick.Site=Survey(R.Value.X,R.Value.Y);
                        HalfBuilt->Brick.LOD=2;
                    }
                    continue;
                }
            }
            if(!Instant && Total>=Most && R.Key>120)break;
            const double Before=Timed?FPlatformTime::Seconds():0.;
            FBrick& B=Blocks.FindOrAdd(R.Value);
            B.Retire();
            B=FBrick();B.LOD=R.Key<155?2:R.Key<345?1:0;
            B.Site=Survey(R.Value.X,R.Value.Y);
            FPen Pen(B);
            const double Fresh=Timed?FPlatformTime::Seconds():0.;
            BuildBlock(Pen,R.Value.X,R.Value.Y);
            const double Drawn=Timed?FPlatformTime::Seconds():0.;
            Pen.Finish(Pawn,Shift,false,B.LOD==2);
            ++Generated;++Total;
            if(Timed && !Instant)UE_LOG(LogTemp,Display,TEXT("PLAYSPEED block %d %d lod %d away %.0f triangles %d ms %.2f retire %.2f shape %.2f sections %.2f register %.2f parts %.2f lights %d exhibits %d"),
                R.Value.X,R.Value.Y,B.LOD,R.Key,B.Count,(FPlatformTime::Seconds()-Before)*1000.,(Fresh-Before)*1000.,(Drawn-Fresh)*1000.,
                (Pen.Clocked[0]-Drawn)*1000.,(Pen.Clocked[1]-Pen.Clocked[0])*1000.,(Pen.Clocked[2]-Pen.Clocked[1])*1000.,B.BounceLights.Num(),B.Exhibits.Num());
        }
        if(Timed && !Instant && Total)UE_LOG(LogTemp,Display,TEXT("PLAYSPEED blocks %d of %d ms %.2f"),Total,Requests.Num(),(FPlatformTime::Seconds()-Began)*1000.);
        for(auto It=Blocks.CreateIterator();It;++It)
        {
            if((It.Value().Site-Here).SizeSquared()>658.*658.)
            {
                It.Value().Retire();It.RemoveCurrent();++Evicted;
            }
        }
        for(auto& Pair:Blocks){VeyRestock(Pair.Value,Pawn,Here);ServiceBells(Pair.Value);}
        if(Total==Requests.Num())Last=Here;
        if(Instant){Ground=Height(Here)+(OnWalk(Here)?.14:0);FocusStock(true);}
    }
    void Ride(int Address)
    {
        ClearRoom();MapOpen=false;
#if !UE_BUILD_SHIPPING
        StudyLens=0;EchoLife=0;
#endif
        Cab=false;Throttle=0;
        for(auto& Path:Paths)Path.Key=Path.Value=V::ZeroVector;
        Destination=Address;
        auto& Stop=Stops[Address];
        Here=Landing(Stop.I,Stop.J);
        V D=(Survey(Stop.I,Stop.J)-Here).GetSafeNormal();
        Look=FRotator(6,Z(D,0).Rotation().Yaw+57.,0);
        if(Address==15)Look=FRotator(3,0,0);
        CamMove=V::ZeroVector;
        Reset();Stream(true);
#if !UE_BUILD_SHIPPING
        if(!Address && AshVisit())
        {
            if(auto* Block=Blocks.Find(FIntPoint(0,0)))for(auto& L:Block->Lots)if(L.Arcade==2)
            {
                const V Into=Left(L.X);
                for(int N=0;N<8;N++)
                {
                    V Start=L.Front+L.X*4.6-Into*(10.7-N);
                    if(!Allowed(Start,false))continue;
                    Here=Start;Look=Z(L.Front-Here,1.56).Rotation();
                    Ground=Height(Here)+(OnWalk(Here)?.14:0.);
                    UE_LOG(LogTemp,Display,TEXT("TORRID ASH start %s"),*Here.ToString());
                    break;
                }
                break;
            }
        }
#endif
    }
#if !UE_BUILD_SHIPPING
    // Test the street thresholds and walk every public lift and return path.
    float StudyLens=0;
    bool Inspecting=false;
    int Readings=0,ListeningAt=-1;
    Z ReviewEye=Z::ZeroVector;
    FRotator ReviewAim=FRotator::ZeroRotator;
    float ReviewFov=0;
    FString EchoText;
    double EchoLife=0;
    void Visit(int Site)
    {
        if(Site>=5 && Site<=7)
        {
            ClearRoom();StudyLens=0;
            if(auto* Block=Blocks.Find(FIntPoint(0,0)))for(auto& L:Block->Lots)if(L.Arcade==Site-4)
            {
                Here=L.Front-Left(L.X)*1.54;
                UseDoor();
                Look=FRotator(-18,90,0);
                break;
            }
            return;
        }
        if(Site<0 || Site>4)return;
        const int StopList[]={0,1,8,3,15};
        StudyLens=0;EchoLife=0;
        if(Site==0){Ride(0);return;}
        ClearRoom();MapOpen=false;Cab=false;
        for(auto& Path:Paths)Path.Key=Path.Value=V::ZeroVector;
        Destination=StopList[Site];CamMove=V::ZeroVector;
        if(Site==4)AshDryView(Here,Look);
        else AshVantage(Site-1,Here,Look,StudyLens);
        Reset();Stream(true);
        UE_LOG(LogTemp,Display,TEXT("TORRID ASH visit %d clear %d"),Site,Allowed(Here,false)?1:0);
    }
    int ListeningPoint()const
    {
        if(Floor>=0 || Cab || MapOpen)return -1;
        for(int N=0;N<3;N++)if((Here-AshSites[N].Origin()).Size()<AshSites[N].Range+2.)return N+1;
        if((Here-FAshDrySite().At(7.48,2.86)).Size()<5.)return 4;
        if(const FBrick* B=Blocks.Find(FIntPoint(0,0)))
            for(const auto& L:B->Lots)if(L.Arcade==2 && (Here-L.Front).Size()<13.2)return 0;
        return -1;
    }
    void ListenToCity()
    {
        int Site=ListeningPoint();
        if(Site<0)return;
        const TCHAR* Testimony[]={
            TEXT("The spoon hangs still. Something inside the pipe has already knocked."),
            TEXT("The pilot cups a bowl. A girl has scratched out the word CHARITY and written WAGES."),
            TEXT("Behind the glass eye, a name turns on a paper drum. The pilot signed for eighteen cups."),
            TEXT("Seventeen knocks in the copper. The last comes through the wood."),
            TEXT("The stump is warm. A strand of white salt runs uphill through a cut in the root.")};
        Readings|=1<<Site;
        EchoText=Readings==31?TEXT("Eighteen cups. Seventeen on the books. The last still goes to a tree that died before you were born."):Testimony[Site];
        EchoLife=7.;
        Pawn->Sound->Cue(TEXT("PulseQuay"));
        UE_LOG(LogTemp,Display,TEXT("TORRID ASH listen %d mask %d"),Site,Readings);
    }
    bool CheckArcade()
    {
        auto* B=Blocks.Find(FIntPoint(0,0));
        if(!B || Floor!=-1)return false;
        const auto Start=Here;
        const auto Aim=Look;
        const double PaceBefore=Walk;
        int Checked=0;
        TArray<FLot> Shops;
        for(auto& L:B->Lots)if(L.Arcade && L.Arcade<4)Shops.Add(L);
        for(const auto& L:Shops)
        {
            const V Normal=Left(L.X);
            const V Threshold=L.Front-Normal*1.44;
            Here=L.Front-Normal*3.14;
            if(!Allowed(Here,false))return false;
            Step(Threshold-Here);
            if((Here-Threshold).Size()>.06 || !Door() || Door()->Seed!=L.Seed)return false;
            UseDoor();
            if(Floor!=0 || Home.Seed!=L.Seed)return false;
            for(int K=1;K<L.Floors;K++)
            {
                if(!Approach(Room.Lift)||!NearLift())return false;
                UseDoor();
                if(!HoldLift || Pick!=K)return false;
                UseDoor();
                if(Floor!=K || !Allowed(In,true))return false;
            }
            if(!Approach(Room.Exit) || !NearExit())return false;
            UseDoor();
            if(Floor!=0 || !Approach(Room.Exit) || !NearExit())return false;
            UseDoor();
            if(Floor!=-1 || (Here-Threshold).Size()>.06)return false;
            Checked+=L.Floors;
            UE_LOG(LogTemp,Display,TEXT("TORRID ASH checked %s %d levels"),*Address(L),L.Floors);
        }
        Here=Start;Look=Aim;Walk=PaceBefore;Ground=Height(Start)+(OnWalk(Start)?.14:0.);
        return Checked==9 && Shops.Num()==3;
    }

    // Camera blocking for the art review only. No terrain, props or actors
    // are composited into the screenshots after capture.
    void FrameArcade(int T)
    {
        const auto* Block=Blocks.Find(FIntPoint(0,0));
        if(!Block || Block->Lots.Num()<3 || Block->Lots[1].Arcade!=2)return;
        const auto& A=Block->Lots[1];
        const V Across=-A.X,Into=Left(A.X);
        auto At=[&](double X,double Y){return A.Front+Across*X+Into*Y;};
        auto Smooth=[](double X){X=FMath::Clamp(X,0.,1.);return X*X*(3.-2.*X);};
        V Spot,Focus;
        double Lift=0;
        if(T<96)
        {
            double K=Smooth(T/95.);
            Spot=At(-7.+3.35*K,-11.3+1.5*K);
            Focus=At(-1.8+3.5*K,0);
            Lift=3.75-K*1.37;
        }
        else if(T<312)
        {
            int Shop=(T-96)/72;
            double K=Smooth(((T-96)%72)/71.);
            double U=(Shop-1)*10.8-2.46;
            Spot=At(U-1.25+K*1.58,-3.4+K*1.3);
            Focus=At(U,-1.09);
            Lift=(Shop==0?1.19:Shop==1?1.10:1.22)+.14*(1.-K);
        }
        else
        {
            double K=Smooth((T-312.)/95.);
            Spot=At(-1.36+K*.36,-4.42+K*.84);
            Focus=At(.31,-2.32);
            Lift=.55+K*.07;
        }
        if(!Allowed(Spot,false))return;
        Here=Spot;Ground=Height(Here)+(OnWalk(Here)?.14:0.);
        Look=Z(Focus-Here,Height(A.Front)+.165+Lift-Ground-1.64).Rotation();
        if(T==0 || T==96 || T==168 || T==240 || T==312 || T==407)
            UE_LOG(LogTemp,Display,TEXT("TORRID ASH film %d position %s"),T,*Here.ToString());
    }
#endif
    FString Address(const FLot& L)const
    {
        return TradingName(L);
    }
    const FLot* Door(int Id=-1)const
    {
        const FLot* Answer=nullptr;
        double Best=2.66;
        for(const auto& Pair:Blocks)if(Pair.Value.LOD==2)
        for(const auto& L:Pair.Value.Lots)
        {
            double D=(L.Front-Here).Size();
            if(D>=Best || Dot(Here-L.Front,Left(L.X))>0 || (Id>=0 && Id!=L.Seed))continue;
            Answer=&L;Best=D;
        }
        return Answer;
    }
    // Indoor rooms reuse the same local coordinates. Tell the renderer
    // that the previous building's temporal history no longer applies.
    void ResetViewHistory()const
    {
        if(auto* Manager=UGameplayStatics::GetPlayerCameraManager(Pawn,0))
            Manager->SetGameCameraCutThisFrame();
    }
    void Enter(const FLot& L,int Level)
    {
        ResetViewHistory();
        Home=L;ClearRoom();Floor=(Level>=101 && Level<=104)?Level:FMath::Clamp(Level,0,L.Floors-1);
        Pawn->Sound->StormCall(nullptr);
        // The room reuses the street's local coordinates, so the hidden street
        // must stop occluding as well as drawing.
        for(auto& Pair:Blocks)
        {
            Pair.Value.Mesh->SetVisibility(false,true);
            if(Pair.Value.Occluder)Pair.Value.Occluder->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        }
        FPen Pen(Suite);Suite.LOD=2;
#if !UE_BUILD_SHIPPING
        if(Home.Arcade>=4)ReedFloor(Pen,Home,Floor,Room,Claim);
        else
#endif
        {if(Under())Below(Pen,Home,Floor-100,Room);else Interior(Pen,Home,Floor,Room);}
#if !UE_BUILD_SHIPPING
        if(Home.Arcade && Home.Arcade<4 && Floor==0)AshTrade(Pen,Room,Home.Arcade);
#endif
        Pen.Finish(Pawn,V::ZeroVector);
        Meters.Reserve(Room.WellSites.Num());
        for(const auto& Site:Room.WellSites)Meters.AddDefaulted_GetRef().Mount(Pawn,Suite,Site);
#if !UE_BUILD_SHIPPING
        if(Home.Arcade>=4 && Floor==0)
        {
            // Cool sky from the street, warm bounced light from the side windows.
            auto Soft=[&](Z Cm,FLinearColor Tint,float Power,float Radius,bool Shadows)
            {
                auto* Lobe=NewObject<UPointLightComponent>(Pawn);
                Lobe->SetupAttachment(Suite.Mesh);
                Lobe->SetRelativeLocation(Cm);
                Lobe->SetLightColor(Tint);Lobe->SetIntensity(Power);
                Lobe->SetSourceRadius(Radius);Lobe->SetAttenuationRadius(605);
                Lobe->SetCastShadows(Shadows);Lobe->RegisterComponent();Lights.Add(Lobe);
            };
            Soft(Z(167,206,234),FLinearColor(1,.87,.72),7300,67,true);
            Soft(Z(-206,238,200),FLinearColor(.68,.85,1.),5400,76,false);
            Soft(Z(-54,538,246),FLinearColor(1.,.66,.34),3900,46,false);
        }
        if(Floor==0 && Home.Arcade>=4){ReedPlayer(Home.Arcade==4?TEXT("Nib"):TEXT("Sedge"),1.42,4.54,165.);if(Home.Arcade==5){ReedPlayer(TEXT("Sef"),-1.57,4.45,195.);MountListener();}}
#endif
        if(!Under() && !(Home.Arcade>=4 && Floor==0))
        {
            // Window light gives each room a cool edge opposite the kerosene pendants.
            const V Dim=Room.Bounds.GetSize();
            const double X=Room.Bounds.Min.X+.78;
            for(int S:{0,1})
            {
                const double Y=Room.Bounds.Min.Y+Dim.Y*(S==0?.37:.68);
                auto* Window=NewObject<UPointLightComponent>(Pawn);
                Window->SetupAttachment(Suite.Mesh);
                Window->SetRelativeLocation(Z(S==0?X:X+Dim.X-1.56,Y,2.32)*100.);
                Window->SetCastShadows(false);Window->SetLightColor(FLinearColor(.54,.774,1.));
                Window->SetIntensityUnits(ELightUnits::Candelas);Window->SetIntensity(20.);
                Window->SetAttenuationRadius(728.);Window->SetSourceRadius(82.);
                Window->RegisterComponent();Lights.Add(Window);
            }
        }
        if(Room.CaseLight.IsSet())
        {
            // Short throw, over the display. A warm lamp should rake the
            // cast edges without washing out the cool sides of the hall.
            auto* CaseLamp=NewObject<UPointLightComponent>(Pawn);
            CaseLamp->SetupAttachment(Suite.Mesh);
            CaseLamp->SetRelativeLocation(Room.CaseLight.GetValue()*100.);
            CaseLamp->SetLightColor(Home.Kind==0?FLinearColor(.61f,.93f,1.f):FLinearColor(1.f,.61f,.31f));
            CaseLamp->SetIntensityUnits(ELightUnits::Candelas);
            CaseLamp->SetIntensity(Home.Kind==0?6.f:9.f);
            CaseLamp->SetSourceRadius(31.f);
            CaseLamp->SetSpecularScale(.26f);
            CaseLamp->SetAttenuationRadius(272.f);
            CaseLamp->SetCastShadows(false);
            CaseLamp->RegisterComponent();
            Lights.Add(CaseLamp);
        }
        int Pendant=0;
        for(Z A:Room.Lamps)
        {
            auto* Light=NewObject<UPointLightComponent>(Pawn);
            Light->SetupAttachment(Pawn->GetRootComponent());
            Light->SetRelativeLocation(Anchor+A*100);
            Light->SetCastShadows(!Under() && Pendant==0 && Home.Arcade<4);
            ++Pendant;
            Light->SetLightColor(FLinearColor(1,.69f,.43f));
            Light->SetIntensity(Under()?1140:1900);Light->SetAttenuationRadius(Under()?596:671);
            Light->SetSourceRadius(27);Light->RegisterComponent();
            Lights.Add(Light);
        }
        if(Floor==102)Room.Yaw=149;
        if(Floor==103)Room.Yaw=31;
        Pawn->HideWalkers();
        In=Room.Spawn;Look=FRotator(-3,Room.Yaw,0);
        CamMove=V::ZeroVector;
    }
    void Out()
    {
        ResetViewHistory();
        ClearRoom();
        for(auto& Pair:Blocks)
        {
            Pair.Value.Mesh->SetVisibility(true,true);
            if(Pair.Value.Occluder)Pair.Value.Occluder->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            if(Pair.Value.Storm)Pair.Value.Storm->Rest();
        }
        Look=FRotator(4,Z(-Left(Home.X),0).Rotation().Yaw,0);
        CamMove=V::ZeroVector;
    }
    bool CarFits(V At,double Yaw)const
    {
        V X=V(1,0).GetRotated(Yaw);
        for(int I=-2;I<=2;I++)for(int K:{-1,1})
        {
            V WheelAt=At+X*(I*.953)+Left(X)*(.96*K);
            if(!Allowed(WheelAt,false) || OnWalk(WheelAt))return false;
        }
        return true;
    }
    bool Dispatch()
    {
        if(Cab)return ParkCoach();
        if(Floor>=0 || MapOpen)return false;
        if(BoardParkedCoach())return true;
        double Best=8.1;
        V PickAt=Here;
        double Facing=Look.Yaw;
        for(auto& Pair:Blocks)if(Pair.Value.LOD==2)
        {
            auto& B=Pair.Value;
            for(int K=0;K<B.Edge.Num();K++)
            {
                V A=B.Site+B.Edge[K],D=B.Site+B.Edge[(K+1)%B.Edge.Num()]-A;
                double Len=D.Size();
                if(Len<8)continue;
                D/=Len;
                V Q=A+D*FMath::Clamp(Dot(Here-A,D),2.5,Len-2.5);
                double Range=(Q-Here).Size();
                double Heading=Z(D,0).Rotation().Yaw;
                if(Range<Best && CarFits(Q,Heading))
                {
                    Best=Range;PickAt=Q;
                    Facing=Heading+(Dot(D,V(1,0).GetRotated(Look.Yaw))<0?180:0);
                }
            }
        }
        if(Best>8.)return false;
        Here=PickAt;Look=FRotator(0,Facing,0);Ground=Height(Here);
        CamMove=V::ZeroVector;Throttle=0;Cab=true;Chassis=Closest(Here)%6;
        return true;
    }
    void Motor(double Dt,double Gas,double Wheel,bool Brake)
    {
        Throttle=FMath::FInterpConstantTo(Throttle,Brake?0.:Gas*(Gas>0?16.4:5.),Dt,Brake?20.:Gas==0?4.:7.);
        int N=FMath::Max(1,FMath::CeilToInt(FMath::Abs(Throttle)*Dt/.16));
        for(int K=0;K<N;K++)
        {
            double Yaw=FRotator::NormalizeAxis(Look.Yaw+Wheel*FMath::Clamp(Throttle*21.,-87.,87.)*Dt/N);
            V Next=Here+V(1,0).GetRotated(Yaw)*(Throttle*Dt/N);
            if(!CarFits(Next,Yaw)){Throttle=0;break;}
            Coach.Roll(Throttle*Dt/N,FMath::FindDeltaAngleDegrees(Look.Yaw,Yaw));Here=Next;Look.Yaw=Yaw;
        }
        Coach.Settle(Dt,Wheel,Throttle,Brake);
        Ground=Height(Here);Stream(false);
    }
    void Step(V Delta,bool Load=true)
    {
        V& Point=Floor<0?Here:In;
        int Count=FMath::Max(1,FMath::CeilToInt(Delta.Size()/.12));
        for(int I=0;I<Count;I++)
        {
            V Start=Point,D=Delta/double(Count);
            if(Allowed(Point+D,Floor>=0))Point+=D;
            else
            {
                for(V Axis:{V(1,0),V(0,1)})
                {
                    V Try=Point+Axis*Dot(Axis,D);
                    if(Allowed(Try,Floor>=0))Point=Try;
                }
            }
            Walk+=(Point-Start).Size();
        }
        if(Load && Floor<0)Stream(false);
    }
    bool Under()const{return Floor>=101 && Floor<=104;}
    FString ClueFlag(int Level)const{return FString::Printf(TEXT("drainfile%d"),Level-100);}
    bool Knows(int Level)const{return Clippings.Contains(ClueFlag(Level)) || Pawn->Has(ClueFlag(Level));}
    bool CompleteCase()const{return Knows(101)&&Knows(102)&&Knows(103)&&Knows(104);}
    bool AtCache()const{return Under() && (Room.Find-In).Size()<2.18;}
    bool AtGrate()const
    {
        if(Floor>=0 || Cab)return false;
        for(auto& Pair:Blocks)if(Pair.Value.LOD==2 && Pair.Value.Hatch && (Pair.Value.Lid-Here).Size()<2.5)return true;
        return false;
    }
    void Record()
    {
        auto Id=ClueFlag(Floor);
        if(!Pawn->Marks.IsEmpty())Pawn->Marks.Add(Id);
        Clippings.Add(Id);
        Report=Room.Clue;
        if(CompleteCase())
        {
            Report+=TEXT("    /    Four records agree. Return to the market counter to settle the account.");
            if(Floor==102 && !Settled())Deliberate=true;
        }
        Receipt=10;
    }
    bool Settled()const
    {
        return Pawn->Has(TEXT("drypublic")) || Pawn->Has(TEXT("drysecret")) || Decision!=0;
    }
    void Settle(bool Public)
    {
        Decision=Public?1:2;
        if(!Pawn->Marks.IsEmpty())Pawn->Marks.Add(Public?TEXT("drypublic"):TEXT("drysecret"));
        Deliberate=false;
        Report=Public?TEXT("You enter the ration claim under the names of the families below. The market stops paying the broker. The office now knows where they live."):
            TEXT("You file a repair order for a leaking collector. The families keep their hiding place. The broker still takes a cup from each delivery.");
        Receipt=12;Pawn->Checkpoint();
    }

    // Search actual room collision data at 10 cm spacing. Replay each step
    // with the player movement routine instead of skipping through walls.
    bool Approach(V Target,bool Touch=false)
    {
        const double StepSize=.1;
        const int Width=FMath::CeilToInt(Room.Bounds.GetSize().X/StepSize)+2;
        const int Rows=FMath::CeilToInt(Room.Bounds.GetSize().Y/StepSize)+2;
        const int Start=Width/2+Width*(Rows/2);
        const V Origin=In;
        auto WorldAt=[&](int I){return Origin+V(I%Width-Width/2,I/Width-Rows/2)*StepSize;};
        const V StartPos=Room.Bounds.Min;
        auto Cell=[&](V A){ V T=(A-StartPos)/StepSize;return int(FMath::RoundToInt(T.X)+Width*FMath::RoundToInt(T.Y));};
        int Initial=Cell(Origin);
        auto At=[&](int I){return WorldAt(Start)+V(I%Width-Initial%Width,I/Width-Initial/Width)*StepSize;};
        TArray<int> Open,Parents;Open.Add(Initial);Parents.Init(-1,Width*Rows);Parents[Initial]=Initial;
        for(int Index=0;Index<Open.Num();Index++)
        {
            int I=Open[Index];
            if((At(I)-Target).Size()<(Touch?1.54:1.35))
            {
                TArray<V> Track;
                for(int Id=I;Id!=Initial;Id=Parents[Id])Track.Add(At(Id));
                for(int Id=Track.Num()-1;Id>=0;Id--)
                {
                    Step(Track[Id]-In);
                    if((In-Track[Id]).Size()>.01)return false;
                }
                Look=Z(Target-In,-.32).Rotation();
                return true;
            }
            for(int Jump:{1,-1,Width,-Width})
            {
                int Next=I+Jump;
                if(Parents.IsValidIndex(Next) && Parents[Next]<0 && FMath::Abs(I%Width-Next%Width)<=1 && Allowed(At(Next),true))
                {Parents[Next]=I;Open.Add(Next);}
            }
        }
        return false;
    }
    bool NearLift()const{return Floor>=0 && (In-Room.Lift).Size()<=2.;}
    bool NearExit()const{return Floor>=0 && (In-Room.Exit).Size()<=2.;}
    void UseDoor()
    {
        if(auto* Meter=AtWell())
        {
            if(Meter->Age>=2.4)
            {
                Meter->Age=0.;
                Pawn->Sound->CueOn(TEXT("PortPiston"),Meter->Wheel);
            }
            return;
        }
#if !UE_BUILD_SHIPPING
        if(AtWorks() && !NearLift() && !NearExit()){Stamp();return;}
#endif
        if(Floor<0)
        {
            if(AtGrate())
            {
                FLot Access{};Access.X=V(1,0);Access.Seed=1031;
                Enter(Access,101);
            }
            else if(auto* L=Door())Enter(*L,0);
            else return;
        }
        else if(Under())
        {
            if(AtCache())
            {
                if(Floor==102 && Settled())
                {
                    bool Public=Decision==1 || Pawn->Has(TEXT("drypublic"));
                    Report=Public?TEXT("A public counter has replaced the broker. All eighteen names hang above the cups."):
                        TEXT("The repair order hangs where the names would be. The broker keeps his cut.");
                    Receipt=8.;
                }
                else Record();
            }
            else if(NearLift()){if(Floor==104)Out();else Enter(Home,Floor+1);}
            else if(NearExit()){if(Floor==101)Out();else Enter(Home,Floor-1);}
            else return;
        }
        else if(NearLift())
        {
            if(HoldLift)Enter(Home,Pick);
            else {HoldLift=true;Pick=(Floor+1)%Home.Floors;return;}
        }
        else if(NearExit())
        {
            if(Floor==0)Out();else Enter(Home,0);
        }
        else return;
        Pawn->Sound->Cue(TEXT("Lift"));Pawn->Checkpoint();
    }
};
}

#if !UE_BUILD_SHIPPING
bool TorridThroughLoupe(const ATidePawn* P)
{
    return P->Region && (P->Region->Watch || P->Region->Inspecting || P->Region->FilmStorm || P->Region->InspectKind>=0 || P->Region->CopperTest || P->Region->CastTest || P->Region->ExchangeVisit || P->Region->ExchangeProof);
}
// Review is invoked by the offscreen camera suite only. Sample the same
// placement in both paths, with the normal district lights and exposure.
void TorridReviewProp(ATidePawn* P,int N)
{
    using namespace VeyMetro;
    if(!P->Region)return;
    auto& R=*P->Region;
    R.ReviewFov=0;
    const TCHAR* Codes[]={TEXT("S08"),TEXT("S09"),TEXT("S11"),TEXT("S06"),TEXT("S04"),TEXT("S05"),
        TEXT("S01"),TEXT("S02"),TEXT("S03"),TEXT("A08"),TEXT("S10"),TEXT("S07")};
    if(N<0||N>=UE_ARRAY_COUNT(Codes))return;
    const int ReviewStops[]={1,2,3,4,-1,-1,0,-1,-1,5,6,7};
    if(ReviewStops[N]>=0)R.Visit(ReviewStops[N]);
    const FString ID(Codes[N]);
    auto Find=[&](const FBrick& Block)
    {
        auto* Local=Block.Review.Find(ID);
        if(!Local)return false;
        auto* Source=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Exhibits/SM_Vey_%s.SM_Vey_%s"),*ID,*ID));
        if(!Source)return false;
        const auto Box=Source->GetBounds();
        const Z Centre=Block.Mesh->GetComponentLocation()+Local->TransformPosition(Box.Origin);
        const Z Extent=Box.BoxExtent*Local->GetScale3D();
        const double Width=FMath::Max3(Extent.Y*3.10,Extent.Z*5.12,Extent.X*2.6);
        const double Range=FMath::Max(Width*.98,61.);
        const double Turn=N==4?-.7:N==5?.62:N==7?-.07:-.18;
        const Z Dir=Local->TransformVectorNoScale(Z(-1.,Turn,N==4?.72:N==5?.38:.17)).GetSafeNormal();
        R.ReviewEye=Centre+Dir*Range;
        R.ReviewAim=(Centre-R.ReviewEye).Rotation();
        R.ReviewFov=2.*FMath::RadiansToDegrees(FMath::Atan(.5*Width/Range));
        UE_LOG(LogTemp,Display,TEXT("TORRID REVIEW %s range %.1f fov %.1f"),*ID,Range,R.ReviewFov);
        return true;
    };
    if(R.Floor>=0 && Find(R.Suite))return;
    for(auto& Pair:R.Blocks)if(Find(Pair.Value))return;
    UE_LOG(LogTemp,Error,TEXT("TORRID REVIEW missing %s"),*ID);
}
void TorridCheckSites(ATidePawn* P,int N)
{
    if(!P->Region)return;
    auto& R=*P->Region;
    if(N>=5)R.Visit(N);
    if(N==0 && R.Readings==31)UE_LOG(LogTemp,Display,TEXT("TORRID ASH PASS five readings"));
}
void TorridFrameArcade(ATidePawn* P,int T){if(P->Region)P->Region->FrameArcade(T);}
#endif
#include "BoroughVisit.inl"
#include "StreetGuns.inl"
#include "BoroughWalkers.inl"
#include "Winders.inl"
