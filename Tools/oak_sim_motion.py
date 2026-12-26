"""Head motion for the offline lock simulation: head-bone transforms relative to rest, per frame, from the Oakum rig.
Blender 5.3 -b Art/Player/Oakum/Rigger.blend --factory-startup --disable-autoexec -P Tools/oak_sim_motion.py
Writes Saved/WardenSim/HeadMotion.npz: walk, sprint (from A_Rigger_Walk/Sprint, looped twice) and turn (Stand with a
70 deg yaw sweep about the head's up axis, 1.5 s period), each (frames,4,4) in cm, plus fps."""
import bpy,numpy as np,math
from pathlib import Path
from mathutils import Matrix
R=Path(bpy.data.filepath).resolve().parents[3]
rig=bpy.data.objects['Armature'];sc=bpy.context.scene;fps=sc.render.fps/sc.render.fps_base
scale=100. if rig.dimensions.z<10 else 1.          # metres -> cm when the rig is in metres
def head(f):
    sc.frame_set(f);m=rig.matrix_world@rig.pose.bones['head'].matrix
    m=m.copy();m.translation*=scale;return m
def take(name,loops=2):
    rig.animation_data.action=bpy.data.actions[name]
    if rig.animation_data.action_slot is None and rig.animation_data.action.slots:rig.animation_data.action_slot=rig.animation_data.action.slots[0]
    f0,f1=(int(round(x)) for x in bpy.data.actions[name].frame_range)
    rest=rig.matrix_world@rig.data.bones['head'].matrix_local;rest=rest.copy();rest.translation*=scale;inv=rest.inverted()
    out=[]
    for k in range(loops):
        for f in range(f0,f1+(1 if k==loops-1 else 0)):out.append(np.array(head(f)@inv))
    return np.array(out,'f')
walk=take('A_Rigger_Walk');sprint=take('A_Rigger_Sprint')
stand=take('A_Rigger_Stand',1)[:int(fps*3)]
up=np.array((rig.matrix_world@rig.data.bones['head'].matrix_local).to_3x3().col[1])
turn=[]
for i,m in enumerate(stand):
    a=math.radians(70.)*math.sin(2*math.pi*i/(1.5*fps))
    rot=np.array(Matrix.Rotation(a,4,tuple(up)))
    piv=m[:3,3].copy();t=m.copy();t[:3,:3]=rot[:3,:3]@m[:3,:3]
    turn.append(t)
np.savez(R/'Saved/WardenSim/HeadMotion.npz',walk=walk,sprint=sprint,turn=np.array(turn,'f'),fps=fps)
print('MOTION',len(walk),len(sprint),len(turn),fps,'scale',scale)
