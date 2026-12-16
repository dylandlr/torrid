// Loom coordinates follow one bolt across the bay and uphill to the vent.
// Keep physical grain density independent of the artisan's printed border.
static void ShadeBolt(FPen& P,Z A,Z B,double Width,double From,double To,double Length,
                      int Pattern,uint32 Tint,double Strength,double Slack,double Seed)
{
    FBatch& G=P.B[FPen::Suncloth];
    const int First=G.Points.Num(),Steps=8;
    const Z Slope=B-A;
    const Z Beam=P.World(B)-P.World(A);
    const Z Run=P.World(A+Z(0.,1.,0.))-P.World(A);
    const Z Along=Run.GetSafeNormal();
    const FColor Dye=FLinearColor::FromSRGBColor(FColor((Tint>>16)&255,(Tint>>8)&255,Tint&255)).ToFColor(false);
    for(int I=0;I<=Steps;I++)
    {
        double U=double(I)/Steps;
        for(int Edge=0;Edge<=1;Edge++)
        {
            const double T=Edge?To:From;
            // A shallow catenary and a secondary cross-fold from the tension cord.
            const double Angle=U*UE_PI,Wave=6.*Angle+Seed+T*2.1;
            const double Main=4.*U*(1.-U);
            const double Fall=Slack*Main*(1.+.21*FMath::Sin(Wave));
            const double S=Slack*(4.*(1.-2.*U)*(1.+.21*FMath::Sin(Wave))+Main*1.26*UE_PI*FMath::Cos(Wave));
            const Z Offset=A+Slope*Edge+Z(0.,U*Width,-Fall);
            const Z Tan=(Along-Z(0,0,S/Width)).GetSafeNormal();
            const Z Normal=Z::CrossProduct(Beam,Tan).GetSafeNormal();
            G.Points.Add(P.World(Offset)*100.);
            G.Normals.Add(Normal);G.Tangents.Emplace(Tan,false);
            G.UV.Emplace(U*Width/1.44,-T*Length/1.44);
            G.Surface.Emplace(.5*(Pattern%2+.005+.99*U),.5*(Pattern/2+.005+.99*T));
            G.Light.Emplace(Strength,0.);
            G.Colors.Add(Dye);
        }
        if(I)
        {
            const int J=First+2*I-2;
            G.Indices.Append({J,J+3,J+1,J,J+2,J+3});
        }
    }
}
// Spun shades are crimped around the coloured glass. The lower disk closes
// the diffuser even when the observer is standing directly under the lamp.
static void ShadeLight(FPen& P,double X,double Y,double H,int Tract,uint32 Enamel)
{
    constexpr uint32 Old=0x392d24,Brass=0xce9353;
    const bool Foundry=Tract==1,Sea=Tract==3;
    const uint32 Glass=Sea?0x95e8cc:Foundry?0xff9746:Tract==2?0xffad52:0xffda88;
    const int Flutes=Sea?12:8;
    const double R=Sea?.193:Foundry?.161:.174;
    auto Point=[&](int J,double Height,double Scale)
    {
        const double A=(J+.5)*UE_TWO_PI/Flutes;
        return Z(X+R*Scale*FMath::Cos(A),Y+R*Scale*FMath::Sin(A),H+Height);
    };
    const double Base=Sea?.53:Foundry?.94:.66,Waist=Sea?1.04:Foundry?.83:.87;
    for(int J=0;J<Flutes;++J)
    {
        auto Band=[&](double A,double B,double T,double U,uint32 Colour,bool Glow=false)
        {
            P.Quad(Point(J,A,T),Point(J+1,A,T),Point(J+1,B,U),Point(J,B,U),Colour,Glow?3:1,Glow?2.05:0.);
        };
        Band(-.092,-.03,.13,Base,Old);
        Band(-.03,.01,Base,Base+.085,Brass);
        Band(.01,.061,Base+.085,Base,Enamel);
        Band(.061,.273,Base,Waist,Glass,true);
        Band(.273,.409,Waist,.713,Glass,true);
        Band(.409,.452,.72,1.13,Brass);
        Band(.452,.48,1.13,1.13,Old);
        Band(.48,.581,1.13,.186,Enamel);
        if(J%2==0)
        {
            P.Beam(Point(J,.054,Base),Point(J,.273,Waist),.018,Old,1);
            P.Beam(Point(J,.273,Waist),Point(J,.424,.733),.018,Old,1);
        }
    }
    P.Box(X,Y,H-.092,.054,.054,.077,Brass,1);
}

// A pierced iron knee tied to a real station rib. A small copper sun sits
// between the strut and the return. All bearings remain above the carriage.
static void ShadeKnee(FPen& P,Z Heel,Z Crown,Z Socket,int Side,int Tract,uint32 Enamel)
{
    const uint32 Dark=0x202b2c,Leaf=0xc28c4d,Fire=0xa65637;
    const Z Foot=Heel+Z(0.,0.,.09);
    const double Reach=FMath::Abs(Socket.X-Heel.X);
    const Z Joint=Socket-Z(0.,0.,.32);
    P.Beam(Foot,Joint,.144,Enamel,2);
    P.Beam(Socket,Joint-Z(0.,0.,.19),.128,Dark,1);
    P.Box(Joint.X,Joint.Y,Joint.Z,.235,.246,.16,Leaf,1);
    P.Box(Heel.X,Heel.Y,Foot.Z,.343,.383,.162,Dark,1);
    const Z Toe=Foot+(Joint-Foot)*.69;
    const Z Return=Crown-Z(0.,0.,.13);
    P.Beam(Return,Toe,.073,Dark,1);
    if(Reach<.88)return;
    const Z Centre=(Foot+Return+Toe)/3.;
    auto Dist=[&](Z A,Z B){return Z::CrossProduct(Centre-A,(B-A).GetSafeNormal()).Size();};
    const double Radius=FMath::Min(.425,FMath::Min(Dist(Foot,Toe),Dist(Return,Toe))-.046);
    if(Radius<.111)return;
    auto Point=[&](int I,double R,double D)
    {
        const double A=UE_TWO_PI*I/16.;
        return Centre+Z(R*FMath::Cos(A),D,R*FMath::Sin(A));
    };
    const double Inner=Radius*.785;
    for(int I=0;I<16;++I)
    {
        for(double D:{-.038,.038})
        {
            const int A=D>0.?I+1:I,B=D>0.?I:I+1;
            P.Quad(Point(A,Radius,D),Point(B,Radius,D),Point(B,Inner,D),Point(A,Inner,D),Leaf,1);
        }
        P.Quad(Point(I,Radius,.038),Point(I+1,Radius,.038),Point(I+1,Radius,-.038),Point(I,Radius,-.038),Dark,1);
        P.Quad(Point(I,Inner,-.038),Point(I+1,Inner,-.038),Point(I+1,Inner,.038),Point(I,Inner,.038),Fire,1);
        if(I%4==Tract%4)P.Beam(Centre,Point(I,Radius,0.),.034,Dark,1);
    }
    P.Box(Centre.X,Centre.Y,Centre.Z,.105,.121,.105,Leaf,1);
    P.Beam(Centre+Z(Side*Radius*.84,0,0),Z(Heel.X,Heel.Y,Centre.Z),.057,Dark,1);
    for(double D:{-.082,.082})
        P.Beam(Foot+Z(0.,D,0.),Joint+Z(0.,D,0.),.028,Leaf,1);
}
