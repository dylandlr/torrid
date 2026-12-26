// Checks Source/Torrid/TideWeld.h on real model files: every corner must read back bit for bit.
// g++ -O2 -std=c++17 -pthread Tools/OakumMotion/test_tide_weld.cpp -lz -o /tmp/weld && /tmp/weld Content/Models/Streets.tide ...
#include "../../Source/Torrid/TideWeld.h"
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <thread>
#include <vector>
#include <zlib.h>
struct Part{size_t At;int32_t Size,Packed;};
int main(int Count,char** Files)
{
    bool Good=Count>1;
    for(int F=1;F<Count;++F)
    {
        std::ifstream In(Files[F],std::ios::binary);
        const std::vector<char> D((std::istreambuf_iterator<char>(In)),{});
        int32_t Parts=0;
        if(D.size()<8){printf("%s cannot be read\n",Files[F]);Good=false;continue;}
        std::memcpy(&Parts,D.data()+4,4);
        std::vector<Part> All;
        size_t At=8;
        for(int I=0;I<Parts;++I)
        {
            Part P;
            std::memcpy(&P.Size,D.data()+At+32,4);std::memcpy(&P.Packed,D.data()+At+36,4);
            P.At=At+40;At=P.At+P.Packed;All.push_back(P);
        }
        for(unsigned Threads:{1u,std::max(2u,std::thread::hardware_concurrency())})
        {
            std::atomic<int> Next{0};
            std::atomic<long long> Corners{0},Kept{0},Wrong{0};
            const auto Began=std::chrono::steady_clock::now();
            auto Work=[&]
            {
                for(int I;(I=Next++)<Parts;)
                {
                    const Part& P=All[I];
                    std::vector<uint8_t> Raw(P.Size);
                    uLongf Size=P.Size;
                    if(uncompress(Raw.data(),&Size,reinterpret_cast<const Bytef*>(D.data()+P.At),P.Packed)!=Z_OK||Size!=uLongf(P.Size)){++Wrong;continue;}
                    const int32_t N=P.Size/72;
                    uint32_t Entries=1;while(Entries<uint32_t(N)*2)Entries*=2;
                    std::vector<int32_t> Table(Entries,-1),First(N);
                    std::vector<uint32_t> Index(N);
                    const int32_t K=TideWeld::Merge(Raw.data(),N,Table.data(),Entries,Index.data(),First.data());
                    for(int32_t C=0;C<N;++C)
                        if(Index[C]>=uint32_t(K)||std::memcmp(&Raw[size_t(72)*C],&Raw[size_t(72)*First[Index[C]]],72))++Wrong;
                    Corners+=N;Kept+=K;
                }
            };
            std::vector<std::thread> Pool;
            for(unsigned T=0;T<Threads;++T)Pool.emplace_back(Work);
            for(auto& T:Pool)T.join();
            const double Ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-Began).count();
            printf("%s threads %u corners %lld kept %lld wrong %lld ms %.0f\n",Files[F],Threads,Corners.load(),Kept.load(),Wrong.load(),Ms);
            Good=Good&&!Wrong;
        }
    }
    puts(Good?"PASS":"FAIL");
    return Good?0:1;
}
