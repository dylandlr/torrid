// g++ -std=c++20 -O2 -I Source/Torrid Tools/soundbank/path_test.cpp -o /tmp/path_test && /tmp/path_test
#include "SoundPath.h"
#include <chrono>
#include <cstdio>
#include <random>
using namespace SoundPath;
static int Bad=0;
static void Ok(bool Good,const char* What,double Got=0.){std::printf("%s %s (%.3f)\n",Good?"ok  ":"FAIL",What,Got);Bad+=!Good;}
int main()
{
    const std::vector<FHouse> One{{0,0,1,0,5,5,12}};                 // 10 x 10 m, 12 m high
    auto Free=Trace(One,{-10,20,1.5},{10,20,1.5});
    Ok(Free.Clear && Free.Gain==1. && Free.Cutoff==20000.,"nothing in the way: untouched",Free.Metres);
    auto Behind=Trace(One,{0,8,1.5},{0,-8,1.5});
    const double Round=2.*std::hypot(5.12,8-5.12)+10.24;
    Ok(!Behind.Clear && std::abs(Behind.Metres-Round)<.01,"behind a house: round two corners",Behind.Metres-Round);
    Ok(std::abs(std::abs(Behind.From.X)-5.12)<.01 && Behind.From.Y<0.,"heard from the listener's corner",Behind.From.X);
    Ok(Behind.Gain<.5 && Behind.Cutoff<3500.,"quieter and duller",Behind.Cutoff);
    auto Edge=Trace(One,{5.4,8,1.5},{4.4,-8,1.5});
    Ok(!Edge.Clear && Edge.Gain>Behind.Gain*1.4 && Edge.Cutoff>Behind.Cutoff*1.4,"just round one corner: less so",Edge.Gain);
    Ok(Trace(One,{0,40,30},{0,-40,30}).Clear,"above the roof: clear");
    const std::vector<FHouse> Row{{0,0,1,0,60,4,6}};                 // a long low terrace
    auto Over=Trace(Row,{0,20,1.5},{0,-20,1.5});
    Ok(!Over.Clear && Over.Metres<44. && Over.From.Z>5.9,"a long row: over the roof",Over.Metres);
    double Last=2.;bool Falls=true;
    for(double X=5.2;X>=0.;X-=.1){const double G=Trace(One,{X,8,1.5},{X,-8,1.5}).Gain;Falls&=G<=Last+1.e-9;Last=std::min(Last,G);}
    Ok(Falls,"fades steadily as the house comes between",Last);
    double Jump=0.,Was=1.;
    for(double X=7.;X>=0.;X-=.05){const double G=Trace(One,{X,8,1.5},{X,-8,1.5}).Gain;Jump=std::max(Jump,20*std::log10(Was/G));Was=G;}
    Ok(Jump<3.,"no jump over 3 dB in 5 cm",Jump);
    Ok(std::abs(Doppler(0)-1)<1e-12 && std::abs(Doppler(15)-1.0457)<.001 && std::abs(Doppler(-15)-.9581)<.001,"15 m/s: 4.6 % up, 4.2 % down",Doppler(15));
    double Gap=0.;for(double T=0.;T<=1.;T+=.01)Gap=std::max(Gap,std::abs(Unfade(Fade(T))-T));
    Ok(Gap<1e-9 && Fade(-1)==1. && Fade(2)==0.,"level and distance turn into each other",Gap);
    auto Alley=Echo({{0,7,1,0,40,5,14},{0,-7,1,0,40,5,14}},{0,0,1.5});       // walls 2 m away
    auto Street=Echo({{0,17,1,0,40,5,14},{0,-17,1,0,40,5,14}},{0,0,1.5});    // walls 12 m away
    auto Field=Echo({},{0,0,1.5});
    Ok(Alley.Delay<Street.Delay && Alley.Wet>Street.Wet*1.3 && Street.Wet>Field.Wet,"alley answers sooner and stronger than a street",Alley.Wet/Street.Wet);
    Ok(Street.Decay>Alley.Decay,"a street rings longer",Street.Decay-Alley.Decay);
    // A town of 300 random houses: any two points must give a finite answer, the same both ways, never shorter than the straight line.
    std::mt19937 R(7);std::uniform_real_distribution<double> P(-90,90),H(4,9),T(0,3.14);
    std::vector<FHouse> Town;for(int I=0;I<300;++I){const double A=T(R);Town.push_back({P(R),P(R),std::cos(A),std::sin(A),H(R),H(R),3*H(R)});}
    bool Fine=true;double Worst=0.;int Shut=0;const auto T0=std::chrono::steady_clock::now();const int N=2000;double Most=0.;
    for(int I=0;I<N;++I)
    {
        FPoint A{P(R)*.3,P(R)*.3,1.5},B{A.X+P(R)*.25,A.Y+P(R)*.25,1.5+(I%5)};
        const auto S=std::chrono::steady_clock::now();
        auto F=Trace(Town,A,B);
        Most=std::max(Most,std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-S).count());
        auto G=Trace(Town,B,A);
        Shut+=!F.Clear;Fine&=std::isfinite(F.Metres)&&F.Metres>=Long(A-B)-1e-9&&F.Gain>0.&&F.Gain<=1.;Worst=std::max(Worst,std::abs(F.Metres-G.Metres));
    }
    const double Ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-T0).count()/(2*N);
    Ok(Fine && Shut>N/4,"random town: finite and never shorter than straight",Shut);
    Ok(Worst<.05,"the same both ways",Worst);
    Ok(Ms<.25,"mean ms for one sound",Ms);std::printf("     longest %.2f ms\n",Most);
    std::printf(Bad?"%d FAILED\n":"all good\n",Bad);return Bad!=0;
}
