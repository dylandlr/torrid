"""Import dyl's two Vespers into /Game/Workshop/Vesper, on one skeleton with one stalk.

SK_Vesper is the HD file with every triangle, drawn by Nanite. SK_VesperGameplay is dyl's light file, for when a lot is on screen.
Reads Saved/Vesper, made by Tools/vesper/pack_vesper.py. Touches nothing outside /Game/Workshop/Vesper.
Oakum's mask is also called Vesper in our notes, but its assets live under his player folders.
The eye materials have a scalar, Lamp (0 out, 1 lit), for waking and stopping.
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
    # A model that came from another file is read in again over itself, on the same skeleton. The clip is only read in once.
    path = dest+'/'+name; skin = kind == ue.SkeletalMesh; digest = facts['sha256'][name+'.fbx']; old = ED.load_asset(path) if ED.does_asset_exist(path) else None
    again = bool(old and skin and str(ED.get_metadata_tag(old, 'VesperFile')) != digest)
    if again: skeleton = skeleton or old.get_editor_property('skeleton')
    if not old or again:
        opt = props(ue.FbxImportUI(), skeleton=skeleton, automated_import_should_detect_type=False, import_as_skeletal=True, import_mesh=skin, import_animations=not skin,
            create_physics_asset=False, import_materials=False, import_textures=False, override_full_name=True,
            mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH if skin else ue.FBXImportType.FBXIT_ANIMATION)
        if skin:
            props(opt.get_editor_property('skeletal_mesh_import_data'), import_morph_targets=False, convert_scene=True, convert_scene_unit=True, use_t0_as_ref_pose=False,
                normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        else:
            props(opt.get_editor_property('anim_sequence_import_data'), use_default_sample_rate=False, custom_sample_rate=30, remove_redundant_keys=False,
                import_bone_tracks=True, convert_scene=True, convert_scene_unit=True)
        TOOLS.import_asset_tasks([props(ue.AssetImportTask(), filename=(src/(name+'.fbx')).as_posix(), destination_path=dest, destination_name=name,
            factory=ue.FbxFactory(), automated=True, replace_existing=again, save=True, options=opt)])
    asset = ED.load_asset(path); assert isinstance(asset, kind), (name, asset)
    if skin: ED.set_metadata_tag(asset, 'VesperFile', digest)
    if again: ue.log(f'VESPER_REPLACED {name}')
    return asset


def picture(name, kind, size, **more):
    t = mat.texture(name+'.png', kind)
    # The normal map is green-up, as Blender bakes it. Unreal reads green-down.
    props(t, srgb=name.endswith('_B'), flip_green_channel=name.endswith('_N'), max_texture_size=0, lod_bias=0, **more); save(t)
    assert (t.blueprint_get_size_x(), t.blueprint_get_size_y()) == size, name
    return t


def pictures(stem, big): return picture(stem+'_B', TC.TC_BC7, big), picture(stem+'_N', TC.TC_NORMALMAP, big), picture(stem+'_ORM', TC.TC_MASKS, (2048, 2048))
HD, PLAY = pictures('T_Vesper', (4096, 4096)), pictures('T_VesperGameplay', (2048, 2048))
# Five flat colours side by side. Compression or blending would mix neighbours.
flat = dict(filter=ue.TextureFilter.TF_NEAREST, mip_gen_settings=ue.TextureMipGenSettings.TMGS_NO_MIPMAPS, address_x=ue.TextureAddress.TA_CLAMP, address_y=ue.TextureAddress.TA_CLAMP)
FIN_B, FIN_ORM = (picture('T_VesperFinishes'+x, TC.TC_EDITOR_ICON, (40, 8), **flat) for x in ('_B', '_ORM'))
ST = ue.MaterialSamplerType


# Vesper's walnut is stored at 3% brightness, a third of real walnut, and a street in Vey lights it from the sky alone.
# The picture stays as dyl made it. The material lifts the wood by this much and leaves metal, porcelain and bone alone.
# Measured with -VesperLook in the city; the parameter is Wood.
WOOD = (4.2, 3.8, 5.)


def finish(m, claws=False):
    # Fine bright metal that swings glitters from frame to frame. Rough the claws only where they bend inside one pixel.
    props(m.asset, normal_curvature_to_roughness=claws)
    m.commit(); a = m.asset; [GRAPH.set_base_material_usage(a, u, True) for u in (ue.MaterialUsage.MATUSAGE_SKELETAL_MESH, ue.MaterialUsage.MATUSAGE_NANITE)]
    errors = GRAPH.recompile_material(a); assert not errors, (a.get_name(), errors)
    assert all(GRAPH.get_material_property_input_node(a, p) for p in m.outputs), a.get_name()
    save(a); return a


def sheet(name, B, N, ORM, eyes=False):
    m = mat.Material(name); one = m.node
    b, n, o = one('TextureSample', -900, -400, texture=B), one('TextureSample', -900, 0, texture=N, sampler_type=ST.SAMPLERTYPE_NORMAL), one('TextureSample', -900, 400, texture=ORM, sampler_type=ST.SAMPLERTYPE_MASKS)
    m.outputs = {MP.MP_BASE_COLOR: b, MP.MP_NORMAL: n}
    if eyes:
        m.outputs[MP.MP_BASE_COLOR] = m.binary('Multiply', -400, -400, b, m.rgb(-700, -250, (.65, .85, 1.)))
        m.outputs[MP.MP_ROUGHNESS], m.outputs[MP.MP_METALLIC] = one('Constant', -400, 300, r=.22), one('Constant', -400, 380, r=.05)
        lamp = one('ScalarParameter', -700, 600, parameter_name='Lamp', default_value=1.)
        m.outputs[MP.MP_EMISSIVE_COLOR] = m.binary('Multiply', -300, 550, m.rgb(-700, 500, (.16*1.45, .63*1.45, 1.45)), lamp)
    else:
        m.outputs[MP.MP_ROUGHNESS], m.outputs[MP.MP_METALLIC] = m.channel(o, -500, 300, 'g'), m.channel(o, -500, 450, 'b')
        # Wood is what is neither metal nor pale: metal under .3 and green under .075 count in full.
        def part(top, slope, value, y):
            q = one('Saturate', -200, y); wire(m.binary('Multiply', -350, y, m.binary('Subtract', -480, y, one('Constant', -620, y, r=top), value), slope), q); return q
        wood = m.binary('Multiply', -50, -700, part(.7, 2.5, m.outputs[MP.MP_METALLIC], -800), part(.2, 8., m.channel(b, -700, -650, 'g'), -650))
        lift = one('LinearInterpolate', 100, -600, const_a=1.); wire(one('VectorParameter', -200, -500, parameter_name='Wood', default_value=ue.LinearColor(*WOOD, 1)), lift, 'B'); wire(wood, lift, 'Alpha')
        m.outputs[MP.MP_BASE_COLOR] = one('Saturate', 400, -400); wire(m.binary('Multiply', 250, -400, b, lift), m.outputs[MP.MP_BASE_COLOR])
    return finish(m)


# The HD claws and the scar have no pictures. These are the numbers in dyl's file.
METAL = {'Kintsugigold': ((1., .48, .06), .85, .31), 'Satinsilver': ((.69, .77, .86), .87, .23), 'Midnightsteel': ((.073, .109, .156), .8, .31),
    'Agedbrass': ((.67, .313, .072), .86, .29), 'Polishedgilt': ((.97, .607, .218), .89, .2), 'Bluedrecess': ((.025, .032, .048), .76, .34)}
look = {'Walnut': sheet('M_VesperBody', *HD), 'Iceblueoptics': sheet('M_VesperEyes', *HD, eyes=True)}
light = {'Walnut': sheet('M_VesperGameplayBody', *PLAY), 'Iceblueoptics': sheet('M_VesperGameplayEyes', *PLAY, eyes=True)}
m = mat.Material('M_VesperMetal')
m.outputs = {MP.MP_BASE_COLOR: m.node('VectorParameter', -500, -200, parameter_name='Tint', default_value=ue.LinearColor(.5, .5, .5, 1)),
    MP.MP_METALLIC: m.node('ScalarParameter', -500, 100, parameter_name='Metal', default_value=.85), MP.MP_ROUGHNESS: m.node('ScalarParameter', -500, 250, parameter_name='Rough', default_value=.3),
    MP.MP_EMISSIVE_COLOR: m.node('VectorParameter', -500, 400, parameter_name='Glow', default_value=ue.LinearColor(0, 0, 0, 1))}
metal = finish(m, claws=True)
for key, (tint, shine, rough) in METAL.items():
    name = 'MI_Vesper'+key; path = dest+'/'+name
    i = ED.load_asset(path) if ED.does_asset_exist(path) else TOOLS.create_asset(name, dest, ue.MaterialInstanceConstant, ue.MaterialInstanceConstantFactoryNew())
    GRAPH.set_material_instance_parent(i, metal); GRAPH.set_material_instance_vector_parameter_value(i, 'Tint', ue.LinearColor(*tint, 1))
    GRAPH.set_material_instance_scalar_parameter_value(i, 'Metal', shine); GRAPH.set_material_instance_scalar_parameter_value(i, 'Rough', rough)
    GRAPH.set_material_instance_vector_parameter_value(i, 'Glow', ue.LinearColor(*((.105, .035, .001) if key == 'Kintsugigold' else (0, 0, 0)), 1))
    GRAPH.update_material_instance(i); save(i); look[key] = i

light['Kintsugigold'] = look['Kintsugigold']
m = mat.Material('M_VesperFinishes'); b = m.node('TextureSample', -900, -200, texture=FIN_B)
o = m.node('TextureSample', -900, 200, texture=FIN_ORM, sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR)
m.outputs = {MP.MP_BASE_COLOR: b, MP.MP_ROUGHNESS: m.channel(o, -500, 200, 'g'), MP.MP_METALLIC: m.channel(o, -500, 350, 'b')}
light['Fivemetalfinishes'] = finish(m, claws=True)
tools = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)


def body(name, finishes, skeleton=None, nanite=False):
    mesh = fbx(name, ue.SkeletalMesh, skeleton); slots = mesh.get_editor_property('materials')
    keys = [str(s.get_editor_property('material_slot_name')).split('.')[0].removeprefix('V_') for s in slots]
    assert set(keys) == set(finishes) == {k.removeprefix('V_') for k in facts['meshes'][name]['slots']}, (name, keys)
    for i, key in enumerate(keys): s = slots[i].copy(); props(s, material_interface=finishes[key]); slots[i] = s
    props(mesh, materials=slots)
    if nanite:
        # Keep every triangle. Nanite draws only the detail the screen can show.
        props(mesh, nanite_settings=props(mesh.get_editor_property('nanite_settings').copy(), enabled=True, keep_percent_triangles=1., trim_relative_error=0.))
    assert mesh.get_editor_property('nanite_settings').get_editor_property('enabled') == nanite, name
    save(mesh); part = ue.SkeletalMeshComponent(); part.set_skinned_asset_and_update(mesh); bones = {str(part.get_bone_name(i)) for i in range(part.get_num_bones())}
    missing = {b.replace('.', '_') for b in facts['bones']}-{b.replace('.', '_') for b in bones}; assert not missing, (name, missing)
    tall = mesh.get_bounds().box_extent.z*2; assert 150 < tall < 210, f'{name} is {tall} cm tall, 190 expected'
    ue.log(f'VESPER_MESH {name}: {len(bones)} joints, {tall:.0f} cm tall, {tools.get_num_verts(mesh, 0)} points, Nanite {nanite}')
    return mesh


mesh = body('SK_Vesper', look, nanite=True); bind = mesh.get_editor_property('skeleton'); save(bind)
play = body('SK_VesperGameplay', light, bind); assert play.get_editor_property('skeleton') == bind
stalk = fbx('A_Vesper_Stalk', ue.AnimSequence, bind); assert abs(stalk.get_play_length()-facts['seconds']) < .01
# The models come in with metres on the joints and 100 on the root. The clip comes in with 1 on the root,
# which plays Vesper 1.5 cm tall. Give the clip the root scale of the skeleton.
POSE = ue.AnimPoseExtensions; LOCAL, WORLD = ue.AnimPoseSpaces.LOCAL, ue.AnimPoseSpaces.WORLD


def joint(at, bone, space): return POSE.get_bone_pose(POSE.get_anim_pose_at_time(stalk, at, ue.AnimPoseEvaluationOptions()), bone, space)


big = POSE.get_bone_pose(POSE.get_reference_pose(bind), 'Root', LOCAL).scale3d
if abs(joint(0., 'Root', LOCAL).scale3d.x-big.x) > .001:
    keys = ue.AnimationLibrary.get_num_keys(stalk); rate = (keys-1)/stalk.get_play_length()
    roots = [joint(k/rate, 'Root', LOCAL) for k in range(keys)]
    assert stalk.get_editor_property('controller').set_bone_track_keys('Root', [r.translation for r in roots], [r.rotation for r in roots], [big]*keys)
    save(stalk)
for at in (0., .7, 1.4, 2.1):
    head, foot = joint(at, 'Head', WORLD).translation.z, min(joint(at, b, WORLD).translation.z for b in ('Foot_L', 'Foot_R'))
    assert 100 < head < 200 and -5 < foot < 40, f'at {at} s the stalk has the head at {head} cm and the lower ankle at {foot} cm'
ue.log(f'VESPER_CLIP root scale {joint(0., "Root", LOCAL).scale3d.x:.0f}, head {head:.0f} cm, lower ankle {foot:.0f} cm up')
ue.log(f'VESPER_OK 2 models on one skeleton, stalk {stalk.get_play_length():.2f} s')
