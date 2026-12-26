#pragma once
#include <cmath>
#include <initializer_list>
#include "HaulGround.h"
#include "HaulWatch.h"

/**
 * The ice porter's thaw cart: what moves on it, and why. Plain numbers, no engine types, so Tools/test_thaw_cart.py runs
 * the same code on its own.
 *
 * The invention: ice in a warm street melts whatever anyone does. Here the heat that melts it has to pass through a flat
 * Stirling engine first (the street on its upper plate, the ice on its lower one). The engine winds a clock spring round
 * the axle while the cart stands and while it rolls. The spring helps the porter when she pulls away, keeps up part of the
 * haul, takes back part of what stopping would waste, and drives the empty cart to its place on its own.
 *
 * The street: each wheel rides on the ground it is over (HaulGround.h). A kerb pushes back on the wheel that meets it, along the
 * line from the edge to the hub; the axle tips, the bed follows on its springs, the porter's arms give and she is slowed.
 *
 * Up and down: the axle hangs in shackles. A kerb that pushes a wheel back throws that wheel's climbing dog in, and the spring
 * turns the wheel up over the edge; what this wheel can't grip goes to the other. A drop pulls the axle forward, and the band
 * brake lets the wheel down on the spring, which winds it. The bar says what comes next: lifted, because she has stepped up, it
 * lets the spring push her on; lowered, it holds the cart behind her. The ratchet keeps a stopped wheel from running back.
 * The limits are the tyres' grip, what she can hold the bar down with, and the spring.
 *
 * Frame: metres, X across, Y towards the tailboard (she pulls towards -Y), Z up. Where the cart goes and how fast is the
 * schedule's business (Porter.inl), and nothing here changes that. Behind is how far the cart and she really are from their
 * places in it: a kerb costs them up to a third of a metre, which they make up on the flat.
 *
 * The schedule stops from one frame to the next, and she can't. When she may have to (Wary, HaulWatch.h) she falls behind her
 * place by what stopping takes, so that she and the cart come to rest short of it and not beyond, where whoever she stops for is.
 */
struct FThawCart
{
    // Assumed, not measured: rolling resistance on setts for a spoked iron wheel, and for one with a rubber tyre.
    static constexpr double G=9.81, Radius=.42, Roll=.022, OldRoll=.028;
    static constexpr double Empty=64., Block=20.9;              // kg; a block is .338 x .26 x .26 m of ice
    static constexpr double Store=900., HelpMost=500., HelpShare=.6, Out=.8, Back=.55;    // J, N, and shares
    static constexpr double Bite=.55;                           // assumed: rubber on damp setts
    static constexpr double Lifts=.9,Lowers=.85,Dog=700.;       // the share of a kerb the spring takes, up and down; the most a wheel, N
    static constexpr double Nudge=1100.,NudgeMost=70.;          // N a metre the bar is off its height over the axle, and the most
    static constexpr double StopMost=1200.;                     // N the band brake gives when she stops; the tyres may grip less
    static constexpr double Stops=6.,StopsHard=7.5,Short=.03;    // m/s2 she stops with when she saw it coming, and at most; m she keeps short of her place
    static constexpr double Holds=130.;                         // N she can hold the bar down with against the drive
    static constexpr double DrumTurns=10.;                      // of the drum on the axle, for the whole spring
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
    double Lifted=0, Lowered=0;                                 // J the climbing dogs gave at edges and slopes, and took
    double Drives[2]={0,0};                                     // N at each wheel from the spring; minus: held back
    double Lever=0, BarPush=0;                                  // the brake lever, -1 (on) to 1 (dogs in); N she holds the bar up with now

    // The axle and the wheels under the bed. Heights are above the level the schedule puts the cart on.
    static constexpr double Track=.405,AxleY=.03,BarY=-1.5,BarZ=.98,HerY=-1.25;   // half the track; the axle, the bar, her place
    static constexpr double Iron=24.,Tyre=1.8e5,TyreDamp=900.;  // kg not on the springs; N/m and N s/m of a tyre
    static constexpr double Her=62.,Strong=450.,Legs=520.;      // kg; the most her arms and her legs give, N
    double Axle=0,Va=0,Tip=0,Vt=0;                              // the axle's height and its roll, m and rad
    double Turned[2]={0,0};                                     // each wheel, rad: at a kerb one goes further than the other
    double Load[2]={0,0};                                       // N on each tyre
    double Cart=0,Mara=0,HerSpeed=0;                            // m ahead of the schedule (behind it: minus); m/s
    bool Wary=false;                                            // she may have to stop in a moment: set before each Tick
    double HerFloor=0,Lift=0;                                   // the ground she stands on, smoothed; N she holds the bar up with
    double Yaw=0,Vy=0;                                          // rad, about Z
    double EngineSpeed=Turns, Props=0;                          // turns a second; the props folded back, 0 to 1

    FThawCart(){for(int I=0;I<4;++I)Ice[I].Y=I%2?ChestBack-Long*.5-.006:ChestFront+Long*.5+.006;Hang[0].Length=.16;Hang[1].Length=.24;Hang[2].Length=.12;}
    int Blocks()const{int N=0;for(const auto& B:Ice)N+=B.Here;return N;}
    double Mass()const{return Empty+Block*Blocks();}

    // One bump of the setts, a smooth noise of the distance rolled: about 4 mm at the tyre. Side 0 or 1.
    static double Sett(double S,int Side){return .0016*(std::sin(S*31.+Side*2.1)+std::sin(S*47.3+Side*4.)+.6*std::sin(S*83.+Side));}

    // How a bone stands off its rest in its parent's frame: turned by B about Y, then by A about X, then by C about Z (radians,
    // right-handed) round At, then shifted. A block that was lifted out has Size next to nothing.
    struct FMove{double At[3],A=0,B=0,C=0,Shift[3]={0,0,0},Size=1;};
    // Where the schedule has the cart: its place and yaw (radians) in the ground's frame, and the height it is drawn at.
    struct FPlace{double X=0,Y=0,Yaw=1.5707963267948966,Floor=0;};
    // A new place, not a movement: everything at rest on the ground there.
    void Put(const FHaulGround* Ground,const FPlace& At,double Rolling=0.)
    {
        Street=Ground && Ground->Ready()?Ground:nullptr;Now=At;
        Cart=Mara=Heave=Pitch=Lean=Vh=Vp=Vl=Va=Vt=Yaw=Vy=Lift=Felt=Shoved[0]=Shoved[1]=Lever=0.;Speed=HerSpeed=Rolling;
        double L,R,S;Wheels(0.,L,S);Wheels(1.,R,S);
        Axle=(L+R)*.5;Tip=(L-R)/(2.*Track);
        HerFloor=Ground_(HerY,0.);
    }
    // The cart rolled at Go m/s (minus: tail first) for Dt seconds and is at To now. Alone: nobody at the bar, the spring drives it.
    void Tick(double Dt,double Go,bool Alone,const FHaulGround* Ground,const FPlace& To)
    {
        if(!(Dt>0.))return;
        if((Ground && Ground->Ready()?Ground:nullptr)!=Street){Put(Ground,To,Go);return;}
        // The height it is drawn at jumps where its middle crosses a kerb line; the street does not.
        const FPlace From=Now;
        if(Dt>.25)Dt=.25;
        const int N=int(std::ceil(Dt*480.));
        double Round=std::remainder(To.Yaw-From.Yaw,6.283185307179586);
        for(int I=1;I<=N;++I)
        {
            const double F=double(I)/N;
            Now.X=From.X+(To.X-From.X)*F;Now.Y=From.Y+(To.Y-From.Y)*F;Now.Yaw=From.Yaw+Round*F;
            Step(Dt/N,Go,Alone);
        }
        Now=To;
    }
    // On a flat floor.
    void Tick(double Dt,double Go,bool Alone=false){Tick(Dt,Go,Alone,nullptr,Now);}

    // Where a point of the bed (or a direction) is now, from where it is in the cart at rest at its place in the schedule.
    void Carry(const double (&P)[3],double (&Q)[3],bool Direction=false)const
    {
        Q[0]=P[0];Q[1]=P[1];Q[2]=P[2];
        for(int I:{1,0})Apply(Move(I),Q,Direction);
    }
    static void Apply(const FMove& M,double (&Q)[3],bool Direction)
    {
        double X=Q[0],Y=Q[1],Z=Q[2];
        if(!Direction){X-=M.At[0];Y-=M.At[1];Z-=M.At[2];}
        const double Cb=std::cos(M.B),Sb=std::sin(M.B),Ca=std::cos(M.A),Sa=std::sin(M.A),Cc=std::cos(M.C),Sc=std::sin(M.C);
        double T=X*Cb+Z*Sb;Z=Z*Cb-X*Sb;X=T;
        T=Y*Ca-Z*Sa;Z=Z*Ca+Y*Sa;Y=T;
        T=X*Cc-Y*Sc;Y=Y*Cc+X*Sc;X=T;
        if(!Direction){X+=M.At[0]+M.Shift[0];Y+=M.At[1]+M.Shift[1];Z+=M.At[2]+M.Shift[2];}
        Q[0]=X;Q[1]=Y;Q[2]=Z;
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
    FMove Move(int I)const
    {
        const FBone& N=Bone(I);
        FMove M;M.At[0]=N.X;M.At[1]=N.Y;M.At[2]=N.Z;
        const double S=std::sin(Engine),C=std::cos(Engine),Rest=std::sqrt(Rod*Rod-CrankR*CrankR);
        switch(I)
        {
        case 0:M.At[1]=AxleY;M.At[2]=Radius;M.B=Tip;M.C=Yaw;M.Shift[1]=-Cart;M.Shift[2]=Axle-(Street?Now.Floor:0.);break;
        case 1:M.At[2]=.42;M.A=Pitch;M.B=Lean;M.Shift[2]=Heave;break;
        case 5:M.A=Wheel+(.8-Wound/Store)*DrumTurns*6.283185307179586;break;    // it runs ahead of the axle as the spring lets go
        case 2:M.A=Wheel;break;                                          // rolling towards -Y takes the top of the wheel there
        case 3:case 4:M.A=Turned[I==4];break;
        case 6:M.A=Engine*12./26.*14./30.;break;
        case 7:M.A=Engine;break;
        case 8:M.Shift[2]=-CrankR*C+CrankR+Rod-std::sqrt(Rod*Rod-CrankR*CrankR*S*S);break;
        case 9:M.Shift[2]=CrankR*S+Rest-std::sqrt(Rod*Rod-CrankR*CrankR*C*C);break;
        case 10:M.A=-std::asin(CrankR*S/Rod);break;
        case 11:M.A=std::asin(CrankR/Rod)-std::asin(CrankR*C/Rod);break;
        case 12:M.A=Engine*12./26.;break;
        case 13:M.B=(Wound/Store-.5)*4.71238898038469;break;              // the gauge sweeps 270 degrees
        case 14:M.A=.610865238198015*Props;break;                         // 35 degrees
        case 15:M.A=.22*Lever;break;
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
    const FHaulGround* Street=nullptr;
    FPlace Now;
    double Shoved[2]={0,0};                                       // N a kerb or a slope pushes each wheel back with, as its shackle has it
    double Felt=0;                                              // the pull on the bar as the spring's governor feels it, N
    // The ground at a point of the cart (Y as in its frame, X across), Ahead metres further on.
    double Ground_(double Y,double X,double Ahead=0.)const
    {
        if(!Street)return 0.;
        const double Fx=std::sin(Now.Yaw),Fy=-std::cos(Now.Yaw),F=Ahead-Y;     // the bar's way; across is (-cos, -sin)
        return Street->At(Now.X+Fx*F+Fy*X,Now.Y+Fy*F-Fx*X);
    }
    double Rim(int Side,double Ahead)const
    {
        const double Fx=std::sin(Now.Yaw),Fy=-std::cos(Now.Yaw),F=Ahead-AxleY,X=Side?-Track:Track;
        return Street->Under(Now.X+Fx*F+Fy*X,Now.Y+Fy*F-Fx*X,Fx,Fy,Radius);
    }
    // What a wheel stands on, and how steeply that rises ahead of it. Side 0 is at +X.
    void Wheels(int Side,double& Height,double& Rise)const
    {
        const double S=Sett(Way,Side);
        if(!Street){Height=S;Rise=0.;return;}
        const double A=Rim(Side,Cart-.01),B=Rim(Side,Cart+.01);
        Height=(A+B)*.5+S;Rise=(B-A)/.02;
    }
    static double Hold(double V,double Most){return V>Most?Most:V<-Most?-Most:V;}
    void Step(double H,double Go,bool Alone)
    {
        Props+=((Alone && Go==0.?0.:1.)-Props)*(1.-std::exp(-H*6.));
        const double M=Mass(),Bed=M-Iron,Rolls=std::tanh(Speed/.03);
        double Up[2],Rise[2];
        for(int I=0;I<2;++I)Wheels(I,Up[I],Rise[I]);
        // Each tyre: a stiff spring that pushes and never pulls. Its push stands across the slope it is on, so part of it holds
        // the cart back on the way up and drives it on the way down.
        double Against=0.,Kerb[2],Grips[2];
        for(int I=0;I<2;++I)
        {
            const double X=I?-Track:Track,Z=Axle-X*Tip,V=Va-X*Vt;
            Load[I]=std::fmax(0.,M*G*.5+Tyre*(Up[I]-Z)+TyreDamp*(Rise[I]*Speed-V));
            const double R=Hold(Rise[I],1.3),A=std::fabs(R);
            Kerb[I]=Load[I]*R;
            Against+=Kerb[I]+Load[I]*Roll*Rolls;
            Shoved[I]+=(Kerb[I]-Shoved[I])*(1.-std::exp(-H/.03));
            // Along the way, the most a tyre can turn itself up a slope with, or hold itself back on it.
            Grips[I]=Load[I]*Bite*(1.+A*A)/(1.+A*Bite);
        }
        double Drive=0.;
        if(Alone)
        {
            // The spring alone, on its brake and its governor: it keeps to the schedule, within 2 cm.
            Pull=0.;
            Drive=Hold(M*(24.*(Go-Speed)-144.*Cart)+Against,1400.);
            HerSpeed+=(Go-HerSpeed)*(1.-std::exp(-H*8.));Mara*=std::exp(-H*2.);
        }
        else
        {
            // She sees a kerb coming and takes it slower, and makes up for it after. She does not walk backwards to her place.
            double Edge=0.;
            if(Street && Go>.2)for(int I=0;I<2;++I)Edge=std::fmax(Edge,std::fabs(Rim(I,Cart+.34)-Rim(I,Cart-.06)));
            const double Slow=1.-.35*std::fmin(1.,std::fmax(0.,Edge-.045)/.08);
            // How far she has left to stop in, and how fast she may still go to do it.
            const double Room=std::fmax(0.,-Mara-Short),Can=std::sqrt(2.*Stops*Room);
            const bool Stopping=Go<=0.,Closing=Go==0. && (Room>.06 || HerSpeed>.25);
            const double Want=Closing?std::fmin(Can,std::fmin(.9,6.*Room)):Stopping?Go:
                std::fmax(0.,Go*Slow+(Wary?Hold(-6.*(Mara+Go*Go*.5/Stops+Short),.6):Hold(-2.*Mara,.4)));
            const double Eases=Stopping?std::fmin(StopsHard,std::fmax(4.,HerSpeed*HerSpeed*.5/std::fmax(.002,Room))):4.;
            Pull=Hold(3500.*(Mara-Cart)+900.*(HerSpeed-Speed),Strong);
            const double Push=std::fmin(Her*Hold((Want-HerSpeed)/(Stopping?.03:.12),Eases)+Pull,Legs);
            HerSpeed+=(Push-Pull)/Her*H;
            Mara+=(HerSpeed-Go)*H;
            // The governor gives in proportion to what she gives, and takes when the cart runs up on her.
            Felt+=(Pull-Felt)*(1.-std::exp(-H/.05));
            Drive=Felt>0.?std::fmin(HelpMost,Felt*HelpShare/(1.-HelpShare)):std::fmax(-HelpMost,Felt*Back/(1.-Back));
            // When she stops she plants her feet, and the band brake stops the cart with her.
            if(Stopping && Speed>0.)Drive-=std::fmin(StopMost,(Want>0.?0.:300.*Speed)+M*Speed*Speed*.5/std::fmax(.002,-Cart-Short));
            // The bar over the axle: the frame tips when she stands higher or lower than the wheels.
            Drive+=Hold(-Nudge*(AxleY-BarY)*Pitch,NudgeMost)*std::fmin(1.,std::fabs(HerSpeed)/.5);
        }
        // Each wheel: its half of that, and its dog or its band; then what it can't grip goes to the other.
        double AtEdge[2],Left=0.;
        for(int I=0;I<2;++I)
        {
            const double P=Shoved[I],Free=P>50.?P-50.:P<-50.?P+50.:0.;
            AtEdge[I]=Alone?0.:Hold(Free*(P>0.?Lifts:Lowers),Dog);
            const double Want=Drive*.5+AtEdge[I];
            Drives[I]=Hold(Want,Grips[I]);Left+=Want-Drives[I];
        }
        for(int I=0;I<2;++I){const double Was=Drives[I];Drives[I]=Hold(Was+Left,Grips[I]);Left-=Drives[I]-Was;}
        // What turns the wheels turns the frame the other way and lifts the bar: no more than she can hold down.
        double Ahead=.06*Empty,Torque=0.;
        for(const auto& B:Ice)if(B.Here)Ahead+=Block*(AxleY+.03-B.Y);
        const double Arm=AxleY-BarY,High=BarZ-Radius;
        for(int I=0;I<2;++I)Torque+=Drives[I]*Radius/std::sqrt(1.+Hold(Rise[I],1.3)*Hold(Rise[I],1.3));
        const double Most=std::fmax(0.,G*Ahead+High*Pull+Arm*Holds);
        if(!Alone && Torque>Most)for(auto& D:Drives)D*=Most/Torque;
        Drive=Drives[0]+Drives[1];
        if(Drive*Speed>0.)
        {
            const double Cost=std::fabs(Drive*Speed)*H/Out;
            if(Cost>Wound){for(auto& D:Drives)D*=Wound/Cost;Drive*=Wound/Cost;Wound=0.;}else Wound-=Cost;
        }
        else Wound+=std::fabs(Drive*Speed)*H*Back;
        Help=std::fmax(0.,Drive);
        // The pawl on the drum: with her at the bar no wheel turns back, as far as its tyre grips. It costs the spring nothing.
        if(!Alone && Speed<0.)for(int I=0;I<2;++I){const double Pawl=std::fmin(-Speed*4000.,std::fmax(0.,Grips[I]-Drives[I]));Drives[I]+=Pawl;Drive+=Pawl;}
        for(int I=0;I<2;++I)(AtEdge[I]>0.?Lifted:Lowered)+=std::fabs(Hold(AtEdge[I],std::fabs(Drives[I]))*Speed)*H;
        Lever+=(Hold((Drive>0.?1.:-1.)*std::fmax(0.,std::fabs(Drive)-60.)/300.,1.)-Lever)*(1.-std::exp(-H/.06));
        Torque=0.;
        for(int I=0;I<2;++I)Torque+=Drives[I]*Radius/std::sqrt(1.+Hold(Rise[I],1.3)*Hold(Rise[I],1.3));
        if(Pull>0.)HerWork+=Pull*std::fabs(HerSpeed)*H;
        HardestPull=std::fmax(HardestPull,Pull);
        const double Force=Pull+Drive-Against;
        Accel=Force/M;Speed+=Accel*H;Cart+=(Speed-Go)*H;
        // A jump in the schedule would leave them far apart from it.
        Cart=Hold(Cart,.6);Mara=Hold(Mara,.6);
        Way+=Speed*H;Wheel+=Speed*H/Radius;
        for(int I=0;I<2;++I)Turned[I]+=Speed*H/Radius*std::sqrt(1.+Hold(Rise[I],1.3)*Hold(Rise[I],1.3));
        // The bed on its leaf springs, 2.6 Hz; past 4.5 cm it comes down on the stops.
        const double Sag=Axle-(Axle+Heave),Stop=Sag>.045?Sag-.045:Sag<-.045?Sag+.045:0.;
        const double Carries=Bed*(16.3*16.3*(Sag+8.*Stop)-2.*.35*16.3*Vh);
        const double AxleAt=(Load[0]+Load[1]-M*G-Carries)/Iron,BedAt=Carries/Bed;
        Va+=AxleAt*H;Axle+=Va*H;Vh+=(BedAt-AxleAt)*H;Heave+=Vh*H;
        // Sideways: the axle turned by its tyres, the bed on the springs, 2.4 Hz; her two hands on the bar steady it a little.
        const double Stiff=Bed*.1,Light=Iron*.13,Far=Lean>.06?Lean-.06:Lean<-.06?Lean+.06:0.;
        const double Twist=Stiff*(15.*15.*(Lean+8.*Far)+2.*.35*15.*Vl);                  // N m, from the bed onto the axle
        const double TipAt=(-Track*(Load[0]-Load[1])+Twist)/Light,LeanAt=(-Twist-(Alone?0.:90.*(Tip+Lean)+14.*(Vt+Vl)))/Stiff-TipAt;
        Vt+=TipAt*H;Tip+=Vt*H;Vl+=LeanAt*H;Lean+=Vl*H;
        // Fore and aft the bed turns about the axle and nothing but the bar holds it: the load a little ahead of the axle, her pull
        // above it, and the drive, which lifts the bar as it turns the wheels.
        const double Turns_=G*Ahead+High*Pull-Torque+M*G*.2*std::sin(Pitch)-.2*M*Accel;
        const double Bar_=Axle+Heave-Arm*Pitch,VBar=Va+Vh-Arm*Vp,Rolls_=(Load[0]>0. || Load[1]>0.?Axle:HerFloor)-HerFloor;
        const double Level=Alone?Ground_(-.6,0.,Cart)+(Axle-Ground_(-.6,0.,Cart))*(1.-Arm/.63):HerFloor+.6*Hold(Rolls_,.2);
        // Her arms: the weight she knows is there, and a spring to where she wants the bar. Parked, it stands on its legs.
        Lift+=(Turns_/Arm-Lift)*(1.-std::exp(-H/.1));
        const double Hands=Alone?Lift+9000.*(Level-Bar_)-900.*VBar:Hold(Lift+2600.*(Level-Bar_)-380.*VBar,Strong);
        BarPush=Hands;
        Vp+=(Turns_-Arm*Hands)/(Bed*.2+9.)*H;Pitch+=Vp*H;
        // The kerb takes one wheel first and swings the cart round it, against her grip on the bar.
        const double Swing=Track*(Kerb[0]-Drives[0]-Kerb[1]+Drives[1]);
        Vy+=(-Swing-2600.*Yaw-330.*Vy)/(Bed*.25+8.)*H;Yaw+=Vy*H;
        // Her own floor: the mean of what is under her two feet, and her body takes a moment to follow it.
        {
            const double Under=(Ground_(HerY,0.,Mara-.22)+Ground_(HerY,0.,Mara+.05)+Ground_(HerY,0.,Mara+.3))/3.;
            HerFloor+=(Under-HerFloor)*(1.-std::exp(-H*7.));
        }
        // The engine runs while there is ice and stops against a full spring.
        const bool Runs=Blocks()>0 && Wound<Store;
        EngineSpeed+=((Runs?Turns:0.)-EngineSpeed)*(1.-std::exp(-H/1.5));
        Engine+=EngineSpeed*2.*3.14159265358979*H;
        const double Made=EnginePower()*EngineSpeed/Turns;
        Wound=std::fmin(Store,Wound+Made*H);Melted+=Made/EngineShare()/Melt*H;
        for(int I=0;I<3;++I)
        {
            // Pendulums under the bed's own movement. They hang level however the bed leans, and knock against the tailboard.
            auto& S=Hang[I];
            const double W=std::fmax(0.,G+Hold(BedAt,3.*G))/S.Length,Side=.55*(TipAt+LeanAt);
            S.Va+=(-W*std::sin(S.A+Pitch)+Hold(Accel,8.)/S.Length*std::cos(S.A)-2.*S.Damp*S.Va)*H;S.A+=S.Va*H;
            S.Vb+=(-W*std::sin(S.B+Lean+Tip)+Hold(Side,8.)/S.Length-2.*S.Damp*S.Vb)*H;S.B+=S.Vb*H;
            if(S.A<-.12){S.A=-.12;if(S.Va<0.)S.Va*=-.3;}
        }
        // The ice slides when the cart pulls away under it, against the walls and against its neighbour. Along Y the cart
        // accelerates by -Accel, so on the cart a loose block feels +Accel.
        for(int Row=0;Row<4;Row+=2)
        {
            for(int I=Row;I<Row+2;++I)
            {
                auto& B=Ice[I];if(!B.Here)continue;
                const double Push=Accel-G*std::sin(Pitch),Grip=Slide*std::fmax(0.,G+BedAt);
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
};
