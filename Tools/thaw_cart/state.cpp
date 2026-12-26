// Runs ThawCart.h over a schedule and writes a row a frame. Stdin: "seconds speed alone gone" lines, gone = a block lifted at the start (-1 none)
#include <cstdio>
#include "ThawCart.h"
int main(int c,char** v)
{
    double Fps=30;if(c>1)sscanf(v[1],"%lf",&Fps);
    FThawCart C;double S,V;int Alone,Gone,F=0;
    puts("frame,way,wheel,engine,pitch,heave,lean,wound,speed,pull,help,a0,b0,a1,b1,a2,b2,y0,y1,y2,y3,h0,h1,h2,h3,up,alone");
    while(scanf("%lf %lf %d %d",&S,&V,&Alone,&Gone)==4)
    {
        if(Gone>=0)C.Ice[Gone].Here=false;
        for(int N=int(S*Fps+.5);N>0;--N,++F)
        {
            C.Tick(1/Fps,V,Alone!=0);
            printf("%d,%.5f,%.5f,%.5f,%.6f,%.6f,%.6f,%.5f,%.4f,%.2f,%.2f",F,C.Way,C.Wheel,C.Engine,C.Pitch,C.Heave,C.Lean,C.Wound/C.Store,C.Speed,C.Pull,C.Help);
            for(auto& H:C.Hang)printf(",%.5f,%.5f",H.A,H.B);
            for(auto& B:C.Ice)printf(",%.5f",B.Y);
            for(auto& B:C.Ice)printf(",%d",int(B.Here));
            printf(",%.4f,%d\n",C.Props,Alone);
        }
    }
}
