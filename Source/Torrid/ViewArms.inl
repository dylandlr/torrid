// Puts the framing of ViewHands.h on the two first-person arms.
// Play gives each arm its own clip, Place closes the fingers and puts the hand where the picture wants it, and Hang attaches
// the arm between that hand and the player's own shoulder. All start from the clips every frame, so nothing builds up.
// FWristTwist::Solve still runs last. Hang leaves its wrist limit nothing to do.
struct FViewArms
{
    struct FArmBones{int32 Shoulder=INDEX_NONE,Elbow=INDEX_NONE,Wrist=INDEX_NONE,Shown=-1;double Mixed=1.,Takes=ViewHands::Cross;FQuat Palm=FQuat::Identity;FTransform Hand,Fore;bool Read=false;}; // Palm is the hand in the bind pose as the eye sees it. Hand and Fore are the clip's own, before any crossing over
    TArray<int32> Parents; // each bone's parent
    struct FJoint{int32 Arm=0;double Flex=0.,Turn=0.,Lean=0.;FQuat Basis=FQuat::Identity;FVector Hinge=FVector::ZeroVector;int32 Digit=INDEX_NONE,Knuckle=0;FQuat Fist=FQuat::Identity,Snug=FQuat::Identity,Hilt=FQuat::Identity;ViewHands::FJointPose Lay;}; // Arm: 0 left and the shared root, 1 right
    FArmBones Side[2];
    TArray<FJoint> Joints;
    TArray<FTransform> Before,Clean;
    FQuat Face=FQuat::Identity;
    FVector Across=FVector::RightVector,Ahead=FVector::ForwardVector;
    double Lifted=0.;   // cm a fingertip rises when the finger closes in the bind pose, palm up. It must be positive

    static FQuat Close(const FVector& Hinge,double Flex,double Turn,const FVector& Ahead,double Lean)
    {
        return FQuat(FVector::UpVector,FMath::DegreesToRadians(Turn))*FQuat(Ahead,FMath::DegreesToRadians(Lean))*FQuat(Hinge,-FMath::DegreesToRadians(Flex));
    }
    static FQuat Close(const FVector& Hinge,double Flex,double Turn)
    {
        return FQuat(FVector::UpVector,FMath::DegreesToRadians(Turn))*FQuat(Hinge,-FMath::DegreesToRadians(Flex));
    }
    // Facing turns the mesh so that the arms point ahead of the eye.
    bool Bind(const FReferenceSkeleton& Ref,const FQuat& Facing)
    {
        const auto& Rest=Ref.GetRefBonePose();
        Face=Facing;Across=Facing.Inverse().RotateVector(FVector::RightVector);
        TArray<FTransform> World;
        World.SetNum(Ref.GetNum());Joints.SetNum(Ref.GetNum());Parents.SetNum(Ref.GetNum());
        const TCHAR* Digits[]={TEXT("thumb_0"),TEXT("index_0"),TEXT("middle_0"),TEXT("ring_0"),TEXT("pinky_0")};
        for(int32 I=0;I<Ref.GetNum();++I)
        {
            const int32 Parent=Parents[I]=Ref.GetParentIndex(I);
            World[I]=Parent==INDEX_NONE?Rest[I]:Rest[I]*World[Parent];
            auto& Joint=Joints[I];
            Joint=FJoint();
            const FString Label=Ref.GetBoneName(I).ToString();
            const bool Right=Label.EndsWith(TEXT("_R")),Left=Label.EndsWith(TEXT("_L"));
            Joint.Arm=Right?1:!Left&&Parent!=INDEX_NONE?Joints[Parent].Arm:0;
            if(!Right&&!Left)continue;
            auto& Bones=Side[Joint.Arm];
            if(Label.StartsWith(TEXT("clavicle_")))Bones.Shoulder=I;
            if(Label.StartsWith(TEXT("lowerarm_")))Bones.Elbow=I;
            if(Label.StartsWith(TEXT("hand_")))Bones.Wrist=I;
            for(int32 Digit=0;Digit<5;++Digit)for(int32 Knuckle=0;Knuckle<3;++Knuckle)
            {
                if(!Label.StartsWith(FString(Digits[Digit])+FString::FromInt(Knuckle+1)))continue;
                const ViewHands::FBend Part=ViewHands::Bend(Digit,Knuckle);
                Joint.Flex=Part.Flex;Joint.Turn=Right?-Part.Turn:Part.Turn;Joint.Lean=Right?-Part.Lean:Part.Lean;
                Joint.Basis=World[I].GetRotation();Joint.Hinge=Across;Joint.Digit=Digit;Joint.Knuckle=Knuckle;
                // The fingers fan out, up to 17 degrees. Each bends about its own width: about the palm's, the index would cone out of the fist.
                if(Digit>0&&Knuckle>0)
                {
                    const FVector Length=(World[I].GetLocation()-World[Parent].GetLocation()).GetSafeNormal();
                    Joint.Hinge=Joints[Parent].Hinge=(Across-Length*FVector::DotProduct(Across,Length)).GetSafeNormal();
                }
            }
        }
        // After the loop, because a knuckle takes its hinge from the joint beyond it.
        Ahead=Facing.Inverse().RotateVector(FVector::ForwardVector);
        for(int32 I=0;I<Ref.GetNum();++I)
        {
            auto& Joint=Joints[I];
            if(Joint.Digit==INDEX_NONE)continue;
            const double M=Joint.Arm==1?-1.:1.;
            for(int32 Kind=0;Kind<3;++Kind)
            {
                const ViewHands::FJointPose Part=Kind==2?ViewHands::Hilt(Joint.Digit,Joint.Knuckle):ViewHands::Fist(Joint.Digit,Joint.Knuckle,Kind==1);
                const FQuat Shut=Close(Joint.Hinge,Part.Flex,M*Part.Turn,Ahead,M*Part.Lean);
                (Kind==2?Joint.Hilt:Kind==1?Joint.Snug:Joint.Fist)=(Rest[I].GetRotation()*Joint.Basis.Inverse()*Shut*Joint.Basis).GetNormalized();
            }
            if(Joint.Digit==0){Joint.Lay=ViewHands::Lay(Joint.Knuckle);Joint.Lay.Turn*=M;Joint.Lay.Lean*=M;}
            if(Joint.Digit==4)Joint.Lay.Flex=ViewHands::Crook(Joint.Knuckle);
        }
        const int32 Knuckle=Ref.FindBoneIndex(TEXT("middle_01_L")),Tip=Ref.FindBoneIndex(TEXT("middle_03_L"));
        if(Knuckle==INDEX_NONE||Tip==INDEX_NONE)return false;
        const FVector Along=World[Tip].GetLocation()-World[Knuckle].GetLocation();
        Lifted=Close(Across,30.,0.).RotateVector(Along).Z-Along.Z;
        for(auto& Bones:Side)
        {
            if(Bones.Shoulder==INDEX_NONE||Bones.Elbow==INDEX_NONE||Bones.Wrist==INDEX_NONE)return false;
            Bones.Palm=(Facing*World[Bones.Wrist].GetRotation()).GetNormalized();
        }
        return true;
    }
    // Read(Clip,Bone) samples a clip at its own time.
    template<class TRead> void Play(TArray<FTransform>& Out,int32 Action,int32 Walk,double Dt,bool Snap,TRead Read)
    {
        if(Clean.Num()!=Out.Num()){Clean=Out;Before=Out;}
        for(int32 S=0;S<2;++S)
        {
            auto& Bones=Side[S];
            const int32 Clip=ViewHands::Owns(Action,S==1)?Action:Walk;
            if(Clip!=Bones.Shown)
            {
                Bones.Takes=Clip==ViewHands::Seed||Bones.Shown==ViewHands::Seed?2.*ViewHands::Cross:ViewHands::Cross; // the seed's glide takes longer, and so may its fingers
                Bones.Mixed=Bones.Shown<0?1.:0.;Bones.Shown=Clip;
                for(int32 I=0;I<Out.Num();++I)if(Joints[I].Arm==S)Before[I]=Clean[I];
            }
            Bones.Mixed=Snap?1.:FMath::Min(1.,Bones.Mixed+Dt/Bones.Takes);
            const float K=float(ViewHands::Ease(Bones.Mixed,0.,1.));
            for(int32 I=0;I<Out.Num();++I)
            {
                if(Joints[I].Arm!=S)continue;
                const FTransform M=Read(Clip,I);
                if(K>=1.f)Clean[I]=M;else Clean[I].Blend(Before[I],M,K);
            }
            const auto Own=[&](int32 I){FTransform M=Read(Clip,I);while((I=Parents[I])!=INDEX_NONE)M=M*Read(Clip,I);return M;};
            Bones.Hand=Own(Bones.Wrist);Bones.Fore=Own(Bones.Elbow);Bones.Read=true;
        }
        Out=Clean;
    }
    static FTransform Whole(const TArray<FTransform>& Local,const FReferenceSkeleton& Ref,int32 I)
    {
        FTransform M=Local[I];
        while((I=Ref.GetParentIndex(I))!=INDEX_NONE)M=M*Local[I];
        return M;
    }
    // The turn that takes one pair of directions to another. Each pair is a bone's own direction and one across it.
    static FQuat Frame(const FVector& Bone,const FVector& Side,const FVector& ToBone,const FVector& ToSide)
    {
        const FQuat First=FQuat::FindBetweenNormals(Bone,ToBone);
        const FVector Was=First.RotateVector(Side);
        return (FQuat(ToBone,FMath::Atan2(FVector::DotProduct(FVector::CrossProduct(Was,ToSide),ToBone),FVector::DotProduct(Was,ToSide)))*First).GetNormalized();
    }
    // Hangs both arms from the torso, after Place: the hands stay where they were put, the shoulders are the joints of ViewTorso.h
    // and the elbows follow. A hand turns only where its wrist could not follow. Mount takes the arms' own view space to the eye's.
    // Returns the left hand's turn in the arms' view space, for the props it holds.
    FTransform Hang(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,const FTransform& Mount) const
    {
        FTransform LeftTurn=FTransform::Identity;
        if(Pose.Num()!=Joints.Num())return LeftTurn;
        const FTransform Eye=FTransform(Face)*Mount;
        const auto To=[](const FVector& V){return ViewTorso::FAt{V.X,V.Y,V.Z};};
        const auto From=[](const ViewTorso::FAt& V){return FVector(V.X,V.Y,V.Z);};
        for(int32 S=0;S<2;++S)
        {
            const auto& Bones=Side[S];
            const int32 Top=Bones.Elbow==INDEX_NONE?INDEX_NONE:Ref.GetParentIndex(Bones.Elbow);
            if(Bones.Wrist==INDEX_NONE||Top==INDEX_NONE||Ref.GetParentIndex(Top)!=Bones.Shoulder||Ref.GetParentIndex(Bones.Wrist)!=Bones.Elbow)continue;
            // The bind pose as the eye would see it: arms ahead, palms up.
            const auto Bound=[&](int32 I){return Whole(Ref.GetRefBonePose(),Ref,I)*FTransform(Face);};
            const FTransform Collar=Bound(Bones.Shoulder),Arm=Bound(Top),Fore=Bound(Bones.Elbow),Palm=Bound(Bones.Wrist);
            const FTransform Hand=Whole(Pose,Ref,Bones.Wrist)*Eye;
            const FQuat Held=(Hand.GetRotation()*Palm.GetRotation().Inverse()).GetNormalized();
            const FVector Straight=(Palm.GetLocation()-Fore.GetLocation()).GetSafeNormal();
            const FVector Out=(FVector::UpVector-Straight*Straight.Z).GetSafeNormal(),Width=FVector::CrossProduct(Out,Straight);
            const auto Wrist=To(Hand.GetLocation());
            const auto A=ViewTorso::Solve(S==1,ViewTorso::Carried(S==1,Wrist),Wrist,To(Held.RotateVector(Straight)),To(Held.RotateVector(Out)));
            const FVector Shoulder=From(A.Shoulder),Elbow=From(A.Elbow),Joint=From(A.Wrist),Hinge=From(A.Hinge);
            const FVector Upper=(Elbow-Shoulder).GetSafeNormal(),Lower=(Joint-Elbow).GetSafeNormal();
            // The forearm bone takes part of the hand's roll, so that the wrist's own twist bones never have to take more than they can.
            const double Rolled=FMath::DegreesToRadians(A.Rolled());
            const FVector Up=FVector::CrossProduct(Lower,Hinge)*FMath::Cos(Rolled)-Hinge*((S==1?1.:-1.)*FMath::Sin(Rolled));
            const FQuat Turns[3]={Frame((Fore.GetLocation()-Arm.GetLocation()).GetSafeNormal(),Width,Upper,Hinge),
                Frame(Straight,Out,Lower,Up),Frame(Straight,Out,From(A.Along),From(A.Palm))};
            const FTransform Next[4]={FTransform(Collar.GetRotation(),Shoulder+Collar.GetLocation()-Arm.GetLocation()),FTransform((Turns[0]*Arm.GetRotation()).GetNormalized(),Shoulder),
                FTransform((Turns[1]*Fore.GetRotation()).GetNormalized(),Elbow),FTransform((Turns[2]*Palm.GetRotation()).GetNormalized(),Joint)};
            const int32 Chain[4]={Bones.Shoulder,Top,Bones.Elbow,Bones.Wrist};
            const int32 Parent=Ref.GetParentIndex(Bones.Shoulder);
            FTransform Above=(Parent==INDEX_NONE?FTransform::Identity:Whole(Pose,Ref,Parent))*Eye;
            for(int32 K=0;K<4;++K){Pose[Chain[K]]=Next[K]*Above.Inverse();Above=Next[K];}
            if(S==0)LeftTurn=Mount*Hand.Inverse()*Next[3]*Mount.Inverse();
        }
        return LeftTurn;
    }
    // Where the seed lies: in the left palm, then between the right hand's fingers. Hands are the two hand bones, left first, and the
    // answer is in their space. Flat is the way its flat side faces.
    void Carry(const FTransform (&Hands)[2],double Taken,FVector& Centre,FVector& Flat) const
    {
        const auto Vec=[](const double(&V)[3]){return FVector(V[0],V[1],V[2]);};
        const auto Point=[&](int32 S,const FVector& V){return Hands[S].GetRotation().RotateVector(Side[S].Palm.UnrotateVector(V));};
        Centre=FMath::Lerp(Hands[0].GetLocation()+Point(0,Vec(ViewHands::FSeed::InLeft)),Hands[1].GetLocation()+Point(1,Vec(ViewHands::FSeed::InRight)),Taken);
        Flat=FMath::Lerp(Point(0,Vec(ViewHands::FSeed::FlatLeft)),Point(1,Vec(ViewHands::FSeed::FlatRight)),Taken).GetSafeNormal();
    }
    // Mount is as in Hang. Returns the move of the left hand's clip in the arms' view space, which its props share.
    FTransform Place(TArray<FTransform>& Pose,const FReferenceSkeleton& Ref,ViewHands::FView& View,const FTransform& Mount=FTransform::Identity) const
    {
        FTransform LeftMove=FTransform::Identity;
        if(Pose.Num()!=Joints.Num())return LeftMove;
        for(int32 I=0;I<Pose.Num();++I)
        {
            const auto& Joint=Joints[I];
            if(Joint.Digit==INDEX_NONE)continue;
            const double Curl=View.Hold[Joint.Arm].Now.Curl,Shut=View.Shut(Joint.Arm,Joint.Digit,Joint.Knuckle);
            Pose[I].SetRotation((Pose[I].GetRotation()*Joint.Basis.Inverse()*Close(Joint.Hinge,Joint.Flex*Curl,Joint.Turn*Curl,Ahead,Joint.Lean*Curl)*Joint.Basis).GetNormalized());
            const double Aside=Joint.Digit==0?ViewHands::Aside(View.Hold[Joint.Arm].Now):Joint.Digit==4?View.Hold[Joint.Arm].Now.Lay:0.;
            if(Aside>0.)Pose[I].SetRotation((Pose[I].GetRotation()*Joint.Basis.Inverse()*Close(Joint.Hinge,Joint.Lay.Flex*Aside,Joint.Lay.Turn*Aside,Ahead,Joint.Lay.Lean*Aside)*Joint.Basis).GetNormalized());
            if(Shut>0.)Pose[I].SetRotation(FQuat::Slerp(Pose[I].GetRotation(),FQuat::Slerp(FQuat::Slerp(Joint.Fist,Joint.Snug,View.Hold[Joint.Arm].Now.Snug),Joint.Hilt,View.Hold[Joint.Arm].Now.Hilt),Shut));
            // The idle's own bend comes after the fist, so that a closed hand can loosen.
            const auto& Now=View.Hold[Joint.Arm].Now;
            const double Bent=View.Bent(Joint.Arm,Joint.Digit,Joint.Knuckle),Fan=Joint.Knuckle==0?(Joint.Arm==1?-1.:1.)*Now.Spread*ViewHands::Fan(Joint.Digit):0.;
            if(Bent!=0.||Fan!=0.)
                Pose[I].SetRotation((Pose[I].GetRotation()*Joint.Basis.Inverse()*Close(Joint.Hinge,Joint.Flex*Bent,Joint.Turn*Bent+Fan,Ahead,Joint.Lean*Bent)*Joint.Basis).GetNormalized());
            // The seed has whole poses of its own, so nothing of the clip or the fist is left under them.
            if(const double Taking=ViewHands::Ease(View.Taking[Joint.Arm],0.,1.);Taking>0.)
            {
                const ViewHands::FJointPose Part=View.Take(Joint.Arm,Joint.Digit,Joint.Knuckle);
                const double M=Joint.Arm==1?-1.:1.;
                const FQuat Entire=(Ref.GetRefBonePose()[I].GetRotation()*Joint.Basis.Inverse()*Close(Joint.Hinge,Part.Flex,M*Part.Turn,Ahead,M*Part.Lean)*Joint.Basis).GetNormalized();
                Pose[I].SetRotation(FQuat::Slerp(Pose[I].GetRotation(),Entire,Taking));
            }
        }
        const FTransform Eye(Face);
        const FVector Root(ViewHands::Root[0],ViewHands::Root[1],ViewHands::Root[2]);
        for(int32 S=0;S<2;++S)
        {
            const auto& Bones=Side[S];
            if(Bones.Shoulder==INDEX_NONE||Bones.Elbow==INDEX_NONE||Bones.Wrist==INDEX_NONE)continue;
            const ViewHands::FArm Hold=View.Held(S),Sway=View.Sway(S==1);
            const auto& Way=View.Hold[S];
            // Where a glide carries the hand over, the clips must not cross under it as well.
            const FTransform Shown=Whole(Pose,Ref,Bones.Wrist)*Eye,Clip=Bones.Read?Bones.Hand*Eye:Shown,From=Way.Direct?Clip:Shown;
            FTransform Goal;
            if(Way.Flow)Goal=FTransform(FQuat(Way.At.Q.X,Way.At.Q.Y,Way.At.Q.Z,Way.At.Q.W)*Bones.Palm,FVector(Way.At.P[0],Way.At.P[1],Way.At.P[2]));
            else
            {
                const FVector Wrist=From.GetLocation(),Elbow=((Way.Direct&&Bones.Read?Bones.Fore:Whole(Pose,Ref,Bones.Elbow))*Eye).GetLocation();
                // A rotator's roll about X has the opposite sign to a quaternion's. Hold.Roll is a rotator's.
                const FQuat Held=FRotator(Hold.Pitch,Hold.Yaw,0.).Quaternion()*FQuat((Wrist-Elbow).GetSafeNormal(),-FMath::DegreesToRadians(Hold.Roll));
                Goal=FTransform(Held*From.GetRotation(),Wrist+FVector(Hold.X,Hold.Y,Hold.Z))*Mount;
            }
            const FQuat Turn=(Goal.GetRotation()*Bones.Palm.Inverse()).GetNormalized();
            const FVector Spot=Goal.GetLocation();
            const ViewHands::FPlace To=View.Land(S,{{Spot.X,Spot.Y,Spot.Z},{Turn.W,Turn.X,Turn.Y,Turn.Z}});
            const FTransform Last=FTransform((FQuat(To.Q.X,To.Q.Y,To.Q.Z,To.Q.W)*Bones.Palm).GetNormalized(),FVector(To.P[0],To.P[1],To.P[2]))*Mount.Inverse()
                *FTransform(-Root)*FTransform(FRotator(Sway.Pitch,Sway.Yaw,Sway.Roll).Quaternion(),Root+FVector(Sway.X,Sway.Y,Sway.Z));
            const FTransform Move=Shown.Inverse()*Last;
            if(S==0)LeftMove=Clip.Inverse()*Last;
            const int32 Parent=Ref.GetParentIndex(Bones.Shoulder);
            const FTransform Above=Parent==INDEX_NONE?FTransform::Identity:Whole(Pose,Ref,Parent);
            Pose[Bones.Shoulder]=Pose[Bones.Shoulder]*Above*Eye*Move*Eye.Inverse()*Above.Inverse();
        }
        return LeftMove;
    }
};
