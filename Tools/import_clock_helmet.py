"""Import the clockwork helmet e9 into the content-only plugin /OakumClockHelmet/ (torrid-oakum only).
Run through Tools/ImportClockHelmet.ps1 (UnrealEditor-Cmd -run=pythonscript). Prints CLOCKHELMET_OK at the end.
Rules: the helmet binds to Oakum's EXISTING skeleton (used by reference); no /Game package is ever saved;
only new packages under /OakumClockHelmet/ are saved. If the skeleton or bind pose do not match, stop."""
import hashlib, math, os, sys
import unreal

ROOT = os.environ.get('TORRID_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.environ.get('TORRID_HELMET_BUILD', 'e9')       # e10 is e9 with the goggle seams closed; it reuses the e9 textures; e11 is e10 with the brow's torn edge smoothed
SRC = os.path.join(ROOT, 'Saved', 'OakumHelmet', 'game_e9')
MESHES = os.path.join(ROOT, 'Saved', 'OakumHelmet', 'game_' + BUILD)
DEST = '/OakumClockHelmet'
SKELETON_FROM = '/Game/Workshop/Player/OakumLeather/Live/SK_Rigger_Base.SK_Rigger_Base'
EXPECT = {  # SHA-256 prefixes given by the coordinator
    'SK_Helmet_LOD0.fbx': 'f5a2938675de', 'SK_Helmet_LOD1.fbx': 'c9b1c2b85802', 'SK_Helmet_LOD2.fbx': 'e62265782efa',
    'T_Helmet_Color.png': '6f260ece608a', 'T_Helmet_Normal.png': 'f187ee60e65e', 'T_Helmet_ORM.png': '6afd9c4ffbe0',
    'T_HelmetFar_Color.png': '763f78c429fe', 'T_HelmetFar_Normal.png': 'eb9035ab88ee', 'T_HelmetFar_ORM.png': '41fdc2d594a4',
    'T_HelmetLOD2_Color.png': '2313510e39f7', 'T_HelmetLOD2_Normal.png': '053c7d08edbc', 'T_HelmetLOD2_ORM.png': '753ebfcc9a1a'}
TEXSETS = [('T_Helmet', 'LOD0'), ('T_HelmetFar', 'LOD1'), ('T_HelmetLOD2', 'LOD2')]
TRIANGLES = [75042, 21031, 4991]
if BUILD == 'e10':
    EXPECT.update({'SK_Helmet_LOD0.fbx': 'b24dfd4f7928', 'SK_Helmet_LOD1.fbx': '43e811024c18', 'SK_Helmet_LOD2.fbx': 'efa85d29b505'})
    TRIANGLES = [76194, 21415, 4991]
elif BUILD == 'e11':
    EXPECT.update({'SK_Helmet_LOD0.fbx': '95801a024456', 'SK_Helmet_LOD1.fbx': 'b791e3b9e0ba', 'SK_Helmet_LOD2.fbx': '947bbb6170a5'})
    TRIANGLES = [76192, 21415, 4991]
FOLDER = {}                      # files that do not come from the usual two folders
NECK = BUILD == 'e13'            # e13: darker goggle rims, and a neck lining fitted to his neck, with its own tiling knit
if NECK:
    ART = os.path.join(ROOT, 'Art', 'OakumHelmet')
    MESHES = os.path.join(ART, 'game_e13')
    FOLDER = {n: os.path.join(ART, 'game_e12') for n in ('T_Helmet_Color.png', 'T_HelmetFar_Color.png')}
    FOLDER.update({'T_HelmetNeck_%s.png' % k: MESHES for k in ('Color', 'Normal', 'ORM')})
    EXPECT.update({'SK_Helmet_LOD0.fbx': '4b2d5c5e4c30', 'SK_Helmet_LOD1.fbx': '382ec3cd01fa', 'SK_Helmet_LOD2.fbx': '31f8225085f0',
                   'T_Helmet_Color.png': '1b85e97eea5a', 'T_HelmetFar_Color.png': 'eec00ae44190',
                   'T_HelmetNeck_Color.png': '2febd6f74be1', 'T_HelmetNeck_Normal.png': 'cd569b203803', 'T_HelmetNeck_ORM.png': '9d18c33c25ca'})
    TEXSETS.append(('T_HelmetNeck', 'Neck'))
    TRIANGLES = [85487, 21906, 4932]
SIZE = [19.56, 26.01, 37.10] if NECK else [20.14, 26.01, 35.43]     # cm
LENS_OPACITY = float(os.environ.get('TORRID_LENS_OPACITY', '0.50'))      # agreed range 0.50 to 0.68
LENS_SPECULAR = float(os.environ.get('TORRID_LENS_SPECULAR', '0.50'))
LENS_DOME = float(os.environ.get('TORRID_LENS_DOME', '0.45'))          # how far the normal leans out at the rim: 0.45 is 24 degrees
# The glass is flat, so from the side it mirrored one patch of sky as a plain disc. These are the middle of each lens in the texture
# (V down, as in Unreal) and the centimetres one unit of it spans, for LOD0 to LOD2 of builds e11 to e13. The normal leans outwards
# from there. A lens found nowhere in this list keeps its flat normal.
LENS_UV = ((0.24006, 0.52812, 184.5), (0.42790, 0.66417, 204.0), (0.45109, 0.27435, 83.9),
           (0.02235, 0.25608, 92.9), (0.83558, 0.36134, 79.0), (0.32284, 0.18816, 71.4))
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


if BUILD not in ('e9', 'e10', 'e11', 'e13'):
    fail('unknown helmet build ' + BUILD)
if not 0.0 <= LENS_SPECULAR <= 0.5:
    fail('lens specular %s is outside 0 to 0.5' % LENS_SPECULAR)
if not 0.0 <= LENS_DOME <= 1.0:
    fail('lens dome %s is outside 0 to 1' % LENS_DOME)
if not 0.5 <= LENS_OPACITY <= 0.68:
    fail('lens opacity %s is outside 0.50 to 0.68' % LENS_OPACITY)

# 0. inputs present and intact
def source_file(name):
    return os.path.join(FOLDER.get(name) or (MESHES if name.endswith('.fbx') else SRC), name)


for name, prefix in EXPECT.items():
    p = source_file(name)
    if not os.path.isfile(p):
        fail('missing ' + p)
    if not sha(p).startswith(prefix):
        fail('hash mismatch ' + name)
log('CLOCKHELMET build %s inputs ok: %d files' % (BUILD, len(EXPECT)))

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
        t.set_editor_property('filename', source_file(f'{prefix}_{kind}.png'))
        t.set_editor_property('destination_path', DEST + '/Textures')
        t.set_editor_property('automated', True)
        t.set_editor_property('replace_existing', True)
        t.set_editor_property('save', False)
        tex = run(t)[0]
        source = tex.get_editor_property('asset_import_data').get_first_filename()      # a re-import must have replaced the older source
        if os.path.normcase(os.path.realpath(source)) != os.path.normcase(os.path.realpath(t.get_editor_property('filename'))):
            fail('%s still comes from %s' % (tex.get_name(), source))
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
    # On disk rather than through the asset registry, which has not scanned the plugin yet in a commandlet.
    if os.path.isfile(os.path.join(ROOT, 'Plugins', 'OakumClockHelmet', 'Content', full[len(DEST) + 1:] + '.uasset')):
        return unreal.load_asset(full)
    CREATED.add(full)
    return tools.create_asset(name, path, cls, factory)


master = new_asset('M_ClockHelmet', DEST + '/Materials', unreal.Material, unreal.MaterialFactoryNew())
if DEST + '/Materials/M_ClockHelmet' in CREATED:       # build the graph only once
    col = mel.create_material_expression(master, unreal.MaterialExpressionTextureSampleParameter2D, -500, -200)
    col.set_editor_property('parameter_name', 'Color')
    col.set_editor_property('texture', textures[('LOD0', 'Color')])
    orm = mel.create_material_expression(master, unreal.MaterialExpressionTextureSampleParameter2D, -500, 100)
    orm.set_editor_property('parameter_name', 'ORM')
    orm.set_editor_property('texture', textures[('LOD0', 'ORM')])
    orm.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    nrm = mel.create_material_expression(master, unreal.MaterialExpressionTextureSampleParameter2D, -500, 400)
    nrm.set_editor_property('parameter_name', 'Normal')
    nrm.set_editor_property('texture', textures[('LOD0', 'Normal')])
    nrm.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_property(col, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(orm, 'G', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(orm, 'B', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(nrm, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    mel.set_base_material_usage(master, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
    mel.recompile_material(master)

if not master.get_editor_property('two_sided'):       # the shell is an open surface: its inside shows through the far lens
    master.set_editor_property('two_sided', True)
    mel.recompile_material(master)

instances = {}
for lod in [lod for _, lod in TEXSETS]:
    mi = new_asset(f'MI_ClockHelmet_{lod}', DEST + '/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    for kind in ('Color', 'ORM', 'Normal'):
        mel.set_material_instance_texture_parameter_value(mi, kind, textures[(lod, kind)])
    instances[lod] = mi

lens = new_asset('M_SmokyLensGlass', DEST + '/Materials', unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(lens)            # rebuilt on every import, so a changed value takes effect
lens.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
# TLM_SURFACE has no direct highlights. This mode has them, from the sun and the street lamps.
lens.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
lens.set_editor_property('screen_space_reflections', True)   # reflects what is on screen; fades out above roughness 0.30
lens.set_editor_property('two_sided', False)
def const(v, x, y):
    e = mel.create_material_expression(lens, unreal.MaterialExpressionConstant, x, y); e.set_editor_property('r', v); return e
c3 = mel.create_material_expression(lens, unreal.MaterialExpressionVectorParameter, -400, -200)
c3.set_editor_property('parameter_name', 'Tint')
c3.set_editor_property('default_value', unreal.LinearColor(0.010, 0.012, 0.011, 1.0))
LENS = {'Opacity': LENS_OPACITY, 'Specular': LENS_SPECULAR, 'Roughness': 0.16, 'Dome': LENS_DOME}
def param(name, y):
    e = mel.create_material_expression(lens, unreal.MaterialExpressionScalarParameter, -400, y)
    e.set_editor_property('parameter_name', name)
    e.set_editor_property('default_value', LENS[name])
    return e
def formula(code, inputs, kind, y):
    e = mel.create_material_expression(lens, unreal.MaterialExpressionCustom, -150, y)
    e.set_editor_property('code', code)
    e.set_editor_property('output_type', kind)
    pins = []
    for name in inputs:
        pin = unreal.CustomInput(); pin.set_editor_property('input_name', name)
        pins.append(pin)
    e.set_editor_property('inputs', pins)
    for name, source in inputs.items():
        if not mel.connect_material_expressions(source, '', e, name):
            fail('could not wire the lens %s' % name)
    return e
def plain(cls, y):
    return mel.create_material_expression(lens, cls, -400, y)
dome = formula('float2 d = 0; float near = 3.0; ' + ' '.join(
    'd = length((UV - float2(%.5f, %.5f)) * %.1f) < near ? (UV - float2(%.5f, %.5f)) * %.1f : d;' % (u, v, k, u, v, k) for u, v, k in LENS_UV)
    + ' return normalize(float3(d / 2.3 * Dome, 1));',
    {'UV': plain(unreal.MaterialExpressionTextureCoordinate, 400), 'Dome': param('Dome', 500)}, unreal.CustomMaterialOutputType.CMOT_FLOAT3, 400)
# Glass seen edge-on turns into a mirror; the square of the angle keeps the far lens from filling with sky.
shine = formula('float a = saturate(dot(normalize(N), normalize(V))); return S * a * a;',
    {'S': param('Specular', 200), 'N': plain(unreal.MaterialExpressionVertexNormalWS, 600), 'V': plain(unreal.MaterialExpressionCameraVectorWS, 700)},
    unreal.CustomMaterialOutputType.CMOT_FLOAT1, 200)
for e, target in ((c3, unreal.MaterialProperty.MP_BASE_COLOR), (param('Opacity', 0), unreal.MaterialProperty.MP_OPACITY),
                  (param('Roughness', 100), unreal.MaterialProperty.MP_ROUGHNESS), (shine, unreal.MaterialProperty.MP_SPECULAR),
                  (dome, unreal.MaterialProperty.MP_NORMAL),
                  (const(0.0, -400, 300), unreal.MaterialProperty.MP_METALLIC)):
    if not mel.connect_material_property(e, '', target):
        fail('could not wire the lens material')
mel.set_base_material_usage(lens, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
mel.recompile_material(lens)
for name, want in LENS.items():
    got = mel.get_material_default_scalar_parameter_value(lens, name)
    if abs(got - want) > 1e-4:
        fail('the lens material reads %s %s, not %s' % (name, got, want))
    log('CLOCKHELMET lens %s %.3f, asked for %.3f' % (name, got, want))

# 3. skeletal mesh on the existing skeleton; LOD1/LOD2 imported as its LODs
ui = unreal.FbxImportUI()
ui.set_editor_property('automated_import_should_detect_type', False)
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
sk.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
sk.set_editor_property('update_skeleton_reference_pose', False)   # never touch the shared skeleton's bind pose
t = unreal.AssetImportTask()
t.set_editor_property('filename', os.path.join(MESHES, 'SK_Helmet_LOD0.fbx'))
t.set_editor_property('destination_path', DEST)
t.set_editor_property('destination_name', 'SK_Helmet')
t.set_editor_property('options', ui)
t.set_editor_property('factory', unreal.FbxFactory())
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
    r = sms.import_lod(mesh, i, os.path.join(MESHES, f))
    if r != i:
        fail(f'LOD{i} import returned {r}')
log('CLOCKHELMET mesh lods %d' % sms.get_lod_count(mesh))

# LOD1 from about 4 m and LOD2 from about 10 m at the game's 78 degree view (the game doubles the helmet's bounds, so these are doubled too)
for i, size in ((1, 0.264), (2, 0.106)):
    sms.set_lod_properties(mesh, i, {'ScreenSize': '(Default=%f)' % size})
log('CLOCKHELMET screen sizes %s' % [round(x.get_editor_property('screen_size'), 4) for x in sms.list_lo_ds(mesh)])

# 4. material slots, by FBX material name: M_Helmet / M_HelmetFar / M_HelmetLOD2 per LOD, and the glass
def is_lens(name):
    return any(w in name.lower() for w in LENS_WORDS)


def is_neck(name):
    return NECK and 'neck' in name.lower()


def wanted(name):
    if is_lens(name):
        return lens
    if is_neck(name):
        return instances['Neck']
    return instances['LOD1' if 'Far' in name else 'LOD2' if 'LOD2' in name else 'LOD0']


mats = []
for m in mesh.get_editor_property('materials'):
    c = m.copy()
    c.set_editor_property('material_interface', wanted(str(c.get_editor_property('material_slot_name'))))
    mats.append(c)
mesh.set_editor_property('materials', mats)
names = [str(m.get_editor_property('material_slot_name')) for m in mats]
log('CLOCKHELMET slots %s' % names)
lens_slot = next((n for n in names if is_lens(n)), None)
if not lens_slot:
    fail('no lens material slot found in the FBX (expected a slot named like lens/glass/smoky)')
neck_slot = next((n for n in names if is_neck(n)), None)
if NECK and not neck_slot:
    fail('no neck lining slot found in the FBX')
tri = []
for li, lod in enumerate(('LOD0', 'LOD1', 'LOD2')):
    own = next((n for n in names if not is_lens(n) and not is_neck(n) and wanted(n) == instances[lod]), None)
    if not own:
        fail(f'no helmet slot for {lod} in {names}')
    sections = sms.list_sections(mesh, li)
    if len(sections) != 2 + NECK:
        fail(f'{lod} has {len(sections)} sections, expected helmet + glass' + (' + neck lining' if NECK else ''))
    counts = [x.get_editor_property('num_triangles') for x in sections]
    glass = counts.index(min(counts))       # the lenses are 96 / 48 / 24 triangles, the helmet thousands
    neck = sorted(range(len(counts)), key=counts.__getitem__)[1] if NECK else -1       # 12480 / 1560 / 240: always between the two
    for i, x in enumerate(sections):
        want = lens_slot if i == glass else neck_slot if i == neck else own
        have = str(x.get_editor_property('material_slot_name'))
        if have != want and not (i == glass and is_lens(have)):
            sms.set_section_material_slot(mesh, li, x.get_editor_property('index'), want)
    tri.append(sum(counts))
    log('CLOCKHELMET %s sections %s' % (lod, [(str(x.get_editor_property('material_slot_name')), x.get_editor_property('num_triangles')) for x in sms.list_sections(mesh, li)]))

# 4b. checks, before anything is saved: triangles, bones, bind pose, size
log('CLOCKHELMET triangles per LOD %s (expected %s)' % (tri, TRIANGLES))
if tri != TRIANGLES:
    fail('triangle counts differ')
def pose(m):
    return {str(b.get_editor_property('name')): (str(b.get_editor_property('parent_name')), b.get_editor_property('component_transform')) for b in sms.list_bones(m)}
ref, got_pose = pose(base), pose(mesh)
if set(ref) != set(got_pose):
    fail('bones differ: %s' % sorted(set(ref) ^ set(got_pose)))
worst = [0.0, 0.0]
for n, (parent, x) in got_pose.items():
    if parent != ref[n][0]:
        fail('parent of %s is %s, expected %s' % (n, parent, ref[n][0]))
    d = x.translation - ref[n][1].translation
    q, r = x.rotation, ref[n][1].rotation
    dot = min(1.0, abs(q.x * r.x + q.y * r.y + q.z * r.z + q.w * r.w))
    worst = [max(worst[0], d.length()), max(worst[1], math.degrees(2 * math.acos(dot)))]
log('CLOCKHELMET bind pose %d bones, worst %.4f cm, %.4f deg' % (len(ref), *worst))
if worst[0] > 0.05 or worst[1] > 0.1:
    fail('bind pose differs from SK_Rigger_Base')
e = mesh.get_imported_bounds().box_extent
log('CLOCKHELMET size %.2f x %.2f x %.2f cm (FBX: %.2f x %.2f x %.2f, any axis order)' % (2 * e.x, 2 * e.y, 2 * e.z, *SIZE))
if any(abs(a - b) > 0.05 for a, b in zip(sorted((2 * e.x, 2 * e.y, 2 * e.z)), SIZE)):
    fail('the helmet has a different size')

# 4c. the old helmet's layer keeps its nape cushion under the new shell, but its brow, cheek and crown pads would poke
# through. They share materials, so plugin copies of those materials draw only the nape (by rest position). The originals
# are read, never changed.
o = mesh.get_imported_bounds().origin                 # the helmet sits about 1 cm forward of the head's axis
axis, sign = ('y', -1 if o.y > 0 else 1) if abs(o.y) > abs(o.x) else ('x', -1 if o.x > 0 else 1)
log('CLOCKHELMET centre %.2f %.2f %.2f, back is %s%s' % (o.x, o.y, o.z, '+' if sign > 0 else '-', axis))
for word in ('Brightbrass', 'Buff', 'Burnish', 'Ecru', 'Espresso', 'Lambskin', 'Russettrim', 'Smokedbrass'):
    full = DEST + '/Materials/Nape/M_OL_' + word
    if os.path.isfile(os.path.join(ROOT, 'Plugins', 'OakumClockHelmet', 'Content', 'Materials', 'Nape', 'M_OL_%s.uasset' % word)):
        continue
    source = unreal.load_asset('/Game/Workshop/Player/OakumLeather/M_OL_' + word)
    copy = tools.duplicate_asset('M_OL_' + word, DEST + '/Materials/Nape', source)
    if not isinstance(copy, unreal.Material):
        fail('%s is a %s, expected a plain material' % (word, type(copy)))
    if copy.get_editor_property('blend_mode') != unreal.BlendMode.BLEND_OPAQUE:
        fail(word + ' is not opaque')
    copy.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    rest = mel.create_material_expression(copy, unreal.MaterialExpressionPreSkinnedPosition, -900, 900)
    carry = mel.create_material_expression(copy, unreal.MaterialExpressionVertexInterpolator, -700, 900)
    keep = mel.create_material_expression(copy, unreal.MaterialExpressionCustom, -500, 900)
    keep.set_editor_property('code', 'return (P.z < 163.45 && %s * P.%s > 2.7) ? 1 : 0;' % (sign, axis))
    keep.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    pin = unreal.CustomInput(); pin.set_editor_property('input_name', 'P')
    keep.set_editor_property('inputs', [pin])
    if not (mel.connect_material_expressions(rest, '', carry, '') and mel.connect_material_expressions(carry, '', keep, 'P')
            and mel.connect_material_property(keep, '', unreal.MaterialProperty.MP_OPACITY_MASK)):
        fail('could not wire the nape mask of ' + word)
    mel.recompile_material(copy)
log('CLOCKHELMET nape materials ready')

# 5. save only our new packages; never a /Game package (the shared skeleton included)
dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
ours = [p for p in dirty if p.startswith(DEST + '/')]
foreign = [p for p in dirty if not p.startswith(DEST + '/')]
if foreign:
    unreal.log_warning('CLOCKHELMET not saving dirty non-plugin packages: ' + ', '.join(foreign))
for p in ours:
    eal.save_asset(p, only_if_is_dirty=False)
log('CLOCKHELMET saved %d packages; skeleton package %s left %s' % (len(ours), skel_pkg, 'DIRTY (not saved)' if skel_pkg in foreign else 'clean'))
log('CLOCKHELMET_OK')
