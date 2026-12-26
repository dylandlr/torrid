// g++ -std=c++20 -O2 -I Source/Torrid Tools/soundbank/ear_test.cpp -o /tmp/ear_test && /tmp/ear_test
#include "EarModel.h"
#include <cstdio>
#include <random>
using namespace EarModel;
static int Bad=0;
static void Ok(bool Good,const char* What,double Got=0.){std::printf("%s %s (%.3f)\n",Good?"ok  ":"FAIL",What,Got);Bad+=!Good;}
static constexpr double Rate=48000.,Tau=6.283185307179586;
struct FHeard{double Later,Low,Mid,High,Left,Right;}; // ms the right ear hears it later; right minus left in dB; level of each ear in dB
static std::vector<float> Play(const std::vector<float>& In,double Side,int Block=1024)
{
    FVoice V;V.Start(Rate);std::vector<float> Out(In.size()*2);
    for(size_t I=0;I<In.size();I+=Block)V.Run(&In[I],&Out[2*I],int(std::min(In.size()-I,size_t(Block))),Side,1.);
    return Out;
}
static double Tone(double Hz,double Side,int Ear)
{
    std::vector<float> In(9600);for(size_t I=0;I<In.size();++I)In[I]=float(std::sin(Tau*Hz*I/Rate));
    const auto Out=Play(In,Side);double P=0.;for(size_t I=4800;I<9600;++I)P+=Out[2*I+Ear]*Out[2*I+Ear];
    return 10.*std::log10(P/2400.);
}
static FHeard Listen(double Side,const std::vector<float>& Noise)
{
    const auto Out=Play(Noise,Side);FHeard H{};double Best=-1.e9;
    // Slightly smoothed noise, compared at every shift; a parabola through the best three finds the part of a sample.
    const int N=int(Noise.size());std::vector<double> C(121);
    std::vector<double> Y[2];for(int E=0;E<2;++E){Y[E].resize(N);double L=0.;for(int I=0;I<N;++I){L+=.12*(Out[2*I+E]-L);Y[E][I]=L;}}
    for(int S=-60;S<=60;++S){double P=0.;for(int I=200;I<N-200;++I)P+=Y[1][I+S]*Y[0][I];C[S+60]=P;}
    int At=0;for(int S=1;S<120;++S)if(C[S]>Best){Best=C[S];At=S;}
    H.Later=(At-60+.5*(C[At-1]-C[At+1])/(C[At-1]-2*C[At]+C[At+1]))/Rate*1000.;
    H.Low=Tone(250,Side,1)-Tone(250,Side,0);H.Mid=Tone(2000,Side,1)-Tone(2000,Side,0);H.High=Tone(8000,Side,1)-Tone(8000,Side,0);
    return H;
}
int main()
{
    std::mt19937 Dice(1905);std::uniform_real_distribution<float> Any(-.5f,.5f);
    std::vector<float> Noise(12000);for(auto& X:Noise)X=Any(Dice);
    // All the way round, every 15 degrees. The two halves must mirror each other, and front and back must agree.
    double Mirror=0.,Mean=0.,Order=1.e9,Last=0.;
    std::printf("angle  right later ms   250 Hz   2 kHz   8 kHz, right minus left in dB\n");
    for(int A=0;A<360;A+=15)
    {
        const double S=std::sin(A*Tau/360.);const auto H=Listen(S,Noise),M=Listen(-S,Noise);
        if(A%30==0)std::printf("%5d %15.2f %8.1f %7.1f %7.1f\n",A,H.Later,H.Low,H.Mid,H.High);
        Mirror=std::max({Mirror,std::abs(H.Later+M.Later)*10.,std::abs(H.Low+M.Low),std::abs(H.Mid+M.Mid),std::abs(H.High+M.High)});
        if(A && A<=90){Order=std::min(Order,H.High-Last);}
        if(A<=90)Last=H.High;
        Mean=std::max(Mean,std::abs(H.Later+Radius/Speed*(std::asin(S)+S)*1000.));
    }
    Ok(Mirror<.05,"left and right mirror each other",Mirror);
    Ok(Mean<.12,"the delay is a real head's at every angle, ms off at most",Mean);
    Ok(Order>.3,"every 15 degrees further round is clearer, dB at least",Order);
    for(double S:{0.,std::sin(Tau/2.)})
    {
        const auto H=Listen(S,Noise);Ok(std::abs(H.Later)<.002 && std::abs(H.Low)+std::abs(H.Mid)+std::abs(H.High)<.01,S==0.?"ahead: both ears the same":"behind: both ears the same",H.Later);
    }
    double Flat=0.;for(double Hz:{60.,250.,1000.,4000.,8000.,12000.})for(int E:{0,1})Flat=std::max(Flat,std::abs(Tone(Hz,0.,E)));
    Ok(Flat<.01,"ahead: nothing lost or added up to 12 kHz, dB",Flat);
    const auto L=Listen(-1.,Noise),R=Listen(1.,Noise);
    Ok(L.Later>.6 && L.Later<.75 && R.Later<-.6 && R.Later>-.75,"to the side: the far ear .6 to .75 ms later",L.Later);
    Ok(R.High>12. && R.High<26. && L.High<-12. && L.High>-26.,"to the side: 12 to 26 dB at 8 kHz",R.High);
    Ok(R.Mid>5. && R.Mid<16. && std::abs(R.Low)<2.,"less at 2 kHz, next to nothing at 250 Hz",R.Mid);
    // A head that turns all the way in half a second must not click: no step may be larger than the tone's own.
    std::vector<float> In(48000),Out(96000);for(size_t I=0;I<In.size();++I)In[I]=float(std::sin(Tau*300*I/Rate));
    FVoice V;V.Start(Rate);double Jump=0.;
    for(int I=0;I+1024<=48000;I+=1024)V.Run(&In[I],&Out[2*I],1024,std::sin(Tau*I/24000.),1.);
    for(int I=200;I<46000;++I)for(int E:{0,1})Jump=std::max(Jump,double(std::abs(Out[2*I+2+E]-2*Out[2*I+E]+Out[2*I-2+E])));
    const double Own=std::pow(Tau*300/Rate,2);
    Ok(Jump<Own*2.5,"a turning head doesn't click: bend against the tone's own",Jump/Own);
    double Same=0.;const auto P=Play(Noise,.7,1024),Q=Play(Noise,.7,256);for(size_t I=0;I<P.size();++I)Same=std::max(Same,double(std::abs(P[I]-Q[I])));
    Ok(Same<1.e-6,"the mixer's block size changes nothing",Same);
    std::vector<float> Odd(1024*2);V.Start(Rate);V.Run(Noise.data(),Odd.data(),1024,std::nan(""),1.);bool Finite=true;for(float X:Odd)Finite&=std::isfinite(X);
    Ok(Finite,"a direction that is no number stays harmless");
    V.Start(192000.);V.Run(Noise.data(),Odd.data(),1024,1.,1.);Finite=true;for(float X:Odd)Finite&=std::isfinite(X) && std::abs(X)<2.;
    Ok(Finite,"192 kHz fits the delay line");
    std::printf(Bad?"%d FAILED\n":"all good\n",Bad);return Bad;
}
