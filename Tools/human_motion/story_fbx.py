"""Write a clip from story_walk.py or story_stand.py as FBX for Unreal, on the skeleton of a present clip, and read it back.
    python story_fbx.py PRESENT_CLIP.fbx CLIP.npz OUT.fbx"""
import hashlib,sys
import bpy
import numpy as np
from mathutils import Matrix
from story_rig import FPS,cm,load
src,clip,out=sys.argv[1:4];z=np.load(clip);M=z['walk'];names=[str(n) for n in z['names']]
def shape(A):
    """what Unreal will read: unit, the armature's own place, each bone's place and turn on its parent"""
    B=A.data.bones;return dict(unit=bpy.context.scene.unit_settings.scale_length,own=np.array(A.matrix_world),names=[b.name for b in B],bone=np.array([b.length for b in B]))
A=load(src);was=shape(A);assert was['names']==names,'another skeleton'
bpy.context.view_layer.objects.active=A;bpy.ops.object.mode_set(mode='EDIT')
for b in A.data.edit_bones:b.use_connect=False
bpy.ops.object.mode_set(mode='OBJECT');title=A.name;A.animation_data_clear()
for a in list(bpy.data.actions):bpy.data.actions.remove(a)
A.animation_data_create();A.animation_data.action=bpy.data.actions.new(clip.split('/')[-1][:-4]);wi=np.linalg.inv(np.array(A.matrix_world));bones=A.data.bones;rest={b.name:np.array(b.matrix_local) for b in bones};last={}
for t,m in enumerate(M):
    G={}
    for n,b in enumerate(names):g=m[n].copy();g[:3]/=100;g=wi@g;g[:3,:3]/=np.linalg.norm(g[:3,:3],axis=0);G[b]=g
    for b in names:
        q=bones[b].parent;L=np.linalg.inv(rest[b])@G[b] if q is None else np.linalg.inv(np.linalg.inv(rest[q.name])@rest[b])@np.linalg.inv(G[q.name])@G[b]
        x,r,_=Matrix(L).decompose();p=A.pose.bones[b];p.rotation_mode='QUATERNION'
        if b in last and last[b].dot(r)<0:r.negate()
        last[b]=r.copy();p.rotation_quaternion=r;p.location=x;p.keyframe_insert('rotation_quaternion',frame=t+1);p.keyframe_insert('location',frame=t+1)
sc=bpy.context.scene;sc.render.fps=FPS;sc.frame_start,sc.frame_end=1,len(M)
for o in bpy.data.objects:o.select_set(o==A)
bpy.ops.export_scene.fbx(filepath=out,use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,armature_nodetype='NULL',bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
A=load(out);now=shape(A);off=np.abs(was['own']-now['own']).max();assert now['names']==names and off<1e-5 and was['unit']==now['unit'],('the file is laid out otherwise',off,was['own'],now['own'],A.name)
assert A.name.split('.')[0]==title.split('.')[0],(A.name,title)
a,b=map(int,A.animation_data.action.frame_range);assert b-a==len(M)-1,(a,b,len(M));worst=0
for t in range(0,len(M),7):
    bpy.context.scene.frame_set(a+t);worst=max(worst,max(np.abs(cm(A.matrix_world@A.pose.bones[n].matrix)-M[t,k]).max() for k,n in enumerate(names)))
assert worst<.03,worst
print('WROTE',out.split('/')[-1],len(M),'frames, back within %.4f cm'%worst,'stride %.2f'%float(z['stride']),hashlib.sha256(open(out,'rb').read()).hexdigest())
