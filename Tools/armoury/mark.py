"""Enamel one of the Capstan's five barrels, so that the eye can follow them round.

Five barrels that look alike turn exactly one place a shot, so the turning cannot be seen. Works on the baked maps, not the
model: each barrel has its own patch of the atlas. Run it once, on the maps as bake.py leaves them:
python Tools/armoury/mark.py Capstan_Baked.blend maps_in maps_out
"""
import os, shutil, sys
import numpy as np

SIZE, RHO, SPAN = 4096, 17.4, (21.2, 61.6)                     # atlas; barrel circle and the bare tube between cuff and muzzle band, mm
ENAMEL, ROUGH = (.300, .012, .010), .24                       # linear colour of the oxblood enamel, and its roughness


def barrel(blend):
    """Per texel: how far down the marked barrel it lies (nan elsewhere), its angle, and whether any other part uses it."""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); o = bpy.data.objects['SM_Capstan']; me = o.data; me.calc_loop_triangles(); g = o.vertex_groups['barrels'].index
    v = np.array([o.matrix_world @ q.co for q in me.vertices]) * 1000; spins = np.array([any(x.group == g and x.weight > .5 for x in q.groups) for q in me.vertices])
    uv = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * SIZE; uv[:, 1] = SIZE - uv[:, 1]; uv -= .5
    down, taken = np.full((SIZE, SIZE), np.nan), np.zeros((SIZE, SIZE), bool); round_ = np.zeros((SIZE, SIZE)); n = 0
    for t in me.loop_triangles:
        i = list(t.vertices); p = v[i]; ours = spins[i].all() and p[:, 0].min() > -1 and np.hypot(p[:, 1], p[:, 2] + RHO).max() < 8.6 and p[:, 0].max() < 63
        q = uv[list(t.loops)]; a, b = np.floor(q.min(0)).astype(int).clip(0, SIZE - 1), np.ceil(q.max(0)).astype(int).clip(0, SIZE - 1); X, Y = np.meshgrid(np.arange(a[0], b[0] + 1), np.arange(a[1], b[1] + 1))
        d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
        if abs(d) < 1e-9: continue
        k0 = ((q[1, 1] - q[2, 1]) * (X - q[2, 0]) + (q[2, 0] - q[1, 0]) * (Y - q[2, 1])) / d; k1 = ((q[2, 1] - q[0, 1]) * (X - q[2, 0]) + (q[0, 0] - q[2, 0]) * (Y - q[2, 1])) / d; k2 = 1 - k0 - k1; e = .02 if not ours else .15; m = (k0 > -e) & (k1 > -e) & (k2 > -e)
        if ours: n += 1; at = k0[..., None] * p[0] + k1[..., None] * p[1] + k2[..., None] * p[2]; down[Y[m], X[m]] = at[m][:, 0]; round_[Y[m], X[m]] = np.arctan2(at[m][:, 1], at[m][:, 2] + RHO)
        else: taken[Y[m], X[m]] = True
    assert n, 'no barrel found'; return down, round_, taken


def chips(down, round_, seed=5):
    """Worn enamel: ragged ends and a few chips. Smooth noise on the tube, wrapped round it."""
    rng = np.random.default_rng(seed); out = np.zeros_like(down)
    for f, w in ((1, .5), (2, .3), (4, .2)):
        for _ in range(14): a, k, ph = rng.uniform(-1.6, 1.6) * f, rng.integers(-5, 6) * f, rng.uniform(0, 6.28); out += w * np.sin(a * down + k * round_ + ph) / 14 ** .5
    return out


def main(blend, src, dst):
    import cv2
    down, round_, taken = barrel(blend); os.makedirs(dst, exist_ok=True)
    for _ in range(12):                                        # bleed over the island's edge for the smaller mip levels, never onto another part
        hole = np.isnan(down) & ~taken
        for s in ((0, 1), (0, -1), (1, 0), (-1, 0)): near = np.roll(down, s, (0, 1)); m = hole & np.isnan(down) & ~np.isnan(near); down[m] = near[m]; round_[m] = np.roll(round_, s, (0, 1))[m]
    on = ~np.isnan(down); x = np.where(on, down, 0); n = chips(x, round_); end = np.minimum(x - SPAN[0], SPAN[1] - x) - .35 * np.clip(n, -1, 1); k = on * np.clip(end / .25, 0, 1) * (1 - np.clip((n - 1.75) / .12, 0, 1)); k = k[..., None]
    assert not (k[..., 0] > 0)[taken].mean() > .002, 'another part shares these texels'
    d = cv2.imread(os.path.join(src, 'T_Capstan_D.png'), cv2.IMREAD_UNCHANGED); orm = cv2.imread(os.path.join(src, 'T_Capstan_ORM.png'), cv2.IMREAD_UNCHANGED); assert d.dtype == orm.dtype == np.uint8 and d.shape[2] == 3 == orm.shape[2]
    srgb = np.array([12.92 * c if c < .0031308 else 1.055 * c ** (1 / 2.4) - .055 for c in ENAMEL[::-1]]) * 255; d2 = np.round(d * (1 - k) + srgb * k); o = orm.astype(float)   # both BGR: M R O
    o2 = np.round(o * (1 - k) + np.dstack([np.zeros((SIZE, SIZE)), np.clip(ROUGH * 255 + .25 * (o[..., 1] - np.median(o[..., 1][on])), 20, 255), o[..., 2]]) * k)
    cv2.imwrite(os.path.join(dst, 'T_Capstan_D.png'), d2.astype(np.uint8)); cv2.imwrite(os.path.join(dst, 'T_Capstan_ORM.png'), o2.astype(np.uint8))
    print('marked texels', int((k > .5).sum()), 'on other parts', int((k[..., 0] > 0)[taken].sum()))


if __name__ == '__main__': main(*sys.argv[1:4])
