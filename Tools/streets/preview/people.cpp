// Walks LanePeople.inl through 200 seconds of clock and fails if anyone jumps, spins, overlaps or leaves their path.
//   g++ -std=c++20 -w -O1 -I Tools/streets/preview -I Source/Torrid Tools/streets/preview/people.cpp -o people && ./people
#include "unreal.h"
#include <cassert>
// In the game these two sit inside VeyMetro and LanePeople.inl is included after it closes. Keep it so here.
namespace VeyMetro{
using V=FVector2D;using Z=FVector;
static V Left(V D){return V(-D.Y,D.X);}
struct FJobLeg{TArray<Z> Points;TArray<double> Distances;double Facing=0,Hold=0,Run=0,Ease=0,Start=0;};
struct FRoundPose{Z Base;double Yaw=0,Travel=0,Walk=0,Work=0,Seconds=0;bool Stationary=false;double Chat=0;};
namespace HallLane{static const V From(52.72,56.56),To(-48.97,71.28);static V Run(){return (To-From).GetSafeNormal();}static V At(double U,double R){return From+Run()*U+Left(Run())*R;}}
}
#include "LanePeople.inl"
int main()
{
    using namespace VeyMetro;using namespace LanePeople;feenableexcept(FE_INVALID);constexpr double Dt=1/60.;int Bad=0;
    for(int Shop=0;Shop<2;++Shop)
    {
        double Near=9.,Fast=0.,Spin=0.,Off=0.;V Was[22];double Yaw[22];bool Has[22]={};
        for(double T=1000.;T<1200.;T+=Dt)
        {
            V Now[22];bool On[22]={};
            for(int I=0;I<22;++I)
            {
                FAct A;if(Shop){if(!InShop(I,T,A))continue;}else{if(!InQueue(I))continue;A=AtTap(I,T);}
                FJobLeg L;FRoundPose P;Give(A,L,P,[](V Q){return Z(Q,0)*100.;});
                for(int K=1;K<L.Distances.Num();++K)if(L.Distances[K]<=L.Distances[K-1])++Bad;
                if(!A.Still && A.Travel*100.>L.Distances.Last()+.5)++Bad;
                if(Has[I]){Fast=std::max(Fast,(A.Here-Was[I]).Size()/Dt);Spin=std::max(Spin,std::fabs(Between(Yaw[I],A.Yaw)));}
                Was[I]=Now[I]=A.Here;Yaw[I]=A.Yaw;Has[I]=On[I]=true;
                if(!Shop){const V D=A.Here-From,R=Run();const double U=D.X*R.X+D.Y*R.Y,W=D.Y*R.X-D.X*R.Y;Off=std::max(Off,std::max(-2.75-W>0?0.:W+2.75,U<89.85 && W<-6.8?1.:0.));}
            }
            for(int I=0;I<22;++I)for(int J=0;J<I;++J)if(On[I] && On[J])Near=std::min(Near,(Now[I]-Now[J]).Size());
        }
        const bool Ok=Near>.6 && Fast<1. && Spin<4. && Off<=0.;Bad+=!Ok;
        printf("%s %s: nearest two %.2f m, fastest %.2f m/s, most turn in a frame %.1f degrees\n",Ok?"ok  ":"FAIL",Shop?"tea shop":"tap queue",Near,Fast,Spin);
    }
    return Bad?1:0;
}
