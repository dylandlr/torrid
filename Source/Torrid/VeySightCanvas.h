// Puts the crosshair of VeySight.h on the HUD's canvas. One Show a frame, from whichever screen is up.
#pragma once
#include "CoreMinimal.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "RenderUtils.h"
#include "VeySight.h"

namespace VeySight
{
    // -Sight=Water or -Sight=Mended starts with another design than The Last Drop.
    inline EKind Chosen()
    {
        FString Name;
        FParse::Value(FCommandLine::Get(),TEXT("-Sight="),Name);
        return Name==TEXT("Water")?EKind::Water:Name==TEXT("Mended")?EKind::Mended:EKind::Drop;
    }
    // CX, CY and Unit as in ATideHUD: the middle of the screen in HUD units, and pixels to a unit.
    // The swing and the sway come from the camera, so they are right in first and in third person.
    inline void Show(UCanvas* Canvas,const APlayerController* Viewer,float Unit,float CX,float CY,FInput Now)
    {
        if(!Canvas||!Viewer||!Viewer->GetWorld()||Unit<=0)return;
        static EKind Design=Chosen();
        static FSight Sight;
        static double Seen=-1,Faced=0,Changed=-9;
        static FVector Stood=FVector::ZeroVector;
        FVector Eye;FRotator Gaze;
        Viewer->GetPlayerViewPoint(Eye,Gaze);
        const double Clock=Viewer->GetWorld()->GetTimeSeconds(),Dt=Clock-Seen;
#if !UE_BUILD_SHIPPING
        // Slash goes through the three designs, to compare them in play. -SightTour=2 does it by itself every 2 s, for films.
        static float Every=0;
        if(Seen<0&&FParse::Value(FCommandLine::Get(),TEXT("-SightTour="),Every))Changed=Clock;
        if(Every>0&&Clock-Changed>=Every){Design=EKind((int32(Design)+1)%3);Changed=Clock;}
        if(Dt!=0&&Viewer->WasInputKeyJustPressed(EKeys::Slash)){Design=EKind((int32(Design)+1)%3);Changed=Clock;}
#endif
        if(Seen<0||Dt<0||Dt>.25)Sight=FSight(); // back from another screen: old shots are not news
        else if(Dt>1e-5)
        {
            Now.Speed=FVector::Dist2D(Eye,Stood)/Dt/446.; // cm/s, against the run
            if(Now.Speed>3)Now.Speed=0;                  // moved to another place, not walked
            Now.Turn=FMath::FindDeltaAngleDegrees(Faced,Gaze.Yaw)/Dt/180.;
        }
        Sight.Kind=Design;
        if(Seen<0||Dt!=0){Sight.Step(Dt>0&&Dt<=.25?Dt:0,Now);Seen=Clock;Stood=Eye;Faced=Gaze.Yaw;}

        TArray<FCanvasUVTri> Tris;Tris.Reserve(FSight::MostTriangles);
        auto Colour=[](const FDot& D)
        {
            FLinearColor C=FLinearColor::FromSRGBColor(FColor(uint8(D.Ink.R*255.f+.5f),uint8(D.Ink.G*255.f+.5f),uint8(D.Ink.B*255.f+.5f)));
            C.A=float(D.A);return C;
        };
        Sight.Draw(1./Unit,[&](const FDot& A,const FDot& B,const FDot& C)
        {
            FCanvasUVTri T;
            T.V0_Pos=FVector2D((CX+A.X)*Unit,(CY+A.Y)*Unit);
            T.V1_Pos=FVector2D((CX+B.X)*Unit,(CY+B.Y)*Unit);
            T.V2_Pos=FVector2D((CX+C.X)*Unit,(CY+C.Y)*Unit);
            T.V0_UV=T.V1_UV=T.V2_UV=FVector2D::ZeroVector;
            T.V0_Color=Colour(A);T.V1_Color=Colour(B);T.V2_Color=Colour(C);
            Tris.Add(T);
        });
        if(Tris.Num())
        {
            FCanvasTriangleItem Item(Tris,GWhiteTexture);
            Item.BlendMode=SE_BLEND_Translucent; // the soft edges are in the corners' alpha
            Canvas->DrawItem(Item);
        }
        if(Clock>=Changed&&Clock-Changed<1.6&&GEngine)
        {
            const TCHAR* Names[]={TEXT("The Last Drop"),TEXT("Still Water"),TEXT("Mended")};
            FCanvasTextItem Name(FVector2D(CX*Unit,(CY+70)*Unit),FText::FromString(Names[int32(Design)]),GEngine->GetMediumFont(),FLinearColor::White);
            Name.bCentreX=true;Name.EnableShadow(FLinearColor::Black);
            Canvas->DrawItem(Name);
        }
    }
}
