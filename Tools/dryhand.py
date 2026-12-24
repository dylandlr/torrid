"""Cut the two fused Dryhand meshes into the parts the street people move by.

  python Tools/dryhand.py cut OUT_FOLDER BODY.glb HEAD.glb        numpy, scipy, pillow
  python Tools/dryhand.py bake OUT_FOLDER [--size 4096]           bpy 5.3.1

The GLBs in Docs/Winders/Source are Draco packed. Unpack first: npx @gltf-transform/cli copy IN OUT
Game axes throughout: x forward, y right, z up, centimetres. Joint lengths are those of PoseCitizens.
"""
import io, json, struct, sys
from pathlib import Path
import numpy as np

TALL = 178.
# Joints measured on the mesh, right side (y > 0), before anything moves.
SHOULDER, ELBOW, WRIST = (-2., 18.9, 137.), (-2.4, 28.4, 112.), (3.4, 33.9, 88.)
KNUCKLE = (6.3, 38.4, 79.5)
KNEE, ANKLE = (-1.8, 11.7, 47.3), (-4.3, 11.9, 9.)
TRUNK_Y = .915                      # brings the shoulders in to the game's 17.15 a side
EYE = (7.5, 4.25, 11.6, 1.75, 12.35)    # lens: least x, y, z, radius, lower edge of the lid; head axes
DARK = (.0, .0)                     # atlas point of plain dark leather, found in cut()


class Mesh:
    def __init__(s, V, N, U, F, M): s.V, s.N, s.U, s.F, s.M = V, N, U, F, M     # M is 0 body, 1 head, a triangle

    def take(s, keep):
        F = s.F[keep]; u, i = np.unique(F, return_inverse=True)
        return Mesh(s.V[u], s.N[u], s.U[u], i.reshape(-1, 3), s.M[keep])

    def __add__(s, o):
        return Mesh(np.r_[s.V, o.V], np.r_[s.N, o.N], np.r_[s.U, o.U], np.r_[s.F, o.F+len(s.V)], np.r_[s.M, o.M])

    def split(s, f):
        """Cut where the vertex field f crosses zero. Returns (f<0, f>0, segments on the cut)."""
        f = np.where(np.abs(f) < 1e-6, 1e-6, f); g = f[s.F]; up = (g > 0).sum(1)
        whole = [np.where(up == 0)[0], np.where(up == 3)[0]]
        out = [[s.F[w]] for w in whole]; mats = [[s.M[w]] for w in whole]
        base = len(s.V); newV, newN, newU, seg = [], [], [], []
        for side, n in ((1, 1), (0, 2)):                  # the odd corner is above (n=1) or below (n=2)
            t = np.where(up == n)[0]
            if not len(t): continue
            odd = np.argmax((g[t] > 0) if n == 1 else (g[t] < 0), 1)
            a, b, c = (s.F[t, (odd+k) % 3] for k in range(3))
            pts = []
            for q in (b, c):
                w = (f[a]/(f[a]-f[q]))[:, None]
                pts.append(np.arange(len(t))+base); base += len(t)
                newV.append(s.V[a]*(1-w)+s.V[q]*w); newN.append(s.N[a]*(1-w)+s.N[q]*w); newU.append(s.U[a]*(1-w)+s.U[q]*w)
            p, q = pts
            out[side].append(np.c_[a, p, q]); mats[side].append(s.M[t])
            out[1-side] += [np.c_[p, b, c], np.c_[p, c, q]]; mats[1-side] += [s.M[t], s.M[t]]
            seg.append(np.c_[p, q])
        V, N, U = (np.concatenate([x, *y]) for x, y in ((s.V, newV), (s.N, newN), (s.U, newU)))
        r = [Mesh(V, N, U, np.concatenate(o), np.concatenate(m)) for o, m in zip(out, mats)]
        S = V[np.concatenate(seg)] if seg else np.zeros((0, 2, 3))
        return *(x.take(np.ones(len(x.F), bool)) for x in r), S

    def move(s, R, t0, t1, scale=(1, 1, 1)):
        """x -> diag(scale) R (x - t0) + t1"""
        A = np.diag(scale)@R
        N = s.N@np.linalg.inv(A); N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]
        return Mesh((s.V-t0)@A.T+t1, N, s.U, s.F, s.M)


def plug(S, axis, depth, taper=(.97, .8), mat=0, skin=None):
    """Close a cut with a dark rounded stub, so a bent joint never shows the hollow."""
    axis = np.asarray(axis, float)/np.linalg.norm(axis)
    mid = S.reshape(-1, 3).mean(0); rings = [S]
    for k, t in enumerate(taper, 1): rings.append(mid+(S-mid)*t+axis*depth*k/len(taper))
    V, F = [], []
    for r0, r1 in zip(rings, rings[1:]):
        for tri in ((r0[:, 0], r0[:, 1], r1[:, 1]), (r0[:, 0], r1[:, 1], r1[:, 0])): V.append(np.stack(tri, 1))
    last = rings[-1]; V.append(np.stack((last[:, 0], last[:, 1], np.broadcast_to(mid+axis*depth*1.1, last[:, 0].shape)), 1))
    T = np.concatenate(V); n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0])
    out = T.mean(1)-mid; flip = (n*out).sum(1) < 0
    T[flip] = T[flip][:, ::-1]; n[flip] *= -1
    keep = np.linalg.norm(n, axis=1) > 1e-9; T, n = T[keep], n[keep]
    n = np.repeat(n/np.linalg.norm(n, axis=1)[:, None], 3, 0); V = T.reshape(-1, 3)
    return Mesh(V, n, np.tile(DARK if skin is None else skin, (len(V), 1)), np.arange(len(V)).reshape(-1, 3), np.full(len(T), mat))


def between(a, b):
    a, b = (np.asarray(v, float)/np.linalg.norm(v) for v in (a, b))
    v, c = np.cross(a, b), float(a@b); k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3)+k+k@k/(1+c)


def turn(deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])


def load(path, which):
    b = open(path, 'rb').read(); k = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+k]); o = 28+k
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        z = np.dtype(t).itemsize*w; st = v.get('byteStride', z)
        r = np.frombuffer(b, 'u1', st*(a['count']-1)+z, o+v.get('byteOffset', 0)+a.get('byteOffset', 0))
        return np.frombuffer(np.lib.stride_tricks.as_strided(r, (a['count'], z), (st, 1)).tobytes(), t).reshape(-1, w)
    p = j['meshes'][0]['primitives'][0]; q = p['attributes']
    ax = [0, 2, 1]                                        # glTF y up to game z up; this also mirrors, as Unreal needs
    m = Mesh(acc(q['POSITION'])[:, ax].astype(float), acc(q['NORMAL'])[:, ax].astype(float), acc(q['TEXCOORD_0']).astype(float),
             acc(p['indices']).reshape(-1, 3).astype(int)[:, ::-1], np.full(j['accessors'][p['indices']]['count']//3, which))
    from PIL import Image
    pics = []
    for im in j['images']:
        v = j['bufferViews'][im['bufferView']]; pics.append(Image.open(io.BytesIO(b[o+v.get('byteOffset', 0):][:v['byteLength']])).convert('RGB'))
    return m, pics                                        # normal, colour, occlusion-roughness-metal


def cut(out, body, head):
    global DARK
    from scipy.spatial import cKDTree
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    B, pb = load(body, 0); H, ph = load(head, 1)
    for n, pics in (('body', pb), ('head', ph)):
        for k, p in zip(('normal', 'colour', 'orm'), pics): p.save(out/f'{n}_{k}.png', compress_level=1)
    s = TALL/np.ptp(B.V[:, 2]); B.V *= s; B.V[:, 2] -= B.V[:, 2].min()
    col = np.asarray(pb[1]).astype(int); h = col.shape[0]
    tint = col[np.clip((B.U[:, 1]*h).astype(int), 0, h-1), np.clip((B.U[:, 0]*h).astype(int), 0, h-1)]
    shade = lambda U: col[np.clip((U[:, 1]*h).astype(int), 0, h-1), np.clip((U[:, 0]*h).astype(int), 0, h-1)].sum(1)
    # A plain patch of the leather between the shells, for the plugs.
    arm = (np.abs(B.V[:, 1]) > 17) & (B.V[:, 2] > 124) & (B.V[:, 2] < 130) & (tint.sum(1) < 150) & (tint.sum(1) > 70)
    DARK = tuple(B.U[np.where(arm)[0][np.argmin(np.abs(tint[arm].sum(1)-np.median(tint[arm].sum(1))))]])
    # The head mesh goes over the body's own head: a first guess from the crown and the ear drums, then closest points.
    H.V = H.V*30+np.array([3.1, 0, 163.3]); face = B.V[B.V[:, 2] > 158]; tree = cKDTree(face)
    pick = np.where(H.V[:, 2] > 159)[0][::40]
    for _ in range(25):
        d, i = tree.query(H.V[pick]); good = d < np.quantile(d, .8); P, Q = H.V[pick][good], face[i[good]]
        p0, q0 = P.mean(0), Q.mean(0); k = ((P-p0)*(Q-q0)).sum()/((P-p0)**2).sum(); H.V = (H.V-p0)*k+q0
    print('head over body: rest gap', np.median(tree.query(H.V[pick])[0]).round(3), 'cm')
    parts = {}
    R = np.eye(3)
    # Head and neck above the collar.
    rim = lambda V, up=0.: V[:, 2]-(155.2+up-.31*(V[:, 0]+8))
    _, top, S = H.split(rim(H.V, .1))
    centre = np.array([-.3, 0])
    in_neck = np.hypot((S.mean(1)[:, 0]+.3)/7.6, S.mean(1)[:, 1]/7.4) < 1
    parts['H'] = (top+plug(S[in_neck], (0, 0, -1), 5, (.94, .8))).move(R, (0, 0, 151.4), (0, 0, 0))
    B, _, _ = B.split(rim(B.V))
    neck = np.where(B.V[:, 2] > 147.5, np.hypot((B.V[:, 0]+.2)/6.7, B.V[:, 1]/6.3)-1, 1.)
    _, B, _ = B.split(neck)
    # Arms leave at the armhole. Below it the cut only passes through air.
    line = np.interp(B.V[:, 2], (60, 85, 110, 121, 124, 143, 150), (27, 26, 20.5, 17.7, 17.7, 18.7, 19.5))
    for side, key in ((1, 'R'), (-1, 'L')):
        m = np.array([1, side, 1.])
        P = lambda p: np.array(p)*m
        line = np.interp(B.V[:, 2], (60, 85, 110, 121, 124, 143, 150), (27, 26, 20.5, 17.7, 17.7, 18.7, 19.5))
        B, A, S = B.split(side*B.V[:, 1]-line)
        B = B+plug(S, (0, side, 0), 1.2)
        A = A+plug(S, (0, -side, 0), 3.5)
        a, e, w, n = P(SHOULDER), P(ELBOW), P(WRIST), P(KNUCKLE)
        u = (w-e)/np.linalg.norm(w-e)
        up, lo, S = A.split((A.V-(e+u*4.1))@u)
        up, lo = up+plug(S, u, 1.5, (.9, .7)), lo+plug(S, -u, 5.5, (.86, .7))
        fore, hand, S = lo.split((lo.V-(w+u*.6))@u)
        fore, hand = fore+plug(S, u, 1.2, (.9, .7)), hand+plug(S, -u, 2.4, (.8, .6))
        Q = between(e-a, (0, 0, -1)); parts[key+'B'] = up.move(Q, a, 0, (1, 1, 29.5/np.linalg.norm(e-a)))
        Q = between(w-e, (0, 0, -1)); parts[key+'F'] = fore.move(Q, e, 0, (1, 1, 26.5/np.linalg.norm(w-e)))
        Q = between(n-w, (0, 0, -1)); parts[key+'W'] = hand.move(Q, w, 0)
    # Legs. The thigh is a clean tube inside the coat up to z 69.
    legs = {}
    for side, key in ((1, 'R'), (-1, 'L')):
        V = B.V; t = np.clip((V[:, 2]-62)/13, 0, 1)
        tube = np.hypot((V[:, 0]-.8+.3*t)/(9.4+1.3*t), (side*V[:, 1]-10.6+.7*t)/(9.0+.9*t))-1
        f = np.maximum(V[:, 2]-69., np.where(V[:, 2] > 57.5, tube, np.where(side*V[:, 1] > 0, -1., 1.)))
        # Only the vertices under the hem or inside the tube go. The hem itself hangs below 60 outside the tube.
        hem = (V[:, 2] > 55) & (np.hypot((V[:, 0]-.8)/9.6, (side*V[:, 1]-10.6)/9.4) > 1)
        f = np.where(hem, np.maximum(f, .2), f)
        leg, B, S = B.split(f); legs[key] = leg, S
    for side, key in ((1, 'R'), (-1, 'L')):
        m = np.array([1, side, 1.]); k, a = np.array(KNEE)*m, np.array(ANKLE)*m
        leg, S = legs[key]
        low, thigh, S2 = leg.split(leg.V[:, 2]-50.7)
        S = S[S.mean(1)[:, 2] > 66]
        # Up to the hip the thigh is ours: a tapered tube in the same dark cloth.
        near = np.where((thigh.V[:, 2] > 58) & (thigh.V[:, 2] < 66) & (thigh.V[:, 0] > 5))[0]; tone = shade(thigh.U[near])
        cloth = thigh.U[near[np.argmin(np.abs(tone-np.median(tone)))]]
        thigh = thigh+plug(S, (0, 0, 1), 27, (.95, .86, .6), 0, cloth)+plug(S2, (0, 0, -1), 3.4, (.9, .72))
        thigh = thigh.move(R, k, (0, 0, -43.5))
        slim = np.clip((thigh.V[:, 2]+35)/9, 0, 1); slim = slim*slim*(3-2*slim)       # full only where it shows below the hem
        thigh.V[:, 0] = (thigh.V[:, 0]-2.6)*(1-.27*slim)+2.6-2.8*slim; thigh.V[:, 1] *= 1-.24*slim
        parts[key+'U'] = thigh
        foot, shin, S = low.split(low.V[:, 2]-11.7-2.3*np.exp(-((low.V[:, 0]+4.3)/2.7)**4))
        shin = shin+plug(S, (0, 0, -1), 3.2, (.9, .7))+plug(S2, (0, 0, 1), 3.2, (.9, .7))
        parts[key+'L'] = shin.move(between(a-k, (0, 0, -1)), k, 0, (1, 1, 42.8/np.linalg.norm(a-k)))
        # The shoe ends in a plain leather cuff. Only the ankle discs stand higher.
        disc = np.maximum(np.abs(foot.V[:, 0]+4.3)-2.9, 3.3-np.abs(side*foot.V[:, 1]-ANKLE[1]))
        foot, _, S = foot.split(np.minimum(foot.V[:, 2]-10.6, disc))
        S = S[S.mean(1)[:, 2] < 10.75]; foot = foot+plug(S, (0, 0, 1), 5.5, (.93, .84, .6))
        flat = foot.V[foot.V[:, 2] < 1.5]; w = np.linalg.eigh(np.cov(flat[:, :2].T))[1][:, 1]; w *= np.sign(w[0])
        splay = np.degrees(np.arctan2(w[1], w[0])); print(key, 'shoe splayed', splay.round(1))
        foot = foot.move(turn(-splay), a*[1, 1, 0], (0, 0, -7.71), (1, 1, .88))
        foot.V[:, 0] -= foot.V[:, 0].min()+9.4
        foot.V[:, 1] -= np.median(foot.V[foot.V[:, 2] < -6][:, 1])
        heel, toe, S = foot.split(foot.V[:, 0]-9.6)
        parts[key+'A'] = heel+plug(S, (1, 0, 0), 1.2, (.9, .7))
        parts[key+'Toe'] = (toe+plug(S, (-1, 0, 0), 1.2, (.9, .7))).move(R, (12, 0, -7.7), 0)
    # The coat: chest and skirt stay one skin. The game swings the skirt with the thighs.
    B.V[:, 1] *= TRUNK_Y
    parts['T'] = B.move(R, (0, 0, 93.1), 0)
    np.savez(out/'parts.npz', dark=DARK, **{f'{k}_{q}': getattr(m, q) for k, m in parts.items() for q in 'VNUFM'})
    for k, m in parts.items(): print(f'{k:5}{len(m.F):8} ', m.V.min(0).round(1), m.V.max(0).round(1))


KEY_UP = 40.2                       # arbor above the pelvis: the middle of the leather opening. Citizens.cpp uses it too.


def works():
    """The service plate (on the trunk) and the key (its own part, turning on X), as triangle soups with a material each."""
    from math import cos, sin, pi
    def lathe(prof, y0=0., n=40, closed=False):
        a = np.arange(n)*2*pi/n; P = np.array([[(x, y0+r*cos(t), r*sin(t)) for t in a] for x, r in prof]); out = []
        rows = list(zip(P, np.roll(P, -1, 0))) if closed else list(zip(P, P[1:]))
        for p, q in rows:
            p1, q1 = np.roll(p, -1, 0), np.roll(q, -1, 0); out += [np.stack((p, q, q1), 1), np.stack((p, q1, p1), 1)]
        return np.concatenate(out)
    def prism(line, x0, x1):
        line = np.array(line); m = line.mean(0); out = []
        for a, b in zip(line, np.roll(line, -1, 0)):
            A0, B0, A1, B1 = ((x, *p) for x in (x0, x1) for p in (a, b))
            out += [(A0, B0, B1), (A0, B1, A1), ((x0, *m), B0, A0), ((x1, *m), A1, B1)]
        return np.array(out)
    B = -14.                                               # face of the leather
    plate = [('brass', lathe([(B+1.2, 8.9), (B-.5, 8.9), (B-.95, 8.6), (B-.95, 7.9), (B-.6, 7.6), (B-.6, 3.1), (B-1.5, 2.8), (B-1.9, 2.3), (B-1.9, 0)], n=56))]
    for k in range(4):
        y, z = 6.3*cos(pi/4+k*pi/2), 6.3*sin(pi/4+k*pi/2)
        head = lathe([(B-.5, .75), (B-.95, .72), (B-1.05, .5), (B-1.05, 0)], n=14); head += (0, y, z); plate.append(('steel', head))
    R = B-10.6                                             # plane of the bow
    key = [('brass', lathe([(B-1.4, 1.55), (B-3.2, 1.55), (B-3.35, 1.2), (B-3.9, 1.2), (B-4.05, 1.65), (R-1.5, 1.65), (R-1.75, 1.4), (R-1.75, 0)], n=24)),
           ('steel', prism([(-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8)], R-3.3, R-1.6))]
    t, b, ro, ri = .62, .22, 5.05, 2.85
    loop = [(-t, ri+b), (-t, ro-b), (-t+b, ro), (t-b, ro), (t, ro-b), (t, ri+b), (t-b, ri), (-t+b, ri)][::-1]
    for s, m in ((-1, 'red'), (1, 'brass')):               # y < 0 is the figure's left
        key.append((m, lathe([(R+x, r) for x, r in loop], s*9.2, 44, True)))
        w = [(1., 1.25), (3., 1.0), (4.3, 1.3), (5.3, 2.5)]
        line = [(s*y, z) for y, z in w]+[(s*y, -z) for y, z in w[::-1]]
        key.append((m, prism(line[::-s], R-.5, R+.5)))
    for g in (plate, key):
        for k, (m, T) in enumerate(g):                     # packets wind so the cross product points inward
            Q = T-T.mean((0, 1)); assert np.sum(Q[:, 0]*np.cross(Q[:, 1], Q[:, 2])) > 0, f'{m} piece {k} is inside out'
            c = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); g[k] = (m, T, c)
    return plate, key


# Triangles kept a part: 45,000 in all, about what a street person has.
BUDGET = dict(H=11000, T=13000, B=2700, F=1300, W=2300, U=900, L=2000, A=1300, Toe=350)
TEXEL = dict(H=2.1, W=1.25, U=.45, A=.8, Toe=.8)          # share of the atlas against the coat's


def felt(out, kind):
    """The mesh service paints the wool coat like waxed leather. Dry it: rougher, and a little of the blue back."""
    from PIL import Image
    a = np.asarray(Image.open(out/'Dryhand_colour.png').convert('RGB')).astype(np.float32)
    if kind == 'colour':
        wool = np.clip((a[..., 2]-a[..., 0]-2)/14, 0, 1)*np.clip((150-a.max(-1))/30, 0, 1)
        g = a.mean(-1, keepdims=True); b = g+(a-g)*(1+.35*wool[..., None])
        Image.fromarray(np.uint8(np.clip(b, 0, 255))).save(out/'Dryhand_colour.png'); np.save(out/'wool.npy', np.float16(wool))
    if kind == 'orm':
        q = np.asarray(Image.open(out/'Dryhand_orm.png').convert('RGB')).copy(); wool = np.load(out/'wool.npy').astype(np.float32)
        cloth = np.clip(wool*1.5, 0, 1); q[..., 1] = np.uint8(q[..., 1]*(1-cloth)+np.maximum(q[..., 1], 218)*cloth); q[..., 2] = np.uint8(q[..., 2]*(1-cloth))
        Image.fromarray(q).save(out/'Dryhand_orm.png')


def bake(out, size=4096):
    """Slim every part, lay all of them in one atlas and bake colour, normal and surface from the full meshes."""
    import bpy
    out = Path(out); d = np.load(out/'parts.npz'); names = [k[:-2] for k in d.files if k.endswith('_V')]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False
    mats = []
    for n in ('body', 'head'):
        m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
        end = t.nodes.new('ShaderNodeOutputMaterial'); glow = t.nodes.new('ShaderNodeEmission'); skin = t.nodes.new('ShaderNodeBsdfDiffuse')
        pic = {}
        for k in ('colour', 'orm', 'normal'):
            q = pic[k] = t.nodes.new('ShaderNodeTexImage'); q.name = k; q.image = bpy.data.images.load(str((out/f'{n}_{k}.png').resolve()))
            if k != 'colour': q.image.colorspace_settings.name = 'Non-Color'
        nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(pic['normal'].outputs[0], nm.inputs['Color']); t.links.new(nm.outputs[0], skin.inputs['Normal'])
        lens = t.nodes.new('ShaderNodeAttribute'); lens.attribute_name = 'lens'
        apart, join = t.nodes.new('ShaderNodeSeparateColor'), t.nodes.new('ShaderNodeCombineColor')
        t.links.new(pic['orm'].outputs[0], apart.inputs[0]); t.links.new(lens.outputs['Fac'], join.inputs[0])
        for q in (1, 2): t.links.new(apart.outputs[q], join.inputs[q])
        mats.append((m, t, end, glow, skin, {**pic, 'orm': join}))
    # Blender is right-handed: y flips, and with it the winding. Parts stand apart so no ray meets a neighbour.
    flip = np.array([1, -1, 1.]); lows, highs = [], []
    def build(name, V, N, U, F, M, at):
        me = bpy.data.meshes.new(name); me.from_pydata((V*flip+at).tolist(), [], F[:, ::-1].tolist())
        uv = me.uv_layers.new(name='src'); q = U[F[:, ::-1].ravel()].copy(); q[:, 1] = 1-q[:, 1]; uv.data.foreach_set('uv', q.astype('f').ravel())
        for m in mats: me.materials.append(m[0])
        me.polygons.foreach_set('material_index', M.astype('i')); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        lens = np.zeros(len(V), 'f')
        if name.startswith('H'):                           # the lit glass under each lid
            lens[(np.hypot(np.abs(V[:, 1])-EYE[1], V[:, 2]-EYE[2]) < EYE[3]) & (V[:, 2] < EYE[4]) & (V[:, 0] > EYE[0])] = 1
        me.attributes.new('lens', 'FLOAT', 'POINT').data.foreach_set('value', lens)
        me.normals_split_custom_set((N*flip)[F[:, ::-1].ravel()].tolist())
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
    # Brass, red enamel and steel for the plate and key are painted here and baked with the rest.
    tint = dict(brass=((.37, .245, .10), (.47, .32, .14), .36, 1.), red=((.10, .008, .010), (.22, .018, .02), .34, 0.), steel=((.09, .085, .08), (.2, .19, .18), .42, 1.))
    slot = {}
    for n, (dark, light, rough, metal) in tint.items():
        m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); new = t.nodes.new
        end, glow, skin = new('ShaderNodeOutputMaterial'), new('ShaderNodeEmission'), new('ShaderNodeBsdfDiffuse')
        geo, no, ramp = new('ShaderNodeNewGeometry'), new('ShaderNodeTexNoise'), new('ShaderNodeValToRGB')
        no.inputs['Scale'].default_value = 1.7; no.inputs['Detail'].default_value = 9; no.inputs['Roughness'].default_value = .68
        t.links.new(geo.outputs['Position'], no.inputs['Vector']); t.links.new(no.outputs['Fac'], ramp.inputs[0])
        ramp.color_ramp.elements[0].position = .36; ramp.color_ramp.elements[1].position = .62
        ramp.color_ramp.elements[0].color = (*dark, 1); ramp.color_ramp.elements[1].color = (*light, 1)
        surf, mr = new('ShaderNodeCombineColor'), new('ShaderNodeMapRange')
        for q, v in enumerate((.3, .7, rough+.2, rough-.06), 1): mr.inputs[q].default_value = v
        t.links.new(no.outputs['Fac'], mr.inputs[0]); t.links.new(mr.outputs[0], surf.inputs[1]); surf.inputs[0].default_value = 0; surf.inputs[2].default_value = metal
        bump = new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .12; bump.inputs['Distance'].default_value = .1
        t.links.new(no.outputs['Fac'], bump.inputs['Height']); t.links.new(bump.outputs[0], skin.inputs['Normal'])
        slot[n] = len(mats); mats.append((m, t, end, glow, skin, dict(colour=ramp, orm=surf)))
    plate, key = works(); names += ['Plate', 'Key']; soup = {}
    for k, g in (('Plate', plate), ('Key', key)):
        T = np.concatenate([q[1] for q in g]); c = np.concatenate([q[2] for q in g]); n = -c/np.maximum(1e-9, np.linalg.norm(c, axis=1))[:, None]
        M = np.concatenate([np.full(len(q[1]), slot[q[0]]) for q in g]); V = T.reshape(-1, 3)
        soup[k] = V, np.repeat(n, 3, 0), np.zeros((len(V), 2)), np.arange(len(V)).reshape(-1, 3), M
    place = {}
    for i, k in enumerate(names):
        at = np.array([(i % 4)*70., (i//4)*70., 0]); place[k] = at
        highs.append(build(k+'_high', *(soup[k] if k in soup else (d[f'{k}_{q}'] for q in 'VNUFM')), at))
        o = highs[-1].copy(); o.data = o.data.copy(); o.name = k; sc.collection.objects.link(o); lows.append(o)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        o.data.uv_layers.remove(o.data.uv_layers[0]); o.data.materials.clear()
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.customdata_custom_splitnormals_clear(); bpy.ops.mesh.remove_doubles(threshold=.002)
        bpy.ops.object.mode_set(mode='OBJECT')
        want = 10**6 if k in soup else BUDGET[k if k in BUDGET else k[1:]]
        for _ in range(0 if k in soup else 2):
            q = o.modifiers.new('slim', 'DECIMATE'); q.ratio = min(1., want/max(1, len(o.data.polygons))); bpy.ops.object.modifier_apply(modifier='slim')
        if k in soup:
            bpy.ops.object.shade_smooth_by_angle(angle=.6)
            bpy.ops.object.select_all(action='DESELECT'); h = highs[-1]; h.select_set(True); bpy.context.view_layer.objects.active = h
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.customdata_custom_splitnormals_clear()
            bpy.ops.mesh.remove_doubles(threshold=.002); bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.shade_smooth_by_angle(angle=.6)
        else: bpy.ops.object.shade_smooth()
        o['part'] = i; a = o.data.attributes.new('part', 'INT', 'FACE'); a.data.foreach_set('value', np.full(len(o.data.polygons), i, 'i'))
        print(k, len(o.data.polygons), flush=True)
    # One unwrap for all, then the face gets more of the sheet and the hidden thighs less.
    bpy.ops.object.select_all(action='DESELECT')
    for o in lows: o.select_set(True)
    bpy.context.view_layer.objects.active = lows[0]; bpy.ops.object.join(); low = bpy.context.object; low.name = 'Dryhand'
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    me = low.data; n = len(me.loops); uv = np.empty(n*2, 'f'); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    part = np.empty(len(me.polygons), 'i'); me.attributes['part'].data.foreach_get('value', part)
    weight = np.array([TEXEL.get(k, TEXEL.get(k[1:], 1.)) for k in names])[np.repeat(part, 3)]
    me.uv_layers[0].data.foreach_set('uv', (uv*weight[:, None]).ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.0012); bpy.ops.object.mode_set(mode='OBJECT')
    pot = bpy.data.materials.new('Dryhand'); pot.use_nodes = True; me.materials.clear(); me.materials.append(pot)
    hold = pot.node_tree.nodes.new('ShaderNodeTexImage'); pot.node_tree.nodes.active = hold
    bpy.ops.object.select_all(action='DESELECT')
    for o in highs: o.select_set(True)
    bpy.context.view_layer.objects.active = highs[0]; bpy.ops.object.join(); high = bpy.context.object
    high.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
    for kind in ('colour', 'orm', 'normal'):
        im = bpy.data.images.new('Dryhand_'+kind, size, size, alpha=False)
        if kind != 'colour': im.colorspace_settings.name = 'Non-Color'
        hold.image = im
        for m, t, end, glow, skin, pic in mats:
            if kind == 'normal': t.links.new(skin.outputs[0], end.inputs[0])
            else: t.links.new(pic[kind].outputs[0], glow.inputs[0]); t.links.new(glow.outputs[0], end.inputs[0])
        bpy.ops.object.bake(type='NORMAL' if kind == 'normal' else 'EMIT', use_selected_to_active=True, cage_extrusion=.9, max_ray_distance=2.2,
                            margin=8, use_clear=True, normal_space='TANGENT')
        im.filepath_raw = str(out/f'Dryhand_{kind}.png'); im.file_format = 'PNG'; im.save(); felt(out, kind); print('baked', kind, flush=True)
    # Back to game axes, one table a part.
    me.calc_tangents(uvmap=me.uv_layers[0].name)
    co = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    vi = np.empty(n, 'i'); me.loops.foreach_get('vertex_index', vi)
    nr, tg, sg = np.empty(n*3, 'f'), np.empty(n*3, 'f'), np.empty(n, 'f')
    me.loops.foreach_get('normal', nr); me.loops.foreach_get('tangent', tg); me.loops.foreach_get('bitangent_sign', sg)
    uv = np.empty(n*2, 'f'); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    part = np.empty(len(me.polygons), 'i'); me.attributes['part'].data.foreach_get('value', part)
    print('bitangent signs', np.unique(sg, return_counts=True)); save = {}
    for i, k in enumerate(names):
        f = np.where(part == i)[0]; l = (f[:, None]*3+[0, 1, 2]).ravel()        # the packets' winding
        save[k] = np.c_[(co[vi[l]]-place[k])*flip, nr.reshape(-1, 3)[l]*flip, tg.reshape(-1, 3)[l]*flip, uv[l, 0], 1-uv[l, 1]].astype('f')
    save['T'] = np.r_[save['T'], save.pop('Plate')+np.r_[0, 0, KEY_UP, np.zeros(8)].astype('f')]
    np.savez(out/'low.npz', **save); print('triangles', sum(len(v)//3 for v in save.values()))



HEM = 5.                                                   # below this height the coat swings: Swing() in Citizens.cpp


def pack(out, people, packet, art=''):
    """One Dryhand for the game (parts Dry<Part>, style 9) and what each of the 22 residents carries (Win<i>Job).
    The game welds the body once and dresses 22 walkers in it. A vertex's alpha says how much of the coat's dye it takes."""
    import re, struct, zlib
    from PIL import Image
    out = Path(out); low = np.load(out/'low.npz'); low = {k: low[k] for k in low.files}; parts = []
    wool = np.load(out/'wool.npy').astype(np.float32); size = len(wool)
    T = low.pop('T').reshape(-1, 3, 11); hang = (T[:, :, 2] < HEM).any(1)
    low['T'], low['Skirt'] = T[~hang].reshape(-1, 11), T[hang].reshape(-1, 11)
    for k, v in low.items():
        dye = np.zeros(len(v))
        if k in ('T', 'Skirt'):
            soft = np.asarray(Image.fromarray(wool).resize((size//16,)*2, Image.BOX)); q = np.clip((v[:, 9:11]*len(soft)).astype(int), 0, len(soft)-1); dye = soft[q[:, 1], q[:, 0]]
            dye[np.hypot(v[:, 1], v[:, 2]-KEY_UP) < 10.2*(v[:, 0] < -12)] = 0      # never the service plate
        parts.append((f'Dry{k}', 9, (0, 0, 0), np.c_[v, np.tile([.6, 0, 0, 1, 1, 1], (len(v), 1)), dye].astype('<f4')))
    with open(people, 'rb') as f:
        n = struct.unpack('<4si', f.read(8))[1]
        for _ in range(n):
            name, style, x, y, z, raw, size_ = struct.unpack('<16si3fii', f.read(40)); body = f.read(size_); m = re.fullmatch(r'(?:Pil|Win)(\d+)Job', name.rstrip(b'\0').decode())
            if m: parts.append((f'Win{m[1]}Job', style, (x, y, z), np.frombuffer(zlib.decompress(body), '<f4').reshape(-1, 18)))
    assert {k for k, *_ in parts if k.startswith('Win')} == {f'Win{i}Job' for i in range(22)}
    Path(packet).parent.mkdir(parents=True, exist_ok=True)
    with open(packet, 'wb') as f:
        f.write(struct.pack('<4si', b'VEY1', len(parts)))
        for k, style, at, v in parts:
            raw = v.tobytes(); z = zlib.compress(raw, 9); f.write(struct.pack('<16si3fii', k.encode(), style, *at, len(raw), len(z))+z)
    if art:                                                # Unreal reads green downwards, Blender upwards
        Path(art).mkdir(parents=True, exist_ok=True)
        for k, to in (('colour', 'B'), ('normal', 'N'), ('orm', 'ORM')):
            im = Image.open(out/f'Dryhand_{k}.png').convert('RGB')
            if to == 'N': q = np.asarray(im).copy(); q[..., 1] = 255-q[..., 1]; im = Image.fromarray(q)
            im.save(Path(art)/f'T_Dryhand_{to}.jpg', quality=94, subsampling=0)
    print('packed', len(parts), 'parts,', sum(len(v) for *_, v in parts)//3, 'triangles')


if __name__ == '__main__':
    if sys.argv[1] == 'cut': cut(*sys.argv[2:5])
    if sys.argv[1] == 'bake': bake(sys.argv[2], int(sys.argv[4]) if len(sys.argv) > 4 else 4096)
    if sys.argv[1] == 'pack': pack(*sys.argv[2:6])
