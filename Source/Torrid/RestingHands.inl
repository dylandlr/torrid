// Oakum's empty hands as they hang by themselves: a long straight thumb, and fingers that curl a little more towards the
// little finger. The clips hook the thumb and stretch the fingers. Each row: a bone, its turn at rest, its turn in this pose,
// both measured from the bone above it. The wrist keeps the clip's own movement.
struct FRestingHands
{
    struct FRow{const TCHAR* Name;double Rest[4],Hang[4];};
    TArray<int32> Bone;
    TArray<FQuat> Hang;
    static const FRow* Rows(int32& Count)
    {
        static const FRow Table[]={
        {TEXT("digit0_0_L"),{0.35593,0.16143,0.16143,0.90620},{-0.00536,0.22242,0.39658,0.89063}},
        {TEXT("digit0_0_R"),{0.35593,-0.16143,-0.16143,0.90620},{-0.00536,-0.22242,-0.39658,0.89063}},
        {TEXT("digit0_1_L"),{-0.07581,-0.11987,-0.07166,0.98729},{0.15262,-0.14673,-0.09902,0.97230}},
        {TEXT("digit0_1_R"),{-0.07581,0.11987,0.07166,0.98729},{0.15262,0.14673,0.09902,0.97230}},
        {TEXT("digit0_2_L"),{-0.05153,-0.06289,-0.03881,0.99593},{-0.09979,0.03546,-0.09628,0.98970}},
        {TEXT("digit0_2_R"),{-0.05153,0.06289,0.03881,0.99593},{-0.09979,-0.03546,0.09628,0.98970}},
        {TEXT("meta_index_L"),{0.11076,0.00185,0.00185,0.99384},{0.11079,0.01123,0.00320,0.99377}},
        {TEXT("meta_index_R"),{0.11076,-0.00185,-0.00185,0.99384},{0.11079,-0.01123,-0.00320,0.99377}},
        {TEXT("digit1_0_L"),{0.01900,-0.00207,-0.00159,0.99982},{-0.07227,-0.00258,0.22435,0.97182}},
        {TEXT("digit1_0_R"),{0.01900,0.00207,0.00159,0.99982},{-0.07227,0.00258,-0.22435,0.97182}},
        {TEXT("digit1_1_L"),{0.00000,-0.00000,-0.00000,1.00000},{-0.00218,0.00845,0.25037,0.96811}},
        {TEXT("digit1_1_R"),{0.00000,0.00000,0.00000,1.00000},{-0.00218,-0.00845,-0.25037,0.96811}},
        {TEXT("digit1_2_L"),{-0.00000,0.00000,-0.00000,1.00000},{-0.00000,0.00000,0.09585,0.99540}},
        {TEXT("digit1_2_R"),{-0.00000,-0.00000,0.00000,1.00000},{-0.00000,-0.00000,-0.09585,0.99540}},
        {TEXT("meta_middle_L"),{0.03588,0.00165,0.00165,0.99935},{0.03589,0.00491,0.00717,0.99932}},
        {TEXT("meta_middle_R"),{0.03588,-0.00165,-0.00165,0.99935},{0.03589,-0.00491,-0.00717,0.99932}},
        {TEXT("digit2_0_L"),{0.00204,-0.00171,-0.00159,1.00000},{-0.02307,0.02298,0.25343,0.96680}},
        {TEXT("digit2_0_R"),{0.00204,0.00171,0.00159,1.00000},{-0.02307,-0.02298,-0.25343,0.96680}},
        {TEXT("digit2_1_L"),{0.00000,-0.00000,-0.00000,1.00000},{0.00000,-0.00000,0.30902,0.95106}},
        {TEXT("digit2_1_R"),{0.00000,0.00000,0.00000,1.00000},{0.00000,0.00000,-0.30902,0.95106}},
        {TEXT("digit2_2_L"),{-0.00000,0.00000,-0.00000,1.00000},{-0.00000,-0.00000,0.10453,0.99452}},
        {TEXT("digit2_2_R"),{-0.00000,-0.00000,0.00000,1.00000},{-0.00000,0.00000,-0.10453,0.99452}},
        {TEXT("meta_ring_L"),{-0.03923,0.00162,0.00162,0.99923},{-0.03937,-0.00804,0.01379,0.99910}},
        {TEXT("meta_ring_R"),{-0.03923,-0.00162,-0.00162,0.99923},{-0.03937,0.00804,-0.01379,0.99910}},
        {TEXT("digit3_0_L"),{-0.01752,-0.00153,-0.00171,0.99984},{0.04075,0.02280,0.28143,0.95845}},
        {TEXT("digit3_0_R"),{-0.01752,0.00153,0.00171,0.99984},{0.04075,-0.02280,-0.28143,0.95845}},
        {TEXT("digit3_1_L"),{-0.00000,0.00000,-0.00000,1.00000},{0.00000,-0.00000,0.33381,0.94264}},
        {TEXT("digit3_1_R"),{-0.00000,-0.00000,0.00000,1.00000},{0.00000,0.00000,-0.33381,0.94264}},
        {TEXT("digit3_2_L"),{-0.00000,0.00000,-0.00000,1.00000},{-0.00000,-0.00000,0.11320,0.99357}},
        {TEXT("digit3_2_R"),{-0.00000,-0.00000,0.00000,1.00000},{-0.00000,0.00000,-0.11320,0.99357}},
        {TEXT("meta_pinky_L"),{-0.12096,0.00169,0.00169,0.99265},{-0.12148,-0.02246,0.02289,0.99208}},
        {TEXT("meta_pinky_R"),{-0.12096,-0.00169,-0.00169,0.99265},{-0.12148,0.02246,-0.02289,0.99208}},
        {TEXT("digit4_0_L"),{-0.02630,-0.00142,-0.00192,0.99965},{0.08148,0.04402,0.29559,0.95082}},
        {TEXT("digit4_0_R"),{-0.02630,0.00142,0.00192,0.99965},{0.08148,-0.04402,-0.29559,0.95082}},
        {TEXT("digit4_1_L"),{0.00000,0.00000,-0.00000,1.00000},{0.00284,-0.00825,0.32556,0.94548}},
        {TEXT("digit4_1_R"),{0.00000,-0.00000,0.00000,1.00000},{0.00284,0.00825,-0.32556,0.94548}},
        {TEXT("digit4_2_L"),{-0.00000,0.00000,-0.00000,1.00000},{0.00091,-0.00868,0.10452,0.99448}},
        {TEXT("digit4_2_R"),{-0.00000,-0.00000,0.00000,1.00000},{0.00091,0.00868,-0.10452,0.99448}},
        };
        Count=int32(sizeof(Table)/sizeof(Table[0]));
        return Table;
    }
    static double Same(const FQuat& A,const FQuat& B){const double D=A.X*B.X+A.Y*B.Y+A.Z*B.Z+A.W*B.W;return D<0.?-D:D;}
    // False when a bone is missing or stands otherwise at rest than the one the pose was made on: then no hand is touched.
    bool Bind(const FReferenceSkeleton& Ref)
    {
        Bone.Reset();Hang.Reset();
        int32 Count=0;const FRow* Table=Rows(Count);
        for(int32 K=0;K<Count;++K)
        {
            const FRow& R=Table[K];
            const int32 I=Ref.FindBoneIndex(FName(R.Name));
            if(I<0||Same(Ref.GetRefBonePose()[I].GetRotation().GetNormalized(),FQuat(R.Rest[0],R.Rest[1],R.Rest[2],R.Rest[3]))<.9999)
            {
                Bone.Reset();Hang.Reset();return false; // more than 1.6 degrees off
            }
            Bone.Add(I);Hang.Add(FQuat(R.Hang[0],R.Hang[1],R.Hang[2],R.Hang[3]).GetNormalized());
        }
        return true;
    }
    // Share 0 keeps the clip, 1 is this pose.
    void Apply(TArray<FTransform>& Pose,double Share) const
    {
        if(Share<=0.)return;
        for(int32 K=0;K<Bone.Num();++K)
            Pose[Bone[K]].SetRotation(FQuat::Slerp(Pose[Bone[K]].GetRotation(),Hang[K],Share).GetNormalized());
    }
};
