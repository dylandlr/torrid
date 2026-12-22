"""Read the fitted Oakum Leather file, without saving changes to it.

Run with Blender in background mode. The uncompressed character is the one
used for both the bare head and Vesper. The liner is only for Dress 0.
"""
import bpy
import hashlib
import json
import numpy as np
from pathlib import Path
import re
import sys

OUT = Path(__file__).resolve().parents[2] / 'Saved/WardenDetail/Oakum'
OUT.mkdir(parents=True, exist_ok=True)
FITTED = '962901a6f2e755744699834cb3b3482ce5944275c29a0d4b4b0fb1ab409c52eb'


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as source:
        for chunk in iter(lambda: source.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def xyz(obj):
    p = np.empty((len(obj.data.vertices), 3), 'f')
    obj.data.vertices.foreach_get('co', p.ravel())
    mat = np.array(obj.matrix_world)
    return (p @ mat[:3, :3].T + mat[:3, 3]).astype('f')


def extract():
    file = Path(bpy.data.filepath)
    source = digest(file)
    if source != FITTED:
        raise RuntimeError('Different edition. Check the rest pose and the approved neck drop before fitting.')
    scene = bpy.context.scene
    assert abs(scene.unit_settings.scale_length - .01) < 1.e-6
    obj = scene.objects['OC   /   Seed3D HD']
    mesh = obj.data
    p = xyz(obj)
    assert len(p) == 101197 and abs(p[:, 2].max()-177.00166) < .002, p.max(0)
    mesh.calc_loop_triangles()
    tri = np.empty((len(mesh.loop_triangles), 3), 'i')
    uvs = np.empty((len(mesh.loops), 2), 'f')
    idx = np.empty_like(tri)
    mesh.loop_triangles.foreach_get('vertices', tri.ravel())
    mesh.loop_triangles.foreach_get('loops', idx.ravel())
    mesh.uv_layers.active.data.foreach_get('uv', uvs.ravel())
    pigment = next(im for im in bpy.data.images if 'HD_Pigment' in im.name)
    assert tuple(pigment.size) == (8192, 8192)
    target = OUT / 'HD_Pigment.png'
    if pigment.packed_file:
        payload = pigment.packed_file.data
        if not target.exists() or digest(target) != hashlib.sha256(payload).hexdigest():
            target.write_bytes(payload)
    else:
        import shutil
        shutil.copyfile(bpy.path.abspath(pigment.filepath), target)
    hair = xyz(scene.objects['OC   /   Hairline and sideburns'])
    mask = np.concatenate([xyz(o) for o in scene.objects if o.type == 'MESH'
                           and re.match(r'^[01]\d   /   ', o.name) and not o.hide_render])
    rig = scene.objects['Armature']
    head = rig.matrix_world @ rig.data.bones['head'].matrix_local
    fitted = dict(blend=source, object=obj.name, neutral='Basis', units='cm', v=len(p),
                  mesh_sha=hashlib.sha256(p.tobytes()).hexdigest(),
                  face_triangles=len(tri), hairline_v=len(hair), mask_v=len(mask),
                  head_ref=np.array(head).tolist(), texture=digest(target),
                  range_cm=[p.min(0).tolist(), p.max(0).tolist()])
    np.savez(OUT/'Oakum.npz', p=p, tri=tri, uv=uvs[idx], hair=hair, mask=mask)
    (OUT/'source.json').write_text(json.dumps(fitted, indent=2))
    print('WARDEN', fitted)


if __name__ == '__main__':
    extract()
