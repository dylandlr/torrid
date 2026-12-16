// Measured room joinery, in the same local metre frame as FInside. All the
// elements below are recessed, overhead, or contained in a caller's footprint.
struct FRoomCraft
{
    FPen& P;
    static constexpr uint32 Copper=0xa75832, Gold=0xc6914e, Porcelain=0xe6d5ad, Coal=0x233133;
    // A turned part between two centres. A segment with both ends capped also
    // serves as a flange, a pulley or the foot of a cast column.
    void Turn(Z A,Z B,double R,double EndR,uint32 C,int N=14,int Style=2,double Glow=0.,bool Cap=true)const
    {
        if(N<3 || R<=0. || EndR<=0. || A.Equals(B,1.e-7))return;
        // Apply the patinated material to known metal recipes only. Leave
        // porcelain, painted enamel, timber and illuminated glass separate.
        if(Style==2 && Glow==0. && (C==Copper || C==Gold || C==0xBE8D4E))Style=1;
        FBatch& Mesh=P.B[Style];
        const Z W=(B-A).GetSafeNormal();
        const Z U=Z::CrossProduct(W,FMath::Abs(W.Z)>.95?Z::RightVector:Z::UpVector).GetSafeNormal();
        const Z V0=Z::CrossProduct(W,U);
        const Z Origin=P.World(A),Axis=(P.World(B)-Origin).GetSafeNormal();
        const Z Right=(P.World(A+U)-Origin).GetSafeNormal(),Across=Z::CrossProduct(Axis,Right);
        const double Length=(B-A).Size(), Slant=FMath::Sqrt(Length*Length+(R-EndR)*(R-EndR));
        const double Period=Style==1?1.22:Style==4?1.4:Style==2?1.76:2.65;
        // A whole number of repeats closes the longitudinal seam. For narrow
        // pipes keep the physical grain scale instead of stretching a full tile.
        const double Wrap=UE_PI*(R+EndR)/Period;
        const double Tiles=Wrap<.67?Wrap:FMath::RoundToDouble(Wrap);
        const double Start=(A|W)/Period;
        const V Phase((A|U)/Period,(A|V0)/Period);
        auto Rim=[&](double T){return U*FMath::Cos(T)+V0*FMath::Sin(T);};
        auto Face=[&](Z Q0,Z Q1,Z Hub,double Sign)
        {
            const int First=Mesh.Points.Num();
            P.Quad(Q0,Q1,Hub,Hub,C,Style,Glow);
            // A single planar projection for every triangle in a cap. The
            // tangent frame follows the same coordinates even on the reverse.
            for(int J=First;J<Mesh.Points.Num();++J)
            {
                const Z D=Mesh.Points[J]*.01-Origin;
                Mesh.UV[J]=Phase+V(D|Right,(D|Across)*Sign)/Period;
                Mesh.Tangents[J]=FProcMeshTangent(Right,false);
            }
        };
        Z Last=U;
        for(int I=1;I<=N;++I)
        {
            const Z Next=I==N?U:Rim(I*UE_TWO_PI/N);
            const Z A0=A+Last*R,A1=A+Next*R,B0=B+Last*EndR,B1=B+Next*EndR;
            const int First=Mesh.Points.Num();
            P.Quad(A0,A1,B1,B0,C,Style,Glow);
            for(int J=First;J<Mesh.Points.Num();++J)
            {
                const int K=J-First;
                const bool Far=K==1 || K==2;
                Mesh.UV[J]=V((I-1+int(Far))*Tiles/N,Start+(K<2?0.:Slant/Period));
                if(N>=12)
                {
                    const Z Arm=Far?Next:Last;
                    const Z Radial=Right*(Arm|U)+Across*(Arm|V0);
                    Mesh.Normals[J]=(Radial*Length+Axis*(R-EndR))/Slant;
                    Mesh.Tangents[J]=FProcMeshTangent(Z::CrossProduct(Axis,Radial),false);
                }
            }
            if(Cap){Face(B0,B1,B,1.);Face(A1,A0,A,-1.);}
            Last=Next;
        }
    }
    void Pipe(Z A,Z B,double R,uint32 C=Copper)const
    {
        const Z Out=(B-A).GetSafeNormal()*R*.31;
        Turn(A,B,R,R,C,12,2,0.,false);
        for(Z End:{A,B})Turn(End-Out,End+Out,1.32*R,1.32*R,Gold,12);
    }
    void Dial(Z Hub,double R,double Reading)const
    {
        const Z Front(0.,-R,0.);
        Turn(Hub-.17*Front,Hub+.084*Front,R,R*.956,Gold,40);
        Turn(Hub+.084*Front,Hub+.099*Front,.86*R,.86*R,Porcelain,40,2,.26);
        auto Mark=[&](double I,double Scale,double Lift)
        {
            const double T=(I-12.)*.192;
            return Hub+Z(FMath::Sin(T),0.,FMath::Cos(T))*Scale*R+Front*Lift;
        };
        for(int K=0;K<25;++K)
            P.Beam(Mark(K,.79,.11),Mark(K,K%3?.687:.54,.11),R*(K%3?.021:.044),K>19?0x962f1f:Coal,2);
        P.Beam(Mark(Reading,-.187,.138),Mark(Reading,.716,.138),R*.048,0x952f21,2);
        Turn(Hub+.092*Front,Hub+.208*Front,R*.105,R*.085,Coal);
    }
    #include "BoroughAtrium.inl"
    #include "BoroughCounterwork.inl"
    #include "BoroughStalls.inl"
    #include "BoroughHotel.inl"
    #include "BoroughAllotment.inl"
    // Frontage on the inward face of an existing tenancy wall. The deepest
    // relief projects 17 cm beyond the plaster, within the collision allowance.
    void TradeWall(int Kind,int S,double Edge,double Y,double H,uint32 Dye,int Trade,int Row)const
    {
        const double X=S*(Edge+.919);
        auto Bar=[&](double U,double High,double W,double Tall,uint32 C,int M=2,double G=0.)
        {P.Box(X+U,Y-.162,High,W,.041,Tall,C,M,G);};
        auto Name=[&](const TCHAR* Word,double High,double Size,int Face)
        {Type(P,Word,Face,X,Y-.231,High,1.425,Size,Porcelain,.28);};
        if(Kind==2)
        {
            // Pipe chase. Radial shut wheels and a separate copper bypass.
            P.Box(X,Y-.099,H*.5,1.52,.067,H,Coal,2);
            for(int I=-2;I<=2;++I)
            {
                const double U=X+I*.276;
                Pipe({U,Y-.164,.095},{U,Y-.164,H-.079},I==0?.086:.061,I%2?Copper:0x4e7771);
                for(double High:{.338,1.116,2.581,3.153})
                    Turn({U,Y-.164,High},{U,Y-.164,High+.093},.091,.091,Gold,10);
            }
            Turn({X,Y-.196,1.68},{X,Y-.257,1.68},.157,.137,Gold);
            auto Rim=[&](int K,double R)
            {return Z(X+R*FMath::Cos(K*UE_TWO_PI/28.),Y-.246,1.68+R*FMath::Sin(K*UE_TWO_PI/28.));};
            for(int K=0;K<28;++K)
            {
                P.Beam(Rim(K,.49),Rim(K+1,.49),.067,0xab3321,2);
                if(K%4==0)P.Beam(Rim(K,0),Rim(K,.49),.052,0xab3321,2);
            }
            P.Box(X,Y-.238,2.867,1.41,.064,.363,Coal,2);
            Type(P,S>0?TEXT("FEED"):TEXT("BLEED"),3,X,Y-.275,2.856,1.25,.249,Porcelain,.28);
            return;
        }
        if(Kind==5)
        {
            // Two embossed playbills in a bulb frame. The eclipse is a prop
            // from the lantern show pinned in front of the ochre backing.
            P.Box(X,Y-.094,1.969,1.674,.099,2.819,0x351b27,4);
            Bar(0,1.935,1.539,2.641,0x96402c,8);
            Name(S>0?TEXT("SALT MOON"):TEXT("THE VEIL"),2.807,.261,0);
            Name(S>0?TEXT("MATINEE"):TEXT("MIDNIGHT"),.985,.157,3);
            Turn({X,Y-.176,1.965},{X,Y-.202,1.965},.525,.522,0xfac579,48,2,.47);
            Turn({X+S*.139,Y-.206,2.045},{X+S*.139,Y-.219,2.045},.456,.456,0x2d2437,40);
            for(int T:{-1,1})
            {
                Bar(T*.739,1.94,.034,2.66,Gold);
                for(int K=0;K<11;++K)Turn({X+T*.741,Y-.186,.734+.241*K},{X+T*.741,Y-.228,.734+.241*K},.031,.024,Porcelain,8,3,1.55);
            }
            return;
        }
        if(Kind==4)
        {
            Bar(0,1.96,1.452,1.969,0x2c6869);
            Bar(0,2.205,1.273,1.27,Porcelain);
            P.Box(X,Y-.193,2.21,.292,.054,.988,0x997137,2);
            P.Box(X,Y-.197,2.21,.967,.063,.28,0x997137,2);
            Name(S>0?TEXT("SALTS"):TEXT("TRIAGE"),1.297,.226,3);
            return;
        }
        if(Kind==1)
        {
            // Strapped ceramic samples for the trade arcade. Shelves slide
            // into a lacquered vertical recess below the shop's guild name.
            const TCHAR* Guild[]={TEXT("GOODS"),TEXT("BOOKS"),TEXT("WICKS"),TEXT("TEA"),TEXT("SUNDRIES"),TEXT("DRY GOODS"),TEXT("TIDES"),TEXT("INK"),TEXT("READING"),TEXT("TOOLS"),TEXT("ATLAS"),TEXT("EDITIONS"),TEXT("GOODS"),TEXT("PAPER"),TEXT("LIBRARY"),TEXT("MAPS")};
            P.Box(X,Y-.101,1.854,1.562,.089,2.72,Dye,4);
            Name(Guild[Trade%16],2.862,.296,0);
            for(int K=0;K<3;++K)
            {
                const double Base=.741+.616*K;
                Bar(0,Base,1.414,.055,Gold);
                for(int J=-2;J<=2;++J)
                {
                    double U=X+J*.259;
                    const double Top=Base+.209+.047*((Trade+K+J+4)%5);
                    Turn({U,Y-.178,Base+.023},{U,Y-.178,Top},.064,.089,J%2?Porcelain:0x357276,10);
                    Turn({U,Y-.178,Top},{U,Y-.178,Top+.059},.09,.04,Gold,10);
                }
            }
            return;
        }
        if(Kind==6)
        {
            // Tied bolts hang in a staggered swatch book.
            const uint32 Cloth[]={0xb15329,0x264e5d,0xc69b44,0x7c3136,0xd6b36f};
            Bar(0,2.917,1.69,.079,Gold);
            for(int K=-2;K<=2;++K)
            {
                const double U=K*.313;
                const double Len=1.754+.169*((K+S+Row+4)%4);
                Bar(U,2.92-Len*.5,.304,Len,Cloth[(K+Trade+3)%5],8);
                for(double H0:{2.96-Len,3.013-Len})
                    P.Box(X+U,Y-.203,H0,.303,.022,.028,Gold,8);
            }
        }
    }
    // Fabric under the hard roof runs from a pair of wall rails to the line
    // of the central aisle. Keep a clear overhead gap above every lease.
    void Drapery(double X,double Y,double H,int S,double Reach,double Depth,uint32 C,bool Stripes)const
    {
        auto Pt=[&](int I,int J)
        {
            double L=I/12.,T=J/10.;
            return Z(X+S*Reach*L,Y+Depth*(T-.5),H-L*.374-.188*FMath::Sin(L*UE_DOUBLE_PI)+.052*FMath::Cos(10.*UE_DOUBLE_PI*T));
        };
        for(int J=0;J<10;++J)
        {
            const uint32 Tint=Stripes && J%2?Porcelain:C;
            for(int I=0;I<12;++I)
            {
                const Z A=Pt(I,J),B=Pt(I+1,J),D=Pt(I,J+1),E=Pt(I+1,J+1);
                P.Quad(A,B,E,D,Tint,8);P.Quad(D,E,B,A,Tint,8);
            }
            const Z A=Pt(12,J),B=Pt(12,J+1),Off(0,0,.143);
            P.Quad(A,B,B-Off,A-Off,Tint,8);P.Quad(A-Off,B-Off,B,A,Tint,8);
            P.Beam(A-Off,B-Off,.021,Gold,2);
        }
        for(int K:{0,12})Turn(Pt(K,0),Pt(K,10),.038,.038,Gold,10);
    }
    // A raised, glazed lantern over the borrowed-light well. Cut the flat
    // ceiling into four pieces. Both slopes meet at an independent ridge.
    void Lantern(double W,double D,double H,double X,double Y,double A,double B,uint32 Finish,bool Iron)const
    {
        const double E=W+.18, Front=Y-B,Rear=Y+B,Low=X-A,High=X+A;
        P.Box(0,(Front-.18)*.5,H+.08,E*2,Front+.18,.16,Finish,4);
        P.Box(0,(D+.18+Rear)*.5,H+.08,E*2,D+.18-Rear,.16,Finish,4);
        P.Box((Low-E)*.5,Y,H+.08,E+Low,B*2,.16,Finish,4);
        P.Box((E+High)*.5,Y,H+.08,E-High,B*2,.16,Finish,4);
        const double Rise=Iron?.79:.56;
        const int N=FMath::Max(3,int(B*2/.79));
        const uint32 Wood=Iron?Coal:0x654130;
        P.Box(X,Y,H+Rise+.15,.17,B*2+.28,.154,Wood,4);
        for(int S:{-1,1})
        {
            const double Edge=X+S*A;
            P.Box(Edge,Y,H-.045,.21,B*2+.33,.27,Wood,4);
            P.Box(Edge,Y,H-.192,.23,B*2+.34,.024,Gold,2);
            P.Box(X,Y+S*B,H-.055,A*2+.24,.197,.249,Wood,4);
            for(int I=0;I<=N;++I)
            {
                const double V0=Front+2*B*I/N,V1=Front+2*B*(I+1)/N;
                auto At=[&](double T,double Y0){return Z(X+T*S*A,Y0,H+.138+Rise*(1.-T));};
                P.Beam(At(0,V0),At(1,V0),.094,Wood,4);
                if(I==N)break;
                // Clockwise from below. Lower panes carry the amber mineral bloom.
                for(int J=0;J<3;++J)
                {
                    const double U0=J/3.,U1=(J+1)/3.;
                    const double C=S<0?V1:V0,F=S<0?V0:V1;
                    P.Quad(At(U0,C),At(U0,F),At(U1,F),At(U1,C),
                        J==2?0xdab784:S<0?0xa5c8d3:0xc8dfda,3,J==2?.41:S<0?.83:1.22);
                    P.Beam(At(U1,V0),At(U1,V1),.042,Coal,2);
                }
            }
            // Solid triangular end lights, with vertical reveal below.
            const double G=Y+S*B;
            const Z Peak(X,G,H+.138+Rise);
            P.Quad({X-S*A,G,H+.138},{X+S*A,G,H+.138},Peak,Peak,0x86a9a9,3,.48);
            P.Box(X,G,H+.09,2*A,.106,.19,Wood,4);
        }
    }
    // Deep sash with kiln-coloured lower lights. The parapets, chimneys and
    // ventilation line between glass and bars shift as the player moves.
    void Sash(int S,double W,double Y,double Span,int Seed,bool Factory,bool Outside)const
    {
        auto Box=[&](double In,double Offset,double H,double L,double T,double Rise,uint32 C,int M=2,double Glow=0.)
        {P.Box(S*(W-In),Y+Offset,H,L,T,Rise,C,M,Glow);};
        const double Back=Outside?-.57:.097;
        const double Face=Outside?.052:.182;
        const uint32 Trim=Factory?Coal:0x573926;
        Box(Back,0,2.135,.049,Span,1.894,0x9fc2ca,3,.54);
        Box(Back+.03,0,1.999,.02,Span,.97,0xe1c895,3,.48);
        if(Outside)
        {
            for(int T:{-1,1})Box(-.29,T*Span*.5,2.135,.63,.124,2.04,Trim,4);
            for(double H:{1.16,3.104})Box(-.29,0,H,.63,Span+.096,.106,Trim,4);
        }
        for(int J=-3;J<=3;++J)
        {
            const double U=J*Span/7.,H=.249+.08*((Seed+J*J+J+3)%6);
            const double In=Back+.067+(Outside?.079:.005)*(J&1);
            Box(In,U,1.203+H*.5,.019,Span/7.+.001,H,0x61767a,2,.17);
            if((J+Seed)%3==0)
                Box(In,U,1.207+H+.118,.016,.043,.236,0x586768,2,.17);
        }
        for(int T:{-1,1})
        {
            Box(Face,T*Span*.5,2.12,.093,.116,1.973,Trim,4);
            Box(Face,T*Span*.263,2.09,.054,.033,1.823,Coal);
        }
        Box(Face,0,2.12,.076,.064,1.936,Trim,4);
        for(double H:{1.215,1.93,2.635,3.04})Box(Face,0,H,.091,Span+.16,.068,Trim,4);
        Box(Face,0,1.156,.193,Span+.264,.086,Porcelain);
        for(int J=0;J<3+Seed%3;++J)
            Box(Face+.029,0,2.976-J*.086,.095,Span-.118,.037,Factory?0x556462:0xa87646,4);
    }
};
