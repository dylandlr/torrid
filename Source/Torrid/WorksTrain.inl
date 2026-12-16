// Rigid links in shell coordinates. Blender and glTF use this same shaft
// travel table. Run the motor even when the housing hides the gear train.
struct FWorksTrain
{
    struct FLink
    {
        int32 Kind=0;
        TArray<FTransform> Track;
        UProceduralMeshComponent* Mesh=nullptr;
    };
    TArray<FLink> Links;
    Z Centre=Z::ZeroVector;
    double Radius=0,Phase=0,Velocity=0,Charge=1.;
    int Frames=0,Exterior=0,Internal=0;
    bool Detailed=false,Open=false,Failed=false;
    void Release()
    {
        for(auto& Link:Links)if(Link.Mesh)Link.Mesh->DestroyComponent();
        Links.Reset();Exterior=Internal=Frames=0;Detailed=Open=false;
    }
    bool Read(ATidePawn* Pawn,USceneComponent* Parent,int K,UMaterialInterface* Paint)
    {
        constexpr const TCHAR* Codes[]={TEXT("Dew"),TEXT("Sweep"),TEXT("Porter"),TEXT("Mole")};
        const FString Name=Codes[K];
        TArray<uint8> Data;
        if(!FFileHelper::LoadFileToArray(Data,*(FPaths::ProjectContentDir()/TEXT("Models/Works")/(Name+TEXT(".train")))))return false;
        FMemoryReader Stream(Data);
        int32 Version=0,Count=0;
        float Set[4];
        Stream<<Version<<Frames<<Count;
        Stream.Serialize(Set,sizeof(Set));
        if(Stream.IsError() || Version!=0x33304b57 || Frames!=240 || Count<4 || Count>96)return false;
        Centre=Z(Set[0],Set[1],Set[2]);Radius=Set[3];
        if(Centre.ContainsNaN() || !FMath::IsFinite(Radius) || Radius<5 || Radius>60)return false;
        for(int32 G=0;G<Count;++G)
        {
            int32 Kind=0,N=0,M=0,Movable=0;
            Stream<<Kind<<N<<M<<Movable;
            if(Stream.IsError() || Kind<0 || Kind>2 || N<3 || N>240000 || M<3 || M>600000 || M%3 ||
              (Movable!=0 && Movable!=1) || Stream.Tell()+68*N+4*M+Movable*40*(Frames+1)>Data.Num())return false;
            FLink& Link=Links.AddDefaulted_GetRef();Link.Kind=Kind;
            if(Kind==2)Internal+=M/3;else Exterior+=M/3;
            FBatch B;
            B.Points.Reserve(N);B.Normals.Reserve(N);B.Tangents.Reserve(N);
            B.UV.Reserve(N);B.Surface.Reserve(N);B.Light.Reserve(N);B.Colors.Reserve(N);
            for(int32 I=0;I<N;I++)
            {
                float Vtx[17];
                Stream.Serialize(Vtx,sizeof(Vtx));
                for(float X:Vtx)if(!FMath::IsFinite(X))return false;
                B.Points.Emplace(Vtx[0],Vtx[1],Vtx[2]);
                B.Normals.Emplace(Vtx[3],Vtx[4],Vtx[5]);
                B.UV.Emplace(Vtx[6],Vtx[7]);
                B.Tangents.Emplace(Z(Vtx[8],Vtx[9],Vtx[10]),Vtx[11]<0.f);
                B.Colors.Add(FLinearColor(Vtx[12],Vtx[13],Vtx[14]).ToFColor(false));
                B.Surface.Emplace(Vtx[15],Vtx[16]);B.Light.Emplace(0.,0.);
            }
            B.Indices.SetNumUninitialized(M);
            Stream.Serialize(B.Indices.GetData(),M*4);
            for(int32 Id:B.Indices)if(Id<0 || Id>=N)return false;
            if(Movable)
            {
                for(int32 I=0;I<=Frames;I++)
                {
                    float KeyFrame[10];Stream.Serialize(KeyFrame,sizeof(KeyFrame));
                    const FQuat Rot(KeyFrame[3],KeyFrame[4],KeyFrame[5],KeyFrame[6]);
                    if(!Rot.IsNormalized())return false;
                    const FTransform Item(Rot.GetNormalized(),Z(KeyFrame[0],KeyFrame[1],KeyFrame[2]),Z(KeyFrame[7],KeyFrame[8],KeyFrame[9]));
                    if(Item.ContainsNaN())return false;
                    Link.Track.Add(Item);
                }
                if(!Link.Track[0].Equals(Link.Track.Last(),.005))return false;
            }
            auto* C=NewObject<UProceduralMeshComponent>(Pawn);
            Link.Mesh=C;
            C->SetMobility(EComponentMobility::Movable);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCanEverAffectNavigation(false);C->SetCastShadow(Kind!=2);
            C->SetupAttachment(Parent);
            C->SetVisibility(false);
            C->SetMaterial(0,Kind==0?Paint:Pawn->BoroughMaterials[1].Get());
            C->CreateMeshSection(0,B.Points,B.Indices,B.Normals,B.UV,B.Surface,B.Light,{},B.Colors,B.Tangents,false);
            C->RegisterComponent();
        }
        if(Stream.IsError() || !Stream.AtEnd() || Internal<1000 || Exterior<49500)return false;
        UE_LOG(LogTemp,Display,TEXT("VEY movement %s exterior=%d internal=%d links=%d"),*Name,Exterior,Internal,Links.Num());
        return true;
    }
    void Motor(int K,double Seconds,double Work,double Motion)
    {
        constexpr double Governor[]={2.8,4.2,3.15,2.26};
        const int Steps=FMath::Max(1,FMath::CeilToInt(Seconds*240.));
        const double H=Seconds/Steps;
        constexpr double Ratios[]={1.,1.5,.5,2.};
        for(int I=0;I<Steps;++I)
        {
            const double Angle=Phase*Ratios[K];
            const double Load=.17*Work+.11*FMath::Square(FMath::Sin(Angle));
            const double Wind=.31+Motion*.29+Work*.73;
            const double Torque=Governor[K]*Wind*(.67+.33*Charge);
            Velocity=FMath::Max(0.,Velocity+(Torque-Velocity*(1.+Load))*H*8.);
            Charge=FMath::Clamp(Charge+H*((1.-Work)*.116-Velocity*.029),.11,1.);
            Phase=FMath::Fmod(Phase+Velocity*H,2.*UE_TWO_PI);
        }
    }
    void Pose(bool Near,bool Expose)
    {
        const bool Show=Near && !Links.IsEmpty();
        const double Frame=Frames*Phase/(2.*UE_TWO_PI);
        const int I=FMath::Clamp(FMath::FloorToInt(Frame),0,FMath::Max(0,Frames-1));
        for(auto& Link:Links)
        {
            const bool Draw=Show && (Link.Kind==2)==Expose;
            if(Link.Mesh->IsVisible()!=Draw)Link.Mesh->SetVisibility(Draw);
            if(!Show || Link.Track.IsEmpty())continue;
            FTransform X;
            X.Blend(Link.Track[I],Link.Track[I+1],float(Frame-I));
            Link.Mesh->SetRelativeTransform(X);
        }
        Detailed=Show;Open=Expose;
    }
};
