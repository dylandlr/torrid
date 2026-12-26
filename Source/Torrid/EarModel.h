#pragma once
// What a head does to a sound on its way to the two ears. Plain C++, so Tools/soundbank/ear_test.cpp can check it without Unreal.
//
// The ear turned away hears it later (Woodworth: up to .66 ms round a head of 8.75 cm radius) and duller, because the head is in the
// way; the ear turned towards it hears a little more treble. After Brown and Duda, "An efficient HRTF model for 3-D sound", 1997.
// Straight ahead, above and behind, both ears hear exactly what came in. EarPlugin.cpp gives this to Unreal's mixer.
#include <algorithm>
#include <cmath>
#include <vector>
namespace EarModel
{
    constexpr double Radius = .0875, Speed = 343., HalfPi = 1.5707963267948966;
    constexpr double Shadow = .9; // of the treble, how much the head takes from the far ear; 1 would be a perfect ball

    // Side: where the sound is, from -1 (left) over 0 (ahead, above, behind) to 1 (right). Ear: -1 left, 1 right.
    inline double Delay(double Side, int Ear)
    {
        const double S = std::clamp(Side, -1., 1.) * Ear;
        return Radius / Speed * (S >= 0. ? 1. - S : 1. + std::asin(-S)); // seconds, never below zero
    }
    inline double Treble(double Side, int Ear) { return 1. + Shadow * std::clamp(Side, -1., 1.) * Ear; }

    class FVoice
    {
    public:
        void Start(double InRate)
        {
            Rate = InRate;
            Line.assign(256, 0.f); // 1.3 ms at 192 kHz, twice what is needed
            At = 0; bFirst = true;
            Low[0] = Low[1] = 0.;
        }
        // Mono in, left and right in turn out. The place glides over the block, so a turning head makes no clicks.
        void Run(const float* In, float* Out, int Frames, double Side, double Gain)
        {
            if (Line.empty()) Start(48000.);
            if (!(std::abs(Side) <= 1.)) Side = Side > 1. ? 1. : Side < -1. ? -1. : 0.; // also catches a number that is none
            if (bFirst) { Was = Side; GainWas = Gain; bFirst = false; }
            const double Pole = 1. - std::exp(-2. * Speed / Radius / Rate);
            const double Ahead = Delay(0., 1) * Rate, Spare = 1. + std::ceil(Ahead) - Ahead;
            double From[2], To[2], AlphaFrom[2], AlphaTo[2];
            for (int E = 0; E < 2; ++E)
            {
                const int Ear = E ? 1 : -1;
                From[E] = Delay(Was, Ear) * Rate; To[E] = Delay(Side, Ear) * Rate;
                AlphaFrom[E] = Treble(Was, Ear); AlphaTo[E] = Treble(Side, Ear);
            }
            const int Mask = int(Line.size()) - 1;
            for (int I = 0; I < Frames; ++I)
            {
                Line[size_t(At)] = In[I];
                const double K = double(I + 1) / Frames, G = GainWas + (Gain - GainWas) * K;
                for (int E = 0; E < 2; ++E)
                {
                    // Between two samples a curve through four, because a straight line would cost treble. 
                    // Spare makes room for it, and puts a sound straight ahead exactly on a sample, so that it stays untouched.
                    const double D = From[E] + (To[E] - From[E]) * K + Spare;
                    const int Whole = int(D);
                    const double F = D - Whole;
                    const double A = Line[size_t((At - Whole + 1) & Mask)], B = Line[size_t((At - Whole) & Mask)];
                    const double C = Line[size_t((At - Whole - 1) & Mask)], Z = Line[size_t((At - Whole - 2) & Mask)];
                    const double X = -F*(F-1.)*(F-2.)/6. * A + (F+1.)*(F-1.)*(F-2.)/2. * B - (F+1.)*F*(F-2.)/2. * C + (F+1.)*F*(F-1.)/6. * Z;
                    Low[E] += Pole * (X - Low[E]);
                    const double Alpha = AlphaFrom[E] + (AlphaTo[E] - AlphaFrom[E]) * K;
                    Out[2*I + E] = float(G * (Low[E] + Alpha * (X - Low[E])));
                }
                At = (At + 1) & Mask;
            }
            Was = Side; GainWas = Gain;
        }
    private:
        std::vector<float> Line;
        double Rate = 48000., Was = 0., GainWas = 1., Low[2] = {0., 0.};
        int At = 0;
        bool bFirst = true;
    };
}
