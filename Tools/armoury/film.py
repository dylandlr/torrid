"""Stills and a slow-motion shot, rendered from the baked model.

python Tools/armoury/film.py --item starling|lacquer --dir DIR stills [views] | frames [first last]
DIR holds <Name>_Baked.blend. Film time runs at one twelfth of real time.
"""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from math import exp, sin, cos, tau
from mathutils import Vector
import importlib
ITEM = sys.argv.pop(sys.argv.index('--item') + 1) if '--item' in sys.argv else 'starling'
if '--item' in sys.argv: sys.argv.remove('--item')
T = importlib.import_module(ITEM); import starling as B; N = T.NAME

SLOW, RATE, START, FRAMES = 12, 30, .018, 66
EYE, AIM, LENS = getattr(T, 'FILM', ((.20, .56, .13), (.105, 0, -.012), 48))


def puff_material(k):
    m = bpy.data.materials.new(f'Puff{k}'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    c = N('ShaderNodeTexCoord'); g = N('ShaderNodeTexGradient'); g.gradient_type = 'SPHERICAL'; mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2, 2, 2); mp.inputs['Location'].default_value = (-1, -1, 0)
    n = N('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = 5.5; n.inputs['Detail'].default_value = 5; n.inputs['W'].default_value = k * 7.3
    L(c.outputs['UV'], mp.inputs[0]); L(mp.outputs[0], g.inputs[0]); L(c.outputs['UV'], n.inputs['Vector'])
    p = N('ShaderNodeMath'); p.operation = 'POWER'; p.inputs[1].default_value = 1.5; L(g.outputs[1], p.inputs[0])
    r = N('ShaderNodeMapRange'); r.inputs[1].default_value = .40; r.inputs[2].default_value = .74; L(n.outputs[0], r.inputs[0])
    a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; L(p.outputs[0], a.inputs[0]); L(r.outputs[0], a.inputs[1])
    v = N('ShaderNodeValue'); v.name = 'Fade'; b = N('ShaderNodeMath'); b.operation = 'MULTIPLY'; L(a.outputs[0], b.inputs[0]); L(v.outputs[0], b.inputs[1])
    t = N('ShaderNodeBsdfTransparent'); e = N('ShaderNodeEmission'); e.inputs[0].default_value = (.80, .87, .92, 1); e.inputs[1].default_value = .8
    x = N('ShaderNodeMixShader'); o = N('ShaderNodeOutputMaterial'); L(b.outputs[0], x.inputs[0]); L(t.outputs[0], x.inputs[1]); L(e.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0])
    return m


class Steam:
    """Muzzle jet, then a slow breath from the gland. Drag stops the jet, heat lifts it."""
    def __init__(self, leave, cam):
        rnd = random.Random(17); self.p = []; self.cam = cam
        for i in range(64):
            muzzle = i < 46; bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.data.materials.append(puff_material(i))
            if muzzle:
                born = leave + .010 * (i / 46) ** 1.6; v = 26 * exp(-(born - leave) / .006) * rnd.uniform(.55, 1) + 1.0; at = (T.TRAVEL * .001 + .002, 0, 0)
                q = Vector((1, rnd.gauss(0, .13), rnd.gauss(0, .13))) * v; size = .010
            else:
                born = leave + .002 + .0016 * (i - 46); ang = rnd.uniform(0, tau); at = (-.003, .013 * cos(ang), .013 * sin(ang)); q = Vector((rnd.uniform(-.3, .3), cos(ang), sin(ang))) * rnd.uniform(.5, 1.4); size = .005
            self.p.append((o, born, Vector(at), q, size, rnd.uniform(.6, 1), rnd.uniform(0, tau)))
    def at(self, t):
        for o, born, at, v, size, a, spin in self.p:
            s = t - born; o.hide_render = s <= 0
            if s <= 0: continue
            drag = .0065; o.location = at + v * drag * (1 - exp(-s / drag)) + Vector((0, 0, .22 * s))
            k = size + .062 * (1 - exp(-s / .035)) * (1 if size > .006 else .35); o.scale = (k, k, k)
            o.rotation_euler = self.cam.rotation_euler; o.rotation_euler.rotate_axis('Z', spin + s * 2)
            o.data.materials[0].node_tree.nodes['Fade'].outputs[0].default_value = a * .8 * exp(-s / .055)


def main():
    a = sys.argv[1:]; d = a[a.index('--dir') + 1]; mode = 'frames' if 'frames' in a else 'stills'
    bpy.ops.wm.open_mainfile(filepath=os.path.join(d, f'{N}_Baked.blend'))
    r = bpy.data.objects['SK_' + N]; info = T.clips(r); leave = .05 + info['shot']['time']
    if mode == 'stills':
        B.studio(64, (2400, 1600)); info['pose'](0, strike=info['cock'])
        for n in (a[a.index('stills') + 1:] or list(T.VIEWS)): B.shoot(os.path.join(d, f'{N}_{n}.png'), *T.VIEWS[n], lens={'eye': 50, 'heart': 55}.get(n, 70))
        return
    B.studio(14, (1120, 630)); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 48; sc.render.use_persistent_data = True
    c = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(c); sc.camera = c
    c.location = EYE; c.rotation_euler = (Vector(AIM) - c.location).to_track_quat('-Z', 'Y').to_euler(); st = Steam(leave, c)
    i = a.index('frames'); lo, hi = (int(a[i + 1]), int(a[i + 2])) if len(a) > i + 2 else (0, FRAMES)
    for f in range(lo, hi):
        t = START + f / RATE / SLOW; info['pose'](0, **info['fire'](t)); st.at(t)
        B.shoot(os.path.join(d, 'f', f'{f:04d}.png'), c.location, AIM, lens=LENS)


main()
