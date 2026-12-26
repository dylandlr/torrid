#pragma once

// Everything a steam gun shows besides its metal: the moving liquids, the pulse in the Black Lacquer's cracks, the
// steam at the muzzle, a shot's wake, and what it leaves where it lands. The gun's own code calls two functions.
#include "CoreMinimal.h"

class ATidePawn;
class USkeletalMeshComponent;

struct FGunLook
{
    USkeletalMeshComponent* Gun=nullptr;
    FQuat Fix=FQuat::Identity; // turns the imported mesh so that its muzzle points along X
    int32 Slot=0;
    int32 Left=0;              // shots to show, as SteamGun::Marks gives them
    int32 Fired=0;             // shots used from this clip or hopper, counting the one just fired
    double Shot=9;             // s since the last shot
    double Reload=-1;          // s into the reload clip, below 0 when not reloading
    double Clock=0;
    float Dt=0;
};
// After the gun is posed. False if the content is not there; the gun then keeps its own still liquids.
bool TorridGunFX(ATidePawn* P,const FGunLook& Look);
// Once a frame during the trial, also while no gun is up, so steam and splashes finish.
void TorridGunAir(ATidePawn* P,float Dt);
