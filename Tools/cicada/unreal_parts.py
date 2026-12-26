"""Import the cicada into Unreal: textures, six materials, the rigged mesh with its lighter levels, and three clips.

Used by unreal_stage.py for the test flight and by import_cicada.py for the game.
"""
import sys
from pathlib import Path
import unreal as ue

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "Tools"))
import materials as mat
from materials import ED, GRAPH, MP, TC, TOOLS, props, save, wire

FBX = root / "Docs/Cicada/Model"
DEST = ""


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


def asked(switch):
    """True if the import was started with this switch, such as -WingLate."""
    return f" -{switch.lower()} " in f" {ue.SystemLibrary.get_command_line().lower()} "


def wings():
    """Draw the wing material again and touch nothing else, so that a change to it can be tried alone."""
    global DEST
    DEST = mat.DEST = "/Game/Workshop/Cicada"
    maps = {k: ED.load_asset(f"{DEST}/T_Cicada_{k}") for k in ("B", "N", "ORM")}
    assert all(isinstance(t, ue.Texture2D) for t in maps.values()), "Import the whole cicada first"
    skins(maps)
    ue.log("CICADA_IMPORT_OK wings only")


def skins(ready=None):
    """All six materials, or only the wing's when its textures are ready."""
    maps = ready or {}
    for k, c in () if ready else (("B", TC.TC_BC7), ("N", TC.TC_NORMALMAP), ("ORM", TC.TC_MASKS)):      # always read again, so a redrawn atlas gets in
        TOOLS.import_asset_tasks([props(ue.AssetImportTask(), filename=(FBX / f"T_Cicada_{k}.jpg").as_posix(), destination_path=DEST, factory=ue.TextureFactory(),
                                        automated=True, save=False, replace_existing=True)])
        t = maps[k] = ED.load_asset(f"{DEST}/T_Cicada_{k}")
        assert isinstance(t, ue.Texture2D), k
        props(t, compression_settings=c, srgb=k == "B", flip_green_channel=k == "N", max_texture_size=4096)      # Blender's green points the other way
        save(t)
    out = {}
    for name in ("M_CicadaWing",) if ready else ("M_Cicada", "M_CicadaWing"):
        m = mat.Material(name)
        b, n, o = (m.node("TextureSample", -1200, y, texture=maps[k]) for k, y in (("B", -400), ("N", 0), ("ORM", 400)))
        props(n, sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_NORMAL); props(o, sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
        metal = m.channel(o, -900, 500, "b")
        m.outputs = {MP.MP_BASE_COLOR: b, MP.MP_NORMAL: n, MP.MP_ROUGHNESS: m.channel(o, -900, 380, "g"), MP.MP_METALLIC: metal}
        if name == "M_CicadaWing":
            late = asked("WingLate")      # after the upscaler (TSR), which breaks a fast wing into dots
            # panes are bright and not metal; lead and brass stay solid
            props(m.asset, blend_mode=ue.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING,
                  # In the usual pass a beating wing dissolves unless it reports its motion. In the late pass it must not:
                  # the wing is no longer in the picture that the upscaler moves.
                  output_translucent_velocity=not late,
                  translucency_pass=ue.MaterialTranslucencyPass.MTP_AFTER_MOTION_BLUR if late else ue.MaterialTranslucencyPass.MTP_AFTER_DOF)
            # A pixel below the clip value reports no motion. Clear panes are .30, so at Unreal's own .3333 they report none.
            props(m.asset, opacity_mask_clip_value=.05 if asked("WingClip") else .3333)
            # 0 is clear glass. The gun test sets 1: a fuller pane with lamplight in it, so that a target can be seen.
            lit = m.node("ScalarParameter", -760, -650, parameter_name="Lit", default_value=0., use_custom_primitive_data=True, primitive_data_index=0)
            grey = m.node("Desaturation", -900, -500); wire(b, grey); wire(m.node("Constant", -1050, -430, r=1.), grey, "Fraction")
            pane = m.node("SmoothStep", -600, -500, const_min=.16, const_max=.34)
            wire(m.channel(grey, -760, -500, "r"), pane, "Value")
            clear = m.node("LinearInterpolate", -600, -650, const_a=.70, const_b=.22); wire(lit, clear, "Alpha")
            see = m.binary("Multiply", -450, -500, pane, clear)
            m.outputs[MP.MP_EMISSIVE_COLOR] = m.binary("Multiply", -150, -800, m.binary("Multiply", -300, -800, m.rgb(-600, -850, (.42, .20, .05)), pane), lit)
            solid = m.node("OneMinus", -300, -500); wire(see, solid)
            opacity = m.binary("Max", -150, -500, solid, metal)
            if late:      # Unreal does not hide this pass behind anything, so fade out within 2 cm behind whatever stands in front
                gap = m.binary("Subtract", -450, -250, m.node("SceneDepth", -650, -280), m.node("PixelDepth", -650, -180))
                front = m.node("Saturate", -200, -250); wire(m.binary("Add", -260, -250, m.binary("Multiply", -350, -250, gap, .5), 1.), front)
                opacity = m.binary("Multiply", 0, -500, opacity, front)
            m.outputs[MP.MP_OPACITY] = opacity
        props(m.asset, used_with_skeletal_mesh=True)
        m.commit(); out[name] = m.asset
    if ready:
        return out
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


def cicada(dest):
    """Import everything into dest and check what Unreal kept."""
    global DEST
    DEST = mat.DEST = dest
    mat.ART = FBX
    ED.make_directory(dest)
    mesh = bring("SK_Cicada")
    skeleton = mesh.get_editor_property("skeleton")
    save(skeleton); save(mesh)
    clips = {k: bring("A_Cicada_" + k, skeleton) for k in ("Fly", "Sing", "Spread")}
    dress(mesh, skins())
    tool = ue.SkeletalMeshEditorSubsystem
    for n in (1, 2, 3):
        got = tool.import_lod(mesh, n, (FBX / f"SK_Cicada_LOD{n}.fbx").as_posix())
        assert got == n, f"level {n} came back as {got}"
    assert tool.get_lod_count(mesh) == 4
    slots = [str(s.get_editor_property("imported_material_slot_name")) for s in mesh.get_editor_property("materials")]
    assert len(slots) == 6, slots      # a lighter level must reuse the slots, not add its own
    save(mesh)
    for k, seconds in (("Fly", 1), ("Sing", 4), ("Spread", .5)):
        assert abs(clips[k].get_play_length() - seconds) < .01, (k, clips[k].get_play_length())
    ue.log("CICADA_IMPORT_OK vertices " + str([ue.get_editor_subsystem(tool).get_num_verts(mesh, n) for n in range(4)]))
    return mesh, clips
