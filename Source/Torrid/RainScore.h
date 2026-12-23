#pragma once

// The same mixer runs in the game and in the offline transition audition.
// Each cue has ONE cursor, shared by all five stereo stems. All positions
// and ramps are in frames of the 44.1 kHz source clock, never game ticks.
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace RainScore
{
    constexpr int Rate = 44100, Page = 4410, Desks = 5;
    enum Cue { Streets, Fight, Vault, Conversation, Coda, Count };
    using Levels = std::array<float, Desks>;

    // One atomic control word on the game thread. No locks, disk access,
    // allocations or references to the pawn from the render thread.
    struct Scene
    {
        unsigned Area, Flight; // 0..5, 0 for exploration or 1..3 in the arena
        bool Dialogue, Speech, Call, Quiet, Finale;
        float LocalGain;

        uint32_t Pack() const
        {
            return Area | Flight << 3 | Dialogue << 5 | Speech << 6 | Call << 7 |
                   Quiet << 8 | Finale << 9 | (uint32_t(LocalGain*65535.f+.5f) << 16);
        }
        static Scene Read(uint32_t Word)
        {
            return { Word&7u, (Word>>3)&3u, bool(Word&32), bool(Word&64), bool(Word&128),
                     bool(Word&256), bool(Word&512), float(Word>>16)/65535.f };
        }
    };

    inline uint32_t WordAt(const uint8_t* Data)
    {
        uint32_t Value;
        std::memcpy(&Value, Data, 4);
        return Value;
    }

    struct Ramp
    {
        float From = 0, To = 0, Level = 0;
        int Length = 0, Left = 0;
        void Aim(float Value, float Seconds)
        {
            if (Value == To) return;
            From = Level;
            To = Value;
            Length = Left = int(Seconds*Rate);
        }
        // Interpolate power with eased endpoints, including mid-fade reversals.
        float Step(int Frames)
        {
            const float Before = Level;
            Left = std::max(0, Left-Frames);
            if (!Left) Level = To;
            else
            {
                const float T = float(Left)/float(Length);
                const float W = T*T*(3.f-2.f*T);
                Level = std::sqrt(W*From*From + (1.f-W)*To*To);
            }
            return (Level-Before)/Frames;
        }
    };

    class Player
    {
        struct Track
        {
            int Frames = 0, Cursor = 0, Index = 0;
            Ramp Stem[Desks];
        };
        Track Music[Count];
        const uint8_t *Pcm = nullptr, *Directory = nullptr;
        std::atomic<uint32_t> Request{0};
        uint32_t Applied = ~0u;
        Ramp Bus;

        void Arrange(Scene State)
        {
            // Long strings, short strings, brass/winds, piano/wire, percussion/sub.
            static constexpr Levels Places[] = {
                {.58f,.37f,.49f,.71f,.38f}, {.51f,.45f,.60f,.64f,.47f},
                {.61f,.48f,.51f,.71f,.60f}, {.56f,.49f,.44f,.70f,.48f},
                {.54f,.43f,.48f,.64f,.40f}, {.51f,.26f,.35f,.63f,.27f}
            };
            static constexpr Levels Waves[] = {
                {.32f,.62f,.33f,.49f,.57f}, {.43f,.60f,.45f,.36f,.59f}, {.51f,.56f,.54f,.30f,.61f}
            };
            Levels Target[Count]{};
            const int Area = State.Area < 6 ? int(State.Area) : 0;
            const Cue Place = Area==2 ? Vault : Streets;
            const bool Talk = State.Dialogue || (State.Speech && !State.Flight);
            if (State.Finale)
                Target[Coda] = {.47f,.33f,.42f,.57f,.37f};
            else if (Talk)
            {
                // Keep the character of the room beneath the clarinet and keys.
                Target[Place] = {.091f,0,0,.046f,Area==2 ? .090f : .015f};
                Target[Conversation] = {.48f,.13f,.37f,.60f,0};
            }
            else if (State.Flight)
                Target[Fight] = Waves[State.Flight-1];
            else
                Target[Place] = Places[Area];

            const float Duck = State.Speech ? .64f : State.Call ? .53f :
                               State.Quiet && !Talk ? .53f : 1.f;
            const bool First = Applied==~0u;
            Bus.Aim(Duck*State.LocalGain, First || State.Speech || State.Call ? .076f : .72f);
            for (int C=0; C<Count; ++C)
                for (int D=0; D<Desks; ++D)
                {
                    const bool Pulse = D==1 || D==4;
                    float Time = 2.4f;
                    if (State.Finale) Time = 1.6f;
                    else if (Talk) Time = C==Conversation ? 1.15f : Pulse ? .17f : .64f;
                    else if (State.Flight)
                        Time = C==Fight ? (Pulse ? .18f : .59f) : .58f;
                    else if (C==Fight) Time = Pulse ? .66f : 1.8f;
                    else if (C==Conversation) Time = 1.35f;
                    Music[C].Stem[D].Aim(Target[C][D], First ? .13f : Time);
                }
        }

        void MixTrack(Track& Song, int Id, float* Out, int Frames)
        {
            bool Audible = false;
            for (const Ramp& Gain : Song.Stem)
                Audible |= Gain.Level>0 || Gain.To>0;
            if (!Audible)
            {
                // Pick up the walk and the conversation where they left off.
                // A fresh fight always gets its pickup and first downbeat.
                if (Id==Fight || Id==Coda) Song.Cursor = 0;
                return;
            }
            while (Frames>0)
            {
                if (Song.Cursor==Song.Frames)
                {
                    if (Id==Coda)
                    {
                        for (Ramp& Gain : Song.Stem) Gain.Step(Frames);
                        return;
                    }
                    Song.Cursor = 0;
                }
                const int Within = Song.Cursor%Page;
                const int N = std::min({Frames, Page-Within, Song.Frames-Song.Cursor});
                const int Base = Song.Index+(Song.Cursor/Page)*Desks;
                for (int D=0; D<Desks; ++D)
                {
                    Ramp& Gain = Song.Stem[D];
                    float Level = Gain.Level;
                    if (Level==0 && Gain.To==0) continue;
                    const float Slope = Gain.Step(N);
                    const uint32_t Block = WordAt(Directory+4*(Base+D));
                    if (!Block) continue;
                    const uint8_t* Data = Pcm + ((Block-1)*Page+Within)*4;
                    for (int F=0; F<N; ++F)
                    {
                        int16_t Pair[2];
                        std::memcpy(Pair, Data+4*F, 4);
                        Out[2*F] += Pair[0]*Level;
                        Out[2*F+1] += Pair[1]*Level;
                        Level += Slope;
                    }
                }
                Song.Cursor += N;
                Frames -= N;
                Out += 2*N;
            }
        }

    public:
        // Little-endian bank owned by the caller through the last callback.
        // Tools/rain_bank.py writes one directory entry per desk per page.
        bool Open(const uint8_t* Data, int Bytes, uint32_t Checksum)
        {
            if (Bytes<40 || std::memcmp(Data,"TORRID01",8) || WordAt(Data+8)!=Checksum) return false;
            const uint8_t* Trailer = Data+Bytes-28;
            if (WordAt(Trailer)!=Rate || WordAt(Trailer+4)!=Page) return false;
            int Entries = 0;
            for (int I=0; I<Count; ++I)
            {
                const uint32_t Frames = WordAt(Trailer+8+4*I);
                if (!Frames || Frames>Rate*600) return false;
                Music[I].Frames = int(Frames);
                Music[I].Index = Entries;
                Entries += ((int(Frames)+Page-1)/Page)*Desks;
            }
            const int Payload = Bytes-40-4*Entries;
            if (Payload<=0 || Payload%(4*Page)) return false;
            const uint8_t* Map = Trailer-4*Entries;
            uint32_t Pages = 0;
            for (int I=0; I<Entries; ++I)
                if (const uint32_t Block = WordAt(Map+I*4); Block && Block!=++Pages) return false;
            if (Pages!=uint32_t(Payload/(4*Page))) return false;
            Pcm = Data+12;
            Directory = Map;
            return true;
        }

        void Set(Scene State) { Request.store(State.Pack(), std::memory_order_relaxed); }

        void Render(int16_t* Output, int Frames)
        {
            const uint32_t Next = Request.load(std::memory_order_relaxed);
            if (Next!=Applied)
            {
                Arrange(Scene::Read(Next));
                Applied = Next;
            }
            while (Frames>0)
            {
                constexpr int Quantum = 64;
                const int N = std::min(Frames, Quantum);
                float Stereo[2*Quantum]{};
                for (int I=0; I<Count; ++I) MixTrack(Music[I], I, Stereo, N);
                float Level = Bus.Level;
                const float Slope = Bus.Step(N);
                for (int F=0; F<N; ++F)
                {
                    for (int Ch=0; Ch<2; ++Ch)
                        *Output++ = int16_t(std::clamp(Stereo[2*F+Ch]*Level, -32768.f, 32767.f));
                    Level += Slope;
                }
                Frames -= N;
            }
        }
    };
}
