"""plates against skin, ear, eyelid line and collar at every second frame of the slide.  python meas.py oakum|nerys"""
from view import *
from mathutils.bvhtree import BVHTree
K=sys.argv[1]; s,P,parts,O=build(K); dg=bpy.context.evaluated_depsgraph_get(); CY=P['CY']; T={}
for o in bpy.data.objects:
    if o.type!='MESH' or o.name in O or o.hide_render: continue
    e=o.evaluated_get(dg).data; m=np.array(o.evaluated_get(dg).matrix_world); a=np.empty(len(e.vertices)*3); e.vertices.foreach_get('co',a); a=a.reshape(-1,3)@m[:3,:3].T+m[:3,3]; T[o.name]=BVHTree.FromPolygons(a.tolist(),[tuple(p.vertices) for p in e.polygons])
HD='Oakum_head' if K=='oakum' else 'Mesh_0'; from blade_ear import EAR; E=EAR[K]; L=len(P['frames']['Retract'])-1
def depth(p):
    "how far inside the head: walk in from outside along the bearing and count the skins crossed"
    r=np.hypot(p[0],p[1]-CY); d=M.Vector((p[0]/r,(p[1]-CY)/r,0)); o=M.Vector((0,CY,p[2]))+d*30; k=0; at=30.; last=None
    while True:
        h,n,i,q=T[HD].ray_cast(o,-d,at-r)
        if h is None: break
        k+=1; last=(M.Vector((h.x,h.y-CY,0))).length; o=h-d*.002; at=last-.002
        if k>30: break
    return (last-r) if k%2 else 0.
import numpy as np
for f in list(range(0,L,3))+[L]:
    D,kv=P['frames']['Retract'][f]; res=[];ear=[];col=9
    for n,q in parts.items():
        if n[:5]!='Plate': continue
        c=q['co']+sum(w*(v-q['co']) for v,w in zip(q['keys'].values(),kv[n]) if w>0); th=np.arctan2(abs(c[:,0]),-(c[:,1]-CY)); a0,a1,z0,z1=E[n[6]]; m=(th>a0-.05)&(th<a1+.05)&(c[:,2]>z0-.3)
        for p in c[m][::2]: ear.append(depth(p))
        for x in('Collar','Coat','Neck_leather'):
            if x in T: col=min(col,min(T[x].find_nearest(p.tolist())[3] for p in c[::25]))
    ear=np.array(ear+[0]); print('W',K,'frame',f,'points in the ear region',len(ear),'inside it %d, deepest %.2f cm'%((ear>.01).sum(),ear.max()),'| collar and coat no nearer than %.1f'%col)
