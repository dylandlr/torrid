"""Import the striped cuff and leather bracer of Oakum's first-person arms, fitted over his sleeves, for the outside view.

Run Tools/ImportOuterBracer.ps1 -File <SK_Rigger_CuffOut.fbx>. It writes /OakumClockHelmet/Bracer/SK_Rigger_CuffOut and nothing
else: the materials are the ones he already wears, read and never saved. Everything is checked before the save.
"""
import hashlib, math, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import unreal as ue
from materials import ED, TOOLS, props, save

SRC = Path(os.environ['TORRID_BRACER_FILE'])
DEST, NAME = '/OakumClockHelmet/Bracer', 'SK_Rigger_CuffOut'
BASE = '/Game/Workshop/Player/OakumLeather/Live/SK_Rigger_Base'
SHA = '958785266a5ef6731c4d1370355cc995e5c7bc412f46127fe4ad8af7b4530063'
TRIANGLES, SIZE = 22058, (13.80, 15.74, 65.94)     # cm, smallest first, of the bind pose (relaxed: 14.24 x 16.63 x 67.91)
LEATHER = '/Game/Workshop/Player/OakumLeather/M_'
WORN = {'OC_Citizen': '/Game/Workshop/Player/OakumClock/M_OC_Citizen', 'OL_Buff': LEATHER + 'OL_Buff', 'OL_Espresso': LEATHER + 'OL_Espresso',
        'OL_Ecru': LEATHER + 'OL_Ecru', 'OL_Brightbrass': LEATHER + 'OL_Brightbrass'}


def need(ok, text):
    if not ok:
        raise RuntimeError('OUTERBRACER ' + str(text))


def load(path, kind):
    obj = ED.load_asset(path)
    need(isinstance(obj, kind), 'cannot load ' + path)
    return obj


def pose(m):
    return {str(b.get_editor_property('name')): (str(b.get_editor_property('parent_name')),
                                                 b.get_editor_property('component_transform')) for b in editor.list_bones(m)}


need(hashlib.sha256(SRC.read_bytes()).hexdigest() == SHA, SRC.name + ' is not the file this script was written for')
# A commandlet may not have scanned these yet, and does_asset_exist then answers no for assets that are there.
ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/OakumClockHelmet', '/Game/Workshop/Player'], True)
need(not ED.does_asset_exist(DEST + '/' + NAME), DEST + '/' + NAME + ' exists already; move it aside to import again')
materials = {slot: load(path, ue.MaterialInterface) for slot, path in WORN.items()}
base = load(BASE, ue.SkeletalMesh)
skeleton = base.get_editor_property('skeleton')

# 1. the mesh, on the body's own skeleton
options = props(ue.FbxImportUI(), automated_import_should_detect_type=False, import_as_skeletal=True, import_mesh=True,
                import_animations=False, create_physics_asset=False, import_materials=False, import_textures=False,
                override_full_name=True, mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH, skeleton=skeleton)
props(options.get_editor_property('skeletal_mesh_import_data'), import_morph_targets=False, convert_scene=True,
      convert_scene_unit=True, use_t0_as_ref_pose=False, update_skeleton_reference_pose=False,
      normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
TOOLS.import_asset_tasks([props(ue.AssetImportTask(), filename=SRC.as_posix(), destination_path=DEST,
                                destination_name=NAME, factory=ue.FbxFactory(), automated=True, replace_existing=False,
                                save=False, options=options)])
mesh = load(DEST + '/' + NAME, ue.SkeletalMesh)
need(mesh.get_editor_property('skeleton') == skeleton, 'the bracer is on another skeleton')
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
# Unreal drops the few faces that have no area.
need(TRIANGLES - 400 <= count <= TRIANGLES, '%d triangles, not about %d' % (count, TRIANGLES))
e = mesh.get_imported_bounds().box_extent
size = sorted((2 * e.x, 2 * e.y, 2 * e.z))
need(all(abs(a - b) < .1 for a, b in zip(size, SIZE)), 'the bracer measures %s cm' % [round(x, 2) for x in size])
slots = mesh.get_editor_property('materials')
tags = [re.sub(r'_\d{3}$', '', str(s.get_editor_property('material_slot_name'))) for s in slots]
need(sorted(tags) == sorted(WORN), 'material slots are %s' % tags)
for i, tag in enumerate(tags):
    slots[i] = props(slots[i].copy(), material_slot_name=tag, material_interface=materials[tag])
props(mesh, materials=slots)
save(mesh)
ue.log('OUTERBRACER OK %d triangles, %d bones, bind pose within %.4f cm and %.4f degrees' % (count, len(got), far, turn))
