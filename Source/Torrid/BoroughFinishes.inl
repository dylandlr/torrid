// Close-range work for FKerbDetail. Only the parent Kerb() call builds the
// roadbed. All measurements are local metres. The service side is negative Y.
// Keep decoration on an independent stream so trading posts, crossing poles,
// pedestrian routes and existing collision hashes survive a resurvey.
    void Brace(FVector A,FVector B,double Width,uint32 Tone,int Finish=7)
    {
        P.Beam(A,B,Width,Tone,Finish);
    }

    void Roadbed(double L,double Road,double Walk,int Rank,bool Crossing)
    {
        const double A=-L*.5+.014,B=-A;
        const int JointCount=FMath::Clamp(FMath::RoundToInt(L/1.19),5,14);
        const double Pitch=(B-A)/JointCount;
        // Approximate local quarry catchments. The exposed aggregate shifts by
        // neighbourhood rather than changing colour every eleven metres.
        const int District=Key(FMath::FloorToInt(P.Base.X/228.),FMath::FloorToInt(P.Base.Y/228.),291);
        constexpr uint32 Stone[][4]={
            {0xa87c5d,0xad8769,0xb38a62,0x997051}, {0x947360,0x9c7861,0x987667,0x856452},
            {0x99836b,0xa38c6e,0xa28b71,0x8a7563}, {0xaf815d,0xb88761,0xb38362,0x956b51},
            {0x937962,0x9b7f67,0x9c856e,0x8a685a}};
        const uint32* Cut=Stone[District%5];
        FRandomStream Wear(int32(Mark&0x7fffffffu));
        const double End=Walk-.047;
        const int Rows=Walk<2.35?2:Walk<3.5?3:4;
        const double Depth=(End-.246)/Rows;
        for(int Row=0;Row<Rows;++Row)
        {
            const double Low=.246+Depth*Row;
            const double Span=Pitch*(Row==0?1.:1.31);
            double U=A;
            for(int J=0;J<=JointCount+1 && U<B-.008;++J)
            {
                double V1=U+Span*((J==0 && Row%2)?.52:1.+.211*(Wear.FRand()-.5));
                if(V1>B-.32)V1=B;
                const double Z0=.155+.003*Wear.FRand();
                const double High=Low+Depth-.021;
                const uint32 Tone=Cut[Wear.RandRange(0,11)%4];
                Tile((U+V1)*.5,(Low+High)*.5,Z0,V1-U-.019,High-Low,Tone,10);
                // A single pale cut on the traffic side of occasional flagstones.
                if(Wear.FRand()<.11f)
                {
                    const double Scar=(V1-U)*.37;
                    P.Quad({U+.014,Low,Z0+.002},{U+Scar,Low,Z0+.002},
                           {U+.034,Low+.054,Z0+.002},{U+.034,Low+.054,Z0+.002},0xc4a480,7);
                }
                U=V1;
            }
        }
        // Three surfaces per kerbstone. Rounded shoulders catch the low sun
        // and the battered apron slopes down into a darker open channel.
        const bool Plain=KerbPlain(P.Base);   // the tiled granite reads as plaid along Hall Lane
        for(int J=0;J<JointCount;++J)
        {
            double L0=A+Pitch*J+.011,R0=L0+Pitch-.022;
            const uint32 Edge=J%4==0?0xbba384:0xb09879;
            P.Quad({L0,-.015,.108},{R0,-.015,.108},{R0,.042,.158},{L0,.042,.158},Plain?0x8A8272:Edge,Plain?0:7);
            P.Quad({L0,.042,.158},{R0,.042,.158},{R0,.233,.158},{L0,.233,.158},Plain?0x8F8776:0xae9576,Plain?0:7);
            P.Quad({L0,-.196,.012},{R0,-.196,.012},{R0,-.009,.061},{L0,-.009,.061},
                   Plain?0x605246:J%3?0x766253:0x685a50,Plain?9:7);
        }
        // Interrupted wheel wear, tarred seams and patches of windblown dust.
        // Each panel owns only its half of the carriageway. No road crown step.
        double Track=FMath::Min(Road*.81,Rank>1?1.737:1.036);
        for(int J=0;J<3 && !Plain;++J)      // their straight edges show on Hall Lane; LaneFloor lays its own dirt
        {
            const double U=A+(B-A)*J/3.,T=A+(B-A)*(J+1)/3.;
            const double V0=-Track+.084*(Wear.FRand()-.5);
            double W=.062+.133*Wear.FRand();
            P.Quad({U,V0-W,.009},{T-.089,V0-.027-W*.71,.009},{T-.015,V0+.061,.009},
                   {U+.04,V0+.047,.009},J==1?0x514842:0x4c4440,6);
            if(Wear.FRand()<.64f)
            {
                const double Y=Rank?-.686:-.323;
                const double Run=.087+.369*Wear.FRand();
                P.Quad({U,Y-.043,.015},{T-.19,Y-Run,.014},{T,Y-.013,.016},
                       {U+.253,Y-.005,.014},J%2?0x805c42:0x745742,6);
                P.Quad({T-.73,Y-Run*.86,.016},{T-.19,Y-Run,.016},
                       {T-.094,Y-.044,.017},{T-.094,Y-.044,.017},0x967452,6);
            }
        }
        if(!Crossing && (Mark%5)==1)
        {
            // A patch over a lifted line, with three rusted iron dogs.
            const double U=L*.203;
            Tile(U,-Track,.018,1.617,.684,Plain?0x564A3F:0x433e39,Plain?9:6);
            Tile(U-.018,-Track,.022,1.542,.616,Plain?0x5F5246:0x62564a,Plain?9:7);
            for(int J=-1;J<=1;++J)
                Tile(U+.536*J,-Track-.306,.024,.035,.14,0x9f7046,7);
        }
    }

    void Sump(double X)
    {
        // Ribbed casting over the old sump with two bolted ears, dark slots
        // and one interrupted runnel of crystallised salts at the downhill end.
        Tile(X,-.189,.026,1.116,.365,0x211f20,1);
        Tile(X,-.198,.029,.891,.293,0x111a1f,1);
        for(int I=-4;I<=4;++I)
        {
            const double U=X+I*.106;
            P.Quad({U-.027,-.351,.038},{U+.027,-.351,.038},
                   {U+.027,-.042,.067},{U-.027,-.042,.067},I%4==0?0x906f51:0x4b5652,1);
            P.Quad({U+.027,-.351,.027},{U+.027,-.042,.027},
                   {U+.027,-.042,.067},{U+.027,-.351,.038},Dark,1);
            P.Quad({U-.027,-.351,.038},{U-.027,-.042,.067},
                   {U-.027,-.042,.027},{U-.027,-.351,.027},Dark,1);
        }
        Tile(X,-.352,.043,1.056,.044,0x725d48,1);
        Tile(X,-.042,.067,1.047,.041,Iron,1);
        for(double S:{-1.,1.})
        {
            Tile(X+.497*S,-.192,.038,.089,.281,0x575953,1);
            Tile(X+.497*S,-.193,.041,.041,.044,Brass,1);
        }
        if((Mark&7u)<3)
        {
            double U=X+((Mark&8u)?-.59:.59);
            P.Quad({U-.17,-.324,.034},{U+.029,-.337,.037},{U+.114,-.185,.039},
                   {U-.077,-.119,.049},0xb9a682,6);
            P.Quad({U-.13,-.31,.037},{U+.011,-.326,.039},{U+.086,-.194,.041},
                   {U-.057,-.142,.051},0x5c4d40,1);
        }
    }

    void Standard(double X,double Y,double H,double Reach,int Rank)
    {
        const double Vane=Y-Reach;
        const int Type=int((Mark>>7)%4u);
        const uint32 Patina=Rank>1?0x39736d:Enamel;
        const uint32 Light=Type==3?0x93c2ac:Lamp;
        // A maintenance return descends the lee of the pole. All new
        // silhouette changes below 2.3 m remain inside the old post footprint.
        P.Box(X+.074,Y,.5*H,.035,.057,H-.07,0xa06545,7);
        for(const double T:{.94,1.13,H-1.133})Flare(X,Y,T,T+.071,.099,.096,Brass,0,6);
        if(Type==0)
        {
            // Low, wide cap preventing glare on the upper canal.
            Flare(X,Vane,H-.350,H-.076,.417,.048,Patina);
            Flare(X,Vane,H-.402,H-.344,.424,.411,Brass);
            Flare(X,Vane,H-.79,H-.395,.161,.244,Light,1.48);
            Flare(X,Vane,H-.934,H-.788,.014,.199,Brass);
            for(double S:{-1.,1.})
                Brace({X+S*.19,Vane,H-.806},{X+S*.266,Vane,H-.371},.035,Iron);
        }
        else if(Type==1)
        {
            // Folded rectangular shop lamp, barred at the corners.
            P.Box(X,Vane,H-.19,.423,.328,.174,Patina,7);
            P.Box(X,Vane,H-.581,.318,.194,.623,Light,2,1.39);
            P.Box(X,Vane,H-.928,.408,.287,.083,Brass,7);
            for(double S:{-1.,1.})P.Box(X+.179*S,Vane,H-.581,.043,.224,.682,Iron,7);
            for(int I=0;I<2;++I)P.Box(X,Vane,H-.441-I*.239,.369,.216,.022,Brass,7);
            Flare(X,Vane,H-1.133,H-.962,.026,.132,Patina);
        }
        else if(Type==2)
        {
            // Two staggered globes wired to one ceramic cleat.
            P.Box(X,Vane,H-.161,.83,.121,.107,Patina,7);
            for(const double S:{-1.,1.})
            {
                double A=X+.33*S,Cap=H-(S>0?.368:.58);
                Brace({A,Vane,H-.163},{A,Vane,Cap},.052,Brass);
                Flare(A,Vane,Cap-.117,Cap,.215,.071,Iron);
                Flare(A,Vane,Cap-.349,Cap-.116,.186,.173,Light,1.39);
                Flare(A,Vane,Cap-.481,Cap-.347,.051,.19,Light,.86);
                Flare(A,Vane,Cap-.533,Cap-.481,.029,.075,Brass);
            }
        }
        else
        {
            // Condensate inspectors mark the pipe return with green opal.
            Flare(X,Vane,H-.261,H-.073,.273,.051,Patina);
            Flare(X,Vane,H-.735,H-.255,.293,.154,Light,1.14,8);
            Flare(X,Vane,H-1.025,H-.736,.058,.294,Light,.93,8);
            Flare(X,Vane,H-.754,H-.709,.327,.316,Brass,0,8);
            Flare(X,Vane,H-1.164,H-1.023,.017,.092,Brass);
            Brace({X,Vane,H-.251},{X,Y,H-1.27},.041,Patina);
        }
    }

    // Only the existing cart bed and hatch ledge receive stock. Keep boxes and
    // spouts inside those bounds. The long pipe, scale and lamp never cross a door.
    void Stock(double X,double H,int Bay)
    {
        const int Trade=int((Mark>>11)%4u);
        const uint32 Glaze=(Mark&16u)?0x3e786d:0x825047;
        constexpr uint32 Paper=0xe8c797, Cork=0x9e6e40, Tea=0x783e26;
        if(Trade==0)
        {
            // Red ticketed parcels. Fibre bands turn over the leading edge.
            P.Box(X,.601,1.014+H*.5,.527,.616,H,Bay==1?0xaa7948:0xb5a07b,4);
            for(double S:{-1.,1.})
            {
                double U=X+S*.156;
                Tile(U,.601,1.018+H,.019,.609,Tea,4);
                P.Face(U,.289,1.014+H*.5,.019,H,Tea,4);
            }
            P.Face(X,.286,1.014+H*.5,.196,H*.57,Paper,0);
            P.Face(X-.039,.282,1.014+H*.5,.061,.052,0x953c2f,7);
        }
        else if(Trade==1)
        {
            // Covered ceramic measures, capped with cork for the dust.
            for(int J=0;J<2;++J)
            {
                double A=X+(J?.129:-.129),B=J?.726:.476;
                double Top=1.054+H+.089*(1-J);
                const uint32 C=J?Glaze:0xa66a46;
                Flare(A,B,1.004,Top-.121,.088,.124,C);
                Flare(A,B,Top-.123,Top-.039,.126,.057,C);
                Flare(A,B,Top-.039,Top+.048,.058,.057,Brass);
                Flare(A,B,Top+.048,Top+.082,.057,0.,Cork);
                P.Face(A,B-.128,1.006+(Top-1.13)*.57,.099,.072,Paper);
            }
        }
        else if(Trade==2)
        {
            // Slatted fruit trays. Dried peel, wrinkled oranges and one empty cell.
            P.Box(X,.601,1.052,.532,.62,.122,Timber,4);
            for(int J=0;J<6;++J)
            {
                if(J==Bay+1)continue;
                const double U=X+(J%2?.108:-.108),V0=.399+(J/2)*.188;
                const uint32 C=(J+Bay)%3?0xc87734:0x9b462c;
                Flare(U,V0,1.11,1.162,.066,.096,C,0,5);
                Flare(U,V0,1.161,1.232,.096,.008,C,0,5);
            }
            P.Face(X,.282,1.061,.216,.062,Paper);
        }
        else
        {
            // A cloth mender with an assortment of wound spools and ribbon cards.
            for(int J=0;J<2;++J)
            {
                double U=X+(J?.124:-.124),B=J?.716:.464;
                const uint32 Dye[]={0xac4535,0xd5ac63,0x45716a,0xe1c698,0x62465a,0x406073};
                double Top=1.092+H-J*.082;
                Flare(U,B,1.01,Top,.121,.121,Dye[2*Bay+J]);
                Flare(U,B,Top-.031,Top+.01,.133,.133,Timber);
                Flare(U,B,Top+.01,Top+.019,.133,0.,Cork);
                Flare(U,B,Top+.016,Top+.04,.046,0.,Dark);
                P.Face(U,B-.124,1.052,.099,.053,Paper);
            }
        }
    }
    void Counter(double U,bool Covered)
    {
        constexpr uint32 Glint=0xe2b166;
        for(int J=-1;J<=1;++J)
        {
            const double X=U+.593*J,B=.214,Z0=.864;
            P.Face(X,B-.034,Z0,.514,.218,Timber,4);
            P.Face(X,B-.04,Z0,.477,.174,0xead4a2,0);
            for(int N=0;N<=J+1;++N)
                P.Face(X+(N-(J+1)*.5)*.067,B-.044,Z0,.039,.087,0x75352b,7);
        }
        P.Box(U,.216,1.067,2.034,.073,.067,Glint,4);
        if(!Covered)return;
        // The weight arm is hung from the parasol spindle above the jars.
        P.Box(U+.347,.611,2.187,.743,.048,.047,Brass,7);
        P.Box(U+.662,.61,2.076,.026,.026,.214,Iron,7);
        Brace({U+.662,.609,1.984},{U+.463,.612,1.759},.016,Iron);
        Brace({U+.662,.609,1.984},{U+.861,.612,1.759},.016,Iron);
        Flare(U+.662,.611,1.679,1.762,.069,.211,Brass,0,8);
        Flare(U+.662,.611,1.762,1.771,.213,0.,0x614334,0,8);
    }

    void IssueDesk(double X)
    {
        // Raised slats, a punched return book and clipped red thread. Back face
        // of the rain office is also legible from the inhabited side of the street.
        constexpr uint32 Paper=0xe5c697;
        auto Back=[&](double U,double Y,double H,double W,double D,uint32 C)
        {
            P.Quad({U+.5*W,Y,H-.5*D},{U-.5*W,Y,H-.5*D},{U-.5*W,Y,H+.5*D},{U+.5*W,Y,H+.5*D},C,7);
        };
        Back(X,.891,.785,.792,.571,Timber);
        Back(X,.897,.785,.723,.507,Enamel);
        for(int J=-2;J<=2;++J)Back(X,.901,.778+.079*J,.543,.028,Dark);
        Back(X,.776,1.837,.783,.632,Brass);
        Back(X,.783,1.837,.734,.589,0x25434b);
        for(int J=-1;J<=1;++J)
        {
            const double U=X+J*.211;
            Back(U,.788,1.82,.139,.426,J==0?Paper:0xb88554);
            Back(U,.792,1.837,.037,.314,J==0?0x823f30:Dark);
        }
        double X0=X+.226;
        for(int J=0;J<3;++J)
        {
            double Z0=1.229+J*.041;
            P.Box(X0-.013*J,.451,Z0,.263,.328,.037,J==1?0xdbbc83:Paper,0);
            P.Face(X0-.013*J,.284,Z0,.037,.038,0x9c4436,7);
        }
        Tile(X0-.023,.444,1.331,.033,.321,0x9c4436,7);
        // A short copper drain on the end upright, returning roof run-off.
        P.Box(X-.504,.723,1.729,.041,.061,1.071,0xa86b47,7);
        P.Box(X-.491,.701,1.336,.093,.105,.031,Brass,7);
    }

    void GaugePanel(double X)
    {
        // Scratched porcelain dial and offset locking pins on a pump cabinet.
        const double A=X+.234;
        for(int J=0;J<12;++J)
        {
            const double T=J*.523598775598,V1=T+.523598775598;
            auto FacePoint=[&](double Angle,double Radius,double Y)
            {
                return FVector(A+Radius*FMath::Cos(Angle),Y,.976+Radius*FMath::Sin(Angle));
            };
            const FVector C=FacePoint(T,.13,.134),D=FacePoint(V1,.13,.134);
            P.Quad({A,.134,.976},C,D,D,0xe1c69a,0);
            P.Quad(C,FacePoint(T,.166,.162),FacePoint(V1,.166,.162),D,Brass,7);
            if(J<7)P.Face(A+.106*FMath::Cos(T),.13,.976+.106*FMath::Sin(T),.009,.022,Dark,7);
        }
        Brace({A,.119,.976},{A+((Mark&1u)?.067:-.067),.119,1.047},.013,0x963926);
        P.Face(A,.106,.976,.027,.03,Iron,7);
        for(int J=0;J<4;++J)
        {
            const double U=X+(J%2?.409:-.409);
            P.Face(U,.159,J/2?.736:1.192,.027,.027,Brass,7);
        }
    }
