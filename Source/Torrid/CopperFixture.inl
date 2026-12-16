struct FCopperFixture
{
    FString Code;
    UStaticMesh* Asset=nullptr;
    FTransform Local;
    UStaticMeshComponent* Body=nullptr;
    UPointLightComponent* Fill=nullptr;
    UProceduralMeshComponent *Motion=nullptr,*Flow=nullptr;
    double Age=0.,Cycle=3.,Refresh=0.;
    int Detail=0;
    void Mount(ATidePawn* Pawn,UProceduralMeshComponent* Parent);
    void Tick(double Dt,bool Close);
    void Clear()
    {
        if(Motion)Motion->DestroyComponent();
        if(Flow)Flow->DestroyComponent();
        if(Fill)Fill->DestroyComponent();
        if(Body)Body->DestroyComponent();
        Motion=Flow=nullptr;Body=nullptr;Fill=nullptr;
    }
};
