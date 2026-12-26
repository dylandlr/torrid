// Paired camera performance and distance-driven body. Component offsets are in cm.
#include "PlayerGround.inl"
#include "PlayerJoints.inl"
#include "PlayerDrape.inl"
#include "PlayerBuild.inl"
#include "PlayerExpression.inl"
#include "OakumLeather.inl"
#include "Headgear.inl"
#include "WardenHair.inl"
struct FRigger
{
    bool Active=FParse::Param(FCommandLine::Get(),TEXT("Rigger"));
    bool Review=FParse::Param(FCommandLine::Get(),TEXT("RiggerFilm"));
    bool WristSamples=FParse::Param(FCommandLine::Get(),TEXT("FolioSamples"));
    TWeakObjectPtr<USkeletalMeshComponent> Cuffs;
    TWeakObjectPtr<UPointLightComponent> Bounce,PortraitFill,WindowGlint;
    float GlintPower=84.f;
    float PaneRadiance=830.f;
    TWeakObjectPtr<UMaterialInstanceDynamic> EyeFilm;
    TWeakObjectPtr<UPoseableMeshComponent> Legs;
    TArray<TWeakObjectPtr<USkeletalMeshComponent>> Layers;
    FTake Loc[6];
    FPlayerBuild Build;
    bool HumanWalk=false;
    bool Livery=FParse::Param(FCommandLine::Get(),TEXT("Livery"));
    bool Bistre=FParse::Param(FCommandLine::Get(),TEXT("Bistre"));
    bool Ochre=Bistre||FParse::Param(FCommandLine::Get(),TEXT("Ochre"));
    bool Sienna=Ochre||FParse::Param(FCommandLine::Get(),TEXT("Sienna"));
    bool Patina=Sienna||FParse::Param(FCommandLine::Get(),TEXT("Patina"));
    bool Umber=Patina||FParse::Param(FCommandLine::Get(),TEXT("Umber"));
    bool Silk=Umber||FParse::Param(FCommandLine::Get(),TEXT("Silk"));
    bool Enamel=Silk||FParse::Param(FCommandLine::Get(),TEXT("Enamel"));
    bool Sable=Enamel||FParse::Param(FCommandLine::Get(),TEXT("Sable"));
    bool Kohl=Sable||FParse::Param(FCommandLine::Get(),TEXT("Kohl"));
    bool Loom=Kohl||FParse::Param(FCommandLine::Get(),TEXT("Loom"));
    bool DetailReview=FParse::Param(FCommandLine::Get(),TEXT("LoomReview"));
    TWeakObjectPtr<USkeletalMeshComponent> Outer,Fibers,Seams;
    void ReportCloth() const
    {
        for(auto Piece:{Portrait,Outer,Fibers,Seams})
        {
            if(!Piece.IsValid())continue;
            UE_LOG(LogTemp,Display,TEXT("LOOM fitted %d %s %d"),Frame,*Piece->GetSkinnedAsset()->GetName(),int(Piece->IsVisible()));
            for(auto* M:Piece->GetMaterials())
            {
                if(!M)continue;
                TArray<UTexture*> Maps;
                M->GetUsedTextures(Maps);
                for(auto* Tex:Maps)if(auto* T=Cast<UTexture2D>(Tex))
                    UE_LOG(LogTemp,Display,TEXT("LOOM map %d %s %s %dx%d mips %d/%d srgb %d format %d"),
                        Frame,*M->GetName(),*T->GetName(),T->GetSizeX(),T->GetSizeY(),T->GetNumResidentMips(),T->GetNumMips(),int(T->SRGB),int(T->GetPixelFormat()));
            }
        }
    }
    double CueAge=-1.,CueWeight=0.,TurnLoad=0.,PitchLoad=0.;
    // A cut built on the anatomical foundation says so with Models/<Edition>Tailored.txt,
    // so the base body, body gestures and cloth are used without the -Weave switch.
    bool Tailored=FParse::Param(FCommandLine::Get(),TEXT("Weave"))||FPaths::FileExists(FPaths::ProjectContentDir()/TEXT("Models")/(PlayerEdition()+TEXT("Tailored.txt")));
    // A masked cut never shows its head: the hood stays on in every fitting view. Oakum's leather cut is marked so too, but wears a whole head.
    bool Masked=[](){FString Marker;return FFileHelper::LoadFileToString(Marker,*(FPaths::ProjectContentDir()/TEXT("Models")/(PlayerEdition()+TEXT("Tailored.txt"))))&&Marker.Contains(TEXT("masked"));}();
    TWeakObjectPtr<USkeletalMeshComponent> Foundation,Portrait;
    TWeakObjectPtr<UGroomComponent> Groom;
    // -ClockHelmet (off by default): the rebuilt clockwork helmet from the content-only plugin /OakumClockHelmet/, worn in the helmet fit.
    TWeakObjectPtr<USkeletalMeshComponent> ClockHelmet;
    TWeakObjectPtr<USkeletalMeshComponent> OuterBracer; // the striped cuff and strapped bracer of the first-person arms, seen from outside
    // The old helmet's layer also holds the trimmed head and the leather nape cushion. Those stay under the new helmet; its
    // shell is not drawn, and its pads take the plugin's copies of their materials, which draw only the nape.
    TArray<TStrongObjectPtr<UMaterialInterface>> ClockNape,ClockPads;
    void ClockShell(bool Show)
    {
        auto* Hood=Layers.IsValidIndex(8)?Layers[8].Get():nullptr;if(!Hood)return;
        const auto Slots=Hood->GetMaterialSlotNames();
        const bool First=!ClockNape.Num();
        for(int32 I=0;I<Slots.Num();++I)
        {
            const FString Slot=Slots[I].ToString();
            if(First)
            {
                const FString Path=FString::Printf(TEXT("/OakumClockHelmet/Materials/Nape/M_%s"),*Slot);
                ClockPads.Emplace(Hood->GetMaterial(I));
                ClockNape.Emplace(Slot.StartsWith(TEXT("OL_"))&&FPackageName::DoesPackageExist(Path)?LoadObject<UMaterialInterface>(nullptr,*(Path+TEXT(".M_")+Slot)):nullptr);
            }
            if(ClockNape[I].IsValid())Hood->SetMaterial(I,Show?ClockPads[I].Get():ClockNape[I].Get());
            else if(!Slot.StartsWith(TEXT("OC_Oakum")))
                for(int32 Lod=0;Lod<Hood->GetNumLODs();++Lod)Hood->ShowMaterialSection(I,0,Show,Lod);
        }
    }
    FHeadgear Headgear;
    bool ClockWorn=false;
    // The collar band's UVs stretch its leather grain into streaks. The plugin's copy of that material spaces the grain by height.
    // -LegacyCollar keeps the original.
    TArray<TPair<TWeakObjectPtr<USkeletalMeshComponent>,int32>> CollarSlots;
    TStrongObjectPtr<UMaterialInterface> CollarWas,CollarNow;
    void CollarGrain(bool On)
    {
        for(const auto& S:CollarSlots)if(S.Key.IsValid())S.Key->SetMaterial(S.Value,On?CollarNow.Get():CollarWas.Get());
    }
    void InitCollar()
    {
        const TCHAR* Path=TEXT("/OakumClockHelmet/Materials/Collar/M_OC_Edge");
        if(!Leather.Live||FParse::Param(FCommandLine::Get(),TEXT("LegacyCollar"))||!FPackageName::DoesPackageExist(Path))return;
        CollarNow.Reset(LoadObject<UMaterialInterface>(nullptr,*(FString(Path)+TEXT(".M_OC_Edge"))));
        if(!CollarNow.IsValid())return;
        for(auto* C:{Layers[5].Get(),Foundation.Get()})
        {
            if(!C)continue;
            const auto Slots=C->GetMaterialSlotNames();
            for(int32 I=0;I<Slots.Num();++I)if(Slots[I].ToString().StartsWith(TEXT("OC_Edge")))
            {
                if(!CollarWas.IsValid())CollarWas.Reset(C->GetMaterial(I));
                CollarSlots.Emplace(C,I);
            }
        }
        CollarGrain(true);
        UE_LOG(LogTemp,Display,TEXT("COLLAR grain on %d slots"),CollarSlots.Num());
    }
    // A third of the boots' outer surface faces inward in the supplied mesh, so it was not drawn. The plugin's copies of the boot
    // materials draw both sides. -LegacyBoots keeps the originals.
    TArray<TStrongObjectPtr<UMaterialInterface>> BootWas,BootNow;
    void BootSides(bool On)
    {
        auto* Boot=Layers.IsValidIndex(0)?Layers[0].Get():nullptr;if(!Boot)return;
        for(int32 I=0;I<BootNow.Num();++I)if(BootNow[I].IsValid())Boot->SetMaterial(I,On?BootNow[I].Get():BootWas[I].Get());
    }
    void InitBoots()
    {
        auto* Boot=Layers.IsValidIndex(0)?Layers[0].Get():nullptr;
        if(!Boot||PlayerEdition()!=TEXT("OakumLeather")||FParse::Param(FCommandLine::Get(),TEXT("LegacyBoots")))return;
        const auto Slots=Boot->GetMaterialSlotNames();
        int32 Drawn=0;
        for(int32 I=0;I<Slots.Num();++I)
        {
            const FString Path=TEXT("/OakumClockHelmet/Materials/Boot/M_")+Slots[I].ToString();
            BootWas.Emplace(Boot->GetMaterial(I));
            BootNow.Emplace(FPackageName::DoesPackageExist(Path)?LoadObject<UMaterialInterface>(nullptr,*(Path+TEXT(".M_")+Slots[I].ToString())):nullptr);
            Drawn+=BootNow.Last().IsValid();
        }
        BootSides(true);
        UE_LOG(LogTemp,Display,TEXT("BOOTS both sides on %d of %d slots"),Drawn,Slots.Num());
    }
    bool GroomOnly=FParse::Param(FCommandLine::Get(),TEXT("GroomOnly"));
    double Aback=31.,Afar=44.; // cm from the eye back to the body in first person: standing and walking, and in a run
    TArray<int32> Upper;
    int32 Dress=0,Flap[2]={INDEX_NONE,INDEX_NONE};
    bool Iris=FParse::Param(FCommandLine::Get(),TEXT("Iris"));
    bool BellFilm=FParse::Param(FCommandLine::Get(),TEXT("BellFilm"));
    FPlayerGround Ground;
    FPlayerJoints Joints;
    FPlayerDrape Drape;
    FPlayerExpression Expression;
    FOakumLeather Leather;
    FWardenHair Locks;
#include "OakumTest.inl"
#include "ClockShots.inl"
    double CurrentSpeed=0.;
    bool Rebase=true;
    int LastGesture=0;
    double GestureWeight=0.,LastLocalTime=0.;
    // Atelier hand layer (-AtelierHands=Sef|Mara): A_Rigger_Atelier_<Who>, retargeted by Tools/atelier_retarget.py,
    // keys only hand_X and the digits relative to the forearm, so its local rotations ride over any body clip.
    FTake Atelier;
    TArray<int32> HandChain;
    TArray<FName> HandNames;
    double AtelierTime=0.,AtelierWeight=0.,AtelierFingers=0.;
    FVector LastFoot=FVector::ZeroVector;
    double Phase=0.,Time=0.,Move=0.,Run=0.,Heading=0.,WalkLength=0.,RunLength=0.;
    bool Located=false;
    // He sets off, stops and turns with real steps (SettleSteps.h). Seen from outside only. The default; -LegacySteps keeps the old way.
    FSettleSteps Settle;
    bool Stepping=false,Stepped=false;
    // His body comes round after his path as people's do (BodyTurn.h). The default since dyl passed the film; -LegacyTurn turns him at once.
    FBodyTurn Turning;
    bool Rounding=false;double TwistLoad=0.;
    const bool WantTurn=!FParse::Param(FCommandLine::Get(),TEXT("LegacyTurn"));
    const bool WantSteps=!FParse::Param(FCommandLine::Get(),TEXT("LegacySteps"));
    int Frame=-80;
#include "PaceMeter.inl"
    uint32 Seen=0;
    static USkeletalMesh* Asset(const TCHAR* Key)
    {
        // The thicker hands made from the first-person ones (Tools/ImportBodyHand.ps1), worn with the new build. -OldHands keeps the gloves.
        static const bool Thick=NewBuild()&&!FParse::Param(FCommandLine::Get(),TEXT("OldHands"));
        const TCHAR* Hands=TEXT("/OakumClockHelmet/Hands/SK_Rigger_BodyHands");
        if(Thick&&!FCString::Strcmp(Key,TEXT("Gloves"))&&FPackageName::DoesPackageExist(Hands))
            if(auto* Mesh=LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("%s.SK_Rigger_BodyHands"),Hands)))
            {
                UE_LOG(LogTemp,Display,TEXT("RIGGER HANDS thick"));
                return Mesh;
            }
        if(FOakumLeather::Layer(Key))
            return LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Player/OakumLeather/Live/SK_Rigger_%s.SK_Rigger_%s"),Key,Key));
        return LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Player/%s/SK_Rigger_%s.SK_Rigger_%s"),*PlayerEdition(),Key,Key));
    }
    USkeletalMeshComponent* Garment(ATidePawn* P,UPoseableMeshComponent* Lead,const TCHAR* Key,USkeletalMesh* Fitted=nullptr)
    {
        auto* Mesh=Fitted?Fitted:Asset(Key);
        if(!Mesh||Mesh->GetSkeleton()!=Lead->GetSkinnedAsset()->GetSkeleton())return nullptr;
        auto* Piece=NewObject<USkeletalMeshComponent>(P);
        Piece->SetupAttachment(Lead);
        // At rest the hands are at the belt. A close camera can exclude those
        // bounds entirely while a hand reaches above the shoulder. Use the
        // already expanded body bounds, including in the layered Vesper fit.
        if(!FCString::Strcmp(Key,TEXT("Cuffs"))||(FOakumLeather::Enabled()&&(!FCString::Strcmp(Key,TEXT("Gloves"))||!FCString::Strcmp(Key,TEXT("Sleeves")))))
            Piece->bUseAttachParentBound=true;
        Piece->SetSkeletalMesh(Mesh);
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Piece->SetGenerateOverlapEvents(false);Piece->SetCanEverAffectNavigation(false);
        Piece->SetCastShadow(false);Piece->RegisterComponent();
        Piece->SetLeaderPoseComponent(Lead);
        Piece->PrestreamTextures(22.f,false);
        UE_LOG(LogTemp,Display,TEXT("RIGGER fitted %s %d"),Key,Piece->GetNumBones());
        return Piece;
    }
    // Body actions were authored from the front. Match the camera hand in
    // component space once, retaining each joint's own rest roll and offsets.
    static bool MatchCameraSide(const FReferenceSkeleton& Ref, FTake& Clip)
    {
        const int32 Count=Ref.GetNum();
        TArray<int32> Other;
        TArray<FQuat> Bind,Animated,Target;
        Other.SetNum(Count);Bind.SetNum(Count);Animated.SetNum(Count);Target.SetNum(Count);
        for(int32 I=0;I<Count;++I)
        {
            const FString Name=Ref.GetBoneName(I).ToString();
            FString Peer=Name;
            if(Name.EndsWith(TEXT("_L")))Peer=Name.LeftChop(1)+TEXT("R");
            else if(Name.EndsWith(TEXT("_R")))Peer=Name.LeftChop(1)+TEXT("L");
            Other[I]=Ref.FindBoneIndex(FName(*Peer));
            if(Other[I]==INDEX_NONE)return false;
            const int32 Parent=Ref.GetParentIndex(I);
            Bind[I]=((Parent<0?FQuat::Identity:Bind[Parent])*Ref.GetRefBonePose()[I].GetRotation()).GetNormalized();
            auto& Keys=Clip.Tracks[I];
            if(Keys.Num()==1)
            {
                const FTransform Constant=Keys[0];
                Keys.Init(Constant,Clip.Frames);
            }
        }
        for(int32 K=0;K<Clip.Frames;++K)
        {
            for(int32 I=0;I<Count;++I)
            {
                const int32 Parent=Ref.GetParentIndex(I);
                Animated[I]=((Parent<0?FQuat::Identity:Animated[Parent])*Clip.Tracks[I][K].GetRotation()).GetNormalized();
            }
            for(int32 I=0;I<Count;++I)
            {
                const int32 J=Other[I],Parent=Ref.GetParentIndex(I);
                const FQuat Delta=Animated[J]*Bind[J].Inverse();
                Target[I]=(FQuat(Delta.X,-Delta.Y,-Delta.Z,Delta.W)*Bind[I]).GetNormalized();
                Clip.Tracks[I][K].SetRotation(Parent<0?Target[I]:(Target[Parent].Inverse()*Target[I]).GetNormalized());
            }
        }
        return true;
    }
    // Oakum's longer arms and narrower chest (PlayerBuild.inl). The default; -OldBuild keeps the old body.
    static bool NewBuild(){return PlayerEdition()==TEXT("OakumLeather")&&!FParse::Param(FCommandLine::Get(),TEXT("OldBuild"));}
    void ReadBuild(USkeletalMesh* Mesh)
    {
        if(!NewBuild())return;
        const bool Bound=Build.Bind(Mesh->GetRefSkeleton());
        if(!Bound)Build.Bones.Reset();
        if(Bound)UE_LOG(LogTemp,Display,TEXT("RIGGER BUILD new, %d bones resized"),Build.Bones.Num());
        if(!Bound)UE_LOG(LogTemp,Error,TEXT("RIGGER BUILD skeleton doesn't fit, keeping the old build"));
    }
    // Oakum's walk fitted to a real person's steps, for 1.5 m/s. It swaps only this clip and its length, so every check for
    // the edition's name stays true. It is the default since dyl passed the film from the game. -LegacyWalk keeps the old one.
    // Tools/ImportHumanWalk.ps1 makes the clip.
    bool ReadWalk(USkeletalMesh* Mesh)
    {
        constexpr bool HumanByDefault=true;
        const TCHAR* Human=TEXT("/OakumClockHelmet/Walk/A_Rigger_Walk_Human");
        const bool Asked=FParse::Param(FCommandLine::Get(),TEXT("HumanWalk"));
        if((Asked||HumanByDefault)&&PlayerEdition()==TEXT("OakumLeather")&&!FParse::Param(FCommandLine::Get(),TEXT("LegacyWalk")))
        {
            FTake Clip;
            if(FPackageName::DoesPackageExist(Human)&&Clip.Read(Mesh,TEXT("Walk_Human"),true,Human))
            {
                Loc[1]=MoveTemp(Clip);
                HumanWalk=true;
                WalkLength=161.; // cm in one stride (both feet), measured on the clip
                UE_LOG(LogTemp,Display,TEXT("RIGGER WALK human, %d frames, %.1f cm a stride"),Loc[1].Frames,WalkLength);
                return true;
            }
            UE_LOG(LogTemp,Warning,TEXT("RIGGER WALK human clip missing or unreadable, keeping the old walk"));
        }
        if(!Loc[1].Read(Mesh,TEXT("Walk"),true))return false;
        UE_LOG(LogTemp,Display,TEXT("RIGGER WALK old, %d frames, %.1f cm a stride"),Loc[1].Frames,WalkLength);
        return true;
    }
    // Oakum's run from a captured person's, for the game's 5.96 m/s. The default since dyl passed the film from the game;
    // -LegacyRun keeps the old one. Clip and stride change together, or his boots would slide. Tools/ImportHumanWalk.ps1 makes this clip too.
    bool ReadRun(USkeletalMesh* Mesh)
    {
        const TCHAR* Human=TEXT("/OakumClockHelmet/Walk/A_Rigger_Run_Human");
        if(!FParse::Param(FCommandLine::Get(),TEXT("LegacyRun"))&&PlayerEdition()==TEXT("OakumLeather"))
        {
            FTake Clip;
            if(FPackageName::DoesPackageExist(Human)&&Clip.Read(Mesh,TEXT("Run_Human"),true,Human))
            {
                Loc[2]=MoveTemp(Clip);
                RunLength=384.5; // cm in one stride (both feet), from OakumRunStride.txt
                UE_LOG(LogTemp,Display,TEXT("RIGGER RUN human, %d frames, %.1f cm a stride"),Loc[2].Frames,RunLength);
                return true;
            }
            UE_LOG(LogTemp,Warning,TEXT("RIGGER RUN human clip missing or unreadable, keeping the old run"));
        }
        if(!Loc[2].Read(Mesh,TEXT("Sprint"),true))return false;
        UE_LOG(LogTemp,Display,TEXT("RIGGER RUN old, %d frames, %.1f cm a stride"),Loc[2].Frames,RunLength);
        return true;
    }
    // How far the run carries the neck ahead of his feet, from the clip itself: the old run 11 cm, the captured one 22. The body has to
    // stand that much further back, or the player looks into the coat. 23 cm more keeps the collar out of the picture straight down.
    void MeasureRun(const FReferenceSkeleton& Ref)
    {
        const int32 Neck=Ref.FindBoneIndex(TEXT("neck"));
        if(Neck==INDEX_NONE)return;
        TArray<FTransform> At;At.SetNum(Ref.GetNum());
        double Ahead=0.;
        for(int32 K=0;K<32;++K)
        {
            for(int32 I=0;I<At.Num();++I)At[I]=Loc[2].At(I,Loc[2].End()*K/32.);
            Ahead=FMath::Max(Ahead,double(FPlayerGround::Component(At,Ref,Neck).GetTranslation().Y));
        }
        Afar=23.+FMath::Clamp(Ahead,0.,30.);
        UE_LOG(LogTemp,Display,TEXT("RIGGER RUN neck %.1f cm ahead, body %.1f cm behind the eye"),Ahead,Afar);
    }
    // Oakum shifting his weight from leg to leg, 14 s long, with the feet where the old stand has them. The default since
    // dyl passed the film from the game. -LegacyStand keeps the old one. Tools/ImportHumanWalk.ps1 makes this clip too.
    bool ReadStand(USkeletalMesh* Mesh)
    {
        constexpr bool ShiftByDefault=true;
        const TCHAR* Shift=TEXT("/OakumClockHelmet/Walk/A_Rigger_Stand_Shift");
        const bool Asked=FParse::Param(FCommandLine::Get(),TEXT("HumanStand"));
        if((Asked||ShiftByDefault)&&PlayerEdition()==TEXT("OakumLeather")&&!FParse::Param(FCommandLine::Get(),TEXT("LegacyStand")))
        {
            FTake Clip;
            if(FPackageName::DoesPackageExist(Shift)&&Clip.Read(Mesh,TEXT("Stand_Shift"),true,Shift))
            {
                Loc[0]=MoveTemp(Clip);
                UE_LOG(LogTemp,Display,TEXT("RIGGER STAND shifting, %d frames"),Loc[0].Frames);
                return true;
            }
            UE_LOG(LogTemp,Warning,TEXT("RIGGER STAND shifting clip missing or unreadable, keeping the old stand"));
        }
        return Loc[0].Read(Mesh,TEXT("Stand"),true);
    }
    bool Init(ATidePawn* P,UPoseableMeshComponent* Arms)
    {
        if(!FitCuffs(P,Arms))return false;
        auto* Mesh=Asset(TEXT("Legs"));if(!Mesh)return false;
        TArray<FString> Lines;
        if(!FFileHelper::LoadFileToStringArray(Lines,*(FPaths::ProjectContentDir()/TEXT("Models")/(PlayerEdition()+TEXT("Stride.txt"))))||Lines.Num()!=2)return false;
        WalkLength=FCString::Atod(*Lines[0]);RunLength=FCString::Atod(*Lines[1]);
        if(WalkLength<85.||RunLength<=WalkLength)return false;
        if(!ReadStand(Mesh)||!ReadWalk(Mesh)||!ReadRun(Mesh))return false;
        MeasureRun(Mesh->GetRefSkeleton());
        auto* Base=NewObject<UPoseableMeshComponent>(P);
        Legs=Base;Base->SetSkinnedAssetAndUpdate(Mesh);
        Base->SetCollisionEnabled(ECollisionEnabled::NoCollision);Base->SetCastShadow(false);
        Base->SetCanEverAffectNavigation(false);Base->SetGenerateOverlapEvents(false);
        Base->SetBoundsScale(3.f);Base->RegisterComponent();
        if(Base->BoneSpaceTransforms.Num()!=Mesh->GetRefSkeleton().GetNum())return false;
        ReadBuild(Mesh);
        for(const TCHAR* Name:{TEXT("Boot"),TEXT("Belt"),TEXT("Hide"),TEXT("Coat"),TEXT("Trim"),TEXT("Mantle"),TEXT("Sleeves"),TEXT("Gloves"),TEXT("Hood")})
        {
            auto* Layer=Garment(P,Base,Name);if(!Layer)return false;
            Layers.Add(Layer);
        }
        // Cuts with a sewn seam layer (welts and stitches on their own skinned mesh) wear it over the garments.
        if(FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/Workshop/Player/%s/SK_Rigger_Seams"),*PlayerEdition())))
        {
            if(auto* Sewn=Garment(P,Base,TEXT("Seams")))Layers.Add(Sewn);
        }
        if(Tailored)
        {
            Foundation=Garment(P,Base,TEXT("Base"));
            const bool HasFace=FPaths::FileExists(FPaths::ProjectContentDir()/TEXT("Models")/(PlayerEdition()+TEXT("Bell.vis")));
            const TCHAR* FaceAsset=TEXT("Face");
            if(HasFace)
            {
                if(Bistre) FaceAsset=TEXT("Bistre");
                else if(Ochre) FaceAsset=TEXT("Ochre");
                else if(Sienna) FaceAsset=TEXT("Sienna");
                else if(Patina) FaceAsset=TEXT("Patina");
                else if(Umber) FaceAsset=TEXT("Umber");
                else if(Silk) FaceAsset=FParse::Param(FCommandLine::Get(),TEXT("Flax"))?TEXT("Flax"):TEXT("Silk");
                else if(Enamel) FaceAsset=TEXT("Enamel");
                else if(Sable) FaceAsset=TEXT("Sable");
                else if(Kohl) FaceAsset=TEXT("Kohl");
                else if(Loom) FaceAsset=PlayerEdition()==TEXT("Brine")?TEXT("LoomBeard"):TEXT("LoomFinish");
                else if(Livery) FaceAsset=TEXT("Groom");
                else if(Iris) FaceAsset=TEXT("Blend");
                else FaceAsset=TEXT("Performance");
            }
            Portrait=Garment(P,Base,FaceAsset);
            // Strand groom from the hair pipeline, bound to this head, simulated by the HairStrands plugin (-NoGroom skips it for cost comparisons).
            if(Portrait.IsValid()&&!FParse::Param(FCommandLine::Get(),TEXT("NoGroom")))
                UE_LOG(LogTemp,Display,TEXT("GROOM lookup /Game/Workshop/Player/%s/G_%s exists %d"),*PlayerEdition(),FaceAsset,
                    int(FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/Workshop/Player/%s/G_%s"),*PlayerEdition(),FaceAsset))));
            if(Portrait.IsValid()&&!FParse::Param(FCommandLine::Get(),TEXT("NoGroom"))&&FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/Workshop/Player/%s/G_%s"),*PlayerEdition(),FaceAsset)))
            {
                auto* Asset=LoadObject<UGroomAsset>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Player/%s/G_%s.G_%s"),*PlayerEdition(),FaceAsset,FaceAsset));
                auto* Binding=LoadObject<UGroomBindingAsset>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Player/%s/GB_%s.GB_%s"),*PlayerEdition(),FaceAsset,FaceAsset));
                if(!Asset)UE_LOG(LogTemp,Warning,TEXT("GROOM asset failed to load for %s (binding %d)"),FaceAsset,Binding?1:0);
                if(Asset)
                {
                    auto* Hair=NewObject<UGroomComponent>(P);
                    Hair->SetupAttachment(Portrait.Get());
                    Hair->SetGroomAsset(Asset,Binding);
                    if(auto* Strand=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Workshop/Player/%s/M_Groom_%s.M_Groom_%s"),*PlayerEdition(),FaceAsset,FaceAsset)))
                        Hair->SetMaterial(0,Strand);
                    Hair->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    Hair->RegisterComponent();
                    Groom=Hair;
                    // Visibility diagnostics: -GroomLOD0 forces strands at LOD 0, -GroomNoSim rules out a sim collapse.
                    if(FParse::Param(FCommandLine::Get(),TEXT("GroomLOD0")))Hair->SetForcedLOD(0);
                    if(FParse::Param(FCommandLine::Get(),TEXT("GroomNoSim")))Hair->SetEnableSimulation(false);
                    Hair->UpdateComponentToWorld();Hair->UpdateBounds();
                    const FBox GB=Hair->Bounds.GetBox(),HB=Portrait->Bounds.GetBox();
                    const USkeletalMesh* Target=Binding?Binding->GetTargetSkeletalMesh():nullptr;
                    const UMaterialInterface* HairMat=Hair->GetMaterial(0);
                    UE_LOG(LogTemp,Display,TEXT("GROOM bounds groom %s size %s head %s size %s target %s component %s match %d material %s"),
                        *GB.GetCenter().ToString(),*GB.GetSize().ToString(),*HB.GetCenter().ToString(),*HB.GetSize().ToString(),
                        Target?*Target->GetName():TEXT("none"),*Portrait->GetSkinnedAsset()->GetName(),int(Target==Portrait->GetSkinnedAsset()),
                        HairMat?*HairMat->GetName():TEXT("none"));
                    if(GroomOnly)
                    {
                        // Hide the ribbon strands so the groom is judged on its own.
                        const int32 SilkSlot=Portrait->GetMaterialIndex(FName(TEXT("Silk")));
                        if(SilkSlot!=INDEX_NONE)for(int32 Lod=0;Lod<Portrait->GetNumLODs();++Lod)Portrait->ShowMaterialSection(SilkSlot,0,false,Lod);
                    }
                    UE_LOG(LogTemp,Display,TEXT("GROOM bound %s groups %d binding %d ribbons %s"),*Asset->GetName(),Asset->GetNumHairGroups(),Binding?1:0,GroomOnly?TEXT("hidden"):TEXT("shown"));
                }
            }
            if(Livery)
            {
                Outer=Garment(P,Base,Sienna?TEXT("SiennaCoat"):Patina?TEXT("PatinaCoat"):Loom?TEXT("LoomCoat"):TEXT("Livery"));
                if(Loom)
                {
                    Fibers=Garment(P,Base,TEXT("Fiber"));
                    if(!Fibers.IsValid())return false;
                    if(Patina)
                    {
                        Seams=Garment(P,Base,TEXT("PatinaThread"));
                        if(!Seams.IsValid())return false;
                    }
                }
                if(!Outer.IsValid()||!Loc[5].Read(Mesh,TEXT("Signal"),true))return false;
                UE_LOG(LogTemp,Display,TEXT("LIVERY action keys %d"),Loc[5].Frames);
            }
            if(FParse::Param(FCommandLine::Get(),TEXT("ClockHelmet"))&&FPackageName::DoesPackageExist(TEXT("/OakumClockHelmet/SK_Helmet")))
            {
                // Loaded only from the plugin; nothing changes when the switch is off or the asset is absent.
                if(auto* HelmetMesh=LoadObject<USkeletalMesh>(nullptr,TEXT("/OakumClockHelmet/SK_Helmet.SK_Helmet")))
                    if(auto* Worn=Garment(P,Base,TEXT("ClockHelmet"),HelmetMesh))
                    {
                        ClockHelmet=Worn;
                        Worn->bIgnoreLeaderPoseComponentLOD=true;Worn->bSyncAttachParentLOD=false; // the body has one LOD; the helmet picks its own
                        // From its own size, not the whole body's; doubled so a leaning head never leaves the bounds.
                        Worn->bComponentUseFixedSkelBounds=true;Worn->SetBoundsScale(2.f);
                        Worn->InvalidateCachedBounds();Worn->UpdateBounds();
                    }
                UE_LOG(LogTemp,Display,TEXT("CLOCKHELMET %s"),ClockHelmet.IsValid()?TEXT("worn"):TEXT("requested but not loaded (skeleton mismatch or missing)"));
            }
            if(ClockHelmet.IsValid()&&PlayerEdition()==TEXT("OakumLeather")){Headgear.Init(P,Base);Dress=Headgear.Fit();}
            // Off by default. Tools/ImportOuterBracer.ps1 makes the mesh; it goes over the sleeve, so nothing has to be hidden.
            if(FParse::Param(FCommandLine::Get(),TEXT("OuterBracer"))&&PlayerEdition()==TEXT("OakumLeather"))
            {
                if(FPackageName::DoesPackageExist(TEXT("/OakumClockHelmet/Bracer/SK_Rigger_CuffOut")))
                    if(auto* BracerMesh=LoadObject<USkeletalMesh>(nullptr,TEXT("/OakumClockHelmet/Bracer/SK_Rigger_CuffOut.SK_Rigger_CuffOut")))
                        if(auto* Worn=Garment(P,Base,TEXT("OuterBracer"),BracerMesh))
                        {
                            Worn->bUseAttachParentBound=true; // as for the hands: a raised arm leaves the mesh's own bounds
                            Worn->UpdateBounds();
                            OuterBracer=Worn;
                        }
                UE_LOG(LogTemp,Display,TEXT("RIGGER BRACER %s"),OuterBracer.IsValid()?TEXT("worn"):TEXT("requested but not loaded (skeleton mismatch or missing)"));
            }
            if(HasFace&&Portrait.IsValid())Expression.Init(Portrait.Get());
            UE_LOG(LogTemp,Display,TEXT("BELL adaptive apron with IK clearance active"));
            if(!Foundation.IsValid()||!Portrait.IsValid())return false;
            if(!Leather.Init(Base,Foundation.Get(),Portrait.Get(),Layers[8].Get(),Layers[4].Get(),Layers[5].Get()))return false;
            InitCollar();
            InitBoots();
            if(!Loc[3].Read(Mesh,TEXT("BodyReach"),true)||!Loc[4].Read(Mesh,TEXT("BodyExamine"),true))return false;
            const auto& Ref=Mesh->GetRefSkeleton();
            if(!MatchCameraSide(Ref,Loc[3])||!MatchCameraSide(Ref,Loc[4]))return false;
            FString Who;
            if(FParse::Value(FCommandLine::Get(),TEXT("AtelierHands="),Who))
            {
                const FString Clip=TEXT("Atelier_")+Who;
                if(!Atelier.Read(Mesh,*Clip,true))return false;
                for(int32 I=0;I<Ref.GetNum();++I)
                {
                    const FString Name=Ref.GetBoneName(I).ToString();
                    if(Name.StartsWith(TEXT("hand_"))||Name.StartsWith(TEXT("digit"))){HandChain.Add(I);HandNames.Add(Ref.GetBoneName(I));}
                }
                UE_LOG(LogTemp,Display,TEXT("ATELIER hands %s keys %d chain %d"),*Clip,Atelier.Frames,HandChain.Num());
                if(HandChain.Num()!=32)return false;
            }
            int32 Core=Ref.FindBoneIndex(TEXT("spine"));
            Flap[0]=Ref.FindBoneIndex(TEXT("flap_L"));Flap[1]=Ref.FindBoneIndex(TEXT("flap_R"));
            if(Core<0||Flap[0]<0||Flap[1]<0)return false;
            for(int32 I=0;I<Ref.GetNum();++I)
            {
                for(int32 K=I;K!=INDEX_NONE;K=Ref.GetParentIndex(K))
                    if(K==Core){Upper.Add(I);break;}
            }
            if(Upper.Num()<40)return false;
        }
        auto* Light=NewObject<UPointLightComponent>(P);
        Light->SetAttenuationRadius(192.f);Light->SetCastShadows(false);
        Light->SetIntensity(445.f);Light->SetLightColor(FLinearColor(1.f,.85f,.69f));
        if(Loom)
        {
            Light->SetLightColor(FLinearColor(.92f,.96f,1.f));
            Light->SetSourceRadius(Sienna?20.f:14.f);
            Light->SetSoftSourceRadius(Sienna?31.f:25.f);
        }
        Light->RegisterComponent();Bounce=Light;
        // The portrait camera uses a broad, warm reflection from the street.
        // Keep the rest of the world and normal exploration lighting unchanged.
        if(Enamel&&!FParse::Param(FCommandLine::Get(),TEXT("NoPortraitFill")))
        {
            auto* Fill=NewObject<UPointLightComponent>(P);
            Fill->SetAttenuationRadius(156.f);
            Fill->SetCastShadows(false);
            Fill->SetSourceRadius(23.f);
            Fill->SetSoftSourceRadius(39.f);
            Fill->SetLightColor(FLinearColor(1.f,.87f,.75f));
            Fill->SetIntensity(0.f);
            Fill->RegisterComponent();
            PortraitFill=Fill;
            if(Umber&&FParse::Param(FCommandLine::Get(),TEXT("Wick")))
            {
                // Compact reflection of the overhead glass in the lift court.
                // This lights the whole portrait, following the head as it turns.
                auto* HighLight=NewObject<UPointLightComponent>(P);
                FParse::Value(FCommandLine::Get(),TEXT("WickPower="),GlintPower);
                GlintPower=FMath::Clamp(GlintPower,0.f,420.f);
                HighLight->SetAttenuationRadius(135.f);
                HighLight->SetSourceRadius(2.1f);
                HighLight->SetSoftSourceRadius(.22f);
                HighLight->SetLightColor(FLinearColor(.91f,.957f,1.f));
                HighLight->SetCastShadows(false);
                HighLight->SetIntensity(0.f);
                HighLight->RegisterComponent();
                WindowGlint=HighLight;
                if(FParse::Param(FCommandLine::Get(),TEXT("Glaze"))&&Portrait.IsValid())
                {
                    FParse::Value(FCommandLine::Get(),TEXT("PaneRadiance="),PaneRadiance);
                    PaneRadiance=FMath::Clamp(PaneRadiance,0.f,2400.f);
                    auto* Film=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Workshop/Player/M_Glaze_Window.M_Glaze_Window"));
                    const int32 EyeSlot=Portrait->GetMaterialIndex(FName(TEXT("Cornea")));
                    if(Film&&EyeSlot!=INDEX_NONE)
                    {
                        EyeFilm=Portrait->CreateDynamicMaterialInstance(EyeSlot,Film);
                        if(EyeFilm.IsValid())UE_LOG(LogTemp,Display,TEXT("GLAZE film %d radiance %.1f"),EyeSlot,PaneRadiance);
                    }
                    if(!EyeFilm.IsValid())UE_LOG(LogTemp,Error,TEXT("GLAZE missing cornea material"));
                }
                UE_LOG(LogTemp,Display,TEXT("WICK window %.1f"),GlintPower);
            }
        }
        UE_LOG(LogTemp,Display,TEXT("RIGGER edition %s"),*PlayerEdition());
        return true;
    }
    void SettleStand()
    {
        const auto& Ref=Legs->GetSkinnedAsset()->GetRefSkeleton();
        TArray<FTransform> Still;Still.SetNum(Ref.GetNum());
        for(int32 I=0;I<Still.Num();++I)Still[I]=Loc[0].At(I,0.);
        for(int32 I=0;I<2;++I)
        {
            const FVector Q=FPlayerGround::Component(Still,Ref,Ref.FindBoneIndex(I?TEXT("toe_R"):TEXT("toe_L"))).GetTranslation();
            Settle.Stand[I]={Q.X,Q.Y,Q.Z};
        }
    }
    double Travel(ATidePawn* P,double Dt,bool Show)
    {
        P->RiggerSteps=false;
        ThirdPerson::Ready(P);
        const bool World=Show&&(P->Region||ThirdPerson::Showing(P))&&P->RiggerGrounded;
        const bool Full=World&&P->RiggerView!=0;
        // Nothing to fight, in first person: the whole coat is on, and his own arms whenever the first-person ones are out of sight.
        const auto& View=ViewHands::Player();
        const bool Calm=!Full&&View.Calm(),Arms=!Full&&View.Own>0.;
        Cuffs->SetVisibility(Show&&!Full&&!View.Sunk());
        Legs->SetVisibility(World);
        Bounce->SetVisibility(World);
        if(PortraitFill.IsValid()) PortraitFill->SetVisibility(World);
        if(WindowGlint.IsValid()) WindowGlint->SetVisibility(World&&P->RiggerView==3);
        Legs->SetCastShadow(Full);
        for(auto Layer:Layers)Layer->SetCastShadow(Full);
        for(int j=0;j<Layers.Num();++j)Layers[j]->SetVisibility(World&&(Full||j<4||(Calm&&(j<6||j>8))||(Arms&&(j==6||j==7))));
        if(Tailored)
        {
            const bool Fitting=Full&&Dress==2;
            if(Outer.IsValid()){Outer->SetVisibility(Full&&Dress==1);Outer->SetCastShadow(Full&&Dress==1);}
            if(Fibers.IsValid())
            {
                Fibers->SetVisibility(Full&&Dress==1);
                Fibers->SetCastShadow(false);
                if(Seams.IsValid())
                {
                    Seams->SetVisibility(Full&&Dress==1);
                    Seams->SetCastShadow(false);
                }
            }
            Foundation->SetVisibility(Fitting);Foundation->SetCastShadow(Fitting);
            Portrait->SetVisibility(Full&&Dress==1);Portrait->SetCastShadow(Full&&Dress==1);
            if(Groom.IsValid()){Groom->SetVisibility(Full&&Dress==1);Groom->SetCastShadow(Full&&Dress==1);}
            if(Full)
            {
                Legs->SetVisibility(!Fitting);
                for(int j=0;j<Layers.Num();++j)
                {
                    // Hands remain visible in all three fits. The last layer is the hood.
                    // Oakum's own Face layer is a whole head with hair, so his old hood comes off with the helmet, whatever the cut says.
                    bool On=Fitting?(j==7||(Masked&&j==8)):(j!=8||Dress==0||(Masked&&!(Leather.Live&&Portrait.IsValid())));
                    Layers[j]->SetVisibility(On);Layers[j]->SetCastShadow(On);
                }
                Legs->SetCastShadow(!Fitting);
            }
        }
        // The bracer goes with the body's own arms, also in first person when the player looks down at them.
        if(OuterBracer.IsValid()){OuterBracer->SetVisibility(Full?Dress!=2:World&&Arms);OuterBracer->SetCastShadow(Full&&Dress!=2);}
        if(ClockHelmet.IsValid())
        {
            // Helmet fit only, third person only; the old shell is hidden while it is worn, and the head inside it
            // shows so the eyes read behind the smoky lenses. First person hides it so it never blocks the view.
            const bool Worn=Full&&Dress==0;
            ClockHelmet->SetVisibility(Worn);ClockHelmet->SetCastShadow(Worn);
            if(Worn!=ClockWorn){ClockWorn=Worn;ClockShell(!Worn);}
        }
        Headgear.Show(Full,Dress);
        if(Tailored&&Leather.Live)Locks.Show(Legs.Get(),Full&&Dress!=0);
        if(!World){Located=false;Move=0.;Run=0.;LastGesture=0;GestureWeight=0.;return 0.;}
        FVector D=P->RiggerOrigin-LastFoot;LastFoot=P->RiggerOrigin;D.Z=0;
        const double Yaw=P->RiggerYaw;
        Rebase=!Located||D.Size()>FMath::Max(65.,Dt*850.);
        if(Rebase){D=FVector::ZeroVector;Heading=Yaw;Phase=0.;Move=Run=0.;}
        Located=true;
        double Speed=D.Size()/FMath::Max(.001,Dt);
        Time+=Dt;
        const bool Reverse=D.Dot(FRotator(0,Yaw,0).Vector())<-.18*D.Size();
        const double Target=ThirdPerson::Stance(P,Yaw,Speed>9.?D.Rotation().Yaw+(Reverse?180.:0.):Yaw);
        if(Livery)
        {
            const double Ease=1.-FMath::Exp(-9.*Dt);
            const double Bank=(Rounding?Turning.Lean(Speed):FMath::Clamp(FMath::FindDeltaAngleDegrees(Heading,Target)*.53,-8.,8.))*Move;
            TwistLoad=Rebase?0.:FMath::Lerp(TwistLoad,Rounding?Turning.Shoulders()*Move:0.,Ease);
            TurnLoad=Rebase?0.:FMath::Lerp(TurnLoad,Bank,Ease);
            PitchLoad=Rebase?0.:FMath::Lerp(PitchLoad,FMath::Clamp((Speed-CurrentSpeed)*.055,-4.,6.),Ease);
        }
        // Only along his own path: standing, going backwards and with a gun out in third person he turns at once.
        // The gun has its own test, because Stance gives his path too as long as he aims within 48 degrees of it.
        Rounding=WantTurn&&Tailored&&Full&&!Rebase&&!Reverse&&!ThirdPerson::Armed(P)&&Speed>9.&&FMath::Abs(FMath::FindDeltaAngleDegrees(Target,D.Rotation().Yaw))<.01;
        if(Rounding)Heading+=Turning.Step(Dt,Heading,Target);
        else{Turning.Rest();Heading+=FMath::FindDeltaAngleDegrees(Heading,Target)*(1.-FMath::Exp(-15.*Dt));}
        // Settle holds the boots; the body and all that hangs on it follow Base, which trails the game's position by up to 17 cm.
        Stepping=WantSteps&&Tailored&&Full;
        FVector Base=P->RiggerOrigin;
        if(Stepping)
        {
            const FSettleSteps::V Here={Base.X,Base.Y,Base.Z};
            if(Rebase||!Stepped){SettleStand();Settle.Phase=Phase;Settle.Reset(Here,FMath::DegreesToRadians(Heading-90.));}
            else Settle.Begin(Dt,Here,FMath::DegreesToRadians(Heading-90.),FMath::Lerp(WalkLength,RunLength,Run),Run>.05||Reverse,Reverse,{Base.X-D.X,Base.Y-D.Y,Base.Z});
            Base=FVector(Settle.Body.X,Settle.Body.Y,Settle.Body.Z);
            P->RiggerSteps=true;
        }
        Stepped=Stepping;
        Drape.Trail=Base-P->RiggerOrigin;
        Move=FMath::FInterpTo(Move,FMath::SmoothStep(4.,132.,Stepping?Settle.Speed:Speed),Dt,15.);
        Run=FMath::FInterpTo(Run,FMath::SmoothStep(250.,540.,Speed),Dt,12.);
        Phase+=D.Size()*(Reverse?-1.:1.)/FMath::Lerp(WalkLength,RunLength,Run);
        Phase-=FMath::FloorToDouble(Phase);
        if(Stepping)Phase=Settle.Phase;
        const FVector Forward=FRotator(0,Yaw,0).Vector();
        // In first person the body stands back from the eye, or the player looks down into his own collar. With nothing to fight it
        // stands nearer, so that the chest, both hands and the boots are in the picture. A run leans him forward, and the distance grows
        // with exactly the weight the run has in his pose. Otherwise it moves only when the blade goes away or comes back.
        const double Near=View.Eased()?21.:31.;
        Aback=Rebase&&!Full?Near:FMath::FInterpTo(Aback,Near,Dt,6.);
        const double Behind=FMath::Lerp(Aback,Afar,Run);
        Legs->SetWorldLocationAndRotation(Base-(Full?0.:Behind)*Forward,FRotator(0,Heading-90.,0));
        Bounce->SetWorldLocation(Base+FRotator(0,Heading+31.,0).Vector()*(Full?99.:58.)+FVector(0,0,Full?175.:102.));
        CurrentSpeed=Speed;
        if(PortraitFill.IsValid())
        {
            if(P->RiggerView==3)
                PortraitFill->SetWorldLocation(Base+FRotator(0,Heading-38.,0).Vector()*68.+FVector(0,0,157.));
            PortraitFill->SetIntensity(P->RiggerView==3?(Sienna?536.f:490.f):0.f);
            if(WindowGlint.IsValid())
            {
                WindowGlint->SetWorldLocation(Base+FRotator(0,Heading-10.,0).Vector()*66.+FVector(0.,0.,182.));
                WindowGlint->SetIntensity(P->RiggerView==3?GlintPower:0.f);
                if(EyeFilm.IsValid())
                {
                    // Reflect a pair of adjacent panes at the world position of
                    // the source. The eye normal and the camera define the ray.
                    const FVector NearPane=WindowGlint->GetComponentLocation();
                    const FVector FarPane=NearPane+FRotator(0.,Heading-90.,0.).Vector()*9.8+FVector(0.,0.,1.25);
                    EyeFilm->SetVectorParameterValue(TEXT("NearPane"),FLinearColor(NearPane.X,NearPane.Y,NearPane.Z));
                    EyeFilm->SetVectorParameterValue(TEXT("FarPane"),FLinearColor(FarPane.X,FarPane.Y,FarPane.Z));
                    EyeFilm->SetScalarParameterValue(TEXT("PaneLight"),World&&P->RiggerView==3?PaneRadiance*GlintPower/84.f:0.f);
                }
            }
        }
        if(P->RiggerView==3)
        {
            const auto* RearPC=Leather.Live&&Leather.StartNear?P->GetWorld()->GetFirstPlayerController():nullptr;
            const bool RearLook=RearPC&&(OakumRear||RearPC->IsInputKeyDown(EKeys::Backslash));
            Bounce->SetWorldLocation(Base+FRotator(0,Heading+(RearLook?202.:Sienna?17.:23.),0).Vector()*70.+FVector(0,0,Sienna?188.:186.));
            Bounce->SetIntensity(Sienna?1105.f:Loom?1320.f:Iris?1610.f:2150.f);
        }
        else Bounce->SetIntensity(Loom&&Full?810.f:445.f);
        return Speed;
    }
    void Pose(ATidePawn* P,int Which,double Seconds,double Dt)
    {
        auto& Poses=Legs->BoneSpaceTransforms;
        for(int I=0;I<Poses.Num();++I)
        {
            FTransform Motion;
            Motion.Blend(Loc[1].At(I,Phase*Loc[1].End()),Loc[2].At(I,Phase*Loc[2].End()),float(Run));
            Poses[I].Blend(Loc[0].At(I,FMath::Fmod(Time,Loc[0].End())),Motion,float(Move));
        }
        if(Tailored)
        {
            int Current=Which==12?3:(Which==11?4:0);
            if(Current)
            {
                if(Current!=LastGesture)GestureWeight=0.;
                LastGesture=Current;
                LastLocalTime=FMath::Min(Seconds,Loc[Current].End());
            }
            GestureWeight=FMath::Clamp(GestureWeight+(Current?1.:-1.)*Dt*8.,0.,1.);
            if(LastGesture&&GestureWeight>0.)
            {
                const float Alpha=float(FMath::SmoothStep(0.,1.,GestureWeight));
                for(int I:Upper)
                {
                    const FTransform RestMotion=Poses[I];
                    Poses[I].Blend(RestMotion,Loc[LastGesture].At(I,LastLocalTime),Alpha);
                }
            }
            if(Atelier.Frames)
            {
                // The wrist follows the body clips: full while standing, gone while walking or during a body gesture.
                // The fingers stay through the reach (gesture 3, F3) so curl, thumb and release read while the arm
                // reaches; previously the whole layer, fingers included, faded to zero for the reach. Inspection
                // (gesture 4, F7) has its own finger pose in BodyExamine, so the fingers still give way to it.
                const double Want=(1.-Move)*(1.-GestureWeight);
                const double Reaching=LastGesture==3?GestureWeight:0.;
                const double WantFingers=(1.-Move)*FMath::Max(1.-GestureWeight,Reaching);
                AtelierWeight=FMath::FInterpTo(AtelierWeight,Want,Dt,6.);
                AtelierFingers=FMath::FInterpTo(AtelierFingers,WantFingers,Dt,6.);
                AtelierTime=FMath::Fmod(AtelierTime+Dt,Atelier.End());
                for(int32 K=0;K<HandChain.Num();++K)
                {
                    const int32 I=HandChain[K];
                    const float Alpha=float(HandNames[K].ToString().StartsWith(TEXT("hand_"))?AtelierWeight:AtelierFingers);
                    Poses[I].SetRotation(FQuat::Slerp(Poses[I].GetRotation(),Atelier.At(I,AtelierTime).GetRotation(),Alpha).GetNormalized());
                }
                if(Frame%30==0)UE_LOG(LogTemp,Display,TEXT("ATELIER layer %d wrist %.3f fingers %.3f gesture %d time %.2f"),Frame,AtelierWeight,AtelierFingers,LastGesture,AtelierTime);
            }
            if(Livery)
            {
                if(CueAge>=0.)
                {
                    const double Duration=Loc[5].End();
                    const double Envelope=FMath::SmoothStep(0.,.115,CueAge)*(1.-FMath::SmoothStep(Duration-.19,Duration,CueAge));
                    const double Amount=Envelope*(1.-Move)*(1.-GestureWeight);
                    CueWeight=Amount;
                    for(int I=0;I<Poses.Num();++I)
                    {
                        const FTransform Previous=Poses[I];
                        Poses[I].Blend(Previous,Loc[5].At(I,FMath::Min(CueAge,Duration)),float(Amount));
                    }
                    CueAge+=Dt;
                    if(CueAge>=Duration){CueAge=-1.;CueWeight=0.;}
                }
                const auto& Ref=Legs->GetSkinnedAsset()->GetRefSkeleton();
                auto Bank=[&](FName Bone,double Gain,double Twist)
                {
                    int32 Index=Ref.FindBoneIndex(Bone);
                    if(Index<0)return;
                    const int Parent=Ref.GetParentIndex(Index);
                    const FQuat ToBody=Parent<0?FQuat::Identity:FPlayerGround::Component(Poses,Ref,Parent).GetRotation();
                    const FQuat Tilt=FQuat(FVector::RightVector,FMath::DegreesToRadians(-TurnLoad*Gain))*FQuat(FVector::ForwardVector,FMath::DegreesToRadians(-PitchLoad*Gain))*FQuat(FVector::UpVector,FMath::DegreesToRadians(TwistLoad*Twist));
                    Poses[Index].SetRotation((ToBody.Inverse()*Tilt*ToBody*Poses[Index].GetRotation()).GetNormalized());
                };
                Bank(TEXT("spine"),.68,.5);Bank(TEXT("chest"),.32,.5);Bank(TEXT("neck"),-.52,-1.);
            }
            // The first-person arms are about to come up, or have just gone: his own swing back out of sight behind him, and forward again.
            const double Own=ViewHands::Player().Own;
            if(P->RiggerView==0&&Own>0.&&Own<1.)
            {
                const auto& Ref=Legs->GetSkinnedAsset()->GetRefSkeleton();
                const FQuat Back(FVector::ForwardVector,FMath::DegreesToRadians(-75.*(1.-FMath::SmoothStep(0.,1.,Own))));
                for(const TCHAR* Name:{TEXT("upper_L"),TEXT("upper_R")})
                {
                    const int32 I=Ref.FindBoneIndex(FName(Name));
                    if(I<0)continue;
                    const FQuat ToBody=FPlayerGround::Component(Poses,Ref,Ref.GetParentIndex(I)).GetRotation();
                    Poses[I].SetRotation((ToBody.Inverse()*Back*ToBody*Poses[I].GetRotation()).GetNormalized());
                }
            }
            ThirdPerson::Hold(P,Legs.Get(),Dt,Heading,Leather.Live);
            Expression.Accents(Legs.Get(),Dt);
            Ground.Solve(P,Legs.Get(),Dt,Move,Run,Phase,Rebase,Stepping?&Settle:nullptr);
            if(Stepping&&(Settle.Foot[0].Fell||Settle.Foot[1].Fell)&&P->Sound&&!P->CityTread(Run>.5))P->Sound->Cue(TEXT("Step"));
            Joints.Solve(Legs.Get(),Dt);
            Drape.Solve(P,Legs.Get(),Dt,CurrentSpeed,Heading,Rebase);
            Leather.Animate(P,Legs.Get(),Dt,Rebase,Heading,CurrentSpeed,Run,LastGesture==4?GestureWeight:0.,LastGesture==3?GestureWeight:0.);
            ThirdPerson::Settle(P,Legs.Get());
        }
        // Last of all: it changes the bones' sizes, and the solvers above measure with the original ones.
        Build.Apply(Poses,Legs->GetSkinnedAsset()->GetRefSkeleton(),HumanWalk?Move*(1.-Run):0.);
        ThirdPerson::Refit(P,Legs.Get()); // the hands go back to the gun and the blade
        Legs->MarkRefreshTransformDirty();Legs->RefreshBoneTransforms();Legs->MarkRenderDynamicDataDirty();
        if(Tailored)Expression.Update(Portrait.Get(),Dt,LastGesture==4?GestureWeight:0.);
        if(Tailored&&Leather.Live)Leather.Apply(Foundation.Get(),Portrait.Get(),Layers[8].Get(),Layers[4].Get(),Layers[5].Get());
        if(Tailored&&Leather.Live)Locks.Pose(Legs.Get(),Rebase,Dt);
        Headgear.Follow(Legs.Get());
    }
    void Proof(ATidePawn* P,APlayerController* PC,int Action)
    {
        P->bClean=true;
        if(ClockProof){RecordClock(P,PC);return;}
        if(OakumProof){RecordLeather(P,PC);return;}
        if(FScreenshotRequest::IsScreenshotRequested())return;
        auto Key=[&](int Start,int End,FKey K)
        {
            if(BellFilm&&Livery&&Start>=136){Start+=90;End+=90;}
            if(BellFilm&&Iris&&Start>=132){Start+=120;End+=120;}
            if(Frame==Start||Frame==End)PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Frame==Start?IE_Pressed:IE_Released,Frame==Start?1.f:0.f));
        };
        if(BellFilm)
        {
            Key(-24,-22,EKeys::O);Key(6,8,EKeys::N);if(Iris)Key(126,128,EKeys::X);Key(132,134,EKeys::O);if(Livery)Key(135,137,EKeys::Z);
            Key(136,138,EKeys::F7);Key(208,210,EKeys::F3);
            Key(230,232,EKeys::F6);Key(234,236,EKeys::F6);
            Key(239,313,EKeys::W);Key(256,276,EKeys::Left);
            Key(269,306,EKeys::LeftShift);Key(317,319,EKeys::F6);
            Key(324,326,EKeys::F4);Key(336,338,EKeys::F4);
            if(Frame>=0&&Frame<(Livery?558:Iris?468:348))
            {
                if(Iris)
                {
                    if(Livery)UE_LOG(LogTemp,Display,TEXT("LIVERY motion %d %.4f %.4f %.4f %.4f %d"),Frame,CueAge,CueWeight,TurnLoad,PitchLoad,Outer->IsVisible()?1:0);
                    FString Values;
                    for(const TCHAR* Name:{TEXT("LidL"),TEXT("BrowL"),TEXT("LidR"),TEXT("BrowR"),TEXT("LookX"),TEXT("LookNX"),TEXT("LookDown"),TEXT("Jaw"),TEXT("Round"),TEXT("Wide"),TEXT("Press"),TEXT("Smile"),TEXT("Breath"),TEXT("LookXL"),TEXT("LookXR"),TEXT("LookNXL"),TEXT("LookNXR"),TEXT("LookUp"),TEXT("LookUpL"),TEXT("LookUpR"),TEXT("LookDownL"),TEXT("LookDownR"),TEXT("TongueTip"),TEXT("TongueBack"),TEXT("CheekL"),TEXT("CornerL"),TEXT("FrownL"),TEXT("NostrilL"),TEXT("KnitL"),TEXT("SneerL"),TEXT("CheekR"),TEXT("CornerR"),TEXT("FrownR"),TEXT("NostrilR"),TEXT("KnitR"),TEXT("SneerR"),TEXT("ChinRaise"),TEXT("LipBite")})
                        Values+=FString::Printf(TEXT(" %s=%.5f"),Name,Expression.Curves.FindRef(FName(Name)));
                    UE_LOG(LogTemp,Display,TEXT("IRIS curves %d%s"),Frame,*Values);
                }
                UE_LOG(LogTemp,Display,TEXT("BELL frame %d view %d fit %d action %d voice %.4f jaw %.4f blink %.4f gaze %.4f press %.4f round %.4f active %d move %.3f run %.3f elbow %.2f knee %.2f roll %.2f radial %.3f pad %.3f lift %.3f %.3f offset %.3f error %.4f %.4f drape %.3f %.3f contact %d residual %.5f"),
                    Frame,P->RiggerView,Dress,Action,Expression.Age,Expression.Jaw,Expression.Blink,Expression.Gaze,Expression.Press,Expression.Round,Portrait->ActiveMorphTargets.Num(),
                    Move,Run,Joints.ElbowDeg,Joints.KneeDeg,Joints.RollDeg,Joints.RadialPct,Joints.PadTravel,Ground.Offset[0],Ground.Offset[1],Ground.PelvisShift,Ground.Residual[0],Ground.Residual[1],Drape.Angle[0],Drape.Angle[1],Drape.Contacts,Drape.Penetration);
                if(Loom&&(Frame==1||Frame==60||Frame==265||Frame==540))ReportCloth();
                if(!DetailReview||Frame==1||Frame==12||Frame==29||Frame==35||Frame==60||Frame==75||Frame==146||Frame==173||Frame==265||Frame==280||Frame==302||Frame==427||Frame==499||Frame==540)
                    FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Bell%04d.png"),Frame),true,false);
            }
            else if(Frame>=(Livery?558:Iris?468:348)){UE_LOG(LogTemp,Display,TEXT("BELL complete"));FPlatformMisc::RequestExit(false);}
            ++Frame;return;
        }
        Key(1,34,EKeys::Down);Key(22,52,EKeys::W);Key(51,76,EKeys::Up);
        Key(76,78,EKeys::F7);Key(150,152,EKeys::H);Key(196,214,EKeys::Q);
        Key(205,222,EKeys::Left);Key(223,225,EKeys::F6);Key(229,276,EKeys::W);Key(254,271,EKeys::LeftShift);
        Key(282,284,EKeys::F6);const int EndFrame=Tailored?480:338;
        if(Tailored)
        {
            Key(302,304,EKeys::F4);Key(311,313,EKeys::F7);Key(387,389,EKeys::F3);
            Key(410,412,EKeys::F4);Key(439,441,EKeys::F4);Key(446,448,EKeys::F6);Key(454,456,EKeys::E);
            if(Frame>=0&&Frame<EndFrame&&Frame%6==0)UE_LOG(LogTemp,Display,TEXT("WEAVE sample %d fit %d gesture %d mix %.3f impulse %.4f"),Frame,Dress,LastGesture,GestureWeight,Drape.Response);
        }
        else{Key(307,309,EKeys::F6);Key(314,316,EKeys::E);}
        if(Frame>=0 && Frame<EndFrame)
        {
            Seen|=1u<<Action;
            if(Frame%6==0)UE_LOG(LogTemp,Display,TEXT("RIGGER frame %d action %d view %d move %.3f run %.3f phase %.3f"),Frame,Action,P->RiggerView,Move,Run,Phase);
            // Frame-time ledger for the groom cost comparison: game, render and GPU thread times in ms.
            if(Frame%6==0)UE_LOG(LogTemp,Display,TEXT("RIGGER cost %d view %d groom %d game %.2f render %.2f gpu %.2f"),Frame,P->RiggerView,Groom.IsValid()?1:0,
                FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRenderThreadTime),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
            if(!WristSamples||Frame==96||(Frame>=114&&Frame<=141)||Frame==170||Frame==210||Frame==460||Frame==464)
                FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots")/FString::Printf(TEXT("Rigger%04d.png"),Frame),true,false);
        }
        else if(Frame>=EndFrame)
        {
            UE_LOG(LogTemp,Display,TEXT("RIGGER complete %d mask %u"),Frame,Seen);
            FPlatformMisc::RequestExit(false);
        }
        ++Frame;
    }
};
