"""Fit the Umber eye materials to the existing moving iris and cornea.

Call install(ed, palette) in the Unreal import after setting materials.DEST
to the actor directory. All source maps and prior material assets stay intact.
"""
import unreal as ue
import materials as mat
from materials import GRAPH, MP, props, wire, save
import player_dermis

ROOT = '/Game/Workshop/Player/'
# Linear pigment gains. The Brine painting has a golden brown lower iris.
# Marl's umber has red-violet undertones and a brighter episcleral veil.
PIGMENT = {
    'Brine': ((1.38, 1.37, 1.35), (.955, .985, .98)),
    'Marl': ((1.085, .64, .88), (1.20, 1.23, 1.20)),
}


def _source(path):
    t = mat.ED.load_asset(ROOT + path)
    if not isinstance(t, ue.Texture2D):
        raise ValueError(path)
    assert t.blueprint_get_size_x() == t.blueprint_get_size_y() == 4096, path
    assert t.get_editor_property('compression_settings') == mat.TC.TC_BC7
    assert t.get_editor_property('srgb') and t.get_editor_property('never_stream')
    return t


def _commit(m):
    for usage in player_dermis.USAGE:
        GRAPH.set_base_material_usage(m.asset, usage, True)
    m.commit()
    return m.asset


def _iris(source, gain, label='M_Umber_Iris'):
    m = mat.Material(label)
    tex = m.node('TextureSample', -1830, -450, texture=source)
    # Keep the pupil black and roll off bright pigment flecks in linear light.
    color = m.binary('Multiply', -1370, -544, tex, m.rgb(-1680, -800, gain))
    den = m.binary('Add', -1020, -251,
                   m.binary('Multiply', -1370, -245, color, .39), 1.)
    m.outputs[MP.MP_BASE_COLOR] = m.binary('Divide', -684, -420, color, den)
    # The pigment map resolves fibres and the pupil. Use the same moving UVs
    # to link the scattering response to tissue, reducing the second soft
    # highlight over the pupil. The outer film supplies wet reflections.
    tissue = m.node('Saturate', -997, 150)
    wire(m.binary('Multiply', -1220, 150, m.channel(tex, -1460, 150, 'r'), 4.6), tissue)
    for prop, low, high, y in ((MP.MP_ROUGHNESS, .54, .39, 48),
                               (MP.MP_SPECULAR, .024, .115, 280)):
        mix = m.node('LinearInterpolate', -635, y, const_a=low, const_b=high)
        wire(tissue, mix, 'Alpha')
        m.outputs[prop] = mix
    return _commit(m)


def _sclera(source, gain):
    m = mat.Material('M_Umber_Sclera')
    tex = m.node('TextureSample', -1280, -500, texture=source)
    # Keep the warm vascular halo around the limbus and the darker corners.
    m.outputs[MP.MP_BASE_COLOR] = m.binary('Multiply', -655, -402, tex,
                                           m.rgb(-1080, -108, gain))
    m.outputs[MP.MP_ROUGHNESS] = m.node('Constant', -655, -40, r=.275)
    m.outputs[MP.MP_SPECULAR] = m.node('Constant', -655, 152, r=.235)
    return _commit(m)


def _cornea():
    m = mat.Material('M_Umber_Cornea')
    # A premultiplied, nearly black clear film passes the stroma through
    # at normal incidence while retaining the renderer's direct specular term.
    # No painted highlight or camera-relative light source.
    blend = getattr(ue.BlendMode, 'BLEND_ALPHA_COMPOSITE', None)
    if blend is None:
        blend = ue.BlendMode.BLEND_ALPHACOMPOSITE
    props(m.asset, blend_mode=blend,
          translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    f0 = .023
    m.outputs[MP.MP_BASE_COLOR] = m.rgb(-710, -490, (.00018, .00023, .00027))
    m.outputs[MP.MP_ROUGHNESS] = m.node('Constant', -710, -215, r=.065)
    m.outputs[MP.MP_SPECULAR] = m.node('Constant', -710, -30, r=f0/.08)
    m.outputs[MP.MP_OPACITY] = m.node('Fresnel', -710, 205, exponent=5.,
                                      base_reflect_fraction=f0)
    _commit(m)
    # The shared graph helper defaults to two-sided. Only the outer corneal
    # surface should reflect the portrait lights.
    props(m.asset, two_sided=False)
    save(m.asset)
    return m.asset


def install(ed, palette):
    """Replace the three existing slots in-place and return the same palette."""
    assert ed in PIGMENT and mat.DEST == ROOT + ed
    assert all(palette.get(k) for k in ('Iris', 'Sclera', 'Cornea'))
    iris, veil = PIGMENT[ed]
    pigment = _source('Loom/Shared/StromaBase')
    vessels = _source('Sable/Shared/VeilBase')
    replacements = dict(Iris=_iris(pigment, iris), Sclera=_sclera(vessels, veil),
                        Cornea=_cornea())
    palette.update(replacements)
    ue.log('UMBER_EYES ' + ed + ' ' + str({k: v.get_name() for k, v in replacements.items()}))
    return palette
