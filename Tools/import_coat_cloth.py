"""Import Oakum's cloth coat to /OakumClockHelmet/Coat. Run Tools/ImportCoatCloth.ps1.

The coat gets a skeleton of its own. Bound to the body's shared skeleton, its 303 cloth bones would be added to that one and
change every garment. No /Game package is ever saved. Only the look-only step has run in Unreal so far.
"""
import os
import unreal

LOOK = bool(os.environ.get('TORRID_COAT_LOOK'))
SRC = os.environ.get('TORRID_COAT_FROM', '')
DEST = '/OakumClockHelmet/Coat'
MESH = 'SK_Rigger_CoatCloth'
LIVE = '/Game/Workshop/Player/OakumLeather/'
GARMENTS = ('Live/SK_Rigger_Base', 'SK_Rigger_Legs', 'SK_Rigger_Boot', 'SK_Rigger_Belt', 'SK_Rigger_Hide', 'SK_Rigger_Coat', 'SK_Rigger_Trim',
            'SK_Rigger_Mantle', 'SK_Rigger_Sleeves', 'SK_Rigger_Hood', 'SK_Rigger_Seams')
BONES = 64 + 303
WHOLE = 69609       # more means the garments repeat parts, less means a part is drawn elsewhere
# slot: colour, normal, roughness map or value, metal, plain colour
LOOKS = {
    'CC_Rope': ('Rope', .85, 0.), 'CC_Skirt': ('Skirt', None, 0.), 'CC_Binding': ('Binding', .62, 0.), 'CC_Lining': ('Lining', .8, 0.),
    'CC_Strap': ('Strap', .6, 0.), 'CC_Steel': ((.36, .33, .28), .42, 1.), 'CC_Iron': ((.075, .062, .052), .55, 1.),
}
eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
sms = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)


def say(text):
    unreal.log('COATCLOTH ' + text)


def need(ok, text):
    if not ok:
        raise RuntimeError('COATCLOTH ' + text)


def setp(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def bring(filename, name, **more):
    task = setp(unreal.AssetImportTask(), filename=os.path.join(SRC, filename), destination_path=DEST, destination_name=name,
                automated=True, replace_existing=False, save=False, **more)
    tools.import_asset_tasks([task])
    asset = unreal.load_asset(DEST + '/' + name)
    need(asset, 'could not import ' + filename)
    return asset


# Who draws the supplied coat today: these are the sections to hide while the new coat is worn.
supplied, total = None, 0
for key in GARMENTS:
    path = LIVE + key + '.' + key.rsplit('/', 1)[-1]
    mesh = unreal.load_asset(path)
    if not mesh:
        say('no ' + key)
        continue
    slots = {str(m.get_editor_property('material_slot_name')): m.get_editor_property('material_interface') for m in mesh.get_editor_property('materials')}
    rows = [(str(x.get_editor_property('material_slot_name')), x.get_editor_property('num_triangles')) for x in sms.list_sections(mesh, 0)]
    say('garment %s %s' % (key, rows))
    if key != 'Live/SK_Rigger_Base':
        total += sum(n for name, n in rows if name.startswith('OL_Sable'))
    for name, material in slots.items():
        if name.startswith('OL_Sable') and material:
            supplied = supplied or material
            say('  %s is drawn with %s' % (name, material.get_path_name()))
say('the garments without the base draw %d triangles of the supplied coat; the whole coat has %d' % (total, WHOLE))
if LOOK:
    unreal.log('COATCLOTH_OK looked only')
else:
    need(supplied, 'no garment draws the supplied coat (slot OL_Sable)')
    need(not eal.does_asset_exist(DEST + '/' + MESH), 'the coat is imported already; move its folder aside to import again')
    maps = {}
    for look in ('Rope', 'Skirt', 'Binding', 'Lining', 'Strap'):
        for kind in ('Color', 'Normal') + (('Rough',) if look == 'Skirt' else ()):
            tex = bring('T_Coat_%s_%s.png' % (look, kind), 'T_Coat_%s_%s' % (look, kind))
            setp(tex, srgb=kind == 'Color')
            if kind == 'Normal':        # painted with green up, as Blender reads it
                setp(tex, compression_settings=unreal.TextureCompressionSettings.TC_NORMALMAP, flip_green_channel=True)
            elif kind == 'Rough':
                setp(tex, compression_settings=unreal.TextureCompressionSettings.TC_MASKS)
            maps[look, kind] = tex

    materials = {'CC_Supplied': supplied, 'CC_Upper': supplied}   # CC_Upper: torso and sleeves, left out when looking down
    for slot, (look, rough, metal) in LOOKS.items():
        m = tools.create_asset('M_' + slot, DEST, unreal.Material, unreal.MaterialFactoryNew())
        P = unreal.MaterialProperty

        def wire(kind, value, target, y):
            if isinstance(value, unreal.Texture):
                e = setp(mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -400, y), texture=value, sampler_type=kind)
                pin = 'R' if kind == unreal.MaterialSamplerType.SAMPLERTYPE_MASKS else 'RGB'
            elif isinstance(value, tuple):
                e = setp(mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, y), constant=unreal.LinearColor(*value, 1.))
                pin = ''
            else:
                e = setp(mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, y), r=value)
                pin = ''
            need(mel.connect_material_property(e, pin, target), 'could not wire %s' % slot)

        kinds = unreal.MaterialSamplerType
        wire(kinds.SAMPLERTYPE_COLOR, look if isinstance(look, tuple) else maps[look, 'Color'], P.MP_BASE_COLOR, -200)
        wire(kinds.SAMPLERTYPE_MASKS, maps[look, 'Rough'] if rough is None else rough, P.MP_ROUGHNESS, 100)
        wire(kinds.SAMPLERTYPE_COLOR, metal, P.MP_METALLIC, 300)
        if not isinstance(look, tuple):
            wire(kinds.SAMPLERTYPE_NORMAL, maps[look, 'Normal'], P.MP_NORMAL, 500)
            wire(kinds.SAMPLERTYPE_COLOR, .25, P.MP_SPECULAR, 700)
        mel.set_base_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
        mel.recompile_material(m)
        materials[slot] = m

    ui = setp(unreal.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=True,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, import_materials=False, import_textures=False,
              import_animations=False, create_physics_asset=False)
    setp(ui.get_editor_property('skeletal_mesh_import_data'), import_morph_targets=False, convert_scene=True, convert_scene_unit=True,
         normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = bring(MESH + '.fbx', MESH, options=ui, factory=unreal.FbxFactory())
    need(isinstance(mesh, unreal.SkeletalMesh), 'the FBX made no skinned mesh')
    own = mesh.get_editor_property('skeleton')
    need(own.get_path_name().startswith(DEST + '/'), 'the coat took a shared skeleton: ' + own.get_path_name())
    bones = {str(b.get_editor_property('name')): b.get_editor_property('component_transform').translation for b in sms.list_bones(mesh)}
    need(len(bones) == BONES, '%d bones, expected %d' % (len(bones), BONES))
    # The body's bones must lie where the body has them.
    body = unreal.load_asset(LIVE + 'SK_Rigger_Legs.SK_Rigger_Legs')
    worst = max((bones[n] - b.get_editor_property('component_transform').translation).length()
                for b in sms.list_bones(body) for n in [str(b.get_editor_property('name'))] if n in bones)
    say('bones %d, worst distance from the body %.4f cm' % (len(bones), worst))
    need(worst < .05, 'the bones do not lie on the body')

    filled = []
    for m in mesh.get_editor_property('materials'):
        c = m.copy()
        name = str(c.get_editor_property('material_slot_name'))
        need(name in materials, 'unknown slot ' + name)
        filled.append(setp(c, material_interface=materials[name]))
    setp(mesh, materials=filled)
    say('sections %s' % [(str(x.get_editor_property('material_slot_name')), x.get_editor_property('num_triangles')) for x in sms.list_sections(mesh, 0)])
    for path in eal.list_assets(DEST):
        need(eal.save_asset(path, only_if_is_dirty=False), 'could not save ' + path)
    unreal.log('COATCLOTH_OK')
