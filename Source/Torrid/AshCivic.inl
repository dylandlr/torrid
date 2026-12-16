// Included in VeyMetro after AshMarket.inl, inside WITH_EDITOR.
// Each commission has a single park parcel. Distances are local metres.
// The park axis matches BoroughParks. The diagonals bypass all four paths.
struct FAshCivicSite
{
    int I,J,Quadrant;
    const TCHAR* File;
    double Radius,Width,Depth,Plinth;
    double Range,Offset,Aim;
    float Fov;

    V Facing() const
    {
        const int Dial=Key(Key(I,J,1103),79,324);
        const double R=UE_TWO_PI*(((Dial/7)%131)/131.+.125+Quadrant*.25);
        return V(FMath::Cos(R),FMath::Sin(R));
    }
    V Origin() const { return Survey(I,J)+Facing()*Radius; }
};

static constexpr FAshCivicSite AshSites[]={
    // Tram 02 Old Chimes. Southwest market park, across from the buried tracks.
    {-12,3,2,TEXT("Commissions/S08.study"),9.37,2.48,2.42,.994, 5.67,-1.13,1.57,58.f},
    // Tram 09 Glass Hill. The tide clock is behind the shallow viewing case.
    {7,-79,0,TEXT("Commissions/S09.study"),13.4,1.86,1.14,1.473, 3.24,.54,1.281,57.f},
    // Tram 04 Cold Foundry. The old condenser stands outside the cloth shed.
    {-98,51,3,TEXT("Commissions/S11.study"),15.2,3.86,2.98,.742, 9.23,-1.91,2.36,60.f}
};

// Absolute regional coordinates. Assign Here and Look, then Stream(true).
// BoroughCamera takes the normal pavement height plus a 1.64 m eye offset.
static bool AshVantage(int Index,V& Here,FRotator& Look,float& Fov)
{
    if(Index<0 || Index>=int(UE_ARRAY_COUNT(AshSites)))return false;
    const FAshCivicSite& Site=AshSites[Index];
    const V Centre=Site.Origin(),Out=Site.Facing();
    Here=Centre+Out*Site.Range+Left(Out)*Site.Offset;
    Look=Z(Centre-Here,Height(Centre)+Site.Aim-Height(Here)-.14-1.64).Rotation();
    Fov=Site.Fov;
    return true;
}

static void AshCivic(FPen& P,int I,int J)
{
    int Index=0;
    for(;Index<int(UE_ARRAY_COUNT(AshSites));++Index)
        if(AshSites[Index].I==I && AshSites[Index].J==J)break;
    if(Index==int(UE_ARRAY_COUNT(AshSites)))return;
    const FAshCivicSite& Site=AshSites[Index];
    const V Centre=Site.Origin(),Axis=Left(Site.Facing());
    const FObstacle Hull{Centre,Axis,V(.5*Site.Width+.22,.5*Site.Depth+.22)};
    // Keep an empty plot if a subsequent survey closes this pocket.
    if(P.BlockData.Lots.Num() || Key(I,J,1103)%27!=0)return;
    for(const auto& Other:P.BlockData.Solid)
    {
        if(Overlaps(Hull,Other))
        {
            UE_LOG(LogTemp,Warning,TEXT("TORRID ASH civic %d plot occupied"),Index);
            return;
        }
    }

    // The mesh faces source -X. AshAsset maps it to -Left(Axis), outwards.
    // Freeze the footing against the grade and restore the caller's basis.
    const V OldBase=P.Base,OldAxis=P.XAxis;
    const double OldAlt=P.Alt;
    const bool OldContour=P.Contour;
    P.Basis(Centre,Axis,Height(Centre));
    const V ObjectAxis=Index==1?Axis.GetRotated(49.):Axis;
    P.Basis(Centre,ObjectAxis,Height(Centre));
    if(!AshAsset(P,Site.File,V(0.,Index==0?-.0868:Index==1?-.0841:0.),Site.Plinth))
    {
        P.Basis(OldBase,OldAxis,OldAlt,OldContour);
        return;
    }
    P.Basis(Centre,Axis,Height(Centre));
    P.Block(0.,0.,Site.Width,Site.Depth);
    constexpr uint32 Basalt=0x403c3a,Ochre=0x945936,Chalk=0xe3c597;
    constexpr uint32 Gold=0xd5a55d,Brass=0xa55e31,Iron=0x263236,Teal=0x2b625c;
    FKerbDetail Foundry(P,Key(I,J,1903));
    auto Layer=[&](double Floor,double Roof,double W,double D,uint32 Tint,int Style)
    {
        P.Box(0.,0.,(Floor+Roof)*.5,W,D,Roof-Floor,Tint,Style);
    };
    Layer(-.29,.292,Site.Width,Site.Depth,Basalt,7);
    if(Index==0)
    {
        // The empty cup. Forty-three punch marks for the names on the ferry roll.
        Layer(.292,.358,2.412,2.34,Ochre,0);
        Layer(.358,.397,2.331,2.286,Gold,1);
        Layer(.397,.861,2.224,2.137,Teal,2);
        Layer(.861,.933,2.302,2.234,Brass,1);
        Layer(.933,Site.Plinth,2.263,2.211,Chalk,2);
        P.Box(0.,-1.075,.609,1.86,.068,.371,Iron,1);
        Type(P,TEXT("FOR THE FORTY-THREE"),0,0.,-1.115,.662,1.69,.146,Chalk,.39);
        for(int N=-21;N<=21;++N)
            P.Box(.039*N,-1.117,.501,.013,.019,.059,N%5?Brass:Gold,1);
        for(double S:{-1.,1.})
        {
            // Cleats face the two banks. A single polish line follows the old rope.
            for(double T:{-1.,1.})
            {
                P.Box(1.096*S,.697*T,.628,.145,.115,.431,Brass,1);
                P.Beam({1.184*S,.548*T,.733},{1.184*S,.846*T,.733},.051,Gold);
            }
            P.Beam({1.183*S,-.697,.732},{1.183*S,0.,.57},.021,Chalk);
            P.Beam({1.183*S,0.,.57},{1.183*S,.697,.732},.021,Chalk);
        }
    }
    else if(Index==1)
    {
        // A recovered aquarium post. An abandoned pressure port below the
        // cuttlefish has one surviving crescent of blue-green witness glass.
        Layer(.292,.408,1.669,1.012,Ochre,0);
        Layer(.408,.462,1.591,.949,Gold,1);
        Layer(.462,1.278,.912,.817,Teal,2);
        Layer(1.278,1.347,1.019,.928,Brass,1);
        Layer(1.347,1.429,.894,.863,Iron,1);
        Layer(1.429,Site.Plinth,.843,.804,Gold,2);
        auto Port=[](double A,double R,double Y)
        {
            return Z(R*FMath::Cos(A),Y,.958+R*FMath::Sin(A));
        };
        for(int N=0;N<24;++N)
        {
            const double A=N*UE_TWO_PI/24.,B=(N+1)*UE_TWO_PI/24.;
            P.Quad(Port(A,.293,-.424),Port(B,.293,-.424),
                   Port(B,.254,-.481),Port(A,.254,-.481),N%3?Brass:Gold,1);
            P.Quad(Port(A,.254,-.478),Port(B,.254,-.478),
                   Port(B,.206,-.478),Port(A,.206,-.478),N>=13 && N<21?0x7ce3ce:Iron,2,N>=13 && N<21?.79:0.);
        }
        P.Box(0.,-.422,.958,.397,.032,.39,Iron,1);
        for(int N=0;N<30;N++)
        {
            double A=N*UE_TWO_PI/30.;
            P.Beam(Port(A,.20,-.464),Port(A,N%5?.187:.157,-.464),.006,N%5?Brass:Chalk,2,.16);
            if(N%5==0)P.Beam(Port(A,.282,-.46),Port(A,.265,-.481),.018,Gold,2);
        }
        P.Beam({0.,-.465,.958},{-.115,-.465,1.061},.024,Chalk,2,.31);
        Type(P,TEXT("TIDE HOUSE"),2,0.,-.427,.564,.673,.112,Chalk,.41);
        for(double S:{-1.,1.})
        {
            Foundry.Flare(.696*S,0.,.462,.987,.115,.074,Brass,0.,12);
            Foundry.Flare(.696*S,0.,.981,1.086,.104,0.,Gold,0.,12);
            for(double H:{.556,.879})P.Beam({.426*S,0.,H},{.715*S,0.,H},.061,Gold);
        }
    }
    else
    {
        // Forked condenser on its original workshop skids. Two service rails
        // leave the hollow pear fork open to the sky, with a salt-crusted drain.
        Layer(.292,.426,3.774,2.824,Ochre,6);
        Layer(.426,.604,3.596,2.571,Iron,1);
        Layer(.604,.686,3.686,2.732,Brass,1);
        Layer(.686,Site.Plinth,3.569,2.606,Teal,1);
        Type(P,TEXT("ORCHARD RETURN"),1,0.,-1.298,.519,1.774,.147,Chalk,.48);
        for(double S:{-1.,1.})
        {
            const double R=S*1.581;
            P.Box(R,1.07,2.139,.161,.162,2.841,Iron,1);
            P.Beam({R,1.07,2.377},{R,-.629,.763},.095,Teal);
            Foundry.Flare(R,1.07,3.534,3.712,.156,.083,Brass,0.,12);
            Foundry.Flare(R,1.07,3.712,3.755,.094,0.,Gold,0.,12);
            for(int N=0;N<5;++N)
                P.Box(R,1.07,1.233+N*.535,.214,.217,.079,Brass,1);
            Foundry.Flare(R,-.933,.742,1.038,.137,.121,Iron,0.,12);
            Foundry.Flare(R,-.933,1.038,1.086,.153,.153,Brass,0.,12);
            Foundry.Flare(R,-.933,1.086,1.103,.139,0.,0xd9c49b,0.,12);
            for(int N=0;N<6;++N)
                P.Box(S*(1.166+.094*N),-1.411,.404,.061,.039,.027+.047*(N%3),Chalk,6);
        }
    }
    UE_LOG(LogTemp,Display,TEXT("TORRID ASH civic %d at %s facing %s"),
           Index,*Centre.ToString(),*Site.Facing().ToString());
    P.Basis(OldBase,OldAxis,OldAlt,OldContour);
}
