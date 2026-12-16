"""Bake the three Ash Stairs facade assemblies into one static UE triangle stream.

blender -b Art/AshStairs.blend --python-exit-code 1 -P Tools/ash_exchange.py
python -B Tools/ash_exchange.py   # verify the artifact outside Blender

Two little-endian signed int32s (magic, vertex count), then vertex_count x
11 little-endian float32 values: UE cm XYZ, unit normal XYZ, linear RGB,
metallic, roughness. +X enters Mira's shop, +Y is the clockmaker, +Z up.
No animation, UVs, normal textures, collision, lighting or hidden scenery.
"""
from collections import Counter
from pathlib import Path
import struct
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Art' / 'AshRow.study'
MAGIC = 8723101
LIMIT = 50_000_000
AXES = np.array([[0., 100., 0., 0.], [100., 0., 0., 0.],
                 [0., 0., 100., 0.], [0., 0., 0., 1.]])
SHOPS = ('ASH 01', 'ASH 02', 'ASH 03')


def facing(vertices):
    t = vertices.reshape(-1, 3, 11)
    ab, ac = t[:, 1, :3] - t[:, 0, :3], t[:, 2, :3] - t[:, 0, :3]
    return (np.cross(ab, ac) * t[:, :, 3:6].sum(1)).sum(1)


def bounds(a):
    return np.stack([a[:, :3].min(0), a[:, :3].max(0)]).astype(float)


def validate(path):
    size = path.stat().st_size
    with path.open('rb') as f:
        magic, n = struct.unpack('<ii', f.read(8))
        assert magic == MAGIC and n > 0 and n % 3 == 0
        assert 8 + n * 44 == size < LIMIT
        v = np.fromfile(f, '<f4', n * 11).reshape(n, 11)
        assert f.read(1) == b''
    assert np.isfinite(v).all()
    assert (facing(v) < 0).all()
    assert np.allclose(np.linalg.norm(v[:, 3:6], axis=1), 1., atol=2.e-5)
    assert (v[:, 6:] >= 0).all() and (v[:, 6:] <= 1).all()
    assert np.ptp(v[:, 9]) > .6 and np.ptp(v[:, 10]) > .5
    lo, hi = bounds(v)
    print('UE cm bounds', lo.round(4).tolist(), hi.round(4).tolist())
    assert -330 < lo[0] < -200 and 120 < hi[0] < 250
    assert -1630 < lo[1] < -1610 and 1610 < hi[1] < 1630
    assert -4 < lo[2] < 1 and 1400 < hi[2] < 1500
    # At each storefront, the primary letters face outward toward -X.
    for along, depth in ((-1080, -56), (0, -139), (1080, -85)):
        ok = (np.abs(v[:, 0] - depth) < 4) & (v[:, 3] < -.9)
        ok &= (np.abs(v[:, 1] - along) < 272) & (np.abs(v[:, 2] - 322) < 33)
        assert np.sum(ok) > 100, (along, np.sum(ok))
    print('PASS AshRow.study', size, 'bytes,', n, 'vertices,', n // 3,
          'triangles. Finite linear PBR values, unit normals, UE clockwise.')


def paint(m):
    # Preview metal and roughness live in the Principled node and its linked
    # map range, not in the default viewport slider values.
    shader = m.node_tree.nodes['Principled BSDF']
    metal = shader.inputs['Metallic'].default_value
    remap = shader.inputs['Roughness'].links[0].from_node
    rough = .5 * (remap.inputs[3].default_value + remap.inputs[4].default_value + .03)
    return (*m.diffuse_color[:3], metal, rough)


def read(mesh, is_infill):
    mesh.calc_loop_triangles()
    n = len(mesh.loop_triangles)
    assert n > 0
    pos = np.empty(len(mesh.vertices) * 3, 'f')
    mesh.vertices.foreach_get('co', pos)
    normal = np.empty(len(mesh.loops) * 3, 'f')
    mesh.corner_normals.foreach_get('vector', normal)
    index = np.empty(n * 3, 'i')
    loop = np.empty(n * 3, 'i')
    material = np.empty(n, 'i')
    mesh.loop_triangles.foreach_get('vertices', index)
    mesh.loop_triangles.foreach_get('loops', loop)
    mesh.loop_triangles.foreach_get('material_index', material)
    if is_infill:
        # ash_stairs.py creates four infill blocks before the remote skyline.
        selected = (index.reshape(-1, 3) < 32).all(1)
        assert selected.sum() == 48
        index, loop = (a.reshape(-1, 3)[selected].ravel() for a in (index, loop))
        material = material[selected]
    palette = np.array([paint(m) for m in mesh.materials], '<f4')
    return (pos.reshape(-1, 3)[index], normal.reshape(-1, 3)[loop],
            palette[material.repeat(3)])


def convert():
    import bpy
    scene = bpy.context.scene
    assert Path(bpy.data.filepath).resolve() == ROOT / 'Art' / 'AshStairs.blend'
    assert abs(scene.unit_settings.scale_length - 1.) < 1.e-6
    # Keep the signed lettering and original extrusion. Avoid multiplying
    # geometry with offline renderer bevels or redundant glyph subdivisions.
    for font in bpy.data.curves:
        if hasattr(font, 'body'):
            font.bevel_depth = 0.
            font.resolution_u = 4
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    cache, batches = {}, []
    labels = Counter()
    breakdown = Counter()

    def visit(o, transform, group, infill=False):
        tm = transform @ np.asarray(o.matrix_world, dtype=np.float64)
        if o.instance_collection:
            branch = o.instance_collection
            assert branch.instance_offset.length < 1.e-6
            for child in branch.objects:
                visit(child, tm, group, infill)
            return
        if o.type not in ('MESH', 'FONT'):
            return
        if o.type == 'FONT':
            labels[o.data.body] += 1
        if o.name not in cache:
            if o.type == 'MESH':
                cache[o.name] = read(o.data, infill)
            else:
                evaluated = o.evaluated_get(dg)
                try:
                    cache[o.name] = read(evaluated.to_mesh(), False)
                finally:
                    evaluated.to_mesh_clear()
        pos, nrm, tint = cache[o.name]
        verts = np.empty((len(pos), 11), '<f4')
        verts[:, :3] = pos @ tm[:3, :3].T + tm[:3, 3]
        normal = nrm @ np.linalg.inv(tm[:3, :3])
        length = np.linalg.norm(normal, axis=1)
        verts[:, 3:6] = normal / np.maximum(length[:, None], 1.e-18)
        verts[:, 6:] = tint
        orient = facing(verts)
        keep = (np.abs(orient) > 1.e-10) & (length.reshape(-1, 3).min(1) > 1.e-8)
        triangles = verts.reshape(-1, 3, 11)
        flip = orient > 0
        triangles[flip] = triangles[flip][:, [0, 2, 1]]
        block = triangles[keep].reshape(-1, 11)
        assert len(block)
        batches.append(block)
        breakdown[group] += len(block) // 3
        if o.type == 'FONT':
            breakdown['all type'] += len(block) // 3

    for name in (*SHOPS, 'FC_01 • Infill'):
        roots = [o for o in scene.objects if o.instance_collection and
                 o.instance_collection.name.startswith(name)]
        assert len(roots) == 1, name
        start = len(batches)
        visit(roots[0], AXES, name, name not in SHOPS)
        part = np.concatenate(batches[start:])
        print(name, len(part) // 3, 'triangles. Bounds cm', bounds(part).round(3).tolist())
    print('Breakdown', dict(breakdown))
    print('Text', sum(labels.values()), 'occurrences', dict(labels))
    assert {'MIRA LOCKLEY', 'THE  SALT  HALL', 'E. Linn & Sons', 'No. 829',
            'ASH STAIRS', 'RETURN EMPTY', 'DISTILLED', 'MEASURES'} <= labels.keys()
    count = sum(map(len, batches))
    assert count * 44 + 8 < LIMIT
    # Validate the complete stream before replacing a previous good study.
    tmp = ROOT / 'Saved' / 'Logs' / 'AshExport.tmp'
    tmp.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tmp.open('wb') as f:
            f.write(struct.pack('<ii', MAGIC, count))
            for batch in batches:
                batch.tofile(f)
        validate(tmp)
        tmp.replace(OUT)
    finally:
        if tmp.exists():
            tmp.unlink()


if __name__ == '__main__':
    try:
        import bpy
    except ImportError:
        validate(OUT)
    else:
        convert()
