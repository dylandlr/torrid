"""Minimum distances between disjoint triangle surfaces on the recorded player.

Run after Verify.py --inspect PATH. For each selected pair, look for the closest
approach across the entire run. Include interior edge-edge pairs as well as
vertex-to-face pairs and reject transverse intersections.
"""
from pathlib import Path
import json, sys
from time import perf_counter
from collections import defaultdict
import stream as S
from stream import njit,np

@njit(cache=True,inline='always')
def dbox(a,i,b,j):
 u=max(0.,a[i,0]-b[j,3],b[j,0]-a[i,3])
 v=max(0.,a[i,1]-b[j,4],b[j,1]-a[i,4])
 w=max(0.,a[i,2]-b[j,5],b[j,2]-a[i,5])
 return u*u+v*v+w*w

@njit(cache=True)
def boxes(p,f):
 out=np.empty((len(f),6))
 for i in range(len(f)):
  for j in range(3):
   u,v,w=p[f[i,0],j],p[f[i,1],j],p[f[i,2],j]
   out[i,j]=min(u,v,w);out[i,j+3]=max(u,v,w)
 return out

@njit(cache=True,inline='always')
def closest_edges(p,a,q,b):
 # Segment p--a, segment q--b. Solve the 2 by 2 Gram system, then the sides
 # of the unit square if the unconstrained closest point is outside.
 ux=a[0]-p[0];uy=a[1]-p[1];uz=a[2]-p[2]
 vx=b[0]-q[0];vy=b[1]-q[1];vz=b[2]-q[2]
 wx=p[0]-q[0];wy=p[1]-q[1];wz=p[2]-q[2]
 aa=ux*ux+uy*uy+uz*uz
 bb=ux*vx+uy*vy+uz*vz
 cc=vx*vx+vy*vy+vz*vz
 dd=ux*wx+uy*wy+uz*wz
 ee=vx*wx+vy*wy+vz*wz
 if aa<1.e-20:
  s=0.;t=max(0.,min(1.,ee/max(cc,1.e-20)))
 elif cc<1.e-20:
  s=max(0.,min(1.,-dd/aa));t=0.
 else:
  det=aa*cc-bb*bb
  s=max(0.,min(1.,(bb*ee-cc*dd)/det))if det>1.e-14*aa*cc else 0.
  t=(bb*s+ee)/cc
  if t<0.:
   t=0.;s=min(1.,max(0.,-dd/aa))
  elif t>1.:
   t=1.;s=min(1.,max(0.,(bb-dd)/aa))
 dx=wx+ux*s-vx*t;dy=wy+uy*s-vy*t;dz=wz+uz*s-vz*t
 return dx*dx+dy*dy+dz*dz

@njit(cache=True)
def faces(p,r,a,b,c,stop):
 # Signed distances also give a lower bound for the triangle pair. If an
 # edge straddles the plane, use the barycentrics at its zero crossing.
 ux=b[0]-a[0];uy=b[1]-a[1];uz=b[2]-a[2]
 vx=c[0]-a[0];vy=c[1]-a[1];vz=c[2]-a[2]
 nx=uy*vz-uz*vy;ny=uz*vx-ux*vz;nz=ux*vy-uy*vx
 nn=nx*nx+ny*ny+nz*nz
 if nn<1.e-27:return stop,False
 a1=vy*nz-vz*ny;a2=vz*nx-vx*nz;a3=vx*ny-vy*nx
 b1=ny*uz-nz*uy;b2=nz*ux-nx*uz;b3=nx*uy-ny*ux
 prev=p[r[2]]
 dx=prev[0]-a[0];dy=prev[1]-a[1];dz=prev[2]-a[2]
 d0=dx*nx+dy*ny+dz*nz
 x0=dx*a1+dy*a2+dz*a3
 y0=dx*b1+dy*b2+dz*b3
 lo=d0;hi=d0
 for j in range(3):
  q=p[r[j]]
  dx=q[0]-a[0];dy=q[1]-a[1];dz=q[2]-a[2]
  d=dx*nx+dy*ny+dz*nz
  x=dx*a1+dy*a2+dz*a3
  y=dx*b1+dy*b2+dz*b3
  lo=min(lo,d);hi=max(hi,d)
  if x>=0 and y>=0 and x+y<=nn:
   stop=min(stop,d*d/nn)
  if d*d0<0:
   u=d0/(d0-d)
   xx=x0+(x-x0)*u;yy=y0+(y-y0)*u
   if xx>=0 and yy>=0 and xx+yy<=nn:return 0.,True
  d0=d;x0=x;y0=y
 limit=max(0.,lo,-hi)
 return stop,limit*limit>=stop*nn

@njit(cache=True)
def triangles(p,f,q,g,best):
 best,done=faces(p,f,q[g[0]],q[g[1]],q[g[2]],best)
 if done:return best
 best,done=faces(q,g,p[f[0]],p[f[1]],p[f[2]],best)
 if done:return best
 for i in range(3):
  x=p[f[i]];y=p[f[(i+1)%3]]
  for j in range(3):
   d=closest_edges(x,y,q[g[j]],q[g[(j+1)%3]])
   best=min(d,best)
 return best

@njit(cache=True)
def minimum(p,f,ap,n,q,g,aq,m,cap):
 a=boxes(p,f);b=boxes(q,g)
 pending=np.empty((128,2),np.int32)
 pending[0]=1;size=1;winner1=-1;winner2=-1;best=cap*cap
 while size:
  size-=1
  i=pending[size,0];j=pending[size,1]
  if dbox(ap,i,aq,j)>best:continue
  if i>=n and j>=m:
   for k in range(4*(i-n),min(4*(i-n+1),len(f))):
    if dbox(a,k,aq,j)>best:continue
    for l in range(4*(j-m),min(4*(j-m+1),len(g))):
     if dbox(a,k,b,l)>best:continue
     value=triangles(p,f[k],q,g[l],best)
     if value<best:
      best=value;winner1=k;winner2=l
      if best<1.e-20:return 0.,winner1,winner2
  else:
   if i>=n or (j<m and i*m>j*n):
    pending[size,0]=i;pending[size,1]=j*2
    pending[size+1,0]=i;pending[size+1,1]=j*2+1
   else:
    pending[size,0]=i*2;pending[size,1]=j
    pending[size+1,0]=i*2+1;pending[size+1,1]=j
   size+=2
 return np.sqrt(best),winner1,winner2

def test():
 # point-to-face, edge-to-edge, crossing, coplanar and separated triangles
 a=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
 f=np.arange(3,dtype='i')
 g=f[None,:]
 for center,d in [
   ([[.1,.1,.39],[.2,.2,.7],[.3,.2,.65]],.39),
   ([[.5,-1.,.4],[.5,1.5,.4],[2.,.1,.6]],.4),
   ([[.27,.3,-.3],[.31,.4,.45],[.3,1.,.4]],0.),
   ([[.12,.19,0.],[.13,.2,0.],[1.,3.,0.]],0.),
   ([[2.,0.,0.],[3.,0.,.32],[3.,1.,.45]],1.),
   ([[1.,0.,.13],[1.,0.,.13],[1.,0.,.13]],.13)]:
  v=np.asarray(center,'d')
  for x,y in [(a,v),(v,a)]:
   bx=np.empty((2,6));by=np.empty((2,6))
   S.refresh(x,g,1,bx);S.refresh(y,g,1,by)
   q,k,l=minimum(x,g,bx,1,y,g,by,1,20.)
   assert abs(d-q)<1.e-9 and k==0 and l==0,(x,y,d,q)
 print('Distance fixtures passed.',flush=True)

def inspect(folder,limit=0):
 root=Path(folder).resolve()
 S.F=root.parent
 audit=json.loads((root/'audit1.json').read_text())
 assert not audit['events']
 a,curves=S.read_run(root.name)
 for key,digest in S.mesh_signature.items():
  with (root/'Game'/'Saved'/'Oakum'/(key+'.mesh')).open('rb')as fp:assert S.hashlib.file_digest(fp,'sha256').hexdigest()==digest
 start=perf_counter()
 o,hi=S.setup(root.name);stats={};tested=defaultdict(int)
 for row in a[:limit or None]:
  t,d,view=map(int,row[:3])
  if view==0:continue
  pairs=[('Gasket','Bare'),('Band','Bare')] if d==2 else [('Inner','Shell'),('Nape','Inner'),('Nape','Pads'),('Nape','Shell'),('Nape','MantleCollar')] if d==0 else []
  strap='Base' if d==2 else 'Trim'
  pairs.append((strap+'Sling',strap+'Chain'))
  M=S.read_pose(root.name,t,hi)
  for k in {j for h in pairs for j in h}:o[k].pose(M,curves[t])
  for first,second in pairs:
   k=first+'/'+second;tested[k]+=1
   x=o[first];y=o[second]
   bound=stats[k]['mm']if k in stats else 5.
   r,i,j=minimum(x.q,x.f,x.box,x.cell,y.q,y.f,y.box,y.cell,bound)
   if i>=0:
    stats[k]=dict(frame=t,mm=float(r),a=x.q[x.f[i]].tolist(),b=y.q[y.f[j]].tolist())
    assert r>1.e-6,(t,first,second,stats[k])
  if t%100==0:print(t,round(perf_counter()-start,2),{k:round(v['mm'],4)for k,v in stats.items()},flush=True)
 if not limit:
  for k,count in tested.items():
   # Minimum distance is symmetric. The intersection pass orders the lining first.
   key=k if k in audit['tests'] else '/'.join(reversed(k.split('/')))
   assert audit['tests'][key]==count,(key,count)
  out=dict(run=root.name,cap_mm=5.,checks=dict(tested),minimum=stats)
  (root/'closest.json').write_text(json.dumps(out,indent=1))
 print(root.name,sum(tested.values()),'checks over',round(perf_counter()-start,1),'seconds',flush=True)
 for k in tested:print(k,round(stats[k]['mm'],6)if k in stats else '>= 5',stats[k]['frame']if k in stats else '')
if __name__=='__main__':
 test()
 if len(sys.argv)>1:inspect(sys.argv[1],int(sys.argv[2])if len(sys.argv)>2 else 0)
