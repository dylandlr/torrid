// Prints the drops of one Capstan hit: position, velocity, radius. Used by scene.py so the preview shows the game's own splash.
#include "SteamShot.h"
#include <cstdio>
#include <cstdlib>
int main(int,char** A)
{
    SteamShot::FStrike S;S.Slot=SteamGun::RotarySlot;S.Serial=std::atoi(A[1]);S.At={0,0,0};S.Normal={0,0,1};S.Way={40,0,-150};
    SteamShot::FDrop D[64];const int N=SteamShot::Splash(S,D,64);
    for(int I=0;I<N;++I)std::printf("%g %g %g %g %g %g %g\n",D[I].At.X,D[I].At.Y,D[I].At.Z,D[I].Way.X,D[I].Way.Y,D[I].Way.Z,D[I].Radius);
}
