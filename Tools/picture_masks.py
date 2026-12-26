"""Pictures of the imported masks in Unreal, shut, half open and open, each on its wearer. Run by ImportMasks.ps1 -Pictures.

Writes Saved/Masks/*.png and one throwaway level inside /Game/Workshop/Escapement. Reads Oakum's own pieces, changes none of them.
"""
from pathlib import Path
import hashlib, unreal as ue
root = Path(__file__).resolve().parents[1]; out = root/'Saved/Masks'; out.mkdir(parents=True, exist_ok=True)
dest = '/Game/Workshop/Escapement'
ED = ue.get_editor_subsystem(ue.EditorAssetSubsystem); eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem); level = dest+'/L_MaskPictures'
assert levels.load_level(level) if ED.does_asset_exist(level) else levels.new_level(level), 'no level for the pictures'
world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()


def props(o, **kw):
    for k, v in kw.items(): o.set_editor_property(k, v)
    return o


def body(mesh, at=ue.Vector(0, 0, 0)):
    a = eas.spawn_actor_from_class(ue.SkeletalMeshActor, at); c = a.skeletal_mesh_component; c.set_skinned_asset_and_update(mesh)
    for m in c.get_materials():
        if m:
            for t in ue.MaterialEditingLibrary.get_material_used_textures(m.get_base_material()): t.set_editor_property('never_stream', True)
    return a, c


def oakum():
    """The pieces of his head and collar, without anything that covers the mouth."""
    found = {}
    for path in ED.list_assets('/Game/Workshop/Player', recursive=True, include_folder=False):
        name = path.split('/')[-1].split('.')[0]
        if name.startswith('SK_Rigger_') and any(k in name for k in ('Face', 'Hair', 'Brow', 'Eye', 'Lash', 'Body', 'Neck', 'Coat')) and not any(k in name for k in ('Hands', 'Hood', 'Mask')):
            if name not in found or '/OakumLeather/Live/' in path: found[name] = path
    ue.log('MASKS_OAKUM '+' '.join(sorted(found.values())))
    return [m for m in map(ED.load_asset, found.values()) if isinstance(m, ue.SkeletalMesh)]


sun = eas.spawn_actor_from_class(ue.DirectionalLight, ue.Vector(0, 0, 500), ue.Rotator(0, -40, -60)); sun.light_component.set_editor_property('intensity', 6.)
# The sky light gives nothing here, so two plain lights fill the dark side.
for yaw in (-130, 160): eas.spawn_actor_from_class(ue.DirectionalLight, ue.Vector(0, 0, 500), ue.Rotator(0, -20, yaw)).light_component.set_editor_property('intensity', 4.)
eas.spawn_actor_from_class(ue.SkyAtmosphere, ue.Vector(0, 0, 0))
sky = eas.spawn_actor_from_class(ue.SkyLight, ue.Vector(0, 0, 300)).light_component
# A live capture stays black in a commandlet, and steel with nothing to reflect looks black too: use the engine's own daylight picture.
day = '/Engine/MapTemplates/Sky/DaylightAmbientCubemap'
if ED.does_asset_exist(day): props(sky, source_type=ue.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP, cubemap=ED.load_asset(day), intensity=1.5); sky.recapture_sky()
else: ue.log_warning('MASKS_SKY no daylight picture: metal will look too dark'); sky.set_editor_property('real_time_capture', True)
cam = eas.spawn_actor_from_class(ue.SceneCapture2D, ue.Vector(0, 0, 0)); eye = cam.capture_component2d
film = ue.RenderingLibrary.create_render_target2d(world, 1280, 1280, ue.TextureRenderTargetFormat.RTF_RGBA8)
props(eye, texture_target=film, capture_source=ue.SceneCaptureSource.SCS_FINAL_COLOR_LDR, fov_angle=24., capture_every_frame=False)

for name, wearer in (('Blacktide_Oakum', oakum), ('Blacktide_Nerys', None), ('Escapement_Nerys', None)):
    actors = []; at = ue.Vector(0, 0, 0)
    try:
        for i, mesh in enumerate(oakum() if wearer else [ED.load_asset(dest+'/SK_Nerys')]):
            a, c = body(mesh); actors.append(a)
            joint = next((c.get_bone_name(b) for b in range(c.get_num_bones()) if str(c.get_bone_name(b)).lower() == 'head'), None)
            if joint and at.z == 0: at = c.get_socket_location(joint)
    except Exception as e: ue.log_warning(f'MASKS_WEARER {name}: {e!r}')
    clip = ED.load_asset(f'{dest}/A_{name}_Retract'); seen = set()
    ue.log(f'MASKS_AT {name}: {at.x:.2f} {at.y:.2f} {at.z:.2f}')
    for stage, share in (('shut', 0.), ('half', .45), ('open', 1.)):
        # A new mask for each stage: in a commandlet no frame passes, so a second pose on the same one never shows.
        a, c = body(ED.load_asset(dest+'/SK_'+name), at)
        c.override_animation_data(clip, False, False, clip.get_play_length()*share, 1.)
        assert abs(c.get_position()-clip.get_play_length()*share) < .01, f'{name} {stage}: the clip stands at {c.get_position():.2f}'
        # Blender's front (-Y) is +Y in Unreal.
        for view, side in (('front', 0.), ('side', 1.)):
            aim = at+ue.Vector(0, 5, 3); cam.set_actor_location(at+ue.Vector(75*side, 100 if side else 120, 8), False, False)
            cam.set_actor_rotation(ue.MathLibrary.find_look_at_rotation(cam.get_actor_location(), aim), False)
            ue.AutomationLibrary.finish_loading_before_screenshot()
            for _ in range(4): eye.capture_scene()
            png = f'{name}_{stage}_{view}.png'; ue.RenderingLibrary.export_render_target(world, film, str(out), png); seen.add(hashlib.sha256((out/png).read_bytes()).hexdigest())
        eas.destroy_actor(a)
    ue.log(f'MASKS_PICTURES {name}: {len(seen)} different pictures of 6')
    for a in actors: eas.destroy_actor(a)
ue.log('MASKS_OK pictures')
