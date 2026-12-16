// Artist preview of Crick. The game and the portable archive do not read this file.
struct FInspector
{
    struct FPiece
    {
        TWeakObjectPtr<UProceduralMeshComponent> Mesh;
        TArray<FTransform> Frames;
    };
    TArray<FPiece> Pieces;
    FVector2D Spot=FVector2D::ZeroVector;
    FQuat Rotation=FQuat::Identity;
    double Time=0,Ground=0;
    bool Ready=false,Shown=false,Tried=false;
    TWeakObjectPtr<UAudioComponent> Speaker;
    TWeakObjectPtr<USoundWaveProcedural> Wave;
    TArray<uint8> Audio;
    void Sound(ATidePawn* P,double Distance,bool Start)
    {
        if(!Speaker.IsValid()||!Wave.IsValid())return;
        const double Gain=FMath::Clamp((11.-Distance)/8.,0.,1.);
        Speaker->SetVolumeMultiplier(P->bMuted?0.f:float(.64*Gain*Gain));
        if(Start)
        {
            Speaker->Stop();
            Wave->ResetAudio();
            Wave->QueueAudio(Audio.GetData(),Audio.Num());
            Speaker->Play();
        }
    }
    static double Level(FVector2D Q)
    {
        return 6.6*FMath::Sin(Q.X*.0033+Q.Y*.002)+3.4*FMath::Cos(Q.Y*.0051)
             +.14*FMath::Sin(Q.X*.018-Q.Y*.027)+.042*FMath::Sin(Q.Y*.089+Q.X*.052);
    }
    void Load(ATidePawn* P,const UTideSlot* SpotData)
    {
        Tried=true;
        TArray<uint8> Data;
        const auto Path=FPaths::ProjectDir()/TEXT("Art/Crick.study");
        const int64 FileSize=IFileManager::Get().FileSize(*Path);
        if(FileSize<=0 || FileSize>48*1024*1024 || !FFileHelper::LoadFileToArray(Data,*Path))return;
        FMemoryReader In(Data);
        int32 Id=0,Count=0;In<<Id<<Count;
        if(In.IsError()||Id!=1718448704||Count<1||Count>64)return;
        auto* Surface=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Court/M_Metal.M_Metal"));
        if(!Surface)return;
        int32 Total=0;
        for(int32 Group=0;Group<Count;Group++)
        {
            int32 Num=0;
            In<<Num;
            if(In.IsError()||Num<3||Num>1000000||Num%3||In.Tell()+144*40+int64(Num)*44>In.TotalSize())return;
            Total+=Num/3;
            FPiece& Part=Pieces.AddDefaulted_GetRef();
            for(int32 F=0;F<144;F++)
            {
                float M[10];In.Serialize(M,sizeof(M));
                FVector Pos(M[0],M[1],M[2]),Scale(M[7],M[8],M[9]);
                FQuat Spin(M[3],M[4],M[5],M[6]);
                if(Pos.ContainsNaN()||Scale.ContainsNaN()||Spin.ContainsNaN()||!Spin.IsNormalized())return;
                Part.Frames.Emplace(Spin,Pos,Scale);
            }
            TArray<FVector> Positions,Normals;
            TArray<FVector2D> UV,Props;
            TArray<FProcMeshTangent> Tangents;
            TArray<FLinearColor> Color;
            TArray<int32> Indices;
            Positions.Reserve(Num);Normals.Reserve(Num);UV.Reserve(Num);Props.Reserve(Num);
            Tangents.Reserve(Num);Color.Reserve(Num);Indices.Reserve(Num);
            FVector Right=FVector::ForwardVector,Up=FVector::UpVector;
            for(int32 I=0;I<Num;I+=3)
            {
                float Tri[33];In.Serialize(Tri,sizeof(Tri));
                FVector N(Tri[3]+Tri[14]+Tri[25],Tri[4]+Tri[15]+Tri[26],Tri[5]+Tri[16]+Tri[27]);
                // Project each triangle to a consistent nearby plane. Color and
                // roughness remain the original values on each moving part.
                const auto Axis=N.GetAbs();
                if(Axis.Z>=Axis.X && Axis.Z>=Axis.Y){Right=FVector::ForwardVector;Up=FVector::RightVector;}
                else if(Axis.Y>Axis.X){Right=FVector::ForwardVector;Up=FVector::UpVector;}
                else {Right=FVector::RightVector;Up=FVector::UpVector;}
                for(int K=0;K<3;K++)
                {
                    const float* A=Tri+K*11;
                    FVector Point(A[0],A[1],A[2]),Normal(A[3],A[4],A[5]);
                    if(Point.ContainsNaN()||Normal.ContainsNaN())return;
                    Positions.Add(Point);Normals.Add(Normal);
                    Indices.Add(I+K);
                    auto Tangent=Right-Normal*(Normal|Right);
                    if(!Tangent.Normalize())Tangent=Up;
                    Tangents.Emplace(Tangent,(FVector::CrossProduct(Normal,Tangent)|Up)<0);
                    UV.Emplace((Point|Right)/41.,(Point|Up)/41.);
                    Props.Emplace(A[10],A[9]);
                    Color.Emplace(A[6],A[7],A[8],1.f);
                }
            }
            auto* Mesh=NewObject<UProceduralMeshComponent>(P);
            Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Mesh->SetGenerateOverlapEvents(false);Mesh->SetVisibility(false);
            Mesh->SetCanEverAffectNavigation(false);
            Mesh->CreateMeshSection_LinearColor(0,Positions,Indices,Normals,UV,Props,{},{},Color,Tangents,false,false);
            Mesh->SetMaterial(0,Surface);Mesh->SetCastShadow(true);
            Mesh->RegisterComponent();
            Part.Mesh=Mesh;
        }
        if(In.IsError()||In.Tell()!=In.TotalSize())return;
        const double StartYaw=SpotData->BoroughView.Yaw;
        Spot=SpotData->BoroughAt+FVector2D(9.62,1.16).GetRotated(StartYaw);
        Ground=Level(Spot)*100.+13.6;
        Rotation=FRotator(0,StartYaw+145.,0).Quaternion();
        if(FParse::Param(FCommandLine::Get(),TEXT("HandsFilm")))Time=19.;
        if(!FParse::Param(FCommandLine::Get(),TEXT("NoSound")) &&
            FFileHelper::LoadFileToArray(Audio,*(FPaths::ProjectDir()/TEXT("Art/Crick.pcm"))) && Audio.Num()==1152000)
        {
            auto* Voice=NewObject<USoundWaveProcedural>(P);
            Voice->NumChannels=2;
            Voice->SetSampleRate(48000);
            Voice->SetNumFrames(288000);
            Voice->Duration=6.f;
            Voice->bLooping=false;
            auto* Player=NewObject<UAudioComponent>(P);
            Player->SetAutoActivate(false);Player->bAllowSpatialization=false;
            Player->bAutoDestroy=false;Player->SetSound(Voice);Player->RegisterComponent();
            Wave=Voice;Speaker=Player;
        }
        Ready=true;
        UE_LOG(LogTemp,Display,TEXT("TORRID INSPECTOR built %d triangles in %d parts. Ground %.1f, yaw %.1f"),Total,Count,Ground,StartYaw);
    }
    void Animate(ATidePawn* P,const UTideSlot* Address,float Delta)
    {
        if(!Tried && P->Region && Address->BoroughFloor<0)Load(P,Address);
        if(!Ready)return;
        const bool Visible=P->State==EPage::Walk && P->Region && Address->BoroughCab<0 && Address->BoroughFloor<0 && FVector2D::Distance(Address->BoroughAt,Spot)<44.;
        bool BeginSound=Visible&&!Shown;
        if(Shown!=Visible)
        {
            for(auto& Part:Pieces)if(Part.Mesh.IsValid())Part.Mesh->SetVisibility(Visible);
            Shown=Visible;
        }
        if(!Visible)
        {
            if(Speaker.IsValid() && Speaker->IsPlaying())Speaker->Stop();
            if(Speaker.IsValid())Time=0;
            return;
        }
        // Use the floating city origin, independent of view rotation and camera bob.
        const FVector2D Offset=(Spot-Address->BoroughAt)*100.+FVector2D(P->Eye->GetComponentLocation());
        FTransform Base(Rotation,FVector(Offset.X,Offset.Y,Ground));
        const double PreviousTime=Time;
        Time=FMath::Fmod(Time+FMath::Min(double(Delta),.10)*24.,144.);
        Sound(P,FVector2D::Distance(Address->BoroughAt,Spot),BeginSound||Time<PreviousTime);
        const int32 A=FMath::FloorToInt(Time);
        for(auto& Part:Pieces)
        {
            if(!Part.Mesh.IsValid())continue;
            FTransform T;
            T.Blend(Part.Frames[A],Part.Frames[(A+1)%144],float(Time-A));
            Part.Mesh->SetWorldTransform(T*Base);
        }
    }
};

