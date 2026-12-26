"""The thaw cart's materials, made of noise in the cart's own coordinates so nothing depends on UVs until they are baked."""
import bpy

# name: (kind, colour, second colour, roughness low, high, extra)
WOOD, METAL, PAINT, PLAIN = 'wood', 'metal', 'paint', 'plain'
LOOK = {
    'oak': (WOOD, (.120, .064, .031), (.036, .018, .009), .52, .78), 'ash': (WOOD, (.200, .120, .060), (.078, .042, .020), .45, .7),
    'iron': (METAL, (.075, .070, .068), (.150, .055, .022), .42, .75), 'steel': (METAL, (.50, .48, .46), (.20, .16, .12), .22, .5), 'spring': (METAL, (.13, .125, .13), (.15, .06, .03), .35, .65),
    'blued': (METAL, (.030, .062, .180), (.12, .10, .16), .2, .4), 'brass': (METAL, (.62, .36, .105), (.150, .085, .032), .20, .52), 'copper': (METAL, (.62, .235, .105), (.12, .19, .15), .24, .58),
    'soot': (PAINT, (.012, .012, .013), (.10, .095, .09), .55, .8), 'paint': (PAINT, (.012, .070, .066), (.12, .055, .024), .34, .62), 'enamel': (PAINT, (.010, .052, .050), (.12, .11, .10), .2, .45), 'enamelred': (PAINT, (.190, .016, .010), (.12, .11, .10), .2, .45),
    'rubber': (PLAIN, (.018, .016, .015), (.075, .062, .050), .7, .92), 'leather': (PLAIN, (.105, .038, .014), (.030, .011, .005), .42, .7), 'sack': (PLAIN, (.33, .24, .135), (.17, .115, .06), .85, .97), 'cork': (PLAIN, (.36, .21, .10), (.18, .09, .04), .8, .95),
    'ebony': (PLAIN, (.020, .014, .011), (.05, .03, .02), .3, .5), 'dial': (PLAIN, (.74, .69, .56), (.55, .46, .30), .35, .5), 'black': (PLAIN, (.010, .009, .008), (.02, .02, .02), .4, .6), 'red': (PLAIN, (.42, .02, .012), (.3, .02, .01), .4, .6),
}


def get(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; p = N['Principled BSDF']
    co = N.new('ShaderNodeTexCoord').outputs['Object']

    def link(a, b):
        L.new(a, b); return b.node

    def noise(scale, detail=6, vec=None, rough=.6):
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; L.new(vec or co, n.inputs['Vector']); return n.outputs[0]

    def ramp(f, a, b):
        r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value = a; r.inputs['From Max'].default_value = b; L.new(f, r.inputs['Value']); return r.outputs[0]

    def mix(f, a, b, kind='MIX'):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = kind
        for s, v in zip((x.inputs['Factor'], x.inputs[6], x.inputs[7]), (f, a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, s)
            else:
                s.default_value = v if isinstance(v, (int, float)) else (*v, 1)
        return x.outputs[2]

    def math(op, a, b=None):
        x = N.new('ShaderNodeMath'); x.operation = op; x.use_clamp = op != 'SUBTRACT'
        for s, v in zip(x.inputs, (a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, s)
            elif v is not None:
                s.default_value = v
        return x.outputs[0]

    def bump(h, strength, dist, normal=None):
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = dist; L.new(h, b.inputs['Height'])
        if normal:
            L.new(normal, b.inputs['Normal'])
        return b.outputs[0]
    if name in ('glass', 'pane', 'ice', 'water', 'flame'):
        p.inputs['Transmission Weight'].default_value = 1; p.inputs['IOR'].default_value = 1.31 if name in ('ice', 'water') else 1.45; p.inputs['Roughness'].default_value = .03; p.inputs['Base Color'].default_value = (.93, .97, .96, 1)
        if name == 'ice':
            cloud = ramp(noise(9, 8), .42, .66); fine = ramp(noise(70, 4), .35, .8)
            L.new(mix(cloud, (.72, .90, .95), (.95, .98, 1.)), p.inputs['Base Color']); L.new(math('ADD', math('MULTIPLY', cloud, .38), math('MULTIPLY', fine, .14)), p.inputs['Roughness'])
            L.new(math('SUBTRACT', 1., math('ADD', math('MULTIPLY', cloud, .55), .30)), p.inputs['Transmission Weight']); L.new(bump(noise(28, 3), .35, .004, bump(noise(160, 3), .2, .0012)), p.inputs['Normal'])
        if name == 'flame':
            p.inputs['Emission Color'].default_value = (1, .45, .12, 1); p.inputs['Emission Strength'].default_value = 14
        return m
    kind, a, b, r0, r1 = LOOK[name]
    grime = ramp(noise(7, 8), .42, .72); fine = noise(55, 6); geo = N.new('ShaderNodeNewGeometry')
    # An edge is where the normal, rounded over 4 mm, leaves the face's own. (Pointiness is read at the corners, and a board has nothing else.)
    bv = N.new('ShaderNodeBevel'); bv.samples = 6; bv.inputs['Radius'].default_value = .004; dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L.new(bv.outputs[0], dt.inputs[0]); L.new(geo.outputs['Normal'], dt.inputs[1])
    edge = math('MULTIPLY', ramp(math('SUBTRACT', 1., dt.outputs['Value']), .01, .14), ramp(noise(24, 5), .34, .6))
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 6; ao.inputs['Distance'].default_value = .035; dirt = math('SUBTRACT', 1., ramp(ao.outputs['AO'], .25, .85))
    if kind == WOOD:
        # grain runs along the longest side of each piece, which the model writes on the object
        mp = N.new('ShaderNodeMapping'); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'grain'; L.new(at.outputs['Vector'], mp.inputs['Vector']); mp.inputs['Scale'].default_value = (1, 1, 1)
        lines = noise(1, 10, mp.outputs[0], .72); pores = ramp(noise(5, 3, mp.outputs[0]), .60, .70)
        col = mix(ramp(lines, .30, .68), b, a); col = mix(math('MULTIPLY', pores, .55), col, tuple(k * .35 for k in b)); col = mix(math('MULTIPLY', edge, .5), col, tuple(min(1, k * 1.9) for k in a)); col = mix(math('MULTIPLY', grime, .35), col, tuple(k * .5 for k in b))
        big = ramp(noise(.35, 2, mp.outputs[0]), .3, .7); col = mix(math('MULTIPLY', big, .45), col, (.090, .062, .044))      # grey where the weather got in
        L.new(bump(lines, .35, .0012, bump(pores, .25, -.0008)), p.inputs['Normal']); wear = lines
    elif kind == METAL:
        old = math('MULTIPLY', math('MAXIMUM', grime, dirt), .85 if name in ('iron', 'spring') else .72); old = math('SUBTRACT', old, math('MULTIPLY', edge, .8))
        col = mix(old, a, b); col = mix(math('MULTIPLY', edge, .55), col, tuple(min(1, k * 1.5 + .05) for k in a)); p.inputs['Metallic'].default_value = 1
        if name in ('iron', 'copper'):
            L.new(math('SUBTRACT', 1., math('MULTIPLY', old, .55)), p.inputs['Metallic'])
        L.new(bump(fine, .10 if name != 'iron' else .3, .0006), p.inputs['Normal']); wear = math('MAXIMUM', grime, dirt)
    elif kind == PAINT:
        chips = ramp(math('ADD', math('MULTIPLY', edge, .42), math('MULTIPLY', noise(26, 9, rough=.75), .8)), .548, .585); col = mix(ramp(noise(5, 7), .3, .8), a, tuple(k * 1.55 for k in a)); col = mix(math('MULTIPLY', dirt, .6), col, (.030, .020, .012)); col = mix(chips, col, b)
        L.new(bump(math('SUBTRACT', 1., chips), .35, .0006, bump(fine, .06, .0005)), p.inputs['Normal']); wear = math('MAXIMUM', chips, grime)
        if name not in ('paint', 'soot'):
            p.inputs['Coat Weight'].default_value = .3; L.new(math('MULTIPLY', chips, .9), p.inputs['Metallic'])
    else:
        col = mix(math('MAXIMUM', ramp(fine, .4, .75) if name in ('sack', 'cork') else grime, math('MULTIPLY', dirt, .7)), a, b); wear = grime
        if name == 'sack':
            w = N.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 95; L.new(co, w.inputs['Vector']); w2 = N.new('ShaderNodeTexWave'); w2.bands_direction = 'Y'; w2.inputs['Scale'].default_value = 95; L.new(co, w2.inputs['Vector']); wv = math('MULTIPLY', w.outputs[1], w2.outputs[1]); col = mix(math('MULTIPLY', wv, .45), b, col); L.new(bump(wv, .6, .0010), p.inputs['Normal'])
        else:
            L.new(bump(noise(210 if name == 'leather' else 90, 4), .22, .0006), p.inputs['Normal'])
    L.new(col, p.inputs['Base Color']); q = N.new('ShaderNodeMapRange'); q.inputs['To Min'].default_value = r0; q.inputs['To Max'].default_value = r1; L.new(wear, q.inputs['Value']); L.new(q.outputs[0], p.inputs['Roughness'])
    return m


def grain(o):
    """Coordinates for the wood: stretched along the piece, with its own offset so no two boards match"""
    import random
    from mathutils import Vector
    me = o.data
    if not me.materials or LOOK.get(me.materials[0].name, ('',))[0] != WOOD:
        return
    lo = [min(v.co[k] for v in me.vertices) for k in range(3)]; hi = [max(v.co[k] for v in me.vertices) for k in range(3)]; d = [h - l for h, l in zip(hi, lo)]; long = d.index(max(d)); rnd = random.Random(sum(int(v * 1e4) for v in lo + hi)); off = Vector([rnd.uniform(-50, 50) for _ in range(3)])
    a = me.attributes.new('grain', 'FLOAT_VECTOR', 'POINT'); round_ = o.name.startswith(('felloe', 'hub'))
    for v in me.vertices:
        c = v.co
        if round_:
            import math
            y, z = c.y - .03, c.z - .42; q = Vector((c.x * 90, math.hypot(y, z) * 90, math.atan2(z, y) * 2.2))
        else:
            q = Vector([c[k] * (5 if k == long else 85) for k in range(3)])
        a.data[v.index].vector = q + off
