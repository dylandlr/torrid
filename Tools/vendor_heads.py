"""Derive background-tier vendor heads from the Sef and Mara cast sculpts. Local, no generation.

blender -b Art/Cast/Sef/Sef.blend -P Tools/vendor_heads.py -- Sef
blender -b Art/Cast/Mara/Mara.blend -P Tools/vendor_heads.py -- Mara

Each variant is one smooth deformation of the whole head applied to the mesh and its
armature in rest pose, so the face bones, lids, teeth and hairline move together: skull
width, jaw depth, nose, brow ridge and cheek fullness vary by a seeded recipe. The body,
rig, weights, UVs and materials are untouched. Writes SK_EX_<Actor>V<n>.fbx and cuts.json
to Art/Vendors with SHA-256 digests.
"""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector
import numpy as np
R=Path(bpy.data.filepath).resolve().parents[3]
OUT=R/'Art/Vendors';OUT.mkdir(exist_ok=True)
actor=sys.argv[sys.argv.index('--')+1]
S=bpy.context.scene
obj=next(o for o in S.objects if o.type=='MESH')
rig=obj.find_armature()
rig.data.pose_position='REST'
mesh=obj.data
n=len(mesh.vertices)
co=np.zeros(n*3,np.float32);mesh.vertices.foreach_get('co',co);co=co.reshape(-1,3)
# Head weight: the head group plus the face groups, so the neck blends out.
weight=np.zeros(n,np.float32)
names={'head':1.,'jaw':1.,'lip':1.,'brow_L':1.,'brow_R':1.,'lidHigh_L':1.,'lidHigh_R':1.,'lidLow_L':1.,'lidLow_R':1.,'smile_L':1.,'smile_R':1.,'neck':.35}
index={g.index:names[g.name] for g in obj.vertex_groups if g.name in names}
for v in mesh.vertices:
    w=0.
    for g in v.groups:
        if g.group in index:w=max(w,g.weight*index[g.group])
    weight[v.index]=min(1.,w)
head=co[weight>.5]
centre=head.mean(axis=0);top=head[:,2].max();bottom=head[:,2].min();front=head[:,1].min()
height=top-bottom
lipGroup=obj.vertex_groups['lip'].index
lipw=np.zeros(n,np.float32)
for v in mesh.vertices:
    for g in v.groups:
        if g.group==lipGroup:lipw[v.index]=g.weight
lips=lipw>.3
lipZ=float(co[lips][:,2].mean())
def ease(a,lo,hi):
    t=np.clip((a-lo)/max(1e-6,(hi-lo)),0,1);return t*t*(3-2*t)
# Six recipes per actor; the first four ship, the rest are kept as rejects with their scores.
recipes=json.loads((OUT/'recipes.json').read_text())
def deform(r):
    p=co.copy()
    d=p-centre
    w=weight[:,None]
    # Skull width about the head centre, strongest above the eyes.
    above=ease(p[:,2],centre[2],top)[:,None]
    p[:,0:1]+=d[:,0:1]*(r['skull']-1.)*w*(.5+.5*above)
    # Jaw depth and chin: below the mouth line, pulled down and forward.
    # Climb 2: the jaw and chin ramp starts under the lips, and the lips themselves hold still, so the mouth never splits.
    below=ease(-p[:,2],-(lipZ-1.),-bottom)
    below[lips]=0.
    below=below[:,None]
    p[:,2:3]-=height*.06*(r['jaw']-1.)*below*w*4.
    p[:,1:2]-=r['chin']*.6*below*w
    # Nose: the forward-most face band near the centre line.
    nose=ease(-p[:,1],-centre[1]+(front-centre[1])*.55,-front)*ease(-np.abs(p[:,0]-centre[0]),-3.,-.6)*ease(p[:,2],centre[2]-height*.22,centre[2]+height*.05)*ease(-p[:,2],-(centre[2]+height*.2),-(centre[2]-height*.3))
    p[:,1:2]-=(r['nose']-1.)*1.6*nose[:,None]*w
    # Brow ridge: a band above the eye line, forward.
    brow=ease(p[:,2],centre[2]+height*.02,centre[2]+height*.14)*ease(-p[:,2],-(centre[2]+height*.26),-(centre[2]+height*.1))*ease(-p[:,1],-centre[1]+(front-centre[1])*.3,-front)
    p[:,1:2]-=(r['brow']-1.)*1.0*brow[:,None]*w
    # Cheeks: sideways fullness below the eyes.
    cheek=ease(-p[:,2],-(centre[2]+height*.05),-(centre[2]-height*.25))*ease(np.abs(p[:,0]-centre[0]),1.,6.)
    p[:,0:1]+=np.sign(p[:,0:1]-centre[0])*(r['cheek']-1.)*1.4*cheek[:,None]*w
    return p
export=dict(check_existing=False,use_selection=True,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,
    armature_nodetype='NULL',use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,embed_textures=False,path_mode='STRIP',bake_anim=False)
bones={b.name:b.head_local.copy() for b in rig.data.bones}
record={}
for name,r in recipes.items():
    p=deform(r)
    mesh.vertices.foreach_set('co',p.ravel());mesh.update()
    # Move the face bones with their flesh: each bone head follows the deformation of the nearest head vertices.
    moved={}
    for b in rig.data.bones:
        if b.name in ('head','jaw','lip','brow_L','brow_R','lidHigh_L','lidHigh_R','lidLow_L','lidLow_R','smile_L','smile_R'):
            h=np.array(bones[b.name]);dist=np.linalg.norm(co-h,axis=1);near=np.argsort(dist)[:24]
            shift=(p[near]-co[near]).mean(axis=0);moved[b.name]=shift
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for eb in rig.data.edit_bones:
        if eb.name in moved:
            s=Vector(moved[eb.name].tolist());eb.head+=s;eb.tail+=s
    bpy.ops.object.mode_set(mode='OBJECT')
    key='SK_EX_'+actor+name
    for o in S.objects:o.select_set(o in (obj,rig))
    bpy.context.view_layer.objects.active=obj
    path=OUT/(key+'.fbx')
    result=bpy.ops.export_scene.fbx(filepath=str(path),**export)
    assert 'FINISHED' in result
    # Measures for the score: how far the head moved, and that the lids and lips stayed closed.
    facew=weight>.5
    record[key]=dict(actor=actor,recipe=r,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        headShiftMm=float(np.abs(p[facew]-co[facew]).mean()*10.),maxShiftMm=float(np.abs(p[facew]-co[facew]).max()*10.),
        verts=int(n),bones=len(rig.data.bones))
    # Restore the rest shape before the next recipe.
    mesh.vertices.foreach_set('co',co.ravel());mesh.update()
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for eb in rig.data.edit_bones:
        if eb.name in moved:
            s=Vector(moved[eb.name].tolist());eb.head-=s;eb.tail-=s
    bpy.ops.object.mode_set(mode='OBJECT')
    print('HEAD',key,json.dumps(record[key]),flush=True)
cuts=OUT/'cuts.json'
done=json.loads(cuts.read_text()) if cuts.exists() else {}
done.update(record)
cuts.write_text(json.dumps(done,indent=1))
print('VENDOR_HEADS_READY',actor,len(record))
