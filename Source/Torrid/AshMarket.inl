// Development visit join between the measured Blender row and a real tram block.
// Allocate the shops before subdivision so neighbouring stock respects the site.
static bool AshVisit()
{
    return FParse::Param(FCommandLine::Get(),TEXT("AshStairs"));
}
static void ReserveAsh(FBrick& B,const TArray<FWay>& Routes,const TArray<V>& Form)
{
    if(!AshVisit() || Form.Num()<3 || IFileManager::Get().FileSize(*(FPaths::ProjectDir()/TEXT("Art/AshRow.study")))<8)return;
    double Best=0;
    V X(1,0),Front(0,0);
    for(int I=0;I<Form.Num();I++)
    {
        V A=Form[I],D=Form[(I+1)%Form.Num()]-A;
        const auto& W=On(Routes,A+D*.5,true);
        if(D.Size()<41)continue;
        V Along=D.GetSafeNormal(),Into=Left(Along),At=A+D*.5+Into*(W.Walk+.44);
        bool Fits=true;
        for(const auto& Way:Routes)
        {
            if(Dot(At,Way.Normal)+16.42*FMath::Abs(Dot(Along,Way.Normal))+12.*FMath::Max(0.,Dot(Into,Way.Normal)) >
              Way.Plane-Way.Road-Way.Walk-.1){Fits=false;break;}
        }
        // Prefer room for a tram and a low gradient along the shared base.
        double Score=W.Road*4.+D.Size()*.2-60.*FMath::Abs(Height(B.Site+At-Along*16.)-Height(B.Site+At+Along*16.));
        if(Fits && Score>Best){Best=Score;X=Along;Front=B.Site+At;}
    }
    if(Best<=0)return;
    V Into=Left(X);
    for(int N=1;N<=3;N++)
    {
        V At=Front+X*((2-N)*10.8);
        B.Lots.Add({At,X,10.8,12.,N==1?2:N==2?4:3,N==1?6:N==2?1:2,18978030+N,831-N,0,N});
        B.Solid.Add({At+Into*5.99,X,V(5.62,6.21)});
        for(int Sign:{-1,1})B.Solid.Add({At+X*(Sign*3.12)-Into*.49,X,V(2.21,.79)});
    }
}
static bool AshAsset(FPen& P,const TCHAR* File,V Offset,double Lift,double Scale=1.)
{
    P.LastExhibitTriangles=0;
    if(FCString::Strncmp(File,TEXT("Commissions/"),12)==0)
    {
        const FString ID=FPaths::GetBaseFilename(FString(File));
        const FString Name=TEXT("SM_Vey_")+ID;
        const FString Ref=TEXT("/Game/Workshop/Exhibits/")+Name+TEXT(".")+Name;
        bool Reference=false;
#if WITH_EDITOR
        Reference=FParse::Param(FCommandLine::Get(),TEXT("AshCheck")) && FParse::Param(FCommandLine::Get(),TEXT("AshReference"));
#endif
        const Z Root(P.Map(Offset)-P.BlockData.Site,P.Alt+Lift);
        const FTransform Local(Z(Left(P.XAxis),0).Rotation(),Root*100.,Z(Scale));
        if(FParse::Param(FCommandLine::Get(),TEXT("AshDetails")) && !P.BlockData.Review.Contains(ID))
            P.BlockData.Review.Add(ID,Local);
        if(!Reference)
        {
            auto* Native=LoadObject<UStaticMesh>(nullptr,*Ref);
            if(!Native || !Native->GetMaterial(0) || Native->GetMaterial(0)->GetName()!=TEXT("M_Vey_")+ID)
            {
                UE_LOG(LogTemp,Error,TEXT("TORRID NATIVE incomplete asset %s"),*Ref);
                return false;
            }
            P.Exhibits.Add({Native,Local});
            P.LastExhibitTriangles=Native->GetNumTriangles(0);
            return true;
        }
    }
    // Only the hand-built row and explicit editor comparison use this format.
    TArray<uint8> Bytes;
    auto Path=FPaths::ProjectDir()/TEXT("Art")/File;
    int64 Length=IFileManager::Get().FileSize(*Path);
    if(Length<8||Length>54000000||!FFileHelper::LoadFileToArray(Bytes,*Path))return false;
    int32 Code,Count;
    FMemory::Memcpy(&Code,Bytes.GetData(),4);FMemory::Memcpy(&Count,Bytes.GetData()+4,4);
    if(Code!=8723101||Count<=0||Count%3||Length!=8+44LL*Count)return false;
    P.LastExhibitTriangles=Count/3;
    const V In=Left(P.XAxis),Right=-P.XAxis;
    const bool Bone=FCString::Strstr(File,TEXT("S06.study"))!=nullptr;
    const bool Font=FCString::Strstr(File,TEXT("S01.study"))!=nullptr;
    const auto Axis=[&](const float* A){return Z(In*A[0]+Right*A[1],A[2]);};
    const Z Base(P.Map(Offset)-P.BlockData.Site,P.Alt+Lift);
    for(int I=0;I<Count;I+=3)
    {
        float T[33];FMemory::Memcpy(T,Bytes.GetData()+8+I*44,sizeof(T));
        const bool Light=T[6]>.96f && T[9]<.01f && T[10]<.26f;
        int Style=Light?3:Font||T[9]>.24f?1:T[10]>.6f?0:T[6]>T[8]*1.27f?4:2;
        // Painted storefront brass has a smooth surface, unlike tread plate.
        if(Style==1 && !FCString::Strcmp(File,TEXT("AshRow.study")))Style=2;
        auto& G=P.B[Style];
        Z Face=(Axis(T+3)+Axis(T+14)+Axis(T+25)).GetAbs();
        const Z U=Face.X>Face.Y&&Face.X>Face.Z?Z::RightVector:Z::ForwardVector;
        const Z Up=Face.Z>=FMath::Max(Face.X,Face.Y)?Z::RightVector:Z::UpVector;
        for(int K=0;K<3;K++)
        {
            const float* A=T+K*11;
            Z Position=Axis(A)*Scale,N=Axis(A+3).GetSafeNormal();
            Z Tangent=U-N*(N|U);
            if(!Tangent.Normalize())Tangent=Up;
            G.Indices.Add(G.Points.Num());
            G.Points.Add(Base*100.+Position);
            G.Normals.Add(N);
            G.Tangents.Emplace(Tangent,(Z::CrossProduct(N,Tangent)|Up)<0);
            G.Surface.Emplace(Font?.49:A[10],Font?.61:A[9]);
            G.Light.Emplace(Light?3.1:0.,0.);
            G.UV.Emplace((Position|U)/94.,(Position|Up)/94.);
            auto Tint=FLinearColor(A[6],A[7],A[8]);
            if(Bone)
            {
                const float Wood=FMath::Clamp(float(.31+.0058*Position.Z),.26f,.88f);
                Tint=Tint*FLinearColor(Wood,Wood*.827f,Wood*.654f);
                if(Position.Z<26+2*FMath::Sin(Position.X*.071)+.011*Position.Y)Tint=Tint*.55f;
            }
            if(Font)Tint=Tint*FLinearColor(1.35f,.94f,.79f)+FLinearColor(.078f,.032f,.011f,0.f);
            G.Colors.Add(Tint.ToFColor(false));
        }
    }
    UE_LOG(LogTemp,Display,TEXT("TORRID ASH loaded %s %d triangles"),File,Count/3);
    return true;
}

#include "AshFittings.inl"
static void AshBuilding(FPen& P,const FLot& L,int Tier)
{
    const int N=L.Arcade;
    const V Centre=L.Front+L.X*((N-2)*10.8);
    const double H=Height(Centre)+.165;
    P.Basis(L.Front,L.X,H);
    const double Top=N==1?6.93:N==2?13.7:10.65;
    // Recess the shell behind the sculpted window bays.
    P.Box(0,6.76,(Top-1.)*.5,10.79,10.46,Top+1.,N==1?0x603d2e:0x945639,0);
    P.Box(0,6.23,Top,10.8,11.5,.21,0x453630,1);
    P.Box(0,4.9,-.534,10.8,13.,1.04,0xab8058,7);
    for(int S:{-1,1})
    {
        P.Box(S*5.33,.76,Top*.5,.14,1.6,Top,0x61503d,4);
        P.Box(S*5.27,6.2,Top+.21,.12,11.36,.54,0x7c5241,0);
    }
    if(Tier<2)
    {
        P.Box(0,.80,Top*.5,10.77,1.63,Top,0x985c3d);
        for(int F=0;F<L.Floors;F++)for(int W=-2;W<=2;W++)
            P.Face(W*1.91,1.65+F*3.29,1.45,2.2,.056,0x18343b,1);
        return;
    }
    if(N!=2)return;
    AshAsset(P,TEXT("AshRow.study"),V(0,0),0);
    UE_LOG(LogTemp,Display,TEXT("TORRID ASH axis %s origin %s"),*L.X.ToString(),*Centre.ToString());
    for(int I=0;I<3;I++)
    {
        const double U=(1-I)*10.8+2.46;
        const TCHAR* Models[]={TEXT("Commissions/S02.study"),TEXT("Commissions/S03.study"),TEXT("Commissions/S01.study")};
        if(AshAsset(P,Models[I],V(U,-1.09),I==0?1.12:I==2?1.027:.939))
        {
            AshFitting(P,I,U);
        }
    }
}
