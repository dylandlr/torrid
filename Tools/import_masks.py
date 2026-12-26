"""Import the fitted masks into /Game/Workshop/Escapement: Blacktide for Oakum, Blacktide for Nerys, Nerys's Escapement, and Nerys herself.

Reads Saved/Incoming/Escapement, made by Tools/masks/pack.py. Touches nothing outside /Game/Workshop/Escapement, or the folder given with -MasksTo.
Each mask has its own small skeleton, with the wearer's head joint as its origin: attach it to that joint.
The plates of Blacktide and the leaves of the Escapement open by morph targets, so Nanite stays off for the masks.
"""
from pathlib import Path
import hashlib, json, re, sys, unreal as ue
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED, GRAPH, MP, TC, TOOLS, props, save
root = Path(__file__).resolve().parents[1]
words = ue.SystemLibrary.get_command_line()
# -MasksFrom= is the folder with the packed files; -MasksTo= puts the assets somewhere else, such as a plugin; -MasksOnly= takes only these models, their clips and their pictures.
asked = lambda key: next(iter(re.findall(key+r'=([^\s"]+)', words)), '')
src = Path(asked('-MasksFrom') or root/'Saved/Incoming/Escapement')
mat.DEST = dest = asked('-MasksTo') or '/Game/Workshop/Escapement'; mat.ART = src; only = [n for n in asked('-MasksOnly').split(',') if n]
facts = json.loads((src/'facts.json').read_text())
if only:
    unknown = set(only)-set(facts['meshes'])-set(facts['bodies']); assert not unknown, unknown
    for group in ('meshes', 'bodies'): facts[group] = {k: v for k, v in facts[group].items() if k in only}
for name, digest in facts['sha256'].items(): assert hashlib.sha256((src/name).read_bytes()).hexdigest() == digest, name+' is not the packed file'
# A script run doesn't know what already lies in a plugin's folder until it looks there.
ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([dest], True)
if not ED.does_directory_exist(dest): ED.make_directory(dest)
ST = ue.MaterialSamplerType
plain = lambda s: re.sub('[^a-z0-9]', '', s.lower())


def fbx(name, kind, skeleton=None):
    path = dest+'/'+name; skin = kind == ue.SkeletalMesh
    if not ED.does_asset_exist(path):
        opt = props(ue.FbxImportUI(), skeleton=skeleton, automated_import_should_detect_type=False, import_as_skeletal=True, import_mesh=skin, import_animations=not skin,
            create_physics_asset=False, import_materials=False, import_textures=False, override_full_name=True,
            mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH if skin else ue.FBXImportType.FBXIT_ANIMATION)
        if skin:
            props(opt.get_editor_property('skeletal_mesh_import_data'), import_morph_targets=True, convert_scene=True, convert_scene_unit=True, use_t0_as_ref_pose=False,
                normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        else:
            props(opt.get_editor_property('anim_sequence_import_data'), use_default_sample_rate=False, custom_sample_rate=60, remove_redundant_keys=False,
                import_bone_tracks=True, convert_scene=True, convert_scene_unit=True)
        TOOLS.import_asset_tasks([props(ue.AssetImportTask(), filename=(src/(name+'.fbx')).as_posix(), destination_path=dest, destination_name=name,
            factory=ue.FbxFactory(), automated=True, replace_existing=False, save=True, options=opt)])
    else: ue.log_warning(f'MASKS_KEPT {path} was already there and was not replaced: import a newer pack into a new folder')
    asset = ED.load_asset(path); assert isinstance(asset, kind), (name, asset)
    return asset


POSE = ue.AnimPoseExtensions; LOCAL = ue.AnimPoseSpaces.LOCAL


def same_scale(clip, bind, bones):
    """Vesper's clip came in with 1 on the root and her mesh with 100, so she played 1.5 cm tall. Give a clip the root scale of its skeleton, then check every joint."""
    rest = {b: POSE.get_bone_pose(POSE.get_reference_pose(bind), b, LOCAL).scale3d for b in bones}
    joint = lambda at, b: POSE.get_bone_pose(POSE.get_anim_pose_at_time(clip, at, ue.AnimPoseEvaluationOptions()), b, LOCAL)
    away = lambda at, b: max(abs(getattr(joint(at, b).scale3d, k)-getattr(rest[b], k)) for k in 'xyz')
    top = bones[0]
    if away(0., top) > .001:
        keys = ue.AnimationLibrary.get_num_keys(clip); rate = (keys-1)/clip.get_play_length(); track = [joint(k/rate, top) for k in range(keys)]
        assert clip.get_editor_property('controller').set_bone_track_keys(top, [t.translation for t in track], [t.rotation for t in track], [rest[top]]*keys)
        save(clip); ue.log_warning(f'MASKS_SCALE {clip.get_name()}: root scale set to {rest[top].x:g}')
    for at in (0., clip.get_play_length()/2, clip.get_play_length()):
        off = [b for b in bones if away(at, b) > .01]; assert not off, f'{clip.get_name()} plays {off[:4]} at another scale than the model'
    return rest[top].x


def picture(name, kind):
    t = mat.texture(name+'.png', kind)
    # The normal maps are green-up. Unreal reads green-down.
    props(t, srgb=name.endswith('_B'), flip_green_channel=name.endswith('_N')); save(t); return t


plain_slots = {plain(x) for f in facts['meshes'].values() for x in f['slots']}
facts['looks'] = {k: v for k, v in facts['looks'].items() if plain(k) in plain_slots}
sheets = {n: (picture(n+'_B', TC.TC_BC7), picture(n+'_N', TC.TC_NORMALMAP), picture(n+'_ORM', TC.TC_MASKS)) for n in sorted({v['sheet'] for v in facts['looks'].values() if v['sheet']})}


def finish(name, look):
    m = mat.Material(name); one = m.node; tint = m.rgb(-700, -400, look['tint'])
    if look['sheet']:
        B, N, ORM = sheets[look['sheet']]
        b, n = one('TextureSample', -1000, -400, texture=B), one('TextureSample', -1000, 0, texture=N, sampler_type=ST.SAMPLERTYPE_NORMAL)
        o = one('TextureSample', -1000, 400, texture=ORM, sampler_type=ST.SAMPLERTYPE_MASKS)
        flat = one('LinearInterpolate', -400, 0, const_alpha=look['bump']); mat.wire(m.rgb(-700, 0, (0, 0, 1)), flat, 'A'); mat.wire(n, flat, 'B')
        m.outputs = {MP.MP_BASE_COLOR: m.binary('Multiply', -400, -400, b, tint), MP.MP_NORMAL: flat,
            MP.MP_ROUGHNESS: m.binary('Multiply', -400, 300, m.channel(o, -700, 300, 'g'), look['rough']), MP.MP_METALLIC: m.binary('Multiply', -400, 450, m.channel(o, -700, 450, 'b'), look['metal'])}
    else:
        m.outputs = {MP.MP_BASE_COLOR: tint, MP.MP_ROUGHNESS: one('Constant', -400, 300, r=look['rough']), MP.MP_METALLIC: one('Constant', -400, 450, r=look['metal'])}
    if any(look['glow']): m.outputs[MP.MP_EMISSIVE_COLOR] = m.rgb(-400, 600, look['glow'])
    m.commit(); a = m.asset
    for use in (ue.MaterialUsage.MATUSAGE_SKELETAL_MESH, ue.MaterialUsage.MATUSAGE_MORPH_TARGETS): GRAPH.set_base_material_usage(a, use, True)
    errors = GRAPH.recompile_material(a); assert not errors, (name, errors)
    save(a); return a


looks = {plain(k): finish('M_Mask_'+re.sub('[^A-Za-z]', '', k.title()), v) for k, v in facts['looks'].items()}
for name, f in facts['meshes'].items():
    mesh = fbx(name, ue.SkeletalMesh); slots = mesh.get_editor_property('materials')
    for i, s in enumerate(slots):
        s = s.copy(); key = plain(str(s.get_editor_property('material_slot_name'))); assert key in looks, (name, key); props(s, material_interface=looks[key]); slots[i] = s
    props(mesh, materials=slots); save(mesh); bind = mesh.get_editor_property('skeleton'); save(bind)
    morphs = len(mesh.get_all_morph_target_names() if hasattr(mesh, 'get_all_morph_target_names') else mesh.get_editor_property('morph_targets')); still = f.get('still', 0)  # Unreal may drop the ones that move nothing visible.
    assert f['morphs']-still <= morphs <= f['morphs'], (name, morphs, 'morph targets,', f['morphs']-still, 'to', f['morphs'], 'expected. The model is already saved in', dest)
    e = mesh.get_bounds().box_extent; size = [2*e.x, 2*e.y, 2*e.z]; assert all(abs(a-b) < .15*b+1 for a, b in zip(sorted(size), sorted(f['size']))), (name, size, 'cm,', f['size'], 'expected')
    part = ue.SkeletalMeshComponent(); part.set_skinned_asset_and_update(mesh); bones = [str(part.get_bone_name(i)) for i in range(part.get_num_bones())]
    for clip, frames in f['frames'].items():
        a = fbx(f'A_{name[3:]}_{clip}', ue.AnimSequence, bind); assert abs(a.get_play_length()-frames/60) < .02, (clip, a.get_play_length())
        # Without these curves the mask would never open.
        curves = ue.AnimationLibrary.get_animation_curve_names(a, ue.RawCurveTrackTypes.RCT_FLOAT); assert len(curves) >= f['morphs']*.9, (name, clip, len(curves), 'curves')
        scale = same_scale(a, bind, bones)
    ue.log(f'MASKS_MESH {name}: root scale {scale:g}, {morphs} morph targets, {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} cm, {len(f["frames"])} clips')
bind = None
for name, f in facts['bodies'].items():
    m = mat.Material('M_'+name[3:]); one = m.node; b, n, o = f['sheet']
    b, n, o = one('TextureSample', -900, -400, texture=picture(b, TC.TC_BC7)), one('TextureSample', -900, 0, texture=picture(n, TC.TC_NORMALMAP), sampler_type=ST.SAMPLERTYPE_NORMAL), one('TextureSample', -900, 400, texture=picture(o, TC.TC_MASKS), sampler_type=ST.SAMPLERTYPE_MASKS)
    m.outputs = {MP.MP_BASE_COLOR: b, MP.MP_NORMAL: n, MP.MP_ROUGHNESS: m.channel(o, -500, 300, 'g'), MP.MP_METALLIC: m.channel(o, -500, 450, 'b')}; m.commit(); a = m.asset
    for use in (ue.MaterialUsage.MATUSAGE_SKELETAL_MESH, ue.MaterialUsage.MATUSAGE_NANITE): GRAPH.set_base_material_usage(a, use, True)
    errors = GRAPH.recompile_material(a); assert not errors, (name, errors)
    save(a); mesh = fbx(name, ue.SkeletalMesh, bind); slots = mesh.get_editor_property('materials')
    for i, s in enumerate(slots): s = s.copy(); props(s, material_interface=a); slots[i] = s
    props(mesh, materials=slots)
    if f['nanite']: props(mesh, nanite_settings=props(mesh.get_editor_property('nanite_settings').copy(), enabled=True, keep_percent_triangles=1., trim_relative_error=0.))
    save(mesh)
    if bind is None: bind = mesh.get_editor_property('skeleton'); save(bind)
    tall = mesh.get_bounds().box_extent.z*2; assert abs(tall-f['tall']) < 6, f'{name} is {tall} cm tall, {f["tall"]} expected'
    ue.log(f'MASKS_BODY {name}: {tall:.0f} cm tall')
ue.log(f'MASKS_OK {len(facts["meshes"])} masks and {len(facts["bodies"])} bodies in {dest}')
