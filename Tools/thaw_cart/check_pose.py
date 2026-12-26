"""Do the C++ bones (ThawCart.h, Bone and Move) stand where the Blender rig puts them? python check_pose.py   Needs bpy and g++"""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import model, rig
CPP = r'''
#include <cstdio>
#include "ThawCart.h"
int main(){FThawCart C;C.Ice[2].Here=false;for(int F=0;F<240;++F){C.Tick(1/30.,F<60?0:F<150?1.1:F<200?-.6:0,F>150);if(F%12)continue;
printf("S engine %.12f wheel %.12f pitch %.12f heave %.12f lean %.12f wound %.12f up %.12f drum %.12f brake %.12f",C.Engine,C.Wheel,C.Pitch,C.Heave,C.Lean,C.Wound/C.Store,C.Props,C.Move(5).A,C.Lever);
for(int I=0;I<3;++I)printf(" a%d %.12f b%d %.12f",I,C.Hang[I].A,I,C.Hang[I].B);for(int I=0;I<4;++I)printf(" y%d %.12f h%d %d",I,C.Ice[I].Y,I,int(C.Ice[I].Here));puts("");
for(int I=0;I<C.Bones;++I){auto&B=C.Bone(I);auto M=C.Move(I);printf("B %s %s %.12f %.12f %.12f",B.Name,B.Parent?B.Parent:"-",B.X,B.Y,B.Z);for(double V:M.At)printf(" %.12f",V);printf(" %.12f %.12f",M.A,M.B);for(double V:M.Shift)printf(" %.12f",V);printf(" %.12f\n",M.Size);}}}
'''
with tempfile.TemporaryDirectory() as d:
    open(d + '/c.cpp', 'w').write(CPP); subprocess.run(['g++', '-std=c++20', '-I' + os.path.join(HERE, '..', '..', 'Source', 'Torrid'), '-o', d + '/c', d + '/c.cpp'], check=True); lines = subprocess.run([d + '/c'], capture_output=True, text=True, check=True).stdout.splitlines()


def shift(v):
    m = np.eye(4); m[:3, 3] = v; return m


worst = 0; n = 0; want = done = None
for l in lines:
    w = l.split()
    if w[0] == 'S':
        s = dict(zip(w[1::2], map(float, w[2::2]))); want = {k: np.array(v) for k, v in rig.deltas(s).items()}; done = {}; continue
    name, up = w[1], w[2]; f = list(map(float, w[3:])); head, at, a, b, sh, size = np.array(f[:3]), np.array(f[3:6]), f[6], f[7], f[8:11], f[11]
    p, h, _ = model.BONES[name]; assert (p or '-') == up and np.abs(np.array(h) - head).max() < 1e-6, (name, h, head)
    X = np.eye(4); X[1:3, 1:3] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]; Y = np.eye(4); Y[0, 0] = Y[2, 2] = np.cos(b); Y[0, 2] = np.sin(b); Y[2, 0] = -np.sin(b)
    m = shift(sh) @ shift(at) @ X @ Y @ np.diag([size, size, size, 1]) @ shift(-at); done[name] = m = done[up] @ m if p else m
    if name == 'root':                                             # the wheels lift and tip it on the setts; the rig stands still
        want = {k: m @ v for k, v in want.items()}
    off = max(np.abs((m - want[name]) @ np.append(head + e, 1)).max() for e in np.vstack([np.zeros(3), np.eye(3) * .3])); n += 1; worst = max(worst, off)
    assert off < 2e-5, (name, off)
print('%d bone poses agree within %.4f mm' % (n, worst * 1000))
