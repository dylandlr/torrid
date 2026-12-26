// Runs GunFluid.h over a scripted scene and prints one row a frame, for the preview and the tests.
#include "../../../Source/Torrid/GunFluid.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
using namespace GunFluid;
int main(int Count,char** Args)
{
    if(Count>1 && !strcmp(Args[1],"modes"))
    {
        const FTank* T[]={&Tube,&Window,&Vial};const char* N[]={"tube","window","vial"};
        for(int I=0;I<3;++I){const FMode A=Mode(*T[I],T[I]->Long),B=Mode(*T[I],T[I]->Wide);printf("%s %.6f %.6f %.6f %.6f %.6f\n",N[I],Rate(A),Rate(B),A.Damp,A.Pull,Climb(*T[I]));}
        return 0;
    }
    // stdin: fps, then rows of: tank xyz (m), X axis, Y axis, Z axis, stir. argv[1]: tube, window or vial.
    FState S(!strcmp(Args[1],"vial")?Vial:!strcmp(Args[1],"window")?Window:Tube);
    double Fps;if(scanf("%lf",&Fps)!=1)return 1;
    V P;FAxes G;double Stir;
    while(scanf("%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf%lf",&P.X,&P.Y,&P.Z,&G.X.X,&G.X.Y,&G.X.Z,&G.Y.X,&G.Y.Y,&G.Y.Z,&G.Z.X,&G.Z.Y,&G.Z.Z,&Stir)==13)
    {
        S.Step(P,G,1/Fps,Stir);const V U=G.In(S.Up);
        printf("%.6f %.6f %.6f %.7f %.5f %.6f %.6f %.6f\n",U.X,U.Y,U.Z,S.Hump,S.Froth,S.Rise,S.Drift,S.Film);
    }
}
