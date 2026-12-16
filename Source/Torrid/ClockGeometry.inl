void FClockDrive::Build(ATidePawn* Pawn,UStaticMeshComponent* Body)
{
    using Lathe=FServiceChassis::FLathe;
    constexpr uint32 Gold=0xF2B34B,Oxide=0x293538,Red=0xB73418,Steel=0xDDE2DC;
    const Z X=Z::ForwardVector;
    for(int I=0;I<7;I++)
    {
        FBrick Blank;FPen Pen(Blank);
        auto Pin=[&](Z Point,double R,double L,uint32 Paint)
        {Lathe(Pen,Point,X,14).Solid(-L,L,R,Paint);};
        if(I<2)
        {
            const int Teeth=I?16:24;
            const double R=.005*Teeth;
            const uint32 Hue=I?Steel:Gold;
            Lathe Rim(Pen,Z::ZeroVector,X,Teeth*2);
            Rim.Turn(-.009,R-.011,.009,R-.011,Hue);
            Rim.Turn(.009,R-.011,.009,R-.028,Hue);
            Rim.Turn(.009,R-.028,-.009,R-.028,Hue);
            Rim.Turn(-.009,R-.028,-.009,R-.011,Hue);
            for(int T=0;T<Teeth;T++)
            {
                const double Angle=UE_TWO_PI*T/Teeth;
                const Z Ray(0,FMath::Cos(Angle),FMath::Sin(Angle)),Side=Z::CrossProduct(X,Ray);
                Pen.Prism(Ray*(R-.003),X*.008,Ray*.011,Side*.006,Hue,1,0.);
                if(T%4==0)Pen.Beam(Z::ZeroVector,Ray*(R-.021),.012,Hue);
            }
            Pin({},.022,.017,Oxide);Pin({-.019,0,0},.013,.006,Red);
            if(!I)Pin({-.018,.05,0},.009,.018,Steel);
        }
        else if(I==2)
        {
            Pen.Beam({0,0,0},{0,0,.20},.014,Steel);
            for(double H:{0.,.2}){Pin({0,0,H},.019,.012,Gold);Pin({-.014,0,H},.009,.004,Red);}
        }
        else if(I==3)
        {
            Pen.Box(.012,0,.054,.018,.034,.132,Gold,1);
            Pen.Box(.015,.08,.07,.021,.31,.015,Steel,1);
            for(int S:{-1,1})Pin({.014,.08+S*.146,.07},.018,.017,Gold);
        }
        else if(I>4)
        {
            Pen.Box(0,0,.51,.015,.015,1.,Steel,1);
            Pen.Box(0,0,.76,.022,.022,.44,Gold,1);
        }
        else
        {
            for(double Y:{-.08,.12})Pin({-.102,Y,.9},.018,.044,Oxide);
            for(double Y:{-.109,-.051})Pen.Box(-.162,Y,1.19,.03,.016,.23,Oxide,1);
            for(double H:{1.24,1.29})Pen.Box(-.18,-.08,H,.016,.085,.018,Gold,1);
            for(int S:{-1,1})
            {
                Pen.Beam({-.15,S*.229,1.18},{-.065,S*.416,.942},.019,Oxide);
                Pin({-.06,S*.416,.942},.03,.047,Steel);
            }
        }
        Pen.Finish(Pawn,V::ZeroVector);
        Piece[I]=Blank.Mesh;
        Piece[I]->AttachToComponent(Body,FAttachmentTransformRules::SnapToTargetIncludingScale);
        Piece[I]->SetVisibility(Body->IsVisible());
        Piece[I]->SetCullDistance(245.f);
    }
}
