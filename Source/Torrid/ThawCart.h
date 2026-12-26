#pragma once
#include <cmath>
#include <initializer_list>

/**
 * The ice porter's thaw cart: what moves on it, and why. Plain numbers, no engine types, so Tools/test_thaw_cart.py runs
 * the same code on its own.
 *
 * The invention: ice in a warm street melts whatever anyone does. Here the heat that melts it has to pass through a flat
 * Stirling engine first (the street on its upper plate, the ice on its lower one). The engine winds a clock spring round
 * the axle while the cart stands and while it rolls. The spring helps the porter when she pulls away, keeps up part of the
 * haul, takes back part of what stopping would waste, and drives the empty cart to its place on its own.
 *
 * Frame: metres, X right, Y towards the tailboard (she pulls towards -Y), Z up. Where the cart goes and how fast is the
 * schedule's business (Porter.inl); nothing here ever moves it.
 */
struct FThawCart
{
    // Assumed, not measured: rolling resistance on setts for a spoked iron wheel, and for one with a rubber tyre.
    static constexpr double G=9.81, Radius=.42, Roll=.022, OldRoll=.028;
    static constexpr double Empty=64., Block=20.9;              // kg; a block is .338 x .26 x .26 m of ice
    static constexpr double Store=900., HelpMost=120., HelpShare=.6, Out=.8, Back=.55;    // J, N, and shares
    static constexpr double Melt=334000.;                       // J a kilogram
    static constexpr double Warm=308., Cold=273.;               // K: the street, the ice
    // The engine: West's rule, W = .25 p V f (Th-Tc)/(Th+Tc), at 4 bar, .14 l swept, 1.6 turns a second; and 40% of
    // Carnot's share of the heat, which sets how much ice the work costs.
    static constexpr double Bar=4., Swept=1.4e-4, Turns=1.6, OfCarnot=.4;
    static double EnginePower(){return .25*Bar*1.e5*Swept*Turns*(Warm-Cold)/(Warm+Cold);}
    static double EngineShare(){return OfCarnot*(Warm-Cold)/Warm;}

    // The chest: two rows of two blocks lying along Y between copper walls. Wet ice on ribbed copper.
    static constexpr double ChestFront=-.235, ChestBack=.475, Long=.338, Slide=.05, Bounce=.15;
    struct FBlock{double Y=0,V=0;bool Here=true;} Ice[4];       // 0 and 1 the row on her right, front to back; 2, 3 the left

    struct FSwing{double A=0,B=0,Va=0,Vb=0,Length=.2,Damp=.5;} Hang[3];    // lantern, tongs, flask: fore-aft, sideways, rad

    double Wheel=0, Engine=0, Wound=Store*.8, Melted=0;         // rad, rad, J, kg
    double Pitch=0,Heave=0,Lean=0, Vp=0,Vh=0,Vl=0;              // the sprung bed: rad, m, rad
    double Speed=0, Accel=0, Pull=0, Help=0, Way=0;             // m/s, m/s2, N at the bar, N from the spring, m rolled
    double HerWork=0, HardestPull=0;                            // J, N
    double EngineSpeed=Turns, Props=0;                          // turns a second; the props folded back, 0 to 1

    FThawCart(){for(int I=0;I<4;++I)Ice[I].Y=I%2?ChestBack-Long*.5-.006:ChestFront+Long*.5+.006;Hang[0].Length=.16;Hang[1].Length=.24;Hang[2].Length=.12;}
    int Blocks()const{int N=0;for(const auto& B:Ice)N+=B.Here;return N;}
    double Mass()const{return Empty+Block*Blocks();}

    // One bump of the setts, a smooth noise of the distance rolled: about 4 mm at the tyre. Side 0 or 1.
    static double Sett(double S,int Side){return .0016*(std::sin(S*31.+Side*2.1)+std::sin(S*47.3+Side*4.)+.6*std::sin(S*83.+Side));}

    // The cart rolled at Go m/s (minus: tail first) for Dt seconds. Held: nobody at the bar, the spring drives it alone.
    void Tick(double Dt,double Go,bool Alone=false)
    {
        if(!(Dt>0.))return;
        if(Dt>.25)Dt=.25;
        const int N=int(std::ceil(Dt*240.));
        for(int I=0;I<N;++I)Step(Dt/N,Go,Alone);
    }

    // The bones of the model (Tools/thaw_cart/model.py): where each turns, in the cart at rest.
    static constexpr double CrankR=.019, Rod=.13, CrankZ=1.;
    struct FBone{const char *Name,*Parent;double X,Y,Z;};
    static constexpr int Bones=23;
    static const FBone& Bone(int I)
    {
        static const double Pin=CrankZ-std::sqrt(Rod*Rod-CrankR*CrankR),Front=ChestFront+Long*.5+.006,Rear=ChestBack-Long*.5-.006;
        static const FBone All[Bones]={
            {"root",nullptr,0,0,0},{"body","root",0,.03,.6},{"axle","root",0,.03,.42},{"wheel_r","root",.405,.03,.42},{"wheel_l","root",-.405,.03,.42},
            {"drum","root",0,.03,.42},{"arbor","root",.24,.03,.42},{"crank","body",0,-.52,CrankZ},{"displacer","body",0,-.52,.74},{"piston","body",-.105,-.52,.8},
            {"rod_d","displacer",0,-.52,CrankZ-CrankR-Rod},{"rod_p","piston",-.105,-.52,Pin},{"lay","body",.235,-.52,.535},{"needle","body",.27,-.742,.74},
            {"legs","body",0,-.6,.575},{"brake","body",.335,-.8,.665},{"lantern","body",-.272,.737,.985},{"tongs","body",.195,.737,.975},{"flask","body",-.165,.737,.945},
            {"ice_0","body",.137,Front,IceZ},{"ice_1","body",.137,Rear,IceZ},{"ice_2","body",-.137,Front,IceZ},{"ice_3","body",-.137,Rear,IceZ}};
        return All[I];
    }
    // How a bone stands off its rest in its parent's frame: turned by B about Y, then by A about X (radians, right-handed) round At,
    // then shifted. A block that was lifted out has Size next to nothing.
    struct FMove{double At[3],A=0,B=0,Shift[3]={0,0,0},Size=1;};
    FMove Move(int I)const
    {
        const FBone& N=Bone(I);
        FMove M;M.At[0]=N.X;M.At[1]=N.Y;M.At[2]=N.Z;
        const double S=std::sin(Engine),C=std::cos(Engine),Rest=std::sqrt(Rod*Rod-CrankR*CrankR);
        switch(I)
        {
        case 1:M.At[2]=.42;M.A=Pitch;M.B=Lean;M.Shift[2]=Heave;break;
        case 2:case 3:case 4:case 5:M.A=Wheel;break;                     // rolling towards -Y takes the top of the wheel there
        case 6:M.A=Engine*12./26.*14./30.;break;
        case 7:M.A=Engine;break;
        case 8:M.Shift[2]=-CrankR*C+CrankR+Rod-std::sqrt(Rod*Rod-CrankR*CrankR*S*S);break;
        case 9:M.Shift[2]=CrankR*S+Rest-std::sqrt(Rod*Rod-CrankR*CrankR*C*C);break;
        case 10:M.A=-std::asin(CrankR*S/Rod);break;
        case 11:M.A=std::asin(CrankR/Rod)-std::asin(CrankR*C/Rod);break;
        case 12:M.A=Engine*12./26.;break;
        case 13:M.B=(Wound/Store-.5)*4.71238898038469;break;              // the gauge sweeps 270 degrees
        case 14:M.A=.610865238198015*Props;break;                         // 35 degrees
        case 16:case 17:case 18:M.A=Hang[I-16].A;M.B=Hang[I-16].B;break;
        case 19:case 20:case 21:case 22:M.Shift[1]=Ice[I-19].Y-N.Y;if(!Ice[I-19].Here)M.Size=.001;break;
        default:break;
        }
        return M;
    }
    // The two chains run by moving every link to the next one's place and starting again: how far, 0 to 1.
    double RunA()const{return Part(Engine*.0205/.0236);}
    double RunB()const{return Part(Engine*12./26.*.0245/.025);}

private:
    static constexpr double IceZ=.652;                           // the ribbed copper floor
    static double Part(double X){return X-std::floor(X);}
    void Step(double H,double Go,bool Alone)
    {
        Props+=((Alone && Go==0.?0.:1.)-Props)*(1.-std::exp(-H*6.));
        // The schedule starts and stops at once. A cart cannot, so the forces are read from a speed that follows in about a second;
        // the wheels turn with the true one.
        Accel=(Go-Speed)*(1.-std::exp(-H/.5))/H;Speed+=Accel*H;
        Wheel+=Go*H/Radius;Way+=Go*H;
        const double M=Mass(),Dir=Speed<-1.e-4?-1.:Speed>1.e-4?1.:0.,Need=M*Accel*(Dir?Dir:1.)+(Dir?Roll*M*G:0.),Rate=std::fabs(Speed);
        Help=0.;
        if(Need>0. && Rate>0.)
        {
            Help=std::fmin(Alone?1.e3:HelpMost,Need*(Alone?1.:HelpShare));
            const double Cost=Help*Rate*H/Out;
            if(Cost>Wound){Help*=Wound/Cost;Wound=0.;}else Wound-=Cost;
        }
        else if(Need<0.)Wound+=-Need*Rate*H*Back;
        Pull=Alone?0.:Need-(Need>0.?Help:Need*Back);
        if(Pull>0.)HerWork+=Pull*Rate*H;
        HardestPull=std::fmax(HardestPull,Pull);
        // The engine runs while there is ice and stops against a full spring.
        const bool Runs=Blocks()>0 && Wound<Store;
        EngineSpeed+=((Runs?Turns:0.)-EngineSpeed)*(1.-std::exp(-H/1.5));
        Engine+=EngineSpeed*2.*3.14159265358979*H;
        const double Made=EnginePower()*EngineSpeed/Turns;
        Wound=std::fmin(Store,Wound+Made*H);Melted+=Made/EngineShare()/Melt*H;
        // The bed on its leaf springs: 2.6 Hz up and down, 2.2 Hz fore and aft, 2.4 Hz sideways, well damped.
        const double L=Sett(Way,0),R=Sett(Way,1);
        Spring(Heave,Vh,(L+R)*.5,16.3,.35,H);
        Spring(Pitch,Vp,-Accel*.003,13.8,.35,H);
        Spring(Lean,Vl,(R-L)/.81,15.,.35,H);
        const double Shake=(Vh>0?1.:-1.)*std::fmin(std::fabs(Vh)*8.,.6);
        for(auto& S:Hang)
        {
            // Pendulums under the bed's own acceleration.
            const double W=G/S.Length;
            S.Va+=(-W*std::sin(S.A)-Accel/S.Length*std::cos(S.A)-2.*S.Damp*S.Va)*H;S.A+=S.Va*H;
            S.Vb+=(-W*std::sin(S.B)+Shake*Rate-2.*S.Damp*S.Vb)*H;S.B+=S.Vb*H;
        }
        // The ice slides when the cart pulls away under it, against the walls and against its neighbour. Along Y the cart
        // accelerates by -Accel, so on the cart a loose block feels +Accel.
        for(int Row=0;Row<4;Row+=2)
        {
            for(int I=Row;I<Row+2;++I)
            {
                auto& B=Ice[I];if(!B.Here)continue;
                const double Push=Accel+G*std::sin(Pitch),Grip=Slide*G;
                if(B.V==0. && std::fabs(Push)<=Grip)continue;
                const double Was=B.V;
                B.V+=(Push-(B.V>0.?Grip:B.V<0.?-Grip:Push>0.?Grip:-Grip))*H;
                if(Was*B.V<0.)B.V=0.;
                B.Y+=B.V*H;
            }
            auto &F=Ice[Row],&T=Ice[Row+1];
            for(int Turn=0;Turn<2;++Turn)
            {
                for(auto* B:{&F,&T})if(B->Here)
                {
                    if(B->Y<ChestFront+Long*.5){B->Y=ChestFront+Long*.5;if(B->V<0.)B->V*=-Bounce;}
                    if(B->Y>ChestBack-Long*.5){B->Y=ChestBack-Long*.5;if(B->V>0.)B->V*=-Bounce;}
                }
                if(F.Here && T.Here && T.Y-F.Y<Long)
                {
                    const double Over=(Long-(T.Y-F.Y))*.5,Mid=(F.V+T.V)*.5,Off=(T.V-F.V)*.5;
                    F.Y-=Over;T.Y+=Over;
                    if(Off<0.){F.V=Mid+Off*Bounce;T.V=Mid-Off*Bounce;}
                }
            }
        }
    }
    static void Spring(double& X,double& V,double Rest,double Omega,double Zeta,double H)
    {
        V+=(Omega*Omega*(Rest-X)-2.*Zeta*Omega*V)*H;X+=V*H;
    }
};
