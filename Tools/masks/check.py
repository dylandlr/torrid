"""Load each exported FBX back in and measure the largest distance from dyl's own file, in cm"""
import bpy,sys,numpy as np,glob
from scipy.spatial import cKDTree
K,N=sys.argv[1:3]; T=np.load(f'/root/w/truth2_{K}.npz'); short=N[3:]
for n in ('Retract','Deploy','Cycle'):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.fps=60
    bpy.ops.import_scene.fbx(filepath=f'/root/w/pack4/A_{short}_{n}.fbx'); m=[o for o in bpy.data.objects if o.type=='MESH'][0]; rig=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    off=round(min(a.frame_range[0] for a in bpy.data.actions))
    for k in T.files:
        c,f=k.split('|')
        if not c.endswith(n): continue
        s.frame_set(int(f)+off); e=m.evaluated_get(bpy.context.evaluated_depsgraph_get()); a=np.empty(len(e.data.vertices)*3,'f'); e.data.vertices.foreach_get('co',a)
        w=np.array(m.matrix_world)*1.; a=(a.reshape(-1,3)@w[:3,:3].T+w[:3,3])*100
        d=cKDTree(T[k]).query(a)[0]; print('CHECK',n,f,'max %.4f mean %.4f cm'%(d.max(),d.mean()),'rootscale',tuple(round(x,3) for x in rig.scale))
