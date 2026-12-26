"""Import Oakum's new upper coat, trousers and the skirt that goes with them to /OakumClockHelmet/Outfit. Run Tools/ImportCoatCloth.ps1 -Outfit <folder>.

All three get skeletons of their own and no /Game package is ever saved. Lining and strap textures come from the cloth coat,
which must be imported first. PlayerOutfit.inl wears the result; the *.ofld files beside it say how the fold shapes are mixed.
"""
import os
import unreal

SRC = os.environ.get('TORRID_COAT_FROM', '')
DEST = '/OakumClockHelmet/Outfit'
COAT = '/OakumClockHelmet/Coat/T_Coat_'
LIFT = float(os.environ.get('TORRID_COAT_LIFT') or 1.)
MESHES = {'SK_Rigger_CoatUpper': 8, 'SK_Rigger_Trousers': 3, 'SK_Rigger_CoatSkirt': 0}    # name: material slots, 0 = the cloth coat's own
CLOTH = 303     # the skirt's cloth bones
LONG = os.path.isfile(os.path.join(SRC, 'T_Hide_Color.png'))     # the long leather coat: other slots, other cage
SHAPES = ['F%d_%02d' % (s, k) for s in range(2) for k in range(40)]
SHARED = ('Lining_Color', 'Lining_Normal', 'Strap_Color', 'Strap_Normal')
MAPS = ('T_Coat_Color', 'T_Coat_Normal', 'T_Coat_Wrinkle', 'T_Coat_WrinkleMask', 'T_Leather_Color', 'T_Leather_Normal', 'T_Twill_Color',
        'T_Twill_Normal', 'T_Trousers_Color', 'T_Trousers_Normal')
# slot: colour map or colour, normal map, roughness, specular, metal, tiling, gain, fuzz of the fibres, extra weave tiling
LOOKS = {
    'CU_Cloth': ('T_Coat_Color', 'T_Coat_Normal', .82, .22, 0., 1., 1., .12, 4.9),
    'CU_Sheetleather': ('T_Coat_Color', 'T_Coat_Normal', .52, .4, 0., 1., 1., 0., 0.),
    'CU_Leather': ('T_Leather_Color', 'T_Leather_Normal', .52, .4, 0., 1., 1., 0., 0.),
    'CU_Strap': ('Strap_Color', 'Strap_Normal', .55, .38, 0., 1., 1.15, 0., 0.),
    'CU_Steel': ((.36, .33, .28), None, .4, .5, 1., 1., 1., 0., 0.),
    'CU_Brass': ((.42, .27, .10), None, .38, .5, 1., 1., 1., 0., 0.),
    'CU_Canvas2': ('T_Twill_Color', 'T_Twill_Normal', .88, .15, 0., .35, 1., .12, 0.),
    'CU_Lining': ('Lining_Color', 'Lining_Normal', .8, .15, 0., .12, 1., 0., 0.),
    'CT_Cloth': ('T_Trousers_Color', 'T_Trousers_Normal', .93, .12, 0., 1., 1., .1, 3.2),
    'CT_Strap': ('Strap_Color', 'Strap_Normal', .6, .35, 0., 1., 1., 0., 0.),
    'CT_Steel': ((.36, .33, .28), None, .42, .5, 1., 1., 1., 0., 0.),
}
if LONG:
    MESHES['SK_Rigger_CoatUpper'], CLOTH = 4, 288
    MAPS = ('T_Hide_Color', 'T_Hide_Normal', 'T_Hide_Mask', 'T_Leather_Normal', 'T_Twill_Normal', 'T_Trousers_Color', 'T_Trousers_Normal')
    LOOKS = {k: v for k, v in LOOKS.items() if k.startswith('CT_')}
    LOOKS.update({      # roughness and metal by name: red and green of that map
        'CU_Hide': ('T_Hide_Color', 'T_Hide_Normal', 'T_Hide_Mask', .26, 'T_Hide_Mask', 1., 1., 0., 0.),
        'CU_Strap': ((.015, .011, .0085), 'T_Leather_Normal', .58, .4, 0., 1., 1., 0., 0.),
        'CU_Thread': ((.10, .085, .065), None, .8, .3, 0., 1., 1., 0., 0.),
        'CU_Brass': ((.32, .22, .10), None, .42, .5, 1., 1., 1., 0., 0.),
    })
# Fine creases by region: red elbow, green armpit, blue waist. The five amounts come from the pose (PlayerOutfit.inl).
CREASE = 'float2 s = float2(1. - Side.x, Side.x); return dot(s, float2(E0, E1)) * Mask.r + dot(s, float2(A0, A1)) * Mask.g + W * Mask.b;'
# Slopes add up; the depth stays the base's.
BLEND = 'return normalize(float3(N.xy + C.xy * K * 1.9 + D.xy * .35, N.z));'
eal, mel, P = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary, unreal.MaterialProperty
kinds = unreal.MaterialSamplerType
tools = unreal.AssetToolsHelpers.get_asset_tools()
sms = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)


def need(ok, text):
    if not ok:
        raise RuntimeError('COATCLOTH ' + text)


def setp(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def bring(filename, name, **more):
    need(os.path.isfile(os.path.join(SRC, filename)), 'missing ' + filename)
    task = setp(unreal.AssetImportTask(), filename=os.path.join(SRC, filename), destination_path=DEST, destination_name=name,
                automated=True, replace_existing=False, save=False, **more)
    tools.import_asset_tasks([task])
    asset = unreal.load_asset(DEST + '/' + name)
    need(asset, 'could not import ' + filename)
    return asset


for name in MESHES:
    need(not eal.does_asset_exist(DEST + '/' + name), name + ' is imported already; move its folder aside to import again')
maps = {}
for name in SHARED:
    maps[name] = unreal.load_asset(COAT + name)
    need(maps[name], 'the cloth coat is not imported here: no ' + COAT + name)
for name in MAPS:
    maps[name] = tex = bring(name + '.png', name)
    setp(tex, srgb=name.endswith('_Color'))
    if name.endswith(('_Normal', '_Wrinkle')):     # painted with green up, as Blender reads it
        setp(tex, compression_settings=unreal.TextureCompressionSettings.TC_NORMALMAP, flip_green_channel=True)
    elif name.endswith('Mask'):
        setp(tex, compression_settings=unreal.TextureCompressionSettings.TC_MASKS)

materials, bellies = {}, {}
for slot, (colour, normal, rough, spec, metal, tiling, gain, fuzz, weave) in LOOKS.items():
    m = tools.create_asset('M_' + slot, DEST, unreal.Material, unreal.MaterialFactoryNew())

    def node(kind, x, y, **values):
        return setp(mel.create_material_expression(m, getattr(unreal, 'MaterialExpression' + kind), x, y), **values)

    def join(a, pin, b, into):
        need(mel.connect_material_expressions(a, pin, b, into), 'could not wire %s of %s' % (into, slot))

    def out(a, pin, target):
        need(mel.connect_material_property(a, pin, target), 'could not wire %s' % slot)

    def number(value, target, y):
        out(node('Constant', -300, y, r=value), '', target)

    def custom(code, words, kind, x, y):
        inputs = []
        for word in words:
            i = unreal.CustomInput()
            i.set_editor_property('input_name', word)
            inputs.append(i)
        return node('Custom', x, y, code=code, output_type=kind, inputs=inputs)

    def picture(name, kind, y, tile):
        t = node('TextureSample', -900, y, texture=maps[name], sampler_type=kind)
        join(node('TextureCoordinate', -1150, y, coordinate_index=0, u_tiling=tile, v_tiling=tile), '', t, 'UVs')
        return t

    f3, f1 = unreal.CustomMaterialOutputType.CMOT_FLOAT3, unreal.CustomMaterialOutputType.CMOT_FLOAT1
    if isinstance(colour, str):
        c = picture(colour, kinds.SAMPLERTYPE_COLOR, -400, tiling)
        lift = node('ScalarParameter', -900, -550, parameter_name='CoatLift', default_value=LIFT * gain)
        tint = node('Multiply', -500, -400)
        join(c, 'RGB', tint, 'A')
        join(lift, '', tint, 'B')
        out(tint, '', P.MP_BASE_COLOR)
    else:
        out(node('Constant3Vector', -500, -400, constant=unreal.LinearColor(*colour, 1.)), '', P.MP_BASE_COLOR)
    if isinstance(rough, str):
        mask = picture(rough, kinds.SAMPLERTYPE_MASKS, 0, 1.)
        out(mask, 'R', P.MP_ROUGHNESS)
        out(mask, 'G', P.MP_METALLIC)
    else:
        number(rough, P.MP_ROUGHNESS, 0)
        number(metal, P.MP_METALLIC, 160)
    number(spec, P.MP_SPECULAR, 80)
    side = node('TextureCoordinate', -900, 1500, coordinate_index=1)
    if normal:
        n = picture(normal, kinds.SAMPLERTYPE_NORMAL, 300, tiling)
        if not weave:
            out(n, 'RGB', P.MP_NORMAL)
        else:
            d = picture('T_Twill_Normal', kinds.SAMPLERTYPE_NORMAL, 600, tiling * weave)
            both = custom(BLEND, ('N', 'D', 'C', 'K'), f3, -300, 500)
            join(n, 'RGB', both, 'N')
            join(d, 'RGB', both, 'D')
            if slot == 'CU_Cloth':
                join(picture('T_Coat_Wrinkle', kinds.SAMPLERTYPE_NORMAL, 900, 1.), 'RGB', both, 'C')
                amount = custom(CREASE, ('Side', 'Mask', 'E0', 'E1', 'A0', 'A1', 'W'), f1, -500, 1200)
                join(side, '', amount, 'Side')
                join(picture('T_Coat_WrinkleMask', kinds.SAMPLERTYPE_MASKS, 1200, 1.), 'RGB', amount, 'Mask')
                for i, word in enumerate(('E0', 'E1', 'A0', 'A1', 'W')):
                    s = node('ScalarParameter', -900, 1700 + 90 * i, parameter_name='Crease' + word, default_value=.15,
                             use_custom_primitive_data=True, primitive_data_index=i)
                    join(s, '', amount, word)
                join(amount, '', both, 'K')
            else:
                join(node('Constant3Vector', -500, 900, constant=unreal.LinearColor(0., 0., 1., 1.)), '', both, 'C')
                join(node('Constant', -500, 1000, r=0.), '', both, 'K')
            out(both, '', P.MP_NORMAL)
    if fuzz:
        setp(m, shading_model=unreal.MaterialShadingModel.MSM_CLOTH)
        out(node('Constant3Vector', -500, 2300, constant=unreal.LinearColor(.55 * fuzz, .6 * fuzz, .58 * fuzz, 1.)), '', P.MP_SUBSURFACE_COLOR)
        number(.5, P.MP_CUSTOM_DATA0, 2400)
    setp(m, two_sided=slot in ('CU_Strap', 'CT_Strap', 'CU_Canvas2'))
    # Looking down in first person: an instance that cuts the arms away (second UV set, y = 1 on the arms).
    keep = node('OneMinus', -300, 1600)
    y = node('ComponentMask', -600, 1600, r=False, g=True, b=False, a=False)
    join(side, '', y, '')
    join(y, '', keep, '')
    out(keep, '', P.MP_OPACITY_MASK)
    mel.set_base_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, True)
    mel.set_base_material_usage(m, unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS, True)
    mel.recompile_material(m)
    materials[slot] = m
    if slot.startswith('CU_'):
        b = tools.create_asset('MI_%s_Belly' % slot, DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(b, m)
        change = b.get_editor_property('base_property_overrides')
        setp(change, override_blend_mode=True, blend_mode=unreal.BlendMode.BLEND_MASKED, override_two_sided=True, two_sided=True)
        setp(b, base_property_overrides=change)
        mel.update_material_instance(b)

body = {str(b.get_editor_property('name')): b.get_editor_property('component_transform').translation
        for b in sms.list_bones(unreal.load_asset('/Game/Workshop/Player/OakumLeather/SK_Rigger_Legs.SK_Rigger_Legs'))}
for name, slots in MESHES.items():
    ui = setp(unreal.FbxImportUI(), automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=True,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, import_materials=False, import_textures=False,
              import_animations=False, create_physics_asset=False)
    # The file holds no normals for the shapes. Computed here, base and shapes get theirs the same way.
    setp(ui.get_editor_property('skeletal_mesh_import_data'), import_morph_targets=slots > 0, convert_scene=True, convert_scene_unit=True,
         normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS if slots
         else unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = bring(name + '.fbx', name, options=ui, factory=unreal.FbxFactory())
    need(isinstance(mesh, unreal.SkeletalMesh), name + ' made no skinned mesh')
    need(mesh.get_editor_property('skeleton').get_path_name().startswith(DEST + '/'), name + ' took a shared skeleton')
    bones = {str(b.get_editor_property('name')): b.get_editor_property('component_transform').translation for b in sms.list_bones(mesh)}
    cloth = {n for n in bones if n.startswith('coat_')}
    need(len(cloth) == (0 if slots else CLOTH), '%s: %d cloth bones' % (name, len(cloth)))
    for n in cloth:
        del bones[n]
    need(set(bones) <= set(body), 'bones the body lacks: %s' % sorted(set(bones) - set(body)))
    worst = max((bones[n] - body[n]).length() for n in bones)
    need(worst < .05, '%s: the bones lie %.3f cm off the body' % (name, worst))
    shapes = {str(s) for s in mesh.get_all_morph_target_names()}
    need(shapes == (set(SHAPES) if slots else set()), '%s: %d fold shapes, expected %d' % (name, len(shapes), len(SHAPES)))
    build = sms.get_lod_build_settings(mesh, 0)
    setp(build, use_full_precision_u_vs=True)      # half precision would shift the weave by two texels
    sms.set_lod_build_settings(mesh, 0, build)
    filled = []
    for slot in mesh.get_editor_property('materials'):
        c = slot.copy()
        name_ = str(c.get_editor_property('material_slot_name'))
        filled.append(setp(c, material_interface=materials.get(name_) or unreal.load_asset('/OakumClockHelmet/Coat/M_' + name_)))
        need(filled[-1].get_editor_property('material_interface'), 'no material for ' + name_)
    need(not slots or len(filled) == slots, '%s: %d slots' % (name, len(filled)))
    setp(mesh, materials=filled)
    unreal.log('COATCLOTH %s: %d bones, worst %.4f cm off, sections %s' % (name, len(bones), worst, [
        (str(x.get_editor_property('material_slot_name')), x.get_editor_property('num_triangles')) for x in sms.list_sections(mesh, 0)]))
for path in eal.list_assets(DEST):
    need(eal.save_asset(path, only_if_is_dirty=False), 'could not save ' + path)
unreal.log('COATCLOTH_OK')
