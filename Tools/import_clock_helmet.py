"""Import the clockwork helmet e8 into the content-only plugin /OakumClockHelmet/ (torrid-oakum only).
Run through Tools/ImportClockHelmet.ps1 (UnrealEditor-Cmd -run=pythonscript). Prints CLOCKHELMET_OK at the end.
Rules: the helmet binds to Oakum's EXISTING skeleton (used by reference); no /Game package is ever saved;
only new packages under /OakumClockHelmet/ are saved. If the skeleton or bind pose do not match, stop."""
import hashlib, os, sys
import unreal

ROOT = os.environ.get('TORRID_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'Saved', 'OakumHelmet', 'game_e8')
DEST = '/OakumClockHelmet'
SKELETON_FROM = '/Game/Workshop/Player/OakumLeather/Live/SK_Rigger_Base.SK_Rigger_Base'
EXPECT = {  # SHA-256 prefixes given by the coordinator
    'SK_Helmet_LOD0.fbx': '6c5273f6324a', 'SK_Helmet_LOD1.fbx': '9d2167a5dfc7', 'SK_Helmet_LOD2.fbx': '9f891ce0daf0',
    'T_Helmet_Color.png': 'abdd43954955', 'T_Helmet_Normal.png': '780cd7efe262', 'T_Helmet_ORM.png': '52d24ee78566',
    'T_HelmetFar_Color.png': '89d71c22a948', 'T_HelmetFar_Normal.png': '20e4708d69d5', 'T_HelmetFar_ORM.png': '9be44457a43a',
    'T_HelmetLOD2_Color.png': '58aa6c3c8c04', 'T_HelmetLOD2_Normal.png': '462153afadd5', 'T_HelmetLOD2_ORM.png': '60a78240be9a'}
TEXSETS = [('T_Helmet', 'LOD0'), ('T_HelmetFar', 'LOD1'), ('T_HelmetLOD2', 'LOD2')]
LENS_WORDS = ('lens', 'glass', 'smoky')
log = unreal.log


def fail(msg):
    unreal.log_error('CLOCKHELMET_FAIL ' + msg)
    sys.exit(1)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


# 0. inputs present and intact
for name, prefix in EXPECT.items():
    p = os.path.join(SRC, name)
    if not os.path.isfile(p):
        fail('missing ' + p)
    if not sha(p).startswith(prefix):
        fail('hash mismatch ' + name)
log('CLOCKHELMET inputs ok: %d files' % len(EXPECT))

tools = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
base = unreal.load_asset(SKELETON_FROM)
if not base:
    fail('cannot load ' + SKELETON_FROM)
skel = base.get_editor_property('skeleton')
skel_pkg = skel.get_outermost().get_name()
log('CLOCKHELMET skeleton %s' % skel.get_path_name())


def run(task):
    tools.import_asset_tasks([task])
    return [unreal.load_asset(p) for p in task.get_editor_property('imported_object_paths')]


# 1. textures: Color sRGB; ORM linear masks; Normal OpenGL -> flip green
textures = {}
for prefix, lod in TEXSETS:
    for kind in ('Color', 'ORM', 'Normal'):
        t = unreal.AssetImportTask()
        t.set_editor_property('filename', os.path.join(SRC, f'{prefix}_{kind}.png'))
        t.set_editor_property('destination_path', DEST + '/Textures')
        t.set_editor_property('automated', True)
        t.set_editor_property('replace_existing', True)
        t.set_editor_property('save', False)
        tex = run(t)[0]
        if kind == 'Color':
            tex.set_editor_property('srgb', True)
        elif kind == 'ORM':
            tex.set_editor_property('srgb', False)
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
        else:
            tex.set_editor_property('srgb', False)
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property('flip_green_channel', True)
        textures[(lod, kind)] = tex
log('CLOCKHELMET textures %d' % len(textures))


# 2. materials: one master, one instance per LOD (own slot each), and the smoky lens
CREATED = set()
def new_asset(name, path, cls, factory):
    full = f'{path}/{name}'
    if eal.does_asset_exist(full):
        return unreal.load_asset(full)
    CREATED.add(full)
    return tools.create_asset(name, path, cls, factory)


master = new_asset('M_ClockHelmet', DEST + '/Materials', unreal.Material, unreal.MaterialFactoryNew())
if DEST + '/Materials/M_ClockHelmet' in CREATED:       # build the graph only once
    col = mel.create_material_expression(master, unreal.MaterialExpressionTextureSampleParameter2D, -500, -200)
    col.set_editor_property('parameter_name', 'Color')
    orm = mel.create_material_expression(master, unreal.MaterialExpressionTextureSampleParameter2D, -500, 100)
    orm.set_editor_property('parameter_name', 'ORM')
    orm.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    nrm = mel.create_material_expression(master, unreal.MaterialExpressionTextureSampleParameter2D, -500, 400)
    nrm.set_editor_property('parameter_name', 'Normal')
    nrm.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_property(col, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(orm, 'G', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(orm, 'B', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(nrm, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    mel.recompile_material(master)

instances = {}
for lod in ('LOD0', 'LOD1', 'LOD2'):
    mi = new_asset(f'MI_ClockHelmet_{lod}', DEST + '/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    for kind in ('Color', 'ORM', 'Normal'):
        mel.set_material_instance_texture_parameter_value(mi, kind, textures[(lod, kind)])
    instances[lod] = mi

lens = new_asset('M_SmokyLensGlass', DEST + '/Materials', unreal.Material, unreal.MaterialFactoryNew())
fresh_lens = DEST + '/Materials/M_SmokyLensGlass' in CREATED
lens.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
lens.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE)
lens.set_editor_property('two_sided', False)
def const(v, x, y):
    e = mel.create_material_expression(lens, unreal.MaterialExpressionConstant, x, y); e.set_editor_property('r', v); return e
c3 = None if not fresh_lens else mel.create_material_expression(lens, unreal.MaterialExpressionConstant3Vector, -400, -200)
if fresh_lens:
    c3.set_editor_property('constant', unreal.LinearColor(0.010, 0.012, 0.011, 1.0))
    mel.connect_material_property(c3, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(const(0.68, -400, 0), '', unreal.MaterialProperty.MP_OPACITY)
    mel.connect_material_property(const(0.16, -400, 100), '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(const(0.25, -400, 200), '', unreal.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(const(0.0, -400, 300), '', unreal.MaterialProperty.MP_METALLIC)
mel.recompile_material(lens)

# 3. skeletal mesh on the existing skeleton; LOD1/LOD2 imported as its LODs
ui = unreal.FbxImportUI()
ui.set_editor_property('import_mesh', True)
ui.set_editor_property('import_as_skeletal', True)
ui.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_SKELETAL_MESH)
ui.set_editor_property('skeleton', skel)
ui.set_editor_property('import_materials', False)
ui.set_editor_property('import_textures', False)
ui.set_editor_property('import_animations', False)
ui.set_editor_property('create_physics_asset', False)
sk = ui.get_editor_property('skeletal_mesh_import_data')
sk.set_editor_property('import_morph_targets', False)
sk.set_editor_property('update_skeleton_reference_pose', False)   # never touch the shared skeleton's bind pose
t = unreal.AssetImportTask()
t.set_editor_property('filename', os.path.join(SRC, 'SK_Helmet_LOD0.fbx'))
t.set_editor_property('destination_path', DEST)
t.set_editor_property('destination_name', 'SK_Helmet')
t.set_editor_property('options', ui)
t.set_editor_property('automated', True)
t.set_editor_property('replace_existing', True)
t.set_editor_property('save', False)
got = [a for a in run(t) if isinstance(a, unreal.SkeletalMesh)]
if not got:
    fail('LOD0 did not import as a skeletal mesh (bone names or bind pose may not match the skeleton)')
mesh = got[0]
if mesh.get_editor_property('skeleton') != skel:
    fail('imported mesh is not on the existing skeleton')
sms = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
for i, f in ((1, 'SK_Helmet_LOD1.fbx'), (2, 'SK_Helmet_LOD2.fbx')):
    r = sms.import_lod(mesh, i, os.path.join(SRC, f))      # API name to confirm in UE 5.9 at run time
    if r != i:
        fail(f'LOD{i} import returned {r}')
log('CLOCKHELMET mesh lods %d' % mesh.get_lod_num())

# 4. material slots: lens slot -> smoky glass; every LOD gets its own helmet slot
mats = list(mesh.get_editor_property('materials'))
lens_slots = [i for i, m in enumerate(mats) if any(w in str(m.get_editor_property('material_slot_name')).lower() for w in LENS_WORDS)]
if not lens_slots:
    fail('no lens material slot found in the FBX (expected a slot named like lens/glass/smoky)')
for i in lens_slots:
    mats[i].set_editor_property('material_interface', lens)
helmet_slot = {}
for lod in ('LOD0', 'LOD1', 'LOD2'):
    m = unreal.SkeletalMaterial()
    m.set_editor_property('material_interface', instances[lod])
    m.set_editor_property('material_slot_name', 'Helmet_' + lod)
    m.set_editor_property('imported_material_slot_name', 'Helmet_' + lod)
    mats.append(m); helmet_slot[lod] = len(mats) - 1
mesh.set_editor_property('materials', mats)
infos = list(mesh.get_editor_property('lod_info'))
for li, lod in enumerate(('LOD0', 'LOD1', 'LOD2')):
    n = sms.get_num_sections(mesh, li) if hasattr(sms, 'get_num_sections') else mesh.get_num_sections(li)
    mapping = []
    for s in range(n):
        orig = sms.get_lod_material_slot(mesh, li, s) if hasattr(sms, 'get_lod_material_slot') else s
        mapping.append(orig if orig in lens_slots else helmet_slot[lod])
    infos[li].set_editor_property('lod_material_map', mapping)
    log(f'CLOCKHELMET {lod} sections {n} map {mapping}')
mesh.set_editor_property('lod_info', infos)

# 5. save only our new packages; never a /Game package (the shared skeleton included)
dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
ours = [p for p in dirty if p.startswith(DEST + '/')]
foreign = [p for p in dirty if not p.startswith(DEST + '/')]
if foreign:
    unreal.log_warning('CLOCKHELMET not saving dirty non-plugin packages: ' + ', '.join(foreign))
for p in ours:
    eal.save_asset(p, only_if_is_dirty=False)
log('CLOCKHELMET saved %d packages; skeleton package %s left %s' % (len(ours), skel_pkg, 'DIRTY (not saved)' if skel_pkg in foreign else 'clean'))
tri = [mesh.get_num_triangles(i) if hasattr(mesh, 'get_num_triangles') else -1 for i in range(mesh.get_lod_num())]
log('CLOCKHELMET triangles per LOD %s (expected 71002 / 20391 / 4927)' % tri)
log('CLOCKHELMET_OK')
