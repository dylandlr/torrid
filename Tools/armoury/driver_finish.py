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
FORM = ''
WEEPS = [(80, 5, -13), (31, 8, -40), (31, 8, -15), (-64, 9, -4), (-79, 9, -5), (-82.5, 15, 9), (3, 8, 33)]      # joints that leak: x, y, z in mm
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
    if FORM == 'side':                                          # the revolver form (driver_form.py): a long panel on the barrel, a fan on the hinge lug
        for e, w in ((3.5, .22), (2.95, .13)): line([(26, e), (100, e), (100, -e), (26, -e), (26, e)], w)
        fan(33, 0, 0, 20, 19, 3, .55); fan(93, 0, 180, 20, 19, 3, .55); fan(-8.5, -23.5, 80, 36, 14, 3)
    else: old_art(line, fan)
    im = im.filter(ImageFilter.GaussianBlur(px * .03)); p = os.path.join(tempfile.gettempdir(), f'driver_engraving_{FORM}.png'); im.save(p); return bpy.data.images.load(p, check_existing=False)


def old_art(line, fan):
    # barrel: one flat only, a frame of double lines with the same fan at each end
    for e, w in ((3.5, .22), (2.95, .13)): line([(50, e), (128, e - .2), (128, .2 - e), (50, -e), (50, e)], w)
    fan(57, 0, 0, 20, 19, 3, .55); fan(121, 0, 180, 20, 19, 3, .55)
    # frame, left side: a panel whose border follows the window and the bone, and the fan inside it
    arc_ = lambda c, r, a, b: [(c[0] + r * cos(radians(t)), c[1] + r * sin(radians(t))) for t in np.linspace(a, b, 40)]
    p = arc_(HUB, 42.4, 207, 236) + arc_((-64, -17), 35.0, 270, 218) + [(-84, -23)]; line(p + p[:2], .24); c = np.mean(p, 0); line([tuple(c + (np.array(q) - c) * .95) for q in p + p[:2]], .13); fan(-69.5, -47.6, 97, 38, 19.5, 3)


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


def cut(nt, b, image, deep=.55, dark=(.012, .011, .010), left=False):
    x, y, z = place(nt); x0, x1, z0, z1 = PLATE; v = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(M(nt, 'DIVIDE', M(nt, 'SUBTRACT', x, x0), x1 - x0), v.inputs[0]); nt.links.new(M(nt, 'DIVIDE', M(nt, 'SUBTRACT', z, z0), z1 - z0), v.inputs[1])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = image; t.extension = 'CLIP'; t.image.colorspace_settings.name = 'Non-Color'; nt.links.new(v.outputs[0], t.inputs[0])
    f = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(f.outputs['True Normal'], s.inputs[0]); flat = smooth(nt, M(nt, 'ABSOLUTE', s.outputs[1]), .45, .65)
    worn = M(nt, 'ADD', M(nt, 'MULTIPLY', smooth(nt, noise(nt, 45, 4).outputs[0], .36, .58), .75), .25); worn = M(nt, 'MULTIPLY', worn, smooth(nt, y, 5.0, 7.0)) if left else worn; mask = M(nt, 'MULTIPLY', M(nt, 'MULTIPLY', t.outputs[0], flat), worn)
    over(nt, b, M(nt, 'MULTIPLY', mask, .9), dark, .7, .4); u = nt.nodes.new('ShaderNodeBump'); u.invert = True; u.inputs['Strength'].default_value = deep; u.inputs['Distance'].default_value = .00025; nt.links.new(mask, u.inputs['Height'])
    if b.inputs['Normal'].links: nt.links.new(b.inputs['Normal'].links[0].from_socket, u.inputs['Normal'])
    nt.links.new(u.outputs[0], b.inputs['Normal'])


def hammered(nt, b): bump(nt, b, noise(nt, 330, 2, .4), .34, .0005)
def scratched(nt, b, amount=.5):
    """Hairlines from the holster, along the barrel, and a few across."""
    for st, sc in (((.05, 1, 1), 900), ((1, .3, .06), 520)):
        q = ramp(nt, noise(nt, sc, 2, .5, st), [(.60, g(0)), (.66, g(1)), (.70, g(0))]); over(nt, b, M(nt, 'MULTIPLY', q.outputs[0], amount), (.62, .60, .56), .30)
        bump(nt, b, q, .12, .00006)


SKINS = os.environ.get('DRIVER_SKINS', '')                        # folder with <Name>_final_basecolor.png and so on; empty: everything in code


def skin(name, tone, dark, size=.06, contrast=1.0, depth=.00012, rough=(.18, .55)):
    """A photographed metal laid on from three sides. Only its variation is used: the metal's own colour stays ours, so every part matches."""
    def f(nt, b):
        c = nt.nodes.new('ShaderNodeTexCoord'); m = nt.nodes.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = (1 / size,) * 3; nt.links.new(c.outputs['Object'], m.inputs[0])
        def tex(kind):
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(SKINS, f'{name}_final_{kind}.png'), check_existing=True); t.projection = 'BOX'; t.projection_blend = .25
            if kind != 'basecolor': t.image.colorspace_settings.name = 'Non-Color'
            nt.links.new(m.outputs[0], t.inputs[0]); a = np.empty(len(t.image.pixels), dtype=np.float32); t.image.pixels.foreach_get(a); g_ = a.reshape(-1, t.image.channels)[::97, :3] @ (.2126, .7152, .0722); return t.outputs[0], np.percentile(g_, (4, 50, 96))
        col, (lo, mid, hi) = tex('basecolor'); v = node(nt, 'RGBToBW', _0=col); n = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(v, n.inputs[0]); n.inputs[1].default_value = lo; n.inputs[2].default_value = hi
        r = ramp(nt, n.id_data.nodes[n.name], [(.5 - .5 * contrast, dark), (.5, tone), (1, tuple(min(1, 1.45 * q) for q in tone))]); own = mix(nt, .25, r, (1, 1, 1)); own.inputs[0].default_value = .22; nt.links.new(col, own.inputs[7]); worn = mix(nt, edges(nt), own, tuple(min(1, 1.7 * q + .08) for q in tone)); nt.links.new(worn.outputs[2], b.inputs['Base Color']); b.inputs['Metallic'].default_value = 1
        ro, (lo, mid, hi) = tex('roughness'); n = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(ro, n.inputs[0]); n.inputs[1].default_value = lo; n.inputs[2].default_value = max(hi, lo + .02); n.inputs[3].default_value, n.inputs[4].default_value = rough; nt.links.new(n.outputs[0], b.inputs['Roughness'])
        h, _ = tex('height'); u = nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .6; u.inputs['Distance'].default_value = depth; nt.links.new(h, u.inputs['Height']); nt.links.new(u.outputs[0], b.inputs['Normal'])
    return f


def finishes():
    B.finishes(); m = surfaces.metal; art = engraving()
    def new(name, *layers):
        old = bpy.data.materials.get(name)
        if old: old.name = name + 'Plain'
        surfaces.material(name, lambda nt, b: [f(nt, b) for f in layers])
    if SKINS:                                                   # fal's photographed metals over the same colours
        p_ = {'Copper': skin('Copper', (.50, .200, .105), (.20, .070, .042), .055, .9, .00010, (.22, .46)), 'HotCopper': skin('Copper', (.52, .215, .115), (.22, .075, .045), .055, .9, .00008, (.18, .40)), 'Brass': skin('Brass', (.42, .260, .080), (.17, .092, .030), .050, .9, .00004, (.20, .46)), 'Nickel': skin('Nickel', (.50, .485, .455), (.30, .285, .262), .045, .8, .00003, (.16, .38)), 'BarrelSteel': skin('Nickel', (.42, .41, .395), (.20, .193, .185), .070, 1.0, .00004, (.20, .44))}
        new_ = new
        def new(name, *layers): new_(name, *((p_[name],) + tuple(l for l in layers[1:] if l not in (hammered, scratched)) if name in p_ else layers))
    new('Copper', m((.56, .235, .125), (.23, .080, .048), (.86, .50, .34), (.24, .46), 1.8), hammered, grime, weep)
    new('HotCopper', m((.56, .235, .125), (.25, .085, .050), (.86, .50, .34), (.20, .42), 2.2), hammered, heat, grime)
    new('Brass', m((.44, .275, .085), (.150, .082, .028), (.84, .62, .30), (.22, .48), 1.2), lambda nt, b: scratched(nt, b, .10), grime, weep)
    new('Iron', m((.052, .050, .048), (.018, .017, .017), (.40, .38, .35), (.30, .58), 3.2), lambda nt, b: cut(nt, b, art, .5, (.13, .125, .115), True), grime, weep)
    new('Nickel', m((.50, .485, .455), (.27, .255, .235), (.86, .85, .81), (.17, .40), .9), scratched, grime)
    new('BarrelSteel', m((.42, .41, .395), (.19, .183, .175), (.84, .83, .80), (.20, .44), 1.0), scratched, lambda nt, b: cut(nt, b, art), grime)
    def flat(col, rough): return lambda nt, b: (b.inputs['Base Color'].__setattr__('default_value', (*col, 1)), b.inputs['Roughness'].__setattr__('default_value', rough))
    new('Well', flat((.012, .014, .013), .6)); new('Red', flat((.20, .016, .010), .38)); new('Water', flat((.050, .085, .072), .05))
