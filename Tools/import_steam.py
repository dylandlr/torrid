r"""Build the steam material for the rig physics in the UE 5.9 PythonScript commandlet.

.\Tools\ImportSteam.ps1            creates /Game/Workshop/Steam/M_Steam
.\Tools\ImportSteam.ps1 -Verify    recompiles it with rendering and checks its pins

UTidePhysics (Source/Torrid/TidePhysics.cpp) draws every puff of steam and every
condensation drop as a camera-facing quad in one procedural mesh. The quad's
vertex colour carries the tint and the opacity, the UV carries a 0..1 square.
This material turns that square into a soft radial disc, fades it where it
meets geometry and takes no texture, so no paid asset is involved.
"""
import sys
from pathlib import Path
import unreal as ue
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED, GRAPH, MP, TOOLS, props, wire, save

DEST = '/Game/Workshop/Steam'
NAME = 'M_Steam'


def build():
    if not ED.does_directory_exist(DEST):
        ED.make_directory(DEST)
    path = DEST + '/' + NAME
    asset = (ED.load_asset(path) if ED.does_asset_exist(path) else
             TOOLS.create_asset(NAME, DEST, ue.Material, ue.MaterialFactoryNew()))
    if not isinstance(asset, ue.Material):
        raise RuntimeError('Cannot create ' + path)
    GRAPH.delete_all_material_expressions(asset)

    def node(kind, x, y, **kwargs):
        obj = GRAPH.create_material_expression(asset, getattr(ue, 'MaterialExpression' + kind), x, y)
        if obj is None:
            raise RuntimeError('Cannot create ' + kind)
        return props(obj, **kwargs)

    # Radial disc from the quad's UV: 1 at the centre, 0 at the rim, eased.
    uv = node('TextureCoordinate', -1500, 0, coordinate_index=0)
    centred = node('Subtract', -1290, 0, const_b=.5)
    wire(uv, centred, 'A')
    doubled = node('Multiply', -1100, 0, const_b=2.)
    wire(centred, doubled, 'A')
    radial2 = node('DotProduct', -910, 0)
    wire(doubled, radial2, 'A')
    wire(doubled, radial2, 'B')
    inverted = node('OneMinus', -730, 0)
    wire(radial2, inverted)
    disc = node('Saturate', -570, 0)
    wire(inverted, disc)
    soft = node('Power', -410, 0, const_exponent=1.7)
    wire(disc, soft, 'Base')

    tint = node('VertexColor', -1100, 260, desc='Colour and opacity from UTidePhysics')
    alpha = node('ComponentMask', -880, 320, r=False, g=False, b=False, a=True)
    wire(tint, alpha)
    shaped = node('Multiply', -240, 180)
    wire(soft, shaped, 'A')
    wire(alpha, shaped, 'B')
    # Fade where a puff cuts through a wall or the street.
    fade = node('DepthFade', -60, 180, fade_distance_default=45., opacity_default=1.)
    wire(shaped, fade, 'InOpacity')

    # Unlit: the colour already carries the warmth of fresh steam against the
    # cooler grey of a spent puff, so it reads the same in sun and shade.
    glow = node('Multiply', -240, -200, const_b=1.)
    wire(tint, glow, 'A')
    for pin, src in ((MP.MP_EMISSIVE_COLOR, glow), (MP.MP_OPACITY, fade)):
        if not GRAPH.connect_material_property(src, '', pin):
            raise RuntimeError(f'Cannot wire {pin} on {NAME}')
    props(asset, blend_mode=ue.BlendMode.BLEND_TRANSLUCENT,
          shading_model=ue.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    cmd = ue.SystemLibrary.get_command_line().lower()
    if '-allowcommandletrendering' in cmd and '-nullrhi' not in cmd:
        errors = GRAPH.recompile_material(asset)
        if errors:
            raise RuntimeError(NAME + ': ' + str(errors))
    for pin, src in ((MP.MP_EMISSIVE_COLOR, glow), (MP.MP_OPACITY, fade)):
        if GRAPH.get_material_property_input_node(asset, pin) != src:
            raise RuntimeError(f'Missing {pin} on {NAME}')
    save(asset)
    ue.log(f'VEY_STEAM material {asset.get_path_name()} saved with {GRAPH.get_num_material_expressions(asset)} nodes')


def verify():
    asset = ED.load_asset(DEST + '/' + NAME)
    if not isinstance(asset, ue.Material):
        raise RuntimeError('Missing ' + NAME)
    errors = GRAPH.recompile_material(asset)
    if errors:
        raise RuntimeError(NAME + ': ' + str(errors))
    if asset.get_editor_property('blend_mode') != ue.BlendMode.BLEND_TRANSLUCENT:
        raise RuntimeError(NAME + ' is not translucent')
    if asset.get_editor_property('shading_model') != ue.MaterialShadingModel.MSM_UNLIT:
        raise RuntimeError(NAME + ' is not unlit')
    for pin in (MP.MP_EMISSIVE_COLOR, MP.MP_OPACITY):
        if not GRAPH.get_material_property_input_node(asset, pin):
            raise RuntimeError(f'{NAME} has nothing on {pin}')
    ue.log(f'VEY_STEAM verified {asset.get_path_name()}')


if '-verifysteam' in ue.SystemLibrary.get_command_line().lower():
    verify()
else:
    build()
ue.log('VEY_STEAM_OK')
