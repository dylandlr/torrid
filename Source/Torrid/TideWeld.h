#pragma once
#include <cstdint>
#include <cstring>
// Merges the identical corners of one part of a .tide file. Plain C++, so Tools/OakumMotion/test_tide_weld.cpp can run it without Unreal.
namespace TideWeld
{
    constexpr int Stride=72; // 18 floats a corner
    // Only corners equal in all 72 bytes become one, so every triangle keeps exactly the values it had.
    // Table needs a power of two of entries, more than Corners, all -1. Index gets one entry a corner; First says which corner each
    // kept one came from. Returns how many were kept, in the order they first appear.
    inline int32_t Merge(const uint8_t* Data,int32_t Corners,int32_t* Table,uint32_t Entries,uint32_t* Index,int32_t* First)
    {
        int32_t Kept=0;
        for(int32_t I=0;I<Corners;++I)
        {
            const uint8_t* P=Data+size_t(Stride)*I;
            uint64_t Hash=0x9E3779B97F4A7C15ull,Word;
            for(int K=0;K<Stride;K+=8)
            {
                std::memcpy(&Word,P+K,8);
                Hash=(Hash^Word)*0xFF51AFD7ED558CCDull;
                Hash^=Hash>>32;
            }
            uint32_t Slot=uint32_t(Hash)&(Entries-1);
            while(Table[Slot]>=0&&std::memcmp(P,Data+size_t(Stride)*First[Table[Slot]],Stride))Slot=(Slot+1)&(Entries-1);
            if(Table[Slot]<0){Table[Slot]=Kept;First[Kept++]=I;}
            Index[I]=uint32_t(Table[Slot]);
        }
        return Kept;
    }
}
