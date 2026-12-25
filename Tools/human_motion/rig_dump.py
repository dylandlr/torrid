"""Read Oakum's rest pose and present clips out of his Blender file, so that on_body.py can work without it.
    python rig_dump.py Oakum_current.blend RIG.npz"""
import bpy,sys
import numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
A=bpy.data.objects['Armature']
for o in list(bpy.data.objects):
    if o.type=='MESH' and 'Deck boots' not in o.name:bpy.data.objects.remove(o)
B=next(o for o in bpy.data.objects if 'Deck boots' in o.name)
v=np.empty(len(B.data.vertices)*3);B.data.vertices.foreach_get('co',v)
tw=np.zeros((len(B.data.vertices),2))                    # how much each point follows the foot and the toe bone
gi={g.index:g.name for g in B.vertex_groups}
for q in B.data.vertices:
    for g in q.groups:
        for k,b in enumerate(('foot_','toe_')):
            if gi[g.group].startswith(b):tw[q.index,k]+=g.weight
names=[b.name for b in A.data.bones];out=dict(boottoe=tw[::8],names=names,parents=[b.parent.name if b.parent else '' for b in A.data.bones],rest=np.array([b.matrix_local for b in A.data.bones]),boots=v.reshape(-1,3)[::8],bootw=np.array(B.matrix_world))
if not A.animation_data:A.animation_data_create()
for a in bpy.data.actions:
    if not a.name.startswith('A_Rigger') :continue
    A.animation_data.action=a
    if hasattr(A.animation_data,'action_slot') and a.slots:A.animation_data.action_slot=a.slots[0]
    f0,f1=map(int,a.frame_range);F=[]
    if a.name.endswith(('Stand','Reach','Examine')):f1=f0+20
    for f in range(f0,f1+1):
        bpy.context.scene.frame_set(f);F.append([np.array(A.pose.bones[n].matrix) for n in names])
    out[a.name]=np.array(F);print(a.name,out[a.name].shape)
np.savez(sys.argv[2],**out)
