"""Check BodyTurn.h, how Oakum's body comes round after his path, against captured people (human_motion/turning.py).
  python -B Tools/test_body_turn.py        needs g++ and numpy, no Unreal and no captures"""
import subprocess,tempfile
from pathlib import Path
import numpy as np
SRC=Path(__file__).resolve().parents[1]/'Source/Torrid'
MAIN=r'''
#include "BodyTurn.h"
#include <cstdio>
#include <iostream>
int main(){int N;std::cin>>N;FBodyTurn T;double H=0;for(int I=0;I<N;++I){double Dt,Way,Speed;std::cin>>Dt>>Way>>Speed;if(!I)H=Way;H+=T.Step(Dt,H,Way);std::printf("%.6f %.5f %.5f %.5f\n",H,T.Rate,T.Lean(Speed),T.Shoulders());}}
'''
near=lambda a:(a+180)%360-180;unit=lambda a:np.array([np.cos(np.radians(a)),np.sin(np.radians(a))])
def path(way,end,rate,speed=150.,jitter=0.):
    """the game's own path: the velocity goes after the keys or the view at 13 a second"""
    v=speed*unit(way(0));rng=np.random.default_rng(1);t=0;out=[]
    while t<end:dt=(1+jitter*rng.uniform(-1,1))/rate;t+=dt;v=v+(speed*unit(way(t))-v)*min(1,13*dt);out.append((t,dt,np.degrees(np.arctan2(v[1],v[0])),np.hypot(*v)))
    return np.array(out)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        (Path(d)/'t.cpp').write_text(MAIN);subprocess.run(['g++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-I',str(SRC),f'{d}/t.cpp','-o',f'{d}/t'],check=True)
        def turn(P):
            r=subprocess.run([f'{d}/t'],input='%d\n'%len(P)+'\n'.join('%.9f %.9f %.6f'%tuple(p[1:]) for p in P),capture_output=True,text=True,check=True).stdout
            A=np.array([[float(q) for q in l.split()] for l in r.splitlines()]);assert np.isfinite(A).all();return A
        print('path turns at | hips ahead | lean | shoulders ahead of hips      (people, hips ahead: 1.4 at 22, 2.8 at 40, 6.9 at 65, 9.3 at 100)')
        for w,hips in((22,1.4),(40,2.8),(65,6.9),(100,9.3)):
            for rate in(30,60,144):
                for s in(1,-1):
                    P=path(lambda t:s*w*t,4,rate);A=turn(P);ahead=near(A[-1,0]-P[-1,2])*s;assert abs(ahead-hips)<3.2,(w,rate,ahead);assert 0<A[-1,2]*s<=8 and 0<A[-1,3]*s<3.01
                    if rate==60 and s==1:print(f'{w:4d} deg/s     | {ahead:10.1f} | {A[-1,2]:4.1f} | {A[-1,3]:.1f}')
        print('by key | seconds to 90% | past the mark, deg | fastest, deg/s')
        for a in(45,90,135,179.9):
            for rate in(30,60,144):
                for s in(1,-1):
                    for jitter in(0,.4):
                        P=path(lambda t:0 if t<1 else s*a,4,rate,jitter=jitter);H=turn(P);h=np.unwrap(H[:,0],period=360);h=h*np.sign(h[-1]);t=P[:,0]-1;late=t[(h>h[-1]*.9).argmax()];over=h.max()-h[-1]
                        assert abs(abs(near(H[-1,0]))-a)<.3 and abs(h[-1])<181,(a,h[-1])
                        assert late<.75 and over<11 and h.min()>-1 and np.abs(H[:,1]).max()<420,(a,rate,late,over,h.min())
                        if rate==60 and s==1 and not jitter:print(f'{a:6.0f} | {late:14.2f} | {over:18.1f} | {np.abs(H[:,1]).max():.0f}')
        # At a run: right, back, ahead and right again within a second. He may not spin round on the spot to get there.
        for rate in(30,60,144):
            P=path(lambda t:270 if t<1 else 180 if t<1.333 else 0 if t<1.867 else 270,4.5,rate,596);h=np.unwrap(turn(P)[:,0],period=360);assert abs(h[-1]-h[0])<30 and np.ptp(h)<300,(rate,h[-1]-h[0],np.ptp(h))
    print('PASS')
