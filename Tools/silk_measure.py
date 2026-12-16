"""Measure head shells, ear ornament islands and eye axis positions."""
import bpy,sys,json,numpy as np
from pathlib import Path
import bmesh
R=Path(__file__).resolve().parents[1]
for ed in ['Brine','Marl']:
 bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Player/Enamel'/ed/'Sculpt.blend'),load_ui=False)
 m=bpy.data.objects['SK_Rigger_Enamel'].data
 p=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',p.ravel())
 f=np.empty((len(m.polygons),3),'i');m.loops.foreach_get('vertex_index',f.ravel())
 tag=np.empty(len(f),'i');m.polygons.foreach_get('material_index',tag)
 t=f[tag==0]
 from mathutils.bvhtree import BVHTree
 bvh=BVHTree.FromPolygons(p,t,all_triangles=True)
 print(ed)
 print('Z / X    7.0   7.2   7.4   7.6   7.8   8.0   8.2   8.4   8.6   8.8   9.0')
 for z in np.arange(163.4,157.,-.2):
    a=[]
    for x in np.arange(7.,9.1,.2):
        hit,_,_,_=bvh.ray_cast((x,-23,z),(0,1,0))
        a.append(('%5.2f'%hit.y) if hit and hit.y<2 else '     ')
    print('%.1f'%z,' '.join(a))

