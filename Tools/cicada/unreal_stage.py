"""Bring the cicada into Unreal, build its materials and film a test flight in a small project of its own.

UnrealEditor-Cmd <project> -run=pythonscript -script=... -AllowCommandletRendering, with CICADA_FBX set to
the export folder. Writes only to /Game/Cicada.
"""
import math, os, sys
from pathlib import Path
import unreal as ue

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "Tools"))
import materials as mat
from materials import ED, GRAPH, MP, TC, TOOLS, props, save, wire

FBX, DEST = Path(os.environ["CICADA_FBX"]), "/Game/Cicada"
mat.DEST, mat.ART = DEST, root / "Docs/Cicada/Model"
ED.make_directory(DEST)


def bring(name, skeleton=None):
    skin = skeleton is None
    o = props(ue.FbxImportUI(), automated_import_should_detect_type=False, import_as_skeletal=True, import_mesh=skin, import_animations=not skin,
              create_physics_asset=False, import_materials=False, import_textures=False, override_full_name=True,
              mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH if skin else ue.FBXImportType.FBXIT_ANIMATION)
    if skin:
        props(o.get_editor_property("skeletal_mesh_import_data"), import_morph_targets=False, use_t0_as_ref_pose=False, convert_scene=True, convert_scene_unit=True,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    else:
        props(o, skeleton=skeleton)
        props(o.get_editor_property("anim_sequence_import_data"), import_bone_tracks=True, convert_scene=True, convert_scene_unit=True, remove_redundant_keys=False)
    job = props(ue.AssetImportTask(), filename=(FBX / (name + ".fbx")).as_posix(), destination_path=DEST, destination_name=name, factory=ue.FbxFactory(),
                automated=True, replace_existing=True, save=True, options=o)
    TOOLS.import_asset_tasks([job])
    got = ED.load_asset(f"{DEST}/{name}")
    assert got, name
    return got


def skins():
    maps = {k: mat.texture(f"T_Cicada_{k}.jpg", c) for k, c in (("B", TC.TC_BC7), ("N", TC.TC_NORMALMAP), ("ORM", TC.TC_MASKS))}
    for k, t in maps.items():
        props(t, srgb=k == "B", flip_green_channel=k == "N", max_texture_size=4096)      # Blender's green points the other way
        save(t)
    out = {}
    for name in ("M_Cicada", "M_CicadaWing"):
        m = mat.Material(name)
        b, n, o = (m.node("TextureSample", -1200, y, texture=maps[k]) for k, y in (("B", -400), ("N", 0), ("ORM", 400)))
        props(n, sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_NORMAL); props(o, sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
        metal = m.channel(o, -900, 500, "b")
        m.outputs = {MP.MP_BASE_COLOR: b, MP.MP_NORMAL: n, MP.MP_ROUGHNESS: m.channel(o, -900, 380, "g"), MP.MP_METALLIC: metal}
        if name == "M_CicadaWing":      # panes are bright and not metal; lead and brass stay solid
            props(m.asset, blend_mode=ue.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
            grey = m.node("Desaturation", -900, -500); wire(b, grey); wire(m.node("Constant", -1050, -430, r=1.), grey, "Fraction")
            pane = m.node("SmoothStep", -600, -500, const_min=.16, const_max=.34)
            wire(m.channel(grey, -760, -500, "r"), pane, "Value")
            see = m.binary("Multiply", -450, -500, pane, .70)
            solid = m.node("OneMinus", -300, -500); wire(see, solid)
            m.outputs[MP.MP_OPACITY] = m.binary("Max", -150, -500, solid, metal)
        props(m.asset, used_with_skeletal_mesh=True)
        m.commit(); out[name] = m.asset
    # Glass in Unreal looks milky unless its own colour is nearly black
    for name, tint, solid, rough, glow in (("AmberGlass", (.16, .06, .01), .13, .05, 0), ("Water", (.42, .13, .01), .55, .04, .10), ("ClearGlass", (.012, .02, .02), .05, .04, 0), ("Honey", (.8, .27, .02), 1, .08, .35)):
        m = mat.Material("M_Cicada_" + name)
        if solid < 1:
            props(m.asset, blend_mode=ue.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        c = m.rgb(-600, 0, tint)
        rim = m.node("Fresnel", -600, 300, exponent=3., base_reflect_fraction=.02)
        m.outputs = {MP.MP_BASE_COLOR: c, MP.MP_ROUGHNESS: m.node("Constant", -400, 150, r=rough), MP.MP_SPECULAR: m.node("Constant", -400, 220, r=.8),
                     MP.MP_EMISSIVE_COLOR: m.binary("Multiply", -300, 60, c, glow)}
        if solid < 1:
            m.outputs[MP.MP_OPACITY] = m.node("Saturate", -100, 300)
            wire(m.binary("Add", -250, 300, m.binary("Multiply", -420, 300, rim, .5), solid), m.outputs[MP.MP_OPACITY])
        props(m.asset, used_with_skeletal_mesh=True)
        m.commit(); out["M_Cicada_" + name] = m.asset
    return out


def dress(mesh, skin):
    slots = []
    for s in mesh.get_editor_property("materials"):
        name = str(s.get_editor_property("imported_material_slot_name"))
        slots.append(props(s.copy(), material_interface=skin[name]))
    mesh.set_editor_property("materials", slots)
    for s in mesh.get_editor_property("materials"):      # what Unreal kept, not what was asked for
        assert s.get_editor_property("material_interface") == skin[str(s.get_editor_property("imported_material_slot_name"))]
    save(mesh)
    b = mesh.get_bounds().box_extent
    ue.log(f"CICADA_MESH slots {len(slots)} size {b.x*2:.1f} {b.y*2:.1f} {b.z*2:.1f} cm")


mesh = bring("SK_Cicada")
skeleton = mesh.get_editor_property("skeleton")
save(skeleton); save(mesh)
clips = {k: bring("A_Cicada_" + k, skeleton) for k in ("Fly", "Sing")}
dress(mesh, skins())
for k, c in clips.items():
    ue.log(f"CICADA_CLIP {k} {c.get_play_length():.3f} s")

# ---- a small set: a steam main to stand on, a floor, and warm evening light ----
level = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
level.new_level(DEST + "/Flight")
R, Vec = ue.Rotator, ue.Vector


def spawn(kind, at=(0, 0, 0), turn=(0, 0, 0), **more):
    a = actors.spawn_actor_from_class(kind, Vec(*at), R(roll=turn[0], pitch=turn[1], yaw=turn[2]))
    return a


def lump(path, at, turn, size, skin):
    a = spawn(ue.StaticMeshActor, at, turn)
    c = a.static_mesh_component
    c.set_static_mesh(ED.load_asset("/Engine/BasicShapes/" + path)); a.set_actor_scale3d(Vec(*size)); c.set_material(0, skin)
    return a


def plain(name, colour, rough, metal):
    m = mat.Material(name)
    m.outputs = {MP.MP_BASE_COLOR: m.rgb(-400, 0, colour), MP.MP_ROUGHNESS: m.node("Constant", -400, 200, r=rough), MP.MP_METALLIC: m.node("Constant", -400, 300, r=metal)}
    m.commit()
    return m.asset


iron, stone, copper = plain("M_Iron", (.05, .05, .055), .45, 1.), plain("M_Stone", (.045, .04, .036), .8, 0.), plain("M_Copper", (.36, .15, .08), .5, 1.)
FEET = -73      # how far the claws sit under the body's own middle
MAIN = 210       # radius of the steam main
lump("Cylinder", (0, 0, 0), (0, 90, 0), (MAIN / 50, MAIN / 50, 60), copper)      # lies along X
for x in (-700, 420):
    lump("Cylinder", (x, 0, 0), (0, 90, 0), (MAIN / 50 * 1.22, MAIN / 50 * 1.22, .5), iron)
    for k in range(12):
        a = math.tau * k / 12
        lump("Sphere", (x + 28, math.cos(a) * MAIN * 1.12, math.sin(a) * MAIN * 1.12), (0, 0, 0), (.3, .3, .3), iron)
lump("Plane", (0, 0, -620), (0, 0, 0), (200, 200, 1), stone)
lump("Cylinder", (-300, 900, 0), (0, 0, 0), (2.4, 2.4, 40), iron)
lump("Cylinder", (900, 1300, 0), (0, 0, 0), (3.2, 3.2, 40), iron)
lump("Cylinder", (0, 1500, 500), (0, 90, 0), (1.6, 1.6, 60), copper)
sun = spawn(ue.DirectionalLight, turn=(0, -28, 118)).get_component_by_class(ue.DirectionalLightComponent)
props(sun, intensity=5.5, light_color=ue.Color(r=255, g=214, b=190), atmosphere_sun_light=True, light_source_angle=2.)
spawn(ue.SkyAtmosphere)
sky = spawn(ue.SkyLight).get_component_by_class(ue.SkyLightComponent); props(sky, real_time_capture=True, intensity=1.3)
fog = spawn(ue.ExponentialHeightFog, (0, 0, -300)).get_component_by_class(ue.ExponentialHeightFogComponent); props(fog, fog_density=.03)
for at, power, tint in (((350, -420, 730), 260, (255, 236, 205)), ((-420, -500, 360), 90, (150, 190, 255))):
    c = spawn(ue.RectLight, at, (0, *((lambda d: (math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), math.degrees(math.atan2(d[1], d[0]))))([-at[0], -at[1], 280 - at[2]]))))
    props(c.get_component_by_class(ue.RectLightComponent), intensity=float(power), intensity_units=ue.LightUnits.CANDELAS, light_color=ue.Color(r=tint[0], g=tint[1], b=tint[2]), source_width=300., source_height=200., attenuation_radius=4000.)
post = spawn(ue.PostProcessVolume); props(post, unbound=True)
s = post.get_editor_property("settings")
for k, v in (("auto_exposure_method", ue.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_bias", 10.2), ("motion_blur_amount", .5), ("bloom_intensity", .5), ("vignette_intensity", .35), ("auto_exposure_apply_physical_camera_exposure", False)):
    s.set_editor_property("override_" + k, True); s.set_editor_property(k, v)
s.set_editor_property("auto_exposure_bias", .6)
post.set_editor_property("settings", s)

bug = spawn(ue.SkeletalMeshActor); bug.set_actor_label("Cicada")
bug.skeletal_mesh_component.set_skinned_asset_and_update(mesh)
eye = spawn(ue.CineCameraActor); eye.set_actor_label("Camera")

# ---- the flight ----
FPS, REST, FLY, LAND = 60, 150, 480, 90
TOTAL = REST + FLY + LAND
perch = (0., 0., MAIN - FEET - 15)
soft = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(max((x - a) / (b - a), 0), 1))


def path(f):
    """Lift off, one wide loop with a climb and a dip, and back to the same spot."""
    u = min(max((f - REST) / FLY, 0), 1)
    g = u + .06 * math.sin(math.tau * u + math.pi)      # slower at both ends
    a = math.tau * soft(0, 1, u) * .5 + math.tau * g * .5
    x, y = 520 * math.sin(a), 330 * (1 - math.cos(a)) * .8
    z = perch[2] + 150 * soft(0, .16, u) * soft(0, .20, 1 - u) + 90 * math.sin(2 * a) * soft(.1, .3, u) * soft(.1, .3, 1 - u)
    return x, y, z


def facing(f):
    a, b, c = path(f - 3), path(f + 3), path(f + 14)
    v = [q - p for p, q in zip(a, b)]
    speed = math.hypot(v[0], v[1])
    go = soft(2, 10, speed)
    yaw = math.degrees(math.atan2(v[1], v[0])) if speed > .5 else (0 if f < REST + FLY / 2 else 360)
    if f > REST + 40 and yaw < -1:
        yaw += 360
    if f > REST + FLY * .7 and yaw < 90:
        yaw += 360
    ahead = math.degrees(math.atan2(c[1] - b[1], c[0] - b[0]))
    swing = (ahead - yaw + 180) % 360 - 180 if speed > 2 else 0
    pitch = math.degrees(math.atan2(v[2], max(speed, 8))) * .5 + 9 * go
    return max(min(swing * 1.6, 40), -40) * go, pitch * soft(0, 12, f - REST) * soft(0, 20, REST + FLY - f), yaw


seq = TOOLS.create_asset("Seq_Flight", DEST, ue.LevelSequence, ue.LevelSequenceFactoryNew())
seq.set_display_rate(ue.FrameRate(FPS, 1)); seq.set_playback_start(0); seq.set_playback_end(TOTAL)
F = ue.FrameNumber


def move(actor, rule, start=0, stop=TOTAL, step=2):
    track = seq.add_possessable(actor).add_track(ue.MovieScene3DTransformTrack) if not isinstance(actor, ue.MovieSceneBindingProxy) else actor.add_track(ue.MovieScene3DTransformTrack)
    section = track.add_section(); section.set_range(0, TOTAL)
    channels = section.get_all_channels()
    for f in range(start, stop + 1, step):
        for c, v in zip(channels, rule(f)):
            c.add_key(F(f), float(v))


hold = seq.add_possessable(bug)
move(hold, lambda f: (*path(f), *facing(f), 1, 1, 1))
line = seq.add_possessable(bug.skeletal_mesh_component).add_track(ue.MovieSceneSkeletalAnimationTrack)
for clip, a, b, rate, ease_in, ease_out in (("Sing", 0, REST + 14, 1.0, 0, 26), ("Fly", REST - 12, REST + FLY + 14, 8.0, 26, 26), ("Sing", REST + FLY - 12, TOTAL, 1.0, 26, 0)):
    s = line.add_section(); s.set_range(a, b)
    p = s.get_editor_property("params"); p.set_editor_property("animation", clips[clip])
    try:
        p.set_editor_property("play_rate", ue.MovieSceneTimeWarpVariant()); r = p.get_editor_property("play_rate"); r.set_fixed_play_rate(rate); p.set_editor_property("play_rate", r)
    except Exception as e:
        ue.log_warning(f"CICADA_RATE {e}"); p.set_editor_property("play_rate", rate)
    s.set_editor_property("params", p)
    s.set_ease_in_duration(ease_in) if hasattr(s, "set_ease_in_duration") else None
    s.set_ease_out_duration(ease_out) if hasattr(s, "set_ease_out_duration") else None


def watch(f):
    """Close on the perch, then a wider view that keeps the insect framed."""
    x, y, z = path(f)
    near = 1 - soft(REST - 10, REST + 90, f) * (1 - soft(REST + FLY - 130, REST + FLY + 10, f))
    cx, cy, cz = 330 + (x * .45 + 60) * (1 - near), -430 + (y * .55 - 190) * (1 - near), perch[2] + 60 + 90 * (1 - near) + 12 * math.sin(f * .01)
    k = .92 + .08 * near
    tx, ty, tz = x * k, y * k, perch[2] + (z - perch[2]) * k
    d = (tx - cx, ty - cy, tz - cz)
    return cx, cy, cz, 0, math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), math.degrees(math.atan2(d[1], d[0])), 1, 1, 1


view = seq.add_possessable(eye)
move(view, watch)
lens = eye.get_cine_camera_component()
props(lens, current_focal_length=30., current_aperture=16.)
lens.set_editor_property("focus_settings", props(lens.get_editor_property("focus_settings"), focus_method=ue.CameraFocusMethod.DISABLE))
cuts = seq.add_track(ue.MovieSceneCameraCutTrack).add_section(); cuts.set_range(0, TOTAL)
cuts.set_camera_binding_id(seq.get_binding_id(view))
save(seq); level.save_current_level()

q = TOOLS.create_asset("Film", DEST, ue.MoviePipelinePrimaryConfig, None)
o = q.find_or_add_setting_by_class(ue.MoviePipelineOutputSetting)
props(o, output_directory=ue.DirectoryPath(os.environ["CICADA_OUT"]), file_name_format="f{frame_number}", output_resolution=ue.IntPoint(1280, 720), zero_pad_frame_numbers=4, override_existing_output=True)
q.find_or_add_setting_by_class(ue.MoviePipelineDeferredPassBase)
q.find_or_add_setting_by_class(ue.MoviePipelineImageSequenceOutput_PNG)
aa = q.find_or_add_setting_by_class(ue.MoviePipelineAntiAliasingSetting); props(aa, spatial_sample_count=1, temporal_sample_count=4, engine_warm_up_count=90, render_warm_up_count=60)
save(q)
ue.log("CICADA_STAGE_OK")
