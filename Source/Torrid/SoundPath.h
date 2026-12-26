#pragma once

// How a sound gets from where it is made to the ear, over a plan of house walls. No Unreal types, so
// Tools/soundbank/path_test.cpp can check it with real numbers. Lengths are metres, frequencies hertz.
//
// Straight if nothing is in the way. Otherwise the shortest way round one or two house corners, or over the roofs.
// The longer the detour, the quieter and duller it is (Maekawa's barrier curve), and it is heard from the corner it comes round.
#include <algorithm>
#include <cmath>
#include <vector>

namespace SoundPath
{
    constexpr double SpeedOfSound = 343.;
    struct FPoint { double X = 0., Y = 0., Z = 0.; };
    inline FPoint operator-(FPoint A, FPoint B) { return {A.X-B.X, A.Y-B.Y, A.Z-B.Z}; }
    inline double Long(FPoint A) { return std::sqrt(A.X*A.X+A.Y*A.Y+A.Z*A.Z); }
    inline double Flat(FPoint A, FPoint B) { return std::hypot(A.X-B.X, A.Y-B.Y); }

    // A house seen from above: middle, the direction of its front, half its width and depth, and the height of its roof.
    struct FHouse
    {
        double X, Y, AlongX, AlongY, HalfWide, HalfDeep, Top;
        // The part of the way from A to B inside the house, as fractions. False when the way misses it.
        bool Cut(FPoint A, FPoint B, double& In, double& Out) const
        {
            const double Px = (A.X-X)*AlongX+(A.Y-Y)*AlongY, Py = -(A.X-X)*AlongY+(A.Y-Y)*AlongX;
            const double Dx = (B.X-A.X)*AlongX+(B.Y-A.Y)*AlongY, Dy = -(B.X-A.X)*AlongY+(B.Y-A.Y)*AlongX;
            In = 0.; Out = 1.;
            const double P[2] = {Px, Py}, D[2] = {Dx, Dy}, H[2] = {HalfWide, HalfDeep};
            for (int I = 0; I < 2; ++I)
            {
                if (std::abs(D[I]) < 1.e-9) { if (std::abs(P[I]) >= H[I]) return false; continue; }
                double S = (-H[I]-P[I])/D[I], E = (H[I]-P[I])/D[I];
                if (S > E) std::swap(S, E);
                In = std::max(In, S); Out = std::min(Out, E);
                if (Out-In < 1.e-6) return false;
            }
            return true;
        }
        bool Blocks(FPoint A, FPoint B) const
        {
            double In, Out;
            if (!Cut(A, B, In, Out)) return false;
            return std::min(A.Z+(B.Z-A.Z)*In, A.Z+(B.Z-A.Z)*Out) < Top;
        }
    };

    struct FHeard
    {
        bool Clear = true;
        double Metres = 0.;       // the way the sound really goes
        double Detour = 0.;       // how much longer that is than the straight line
        double Gain = 1.;         // on top of the fading with distance
        double Cutoff = 20000.;   // the highest pitch that gets round
        FPoint From;              // the direction it is heard from: the first corner, or the source itself
    };

    inline bool Open(const std::vector<FHouse>& Houses, FPoint A, FPoint B)
    {
        for (const auto& H : Houses) if (H.Blocks(A, B)) return false;
        return true;
    }

    // Over the roofs: the rope pulled tight over everything that stands in the way.
    inline double OverRoofs(const std::vector<FHouse>& Houses, FPoint Source, FPoint Ear, FPoint& First)
    {
        const double Run = Flat(Source, Ear);
        std::vector<std::pair<double,double>> Points{{0., Ear.Z}};
        for (const auto& H : Houses)
        {
            double In, Out;
            if (!H.Cut(Ear, Source, In, Out)) continue;
            Points.push_back({In*Run, H.Top}); Points.push_back({Out*Run, H.Top});
        }
        Points.push_back({Run, Source.Z});
        std::sort(Points.begin()+1, Points.end()-1);
        std::vector<std::pair<double,double>> Rope;
        for (const auto& P : Points)
        {
            while (Rope.size() > 1)
            {
                const auto& A = Rope[Rope.size()-2]; const auto& B = Rope.back();
                if ((B.first-A.first)*(P.second-A.second)-(B.second-A.second)*(P.first-A.first) < 0.) break;
                Rope.pop_back();
            }
            Rope.push_back(P);
        }
        double Sum = 0.;
        for (size_t I = 1; I < Rope.size(); ++I) Sum += std::hypot(Rope[I].first-Rope[I-1].first, Rope[I].second-Rope[I-1].second);
        const double T = Run > 1.e-6 ? Rope[1].first/Run : 1.;
        First = {Ear.X+(Source.X-Ear.X)*T, Ear.Y+(Source.Y-Ear.Y)*T, Rope[1].second};
        return Sum;
    }

    inline FHeard Trace(const std::vector<FHouse>& All, FPoint Source, FPoint Ear)
    {
        FHeard Out;
        const double Straight = Long(Source-Ear);
        Out.Metres = Straight; Out.From = Source;
        // Only houses near the way matter. One that holds the source or the ear is its own room, not a wall between them.
        const double Reach = Flat(Source, Ear)*.5+18.;
        const FPoint Mid{(Source.X+Ear.X)*.5, (Source.Y+Ear.Y)*.5, 0.};
        std::vector<FHouse> Near;
        for (const auto& H : All)
        {
            if (std::hypot(H.X-Mid.X, H.Y-Mid.Y) > Reach+std::hypot(H.HalfWide, H.HalfDeep)) continue;
            auto Holds = [&H](FPoint P)
            {
                return std::abs((P.X-H.X)*H.AlongX+(P.Y-H.Y)*H.AlongY) < H.HalfWide && std::abs(-(P.X-H.X)*H.AlongY+(P.Y-H.Y)*H.AlongX) < H.HalfDeep;
            };
            if (!Holds(Source) && !Holds(Ear)) Near.push_back(H);
        }
        if (Open(Near, Source, Ear)) return Out;

        double Best = OverRoofs(Near, Source, Ear, Out.From);
        // Round the houses, with the corners a hand's breadth clear of the wall. The height changes evenly along the way.
        struct FCorner { FPoint At; double Ear, Source; };
        std::vector<FCorner> Mine, Its;
        const double Low = std::min(Source.Z, Ear.Z);
        FPoint E = Ear, S = Source; E.Z = S.Z = Low;
        for (const auto& H : Near)
            for (int K = 0; K < 4; ++K)
            {
                const double U = (K&1 ? 1. : -1.)*(H.HalfWide+.12), W = (K&2 ? 1. : -1.)*(H.HalfDeep+.12);
                const FPoint C{H.X+U*H.AlongX-W*H.AlongY, H.Y+U*H.AlongY+W*H.AlongX, Low};
                const double A = Flat(C, E), B = Flat(C, S);
                if (A+B >= Best) continue;
                const bool SeesEar = Open(Near, C, E), SeesSource = Open(Near, C, S);
                if (SeesEar) Mine.push_back({C, A, B});
                if (SeesSource) Its.push_back({C, A, B});
                if (SeesEar && SeesSource)
                {
                    const double Way = std::hypot(A+B, Source.Z-Ear.Z);
                    if (Way < Best) { Best = Way; Out.From = C; }
                }
            }
        for (const auto& A : Mine)
            for (const auto& B : Its)
            {
                const double Step = Flat(A.At, B.At), Way = std::hypot(A.Ear+Step+B.Source, Source.Z-Ear.Z);
                if (Way < Best && Open(Near, A.At, B.At)) { Best = Way; Out.From = A.At; }
            }
        Out.Clear = false;
        Out.Metres = std::max(Best, Straight);
        Out.Detour = Out.Metres-Straight;
        // Maekawa: 10 log10(3 + 20 N), N = 2 x detour / wavelength, here at 500 Hz. The walls across the street throw some of it
        // back, so it is never less than a sixth. The top goes first, because short waves bend least.
        const double Loss = 10.*std::log10(3.+40.*Out.Detour*500./SpeedOfSound);
        Out.Gain = std::max(1./6., std::pow(10., -.6*(Loss-4.77)/20.)*.8);
        Out.Cutoff = std::min(9000., std::max(700., 7000./std::sqrt(1.+3.*Out.Detour)));
        return Out;
    }

    // How a sound fades between its inner and its outer radius (0 to 1). TideAudio.cpp gives the engine the same curve, so a loss
    // can be handed over as extra distance and nobody else's volume has to be touched.
    constexpr double Fades[][2] = {{0., 1.}, {.25, .65}, {.55, .32}, {.85, .09}, {1., 0.}};
    inline double Fade(double T)
    {
        if (T <= 0.) return 1.;
        for (int I = 1; I < 5; ++I)
            if (T < Fades[I][0]) return Fades[I-1][1]+(Fades[I][1]-Fades[I-1][1])*(T-Fades[I-1][0])/(Fades[I][0]-Fades[I-1][0]);
        return 0.;
    }
    inline double Unfade(double Level)
    {
        if (Level >= 1.) return 0.;
        for (int I = 1; I < 5; ++I)
            if (Level >= Fades[I][1]) return Fades[I-1][0]+(Fades[I][0]-Fades[I-1][0])*(Fades[I-1][1]-Level)/(Fades[I-1][1]-Fades[I][1]);
        return 1.;
    }

    // The pitch of something that comes nearer (Closing > 0) or goes away, in metres a second.
    inline double Doppler(double Closing)
    {
        Closing = std::max(-60., std::min(60., Closing));
        return SpeedOfSound/(SpeedOfSound-Closing);
    }

    // The echo of a place, from how far it is to the walls all round and how much of the round is open.
    struct FEcho { double Decay, Delay, Wet; };
    inline FEcho Echo(const std::vector<FHouse>& Houses, FPoint Ear)
    {
        constexpr int Ways = 24; constexpr double Far = 45.;
        double Sum = 0., Nearest = Far; int Shut = 0;
        for (int I = 0; I < Ways; ++I)
        {
            const double Turn = 6.283185307179586*I/Ways;
            const FPoint End{Ear.X+Far*std::cos(Turn), Ear.Y+Far*std::sin(Turn), Ear.Z};
            double Hit = 1.;
            for (const auto& H : Houses)
            {
                double In, Out;
                if (Ear.Z < H.Top && H.Cut(Ear, End, In, Out) && In > 0.) Hit = std::min(Hit, In);
            }
            if (Hit < 1.) { ++Shut; Sum += Hit*Far; Nearest = std::min(Nearest, Hit*Far); }
        }
        if (Shut == 0) return {.35, .06, .06};
        const double Room = Sum/Shut, Closed = double(Shut)/Ways;
        // Outdoors the sky swallows most of it. Wide places answer later and longer, narrow ones at once and more strongly.
        return {.35+Closed*(.5+.035*Room), std::min(.1, 2.*Nearest/SpeedOfSound), Closed*(.16+1.1/(2.+Room))};
    }
}
