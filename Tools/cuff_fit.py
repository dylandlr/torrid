"""Refit the corduroy first-person sleeve (OakumClock and OakumLeather) to the Thenar hand, in centimetres.

    TORRID_CUFFS=<path to the edition's SK_Rigger_Cuffs.fbx> python3 Tools/cuff_fit.py

The old sleeve closed over the wrist of the earlier hand and gave up to three quarters of its mouth to the hand bone.
The Thenar forearm does not bend there, so it cut through the cloth. This keeps the cloth and its UVs, eases whatever
lies inside or against the skin back outside it, and binds the sleeve to the forearm alone.
Writes SK_CuffsThenar.fbx, Cuffs.blend and Cuffs.json to Art/Cuffs/Thenar.
"""
from pathlib import Path
import bpy,numpy as np,hashlib,json,os
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1]
source=Path(os.environ['TORRID_CUFFS'])
SOURCE='dc81a68d62f0a0f95fb1ccdead9d4a4761185a1913076798dfb03db03e8675c6'
assert hashlib.sha256(source.read_bytes()).hexdigest()==SOURCE,'Not the sleeve this was fitted for'
out=R/'Art/Cuffs/Thenar'
CLEAR=.15       # smallest gap between cloth and skin at rest
bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Rill/Thenar/Hands.blend'),load_ui=False,use_scripts=False)
S=bpy.context.scene
rig=bpy.data.objects['Armature'];rig.data.pose_position='REST';S.frame_set(1)
before=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=str(source))
extra=set(bpy.data.objects)-before
obj=next(o for o in extra if o.type=='MESH');bind=next(o for o in extra if o.type=='ARMATURE')
assert np.allclose(np.array(obj.matrix_local),np.eye(4),atol=1e-4)   # its points are in centimetres
for b in rig.data.bones:
    if b.name in bind.data.bones:assert (b.head_local-bind.data.bones[b.name].head_local).length<.001,b.name
obj.parent=None;obj.matrix_world=Matrix.Identity(4);obj.modifiers.clear()
bpy.data.objects.remove(bind)
me=obj.data
names=[m.name for m in me.materials]
assert names==['OC_Citizen','OC_Edge','OC_Soot'],names
rest=np.array([v.co[:] for v in me.vertices]);xyz=rest.copy()
tris=[p.vertices[:] for p in me.polygons];assert all(len(t)==3 for t in tris)
skin=bpy.data.objects['SK_Thenar'].data;skin.calc_loop_triangles()
sv=np.array([v.co[:] for v in skin.vertices]);st=[t.vertices[:] for t in skin.loop_triangles]
body=BVHTree.FromPolygons(sv.tolist(),st,all_triangles=True)
end=sv[:,1].min()
def gaps(points):
    """Signed distance outside the skin, for points beside it. The forearm is open at its end, so those past it count as clear."""
    g=np.full(len(points),9.)
    for i,p in enumerate(points):
        if p[1]<end-.3:continue
        q,n,_,d=body.find_nearest(Vector(p))
        if d<2.5:g[i]=d if (Vector(p)-q).dot(n)>0 else -d
    return g
def cuts():return len(BVHTree.FromPolygons(xyz.tolist(),tris,all_triangles=True).overlap(body))
first=cuts();low=gaps(xyz).min()
side=np.where(xyz[:,0]>0,18.,-18.)
edges=np.array([e.vertices[:] for e in me.edges])
want=CLEAR
for turn in range(60):
    g=gaps(xyz);near=g<want
    if not near.any() and not cuts():break
    if not near.any():want+=.02;continue
    # Out along the arm's radius, never along it, and shared a little with the neighbours so no single point stands proud.
    push=np.where(near,want-g+.01,0.)
    for _ in range(3):
        share=np.zeros(len(push));count=np.zeros(len(push))
        for a,b in ((0,1),(1,0)):np.add.at(share,edges[:,a],push[edges[:,b]]);np.add.at(count,edges[:,a],1)
        push=np.maximum(push,.6*share/np.maximum(count,1))
    radial=np.stack([xyz[:,0]-side,np.zeros(len(xyz)),xyz[:,2]+40],1);radial/=np.linalg.norm(radial,axis=1,keepdims=True)
    xyz+=radial*push[:,None]
else:raise RuntimeError('The sleeve would not clear the skin')
moved=np.linalg.norm(xyz-rest,axis=1)
slot=np.zeros(len(xyz),int)
for p in me.polygons:
    for i in p.vertices:slot[i]=max(slot[i],p.material_index)
me.vertices.foreach_set('co',xyz.astype('f4').ravel());me.update()
# The forearm alone carries it.
groups={g.name:g for g in obj.vertex_groups};shifted=0
for v in me.vertices:
    w={obj.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>0}
    for t in ('.L','.R'):
        if 'hand'+t in w:
            groups['twist_02'+t].add([v.index],w.get('twist_02'+t,0)+w['hand'+t],'REPLACE');groups['hand'+t].remove([v.index]);shifted+=1
for v in me.vertices:
    w={obj.vertex_groups[g.group].name:g.weight for g in v.groups if g.weight>0}
    assert abs(sum(w.values())-1)<1e-3 and all(n[:-2] in ('lowerarm','twist_01','twist_02') for n in w),w
obj.name=me.name='SK_CuffsThenar'
obj.parent=rig;obj.modifiers.new('Native pose','ARMATURE').object=rig
bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=rig
rig.select_set(True);obj.select_set(True)
out.mkdir(parents=True,exist_ok=True)
f=out/'SK_CuffsThenar.fbx'
bpy.ops.export_scene.fbx(filepath=str(f),check_existing=False,use_selection=True,global_scale=1.,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,
    use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,
    mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,embed_textures=False,path_mode='STRIP',bake_anim=False)
report=dict(source=SOURCE,fbx=hashlib.sha256(f.read_bytes()).hexdigest(),vertices=len(xyz),triangles=len(tris),slots=names,
    cuts_before=first,cuts_after=cuts(),gap_before=round(float(low),3),gap_after=round(float(gaps(xyz).min()),3),
    moved={n:[int((moved[slot==i]>1e-6).sum()),round(float(moved[slot==i].max()),3)] for i,n in enumerate(names)},reweighted=shifted)
assert report['cuts_after']==0
(out/'Cuffs.json').write_text(json.dumps(report,indent=2))
rig.data.pose_position='POSE';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Cuffs.blend'),compress=True)
print('CUFFS',report)
