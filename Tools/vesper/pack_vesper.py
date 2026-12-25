"""Turn the three light Vespers into the files Unreal's importer reads. Needs `pip install bpy pillow`.

python3 pack_vesper.py <folder with Vesper_150k/50k/15k.glb> <original.glb> <T_Vesper_N.png> <out folder>
Writes SK_Vesper.fbx, two lighter LODs, A_Vesper_Stalk.fbx, three pictures and facts.json.
facts.json is what import_vesper.py checks the import against.
"""
import bpy, hashlib, io, json, struct, sys
from pathlib import Path
from PIL import Image
src, original, normal, out = map(Path, sys.argv[1:5]); out.mkdir(parents=True, exist_ok=True)
raw = original.read_bytes(); n = struct.unpack_from('<I', raw, 12)[0]; g = json.loads(raw[20:20+n]); data = raw[28+n:]
def picture(i):
    v = g['bufferViews'][g['images'][i]['bufferView']]; o = v.get('byteOffset', 0)
    return Image.open(io.BytesIO(data[o:o+v['byteLength']])).convert('RGB')
picture(0).save(out/'T_Vesper_B.png'); picture(1).save(out/'T_Vesper_ORM.png'); Image.open(normal).convert('RGB').save(out/'T_Vesper_N.png')
facts = {'bones': None, 'seconds': 2.8, 'lods': []}
common = dict(check_existing=False, use_selection=True, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='Y', axis_up='Z',
    primary_bone_axis='Y', secondary_bone_axis='X', add_leaf_bones=False, use_armature_deform_only=False, armature_nodetype='NULL', mesh_smooth_type='FACE',
    use_triangles=True, use_tspace=True, embed_textures=False, path_mode='STRIP', bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
    bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_step=1., bake_anim_simplify_factor=0.)
for i, size in enumerate(('150k', '50k', '15k')):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30
    bpy.ops.import_scene.gltf(filepath=str(src/f'Vesper_{size}.glb'))
    body = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.polygons)); rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    rig.name = rig.data.name = 'Armature'; body.name = body.data.name = 'SK_Vesper'
    for m in body.data.materials: m.name = 'V_'+m.name.split('|')[1].split(',')[0].strip().replace(' ', '')
    names = [b.name for b in rig.data.bones]; assert facts['bones'] in (None, names); facts['bones'] = names
    facts['lods'].append({'triangles': len(body.data.polygons), 'slots': [m.name for m in body.data.materials]})
    for o in bpy.data.objects: o.select_set(o in (rig, body))
    bpy.context.view_layer.objects.active = rig
    if i == 0:
        end = max(a.frame_range[1] for a in bpy.data.actions); assert abs(end-84) < .01, end
        sc.frame_start, sc.frame_end = 0, 84
        body.select_set(False)
        bpy.ops.export_scene.fbx(filepath=str(out/'A_Vesper_Stalk.fbx'), object_types={'ARMATURE'}, bake_anim=True, use_mesh_modifiers=False, **common)
        body.select_set(True)
    rig.animation_data_clear()
    for b in rig.pose.bones: b.matrix_basis.identity()
    bpy.ops.export_scene.fbx(filepath=str(out/('SK_Vesper.fbx' if i == 0 else f'SK_Vesper_LOD{i}.fbx')), object_types={'ARMATURE', 'MESH'}, bake_anim=False, use_mesh_modifiers=False, **common)
facts['sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir()) if p.suffix in ('.fbx', '.png')}
(out/'facts.json').write_text(json.dumps(facts, indent=1)); print('VESPER_PACKED', len(facts['bones']), facts['lods'])
