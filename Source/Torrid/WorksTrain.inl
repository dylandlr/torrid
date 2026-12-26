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
    // One link as it comes out of the file, with no engine objects, so a worker thread can make it.
    struct FPart
    {
        int32 Kind=0;
        TArray<FTransform> Track;
        FBatch B;
    };
    struct FFile
    {
        TArray<FPart> Parts;
        Z Centre=Z::ZeroVector;
        double Radius=0;
        int Frames=0,Exterior=0,Internal=0;
        bool Good=false;
    };
    using FFilePtr=TSharedPtr<FFile,ESPMode::ThreadSafe>;
    TArray<FLink> Links;
    // Only while the machine comes in bit by bit: the file being read, then the links that are ready but not drawn yet.
    TSharedPtr<TFuture<FFilePtr>> Reading;
    FFilePtr Ready;
    TArray<FLink> Waiting;
    Z Centre=Z::ZeroVector;
    double Radius=0,Phase=0,Velocity=0,Charge=1.;
    int Frames=0,Exterior=0,Internal=0;
    bool Detailed=false,Open=false,Failed=false;
    void Release()
    {
        for(auto& Link:Links)if(Link.Mesh)Link.Mesh->DestroyComponent();
        for(auto& Link:Waiting)if(Link.Mesh)Link.Mesh->DestroyComponent();
        Waiting.Reset();Ready.Reset();Reading.Reset();
        Links.Reset();Exterior=Internal=Frames=0;Detailed=Open=false;
    }
    static FString NameOf(int K)
    {
        constexpr const TCHAR* Codes[]={TEXT("Dew"),TEXT("Sweep"),TEXT("Porter"),TEXT("Mole")};
        return Codes[K];
    }
    // Split a link into meshes of at most 40,000 points, since registering a mesh copies all of it in one frame.
    static void Split(FPart&& Whole,TArray<FPart>& Out)
    {
        constexpr int32 Most=40000;
        const FBatch& W=Whole.B;
        if(W.Points.Num()<=Most){Out.Add(MoveTemp(Whole));return;}
        TArray<int32> Where;
        for(int32 I=0;I<W.Indices.Num();)
        {
            FPart& Piece=Out.AddDefaulted_GetRef();
            Piece.Kind=Whole.Kind;Piece.Track=Whole.Track;
            FBatch& B=Piece.B;
            Where.Init(INDEX_NONE,W.Points.Num());
            for(;I<W.Indices.Num() && B.Points.Num()+3<=Most;I+=3)for(int32 C=0;C<3;++C)
            {
                const int32 From=W.Indices[I+C];
                if(Where[From]==INDEX_NONE)
                {
                    Where[From]=B.Points.Add(W.Points[From]);
                    B.Normals.Add(W.Normals[From]);B.Tangents.Add(W.Tangents[From]);
                    B.UV.Add(W.UV[From]);B.Surface.Add(W.Surface[From]);B.Light.Add(W.Light[From]);B.Colors.Add(W.Colors[From]);
                }
                B.Indices.Add(Where[From]);
            }
        }
    }
    // Touches no engine objects: safe on a worker thread.
    static FFilePtr Parse(const FString& Path,bool InPieces)
    {
        FFilePtr Made=MakeShared<FFile,ESPMode::ThreadSafe>();
        FFile& R=*Made;
        TArray<uint8> Data;
        if(!FFileHelper::LoadFileToArray(Data,*Path))return Made;
        FMemoryReader Stream(Data);
        int32 Version=0,Count=0;
        float Set[4];
        Stream<<Version<<R.Frames<<Count;
        Stream.Serialize(Set,sizeof(Set));
        if(Stream.IsError() || Version!=0x33304b57 || R.Frames!=240 || Count<4 || Count>96)return Made;
        R.Centre=Z(Set[0],Set[1],Set[2]);R.Radius=Set[3];
        if(R.Centre.ContainsNaN() || !FMath::IsFinite(R.Radius) || R.Radius<5 || R.Radius>60)return Made;
        for(int32 G=0;G<Count;++G)
        {
            int32 Kind=0,N=0,M=0,Movable=0;
            Stream<<Kind<<N<<M<<Movable;
            if(Stream.IsError() || Kind<0 || Kind>2 || N<3 || N>240000 || M<3 || M>600000 || M%3 ||
              (Movable!=0 && Movable!=1) || Stream.Tell()+68*N+4*M+Movable*40*(R.Frames+1)>Data.Num())return Made;
            FPart Link;Link.Kind=Kind;
            if(Kind==2)R.Internal+=M/3;else R.Exterior+=M/3;
            FBatch& B=Link.B;
            B.Points.Reserve(N);B.Normals.Reserve(N);B.Tangents.Reserve(N);
            B.UV.Reserve(N);B.Surface.Reserve(N);B.Light.Reserve(N);B.Colors.Reserve(N);
            for(int32 I=0;I<N;I++)
            {
                float Vtx[17];
                Stream.Serialize(Vtx,sizeof(Vtx));
                for(float X:Vtx)if(!FMath::IsFinite(X))return Made;
                B.Points.Emplace(Vtx[0],Vtx[1],Vtx[2]);
                B.Normals.Emplace(Vtx[3],Vtx[4],Vtx[5]);
                B.UV.Emplace(Vtx[6],Vtx[7]);
                B.Tangents.Emplace(Z(Vtx[8],Vtx[9],Vtx[10]),Vtx[11]<0.f);
                B.Colors.Add(FLinearColor(Vtx[12],Vtx[13],Vtx[14]).ToFColor(false));
                B.Surface.Emplace(Vtx[15],Vtx[16]);B.Light.Emplace(0.,0.);
            }
            B.Indices.SetNumUninitialized(M);
            Stream.Serialize(B.Indices.GetData(),M*4);
            for(int32 Id:B.Indices)if(Id<0 || Id>=N)return Made;
            if(Movable)
            {
                for(int32 I=0;I<=R.Frames;I++)
                {
                    float KeyFrame[10];Stream.Serialize(KeyFrame,sizeof(KeyFrame));
                    const FQuat Rot(KeyFrame[3],KeyFrame[4],KeyFrame[5],KeyFrame[6]);
                    if(!Rot.IsNormalized())return Made;
                    const FTransform Item(Rot.GetNormalized(),Z(KeyFrame[0],KeyFrame[1],KeyFrame[2]),Z(KeyFrame[7],KeyFrame[8],KeyFrame[9]));
                    if(Item.ContainsNaN())return Made;
                    Link.Track.Add(Item);
                }
                if(!Link.Track[0].Equals(Link.Track.Last(),.005))return Made;
            }
            if(InPieces)Split(MoveTemp(Link),R.Parts);else R.Parts.Add(MoveTemp(Link));
        }
        R.Good=!Stream.IsError() && Stream.AtEnd() && R.Internal>=1000 && R.Exterior>=49500;
        return Made;
    }
    // Early: registered now and shown later. A hidden mesh is only handed to the renderer when it is shown, all in that one
    // frame, so an outer link is visible from the start behind a 1 cm draw distance instead.
    static FLink Raise(FPart& Part,ATidePawn* Pawn,USceneComponent* Parent,UMaterialInterface* Paint,bool Early)
    {
        FLink Link;Link.Kind=Part.Kind;Link.Track=MoveTemp(Part.Track);
        const FBatch& B=Part.B;
        auto* C=NewObject<UProceduralMeshComponent>(Pawn);
        Link.Mesh=C;
        C->SetMobility(EComponentMobility::Movable);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCanEverAffectNavigation(false);C->SetCastShadow(Link.Kind!=2);
        C->SetupAttachment(Parent);
        if(Early && Link.Kind!=2)C->SetCullDistance(1.f);
        else C->SetVisibility(false);
        C->SetMaterial(0,Link.Kind==0?Paint:Pawn->BoroughMaterials[1].Get());
        C->CreateMeshSection(0,B.Points,B.Indices,B.Normals,B.UV,B.Surface,B.Light,{},B.Colors,B.Tangents,false);
        C->RegisterComponent();
        return Link;
    }
    void Take(const FFile& R,int K)
    {
        Frames=R.Frames;Centre=R.Centre;Radius=R.Radius;Exterior=R.Exterior;Internal=R.Internal;
        UE_LOG(LogTemp,Display,TEXT("VEY movement %s exterior=%d internal=%d links=%d"),*NameOf(K),Exterior,Internal,Links.Num());
    }
    // Load the machine. AtOnce: all of it in this call. Otherwise a worker thread reads the file, then each call makes one
    // mesh, and the machine appears in one piece after the last. False only if the file is bad.
    bool Read(ATidePawn* Pawn,USceneComponent* Parent,int K,UMaterialInterface* Paint,bool AtOnce)
    {
        const FString Path=FPaths::ProjectContentDir()/TEXT("Models/Works")/(NameOf(K)+TEXT(".train"));
        if(AtOnce)
        {
            // The bench was opened while the machine was still coming in: start again, whole.
            Release();
            const FFilePtr R=Parse(Path,false);
            if(!R->Good)return false;
            for(auto& Part:R->Parts)Links.Add(Raise(Part,Pawn,Parent,Paint,false));
            Take(*R,K);
            return true;
        }
        static const bool Clocks=FParse::Param(FCommandLine::Get(),TEXT("PlaySpeed"));
        if(!Ready)
        {
            if(!Reading)
            {
                Reading=MakeShared<TFuture<FFilePtr>>(Async(EAsyncExecution::ThreadPool,[Path](){return Parse(Path,true);}));
                return true;
            }
            if(!Reading->IsReady())return true;
            Ready=Reading->Get();Reading.Reset();
            return Ready->Good;
        }
        const double Start=FPlatformTime::Seconds();
        const int32 I=Waiting.Num();
        const int32 Points=Ready->Parts[I].B.Points.Num();
        Waiting.Add(Raise(Ready->Parts[I],Pawn,Parent,Paint,true));
        Ready->Parts[I].B=FBatch();
        if(Clocks)UE_LOG(LogTemp,Display,TEXT("PLAYSPEED machine clock %.3f part %d of %d points %d ms %.2f"),
            Start,I+1,Ready->Parts.Num(),Points,(FPlatformTime::Seconds()-Start)*1000.);
        if(Waiting.Num()<Ready->Parts.Num())return true;
        Links=MoveTemp(Waiting);Waiting.Reset();
        // A far limit, not zero: zero could mean never drawn.
        for(auto& Link:Links)Link.Mesh->SetCullDistance(1.e7f);
        Take(*Ready,K);
        Ready.Reset();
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
