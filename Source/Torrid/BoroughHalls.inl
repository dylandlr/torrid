// Terminal ceramic pots sit on alternate joints of the old mains.
// Poles and guys follow the kerb, leaving both lane and door approaches clear.
static void Telegraph(FPen& P,V A,V X,double Length,int Id,int Panels)
{
    if(Panels<3 || Id%5==0)return;
    const int Spans=(Panels-1)/2;
    const double Pitch=Length/Panels;
    const double H=6.47+.37*(Id%6);
    const uint32 Ink=0x211e20,Blue=0x30504d,Copper=0xa5703f;
    P.Basis(A+Left(X)*.189,X,0,true);
    for(int N=0;N<=Spans;N++)
    {
        double T=Pitch*(1+N*2);
        P.Box(T,0,H*.5,.108,.112,H,Blue,7);
        P.Box(T,0,.54,.22,.22,1.08,Ink,7);
        P.Block(T,0,.22,.22);
        for(double K:{.24,1.,H-.95,H-.58})P.Box(T,0,K,.171,.17,.087,Copper,2);
        P.Box(T,0,H-.25,.108,1.27,.087,Ink,7);
        for(int D:{-1,1})P.Beam({T,0,H-.82},{T,.56*D,H-.25},.058,Blue,7);
        for(int Wire=-1;Wire<=1;Wire++)
        {
            const double Y=Wire*.535;
            P.Box(T,Y,H-.12,.084,.086,.215,Copper,2);
            for(double K:{H-.052,H+.03})P.Box(T,Y,K,.126,.125,.064,0xb1c7b3,2);
            if(!N)continue;
            const double Drop=.87+Wire*.26+(Id%7)*.088;
            auto Cord=[&](double U)
            {return Z(T+Pitch*2.*(U-1.),Y+.08*FMath::Sin(U*UE_PI),H-4.*Drop*U*(1.-U));};
            for(int K=0;K<10;K++)P.Beam(Cord(.1*K),Cord(.1*(K+1)),Wire==0?.032:.022,Ink,7);
            if(Wire!=-1 || Id%3==0)continue;
            // Each glass marker corresponds to one section valve on the water main.
            for(int K=1;K<=3;K++)
            {
                Z Hook=Cord(.25*K);
                double DropAt=Hook.Z-.28;
                P.Box(Hook.X,Hook.Y,DropAt+.16,.028,.028,.34,Ink,7);
                P.Box(Hook.X,Hook.Y,DropAt,.32,.312,.076,Blue,7);
                P.Box(Hook.X,Hook.Y,DropAt-.176,.185,.185,.315,Id%2?0xffaa52:0xadddc9,3,1.36);
                P.Box(Hook.X,Hook.Y,DropAt-.34,.24,.24,.046,Copper,2);
            }
        }
    }
}

#include "BoroughCanopy.inl"

// Cistern tram halls and the smaller shade exchanges over streets.
// X spans the carriageway. Y runs along the rails. All dimensions in metres.
static void MeterHall(FPen& P,const TArray<FWay>& Ways,int I,int J,int Salt)
{
    FBrick& Block=P.BlockData;
    const bool Station=HasTram(I,J);
    if(Block.LOD<1 || (!Station && Salt%6!=1))return;
    const bool Near=Block.LOD==2;
    V Centre(0,0),Axis(1,0);
    double Len=0,Span=0;
    for(int E=0;E<Block.Edge.Num();E++)
    {
        V A=Block.Edge[E],B=Block.Edge[(E+1)%Block.Edge.Num()],M=(A+B)*.5;
        auto& Street=On(Ways,M,false);
        if((B-A).Size()<=Len || (!Station && (Street.Road<3. || Street.Normal.Y<0.)))continue;
        // Stations own both sides. Skip an ordinary span shared with a station parcel.
        bool Busy=false;
        V Opposite=Block.Site+Street.Normal*(Street.Plane*2.);
        if(!Station)for(int Di=-3;Di<=3;Di++)for(int Dj=-3;Dj<=3;Dj++)
            if(HasTram(I+Di,J+Dj) && (Survey(I+Di,J+Dj)-Opposite).Size()<.01)Busy=true;
        if(Busy)continue;
        Len=(B-A).Size();Centre=Block.Site+M;Axis=-Street.Normal;Span=Street.Road+.18;
    }
    if(Len<21.)return;
    const double Half=FMath::Min(Len*.5-6.,Station?20.:9.5);
    const int Bays=Station?FMath::Clamp(FMath::RoundToInt(Half*.36)*2,6,12):4;
    const double Bay=2.*Half/Bays;
    // Different public works built the halls. The dry shelf has no terminal.
    int Tract=0;
    if(Station)
    {
        if(I==-97 || I==290 || I==166)Tract=1;         // cast iron pipe trestles
        else if(I==-26 || I==-111 || I==277)Tract=2;   // dyers' shade bazaar
        else if(I==8 || I==288 || I==31)Tract=3;       // scalloped porcelain vault
        else if(I==-201 || I==-290 || I==137)Tract=4;  // stepped clerestory
        else if(I==-12 || I==-280)Tract=5;             // bell frames
    }
    const double Crown=Station?(Tract==1?5.5:Tract==3?7.4:6.4):5.7;
    const double Rise=Span*(Station?(Tract==1?.38:Tract==4?.58:Tract==2?.47:.74):.5);
    const uint32 Ink=0x243238,Bone=0xe0c89a,Gold=0xd79e4c,Rust=0x995038;
    const uint32 Hue[]={0x235354,0x68392e,0x273747,0x38534d,0x634735};
    const uint32 Enamel=Tract==1?0x473e34:Tract==3?0x487c73:Tract==2?0x633323:Hue[(Salt/11)%5];
    const double Base=Height(Centre);
    const V Run=Left(Axis);
    P.Basis(Centre,Axis,Base);
    if(Station){Block.VaultAxis=Run;Block.VaultHalf=Half;Block.VaultRise=Crown+Rise;Block.VaultMid=Centre;}
    const int Arcs=Near?24:12;
    auto Bow=[&](double K,double Y,double Down=0.)
    {
        double A=UE_PI*K/Arcs;
        const double U=2.*K/Arcs-1.,T=FMath::Abs(U);
        if(Tract==1)return Z(Span*U,Y,Crown+Rise*(1.-T*.4)-Down);
        if(Tract==2)return Z(Span*U,Y,Crown+Rise*(1.-T)-Down);
        if(Tract==3)return Z(Span*U,Y,Crown+Rise*FMath::Sqrt(FMath::Max(0.,1.-T))+.118*FMath::Sin(A*7.)-Down);
        if(Tract==4)return Z(Span*U,Y,Crown+Rise*(1.-T*.59-(T>.44?.38:0.))-Down);
        if(Tract==5)return Z(Span*U,Y,Crown+Rise*(1.-T*T)-Down);
        return Z(-Span*FMath::Cos(A),Y,Crown+Rise*FMath::Sin(A)-Down);
    };
    for(int N=0;N<=Bays;N++)
    {
        const double Y=N*Bay-Half;
        bool Strong=N%2==0;
        for(int S:{-1,1})
        {
            const double X=S*Span,Foot=Height(Centre+Axis*X+Run*Y)-Base;
            if(Strong)
            {
                P.Box(X,Y,(Crown+Foot)*.5,.238,.31,Crown-Foot,Enamel,2);
                P.Box(X,Y,Foot+.61,.37,.45,1.16,Ink,7);
                if(Near)
                {
                    P.Block(X,Y,.365,.43);
                    for(double H:{Foot+.19,Foot+1.16,Crown-.64,Crown-.13})
                        P.Box(X,Y,H,.425,.49,.099,Gold,2);
                    for(int D:{-1,1})P.Box(X+D*.097,Y,Crown*.54,.046,.389,Crown*.78,Ink,2);
                    const int Tie=Tract==0?6:4;
                    const Z Socket=Bow(S<0?Tie:Arcs-Tie,Y);
                    ShadeKnee(P,Z(X,Y,Crown-1.47),Z(X,Y,Crown),Socket,S,Tract,Enamel);
                    for(int D:{-1,1})if(N+D>=0 && N+D<=Bays)
                    {
                        P.Beam({X,Y,Crown-1.17},{X,Y+D*1.28,Crown},.107,Rust,2);
                        P.Beam({X,Y,Crown-.73},{X,Y+D*1.12,Crown},.052,Gold,2);
                    }
                    // Tall enamel lanterns hang from a short swan neck.
                    const double Lamp=X-S*.48,H=Crown-1.37;
                    P.Beam({X,Y,H+.53},{Lamp,Y,H+.52},.059,Gold,2);
                    ShadeLight(P,Lamp,Y,H,Tract,Enamel);
                    if(Station && N%4==0)Block.Lanterns.Add(Z(P.Map({Lamp,Y})-Block.Site,H+Base-.1));
                }
            }
            if(N==0)
            {
                P.Box(X,0,Crown,.429,2*Half+.72,.312,Ink,2);
                P.Box(X,0,Crown+.17,.45,2*Half+.63,.06,Gold,2);
                P.Box(X-S*.38,0,Crown-.46,.089,2*Half,.12,Rust,2);
            }
        }
        if(Tract==1 && Strong)
        {
            P.Box(0,Y,Crown-.19,Span*2.07,.324,.286,Ink,2);
            for(int K=0;K<10;K++)
            {
                const double X=Span*(K*.2-1.);
                P.Beam({X,Y,Crown},{X+.2*Span,Y,Crown+.57*Rise},.096,Rust,2);
                P.Beam({X,Y,Crown+.57*Rise},{X+.2*Span,Y,Crown},.058,Gold,2);
            }
        }
        if(Near && (Tract==0 || Tract==2 || Tract==4) && Strong)
        {
            // Hand-stitched exchange streamers hung under the side beams.
            for(int S:{-1,1})
            {
                const double EdgeX=(Span-.22)*S,PinX=EdgeX-.65*S;
                const double Hem=Crown-2.13-.145*((N+Salt%4)%4);
                P.Beam({EdgeX,Y+.36,Crown-.73},{PinX-S*.065,Y+.36,Crown-.73},.041,Gold,2);
                auto Cloth=[&](double U,double H)
                {return Z(EdgeX-S*U+.051*FMath::Sin(6*U+H),Y+.36+.093*FMath::Cos(7*U+H),H);};
                uint32 Dye=Tract==2?0x297477:Tract==4?0xbb742b:0x9b3927;
                for(int K=0;K<6;K++)
                {
                    double X=K*.10,T=X+.10;
                    P.Quad(Cloth(X,Hem+.22*FMath::Abs(K-3)/3.),Cloth(T,Hem+.22*FMath::Abs(K-2)/3.),
                           Cloth(T,Hem+.47),Cloth(X,Hem+.47),Dye,5);
                    for(int B=0;B<4;B++)
                    {
                        const double Levels[]={Hem+.47,Hem+.51,Hem+.61,Hem+.635,Crown-.73};
                        P.Quad(Cloth(X,Levels[B]),Cloth(T,Levels[B]),Cloth(T,Levels[B+1]),Cloth(X,Levels[B+1]),B%2?Dye:Bone,5);
                    }
                }
            }
        }
        for(int K=0;K<Arcs;K++)
        {
            P.Beam(Bow(K,Y),Bow(K+1,Y),Strong?.19:.096,Enamel,2);
            if(Strong && Near)
            {
                P.Beam(Bow(K,Y,.41),Bow(K+1,Y,.41),.073,Gold,2);
                P.Beam(Bow(K,Y,K%2?.41:0.),Bow(K+1,Y,K%2?0.:.41),.055,Ink,2);
            }
            if(!N && K%2==0)P.Beam(Bow(K,-Half),Bow(K,Half),.091,Ink,2);
            if(N==Bays)continue;
            // Open strips between the weathered canvas and the vented ridge.
            const double U=(K+.5)/Arcs;
            if(U>.405 && U<.595)continue;
            const int Panel=(Salt/31+N*7+int(U*12))%23;
            if(Panel==5 || (!Station && N==1))continue;
            if(Tract==1 || (Tract==5 && U>.16 && U<.84) || (Tract==2 && N%3==0))continue;
            const uint32 Canvas=Tract==3?(N%2?0x7db3af:0xd4e2cb):Tract==4?(Panel%3?0x3f5960:0x557580):
                Tract==2?((N+int(U*12))%2?0x993729:0xd4813c):Panel==2?0x935236:Panel==8?0xad754a:N%3==0?0xcc9c60:0xd9b881;
            if(!Station && Salt%2)continue;
            if(!Near)
            {
                P.Quad(Bow(K,Y+.094,.08),Bow(K+1,Y+.094,.08),Bow(K+1,Y+Bay-.092,.08),Bow(K,Y+Bay-.092,.08),Canvas,5);
                continue;
            }
            // One print per half-bay, including the border of the vent. Never
            // bridge a missing panel or fold over the raised clerestory step.
            const int End=Tract==5?4:10;
            const bool FarSide=K>=Arcs/2;
            const double From=double(FarSide?Arcs-K:K)/End;
            const double To=From+(FarSide?-1.:1.)/End;
            const int Bolt=(Salt%71+N*7+(FarSide?3:0));
            const int Pattern=Tract==3?1:Tract==2?3:Tract==4?2:Tract==5?2:0;
            const double Strength=(N%3==1?.12:.61)+(Bolt%3-1)*.045;
            const double Slack=Tract==3?.125:Tract==2?.295:Tract==4?.16:.22;
            const uint32 Ground=Tract==5?(N%2?0xddb772:0xb9783f):Tract==2?(N%2?0xa3482e:0xd18841):Tract==4?(N%3?0x375563:0x507983):Canvas;
            ShadeBolt(P,Bow(K,Y+.039,.057),Bow(K+1,Y+.039,.057),Bay-.078,From,To,Span*1.24,Pattern,
                      Ground,Strength,Slack*(.89+.043*(Bolt%6)),Bolt*.73);
        }
    }
    // The open clerestory and two exposed supply lines.
    P.Box(0,0,Crown+Rise+.05,.411,2*Half+1.,.32,Ink,2);
    for(int S:{-1,1})
    {
        P.Box(S*.31,0,Crown+Rise,.104,2*Half+.83,.11,Rust,2);
        if(Near && S==1)for(int N=0;N<Bays;N++)
            P.Beam(Bow(Arcs*.414,-Half+Bay*N),Bow(Arcs*.586,-Half+Bay*(N+1)),.043,Gold,2);
    }
    if(!Station)return;
    // Twin strips of bright rail run through a slotted inspection trench.
    if(Near)
    {
        P.Basis(Centre,Axis,0,true);
        const int Sleepers=Bays*6;
        for(int K=0;K<Sleepers;K++)
        {
            const double Y=Half*(2.*K/Sleepers-1.),D=Half*2./Sleepers;
            for(int S:{-1,1})
            {
                const double X=S*.914;
                P.Box(X,Y+D*.5,.022,.214,D,.022,0x28221e,7);
                P.Box(X,Y+D*.5,.04,.078,D,.024,0xb8a388,1);
                P.Box(X+S*.076,Y+.04,.034,.054,.14,.026,Rust,2);
                if(K%2==0)P.Box(X+S*.19,Y+.054,.018,.146,.069,.021,0x635248,4);
            }
        }
        // The exchange tracks are short transfer beds. The shoes run into
        // a pair of flush service boxes at each end, clear of the crossing.
        for(int EndSign:{-1,1})
        {
            const double SignY=double(EndSign);
            const double Y0=SignY*Half;
            const uint32 Frame=Tract==1?0x815239:Tract==3?0x58726b:0x60534a;
            for(int SideSign:{-1,1})
            {
                const double X=SideSign*.914;
                auto Casting=[&](double U,double V0,double H,double W,double Length,double Depth,uint32 Colour)
                {
                    P.Box(X+U,Y0+SignY*V0,H-.019,W,Length,Depth,Colour,1);
                };
                Casting(0.,.61,.018,.584,1.46,.032,Ink);
                Casting(0.,.62,.036,.478,1.32,.008,Frame);
                Casting(0.,.794,.042,.318,.931,.007,0x191816);
                for(int Rim:{-1,1})
                {
                    Casting(Rim*.248,.615,.04,.033,1.357,.015,Gold);
                    Casting(Rim*.185,.62,.046,.017,1.188,.014,Ink);
                    for(double V0:{.076,.623,1.178})
                        Casting(Rim*.211,V0,.05,.037,.039,.013,0xc6a368);
                }
                for(int Slat=0;Slat<8;++Slat)
                    Casting(0.,.409+Slat*.106,.047,.319,.051,.012,Slat==0||Slat==7?Gold:Frame);
                Casting(0.,.123,.046,.142,.246,.012,0xae9273);
                Casting(0.,.26,.051,.359,.047,.012,Gold);
                Casting(0.,1.264,.046,.468,.046,.012,Gold);
            }
            // Slotted cover above the cross feed, recessed between castings.
            P.Box(0,Y0+SignY*.64,.012,1.241,.378,.019,Ink,1);
            for(int L=-6;L<=6;++L)
                P.Box(L*.094,Y0+SignY*.64,.025,.041,.317,.012,L%3?Frame:Rust,1);
            for(int Edge:{-1,1})
                P.Box(0,Y0+SignY*.64+Edge*.171,.029,1.236,.019,.009,Gold,1);
        }
        P.Basis(Centre,Axis,Base);
    }
    if(Tract==1)
    {
        // Flanged steam mains and the bronze pressure relief risers.
        for(int S:{-1,1})
        {
            const double X=Span*.62*S,H=Crown+.42*Rise;
            for(int N=0;N<16;N++)
            {
                auto Rim=[&](int K,double Y,double R)
                {return Z(X+R*FMath::Cos(UE_TWO_PI*K/16),Y,H+R*FMath::Sin(UE_TWO_PI*K/16));};
                auto Main=[&](double A,double B,double R,uint32 Colour)
                {P.Quad(Rim(N,A,R),Rim(N+1,A,R),Rim(N+1,B,R),Rim(N,B,R),Colour,2);};
                Main(-Half-.45,Half+.45,.219,Rust);
                for(int K=0;K<=Bays;K+=2)Main(K*Bay-Half-.085,K*Bay-Half+.085,.29,Gold);
            }
            for(int K:{-1,1})P.Box(X,K*Half,H+.68,.35,.388,1.58,Ink,2);
        }
    }
    // A public crest for each line. Thin relief brackets carry a two-sided
    // vitreous enamel sign. Keep over 3.8 metres of road clearance.
    const int Badge=I==-97?13:I==-201?14:I==8?12:I==-290?11:I==288?12:I==166?13:I==31?11:I==137?14:-1;
    if(Badge>=0)
    {
        const double Top=Crown+Rise*(Tract==1?.54:.91)-.24;
        const double W=FMath::Min(Tract==1?1.86:2.96,FMath::Min(Span*1.02,Top-3.85));
        const double HalfW=W*.5,H=Top-W*.5;
        const double Offset=Tract==1?-Bay*1.52:Tract==3?-.76*Bay:-Bay*1.2;
        P.Box(0,Offset,H,W+.16,.31,W+.16,Ink,2);
        for(int S:{-1,1})
        {
            const double X=S*.36*W;
            P.Beam({X,Offset,Top},{0,Offset,Crown+Rise},.119,Gold,1);
            P.Beam({X,Offset,Top},{S*Span,Offset,Crown},.064,Ink,1);
            P.Box(0,Offset,H+S*(HalfW+.05),W+.4,.392,.097,Gold,1);
            P.Box(S*(HalfW+.05),Offset,H,.086,.383,W+.29,Gold,1);
            const double Y=Offset+S*.162,L=S*HalfW;
            P.Quad({L,Y,H-HalfW},{-L,Y,H-HalfW},{-L,Y,H+HalfW},{L,Y,H+HalfW},0xffffff,Badge);
            for(int D:{-1,1})
            {
                P.Box(S*(HalfW+.087),Offset,H+D*(HalfW+.044),.22,.426,.22,Enamel,2);
                P.Box(S*(HalfW+.087),Offset,H+D*(HalfW+.044),.11,.457,.11,Bone,3);
            }
            if(Badge==13 || Badge==14)for(int D=0;D<3;D++)
            {
                const double Total=W*(.835-.202*D);
                P.Box(S*(HalfW+.225+.131*D),Offset,H,.116,.156,Total,Gold,1);
                P.Box(S*(HalfW+.225+.131*D),Offset,H,.057,.201,Total-.161,Bone,3);
            }
        }
        return;
    }
    if(Station && (I==290 || I==-280 || I==277 || I==0) && Near)
    {
        // Gilded cicada, the municipal storm warning. Two castings hang
        // back-to-back on a shared boss suspended under the ridge.
        auto* Wing=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Workshop/Sirocco/SM_Vey_Cicada.SM_Vey_Cicada"));
        auto* House=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Workshop/Flight/SM_Vey_Roost.SM_Vey_Roost"));
        if(Wing)
        {
            const auto Bounds=Wing->GetBounds();
            const double Width=.080;
            const double Scale=Width*50./Bounds.BoxExtent.Y;
            const double AtY=(I==0?-.62:-.72)*Half;
            const double H=FMath::Max(4.93,Crown+Rise*(I==290?.54:.88)-1.43);
            P.Box(0,AtY,(Crown+Rise+H)*.5,.13,.16,Crown+Rise-H,Gold,1);
            if(House)
            {
                const Z Mid=P.World({0,AtY,H})*100.;
                const FQuat Facing=Z(Run,0).Rotation().Quaternion();
                P.Exhibits.Add({House,FTransform(Facing,Mid-Facing.RotateVector(House->GetBounds().Origin))});
                Block.Storm=MakeShared<FStormRig>();
                Block.Storm->Centre=Mid;
                Block.Storm->Site=I;
                Block.Storm->HeightM=H;
                Block.Storm->Travel=FMath::Min(12.,Half*.82);
                Block.Storm->Clearance=FMath::Clamp(Span-2.45,.7,2.55);
                Block.Storm->Delay=5.5+(FMath::Abs(I)%7)*.39;
            }
            for(int S:{-1,1})
            {
                P.Beam({0,AtY,H},{Span*.78*S,AtY,Crown+.12},.048,Ink,1);
                auto Q=Z(Run*double(S),0).Rotation().Quaternion();
                const double Depth=Bounds.BoxExtent.X*Scale/100.;
                const Z Mid=P.World({0,AtY-S*(Depth+(House?.51:.02)),H-.17})*100.;
                P.Exhibits.Add({Wing,FTransform(Q,Mid-Q.RotateVector(Bounds.Origin*Scale),Z(Scale))});
            }
            if(I==290)return;
        }
    }
    if(Tract==2 || Tract==5)
    {
        // A row of fluted copper bells with visible clappers.
        for(int K=-1;K<=1;K++)
        {
            const double Y=Bay*2*K,H=Crown+Rise-.69;
            const double R=K==0?.94:.637;
            P.Box(0,Y,H+.38,.12,.12,.94,Enamel,2);
            P.Box(0,Y,H-.84*R,.09,.09,1.96*R,Ink,2);
            P.Box(0,Y,H-1.765*R,.264,.264,.276,Gold,2);
            for(int N=0;N<32;N++)
            {
                const double Flute[]={.04,.43,.51,.55,.63,.92,1.,1.,.87,.55,.44,.07};
                const double Drop[]={0.,.066,.29,.95,1.22,1.423,1.46,1.59,1.59,1.29,.34,.17};
                auto CrownPoint=[&](int A,int B)
                {const double T=A*UE_TWO_PI/32.;return Z(R*Flute[B]*FMath::Cos(T),Y+R*Flute[B]*FMath::Sin(T),H-R*Drop[B]);};
                for(int Jj=0;Jj<11;Jj++)
                    P.Quad(CrownPoint(N,Jj),CrownPoint(N+1,Jj),CrownPoint(N+1,Jj+1),CrownPoint(N,Jj+1),
                           Jj==1 || Jj==6?Gold:Jj>7?Ink:Tract==2?Rust:0x99713b,2);
            }
        }
        return;
    }
    // Giant double-faced water allocation instrument. The two needles indicate
    // the head at the municipal intake and at the last public draw.
    const double Radius=FMath::Min(1.81,.325*Span),HeightAt=Crown+Rise-Radius-.74;
    auto Ring=[&](double U,double R,double Y)
    {
        const double A=U*UE_TWO_PI;
        return Z(Radius*R*FMath::Sin(A),Y,HeightAt+Radius*R*FMath::Cos(A));
    };
    for(int S:{-1,1})
    {
        P.Beam(Ring(.091*S,1.13,0.),{S*Span*.36,0,Crown+Rise*.906},.118,Gold,2);
        P.Beam(Ring(.244*S,1.15,0.),{S*Span,0,Crown},.12,Enamel,2);
        P.Beam(Ring(.244*S,1.15,0.),{S*Span,0,Crown-.32},.044,Gold,2);
    }
    int Seg=Near?80:32;
    for(int K=0;K<Seg;K++)
    {
        double A=double(K)/Seg,B=double(K+1)/Seg;
        P.Quad(Ring(A,1.137,-.253),Ring(A,1.137,.253),Ring(B,1.137,.253),Ring(B,1.137,-.253),Enamel,2);
        for(int S:{-1,1})
        {
            auto Band=[&](double Small,double Big,double D,uint32 Col,int Style=2,double Light=0.)
            {P.Quad(Ring(A,Small,D*S),Ring(A,Big,D*S),Ring(B,Big,D*S),Ring(B,Small,D*S),Col,Style,Light);};
            Band(.003,.98,.255,0xffdc99,3,1.52);
            Band(.95,1.14,.27,Ink);
            Band(1.07,1.124,.28,Gold);
            if(!Near)continue;
            Band(.945,.98,.28,Gold);Band(.691,.705,.28,Rust);Band(.668,.675,.28,Rust);
            Band(.274,.302,.28,Gold);Band(.011,.145,.325,Ink);
            P.Beam(Ring(A,.925,.292*S),Ring(A,K%4?.872:.734,.292*S),K%4?.018:.056,Ink,4);
            if(K%5==0)
            {
                P.Beam(Ring(A,.295,.282*S),Ring(A+.032,.51,.282*S),.032,Rust,2);
                P.Beam(Ring(A+.032,.51,.282*S),Ring(A,.655,.282*S),.029,Ink,2);
                const Z Bolt=Ring(A,1.027,.299*S);
                P.Box(Bolt.X,Bolt.Y,Bolt.Z,.054,.07,.054,Bone,2);
            }
        }
    }
    for(int S:{-1,1})
    {
        P.Beam(Ring(.655,.21,.345*S),Ring(.155,.883,.345*S),.09,Ink,4);
        P.Beam(Ring(.31,.238,.38*S),Ring(.81,.59,.38*S),.073,0xa42e1c,4);
        P.Box(0,.395*S,HeightAt,.188,.11,.188,Gold,2);
    }
}
