#include "Tide.h"
#include "TideAudio.h"
#include "Components/PointLightComponent.h"
#include "Misc/FileHelper.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/MemoryReader.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimSequence.h"

namespace Figures
{
    // Each lead keeps four successive joint responses and one postural
    // response in the seventh slot of its own CastRest group. No global state
    // survives a new pawn. X/Y are the two arms, Z is the phrase accent.
    constexpr int32 Slots=7;
    enum EResponse { ShoulderCue, ElbowCue, WristCue, FingerCue, PostureCue, HeadCue, ResponseCount };

    void Gesture(ATidePawn* A,int32 Id,TArray<FVector>& Motion,bool Speaking,double Dt)
    {
        FVector Target=FVector::ZeroVector;
        if(Speaking)
        {
            // Sample the existing performance either side of the current
            // syllable. A gesture prepares before an onset and relaxes in
            // a pause, even when the player leaves the dialogue open.
            double Past=0,Next=0,Stress=0;
            for(int32 K=-6;K<=8;++K)
            {
                const FVector4 Shape=A->Sound->MouthPose(A->Node,A->Age+.057f*K);
                const double Pulse=FMath::Clamp(1.57*Shape.X+.42*Shape.W+.21*Shape.Z,0.,1.);
                if(K<0) Past+=Pulse/6.;
                else Next+=Pulse/9.;
                if(K>=1 && K<=5) Stress+=Pulse/5.;
            }
            const double Phrase=FMath::SmoothStep(.045,.55,.71*Next+.29*Past);
            const double Accent=FMath::SmoothStep(.09,.66,Stress-.51*Past);
            // The auctioneer marks one item at a time. Sef alternates hands,
            // while Mara keeps her bag arm tucked against her hip.
            const double Phase=A->Age*(Id==0?2.17:Id==1?2.83:1.97)+Id*1.91;
            const double Shift=FMath::Sin(Phase+.69*FMath::Sin(Phase*.47));
            const double Emphasis=Phrase*(.37+.35*Accent+.28*FMath::Abs(Shift));
            const double Left=Id==0?.85+.15*Shift:Id==1?.68+.32*Shift:Id==2?.085:0.;
            const double Right=Id==0?.36-.24*Shift:Id==1?.69-.31*Shift:Id==2?.89-.11*Shift:0.;
            Target=FVector(Left*Emphasis,Right*Emphasis,Phrase*Accent);
        }
        // Cascaded exponential response. The elbow trails the shoulder,
        // then the wrist, then the last knuckle. No reset at a dialogue cut.
        auto Follow=[&](EResponse Part,const FVector& Goal,double Seconds)
        {
            Motion[Part]+=(Goal-Motion[Part])*(1.-FMath::Exp(-Dt/Seconds));
        };
        Follow(ShoulderCue,Target,Id==1?.095:.134);
        Follow(ElbowCue,Motion[ShoulderCue],.084);
        Follow(WristCue,Motion[ElbowCue],.074);
        Follow(FingerCue,Motion[WristCue],.058);
        Follow(PostureCue,FVector(Motion[ShoulderCue].Y-Motion[ShoulderCue].X,
               FMath::Max(Motion[ShoulderCue].X,Motion[ShoulderCue].Y),Target.Z),Id==3?.32:.19);
    }

    FVector ElbowCentre(int32 Id,int32 Side)
    {
        const double S=Side?1.:-1.;
        if(Id==1) return FVector(4.,S*28.,113.);
        if(Id==2) return FVector(Side?-1.2:-4.,S*22.8,105.);
        return FVector(1.6,S*22.4,106.);
    }

    // Partition at triangle boundaries during import. Only the folded sleeve,
    // fingers, eye and mouth regions need to be streamed when an actor speaks.
    void Prepare(ATidePawn* A,UProceduralMeshComponent* C,const FString& Name,float Height,const TArray<FVector>& V,
        const TArray<FVector>& N,const TArray<FVector2D>& Tex,const TArray<FVector2D>& Fit,
        const TArray<FVector2D>& Exp,const TArray<FVector2D>& Mouth,const TArray<FColor>& Color,
        const TArray<FProcMeshTangent>& Tx,TArray<int32>& Indices)
    {
        int32 Id=A->People.Num()-1;
        if(Id<0 || Id>3) return;
        int32 Base=Id*Slots;
        A->CastRest.SetNum(Base+Slots);
        A->CastRest[Base+6].Init(FVector::ZeroVector,ResponseCount);
        auto& Rest=A->CastRest[Base];
        auto& Norm=A->CastRest[Base+1];
        auto& UV=A->CastRest[Base+2];
        auto& Weights=A->CastRest[Base+3];
        auto& Fingers=A->CastRest[Base+4];
        auto& Pivots=A->CastRest[Base+5];
        TArray<FVector> Bind;
        Bind.Init(FVector(-1,0,0),V.Num());
        TArray<uint8> Packet;
        if(FFileHelper::LoadFileToArray(Packet,*(FPaths::ProjectContentDir()/TEXT("Models")/(Name+TEXT(".rig")))) && Packet.Num()>=16)
        {
            FMemoryReader Reader(Packet);
            int32 Tag,Count,First,Num;
            Reader<<Tag<<Count<<First<<Num;
            if(Tag==0x31474952 && Count==V.Num() && First>=0 && First<Count && Num==32 && Packet.Num()==16+12*(Num+Count-First))
            {
                auto Read=[&Reader](){
                    float X,Y,Z; Reader<<X<<Y<<Z;
                    return FVector(X,Y,Z);
                };
                for(int I=0;I<Num;++I) Pivots.Add(Read());
                for(int I=First;I<Count;++I) Bind[I]=Read();
                UE_LOG(LogTemp,Display,TEXT("TORRID JOINTS %s %d"),*Name,Num);
            }
        }
        if(Pivots.Num()!=32) UE_LOG(LogTemp,Error,TEXT("Missing hand binding %s"),*Name);
        TArray<FVector> Mask;
        Mask.Reserve(V.Num());
        TArray<int32> Map,Fixed,Joint;
        Map.Init(-1,V.Num());
        TArray<FVector2D> A0,A1,A2,A3;
        TArray<FColor> Tint;
        TArray<FProcMeshTangent> Tangent;
        for(int32 K=0;K<V.Num();++K)
        {
            const FVector& P=V[K];
            const double Z=P.Z/Height;
            const double Side=FMath::Abs(P.Y)/Height;
            double Shoulder=0,Elbow=0,Wrist=0;
            if(Id==3)
            {
                // The Keeper cups a glass heart. Keep her hands joined.
                Shoulder=FMath::SmoothStep(.074,.15,-P.X/Height)*FMath::SmoothStep(.55,.65,Z)*(1-FMath::SmoothStep(.73,.81,Z));
                Elbow=Shoulder*(1-FMath::SmoothStep(.067,.128,Side));
            }
            else
            {
                double Offset=Id==1?.017:0;
                double F=FMath::SmoothStep(.101+Offset,.125+Offset,Side);
                if(Id==2 && P.Y<0)
                {
                    F*=(1.-FMath::SmoothStep(-7.,-3.,P.X))*(1.-FMath::SmoothStep(101.,114.,P.Z))+
                        FMath::SmoothStep(101.,114.,P.Z);
                }
                // The lower skirt and satchel can reach as far out as a wrist.
                // Limit sleeve influences to the actual forearm volume. The
                // separately bound glove below this point always moves as a unit.
                if(Pivots.Num()==32)
                {
                    const FVector& Cuff=Pivots[P.Y>0?16:0];
                    const double H=P.Z-Cuff.Z;
                    const FVector Pivot=ElbowCentre(Id,P.Y>0);
                    const double U=FMath::Clamp(H/(Pivot.Z-Cuff.Z),0.,1.);
                    const double Distance=FVector::Dist2D(P,FMath::Lerp(Cuff,Pivot,U));
                    const double Radius=5.84+3.36*U;
                    const double Sleeve=1.-FMath::SmoothStep(Radius,Radius+2.85,Distance);
                    F=FMath::SmoothStep(-1.65,-.27,H)*FMath::Lerp(Sleeve,F,FMath::SmoothStep(10.,27.,H));
                }
                Shoulder=F*FMath::SmoothStep(.37,.428,Z)*(1-FMath::SmoothStep(.708,.798,Z));
                const double JointZ=ElbowCentre(Id,P.Y>0).Z;
                Elbow=Shoulder*(1.-FMath::SmoothStep(JointZ-8.5,JointZ+8.5,P.Z));
                if(Pivots.Num()==32) Wrist=Elbow*(1.-FMath::SmoothStep(-1.,2.5,P.Z-Pivots[P.Y>0?16:0].Z));
            }
            if(Id!=3 && Bind[K].X!=-1.)
            {
                Shoulder=Elbow=1.;
                Wrist=1.-FMath::SmoothStep(-1.,2.5,P.Z-Pivots[P.Y>0?16:0].Z);
            }
            Mask.Emplace(Shoulder,Elbow,Wrist);
        }
        auto Dynamic=[&](int32 K){return Mask[K].X>0 || (V[K].Z>Height*.779 && Color[K].A>0);};
        for(int32 J=0;J<Indices.Num();J+=3)
        {
            if(!Dynamic(Indices[J])&&!Dynamic(Indices[J+1])&&!Dynamic(Indices[J+2]))
            {
                Fixed.Append(Indices.GetData()+J,3);continue;
            }
            for(int K=0;K<3;++K)
            {
                int32 Old=Indices[J+K];
                if(Map[Old]<0)
                {
                    Map[Old]=Rest.Num();
                    Rest.Add(V[Old]);Norm.Add(N[Old]);Weights.Add(Mask[Old]);Fingers.Add(Bind[Old]);
                    UV.Emplace(Fit[Old].X,Fit[Old].Y,double(Color[Old].A)/255.);
                    A0.Add(Tex[Old]);A1.Add(Fit[Old]);A2.Add(Exp[Old]);A3.Add(Mouth[Old]);
                    Tint.Add(Color[Old]);Tangent.Add(Tx[Old]);
                }
                Joint.Add(Map[Old]);
            }
        }
        Indices=MoveTemp(Fixed);
        C->SetMaterial(1,C->GetMaterial(0));
        C->CreateMeshSection(1,Rest,Joint,Norm,A0,A1,A2,A3,Tint,Tangent,false);
    }

    // Reproject enamel onto the currently deformed lip surface. Depth comes
    // from the frontmost triangle at each sample, including atlas seams.
    void Teeth(UProceduralMeshComponent* Person,int32 Id,const TArray<FVector>& V,
               const TArray<FVector2D>& Lips,const TArray<FVector>& UV,const FVector4& Speech)
    {
        const double Reveal=FMath::Clamp((Speech.X*.29+Speech.W*.73)*(1.-Speech.Z),0.,1.);
        bool Made=Person->GetNumSections()>2;
        if(Speech.X<.155 || Reveal<.088)
        {
            if(Made && Person->IsMeshSectionVisible(2)) Person->SetMeshSectionVisible(2,false);
            return;
        }
        const auto* Face=Person->GetProcMeshSection(1);
        if(!Face) return;
        const auto& Faces=Face->ProcIndexBuffer;
        TArray<int32> Nearby;
        for(int J=0;J<Faces.Num();J+=3)
        {
            const int32 A=Faces[J];
            if(UV[A].Z>.55 && FMath::Abs(Lips[A].X)<2.1 && FMath::Abs(Lips[A].Y)<4.5)
                Nearby.Add(J);
        }
        auto Point=[&](const FVector2D& P,FVector& Q)
        {
            bool Found=false;
            for(int J:Nearby)
            {
                const int32 A=Faces[J],B=Faces[J+1],C=Faces[J+2];
                const FVector2D U=Lips[B]-Lips[A],W=Lips[C]-Lips[A],D=P-Lips[A];
                const double Det=U.X*W.Y-U.Y*W.X;
                if(FMath::Abs(Det)<1.e-8) continue;
                const double X=(D.X*W.Y-D.Y*W.X)/Det,Y=(D.Y*U.X-D.X*U.Y)/Det;
                if(X<-.0001 || Y<-.0001 || X+Y>1.0001) continue;
                const FVector Candidate=V[A]+X*(V[B]-V[A])+Y*(V[C]-V[A]);
                if(!Found || Candidate.X<Q.X)
                {
                    Q=Candidate;
                    Found=true;
                }
            }
            return Found;
        };
        TArray<FVector> Row;
        Row.Reserve(60);
        for(int D=0;D<6;++D)
            for(int Edge=0;Edge<5;++Edge)
            {
                const double Arc=(Edge-2)*.5;
                const double X=(D-2.5+.477*Arc)*.214;
                const double Radius=Speech.X*(1.-X*X);
                FVector P;
                if(!Point(FVector2D(X,-.89*Radius),P))
                {
                    if(Made) Person->SetMeshSectionVisible(2,false);
                    return;
                }
                P.X-=.052-.016*Arc*Arc;
                Row.Add(P);
                const double Extent=Radius*(.205+.58*Reveal)*(Id==3?.69:.52);
                P.Z-=Extent*(1.-.16*Arc*Arc);
                P.X-=.023;
                Row.Add(P);
            }
        if(!Made)
        {
            const FVector2D Enamel[]={{.888672,.84570},{.69336,.28711},{.18555,.19727},{.50586,.61133}};
            TArray<int32> Indices;
            TArray<FVector> N;
            TArray<FVector2D> Tex;
            TArray<FColor> Tint;
            TArray<FProcMeshTangent> Tangent;
            for(int J=0;J<Row.Num();++J)
            {
                Tex.Add(Enamel[Id]);
                N.Add(FVector(-1.,((J/2)%5-2)*.21,(J%2?-.27:-.59)).GetSafeNormal());
                Tint.Emplace(255,255,0,0);
                Tangent.Emplace(FVector::RightVector,false);
                if(J%2==0 && J%10<8) Indices.Append({J,J+1,J+2,J+2,J+1,J+3});
            }
            Person->SetMaterial(2,Person->GetMaterial(0));
            Person->CreateMeshSection(2,Row,Indices,N,Tex,{},{},{},Tint,Tangent,false);
        }
        else
        {
            Person->UpdateMeshSection(2,Row,{},{},{},{},{},{},{});
            if(!Person->IsMeshSectionVisible(2)) Person->SetMeshSectionVisible(2,true);
        }
    }

    void Pose(ATidePawn* A,int32 Id,double Time,double VoiceWeight,const FVector4& Speech,double Blink,double Gaze)
    {
        const int32 Base=Id*Slots;
        if(A->CastRest.Num()<Base+Slots)return;
        const double Voice=Speech.X;
        const auto& Bind=A->CastRest[Base+4];
        const auto& Pivots=A->CastRest[Base+5];
        const auto& Rest=A->CastRest[Base];
        const auto& Norm=A->CastRest[Base+1];
        const auto& UV=A->CastRest[Base+2];
        const auto& Weights=A->CastRest[Base+3];
        TArray<FVector> V=Rest, N=Norm;
        TArray<FVector2D> U,Lips;U.Reserve(V.Num());Lips.Reserve(V.Num());
        struct FJoint
        {
            FVector Elbow,Wrist;
            FQuat Shoulder,Fore,Hand,Digit[15];
        };
        FJoint Rig[2];
        const auto& Motion=A->CastRest[Base+6];
        const double Accent=Motion[PostureCue].Z;
        for(int K=0;K<2;++K)
        {
            const int S=K?1:-1;
            FJoint& J=Rig[K];
            const double Restrict=Id==2 && !K?.16:1.;
            const double Float=Restrict*(.81*FMath::Sin(Time*1.53+K*1.49)+.53*FMath::Sin(Time*.68-K*.61));
            const double Raise=Motion[ShoulderCue][K],Reach=Motion[ElbowCue][K];
            const double Palm=Motion[WristCue][K],Release=Motion[FingerCue][K];
            const double SpreadArm=(Id==1?5.2:3.7)*Raise;
            const double Hinge=Id==0?28.:Id==1?33.:24.;
            // Each elbow is over the centre of its own sleeve, measured in
            // the baked model's frame. The satchel side has a shorter arc.
            J.Elbow=ElbowCentre(Id,K);
            J.Wrist=FVector(-3.,S*(Id==1?30.:25.),Id==1?92.:85.);
            if(Pivots.Num()==32) J.Wrist=Pivots[16*K];
            J.Shoulder=FRotator(-Raise*(Id==1?11.2:8.1)-.65*Float,-S*Raise*2.3,-S*(SpreadArm+.46*Float)).Quaternion();
            J.Fore=FRotator(-Hinge*Reach-1.47*Float,S*(Id==1?7.5:4.8)*Reach,-S*Reach*1.16).Quaternion();
            J.Hand=FRotator(-Palm*7.2+2.2*Float,S*(12.7*Palm+4.1*(Palm-Release)),-S*Palm*4.).Quaternion();
            for(int D=0;D<5;++D)
            {
                // Open the index first, with the ring and little fingers
                // retaining their natural curl. The thumb opposes the palm.
                const double Trail=FMath::Lerp(Palm,Release,D*.25);
                const double Knuckle=3.8+D*1.22+1.33*FMath::Sin(Time*1.24-D*.18+K*.85);
                const double EaseOut=Trail*(D==1?9.5:7.4-D*.65);
                const double Squeeze=FMath::Max(.55,Knuckle-EaseOut+Restrict*Accent*1.87);
                for(int Part=0;Part<3;++Part)
                {
                    const double Flexion=(Id==3?.26*Accent:Squeeze)*(Part==1?1.28:Part==2?.69:1.);
                    const double Spread=Part==0 && Id!=3 && D>0?Trail*(D-2.4)*2.27:0.;
                    const FVector Axis=D==0?FVector(.53,-S*.69,.39).GetSafeNormal():FVector::ForwardVector;
                    J.Digit[3*D+Part]=FQuat(Axis,FMath::DegreesToRadians(-S*Flexion))*
                        FQuat(FVector::RightVector,FMath::DegreesToRadians(Spread));
                }
            }
        }
        static constexpr double X[]={514,513,517,512}, Eye[]={158,124,133,171}, Mouth[]={208,175,189,219};
        const double Fixation=FMath::Sin(Time*1.17+.67*FMath::Sin(.78*Time));
        const double Look=FMath::Clamp(Gaze*.075,-1.38,1.38)+.52*FMath::Tanh(6.*Fixation)+.46*Motion[PostureCue].X;
        for(int32 K=0;K<V.Num();++K)
        {
            const FVector P=Rest[K],W=Weights[K];
            const FVector Data=UV[K];
            FVector2D Detail(Data.X,Data.Y);
            if(W.X>0)
            {
                const int32 Side=P.Y>0?1:0;
                const FVector Finger=Bind[K];
                if(Finger.X>=0 && Finger.X<5 && Pivots.Num()==32)
                {
                    for(int Joint=2;Joint>=0;--Joint)
                    {
                        const double Amount=Finger.Z*FMath::SmoothStep(-.21,.21,Finger.Y-Joint);
                        if(Amount<=0) continue;
                        const int Link=3*int(Finger.X)+Joint;
                        const FVector& Origin=Pivots[16*Side+1+Link];
                        const FQuat& Rotation=Rig[Side].Digit[Link];
                        V[K]+=Amount*(Rotation.RotateVector(V[K]-Origin)+Origin-V[K]);
                        N[K]+=Amount*(Rotation.RotateVector(N[K])-N[K]);
                    }
                }
                // The Keeper grips a rigid glass heart with both hands.
                if(Id!=3)
                {
                    const FJoint& J=Rig[P.Y>0?1:0];
                    const FVector Joint(0,J.Elbow.Y*.85,J.Elbow.Z+27.);
                    auto Bend=[&](const FVector& Pivot,const FQuat& Q,double Influence)
                    {
                        V[K]+=((Q.RotateVector(V[K]-Pivot)+Pivot)-V[K])*Influence;
                        N[K]+=(Q.RotateVector(N[K])-N[K])*Influence;
                    };
                    Bend(J.Wrist,J.Hand,W.Z);
                    Bend(J.Elbow,J.Fore,W.Y);
                    Bend(Joint,J.Shoulder,W.X);
                    N[K].Normalize();
                }
            }
            FVector2D Aperture((Data.X*1024-X[Id])/17.,(Data.Y*1536-Mouth[Id]-.75)/4.4);
            if(Data.Z>0 && Data.Y<.166)
            {
                double DX=Data.X*1024-X[Id], Y=Data.Y*1536;
                double EyeX=FMath::Abs(FMath::Abs(DX)-27.);
                double EyeY=Y-Eye[Id], ChinY=Y-Mouth[Id];
                if(EyeX<15 && FMath::Abs(EyeY)<13)
                {
                    double Region=Data.Z*(1-FMath::SmoothStep(7.,15.,EyeX))*(1-FMath::SmoothStep(3.,13.,FMath::Abs(EyeY)));
                    Detail.X+=Region*Look/1024;
                    // Eyelid creases converge at the lower lash line.
                    double Lid=FMath::Clamp((EyeY-1.55)*1.6,-1.,1.);
                    Detail.Y+=Region*(Lid*(Id==3?7.1:5.56)*Blink+.46*FMath::Sin(Time*2.44))/1536;
                    V[K].X-=Region*.088*Blink;
                }
                if(EyeX<22 && EyeY< -8. && EyeY> -29.)
                {
                    const double Fold=Data.Z*(1.-FMath::SmoothStep(6.,22.,EyeX))*(1.-FMath::SmoothStep(1.,11.,FMath::Abs(EyeY+18.)));
                    const double Lift=VoiceWeight*((1.21+.28*FMath::Sign(DX))*Accent+.31*Speech.W-.27*Blink);
                    V[K].Z+=.082*Fold*Lift;
                    Detail.Y+=Fold*Lift/1536.;
                }
                if(FMath::Abs(DX)<32 && FMath::Abs(ChinY)<17)
                {
                    const double Region=Data.Z*(1-FMath::SmoothStep(14.,32.,FMath::Abs(DX)))*(1-FMath::SmoothStep(1.,16.,FMath::Abs(ChinY)));
                    const double Width=Speech.Y, Seal=Speech.Z, Teeth=Speech.W;
                    V[K].X-=Region*(.11*Voice-.145*Width+.069*Seal);
                    V[K].Y+=Region*DX*(.0069*Width-.0032*Voice);
                    V[K].Z+=Region*((ChinY<0?.099:-.092)*(Voice-.71*Seal)+(ChinY<0?.095*Teeth:0));
                    Detail.X-=Region*Width*DX*.066/1024;
                    Detail.Y+=Region*(ChinY<0?-.39:.39)*Seal/1536;
                    Aperture.X/=1.+.21*Width;
                    Aperture.Y=(Aperture.Y+.108*Teeth)*(1.+.37*Seal);
                }
            }
            U.Add(Detail);Lips.Add(Aperture);
        }
        A->People[Id]->UpdateMeshSection(1,V,N,{},U,{},Lips,{},{});
        Teeth(A->People[Id].Get(),Id,V,Lips,UV,Speech);
    }

    // Positions use UE centimetres. The Blender export is indexed at UV seams.
    UProceduralMeshComponent* Add(ATidePawn* A,const TCHAR* Name,FVector Foot,float Yaw,float Scale=1,bool Motion=false)
    {
        TArray<uint8> Data;
        FString Id(Name);
        UMaterialInterface* Base=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Court/M_%s.M_%s"),Name,Name));
        if(!Base || !FFileHelper::LoadFileToArray(Data,*(FPaths::ProjectContentDir()/TEXT("Models")/(Id+TEXT(".tide")))) || Data.Num()<16)
        {
            UE_LOG(LogTemp,Error,TEXT("TORRID FIGURE missing %s"),Name);
            return nullptr;
        }
        FMemoryReader In(Data);
        int32 Tag=0,Count=0,N=0;
        float Height=0;
        In<<Tag<<Count<<N<<Height;
        if(Tag!=0x31474946 || Height<1 || Height>2000 || N<=0 || N%3 || N>3000000 || Count<=0 || Count>1000000 || 16+32*Count+4*N!=Data.Num()) return nullptr;
        TArray<FVector> At,Normal;
        TArray<FVector2D> UV,Detail,Expression,Lip;
        TArray<uint8> Registration;
        const bool HasPortrait=Motion && Id!=TEXT("Heron");
        if(HasPortrait && (!FFileHelper::LoadFileToArray(Registration,*(FPaths::ProjectContentDir()/TEXT("Models")/(Id+TEXT(".face")))) || Registration.Num()!=Count*12))
        {
            UE_LOG(LogTemp,Warning,TEXT("Using atlas only for %s"),Name);
            Registration.Reset();
        }
        Detail.Reserve(Count); Expression.Reserve(Count);
        // Plate coordinates of the mouth centre and eye line for each sculpture.
        FVector Landmarks=Id==TEXT("Mara")?FVector(517,189,133):
            Id==TEXT("Sef")?FVector(513,175,124):
            Id==TEXT("Keeper")?FVector(512,219,171):FVector(514,208,158);
        TArray<FColor> Skin;
        TArray<FProcMeshTangent> Tangent;
        TArray<int32> Index;
        At.Reserve(Count); Normal.Reserve(Count); UV.Reserve(Count);
        Skin.Reserve(Count); Tangent.Reserve(Count);
        const bool Bird=Id==TEXT("Heron"),Braced=Id==TEXT("Keeper");
        for(int32 i=0;i<Count;++i)
        {
            float P[8];
            In.Serialize(P,sizeof(P));
            At.Emplace(P[0],P[1],P[2]);
            FVector Norm(P[3],P[4],P[5]);
            Normal.Add(Norm);
            FVector Tx=FVector::CrossProduct(FMath::Abs(Norm.Z)<.999 ? FVector::UpVector : FVector::ForwardVector,Norm);
            Tangent.Emplace(Tx.GetSafeNormal(),false);
            UV.Emplace(P[6],P[7]);
            float Z=P[2]/Height;
            float Fit[3]={0,0,0};
            if(Registration.Num()) FMemory::Memcpy(Fit,Registration.GetData()+i*12,sizeof(Fit));
            Detail.Emplace(Fit[0],Fit[1]);
            float U=FMath::Abs(float(1024*Fit[0]-Landmarks.X));
            float V=1536*Fit[1]-Landmarks.Y;
            float EyeY=1536*Fit[1]-Landmarks.Z;
            float Jaw=Fit[2]*(1-FMath::SmoothStep(15.f,39.f,U))*FMath::SmoothStep(-2.f,5.f,V)*(1-FMath::SmoothStep(18.f,36.f,V));
            float Blink=Fit[2]*(1-FMath::SmoothStep(6.f,16.f,FMath::Abs(U-27)))*(1-FMath::SmoothStep(1.f,12.f,FMath::Abs(EyeY+4)));
            Expression.Emplace(Jaw,Blink);
            Lip.Emplace((1024*Fit[0]-Landmarks.X)/17.,(V-.75f)/4.4f);
            float Head=FMath::SmoothStep(.771f,.825f,Z);
            float Torso=FMath::SmoothStep(.22f,.77f,Z);
            float Cloth=FMath::SmoothStep(.09f,.21f,Z)*(1-FMath::SmoothStep(.22f,.58f,Z))*FMath::SmoothStep(.06f,.165f,FMath::Abs(P[1])/Height);
            // Hem drift must not tug on cuffs held beside the hips.
            Cloth*=1.-FMath::SmoothStep(.32f,.38f,Z);
            if(Braced) Torso*=FMath::SmoothStep(.742f,.822f,Z);
            if(Bird)
            {
                // Independent left and right shoulder weights for a paired flap.
                Head=FMath::SmoothStep(6.f,21.f,P[1]);
                Torso=FMath::Max(0.f,-P[1]-7.f)/Height;
                Cloth=FMath::Max(0.f,P[1]-7.f)/Height;
            }
            Skin.Emplace(uint8(255*Head),uint8(255*FMath::Min(Torso,1.f)),uint8(255*FMath::Min(Cloth,1.f)),uint8(FMath::RoundToInt(255*Fit[2])));
        }
        Index.SetNumUninitialized(N);
        In.Serialize(Index.GetData(),N*4);
        for(auto J:Index) if(J<0 || J>=Count) return nullptr;
        UProceduralMeshComponent* C=NewObject<UProceduralMeshComponent>(A);
        C->SetupAttachment(A->GetRootComponent());
        C->SetMobility(EComponentMobility::Movable);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCanEverAffectNavigation(false);
        C->SetRelativeLocationAndRotation(Foot,FRotator(0,Yaw,0));
        C->SetRelativeScale3D(FVector(Scale));
        C->SetBoundsScale(Motion?1.75f:1.05f);
        C->SetCastShadow(true);
        C->RegisterComponent();
        if(Motion)
        {
            auto* Material=UMaterialInstanceDynamic::Create(Base,A);
            Material->SetVectorParameterValue(TEXT("Axis"),FLinearColor(0,0,1,0));
            float Offset=Id==TEXT("Mara")?32.f:Id==TEXT("Iona")?12.f:3.f;
            FVector Neck=Foot+C->GetRightVector()*(Offset*Height*Scale/3000.f)+FVector(0,0,Height*Scale*.855);
            Material->SetVectorParameterValue(TEXT("Pivot"),FLinearColor(Neck.X,Neck.Y,Neck.Z,0));
            A->Actors.Add(Material);
            A->People.Add(C);
            C->SetMaterial(0,Material);
        }
        else C->SetMaterial(0,Base);
        if(HasPortrait) Prepare(A,C,Id,Height,At,Normal,UV,Detail,Expression,Lip,Skin,Tangent,Index);
        C->CreateMeshSection(0,At,Index,Normal,UV,Detail,Expression,Lip,Skin,Tangent,false);
        UE_LOG(LogTemp,Display,TEXT("TORRID FIGURE %s %d"),Name,N/3);
        return C;
    }

    void Portrait(ATidePawn* A, FVector At,float Radius,float Strength,FLinearColor Tint)
    {
        UPointLightComponent* C=NewObject<UPointLightComponent>(A);
        C->SetupAttachment(A->GetRootComponent());
        C->SetMobility(EComponentMobility::Movable);
        C->SetRelativeLocation(At);
        C->SetLightColor(Tint);
        C->SetAttenuationRadius(Radius);
        C->SetIntensity(Strength);
        C->SetCastShadows(false);
        C->SetSourceRadius(32);
        C->RegisterComponent();
    }
}

void ATidePawn::InitFigures()
{
    using namespace Figures;
    Add(this,TEXT("Iona"),{-773,-411,10},-19,1.015f,true);
    Add(this,TEXT("Sef"),{-201,-777,10},-59,1,true);
    Add(this,TEXT("Mara"),{-510,730,10},51,1.04f,true);
    Add(this,TEXT("Keeper"),{1450,0,-6796},0,1,true);
    Add(this,TEXT("Heron"),{-390,0,460},0,1.1f,true);
    // Prefer the rebuilt skinned heron when its content is present; the .tide shell stays as the fallback.
    if(auto* Skin=FParse::Param(FCommandLine::Get(),TEXT("HeronShell"))?nullptr:LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Workshop/Heron/SK_Heron.SK_Heron")))
    {
        auto* C=NewObject<USkeletalMeshComponent>(this);
        C->SetupAttachment(GetRootComponent());
        C->SetMobility(EComponentMobility::Movable);
        C->SetSkinnedAssetAndUpdate(Skin);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCanEverAffectNavigation(false);
        C->SetCastShadow(true);
        C->SetBoundsScale(2.f);
        C->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        C->RegisterComponent();
        HeronMesh=C;
        HeronClips.Reset();
        for(const TCHAR* Clip:{TEXT("Flap"),TEXT("Glide"),TEXT("Alert"),TEXT("Settle"),TEXT("Perch"),TEXT("Scan")})
            HeronClips.Add(LoadObject<UAnimSequence>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Heron/A_Heron_%s.A_Heron_%s"),Clip,Clip)));
        if(People.Num()==5) People[4]->SetVisibility(false);
        UE_LOG(LogTemp,Display,TEXT("TORRID HERON skinned %d bones %d clips"),C->GetNumBones(),HeronClips.Num());
    }
    for(int J:{-1,1})
    {
        Add(this,TEXT("Mother"),{-920,570.*J,-6700},32*J);
        Add(this,TEXT("Lemon"),{-973,625.*J,1},-47*J,1.16f);
        Add(this,TEXT("Lion"),{-284,1160.*J,228},90*J,1.36f);
        Portrait(this,{-1070,473.*J,-6370},810,7800,FLinearColor(1,.61f,.3f));
    }
    for(int i=0;i<FMath::Min(People.Num(),4);i++)
    {
        FVector Foot=People[i]->GetComponentLocation();
        FVector Front=-People[i]->GetForwardVector();
        float Head=i==3?224:159;
        Portrait(this,Foot+Front*102+FVector(4,-25,Head+35),236,i==3?370:510,FLinearColor(1,.71f,.46f));
        if(i<3)
        {
            const FVector Key=Foot+Front*63+People[i]->GetRightVector()*58+FVector(0,0,112);
            Portrait(this,Key,140,267,FLinearColor(1,.70f,.47f));
        }
        Portrait(this,Foot-Front*59+FVector(5,4,Head+25),172,545,FLinearColor(.16f,.7f,1));
    }
}

void ATidePawn::PoseFigures(float Dt)
{
    PoseCitizens(Dt);
    if(People.Num()!=5) return;
    for(int i=0;i<4;i++)
    {
        auto* Person=People[i].Get();
        float Time=Clock+i*7.14f;
        FVector Look=Position-Person->GetComponentLocation();
        float Yaw=FMath::UnwindDegrees(float(Look.Rotation().Yaw-Person->GetComponentRotation().Yaw-180));
        float Weight=1-FMath::SmoothStep(180.f,660.f,float(Look.Size2D()));
        float Turn=FMath::Clamp(Yaw,-23.f,23.f)*Weight+4*FMath::Sin(Time*.72f);
        auto* Mat=Actors[i].Get();
        const TCHAR* CastNames[]={TEXT("Iona"),TEXT("Sef"),TEXT("Mara"),TEXT("Keeper")};
        bool Speaking=State==EPage::Speak && Speaker==CastNames[i];
        const int32 MotionSlot=Figures::Slots*i+6;
        if(!CastRest.IsValidIndex(MotionSlot) || CastRest[MotionSlot].Num()!=Figures::ResponseCount) continue;
        auto& Motion=CastRest[MotionSlot];
        Figures::Gesture(this,i,Motion,Speaking,Dt);
        FVector4 Speech=Speaking?Sound->MouthPose(Node,Age):FVector4(0,0,0,0);
        float Aperture=float(Speech.X);
        float PriorOpening=Mat->K2_GetScalarParameterValue(TEXT("Open"));
        Aperture=FMath::FInterpTo(PriorOpening,Aperture,Dt,Speech.Z>.46?68.f:42.f);
        Speech.X=Aperture;
        Mat->SetScalarParameterValue(TEXT("Open"),Aperture);
        const float Period=i==3?6.78f:3.81f+i*.51f;
        const float Tick=FMath::Fmod(Time,Period*2);
        const float Lash=Tick<Period?Tick-2.42f:Tick-Period-1.71f;
        float Blink=1-FMath::SmoothStep(.012f,Lash<0?.072f:.146f,FMath::Abs(Lash));
        if(i==3) Blink*=.45f;
        // Deform the registered meshes at film rate in close-up. Distant characters
        // retain the continuous GPU head, breathing and cloth motion alone.
        if(!bCity && (Speaking || Motion[Figures::FingerCue].SizeSquared()>.00001 || Look.SizeSquared2D()<440*440) && !bMarket && !bDeck && (bVault==(i==3)))
        {
            const float Rate=Speaking?48.f:21.f;
            if(FMath::FloorToInt(Time*Rate)!=FMath::FloorToInt((Time-Dt)*Rate))
            {
                float VoiceWeight=Speaking?FMath::SmoothStep(0.f,.58f,Age):Weight*.16f;
                Figures::Pose(this,i,Time,VoiceWeight,Speech,Blink,Speaking?3.f:Yaw);
            }
        }
        Mat->SetVectorParameterValue(TEXT("Jaw"),FLinearColor(0,0,-Aperture*(i==3?.24f:.52f)));
        Mat->SetVectorParameterValue(TEXT("Lids"),FLinearColor(0,0,-Blink*.32f));
        const FVector& Support=Motion[Figures::PostureCue];
        const double Stress=Support.Z;
        const double Tilt=Support.X;
        // Carry the weight change along each actor's own axes. Suppress a
        // second copy of the movement on the Keeper's braced arms and heart.
        const FVector Front=-Person->GetForwardVector(),Right=Person->GetRightVector();
        const double BreathTime=Time*(i==0?1.48:i==1?1.81:i==2?1.65:.89);
        const double Breath=FMath::Sin(BreathTime+.15*FMath::Sin(.41*Time));
        const double WeightShift=.62*FMath::Sin(.71*Time+.55*FMath::Sin(.29*Time));
        const double Scale=i==3?.27:1.;
        const double Nod=Scale*(.42*Breath+2.75*(Stress-Motion[Figures::FingerCue].Z*.48)-.61*Support.Y);
        if(Speaking) Turn=-4.7f+float(.98*WeightShift+2.9*Tilt+.72*Stress);
        if(i==3) Turn*=.46f;
        const FVector Rotation=FVector::UpVector*Turn+Right*Nod+Front*((1.46*Tilt+.38*WeightShift)*Scale);
        // Interpolate the rotation vector before splitting axis and angle.
        // This avoids a sudden roll when a nod crosses through zero yaw.
        FVector& HeadMotion=Motion[Figures::HeadCue];
        HeadMotion+=(Rotation-HeadMotion)*(1.-FMath::Exp(-Dt*5.5));
        const FVector Direction=HeadMotion.GetSafeNormal(1.e-8,FVector::UpVector);
        Mat->SetVectorParameterValue(TEXT("Axis"),FLinearColor(Direction.X,Direction.Y,Direction.Z));
        Mat->SetScalarParameterValue(TEXT("Turn"),float(HeadMotion.Size()));
        const FVector Chest=(Front*(.31*Breath+1.94*Support.Y+.36*Stress)+Right*(WeightShift+1.62*Tilt)
            +FVector::UpVector*(.49*Breath-.14*FMath::Sin(2.*BreathTime)+.35*Stress))*Scale;
        Mat->SetVectorParameterValue(TEXT("Breathe"),FLinearColor(Chest.X,Chest.Y,Chest.Z));
        const double Lag=Motion[Figures::FingerCue].Y-Motion[Figures::FingerCue].X-Tilt;
        const FVector Hem=Right*(.57*FMath::Sin(1.46*Time-.37)+.27*FMath::Sin(.81*Time)+1.57*Lag)
                         +Front*(.34*FMath::Sin(1.08*Time)+.31*Support.Y);
        Mat->SetVectorParameterValue(TEXT("Cloth"),FLinearColor(Hem.X,Hem.Y,.14*Breath));
    }
    const float T=Clock*.21f;
    float A=Clock*5.24f;
    auto* Bird=People[4].Get();
    FVector Path(-310+550*FMath::Sin(T),726*FMath::Cos(T),516+145*FMath::Sin(1.6f*T)+5*FMath::Cos(A));
    float FlyYaw=FMath::RadiansToDegrees(FMath::Atan2(-726*FMath::Sin(T),550*FMath::Cos(T)))+180;
    if(bMarket)
    {
        float Orbit=Clock*.59f;
        Path=FVector(-33500+565*FMath::Sin(Orbit),827+239*FMath::Cos(Orbit),952+70*FMath::Sin(Orbit*2)+5*FMath::Cos(A));
        if(Has(TEXT("heronsleep")))
        {
            Path=FVector(-35300,-1100,301+FMath::Sin(Clock));
            A=-1.55f;
        }
        FlyYaw=FMath::RadiansToDegrees(FMath::Atan2(-239*FMath::Sin(Orbit),565*FMath::Cos(Orbit)))+180;
    }
    Bird->SetRelativeLocationAndRotation(Path,FRotator(-8*FMath::Cos(T*1.6f),FlyYaw,10+5*FMath::Sin(T)));
    if(HeronMesh)
    {
        // Clip choice follows the market state: diverted birds settle, an alarm raises the wings,
        // otherwise the orbit alternates a stroke loop with glides. The eye fills with attention.
        const bool Asleep=bMarket&&Has(TEXT("heronsleep"));
        const int32 Want=Asleep?3:(bMarket&&Alert>0)?2:(FMath::Fmod(Clock,9.f)<5.6f?0:1);
        if(Want!=HeronClip&&HeronClips.IsValidIndex(Want)&&HeronClips[Want])
        {
            HeronClip=Want;
            HeronMesh->PlayAnimation(HeronClips[Want],true);
            HeronMesh->SetPlayRate(Want==0?1.15f:1.f);
        }
        // The skinned bird is authored nose along -Y in Blender, so it faces the shell's yaw after a half turn.
        HeronMesh->SetRelativeLocationAndRotation(Path+FVector(0,0,Asleep?0:-30),FRotator(Asleep?0:-6*FMath::Cos(T*1.6f),FlyYaw+180,Asleep?0:6*FMath::Sin(T)));
        const float Fill=Asleep?0.f:FMath::Clamp(bMarket?(Alert>0?1.f:Attention):.15f,0.f,1.f);
        HeronMesh->SetScalarParameterValueOnMaterials(TEXT("Alert"),Fill);
        if(GFrameCounter%120==0)UE_LOG(LogTemp,Display,TEXT("TORRID HERON clip %d playing %d at %.2f fill %.2f"),HeronClip,int(HeronMesh->IsPlaying()),HeronMesh->GetPosition(),Fill);
    }
    float Stroke=FMath::Sin(A);
    FVector Axis=Bird->GetRightVector();
    float Fold=19*Stroke*Stroke;
    Actors[4]->SetVectorParameterValue(TEXT("Breathe"),FLinearColor(Fold*Axis.X,Fold*Axis.Y,39*Stroke));
    Actors[4]->SetVectorParameterValue(TEXT("Cloth"),FLinearColor(-Fold*Axis.X,-Fold*Axis.Y,39*Stroke));
}
