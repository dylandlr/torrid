"""The Driver against the guns of big-budget shooters. dyl, 26 Dec: "hill climb on it until it meets the standard of triple A shooters".

Everything that shows on the metal is built in layers, in the order a real gun gets them: machined steel, finish, the finish worn through, scratches,
dirt and corrosion, hands. Every layer has a hard edge somewhere; soft clouds of colour are what made the last version look like a render.

    python Tools/armoury/driver_climb_aaa.py --out DIR --name r1 --shots hero,eye [--set '{"key": value}'] [--samples 32] [--scale .7]
"""
import os, sys, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import driver_care as C, driver_form as R, driver_finish as F, starling as T, surfaces
from driver_care import *
from surfaces import ramp, noise, mix, bump, g

A = dict(world='studio', power=.85, spin=122, key=1.0, clean=1, barrel='blued', engrave='deco', geo=2048, link=0, armor=0, rim=17, flip=0, grip=0, works=0)
Q = lambda nt, a, b: M(nt, 'MULTIPLY', a, b)


# ---------------------------------------------------------------- layers

def geo(nt, kind):
    """The baked maps of the shape (driver_aaa_parts.geometry_maps). Each object says which of the two sheets it is on."""
    if 'Geo_' + kind in nt.nodes: return nt.nodes['Geo_' + kind].outputs[2]
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'sheet'; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'Atlas'; m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.name = 'Geo_' + kind; nt.links.new(at.outputs['Fac'], m.inputs[0])
    for k in (0, 1): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images[f'geo_{kind}_{k}']; nt.links.new(uv.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], m.inputs[6 + k])
    return m.outputs[2]


def masks(nt):
    if 'GeoSplit' not in nt.nodes: q = nt.nodes.new('ShaderNodeSeparateColor'); q.name = 'GeoSplit'; nt.links.new(geo(nt, 'mask'), q.inputs[0])
    return nt.nodes['GeoSplit'].outputs


def rounded_edges(nt, b):
    n = nt.nodes.new('ShaderNodeNormalMap'); n.space = 'OBJECT'; nt.links.new(geo(nt, 'normal'), n.inputs['Color']); nt.links.new(n.outputs[0], b.inputs['Normal'])


def hollow(nt, dist=None): return M(nt, 'SUBTRACT', 1.0, masks(nt)[0])                       # how deep in a corner; dist only notes what was meant
def convex(nt, r=.0009): return Q(nt, M(nt, 'SUBTRACT', 1.0, masks(nt)[1 if r < .0015 else 2]), smooth(nt, hollow(nt), .40, .10))      # 0 on flats, rising on outside edges only


def torn(nt, value, at, scale, amount, sharp=.03, detail=9, stretch=(1, 1, 1)):
    """Turn a soft value into a patch with a torn edge."""
    n = noise(nt, scale, detail, .66, stretch).outputs[0]; return smooth(nt, M(nt, 'ADD', value, Q(nt, M(nt, 'SUBTRACT', n, .5), amount)), at, at + sharp)


def near(nt, spots):
    """1 at the middle of each spot (x, z, reach in mm), 0 at its edge and beyond."""
    x, y, z = place(nt); t = None
    for cx, cz, r in spots: a, c = M(nt, 'SUBTRACT', x, cx), M(nt, 'SUBTRACT', z, cz); q = M(nt, 'DIVIDE', M(nt, 'SQRT', M(nt, 'ADD', Q(nt, a, a), Q(nt, c, c))), r); t = q if t is None else M(nt, 'MINIMUM', t, q)
    return smooth(nt, t, 1.0, 0.0)


def ground(nt, b, tone, spread=.18, rough=(.26, .44), draw=None, grain=.10):
    """The metal under everything. Colour hardly moves; roughness carries the life: fine grain, smears, and the way it was drawn or turned."""
    b.inputs['Metallic'].default_value = 1; rounded_edges(nt, b); n = noise(nt, 55, 8, .62); k = ramp(nt, n, [(.32, tuple(q * (1 - spread) for q in tone)), (.68, tuple(min(1, q * (1 + spread)) for q in tone))]); nt.links.new(k.outputs[0], b.inputs['Base Color'])
    smear = noise(nt, 210 if not draw or draw[0] > .1 else 620, 9, .72, (.6, 1, 1)).outputs[0]; fine = noise(nt, 2600, 3, .7, draw or (1, 1, 1)).outputs[0]; r = M(nt, 'ADD', Q(nt, smooth(nt, smear, .25, .75), (rough[1] - rough[0]) * .45), rough[0]); r = M(nt, 'ADD', r, Q(nt, M(nt, 'SUBTRACT', fine, .5), .16)); nt.links.new(r, b.inputs['Roughness'])
    f = nt.nodes.new('ShaderNodeNewGeometry'); q = nt.nodes.new('ShaderNodeVectorMath'); q.operation = 'SNAP'; q.inputs[1].default_value = (.35,) * 3; nt.links.new(f.outputs['True Normal'], q.inputs[0]); w = nt.nodes.new('ShaderNodeTexWhiteNoise'); nt.links.new(q.outputs[0], w.inputs[0])
    if draw and draw[0] < .1: nt.links.new(M(nt, 'ADD', r, Q(nt, M(nt, 'SUBTRACT', w.outputs[0], .5), .14)), b.inputs['Roughness'])      # flats only: on a round part it would show as patches
    press(nt, b, fine, grain, .00003, False)


def scratches(nt, b, tone=(.50, .48, .45), amount=.8, dense=.665):
    """Hairlines in three directions, each in its own patches. Thin, sharp and bright."""
    total = None
    for i, (turn, sc) in enumerate((((0, .10, 0), 1500), ((0, .95, .2), 1900), ((0, -.55, .1), 1700))):
        c = nt.nodes.new('ShaderNodeTexCoord'); m = nt.nodes.new('ShaderNodeMapping'); m.vector_type = 'POINT'; m.inputs['Rotation'].default_value = turn; m.inputs['Scale'].default_value = (.012, 1, 1); m.inputs['Location'].default_value = (i * .37,) * 3; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = 3; nt.links.new(c.outputs['Object'], m.inputs[0]); nt.links.new(m.outputs[0], n.inputs['Vector'])
        s = Q(nt, smooth(nt, n.outputs[0], dense, dense + .02), smooth(nt, noise(nt, 70 + 23 * i, 4).outputs[0], .50, .60)); total = s if total is None else M(nt, 'MAXIMUM', total, s)
    over(nt, b, Q(nt, total, amount), tone, .30, 1.0); press(nt, b, total, .35, .00004)


def worn_edges(nt, b, tone, width=.0009, at=.10, amount=.22, rough=.24):
    """The finish gone from outside edges, ragged, with a step down to the bare metal."""
    e = Q(nt, torn(nt, convex(nt, width), at, 420, amount), torn(nt, noise(nt, 60, 4).outputs[0], .40, 300, .25)); over(nt, b, e, tone, rough, 1.0); press(nt, b, e, .30, .00004)


def dirt(nt, b, reach=.0026, at=.40, colour=(.030, .021, .014), most=.92):
    """Old oil, soot and dust packed into corners: matt, slightly raised, with a broken edge."""
    d = torn(nt, hollow(nt, reach), at, 520, .55, .06); over(nt, b, Q(nt, d, most), ramp(nt, noise(nt, 700, 5), [(.35, colour), (.7, tuple(2.2 * q for q in colour))]).outputs[0], .86, 0.0); press(nt, b, d, .4, .00008, False)


def corroded(nt, b, spots, at=.62, amount=.35, colour=((.040, .020, .011), (.105, .052, .026)), hold=.35):
    """Brown bloom and pits where wet hands and steam have been, thickest near corners."""
    v = M(nt, 'ADD', Q(nt, near(nt, spots), .12), Q(nt, hollow(nt, .004), 1.0)); d = Q(nt, torn(nt, v, at - .1, 210, amount, .035, 12), smooth(nt, noise(nt, 1300, 4).outputs[0], .33, .45)); over(nt, b, Q(nt, d, .92), ramp(nt, noise(nt, 900, 6), [(.35, colour[0]), (.68, colour[1])]).outputs[0], .80, .15); press(nt, b, Q(nt, d, noise(nt, 1100, 4).outputs[0]), .8, .00014)


def handled_through(nt, b, spots, brown=(.105, .066, .058), bare=(.300, .290, .275)):
    """Blue goes plum, then brown, then thins to bare steel over a long grade; only the last of it breaks up into specks."""
    v = M(nt, 'ADD', Q(nt, near(nt, spots), .85), Q(nt, M(nt, 'SUBTRACT', noise(nt, 70, 7, .66, (.35, 1, 1)).outputs[0], .5), .60)); v = M(nt, 'ADD', v, Q(nt, smooth(nt, convex(nt, .0009), .02, .16), .20)); speck = Q(nt, M(nt, 'SUBTRACT', noise(nt, 1700, 5, .7, (.35, 1, 1)).outputs[0], .5), .95)
    plum = smooth(nt, v, .10, .42); a = smooth(nt, v, .30, .62); c = smooth(nt, M(nt, 'ADD', v, speck), .50, .74); over(nt, b, Q(nt, plum, .7), (.082, .058, .082), .34); over(nt, b, Q(nt, a, .8), brown, .36); over(nt, b, Q(nt, c, .95), bare, .27)


def rubbed(nt, b):
    """Where the leather passes: thousands of fine strokes along the barrel, close together at the muzzle and thinning out behind it, with the blue whole in the hollows between."""
    x, y, z = place(nt); reach = smooth(nt, x, 52.0, 108.0); high = smooth(nt, hollow(nt), .16, .05); wide = noise(nt, 48, 5, .6, (.35, 1, 1)).outputs[0]; k = M(nt, 'ADD', Q(nt, reach, M(nt, 'ADD', .40, Q(nt, smooth(nt, convex(nt, .0022), .01, .08), .40))), Q(nt, M(nt, 'SUBTRACT', wide, .5), .7))
    for sc, st, tone, most in ((2600, .035, (.130, .122, .125), .6), (5200, .030, (.29, .28, .27), .75)): n = noise(nt, sc, 4, .6, (st, 1, 1)).outputs[0]; q = Q(nt, smooth(nt, M(nt, 'ADD', k, Q(nt, M(nt, 'SUBTRACT', n, .5), 1.5)), .52 if sc < 3000 else .60, .60 if sc < 3000 else .66), high); over(nt, b, Q(nt, q, most), tone, .30, 1.0)


def palmed(nt, b):
    """The back of the frame, all the player sees of it: the blue there went to a dull plum brown years ago, sweat-stained and matt, thinned to grey only where the web of the hand rides."""
    x, y, z = place(nt); soft = Q(nt, M(nt, 'SUBTRACT', noise(nt, 85, 8, .66).outputs[0], .5), 14.0); v = smooth(nt, M(nt, 'ADD', x, soft), -60.0, -74.0); over(nt, b, Q(nt, v, .72), (.058, .043, .040), .47)
    bloom = Q(nt, v, torn(nt, noise(nt, 150, 6).outputs[0], .52, 700, .25, .05)); over(nt, b, Q(nt, bloom, .6), (.034, .023, .018), .66); web = Q(nt, near(nt, [(-92, -36, 15), (-104, -52, 13)]), smooth(nt, noise(nt, 520, 10, .74).outputs[0], .50, .62)); over(nt, b, Q(nt, web, .6), (.170, .155, .142), .36)


def thumbed(nt, b):
    """Hammer: dark at the nose from powder and oil, polished by the thumb on top of the spur and nowhere else."""
    x, y, z = place(nt); n = M(nt, 'SUBTRACT', noise(nt, 170, 7, .65).outputs[0], .5); s = smooth(nt, M(nt, 'ADD', near(nt, [(-66, 8, 15)]), Q(nt, n, .7)), .15, .60); over(nt, b, Q(nt, s, .85), (.020, .017, .015), .72, .3)
    p = Q(nt, near(nt, [(-97, 1, 10)]), smooth(nt, noise(nt, 600, 10, .74).outputs[0], .42, .58)); over(nt, b, Q(nt, p, .85), (.36, .345, .325), .27)


def greasy(nt, b, amount=.05):
    """Finger marks: only in the shine."""
    s = b.inputs['Roughness']; w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 900; w.inputs['Distortion'].default_value = 9; w.inputs['Detail'].default_value = 1; w.inputs['Detail Scale'].default_value = .12; c = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(c.outputs['Object'], w.inputs[0]); m = Q(nt, smooth(nt, noise(nt, 95, 2).outputs[0], .58, .64), amount)
    r = M(nt, 'ADD', s.links[0].from_socket, Q(nt, w.outputs[0], m)); nt.links.new(r, s)


# ---------------------------------------------------------------- finishes

HOLSTER = [(112, 6, 46), (112, -10, 40)]             # muzzle and its underside
WEARS = (('Hammer', 'HammerSteel'), ('Thumb', 'HammerSteel'), ('LatchLever', 'HammerSteel'), ('LockCover', 'HammerSteel'), ('LockRib', 'Blackened'), ('ReturnCrank', 'Steel'), ('Slide', 'Blackened'), ('Arm', 'Steel'), ('Weight', 'Blackened'), ('RodFlute', 'Steel'), ('Whip', 'Cord'), ('Crosshead', 'Steel'))        # one bright chain: brass cylinder, steel rod, steel wheel; everything round it dark
HANDS = [(-34, -76, 17), (-101, -58, 15), (-117, -98, 24), (4, -46, 11), (-70, 8, 9), (-78, -26, 9)]
WET = [(-19, -52, 17), (-52, -20, 15), (-6, -30, 16), (-14, 8, 14), (-88, -46, 12), (40, -12, 18)]


def finishes():
    CARE_FINISH(); B_ = bpy.data.materials
    def new(name, *layers):
        if B_.get(name): B_[name].name = name + 'Old2'
        surfaces.material(name, lambda nt, b: [f(nt, b) for f in layers])
    steel, bare = (.30, .29, .275), (.42, .405, .385)
    blue = lambda tone=(.092, .110, .148), rough=(.27, .46), draw=None: lambda nt, b: ground(nt, b, tone, .10, rough, draw)
    def tempered(nt, b):
        """Only a hand's breadth of steel ran hot enough to turn: straw, then plum, in a thin border round the steam parts."""
        v = M(nt, 'ADD', near(nt, [(-19, -46, 17), (-50, -16, 15)]), Q(nt, M(nt, 'SUBTRACT', noise(nt, 120, 8, .65).outputs[0], .5), .5)); n = nt.nodes.new('ShaderNodeValToRGB'); e = n.color_ramp.elements
        while len(e) < 4: e.new(.5)
        for q, (p, c) in zip(e, ((.15, (.030, .036, .055)), (.38, (.060, .040, .070)), (.58, (.090, .052, .038)), (.80, (.130, .095, .060)))): q.position = p; q.color = (*c, 1)
        nt.links.new(v, n.inputs[0]); over(nt, b, Q(nt, smooth(nt, v, .10, .45), .8), n.outputs[0])
    new('Iron', blue(rough=(.31, .50)), tempered, palmed, matted, gap_soot, lambda nt, b: handled_through(nt, b, HANDS), lambda nt, b: scratches(nt, b, amount=.35, dense=.70), lambda nt, b: worn_edges(nt, b, bare, .0009, .20, .22), lambda nt, b: corroded(nt, b, WET), dirt, greasy)
    if A['barrel'] == 'blued': new('BarrelSteel', blue((.088, .102, .132), (.27, .38), (.05, 1.7, 1.7)), ribbed, dressed, gap_soot, lambda nt, b: rubbed(nt, b), lambda nt, b: scratches(nt, b, amount=.35, dense=.70), lambda nt, b: worn_edges(nt, b, bare, .0009, .045, .10), lambda nt, b: corroded(nt, b, WET), dirt)
    else: new('BarrelSteel', lambda nt, b: ground(nt, b, (.20, .195, .185), .22, (.24, .44), (.03, 1, 1)), lambda nt, b: scratches(nt, b), lambda nt, b: worn_edges(nt, b, (.55, .53, .50)), lambda nt, b: corroded(nt, b, WET), dirt, greasy)
    for n in ('Steel', 'Nickel'): new(n, lambda nt, b: ground(nt, b, (.235, .225, .210), .12, (.30, .48), (.2, 1, 1)), lambda nt, b: scratches(nt, b, (.62, .60, .57)), lambda nt, b: worn_edges(nt, b, (.58, .56, .53)), lambda nt, b: corroded(nt, b, WET, .70), dirt, greasy)
    new('Blackened', blue((.028, .030, .036), (.30, .48)), lambda nt, b: worn_edges(nt, b, bare, .0007), dirt)
    new('Armour', blue((.070, .084, .112), (.28, .44)), lambda nt, b: scratches(nt, b, amount=.35, dense=.69), lambda nt, b: worn_edges(nt, b, (.46, .445, .42), .0009, .11, .18), lambda nt, b: dirt(nt, b, at=.38), greasy)
    new('HammerSteel', lambda nt, b: ground(nt, b, (.088, .080, .074), .14, (.34, .52), (.2, 1, 1), .16), thumbed, lambda nt, b: scratches(nt, b, (.42, .40, .38), .6), lambda nt, b: worn_edges(nt, b, (.40, .385, .36), .0009, .16, .24), lambda nt, b: corroded(nt, b, [(-74, -14, 14)], .60), lambda nt, b: dirt(nt, b, at=.30), greasy)
    new('Dusk', blue((.030, .038, .062), (.20, .36)), lambda nt, b: worn_edges(nt, b, bare, .0006, .08), dirt)
    brass = lambda nt, b: ground(nt, b, (.225, .135, .046), .16, (.30, .50)); lit = (.62, .42, .17)
    def soot(nt, b): x, y, z = place(nt); r = M(nt, 'SQRT', M(nt, 'ADD', Q(nt, y, y), Q(nt, z, z))); over(nt, b, Q(nt, Q(nt, smooth(nt, x, 103.0, 109.5), smooth(nt, M(nt, 'ADD', r, Q(nt, noise(nt, 160, 6).outputs[0], 5.0)), 15.5, 10.5)), .85), (.018, .015, .013), .8, .2)
    new('Brass', brass, knocked, soot, gap_soot, lambda nt, b: tarnish(nt, b, (.070, .040, .017)), lambda nt, b: scratches(nt, b, (.60, .42, .19), .7), lambda nt, b: worn_edges(nt, b, lit), dirt, lambda nt, b: verdigris(nt, b), greasy)
    cop = lambda nt, b: ground(nt, b, (.270, .108, .058), .10, (.32, .52), (1, .06, .06), .16)
    new('Copper', cop, lambda nt, b: tarnish(nt, b, (.100, .042, .026)), lambda nt, b: scratches(nt, b, (.66, .36, .23), .7), lambda nt, b: worn_edges(nt, b, (.70, .38, .24)), lambda nt, b: dirt(nt, b, at=.24), lambda nt, b: verdigris(nt, b), greasy)
    new('HotCopper', cop, lambda nt, b: tarnish(nt, b, (.085, .038, .024)), lambda nt, b: over(nt, b, Q(nt, smooth(nt, M(nt, 'ADD', hollow(nt), Q(nt, noise(nt, 120, 6).outputs[0], .25)), .16, .42), .85), (.060, .028, .018), .50), scorch, lambda nt, b: scratches(nt, b, (.66, .36, .23), .35, .70), lambda nt, b: worn_edges(nt, b, (.70, .38, .24)), lambda nt, b: dirt(nt, b, at=.24), lambda nt, b: verdigris(nt, b), greasy)
    def water(nt, b): b.inputs['Base Color'].default_value = (.006, .020, .020, 1); b.inputs['Roughness'].default_value = .03; b.inputs['Alpha'].default_value = .80; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .02
    new('Water', water)
    new('Red', lambda nt, b: C_red(nt, b), C.chipped, lambda nt, b: scratches(nt, b, (.30, .27, .24), .8), dirt)
    m = B_['OldBone']; nt = m.node_tree; b = nt.nodes['Principled BSDF']; aged(nt, b)


def C_red(nt, b):
    """Oxblood stove enamel, darker where it is thin."""
    n = noise(nt, 60, 6); c = ramp(nt, n, [(.35, (.050, .006, .005)), (.65, (.105, .011, .008))]); nt.links.new(c.outputs[0], b.inputs['Base Color']); b.inputs['Metallic'].default_value = 0; b.inputs['Roughness'].default_value = .30


def tarnish(nt, b, colour):
    """Brown oxide everywhere a thumb doesn't reach; rubbed back on the high ground."""
    v = M(nt, 'ADD', noise(nt, 42, 7, .6).outputs[0], Q(nt, hollow(nt, .005), .35)); d = torn(nt, v, .40, 260, .28, .12); over(nt, b, Q(nt, d, .72), colour, .50)


def verdigris(nt, b):
    d = Q(nt, torn(nt, hollow(nt, .0018), .52, 640, .5, .05), torn(nt, noise(nt, 85, 4).outputs[0], .56, 300, .2, .05)); over(nt, b, Q(nt, d, .8), (.075, .170, .125), .85, 0.0)


def scorch(nt, b):
    """The front of the copper, where hot steam leaks from the gap: soot first, then a narrow blue and violet line, then clean copper."""
    x, y, z = place(nt); v = M(nt, 'ADD', M(nt, 'DIVIDE', M(nt, 'SUBTRACT', -18.0, x), 19.0), Q(nt, M(nt, 'SUBTRACT', noise(nt, 90, 5, .5).outputs[0], .5), .22)); n = nt.nodes.new('ShaderNodeValToRGB'); e = n.color_ramp.elements
    while len(e) < 5: e.new(.5)
    for q, (p, c) in zip(e, ((.18, (.026, .020, .018)), (.34, (.060, .060, .105)), (.46, (.115, .050, .085)), (.60, (.200, .080, .045)), (.8, (.300, .125, .068)))): q.position = p; q.color = (*c, 1)
    nt.links.new(v, n.inputs[0]); over(nt, b, Q(nt, smooth(nt, v, .85, .45), .85), n.outputs[0])


def aged(nt, b):
    """Old bone: streaked along its length, brown towards the metal, long pores full of dirt, fine drying cracks, and a shine only where the palm has been."""
    grain_ = noise(nt, 260, 8, .68, (1, 1, .07)).outputs[0]; broad = noise(nt, 40, 5, .6, (1, 1, .35)); c = ramp(nt, broad, [(.36, (.120, .076, .040)), (.50, (.200, .142, .084)), (.66, (.275, .208, .132))]); b.inputs['Base Color'].links and nt.links.remove(b.inputs['Base Color'].links[0]); nt.links.new(c.outputs[0], b.inputs['Base Color']); rounded_edges(nt, b)
    b.inputs['Subsurface Weight'].default_value = .12; b.inputs['Subsurface Radius'].default_value = (.0012, .0007, .0004); over(nt, b, Q(nt, smooth(nt, grain_, .46, .66), .38), (.085, .046, .022)); r = M(nt, 'ADD', Q(nt, smooth(nt, noise(nt, 110, 8, .7).outputs[0], .35, .65), .22), .24); nt.links.new(r, b.inputs['Roughness'])
    pores = smooth(nt, noise(nt, 1150, 3, .6, (.9, 1, .09)).outputs[0], .625, .655); more = Q(nt, smooth(nt, noise(nt, 2300, 3, .6, (.9, 1, .16)).outputs[0], .61, .66), .7); pores = Q(nt, M(nt, 'MAXIMUM', pores, more), smooth(nt, noise(nt, 75, 5, .6, (1, 1, .4)).outputs[0], .44, .62)); over(nt, b, Q(nt, pores, .8), (.055, .028, .014), .7); press(nt, b, pores, .5, .00009)
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 95; c_ = nt.nodes.new('ShaderNodeTexCoord'); m = nt.nodes.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = (1, 1, .16); w = noise(nt, 160, 4); add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'MULTIPLY_ADD'; nt.links.new(w.outputs[1], add.inputs[0]); add.inputs[1].default_value = (.004,) * 3; nt.links.new(c_.outputs['Object'], add.inputs[2]); nt.links.new(add.outputs[0], m.inputs[0]); nt.links.new(m.outputs[0], v.inputs['Vector'])
    crack = Q(nt, smooth(nt, v.outputs['Distance'], .022, .006), smooth(nt, noise(nt, 65, 4).outputs[0], .50, .58)); over(nt, b, Q(nt, crack, .8), (.050, .026, .013), .7); press(nt, b, crack, .5, .00010)
    tan = torn(nt, hollow(nt), .16, 90, .55, .5); over(nt, b, Q(nt, tan, .7), (.130, .066, .030)); e = torn(nt, convex(nt, .0009), .05, 300, .2, .06); over(nt, b, Q(nt, e, .45), (.60, .50, .37), .22); dirt(nt, b, .0022, .42, (.034, .019, .010), .9)


def ribbed(nt, b):
    """Fine cross cuts on top of the rib and the strap, so that nothing glares along the sights."""
    x, y, z = place(nt); f = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(f.outputs['True Normal'], s.inputs[0]); up = Q(nt, smooth(nt, s.outputs[2], .92, .97), smooth(nt, M(nt, 'ABSOLUTE', y), 2.9, 2.7)); high = smooth(nt, z, 11.0, 11.4); plain = M(nt, 'MAXIMUM', smooth(nt, x, 58.0, 58.2), smooth(nt, x, 9.0, 8.8)); w = M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', M(nt, 'FRACT', M(nt, 'DIVIDE', x, .95)), .5)); h = Q(nt, Q(nt, up, high), plain); g_ = Q(nt, h, smooth(nt, w, .14, .30)); press(nt, b, g_, .9, .00022); over(nt, b, Q(nt, g_, .75), (.020, .017, .014), .7)


def dressed(nt, b):
    """The breech flats framed by two cut lines that stop in steps, and one line of brass laid in at the breech."""
    x, y, z = place(nt); f = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(f.outputs['True Normal'], s.inputs[0]); side = smooth(nt, M(nt, 'ABSOLUTE', s.outputs[1]), .985, .995); h = M(nt, 'ABSOLUTE', z); line = None
    for at, w, a, c in ((3.55, .34, -13, 33), (2.75, .20, -13, 29), (2.2, .20, -13, 26)):
        if at < 3: a, c = 26.5, 33 - (3.55 - at) * 2.2
        q = Q(nt, Q(nt, smooth(nt, M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', h, at)), w / 2 + .06, w / 2 - .06), smooth(nt, x, a, a + .1)), smooth(nt, x, c, c - .1)); line = q if line is None else M(nt, 'MAXIMUM', line, q)
    line = Q(nt, line, side); over(nt, b, Q(nt, line, .85), (.022, .018, .015), .6, .4); press(nt, b, line, 1.0, .00035)
    for at in (-15.6,): g_ = smooth(nt, M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', x, at)), .62, .56); over(nt, b, g_, (.42, .26, .09), .28, 1.0); e = smooth(nt, M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', x, at)), .68)), .10, .05); over(nt, b, Q(nt, e, .8), (.02, .017, .014), .7); press(nt, b, e, .8, .00012)


def gap_soot(nt, b):
    """Steam and soot spit from the gap between cylinder and barrel, so everything within a finger of it is smoked."""
    x, y, z = place(nt); v = M(nt, 'ADD', smooth(nt, M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', x, -17.5)), 9.5, 0.5), Q(nt, M(nt, 'SUBTRACT', noise(nt, 130, 7, .62).outputs[0], .5), .9)); d = Q(nt, smooth(nt, v, .35, .95), smooth(nt, z, -34.0, -22.0)); over(nt, b, Q(nt, d, .82), (.020, .017, .015), .78, .3)


def knocked(nt, b):
    """Small dents and a few deeper dings, each with a bright lip: brass is soft and this gun has been dropped."""
    n = noise(nt, 210, 2, .4).outputs[0]; press(nt, b, smooth(nt, n, .60, .74), .55, .00022); v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 230; c = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(c.outputs['Object'], v.inputs['Vector']); d = Q(nt, smooth(nt, v.outputs['Distance'], .20, .10), smooth(nt, noise(nt, 60, 3).outputs[0], .52, .58)); press(nt, b, d, .8, .00018); over(nt, b, Q(nt, d, .55), (.060, .038, .018), .6)


def matted(nt, b):
    """The back of the grip punched with rows of small diamonds; worn flat where the web of the hand sits."""
    x, y, z = place(nt); f = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(f.outputs['True Normal'], s.inputs[0]); back = Q(nt, Q(nt, smooth(nt, s.outputs[0], -.45, -.65), smooth(nt, z, -41.0, -41.3)), smooth(nt, M(nt, 'ABSOLUTE', y), 5.6, 5.3)); t = lambda q: M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', M(nt, 'FRACT', M(nt, 'DIVIDE', q, 1.25)), .5)); k = Q(nt, z, .62); v = M(nt, 'MAXIMUM', t(M(nt, 'ADD', y, k)), t(M(nt, 'SUBTRACT', y, k))); g_ = Q(nt, back, smooth(nt, v, .30, .44)); press(nt, b, g_, .9, .00022); over(nt, b, Q(nt, g_, .8), (.022, .017, .013), .75)


CARE_FINISH = C.finishes


# ---------------------------------------------------------------- light

def studio(samples, size):
    """A photographed room for the reflections, one hard key, one rim from behind. The background stays plain."""
    from mathutils import Vector
    T.studio(samples, size); sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(sc.objects) if o.type == 'LIGHT']
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .004; sc.cycles.use_denoising = bool(A['clean']); sc.cycles.denoising_prefilter = 'ACCURATE'; sc.view_settings.look = 'AgX - High Contrast'
    nt = sc.world.node_tree; bg = nt.nodes['Background']; out = nt.nodes['World Output']; t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(os.path.join(bpy.utils.resource_path('LOCAL') or bpy.utils.resource_path('SYSTEM'), 'datafiles/studiolights/world', A['world'] + '.exr'))
    c = nt.nodes.new('ShaderNodeTexCoord'); m = nt.nodes.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value = (0, 0, radians(A['spin'])); nt.links.new(c.outputs['Generated'], m.inputs[0]); nt.links.new(m.outputs[0], t.inputs[0]); e = nt.nodes.new('ShaderNodeBackground'); e.inputs[1].default_value = A['power']; nt.links.new(t.outputs[0], e.inputs[0])
    lp = nt.nodes.new('ShaderNodeLightPath'); x = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Camera Ray'], x.inputs[0]); nt.links.new(e.outputs[0], x.inputs[1]); nt.links.new(bg.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], out.inputs[0]); bg.inputs[0].default_value = (.045, .050, .058, 1)
    for loc, power, sx, sy, col in (((.25, .45, .75), 17, .45, .22, (1, .93, .84)), ((-.55, -.25, .45), A['rim'], .10, .7, (.78, .88, 1)), ((.55, .50, -.30), 3.0, .5, .35, (.75, .86, 1)), ((-.55, .40, .12), 3.0, .12, .6, (1, .90, .78)), ((.10, 1.0, .22), 3.2, .9, .6, (.80, .89, 1)), ((.10, -1.0, .22), 3.2, .9, .6, (.80, .89, 1))):
        l = bpy.data.lights.new('L', 'AREA'); l.energy = power * A['key']; l.shape = 'RECTANGLE'; l.size, l.size_y, l.color = sx, sy, col; o = bpy.data.objects.new('L', l); sc.collection.objects.link(o); loc = (loc[0], -loc[1], loc[2]) if A['flip'] else loc; o.location = loc; o.rotation_euler = (Vector((-.01, 0, -.04)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


CAMS = {**C.CAMS, 'hero': ((.36, .55, .20), (.004, 0, -.052), 100), 'heroR': ((.36, -.55, .20), (.004, 0, -.052), 100), 'low': ((-.02, .5, -.10), (-.03, 0, -.035), 100)}; CAMS['engineR'] = ((-.005, -.42, .055), (-.046, 0, -.030), 95); CAMS['closeR'] = (tuple(q * s for q, s in zip(CAMS['close'][0], (1, -1, 1))), CAMS['close'][1], CAMS['close'][2])


def deco(m):
    """One engraved field and no more: sun rays standing round the wheel between two bands, long and short by turns, cut in the flat of the frame."""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; x, y, z = place(nt); a, c = M(nt, 'SUBTRACT', x, R.WHEEL.x), M(nt, 'SUBTRACT', z, R.WHEEL.z); r = M(nt, 'SQRT', M(nt, 'ADD', Q(nt, a, a), Q(nt, c, c))); step = tau / 56; t = M(nt, 'DIVIDE', M(nt, 'ARCTAN2', c, a), step)
    f = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(f.outputs['True Normal'], s.inputs[0]); flat = Q(nt, smooth(nt, M(nt, 'ABSOLUTE', s.outputs[1]), .97, .99), smooth(nt, convex(nt, .0022), .10, .03))
    off = Q(nt, Q(nt, M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', M(nt, 'FRACT', t), .5)), step), r); odd = M(nt, 'GREATER_THAN', M(nt, 'FRACT', M(nt, 'DIVIDE', M(nt, 'FLOOR', t), 2.0)), .25); end = M(nt, 'ADD', 23.2, Q(nt, odd, 2.0)); wide = Q(nt, smooth(nt, M(nt, 'SUBTRACT', end, r), 0, 6.0), .80); ray = Q(nt, smooth(nt, M(nt, 'SUBTRACT', wide, off), 0, .55), smooth(nt, r, 19.6, 19.7))
    band = lambda at, w: smooth(nt, M(nt, 'ABSOLUTE', M(nt, 'SUBTRACT', r, at)), w / 2 + .05, w / 2); cut_ = Q(nt, M(nt, 'MAXIMUM', ray, M(nt, 'MAXIMUM', band(19.0, .30), band(26.0, .34))), flat); over(nt, b, Q(nt, smooth(nt, cut_, .45, .95), .85), (.020, .017, .015), .6, .4); press(nt, b, cut_, 1.0, .00055)


def engraved():
    """The cut lines, laid over the new metal from the study's drawings."""
    im = {k: next(i for i in bpy.data.images if i.name.startswith(f'driver_{k}_')) for k in ('metal', 'bone')}
    if A['engrave'] == 'deco': deco(bpy.data.materials['Iron'])
    elif A['engrave']: engrave('Iron', im['metal'], (.016, .013, .011), .35); [engrave(n, im['metal'], (.016, .014, .012), .6) for n in ('BarrelSteel', 'Steel', 'Nickel')]
    nt = bpy.data.materials['OldBone'].node_tree; b = nt.nodes['Principled BSDF']; r, gr, h, sq = sheet(nt, im['bone']); on = smooth(nt, sq, .25, .5); over(nt, b, Q(nt, Q(nt, r, on), .88), (.045, .024, .014), .5); over(nt, b, Q(nt, Q(nt, gr, on), .72), (.105, .052, .024), .5); press(nt, b, M(nt, 'SUBTRACT', Q(nt, h, on), Q(nt, r, .3)), .9, .00055, False)


def make():
    """Cutting the shape takes a minute, so it is kept; the surfaces are made afresh every time."""
    import hashlib, tempfile
    here = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(CLIMB))
    if A['armor']: d['shape']['length'] = A['grip'] or __import__('driver_armor').GRIP
    F.FORM = 'side'; F.WEEPS = [(-37, 8, -43), (-20, 8, -46)]; R.genes(d['shape']); read = lambda *f: b''.join(open(os.path.join(here, q), 'rb').read() for q in f)
    def keep(tag, key, do):
        p = os.path.join(tempfile.gettempdir(), f'driver_{tag}_' + hashlib.md5(key).hexdigest()[:12] + '.blend')
        if not os.path.exists(p): do(); [i.pack() for i in bpy.data.images if i.name.startswith('driver_')]; q = p[:-6] + f'_{os.getpid()}.blend'; bpy.ops.wm.save_as_mainfile(filepath=q); os.replace(q, p)
        return p
    k1 = read('driver_form.py', 'driver_care.py') + json.dumps([d['shape'], d['care']]).encode(); first = keep('shape', k1, lambda: build(d['care']))
    LINK = None
    if A['armor']: import driver_armor as LINK; LINK.use()
    elif A['link']: import driver_link as LINK; LINK.use()
    def more(): import driver_aaa_parts as X; bpy.ops.wm.open_mainfile(filepath=first); bpy.data.materials.new('Armour'); X.add(); LINK and LINK.add(); X.unwrap(); X.geometry_maps(A['geo'])
    kept = keep('full', k1 + read('driver_aaa_parts.py') + (read('driver_armor.py') if A['armor'] else read('driver_link.py') if A['link'] else b'') + str(A['geo']).encode(), more)
    bpy.ops.wm.open_mainfile(filepath=kept); [o.__setitem__('bone', 'top') for o in bpy.data.objects if o.name.startswith(('Crown', 'MuzzleLine', 'Bead', 'LugScrew', 'Proof'))]; C.CARE.update(d['care']); want = {o.name: [m.name if m else None for m in o.data.materials] for o in bpy.data.objects if o.type == 'MESH'}
    for m in list(bpy.data.materials): m.name = 'zz' + m.name
    surfaces.build(); C.finishes = finishes; finishes(); engraved()
    for n, ms in want.items():
        for i, m in enumerate(ms):
            if m: bpy.data.objects[n].data.materials[i] = bpy.data.materials[next((q for k, q in WEARS if n.startswith(k)), m)]


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True); p.add_argument('--name', default='aaa'); p.add_argument('--check'); p.add_argument('--shots', default='hero'); p.add_argument('--samples', type=int, default=32); p.add_argument('--scale', type=float, default=.7); p.add_argument('--set', default='{}'); a = p.parse_args()
    A.update(json.loads(a.set)); os.makedirs(a.out, exist_ok=True); import time; t0 = time.time(); make(); print('made', time.time() - t0)
    if a.check: [print(run, R.crossings_side(run)) for run in a.check.split(',')]; sys.exit()
    if A['link'] or A['armor']: R.pose_side(turn=A.get('turn', 0))
    if A['works']:                                                                    # 1: the insides, which don't show; 2: sawn open down the middle; 3: sawn through the right engine
        import driver_works as W; W.add(); R.pose_side(turn=A.get('turn', 0), step=W.star(A.get('turn', 0)), pull=A.get('pull', 0), cock=A.get('cock', 0), open_=A.get('open', 0)); A['works'] > 1 and W.saw(*((0, 1) if A['works'] == 2 else (8.8, -1)))
    studio(a.samples, (int(1800 * a.scale), int(1200 * a.scale)))
    for s in a.shots.split(','): e, t, l = CAMS[s]; T.shoot(os.path.join(a.out, f'{a.name}_{s}.png'), e, t, lens=l)
