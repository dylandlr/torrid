// Corridor fittings sit against the measured solid pier. Keep the swing,
// lamp and recall space at both jambs clear even on mirrored leases.
void Stall(int Kind,int Side,double Edge,double Lo,double Hi,int Lease,int Seed,uint32 Paint,FInside& Room)const
{
    const double Span=Hi-Lo;
    if(Span<.82)return;
    const double Y=(Hi+Lo)*.5;
    const double X=Side*(Edge-.46);
    const int Pattern=(Seed&15)+Lease*3;
    const double Width=FMath::Min(Span-.06,1.29);
    const double Depth=Kind==4?.51:.57;
    const uint32 Wood=0x593327, Oxide=0x253638,Paper=0xf1d596,Glass=0x64b9aa;
    auto Piece=[&](double U,double V,double H,double A,double B,double C,uint32 Colour,int M=4,double Glow=0.)
    { P.Box(X+U,Y+V,H,A,B,C,Colour,M,Glow); };
    auto Spun=[&](double U,double V,double Base,double Tall,double R0,double R1,uint32 Tint,int M=1)
    {Turn({X+U,Y+V,Base},{X+U,Y+V,Base+Tall},R0,R1,Tint,10,M);};
    Room.Block(X,Y,Depth,Width);
    // Continuous stepped shadow under the cabinet. Recess the timber body
    // inside the rolled edging. The ends face patrons entering the arcade.
    Piece(0,0,.052,Depth-.06,Width-.081,.104,0x251e1b);
    Piece(0,0,.482,Depth-.036,Width-.048,.769,Kind==1?Wood:Paint);
    Piece(0,0,.143,Depth,Width,.042,Oxide,1);
    Piece(0,0,.862,Depth,Width,.064,Kind==4?Porcelain:Wood,Kind==4?2:4);
    Piece(0,0,.820,Depth-.01,Width-.01,.021,Gold,1);
    for(int T:{-1,1})
    {
        Piece(0,T*(Width*.5-.021),.482,Depth-.132,.027,.53,Oxide);
        Piece(0,T*(Width*.5-.007),.482,Depth-.176,.012,.474,Kind==4?Porcelain:Paint);
        for(int Pin:{-1,1})Piece(Pin*(Depth*.5-.062),T*(Width*.5-.016),.49,.028,.028,.622,Gold,1);
    }
    for(int Drawer=0;Drawer<3;++Drawer)
    {
        const double H=.277+.209*Drawer;
        Piece(-Side*(Depth*.5-.013),0,H,.026,Width-.122,.179,Kind==2?Oxide:Wood,Kind==2?1:4);
        Piece(-Side*(Depth*.5+.012),0,H+.031,.037,.147,.028,Gold,1);
    }
    // The return side holds used equipment and outgoing stock.
    if(Kind==4 && (Side>0)==(Lease<=2))
    {
        // Folded linen and a wall-side enamel sterilizer.
        const double V=.204*Width;
        Spun(0,V,.894,.051,.153,.162,Oxide);
        Spun(0,V,.945,.351,.157,.154,Porcelain,2);
        Spun(0,V,1.296,.079,.169,.068,Paint,2);
        Spun(0,V,1.375,.052,.031,.042,Gold);
        Spun(0,V,1.107,.033,.159,.159,Copper);
        for(int K=0;K<4;++K)
        {
            Piece((K%2)*.013,-V,.926+.064*K,.315,.307,.063,K%3?0xd4c49e:0x659c96,8);
            Piece(.071,-V,.927+.064*K,.028,.311,.064,Paint,8);
        }
        return;
    }
    if(Kind==5 && Side>0)
    {
        // Two tall ticket reels and hand-cranked punch, facing the lobby.
        Piece(0,0,1.097,.25,.317,.404,Oxide,1);
        Piece(0,0,1.308,.298,.366,.047,Copper,1);
        Piece(0,-.178,1.117,.19,.053,.097,Porcelain,8);
        for(int K:{-1,1})
        {
            const double U=X+.117*K;
            const double H=1.477+.085*K;
            P.Beam({X,Y,1.292},{U,Y,H},.043,Gold,1);
            Turn({U,Y-.097,H},{U,Y+.097,H},.125,.125,K>0?Paper:0x9d4231,18,8);
            for(int End:{-1,1})
                Turn({U,Y+End*.098,H},{U,Y+End*.112,H},.143,.143,Gold,18);
            Turn({U,Y-.113,H},{U,Y-.157,H},.049,.039,Oxide);
        }
        P.Beam({X+.134,Y,1.103},{X+.217,Y,1.235},.029,Copper,1);
        P.Beam({X+.217,Y,1.235},{X+.217,Y-.148,1.235},.047,Wood,4);
        return;
    }
    if(Kind==2 && Side<0)
    {
        // Reclamation rack. Nested brass couplings and a pair of tapered filters.
        for(int K:{-1,1})
        {
            const double V=K*Width*.235;
            const double H=1.317+.189*K;
            Spun(0,V,.894,H-.894,.146,.108,Oxide);
            Spun(0,V,H,.101,.111,.047,Copper);
            for(int L=0;L<3;++L)Spun(0,V,.916+L*.074,.046,.157,.157,Gold);
            Spun(0,V,H+.101,.129,.039,.039,Gold);
        }
        return;
    }
    if(Kind==4)
    {
        // Mobile dispensing bench. Graduated amber jars, ceramic labels,
        // cork stoppers and a cyan pharmacy lamp on its own cast upright.
        for(int J=0;J<6;++J)
        {
            const double U=J%2?.096:-.096, V=(J/2-1)*Width*.247;
            const double Size=.12+.041*((J+Pattern)%4),Radius=.056+.009*(J%3);
            const uint32 Tint=J%3==0?0x864421:J%3==1?0x205658:0x426f55;
            Spun(U,V,.894,Size,Radius,Radius,Tint,2);
            Spun(U,V,.894+Size,.052,Radius,.031,Tint,2);
            Spun(U,V,.946+Size,.052,.031,.029,Wood,4);
            Spun(U,V,.915,Size*.57,Radius+.002,Radius+.002,Paper,0);
        }
        const double Pole=.187*Side;
        Spun(Pole,Width*.42,.894,1.041,.018,.019,Gold);
        Piece(Pole,0,1.922,.033,Width*.87,.035,Gold,1);
        Piece(Pole,0,1.884,.106,Width*.721,.056,Oxide,1);
        Piece(Pole,0,1.849,.085,Width*.678,.021,Glass,3,1.17);
        Piece(0,-Width*.5-.017,.495,.209,.016,.057,0x973826,2);
        Piece(0,-Width*.5-.017,.495,.059,.018,.214,0x973826,2);
    }
    else if(Kind==2)
    {
        // Drain separator fed by the overhead steam return.
        Spun(0,0,.894,.142,.221,.173,Oxide);
        Spun(0,0,1.036,.621,.172,.172,Copper);
        Spun(0,0,1.657,.119,.172,.071,Gold);
        for(int J=0;J<6;++J)Spun(0,0,1.079+J*.092,.029,.206,.206,Oxide);
        Pipe({X,Y,1.771},{X,Y,3.918},.051);
        Dial({X,Y-.189,1.485},.178,5.+Pattern%15);
        Pipe({X-Side*.196,Y,.908},{X-Side*.196,Y,1.864},.022);
        P.Beam({X-Side*.196,Y,1.864},{X,Y,1.864},.041,Copper,1);
    }
    else if(Kind==5)
    {
        // A lantern cabinet showing the eclipse through a perforated wheel.
        Piece(0,0,1.259,.432,Width-.131,.73,0x421e29,8);
        Piece(0,0,1.645,.47,Width-.076,.046,Gold,1);
        const double Face=Y-Width*.5+.056;
        Turn({X,Face,1.31},{X,Face-.034,1.31},.189,.181,Gold,24);
        Turn({X,Face-.034,1.31},{X,Face-.043,1.31},.154,.154,0xffbe70,24,3,1.05);
        Turn({X+Side*.039,Face-.044,1.344},{X+Side*.039,Face-.052,1.344},.123,.123,0x492134,24,8);
        for(int J=0;J<5;++J)Piece((J-2)*.069,-Width*.5+.052,1.017,.036,.036,.091,Gold,1);
        Spun(0,0,1.668,.188,.153,.046,Oxide);
        Spun(0,0,1.853,.054,.063,.067,Gold);
    }
    else if(Kind==6)
    {
        // Sloping produce bins. Alternate heaped dates with tall cloth rolls.
        if(Pattern%2)
        {
            const uint32 Rolls[]={0x963728,0xe5ba78,0x34756d,0xaa6a2b};
            for(int J=0;J<6;++J)
            {
                const double U=J%2?.109:-.109,V=(J/2-1)*Width*.267;
                const double H=.434+((Pattern+J*3)%7)*.104;
                Spun(U,V,.894,H,.096,.096,Rolls[(Pattern+J)%4],8);
                Spun(U,V,1.013,.047,.099,.099,Paper,8);
                Spun(U,V,.894+H,.014,.043,.043,Wood,4);
            }
        }
        else for(int Tier=0;Tier<2;++Tier)
        {
            const double U=Side*(Tier?.127:-.127),Bottom=.894+Tier*.217;
            Piece(U,0,(.894+Bottom)*.5+.048,.249,Width-.07,Bottom-.894+.096,Wood);
            for(int T:{-1,1})Piece(U+T*.122,0,Bottom+.086,.023,Width-.035,.105,0xb57440);
            for(int J=0;J<6;++J)
            {
                double V=(J-2.5)*(Width-.09)/6.;
                Spun(U,V,Bottom+.087,.077,.046,.061,Tier?0x8f3424:0xc26a22,0);
                Spun(U,V,Bottom+.164,.044,.061,.019,Tier?0xb35226:0xf0a634,0);
            }
        }
    }
    else
    {
        // Printed ephemera in staggered pigeonholes, with gilt spine bands.
        for(int T:{-1,1})Piece(.171*Side,T*(Width*.5-.049),1.277,.046,.06,.775,Wood);
        for(int Shelf=0;Shelf<3;++Shelf)
        {
            const double U=Side*(Shelf*.113-.111),H=.904+Shelf*.212;
            Piece(U,0,H,.27,Width-.087,.041,Wood);
            Piece(U-.129*Side,0,H+.047,.031,Width-.084,.044,Gold,1);
            const int N=int((Width-.169)/.069);
            const uint32 Cloth[]={0x5f2930,0x375b5e,0x8d5131,0x605440,0xb7814a};
            for(int J=0;J<N;++J)
            {
                const double V=.069*(J-(N-1)*.5),Tall=.156+.012*((J+Pattern+Shelf*3)%6);
                Piece(U,V,H+.021+Tall*.5,.175,.064,Tall,Cloth[(Pattern+Shelf+J)%5],8);
                Piece(U,V,H+Tall-.006,.181,.065,.012,Paper,2);
            }
        }
    }
}

// A house water meter, bundle of pneumatic slips or guest keys, placed on
// the front corner of the existing counter without extending its footprint.
void Dispatch(int Kind,double X,double Y,uint32 Paint)const
{
    X+=Kind==0?1.23:-1.238;
    Y-=.312;
    constexpr double Base=1.167;
    P.Box(X,Y,Base+.027,.459,.276,.054,Coal,4);
    if(Kind==0)
    {
        Turn({X,Y,Base+.054},{X,Y,Base+.204},.123,.086,Copper);
        Dial({X,Y,Base+.374},.207,17.);
        return;
    }
    if(Kind==3)
    {
        for(int J=-1;J<=1;++J)
        {
            const double U=X+.139*J,H=Base+.28+.053*J;
            Turn({U,Y,Base+.054},{U,Y,H},.058,.058,J?Copper:Paint,12);
            Turn({U,Y,H},{U,Y,H+.042},.063,.063,Gold,12);
            P.Box(U,Y-.054,H-.069,.066,.013,.074,Porcelain,8);
        }
        return;
    }
    for(int K:{-1,1})P.Box(X+.191*K,Y,1.466,.024,.032,.522,Gold,1);
    P.Box(X,Y,1.734,.448,.037,.042,Copper,1);
    for(int J=-2;J<=2;++J)if(J!=1)
    {
        const double U=X+J*.074;
        P.Box(U,Y,1.667,.009,.009,.104,Gold,1);
        P.Box(U,Y,1.588,.058,.025,.082,J?Paint:Porcelain,2);
        P.Box(U,Y,1.49,.016,.021,.116,Gold,1);
        P.Box(U+.014,Y,1.451,.036,.017,.028,Gold,1);
    }
}

