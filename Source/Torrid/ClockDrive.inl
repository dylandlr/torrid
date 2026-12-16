// Dimensions are in the source sculpt's centimetres. The complete mechanism
// inherits the same 1:50 reduction as the shell, including pins and stroke.
struct FClockDrive
{
    UProceduralMeshComponent* Piece[7]={};
    double Theta=0.,Speed=0.,Spring=1.,Slide=20.,Swing=0.;
    void Build(ATidePawn* Pawn,UStaticMeshComponent* Body);
    void Clear(){for(auto*& C:Piece)if(C){C->DestroyComponent();C=nullptr;}}
    void Advance(double Seconds,double Lift,int Index)
    {
        // Semi-implicit rotary spring motor. Viscous governor, periodic
        // crank load and wind-up at the station. Resolve even low frame rates.
        const int Steps=FMath::Max(1,FMath::CeilToInt(Seconds*480.));
        const double H=Seconds/Steps;
        for(int I=0;I<Steps;I++)
        {
            const double Drive=(.51+.031*Index+Lift*(10.1+Index*.33))*UE_TWO_PI;
            const double Torque=Drive*(.71+.29*Spring)-Speed*(1.+.06*FMath::Cos(2.*Theta));
            Speed+=H*Torque*19.;
            Spring=FMath::Clamp(Spring+H*(.28*(1.-Lift)-Speed*.00119),.12,1.);
            Theta=FMath::Fmod(Theta+H*Speed,2.*UE_TWO_PI);
        }
        const double Y=5.*FMath::Cos(Theta),D=5.*FMath::Sin(Theta);
        Slide=D+FMath::Sqrt(400.-Y*Y);
        Swing=(.12+.55*(Slide-20.)/5.)*(.096+.904*Lift);
        if(!Piece[0])return;
        auto Put=[&](int I,Z P,double T){Piece[I]->SetRelativeTransform(FTransform(FQuat(Z::ForwardVector,T),P));};
        Put(0,{-15,-8,90},Theta);
        Put(1,{-15,12,90},UE_PI/16.-1.5*Theta);
        Put(2,{-18,-8+Y,90+D},FMath::Asin(Y/20.));
        Put(3,{-18,-8,90+Slide},0.);
        Put(4,{0,0,0},0.);
        for(int S:{-1,1})
        {
            const Z A(-16.6,S*14.6,97.+Slide);
            const Z B=Z(2.,S*43.,94.)+FQuat(Z::UpVector,S*Swing).RotateVector(Z(-9.,-S*3.,0.));
            Piece[S<0?5:6]->SetRelativeTransform(FTransform(FQuat::FindBetweenNormals(Z::UpVector,(B-A).GetSafeNormal()),A,Z(1.,1.,(B-A).Size()*.01)));
        }
    }
};
