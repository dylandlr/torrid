"""Radial map of the shell from the bbox centre: work/radial.npz with r[el,az] (outer hit distance along d, nan = gap)."""
import bpy,sys,math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
o=bpy.data.objects['Helmet_T1'];dg=bpy.context.evaluated_depsgraph_get();t=BVHTree.FromObject(o,dg)
vs=np.array([v.co[:] for v in o.data.vertices]);lo,hi=vs.min(0),vs.max(0);c=Vector(((lo+hi)/2).tolist())
AZ=np.arange(-180,180,1.5);EL=np.arange(-85,86,1.5);R=np.full((len(EL),len(AZ)),np.nan);N=np.zeros((len(EL),len(AZ),3))
for i,el in enumerate(EL):
    for j,az in enumerate(AZ):
        a,e=math.radians(az),math.radians(el)
        d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))   # az 0 = front (-Y), 90 = wearer's left (+X)
        hit,n,_,_=t.ray_cast(c+d*2.,-d,4.)
        if hit is not None:
            r=(hit-c).dot(d)
            if r>.12:R[i,j]=r;N[i,j]=n[:]
out=sys.argv[sys.argv.index('--')+1]
np.savez(out,R=R,N=N,AZ=AZ,EL=EL,c=np.array(c[:]),lo=lo,hi=hi);print('RADIAL',np.isnan(R).mean())
