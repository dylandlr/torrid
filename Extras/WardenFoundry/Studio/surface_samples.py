"""Project orthographic review landmarks onto the actual Blender surface."""
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[1]
mesh = bpy.data.objects['Warden06'].data
xyz = np.empty(len(mesh.vertices)*3, np.float32)
mesh.vertices.foreach_get('co', xyz)
xyz = xyz.reshape(-1,3)
mesh.calc_loop_triangles()
loops = np.empty(len(mesh.loop_triangles)*3, np.int32)
mesh.loop_triangles.foreach_get('loops', loops)
loops = loops.reshape(-1,3)
vi = np.empty(len(mesh.loops), np.int32)
mesh.loops.foreach_get('vertex_index', vi)
tri = xyz[vi[loops]]
uv = np.empty(len(mesh.loops)*2, np.float32)
mesh.uv_layers.active.data.foreach_get('uv', uv)
uv = uv.reshape(-1,2)
tree = BVHTree.FromPolygons(xyz.tolist(),vi[loops].tolist(),all_triangles=True)

def probe(u,v,side=False):
    d = (u-300)*228*1.14/600
    h = 114+(300-v)*228*1.14/600
    start, direction = ((200,d,h),(-1,0,0)) if side else ((d,-200,h),(0,1,0))
    p,n,_,_=tree.ray_cast(Vector(start),Vector(direction))
    print('SURFACE_PROBE',u,v,tuple(p),tuple(n))
    return np.asarray(p),np.asarray(n)

p,n=probe(273,102,True)
# Average normals from the curved enamel and the flat dial, away from raised edges.
q,m=probe(342,117)
sel=((np.linalg.norm(tri.mean(axis=1)-p,axis=1)<25) |
     (np.linalg.norm(tri.mean(axis=1)-q,axis=1)<10))
np.savez_compressed(root/'Review'/'ShoulderSamples.npz',pos=tri[sel],uv=uv[loops[sel]],
                    mark=p,normal=n,dial=q,dial_normal=m)
