"""Bistre: Brine's Ochre head re-expressed through the hair pipeline, with a clean bind.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/bistre.py -- [Brine]

Input is Art/Player/Bistre/<Ed>/Hair.blend from Tools/pipeline/hair.py (strands re-combed from the
Brine config, mass shell tucked under the strands by measured coverage). This stage:
- applies object transforms on the head and its armature so the FBX carries an identity bind
  (the "incomplete bind pose" warning on the heads came from unapplied transforms);
- closes the medial canthus: the lid Fold shell stood ~0.19 cm proud of the skin at each inner corner and the gap
  behind it rendered as the inner-corner shadow wedge, so Fold vertices within CANTHUS cm of the inner corner are laid
  onto the Head surface (smooth falloff, every shape key moved by the same delta);
- renames the head SK_Rigger_Bistre and exports it with the Ochre settings;
- writes Sculpt.json (sha, shapes, slots) and saves Sculpt.blend for the importer.
Ochre stays as the fallback edition. The Iris material change (pupil response) is on the Unreal side.
"""
from pathlib import Path
import sys,bpy,hashlib,json
import numpy as np
R=Path(__file__).resolve().parents[1]
ed=(sys.argv[sys.argv.index('--')+1:] or ['Brine'])[0]
d=R/'Art/Player/Bistre'/ed
prior=json.loads((R/'Art/Player/Ochre'/ed/'Sculpt.json').read_text())
hair=json.loads((d/'Hair.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(d/'Hair.blend'),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
face=bpy.data.objects['SK_Rigger_Ochre'];rig=face.parent;mesh=face.data
# Bind pose: identity transforms on both objects; the armature keeps its rest.
bpy.ops.object.select_all(action='DESELECT')
for o in (rig,face):o.hide_set(False);o.hide_render=False;o.select_set(True)
bpy.context.view_layer.objects.active=rig
before=dict(rig=[list(r) for r in rig.matrix_world],face=[list(r) for r in face.matrix_world])
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
assert all(abs(v-(1. if i==j else 0.))<1e-6 for i,row in enumerate(face.matrix_world) for j,v in enumerate(row))
CANTHUS=dict(radius=.5,lift=.012,eye_z=.4)
def canthus(mesh):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    keys=mesh.shape_keys.key_blocks
    co=np.zeros(len(mesh.vertices)*3,'f');keys[0].data.foreach_get('co',co);co=co.reshape(-1,3)
    slot=np.zeros(len(mesh.polygons),'i');mesh.polygons.foreach_get('material_index',slot)
    head=mesh.materials.find('Head');fold=mesh.materials.find('Fold');iris=mesh.materials.find('Iris')
    tris=[tuple(p.vertices) for p in mesh.polygons if p.material_index==head]
    tree=BVHTree.FromPolygons([tuple(v) for v in co],tris,all_triangles=False)
    fv=np.array(sorted({v for p in mesh.polygons if p.material_index==fold for v in p.vertices}))
    eye_z=float(co[sorted({v for p in mesh.polygons if p.material_index==iris for v in p.vertices})][:,2].mean())
    new=co.copy();moved=0;gap=[]
    for side in (1,-1):
        band=fv[(np.sign(co[fv,0])==side)&(np.abs(co[fv,2]-eye_z)<CANTHUS['eye_z'])]
        corner=co[band[np.argmin(np.abs(co[band,0]))]]
        near=fv[(np.sign(co[fv,0])==side)&(np.hypot(co[fv,0]-corner[0],co[fv,2]-corner[2])<CANTHUS['radius'])]
        for v in near:
            hit=tree.find_nearest(Vector(co[v]))
            if hit[0] is None:continue
            target=np.array(hit[0])+np.array(hit[1])*CANTHUS['lift']
            if co[v,1]>=target[1]:continue                       # already behind the skin surface: leave it
            t=1.-np.hypot(co[v,0]-corner[0],co[v,2]-corner[2])/CANTHUS['radius'];w=t*t*(3-2*t)
            gap.append(float(target[1]-co[v,1]))
            new[v]=co[v]+(target-co[v])*w;moved+=1
    delta=new-co;changed=np.any(delta!=0,axis=1)
    for key in keys:
        xyz=np.zeros(len(mesh.vertices)*3,'f');key.data.foreach_get('co',xyz);xyz=xyz.reshape(-1,3)
        xyz[changed]+=delta[changed];key.data.foreach_set('co',xyz.ravel())
    mesh.vertices.foreach_set('co',new.ravel());mesh.update()
    return dict(moved=moved,max_gap_cm=round(max(gap,default=0.),4))
closed=canthus(mesh)
print('BISTRE canthus',closed,flush=True)
face.name=mesh.name='SK_Rigger_Bistre'
mesh.color_attributes.active_color=mesh.color_attributes['Base']
keys=mesh.shape_keys.key_blocks
assert list(keys.keys())[1:]==prior['shapes']
assert set(m.name for m in mesh.materials)==set(prior['slots'])
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(d/'Sculpt.blend'),compress=True)
bpy.ops.export_scene.fbx(filepath=str(d/'SK_Rigger_Bistre.fbx'),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
    add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
    prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
report=dict(ochre=prior.get('ochre'),hair=hair,canthus=closed,bind_before=before,sha256=hashlib.sha256((d/'SK_Rigger_Bistre.fbx').read_bytes()).hexdigest(),
            vertices=len(mesh.vertices),triangles=len(mesh.polygons),shapes=list(keys.keys())[1:],slots=[m.name for m in mesh.materials])
(d/'Sculpt.json').write_text(json.dumps(report,indent=2,default=str))
print('BISTRE_OK',ed,report['vertices'],report['triangles'],flush=True)
