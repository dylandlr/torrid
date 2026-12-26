"""Import Oakum's thicker body hands to /OakumClockHelmet/Hands. Run Tools/ImportBodyHand.ps1 -Folder <folder>

The folder holds OakumHands.fbx and SkinAlbedo, SkinNormal and SkinRoughness.png. Only that plugin folder is written. The old
gloves, their materials and the shared skeleton are read, never saved. Everything is checked before the first save.
With -SkinOnly it rebuilds M_BodyHand on hands that are already imported, and touches nothing else.
"""
import hashlib, math, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import unreal as ue
import materials as mat
from materials import ED, GRAPH, MP, TC, TOOLS, props

SRC = Path(os.environ['TORRID_HAND_FOLDER'])
DEST = '/OakumClockHelmet/Hands'
NAME = 'SK_Rigger_BodyHands'
SKIN_ONLY = os.environ.get('TORRID_HAND_SKIN_ONLY') == '1'
BASE = '/Game/Workshop/Player/OakumLeather/Live/SK_Rigger_Base'
# Two sets of files: the first hands of 25 December, and those shaped after the hand in the coat picture (26 December).
SETS = (
    ({'OakumHands.fbx': '5fb31c3880db7cf44ac579d93f5dad358cfdf35cef9084af353b8a3d57759ec5',
      'SkinAlbedo.png': '4b96229e7f76f4769ac9aa15b7fcdce3c2bad8ea69812b8fad6351ca6a2f811a',
      'SkinNormal.png': 'a017efdd9b6f8a758660504413b38b9028ce2cf3d3d797d1fd065d79eede31ac',
      'SkinRoughness.png': '5cc5b3e0d5e888381b5478b5947e03ca82df4202c17ab84357c1fcea5612fe80'},
     51542, (13.32, 21.76, 60.43)),
    ({'OakumHands.fbx': '6f7566567e8ccb4e174eedbbff5cc13a7b704c59d9d59b86b742086e2537cc34',
      'SkinAlbedo.png': 'da5de38c8e760ba82ce8708a159d90bde0f552af9fad11034b63493d6b110fbf',
      'SkinNormal.png': '53e73a94bb6023ac41332c4c99102a8cb709d24117038ed00d8f98351894f1ed',
      'SkinRoughness.png': '66afb99822a78c18d477a223fb44fa927df182a65a9f6ad990c8d38a044b8f39'},
     51544, (13.18, 21.75, 60.98)))
# triangles, then cm, smallest first, of the bind pose (the first file also carries a relaxed pose, 9.86 x 19.84 x 63.12)


def need(ok, text):
    if not ok:
        raise RuntimeError('BODYHAND ' + str(text))


def load(path, kind):
    obj = ED.load_asset(path)
    need(isinstance(obj, kind), 'cannot load ' + path)
    return obj


for name in SETS[0][0]:
    need((SRC / name).is_file(), 'missing ' + name)
FOUND = {name: hashlib.sha256((SRC / name).read_bytes()).hexdigest() for name in SETS[0][0]}
MATCH = [s for s in SETS if s[0] == FOUND]
need(MATCH, 'these are not one set of the files this script was written for: %s' % FOUND)
TRIANGLES, SIZE = MATCH[0][1:]
# A commandlet may not have scanned these yet, and does_asset_exist then answers no for assets that are there.
ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/OakumClockHelmet', '/Game/Workshop/Player'], True)
for name in (NAME, 'M_BodyHand', 'SkinAlbedo', 'SkinNormal', 'SkinRoughness'):
    here = ED.does_asset_exist(DEST + '/' + name)
    need(here or not SKIN_ONLY, DEST + '/' + name + ' is missing; import the hands first')
    need(SKIN_ONLY or not here, DEST + '/' + name + ' exists already; move it aside to import again')


def pose(m):
    return {str(b.get_editor_property('name')): (str(b.get_editor_property('parent_name')),
                                                 b.get_editor_property('component_transform')) for b in editor.list_bones(m)}


if not SKIN_ONLY:
    base = load(BASE, ue.SkeletalMesh)
    skeleton = base.get_editor_property('skeleton')

    # 1. the mesh, on the body's own skeleton
    options = props(ue.FbxImportUI(), automated_import_should_detect_type=False, import_as_skeletal=True, import_mesh=True,
                    import_animations=False, create_physics_asset=False, import_materials=False, import_textures=False,
                    override_full_name=True, mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH, skeleton=skeleton)
    props(options.get_editor_property('skeletal_mesh_import_data'), import_morph_targets=False, convert_scene=True,
          convert_scene_unit=True, use_t0_as_ref_pose=False, update_skeleton_reference_pose=False,
          normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
    TOOLS.import_asset_tasks([props(ue.AssetImportTask(), filename=(SRC / 'OakumHands.fbx').as_posix(), destination_path=DEST,
                                    destination_name=NAME, factory=ue.FbxFactory(), automated=True, replace_existing=False,
                                    save=False, options=options)])
    mesh = load(DEST + '/' + NAME, ue.SkeletalMesh)
    need(mesh.get_editor_property('skeleton') == skeleton, 'the hands are on another skeleton')
    editor = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
    ref, got = pose(base), pose(mesh)
    need(set(ref) == set(got), 'bones differ: %s' % sorted(set(ref) ^ set(got)))
    far = turn = 0.
    for bone, (parent, x) in got.items():
        need(parent == ref[bone][0], bone + ' hangs from ' + parent)
        y = ref[bone][1]
        q, r = x.rotation, y.rotation
        far = max(far, (x.translation - y.translation).length())
        turn = max(turn, math.degrees(2 * math.acos(min(1., abs(q.x * r.x + q.y * r.y + q.z * r.z + q.w * r.w)))))
    need(far < .05 and turn < .1, 'the bind pose is off by %.4f cm and %.4f degrees' % (far, turn))
    count = sum(s.get_editor_property('num_triangles') for s in editor.list_sections(mesh, 0))
    need(count == TRIANGLES, '%d triangles, not %d' % (count, TRIANGLES))
    e = mesh.get_imported_bounds().box_extent
    size = sorted((2 * e.x, 2 * e.y, 2 * e.z))
    need(all(abs(a - b) < .1 for a, b in zip(size, SIZE)), 'the hands measure %s cm' % [round(x, 2) for x in size])
    slots = mesh.get_editor_property('materials')
    need(len(slots) == 1, '%d material slots, not 1' % len(slots))
    ue.log('BODYHAND mesh %d triangles, %d bones, bind pose within %.4f cm and %.4f degrees' % (count, len(got), far, turn))

# 2. the skin of the first-person hand (Tools/import_nacre.py), so both views show the same man. Its tints are set for the
# light at the camera; in the street they turned the hands purple. These give the colour of the old gloves, by film.
mat.DEST, mat.ART = DEST, SRC
tex = {}
for tag, kind in (('Albedo', TC.TC_BC7), ('Normal', TC.TC_NORMALMAP), ('Roughness', TC.TC_MASKS)):
    if SKIN_ONLY:
        tex[tag] = load(DEST + '/Skin' + tag, ue.Texture2D)
        continue
    t = mat.texture('Skin' + tag + '.png', kind)
    props(t, srgb=tag == 'Albedo', max_texture_size=2048, lod_bias=0)      # never as close as in first person
    if tag == 'Normal':
        props(t, flip_green_channel=True)
    tex[tag] = t
m = mat.Material('M_BodyHand')
mode = ue.MaterialSamplerType
props(m.asset, shading_model=ue.MaterialShadingModel.MSM_SUBSURFACE)
albedo = m.node('TextureSample', -1400, -600, texture=tex['Albedo'])
# The first-person hand carries this tint in its vertex colours; here it is their mean.
rgb = m.binary('Multiply', -970, -620, albedo, m.rgb(-1400, -890, (.972, .958, .951)))
dermis = m.binary('Multiply', -618, -730, rgb, m.rgb(-984, -854, (.51, .50, .44)))
m.outputs[MP.MP_NORMAL] = m.node('TextureSample', -980, 510, texture=tex['Normal'], sampler_type=mode.SAMPLERTYPE_NORMAL)
rough = m.channel(m.node('TextureSample', -1410, -154, texture=tex['Roughness'], sampler_type=mode.SAMPLERTYPE_MASKS), -990, -19, 'r')
m.outputs[MP.MP_ROUGHNESS] = rough
m.outputs[MP.MP_SPECULAR] = m.node('Constant', -318, -164, r=.375)
skin = m.node('Saturate', -420, 179)
mat.wire(m.binary('Multiply', -620, 179, m.binary('Subtract', -838, 179, rough, .37), 10), skin)      # 0 on the nails
plate = m.binary('Multiply', -610, -1001, rgb, m.rgb(-915, -1137, (.60, .61, .50)))
m.outputs[MP.MP_BASE_COLOR] = m.binary('LinearInterpolate', -285, -682, plate, dermis)
mat.wire(skin, m.outputs[MP.MP_BASE_COLOR], 'Alpha')
scatter = m.binary('Multiply', -661, -427, dermis, m.rgb(-961, -348, (.27, .16, .12)))
m.outputs[MP.MP_SUBSURFACE_COLOR] = m.binary('Multiply', -311, -403, scatter, skin)
m.outputs[MP.MP_OPACITY] = m.binary('LinearInterpolate', -221, 191, m.node('Constant', -477, 318, r=1.), .88)
mat.wire(skin, m.outputs[MP.MP_OPACITY], 'Alpha')
for t in () if SKIN_ONLY else tex.values():
    mat.save(t)
m.commit()
GRAPH.set_base_material_usage(m.asset, ue.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
props(m.asset, two_sided=False)
mat.save(m.asset)

# 3. put the skin on, and save the mesh last: the game wears the new hands only when this file exists
if not SKIN_ONLY:
    slots[0] = props(slots[0].copy(), material_interface=m.asset)
    props(mesh, materials=slots)
    mat.save(mesh)
dirty = [p.get_name() for p in ue.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
if dirty:
    ue.log_warning('BODYHAND left unsaved: ' + ', '.join(dirty))
ue.log('BODYHAND OK %s/%s' % (DEST, 'M_BodyHand' if SKIN_ONLY else NAME))
