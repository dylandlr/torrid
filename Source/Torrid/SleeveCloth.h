#pragma once

// The sleeve of the first-person arms as cloth, all of it from the shoulder to the hem. It hangs on the arm,
// creases in the elbow, gathers at the wrist and trails behind a quick move. The strapped bracer is part of
// the same cloth: stiffer, and held to the arm by springs, so that it bends, twists and slips a little.
// Plain C++ with no engine types, so Tools/test_sleeve_cloth.py can compile it anywhere, the
// asset is built from this same shape, and the Blender previews are driven by this same code.
//
// Space is the arm mesh's own, in centimetres, before the hands are drawn smaller. A place on the
// arm is S, the distance along its middle line from the elbow, positive toward the hand, and an
// angle around it: 0 on the palm side, where the elbow creases. The reasons for the numbers are
// in Docs/SleeveCloth.md.
#include <cmath>
#include <cstdint>
#include <cstring>

namespace SleeveCloth
{
    struct V
    {
        double X=0,Y=0,Z=0;
        V operator+(const V& B)const{return {X+B.X,Y+B.Y,Z+B.Z};}
        V operator-(const V& B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
        V operator*(double K)const{return {X*K,Y*K,Z*K};}
    };
    // Asked of the bits: a build with fast maths may take std::isfinite for granted.
    inline bool Real(double A){std::uint64_t B;std::memcpy(&B,&A,sizeof B);return ((B>>52)&0x7ff)!=0x7ff;}
    inline bool Real(const V& A){return Real(A.X)&&Real(A.Y)&&Real(A.Z);}
    inline double Dot(const V& A,const V& B){return A.X*B.X+A.Y*B.Y+A.Z*B.Z;}
    inline V Cross(const V& A,const V& B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    inline double Size(const V& A){return std::sqrt(Dot(A,A));}
    inline V Unit(const V& A){const double L=Size(A);return L>1e-9?A*(1/L):V{0,0,0};}
    struct Q
    {
        double X=0,Y=0,Z=0,W=1;
        Q operator*(const Q& B)const{return {W*B.X+X*B.W+Y*B.Z-Z*B.Y,W*B.Y-X*B.Z+Y*B.W+Z*B.X,W*B.Z+X*B.Y-Y*B.X+Z*B.W,W*B.W-X*B.X-Y*B.Y-Z*B.Z};}
        Q Back()const{return {-X,-Y,-Z,W};}
        V Turn(const V& P)const{const V U{X,Y,Z},T=Cross(U,P)*2;return P+T*W+Cross(U,T);}
    };
    inline bool Real(const Q& A){return Real(A.X)&&Real(A.Y)&&Real(A.Z)&&Real(A.W);}
    inline Q Unit(const Q& A){const double L=std::sqrt(A.X*A.X+A.Y*A.Y+A.Z*A.Z+A.W*A.W);return L>1e-9?Q{A.X/L,A.Y/L,A.Z/L,A.W/L}:Q{};}
    // The short way round, at an even rate.
    inline Q Slerp(const Q& A,Q B,double K)
    {
        double D=A.X*B.X+A.Y*B.Y+A.Z*B.Z+A.W*B.W;
        if(D<0){B={-B.X,-B.Y,-B.Z,-B.W};D=-D;}
        double Ka=1-K,Kb=K;
        if(D<.9995){const double T=std::acos(D),S=std::sin(T);Ka=std::sin(Ka*T)/S;Kb=std::sin(Kb*T)/S;}
        return Unit(Q{A.X*Ka+B.X*Kb,A.Y*Ka+B.Y*Kb,A.Z*Ka+B.Z*Kb,A.W*Ka+B.W*Kb});
    }
    inline double Clamp(double A,double Lo,double Hi){return A<Lo?Lo:A>Hi?Hi:A;}
    inline double Smooth(double A,double B,double X){X=Clamp((X-A)/(B-A),0,1);return X*X*(3-2*X);}

    struct FBone{V At;Q Turn;};
    enum EBone{Upper,Lower,TwistA,TwistB,Hand,Bones};
    struct FArm{FBone B[Bones];};

    // ---- The shape: a bare arm, and the sleeve that hangs on it ----
    constexpr double Pi=3.14159265358979323846;
    constexpr double Fillet=6.5;   // cm, how tightly the middle line rounds the elbow in the bind pose
    // Half width across the arm, half depth from palm side to back, and how far the middle sits toward the thumb and the palm.
    // Flat: how much the wrist lacks on an ellipse between the palm side and the thumb.
    struct FCut{double S,Wide,Deep,Side,Palm,Flat=0;};
    constexpr FCut Cuts[]={
        {-26.,4.7,5.4,0,.1},{-16.,4.5,5.2,0,.15},{-9.,4.1,4.7,0,.15},{-4.5,3.9,4.0,0,-.35},{-1.5,4.05,3.85,0,-.85},{0.,4.1,3.8,0,-1.},{1.5,4.1,3.8,0,-.85},
        {4.,4.2,3.85,.05,-.35},{7.,4.3,3.9,.1,-.05},{9.6,4.15,3.75,.1,0},{12.6,3.87,3.5,.1,0},{15.6,3.57,3.14,.1,.05},{18.6,3.37,2.82,.15,.1},{20.6,3.26,2.55,.17,.19,.05},{23.,3.13,2.36,.15,.11,.24},{25.1,2.99,2.25,.14,.11,.49},{26.6,3.03,2.21,.1,.06,.58},{27.6,3.15,2.24,.02,.05,.5},{28.6,3.55,2.19,.2,0},{29.6,3.96,2.14,.55,0},{31.1,4.55,2.,1.,.05}};
    constexpr int CutNum=sizeof(Cuts)/sizeof(Cuts[0]);
    inline FCut Cut(double S)
    {
        if(S<=Cuts[0].S)return Cuts[0];
        for(int I=1;I<CutNum;++I)if(S<Cuts[I].S)
        {
            const FCut &A=Cuts[I-1],&B=Cuts[I];const double K=(S-A.S)/(B.S-A.S),T=1-K;
            return {S,A.Wide*T+B.Wide*K,A.Deep*T+B.Deep*K,A.Side*T+B.Side*K,A.Palm*T+B.Palm*K,A.Flat*T+B.Flat*K};
        }
        return Cuts[CutNum-1];
    }
    // From the middle line to the skin. The section is an ellipse set a little off the line, flatter beside the thumb.
    inline double Skin(double S,double Angle)
    {
        const FCut C=Cut(S);const double N=std::cos(Angle),B=std::sin(Angle);
        const double P=N*N/(C.Deep*C.Deep)+B*B/(C.Wide*C.Wide),H=N*C.Palm/(C.Deep*C.Deep)+B*C.Side/(C.Wide*C.Wide);
        const double K=C.Palm*C.Palm/(C.Deep*C.Deep)+C.Side*C.Side/(C.Wide*C.Wide)-1;
        const double Side=std::fmax(0,std::cos(Angle-.93)),Three=Side*Side*Side;
        return (H+std::sqrt(H*H-P*K))/P-C.Flat*Three*Three;
    }
    // Flesh gives way where the two halves of a bent arm press together, so the palm side is flat near the elbow.
    inline double Flesh(double S,double Angle)
    {
        const double R=Skin(S,Angle),N=std::cos(Angle),Most=.55*std::fabs(S)+1.7;
        return N>0&&R*N>Most?Most/N:R;
    }
    // Room between skin and sleeve all round, as cut.
    inline double Ease(double S)
    {
        return .97+.33*Smooth(-3,-10,S)-.33*Smooth(4,8,S)-.26*Smooth(8,11.5,S)+.02*Smooth(19.6,22.5,S);
    }
    constexpr double Thick=.34;    // cm, from the skin to the middle of the modelled cloth at its closest: half the cloth and its small creases

    constexpr int Around=12;
    constexpr double RingS[]={-12.4,-9.7,-7.2,-5.,-3.1,-1.3,.5,2.4,4.4,6.5,8.7, 11.,13.2,15.4,17.6,19.6, 20.9,21.6,22.3,23.,23.7,24.4, 25.1,25.8};
    constexpr int Rings=sizeof(RingS)/sizeof(RingS[0]);
    constexpr int StrapAt=11,CuffAt=16,HemAt=22; // where the leather, the loose cloth in front of it and the hem begin
    constexpr int Num=Rings*Around;
    inline bool Firm(int Ring){return Ring==0;}  // sewn to the shoulder
    inline bool Leather(int Ring){return Ring>=StrapAt&&Ring<CuffAt;}
    inline bool Loose(int Ring){return Ring>CuffAt&&Ring<HemAt;}
    // Where a place lies along the cloth when it is spread out flat. There is more of it than arm at the wrist, so it gathers.
    inline double Spread(double S,double More){return S+More*Clamp((S-20.9)/(25.1-20.9),0,1);}
    inline double Bent(double S){return Smooth(-4.5,4.5,S);} // how far a place turns with the forearm

    // The middle line in the bind pose.
    struct FLine
    {
        V Elbow,Fore,Up,Side,Mid,In;double Half=0,Rad=Fillet,Long=0;
        bool Bind(const FArm& A)
        {
            Elbow=A.B[Lower].At;Fore=Unit(A.B[Hand].At-Elbow);Up=Unit(A.B[Upper].At-Elbow);
            Long=Size(A.B[Hand].At-Elbow);
            const double C=Clamp(-Dot(Fore,Up),-1,1);Half=std::acos(C)*.5;     // half of the elbow's bend
            if(!(Half>.05&&Half<1.4)||!(Long>1))return false;
            In=Unit(Fore+Up);Side=Unit(Cross(Fore,In));
            Mid=Elbow+In*(Rad/std::cos(Half));                                // centre of the rounding
            return true;
        }
        double Arc()const{return Rad*Half;}
        double Leg()const{return Rad*std::tan(Half);}
        // S of a point on the straight forearm, given its distance from the elbow joint.
        double FromJoint(double D)const{return D-Leg()+Arc();}
        // Middle, direction toward the hand, and direction toward the palm side.
        void At(double S,V& C,V& T,V& N)const
        {
            if(S>=Arc()){T=Fore;N=Unit(In-Fore*Dot(In,Fore));C=Elbow+Fore*(Leg()+S-Arc());return;}
            if(S<=-Arc()){T=Up*-1;N=Unit(In-Up*Dot(In,Up));C=Elbow+Up*(Leg()-S-Arc());return;}
            const double A=S/Rad;const V Flat=Unit(Fore-Up);
            N=In*std::cos(A)-Flat*std::sin(A);C=Mid-N*Rad;T=Flat*std::cos(A)+In*std::sin(A);
        }
        // Mirror turns the angle the other way on one arm, so that the same angle is the thumb side of both.
        V Place(double S,double Angle,double R,double Mirror)const{V C,T,N;At(S,C,T,N);return C+(N*std::cos(Angle)+Side*(Mirror*std::sin(Angle)))*R;}
    };
    // The cut sleeve, in the bind pose.
    // A cuff is rounder than the wrist in it: a little more room beside the narrow thumb edge most of all, so that it has no corner there.
    inline double Cloth(double S,double Angle)
    {
        const double More=.11+.067*(std::sin(Angle)+std::sin(3*Angle))-.088*std::cos(4*Angle);
        return Skin(S,Angle)+Ease(S)+More*Smooth(19.6,22.5,S);
    }

    // ---- The motion ----
    struct FSettings
    {
        double Gravity=981;        // cm/s2
        double Drag=7;             // 1/s, how fast the cloth falls in with the arm under it
        double Grip=.5;            // share of the slide along the skin that a touch takes away, each step
        double Slack=1.04;         // cloth to spare along the arm
        double Gather=.75;         // cm of cloth at the wrist beyond the length of the arm there
        double Swell=.15;          // how much wider than cut a gathered fold may stand
        double Round=.8;           // how far a gathered fold may close: the straight way across it, as a share of its cloth
        double Strap=42,Hem=45;    // 1/s, how tightly the straps and the hem are held to the arm
        double Reach=2.4;          // cm, the farthest cloth goes from where a tight sleeve would be
        double Lag=.3;             // how much of the view's own turning and moving the cloth feels
        double Bend=.10,Shear=.35; // share of the fault mended each step
        double Rate=300;           // steps a second. The rest shape depends on it, so a step is always this long
    };
    struct FSleeve
    {
        FSettings Set;
        FArm Rest,Was,Held;        // bind pose, last frame, and where the cloth has been carried to
        FLine Line;
        double Mirror=1;
        V Shown[Num];Q Turn[Num];  // the result: every place in the frame's own pose, and its turn from the bind pose
        V P[Num],Vel[Num],Home[Num],Goal[Num],Cut_[Num];
        Q Own[Num],HomeTurn[Num];
        double Owed=0;             // time that is still short of a whole step
        V Spin,Drift;
        bool Ready=false,Woken=false,Worn=false;
        struct FRing{V C,T,N,B;double S=0,W=0,Skin[Around]={};} Ring[Rings];

        static int Id(int R,int A){return R*Around+((A%Around)+Around)%Around;}
        static double Angle(int A){return 2*Pi*A/Around;}

        // Out points from the middle of the body to this arm's own side. Palms up in the bind pose, that is the thumb side.
        bool Bind(const FArm& Bound,const V& Out)
        {
            Ready=Woken=Worn=false;Owed=0;Rest=Was=Held=Bound;
            if(!Line.Bind(Bound))return false;
            const double Lies=Dot(Line.Side,Unit(Out));
            if(!(std::fabs(Lies)>.5))return false;
            Mirror=Lies>0?1:-1;
            for(int R=0;R<Rings;++R)
            {
                FRing& G=Ring[R];G.S=RingS[R];G.W=Bent(G.S);Line.At(G.S,G.C,G.T,G.N);G.B=Line.Side*Mirror;
                for(int A=0;A<Around;++A)
                {
                    const double R0=Cloth(G.S,Angle(A));const int I=Id(R,A);
                    G.Skin[A]=Skin(G.S,Angle(A));
                    Home[I]=Line.Place(G.S,Angle(A),R0,Mirror);
                    // The same sleeve laid out along a straight arm gives the lengths of the cloth.
                    Cut_[I]={R0*std::cos(Angle(A)),R0*std::sin(Angle(A)),Spread(G.S,Set.Gather)};
                }
            }
            for(int I=0;I<Num;++I){P[I]=Shown[I]=Goal[I]=Home[I];Turn[I]=Own[I]={};Vel[I]={};}
            for(int I=0;I<Num;++I)HomeTurn[I]=Face(I);   // Face looks at the neighbours, so every place must stand first
            return Ready=true;
        }

        // Rigid turn of the arm under a ring, from the bind pose.
        Q Under(const FArm& A,int R)const
        {
            auto Of=[&](int B){return A.B[B].Turn*Rest.B[B].Turn.Back();};
            const double S=Ring[R].S;
            if(S<4.5)return Slerp(Of(Upper),Of(Lower),Ring[R].W);
            const double D=S+Line.Leg()-Line.Arc(),One=.3333*Line.Long,Two=.6667*Line.Long;
            if(D<One)return Slerp(Of(Lower),Of(TwistA),D/One);
            return Slerp(Of(TwistA),Of(TwistB),Clamp((D-One)/(Two-One),0,1));
        }
        // Cloth faces, from its neighbours.
        Q Face(int I)const
        {
            const int R=I/Around,A=I%Around,Lo=R==0?R:R-1,Hi=R==Rings-1?R:R+1;
            const V Along=Unit(P[Id(Hi,A)]-P[Id(Lo,A)]);V Across=P[Id(R,A+1)]-P[Id(R,A-1)];
            const V Z=Unit(Cross(Along,Across)),Y=Cross(Z,Along);
            // Columns Along, Y, Z as a rotation
            const double M00=Along.X,M10=Along.Y,M20=Along.Z,M01=Y.X,M11=Y.Y,M21=Y.Z,M02=Z.X,M12=Z.Y,M22=Z.Z,T=M00+M11+M22;
            Q O;
            if(T>0){const double S=std::sqrt(T+1)*2;O={(M21-M12)/S,(M02-M20)/S,(M10-M01)/S,S/4};}
            else if(M00>M11&&M00>M22){const double S=std::sqrt(1+M00-M11-M22)*2;O={S/4,(M01+M10)/S,(M02+M20)/S,(M21-M12)/S};}
            else if(M11>M22){const double S=std::sqrt(1+M11-M00-M22)*2;O={(M01+M10)/S,S/4,(M12+M21)/S,(M02-M20)/S};}
            else{const double S=std::sqrt(1+M22-M00-M11)*2;O={(M02+M20)/S,(M12+M21)/S,S/4,(M10-M01)/S};}
            return Unit(O);
        }

        // A place in a tight fold can face anywhere. Past Most the shape it carries would turn inside out.
        static constexpr double Most=.75; // radians
        static Q Near(const Q& Arm,const Q& Face)
        {
            const Q D=Face*Arm.Back();const double A=2*std::acos(Clamp(std::fabs(D.W),0,1));
            return A>Most?Slerp(Arm,Face,Most/A):Face;
        }
        static FArm Between(const FArm& A,const FArm& B,double K)
        {
            FArm O;for(int I=0;I<Bones;++I){O.B[I].At=A.B[I].At*(1-K)+B.B[I].At*K;O.B[I].Turn=Slerp(A.B[I].Turn,B.B[I].Turn,K);}return O;
        }
        // Pushes a place on the cloth off the skin of the limb that turns by G about At, measured in the bind pose. True for a touch.
        bool Off(V& X,int R,const Q& G,const V& At,const V& Bound,double From,V& Out)const
        {
            const FRing& O=Ring[R];const V L=G.Back().Turn(X-At)+Bound-O.C;
            const double N=Dot(L,O.N),B=Dot(L,O.B),Far=std::sqrt(N*N+B*B);
            const double S=O.S+Dot(L,O.T);
            if(S<From)return false;       // the hand is only solid from its joint on
            const double Need=Flesh(O.S+Clamp(S-O.S,-3,3),std::atan2(B,N))+(R>=CuffAt?.36:R<StrapAt?.55:Thick);
            if(Far>=Need)return false;
            Out=G.Turn(Far>1e-6?(O.N*N+O.B*B)*(1/Far):O.N);X=X+Out*(Need-Far);return true;
        }
        void Tie(int A,int B,double Long,double Share,bool OnlyPull=false)
        {
            const double Wa=Firm(A/Around)?0:1,Wb=Firm(B/Around)?0:1;if(Wa+Wb<=0)return;
            const V D=P[B]-P[A];const double L=Size(D);if(L<1e-6||(OnlyPull&&L<=Long))return;
            const V M=D*(Share*(L-Long)/(L*(Wa+Wb)));P[A]=P[A]+M*Wa;P[B]=P[B]-M*Wb;
        }
        void TiePush(int A,int B,double Long,double Share){if(Size(P[B]-P[A])<Long)Tie(A,B,Long,Share);}
        // Cut a little bent, as sleeves are: at rest no part of it is tight round the elbow.
        double Between_(int A,int B)const
        {
            const double L=Size(Cut_[A]-Cut_[B]);
            return A/Around==B/Around?L:std::fmax(L,.97*Size(Home[A]-Home[B]));
        }
        // The folds at the wrist run slantwise round the arm: every other ring stands out, some places more than others.
        static double Fold(int R,int A)
        {
            const double U=2*Pi*A/Around;
            return Smooth(-.6,.9,std::cos(Pi*R+U+.8*std::sin(2*U+R)))*(.75+.25*std::sin(1.7*R+3*U));
        }
        void Mend()
        {
            for(int R=0;R<Rings;++R)for(int A=0;A<Around;++A)
            {
                const int I=Id(R,A);const bool Next=R+1<Rings,Far=R+2<Rings,Free=Loose(R);
                const double Wide=Between_(I,Id(R,A+1));
                if(Free){Tie(I,Id(R,A+1),Wide*(1+Set.Swell*Fold(R,A)),1,true);TiePush(I,Id(R,A+1),Wide*(1+.5*Set.Swell*Fold(R,A)-.02),1);}
                else Tie(I,Id(R,A+1),Wide,1);
                if(Next)
                {
                    // Cloth folds rather than shortens, so along the arm it mostly only pulls.
                    const double L=Between_(I,Id(R+1,A))*Set.Slack;
                    Tie(I,Id(R+1,A),L,1,true);
                    // Leather and the hem stand up to a push. The gathered cloth does so too, and that is what throws it into folds.
                    if(Free)TiePush(I,Id(R+1,A),L*.93,.7);
                    else TiePush(I,Id(R+1,A),L*(R>=HemAt||Leather(R)?.93:.5),R>=HemAt||Leather(R)?1:.35);
                    Tie(I,Id(R+1,A+1),Between_(I,Id(R+1,A+1))*Set.Slack,Set.Shear,true);
                    Tie(Id(R,A+1),Id(R+1,A),Between_(Id(R,A+1),Id(R+1,A))*Set.Slack,Set.Shear,true);
                }
                // Against sharp folds
                Tie(I,Id(R,A+2),Between_(I,Id(R,A+2))*(1+.5*Set.Swell*(Free?Fold(R,A)+Fold(R,A+2):0)),R>=HemAt?1:R>=CuffAt||Leather(R)?.5:Set.Bend);
                if(R>=CuffAt)Tie(I,Id(R,A+3),Between_(I,Id(R,A+3))*(1+.5*Set.Swell*(Free?Fold(R,A)+Fold(R,A+3):0)),R>=HemAt?1:.3); // the cuff keeps its round, the doubled hem most of all
                if(Far&&!Free)Tie(I,Id(R+2,A),Between_(I,Id(R+2,A)),Leather(R)?.3:Set.Bend*.4);
                // A fold is round: the cloth on its two sides never lies flat together.
                if(Far&&(Free||Loose(R+1)))TiePush(I,Id(R+2,A),Between_(I,Id(R+2,A))*Set.Round,1);
            }
        }

        // One frame. Down is the direction of gravity in the arms' space, or zero for none. Carry and Lift say how that space itself
        // moved since the last frame: a point that kept still in the world went from X to Carry(X)+Lift.
        void Step(const FArm& Now,V Down,double Dt,Q Carry=Q{},V Lift=V{})
        {
            if(!Ready)return;
            bool Fine=Real(Dt)&&Dt>=0&&Dt<1e3&&Real(Down)&&Real(Lift)&&Real(Carry);
            for(const FBone& B:Now.B)Fine=Fine&&Real(B.At)&&Real(B.Turn);
            if(!Fine)return;
            // A cut, a new scene or a long pause: hang the sleeve afresh instead of throwing it across.
            const double Jump=Dt>1./60?720*Dt:12;   // cm, the arm's own speed limit
            if(!Woken||Dt>.25||Size(Now.B[Hand].At-Was.B[Hand].At)>Jump||Size(Now.B[Lower].At-Was.B[Lower].At)>Jump)
            {
                // It keeps the folds it last hung in, so a moment is enough. Only the first time is long.
                const FArm From=Held;Was=Held=Now;Spin=Drift={};Owed=0;
                for(int I=0;I<Num;++I){P[I]=Worn?Ride(From,Now,I):Aim(Now,I);Goal[I]=Aim(Now,I);Vel[I]={};}
                Run(Now,Down,Worn?.05:.5,Q{},V{});
                Woken=Worn=true;
            }
            else if(Dt>1e-6)Run(Now,Down,Dt<.1?Dt:.1,Carry,Lift);
            Was=Now;
            // The last whole step may lie a little behind this frame. The rest of the way the sleeve rides on the arm.
            for(int I=0;I<Num;++I)
            {
                const int R=I/Around;const Q G=Under(Now,R),Step_=Unit(G*Under(Held,R).Back());
                Shown[I]=Firm(R)?Aim(Now,I):Ride(Held,Now,I);
                Turn[I]=Firm(R)?G:Unit(Step_*Near(Own[I],Unit(Face(I)*HomeTurn[I].Back())));
            }
        }
        // Where a place on the cloth goes when the arm under it turns stiffly from one pose to another.
        V Ride(const FArm& A,const FArm& B,int I)const
        {
            const int R=I/Around;return B.B[Lower].At+(Under(B,R)*Under(A,R).Back()).Turn(P[I]-A.B[Lower].At);
        }
        V Aim(const FArm& A,int I)const{const int R=I/Around;return A.B[Lower].At+Under(A,R).Turn(Home[I]-Line.Elbow);}

    private:
        void Run(const FArm& Now,V Down,double Dt,Q Carry,V Lift)
        {
            const double H=1/Set.Rate,Before=Owed;Owed+=Dt;
            const int Steps=int(Owed/H+1e-6);Owed-=Steps*H;if(Owed<0)Owed=0;
            // The view's own motion reaches the cloth as a push the other way when it changes.
            V NewSpin=V{Carry.X,Carry.Y,Carry.Z}*((Carry.W<0?-2:2)/Dt),NewDrift=Lift*(1/Dt);
            const double Fast=Size(NewDrift),Whirl=Size(NewSpin);
            if(Fast>400)NewDrift=NewDrift*(400/Fast);
            if(Whirl>8)NewSpin=NewSpin*(8/Whirl);
            const V Ds=(NewSpin-Spin)*Set.Lag,Dd=(NewDrift-Drift)*Set.Lag;Spin=NewSpin;Drift=NewDrift;
            for(int I=0;I<Num;++I)Vel[I]=Vel[I]+(Cross(Ds,P[I])+Dd);
            const double Keep=std::exp(-Set.Drag*H),Joint=Line.FromJoint(Line.Long)-.3;
            V Old[Num],From[Num];
            for(int K=1;K<=Steps;++K)
            {
                const FArm A=Between(Was,Now,Clamp((K*H-Before)/Dt,0,1));Held=A;const V E=A.B[Lower].At;
                Q G[Rings];for(int R=0;R<Rings;++R)G[R]=Under(A,R);
                const Q Palm=A.B[Hand].Turn*Rest.B[Hand].Turn.Back();
                const auto Wrist=[&](int R){return Slerp(G[R],Palm,.45*Smooth(23.8,26.6,Ring[R].S));};
                for(int I=0;I<Num;++I)
                {
                    const int R=I/Around;Own[I]=G[R];
                    From[I]=Goal[I];Goal[I]=E+G[R].Turn(Home[I]-Line.Elbow);Old[I]=P[I];
                    // The hem goes along with the skin under it when the wrist bends.
                    if(R>=HemAt)Goal[I]=A.B[Hand].At+Wrist(R).Turn(Home[I]-Rest.B[Hand].At);
                    if(Firm(R)){P[I]=Goal[I];continue;}
                    const V Pull=(Goal[I]-From[I])*(1/H);
                    Vel[I]=Pull+(Vel[I]-Pull)*Keep+Down*(Set.Gravity*H);
                    if(const double Hold=Leather(R)?Set.Strap:R>=HemAt?Set.Hem:R==CuffAt?Set.Strap*.6:0;Hold>0)
                    {
                        // A damped spring, taken at the end of the step so that it cannot overshoot.
                        const double K2=Hold*Hold*H;
                        Vel[I]=Pull+(Vel[I]-Pull+(Goal[I]-P[I]-Pull*H)*K2)*(1/(1+1.4*Hold*H+K2*H));
                    }
                    P[I]=P[I]+Vel[I]*H;
                }
                Mend();
                const V Fore=Unit(A.B[Hand].At-E),Up=Unit(A.B[Upper].At-E),Wall=Unit(Fore-Up);
                for(int I=0;I<Num;++I)
                {
                    const int R=I/Around;if(Firm(R))continue;
                    const double S=Ring[R].S;
                    V Face_;bool Touch=Off(P[I],R,G[R],E,Line.Elbow,-1e9,Face_);
                    if(R>=CuffAt&&Off(P[I],R,Wrist(R),A.B[Hand].At,Rest.B[Hand].At,-1e9,Face_))Touch=true;
                    if(R>=CuffAt&&Off(P[I],R,Palm,A.B[Hand].At,Rest.B[Hand].At,Joint,Face_))Touch=true;
                    if(Touch)
                    {
                        // Skin holds the cloth a little.
                        const V Slide=(P[I]-Old[I])-(Goal[I]-From[I]);
                        P[I]=P[I]-(Slide-Face_*Dot(Slide,Face_))*Set.Grip;
                    }
                    // The crease of the elbow: neither half of the sleeve crosses into the other's side.
                    if(std::fabs(S)>1)
                    {
                        const double D=Dot(P[I]-E,Wall)*(S>0?1:-1),Least=.2*std::fabs(S);
                        if(D<Least)P[I]=P[I]+Wall*((Least-D)*(S>0?1:-1));
                    }
                    const V Away=P[I]-Goal[I];const double Far=Size(Away);
                    if(Far>Set.Reach)P[I]=Goal[I]+Away*(Set.Reach/Far);
                }
                for(int I=0;I<Num;++I)Vel[I]=Firm(I/Around)?V{}:(P[I]-Old[I])*(1/H);
            }
        }
    };
}
