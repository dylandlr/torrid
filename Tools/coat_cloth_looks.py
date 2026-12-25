"""Change the materials of Oakum's imported cloth coat. Run Tools/ImportCoatCloth.ps1 -Looks [-Lift 2.2]

No import: it only edits what lies in /OakumClockHelmet/Coat, and can run again with another lift. Lift 1 is the supplied darkness.
1. The cloth reflects about 2% of the light and goes black in shade. Lift multiplies its dark tones and leaves the light ones.
   Torso, sleeves and trousers get their own copy of the supplied material; the old coat keeps the original.
2. Looking down in first person, sleeves and shoulders would sit at the camera. M_CC_Waist is the same cloth without the arms, so the
   player sees a belly and not into an empty coat. PlayerCoat.inl puts it on.
3. Binding and rope were exported inside out, so Unreal left out their outer side. They're drawn from both sides here.
"""
import os
import unreal

DEST = '/OakumClockHelmet/Coat'
MESH = DEST + '/SK_Rigger_CoatCloth'
OWN = 'M_CC_Supplied'
WAIST = 'M_CC_Waist'
SOURCE = '/Game/Workshop/Player/OakumLeather/M_OL_Sable'
CLOTH = ('M_CC_Skirt', 'M_CC_Lining', OWN, WAIST)
INSIDE_OUT = ('M_CC_Rope', 'M_CC_Binding')
LIFT = float(os.environ.get('TORRID_COAT_LIFT') or 2.2)
# Full lift below 5% reflectance, none above 35%.
CODE = 'float l = dot(C, float3(.2126, .7152, .0722)); return C * lerp(K, 1., smoothstep(.05, .35, l));'
eal, mel, P = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty

# In the pose the coat was cut in: everything between the arms. No cut in height: when he leans, its edge would come into view.
KEEP = 'float w = 21.5 - 5.2 * saturate((P.z - 98.) / 22.) + 1.8 * saturate((P.z - 122.) / 12.); return abs(P.x) < w ? 1. : 0.;'


def say(text):
    unreal.log('COATCLOTH ' + text)


def need(ok, text):
    if not ok:
        raise RuntimeError('COATCLOTH ' + text)


def load(path, kind):
    asset = unreal.load_asset(path)
    need(isinstance(asset, kind), '%s is %s, expected %s' % (path, type(asset).__name__, kind.__name__))
    return asset


def came_from(m, prop, slot):
    node = mel.get_material_property_input_node(m, prop)
    need(node, 'nothing feeds the %s of %s' % (slot, m.get_name()))
    return node, mel.get_material_property_input_node_output_name(m, prop)


need(1. <= LIFT <= 3., 'the lift must lie between 1 and 3')
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([DEST, '/Game/Workshop/Player/OakumLeather'], True)
mesh = load(MESH, unreal.SkeletalMesh)
source = load(SOURCE, unreal.Material)
for name in (OWN, WAIST):
    if not eal.does_asset_exist(DEST + '/' + name):
        need(unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(name, DEST, source), 'could not copy ' + SOURCE)
materials = {name: load(DEST + '/' + name, unreal.Material) for name in CLOTH + INSIDE_OUT}

for name in CLOTH:
    m = materials[name]
    node, pin = came_from(m, P.MP_BASE_COLOR, 'colour')
    lift = next((x for x in mel.get_inputs_for_material_expression(m, node) if isinstance(x, unreal.MaterialExpressionScalarParameter)
                 and str(x.get_editor_property('parameter_name')) == 'CoatLift'), None)
    if lift:
        lift.set_editor_property('default_value', LIFT)
    else:
        say('%s: colour came from %s, pin "%s"' % (name, node.get_class().get_name(), pin))
        lift = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, -500)
        lift.set_editor_property('parameter_name', 'CoatLift')
        lift.set_editor_property('default_value', LIFT)
        curve = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -200, -400)
        curve.set_editor_property('code', CODE)
        curve.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        pins = []
        for word in ('C', 'K'):
            x = unreal.CustomInput()
            x.set_editor_property('input_name', word)
            pins.append(x)
        curve.set_editor_property('inputs', pins)
        need(mel.connect_material_expressions(node, pin, curve, 'C') and mel.connect_material_expressions(lift, '', curve, 'K')
             and mel.connect_material_property(curve, '', P.MP_BASE_COLOR), 'could not wire the lift of ' + name)

m = materials[WAIST]
keep = mel.get_material_property_input_node(m, P.MP_OPACITY_MASK)
if keep:
    need(isinstance(keep, unreal.MaterialExpressionCustom), 'the waist is cut by something else')
    keep.set_editor_property('code', KEEP)
else:
    need(m.get_editor_property('blend_mode') == unreal.BlendMode.BLEND_OPAQUE, 'the supplied cloth is not opaque')
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property('two_sided', True)     # the inside of the open collar
    rest = mel.create_material_expression(m, unreal.MaterialExpressionPreSkinnedPosition, -900, 900)
    carry = mel.create_material_expression(m, unreal.MaterialExpressionVertexInterpolator, -700, 900)
    keep = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -500, 900)
    keep.set_editor_property('code', KEEP)
    keep.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    x = unreal.CustomInput()
    x.set_editor_property('input_name', 'P')
    keep.set_editor_property('inputs', [x])
    need(mel.connect_material_expressions(rest, '', carry, '') and mel.connect_material_expressions(carry, '', keep, 'P')
         and mel.connect_material_property(keep, '', P.MP_OPACITY_MASK), 'could not wire the waist')

for name in INSIDE_OUT:
    m = materials[name]
    m.set_editor_property('two_sided', True)
    node, pin = came_from(m, P.MP_NORMAL, 'normal')
    if isinstance(node, unreal.MaterialExpressionMultiply):
        continue
    # Seen from behind, Unreal turns the whole normal round. Only its depth should turn, or raised threads would look sunken.
    turn = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 700)
    turn.set_editor_property('constant', unreal.LinearColor(-1., -1., 1., 1.))
    both = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -200, 600)
    need(mel.connect_material_expressions(node, pin, both, 'A') and mel.connect_material_expressions(turn, '', both, 'B')
         and mel.connect_material_property(both, '', P.MP_NORMAL), 'could not wire the normal of ' + name)

for name in (OWN, WAIST):
    mel.set_base_material_usage(materials[name], unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
for m in materials.values():
    mel.recompile_material(m)
filled, worn = [], 0
for slot in mesh.get_editor_property('materials'):
    c = slot.copy()
    if str(c.get_editor_property('material_slot_name')) in ('CC_Supplied', 'CC_Upper'):
        c.set_editor_property('material_interface', materials[OWN])
        worn += 1
    filled.append(c)
need(worn == 2, '%d slots wear the supplied cloth, expected 2' % worn)
mesh.set_editor_property('materials', filled)

# Nothing is saved before this line, and never a /Game package.
for name in CLOTH + INSIDE_OUT:
    need(eal.save_asset(DEST + '/' + name, only_if_is_dirty=False), 'could not save ' + name)
need(eal.save_asset(MESH, only_if_is_dirty=False), 'could not save the mesh')
say('lift %.2f on %s; both sides drawn on %s' % (LIFT, ', '.join(CLOTH), ', '.join(INSIDE_OUT)))
unreal.log('COATCLOTH_OK')
