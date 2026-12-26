"""Oakum's present walk as joint positions, from the project's own animation code.

Runs motion_gait.Walk, RiggerBoot (read out of player_body.py) and player_motion.perform unchanged.
Needs Blender's mathutils. The boot's sole is an outline from the contact points in PlayerGround.inl,
because the scanned boot is not in git; it only affects the sole's height by millimetres."""
import ast,math,sys
from collections import defaultdict
from math import pi,sin,cos,radians,sqrt
from pathlib import Path
import bpy                                        # makes mathutils importable
from mathutils import Vector as V,Quaternion as Q
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools'))
from motion_gait import Walk,Boot,spline,turn,X,Y,Z
from player_motion import perform
from capture import JOINTS

sides=((-1,'_L'),(1,'_R'))
BONES={'root':(None,(0,0,0)),'pelvis':('root',(0,0,91)),'spine':('pelvis',(0,0,103)),'chest':('spine',(0,-1,122)),
       'neck':('chest',(0,0,148)),'head':('neck',(0,-1,157))}
ENDS={'crown':('head',(0,-2,180)),'nose':('head',(0,-11,157)),'sternum':('chest',(0,-11,122))}
for i,s in sides:
    BONES.update({'clavicle'+s:('chest',(i*6,0,143)),'upper'+s:('clavicle'+s,(i*19,1,141)),'lower'+s:('upper'+s,(i*24,1,115)),
        'hand'+s:('lower'+s,(i*28,-1,90)),'thigh'+s:('pelvis',(i*10,0,91)),'shin'+s:('thigh'+s,(i*11,-2,49)),
        'foot'+s:('shin'+s,(i*11,0,10)),'toe'+s:('foot'+s,(i*11,-12,3))})
    ENDS['fingers'+s]=('hand'+s,(i*28,-2,81))
    ENDS['tip'+s]=('toe'+s,(i*11,-21,3))
head={k:V(v[1]) for k,v in BONES.items()}
# The rig's _L is on the character's right (-X while facing -Y). Name joints by the real side.
real={'_L':'_R','_R':'_L'}
def names():
    m={'pelvis':'pelvis','waist':'spine','thorax':'chest','neck':'neck','head':'crown','face':'nose','chest':'sternum'}
    for _,s in sides:
        r=real[s]
        m.update({'hip'+r:'thigh'+s,'knee'+r:'shin'+s,'ankle'+r:'foot'+s,'ball'+r:'toe'+s,'tip'+r:'tip'+s,
                  'shoulder'+r:'upper'+s,'elbow'+r:'lower'+s,'wrist'+r:'hand'+s,'hand'+r:'fingers'+s})
    return [m[j] for j in JOINTS]

def sole():
    y=np.array([-7.,-3.5,-.2,4,8.,11,14.,16,18.,21.]);z=np.interp(y,[-7,-.2,8,14,18,21],[.26,.15,0,0,.44,1.46])
    pts=np.array([(x,-f,h) for f,h in zip(y,z) for x in (-4.,-2,0,2,4.)])
    w=np.interp(np.repeat(y,5),[8,17],[0,1])
    return np.vstack([pts*[1,1,1]+[-11,0,0],pts+[11,0,0]]),np.tile(w,2)
Vboots,flex=sole()
bw={'toe_L':flex,'toe_R':flex}
src=(ROOT/'Tools/player_body.py').read_text(encoding='utf-8-sig')
node=next(n for n in ast.parse(src).body if isinstance(n,ast.ClassDef) and n.name=='RiggerBoot')
exec(compile(ast.Module([node],[]),'player_body.py','exec'),globals())

def joints(rot,move):
    pos,g={},{}
    for k,(p,h) in BONES.items():
        if p is None:pos[k],g[k]=V(h),Q();continue
        pos[k]=pos[p]+g[p]@(V(h)-head[p])+move.get(k,V((0,0,0)))
        g[k]=g[p]@rot.get(k,Q())
    for k,(p,h) in ENDS.items():pos[k]=pos[p]+g[p]@(V(h)-head[p])
    return pos

def clip(key='Walk',stride=144.,frames=56,cycles=6,fps=60.,speed=None):
    """speed in cm/s plays the clip as the game does: the phase follows the distance walked."""
    rest=defaultdict(Q)                          # every rest axis is the armature's own
    fast=key=='Sprint'
    walk=Walk(head,rest,1,Vboots,stride,'hurry' if fast else 'walk')
    walk.boots=[RiggerBoot(i,s) for i,s in sides]
    speed=speed or stride*fps/frames
    total=int(cycles*stride/speed*fps)
    order,out=names(),[]
    for f in range(total):
        travel=speed*f/fps;t=travel/stride%1
        rot,mv={},{}
        orient=lambda k,q:rot.__setitem__(k,q)
        def move(k,v):
            v=v.copy()
            if fast:v.z-=3.4+2.4*cos(4*pi*t-1.61)
            mv[k]=v
        walk.pose(t,lambda k,q:rot.__setitem__(k,q),move)
        for j,(i,s) in enumerate(sides):orient('toe'+s,walk.boots[j].toe)
        perform(key,t,orient)
        p=joints(rot,mv)
        out.append([(p[n].x,p[n].z,-p[n].y+travel) for n in order])
    P=np.array(out)/100.
    return P

if __name__=='__main__':
    import measure
    for stride in (144,):
        for sp in (None,223):
            st=measure.strides(clip(stride=stride,speed=sp))
            q=st[len(st)//2] if st else None
            print(stride,sp,len(st),q and {**{k:round(v,3) for k,v in q['scalars'].items()},'mps':round(q['mps'],2)},q and {k:round(float(np.ptp(v)),2) for k,v in q['curves'].items()})
