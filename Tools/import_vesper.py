"""Import Vesper into /Game/Workshop/Vesper: one skinned mesh with three LODs, the stalk, three pictures, three materials.

Reads Saved/Vesper, made by Tools/vesper/pack_vesper.py. Touches nothing outside /Game/Workshop/Vesper.
Oakum's mask is also called Vesper in our notes, but its assets live under his player folders.
M_VesperEyes has a scalar, Lamp (0 out, 1 lit), for waking and stopping.
"""
from pathlib import Path
import hashlib, json, sys, unreal as ue
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED, GRAPH, MP, TC, TOOLS, props, save, wire
root = Path(__file__).resolve().parents[1]; src = root/'Saved/Vesper'
mat.DEST = dest = '/Game/Workshop/Vesper'; mat.ART = src
facts = json.loads((src/'facts.json').read_text())
for name, digest in facts['sha256'].items(): assert hashlib.sha256((src/name).read_bytes()).hexdigest() == digest, name+' is not the packed file'
if not ED.does_directory_exist(dest): ED.make_directory(dest)


def fbx(name, kind, skeleton=None):
    path = dest+'/'+name; skin = kind == ue.SkeletalMesh
    if not ED.does_asset_exist(path):
        opt = props(ue.FbxImportUI(), automated_import_should_detect_type=False, import_as_skeletal=True, import_mesh=skin, import_animations=not skin,
            create_physics_asset=False, import_materials=False, import_textures=False, override_full_name=True,
            mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH if skin else ue.FBXImportType.FBXIT_ANIMATION)
        if skin:
            props(opt.get_editor_property('skeletal_mesh_import_data'), import_morph_targets=False, convert_scene=True, convert_scene_unit=True, use_t0_as_ref_pose=False,
                normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        else:
            props(opt, skeleton=skeleton)
            props(opt.get_editor_property('anim_sequence_import_data'), use_default_sample_rate=False, custom_sample_rate=30, remove_redundant_keys=False,
                import_bone_tracks=True, convert_scene=True, convert_scene_unit=True)
        TOOLS.import_asset_tasks([props(ue.AssetImportTask(), filename=(src/(name+'.fbx')).as_posix(), destination_path=dest, destination_name=name,
            factory=ue.FbxFactory(), automated=True, replace_existing=False, save=True, options=opt)])
    asset = ED.load_asset(path); assert isinstance(asset, kind), (name, asset)
    return asset


def picture(name, kind, size):
    t = mat.texture(name+'.png', kind)
    # The normal map is green-up, as Blender bakes it. Unreal reads green-down.
    props(t, srgb=name.endswith('_B'), flip_green_channel=name.endswith('_N'), max_texture_size=size, lod_bias=0); save(t)
    assert t.blueprint_get_size_x() == t.blueprint_get_size_y() == size, name
    return t


B, N, ORM = picture('T_Vesper_B', TC.TC_BC7, 4096), picture('T_Vesper_N', TC.TC_NORMALMAP, 4096), picture('T_Vesper_ORM', TC.TC_MASKS, 2048)
ST = ue.MaterialSamplerType


def finish(m):
    m.commit(); a = m.asset; GRAPH.set_base_material_usage(a, ue.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
    errors = GRAPH.recompile_material(a); assert not errors, (a.get_name(), errors)
    assert all(GRAPH.get_material_property_input_node(a, p) for p in m.outputs), a.get_name()
    save(a); return a


def sheet(name, eyes=False):
    m = mat.Material(name); one = m.node; props(m.asset, two_sided=False)
    b, n, o = one('TextureSample', -900, -400, texture=B), one('TextureSample', -900, 0, texture=N, sampler_type=ST.SAMPLERTYPE_NORMAL), one('TextureSample', -900, 400, texture=ORM, sampler_type=ST.SAMPLERTYPE_MASKS)
    m.outputs = {MP.MP_BASE_COLOR: b, MP.MP_NORMAL: n}
    if eyes:
        m.outputs[MP.MP_ROUGHNESS] = one('Constant', -400, 300, r=.22)
        lamp = one('ScalarParameter', -700, 600, parameter_name='Lamp', default_value=1.)
        m.outputs[MP.MP_EMISSIVE_COLOR] = m.binary('Multiply', -300, 550, m.rgb(-700, 500, (.16*1.45, .63*1.45, 1.45)), lamp)
    else: m.outputs[MP.MP_ROUGHNESS], m.outputs[MP.MP_METALLIC] = m.channel(o, -500, 300, 'g'), m.channel(o, -500, 450, 'b')
    return finish(m)


# The claws and the scar have no pictures. These are the numbers in dyl's file.
METAL = {'Kintsugigold': ((1., .48, .06), .85, .31), 'Satinsilver': ((.69, .77, .86), .87, .23), 'Midnightsteel': ((.073, .109, .156), .8, .31),
    'Agedbrass': ((.67, .313, .072), .86, .29), 'Polishedgilt': ((.97, .607, .218), .89, .2), 'Bluedrecess': ((.025, .032, .048), .76, .34)}
look = {'Walnut': sheet('M_VesperBody'), 'Iceblueoptics': sheet('M_VesperEyes', True)}
m = mat.Material('M_VesperMetal')
m.outputs = {MP.MP_BASE_COLOR: m.node('VectorParameter', -500, -200, parameter_name='Tint', default_value=ue.LinearColor(.5, .5, .5, 1)),
    MP.MP_METALLIC: m.node('ScalarParameter', -500, 100, parameter_name='Metal', default_value=.85), MP.MP_ROUGHNESS: m.node('ScalarParameter', -500, 250, parameter_name='Rough', default_value=.3)}
metal = finish(m)
for key, (tint, shine, rough) in METAL.items():
    name = 'MI_Vesper'+key; path = dest+'/'+name
    i = ED.load_asset(path) if ED.does_asset_exist(path) else TOOLS.create_asset(name, dest, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    GRAPH.set_material_instance_parent(i, metal); GRAPH.set_material_instance_vector_parameter_value(i, 'Tint', ue.LinearColor(*tint, 1))
    GRAPH.set_material_instance_scalar_parameter_value(i, 'Metal', shine); GRAPH.set_material_instance_scalar_parameter_value(i, 'Rough', rough)
    GRAPH.update_material_instance(i); save(i); look[key] = i

mesh = fbx('SK_Vesper', ue.SkeletalMesh); tools = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
for level in range(tools.get_lod_count(mesh), 3):
    got = tools.import_lod(mesh, level, (src/f'SK_Vesper_LOD{level}.fbx').as_posix()); assert got == level, (level, got)
assert tools.get_lod_count(mesh) == 3
slots = mesh.get_editor_property('materials')
for i, slot in enumerate(slots):
    key = str(slot.get_editor_property('material_slot_name')).split('.')[0].removeprefix('V_'); s = slot.copy(); props(s, material_interface=look[key]); slots[i] = s
props(mesh, materials=slots); save(mesh)
part = ue.SkeletalMeshComponent(); part.set_skinned_asset_and_update(mesh); bones = {str(part.get_bone_name(i)) for i in range(part.get_num_bones())}
missing = {b.replace('.', '_') for b in facts['bones']}-{b.replace('.', '_') for b in bones}; assert not missing, missing
tall = mesh.get_bounds().box_extent.z*2; assert 150 < tall < 210, f'{tall} cm tall, 190 expected'
bind = mesh.get_editor_property('skeleton'); save(bind)
stalk = fbx('A_Vesper_Stalk', ue.AnimSequence, bind); assert abs(stalk.get_play_length()-facts['seconds']) < .01
ue.log(f'VESPER_OK {len(bones)} joints, {tall:.0f} cm tall, 3 LODs, stalk {stalk.get_play_length():.2f} s')
