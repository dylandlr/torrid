#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "ThawCart.h"
#include "ThawCartAnim.generated.h"

class USkeletalMesh;

/** The worker's side of UThawCartAnim: writes the bones the game thread has worked out. */
USTRUCT()
struct FThawCartAnimProxy : public FAnimInstanceProxy
{
    GENERATED_BODY()

    FThawCartAnimProxy() = default;
    explicit FThawCartAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

    virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
    virtual bool Evaluate(FPoseContext& Output) override;

private:
    /** By the mesh's own bone numbers; the cart's bones only. */
    TMap<int32, FTransform> Local;
};

/** Poses the ice porter's thaw cart from FThawCart. Game thread only. */
UCLASS(Transient, NotBlueprintable)
class UThawCartAnim : public UAnimInstance
{
    GENERATED_BODY()

public:
    /** Reads where the bones rest. False if the mesh is not the cart this code was written for. */
    bool Bind(const USkeletalMesh* Mesh);
    void Show(const FThawCart& Cart);
    /** The bar may come out of the import at either end: how far the component has to be turned to have it at -Y. */
    double Yaw() const { return Side > 0. ? 180. : 0.; }

    TMap<int32, FTransform> Local;

protected:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;

private:
    double Side = 1.;
    int32 Number[FThawCart::Bones] = {};
    /** Each bone at rest in the component, and its parent the other way. */
    FTransform Rest[FThawCart::Bones], FromParent[FThawCart::Bones];
};
