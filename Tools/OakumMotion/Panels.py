"""Check individual cloth plies and round piping against themselves, frame by frame.
Run this after Verify.py with the same run directory. The coat attaches at intentional
seams. Within each panel only triangles sharing a physical vertex are neighbours.
"""
from pathlib import Path
import hashlib,sys,json
import stream as S
from stream import Recorded,edge,read_run,read_pose,njit,np

def mag(v):return np.linalg.norm(v,axis=-1)
@njit(cache=True)
def selfpairs(v,f,aa,m1,ind,stop):
 w=v;g=f;bb=aa;m2=m1
 pairs=np.empty((stop,2),"i")
 idx=np.empty((2,128),'i');idx[:,0]=1;n=1;hits=0
 while n>0:
  n-=1
  i=idx[0,n];j=idx[1,n]
  if aa[i,0]>bb[j,3]or aa[i,3]<bb[j,0]or aa[i,1]>bb[j,4]or aa[i,4]<bb[j,1]or aa[i,2]>bb[j,5]or aa[i,5]<bb[j,2]:continue
  if i>=m1 and j>=m2:
   for k in range(4*(i-m1),min(len(f),4*(i-m1)+4)):
    for l in range(4*(j-m2),min(len(g),4*(j-m2)+4)):
     if k>=l:continue
     skip=False
     for m in range(3):
      for h in range(3):
       if ind[f[k,m]]==ind[f[l,h]]:skip=True
     if skip:continue
     for axis in range(3):
      x1,x2,x3=v[f[k,0],axis],v[f[k,1],axis],v[f[k,2],axis]
      y1,y2,y3=w[g[l,0],axis],w[g[l,1],axis],w[g[l,2],axis]
      if min(x1,x2,x3)>max(y1,y2,y3) or min(y1,y2,y3)>max(x1,x2,x3):skip=True;break
     if skip:continue
     if edge(v,f,k,w,g,l)or edge(w,g,l,v,f,k):
      pairs[hits,0]=k;pairs[hits,1]=l;hits+=1
      if hits>=stop:return pairs[:hits]
  else:
   if (i<m1 and i*m2<=j*m1) or j>=m2:
    idx[0,n]=i*2;idx[0,n+1]=i*2+1;idx[1,n]=j;idx[1,n+1]=j
   else:
    idx[0,n]=i;idx[0,n+1]=i;idx[1,n]=2*j;idx[1,n+1]=2*j+1
   n+=2
 return pairs[:hits]


from time import perf_counter
def sheets(src):
 a=Recorded(src,'Base');h=Recorded(src,'Hood');t=Recorded(src,'Trim');m=Recorded(src,'Mantle')
 groups={}
 def item(s,k,model,type,num):
  ids=model.feature(type,[num])
  sh=model.sheet(ids,k)
  sh.labels=np.unique(sh.v.round(6),axis=0,return_inverse=True)[1].ravel().astype('i')
  sh.area=norm(sh.v,sh.f)
  assert (sh.area>1.e-8).all() and len(sh.f)>0,k
  groups[k]=(s,sh)
 for k,n in [('Vesper',0),('Suede',1),('Strap',5),('StrapBack',6)]:item([2],k,a,'domino',n)
 for k,n in [('Neck',0),('Lambskin',1)]:item([0],k,h,'nape',n)
 for model,ds in [(a,[2]),(t,[0,1])]:
  for k,n in [('Sling',0),('Under',1)]:item(ds,model.key+k,model,'tack',n)
 for model,ds in [(a,[2]),(m,[0,1])]:
  item(ds,model.key+'Join',model,'kit',0)
  k=model.key+'Facing'
  sh=model.sheet(model.sel('OC_Citizen','OC_Edge','OC_Soot'),k,lambda v:v[:,2]>1350)
  sh.labels=np.unique(sh.v.round(6),axis=0,return_inverse=True)[1].ravel().astype('i')
  sh.area=norm(sh.v,sh.f)
  assert (sh.area>1.e-8).all() and len(sh.f)>=32340,(k,len(sh.f))
  groups[k]=(ds,sh)
 return groups,a.names.index('head')
def norm(v,f):return mag(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]))
def test(run,src,step=1,cap=10000):
 a,c=read_run(run)
 g,head=sheets(src)
 out={};ls={};start=perf_counter()
 print('Integrity',run,'step',step,{k:len(q.f) for k,(s,q) in g.items()},flush=True)
 for k,(s,q)in g.items():
  out[k]=dict(frames=0,minimum_area_ratio=1.,maximum_area_ratio=1.,self_hits=0,samples=[])
 for f in list(a[:cap:step]):
  i,d,v=map(int,f[:3])
  if not v:continue
  m=read_pose(run,i,head)
  for tag,(ds,e) in g.items():
   if d not in ds:continue
   e.pose(m,c[i])
   hit=selfpairs(e.q,e.f,e.box,e.cell,e.labels,100)
   z=out[tag]
   z['frames']+=1
   r=norm(e.q,e.f)/e.area
   z['minimum_area_ratio']=min(z['minimum_area_ratio'],float(r.min()))
   z['maximum_area_ratio']=max(z['maximum_area_ratio'],float(r.max()))
   if len(hit):
    z['self_hits']+=1
    if len(z['samples'])<4:z['samples'].append([i,len(hit),e.v[e.f[hit[0]]].mean(axis=(0,1)).round(3).tolist()])
  if i%100==0:print(i,'elapsed',round(perf_counter()-start,2),[(k,z['self_hits'])for k,z in out.items()if z['self_hits']],flush=True)
 (S.F/run/('integrity'+str(step)+'.json')).write_text(json.dumps(dict(surfaces=out,run=run,step=step),indent=1))
 for k,z in out.items():print(k,z['frames'],round(z['minimum_area_ratio'],3),round(z['maximum_area_ratio'],3),z['self_hits'],z['samples'][:1])
def inspect(path):
 if not __debug__:raise ValueError('Keep Python assertions enabled')
 p=Path(path).resolve();S.F=p.parent
 proof=json.loads((p/'audit1.json').read_text())
 assert not proof['events'] and proof['stride']==1
 for name,digest in S.mesh_signature.items():
  with (p/'Game'/'Saved'/'Oakum'/(name+'.mesh')).open('rb')as source:
   assert hashlib.file_digest(source,'sha256').hexdigest()==digest, name
 test(p.name,p.name)
 ledger=json.loads((p/'integrity1.json').read_text())['surfaces']
 applicable={'Vesper':[2],'Suede':[2],'Strap':[2],'StrapBack':[2],'Neck':[0],'Lambskin':[0]}
 for name,d in ledger.items():
  modes=applicable.get(name,[2] if name.startswith('Base') else [0,1])
  count=sum(proof['frames'].get(str(k),0)for k in modes)
  assert d['frames']==count,(name,d['frames'],count)
  assert not d['self_hits'],(name,d['samples'])
  assert d['minimum_area_ratio']>1.e-5,(name,d)
 print('Checked',sum(d['frames'] for d in ledger.values()),'individual panel poses.')
if __name__=='__main__':inspect(sys.argv[1])
