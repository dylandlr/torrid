// The cistern wards, dye yards and refractory works share a grid of survey
// parcels. Their builders developed different ways of cutting direct sun.
static int VeyWardCraft(const FLot& L)
{
    return Key(FMath::FloorToInt(L.Front.X/692.),FMath::FloorToInt(L.Front.Y/755.),100)%8;
}

// Closed cooling shutters. Folded sides create parallax at pedestrian height.
// Depth is deliberately limited on the service lanes.
static void VeyScreen(const FStreetElevation& F,const FStreetLivery& C,int Side,int Seed,
                      double X,double Sill,double Pitch,bool Slats,int Guild)
{
    const double A=Pitch*.387,B=A*.803;
    const double D=Side?.208:.536;
    const double H=Sill+2.31;
    constexpr uint32 Ebony=0x37271D;
    const uint32 Trim=Seed%4==0?0xA0482E:Seed%4==1?0x99603B:C.Enamel;
    F.Plane(X,Sill+1.155,B*2.,2.31,D,0x252326,4);
    for(int S:{-1,1})
    {
        const double U=X+S*(S<0?A:B),Y=X+S*(S<0?B:A);
        const double Start=S<0?.056:D,End=S<0?D:.056;
        F.P.Quad(F.V(U,Sill,Start),F.V(Y,Sill,End),F.V(Y,H,End),F.V(U,H,Start),Trim,4);
        F.Plane(X+S*B,Sill+1.155,.093,2.31,D+.046,Ebony,4);
    }
    F.P.Quad(F.V(X-A,Sill,.056),F.V(X+A,Sill,.056),F.V(X+B,Sill,D),F.V(X-B,Sill,D),Ebony,4);
    F.P.Quad(F.V(X-B,H,D),F.V(X+B,H,D),F.V(X+A,H,.056),F.V(X-A,H,.056),Trim,4);
    if(Slats && (Guild==1 || Guild==4))
    {
        // The yard's folds turn away from the west furnace glow. Exchange
        // shutters open in two banks, leaving daylight along the middle.
        const int Open=Guild==4?3+Seed%2:1+(Seed/19)%6;
        const double Step=B*.25;
        for(int I=0;I<8;++I)
        {
            const double L=X-B+I*Step,R=L+Step;
            if(I==Open)
            {
                F.Plane((L+R)*.5,Sill+1.155,Step*.873,2.17,D+.009,C.Lamp,2,.31);
                continue;
            }
            const bool Flip=Guild==4?I<4:Seed%2!=0;
            const double Inner=D+.014,Outer=D+(Guild==4?.157:.113);
            const double A0=Flip?Outer:Inner,A1=Flip?Inner:Outer;
            F.P.Quad(F.V(L,Sill,A0),F.V(R,Sill,A1),F.V(R,H,A1),F.V(L,H,A0),
                     Guild==1 && I%3==0?0x9B5234:Trim,4);
        }
    }
    else if(Slats)
    {
        // A casement of hinged blades over a single backlit slit.
        const int Open=1+(Seed/19)%6;
        for(int I=0;I<8;I++)
        {
            const double Bottom=Sill+.292*I;
            if(I==Open)
                F.Plane(X,Bottom+.124,B*1.92,.234,D+.009,C.Lamp,2,.37);
            else
                F.P.Quad(F.V(X-B,Bottom,D+.089),F.V(X+B,Bottom,D+.089),
                         F.V(X+B,Bottom+.232,D+.014),F.V(X-B,Bottom+.232,D+.014),Trim,4);
        }
    }
    else if(Guild==0 || Guild==3 || Guild==5)
    {
        // Pierced fans of the water board, fluted porcelain or bell tracery.
        // Match the original lattice's thirteen quads at each opening.
        const uint32 Casting=Guild==3?0xE2C596:Guild==5?0xB47E47:0x42877C;
        const double Rail=Sill+(Guild==3?1.067:Guild==5?.726:.594);
        F.Plane(X,Rail,B*2.,.086,D+.056,Casting,1);
        for(int I=-2;I<=2;++I)
        {
            const double Offset=I*.349*B;
            const double U=X+Offset*(Guild==0?.261:Guild==3?.745:1.);
            const double Tip=H-.102-(Guild==0?.075*I*I:Guild==5?.273*FMath::Abs(I):.042*I*I);
            F.Stroke(U,Rail,X+Offset,Tip,.062,D+.019,Casting,1);
            F.Plane(X+Offset,(Rail+Sill)*.5,.064,Rail-Sill,D+.021,Trim,4);
        }
        for(int T:{-1,1})
        {
            const double Hip=Guild==0?.31:Guild==3?.177:.575;
            F.Stroke(X,H-.083,X+B*.862*T,H-Hip,.077,D+.035,C.Stone,7);
        }
    }
    else
    {
        // Cross-laced cedar lattice. Every chevron sits inside its own stile.
        for(int I=-1;I<=1;I++)
        {
            const double T=X+B*I*.628,Half=B*.295;
            for(int S:{-1,1})
            {
                F.Stroke(T,Sill+.08,T+S*Half,Sill+1.155,.081,D+.021,Trim,4);
                F.Stroke(T+S*Half,Sill+1.155,T,H-.08,.081,D+.021,C.Stone,4);
            }
        }
        F.Plane(X,Sill+1.155,B*2.,.104,D+.046,0xA47645,4);
    }
    F.Plane(X,Sill,2.*B+.14,.14,D+.057,Trim,4);
    F.Plane(X,H,2.*B+.18,.16,D+.057,C.Stone,7);
}

// Steam exchange or picture-house marquees replace the street's stock clock.
// The ducts, fluted rim and individual scoops stand proud of the masonry.
static void VeyBreather(const FStreetElevation& F,const FLot& L,const FStreetLivery& C)
{
    constexpr uint32 Ink=0x202929,Copper=0xB97742;
    const double H=5.397,R=L.Kind==2?1.373:1.157;
    const bool Theatre=L.Kind==5;
    F.Plane(0,H,2.37*R,2.147*R,.217,Ink,7);
    for(int S:{-1,1})
    {
        const double X=S*R*1.063;
        F.Plane(X,H,.177*R,2.137*R,.259,Copper,4);
        for(int J=-1;J<=1;++J)F.Plane(X,H+.697*R*J,.293,.118,.279,C.Stone,7);
    }
    auto Polar=[&](double Unit,double Scale,double D)
    {
        const double A=UE_TWO_PI*(Unit/20.+(L.Seed%31)*.0041);
        return F.V(R*Scale*FMath::Cos(A),H+R*Scale*FMath::Sin(A),D);
    };
    for(int K=0;K<20;++K)
    {
        F.P.Quad(Polar(K,1.,.264),Polar(K+1,1.,.264),Polar(K+1,1.,.593),Polar(K,1.,.593),C.Enamel,4);
        F.P.Quad(Polar(K,1.,.593),Polar(K+1,1.,.593),Polar(K+1,.871,.593),Polar(K,.871,.593),
                 K%5?Copper:C.Stone,4);
        if(Theatre)
        {
            // A cutout moon set against a ribbed, illuminated sunburst.
            FVector Centre=F.V(.334*R,H+.138*R,.427);
            F.P.Quad(Polar(K,.896,.427),Polar(K+1,.896,.427),Centre,Centre,K%2?0xF4AD56:0xFFDA92,2,.76);
            auto Disk=[&](double Q){return Polar(Q,.645,.502)+F.Across*(R*.17)+FVector(0,0,R*.115);};
            F.P.Quad(Disk(K),Disk(K+1),Centre+F.Out*.075,Centre+F.Out*.075,0x6D2430,4);
        }
        else if(!(K%2))
        {
            // Swept copper vanes have a high lip on the pressure side.
            F.P.Quad(Polar(K,.19,.48),Polar(K+.34,.857,.297),Polar(K+1.653,.857,.459),Polar(K+1.82,.19,.517),
                     K%4?0x44776B:0x599183,2);
            F.P.Quad(Polar(K,.213,.542),Polar(K+2,.213,.542),F.V(0,H,.676),F.V(0,H,.676),Copper,2);
        }
    }
}

// No additional street collision. The ground-floor side bays fit inside the
// existing 22 cm wall margin. Side clerestories let hot air out above wheels.
static void VeyServiceBays(const FStreetElevation& F,const FLot& L,const FStreetLivery& C,int Side)
{
    const int Bays=FMath::Clamp(int(F.Width/3.25),2,7);
    const double Pitch=(F.Width-1.33)/Bays;
    const int Valve=(L.Seed/131+Side)%Bays;
    const bool Works=L.Kind==2 || L.Kind==6 || L.Kind==3;
    for(int I=0;I<Bays;I++)
    {
        const double X=(I+.5-Bays*.5)*Pitch;
        const double W=Pitch*.858;
        constexpr uint32 Iron=0x273432;
        F.Plane(X,1.537,W,2.541,.072,Iron,7);
        F.Plane(X,1.257,W-.129,1.821,.091,Works?0x5D4434:C.Enamel,4);
        const bool Lit=(I+L.Number)%4!=0;
        F.Plane(X,2.514,W-.171,.419,.092,Lit?C.Lamp:C.Glass,2,Lit?.49:0.);
        for(int S:{-1,1})
            F.Plane(X+S*W*.189,2.489,.075,.481,.11,Iron,7);
        if(I==Valve && Works)
        {
            // Three narrow gauges with different water levels.
            for(int J=-1;J<=1;J++)
            {
                const double U=X+W*J*.252,H=.26+.172*((L.Number+J+2)%6);
                F.Plane(U,1.243,.263,1.421,.109,Iron,7);
                F.Plane(U,.591+H*.5,.129,H,.133,0x96CAB0,2,.61);
            }
        }
        else if(Works)
        {
            for(int J=0;J<5;J++)F.Plane(X,.504+J*.345,W-.226,.148,.104,Iron,7);
        }
        else
        {
            F.Plane(X,1.187,.103,1.843,.108,Iron,7);
            for(int S:{-1,1})
                F.Stroke(X+S*W*.405,.498,X+S*.116,2.029,.117,.112,0xA2683F,4);
        }
        VeyLedge(F,X,2.899,W+.114,.211,.15,C.Stone,false);
    }
}

// Corners of the upper house follow the habitable storeys, then break into
// stepped exhaust stacks or one large hammered reservoir above the parapet.
static void VeyHighWorks(FPen& P,const FLot& L,const FStreetLivery& C,uint32 Patina,
                         double W,double D,double Deck,int Detail,bool Tanks)
{
    constexpr uint32 Ink=0x27292A,Brass=0xCA8847;
    const double Y=L.Depth*.5,Radius=FMath::Min(W,D);
    const double H=FMath::Clamp(Radius*.83+L.Floors*.092,3.8,13.1);
    if(Tanks)
    {
        const int N=Detail==2?16:Detail?8:5;
        const double R=Radius*.447;
        auto Point=[&](int I,double Scale,double Level)
        {
            double Phase=UE_TWO_PI*I/N;
            return FVector(R*Scale*FMath::Cos(Phase),Y+R*Scale*FMath::Sin(Phase),Deck+Level*H);
        };
        auto Hoop=[&](double Low,double High,double Bottom,double Top,uint32 Paint)
        {
            for(int I=0;I<N;I++)
                P.Quad(Point(I,Low,Bottom),Point(I+1,Low,Bottom),Point(I+1,High,Top),Point(I,High,Top),
                       Detail && I%4==0 && Low>.89?0x8B6544:Paint,4);
        };
        if(!Detail)
        {
            Hoop(.727,1.,0,.48,Patina);
            Hoop(1.,0.,.48,1.,C.Stone);
            return;
        }
        Hoop(.536,.984,-.01,.21,Ink);
        Hoop(.984,.984,.21,.603,Patina);
        Hoop(.984,.721,.603,.833,Patina);
        Hoop(.721,0.,.833,.935,C.Stone);
        if(Detail==2)
        {
            for(double Level:{.205,.565})Hoop(1.,1.,Level,Level+.041,Brass);
            for(int I=0;I<N;I+=2)
                P.Beam(Point(I,.992,.195),Point(I,.992,.618),.077,Brass,4);
        }
        P.Box(0,Y,Deck+H*.959,.23*R,.23*R,.241*H,Ink,7);
        P.Box(0,Y,Deck+H*1.079,.29*R,.29*R,.074*H,C.Lamp,2,.86);
        return;
    }

    const int Ducts=W>9.3?3:2;
    const double Pitch=W*.87/Ducts,Foot=FMath::Min(Pitch*.766,D*.461);
    const double Dir=(L.Seed%2)?1.:-1.;
    for(int I=0;I<Ducts;I++)
    {
        const double X=(I+.5-Ducts*.5)*Pitch*Dir;
        const double Top=Deck+H*(1.284-I*.233);
        const double Head=Foot*(I?.589:.704);
        // The rear flue leans away from the salt wind.
        const double Lean=I==0?D*.153:0.;
        FVector Base[4],Lip[4];
        for(int J=0;J<4;J++)
        {
            const double U=J==1 || J==2?.5:-.5,V0=J<2?-.5:.5;
            Base[J]={X+U*Foot,Y+V0*Foot,Deck};
            Lip[J]={X+U*Head,Y+Lean+V0*Head,Top};
        }
        for(int J=0;J<4;J++)
        {
            const int Next=(J+1)%4;
            P.Quad(Base[J],Base[Next],Lip[Next],Lip[J],J%2?C.Stone:C.Wall,7);
        }
        P.Quad(Lip[0],Lip[1],Lip[2],Lip[3],Ink,7);
        if(!Detail)continue;
        P.Box(X,Y+Lean,Top-.133,Head+.33,Head+.33,.28,Patina,4);
        if(Detail==1)continue;
        for(int K=0;K<3;K++)
        {
            const double T=.204+.308*K;
            const double Width=Foot+(Head-Foot)*T;
            P.Box(X,Y+Lean*T,Deck+(Top-Deck)*T,Width+.153,Width+.153,.153,Brass,4);
        }
        for(int S:{-1,1})
            P.Box(X+Head*.361*S,Y+Lean,Top+.21,.091,.091,.411,Ink,4);
        P.Box(X,Y+Lean,Top+.465,Head+.411,Head+.411,.133,Ink,4);
        P.Box(X,Y+Lean,Top+.231,.38*Head,.38*Head,.246,C.Lamp,2,.588);
    }
}

// A family of vertical shade fins interrupts tall strips of glass. Each blade
// turns towards the wind. The end hems are visible as the player walks below.
static void VeyFins(const FStreetElevation& F,const FStreetLivery& C,double Base,double Span,
                    int Facing,bool Rich)
{
    const int Count=FMath::Clamp(int(F.Width/2.863),3,8);
    const double Pitch=F.Width*.883/Count;
    const double Depth=Rich?.727:.393;
    for(int I=0;I<Count;I++)
    {
        const double U=(I+.5-Count*.5)*Pitch;
        const double A=U-.186*Pitch,B=U+.186*Pitch;
        const double Front=Facing>0?Depth:.162,Rear=Facing>0?.162:Depth;
        const double H=Base+.604+(I%2)*.62;
        const double Top=Base+Span-.253;
        F.P.Quad(F.V(A,H,Front),F.V(B,H,Rear),F.V(B,Top,Rear),F.V(A,Top,Front),
                 I%3?C.Enamel:C.Stone,4);
        if(Rich)
        {
            const double X=Facing>0?A:B;
            F.Plane(X,(H+Top)*.5,.126,Top-H,Depth+.017,0xB17635,4);
            F.P.Quad(F.V(A,H,.059),F.V(B,H,.059),F.V(B,H,Rear),F.V(A,H,Front),0x372A26,4);
        }
    }
}

