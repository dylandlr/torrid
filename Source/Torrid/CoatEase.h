// Evens out the coat's bone weights around both armpits when it loads. The authored weights change so sharply there that
// a raised arm pulls single triangles to ten times their length. Works on plain arrays, so Tools/test_coat_ease.py can run
// it on any computer. The mesh asset is only read.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <map>
#include <tuple>
#include <vector>

namespace CoatEase
{
struct FArm { double Joint[3]; };           // the upper arm's joint at rest, in the mesh's own space, cm
constexpr int Rounds=60,Keep=4;
constexpr double Pull=.6,Reach=22.,Edge=8.; // smoothing per round; radius and soft rim of the treated region, cm

// 1 well inside the region, 0 outside. The centre sits 16 cm below the joint, slightly toward the ribs.
inline double Share(const double* P,const FArm& A)
{
    const double Side=A.Joint[0]<0.?-1.:1.;
    const double X=P[0]-(A.Joint[0]-1.5*Side),Y=P[1]-A.Joint[1],Z=(P[2]-(A.Joint[2]-16.))*.8;
    double T=std::clamp((Reach-std::sqrt(X*X+Y*Y+Z*Z))/Edge,0.,1.);
    T=T*T*(3.-2.*T);
    return T*std::clamp((P[0]*Side-6.)/5.,0.,1.);
}

// Point: 3 per vertex. Tri: 3 vertex numbers per triangle. Weight: Bones per vertex, each row summing to 1.
// Changes only rows whose vertex lies in a region, and gives vertices at one place the same row. Returns how many changed.
inline int Smooth(const std::vector<double>& Point,const std::vector<uint32_t>& Tri,int Bones,const std::vector<FArm>& Arms,std::vector<float>& Weight)
{
    const int N=int(Point.size()/3);
    std::map<std::tuple<int64_t,int64_t,int64_t>,int> Seen;
    std::vector<int> Place(N),First;
    for(int I=0;I<N;++I)
    {
        auto Cell=[&](int K){return int64_t(std::llround(Point[I*3+K]/.002));};
        const auto Found=Seen.emplace(std::make_tuple(Cell(0),Cell(1),Cell(2)),int(First.size()));
        if(Found.second)First.push_back(I);
        Place[I]=Found.first->second;
    }
    const int M=int(First.size());
    std::vector<double> Part(M,0.);
    for(int I=0;I<M;++I)for(const auto& A:Arms)Part[I]=std::max(Part[I],Share(&Point[First[I]*3],A));
    std::vector<std::vector<std::pair<int,double>>> Near(M);
    auto Link=[&](int A,int B)
    {
        if(A==B||Part[A]<=0.)return;
        for(const auto& E:Near[A])if(E.first==B)return;
        const double* P=&Point[First[A]*3];const double* Q=&Point[First[B]*3];
        const double L=std::sqrt((P[0]-Q[0])*(P[0]-Q[0])+(P[1]-Q[1])*(P[1]-Q[1])+(P[2]-Q[2])*(P[2]-Q[2]));
        Near[A].emplace_back(B,1./std::max(L,.05));
    };
    for(size_t I=0;I+2<Tri.size();I+=3)for(int K=0;K<3;++K)
    {
        const int A=Place[Tri[I+K]],B=Place[Tri[I+(K+1)%3]];
        Link(A,B);Link(B,A);
    }
    std::vector<int> Work;
    for(int I=0;I<M;++I)if(Part[I]>0.&&!Near[I].empty())Work.push_back(I);
    std::vector<double> W(size_t(M)*Bones),Next(Work.size()*Bones);
    for(int I=0;I<M;++I)for(int B=0;B<Bones;++B)W[size_t(I)*Bones+B]=Weight[size_t(First[I])*Bones+B];
    for(int Round=0;Round<Rounds;++Round)
    {
        for(size_t K=0;K<Work.size();++K)
        {
            const int I=Work[K];double Sum=0.;
            double* Out=&Next[K*Bones];std::fill(Out,Out+Bones,0.);
            for(const auto& E:Near[I])
            {
                Sum+=E.second;const double* In=&W[size_t(E.first)*Bones];
                for(int B=0;B<Bones;++B)Out[B]+=In[B]*E.second;
            }
            const double* Now=&W[size_t(I)*Bones];
            for(int B=0;B<Bones;++B)Out[B]=Now[B]+Part[I]*Pull*(Out[B]/Sum-Now[B]);
        }
        for(size_t K=0;K<Work.size();++K)std::copy(&Next[K*Bones],&Next[K*Bones]+Bones,&W[size_t(Work[K])*Bones]);
    }
    std::vector<char> Done(M,0);std::vector<int> Order(Bones);
    for(const int I:Work)
    {
        double* Row=&W[size_t(I)*Bones];Done[I]=1;
        for(int B=0;B<Bones;++B)Order[B]=B;
        std::stable_sort(Order.begin(),Order.end(),[&](int A,int B){return Row[A]>Row[B];});
        double Sum=0.;
        for(int B=0;B<Bones;++B)if(B<Keep)Sum+=Row[Order[B]];else Row[Order[B]]=0.;
        for(int B=0;B<Bones;++B)Row[B]/=Sum;
    }
    int Count=0;
    for(int I=0;I<N;++I)if(Done[Place[I]])
    {
        for(int B=0;B<Bones;++B)Weight[size_t(I)*Bones+B]=float(W[size_t(Place[I])*Bones+B]);
        ++Count;
    }
    return Count;
}

// Whole steps of 1/255 that add up to 255; the rounding error goes to the strongest bone.
inline void Steps(const float* Row,int Bones,std::vector<std::pair<int,int>>& Out)
{
    Out.clear();
    for(int B=0;B<Bones;++B)if(const int S=int(std::lround(Row[B]*255.f)))Out.emplace_back(B,S);
    std::stable_sort(Out.begin(),Out.end(),[](const auto& A,const auto& B){return A.second>B.second;});
    int Sum=0;for(const auto& E:Out)Sum+=E.second;
    if(!Out.empty())Out[0].second+=255-Sum;
}
}
