"""Build Torrid's editable materials in the UE 5.9 PythonScript commandlet.

Run with -run=pythonscript -script=<project>/Tools/materials.py -nullrhi
or replace -nullrhi with -AllowCommandletRendering to compile shaders as well.
Include -VerifyCourt with rendering enabled to compile the saved assets only.
"""
from pathlib import Path
import unreal as ue

ART = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())) / 'Art'
DEST = '/Game/Court'
ED = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
GRAPH = ue.MaterialEditingLibrary
TC = ue.TextureCompressionSettings
MP = ue.MaterialProperty
# Measured mean linear RGB of each source. Remove its average tint so the
# vertex palette can cover everything from gilded brass to oxidized copper.
SURFACES = {
    'Wood': ('lacquered_cherry_wood', (.025,.009,.0028),.72),
    'Brocade': ('quatrefoil_jacquard_fabric', (.296,.003,.011),.79),
    'Crag': ('rock_face_03',(.238,.147,.082),.93),
    'Granite': ('granite_tile_02',(.127,.078,.051),.78),
    'Velvet': ('velour_velvet',(.430,.024,.061),.74),
    'Stone': ('worn_cracked_plaster', (.21939, .16998, .09971), .47),
    'Metal': ('metal_plate', (.04956, .03408, .01256), .30),
    'Marble': ('marble_01', (.44337, .33815, .19465), .62),
}
SKY = 'qwantani_sunset_puresky_4k.hdr'


def props(obj, **kwargs):
    for key, value in kwargs.items():
        obj.set_editor_property(key, value)
    return obj


def save(asset):
    if not ED.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError('Could not save ' + asset.get_path_name())


def texture(filename, compression):
    source = ART / filename
    target = DEST + '/' + source.stem
    if not source.exists():
        raise FileNotFoundError(source)
    if ED.does_asset_exist(target):
        tex = ED.load_asset(target)
    else:
        job = props(ue.AssetImportTask(), filename=source.as_posix(), destination_path=DEST,
                    factory=ue.TextureFactory(), automated=True, save=False, replace_existing=False)
        TOOLS.import_asset_tasks([job])
        results = job.get_objects()
        if len(results) != 1:
            raise RuntimeError(f'{filename} imported {len(results)} objects')
        tex = results[0]
    expected = ue.TextureCube if filename == SKY else ue.Texture2D
    if not isinstance(tex, expected) or tex.get_name() != source.stem:
        raise RuntimeError(f'Expected {expected} at {target}, got {tex}')
    props(tex, compression_settings=compression, srgb=compression == TC.TC_DEFAULT)
    if compression == TC.TC_NORMALMAP:
        props(tex, flip_green_channel=False)
    if filename == SKY:
        props(tex, max_texture_size=1024)
    save(tex)
    ue.log(f'Court texture {tex.get_name()} {compression}')
    return tex


def wire(src, dst, pin='', output=''):
    if not GRAPH.connect_material_expressions(src, output, dst, pin):
        raise RuntimeError(f'Failed to connect {src.get_name()}.{output} to {dst.get_name()}.{pin}')


class Material:
    def __init__(self, name):
        path = DEST + '/' + name
        self.asset = (ED.load_asset(path) if ED.does_asset_exist(path) else
                      TOOLS.create_asset(name, DEST, ue.Material, ue.MaterialFactoryNew()))
        if not isinstance(self.asset, ue.Material):
            raise RuntimeError('Cannot create material ' + path)
        GRAPH.delete_all_material_expressions(self.asset)
        self.outputs = {}

    def node(self, kind, x, y, **kwargs):
        cls = getattr(ue, 'MaterialExpression' + kind)
        obj = GRAPH.create_material_expression(self.asset, cls, x, y)
        if obj is None:
            raise RuntimeError('Cannot create ' + kind)
        return props(obj, **kwargs)

    def rgb(self, x, y, values):
        return self.node('Constant3Vector', x, y, constant=ue.LinearColor(*values, 1.0))

    def binary(self, op, x, y, a, b, **kwargs):
        node = self.node(op, x, y, **kwargs)
        wire(a, node, 'A')
        if isinstance(b, (int, float)):
            props(node, const_b=float(b))
        else:
            wire(b, node, 'B')
        return node

    def channel(self, source, x, y, channel):
        node = self.node('ComponentMask', x, y, r=channel == 'r', g=channel == 'g', b=channel == 'b', a=channel == 'a')
        wire(source, node)
        return node

    def commit(self, unlit=False, sky=False):
        if unlit:
            props(self.asset, shading_model=ue.MaterialShadingModel.MSM_UNLIT)
        for prop, node in self.outputs.items():
            if not GRAPH.connect_material_property(node, '', prop):
                raise RuntimeError(f'Cannot wire {prop} on {self.asset.get_name()}')
        # Setting these after the graph is complete also triggers PostEditChange
        # (parameter discovery and graph refresh) in headless commandlets.
        props(self.asset, two_sided=True, is_sky=sky)
        cmd = ue.SystemLibrary.get_command_line().lower()
        if '-allowcommandletrendering' in cmd and '-nullrhi' not in cmd:
            errors = GRAPH.recompile_material(self.asset)
            if errors:
                raise RuntimeError(self.asset.get_name() + ': ' + str(errors))
        for prop, node in self.outputs.items():
            if GRAPH.get_material_property_input_node(self.asset, prop) != node:
                raise RuntimeError(f'Missing {prop} on {self.asset.get_name()}')
        save(self.asset)
        ue.log(f'Court material {self.asset.get_name()} saved with {GRAPH.get_num_material_expressions(self.asset)} nodes')


def surface(name, stem, mean, strength):
    m = Material('M_' + name)

    def sample(suffix, compression, y):
        tex = texture(stem + '_' + suffix + '_2k.jpg', compression)
        return m.node('TextureSample', -1410, y, texture=tex, const_coordinate=0)

    color = sample('diff', TC.TC_DEFAULT, -630)
    grain = sample('rough', TC.TC_ALPHA, 290)
    normal = sample('nor_dx', TC.TC_NORMALMAP, 650)
    tint = m.node('VertexColor', -730, -230, desc='Linear palette')
    normalized = m.binary('Divide', -1120, -490, color, m.rgb(-1410, -335, mean))
    pattern = m.node('LinearInterpolate', -885, -487, const_a=1., const_alpha=strength)
    wire(normalized, pattern, 'B')
    base = m.binary('Multiply', -495, -368, tint, pattern)
    clamped = m.node('Saturate', -228, -368)
    wire(base, clamped)
    pbr = m.node('TextureCoordinate', -1410, 74, coordinate_index=1, desc='Roughness / metallic')
    metallic = m.channel(pbr, -855, 32, 'g')
    roughness = m.channel(pbr, -1080, 190, 'r')
    grain_r = m.channel(grain, -1080, 390, 'r')
    mix = m.binary('LinearInterpolate', -700, 235, roughness, grain_r, const_alpha=.29)
    lumens = m.node('TextureCoordinate', -1100, 575, coordinate_index=2, desc='Emission scale')
    glow = m.binary('Multiply', -331, 414, tint, m.channel(lumens, -795, 570, 'r'))
    m.outputs = {MP.MP_BASE_COLOR: clamped, MP.MP_ROUGHNESS: mix, MP.MP_METALLIC: metallic,
                 MP.MP_NORMAL: normal, MP.MP_EMISSIVE_COLOR: glow}
    m.commit()


def fixtures():
    m = Material('M_Light')
    color = m.node('VertexColor', -620, 0)
    m.outputs[MP.MP_EMISSIVE_COLOR] = m.binary('Multiply', -318, 0, color, 6.)
    m.commit(unlit=True)


def sky():
    tex = texture(SKY, TC.TC_HDR_COMPRESSED)
    m = Material('M_Sky')
    # A cubemap requires the direction from the eye to the sky. Rotate the
    # lookup by the inverse yaw so positive degrees move the sun toward +Y.
    view = m.node('CameraVectorWS', -2010, 300)
    look = m.binary('Multiply', -1780, 300, view, -1.)
    yaw = m.node('ScalarParameter', -1780, -96, parameter_name='Yaw', default_value=0.)
    delta = m.node('RotateAboutAxis', -1450, -30, period=360.)
    wire(m.rgb(-1780, -312, (0., 0., -1.)), delta, 'NormalizedRotationAxis')
    wire(yaw, delta, 'RotationAngle')
    wire(m.rgb(-1780, 87, (0., 0., 0.)), delta, 'PivotPoint')
    wire(look, delta, 'Position')
    direction = m.binary('Add', -1190, 40, look, delta)
    source = m.node('TextureSample', -977, 28, texture=tex)
    wire(direction, source)
    # Keep the original cloud dynamic range while taming the 59,000-unit
    # solar disc so a single subpixel cannot throw a large bloom streak.
    limit = m.binary('Min', -700, 30, source, 96.)
    tint = m.node('VectorParameter', -720, 225, parameter_name='Tint',
                  default_value=ue.LinearColor(1., 1., 1., 1.))
    tinted = m.binary('Multiply', -472, 23, limit, tint)
    level = m.node('ScalarParameter', -486, -156, parameter_name='Intensity', default_value=1.)
    m.outputs[MP.MP_EMISSIVE_COLOR] = m.binary('Multiply', -239, 26, tinted, level)
    m.commit(unlit=True, sky=True)


def verify():
    for name in (*SURFACES.keys(), 'Light', 'Sky'):
        mat = ED.load_asset(DEST + '/M_' + name)
        if not isinstance(mat, ue.Material):
            raise RuntimeError('Missing material ' + name)
        errors = GRAPH.recompile_material(mat)
        if errors:
            raise RuntimeError(mat.get_name() + ': ' + str(errors))
        if name == 'Sky':
            scalars = set(map(str, GRAPH.get_scalar_parameter_names(mat)))
            vectors = set(map(str, GRAPH.get_vector_parameter_names(mat)))
            if not {'Intensity', 'Yaw'} <= scalars or 'Tint' not in vectors:
                raise RuntimeError(f'Sky parameters missing. Found {scalars}, {vectors}')
        ue.log(f'Court compiled {mat.get_name()}')


if __name__=='materials':
    pass
elif '-verifycourt' in ue.SystemLibrary.get_command_line().lower():
    verify()
else:
    if not ED.does_directory_exist(DEST):
        ED.make_directory(DEST)
    extra = '-extension' in ue.SystemLibrary.get_command_line().lower()
    for key, values in SURFACES.items():
        if not extra or key not in ('Stone','Metal','Marble'):
            surface(key, *values)
    if not extra:
        fixtures()
        sky()
ue.log('TORRID_COURT_READY')
