"""Procedural finishes for the armoury. Every one is a Principled surface driven
by object-space noise, so it can be baked to maps."""
from kit import material


def ramp(nt, src, stops, sock=0):
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1) if len(c) == 3 else c
    nt.links.new(src.outputs[sock], r.inputs[0]); return r


def noise(nt, scale, detail=6, rough=.6, stretch=(1, 1, 1)):
    c = nt.nodes.new('ShaderNodeTexCoord'); m = nt.nodes.new('ShaderNodeMapping'); n = nt.nodes.new('ShaderNodeTexNoise')
    m.inputs['Scale'].default_value = stretch; n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
    nt.links.new(c.outputs['Object'], m.inputs[0]); nt.links.new(m.outputs[0], n.inputs['Vector']); return n


def g(v): return (v, v, v)


def bump(nt, b, src, strength, dist=.0002, sock=0):
    u = nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = strength; u.inputs['Distance'].default_value = dist
    nt.links.new(src.outputs[sock], u.inputs['Height'])
    if b.inputs['Normal'].links: nt.links.new(b.inputs['Normal'].links[0].from_socket, u.inputs['Normal'])
    nt.links.new(u.outputs[0], b.inputs['Normal'])


def edges(nt, amount=1.0, radius=.0007):
    """Bright on worn edges. Compares the true normal with a rounded one, per pixel."""
    v = nt.nodes.new('ShaderNodeBevel'); v.samples = 6; v.inputs['Radius'].default_value = radius
    p = nt.nodes.new('ShaderNodeNewGeometry'); d = nt.nodes.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'
    nt.links.new(v.outputs[0], d.inputs[0]); nt.links.new(p.outputs['Normal'], d.inputs[1])
    e = ramp(nt, d, [(.86, g(amount)), (.985, g(0))], 'Value')
    # Break the line up so that wear looks rubbed, not drawn.
    return mix(nt, 1.0, e, ramp(nt, noise(nt, 140, 4), [(.38, g(.1)), (.62, g(1))]), 'MULTIPLY')


def mix(nt, f, a, b, mode='MIX'):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode
    for s, v in ((0, f), (6, a), (7, b)):
        if hasattr(v, 'outputs'): nt.links.new(v.outputs[2 if v.bl_idname == 'ShaderNodeMix' else 0], m.inputs[s])
        else: m.inputs[s].default_value = v if s == 0 else (*v, 1)
    return m


def metal(base, dark, bright, rough=(.22, .5), grain=1.0):
    def f(nt, b):
        b.inputs['Metallic'].default_value = 1
        n = noise(nt, 85); fine = noise(nt, 900, 3, .7, (1, 6, 6))
        c = ramp(nt, n, [(.30, dark), (.52, base), (.78, base)])
        m = mix(nt, edges(nt), c, bright)
        nt.links.new(m.outputs[2], b.inputs['Base Color'])
        r = ramp(nt, n, [(.3, g(rough[1])), (.7, g(rough[0]))]); nt.links.new(r.outputs[0], b.inputs['Roughness'])
        bump(nt, b, fine, .10 * grain, .00004); bump(nt, b, noise(nt, 160, 3), .12 * grain, .00012)
    return f


def starling_steel(nt, b):
    """Heat-blued steel with an oil-film sheen, flecked like the bird in winter."""
    import bpy
    b.inputs['Metallic'].default_value = 1
    n = noise(nt, 26, 4, .55, (.5, 1, 1))
    c = ramp(nt, n, [(.30, (.012, .035, .060)), (.45, (.030, .022, .085)), (.56, (.060, .018, .075)), (.70, (.010, .070, .062))])
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 230
    t = nt.nodes.new('ShaderNodeTexCoord'); m = nt.nodes.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = (.42, 1, 1)
    nt.links.new(t.outputs['Object'], m.inputs[0]); nt.links.new(m.outputs[0], v.inputs['Vector'])
    fleck = ramp(nt, v, [(.13, g(1)), (.19, g(0))])
    a = mix(nt, fleck, c, (.52, .40, .22)); a = mix(nt, edges(nt, .55), a, (.42, .44, .47))
    nt.links.new(a.outputs[2], b.inputs['Base Color'])
    r = ramp(nt, noise(nt, 120), [(.3, g(.34)), (.7, g(.20))]); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    bump(nt, b, noise(nt, 1200, 2, .6, (1, 8, 8)), .07, .00003)


def egg(nt, b, lo=(.070, .270, .290), hi=(.150, .400, .400), fleck=(.060, .035, .022)):
    """Vitreous enamel, crazed and chipped at the rims. The default is a starling's egg."""
    n = noise(nt, 18); c = ramp(nt, n, [(.3, lo), (.7, hi)])
    s = noise(nt, 210, 2, .5); sp = ramp(nt, s, [(.655, g(0)), (.68, g(1))])
    a = mix(nt, sp, c, fleck); e = edges(nt, .9); a = mix(nt, e, a, (.23, .12, .06))
    nt.links.new(a.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .16; b.inputs['Coat Weight'].default_value = .6; b.inputs['Coat Roughness'].default_value = .06
    bump(nt, b, noise(nt, 40, 3), .12, .0003)


def walnut(nt, b):
    n = noise(nt, 90, 8, .65, (1.0, 1.3, .13)); c = ramp(nt, n, [(.28, (.020, .008, .004)), (.5, (.085, .034, .014)), (.72, (.170, .075, .030))])
    a = mix(nt, edges(nt, .7), c, (.24, .125, .060)); nt.links.new(a.outputs[2], b.inputs['Base Color'])
    r = ramp(nt, noise(nt, 70), [(.3, g(.52)), (.7, g(.33))]); nt.links.new(r.outputs[0], b.inputs['Roughness'])
    bump(nt, b, n, .22, .00015)


def glass(nt, b):
    """Thin glass: clear face on, bright at the rim. Not baked, it stays its own material."""
    b.inputs['Base Color'].default_value = (.80, .95, .93, 1); b.inputs['Roughness'].default_value = .04; b.inputs['Alpha'].default_value = .16
    out = nt.nodes['Material Output']; t = nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (.93, .985, .98, 1)
    l = nt.nodes.new('ShaderNodeBsdfGlossy'); l.inputs['Roughness'].default_value = .04
    # Facing, not Fresnel: Fresnel turns opaque on the way out of a closed shell and blocks the light.
    w = nt.nodes.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .5
    f = ramp(nt, w, [(.0, g(.045)), (.55, g(.10)), (1, g(.95))], 'Facing'); m = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(f.outputs[0], m.inputs[0]); nt.links.new(t.outputs[0], m.inputs[1]); nt.links.new(l.outputs[0], m.inputs[2]); nt.links.new(m.outputs[0], out.inputs[0])


def brine(nt, b):
    """Charged brine: dark teal water with a lit suspension in it."""
    n = noise(nt, 150, 5, .6, (1, 1, 1)); c = ramp(nt, n, [(.35, (.003, .045, .050)), (.60, (.010, .200, .180)), (.75, (.16, .70, .58))])
    nt.links.new(c.outputs[0], b.inputs['Base Color']); nt.links.new(c.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.1; b.inputs['Roughness'].default_value = .08


def glow(col, power):
    def f(nt, b):
        b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Emission Color'].default_value = (*col, 1)
        b.inputs['Emission Strength'].default_value = power; b.inputs['Roughness'].default_value = .4
    return f


def paint(col, rough=.5):
    def f(nt, b):
        c = ramp(nt, noise(nt, 120), [(.3, tuple(x * .72 for x in col)), (.7, col)]); nt.links.new(c.outputs[0], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = rough
    return f


def build():
    material('Plumage', starling_steel); material('Egg', egg); material('Walnut', walnut); material('Glass', glass)
    material('Sunrise', lambda n, b: egg(n, b, (.42, .045, .012), (.72, .150, .022), (.16, .012, .010)))
    material('Blackened', metal((.050, .046, .044), (.016, .015, .016), (.42, .36, .28), (.26, .5)))
    material('Brass', metal((.60, .36, .11), (.20, .10, .035), (.86, .62, .27)))
    material('Bronze', metal((.25, .125, .050), (.065, .034, .018), (.58, .34, .14), (.30, .56)))
    material('Copper', metal((.62, .24, .105), (.17, .070, .035), (.90, .45, .24)))
    material('Steel', metal((.42, .43, .44), (.14, .13, .12), (.72, .72, .70), (.18, .42)))
    material('Brine', brine); material('Fishbone', glow((.78, .92, 1.0), 2.4))
    material('Dial', paint((.74, .68, .54))); material('Ink', paint((.018, .014, .012))); material('Red', paint((.42, .035, .020)))
    material('Felt', paint((.055, .020, .024), .95)); material('Bore', paint((.006, .006, .007), .7))
