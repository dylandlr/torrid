"""The Driver's finish, "shaped by steam": heat colours where the copper meets the hot hub, thin green stains under the joints that weep,
oil-black iron and a cut fan of rising steam, half worn away. All of it is procedural in the model's rest space, so it can be baked to maps.
The target is the second of the four fal pictures (Docs/Armoury/Concepts/Sevenpenny/driver_round1.json).
"""
import os, tempfile
import bpy
import numpy as np
from math import radians, sin, cos
import surfaces, sevenpenny_bold as B
from surfaces import ramp, noise, mix, edges, bump, g

HUB = (-23.0, 0.0)
WEEPS = [(50, 13, -7), (8, 11, -34), (-7.4, 11, -38.5), (-46, 11, -34.5), (-79, 11, -3), (-86.5, 15, 9), (24, 9, 6)]      # joints that leak: x, y, z in mm
PLATE = (-100, 128, -62, 36)                                                                                         # x0, x1, z0, z1 of the engraving, mm


def engraving(px=26):
    """Fans of rising steam in stepped rays, drawn flat and cut in from both sides."""
    from PIL import Image, ImageDraw, ImageFilter
    x0, x1, z0, z1 = PLATE; im = Image.new('L', ((x1 - x0) * px, (z1 - z0) * px)); d = ImageDraw.Draw(im); q = lambda x, z: ((x - x0) * px, (z1 - z) * px)
    line = lambda pts, w=.3: d.line([q(*p) for p in pts], fill=255, width=max(1, int(w * px)), joint='curve')
    def fan(x, z, way, spread, long, n=3, squash=1.0):
        """Rays from one point; each pair outward is a step shorter, and a square cap joins it to its neighbour."""
        def at(a, r): t = radians(way + a); return (x + r * cos(t), z + r * sin(t) * squash)
        step = spread / (n + .5)
        for k in range(-n, n + 1):
            r = long * (1 - .19 * abs(k)); a, b = (k - .5) * step, (k + .5) * step; gap = .06 * step; line([at(a + gap, long * .2), at(a + gap, r), at(b - gap, r), at(b - gap, long * .2)], .17)
        line([at(a, long * .16) for a in np.linspace(-spread, spread, 9)], .2); line([at(a, long * .11) for a in np.linspace(-spread, spread, 9)], .2)
    for z, s in ((0, .42), (7.3, .34), (-7.3, .34)):
        fan(58.5, z, 0, 24, 19, squash=s * 1.9); fan(109.5, z, 180, 24, 11, squash=s * 1.9)
        for e in (3.1 if z == 0 else 2.3, -3.1 if z == 0 else -2.3): line([(80, z + e), (97, z + e)], .16)
    fan(-61, -50, 78, 52, 25, 4); fan(14, 17.5, 40, 34, 11); fan(17, -22, 78, 26, 12); fan(-77, 2, 60, 40, 11)
    im = im.filter(ImageFilter.GaussianBlur(px * .03)); p = os.path.join(tempfile.gettempdir(), 'driver_engraving.png'); im.save(p); return bpy.data.images.load(p, check_existing=False)


def node(nt, kind, op=None, **inputs):
    n = nt.nodes.new('ShaderNode' + kind)
    if op: n.operation = op
    for k, v in inputs.items():
        s = n.inputs[int(k[1:])]
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, s)
        else: s.default_value = v
    return n.outputs[0]


def place(nt):
    """Rest position in millimetres: x, y, z sockets."""
    c = nt.nodes.new('ShaderNodeTexCoord'); m = node(nt, 'VectorMath', 'SCALE', _0=c.outputs['Object']); m.node.inputs[3].default_value = 1000; s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(m, s.inputs[0]); return s.outputs


M = lambda nt, op, a, b=0.0, c=0.0: node(nt, 'Math', op, _0=a, _1=b, _2=c)
def smooth(nt, v, a, b):
    n = nt.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; nt.links.new(v, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b; return n.outputs[0]


def over(nt, b, mask, colour, rough=None, metallic=None):
    """Lay a colour, and if given a roughness and a metalness, over what is already there."""
    for name, v in (('Base Color', colour), ('Roughness', rough), ('Metallic', metallic)):
        if v is None: continue
        s = b.inputs[name]; m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA' if name == 'Base Color' else 'FLOAT'; i, o = ((6, 7), 2) if name == 'Base Color' else ((2, 3), 0)
        nt.links.new(mask, m.inputs[0])
        if s.links: nt.links.new(s.links[0].from_socket, m.inputs[i[0]])
        else: m.inputs[i[0]].default_value = s.default_value
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, m.inputs[i[1]])
        else: m.inputs[i[1]].default_value = (*v, 1) if name == 'Base Color' else v
        nt.links.new(m.outputs[o], s)


def grime(nt, b, depth=.0028, colour=(.022, .017, .012), most=.85):
    a = nt.nodes.new('ShaderNodeAmbientOcclusion'); a.samples = 6; a.inputs['Distance'].default_value = depth
    dirt = M(nt, 'MULTIPLY', smooth(nt, a.outputs['AO'], .72, .25), most); dirt = M(nt, 'MULTIPLY', dirt, smooth(nt, noise(nt, 160, 5).outputs[0], .25, .55)); over(nt, b, dirt, colour, .8, .15)


def weep(nt, b, strength=1.0):
    """A thin mineral stain that starts at a joint and runs down from it."""
    x, y, z = place(nt); w = noise(nt, 190, 4); wob = M(nt, 'MULTIPLY', M(nt, 'SUBTRACT', w.outputs[0], .5), 5.0); total = None
    for k, (jx, jy, jz) in enumerate(WEEPS):
        fall = M(nt, 'SUBTRACT', jz + 1.0, z); long = (15, 9, 11, 17, 19, 12, 17)[k]; side = M(nt, 'ABSOLUTE', M(nt, 'ADD', M(nt, 'SUBTRACT', x, jx), wob))
        thin = smooth(nt, M(nt, 'ADD', side, M(nt, 'MULTIPLY', fall, .06)), 1.9, .5); run = M(nt, 'MULTIPLY', smooth(nt, fall, -1.2, .6), smooth(nt, fall, float(long), long * .3)); near = smooth(nt, M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', y, jy)), 7.5, 5.0)
        ring = M(nt, 'MULTIPLY', smooth(nt, M(nt, 'ADD', M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', z, jz)), side), 4.2, 2.2), .8); q = M(nt, 'MULTIPLY', M(nt, 'MAXIMUM', M(nt, 'MULTIPLY', thin, run), ring), near); total = q if total is None else M(nt, 'MAXIMUM', total, q)
    broken = smooth(nt, noise(nt, 420, 5).outputs[0], .36, .58); mask = M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', total, broken), .74 * strength)
    c = ramp(nt, noise(nt, 260, 4), [(.35, (.030, .110, .085)), (.6, (.080, .215, .165)), (.85, (.17, .32, .25))]); over(nt, b, mask, c.outputs[0], .78, .0)


def heat(nt, b):
    """Temper colours on the copper: blue at the hub, then violet, straw, and bare metal."""
    x, y, z = place(nt); a, c = M(nt, 'SUBTRACT', x, HUB[0]), M(nt, 'SUBTRACT', z, HUB[1]); r = M(nt, 'SQRT', M(nt, 'ADD', M(nt, 'MULTIPLY', a, a), M(nt, 'MULTIPLY', c, c)))
    r = M(nt, 'ADD', r, M(nt, 'MULTIPLY', M(nt, 'SUBTRACT', noise(nt, 120, 4).outputs[0], .5), 6.0)); t = M(nt, 'DIVIDE', r, 30.0)
    n = nt.nodes.new('ShaderNodeValToRGB'); e = n.color_ramp.elements
    while len(e) < 6: e.new(.5)
    for q, (p, col) in zip(e, ((.28, (.050, .060, .085)), (.40, (.050, .110, .270)), (.47, (.100, .085, .260)), (.54, (.230, .085, .170)), (.62, (.480, .210, .080)), (.74, (.58, .24, .12)))): q.position = p; q.color = (*col, 1)
    nt.links.new(t, n.inputs[0]); over(nt, b, M(nt, 'MULTIPLY', smooth(nt, r, 23.0, 15.0), .85), n.outputs[0], .30)


def cut(nt, b, image, deep=.55, dark=(.012, .011, .010)):
    x, y, z = place(nt); x0, x1, z0, z1 = PLATE; v = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(M(nt, 'DIVIDE', M(nt, 'SUBTRACT', x, x0), x1 - x0), v.inputs[0]); nt.links.new(M(nt, 'DIVIDE', M(nt, 'SUBTRACT', z, z0), z1 - z0), v.inputs[1])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = image; t.extension = 'CLIP'; t.image.colorspace_settings.name = 'Non-Color'; nt.links.new(v.outputs[0], t.inputs[0])
    f = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(f.outputs['True Normal'], s.inputs[0]); flat = smooth(nt, M(nt, 'ABSOLUTE', s.outputs[1]), .45, .65)
    worn = M(nt, 'ADD', M(nt, 'MULTIPLY', smooth(nt, noise(nt, 45, 4).outputs[0], .36, .58), .75), .25); mask = M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', t.outputs[0], flat), worn)
    over(nt, b, M(nt, 'MULTIPLY', mask, .9), dark, .7, .4); u = nt.nodes.new('ShaderNodeBump'); u.invert = True; u.inputs['Strength'].default_value = deep; u.inputs['Distance'].default_value = .00025; nt.links.new(mask, u.inputs['Height'])
    if b.inputs['Normal'].links: nt.links.new(b.inputs['Normal'].links[0].from_socket, u.inputs['Normal'])
    nt.links.new(u.outputs[0], b.inputs['Normal'])


def hammered(nt, b): bump(nt, b, noise(nt, 330, 2, .4), .34, .0005)
def scratched(nt, b, amount=.5):
    """Hairlines from the holster, along the barrel, and a few across."""
    for st, sc in (((.05, 1, 1), 900), ((1, .3, .06), 520)):
        q = ramp(nt, noise(nt, sc, 2, .5, st), [(.60, g(0)), (.66, g(1)), (.70, g(0))]); over(nt, b, M(nt, 'MULTIPLY', q.outputs[0], amount), (.62, .60, .56), .30)
        bump(nt, b, q, .12, .00006)


def finishes():
    B.finishes(); m = surfaces.metal; art = engraving()
    def new(name, *layers):
        old = bpy.data.materials.get(name)
        if old: old.name = name + 'Plain'
        surfaces.material(name, lambda nt, b: [f(nt, b) for f in layers])
    new('Copper', m((.56, .235, .125), (.23, .080, .048), (.86, .50, .34), (.24, .46), 1.8), hammered, grime, weep)
    new('HotCopper', m((.56, .235, .125), (.25, .085, .050), (.86, .50, .34), (.20, .42), 2.2), hammered, heat, grime)
    new('Brass', m((.44, .275, .085), (.150, .082, .028), (.84, .62, .30), (.22, .48), 1.2), lambda nt, b: scratched(nt, b, .10), grime, weep)
    new('Iron', m((.052, .050, .048), (.018, .017, .017), (.40, .38, .35), (.30, .58), 3.2), lambda nt, b: cut(nt, b, art, .5, (.13, .125, .115)), grime, weep)
    new('Nickel', m((.50, .485, .455), (.27, .255, .235), (.86, .85, .81), (.17, .40), .9), scratched, grime)
    new('BarrelSteel', m((.42, .41, .395), (.19, .183, .175), (.84, .83, .80), (.20, .44), 1.0), scratched, lambda nt, b: cut(nt, b, art), grime)
    def flat(col, rough): return lambda nt, b: (b.inputs['Base Color'].__setattr__('default_value', (*col, 1)), b.inputs['Roughness'].__setattr__('default_value', rough))
    new('Well', flat((.012, .014, .013), .6)); new('Water', flat((.050, .085, .072), .05))
