// The ice porter's haul (ThawCart.h) with people about, without Unreal. Tools/test_haul.py builds and checks it.
//
// meet STREET KIND RUNS FPS [FROM TO]     KIND: 0 someone crosses, 1 comes towards her, 2 any way, 3 steps out from nowhere
// Each run: one person on a straight way that meets hers somewhere on the haul, or between FROM and TO. She holds for them, and they step aside, as in
// Porter.inl. What the game counts (DrawnMeasure, CartWorks.inl) is counted here: frames in which they stand nearer than .22 m
// to the cart or .45 m to her, or in the cart, as drawn but not by the schedule. Prints one line of JSON.
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <random>
#include "HaulWatch.h"
#include "ThawCart.h"
constexpr double Pace=1.1142,Lane=2.47,Bar=1.25;
static double High(double X,double Y){return 6.6*std::sin(X*.0033+Y*.002)+3.4*std::cos(Y*.0051)+.14*std::sin(X*.018-Y*.027)+.042*std::sin(Y*.089+X*.052);}
static double Grade(double X,double Y){const double Cx=-1327.273804,Cy=310.242434,Ax=.11120746,Ay=.99379721;return High(Cx+Ax*X-Ay*Y,Cy+Ay*X+Ax*Y)-High(Cx,Cy);}
// The cart as it was before she looked ahead has no Wary: this runs that one too.
template<class T> static void Warn(T& C,bool On){if constexpr(requires{C.Wary;})C.Wary=On;}
int main(int Count,char** Is)
{
    if(Count<5)return 2;
    const int Kind=std::atoi(Is[2]),Runs=std::atoi(Is[3]);
    const double D=1./std::atof(Is[4]),From=Count>6?std::atof(Is[5]):-26.,To=Count>6?std::atof(Is[6]):-5.;
    FHaulGround Ground;
    Ground.Lay(-29.5,1.5,-1.4,4.6);
    FILE* In=std::fopen(Is[1],"rb");
    if(!In)return 3;
    for(double T[3][3];std::fread(T,8,9,In)==9;)Ground.Add(T[0],T[1],T[2]);
    std::fclose(In);Ground.Finish(Grade,Grade);
    double Lead=0.,HerLead=0.,Lag=0.;
    long New=0,Inside=0,Holds=0;int Over=0,Met=0;
    for(int Run=0;Run<Runs;++Run)
    {
        std::mt19937 Dice(unsigned(Run*7+Kind));
        auto U=[&]{return Dice()/4294967296.;};
        const double Meet=From+U()*(To-From),Side=(U()-.5)*2.4;
        const double Way=Kind==0?1.5708*(U()<.5?1:-1)+(U()-.5)*.8:Kind==1?3.1416+(U()-.5)*.3:U()*6.2832;
        const double Speed=.7+U()*.7,Till=4.5/Pace+(U()-.5)*3.,Vx=std::cos(Way)*Speed,Vy=std::sin(Way)*Speed;
        double X=Meet-4.5,Px=Meet-Vx*Till,Py=Side-Vy*Till,Aside=0.;
        FHaulWatch::FWho Who;
        // Not someone who stands at the cart before it is there.
        if(Kind<3 && Px-X>-3.2 && Px-X<2.5 && std::fabs(Py)<1.7)continue;
        const double Out=1.+U()*4.,Stays=.2+U()*2.;
        int Turn=1,Mine=0;bool Gives=false,Held=false;
        FThawCart Cart;FThawCart::FPlace Place;
        Place.X=X-Bar;Place.Y=Lane;Place.Floor=Ground.At(Place.X,Lane);
        Cart.Put(&Ground,Place,Pace);
        for(double T=0.;T<16. && X<-3.3;T+=D)
        {
            bool Hold=false,Soon=false;double Ox=99.,Oy=0.;
            if(Kind==3){Hold=T>Out && T<Out+Stays;Soon=Hold;}
            else
            {
                Px+=Vx*D;Py+=Vy*D;Ox=Px-X;
                const bool InWay=Ox>0. && Ox<2. && std::fabs(Py+Aside)<.9;
                if(InWay && !Gives){Gives=true;Turn=Py+Aside>=0.?1:-1;}
                if(InWay)Aside=std::clamp(Aside+Turn*D,-1.4,1.4);
                else if(Gives && std::hypot(Ox,Py+Aside)>1.5 && FHaulWatch::Cart(Ox,Py+Aside)>1.){Aside-=std::clamp(Aside,-D,D);Gives=Aside!=0.;}
                Oy=Py+Aside;
                Who.See(Px,Oy,D);
                Hold=FHaulWatch::Stops(Ox,Oy);Soon=Hold || FHaulWatch::Soon(Ox,Oy,Who.Vx,Who.Vy,Pace);
            }
            Holds+=Hold && !Held;Held=Hold;
            const double Go=Hold?0.:Pace;
            X+=Go*D;Ox-=Go*D;Place.X=X-Bar;Place.Floor=Ground.At(Place.X,Lane);
            Warn(Cart,Soon);
            Cart.Tick(D,Go,false,&Ground,Place);
            Lead=std::fmax(Lead,Cart.Cart);HerLead=std::fmax(HerLead,Cart.Mara);Lag=std::fmax(Lag,-Cart.Cart);
            const double Is_=FHaulWatch::Cart(Ox-Cart.Cart,Oy),Plan=FHaulWatch::Cart(Ox,Oy);
            New+=(Is_<.22 || std::hypot(Ox-Cart.Mara,Oy)<.45) && !(Plan<.22 || std::hypot(Ox,Oy)<.45);
            if(Is_<=0. && Plan>0.){++Inside;++Mine;}
        }
        Over+=Mine>8;++Met;
    }
    std::printf("{\"met\":%d,\"lead\":%.4f,\"her\":%.4f,\"lag\":%.4f,\"holds\":%.2f,\"new\":%.2f,\"inside\":%.3f,\"over\":%d}\n",Met,Lead,HerLead,Lag,double(Holds)/Met,double(New)/Met,double(Inside)/Met,Over);
}
