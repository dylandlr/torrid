"""Bring a player edition's hands to a game budget and export LOD1/LOD2 for every mesh.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/player_budget.py
Reads TORRID_PLAYER. Runs after player_retile.py and before import.

The articulated hands (SK_Rigger_Gloves in body space, SK_Rigger_Hands in camera space)
carry 293K triangles each from the hand reference sculpt. LOD0 is collapsed to the
budget in Cut.json (`hand_tris`, default 80000) with UVs, colours and weights following the
collapse, and the deviation from the sculpt is measured. Every skinned mesh then gets
Previews-style LOD1 and LOD2 copies (player_lod.py ratios, LOD2 at .45 of LOD1) exported as
<name>_LOD1.fbx / <name>_LOD2.fbx on the same skeleton for Unreal's LOD importer.
Body.json / Hands.json shas are updated for the reduced LOD0 and Budget.json records
triangle counts and deviation.
"""
from pathlib import Path
import bpy,bmesh,json,hashlib,os,re,sys
import numpy as np
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
from player_lod import RATIO
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
D=R/'Art/Player'/edition
assert not any((D/name).exists() for name in ('Pending.json','Verified.json')),'Existing exports are locked'
spec=json.loads((D/'Cut.json').read_text(encoding='utf-8-sig'))
BUDGET=int(spec.get('hand_tris',80000))
LOD2=.45
bpy.context.preferences.filepaths.save_version=0
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def export(rig,obj,path,camera):
    S=bpy.context.scene
    bpy.ops.object.select_all(action='DESELECT')
    for o in S.objects:o.hide_set(False)
    rig.select_set(True);obj.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.fbx(filepath=str(path),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,
        use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,mesh_smooth_type='FACE',
        use_triangles=True,use_tspace=True,prioritize_active_color=True,colors_type='SRGB',embed_textures=False,
        path_mode='STRIP',bake_anim=False)
    return digest(path)
def triangles(obj):return sum(len(p.vertices)-2 for p in obj.data.polygons)
def collapse(obj,ratio):
    bpy.ops.object.select_all(action='DESELECT')
    obj.hide_set(False);obj.select_set(True);bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new('Budget','DECIMATE')
    mod.decimate_type='COLLAPSE';mod.ratio=ratio;mod.use_collapse_triangulate=True
    bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
    obj.data.update()
def deviation(reduced,original):
    """Largest and typical distance from the collapsed surface back to the sculpt, in cm."""
    tree=BVHTree.FromObject(original,bpy.context.evaluated_depsgraph_get())
    d=[]
    for v in reduced.data.vertices:
        hit=tree.find_nearest(v.co)
        if hit[0] is not None:d.append(hit[3])
    d=np.array(d)
    return dict(max_cm=round(float(d.max()),4),p99_cm=round(float(np.percentile(d,99)),4),mean_cm=round(float(d.mean()),5))
def lods(rig,obj,key,camera,entry):
    ratio=RATIO.get(key,.34)
    for level,r in ((1,ratio),(2,ratio*LOD2)):
        copy=obj.copy();copy.data=obj.data.copy();copy.name=obj.name+'_LOD%d'%level
        bpy.context.scene.collection.objects.link(copy)
        collapse(copy,r)
        copy.name=obj.name  # Unreal matches LOD sections by mesh name inside the file
        entry['lod%d'%level]=dict(triangles=triangles(copy),sha=export(rig,copy,D/(obj.name+'_LOD%d.fbx'%level),camera))
        copy.name=obj.name+'_LOD%d'%level
        bpy.data.objects.remove(copy)
report={'hand_budget_tris':BUDGET,'meshes':{}}
for blend,manifest,camera in (('Rigger.blend','Body.json',False),('RiggerHands.blend','Hands.json',True)):
    bpy.ops.wm.open_mainfile(filepath=str(D/blend),load_ui=False)
    S=bpy.context.scene;rig=bpy.data.objects['Armature']
    rig.data.pose_position='REST';bpy.context.view_layer.update()
    data=json.loads((D/manifest).read_text())
    assets=data['assets'] if not camera else data
    parts=[o for o in S.objects if o.type=='MESH' and o.name in assets]
    for obj in parts:
        key=obj.name.removeprefix('SK_Rigger_')
        entry={'lod0':triangles(obj)}
        if key in ('Gloves','Hands') and entry['lod0']>BUDGET:
            keep=obj.copy();keep.data=obj.data.copy();keep.name=obj.name+'_Sculpt';S.collection.objects.link(keep)
            collapse(obj,BUDGET/entry['lod0'])
            entry['lod0_reduced']=triangles(obj);entry['deviation_from_sculpt']=deviation(obj,keep)
            bpy.data.objects.remove(keep)
            sha=export(rig,obj,D/(obj.name+'.fbx'),camera)
            assets[obj.name].update(sha=sha,vertices=len(obj.data.vertices))
            entry['sha']=sha
        lods(rig,obj,key,camera,entry)
        report['meshes'][obj.name]=entry
        print('BUDGET',obj.name,json.dumps(entry),flush=True)
    rig.data.pose_position='POSE'
    for o in S.objects:
        if o.type=='MESH' and o.name.removeprefix('SK_Rigger_') in ('Base','Face'):o.hide_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str(D/blend),compress=True)
    (D/manifest).write_text(json.dumps(data,indent=2))
(D/'Budget.json').write_text(json.dumps(report,indent=2))
print('BUDGET_OK',len(report['meshes']))
