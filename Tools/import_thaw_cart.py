"""Import the ice porter's thaw cart to the plugin StoryMotion. Run Tools/ImportThawCart.ps1 -Folder <folder>

The folder holds SK_ThawCart.fbx and nine textures, made by Tools/thaw_cart (bake.py: lay, body, metal, ice, join). They are not in
git: ThawCart_1.zip in the project's shared folder human-motion/thaw-cart. Nothing that is there already is replaced. The game uses the cart
unless -PlainCart is given (Source/Torrid/CartWorks.inl), and checks the joints again when it hangs it.

With -IceOnly nothing is imported: only the graph of M_ThawCart_Ice, which must be there, is made again.
"""
import hashlib, os
import unreal

ICE_ONLY = os.environ.get('TORRID_THAW_CART_ICE') == '1'
FOLDER = os.environ.get('TORRID_THAW_CART', '').replace('\\', '/').rstrip('/')
DEST = '/StoryMotion/ThawCart'
FILES = {
    'SK_ThawCart.fbx': '81b28cc7e73f3f7bf8957ddf7df2565f07dd862e7f25e9f888e6c0cd30cae0eb',
    'T_ThawCart_Body_C.png': 'c2fed9370b73ef16ce2908f779f6c479682ebb6a66d25a733594a9f2f0e55d96',
    'T_ThawCart_Body_ORM.png': '18c9459b72838ffbc950109fed78cde3f03a075e1e614d3d9fcb2d033a8d9f62',
    'T_ThawCart_Body_N.png': '42e8cd18fc6fecce8658b4eeeaa5b2e3d69290af3d876a9e9d18b525b816a4f2',
    'T_ThawCart_Metal_C.png': 'b3973cab9cf09f1794306c39be8a3ff68c5f8bb5ffad6d6405338d86cb648f6b',
    'T_ThawCart_Metal_ORM.png': '7a7684c90526fab26778f73c60bf307ecd4d5ee5b7efc9c4dddb3531d6059b04',
    'T_ThawCart_Metal_N.png': 'e1c290463725edcd57f6964ace40fbba079ad0429a4def0012d68ea1ff6ef0b6',
    'T_ThawCart_Ice_C.png': '8f32524d7d2e0b095e28737464b49bafc6759d8abc7808f7377fa7812ad0bc3f',
    'T_ThawCart_Ice_ORM.png': 'f2979187b4081236034ae5c3a409ddd8d4190d783de92c42aae401e76c097b41',
    'T_ThawCart_Ice_N.png': '7c91c8e2452b1428be07fcb79421b2029e8a44641f9ed48c6fcfaadf7500e6c1',
}
eal, lib = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
P = unreal.MaterialProperty


def need(ok, text):
    if not ok:
        raise RuntimeError('THAWCART ' + text)


def setp(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


root = os.path.realpath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
there = os.path.realpath(os.path.join(root, 'Plugins', 'StoryMotion', 'Content'))
need(os.path.normcase(there).startswith(os.path.normcase(root) + os.sep), 'the target folder is a link out of this checkout: ' + there)
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/StoryMotion'], True)
need(eal.does_directory_exist('/StoryMotion'), 'the plugin StoryMotion is not mounted')
need(ICE_ONLY or not os.path.isdir(os.path.join(there, 'ThawCart')) or not os.listdir(os.path.join(there, 'ThawCart')), 'there is a thaw cart already: move Plugins/StoryMotion/Content/ThawCart aside first')
for name, sha in () if ICE_ONLY else FILES.items():
    with open(FOLDER + '/' + name, 'rb') as f:
        need(hashlib.sha256(f.read()).hexdigest() == sha, name + ' is not the file this script was written for')


def bring(name, factory, **options):
    target = name.rsplit('.', 1)[0]
    task = setp(unreal.AssetImportTask(), filename=FOLDER + '/' + name, destination_path=DEST, destination_name=target, factory=factory,
                automated=True, replace_existing=False, save=False, **options)
    tools.import_asset_tasks([task])
    asset = unreal.load_asset(DEST + '/' + target)
    need(asset is not None, name + ': the import made nothing')
    return asset


def texture(name):
    kind = name.rsplit('_', 1)[1].split('.')[0]
    C = unreal.TextureCompressionSettings
    t = bring(name, unreal.TextureFactory())
    # Blender's normal maps have their green the other way up.
    setp(t, compression_settings={'C': C.TC_DEFAULT, 'N': C.TC_NORMALMAP, 'ORM': C.TC_MASKS}[kind], srgb=kind == 'C', flip_green_channel=kind == 'N')
    need(eal.save_loaded_asset(t, False), 'cannot save ' + name)
    return t


def node(m, kind, y, x=-500, **values):
    return setp(lib.create_material_expression(m, getattr(unreal, 'MaterialExpression' + kind), x, y), **values)


def ice(m, colour, out):
    # The texture is white all over because the model it was made for lets light through. Solid ice needs its own
    # colour: deep and blue-green where the block is clear, pale where it is cloudy and where it is seen from the side.
    def wire(a, pin, b, to):
        need(lib.connect_material_expressions(a, pin, b, to), 'Ice: cannot wire ' + to)

    clear = node(m, 'Subtract', -700, -400, const_b=.70)
    wire(colour, 'R', clear, 'A')
    cloud = node(m, 'Multiply', -700, -250, const_b=2.4)
    wire(clear, '', cloud, 'A')
    cloudy = node(m, 'Saturate', -700, -100)
    wire(cloud, '', cloudy, '')
    side = node(m, 'Fresnel', -900, -400, exponent=3., base_reflect_fraction=0.)
    rim = node(m, 'Multiply', -900, -250, const_b=.6)
    wire(side, '', rim, 'A')
    both = node(m, 'Add', -800, 0)
    wire(cloudy, '', both, 'A')
    wire(rim, '', both, 'B')
    pale = node(m, 'Saturate', -800, 100)
    wire(both, '', pale, '')
    mix = node(m, 'LinearInterpolate', -800, 250)
    wire(node(m, 'Constant3Vector', -1000, 100, constant=unreal.LinearColor(.10, .28, .35, 1)), '', mix, 'A')
    wire(node(m, 'Constant3Vector', -1000, 250, constant=unreal.LinearColor(.52, .68, .73, 1)), '', mix, 'B')
    wire(pale, '', mix, 'Alpha')
    out(mix, '', P.MP_BASE_COLOR)


def material(name):
    if ICE_ONLY:
        m = unreal.load_asset(DEST + '/M_ThawCart_' + name)
        need(m is not None, 'there is no M_ThawCart_%s here: import the cart first' % name)
        lib.delete_all_material_expressions(m)
        return graph(m, name)
    m = tools.create_asset('M_ThawCart_' + name, DEST, unreal.Material, unreal.MaterialFactoryNew())
    need(m is not None, 'cannot make the material ' + name)
    for use in (unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH, unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS):
        lib.set_base_material_usage(m, use, True)
    return graph(m, name)


def graph(m, name):
    def out(n, pin, prop):
        need(lib.connect_material_property(n, pin, prop), '%s: cannot wire %s' % (name, prop))
    if name in ('Body', 'Metal', 'Ice'):
        S = unreal.MaterialSamplerType
        for k, y, sampler in (('C', -400, S.SAMPLERTYPE_COLOR), ('ORM', 0, S.SAMPLERTYPE_MASKS), ('N', 400, S.SAMPLERTYPE_NORMAL)):
            n = node(m, 'TextureSample', y, texture=TEXTURES['T_ThawCart_%s_%s' % (name, k)], sampler_type=sampler)
            if k == 'C' and name == 'Ice':
                ice(m, n, out)
            elif k == 'C':
                out(n, 'RGB', P.MP_BASE_COLOR)
            elif k == 'N':
                out(n, 'RGB', P.MP_NORMAL)
            else:
                out(n, 'G', P.MP_ROUGHNESS)
                out(n, 'B', P.MP_METALLIC)
    elif name == 'Glass':
        setp(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        out(node(m, 'Constant3Vector', -200, constant=unreal.LinearColor(.75, .82, .8, 1)), '', P.MP_BASE_COLOR)
        out(node(m, 'Constant', 0, r=.06), '', P.MP_ROUGHNESS)
        out(node(m, 'Constant', 200, r=.14), '', P.MP_OPACITY)
    else:
        out(node(m, 'Constant3Vector', 0, constant=unreal.LinearColor(9, 3.6, .8, 1)), '', P.MP_EMISSIVE_COLOR)
    need(not lib.recompile_material(m), 'the material %s does not compile' % name)
    need(eal.save_loaded_asset(m, False), 'cannot save the material ' + name)
    return m


if ICE_ONLY:
    TEXTURES = {n: unreal.load_asset(DEST + '/' + n) for n in ('T_ThawCart_Ice_C', 'T_ThawCart_Ice_ORM', 'T_ThawCart_Ice_N')}
    need(all(TEXTURES.values()), 'the ice has no textures here: import the cart first')
    material('Ice')
    unreal.log('THAWCART ice OK')
else:
    TEXTURES = {n[:-4]: texture(n) for n in FILES if n.endswith('.png')}
    unreal.log('THAWCART %d textures' % len(TEXTURES))
    MATERIALS = {n: material(n) for n in ('Body', 'Metal', 'Ice', 'Glass', 'Flame')}
    unreal.log('THAWCART %d materials' % len(MATERIALS))

    ui = setp(unreal.FbxImportUI(), automated_import_should_detect_type=False, import_as_skeletal=True, import_mesh=True, import_animations=False,
              create_physics_asset=False, import_materials=False, import_textures=False, override_full_name=True, mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    setp(ui.get_editor_property('skeletal_mesh_import_data'), import_morph_targets=True, convert_scene=True, convert_scene_unit=True,
         normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS, use_t0_as_ref_pose=False)
    mesh = bring('SK_ThawCart.fbx', unreal.FbxFactory(), options=ui)
    need(isinstance(mesh, unreal.SkeletalMesh), 'the cart is no skeletal mesh')
    need(mesh.get_editor_property('skeleton') is not None, 'the cart has no skeleton')
    slots, seen = mesh.get_editor_property('materials'), set()
    for slot in slots:
        tag = str(slot.get_editor_property('material_slot_name')).split('.')[0].replace('M_ThawCart_', '')
        need(tag in MATERIALS, 'unknown material slot ' + tag)
        seen.add(tag)
        slot.set_editor_property('material_interface', MATERIALS[tag])
    need(seen == set(MATERIALS), 'material slots missing: %s' % sorted(set(MATERIALS) - seen))
    setp(mesh, materials=slots)
    morphs = {i.get_name() for i in mesh.get_editor_property('morph_targets')}
    need({'run_a', 'run_b'} <= morphs, 'the chains cannot run, only these shapes came in: %s' % sorted(morphs))
    box = mesh.get_bounds()
    size = [round(v, 1) for v in (box.box_extent.x * 2, box.box_extent.y * 2, box.box_extent.z * 2)]
    unreal.log('THAWCART size %s cm (about 88, 229, 114 plus a margin), shapes %s' % (size, sorted(morphs)))
    need(80 < size[0] < 200 and 200 < size[1] < 400 and 100 < size[2] < 250, 'wrong size: %s' % size)
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    if not sub.regenerate_lod(mesh, new_lod_count=4, regenerate_even_if_imported=False, generate_base_lod=False):
        unreal.log_warning('THAWCART has no lighter versions: the full model shows at every distance')
    unreal.log('THAWCART points %s' % [sub.get_num_verts(mesh, i) for i in range(sub.get_lod_count(mesh))])
    need(eal.save_loaded_asset(mesh.get_editor_property('skeleton'), False) and eal.save_loaded_asset(mesh, False), 'cannot save the cart')
    unreal.log('THAWCART OK')
