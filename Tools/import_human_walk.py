"""Import Oakum's human walk, his weight-shifting stand or his human run to /OakumClockHelmet/Walk. Run Tools/ImportHumanWalk.ps1 -Fbx <file>

Nothing else is written: the old clips, their folder and Content/Models/*Stride.txt stay as they are (in some worktrees those
folders are links to the main checkout). The clip is checked against the old one before it is saved.
"""
import hashlib, os
import unreal

FBX = os.environ['TORRID_WALK_FBX'].replace('\\', '/')
DEST = '/OakumClockHelmet/Walk'
# The file's hash picks the clip: its name, the clip it stands beside, its length in frames.
CLIPS = {
    '49de630dff262795a7008c22ceb80d0b907dc6482bf665d51f60876512d86bcf': ('A_Rigger_Walk_Human', 'A_Rigger_Walk', 65),
    'a0381d26c3b5f7f21161930776549fd0246be9fd5c3d779caf2c3629e5d81e8d': ('A_Rigger_Stand_Shift', 'A_Rigger_Stand', 841),
    '9f29a5d6a4065275e7c43857f9607b00d2ce1e702b816957df16e5aadc95a75f': ('A_Rigger_Run_Human', 'A_Rigger_Sprint', 65),
}
eal = unreal.EditorAssetLibrary


def need(ok, text):
    if not ok:
        raise RuntimeError('HUMANWALK ' + text)


def setp(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


with open(FBX, 'rb') as f:
    SHA = hashlib.sha256(f.read()).hexdigest()
need(SHA in CLIPS, 'the FBX is not one this script was written for')
NAME, OLD, FRAMES = CLIPS[SHA]
OLD, TARGET = '/Game/Workshop/Player/OakumLeather/' + OLD, DEST + '/' + NAME
need(not eal.does_asset_exist(TARGET), TARGET + ' exists already; move it aside to import again')
old = unreal.load_asset(OLD)
need(isinstance(old, unreal.AnimSequence), 'cannot load ' + OLD)

options = setp(unreal.FbxImportUI(), automated_import_should_detect_type=False, import_as_skeletal=True, import_mesh=False,
               import_animations=True, create_physics_asset=False, import_materials=False, import_textures=False,
               override_full_name=True, mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION,
               skeleton=old.get_editor_property('skeleton'))
setp(options.get_editor_property('anim_sequence_import_data'), use_default_sample_rate=False, custom_sample_rate=60,
     remove_redundant_keys=False, import_bone_tracks=True, convert_scene=True, convert_scene_unit=True)
task = setp(unreal.AssetImportTask(), filename=FBX, destination_path=DEST, destination_name=NAME, factory=unreal.FbxFactory(),
            automated=True, replace_existing=False, save=False, options=options)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
new = unreal.load_asset(TARGET)
need(isinstance(new, unreal.AnimSequence), 'the import made no clip')
need(new.get_editor_property('skeleton') == old.get_editor_property('skeleton'), 'the clip has another skeleton')
LENGTH = (FRAMES - 1) / 60
need(abs(new.get_play_length() - LENGTH) < .002, 'the clip lasts %.4f s, not %.4f' % (new.get_play_length(), LENGTH))

# Bones keep their length: apart from the hips, every joint sits where the old clip has it. A wrong unit or axis shows here.
pose = getattr(unreal.AnimationLibrary, 'get_bone_pose_for_frame', None)
if pose:
    worst = 0.
    for side in 'LR':
        for bone in ('upper_', 'lower_', 'hand_', 'thigh_', 'shin_', 'foot_', 'toe_', 'digit1_1_', 'digit0_1_'):
            a, b = (pose(clip, bone + side, 0, False) for clip in (old, new))
            worst = max(worst, a.translation.distance(b.translation))
            need(abs(b.scale3d.x - a.scale3d.x) < .001, bone + side + ' has another scale')
    need(worst < .05, 'a joint is %.3f cm away from its place in the old clip' % worst)
    unreal.log('HUMANWALK joints within %.4f cm of the old clip' % worst)
else:
    unreal.log_warning('HUMANWALK joints not checked, this engine has no get_bone_pose_for_frame: look at the film')
need(eal.save_loaded_asset(new, False), 'cannot save ' + TARGET)
unreal.log('HUMANWALK OK %s %.4f s' % (TARGET, new.get_play_length()))
