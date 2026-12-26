// What the thaw cart can climb, without Unreal: climb KIND RISE SKEW COUNT WOUND. She pulls it at .7 m/s at KIND step (COUNT steps of
// RISE metres, .3 m deep), or slope (RISE metres a metre, for 12 m), met SKEW degrees askew, the spring at the share WOUND. She waits
// for the cart when it hangs back. One line of JSON. Tools/test_haul.py checks the limits with it.
#include <cstdio>
#include <cstdlib>
#include "ThawCart.h"
int main(int Count,char** Is)
{
    if(Count<6)return 2;
    const bool Slope=Is[1][1]=='l';
    const double Rise=std::atof(Is[2]),Skew=std::tan(std::atof(Is[3])*.0174532925),Steps=std::atof(Is[4]),Far=Slope?14.:.3*(Steps-1.)+2.,D=1./60.;
    auto High=[&](double X,double Y){const double U=X-Y*Skew;return U<0.?0.:Slope?Rise*std::fmin(12.,U):Rise*std::fmin(Steps,std::floor(U/.3)+1.);};
    FHaulGround Ground;
    Ground.Lay(-6.,18.,-1.4,1.4);Ground.Finish(High,High);
    FThawCart Cart;FThawCart::FPlace Place;
    Cart.Wound=Cart.Store*std::atof(Is[5]);Place.X=-3.;Place.Y=0.;
    Cart.Put(&Ground,Place,.7);
    double T=0.,Hard=0.,Down=0.,Low=Cart.Wound;
    for(;T<60. && Place.X+Cart.Cart<Far;T+=D)
    {
        const double Go=.7*std::fmin(1.,std::fmax(0.,1.+(Cart.Cart+.15)/.35));
        Place.X+=Go*D;Place.Floor=Ground.At(Place.X,0.);
        Cart.Tick(D,Go,false,&Ground,Place);
        Hard=std::fmax(Hard,Cart.Pull);Down=std::fmax(Down,-Cart.BarPush);Low=std::fmin(Low,Cart.Wound);
    }
    std::printf("{\"there\":%d,\"seconds\":%.1f,\"hard\":%.0f,\"down\":%.0f,\"work\":%.0f,\"lifted\":%.0f,\"lowered\":%.0f,\"least\":%.0f,\"wound\":%.0f}\n",Place.X+Cart.Cart>=Far,T,Hard,Down,Cart.HerWork,Cart.Lifted,Cart.Lowered,Low,Cart.Wound);
}
