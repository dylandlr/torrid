// Included in VeyHands. The fitted Oakum head is shared across the open
// and Vesper outfits. Its visible mesh can change without changing anchors.
#pragma once
struct FWardenHair
{
    TWeakObjectPtr<UMeshComponent> Hair;
    FTransform EyeToHead=FTransform::Identity;
    int32 Bone=INDEX_NONE;
    int32 Frames=0;
    bool Attempted=false, Visible=false, Reset=true, Stress=false;
    double Age=0.;
    FVector Wind=FVector::ZeroVector;
    void Show(UPoseableMeshComponent* Body,bool ShowHair);
    void Pose(UPoseableMeshComponent* Body,bool Rebase,double Dt);
};
