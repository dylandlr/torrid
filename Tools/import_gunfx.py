r"""Build the steam guns' effect materials in the UE 5.9 PythonScript commandlet.

.\Tools\ImportGunFX.ps1            creates /Game/Workshop/Armoury/FX
.\Tools\ImportGunFX.ps1 -Verify    compiles the saved materials with rendering

Needs T_GunCloud_Lacquer.png and T_GunCloud_Capstan.png in Art/Armoury/FX: the solved muzzle steam from
Tools/armoury/fx/cloud.py, packed by pack.py. Source/Torrid/GunFX.cpp drives the parameters named here.
"""
import sys
from pathlib import Path
import unreal as ue
sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials as mat
import gunfx
from materials import ED, GRAPH, MP, TC, TOOLS, props, wire, save

cmd = ue.SystemLibrary.get_command_line().lower()
verify = '-verifygunfx' in cmd
dest = mat.DEST = '/Game/Workshop/Armoury/FX'
if not verify and not ED.does_directory_exist(dest): ED.make_directory(dest)
BLEND, USE = ue.BlendMode, ue.MaterialUsage
CMOT = ue.CustomMaterialOutputType
T = {1: CMOT.CMOT_FLOAT1, 2: CMOT.CMOT_FLOAT2, 3: CMOT.CMOT_FLOAT3, 4: CMOT.CMOT_FLOAT4}


def cloud(gun):
    # A flat picture of 16 by 96 tiles, one slice each: 48 moments of 32 slices. gunfx.py reads it. No smaller mips, or neighbouring tiles would mix.
    name = 'T_GunCloud_' + gun
    if not verify:
        flat = mat.texture('Armoury/FX/%s.png' % name, TC.TC_VECTOR_DISPLACEMENTMAP)
        props(flat, srgb=False, mip_gen_settings=ue.TextureMipGenSettings.TMGS_NO_MIPMAPS, max_texture_size=4096, lod_bias=0, never_stream=True); save(flat)
    flat = ED.load_asset(dest + '/' + name); assert isinstance(flat, ue.Texture2D), name
    assert (flat.blueprint_get_size_x(), flat.blueprint_get_size_y()) == (2048, 3072), name
    return flat


def shader(m, code, out, pins, x=-500, y=0):
    n = m.node('Custom', x, y, description='Gun effect', code=code, inputs=[props(ue.CustomInput(), input_name=k) for k in pins], output_type=T[out])
    for pin, src in pins.items():
        if isinstance(src, tuple): wire(src[0], n, pin, src[1])
        else: wire(src, n, pin)
    return n


def frame(m):
    """The eye's ray in the box's own space, and how far away the scene is behind it."""
    TF = ue.MaterialPositionTransformSource
    def local(kind, y):
        n = m.node('TransformPosition', -1100, y, transform_source_type=TF.TRANSFORMPOSSOURCE_WORLD, transform_type=TF.TRANSFORMPOSSOURCE_LOCAL); wire(m.node(kind, -1350, y), n); return n
    return {'Eye': local('CameraPositionWS', -500), 'Pixel': local('WorldPosition', -380), 'Near': m.node('PixelDepth', -1100, -260), 'Far': m.node('SceneDepth', -1100, -180), 'Side': m.node('TwoSidedSign', -1100, -100)}


def numbers(m, values, y=0):
    out = {}
    for i, (k, v) in enumerate(values.items()):
        if isinstance(v, tuple): out[k] = m.node('VectorParameter', -1100, y + 90 * i, parameter_name=k, default_value=ue.LinearColor(*v, 0.))
        else: out[k] = m.node('ScalarParameter', -1100, y + 90 * i, parameter_name=k, default_value=float(v))
    return out


def part(m, src, channels, x, y):
    n = m.node('ComponentMask', x, y, r='r' in channels, g='g' in channels, b='b' in channels, a='a' in channels); wire(src, n); return n


def glass(m, lit):
    """Settings the marched boxes share. What they return already carries its own cover, hence the blend."""
    props(m.asset, blend_mode=BLEND.BLEND_ALPHA_COMPOSITE, disable_depth_test=True, use_translucency_vertex_fog=False)
    if lit:
        # The box's own normals turn at its edges, so its floor took the sky's blue and its far wall the street's gold, with a hard line between
        # (first film, 23 Dec 2026). Every pixel faces the eye instead, and only this lighting mode reads a normal.
        props(m.asset, translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_VOLUMETRIC_DIRECTIONAL, tangent_space_normal=False)
        m.outputs[MP.MP_NORMAL] = m.node('CameraVectorWS', 160, 560)


def liquid(m):
    glass(m, False)
    pins = {**frame(m), **numbers(m, dict(Half=(12.6, 7.7, 7.7), Kind=0, Up=(0., 0., 1.), Level=2.6, Hump=0, Froth=0, Rise=0, Drift=0, Film=0, Glow=1, Heat=0, Drop=0,
                                          Deep=(.0010, .018, .0030), Mid=(.010, .33, .030), Hot=(.30, 1.05, .16), Thick=1, Back=0, Clock=0))}
    s = shader(m, gunfx.LIQUID, 4, pins)
    m.outputs[MP.MP_EMISSIVE_COLOR] = m.binary('Multiply', 0, 0, part(m, s, 'rgb', -250, 0), m.node('ScalarParameter', -250, 160, parameter_name='Bright', default_value=2.))
    # The rest of the glass's reflection still shows through, or the window looks painted on.
    m.outputs[MP.MP_OPACITY] = m.binary('Multiply', 0, 300, part(m, s, 'a', -250, 300), m.node('ScalarParameter', -250, 420, parameter_name='Veil', default_value=.82))


def fog(m, grey, cover, tint, glow=None):
    """Lit by the street's own light, with a little of its own so that night steam does not go black."""
    seen = m.binary('Multiply', 0, 0, m.binary('Multiply', -120, 0, grey, cover), tint)
    m.outputs[MP.MP_BASE_COLOR] = seen
    own = m.binary('Multiply', 160, 200, seen, m.node('ScalarParameter', 0, 260, parameter_name='Own', default_value=.22))
    m.outputs[MP.MP_EMISSIVE_COLOR] = m.binary('Add', 320, 240, own, glow) if glow else own
    m.outputs[MP.MP_OPACITY] = cover
    m.outputs[MP.MP_ROUGHNESS] = m.node('Constant', 160, 420, r=1.)


def muzzle(m, vol):
    glass(m, True)
    v = numbers(m, dict(Age=.02, Strength=3.2, Spent=0, Seed=0)); tint = m.node('VectorParameter', -500, 420, parameter_name='Tint', default_value=ue.LinearColor(.10, .85, .72, 0.))
    tex = m.node('TextureObjectParameter', -1100, 400, parameter_name='Cloud', texture=vol, sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    s = shader(m, gunfx.MUZZLE, 4, {**frame(m), 'Cloud': tex, **v})
    warm = m.binary('Multiply', -200, 420, tint, part(m, s, 'g', -320, 420)); bone = m.binary('Multiply', -200, 560, m.rgb(-320, 620, (2.6, 3.0, 3.0)), part(m, s, 'b', -320, 540))
    fog(m, part(m, s, 'r', -250, 0), part(m, s, 'a', -250, 100), m.rgb(-120, -160, (.86, .88, .90)), m.binary('Add', 0, 480, warm, bone))


def wake(m):
    glass(m, True)
    s = shader(m, gunfx.WAKE, 1, {**frame(m), **numbers(m, dict(Long=5, Age=.03, Speed=166))})
    fog(m, m.node('Constant', -250, 0, r=1.), s, m.rgb(-120, -160, (.80, .82, .84)))


def burst(m):
    glass(m, True)
    s = shader(m, gunfx.BURST, 2, {**frame(m), **numbers(m, dict(Age=.05, Seed=0))}); tint = m.node('VectorParameter', -250, -160, parameter_name='Tint', default_value=ue.LinearColor(.42, .39, .34, 0.))
    fog(m, part(m, s, 'r', -250, 0), part(m, s, 'g', -250, 100), tint)


def splat(m):
    props(m.asset, material_domain=ue.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=BLEND.BLEND_TRANSLUCENT)
    s = shader(m, gunfx.SPLAT, 2, {'Uv': m.node('TextureCoordinate', -1100, -200), **numbers(m, dict(Age=1, Seed=0))}); glow, cover = part(m, s, 'r', -250, 0), part(m, s, 'g', -250, 200)
    fade = m.node('ScalarParameter', -250, 320, parameter_name='Fade', default_value=1.)
    deep = m.binary('Multiply', 0, 0, glow, m.rgb(-120, 60, (.02, .42, .05))); hot = m.binary('Multiply', 0, 140, m.binary('Multiply', -60, 200, glow, glow), m.rgb(-120, 260, (.135, .45, .072)))
    m.outputs[MP.MP_BASE_COLOR] = m.rgb(100, -160, (.004, .07, .012)); m.outputs[MP.MP_ROUGHNESS] = m.node('Constant', 100, -60, r=.12)
    m.outputs[MP.MP_EMISSIVE_COLOR] = m.binary('Multiply', 260, 60, m.binary('Add', 140, 60, deep, hot), fade); m.outputs[MP.MP_OPACITY] = m.binary('Multiply', 140, 240, cover, fade)


def drop(m):
    m.outputs = {MP.MP_BASE_COLOR: m.rgb(-300, 0, (.004, .10, .012)), MP.MP_ROUGHNESS: m.node('Constant', -300, 140, r=.08), MP.MP_EMISSIVE_COLOR: m.rgb(-300, 240, (.02, .75, .06))}


clouds = {g: cloud(g) for g in ('Lacquer', 'Capstan')}
for name, build, sides in (('M_GunLiquid', liquid, True), ('M_GunMuzzle', lambda m: muzzle(m, clouds['Lacquer']), True), ('M_GunWake', wake, True), ('M_GunBurst', burst, True), ('M_GunSplat', splat, False), ('M_GunDrop', drop, False)):
    if not verify:
        m = mat.Material(name); build(m); m.commit(unlit=build is liquid); props(m.asset, two_sided=sides)
        if build is drop: GRAPH.set_base_material_usage(m.asset, USE.MATUSAGE_INSTANCED_STATIC_MESHES, True)
        save(m.asset)
    saved = ED.load_asset(dest + '/' + name)
    assert isinstance(saved, ue.Material) and saved.get_editor_property('two_sided') == sides, name
    if verify: assert not GRAPH.recompile_material(saved), name
    ue.log('GUNFX_ material %s %s' % (name, 'compiled' if verify else 'saved'))
ue.log('GUNFX_OK')
