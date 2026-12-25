"""Write the clip from on_body.py as an action on Oakum's own armature, in a small file without his meshes, and read it back.
    python write_action.py Oakum_current.blend CLIP.npz OUT.blend [action name]
For a walk it also writes OUT's Stride.txt: the length of the walk's stride and of the sprint's, in cm, as the game's loader wants them."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
src,clip,out=sys.argv[1:4];title=sys.argv[4] if len(sys.argv)>4 else 'A_Rigger_Walk_Human';z=np.load(clip);M=z['walk'];names=list(z['names'])
bpy.ops.wm.open_mainfile(filepath=src);A=bpy.data.objects['Armature']
for o in list(bpy.data.objects):
    if o is not A:bpy.data.objects.remove(o)
if A.animation_data:A.animation_data_clear()
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
A.animation_data_create();A.animation_data.action=bpy.data.actions.new(title);bones=A.data.bones
rest={b.name:np.array(b.matrix_local) for b in bones};was={}
for t,m in enumerate(M):
    for n,b in enumerate(names):
        q=bones[b].parent;L=np.linalg.inv(rest[b])@m[n] if q is None else np.linalg.inv(np.linalg.inv(rest[q.name])@rest[b])@np.linalg.inv(m[names.index(q.name)])@m[n]
        p=A.pose.bones[b];x,r,_=Matrix(L).decompose()
        if b in was and was[b].dot(r)<0:r.negate()
        was[b]=r.copy();p.rotation_mode='QUATERNION';p.rotation_quaternion=r;p.keyframe_insert('rotation_quaternion',frame=t+1)
        if b=='pelvis':p.location=x;p.keyframe_insert('location',frame=t+1)
sc=bpy.context.scene;sc.frame_start,sc.frame_end=1,len(M);A.animation_data.action.use_fake_user=True
bpy.data.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(Path(out).resolve()));A=bpy.data.objects['Armature'];worst=0
for t in range(len(M)):
    bpy.context.scene.frame_set(t+1);worst=max(worst,max(np.abs(np.array(A.pose.bones[b].matrix)-M[t,n]).max() for n,b in enumerate(names)))
if float(z['stride']):Path(out).with_name(Path(out).stem+'Stride.txt').write_text('%.1f\n308\n'%float(z['stride']))
print('read back, largest difference',round(float(worst),4),'frames',len(M),'stride',float(z['stride']).__round__(1));assert worst<.02
