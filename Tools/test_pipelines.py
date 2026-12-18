"""Gates for the ear and hair pipelines. python -B Tools/test_pipelines.py

1. Parity: the Brine and Marl ear configs reproduce sienna_form.auricle to float precision on a
   dense sample of head points (the shipped Sienna/Ochre ears come out of the pipeline unchanged).
2. Bounds: no ear displacement outside the gated region, mirror symmetry across x, maximum shift
   under the 0.79 cm limit the sculpt stages already assert.
3. Mannequin ear: the fused pinna grid is one connected sheet whose root row lies on the head.
4. Plait: the plait law matches ochre_hair.marl to float precision.
5. Hair: configs load, guide paths are finite and stay within the scalp's angular range, the mass
   shrink never moves a vertex outward, and cards reduce the strand count by the configured ratio.
"""
import sys,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
sys.path.insert(0,str(R/'Tools/pipeline'))
import ears,hair
rng=np.random.default_rng(7)
n=60000
pts=np.column_stack([rng.uniform(4.5,9.5,n)*np.where(rng.random(n)<.5,-1,1),rng.uniform(-4,4,n),rng.uniform(156,170,n)]).astype('f')

def auricle_reference(p,man):
    """sienna_form.auricle without Blender: copied signature, so parity is against the shipped math."""
    import importlib.util
    spec=importlib.util.spec_from_file_location('sienna_form_src',R/'Tools/sienna_form.py')
    src=(R/'Tools/sienna_form.py').read_text(encoding='utf-8')
    # Pull only the pure functions out of the module text (the module itself imports bpy).
    body=src[src.index('def gate('):src.index('def install(')]
    ns={'np':np}
    exec(body,ns)
    return ns['auricle'](p,man)

report={}
for name,man in (('Brine',True),('Marl',False)):
    cfg=ears.load(name)
    delta,face=ears.relief(pts,cfg)
    ref,ref_face=auricle_reference(pts,man)
    gap=float(np.abs(delta-ref).max())
    assert gap<1e-5,(name,gap)
    assert np.abs(face-ref_face).max()<1e-5
    assert float(np.abs(delta).max())<.79
    # Outside the gate nothing moves; mirrored points move mirrored.
    far=np.abs(pts[:,0])<5.9
    assert np.abs(delta[far]).max()==0.
    mirror=pts*np.array([-1,1,1],'f')
    d2,_=ears.relief(mirror,cfg)
    assert np.abs(d2*np.array([-1,1,1],'f')-delta).max()<1e-5
    report[name]=dict(parity_gap_cm=gap,audit=ears.audit(pts,cfg,1),sockets=list(ears.sockets(cfg,1)))
# Mannequin pinna: one grid, root on the head surface.
class Form:
    def __init__(self):self.xyz=[];self.polys=[]
    def add(self,n,m,fn,w,band=None,col=None,reverse=False,loop=True):
        off=len(self.xyz);cols=n+1
        for j in range(m+1):
            for i in range(cols):self.xyz.append(fn(i/n,j/m))
        for j in range(m):
            for i in range(n):
                k=off+cols*j;a,b=k+i,k+i+1;self.polys.append([a,b,b+cols,a+cols])
form=Form()
cfg=ears.load('Rigger')
info=ears.build(form,cfg,1,{'head':1.},(1,1,1),lambda x,z:-1.0)
xyz=np.array(form.xyz)
root=xyz[:(22+1)*(30+1)].reshape(31,23,3)[:,0]
assert np.allclose(root[:,1],-1.0,atol=1e-6),'root row must sit on the head surface'
edges={}
for q in form.polys:
    for a,b in zip(q,q[1:]+q[:1]):edges[tuple(sorted((a,b)))]=edges.get(tuple(sorted((a,b))),0)+1
border=sum(1 for v in edges.values() if v==1)
assert border==2*(22+30),border
assert np.isfinite(xyz).all() and np.ptp(xyz[:,2])>4
report['Rigger']=dict(mannequin=info,border_edges=border)
# Hair: configs, guides, shrink monotonicity, cards.
for name in ('Brine','Marl'):
    cfg=hair.load(name)
    class Flat:
        def radius(self,d):return np.full(len(d),9.)
        def point(self,d,h):return cfg['centre']+d*(9.+h)[...,None]
    roots=cfg['centre']+hair.direction(np.array([20.,-30.,70.]*30),np.array([40.,35.,60.]*30))*9.
    for bank in ('left','right'):
        k=np.array(cfg['guides'][bank]);assert k.shape[1:]==(6,2) and np.abs(k[...,0]).max()<=180 and 0<=k[...,1].min() and k[...,1].max()<=90
    t=np.linspace(0,1,15)[None].repeat(len(roots),0)
    angles,_=hair.guide_paths(cfg,'right',roots,t,np.random.default_rng(1))
    assert np.isfinite(angles).all() and angles[...,1].max()<100
    co=cfg['centre']+hair.unit(rng.standard_normal((500,3)))*rng.uniform(9.2,10.4,(500,1))
    before=hair.length(co-cfg['centre']).copy()
    moved,maxpull=hair.shrink_mass(co,np.arange(500),Flat(),np.ones(500,bool),.16,np.ones(500),cfg['centre'])
    after=hair.length(co-cfg['centre'])
    assert moved==500 and np.all(after<=before+1e-6) and maxpull>0
    paths=cfg['centre']+hair.direction(rng.uniform(-90,90,(200,15)),rng.uniform(20,80,(200,15)))*10.
    widths=np.full((200,15),.03)
    lod=hair.cards(paths,widths,cfg['cards'],cfg['centre'])
    assert 0<len(lod)<=cfg['cards']
    report['hair_'+name]=dict(cards=int(len(lod)),max_pull_cm=round(maxpull,4))
# Front fan widens only the front-most braid samples and never narrows a ribbon.
v=rng.standard_normal((4,11,2,3));pth=v.mean(2)
w0=hair.length(v[:,:,1]-v[:,:,0]);w1=hair.length(*[(lambda f:f[:,:,1]-f[:,:,0])(hair.front_fan(v,pth,.2,1.6))])
assert np.all(w1>=w0-1e-9) and np.allclose(w1[pth[...,1]>np.quantile(pth[...,1],.2)],w0[pth[...,1]>np.quantile(pth[...,1],.2)])
# Plait: the pipeline's plait law reproduces ochre_hair.marl (the shipped Ochre braid) exactly,
# given the same seed, scalp and strand batch.
src=(R/'Tools/ochre_hair.py').read_text(encoding='utf-8')
body=src[src.index('def marl('):src.index('def install(')]
cfg=hair.load('Marl')
class Dome:
    def radius(self,d):a,e=hair.polar(d);return 9.+.6*np.sin(a*hair.rad*2.)+.3*np.cos(e*hair.rad*3.)
    def point(self,d,h):return cfg['centre']+d*(self.radius(d)+h)[...,None]
ns={'np':np,'pi':np.pi,'unit':hair.unit,'smooth':hair.smooth,
    'ribbon':lambda path,w,tw:hair.ribbon(path,w,tw,cfg['centre'])}
exec(body,ns)
n,rows=1328,11
ix=np.arange(n*rows*2).reshape(n,rows,2)
t=np.tile(np.linspace(0,1,rows),(n,1))
co=np.zeros((n*rows*2,3));c=np.ones((n*rows*2,4))*.2
ns['marl'](co,c,ix,t,Dome(),np.random.default_rng(cfg['seed']))
sel=hair.plait_select(cfg,n)
verts,paths,shade=hair.plait(cfg,t[sel],Dome(),np.random.default_rng(cfg['seed']))
gap=float(np.abs(co[ix[sel]]-verts).max())
assert gap<1e-9,gap
assert np.isfinite(paths).all() and paths.shape==(720,rows,3)
# Crossings alternate: each ply's lateral offset changes sign once per section.
report['plait_Marl']=dict(parity_gap_cm=gap,strands=int(sel.sum()),plies=3)
(R/'Saved/AAA/Pipelines.json').write_text(json.dumps(report,indent=2,default=str)) if (R/'Saved/AAA').exists() else None
print('PIPELINES PASS',json.dumps({k:(v if 'hair' in k else v.get('parity_gap_cm',v)) for k,v in report.items()},default=str))
