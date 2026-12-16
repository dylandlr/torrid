"""Torrid rigid motion exchange for the local Crick prototype.

Blender 5.3 -b Art/Crick.blend --python-exit-code 1 -P Tools/crick_exchange.py
python -B Tools/crick_exchange.py    # verify the saved binary without Blender

UE centimetres, +X forward, +Y towards dial/spoon, +Z up. The trolley root sits
on the wheel plane. The stationary receiver also exports, stage scenery does not.
"""
import math
from pathlib import Path
import struct
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Art' / 'Crick.study'
MAGIC = 1718448704
FRAMES = 144
XYZ = ('AM_Tool_R','Elbow','AM_End','Ratchet needle','Bypass tab','Visor','Lens / aperture')

def facing(vertices):
    tri = vertices.reshape(-1, 3, 11)
    edges = tri[:, 1:, :3] - tri[:, :1, :3]
    face = np.cross(edges[:, 0], edges[:, 1])
    return (face * tri[:, :, 3:6].sum(axis=1)).sum(axis=1)

def validate(path):
    with path.open('rb') as f:
        code, count = struct.unpack('<ii', f.read(8))
        assert code == MAGIC and 1 < count <= 60
        total = 0
        for group in range(count):
            n, = struct.unpack('<i', f.read(4))
            assert n > 0 and n % 3 == 0
            motion = np.fromfile(f, '<f4', FRAMES * 10).reshape(FRAMES, 10)
            soup = np.fromfile(f, '<f4', n * 11).reshape(n, 11)
            assert np.isfinite(motion).all() and np.isfinite(soup).all()
            assert np.allclose(np.linalg.norm(motion[:, 3:7], axis=1), 1., atol=2e-5)
            assert np.allclose(motion[:, 7:], 1.)
            assert np.allclose(np.linalg.norm(soup[:, 3:6], axis=1), 1., atol=2e-5)
            assert np.all((soup[:, 6:] >= 0) & (soup[:, 6:] <= 1))
            assert np.all(facing(soup) < 0)
            assert (motion[1:, 3:7] * motion[:-1, 3:7]).sum(axis=1).min() >= 0
            if group == 0:
                assert np.allclose(motion, [0,0,0,0,0,0,1,1,1,1])
                bounds = np.stack([soup[:, :3].min(0), soup[:, :3].max(0)])
                print('Fixed group bounds cm', bounds.round(3).tolist())
                assert -.05 < bounds[0, 2] < .05 and 55 < bounds[1, 2] < 58
                assert -38 < bounds[0, 0] < -19 and 52 < bounds[1, 0] < 55
                assert -22 < bounds[0, 1] < -16 and 20 < bounds[1, 1] < 24
            else:
                assert np.ptp(motion[:, :7], axis=0).max() > 1e-5
            total += n
        size = f.tell()
        assert f.read(1) == b'' and size < 45_000_000
    print('PASS Crick.study', size, 'bytes,', count, 'groups,', total // 3,
          'triangles, 144 transforms per group, finite, normalized, CW.')

def convert():
    import bpy
    from mathutils import Matrix
    scene = bpy.context.scene
    assert Path(bpy.data.filepath).resolve() == ROOT / 'Art' / 'Crick.blend'
    assert scene.render.fps == 24 and abs(scene.unit_settings.scale_length-.01) < 1e-6
    reflect = Matrix.Diagonal((1., -1., 1., 1.))
    pieces = []
    for name in ('Crick  /  wheel plane','AM_Tap','Meter riser'):
        root = scene.objects[name]
        pieces.extend([root, *root.children_recursive])

    # All descendants with fixed offsets inherit the nearest animated pivot.
    # Strip its static scale and bake that into the group vertices, including
    # the small oblong salt grains. Transforms can then use rigid unit scales.
    moving = {o for o in pieces if o.animation_data and o.animation_data.action}
    assert set(XYZ) <= {o.name for o in moving}
    groups = {None: []}
    ordering = {name:i for i,name in enumerate(XYZ)}
    for o in sorted(moving, key=lambda item: (ordering.get(item.name, 100), item.name)):
        groups[o] = []
    for o in pieces:
        if o.type not in ('MESH','FONT','CURVE','SURFACE'): continue
        bone = o
        while bone is not None and bone not in moving: bone = bone.parent
        groups[bone].append(o)
    assert all(groups.values()) and len(groups) <= 60
    frames = {k: np.zeros((FRAMES,10),'<f4') for k in groups}
    reference = {}
    # Sample actual evaluated Blender transforms, including inherited motion.
    for i in range(FRAMES):
        scene.frame_set(i+1)
        dg = bpy.context.evaluated_depsgraph_get()
        for k, frame in frames.items():
            m = reflect @ k.evaluated_get(dg).matrix_world @ reflect if k else Matrix.Identity(4)
            q = m.to_quaternion().normalized()
            p = m.to_translation()
            frame[i] = (*p, q.x, q.y, q.z, q.w, 1,1,1)
            if i and frame[i,3:7] @ frame[i-1,3:7] < 0:
                frame[i,3:7] *= -1
            if i == 0:
                rigid = Matrix.Translation(p) @ q.to_matrix().to_4x4()
                reference[k] = rigid.inverted() @ reflect
    assert np.allclose(frames[scene.objects['AM_End']][35,:3], [35.38,15.62,33.886], atol=.01)
    scene.frame_set(1)
    dg = bpy.context.evaluated_depsgraph_get()

    def extract(o, inv):
        e = o.evaluated_get(dg)
        mesh = e.to_mesh()
        try:
            mesh.calc_loop_triangles()
            n = len(mesh.loop_triangles)
            if n == 0:return np.empty((0,11),'<f4')
            vertex = np.empty(len(mesh.vertices)*3, 'f')
            mesh.vertices.foreach_get('co', vertex)
            corner = np.empty(len(mesh.loops)*3, 'f')
            mesh.corner_normals.foreach_get('vector', corner)
            indices = np.empty(n*3, 'i')
            loops = np.empty(n*3, 'i')
            material = np.empty(n, 'i')
            mesh.loop_triangles.foreach_get('vertices', indices)
            mesh.loop_triangles.foreach_get('loops', loops)
            mesh.loop_triangles.foreach_get('material_index', material)
            T = np.asarray(inv @ e.matrix_world, dtype=np.float64)
            points = vertex.reshape(-1,3)[indices] @ T[:3,:3].T + T[:3,3]
            # Inverse-transpose for column vectors, equivalent to this row product.
            normals = corner.reshape(-1,3)[loops] @ np.linalg.inv(T[:3,:3])
            length = np.linalg.norm(normals, axis=1)
            normals /= np.maximum(length[:,None],1e-20)
            paint = np.array([(*m.diffuse_color[:3], m.metallic, m.roughness)
                              for m in mesh.materials], dtype='f')
            values = np.empty((len(indices),11), '<f4')
            values[:,0:3] = points
            values[:,3:6] = normals
            values[:,6:] = paint[np.repeat(material,3)]
            orient = facing(values)
            valid = (np.abs(orient) > 1.e-10) & (length.reshape(-1,3).min(1)>1.e-8)
            tris = values.reshape(-1,3,11)
            flip = orient > 0
            tris[flip] = tris[flip][:,[0,2,1],:]
            return tris[valid].reshape(-1,11)
        finally:
            e.to_mesh_clear()
    tmp = OUT.with_suffix('.study.new')
    with tmp.open('wb') as f:
        f.write(struct.pack('<ii', MAGIC, len(groups)))
        for idx, (joint, geometry) in enumerate(groups.items()):
            soup = np.concatenate([extract(o, reference[joint]) for o in geometry], axis=0)
            print(idx, joint.name if joint else 'Fixed',len(geometry),'parts,',len(soup)//3,'triangles')
            f.write(struct.pack('<i', len(soup)))
            f.write(frames[joint].tobytes())
            f.write(soup.tobytes())
    validate(tmp)
    tmp.replace(OUT)

if __name__ == '__main__':
    try:
        import bpy
    except ImportError:
        validate(OUT)
    else:
        convert()

