"""Give a built player edition true-scale tile coordinates and its own fitting slots.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/player_retile.py
Reads TORRID_PLAYER. Runs on Art/Player/<edition>/Rigger.blend after player_body.py and
before import. Atlas UVs, weights, bind and clips are untouched. A second UV set, Tile,
is laid out per garment in the rest pose and scaled so one repeat covers the authored tile:
16 cm for the Loom twill, 12 cm for the leather grain and the brass alloy. Brass fittings
that were vertex-painted inside the cloth slot move to their own Brass slot. On a masked
cut the goggle glass moves to a Lens slot. Changed meshes are exported again with the
original settings and Body.json is updated. Tile.json records what changed.
"""
from pathlib import Path
from math import radians
import bpy,bmesh,json,hashlib,os,re,sys
import numpy as np
R=Path(__file__).resolve().parents[1]
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
D=R/'Art/Player'/edition
assert not any((D/name).exists() for name in ('Pending.json','Verified.json')),'Existing exports are locked'
spec=json.loads((D/'Cut.json').read_text(encoding='utf-8-sig'))
body=json.loads((D/'Body.json').read_text())
TILE={'Twill':16.,'Ochre':16.,'VeyFace':16.,'Hide':12.,'Leather':12.,'Brass':12.}
GARMENTS=('Legs','Coat','Trim','Belt','Mantle','Hide','Base')

bpy.ops.wm.open_mainfile(filepath=str(D/'Rigger.blend'),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
S=bpy.context.scene
rig=bpy.data.objects['Armature'];A=rig.data
A.pose_position='REST'
bpy.context.view_layer.update()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def export(obj):
    bpy.ops.object.select_all(action='DESELECT')
    for o in S.objects:o.hide_set(False)
    rig.select_set(True);obj.select_set(True)
    bpy.context.view_layer.objects.active=rig
    p=D/(obj.name+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(p),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'},primary_bone_axis='Y',
        secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
    return digest(p)
def slot(mesh,name,rgb,metal=0.,rough=.4):
    m=bpy.data.materials.get(name)
    if m is None:
        m=bpy.data.materials.new(name);assert m.name==name
        m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*rgb,1.);bs.inputs['Metallic'].default_value=metal
        bs.inputs['Roughness'].default_value=rough
    if m.name not in [x.name for x in mesh.materials]:mesh.materials.append(m)
    return [x.name for x in mesh.materials].index(m.name)

def split_bands(obj):
    """The Gait twill atlas is eight dye rows selected by the Atlas v coordinate. Row 5 is
    the brass of studs and buckles, row 4 the leather of straps. Those faces get their own
    slots so metal and hide are no longer shaded as cloth."""
    mesh=obj.data
    names=[m.name for m in mesh.materials]
    if 'Twill' not in names:return {}
    twill=names.index('Twill')
    layer=mesh.uv_layers['Atlas']
    uv=np.empty(len(mesh.loops)*2,'f');layer.data.foreach_get('uv',uv);v=uv.reshape(-1,2)[:,1]
    idx=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('material_index',idx)
    starts=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('loop_start',starts)
    totals=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('loop_total',totals)
    centre=np.array([v[s:s+t].mean() for s,t in zip(starts,totals)])
    row=np.floor((1.-centre)*8.).astype('i')
    moved={}
    for band,name,rgb,metal,rough in ((5,'Brass',(.64,.322,.096),.9,.3),(4,'Leather',(.088,.033,.019),0.,.45)):
        pick=(idx==twill)&(row==band)
        if not pick.any():continue
        k=slot(mesh,name,rgb,metal,rough)
        idx[pick]=k;moved[name]=int(pick.sum())
    mesh.polygons.foreach_set('material_index',idx);mesh.update()
    return moved

def split_lens(obj):
    """Goggle glass discs at the centres measured on the hood, Cut.json lens_centres [[x,z],...] in cm."""
    mesh=obj.data
    n=len(mesh.polygons)
    centres=np.empty(n*3,'f');mesh.polygons.foreach_get('center',centres);centres=centres.reshape(n,3)
    normals=np.empty(n*3,'f');mesh.polygons.foreach_get('normal',normals);normals=normals.reshape(n,3)
    idx=np.empty(n,'i');mesh.polygons.foreach_get('material_index',idx)
    names=[m.name for m in mesh.materials]
    if 'Lens' in names:idx[idx==names.index('Lens')]=0
    pick=np.zeros(n,bool);found=[]
    front=np.median(centres[:,1])
    radius=float(spec.get('lens_cm',2.6))
    for x,z in spec.get('lens_centres',[]):
        d=np.hypot(centres[:,0]-x,centres[:,2]-z)
        disc=(d<radius)&(normals[:,1]<-.35)&(centres[:,1]<front)
        pick|=disc;found.append([x,z,int(disc.sum())])
    if not pick.any():return 0,found
    lens=slot(mesh,'Lens',(.05,.07,.09),0.,.08)
    idx[pick]=lens;mesh.polygons.foreach_set('material_index',idx);mesh.update()
    return int(pick.sum()),found

def retile(obj):
    """Smart islands in the rest pose, then one uniform scale per slot to the authored tile."""
    mesh=obj.data
    assert mesh.uv_layers.active and mesh.uv_layers.active.name=='Atlas',(obj.name,[u.name for u in mesh.uv_layers])
    if 'Tile' in mesh.uv_layers:mesh.uv_layers.remove(mesh.uv_layers['Tile'])
    layer=mesh.uv_layers.new(name='Tile');mesh.uv_layers.active=layer
    bpy.ops.object.select_all(action='DESELECT')
    for o in S.objects:o.hide_set(False)
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=radians(66.),island_margin=.002,area_weight=0.,correct_aspect=True,scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    mesh=obj.data;layer=mesh.uv_layers['Tile']
    uv=np.empty(len(mesh.loops)*2,'f');layer.data.foreach_get('uv',uv);uv=uv.reshape(-1,2)
    co=np.empty(len(mesh.vertices)*3,'f');mesh.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    li=np.empty(len(mesh.loops),'i');mesh.loops.foreach_get('vertex_index',li)
    idx=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('material_index',idx)
    names=[m.name for m in mesh.materials]
    starts=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('loop_start',starts)
    totals=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('loop_total',totals)
    # Ratio of texture distance to surface distance along every polygon edge, by slot.
    a=np.concatenate([np.arange(s,s+t) for s,t in zip(starts,totals)])
    b=np.concatenate([np.r_[np.arange(s+1,s+t),s] for s,t in zip(starts,totals)])
    face_of=np.repeat(np.arange(len(mesh.polygons)),totals)
    world=np.linalg.norm(co[li[a]]-co[li[b]],axis=1)
    tex=np.linalg.norm(uv[a]-uv[b],axis=1)
    ok=world>.3
    measured={}
    for k,name in enumerate(names):
        m=ok&(idx[face_of]==k)
        if not m.any():continue
        ratio=tex[m]/world[m]
        measured[name]=float(np.median(ratio))
    scale=np.ones(len(mesh.polygons),'f')
    for k,name in enumerate(names):
        if name not in measured:continue
        want=1./TILE.get(name,16.)
        scale[idx==k]=want/measured[name]
    uv*=np.repeat(scale,totals)[:,None]
    layer.data.foreach_set('uv',uv.ravel());mesh.update()
    check={}
    for k,name in enumerate(names):
        m=ok&(idx[face_of]==k)
        if not m.any():continue
        ratio=np.linalg.norm(uv[a[m]]-uv[b[m]],axis=1)/world[m]
        check[name]=dict(cm_per_repeat=round(float(1/np.median(ratio)),3),p10=round(float(1/np.percentile(ratio,90)),3),p90=round(float(1/np.percentile(ratio,10)),3))
    mesh.uv_layers.active=mesh.uv_layers['Atlas']
    return check

report={'tile_cm':TILE,'meshes':{}}
for key in GARMENTS:
    obj=S.objects.get('SK_Rigger_'+key)
    if obj is None:continue
    entry={'moved_faces':split_bands(obj)}
    entry['tile']=retile(obj)
    entry['sha']=export(obj)
    entry['slots']=[m.name for m in obj.data.materials]
    body['assets'][obj.name].update(sha=entry['sha'],slots=entry['slots'],vertices=len(obj.data.vertices))
    report['meshes'][obj.name]=entry
    print('RETILE',obj.name,json.dumps(entry),flush=True)
if spec.get('masked'):
    hood=S.objects['SK_Rigger_Hood']
    count,found=split_lens(hood)
    entry={'lens_faces':count,'lens_centres_cm':found}
    if count:
        entry['sha']=export(hood);entry['slots']=[m.name for m in hood.data.materials]
        body['assets'][hood.name].update(sha=entry['sha'],slots=entry['slots'],vertices=len(hood.data.vertices))
    report['meshes'][hood.name]=entry
    print('LENS',json.dumps(entry),flush=True)
A.pose_position='POSE'
for o in S.objects:
    if o.type=='MESH' and o.name.removeprefix('SK_Rigger_') in ('Base','Face'):o.hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Rigger.blend'),compress=True)
(D/'Body.json').write_text(json.dumps(body,indent=2))
(D/'Tile.json').write_text(json.dumps(report,indent=2))
print('RETILE_OK',len(report['meshes']))
