#pragma once

// What the rest of the game calls to run the playable third-person view. The maths is in ThirdPerson.h, the state in
// ThirdPerson.cpp. Switched with F2, or with the right stick pressed while the left one is held in. -ThirdPerson starts in it.
#include "CoreMinimal.h"
#include "ThirdPerson.h"
#include "Templates/Function.h"

class ATidePawn;
class APlayerController;
class UPoseableMeshComponent;
class USceneComponent;
class UPrimitiveComponent;

namespace ThirdPerson
{
    // The gun being drawn this frame, from whoever plays its clips.
    struct FDrawn
    {
        FHeld Held;                    // Weapon, Load, Press, Kick, Rail, Raise, Worn
        bool Fired=false;              // a shot left this frame
        USceneComponent* Part=nullptr; // the gun's component, and what takes its mesh to X ahead and to its size
        FTransform Fix;
    };

    // Player input. True when the pad's press was meant for this and nothing else should hear it.
    bool Input(ATidePawn* P,APlayerController* PC);
    // Once a frame, with the player's own eye. Replaces it with the shoulder camera and answers true, or leaves it alone.
    // Free tells whether the camera may be at a point in the world, with street posts in the way or without.
    bool Camera(ATidePawn* P,FVector& At,FRotator& Angle,float& Fov,bool Indoors,TFunctionRef<bool(const FVector&,bool Posts)> Free);
    // The same for the court, the bell trial and the older streets, which have no region of their own.
    bool Camera(ATidePawn* P,FVector& At,FRotator& Angle,float& Fov);
    // Before Camera, each frame: a machine that walks the street. It is not drawn while it stands in the camera's way. People are found here.
    void Machine(ATidePawn* P,USceneComponent* Root,const UPrimitiveComponent* Shell);
    bool Showing(const ATidePawn* P);
    // After Camera, the player's own eye again, for whatever is drawn or aimed from it. Leaves both alone in first person.
    // Returns the degrees this view takes off the lens.
    float Sight(const ATidePawn* P,FVector& At,FRotator& Angle);
    // Places the gun in the character's hand: X ahead, Y right, as the gun's own frame. False in first person.
    bool Carry(ATidePawn* P,const FDrawn& Now,FTransform& World);
    // Shots, wakes and steam are worked out from the first-person muzzle. Lead tells how far the drawn one lies from it, and Aside is
    // what to add to a point a shot has reached after Flown centimetres, so that it leaves the gun and joins its real path. Zero in first person.
    void Lead(ATidePawn* P,const FVector& Off);
    FVector Aside(const ATidePawn* P,double Flown);
    bool Armed(const ATidePawn* P);
    // The body calls these. Ready once it is loaded, Stance for the way the hips face, Hold over the walk, Settle after every other layer that turns it, Refit after the one that resizes it.
    void Ready(ATidePawn* P);
    double Stance(const ATidePawn* P,double Sight,double Travel);
    void Hold(ATidePawn* P,UPoseableMeshComponent* Body,double Dt,double Heading,bool Glances);
    void Settle(ATidePawn* P,UPoseableMeshComponent* Body);
    // After a layer that resizes the finished body's bones (PlayerBuild.inl): the hands go back to what they hold. Changes nothing without one.
    void Refit(ATidePawn* P,UPoseableMeshComponent* Body);
}
