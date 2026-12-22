"""Offline contact replay. Use Verify.py to capture the current game or to replay a saved run.
All positions are converted to millimetres. Vertex indices are specific to these LOD 0 streams.
"""
from pathlib import Path
import hashlib,os,re,struct,json,itertools
from time import perf_counter
from collections import defaultdict,Counter
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import numpy as np
from numba import njit
V=lambda a:np.asarray(a,dtype='f8')
I=lambda a:np.asarray(a,dtype='i')
F=Path(__file__).resolve().parent
panels=np.load(F/'panels.npz',allow_pickle=False)
mesh_signature=json.loads((F/'surfaces.json').read_text())

def morton(q):
 v=np.floor((q-q.min(0))/np.maximum(np.ptp(q,axis=0),.001)*1023.).astype('uint32')
 v=(v|(v<<16))&0x030000ff
 v=(v|(v<<8))&0x0300f00f
 v=(v|(v<<4))&0x030c30c3
 v=(v|(v<<2))&0x09249249
 return v[:,0]|(v[:,1]<<1)|(v[:,2]<<2)
@njit(cache=True)
def refresh(v,f,cell,box):
 for i in range(cell):
  for k in range(3):
   lo=1.e9;hi=-1.e9
   for j in range(i*4,min(i*4+4,len(f))):
    for t in range(3):
     a=v[f[j,t],k]
     lo=min(lo,a);hi=max(hi,a)
   box[i+cell,k]=lo;box[i+cell,k+3]=hi
 for i in range(cell-1,0,-1):
  for k in range(3):
   box[i,k]=min(box[i*2,k],box[i*2+1,k])
   box[i,k+3]=max(box[i*2,k+3],box[i*2+1,k+3])
@njit(cache=True,inline='always')
def cut(x,y,z,x1,y1,z1,q,u,v):
 # Segment-plane intersection and three barycentric inequalities.
 dx=x1-x;dy=y1-y;dz=z1-z
 ax=u[0]-q[0];ay=u[1]-q[1];az=u[2]-q[2];bx=v[0]-q[0];by=v[1]-q[1];bz=v[2]-q[2]
 px=dy*bz-dz*by;py=dz*bx-dx*bz;pz=dx*by-dy*bx
 det=px*ax+py*ay+pz*az
 if abs(det)<1e-12:return False
 rx=x-q[0];ry=y-q[1];rz=z-q[2]
 beta=(rx*px+ry*py+rz*pz)/det
 if beta<0. or beta>1.:return False
 cx=ry*az-rz*ay;cy=rz*ax-rx*az;cz=rx*ay-ry*ax
 gamma=(dx*cx+dy*cy+dz*cz)/det
 if gamma<0. or beta+gamma>1.:return False
 time=(bx*cx+by*cy+bz*cz)/det
 return 1.e-5<time<(1.-1.e-5)
@njit(cache=True)
def edge(v,f,i,b,g,j):
 a=b[g[j,0]];x=b[g[j,1]];y=b[g[j,2]]
 for h in range(3):
  p=v[f[i,h]];t=v[f[i,(h+1)%3]]
  if cut(p[0],p[1],p[2],t[0],t[1],t[2],a,x,y):return True
 return False
@njit(cache=True)
def pair(v,f,aa,m1,w,g,bb,m2,stop):
 idx=np.empty((2,128),'i');idx[:,0]=1;n=1;hits=0;sx=0.;sy=0.;sz=0.
 while n>0:
  n-=1
  i=idx[0,n];j=idx[1,n]
  if aa[i,0]>bb[j,3]or aa[i,3]<bb[j,0]or aa[i,1]>bb[j,4]or aa[i,4]<bb[j,1]or aa[i,2]>bb[j,5]or aa[i,5]<bb[j,2]:continue
  if i>=m1 and j>=m2:
   for k in range(4*(i-m1),min(len(f),4*(i-m1)+4)):
    for l in range(4*(j-m2),min(len(g),4*(j-m2)+4)):
     skip=False
     for axis in range(3):
      x1,x2,x3=v[f[k,0],axis],v[f[k,1],axis],v[f[k,2],axis]
      y1,y2,y3=w[g[l,0],axis],w[g[l,1],axis],w[g[l,2],axis]
      if min(x1,x2,x3)>max(y1,y2,y3) or min(y1,y2,y3)>max(x1,x2,x3):skip=True;break
     if skip:continue
     if edge(v,f,k,w,g,l)or edge(w,g,l,v,f,k):
      hits+=1
      sx+=v[f[k,0],0];sy+=v[f[k,0],1];sz+=v[f[k,0],2]
      if hits>=stop:return hits,sx/hits,sy/hits,sz/hits
  else:
   if (i<m1 and i*m2<=j*m1) or j>=m2:
    idx[0,n]=i*2;idx[0,n+1]=i*2+1;idx[1,n]=j;idx[1,n+1]=j
   else:
    idx[0,n]=i;idx[0,n+1]=i;idx[1,n]=2*j;idx[1,n+1]=2*j+1
   n+=2
 return hits,sx/max(1,hits),sy/max(1,hits),sz/max(1,hits)

class Sheet:
 def __init__(self,m,ids,title='',trim=None):
  self.name=title
  lut=np.full(len(m.v),-1,'i');lut[ids]=np.arange(len(ids))
  f=lut[m.f]
  f=f[np.all(f>=0,axis=1)]
  if trim: f=f[trim(m.v[ids])[f].any(1)]
  gv,f=np.unique(f.reshape(-1),return_inverse=True)
  self.ids=ids[gv];self.v=V(m.v[self.ids])
  f=f.reshape(-1,3)
  self.f=np.ascontiguousarray(f[np.argsort(morton(self.v[f].mean(1)))],'i')
  self.cell=1<<int(np.ceil(np.log2(max(1,len(f)/4))))
  self.box=np.zeros((2*self.cell,6),'d')
  self.update(self.v)
 def update(self,v):
  self.q=np.ascontiguousarray(v,'d')
  refresh(self.q,self.f,self.cell,self.box)
 def collision(self,b,num=30):return pair(self.q,self.f,self.box,self.cell,b.q,b.f,b.box,b.cell,num)

Q=np.array([1.,-1.,1.])
class Recorded:
 def __init__(self,src,key):
  self.key=key
  with (F/src/'Game/Saved/Oakum'/(key+'.mesh')).open('rb')as fp:
   rd=lambda:struct.unpack('<i',fp.read(4))[0]
   label=lambda:fp.read(rd()).decode('utf8')
   def stream(dt,n):return np.frombuffer(fp.read(np.dtype(dt).itemsize*n),dtype=dt)
   assert rd()==1
   self.names=[label()for k in range(rd())]
   assert len(self.names)==64
   self.tags=[];faces=[];groups=[];v=[];ptr=0
   for k in range(rd()):
    name=label();ofs=rd();n=rd();f=rd()
    self.tags.append(name)
    assert ofs==ptr
    b=stream([('p','<f4',(3,)),('b','<u2',(4,)),('w','<u2',(4,))],n)
    g=stream('<u4',f*3)
    assert g.min()>=ptr and g.max()<ptr+n
    faces.append(g.reshape(-1,3));v.append(b);groups.append(np.full(n,k,'i'));ptr+=n
   self.f=np.ascontiguousarray(np.vstack(faces),'i')
   data=np.concatenate(v);self.v=data['p']*10.*Q
   self.b=I(data['b']);self.w=V(data['w'])
   self.tot=self.w.sum(1)
   assert self.tot.min()>0
   self.w/=self.tot[:,None]
   self.vmi=np.concatenate(groups);self.modes={}
   for k in range(rd()):
    tag=label();s=stream([('i','<u4'),('p','<f4',(3,))],rd())
    self.modes[tag]=(I(s['i']),V(s['p'])*10.*Q)
   assert fp.read(1)==b''
 def sel(self,*labels):return np.where(np.isin(self.vmi,[self.tags.index(t)for t in labels if t in self.tags]))[0]

 def feature(self,stem,idxs):
  k=self.key+'_'+stem+'_'+'_'.join(map(str,idxs))
  return panels[k]

 def sheet(self,ids,name,mask=None):return Active(self,ids,name,mask)
 def info(self):
  print(self.key,len(self.v),len(self.f),len(self.modes),self.v.min(0).round(2),self.v.max(0).round(2),self.tot.min(),self.tot.max(),self.tags[-10:],flush=True)
class Active(Sheet):
 def __init__(self,m,ids,name,mask=None):
  super().__init__(m,ids,name,mask)
  self.key=m.key
  lut=np.full(len(m.v),-1,'i');lut[self.ids]=np.arange(len(self.ids))
  self.w=m.w[self.ids];self.b=m.b[self.ids]
  self.shape={}
  for k,(ix,d)in m.modes.items():
   ok=lut[ix]>=0
   if ok.any():self.shape[k]=(lut[ix[ok]],d[ok])
  self.only=np.unique(self.b[self.w>0])
  self.dense=np.zeros((len(self.ids),len(self.only)))
  for j,b in enumerate(self.only):self.dense[:,j]=((self.b==b)*self.w).sum(1)
  self.head=np.array_equal(self.only,[m.names.index('head')])
  self.latest=None
 def pose(self,M,state):
  values=state.get(self.key,{})
  weights=tuple(values.get(k,0.)for k in self.shape)
  if self.head and weights==self.latest:return
  v=self.v.copy()
  for a,(ix,d)in zip(weights,self.shape.values()):
   if abs(a)>.00001:v[ix]+=a*d
  if self.head:self.update(v)
  else:
   t=M[self.only,:3,:4]
   mt=(self.dense@t.reshape(len(t),12)).reshape(len(v),3,4)
   self.update(np.einsum('nij,nj->ni',mt[:,:,:3],v)+mt[:,:,3])
  self.latest=weights
def read_pose(src,t,hi):
 raw=(F/src/'Game/Saved/Oakum'/('Pose%04d.dat'%t)).read_text()
 a=np.fromstring(raw,sep=' ').reshape(-1,4,3).transpose(0,2,1)
 assert len(a)==64
 m=np.tile(np.eye(4),(len(a),1,1));m[:,:3,:3]=a[:,:,:3]*Q[None,:,None]*Q[None,None,:]
 m[:,:3,3]=10.*a[:,:,3]*Q
 assert np.isfinite(m).all() and abs(np.linalg.det(m[hi,:3,:3])-1.)<.001
 return np.linalg.inv(m[hi])@m
def read_run(src):
 raw=(F/src/'Torrid.log').read_text(errors='replace')
 a=np.array([V(s.split())for s in re.findall(r'OAKUM tick ([^\n\r]+)',raw)])
 assert len(a)>0 and np.array_equal(a[:,0],np.arange(len(a)))
 curves=defaultdict(dict);lod=[]
 for s in re.findall(r'OAKUM weights ([^\n\r]+)',raw):
  t,name,l,*rest=s.split()
  lod.append(int(l));curves[int(t)][name]={p.split('=')[0]:float(p.split('=')[1])for p in rest}
 assert max(lod)==0
 return a,curves

def setup(src):
 a=Recorded(src,'Base');b=Recorded(src,'Face');h=Recorded(src,'Hood')
 pack={}
 pack['Face']=b.sheet(b.sel('OC_Oakum','OC_Bark','OC_Umber','OC_Tip'),'Face')
 head=a.names.index('head')
 assert a.names==b.names==h.names
 pack['Bare']=a.sheet(a.sel('OC_Oakum','OC_Bark','OC_Umber','OC_Tip'),'Bare')
 pack['Gasket']=a.sheet(a.feature('domino',range(5)),'Gasket')
 pack['Band']=a.sheet(a.feature('domino',range(5,15)),'Band')
 pack['Inner']=h.sheet(h.sel('OC_Oakum'),'Inner')
 pack['Shell']=h.sheet(h.sel(*[k for k in h.tags if k.startswith('OC_Regulator')]),'Shell')
 # The instrument glass and second transparent surface transmit light. Test all
 # opaque hardware, including the complete goggle frames and inner leather.
 solid=[k for k in h.tags if k.startswith('OC_Regulator')and k not in ('OC_Regulator_15','OC_Regulator_19')]
 pack['Solid']=h.sheet(h.sel(*solid),'Solid')
 assert pack['Solid'].head and not pack['Solid'].shape
 ip=h.feature('nape',range(15));other=h.sel(*[k for k in h.tags if k.startswith('OL_')])
 pack['Nape']=h.sheet(ip,'Nape')
 pack['Pads']=h.sheet(np.setdiff1d(other,ip),'Pads')
 for m in [a,Recorded(src,'Mantle')]:
  s=m.key
  turn=m.feature('kit',[0])
  pack[s+'Collar']=m.sheet(np.r_[m.sel('OL_Sable','OC_Edge','OC_Soot','OC_Citizen'),turn],s+'Collar',lambda v:v[:,2]>1350.)
  pack[s+'Yoke']=m.sheet(m.sel('OC_Citizen'),s+'Yoke')
  pack[s+'Frock']=m.sheet(m.sel('OL_Sable'),s+'Frock',lambda v:v[:,2]>945.)
  pack[s+'Turn']=m.sheet(turn,s+'Turn',lambda v:v[:,2]>1385.)
  pack[s+'Rim']=m.sheet(m.sel('OC_Edge','OC_Soot'),s+'Rim',lambda v:v[:,2]>1350.)
 for m in [a,Recorded(src,'Trim')]:
  s=m.key
  pack[s+'Sling']=m.sheet(m.feature('tack',[0,3,4,5,8,9,10,11,12,13]),s+'Sling')
  pack[s+'Inside']=m.sheet(m.feature('tack',[1,2,6,7]),s+'Inside')
  pack[s+'Chain']=m.sheet(m.feature('tack',[28,29,30,31]),s+'Chain')
  if s=='Base':pack['BaseBelt']=m.sheet(m.feature('tack',range(14,28)),'BaseBelt')
 for s in ('Coat','Jacket','Hide'):
  m=Recorded(src,s);pack[s]=m.sheet(m.sel('OL_Sable'),s)
  if s=='Hide':pack['Belt']=m.sheet(m.feature('tack',range(14,28)),'Belt')
 for tag in ('Gloves','Sleeves'):
  m=Recorded(src,tag)
  assert m.names==a.names
  pack[tag]=m.sheet(np.arange(len(m.v)),tag)
 return pack,head
def relations(dress):
 cols='Base' if dress==2 else 'Mantle'
 scan=['Inner','Face','Bare'][dress]
 strap='Base' if dress==2 else 'Trim'
 if dress==2:yield from [('Gasket','Bare'),('Band','Bare')]
 if dress==0:
  yield from [('Inner','Shell'),('Inner','Pads'),('Inner','Nape'),('Nape','Shell'),('Nape','Pads')]
 for cover in ([['Nape','Shell','Pads'],[],['Gasket','Band']][dress]):
  yield cover,cols+'Collar'
 # Gloves are visible in every full-character state. In Vesper the coat sleeves
 # are part of Base and are covered by BaseFrock.
 for arm in (['Gloves'] if dress==2 else ['Sleeves','Gloves']):
  yield arm,scan
  for cover in ([['Nape','Shell','Pads'],[],['Gasket','Band']][dress]):
   yield arm,cover
  for strip in ('Sling','Chain','Inside'):
   yield arm,strap+strip
 for cmp in ['Frock','Turn','Yoke','Rim']:
  yield scan,cols+cmp
 for cmp in ['Sling','Inside']:yield strap+cmp,strap+'Chain'
 for cmp in ['Sling','Chain','Inside']:
  yield strap+cmp,'BaseBelt' if dress==2 else 'Belt'
  for cloth in [cols+'Frock',cols+'Yoke',cols+'Turn',cols+'Rim']+([] if dress==2 else ['Coat','Jacket','Hide']):
   yield strap+cmp,cloth
@njit(cache=True)
def sight(q,f):
 for s in [-1,1]:
  for h in range(-1,2):
   for x in range(-1,2):
    for j in range(len(f)):
     if cut(s*30.74,-78.,1643.,s*30.74+24.*x,-180.,1643.+15.*h,q[f[j,0]],q[f[j,1]],q[f[j,2]]):return True
 return False
@njit(cache=True)
def clear_path(q,f):
 # Cull only faces wholly outside the axis-aligned extent of all eighteen rays.
 keep=np.empty(len(f),np.int32);n=0
 for i in range(len(f)):
  a,b,c=f[i]
  if min(q[a,1],q[b,1],q[c,1])>-78.:continue
  if min(q[a,2],q[b,2],q[c,2])>1658. or max(q[a,2],q[b,2],q[c,2])<1628.:continue
  if min(q[a,0],q[b,0],q[c,0])>54.74 or max(q[a,0],q[b,0],q[c,0])<-54.74:continue
  keep[n]=i;n+=1
 return not sight(q,f[keep[:n]])
def inspect(run,src,step=1,limit=10000,checksight=False):
 t0=perf_counter()
 allpos,curves=read_run(run)
 o,head=setup(src)
 events=defaultdict(list);trials=Counter();frames=Counter();clear=0
 print('Prepared',run,len(allpos),len(o),'in',round(perf_counter()-t0,2),flush=True)
 for track in allpos[:limit:step]:
  t,dress,view=map(int,track[:3])
  state=curves[t]
  if view==0 or not state:continue
  assert ['Hood','Face','Base'][dress] in state
  motion=read_pose(run,t,head);links=list(relations(dress))
  frames[dress]+=1
  for k in set(itertools.chain(*links)):o[k].pose(motion,state)
  for a,b in links:
   label=a+'/'+b
   trials[label]+=1
   hits=o[a].collision(o[b],100)
   if hits[0]:
    events[label].append([t,int(hits[0]),*[round(float(z),2) for z in hits[1:]]])
  if checksight and dress in (0,2):
   clear+=18
   for k in (['Solid','Nape','Pads'] if dress==0 else ['Gasket','Band']):
    if not clear_path(o[k].q,o[k].f):events['sight/'+k].append([t])
  if t%80==0:print('At',t,'elapsed',round(perf_counter()-t0,1),len(events),flush=True)
 report=dict(seconds=round(perf_counter()-t0,2),game=run,geometry=src,stride=step,frames=frames,tests=trials,sight=clear,events=events)
 (F/run/('audit'+str(step)+'.json')).write_text(json.dumps(report,indent=1))
 print('Checks',sum(trials.values()),frames,'line of sight',clear,'seconds',report['seconds'])
 for k,v in events.items():print(k,len(v),v[0],flush=True)

def check_streams(path,count,fixed=None):
 for name,expected in mesh_signature.items():
  mesh=path/'Game/Saved/Oakum'/(name+'.mesh')
  with mesh.open('rb')as fp:actual=hashlib.file_digest(fp,'sha256').hexdigest()
  if actual!=expected:raise ValueError(name+' changed since calibration. Do not replay with stale panel selections.')
 a,w=read_run(path.name)
 assert len(a)==count and len(w)==count,'Incomplete run or player missing in the frame capture'
 assert np.all(a[:,2]>0),'Player is hidden on some frames'
 # After a world-origin jump the solver intentionally clears inertia, keeps
 # expression and held input, and recomputes the fit directly for one frame.
 assert a.shape[1]==17 and np.all(np.isin(a[:,16],[0.,1.]))
 delta=np.diff(a[:,11])
 rebase=a[1:,16]>0
 assert np.all(delta[~rebase]>0.) and np.all(delta[rebase]==0.),'Unexplained pause or invalid rebase'
 assert np.all(a[1:][rebase,5:9]==0.) and np.all(a[1:][rebase,13:15]==0.)
 print('World resets',np.where(rebase)[0]+1)
 if count>=360:
  expected={0.,1.,2.} if fixed is None else {float(fixed)}
  assert set(a[:,1])==expected,'Wrong outfit states'
  assert np.ptp(a[:,3])>32.,'Head turns are missing'
  assert np.ptp(a[:,4])>8.,'Chin movement is missing'
 assert np.isfinite(a).all() and np.all(a[:,9]>=-.00001)
 if max(a[:,12])<=0:print('No face pressure contacts in this sequence.')
 for t,draw in w.items():
  for layer,coeff in draw.items():
   assert all(np.isfinite(q) and abs(q)<=1.00001 for q in coeff.values()),(t,layer)
   if layer=='Hood':
    for side in ('L','R'):
     assert abs(coeff.get('Gusset'+side,0.)-draw['Mantle'].get('Seat'+side,0.))<.0001
 inspect(path.name,path.name,checksight=True)
 p=path/'audit1.json'
 r=json.loads(p.read_text())
 assert sum(r['frames'].values())==count
 assert r['sight']==18*(r['frames'].get('2',0)+r['frames'].get('0',0))
 print('Audited',count,'frames.',r['sight'],'sight rays.',sum(r['tests'].values()),'pairs.')
 print('Saved',p)
 if r['events']:raise SystemExit('Review the reported contacts.')
 print('Passed all selected panel pairs and sight rays.')
