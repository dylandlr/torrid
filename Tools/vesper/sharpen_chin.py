"""Give the two prongs under Vesper's mouth the length and points of dyl's picture. Needs `pip install numpy`.

python3 sharpen_chin.py <straightened HD file.glb> <straightened file to change.glb> <out.glb>
Run straighten_chin.py first. The prongs are measured on the HD file, and both files get the same change, so they stay alike.
Moves only the points below the mouth, and turns their normals with the stretch.
"""
import json, struct, sys
import numpy as np
STRETCH, WEB, TIP = .34, .68, .07   # a third longer; the web between the prongs ends at .68 of their old length; tips keep 7% of their width
KIND = {5126: '<f4', 5121: 'u1', 5123: '<u2'}; unit = lambda v: v/np.linalg.norm(v)


def load(path):
    raw = bytearray(open(path, 'rb').read()); size = struct.unpack_from('<I', raw, 12)[0]; g = json.loads(raw[20:20+size]); start = 28+size
    def view(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; wide = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; kind = np.dtype(KIND[a['componentType']])
        assert v.get('byteStride', 0) in (0, wide*kind.itemsize) and not a.get('normalized') and 'sparse' not in a
        return np.frombuffer(raw, kind, a['count']*wide, start+v.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, wide)
    parts = [p for m in g['meshes'] for p in m['primitives'] if 'JOINTS_0' in p['attributes']]
    main = max(parts, key=lambda p: g['accessors'][p['attributes']['POSITION']]['count'])['attributes']; P, N, J, W = (view(main[k]) for k in ('POSITION', 'NORMAL', 'JOINTS_0', 'WEIGHTS_0'))
    head = [g['nodes'][j]['name'] for j in g['skins'][0]['joints']].index('Head')
    eyes = np.unique(view(next(p for p in parts if 'optics' in g['materials'][p['material']]['name'])['attributes']['POSITION']), axis=0).astype(float)
    return raw, P, N, np.where(J == head, W, 0).sum(1) > .999, eyes


_, P, _, own, eyes = load(sys.argv[1]); p = P.astype(float)
mid = eyes.mean(0); side = np.linalg.svd(eyes-mid, full_matrices=False)[2][0]; mid = (eyes[(eyes-mid)@side > 0].mean(0)+eyes[(eyes-mid)@side < 0].mean(0))/2
up = np.array([-.06, .3, -.06]); up = unit(up-side*(up@side)); high = (p-mid)@up; chin = own & (high < -.09)
tips = p[chin & (high < high[chin].min()+.006)].mean(0); lip = p[chin & (high > -.094)].mean(0); down = unit(tips-lip-side*((tips-lip)@side)); long = (tips-lip)@down; deep = np.cross(down, side)
place = lambda q: ((q-lip)@down/long, (q-lip)@side, (q-lip)@deep)
t, x, y = place(p); z = chin & (t > WEB); cut = (x[z & (t > .85)].min()+x[z & (t > .85)].max())/2; steps = np.linspace(WEB, 1, 17); shape = {}
for right in (False, True):
    for name, v in (('x', x), ('y', y)):
        k = z & ((x > cut) == right); at = (steps[1:]+steps[:-1])/2; rows = [v[k & (t >= a-.012) & (t < b+.012)] for a, b in zip(steps[:-1], steps[1:])]
        # Straight edges, fitted below the web and above the round tips, so that no bump of the rim is copied along.
        good = (at > .76) & (at < .92); fit = lambda f: np.polyfit(at[good], np.array([f(r) for r in rows])[good], 1); shape[right, name] = fit(np.min), fit(np.max)


def point(v, t, right, name):
    """Give one prong's cross section straight sides from the web to a point."""
    low, top = shape[right, name]; u = np.minimum(t, .93); a, b = np.polyval(low, u), np.polyval(top, u); a0, b0 = np.polyval(low, WEB), np.polyval(top, WEB); end = (np.polyval(low, .93)+np.polyval(top, .93))/2
    far = ((t-WEB)/(1-WEB)).clip(0, 1); half = (b0-a0)*TIP/2; share = (v-a)/(b-a)
    return (a0+(end-half-a0)*far)*(1-share)+(b0+(end+half-b0)*far)*share


raw, P, N, own, _ = load(sys.argv[2]); p = P.astype(float); t, x, y = place(p); k = own & (((p-mid)@up) < -.08) & (t > 0); t, x, y = t[k], x[k], y[k]; n = N[k].astype(float)
for right in (False, True):
    m = (t > WEB) & ((x > cut) == right); x[m], y[m] = point(x[m], t[m], right, 'x'), point(y[m], t[m], right, 'y')
# An even stretch keeps straight edges straight. It starts softly under the lip.
ease = .2; far = np.where(t < ease, t*t/(2*ease), t-ease/2)*STRETCH/(1-ease/2); slope = np.where(t < ease, t/ease, 1)*STRETCH/(1-ease/2)
P[k] = (lip+np.outer((t+far)*long, down)+np.outer(x, side)+np.outer(y, deep)).astype('f4')
n -= np.outer((n@down)*slope/(1+slope), down); N[k] = (n/np.linalg.norm(n, axis=1, keepdims=True)).astype('f4')
open(sys.argv[3], 'wb').write(raw); print('VESPER_PRONGS', k.sum(), 'points, prongs', round(long*100, 1), 'to', round(long*(1+STRETCH)*100, 1), 'cm from the lip')
