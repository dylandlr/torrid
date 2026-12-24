// The first-person sleeve as cloth, over a whole arm. SK_CuffsArm carries the arm's 51 bones and 552 more for the cloth.
// Those are not on the hands' own skeleton, so an unseen copy of the sleeve leads the visible one: Follow copies the arm's
// finished pose to it by bone name and SleeveCloth.h places the rest. Needs SleeveCloth.h and WristTwist.inl before it.
struct FSleeveBones
{
    struct FPlace{int32 Arm=INDEX_NONE,Side=INDEX_NONE,Point=INDEX_NONE;FQuat Rest=FQuat(0.,0.,0.,1.);};
    TArray<FPlace> Places;             // every bone of the sleeve, in its own order
    TArray<int32> Parents;
    TArray<FTransform> World;
    int32 Limb[2][SleeveCloth::Bones]={};
    SleeveCloth::FSleeve Side[2];      // left, right
    int32 Lead=0;                      // bones the leading pose has
    bool Ready=false;

    static SleeveCloth::V To(const FVector& A){return {A.X,A.Y,A.Z};}
    static SleeveCloth::Q To(const FQuat& A){return {A.X,A.Y,A.Z,A.W};}
    static SleeveCloth::FArm Take(const TArray<FTransform>& All,const int32* Bone)
    {
        SleeveCloth::FArm A;
        for(int32 I=0;I<SleeveCloth::Bones;++I)A.B[I]={To(All[Bone[I]].GetTranslation()),To(All[Bone[I]].GetRotation())};
        return A;
    }
    // Hands leads. Every bone of its skeleton must be on the sleeve, or the sleeve could not follow it.
    bool Bind(const FReferenceSkeleton& Hands,const FReferenceSkeleton& Sleeve)
    {
        Ready=false;Lead=Hands.GetNum();
        const int32 Count=Sleeve.GetNum();
        const auto& Rest=Sleeve.GetRefBonePose();
        Places.SetNum(Count);Parents.SetNum(Count);World.SetNum(Count);
        int32 Shared=0;
        for(int32 I=0;I<Count;++I)
        {
            Parents[I]=Sleeve.GetParentIndex(I);
            World[I]=Parents[I]<0?Rest[I]:Rest[I]*World[Parents[I]];
            Places[I]=FPlace();Places[I].Rest=World[I].GetRotation();
            Places[I].Arm=Hands.FindBoneIndex(Sleeve.GetBoneName(I));
            if(Places[I].Arm!=INDEX_NONE)++Shared;
        }
        if(Shared!=Lead)return false;
        const TCHAR* Names[2][SleeveCloth::Bones]={
            {TEXT("upperarm_L"),TEXT("lowerarm_L"),TEXT("twist_01_L"),TEXT("twist_02_L"),TEXT("hand_L")},
            {TEXT("upperarm_R"),TEXT("lowerarm_R"),TEXT("twist_01_R"),TEXT("twist_02_R"),TEXT("hand_R")}};
        for(int32 S=0;S<2;++S)for(int32 I=0;I<SleeveCloth::Bones;++I)
        {
            Limb[S][I]=Sleeve.FindBoneIndex(FName(Names[S][I]));
            if(Limb[S][I]<0)return false;
        }
        const FVector Across=World[Limb[1][SleeveCloth::Hand]].GetTranslation()-World[Limb[0][SleeveCloth::Hand]].GetTranslation();
        for(int32 S=0;S<2;++S)
        {
            if(!Side[S].Bind(Take(World,Limb[S]),To(S?Across:Across*-1.)))return false;
            for(int32 Ring=0;Ring<SleeveCloth::Rings;++Ring)for(int32 A=0;A<SleeveCloth::Around;++A)
            {
                if(SleeveCloth::Firm(Ring))continue;
                const int32 Point=SleeveCloth::FSleeve::Id(Ring,A);
                const int32 Bone=Sleeve.FindBoneIndex(FName(*FString::Printf(TEXT("cloth_%02d_%02d_%s"),Ring,A,S?TEXT("R"):TEXT("L"))));
                if(Bone<0)return false;
                // The mesh must have been cut to this very shape.
                if(!(SleeveCloth::Size(To(World[Bone].GetTranslation())-Side[S].Home[Point])<.05))return false;
                Places[Bone].Side=S;Places[Bone].Point=Point;
            }
        }
        // Everything is either led or cloth.
        for(int32 I=0;I<Count;++I)if(Places[I].Arm==INDEX_NONE&&Places[I].Side==INDEX_NONE)return false;
        return Ready=true;
    }
    void Forget(){for(auto& S:Side)S.Woken=false;}
    // Led is the hands' finished local pose. Out becomes the sleeve's, local too. View is the component in the world, now and a frame ago.
    void Follow(const TArray<FTransform>& Led,TArray<FTransform>& Out,const FTransform& View,const FTransform& Before,double Dt)
    {
        if(!Ready||Led.Num()!=Lead||Out.Num()!=Places.Num())return;
        for(int32 I=0;I<Places.Num();++I)if(Places[I].Arm!=INDEX_NONE)
        {
            Out[I]=Led[Places[I].Arm];
            World[I]=Parents[I]<0?Out[I]:Out[I]*World[Parents[I]];
        }
        const SleeveCloth::V Down=To(View.GetRotation().Inverse().RotateVector(FVector(0.,0.,-1.)));
        // Where a point that kept still in the world went, as the component sees it.
        const FTransform Moved=Before*View.Inverse();
        for(int32 S=0;S<2;++S)Side[S].Step(Take(World,Limb[S]),Down,Dt,To(Moved.GetRotation()),To(Moved.GetTranslation()));
        for(int32 I=0;I<Places.Num();++I)if(Places[I].Side!=INDEX_NONE)
        {
            const auto& C=Side[Places[I].Side];
            const auto& P=C.Shown[Places[I].Point];const auto& T=C.Turn[Places[I].Point];
            World[I]=FTransform((FQuat(T.X,T.Y,T.Z,T.W)*Places[I].Rest).GetNormalized(),FVector(P.X,P.Y,P.Z));
            Out[I]=World[I]*World[Parents[I]].Inverse();
        }
    }
};
