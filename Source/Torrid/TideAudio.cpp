#include "TideAudio.h"
#include "RainScore.h"
#include "Misc/CommandLine.h"
#include "Misc/Crc.h"
#include "Misc/Parse.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"

#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundWaveProcedural.h"
#include "Misc/App.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/ReverbEffect.h"
#if !UE_BUILD_SHIPPING
#include "AudioDevice.h"
#include "ISubmixBufferListener.h"
#include "Engine/World.h"
#endif

namespace TidePcm
{
    constexpr int32 HeaderBytes = 44;
    constexpr int32 FrameBytes = 4;
    constexpr int32 Rate = 44100;

    // A single table keeps the score, listening cue and three contacts on
    // the same surface, including transitions restored from a save.
    struct FLocationMix
    {
        const TCHAR* Music;
        const TCHAR* Listen;
        const TCHAR* Steps[3];
        float Level;
    };
    constexpr FLocationMix Locations[] = {
        {TEXT("Eclipse"), TEXT("Pulse"), {TEXT("Step"), TEXT("StepCourt2"), TEXT("StepCourt3")}, .70f},
        {TEXT("Deck"), TEXT("PulseDeck"), {TEXT("StepDeck"), TEXT("StepDeck2"), TEXT("StepDeck3")}, .65f},
        {TEXT("Undercroft"), TEXT("PulseStone"), {TEXT("StepStone"), TEXT("StepStone2"), TEXT("StepStone3")}, .58f},
        {TEXT("Quay"), TEXT("PulseQuay"), {TEXT("StepQuay"), TEXT("StepQuay2"), TEXT("StepQuay3")}, .625f},
        {TEXT("StreetSong"), TEXT("PulseQuay"), {TEXT("StepCourt3"),TEXT("StepQuay2"),TEXT("StepCourt2")}, .67f},
        // Old Chimes market: the street song under the canopies of the row.
        {TEXT("StreetSong"), TEXT("PulseQuay"), {TEXT("StepCourt3"),TEXT("StepQuay2"),TEXT("StepCourt2")}, .67f}
    };

    bool IsLoop(const FString& Name)
    {
        for (const auto& Mix : Locations)
        {
            if (Name == Mix.Music)
            {
                return true;
            }
        }
        return Name == TEXT("Rain");
    }

    const FName RoomTag(TEXT("TorridAcoustics"));
    const FName MarketTag(TEXT("TorridMarket"));
    const FName FinaleTag(TEXT("TorridFinale"));
    const FName ListenTag(TEXT("TorridListen"));
    const FName BellTag(TEXT("TorridBell"));
    const FName LiftTag(TEXT("TorridLift"));
    const FName StreetTag(TEXT("VeyContact"));

    struct FResidentSound
    {
        const TCHAR* Sole;
        const TCHAR* Trade;
        float Pitch;
    };
    // Match the route and dialogue indices in Citizens.cpp and neighbors.json.
    constexpr FResidentSound Residents[] = {
        { TEXT("Heel"),  TEXT("Ledger"),  .967f }, // Tovan
        { TEXT("Soft"),  TEXT("Parcel"), 1.062f }, // Della
        { TEXT("Boot"),  TEXT("Rinse"),   .943f }, // Ossa
        { TEXT("Heel"),  TEXT("Tick"),   1.038f }, // Bero
        { TEXT("Boot"),  TEXT("Copper"),  .918f }, // Kelm
        { TEXT("Cloth"), TEXT("Chalk"),   .982f }, // Anet
        { TEXT("Boot"),  TEXT("Rowlock"), .981f }, // Ludo
        { TEXT("Soft"),  TEXT("Shuttle"), .953f }, // Viri
        { TEXT("Heel"),  TEXT("Spool"),  1.014f }, // Bessa
        { TEXT("Soft"),  TEXT("Polish"), 1.028f }, // Yan
        { TEXT("Boot"),  TEXT("Casters"),1.032f }, // Rem
        { TEXT("Cloth"), TEXT("Clasp"),  1.051f }, // Tess
        { TEXT("Boot"),  TEXT("Wick"),    .930f }, // Aren
        { TEXT("Heel"),  TEXT("Ticket"),  .987f }, // Leni
        { TEXT("Cloth"), TEXT("Needle"), 1.022f }, // Marit
        { TEXT("Soft"),  TEXT("Seal"),    .964f }, // Osric
        { TEXT("Cloth"), TEXT("Clasp"),   .978f }, // Nessa
        { TEXT("Boot"),  TEXT("Spool"),   .935f }, // Pavi
        { TEXT("Heel"),  TEXT("Tick"),   1.013f }, // Corin
        { TEXT("Soft"),  TEXT("Shuttle"), .986f }, // Elva
        { TEXT("Boot"),  TEXT("Rowlock"), .958f }, // Rusk
        { TEXT("Heel"),  TEXT("Seal"),   1.047f }, // Sela
    };

    void FadeGroup(const TArray<TWeakObjectPtr<UAudioComponent>>& Voices, FName Group, float Duration)
    {
        for (const auto& Item : Voices)
        {
            if (UAudioComponent* Voice = Item.Get(); Voice && Voice->ComponentHasTag(Group))
            {
                Voice->FadeOut(Duration, 0.f);
            }
        }
    }

    // Treat the mono delivery of each speaking tube once, before caching it.
    // Retain the original files. The mixer callback only queues preprocessed sample blocks.
    void SpeakingTube(TArray<uint8>& Bytes)
    {
        int16* Samples = reinterpret_cast<int16*>(Bytes.GetData() + HeaderBytes);
        const int32 Frames = (Bytes.Num() - HeaderBytes) / FrameBytes;
        auto Mono = [Samples](int32 I)
        {
            return (Samples[2*I] + Samples[2*I+1]) / 65536.f;
        };

        // The voices vary in level by nearly 10 dB. Match them gently, without
        // pumping the gain during breaths or amplifying long silences.
        double Energy = 0.0;
        for (int32 I = 0; I < Frames; ++I)
        {
            Energy += FMath::Square(Mono(I));
        }
        const float Gain = FMath::Clamp(.134f / FMath::Sqrt(float(Energy / Frames) + 1.e-7f), .76f, 2.26f);
        TArray<float> Ring;
        Ring.SetNumZeroed(4096);
        float Rumble = 0.f, Treble = 0.f, Upper = 0.f, Lower = 0.f, Wall = 0.f;
        for (int32 I = 0; I < Frames; ++I)
        {
            // Narrow the extremes, lift consonants and round off peaks.
            const float Source = Mono(I);
            Rumble += .010f * (Source - Rumble);
            const float Body = Source - Rumble;
            Treble += .489f * (Body - Treble);
            Upper += .356f * (Body - Upper);
            Lower += .111f * (Body - Lower);
            const float Drive = Gain * (.76f*Body + .27f*Treble + .13f*(Upper - Lower));
            const float Voice = Drive / FMath::Sqrt(1.f + 1.4f*Drive*Drive);

            // Short resonances inside the brass followed by diffuse, darker
            // reflections off the left and right walls of the exchange.
            auto Tap = [&Ring, I](int32 Delay) { return Ring[(I - Delay) & 4095]; };
            Wall += .311f * (Voice - Wall);
            Ring[I & 4095] = Wall + .33f*Tap(1869) + .21f*Tap(2425);
            const float Left = Voice + .025f*Tap(221) + .057f*Tap(1163) + .036f*Tap(2593);
            const float Right = Voice + .022f*Tap(237) + .051f*Tap(1491) + .032f*Tap(3009);
            const float Tail = FMath::Min(1.f, float(Frames-1-I)/661.f);
            Samples[2*I] = int16(FMath::Clamp(Left, -.96f, .96f) * Tail * 32767.f);
            Samples[2*I+1] = int16(FMath::Clamp(Right, -.96f, .96f) * Tail * 32767.f);
        }
    }

    // Tools/score.py writes canonical 16-bit little-endian stereo RIFF files.
    bool IsClip(const TArray<uint8>& Bytes)
    {
        static constexpr uint8 Format[] = {
            'W','A','V','E','f','m','t',' ', 16,0,0,0, 1,0, 2,0,
            0x44,0xac,0,0, 0x10,0xb1,2,0, 4,0, 16,0, 'd','a','t','a'
        };
        if (Bytes.Num() <= HeaderBytes || (Bytes.Num() - HeaderBytes) % FrameBytes != 0)
        {
            return false;
        }
        uint32 DataBytes;
        FMemory::Memcpy(&DataBytes, Bytes.GetData() + 40, sizeof(DataBytes));
        return FMemory::Memcmp(Bytes.GetData(), "RIFF", 4) == 0
            && FMemory::Memcmp(Bytes.GetData() + 8, Format, sizeof(Format)) == 0
            && DataBytes == static_cast<uint32>(Bytes.Num() - HeaderBytes);
    }

    // The brine helper's own loop, made here rather than read from a master,
    // so no other system plays it. One loop is one turn of the salt drum, two
    // of the crank pinion, at the morning's pace and on TurnHelper's law: the
    // shaft runs at 1.15 rad/s, 26 % faster and slower as the drum's load
    // comes round, so the turn takes 11.3 s and its strokes fall unevenly.
    // Over it the 24 wheel teeth mesh, each a small brass tick (lower at the
    // wheel's four spokes); the drum's eight oxide staves each lift with a
    // dull zinc knock and shed brine back into the tray; the laden side comes
    // over once a pinion turn with a low thud. Under it all run the shaft's
    // rumble, the brine in the drum rising and falling with the staves and a
    // trickle through the open valve.
    constexpr double DrumSpeed = 1.15, DrumRipple = .26, DrumTurn = 2. * UE_TWO_PI;

    // A band-pass (0 dB at its centre) or low-pass section, from RBJ's biquads.
    struct FDrumFilter
    {
        double B0 = 0., B1 = 0., B2 = 0., A1 = 0., A2 = 0., X1 = 0., X2 = 0., Y1 = 0., Y2 = 0.;
        FDrumFilter(double Hz, double Q, bool bLow)
        {
            const double W = UE_TWO_PI * Hz / Rate, Cos = FMath::Cos(W), Alpha = FMath::Sin(W) / (2. * Q), Norm = 1. / (1. + Alpha);
            B0 = (bLow ? (1. - Cos) * .5 : Alpha) * Norm;
            B1 = (bLow ? 1. - Cos : 0.) * Norm;
            B2 = (bLow ? (1. - Cos) * .5 : -Alpha) * Norm;
            A1 = -2. * Cos * Norm;
            A2 = (1. - Alpha) * Norm;
        }
        double Run(double In)
        {
            const double Out = B0 * In + B1 * X1 + B2 * X2 - A1 * Y1 - A2 * Y2;
            X2 = X1; X1 = In; Y2 = Y1; Y1 = Out;
            return Out;
        }
    };

    // Seconds from the start of the turn until the shaft reaches Angle, read
    // from the table of When (Steps + 1 times, evenly spaced in angle).
    double DrumTime(const TArray<double>& When, double Angle)
    {
        const int32 Steps = When.Num() - 1;
        const double U = Angle / DrumTurn * Steps;
        const int32 K = FMath::Clamp(FMath::FloorToInt32(U), 0, Steps - 1);
        return When[K] + (When[K + 1] - When[K]) * (U - K);
    }

    // A struck part ringing at Hz from Start seconds, over six decays.
    void DrumRing(TArray<double>& Mix, double Start, double Hz, double Decay, double Level)
    {
        const int32 First = FMath::Max(0, FMath::CeilToInt32(Start * Rate));
        const int32 Last = FMath::Min(Mix.Num(), FMath::CeilToInt32((Start + 6. * Decay) * Rate));
        for (int32 I = First; I < Last; ++I)
        {
            const double T = double(I) / Rate - Start;
            Mix[I] += Level * (1. - FMath::Exp(-T / .0003)) * FMath::Sin(UE_TWO_PI * Hz * T) * FMath::Exp(-T / Decay);
        }
    }

    // Band-passed noise from Start, rising over Rise seconds and dying away
    // over Seconds. Level is its RMS at the peak of the envelope.
    void DrumPour(TArray<double>& Mix, FRandomStream& Noise, double Start, double Seconds, double Rise,
                  double Hz, double Q, double Level)
    {
        const int32 First = FMath::Max(0, FMath::CeilToInt32(Start * Rate));
        const int32 Last = FMath::Min(Mix.Num(), FMath::CeilToInt32((Start + Seconds) * Rate));
        // White noise on [-1, 1] holds a third of a unit of power over the
        // half rate; the band keeps pi Hz / (2 Q) of that width.
        FDrumFilter Band(Hz, Q, false);
        const double Gain = Level / FMath::Sqrt(UE_PI * Hz / (3. * Q * Rate));
        for (int32 I = First; I < Last; ++I)
        {
            const double T = double(I) / Rate - Start;
            const double Envelope = FMath::Min(1., T / Rise) * FMath::Exp(-3. * T / Seconds) * FMath::Min(1., (Seconds - T) / .01);
            Mix[I] += Gain * Envelope * Band.Run(Noise.GetFraction() * 2. - 1.);
        }
    }

    // Count bytes of Value, low byte first, and a four-letter RIFF tag.
    void DrumWord(TArray<uint8>& Bytes, uint32 Value, int32 Count)
    {
        for (int32 I = 0; I < Count; ++I)
        {
            Bytes.Add(uint8(Value >> (8 * I)));
        }
    }
    void DrumTag(TArray<uint8>& Bytes, const char* Tag)
    {
        for (int32 I = 0; I < 4; ++I)
        {
            Bytes.Add(uint8(Tag[I]));
        }
    }

    TArray<uint8> BrineDrum()
    {
        // The shaft's time against its angle over the turn.
        constexpr int32 Steps = 4096;
        TArray<double> When;
        When.SetNumUninitialized(Steps + 1);
        When[0] = 0.;
        for (int32 I = 0; I < Steps; ++I)
        {
            When[I + 1] = When[I] + DrumTurn / Steps / (DrumSpeed * (1. + DrumRipple * FMath::Sin((I + .5) * DrumTurn / Steps)));
        }
        const int32 Frames = FMath::RoundToInt32(When[Steps] * Rate), Blend = Rate / 4;
        const double Period = double(Frames) / Rate, Stretch = Period / When[Steps];
        TArray<double> Mix;
        Mix.SetNumZeroed(Frames + Blend);
        FRandomStream Noise(0x5a17);
        // Each stroke once in the loop and again a loop either side of it, so
        // whatever rings across the seam is heard on both sides of it.
        for (int32 Copy = -1; Copy <= 1; ++Copy)
        {
            const double Shift = Copy * Period;
            for (int32 K = 0; K < 24; ++K)
            {
                FRandomStream Part(101 + K);
                const double At = Shift + Stretch * DrumTime(When, K * DrumTurn / 24.);
                const double Hz = (K % 6 ? 1730. : 1280.) * (.97 + .06 * Part.GetFraction());
                const double Level = .5 * (.8 + .4 * Part.GetFraction());
                DrumRing(Mix, At, Hz, .0062, Level);
                DrumRing(Mix, At, Hz * 2.63, .0031, Level * .45);
                DrumRing(Mix, At, Hz * .31, .012, Level * .5);
                DrumPour(Mix, Noise, At, .03, .0006, 3400., 1.2, Level * .25);
            }
            for (int32 K = 0; K < 8; ++K)
            {
                const double At = Shift + Stretch * DrumTime(When, (K + .5) * DrumTurn / 8.);
                DrumRing(Mix, At, 148., .05, .55);
                DrumRing(Mix, At, 97., .085, .4);
                DrumRing(Mix, At, 412., .02, .18);
                DrumPour(Mix, Noise, At, .06, .001, 260., .9, .2);
                DrumPour(Mix, Noise, At + .09, .85, .06, 640., .8, .16);
                DrumPour(Mix, Noise, At + .12, .6, .03, 2300., 1.4, .05);
            }
            for (int32 K = 0; K < 2; ++K)
            {
                const double At = Shift + Stretch * DrumTime(When, (K + .75) * DrumTurn / 2.);
                DrumRing(Mix, At, 78., .12, .5);
                DrumRing(Mix, At, 123., .07, .3);
                DrumPour(Mix, Noise, At, .4, .05, 320., .7, .12);
            }
        }
        // The beds, each to its own RMS. The slosh swells just after each stave.
        FDrumFilter Rumble(85., .7, true), Slosh(420., .8, false), Trickle(2400., 1.6, false);
        TArray<double> Beds[3];
        for (TArray<double>& Bed : Beds)
        {
            Bed.SetNumUninitialized(Mix.Num());
        }
        int32 Step = 0;
        for (int32 I = 0; I < Mix.Num(); ++I)
        {
            const double T = FMath::Fmod(double(I) / Rate, Period) / Stretch;
            if (T < When[Step])
            {
                Step = 0;
            }
            while (Step < Steps - 1 && When[Step + 1] <= T)
            {
                ++Step;
            }
            const double Angle = (Step + FMath::Clamp((T - When[Step]) / (When[Step + 1] - When[Step]), 0., 1.)) * DrumTurn / Steps;
            Beds[0][I] = Rumble.Run(Noise.GetFraction() * 2. - 1.);
            Beds[1][I] = Slosh.Run(Noise.GetFraction() * 2. - 1.) * (.6 + .4 * FMath::Cos(4. * Angle - UE_PI - .4));
            Beds[2][I] = Trickle.Run(Noise.GetFraction() * 2. - 1.);
        }
        constexpr double BedLevels[3] = {.055, .06, .02};
        for (int32 B = 0; B < 3; ++B)
        {
            double BedPower = 0.;
            for (const double Sample : Beds[B])
            {
                BedPower += Sample * Sample;
            }
            const double BedGain = BedLevels[B] / FMath::Sqrt(BedPower / Mix.Num() + 1.e-12);
            for (int32 I = 0; I < Mix.Num(); ++I)
            {
                Mix[I] += BedGain * Beds[B][I];
            }
        }
        // Fold the tail past the loop over its head. The strokes are the same on
        // both sides, so they keep their level; the beds cross without a seam.
        for (int32 I = 0; I < Blend; ++I)
        {
            const double Fade = double(I) / Blend;
            Mix[I] = Mix[I] * Fade + Mix[Frames + I] * (1. - Fade);
        }
        Mix.SetNum(Frames);
        // Levelled like the works cues: -29 dBFS RMS and a soft peak at .29.
        double Mean = 0., Power = 0.;
        for (const double Sample : Mix)
        {
            Mean += Sample / Frames;
        }
        for (const double Sample : Mix)
        {
            Power += FMath::Square(Sample - Mean) / Frames;
        }
        const double Gain = FMath::Pow(10., -29. / 20.) / FMath::Sqrt(Power + 1.e-12);

        // The same canonical stereo RIFF that IsClip reads, both channels alike
        // (LoopOn folds it to one point source), built byte by byte.
        TArray<uint8> Bytes;
        Bytes.Reserve(HeaderBytes + Frames * FrameBytes);
        const uint32 DataBytes = uint32(Frames * FrameBytes);
        DrumTag(Bytes, "RIFF");
        DrumWord(Bytes, DataBytes + 36, 4);
        DrumTag(Bytes, "WAVE");
        DrumTag(Bytes, "fmt ");
        DrumWord(Bytes, 16, 4);
        DrumWord(Bytes, 1, 2);
        DrumWord(Bytes, 2, 2);
        DrumWord(Bytes, Rate, 4);
        DrumWord(Bytes, Rate * FrameBytes, 4);
        DrumWord(Bytes, FrameBytes, 2);
        DrumWord(Bytes, 16, 2);
        DrumTag(Bytes, "data");
        DrumWord(Bytes, DataBytes, 4);
        for (int32 I = 0; I < Frames; ++I)
        {
            const double Soft = (Mix[I] - Mean) * Gain / .29;
            const uint32 Sample = uint32(uint16(int16(FMath::RoundToInt32(32767. * .29 * Soft / FMath::Sqrt(1. + Soft * Soft)))));
            DrumWord(Bytes, Sample, 2);
            DrumWord(Bytes, Sample, 2);
        }
        return Bytes;
    }

    // Procedural steam. The rig physics (UTidePhysics) ask for these by name
    // when no installed master exists in Content/AudioSource, so the machines
    // hiss, chuff, pop and drip without a paid render. Drop a WAV of the same
    // name beside the other masters and it takes over without a code change.
    // Everything here is deterministic: the same clip on every machine.
    bool Synthesize(const FString& Name, TArray<uint8>& Out)
    {
        struct FDesign { const TCHAR* Id; double Seconds; };
        static constexpr FDesign Designs[] = {
            {TEXT("SteamHiss"), 2.4}, {TEXT("SteamBurst"), 1.1}, {TEXT("SteamChuff"), .42}, {TEXT("SteamDrip"), .3}
        };
        int32 Pick = -1;
        for (int32 I = 0; I < UE_ARRAY_COUNT(Designs); I++) if (Name == Designs[I].Id) Pick = I;
        if (Pick < 0) return false;
        const int32 Frames = int32(Designs[Pick].Seconds * Rate);
        TArray<float> Signal;
        Signal.SetNumZeroed(Frames);
        FRandomStream Noise(0x5EA7 + Pick);
        // One-pole filters: Low keeps what is below the cutoff, the band is the
        // difference of two of them.
        auto Pole = [](double Hz) { return 1. - FMath::Exp(-UE_TWO_PI * Hz / Rate); };
        double Lo = 0., Hi = 0., Lo2 = 0.;
        const double T0 = 1. / Rate;
        for (int32 I = 0; I < Frames; I++)
        {
            const double T = I * T0;
            const double White = Noise.FRandRange(-1.f, 1.f);
            double Sample = 0.;
            switch (Pick)
            {
            case 0:
            {
                // Hiss: a 600 Hz to 3.8 kHz band with a slow breathing swell.
                Lo += Pole(3800.) * (White - Lo); Hi += Pole(600.) * (Lo - Hi);
                const double Swell = .85 + .15 * FMath::Sin(UE_TWO_PI * T / 2.4 * 2.) ;
                Sample = (Lo - Hi) * .5 * Swell;
                break;
            }
            case 1:
            {
                // Burst: a bright wide band that decays over a third of a second
                // behind a low pop of the valve lifting.
                Lo += Pole(6500.) * (White - Lo); Hi += Pole(900.) * (Lo - Hi);
                const double Env = T < .008 ? T / .008 : FMath::Exp(-(T - .008) / .34);
                const double Pop = FMath::Exp(-T / .07) * FMath::Sin(UE_TWO_PI * 62. * T) * .55;
                Sample = (Lo - Hi) * 1.1 * Env + Pop;
                break;
            }
            case 2:
            {
                // Chuff: a dull 1.6 kHz low-passed puff with a short body note.
                Lo += Pole(1600.) * (White - Lo); Lo2 += Pole(1600.) * (Lo - Lo2);
                const double Env = T < .005 ? T / .005 : FMath::Exp(-(T - .005) / .085);
                const double Body = FMath::Exp(-T / .05) * FMath::Sin(UE_TWO_PI * 108. * T) * .35;
                Sample = Lo2 * 1.6 * Env + Body;
                break;
            }
            default:
            {
                // Drip: a falling sine from 1.9 kHz to 950 Hz over forty
                // milliseconds, a faint click at the start.
                const double Fall = FMath::Clamp(T / .04, 0., 1.);
                const double Hz = 1900. - 950. * Fall;
                const double Env = FMath::Exp(-T / .045);
                Lo += Pole(5000.) * (White - Lo);
                Sample = FMath::Sin(UE_TWO_PI * Hz * T) * .6 * Env + Lo * .25 * FMath::Exp(-T / .004);
                break;
            }
            }
            Signal[I] = float(Sample);
        }
        if (Pick == 0)
        {
            // Seamless loop: cross the last fifty milliseconds into the first.
            const int32 Cross = int32(.05 * Rate);
            for (int32 I = 0; I < Cross; I++)
            {
                const float A = float(I) / Cross;
                Signal[Frames - Cross + I] = Signal[Frames - Cross + I] * (1.f - A) + Signal[I] * A;
            }
        }
        float Peak = 0.f;
        for (float S : Signal) Peak = FMath::Max(Peak, FMath::Abs(S));
        static constexpr float Targets[] = { .22f, .5f, .42f, .3f }; // of full scale
        const float Gain = Peak > 1.e-6f ? Targets[Pick] / Peak : 0.f;
        Out.SetNumUninitialized(HeaderBytes + Frames * FrameBytes);
        uint8* Header = Out.GetData();
        const uint32 DataBytes = Frames * FrameBytes, RiffBytes = DataBytes + 36;
        FMemory::Memcpy(Header, "RIFF", 4);
        FMemory::Memcpy(Header + 4, &RiffBytes, 4);
        static constexpr uint8 Format[] = {
            'W','A','V','E','f','m','t',' ', 16,0,0,0, 1,0, 2,0,
            0x44,0xac,0,0, 0x10,0xb1,2,0, 4,0, 16,0, 'd','a','t','a'
        };
        FMemory::Memcpy(Header + 8, Format, sizeof(Format));
        FMemory::Memcpy(Header + 40, &DataBytes, 4);
        int16* Pcm = reinterpret_cast<int16*>(Header + HeaderBytes);
        for (int32 I = 0; I < Frames; I++)
        {
            const int16 V = int16(FMath::Clamp(Signal[I] * Gain, -1.f, 1.f) * 32767.f);
            Pcm[I * 2] = V; Pcm[I * 2 + 1] = V;
        }
        return IsClip(Out);
    }
}

// Sample an overlapping window from the same PCM used by the voice.
// Animation follows dialogue age even on a muted or headless client. Tracks
// are baked once from the delivered masters and start with the original lead-in.
void UTideAudio::LoadGestures()
{
    FString Raw;
    TSharedPtr<FJsonObject> Data;
    const TSharedPtr<FJsonObject>* Lines=nullptr;
    double Rate=0, Stride=0;
    if(!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectContentDir()/TEXT("Story/articulation.json"))) ||
       !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw),Data) || !Data.IsValid() ||
       !Data->TryGetNumberField(TEXT("fps"),Rate) || Rate!=50 ||
       !Data->TryGetNumberField(TEXT("stride"),Stride) || Stride!=4 ||
       !Data->TryGetObjectField(TEXT("lines"),Lines))
    {
        UE_LOG(LogTemp,Warning,TEXT("No speech tracks. Using recorded amplitude."));
        return;
    }
    for(const auto& Pair:(*Lines)->Values)
    {
        const TArray<TSharedPtr<FJsonValue>>* Samples=nullptr;
        if(!Pair.Value->TryGetArray(Samples) || !Samples->Num() || Samples->Num()%4 || Samples->Num()>24000) continue;
        TArray<FVector4f> Track;
        Track.Reserve(Samples->Num()/4);
        for(int32 J=0;J<Samples->Num();J+=4)
        {
            FVector4f V(0,0,0,0);
            for(int C=0;C<4;++C)
            {
                double Sample=0;
                if((*Samples)[J+C]->TryGetNumber(Sample))
                    V[C]=float(FMath::Clamp(Sample,C==1?-1.:0.,1.));
            }
            Track.Add(V);
        }
        Gestures.Add(FString(Pair.Key),MoveTemp(Track));
    }
    UE_LOG(LogTemp,Display,TEXT("TORRID PERFORMANCE %d speech tracks"),Gestures.Num());
}

FVector4 UTideAudio::MouthPose(const FString& Node,float Seconds) const
{
    if(!(Seconds>=0 && Seconds<120)) return FVector4(0,0,0,0);
    const auto* Line=Gestures.Find(Node);
    if(!Line) return FVector4(VolumePose(Node,Seconds),0,0,0);
    const float T=Seconds*50;
    const int32 I=int32(T);
    if(!Line->IsValidIndex(I)) return FVector4(0,0,0,0);
    const FVector4f A=(*Line)[I];
    const FVector4f B=Line->IsValidIndex(I+1)?(*Line)[I+1]:FVector4f(0,0,0,0);
    return FVector4(A+(B-A)*(T-I));
}

float UTideAudio::Articulation(const FString& Node,float Seconds) const
{
    return float(MouthPose(Node,Seconds).X);
}

float UTideAudio::VolumePose(const FString& Node,float Seconds) const
{
    const auto* Clip=Clips.Find(TEXT("VO_")+Node);
    if(!Clip || !Clip->IsValid() || Seconds<0 || Seconds>=120.f) return 0;
    const auto& Bytes=**Clip;
    int32 Start=FMath::Max(0,int32(Seconds*44100)-950);
    int32 End=FMath::Min((Bytes.Num()-44)/4,Start+2650);
    if(End<=Start) return 0;
    const int16* Data=reinterpret_cast<const int16*>(Bytes.GetData()+44);
    float Sum=0, Edge=0;
    for(int i=Start;i<End;i+=4)
    {
        const float Sample=Data[2*i]/32768.f;
        Sum+=Sample*Sample;
        if(i>=Start+4) Edge+=FMath::Square(Sample-Data[2*i-8]/32768.f);
    }
    // Fricatives carry high-frequency energy with much less jaw excursion.
    float Vowel=1-.72f*FMath::SmoothStep(.11f,.82f,Edge/(Sum+.0001f));
    return Vowel*FMath::SmoothStep(.012f,.167f,FMath::Sqrt(4*Sum/(End-Start)));
}

float UTideAudio::ClipLength(const FString& Name)
{
    if (!Clips.Contains(Name))
    {
        if (!FPaths::FileExists(FPaths::ProjectContentDir() / TEXT("AudioSource") / (Name + TEXT(".wav"))) || !MakeWave(Name, false)) return 0.f;
    }
    const auto* Clip = Clips.Find(Name);
    return Clip && Clip->IsValid() ? float((*Clip)->Num() - TidePcm::HeaderBytes) / (TidePcm::FrameBytes * TidePcm::Rate) : 0.f;
}

// Reeds are bright all the time, so unlike VolumePose this goes by loudness alone.
float UTideAudio::ClipPose(const FString& Name, float Seconds) const
{
    const auto* Clip = Clips.Find(Name);
    if (!Clip || !Clip->IsValid() || Seconds < 0.f || Seconds > 60.f) return 0.f;
    const auto& Bytes = **Clip;
    const int32 Start = FMath::Max(0, int32(Seconds*TidePcm::Rate) - 700);
    const int32 End = FMath::Min((Bytes.Num() - TidePcm::HeaderBytes) / TidePcm::FrameBytes, Start + 1800);
    const int16* Data = reinterpret_cast<const int16*>(Bytes.GetData() + TidePcm::HeaderBytes);
    float Sum = 0.f;
    int32 Count = 0;
    for (int32 I = Start; I < End; I += 4, ++Count) Sum += FMath::Square(Data[2*I] / 32768.f);
    return Count ? FMath::SmoothStep(.02f, .2f, FMath::Sqrt(Sum / Count)) : 0.f;
}

USoundWaveProcedural* UTideAudio::MakeWave(const FString& Name, bool bRepeat, bool bPointSource)
{
    auto& Clip = Clips.FindOrAdd(Name);
    if (!Clip)
    {
        const FString Path = FPaths::ProjectContentDir() / TEXT("AudioSource") / (Name + TEXT(".wav"));
        auto Bytes = MakeShared<TArray<uint8>, ESPMode::ThreadSafe>();
        if (!FFileHelper::LoadFileToArray(*Bytes, *Path) || !TidePcm::IsClip(*Bytes))
        {
            if (!TidePcm::Synthesize(Name, *Bytes))
            {
                UE_LOG(LogTemp, Warning, TEXT("Torrid audio could not load stereo PCM from %s"), *Path);
                return nullptr;
            }
            UE_LOG(LogTemp, Display, TEXT("Torrid audio synthesised %s (%d frames)"), *Name, (Bytes->Num() - TidePcm::HeaderBytes) / TidePcm::FrameBytes);
        }
        // Baker is the player, here in the street. His lines are mastered already, and the tube would make them 2 to 3 dB louder.
        if (Name.StartsWith(TEXT("VO_")) && !Name.StartsWith(TEXT("VO_Baker_")))
        {
            TidePcm::SpeakingTube(*Bytes);
        }
        Clip = Bytes;
    }

    const int32 Frames = (Clip->Num() - TidePcm::HeaderBytes) / TidePcm::FrameBytes;
    // A point source has one signal. The mixer derives speaker gains from the
    // current listener transform every buffer. Keep the stereo master intact for
    // UI, listening, voice analysis and any non-positional use of the same take.
    auto Data = Clip;
    int32 Start = TidePcm::HeaderBytes;
    if (bPointSource)
    {
        auto& Mono = MonoClips.FindOrAdd(Name);
        if (!Mono)
        {
            auto Bytes = MakeShared<TArray<uint8>, ESPMode::ThreadSafe>();
            Bytes->SetNumUninitialized(Frames * sizeof(int16));
            const auto* Input = reinterpret_cast<const int16*>(Clip->GetData() + Start);
            auto* Output = reinterpret_cast<int16*>(Bytes->GetData());
            for (int32 I = 0; I < Frames; ++I)
            {
                Output[I] = int16((int32(Input[I*2]) + Input[I*2+1]) / 2);
            }
            Mono = Bytes;
        }
        Data = Mono;
        Start = 0;
    }
    USoundWaveProcedural* Wave = NewObject<USoundWaveProcedural>();
    Wave->NumChannels = bPointSource ? 1 : 2;
    Wave->SetSampleRate(TidePcm::Rate);
    Wave->SetNumFrames(Frames);
    Wave->Duration = static_cast<float>(Frames) / TidePcm::Rate;
    Wave->bLooping = bRepeat;
    if (bRepeat)
    {
        Wave->VirtualizationMode = EVirtualizationMode::PlayWhenSilent;
    }

    // The FIFO shifts its remaining bytes on every callback. Feed a small block at a
    // time and wrap within the same request, even halfway through a render buffer.
    // No file access or game-thread object references on the audio render thread.
    Wave->OnSoundWaveProceduralUnderflow.BindLambda(
        [Data, Start, Offset = Start, bRepeat]
        (USoundWaveProcedural* Stream, int32 Samples) mutable
        {
            int32 Remaining = FMath::Max(8192, Samples * 2);
            while (Remaining > 0)
            {
                if (Offset == Data->Num())
                {
                    if (!bRepeat)
                    {
                        return;
                    }
                    Offset = Start;
                }
                const int32 Count = FMath::Min(Remaining, Data->Num() - Offset);
                Stream->QueueAudio(Data->GetData() + Offset, Count);
                Remaining -= Count;
                Offset += Count;
            }
        });
    return Wave;
}

UAudioComponent* UTideAudio::StartLoop(const FString& Name, float Level, float Duration)
{
    USoundWaveProcedural* Wave = MakeWave(Name, true);
    if (!Wave)
    {
        return nullptr;
    }
    UAudioComponent* Loop = UGameplayStatics::CreateSound2D(this, Wave, bMasterMuted ? 0.f : 1.f);
    if (Loop)
    {
        Loop->FadeIn(Duration, Level, 0.f, EAudioFaderCurve::Sin);
    }
    return Loop;
}

void UTideAudio::RetireLoop(TWeakObjectPtr<UAudioComponent>& Loop, float Duration)
{
    if (UAudioComponent* Old = Loop.Get())
    {
        // Keep the fading track reachable for a master mute or map shutdown.
        Old->FadeOut(Duration, 0.f, EAudioFaderCurve::SCurve);
        Cues.Emplace(Old);
    }
    Loop.Reset();
}

// The procedural wave holds this object alive until the audio mixer has
// finished its last buffer, even if the map shuts down during a transition.
class FTideOrchestra
{
public:
    TArray<uint8> Bank;
    RainScore::Player Player;
#if !UE_BUILD_SHIPPING
    bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("ScoreTrace"));
    std::atomic<int32> Frames{0};
    std::atomic<int32> Peak{0};
#endif

    void Fill(USoundWaveProcedural* Stream, int32 Samples)
    {
        int16 Buffer[2048];
        int32 Left = (Samples+1)/2;
        while (Left>0)
        {
            const int32 Count = FMath::Min(Left, 1024);
            Player.Render(Buffer, Count);
            Stream->QueueAudio(reinterpret_cast<const uint8*>(Buffer), Count*4);
#if !UE_BUILD_SHIPPING
            if (bTrace)
            {
                int32 High = Peak.load(std::memory_order_relaxed);
                for (int32 I=0; I<Count*2; ++I) High = FMath::Max(High, FMath::Abs(int32(Buffer[I])));
                Peak.store(High, std::memory_order_relaxed);
                Frames.fetch_add(Count, std::memory_order_relaxed);
            }
#endif
            Left -= Count;
        }
    }
};

bool UTideAudio::StartOrchestra()
{
    if (!FApp::CanEverRenderAudio() || FParse::Param(FCommandLine::Get(), TEXT("LegacyScore"))) return false;
    auto Audio = MakeShared<FTideOrchestra, ESPMode::ThreadSafe>();
    const FString File = FPaths::ProjectContentDir() / TEXT("AudioSource/Orchestra/RainScore.bank");
    TArray<uint8>& Bank = Audio->Bank;
    if (!FFileHelper::LoadFileToArray(Bank, *File) || Bank.Num()<40 ||
        !Audio->Player.Open(Bank.GetData(), Bank.Num(), FCrc::MemCrc32(Bank.GetData()+12, Bank.Num()-12)))
    {
        UE_LOG(LogTemp, Warning, TEXT("TORRID SCORE bank missing or damaged, using location loops"));
        return false;
    }
    static_assert(RainScore::Rate==TidePcm::Rate);
    auto* Wave = NewObject<USoundWaveProcedural>();
    Wave->NumChannels = 2;
    Wave->SetSampleRate(TidePcm::Rate);
    Wave->SetNumFrames(TidePcm::Rate*60);
    Wave->Duration = INDEFINITELY_LOOPING_DURATION;
    Wave->bLooping = true;
    Wave->Priority = 10.f;
    Wave->VirtualizationMode = EVirtualizationMode::PlayWhenSilent;
    Wave->OnSoundWaveProceduralUnderflow.BindLambda(
        [Audio](USoundWaveProcedural* Stream, int32 Samples) { Audio->Fill(Stream, Samples); });
    UAudioComponent* Component = UGameplayStatics::CreateSound2D(this, Wave, bMasterMuted ? 0.f : 1.f);
    if (!Component) return false;
    Score = Component;
    Orchestra = Audio;
    Mix(0.f);
    Component->Play();
    UE_LOG(LogTemp, Display, TEXT("TORRID SCORE orchestra online, %d bytes"), Bank.Num());
    return true;
}

void UTideAudio::SetTrialPaused(bool Paused)
{
    if (Orchestra && Score.IsValid()) Score->SetPaused(Paused);
#if !UE_BUILD_SHIPPING
    if (Orchestra && Orchestra->bTrace)
        UE_LOG(LogTemp, Display, TEXT("TORRID SCORE pause=%d frame=%d"), Paused, Orchestra->Frames.load());
#endif
    for (const auto& Item : Cues)
        if (auto* Voice=Item.Get(); Voice && Voice->ComponentHasTag(TEXT("TrialAudio")))
            Voice->SetPaused(Paused);
}

void UTideAudio::SetTrial(bool Active)
{
    // Leaving via View/V while paused must release the paused voices as well.
    SetTrialPaused(false);
    TidePcm::FadeGroup(Cues,TEXT("TrialAudio"),.18f);
    if (Active) TidePcm::FadeGroup(Cues, TidePcm::StreetTag, .095f);
    bTrial=Active;
    Flight = Active ? 1 : 0;
    Mix(.35f);
}

float UTideAudio::ScoreLevel() const
{
    if(bTrial) return .055f;
    // Match the separately mastered beds, then make room for voices.
    const float Level = TidePcm::Locations[Area].Level;
    if (bEnding)
    {
        return Level * .28f;
    }
    return Level * ScoreDuck * (Speech.IsValid() ? .33f : (bDialogueQuiet ? .58f : 1.f));
}

void UTideAudio::DuckScore(float Linear)
{
    const float Next = FMath::Clamp(Linear, 0.f, 1.f);
    if (FMath::IsNearlyEqual(Next, ScoreDuck, .005f)) return;
    ScoreDuck = Next;
    Mix(.9f);
}

void UTideAudio::BenchScoreGain(float Linear)
{
    BenchScore = FMath::Clamp(Linear, 0.f, 1.f);
    if (Score.IsValid())
    {
        Score->SetVolumeMultiplier(bMasterMuted ? 0.f : BenchScore);
    }
}

void UTideAudio::Mix(float Duration)
{
    if (Orchestra)
    {
        Orchestra->Player.Set({unsigned(Area), Flight, bConversationPage, Speech.IsValid(),
                               TrialVoice.IsValid(), bDialogueQuiet, bEnding, ScoreDuck});
#if !UE_BUILD_SHIPPING
        if (Orchestra->bTrace)
            UE_LOG(LogTemp, Display, TEXT("TORRID SCORE frame=%d area=%d flight=%d dialogue=%d speech=%d call=%d quiet=%d finale=%d mute=%d local=%.2f"),
                Orchestra->Frames.load(), Area, Flight, bConversationPage, Speech.IsValid(), TrialVoice.IsValid(),
                bDialogueQuiet, bEnding, bMasterMuted, ScoreDuck);
#endif
        return;
    }
    if (Score.IsValid())
    {
        // A portal often closes a dialogue on the very same tick. Do not
        // turn its crossfade into a short dialogue gain change.
        Duration = FMath::Max(Duration, float(FadeUntil - FPlatformTime::Seconds()));
        Score->AdjustVolume(Duration, ScoreLevel(), EAudioFaderCurve::SCurve);
    }
}

void UTideAudio::StartScore()
{
    LoadGestures();
    if (!Score.IsValid()) StartOrchestra();
    SetLocation(Area);
}

void UTideAudio::SetLocation(int32 InLocation)
{
    const int32 Next = FMath::Clamp(InLocation, 0, int32(UE_ARRAY_COUNT(TidePcm::Locations))-1);
    if (Next == Area && Score.IsValid() && Score->IsPlaying() && !Rooms.IsEmpty())
    {
        return;
    }

    // The same song across two areas changes only the room: no restart at the boundary.
    const bool bSameSong = Score.IsValid() && Score->IsPlaying() &&
        FCString::Strcmp(TidePcm::Locations[Next].Music, TidePcm::Locations[Area].Music) == 0;
    if (!bSameSong)
    {
        TidePcm::FadeGroup(Cues,TEXT("Trade"),.28f);
        TidePcm::FadeGroup(Cues, TidePcm::StreetTag, .095f);
    }
    Area = Next;
    // Short, dry returns in open air. The stone vault has a longer, darker tail.
    struct FRoom { float Decay, Delay, HighRatio, Wet; };
    static constexpr FRoom Spaces[] = {
        {1.12f, .019f, .71f, .43f}, {.39f, .033f, .55f, .16f},
        {2.35f, .028f, .61f, .62f}, {.63f, .024f, .68f, .24f},
        {.76f, .016f, .64f, .32f},
        {.94f, .021f, .66f, .38f} // Old Chimes: cloth canopies over stone paving
    };
    static_assert(UE_ARRAY_COUNT(Spaces) == UE_ARRAY_COUNT(TidePcm::Locations));
    const FRoom& Room = Spaces[Area];
    if (Rooms.IsEmpty()) Rooms.SetNum(UE_ARRAY_COUNT(Spaces));
    if (!Rooms[Area])
    {
        auto* Effect = NewObject<UReverbEffect>(this);
        Effect->DecayTime = Room.Decay;
        Effect->ReflectionsDelay = Room.Delay;
        Effect->DecayHFRatio = Room.HighRatio;
        Rooms[Area] = Effect;
    }
    UGameplayStatics::ActivateReverbEffect(this, Rooms[Area], TidePcm::RoomTag, 0.f, Room.Wet, .65f);
    if (bSameSong)
    {
        Mix(.9f);
        return;
    }
    InterruptSpeech();
    TidePcm::FadeGroup(Cues, TidePcm::ListenTag, .21f);
    if (Orchestra)
    {
        Mix(.9f);
        return;
    }
    const float Duration = 1.26f;
    UAudioComponent* Incoming = StartLoop(TidePcm::Locations[Area].Music, ScoreLevel(), Duration);
    if (!Incoming)
    {
        // The original score is still audible if an optional track is missing.
        if (!Score.IsValid() && Area != 0)
        {
            Score = StartLoop(TidePcm::Locations[0].Music, ScoreLevel(), Duration);
        }
        return;
    }
    Cues.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& Item) { return !Item.IsValid(); });
    RetireLoop(Score, 1.61f);
    Score = Incoming;
    FadeUntil = FPlatformTime::Seconds() + Duration;
}

void UTideAudio::InterruptSpeech()
{
    if (UAudioComponent* Voice = Speech.Get())
    {
        Speech.Reset();
        Voice->FadeOut(.053f, 0.f);
    }
}

void UTideAudio::SpeechFinished(UAudioComponent* Finished)
{
    if (TrialVoice.Get() == Finished)
    {
        TrialVoice.Reset();
        Mix(.54f);
    }
    if (Speech.Get() == Finished)
    {
        Speech.Reset();
        Mix(.64f);
    }
}

UAudioComponent* UTideAudio::Emit(USoundWaveProcedural* Wave, ESpace Space, const FVector& Position,
                                  USceneComponent* Parent, float Level, float Pitch, FName Bone)
{
    // Inner and outer radii in cm, then low-pass cutoff at the outer edge.
    // The trial's warning must carry across the arena, even behind the player.
    struct FRange { float Inner, Outer, Cutoff; };
    static constexpr FRange Ranges[] = {
        {165,  800, 4800}, // sole
        {135,  900, 5400}, // hand tool
        {230, 1600, 5800}, // machinery
        {300, 2600, 7300}, // bell / horn
        {420, 4200, 4900}, // passing swarm
        {460, 2100, 7900}, // combat
        {420, 1900, 8500}, // in-world speech
        {600, 4600, 9000}, // the player's own gun, also seen from behind
    };
    static_assert(UE_ARRAY_COUNT(Ranges) == int32(ESpace::Count));
    if (!Wave || Position.ContainsNaN() || (Parent && (!IsValid(Parent) || !Parent->IsRegistered())))
        return nullptr;

    const int32 Index = int32(Space);
    if (Profiles.IsEmpty()) Profiles.SetNum(UE_ARRAY_COUNT(Ranges));
    USoundAttenuation* Profile = Profiles[Index].Get();
    if (!Profile)
    {
        Profile = NewObject<USoundAttenuation>(this);
        Profiles[Index] = Profile;
        const FRange& Range = Ranges[Index];
        auto& A = Profile->Attenuation;
        A.bSpatialize = true;
        A.SpatializationAlgorithm = SPATIALIZATION_Default;
        A.NonSpatializedRadiusStart = 72.f;
        A.NonSpatializedRadiusEnd = 15.f;
        A.bAttenuate = true;
        A.AttenuationShape = EAttenuationShape::Sphere;
        A.AttenuationShapeExtents = FVector(Range.Inner, 0, 0);
        A.FalloffDistance = Range.Outer - Range.Inner;
        A.DistanceAlgorithm = EAttenuationDistanceModel::Custom;
        auto* Curve = A.CustomAttenuationCurve.GetRichCurve();
        Curve->AddKey(0.f, 1.f);
        Curve->AddKey(.25f, .65f);
        Curve->AddKey(.55f, .32f);
        Curve->AddKey(.85f, .09f);
        Curve->AddKey(1.f, 0.f);
        A.bAttenuateWithLPF = true;
        A.bEnableLogFrequencyScaling = true;
        A.LPFRadiusMin = Range.Inner;
        A.LPFRadiusMax = Range.Outer;
        A.LPFFrequencyAtMin = 20000.f;
        A.LPFFrequencyAtMax = Range.Cutoff;
        A.bEnableOcclusion = true;
        A.OcclusionTraceChannel = ECC_Visibility;
        A.bUseComplexCollisionForOcclusion = false;
        A.OcclusionLowPassFilterFrequency = 2400.f;
        A.OcclusionVolumeAttenuation = .56f;
        A.OcclusionInterpolationTime = .14f;
        A.bEnableReverbSend = true;
        A.ReverbSendMethod = EReverbSendMethod::Linear;
        A.ReverbDistanceMin = Range.Inner;
        A.ReverbDistanceMax = Range.Outer;
        A.ReverbWetLevelMin = .035f;
        A.ReverbWetLevelMax = .17f;
        if (Space == ESpace::Gun)
        {
            // Its parts are 25 to 60 cm from the ear. The radius above would flatten them all to the middle of the head.
            A.NonSpatializedRadiusStart = 4.f;
            A.NonSpatializedRadiusEnd = 1.f;
            // The player's own body would count as a wall.
            A.bEnableOcclusion = false;
            // The files are dry. The street answers here.
            A.ReverbWetLevelMin = .09f;
        }
    }
    Wave->AttenuationSettings = Profile;
    if (Parent)
        return UGameplayStatics::SpawnSoundAttached(Wave, Parent, Bone, Position,
            EAttachLocation::KeepRelativeOffset, true, Level, Pitch, 0.f, Profile);
    return UGameplayStatics::SpawnSoundAtLocation(this, Wave, Position, FRotator::ZeroRotator,
                                                   Level, Pitch, 0.f, Profile);
}

void UTideAudio::Cue(const FString& Name)
{
    // For the walking film, which is recorded without sound: Tools/pace_film.py puts the steps back where they fell.
    static const bool bFilm = FParse::Param(FCommandLine::Get(), TEXT("ClockShots"));
    if (bFilm) UE_LOG(LogTemp, Display, TEXT("PACEFILM cue %s frame %llu"), *Name, GFrameCounter);
    PlayCue(Name, nullptr, nullptr);
}

void UTideAudio::CueAt(const FString& Name, const FVector& WorldPosition)
{
    PlayCue(Name, &WorldPosition, nullptr);
}

void UTideAudio::CueOn(const FString& Name, USceneComponent* Parent, FVector Offset)
{
    if (IsValid(Parent) && Parent->IsRegistered()) PlayCue(Name, &Offset, Parent);
}

void UTideAudio::MakeBrineDrum(const FString& Name)
{
    if (const auto* Have = Clips.Find(Name); Have && Have->IsValid())
    {
        return;
    }
    auto Bytes = MakeShared<TArray<uint8>, ESPMode::ThreadSafe>(TidePcm::BrineDrum());
    if (!TidePcm::IsClip(*Bytes))
    {
        UE_LOG(LogTemp, Warning, TEXT("Torrid audio could not make the brine drum as %s"), *Name);
        return;
    }
    MonoClips.Remove(Name);
    Clips.FindOrAdd(Name) = Bytes;
    UE_LOG(LogTemp, Display, TEXT("Torrid audio made the brine drum as %s, %.2f s"), *Name,
           float(Bytes->Num() - TidePcm::HeaderBytes) / TidePcm::FrameBytes / TidePcm::Rate);
}

UAudioComponent* UTideAudio::LoopOn(const FString& Name, USceneComponent* Parent, FVector Offset, float Level, bool bMachine)
{
    if (bMasterMuted || Name.IsEmpty() || FPaths::GetCleanFilename(Name) != Name || !IsValid(Parent) || !Parent->IsRegistered())
        return nullptr;
    USoundWaveProcedural* Wave = MakeWave(Name, true, true);
    UAudioComponent* Voice = Emit(Wave, bMachine ? ESpace::Machine : ESpace::Swarm, Offset, Parent, Level);
    if (Voice)
    {
        Voice->bAutoDestroy = false;
        Cues.Emplace(Voice);
    }
    return Voice;
}

void UTideAudio::PlayCue(const FString& Name, const FVector* Position, USceneComponent* Parent)
{
    if (Orchestra)
    {
        if (Name==TEXT("BellDrive") || Name==TEXT("Overture") || Name==TEXT("End")) return;
        // The existing wave announcements also signal difficulty when muted.
        if (bTrial && (Name==TEXT("TrialRise") || Name==TEXT("TrialBoss")))
        {
            Flight = Name==TEXT("TrialRise") ? 2 : 3;
            Mix(.35f);
        }
    }
    if (bMasterMuted || Name.IsEmpty() || FPaths::GetCleanFilename(Name) != Name ||
        TidePcm::IsLoop(Name))
    {
        return;
    }

    const bool bSpeech = Name.StartsWith(TEXT("VO_"));
    const bool bStep = Name == TEXT("Step");
    const bool bPulse = Name == TEXT("Pulse");
    FString Id = Name;
    if (Name == TEXT("KeeperBell")) Id = TEXT("BellCall");
    if (bSpeech)
    {
        const bool bWasSpeaking = Speech.IsValid();
        InterruptSpeech();
        // Several pages intentionally have no spoken line. Leaving a horn
        // should release the dialogue duck even when the next page is silent.
        if (!Clips.Contains(Name) && !FPaths::FileExists(FPaths::ProjectContentDir() / TEXT("AudioSource") / (Name + TEXT(".wav"))))
        {
            if (bWasSpeaking)
            {
                Mix(.48f);
            }
            return;
        }
    }
    else if (bStep)
    {
        Foot = (Foot + FMath::RandRange(1, 2)) % 3;
        Id = TidePcm::Locations[Area].Steps[Foot];
    }
    else if (bPulse)
    {
        Id = TidePcm::Locations[Area].Listen;
    }

    USoundWaveProcedural* Wave = MakeWave(Id, false, Position != nullptr);
    if (!Wave && Id != Name)
    {
        Wave = MakeWave(Name, false, Position != nullptr);
    }
    if (!Wave)
    {
        if (bSpeech)
        {
            Mix(.42f);
        }
        return;
    }

    FName Group = NAME_None;
    float Level = .88f;
    if (bSpeech) { Level = .94f; }
    else if (Name.StartsWith(TEXT("Ward"))) { Level=.56f; Group=TEXT("Trade"); }
    else if (bStep) { Level = .57f; }
    else if (bPulse) { Group = TidePcm::ListenTag; Level = .73f; }
    else if (Name == TEXT("Select")) { Level = .76f; }
    else if (Name.StartsWith(TEXT("Steam"))) { Level = Name == TEXT("SteamDrip") ? .34f : .58f; }
    else if (Name == TEXT("Alarm")) { Group = TidePcm::MarketTag; Level = .81f; }
    else if (Name == TEXT("Find")) { Group = TidePcm::MarketTag; Level = .76f; }
    else if (Name == TEXT("Lift")) { Group = TidePcm::LiftTag; Level = .75f; }
    else if (Name == TEXT("End")) { Group = TidePcm::FinaleTag; Level = .80f; }
    else if (Name == TEXT("BellDrive")) { Group=TEXT("TrialMusic"); Level=.55f; }
    else if (Name.StartsWith(TEXT("Trial"))) { Group=TEXT("TrialCall"); Level=.96f; }
    else if (Name == TEXT("KeeperBell")) { Group = TidePcm::BellTag; Level = .39f; }
    else if (Name.StartsWith(TEXT("Bell"))) { Group = TidePcm::BellTag; }

    Cues.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& Item) { return !Item.IsValid(); });
    if (!Group.IsNone())
    {
        TidePcm::FadeGroup(Cues, Group, .11f);
    }
    const float Pitch = bStep ? FMath::FRandRange(.922f, 1.078f) : 1.f;
    const bool bSignal = Name == TEXT("Chime") || Name == TEXT("PortHorn") || Name == TEXT("PortWhistle");
    const ESpace Space = bSpeech ? ESpace::Voice : bTrial ? ESpace::Battle : bSignal ? ESpace::Bell : ESpace::Machine;
    UAudioComponent* Voice = Position ? Emit(Wave, Space, *Position, Parent, Level, Pitch)
                                      : UGameplayStatics::SpawnSound2D(this, Wave, Level, Pitch);
    if (Voice)
    {
        if (bTrial || Group==TEXT("TrialCall"))
            Voice->ComponentTags.Add(TEXT("TrialAudio"));
        if (!Group.IsNone())
        {
            Voice->ComponentTags.Add(Group);
        }
        if (bSpeech)
        {
            Speech = Voice;
            Voice->OnAudioFinishedNative.AddUObject(this, &UTideAudio::SpeechFinished);
        }
        else if (Orchestra && Group==TEXT("TrialCall"))
        {
            TrialVoice = Voice;
            Voice->OnAudioFinishedNative.AddUObject(this, &UTideAudio::SpeechFinished);
            Mix(.09f);
        }
        // A finite procedural voice otherwise keeps returning silence after
        // its final PCM frame. Stop against the audio clock, including the tail.
        Voice->StopDelayed(Wave->Duration / Pitch + .08f);
        Cues.Emplace(Voice);
    }
    if (bSpeech)
    {
        Mix(.19f);
    }
}

bool UTideAudio::GunWarm(const FString& Name)
{
    if (const auto* Have = GunClips.Find(Name)) return Have->IsValid();
    auto& Clip = GunClips.Add(Name);
    TArray<uint8> Bytes;
    const FString Path = FPaths::ProjectContentDir() / TEXT("AudioSource") / (Name + TEXT(".wav"));
    if (FFileHelper::LoadFileToArray(Bytes, *Path, FILEREAD_Silent) && Bytes.Num() > TidePcm::HeaderBytes)
    {
        const uint8* H = Bytes.GetData();
        const int32 Channels = H[22];
        uint32 Rate, Data;
        FMemory::Memcpy(&Rate, H + 24, 4);
        FMemory::Memcpy(&Data, H + 40, 4);
        if (!FMemory::Memcmp(H, "RIFF", 4) && !FMemory::Memcmp(H + 8, "WAVEfmt ", 8) && !FMemory::Memcmp(H + 36, "data", 4) &&
            H[16] == 16 && H[20] == 1 && H[34] == 16 && Rate == 48000 && (Channels == 1 || Channels == 2) &&
            Data == uint32(Bytes.Num() - TidePcm::HeaderBytes) && Data % (2 * Channels) == 0)
            Clip = MakeShared<TArray<uint8>, ESPMode::ThreadSafe>(MoveTemp(Bytes));
    }
    if (!Clip) UE_LOG(LogTemp, Warning, TEXT("Torrid audio needs 48 kHz 16-bit PCM in %s"), *Path);
    return Clip.IsValid();
}

void UTideAudio::GunCue(const FString& Name, USceneComponent* Gun, FName Bone, FName Group, float Lead, bool bSpeaking, bool bAway)
{
    if (bMasterMuted || !IsValid(Gun) || !Gun->IsRegistered() || !GunWarm(Name)) return;
    const TSharedPtr<const TArray<uint8>, ESPMode::ThreadSafe> Data = GunClips.FindChecked(Name);
    const int32 Channels = (*Data)[22], Frame = 2 * Channels;
    const int32 Wait = FMath::RoundToInt32(FMath::Clamp(Lead, 0.f, 1.f) * 48000.f) * Frame;
    auto* Wave = NewObject<USoundWaveProcedural>();
    Wave->NumChannels = Channels;
    Wave->SetSampleRate(48000);
    const int32 Frames = (Wait + Data->Num() - TidePcm::HeaderBytes) / Frame;
    Wave->SetNumFrames(Frames);
    Wave->Duration = Frames / 48000.f;
    // If the mixer runs out of voices, a click goes before a shot does.
    Wave->Priority = Group == TEXT("GunShot") ? 8.f : 1.f;
    Wave->OnSoundWaveProceduralUnderflow.BindLambda([Data, Wait = Wait, Offset = TidePcm::HeaderBytes](USoundWaveProcedural* Stream, int32 Samples) mutable
    {
        if (Wait > 0)
        {
            TArray<uint8> Silence;
            Silence.SetNumZeroed(Wait);
            Stream->QueueAudio(Silence.GetData(), Wait);
            Wait = 0;
        }
        const int32 Count = FMath::Min(FMath::Max(8192, Samples * 2), Data->Num() - Offset);
        if (Count > 0) Stream->QueueAudio(Data->GetData() + Offset, Count);
        Offset += FMath::Max(0, Count);
    });
    // The echo gives way to the player's voice by 3 dB. The shot and the metal never do.
    // A shot and its echo are one recording cut in two. The mono half is split between two speakers so that the gains add
    // up to 1, about half in each, and the stereo half is not: so it takes twice the level to join them again.
    // Tools/test_gunsound.py --tape measures this and the balance with the voice.
    const float Level = (Channels == 1 ? 1.245f : .6225f) * (Group == TEXT("GunTail") && (bSpeaking || Speech.IsValid()) ? .71f : 1.f);
    UAudioComponent* Voice = Channels == 1 ? Emit(Wave, bAway ? ESpace::Battle : ESpace::Gun, FVector::ZeroVector, Gun, Level, 1.f, Bone)
                                           : UGameplayStatics::SpawnSound2D(this, Wave, Level);
    if (!Voice) return;
    Voice->ComponentTags.Add(Group);
    if (bTrial) Voice->ComponentTags.Add(TEXT("TrialAudio"));
    Voice->StopDelayed(Wave->Duration + .08f);
    Cues.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& Item) { return !Item.IsValid(); });
    Cues.Emplace(Voice);
}

void UTideAudio::GunStop(FName Group, float Fade)
{
    TidePcm::FadeGroup(Cues, Group, Fade);
}

void UTideAudio::StormCall(USceneComponent* Leader)
{
    if(StormVoice.IsValid())StormVoice->FadeOut(.22f,0.f);
    StormVoice.Reset();
    if(!IsValid(Leader) || bMasterMuted || bDialogueQuiet || Speech.IsValid() || Area!=4)return;
    if(auto* Wave=MakeWave(TEXT("StormWings"),false,true))
    {
        Cues.RemoveAllSwap([](const auto& Item) { return !Item.IsValid(); });
        if(auto* Voice=Emit(Wave, ESpace::Swarm, FVector::ZeroVector, Leader, .56f))
        {
            Voice->ComponentTags.Add(TidePcm::StreetTag);
            Voice->StopDelayed(Wave->Duration+.08f);
            Cues.Emplace(Voice);
            StormVoice=Voice;
            UE_LOG(LogTemp,Display,TEXT("VEY flight audio %.2f"),Wave->Duration);
        }
    }
}
void UTideAudio::WinderCue(const FString& Name, USceneComponent* Parent, const FVector& Offset, float Level)
{
    if (bMasterMuted || Area != 4 || bTrial || bEnding || bDialogueQuiet || Speech.IsValid() ||
        !IsValid(Parent) || !Parent->IsRegistered()) return;
    const bool Line = Name.StartsWith(TEXT("DH_Hello")) || (Name.Len() == 8 && (Name.StartsWith(TEXT("DH_Stop")) || Name.StartsWith(TEXT("DH_Wake"))));
    const bool Small = Name.StartsWith(TEXT("DH_Tick")) || Name == TEXT("DH_Lid");
    USoundWaveProcedural* Wave = MakeWave(Name, false, true);
    Cues.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& Item) { return !Item.IsValid(); });
    // The words stay as recorded. The works never sound quite the same twice.
    const float Pitch = Line ? 1.f : FMath::FRandRange(.97f, 1.03f);
    if (UAudioComponent* Voice = Emit(Wave, Line ? ESpace::Voice : Small ? ESpace::Work : ESpace::Machine, Offset, Parent, Level, Pitch))
    {
        Voice->ComponentTags.Add(TidePcm::StreetTag);
        Voice->StopDelayed(Wave->Duration / Pitch + .08f);
        Cues.Emplace(Voice);
    }
}
void UTideAudio::StreetFoley(int32 Resident, bool AtWork, bool Left, float Meters, const FVector& Contact)
{
    static_assert(StreetCount == UE_ARRAY_COUNT(TidePcm::Residents));
    const float Reach = AtWork ? 9.f : 8.f;
    if (bMasterMuted || Area != 4 || bTrial || bEnding || bDialogueQuiet || Speech.IsValid() ||
        Resident < 0 || Resident >= int32(UE_ARRAY_COUNT(TidePcm::Residents)) ||
        !(Meters >= 0.f && Meters < Reach) || Contact.ContainsNaN())
    {
        return;
    }

    // Debounce repeated planted frames per person. Work gestures must never
    // suppress a correctly timed footfall, or interrupt the ward sound bed.
    const double Now = FPlatformTime::Seconds();
    double& Due = AtWork ? StreetWorkDue[Resident] : StreetStepDue[Resident];
    if (Now < Due)
    {
        return;
    }
    Due = Now + (AtWork ? 1.65 : .22);
    Cues.RemoveAllSwap([](const TWeakObjectPtr<UAudioComponent>& Item) { return !Item.IsValid(); });
    int32 Active = 0;
    for (const auto& Item : Cues)
    {
        if (UAudioComponent* Voice = Item.Get();
            Voice && Voice->ComponentHasTag(TidePcm::StreetTag) && Voice->IsPlaying())
        {
            ++Active;
        }
    }
    // Reserve the last two slots for walkers passing within arm's reach.
    if (Active >= (Meters < 2.5f ? 5 : 3))
    {
        return;
    }

    const auto& Profile = TidePcm::Residents[Resident];
    uint8& Counter = StreetTakes[3*Resident + (AtWork ? 2 : (Left ? 0 : 1))];
    const int32 Alternate = (Counter++ + Resident) & 1;
    const int32 Take = AtWork ? Alternate + 1 : 2*Alternate + (Left ? 1 : 2);
    const FString Id = FString::Printf(TEXT("Walk%s%d"), AtWork ? Profile.Trade : Profile.Sole, Take);
    // Meters is only a scheduling hint. The engine owns the full distance curve.
    const float Level = AtWork ? .351f : .312f;
    USoundWaveProcedural* Wave = MakeWave(Id, false, true);
    if (Wave)
    {
        const float Pitch = (AtWork ? 1.f : Profile.Pitch) * FMath::FRandRange(.979f, 1.021f);
        if (UAudioComponent* Voice = Emit(Wave, AtWork ? ESpace::Work : ESpace::Step, Contact, nullptr, Level, Pitch))
        {
            Voice->ComponentTags.Add(TidePcm::StreetTag);
            Voice->StopDelayed(Wave->Duration / Pitch + .08f);
            Cues.Emplace(Voice);
        }
    }
}

void UTideAudio::SetQuiet(bool bQuiet, bool bConversation)
{
    if (bQuiet && !bDialogueQuiet)
    {
        TidePcm::FadeGroup(Cues, TidePcm::StreetTag, .075f);
    }
    const bool bWasSpeaking = Speech.IsValid();
    if (!bQuiet)
    {
        InterruptSpeech();
    }
    if (bDialogueQuiet != bQuiet || bConversationPage != bConversation || (bWasSpeaking && !bQuiet))
    {
        bDialogueQuiet = bQuiet;
        bConversationPage = bConversation;
        Mix(bQuiet ? .32f : .53f);
    }
}

void UTideAudio::SetFinale(bool bFinale, bool bRain)
{
    if (bEnding != bFinale)
    {
        bEnding = bFinale;
        if (bEnding) TidePcm::FadeGroup(Cues, TidePcm::StreetTag, .095f);
        if (!bEnding)
        {
            TidePcm::FadeGroup(Cues, TidePcm::FinaleTag, .46f);
        }
        Mix(.81f);
    }
    if (bEnding && bRain)
    {
        if (!Weather.IsValid())
        {
            Weather = StartLoop(TEXT("Rain"), .84f, 1.14f);
        }
    }
    else
    {
        RetireLoop(Weather, .91f);
    }
}

void UTideAudio::StopCues()
{
    Speech.Reset();
    TrialVoice.Reset();
    for (const auto& Item : Cues)
    {
        if (UAudioComponent* Voice = Item.Get())
        {
            Voice->Stop();
        }
    }
    Cues.Reset();
}

void UTideAudio::SetMuted(bool bMuted)
{
    bMasterMuted = bMuted;
    if (bMasterMuted)
    {
        StopCues();
        Mix(.29f);
    }
    if (Score.IsValid())
    {
        Score->SetVolumeMultiplier(bMasterMuted ? 0.f : BenchScore);
    }
    if (Weather.IsValid())
    {
        Weather->SetVolumeMultiplier(bMasterMuted ? 0.f : 1.f);
    }
}

#if !UE_BUILD_SHIPPING
// Run with -game -TideTest=SpatialAudio and an audio device. Exercise the real
// mixer components, including simultaneous stereo and mono uses of one file.
bool UTideAudio::VerifySpatial(const FVector& Listener)
{
    SetMuted(false);
    const FVector Left = Listener - FVector(0, 215, 0);
    const FVector Right = Listener + FVector(0, 215, 0);
    auto* Rig = NewObject<USceneComponent>(GetOwner());
    Rig->SetWorldLocation(Left);
    Rig->RegisterComponent();
    Cue(TEXT("Chime"));
    auto* Stereo = Cues.IsEmpty() ? nullptr : Cues.Last().Get();
    CueOn(TEXT("Chime"), Rig);
    auto* Moving = Cues.IsEmpty() ? nullptr : Cues.Last().Get();
    CueAt(TEXT("PortPiston"), Left);
    auto* Fixed = Cues.IsEmpty() ? nullptr : Cues.Last().Get();
    const auto* A = Moving ? Moving->GetAttenuationSettingsToApply() : nullptr;
    const auto* Original = Stereo ? Cast<USoundWaveProcedural>(Stereo->GetSound()) : nullptr;
    const auto* Point = Moving ? Cast<USoundWaveProcedural>(Moving->GetSound()) : nullptr;
    bool Pass = Original && Point && Original->NumChannels == 2 && Point->NumChannels == 1 &&
        Original->Duration == Point->Duration && Moving->IsPlaying() && Moving->bAllowSpatialization &&
        A && A->bSpatialize && A->bAttenuate && A->bAttenuateWithLPF && A->bEnableOcclusion &&
        Moving->GetAttachParent() == Rig && Moving->GetComponentLocation().Equals(Left);
    UE_LOG(LogTemp,Display,TEXT("TORRID SPATIAL stereo=%d point=%d playing=%d spatial=%d attached=%d location=%d initial=%d"),
        Original ? Original->NumChannels : -1, Point ? Point->NumChannels : -1,
        Moving && Moving->IsPlaying(), Moving && Moving->bAllowSpatialization,
        Moving && Moving->GetAttachParent() == Rig, Moving && Moving->GetComponentLocation().Equals(Left), Pass);
    Rig->SetWorldLocation(Right);
    Pass &= Moving && Moving->GetComponentLocation().Equals(Right) && Fixed &&
            Fixed->GetComponentLocation().Equals(Left);
    UE_LOG(LogTemp,Display,TEXT("TORRID SPATIAL moved=%d fixed=%d"),
        Moving && Moving->GetComponentLocation().Equals(Right), Fixed && Fixed->GetComponentLocation().Equals(Left));
    for (int32 I = 0; I < int32(ESpace::Count); ++I)
    {
        auto* Voice = Emit(MakeWave(TEXT("WalkHeel1"), false, true), ESpace(I), Right, nullptr, .01f);
        const auto* Settings = Voice ? Voice->GetAttenuationSettingsToApply() : nullptr;
        if (!Settings)
        {
            UE_LOG(LogTemp,Warning,TEXT("TORRID SPATIAL missing profile %d"),I);
            Pass = false;
            continue;
        }
        const float Near = Settings->AttenuationShapeExtents.X;
        const float Span = Settings->FalloffDistance;
        const float Half = Settings->Evaluate(FTransform::Identity, FVector(Near + .5f*Span, 0, 0));
        const float Inside = Settings->Evaluate(FTransform::Identity, FVector::ZeroVector);
        const float Outside = Settings->Evaluate(FTransform::Identity, FVector(Near + Span + 1, 0, 0));
        UE_LOG(LogTemp,Display,TEXT("TORRID SPATIAL profile %d near %.3f mid %.3f far %.3f"), I, Inside, Half, Outside);
        Pass &= Inside > .99f && Half > .1f && Half < .7f && Outside < .001f;
        Voice->Stop();
    }
    SetMuted(true);
    Rig->DestroyComponent();
    return Pass && Cues.IsEmpty();
}

// Collect only energy totals from this game's stereo output. No sample capture,
// disk writes or calls back into game objects on the mixer thread.
class FTideStereoMeter final : public ISubmixBufferListener
{
public:
    std::atomic<int32> Window{-1};
    double Energy[3][2] = {};
    std::atomic<int32> Completed{-1};
    std::atomic<int32> SeenChannels{0}, SeenRate{0}, Buffers{0};
    double Total = 0.;
    void OnNewSubmixBuffer(const USoundSubmix*, float* Data, int32 Count, int32 Channels, int32 Rate, double) override
    {
        SeenChannels.store(Channels); SeenRate.store(Rate); Buffers.fetch_add(1);
        for (int32 I = 0; I < Count; ++I) Total += FMath::Square(double(Data[I]));
        const int32 Index = Window.load();
        // The main submix carries the device's channel count. Read the front
        // pair whatever the layout, so a surround output does not meter silence.
        if (Index >= 0 && Index < 3 && Channels >= 2)
        {
            for (int32 I = 0; I + 1 < Count; I += Channels)
            {
                Energy[Index][0] += FMath::Square(double(Data[I]));
                Energy[Index][1] += FMath::Square(double(Data[I + 1]));
            }
        }
        Completed.store(Index);
    }
};

bool UTideAudio::MeasureSpatial(int32 Phase, const FVector& Listener, const FVector& Right)
{
    auto* Device = GetWorld()->GetAudioDeviceRaw();
    if (!Device) return false;
    if (Phase == 0)
    {
        StereoMeter = MakeShared<FTideStereoMeter, ESPMode::ThreadSafe>();
        // An unattended window never has focus, and the engine mutes the mix
        // for an unfocused game by default. Measure at full level regardless.
        FApp::SetUnfocusedVolumeMultiplier(1.f);
        UE_LOG(LogTemp, Display, TEXT("TORRID SPATIAL focus %d unfocused volume %.2f"), FApp::HasFocus(), FApp::GetUnfocusedVolumeMultiplier());
        Device->RegisterSubmixBufferListener(StereoMeter.ToSharedRef(), Device->GetMainSubmixObject());
        // VerifySpatial has stopped all earlier cues and muted the score.
        bMasterMuted = false;
        return true;
    }
    if (!StereoMeter) return false;
    if (Phase <= 3)
    {
        const float Distance[] = {-230.f, 230.f, 1050.f};
        StereoMeter->Window.store(Phase-1);
        // The cue list compacts as voices expire, so find the new voice by
        // identity rather than by position.
        TSet<UAudioComponent*> Known;
        for (const auto& C : Cues) if (C.IsValid()) Known.Add(C.Get());
        CueAt(TEXT("PortPiston"), Listener + Right * Distance[Phase-1]);
        UAudioComponent* Voice = nullptr;
        for (const auto& C : Cues) if (C.IsValid() && !Known.Contains(C.Get())) Voice = C.Get();
        USoundWaveProcedural* Wave = Voice ? Cast<USoundWaveProcedural>(Voice->Sound) : nullptr;
        FVector Ear = FVector::ZeroVector; bool Spatialized = false;
        if (Voice) Spatialized = Voice->bAllowSpatialization;
        UE_LOG(LogTemp, Display, TEXT("TORRID SPATIAL cue %d voice %d playing %d at %s duration %.3f channels %d submix %s spatial %d muted %d quiet %d listener %s"),
            Phase, Voice != nullptr, Voice && Voice->IsPlaying(), Voice ? *Voice->GetComponentLocation().ToString() : TEXT("-"),
            Wave ? Wave->Duration : -1.f, Wave ? Wave->NumChannels : 0, Wave && Wave->SoundSubmixObject ? TEXT("custom") : TEXT("main"),
            Spatialized, bMasterMuted, bDialogueQuiet, *Listener.ToString());
        return true;
    }
    if (Phase == 4)
    {
        StereoMeter->Window.store(3);
        return true;
    }
    Device->UnregisterSubmixBufferListener(StereoMeter.ToSharedRef(), Device->GetMainSubmixObject());
    // The mixer must have observed the closed window before reading its totals.
    if (StereoMeter->Completed.load() != 3) return false;
    const auto& E = StereoMeter->Energy;
    UE_LOG(LogTemp,Display,TEXT("TORRID SPATIAL meter buffers %d channels %d rate %d total %.6f"),
        StereoMeter->Buffers.load(), StereoMeter->SeenChannels.load(), StereoMeter->SeenRate.load(), StereoMeter->Total);
    UE_LOG(LogTemp,Display,TEXT("TORRID SPATIAL left %.5f/%.5f right %.5f/%.5f distant %.5f/%.5f"),
        E[0][0], E[0][1], E[1][0], E[1][1], E[2][0], E[2][1]);
    const bool Pass = E[0][0] > 2.*E[0][1] && E[1][1] > 2.*E[1][0] &&
                      E[2][1] > .000001 && E[2][1] < .45*E[1][1];
    StereoMeter.Reset();
    return Pass;
}
#endif

void UTideAudio::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    StopCues();
    if (Score.IsValid())
    {
        Score->Stop();
    }
    if (Weather.IsValid())
    {
        Weather->Stop();
    }
    Score.Reset();
#if !UE_BUILD_SHIPPING
    if (Orchestra && Orchestra->bTrace)
        UE_LOG(LogTemp, Display, TEXT("TORRID SCORE stopped frame=%d peak=%d"), Orchestra->Frames.load(), Orchestra->Peak.load());
#endif
    Orchestra.Reset();
    Weather.Reset();
    UGameplayStatics::DeactivateReverbEffect(this, TidePcm::RoomTag);
    MonoClips.Reset();
    Clips.Reset();
    Super::EndPlay(EndPlayReason);
}
