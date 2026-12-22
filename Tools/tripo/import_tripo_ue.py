"""UE 5.9 import test for a Tripo GLB/FBX pair (Tripo readiness trial).

Run: Tools/tripo/ImportTripoTest.ps1 (UnrealEditor-Cmd -run=pythonscript, legacy FBX importer like the
other Tools/import_*.py scripts; GLB goes through the Interchange glTF importer).
Writes only under /Game/Workshop/TripoTest. Logs TRIPO_* lines and ends with TRIPO_UE_OK.

Fix applied on the *_Fixed imports: uniform scale so the prop is TARGET_HEIGHT_CM tall
(Tripo normalises the longest side to 1 m) and a yaw so the yoke spans Y, i.e. the broadside faces +X
(UE forward), matching our other props.
"""
import unreal as ue
import json, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'Saved' / 'TripoTest' / 'ue'
OUT = ROOT / 'Saved' / 'TripoTest' / 'ue'
DEST = '/Game/Workshop/TripoTest'
TARGET_HEIGHT_CM = 90.0
ED = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
GRAPH = ue.MaterialEditingLibrary
report = {}


def log(tag, data):
    ue.log('TRIPO_%s %s' % (tag, json.dumps(data, default=str)))


def props(obj, **kw):
    for k, v in kw.items():
        obj.set_editor_property(k, v)
    return obj


def measure(mesh):
    box = mesh.get_bounding_box()
    mn, mx = box.min, box.max
    size = [round(mx.x - mn.x, 2), round(mx.y - mn.y, 2), round(mx.z - mn.z, 2)]
    mats = []
    for s in mesh.get_editor_property('static_materials'):
        mi = s.get_editor_property('material_interface')
        entry = {'slot': str(s.get_editor_property('material_slot_name')),
                 'material': mi.get_path_name() if mi else None, 'textures': {}}
        if isinstance(mi, ue.MaterialInstanceConstant):
            for p in mi.get_editor_property('texture_parameter_values'):
                tex = p.get_editor_property('parameter_value')
                name = str(p.get_editor_property('parameter_info').get_editor_property('name'))
                entry['textures'][name] = tex.get_name() if tex else None
            parent = mi.get_editor_property('parent')
            entry['parent'] = parent.get_path_name() if parent else None
        elif isinstance(mi, ue.Material):
            entry['textures'] = {t.get_name(): 'used' for t in GRAPH.get_material_used_textures(mi)}
        mats.append(entry)
    tris = mesh.get_num_triangles(0) if hasattr(mesh, 'get_num_triangles') else None
    return {'tris': tris, 'size_cm': size, 'materials': mats}


def find_meshes(folder):
    out = []
    for p in ED.list_assets(folder, recursive=True, include_folder=False):
        a = ED.load_asset(p)
        if isinstance(a, ue.StaticMesh):
            out.append(a)
    return out


def fbx_import(name, scale=1.0, yaw=0.0):
    folder = DEST + '/' + name
    if ED.does_directory_exist(folder):
        ED.delete_directory(folder)
    ED.make_directory(folder)
    opt = ue.FbxImportUI()
    props(opt, automated_import_should_detect_type=False, import_as_skeletal=False, import_mesh=True,
          import_materials=True, import_textures=True, import_animations=False,
          mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH)
    sm = opt.get_editor_property('static_mesh_import_data')
    props(sm, combine_meshes=True, convert_scene=True, convert_scene_unit=True,
          import_uniform_scale=scale, import_rotation=ue.Rotator(0.0, 0.0, yaw),
          generate_lightmap_u_vs=False, auto_generate_collision=False)
    job = props(ue.AssetImportTask(), filename=str(SRC / 'bell_r2a.fbx'), destination_path=folder,
                destination_name='SM_Bell_' + name, factory=ue.FbxFactory(), automated=True,
                replace_existing=True, save=True, options=opt)
    TOOLS.import_asset_tasks([job])
    meshes = [o for o in job.get_objects() if isinstance(o, ue.StaticMesh)] or find_meshes(folder)
    return meshes


def wire_metallic(meshes, folder):
    """Legacy FBX import wires base/normal/roughness but drops Tripo's metallic map: connect it."""
    tex = None
    for p in ED.list_assets(folder, recursive=True, include_folder=False):
        a = ED.load_asset(p)
        if isinstance(a, ue.Texture2D) and 'metal' in a.get_name().lower():
            tex = a
    if not tex:
        jpg = SRC / 'bell_r2a.fbm' / 'bell_r2a_metallic.jpg'   # embedded in the FBX, extracted on import
        if not jpg.exists():
            return 'no metallic texture in FBX'
        job = props(ue.AssetImportTask(), filename=str(jpg), destination_path=folder,
                    destination_name='bell_r2a_metallic', automated=True, replace_existing=True, save=True)
        TOOLS.import_asset_tasks([job])
        tex = next((o for o in job.get_objects() if isinstance(o, ue.Texture2D)), None)
        if not tex:
            return 'metallic texture import failed'
    props(tex, srgb=False)
    ED.save_loaded_asset(tex)
    done = []
    for m in meshes:
        for s in m.get_editor_property('static_materials'):
            mat = s.get_editor_property('material_interface')
            if isinstance(mat, ue.Material) and not GRAPH.get_material_property_input_node(mat, ue.MaterialProperty.MP_METALLIC):
                node = GRAPH.create_material_expression(mat, ue.MaterialExpressionTextureSample, -420, 220)
                props(node, texture=tex, sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
                GRAPH.connect_material_property(node, 'R', ue.MaterialProperty.MP_METALLIC)
                GRAPH.recompile_material(mat)
                ED.save_loaded_asset(mat)
                done.append(mat.get_name())
    return {'metallic_texture': tex.get_name(), 'wired_into': done}


def glb_import(name, scale=1.0, yaw=0.0, file='bell_r2a_meshopt.glb'):
    folder = DEST + '/' + name
    if ED.does_directory_exist(folder):
        ED.delete_directory(folder)
    ED.make_directory(folder)
    job = props(ue.AssetImportTask(), filename=str(SRC / file), destination_path=folder,
                automated=True, replace_existing=True, save=True)
    TOOLS.import_asset_tasks([job])
    meshes = [o for o in job.get_objects() if isinstance(o, ue.StaticMesh)] or find_meshes(folder)
    if meshes and (scale != 1.0 or yaw):
        # Interchange glTF: apply the same fix as a post-import build transform on LOD0.
        # StaticMeshEditorSubsystem has no instance under -run=pythonscript; use the static library.
        lib = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem) or getattr(ue, 'EditorStaticMeshLibrary', None)
        try:
            for m in meshes:
                cfg = lib.get_lod_build_settings(m, 0)
                props(cfg, build_scale3d=ue.Vector(scale, scale, scale))
                lib.set_lod_build_settings(m, 0, cfg)
                ED.save_loaded_asset(m)
            report[name + '_note'] = 'GLB fix applied as LOD0 build scale; yaw set on placement'
        except Exception as e:
            report[name + '_note'] = 'GLB scale fix not applied in commandlet: ' + repr(e)
        log('GLB_FIX_NOTE', report[name + '_note'])
    return meshes


def capture(meshes, png_name, yaw_view=35.0):
    """Light a throwaway level, place the meshes, render a SceneCapture2D to PNG."""
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    les.new_level(DEST + '/L_TripoTest_' + png_name)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    sun = eas.spawn_actor_from_class(ue.DirectionalLight, ue.Vector(0, 0, 500), ue.Rotator(0, -45, 35))
    sun.light_component.set_editor_property('intensity', 6.0)
    eas.spawn_actor_from_class(ue.SkyAtmosphere, ue.Vector(0, 0, 0))
    sky = eas.spawn_actor_from_class(ue.SkyLight, ue.Vector(0, 0, 300))
    sky.light_component.set_editor_property('real_time_capture', True)
    x, top = 0.0, 0.0
    for m in meshes:
        box = m.get_bounding_box()
        a = eas.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(x, 0, -box.min.z))
        a.static_mesh_component.set_static_mesh(m)
        top = max(top, box.max.z - box.min.z)
        x += (box.max.x - box.min.x) + 40
    cam = eas.spawn_actor_from_class(ue.SceneCapture2D, ue.Vector(0, 0, 0))
    comp = cam.capture_component2d
    rt = ue.RenderingLibrary.create_render_target2d(world, 1280, 960, ue.TextureRenderTargetFormat.RTF_RGBA8)
    props(comp, texture_target=rt, capture_source=ue.SceneCaptureSource.SCS_FINAL_COLOR_LDR, fov_angle=40.0)
    dist = max(top, 60.0) * 2.6
    import math
    yaw = math.radians(yaw_view)
    centre = ue.Vector(x / 2 - 20, 0, top / 2)
    cam.set_actor_location(ue.Vector(centre.x - dist * math.cos(yaw), centre.y - dist * math.sin(yaw), centre.z + dist * 0.25), False, False)
    cam.set_actor_rotation(ue.MathLibrary.find_look_at_rotation(cam.get_actor_location(), centre), False)
    props(comp, capture_every_frame=False)
    for m in meshes:
        for s in m.get_editor_property('static_materials'):
            mi = s.get_editor_property('material_interface')
            if mi:
                for t in GRAPH.get_material_used_textures(mi.get_base_material()):
                    props(t, never_stream=True)
    if hasattr(ue, 'AutomationLibrary') and hasattr(ue.AutomationLibrary, 'finish_loading_before_screenshot'):
        ue.AutomationLibrary.finish_loading_before_screenshot()
    for _ in range(4):
        comp.capture_scene()
    ue.RenderingLibrary.export_render_target(world, rt, str(OUT), png_name)
    log('CAPTURE', {'png': str(OUT / png_name)})


if not ED.does_directory_exist(DEST):
    ED.make_directory(DEST)

raw = fbx_import('FBX_Raw')
report['FBX_Raw'] = [measure(m) for m in raw]
log('FBX_RAW', report['FBX_Raw'])
glb = glb_import('GLB_Raw')
report['GLB_Raw'] = [measure(m) for m in glb] if glb else 'NO_MESH_IMPORTED'
log('GLB_RAW', report['GLB_Raw'])

# Fix from the raw FBX measurement: height -> TARGET_HEIGHT_CM; yoke (longest horizontal) onto Y.
if raw:
    sx, sy, sz = report['FBX_Raw'][0]['size_cm']
    scale = round(TARGET_HEIGHT_CM / sz, 4)
    yaw = 90.0 if sx > sy else 0.0
    report['fix'] = {'uniform_scale': scale, 'yaw_deg': yaw, 'raw_size_cm': [sx, sy, sz]}
    log('FIX', report['fix'])
    fixed = fbx_import('FBX_Fixed', scale, yaw)
    report['FBX_Fixed_metallic'] = wire_metallic(fixed, DEST + '/FBX_Fixed')
    log('FBX_METALLIC', report['FBX_Fixed_metallic'])
    report['FBX_Fixed'] = [measure(m) for m in fixed]
    log('FBX_FIXED', report['FBX_Fixed'])
    # Workarounds for EXT_meshopt_compression: meshopt-decoded (still quantized) and fully plain glTF.
    gdec = glb_import('GLB_Decoded', scale, 0.0, 'bell_r2a_decoded.glb')
    report['GLB_Decoded'] = [measure(m) for m in gdec] if gdec else 'NO_MESH_IMPORTED'
    log('GLB_DECODED', report['GLB_Decoded'])
    gplain = glb_import('GLB_Plain', scale, 0.0, 'bell_r2a_plain.glb')
    report['GLB_Plain'] = [measure(m) for m in gplain] if gplain else 'NO_MESH_IMPORTED'
    log('GLB_PLAIN', report['GLB_Plain'])
    try:
        capture(fixed, 'ue_fbx_fixed.png')
        best_glb = gplain or gdec
        if best_glb:
            capture(best_glb, 'ue_glb_plain.png')
    except Exception as e:  # screenshots are best-effort; the import result stands
        report['capture_error'] = repr(e)
        log('CAPTURE_ERROR', repr(e))

(OUT / 'ue_import_report.json').write_text(json.dumps(report, indent=1, default=str))
ue.log('TRIPO_UE_OK')
