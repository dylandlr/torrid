// Included inside VeyMetro after AshMarket.inl. One remnant of the buried orchard.
// Along follows the long straight edge shared by the apron and its western neighbour.
// The open edge itself remains the walking line from the tram.
struct FAshDrySite
{
    const V Origin=Landing(294,-1);
    const V Inland=(Survey(294,-1)-Survey(294,-2)).GetSafeNormal();
    const V Along=V(Inland.Y,-Inland.X);
    V At(double Run,double Bank)const {return Origin+Along*Run+Inland*Bank;}
};

static void AshDryView(V& Here,FRotator& Look,double Phase=0.)
{
    const FAshDrySite Site;
    const double T=FMath::Clamp(Phase,0.,1.);
    const double Blend=T*T*(3.-2.*T);
    Here=Site.At(3.56+1.22*Blend,3.51-.57*Blend);
    const V Focus=Site.At(7.38,2.52+.31*Blend);
    Look=Z(Focus-Here,Height(Focus)-Height(Here)+.68+.06*Blend-1.64).Rotation();
}

static void AshDry(FPen& P,int I,int J)
{
    if(I!=294 || J!=-1 || P.BlockData.LOD!=2 || !AshVisit())return;
    const FAshDrySite Site;
    const V SavedBase=P.Base, SavedAxis=P.XAxis;
    const double SavedAlt=P.Alt;
    const bool SavedContour=P.Contour;
    int32 Triangles=0, Loaded=0;
    auto Place=[&](const TCHAR* File,double Run,double Bank,double Turn,double Size,
                   double Sink,double Width,double Depth)
    {
        const V At=Site.At(Run,Bank);
        // The exporter centres XY, sets the lowest vertex at zero and faces -X.
        // AshAsset expects an absolute metre elevation. Embed the roots and the
        // underside of the rock below the local slope, never the entire patch.
        P.Basis(At,(-Site.Inland).GetRotated(Turn),Height(At)-Sink);
        if(!AshAsset(P,File,V(0.,0.),0.,Size))return false;
        Triangles+=P.LastExhibitTriangles;
        ++Loaded;
        if(Width>0.)P.Block(0.,0.,Width*Size,Depth*Size);
        return true;
    };

    // The split rock arrests the dune. Finer salt has settled behind it, where
    // the old tree roots and two small tufts still hold a little soil.
    const bool Stump=Place(TEXT("Commissions/S06.study"),7.73,2.84,-13.,.87,.087,1.18,1.06);
    const bool Rock=Place(TEXT("Commissions/S04.study"),7.09,1.81,14.,1.13,.079,1.14,.82);
    Place(TEXT("Commissions/S05.study"),6.32,3.96,38.,1.11,.029,0.,0.);
    Place(TEXT("Commissions/S04.study"),8.39,3.26,-112.,.46,.049,1.08,.79);
    Place(TEXT("Commissions/S05.study"),7.89,1.12,-77.,.85,.021,0.,0.);

    if(Stump || Rock)
    {
        P.Basis(Site.Origin,Site.Along,0.,true);
        // A wind-scoured crescent of basalt chips and salt spalls alongside
        // the root bowl. Each toe is buried and follows the local terrain.
        FRandomStream R(Key(I,J,2504));
        constexpr uint32 Tones[]={0x583f35,0x8a5339,0xd3a879,0x63483d,0xbca37c,0x443534};
        for(int K=0;K<37;++K)
        {
            const double A=R.FRandRange(-2.32f,1.91f);
            const double Rad=R.FRandRange(.71f,1.38f);
            const V Mid(7.29-.81*Rad*FMath::Cos(A),2.49+.92*Rad*FMath::Sin(A));
            const double W=R.FRandRange(.021f,.074f)*(K%8?1.:1.82);
            const V U=V(1,0).GetRotated(R.FRandRange(-37.f,56.f))*W;
            const V D=Left(U)*R.FRandRange(.43f,.89f);
            const Z Peak(Mid+U*.19,.011+W*.67);
            const V Corners[]={Mid-U-D*.21,Mid-U*.27-D,Mid+U,Mid+U*.09+D};
            const uint32 Tone=Tones[K%UE_ARRAY_COUNT(Tones)];
            for(int E=0;E<4;++E)
                P.Quad(Z(Corners[E],-.015),Z(Corners[(E+1)%4],-.015),Peak,Peak,Tone,6);
        }
        Triangles+=37*4;
    }
    P.Basis(SavedBase,SavedAxis,SavedAlt,SavedContour);
    UE_LOG(LogTemp,Display,TEXT("TORRID ASH DRY %d studies, %d triangles at %s"),Loaded,Triangles,*Site.At(7.48,2.86).ToString());
}
