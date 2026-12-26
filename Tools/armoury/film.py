"""Stills and a slow-motion shot, rendered from the baked model.

python Tools/armoury/film.py --item starling|lacquer|capstan --dir DIR stills [views] | frames [first last]
DIR holds <Name>_Baked.blend and, for frames, plume/ from plume.py. The item's CLOCK says how slow it runs.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import importlib
ITEM = sys.argv.pop(sys.argv.index('--item') + 1) if '--item' in sys.argv else 'starling'
if '--item' in sys.argv: sys.argv.remove('--item')
T = importlib.import_module(ITEM); import starling as B; N = T.NAME

SLOW, RATE, START, FRAMES = T.CLOCK
EYE, AIM, LENS = T.FILM


class Steam:
    """Stands the solved plume (plume.py) up in the barrel's plane, one picture for each frame."""
    def __init__(self, folder, side=0):
        L = T.TRAVEL * .001; self.folder = folder; low = -getattr(T, 'RHO', 0) * .001; self.last = len([n for n in os.listdir(folder) if n.endswith('.png')]) - 1; me = bpy.data.meshes.new('Plume'); x0, x1 = L - .002, L + .378
        me.from_pydata([(x0, side, low - .08), (x1, side, low - .08), (x1, side, low + .08), (x0, side, low + .08)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new()
        for l, q in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = q
        self.o = bpy.data.objects.new('Plume', me); bpy.context.collection.objects.link(self.o)
        m = bpy.data.materials.new('Plume'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new; me.materials.append(m)
        self.t = N('ShaderNodeTexImage'); self.t.extension = 'CLIP'; e = N('ShaderNodeEmission'); e.inputs[1].default_value = .85; c = N('ShaderNodeBsdfTransparent'); x = N('ShaderNodeMixShader'); o = N('ShaderNodeOutputMaterial')
        K(self.t.outputs[0], e.inputs[0]); K(self.t.outputs[1], x.inputs[0]); K(c.outputs[0], x.inputs[1]); K(e.outputs[0], x.inputs[2]); K(x.outputs[0], o.inputs[0])
    def at(self, f):
        old = self.t.image; self.t.image = bpy.data.images.load(os.path.join(self.folder, f'{min(f, self.last):04d}.png')); self.t.image.colorspace_settings.name = 'Non-Color'
        if old: bpy.data.images.remove(old)


def main():
    a = sys.argv[1:]; d = a[a.index('--dir') + 1]; mode = 'frames' if 'frames' in a else 'stills'
    bpy.ops.wm.open_mainfile(filepath=os.path.join(d, f'{N}_Baked.blend'))
    r = bpy.data.objects['SK_' + N]; info = T.clips(r)
    if mode == 'stills':
        B.studio(64, (2400, 1600)); info['pose'](0, **({'strike': info['cock']} if info['cock'] else {}))
        for n in (a[a.index('stills') + 1:] or list(T.VIEWS)): B.shoot(os.path.join(d, f'{N}_{n}.png'), *T.VIEWS[n], lens={'eye': 50, 'heart': 55}.get(n, 70))
        return
    B.studio(14, (1280, 720)); sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 48; sc.render.use_persistent_data = True
    c = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(c); sc.camera = c
    c.location = EYE; c.rotation_euler = (Vector(AIM) - c.location).to_track_quat('-Z', 'Y').to_euler(); st = Steam(os.path.join(d, 'plume')); again = round(T.M.GAP * SLOW * RATE) if hasattr(T, 'HIT') else FRAMES; second = Steam(os.path.join(d, 'plume'), .0002) if again < FRAMES else None      # each shot of a string has its own sheet of steam
    i = a.index('frames'); lo, hi = (int(a[i + 1]), int(a[i + 2])) if len(a) > i + 2 else (0, FRAMES)
    for f in range(lo, hi):
        t = START + f / RATE / SLOW; info['pose'](0, **info.get('film', info['fire'])(t)); st.at(f)
        if second: second.at(max(0, f - again))
        B.shoot(os.path.join(d, 'f', f'{f:04d}.png'), c.location, AIM, lens=LENS)


main()
