"""Collar leather whose grain is not stretched: /OakumClockHelmet/Materials/Collar/M_OC_Edge. Run Tools/ImportCollarGrain.ps1

The collar band's own UVs stretch the grain up to 6 times from top to bottom. This copies the band's material into our plugin and
takes the vertical texture coordinate from the rest position instead. The band's surface is also rippled: neighbouring faces swing 10 to
25 degrees sideways, which draws bright and dark bars. For shading only, each point keeps its slope and faces straight out from the neck.
The original material and mesh are read, never changed.
"""
import os
import unreal

ROOT = os.environ['TORRID_ROOT']
DEST = '/OakumClockHelmet/Materials/Collar'
MESH = '/Game/Workshop/Player/OakumLeather/Live/SK_Rigger_Mantle'
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary


def fail(text):
    raise RuntimeError('COLLARGRAIN ' + text)


def log(text):
    unreal.log('COLLARGRAIN ' + text)


slots = {str(m.get_editor_property('material_slot_name')): m.get_editor_property('material_interface') for m in unreal.load_asset(MESH).get_editor_property('materials')}
source = next((m for n, m in slots.items() if n.startswith('OC_Edge')), None)
if not isinstance(source, unreal.Material):
    fail('no plain OC_Edge material in %s' % slots)
log('source ' + source.get_path_name())
if os.path.isfile(os.path.join(ROOT, 'Plugins', 'OakumClockHelmet', 'Content', 'Materials', 'Collar', 'M_OC_Edge.uasset')):
    fail('M_OC_Edge exists already; move it aside to rebuild it')
copy = unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset('M_OC_Edge', DEST, source)

P = unreal.MaterialProperty
nodes, queue = [], []
for name in ('MP_BASE_COLOR', 'MP_NORMAL', 'MP_ROUGHNESS', 'MP_METALLIC', 'MP_SPECULAR', 'MP_AMBIENT_OCCLUSION'):
    n = mel.get_material_property_input_node(copy, getattr(P, name))
    log('%s from %s' % (name, n.get_class().get_name() if n else 'default'))
    if n:
        queue.append(n)
while queue:
    n = queue.pop()
    if n in nodes:
        continue
    nodes.append(n)
    queue += [x for x in mel.get_inputs_for_material_expression(copy, n) if x]
samples = [n for n in nodes if isinstance(n, unreal.MaterialExpressionTextureSample)]
coords = [n for n in nodes if isinstance(n, unreal.MaterialExpressionTextureCoordinate)]
for n in nodes:
    extra = ''
    if n in samples:
        extra = n.get_editor_property('texture').get_path_name()
    elif n in coords:
        extra = 'uv%d x%.3f y%.3f' % (n.get_editor_property('coordinate_index'), n.get_editor_property('u_tiling'), n.get_editor_property('v_tiling'))
    elif isinstance(n, unreal.MaterialExpressionConstant):
        extra = '%.4f' % n.get_editor_property('r')
    log('node %s %s' % (n.get_class().get_name(), extra))
if not samples:
    fail('no textures found')
for n in samples:
    for x in mel.get_inputs_for_material_expression(copy, n):
        if x and x not in coords:
            fail('a texture takes its coordinates from ' + x.get_class().get_name())
tiling = {(n.get_editor_property('coordinate_index'), n.get_editor_property('u_tiling')) for n in coords} or {(0, 1.0)}
if len(tiling) != 1:
    fail('textures use different tilings %s' % tiling)
index, repeat = tiling.pop()

uv = mel.create_material_expression(copy, unreal.MaterialExpressionTextureCoordinate, -1500, 0)
uv.set_editor_property('coordinate_index', index)
rest = mel.create_material_expression(copy, unreal.MaterialExpressionPreSkinnedPosition, -1500, 200)
carry = mel.create_material_expression(copy, unreal.MaterialExpressionVertexInterpolator, -1300, 200)
grain = mel.create_material_expression(copy, unreal.MaterialExpressionCustom, -1100, 100)
# Height minus distance from the neck's axis runs down the sloping band and over its rolled edge. 14 cm matches the 11 cm the grain
# spans around the neck, because the band slopes. V grows downwards here, as in the mesh, so the normal map keeps its orientation.
grain.set_editor_property('code', 'return float2(UV.x, (length(P.xy) - P.z) / 14.0) * %.4f;' % repeat)
grain.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT2)
pins = []
for name in ('UV', 'P'):
    pin = unreal.CustomInput()
    pin.set_editor_property('input_name', name)
    pins.append(pin)
grain.set_editor_property('inputs', pins)
ok = mel.connect_material_expressions(uv, '', grain, 'UV') and mel.connect_material_expressions(rest, '', carry, '') and mel.connect_material_expressions(carry, '', grain, 'P')
for n in samples:
    ok = mel.connect_material_expressions(grain, '', n, 'UVs') and ok
if not ok:
    fail('could not wire the coordinates')

# the shading normal without the sideways ripple
def node(cls, x, y):
    return mel.create_material_expression(copy, cls, x, y)
def custom(code, names, x, y):
    e = node(unreal.MaterialExpressionCustom, x, y)
    e.set_editor_property('code', code)
    e.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    ins = []
    for name in names:
        i = unreal.CustomInput()
        i.set_editor_property('input_name', name)
        ins.append(i)
    e.set_editor_property('inputs', ins)
    return e
grained = mel.get_material_property_input_node(copy, P.MP_NORMAL)
side, carried = node(unreal.MaterialExpressionPreSkinnedNormal, -1500, 700), node(unreal.MaterialExpressionVertexInterpolator, -1300, 700)
# Only where the surface already faces outwards; the rolled edges and the inside keep their own normals.
turn = custom('float3 n = normalize(N); float2 o = normalize(P.xy); float k = length(n.xy); '
              'float w = smoothstep(0.5, 0.8, dot(n.xy / max(k, 1e-3), o)) * smoothstep(0.35, 0.6, k); '
              'return (normalize(lerp(n, float3(o * k, n.z), w)) - n);', ('N', 'P'), -1100, 700)
to_world = node(unreal.MaterialExpressionTransform, -900, 700)
to_world.set_editor_property('transform_source_type', unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
to_world.set_editor_property('transform_type', unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
vertex = node(unreal.MaterialExpressionVertexNormalWS, -900, 900)
total = node(unreal.MaterialExpressionAdd, -700, 750)
to_tangent = node(unreal.MaterialExpressionTransform, -500, 750)
to_tangent.set_editor_property('transform_source_type', unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
to_tangent.set_editor_property('transform_type', unreal.MaterialVectorCoordTransform.TRANSFORM_TANGENT)
final = custom('return normalize(normalize(B) + float3(G.xy / max(G.z, 0.2), 0));', ('B', 'G'), -250, 700)
for a, b, pin in ((side, carried, ''), (carried, turn, 'N'), (carry, turn, 'P'), (turn, to_world, ''), (vertex, total, 'A'), (to_world, total, 'B'),
                  (total, to_tangent, ''), (to_tangent, final, 'B'), (grained, final, 'G')):
    if not mel.connect_material_expressions(a, '', b, pin):
        fail('could not wire %s to %s' % (a.get_class().get_name(), b.get_class().get_name()))
if not mel.connect_material_property(final, '', P.MP_NORMAL):
    fail('could not wire the normal')
mel.recompile_material(copy)

foreign = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages() if not p.get_name().startswith('/OakumClockHelmet/')]
if foreign:
    unreal.log_warning('COLLARGRAIN not saving ' + ', '.join(foreign))
if not eal.save_asset(DEST + '/M_OC_Edge', only_if_is_dirty=False):
    fail('could not save')
log('OK %d textures, tiling %.3f' % (len(samples), repeat))
