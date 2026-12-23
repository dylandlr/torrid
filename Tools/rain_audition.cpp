// Build as a standalone C++20 program. Inputs: path to RainScore.bank and an
// output folder. Produces raw stereo s16le at 44100 Hz for listening tests.
#include "../Source/Torrid/RainScore.h"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>

using namespace RainScore;
namespace fs = std::filesystem;

static uint32_t Checksum(const std::vector<uint8_t>& Data)
{
    uint32_t Table[256];
    for (unsigned I=0; I<256; ++I)
    {
        uint32_t V=I;
        for (int B=0; B<8; ++B) V=(V>>1)^((V&1) ? 0xedb88320u : 0);
        Table[I]=V;
    }
    uint32_t C=~0u;
    for (size_t I=12; I<Data.size(); ++I) C=Table[(C^Data[I])&255]^(C>>8);
    return ~C;
}

static void Require(bool Good, const char* Message)
{
    if (!Good) throw std::runtime_error(Message);
}

int main(int argc, char** argv)
{
    Require(argc==3, "rain_audition BANK OUTPUT_DIRECTORY");
    const fs::path Folder(argv[2]);
    fs::create_directories(Folder);
    std::vector<uint8_t> Bytes(fs::file_size(argv[1]));
    std::ifstream Bank(argv[1], std::ios::binary);
    Require(bool(Bank.read(reinterpret_cast<char*>(Bytes.data()), Bytes.size())), "bank read");
    const uint32_t Check=Checksum(Bytes);
    auto Open=[&](Player& P) { return P.Open(Bytes.data(), int(Bytes.size()), Check); };
    Player Mixer, Bad;
    Require(!Bad.Open(Bytes.data(), 11, Check), "short header");
    Require(!Bad.Open(Bytes.data(), int(Bytes.size())-1, Check), "short payload");
    Require(!Bad.Open(Bytes.data(), int(Bytes.size()), Check^1), "bad checksum");
    Bytes[Bytes.size()-29]^=128;
    Require(!Open(Bad), "bad directory");
    Bytes[Bytes.size()-29]^=128;
    Require(Open(Mixer), "bank invalid");
    // A quiet line should lower the bus while leaving the note positions
    // untouched. Compare against an uninterrupted player on the same clock.
    Player Bed, Line;
    Require(Open(Bed) && Open(Line), "dialogue setup");
    Scene Reading{0,0,true,false,false,true,false,1.f};
    Bed.Set(Reading);
    Line.Set(Reading);
    int16_t A[1024], B[1024];
    double Full=0, Soft=0;
    for (int Block=0; Block<640; ++Block)
    {
        if (Block==128 || Block==384)
        {
            Reading.Speech = Block==128;
            Line.Set(Reading);
        }
        Bed.Render(A,512);
        Line.Render(B,512);
        if (Block<128 || Block>550)
            Require(!std::memcmp(A,B,sizeof(A)), "speech restarted the score");
        if (Block>=200 && Block<384)
            for (int I=0; I<1024; ++I)
            {
                Full+=double(A[I])*A[I];
                Soft+=double(B[I])*B[I];
            }
    }
    Require(Full>0 && std::abs(std::sqrt(Soft/Full)-.64)<.003, "speech level");
    auto Render=[](Player& P, Scene S, int Frames, std::ofstream& File)
    {
        P.Set(S);
        constexpr int Sizes[]={307,1024,511,1024,1,198,513};
        int16_t Buffer[2048];
        for (int I=0; Frames>0; ++I)
        {
            const int N=std::min(Frames,Sizes[I%7]);
            P.Render(Buffer,N);
            for (int J=0; J<N*2; ++J)
                Require(std::abs(int(Buffer[J]))<32767, "clipped music");
            File.write(reinterpret_cast<const char*>(Buffer), N*4);
            Frames-=N;
        }
        Require(bool(File), "audio write");
    };
    Scene S{0,0,false,false,false,false,false,1.f};
    std::ofstream Demo(Folder/"Audition.pcm",std::ios::binary);
    auto Play=[&](int Tenths) { Render(Mixer,S,Tenths*Page,Demo); };
    Play(150);
    S.Dialogue=S.Quiet=true; Play(65);
    S.Speech=true; Play(45);
    S.Speech=S.Dialogue=S.Quiet=false; Play(70);
    S.Flight=1; Play(85);
    S.Flight=2; S.Call=true; Play(17);
    S.Call=false; Play(73);
    S.Flight=3; Play(100);
    S.Flight=0; Play(65);
    S.Area=2; Play(214);
    S.Dialogue=S.Quiet=true; Play(65);
    S.Dialogue=S.Quiet=false; Play(81);
    S.Finale=true; Play(196);
    S.LocalGain=0; Play(12);
    Demo.close();
    for (int I=0; I<Count; ++I)
    {
        Player Solo;
        Require(Open(Solo), "reopen");
        const auto Length=WordAt(Bytes.data()+Bytes.size()-4*(Count-I));
        S={I==Vault ? 2u : 0u, I==Fight ? 3u : 0u, I==Conversation, false, false,
           I==Conversation, I==Coda, 1.f};
        const fs::path Path=Folder/(std::to_string(I)+".pcm");
        std::ofstream File(Path,std::ios::binary);
        Render(Solo,S,int(Length)+Rate*4,File);
        File.close();
        std::ifstream CheckFile(Path,std::ios::binary);
        auto Sample=[&](uint32_t Frame)
        {
            int16_t Pair[2];
            CheckFile.seekg(std::streamoff(Frame)*4);
            Require(bool(CheckFile.read(reinterpret_cast<char*>(Pair),4)), "render read");
            return std::array<int,2>{Pair[0],Pair[1]};
        };
        if (I==Coda)
        {
            Solo.Render(A,512);
            for (auto V : A) Require(V==0, "coda repeated");
            std::cout << "Coda ends at " << Length << " frames\n";
            continue;
        }
        auto Left=Sample(Length-1), Right=Sample(Length);
        for (int Ch=0; Ch<2; ++Ch)
            Require(std::abs(Left[Ch]-Right[Ch])<1024, "discontinuity at loop");
        if (I!=Conversation)
        {
            // Dialogue also plays the longer location bed underneath.
            int Peak=0;
            for (uint32_t N=Rate*3; N<Rate*4; N+=97)
            {
                auto Pair=Sample(N);
                Require(Pair==Sample(Length+N), "desynchronized loop");
                Peak=std::max(Peak,std::abs(Pair[0]));
            }
            Require(Peak>10, "silent loop");
        }
        std::cout << "Cue " << I << " wraps at " << Length << " frames\n";
    }
    std::ofstream Stress(Folder/"Interruptions.pcm",std::ios::binary);
    for (unsigned I=0; I<320; ++I)
    {
        S={I%6,(I/4)%4,I%9==0,I%7==0,I%11==0,I%3==0,I%17==0,I%5 ? 1.f : .07f};
        Render(Mixer,S,int(1001+I*13),Stress);
    }
    std::cout << "PASS bank, speech gain, loop seams, coda, headroom and interrupted fades\n";
}
