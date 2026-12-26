"""Import the story people's captured movement to the plugin StoryMotion. Run Tools/ImportStoryClips.ps1 -Folder <folder>

Nine clips for Sef and Mara (made by Tools/human_motion/story_walk.py, story_stand.py and story_fbx.py) and SK_EX_Mara_Hands, a copy
of SK_EX_Mara whose gloves no longer follow her thighs. Nothing of the game's own is changed. What is there already is kept, so a
stopped run can be repeated; only the two clips in AGAIN replace their first version. The game uses them unless -LegacyStory is given
(Source/Torrid/StoryMotion.inl).

To restore: neither the clip files nor what is made of them is in git. The nine files are StoryClips_2.zip in the project's shared
folder human-motion/story-for-unreal, and can be made again with the scripts named above. Unpack it and run this script: it knows
each file by its SHA-256 and makes SK_EX_Mara_Hands from the game's own SK_EX_Mara.
"""
import hashlib, os
import unreal

FOLDER = os.environ['TORRID_STORY_FBX'].replace('\\', '/').rstrip('/')
GAIT, DEST = '/Game/Workshop/Motion/Editions/Gait/', '/StoryMotion'
# Clip: the file's hash, the clip whose joints it must match, its frames at 60 a second (the last is the first again).
CLIPS = {
    'A_EX_Mara_human_walk': ('a86720baef6bc5e22e56debd1ff72414a570348e31a64e2926525e35582e598e', 'A_EX_Mara_hurry', 65),
    'A_EX_Mara_human_pull': ('9356ca94d00c8467be9b6e28a4bcfadeb296a8b49c07e23a5be2ee195eedce34', 'A_EX_Mara_hurry', 65),
    'A_EX_Mara_human_carry': ('0b638f103a08ac523e666e1a1cd61d2164f2a02c8300605d7ecdfaa764f0ee71', 'A_EX_Mara_hurry', 71),
    'A_EX_Mara_human_wait_pull': ('e4f5c449197e6befe9ccf63b4427d8167e06fb0c49187c0a1956fffcabda16df', 'A_EX_Mara_indicate', 409),
    'A_EX_Mara_human_wait_carry': ('d491c583645be25ede7d6634790cf1f031768fb70fa8849aa4ca85ec68b1d9b3', 'A_EX_Mara_indicate', 409),
    'A_EX_Mara_human_stand_a': ('1f2569fb76b92975d0edf4d5f3a197c94b9b47de734ab0891a50c50a89983f20', 'A_EX_Mara_indicate', 841),
    'A_EX_Mara_human_stand_b': ('ca3805ee46e91f6a57f337df3a94802d2288fff54e07a41d637d25b3de1e3de1', 'A_EX_Mara_indicate', 403),
    'A_EX_Sef_human_stand_a': ('7930d00b0963cf548930cd3c32d5d297ff6855010ba040915fde4de860e7242a', 'A_EX_Sef_idle', 841),
    'A_EX_Sef_human_stand_b': ('172079d0be2d11a104bd5c616aa5aeaff8794d04ac88b77b3b891df83f2b0fe8', 'A_EX_Sef_idle', 403),
}
# Imported once before with her cuffs in the ice (no mark then): a copy without the new file's mark is replaced. All others are kept.
AGAIN, MARK = ('A_EX_Mara_human_carry', 'A_EX_Mara_human_wait_carry'), 'StoryClipFile'
BODY, HANDS = GAIT + 'SK_EX_Mara', DEST + '/SK_EX_Mara_Hands'
CHANGED = 7348    # points of SK_EX_Mara the rule changes in Blender (story_rig.py)
eal = unreal.EditorAssetLibrary


def need(ok, text):
    if not ok:
        raise RuntimeError('STORYCLIPS ' + text)


def setp(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


# Some worktrees link Content to the main checkout, and an import there would write into the main game. So the clips go to a plugin
# of their own, and its real path, with every link on the way resolved, must lie in this checkout.
root = os.path.realpath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
there = os.path.realpath(os.path.join(root, 'Plugins', 'StoryMotion', 'Content'))
need(os.path.normcase(there).startswith(os.path.normcase(root) + os.sep), 'the target folder is a link out of this checkout: ' + there)


def present(path):
    """The asset if it is there. The file on disk decides: a commandlet's asset registry may not have looked at the plugin yet."""
    if not eal.does_asset_exist(path) and not os.path.exists(os.path.join(there, path.rsplit('/', 1)[1] + '.uasset')):
        return None
    asset = unreal.load_asset(path)
    need(asset is not None, path + ' is there but cannot be loaded')
    return asset


def clip(name, sha, like, frames):
    target = DEST + '/' + name
    before = present(target)
    if before and (name not in AGAIN or eal.get_metadata_tag(before, MARK) == sha):
        unreal.log('STORYCLIPS kept ' + name)
        return
    path = FOLDER + '/' + name + '.fbx'
    with open(path, 'rb') as f:
        need(hashlib.sha256(f.read()).hexdigest() == sha, path + ' is not the file this script was written for')
    old = unreal.load_asset(GAIT + like)
    need(isinstance(old, unreal.AnimSequence), 'cannot load ' + GAIT + like)
    pose, was = getattr(unreal.AnimationLibrary, 'get_bone_pose_for_frame', None), None
    if before and pose:
        was = pose(before, 'hand_R', 0, False).rotation
    options = setp(unreal.FbxImportUI(), automated_import_should_detect_type=False, import_as_skeletal=True, import_mesh=False,
                   import_animations=True, create_physics_asset=False, import_materials=False, import_textures=False,
                   override_full_name=True, mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION,
                   skeleton=old.get_editor_property('skeleton'))
    setp(options.get_editor_property('anim_sequence_import_data'), use_default_sample_rate=False, custom_sample_rate=60,
         remove_redundant_keys=False, import_bone_tracks=True, convert_scene=True, convert_scene_unit=True)
    task = setp(unreal.AssetImportTask(), filename=path, destination_path=DEST, destination_name=name, factory=unreal.FbxFactory(),
                automated=True, replace_existing=bool(before), save=False, options=options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    new = unreal.load_asset(target)
    need(isinstance(new, unreal.AnimSequence), name + ': the import made no clip')
    need(new.get_editor_property('skeleton') == old.get_editor_property('skeleton'), name + ' has another skeleton')
    length = (frames - 1) / 60
    need(abs(new.get_play_length() - length) < .002, '%s lasts %.4f s, not %.4f' % (name, new.get_play_length(), length))
    # Bones keep their length: apart from the hips, every joint sits where the old clip has it. A wrong unit or axis shows here.
    worst = 0.
    if pose:
        for bone in ('spine', 'chest', 'head') + tuple(b + s for s in '_L _R'.split() for b in ('upper', 'lower', 'hand', 'thigh', 'shin', 'foot', 'digit1_1')):
            a, b = (pose(c, bone, 0, False) for c in (old, new))
            worst = max(worst, a.translation.distance(b.translation))
            need(abs(b.scale3d.x - a.scale3d.x) < .001, name + ': ' + bone + ' has another scale')
        need(worst < .05, '%s: a joint is %.3f cm away from its place in the old clip' % (name, worst))
    else:
        unreal.log_warning('STORYCLIPS joints not checked, this engine has no get_bone_pose_for_frame: look at the film')
    if was is not None:
        now = pose(new, 'hand_R', 0, False).rotation
        need(abs(was.x * now.x + was.y * now.y + was.z * now.z + was.w * now.w) < .9999, name + ': the old movement is still in it')
    eal.set_metadata_tag(new, MARK, sha)
    need(eal.save_loaded_asset(new, False), 'cannot save ' + target)
    unreal.log('STORYCLIPS %s%s %.4f s, joints %s' % ('replaced ' if before else '', name, new.get_play_length(), 'within %.4f cm' % worst if pose else 'not checked'))


def free(weights):
    """The rule of story_rig.free_hands: a point that follows the arm by two fifths or more follows only the arm."""
    w = {str(k): float(v) for k, v in weights.items() if v > 0}
    whole = sum(w.values())
    if not whole or sum(v for k, v in w.items() if k.startswith(('upper', 'lower', 'hand', 'digit'))) / whole < .4:
        return None
    left = {k: v for k, v in w.items() if not k.startswith(('pelvis', 'thigh', 'shin', 'foot'))}
    if len(left) == len(w):
        return None
    part = sum(left.values())
    return {unreal.Name(k): v / part for k, v in left.items()}


def hands():
    if present(HANDS):
        unreal.log('STORYCLIPS kept SK_EX_Mara_Hands')
        return
    need(hasattr(unreal, 'SkinWeightModifier'), 'this editor has no SkinWeightModifier (plugin MeshModelingToolset)')
    old = unreal.load_asset(BODY)
    need(isinstance(old, unreal.SkeletalMesh), 'cannot load ' + BODY)
    new = eal.duplicate_asset(BODY, HANDS)
    need(isinstance(new, unreal.SkeletalMesh), 'cannot copy ' + BODY)
    edit = unreal.SkinWeightModifier()
    need(edit.set_skeletal_mesh(new), 'cannot read the weights of the copy')
    points, changed = edit.get_num_vertices(), 0
    for i in range(points):
        w = free(edit.get_vertex_weights(i))
        if w:
            need(edit.set_vertex_weights(i, w, True), 'cannot set point %d' % i)
            changed += 1
    # A few points near two fifths may fall the other way after the engine's rounding.
    need(abs(changed - CHANGED) <= .05 * CHANGED, '%d of %d points changed, about %d expected' % (changed, points, CHANGED))
    need(edit.commit_weights_to_skeletal_mesh(), 'the new weights were not taken')
    again = unreal.SkinWeightModifier()
    need(again.set_skeletal_mesh(new) and again.get_num_vertices() == points, 'the copy has other points now')
    left = sum(1 for i in range(points) if free({k: v for k, v in again.get_vertex_weights(i).items() if v > .01}))
    need(left == 0, '%d points still follow the legs' % left)
    # The lighter versions of the mesh are made from the first, so they are made again.
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    lods = sub.get_lod_count(old)
    if lods > 1:
        need(sub.regenerate_lod(new, new_lod_count=lods, regenerate_even_if_imported=True, generate_base_lod=False), 'cannot make the lighter versions')
    need(sub.get_lod_count(new) == lods and sub.get_num_verts(new, 0) > 0, 'the lighter versions are not there')
    need(new.get_editor_property('skeleton') == old.get_editor_property('skeleton'), 'the copy has another skeleton')
    need(eal.save_loaded_asset(new, False), 'cannot save ' + HANDS)
    unreal.log('STORYCLIPS SK_EX_Mara_Hands %d of %d points freed, %d levels of detail' % (changed, points, lods))


unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([DEST], True)
need(eal.does_directory_exist(DEST), 'the plugin StoryMotion is not mounted')
for name, (sha, like, frames) in CLIPS.items():
    clip(name, sha, like, frames)
try:
    hands()
except Exception:
    # Never leave a half made copy for the next run to keep. It is not saved yet, so only this session has it.
    unreal.log_error('STORYCLIPS SK_EX_Mara_Hands was not made')
    raise
unreal.log('STORYCLIPS OK')
