#pragma once
#include <algorithm>
#include <cmath>
// How his body comes round after his path while he walks. Degrees and seconds. By key the path turns at once; people take
// about a second for 90 degrees. In a long curve people's hips point a little ahead of their path, the shoulders more, and the
// trunk leans in by half the angle that would balance it. Measured with Tools/human_motion/turning.py.
struct FBodyTurn
{
    static constexpr double Quick=12.,Most=240.,Ease=20.,Hips=.09,Chest=.025,Sharp=120.;
    double Rate=0.,Path=0.;                                       // of the body, and of the path it follows, both eased
    static double Near(double A){A=std::fmod(A+180.,360.);return A<0.?A+180.:A-180.;}
    void Rest(){Live=false;Rate=Path=0.;}
    double Step(double Dt,double Heading,double Target)           // what to add to Heading
    {
        Dt=std::max(Dt,1.e-4);
        if(!Live){Live=true;Last=Target;}
        const double Now=std::clamp(Near(Target-Last)/Dt,-Sharp,Sharp);Last=Target;
        Path+=(Now-Path)*(1.-std::exp(-4.*Dt));
        double Left=Near(Target+Path*(1./Quick+Hips)-Heading);
        if(std::fabs(Left)>150.&&Left*Rate<0.&&std::fabs(Rate)>30.)Left+=Rate>0.?360.:-360.;     // half round: keep to the side he began on
        const double Cap=Most*std::max(1.,std::fabs(Left)/90.);
        Rate+=(std::clamp(Left*Quick,-Cap,Cap)-Rate)*(1.-std::exp(-Ease*Dt));
        return Rate*Dt;
    }
    double Lean(double Speed)const{return std::clamp(.5*std::atan(Speed*Path*Radian/981.)/Radian,-8.,8.);}      // Speed in cm/s
    double Shoulders()const{return Path*Chest;}                   // ahead of the hips
private:
    static constexpr double Radian=.017453292519943295;
    double Last=0.;bool Live=false;
};
