// The playable third-person view in the game: the key, the shoulder camera, and the gun in the character's hands.
//
// The rules never know about it. A shot still leaves along the player's own eye line, and the camera turns so that the
// crosshair lies on that line where it meets the target. The body is posed after the frame's guns are drawn, so a gun is
// drawn where the hand was and moved to where the hand is in Settle, before anything is rendered.
#include "ThirdPerson.h"
#include "ThirdPersonView.h"
#include "Tide.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkinnedMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/SkinnedAsset.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ProceduralMeshComponent.h"

#if !UE_BUILD_SHIPPING
bool TorridThroughLoupe(const ATidePawn* P);
#endif

namespace ThirdPerson
{
    namespace
    {
        // World and gun: X ahead, Y right in Unreal, X right, Y ahead here. The swap is its own inverse.
        V Swap(const FVector& A){return {A.Y,A.X,A.Z};}
        FVector Swap(const V& A){return FVector(A.Y,A.X,A.Z);}
        FTransform Swap(const M& A){return FTransform(FQuat(-A.R.Y,-A.R.X,-A.R.Z,A.R.W),Swap(A.T));}
        // The body component faces +Y with the character's right at -X.
        V Mirror(const FVector& A){return {-A.X,A.Y,A.Z};}
        FVector Mirror(const V& A){return FVector(-A.X,A.Y,A.Z);}
        M Mirror(const FTransform& A){const FQuat Q=A.GetRotation();return {{Q.X,-Q.Y,-Q.Z,Q.W},Mirror(A.GetTranslation())};}
        FTransform Mirror(const M& A){return FTransform(FQuat(A.R.X,-A.R.Y,-A.R.Z,A.R.W),Mirror(A.T));}

        constexpr double Speak=3.5;    // seconds a notice stays
        constexpr double Handle=7;     // cm from the middle of the blade's grip to the model's origin on the guard: FViewBlade::Middle
        constexpr float Recent=1.2f;   // seconds after a shot before a run lowers the gun

        struct FState
        {
            TWeakObjectPtr<ATidePawn> Owner;
            bool Wanted=FParse::Param(FCommandLine::Get(),TEXT("ThirdPerson"));
            bool Loaded=false;
            FCamera Eye;
            double Pitch=0,Yaw=0,Heading=0,Speed=0;
            FVector Trail=FVector::ZeroVector; // the body's place, seen from RiggerOrigin
            FVector Last=FVector::ZeroVector;FRotator Look=FRotator::ZeroRotator;float Lens=0;
            // The gun
            FDrawn Gun;TWeakObjectPtr<USceneComponent> Part;
            uint64 Drawn=0,Looked=0;   // frames
            double Wall=0;
            float Quiet=99;            // seconds since a shot
            double Up=0,Low=0;         // how far the hold is in, and how far a run has lowered the gun
            M InHand,Body;             // the gun against the right hand, and against the body
            bool Posed=false;
            FVector Off=FVector::ZeroVector; // from the first-person muzzle to the drawn one
            // Each hand as Settle left it, left and right: where it touches what it holds, and how much of it belongs to the gun
            struct FGrasp{FVector Wrist=FVector::ZeroVector,Touch=FVector::ZeroVector;FQuat Turn=FQuat::Identity;double Own=0;} Grasp[2];
            uint64 Settled=0;          // frame
            // The blade
            TWeakObjectPtr<USkeletalMeshComponent> Knife;FQuat Tip=FQuat::Identity; // the body's own, and the turn from its mesh to X ahead
            FSheath Sheath;uint64 Worn=0,Asked=0; // frames
            // The body
            TWeakObjectPtr<const USkinnedAsset> Shape;
            FRig Rig;TArray<FTransform> Rest;bool Fits=false;
            TWeakObjectPtr<const USkinnedAsset> Dressed;bool Thick=false; // wears the hands with a man's thickness
            // Who is left out of the picture because they stand in the camera's way
            struct FStander{TWeakObjectPtr<USceneComponent> Root;TWeakObjectPtr<const UPrimitiveComponent> Shell;bool Out=false;};
            TArray<FStander> People,Machines;  // characters with a skeleton, and what the street's works send out
            TArray<bool> Citizens;
            uint64 Counted=0,Swept=0;          // frames
        };
        FState& State(const ATidePawn* P)
        {
            static FState S;
            if(S.Owner.Get()!=P)
            {
                const bool Wanted=S.Wanted;
                S=FState();S.Wanted=Wanted;S.Owner=const_cast<ATidePawn*>(P);
            }
            return S;
        }
        bool Trial(const ATidePawn* P){return P->Bell.Active&&P->Bell.Result==0;}
        // Only where the character is drawn and every weapon in hand has a grip. Elsewhere the player keeps their own eyes.
        bool Fitting(const ATidePawn* P,const FState& S)
        {
            bool On=S.Wanted&&S.Loaded&&P->State==EPage::Walk&&!P->bCamera&&!P->bInventory&&!P->bFilm&&!P->Driving()&&!P->Sailing();
            On=On&&!P->bMarket&&!P->bVault&&!P->bDeck&&(!Trial(P)||SteamGun::Loads(P->Bell.Weapon));
#if !UE_BUILD_SHIPPING
            On=On&&!TorridThroughLoupe(P);
#endif
            return On;
        }
        // Centimetres along the line of fire to what the player is aiming at. All the targets ahead count, the nearer the line
        // the more, so the picture does not twitch as they cross. With none, the wall behind.
        double Depth(ATidePawn* P,FState& S,const FVector& From,const FVector& Way)
        {
            if(!Trial(P))return Plain;
            double Sum=0,Shares=0;
            auto Add=[&](const FVector& Mark)
            {
                const FVector D=Mark-From;const double Along=D.Dot(Way);
                if(Along<50)return;
                const double Miss=(D-Way*Along).Size();
                if(Miss>Along)return;
                const double Weight=1/(Miss*Miss+900);
                Sum+=Weight/Along;Shares+=Weight;
            };
            if(P->Bell.Street){for(const auto& Mark:P->Bell.Cicadas)if(Mark.Up)Add(Mark.At);}
            else for(const auto& Moth:P->Bell.Moths)if(Moth.Health>0)Add(Moth.At);
            if(Shares>0)return Shares/Sum;
            // The wall moves little from frame to frame and is dear to look for.
            if(GFrameCounter>=S.Looked+6||S.Wall<=0)
            {
                FVector Spot,Face;
                S.Looked=GFrameCounter;S.Wall=P->ShotWall(From,From+Way*Far,Spot,Face)?FMath::Max(1.,(Spot-From).Dot(Way)):Far;
            }
            return S.Wall;
        }
        bool Measure(FState& S,const USkinnedAsset* Mesh)
        {
            if(S.Shape.Get()==Mesh)return S.Fits;
            S.Shape=Mesh;S.Fits=false;S.Rig=FRig();
            const FReferenceSkeleton& Ref=Mesh->GetRefSkeleton();
            if(Ref.GetNum()>Most){UE_LOG(LogTemp,Error,TEXT("TORRID THIRD %d bones, room for %d"),Ref.GetNum(),Most);return false;}
            S.Rest=Ref.GetRefBonePose();
            S.Rig.Count=S.Rest.Num();
            for(int32 I=0;I<S.Rest.Num();++I)
            {
                const int32 Up=Ref.GetParentIndex(I);
                S.Rig.Parent[I]=Up;
                if(Up!=INDEX_NONE)S.Rest[I]=S.Rest[I]*S.Rest[Up];
                S.Rig.Joint[I]=Mirror(S.Rest[I].GetTranslation());
            }
            bool All=true;
            auto Find=[&](const FString& Name)
            {
                const int32 I=Ref.FindBoneIndex(FName(*Name));
                if(I==INDEX_NONE){All=false;UE_LOG(LogTemp,Error,TEXT("TORRID THIRD the body has no bone %s"),*Name);}
                return I;
            };
            S.Rig.Spine=Find(TEXT("spine"));S.Rig.Chest=Find(TEXT("chest"));S.Rig.Neck=Find(TEXT("neck"));S.Rig.Head=Find(TEXT("head"));
            // The mesh names its sides as a viewer sees them. Go by where the hand is.
            const int32 HandL=Find(TEXT("hand_L"));
            if(!All)return false;
            const bool Swapped=S.Rig.Joint[HandL].X>0;
            const TCHAR* const Palms[]={TEXT("index"),TEXT("middle"),TEXT("ring"),TEXT("pinky")};
            for(int32 Side=0;Side<2;++Side)
            {
                const TCHAR* const End=(Side==1)==Swapped?TEXT("_L"):TEXT("_R");
                FRig::FSide& Arm=S.Rig.Side[Side];
                Arm.Upper=Find(FString(TEXT("upper"))+End);Arm.Lower=Find(FString(TEXT("lower"))+End);Arm.Hand=Find(FString(TEXT("hand"))+End);
                for(int32 I=0;I<4;++I)Arm.Palm[I]=Find(FString(TEXT("meta_"))+Palms[I]+End);
                for(int32 D=0;D<5;++D)for(int32 J=0;J<3;++J)Arm.Digit[D][J]=Find(FString::Printf(TEXT("digit%d_%d%s"),D,J,End));
            }
            if(!All)return false;
            S.Rig.Measure();S.Fits=true;
            UE_LOG(LogTemp,Display,TEXT("TORRID THIRD body fitted, %d bones"),S.Rig.Count);
            return true;
        }
        // Every bone against its parent, back to the component.
        void Whole(const UPoseableMeshComponent* Body,TArray<FTransform>& Out)
        {
            const FReferenceSkeleton& Ref=Body->GetSkinnedAsset()->GetRefSkeleton();
            Out=Body->BoneSpaceTransforms;
            for(int32 I=0;I<Out.Num();++I)
                if(const int32 Up=Ref.GetParentIndex(I);Up!=INDEX_NONE)Out[I]=Out[I]*Out[Up];
        }
        // Turns stay the same whatever the axes are called, as long as nobody mixes them with the mirrored ones.
        V Raw(const FVector& A){return {A.X,A.Y,A.Z};}
        Q Raw(const FQuat& A){return {A.X,A.Y,A.Z,A.W};}
        FQuat Raw(const Q& A){return FQuat(A.X,A.Y,A.Z,A.W);}
        // Where a hand touches what it holds: the right one across the knuckles, the left one, which pinches, at the first finger's last joint.
        FVector Touching(const FState& S,const TArray<FTransform>& Now,int32 Side)
        {
            const auto& Arm=S.Rig.Side[Side];
            if(Side==0)return Now[Arm.Digit[1][2]].GetTranslation();
            FVector Sum=FVector::ZeroVector;
            for(int32 D=1;D<5;++D)Sum=Sum+Now[Arm.Digit[D][0]].GetTranslation();
            return Sum*.25;
        }
        // Where the body stands. A body that sets off or stops with real steps is up to 17 cm behind the game's own position.
        FTransform Standing(const ATidePawn* P,const FState& S){return FTransform(FRotator(0.,S.Heading,0.),P->RiggerOrigin+S.Trail);}
        // The player's blade a second time, for the body's hand: the first one hangs on the first-person arms, in their own lens. ViewBlade.inl
        // has chosen the model and checked its size. Without that one there is none here either.
        USkeletalMeshComponent* Knife(ATidePawn* P,FState& S)
        {
            if(S.Knife.IsValid()||(S.Asked&&GFrameCounter<S.Asked+60))return S.Knife.Get();
            S.Asked=GFrameCounter;
            TArray<USkeletalMeshComponent*> All;P->GetComponents(All);
            USkeletalMesh* Mesh=nullptr;
            for(USkeletalMeshComponent* C:All)if(C->GetName()==TEXT("WorkshopBlade"))Mesh=C->GetSkeletalMeshAsset();
            if(!Mesh)return nullptr;
            // The import may have turned it. The blade is far longer than the handle, so the box tells which way the tip points.
            const FBox Box=Mesh->GetImportedBounds().GetBox();
            const bool Side=Box.GetSize().Y>Box.GetSize().X;
            const double Way=(Side?90.:0.)+((Side?Box.Max.Y>-Box.Min.Y:Box.Max.X>-Box.Min.X)?0.:180.),Half=-Way*Pi/360.;
            S.Tip=FQuat(0.,0.,FMath::Sin(Half),FMath::Cos(Half));
            auto* Made=NewObject<USkeletalMeshComponent>(P,TEXT("BodyBlade"));
            Made->SetupAttachment(P->GetRootComponent());
            Made->SetSkeletalMesh(Mesh);
            Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Made->SetGenerateOverlapEvents(false);
            Made->SetCanEverAffectNavigation(false);
            Made->SetVisibility(false);
            Made->RegisterComponent();
            Made->SetComponentTickEnabled(false); // nothing on it moves. Settle carries it with the hand
            S.Knife=Made;
            UE_LOG(LogTemp,Display,TEXT("TORRID THIRD blade fitted, tip %.0f degrees round"),Way);
            return Made;
        }
        void HideKnife(FState& S){if(auto* C=S.Knife.Get();C&&C->IsVisible())C->SetVisibility(false);}
        // Not drawn for the player, whatever their own animation says about being visible. The shadow stays.
        void Draw(UPrimitiveComponent* C,bool Out){C->SetOwnerNoSee(Out);C->SetCastHiddenShadow(Out);}
        void Draw(USceneComponent* Root,bool Out)
        {
            TArray<USceneComponent*> Parts;Root->GetChildrenComponents(true,Parts);Parts.Add(Root);
            for(USceneComponent* One:Parts)if(auto* C=Cast<UPrimitiveComponent>(One))Draw(C,Out);
        }
        void DrawCitizen(ATidePawn* P,int32 I,bool Out)
        {
            // Pil1 and Pil10 must never share a prefix. The islands' people are the Bays, Greater Vey's winders the Wins.
            for(const TCHAR* const Kind:{TEXT("Pil"),TEXT("Bay"),TEXT("Win")})
            {
                const FString Id=FString(Kind)+FString::FromInt(I);
                for(auto& Pair:P->Shapes)
                    if(Pair.Value&&Pair.Key.StartsWith(Id)&&Pair.Key.Len()>Id.Len()&&!FChar::IsDigit(Pair.Key[Id.Len()]))Draw(Pair.Value.Get(),Out);
            }
        }
        // Everyone back in the picture, and the body's blade out of it.
        void Return(ATidePawn* P,FState& S)
        {
            HideKnife(S);
            for(int32 I=0;I<S.Citizens.Num();++I)if(S.Citizens[I]){DrawCitizen(P,I,false);S.Citizens[I]=false;}
            for(auto* List:{&S.People,&S.Machines})for(auto& One:*List)
            {
                if(One.Out&&One.Root.IsValid())Draw(One.Root.Get(),false);
                One.Out=false;
            }
        }
        // Leaves out whoever stands between the camera and the character, or so near the camera that they fill the picture.
        void Sweep(ATidePawn* P,FState& S,const FVector& At,const FVector& Way)
        {
            S.Swept=GFrameCounter;
            const V Eye=Swap(At),Dir=Swap(Way),Middle=Swap(P->RiggerOrigin+FVector(0.,0.,130.));
            S.Citizens.SetNumZeroed(P->StreetPeople.Num());
            for(int32 I=0;I<S.Citizens.Num();++I)
            {
                const FVector Head=P->StreetPeople[I]; // between the eyes
                const bool Out=InTheWay({Swap(Head-FVector(0.,0.,162.)),Head.Z+18.,25.},Eye,Middle,Dir,S.Citizens[I]);
                if(Out!=S.Citizens[I]){DrawCitizen(P,I,Out);S.Citizens[I]=Out;}
            }
            if(!S.Counted||GFrameCounter>=S.Counted+30)
            {
                S.Counted=GFrameCounter;
                TArray<USkeletalMeshComponent*> All;P->GetComponents(All);
                S.People.RemoveAll([](const FState::FStander& One){return !One.Root.IsValid();});
                for(USkeletalMeshComponent* C:All)
                    if(!C->LeaderPoseComponent.IsValid()&&!S.People.ContainsByPredicate([C](const FState::FStander& One){return One.Root.Get()==C;}))
                        S.People.Add({C,C});
            }
            auto Sort=[&](FState::FStander& One,double Least,double Widest,bool Hollow)
            {
                USceneComponent* Root=One.Root.Get();const UPrimitiveComponent* Shell=One.Shell.Get();
                if(!Root||!Shell)return;
                const FBoxSphereBounds& Box=Shell->Bounds;
                const double Tall=Box.BoxExtent.Z*2.;
                // Guns and hands are not tall enough to be somebody, and the character's own layers stand where the character does.
                bool Out=(Hollow||Shell->IsVisible())&&Tall>Least&&Tall<420.&&FVector::Dist2D(Root->GetComponentLocation(),P->RiggerOrigin)>40.;
                if(Out)
                {
                    const FBody Body{Swap(FVector(Box.Origin.X,Box.Origin.Y,Box.Origin.Z-Box.BoxExtent.Z)),Box.Origin.Z+Box.BoxExtent.Z,
                        FMath::Clamp(FMath::Min(Box.BoxExtent.X,Box.BoxExtent.Y),18.,Widest)};
                    Out=InTheWay(Body,Eye,Middle,Dir,One.Out);
                }
                if(Out!=One.Out){Draw(Root,Out);One.Out=Out;}
            };
            for(auto& One:S.People)Sort(One,120.,28.,false);
            for(auto& One:S.Machines)Sort(One,60.,60.,true); // near by, a machine hides its shell and shows its moving parts instead
        }
        void Leave(ATidePawn* P,FState& S)
        {
            Return(P,S);
            S.Eye.Woken=false;S.Up=S.Low=0;S.Posed=false;S.Trail=FVector::ZeroVector;
            if(P->RiggerView==View)P->RiggerView=0;
        }
    }

    bool Input(ATidePawn* P,APlayerController* PC)
    {
        FState& S=State(P);
        // Whatever took the camera away did not ask. Nobody may stay out of its picture.
        if(S.Swept&&GFrameCounter>S.Swept+1){S.Swept=0;Return(P,S);}
        const bool Pad=PC->IsInputKeyDown(EKeys::Gamepad_LeftThumbstick)&&PC->WasInputKeyJustPressed(EKeys::Gamepad_RightThumbstick);
        if((!Pad&&!PC->WasInputKeyJustPressed(EKeys::F2))||P->State!=EPage::Walk||P->bFilm||P->bCamera)return false;
        if(!S.Loaded)
        {
            S.Wanted=false;
            P->Notification=TEXT("Third person needs the full character, which this launch leaves out.");P->NotifyTime=Speak;
            return Pad;
        }
        // From one of the older test cameras the key comes here first.
        S.Wanted=!S.Wanted||(P->RiggerView!=View&&P->RiggerView!=0);
        if(S.Wanted)P->RiggerView=0;
        else Leave(P,S);
        return Pad;
    }
    void Ready(ATidePawn* P){State(P).Loaded=true;}
    bool Showing(const ATidePawn* P){return P->RiggerView==View;}
    void Machine(ATidePawn* P,USceneComponent* Root,const UPrimitiveComponent* Shell)
    {
        FState& S=State(P);
        if(!Root||!Shell)return;
        S.Machines.RemoveAll([](const FState::FStander& One){return !One.Root.IsValid();});
        if(!S.Machines.ContainsByPredicate([Root](const FState::FStander& One){return One.Root.Get()==Root;}))S.Machines.Add({Root,Shell});
    }
    float Sight(const ATidePawn* P,FVector& At,FRotator& Angle)
    {
        if(!Showing(P))return 0;
        const FState& S=State(P);
        At=S.Last;Angle=S.Look;return S.Lens;
    }
    bool Armed(const ATidePawn* P){return Showing(P)&&Trial(P)&&SteamGun::Loads(P->Bell.Weapon);}

    bool Camera(ATidePawn* P,FVector& At,FRotator& Angle,float& Fov,bool Indoors,TFunctionRef<bool(const FVector&,bool Posts)> Free)
    {
        FState& S=State(P);
        const double Dt=P->GetWorld()->GetDeltaSeconds();
        const double Pace=Dt>0?FVector::Dist2D(At,S.Last)/Dt:0;
        S.Speed=Pace<2000?Pace:0;S.Last=At;
        // F6 may have moved on to one of the older test cameras. Leave it there until it comes round again.
        if(!Fitting(P,S)||(P->RiggerView!=View&&P->RiggerView!=0)){Leave(P,S);return false;}
        const FRotator Look=P->Region?Angle:P->View;
        S.Pitch=FRotator::NormalizeAxis(Look.Pitch);S.Yaw=Look.Yaw;
        FLook L;
        L.Dt=Dt;L.Eye=Swap(At);L.Pitch=S.Pitch;L.Yaw=S.Yaw;
        // The street may rise behind the player.
        const FVector Behind=P->RiggerOrigin-FRotator(0.,S.Yaw,0.).Vector()*170.;
        L.Floor=FMath::Max(P->RiggerOrigin.Z,P->RiggerFloorZ(Behind));
        if(Indoors)L.Ceiling=P->RiggerOrigin.Z+(P->Region?330.:285.);
        L.Gun=Trial(P);
        L.Rush=FMath::SmoothStep(320.,500.,S.Speed);
        L.Depth=Depth(P,S,At,Look.Vector());
        L.Still=P->Prefs[3]!=0;
        const FShot Shot=S.Eye.Step(L,[&](const V& From,const V& Step,double Reach,bool Posts)
        {
            const FVector A=Swap(From),Way=Swap(Step);
            constexpr double Stride=12;
            double Clear=0;
            while(Clear<Reach)
            {
                const double Next=FMath::Min(Reach,Clear+Stride);
                if(!Free(A+Way*Next,Posts))
                {
                    double Open=Clear,Wall=Next;
                    for(int32 I=0;I<4;++I){const double Mid=.5*(Open+Wall);(Free(A+Way*Mid,Posts)?Open:Wall)=Mid;}
                    return Open;
                }
                Clear=Next;
            }
            return Reach;
        });
        // Backed into a corner the head would fill the picture. Look out of the character's own eyes until there is room.
        if(Shot.Close){Return(P,S);P->RiggerView=0;S.Posed=false;return false;}
        P->RiggerView=View;S.Look=Look;S.Lens=float(Shot.Fov);
        // Recoil, blows and dodges. The sway of a walking head stays with first person.
        const FRotator Shake=Trial(P)?(Angle-Look).GetNormalized():FRotator::ZeroRotator;
        At=Swap(Shot.At);
        Angle=FRotator(Shot.Pitch+Shake.Pitch,Shot.Yaw+Shake.Yaw,Shake.Roll);
        Fov+=Shot.Fov;
#if !UE_BUILD_SHIPPING
        // Films only: -ThirdOrbit=90 looks at the body from its right side, 180 from the front. Nothing else changes.
        static const float Orbit=[]{float Round=-1;FParse::Value(FCommandLine::Get(),TEXT("ThirdOrbit="),Round);return Round;}();
        if(Orbit>=0)
        {
            const FVector Middle=P->RiggerOrigin+FVector(0.,0.,122.);
            Angle=FRotator(-4.,S.Yaw-double(Orbit),0.);
            At=Middle-Angle.Vector()*265.;
            // -ThirdNear=110 is a close-up of the gun and both hands, from that many centimetres. 225 round is the front left, where the reloading hand is.
            static const float Reach=[]{float Span=0;FParse::Value(FCommandLine::Get(),TEXT("ThirdNear="),Span);return Span;}();
            // With -ThirdAim=82 as well, a close-up at that height over the feet instead: his hanging hands.
            static const float Height=[]{float Up=0;FParse::Value(FCommandLine::Get(),TEXT("ThirdAim="),Up);return Up;}();
            if(Reach>0)At=P->RiggerOrigin+FRotator(0.,S.Yaw,0.).Vector()*(Height>0?0.:42.)+FVector(0.,0.,Height>0?double(Height):138.)-Angle.Vector()*double(Reach);
        }
#endif
        Sweep(P,S,At,Angle.Vector());
        return true;
    }
    bool Camera(ATidePawn* P,FVector& At,FRotator& Angle,float& Fov)
    {
        // Crouching lowers the eye, not the ground.
        const FVector Eye=P->Position;
        P->RiggerOrigin=FVector(Eye.X,Eye.Y,Eye.Z+P->Quiet*47.-167.);
        P->RiggerYaw=P->View.Yaw;
        FVector Seat=Eye;
        const bool On=Camera(P,Seat,Angle,Fov,P->bCity&&P->Upstairs(),[P](const FVector& Spot,bool)
        {
            const FVector2D Flat(Spot);
            if(P->bCity)return P->StreetMove(Flat,Flat).Equals(Flat,.1);
            return Flat.X>-1800.&&Flat.X<1010.&&FMath::Abs(Flat.Y)<1250.; // the court is open to its rails
        });
        P->RiggerGrounded=On;
        if(On)At=Seat;
        return On;
    }

    bool Carry(ATidePawn* P,const FDrawn& Now,FTransform& World)
    {
        FState& S=State(P);
        S.Quiet=Now.Fired?0:FMath::Min(99.f,S.Quiet+P->GetWorld()->GetDeltaSeconds());
        if(!Showing(P))return false;
        S.Gun=Now;S.Part=Now.Part;S.Drawn=GFrameCounter;
        if(!S.Posed)
        {
            // The first frame, before the body has been posed with it.
            S.Heading=S.Yaw;S.Body=ThirdPerson::Gun(Now.Held,S.Pitch,0,S.Low);
        }
        World=Swap(S.Body)*Standing(P,S);
        return true;
    }
    void Lead(ATidePawn* P,const FVector& Off){State(P).Off=Off;}
    FVector Aside(const ATidePawn* P,double Flown){return Armed(P)?State(P).Off*Join(Flown):FVector::ZeroVector;}
    double Stance(const ATidePawn* P,double Sight,double Travel){return Armed(P)?Hips(Sight,Travel):Travel;}

    void Hold(ATidePawn* P,UPoseableMeshComponent* Body,double Dt,double Heading,bool Glances)
    {
        FState& S=State(P);
        S.Heading=Heading;
        const bool Held=Armed(P)&&S.Drawn==GFrameCounter&&S.Part.IsValid();
        S.Grasp[0].Own=S.Grasp[1].Own=0;
        const double Step=FMath::Clamp(Dt,0.,.1);
        // The blade is out when it is in first person, and never beside a gun. Coming from first person it is simply there.
        const bool Gunned=Held||S.Up>0||P->Bell.Active,Fresh=!S.Worn||GFrameCounter>S.Worn+1;
        if(Showing(P))S.Worn=GFrameCounter;
        S.Sheath.Step(!Gunned&&Showing(P)&&ViewHands::Player().Blade&&Knife(P,S),Step,Gunned||Fresh||!Showing(P));
        if(!Held&&S.Up<=0&&S.Sheath.Idle()){S.Posed=false;return;}
        if(!Body||!Body->GetSkinnedAsset()||!Measure(S,Body->GetSkinnedAsset())||Body->BoneSpaceTransforms.Num()!=S.Rig.Count){S.Posed=false;S.Sheath=FSheath();return;}
        S.Up=FMath::Clamp(S.Up+(Held?1:-1)*Step/.2,0.,1.);
        // A run lowers the gun slowly and a shot brings it up at once.
        const bool Down=S.Speed>400&&S.Quiet>Recent;
        S.Low+=((Down?1:0)-S.Low)*(1-FMath::Exp(-(Down?6.:22.)*Step));

        TArray<FTransform> Now;Whole(Body,Now);
        M Move[Most];
        for(int32 I=0;I<S.Rig.Count;++I)Move[I]=Mirror(S.Rest[I].Inverse()*Now[I]);
        const double Twist=FMath::FindDeltaAngleDegrees(Heading,S.Yaw);
        FResult R;
        if(S.Sheath.Idle())R=ThirdPerson::Hold(S.Rig,Move,S.Gun.Held,S.Pitch,Twist,S.Low,FMath::SmoothStep(0.,1.,S.Up),
            Glances?.56*FMath::Clamp(Twist,-20.,20.):0.);
        else Bear(S.Rig,Move,S.Sheath.Shut(),S.Sheath.Tuck(),Handle);
        for(int32 I=0;I<S.Rig.Count;++I)
        {
            const FVector Scale=Now[I].GetScale3D();
            Now[I]=S.Rest[I]*Mirror(Move[I]);
            Now[I].SetScale3D(Scale);
            const int32 Up=S.Rig.Parent[I];
            Body->BoneSpaceTransforms[I]=Up<0?Now[I]:Now[I].GetRelativeTransform(Now[Up]);
        }
        S.InHand=Move[S.Rig.Side[1].Hand].Back()*R.Gun;
        S.Posed=Held;
        S.Grasp[1].Own=S.Sheath.Idle()?FMath::SmoothStep(0.,1.,S.Up):0.;
        S.Grasp[0].Own=S.Grasp[1].Own*LeftOwned(S.Gun.Held);
    }
    void Settle(ATidePawn* P,UPoseableMeshComponent* Body)
    {
        FState& S=State(P);
        S.Trail=Body?Body->GetComponentLocation()-P->RiggerOrigin:FVector::ZeroVector;
        USceneComponent* Part=S.Part.Get();
        const bool Aimed=S.Posed&&Part&&Showing(P)&&S.Drawn==GFrameCounter;
        auto* Edge=S.Knife.Get();
        const bool Bare=Edge&&S.Sheath.Has&&S.Worn==GFrameCounter&&S.Fits&&Showing(P);
        if(Edge&&Edge->IsVisible()!=Bare)Edge->SetVisibility(Bare);
        if(!S.Fits||(!Aimed&&!Bare&&S.Grasp[1].Own<=0))return; // an arm on its way back from the gun is still held
        TArray<FTransform> Now;Whole(Body,Now);
        for(int32 Side=0;Side<2;++Side)
        {
            const FTransform& Is=Now[S.Rig.Side[Side].Hand];
            S.Grasp[Side].Wrist=Is.GetTranslation();S.Grasp[Side].Turn=Is.GetRotation();S.Grasp[Side].Touch=Touching(S,Now,Side);
        }
        S.Settled=GFrameCounter;
        const auto& Right=S.Rig.Side[1];
        const M Hand=Mirror(S.Rest[Right.Hand].Inverse()*Now[Right.Hand]);
        if(Bare)Edge->SetWorldTransform(FTransform(S.Tip)*Swap(Hand*Hilted(Right.Limb,Handle))*Standing(P,S));
        if(!Aimed)return;
        S.Body=Hand*S.InHand;
        Part->SetWorldTransform(FTransform(S.Gun.Fix)*Swap(S.Body)*Standing(P,S));
    }
    void Refit(ATidePawn* P,UPoseableMeshComponent* Body)
    {
        FState& S=State(P);
        if(!S.Fits||S.Settled!=GFrameCounter||!Body)return; // the first frame is number 0, before anything is fitted
        TArray<FTransform> Now;Whole(Body,Now);
        const auto& Right=S.Rig.Side[1];
        const FVector Moved=Now[Right.Hand].GetTranslation()-S.Grasp[1].Wrist;
        if(Moved.Size()<1e-3&&(Touching(S,Now,1)-S.Grasp[1].Touch).Size()<1e-3)return;
        const FReferenceSkeleton& Ref=Body->GetSkinnedAsset()->GetRefSkeleton();
        if(S.Dressed.Get()!=Body->GetSkinnedAsset())
        {
            S.Dressed=Body->GetSkinnedAsset();S.Thick=false;
            TArray<USkeletalMeshComponent*> All;P->GetComponents(All);
            for(USkeletalMeshComponent* C:All)if(const auto* Mesh=C->GetSkeletalMeshAsset();Mesh&&Mesh->GetName()==TEXT("SK_Rigger_BodyHands"))S.Thick=true;
            UE_LOG(LogTemp,Display,TEXT("TORRID THIRD holds for the %s hands"),S.Thick?TEXT("thick"):TEXT("thin"));
        }
        for(int32 Side=0;Side<2;++Side)
        {
            const auto& Arm=S.Rig.Side[Side];const auto& G=S.Grasp[Side];
            if(G.Own<=0)continue;
            const FEase& Give=Eased(S.Gun.Held.Weapon,Side==1);
            FQuat Laid=G.Turn;FVector Shift=FVector::ZeroVector;
            if(S.Thick)
            {
                const FQuat Rest=S.Rest[Arm.Hand].GetRotation();
                const V By{Give.Turn[0],Give.Turn[1],Give.Turn[2]};
                Shift=(G.Turn*Rest.Inverse()).RotateVector(Mirror(V{Give.Move[0],Give.Move[1],Give.Move[2]}));
                Laid=G.Turn*Rest.Inverse()*Mirror(M{SteamGun::About(By,SteamGun::Size(By)),{}}).GetRotation()*Rest;
                Q Joints[5][3];Loosen(Arm.Limb,Side==1,Give,G.Own,Joints);
                for(int32 D=0;D<5;++D)for(int32 J=0;J<3;++J)
                {
                    const int32 I=Arm.Digit[D][J];const FQuat Own=S.Rest[I].GetRotation();
                    auto& Bone=Body->BoneSpaceTransforms[I];
                    Bone.SetRotation(Bone.GetRotation()*(Own.Inverse()*Mirror(M{Joints[D][J],{}}).GetRotation()*Own));
                }
            }
            // The gun stays where it is aimed. A larger hand touches it at the same place, so its wrist stands further off.
            const FTransform Hand=Now[Arm.Hand];
            const FQuat Kept=Raw(SteamGun::Mix({Raw(Hand.GetRotation()),{}},{Raw(Laid),{}},G.Own).R);
            const FVector Touch=Touching(S,Now,Side)-Hand.GetTranslation();
            const FVector Goal=G.Touch+Shift-Laid.RotateVector(Hand.GetRotation().Inverse().RotateVector(Touch));
            const V Shoulder=Raw(Now[Arm.Upper].GetTranslation()),Elbow=Raw(Now[Arm.Lower].GetTranslation()),Root=Raw(Hand.GetTranslation());
            const FMend R=Mend(Shoulder,Elbow,Root,Root+(Raw(Goal)-Root)*G.Own);
            // Only turns change, so the resized lengths and widths stay.
            const FQuat Upper=Raw(Unit(R.Upper*Raw(Now[Arm.Upper].GetRotation()))),Lower=Raw(Unit(R.Lower*Raw(Now[Arm.Lower].GetRotation())));
            const int32 Collar=Ref.GetParentIndex(Arm.Upper);
            auto Set=[Body](int32 I,const FQuat& To,const FQuat& Up){Body->BoneSpaceTransforms[I].SetRotation(Up.Inverse()*To);};
            Set(Arm.Upper,Upper,Now[Collar].GetRotation());Set(Arm.Lower,Lower,Upper);Set(Arm.Hand,Kept,Lower);
        }
        auto* Edge=S.Knife.Get();
        if(!Edge||!Edge->IsVisible())return;
        // The blade has no aim to keep. It goes with the hand, and lies against the larger palm.
        const FTransform Hand=Now[Right.Hand];
        const FVector Touch=Touching(S,Now,1)-Hand.GetTranslation();
        const FVector Was=Hand.GetRotation().RotateVector(S.Grasp[1].Turn.Inverse().RotateVector(S.Grasp[1].Touch-S.Grasp[1].Wrist));
        const FTransform Bare(Hand.GetRotation(),Hand.GetTranslation()+Touch-Was);
        Edge->SetWorldTransform(FTransform(S.Tip)*Swap(Mirror(S.Rest[Right.Hand].Inverse()*Bare)*Hilted(Right.Limb,Handle))*Standing(P,S));
    }
}
