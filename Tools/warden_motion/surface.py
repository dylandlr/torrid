"""Blender extraction, expressed in cm relative to #13's eye joints."""
import bpy, numpy as np, os, hashlib
from mathutils import Vector
from pathlib import Path
sc=bpy.context.scene
import sys
p=Path(sys.argv[sys.argv.index('--')+1])
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()=='7b6cd3ccdef7e226f67b1f559f054b3e212ed4a7cf7cda6fa4d6e6b875473f31'
(p/'Linen13').mkdir(parents=True,exist_ok=True)
rest=next(o for o in sc.objects if o.type=='ARMATURE')
L,R=[rest.data.bones[k].head_local.copy() for k in ('eye_l','eye_r')]
mid=(L+R)/2
x=L-R;x.z=0;x.normalize()
y=Vector((0.,0.,1.));z=x.cross(y)
B=np.array([x,y,z])
print(mid, B)
payload=dict(origin=np.array(mid),axes=B)
for o in sc.objects:
 if o.type!='MESH': continue
 if o.name.startswith(('Temple','Visage','IrisR','IrisL','Fringe','Whisker')):
  d=o.data; name=o.name
  co=np.empty((len(d.vertices),3),'f');d.vertices.foreach_get('co',co.ravel())
  assert o.matrix_world==o.matrix_world.Identity(4),o.name
  P=(co-np.array(mid))@B.T
  uv=np.empty((len(d.loops),2),'f'); d.uv_layers.active.data.foreach_get('uv',uv.ravel())
  # points and triangle corners for the surface and UV probes
  d.calc_loop_triangles(); tri=np.empty((len(d.loop_triangles),3),'i'); d.loop_triangles.foreach_get('vertices',tri.ravel())
  idx=np.empty_like(tri);d.loop_triangles.foreach_get('loops',idx.ravel())
  print(name,P.shape, np.round(P.min(0),3),np.round(P.max(0),3), np.round(uv.min(0),4),np.round(uv.max(0),4))
  payload[name]=P.astype('f');payload[name+'tri']=tri;payload[name+'uv']=uv[idx]
  if name.startswith(('Temple','Visage')):print('morphs',list(d.shape_keys.key_blocks.keys())[:5] if d.shape_keys else [],list(o.vertex_groups.keys())[:16])
np.savez(p/'Linen13/Scalp.npz',**payload)
print('SOURCE',hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest())
