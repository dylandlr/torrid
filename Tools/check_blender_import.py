"""Open final GLBs through Blender's independent glTF reader. No trusted scripts."""
import bpy, json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]/'Art'/'Service'/'Rigged'
for code in ('Dew','Sweep','Porter','Mole'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=60
    data=json.loads((root/(code+'.json')).read_text())
    bpy.ops.import_scene.gltf(filepath=str(root/(code+'.glb')),import_pack_images=True)
    assert len([i for i in bpy.data.images if tuple(i.size)==(4096,4096) and i.packed_file])==3
    assert all(name in bpy.data.objects for name in ['Casing','Clockwork'])
    moving=0
    total=0
    for name in ('Casing','Clockwork'):
        objects=[o for o in s.objects[name].children_recursive if o.type=='MESH']
        samples=[]
        for frame in [0,19,39,61,84,120,149,198,221,240]:
            s.frame_set(frame)
            samples.append([np.array(o.matrix_world) for o in objects])
        a=np.array(samples)
        assert np.isfinite(a).all() and np.max(abs(a[-1]-a[0]))<2.e-5
        n=int(np.sum(np.max(abs(a-a[:1]),axis=(0,2,3))>.00001))
        assert n>=3
        if name=='Clockwork':assert n==6
        moving+=n
        total+=sum(len(o.data.loop_triangles) for o in objects)
    assert total==sum(x['triangles'] for x in data['groups'])
    assert moving==sum(x['animated'] for x in data['groups'])
    print('IMPORT PASS',code,total,'triangles',moving,'moving groups',flush=True)
