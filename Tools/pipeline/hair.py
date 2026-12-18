"""Hair pipeline: scalp, guides, strands, mass shell, LOD cards and groom export for any head.

Config per character under Art/Pipeline/Hair/<Name>.json (see Brine.json). Stages:

  scalp     ray-sampled low-frequency radius of the hair mass round `centre` (Scalp), so every
            strand knows how far out the shell lies in each direction.
  guides    control paths in azimuth/elevation per bank; a Catmull-Rom chain through the knots
            with per-strand spread, phase and rise gives each strand its own path.
  strands   ribbons (two columns of vertices per sample) with width, twist and taper; written into
            an existing strand slot (`slot`) of the head mesh so UVs, weights and shape keys stay.
  mass      the sculpted shell is shrunk inside the strands: coverage is measured by casting from
            every shell vertex outward and counting strand hits, and covered vertices are pulled to
            the sampled scalp radius minus `depth`. No forehead, brow, lash, ear or lower-face
            vertex is eligible. Replaces the per-edition hand-tuned tuck regions.
  plait     optional `plait` block: a three-ply crown braid (staggered plies, alternating
            crossings) replaces the wave law on the batch with `plait.rows` rows; selected
            positions follow `period`/`start`/`count`, the rest of that batch keeps its comb.
            `plait.shield_cm` keeps the mass shrink off shell vertices within that distance of the
            braid's centre paths, so the shell under the braid is not pulled in. `plait.front`
            ({"fraction":f,"width":w}) widens the front-most fraction f of braid samples by up to w
            so the braid head covers the hairline. Both act after plait(); its law is unchanged.
  cards     LOD cards: strands are clustered by root azimuth/elevation into `cards` wide ribbons
            for a reduced mesh (returned as geometry; the caller decides the LOD slot).
  groom     Alembic curves of the strand centrelines for Unreal's Groom importer. The HairStrands
            plugin is not enabled in Torrid.uproject today; the .abc is written so enabling it and
            adding physics is a content step, not a tooling one.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/pipeline/hair.py -- \
    --config Brine --source Art/Player/Ochre/Brine/Sculpt.blend --object SK_Rigger_Ochre --out Art/Player/Bistre/Brine
"""
from pathlib import Path
import json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
CONFIGS=ROOT/'Art/Pipeline/Hair'
pi=np.pi;rad=pi/180.
def length(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/np.maximum(1.e-10,length(x)[...,None])
def smooth(x):
    t=np.clip(x,0,1);return t*t*(3-2*t)
def polar(d):
    return np.arctan2(d[...,0],-d[...,1])/rad,np.arctan2(d[...,2],length(d[...,:2]))/rad
def direction(a,e):
    a,e=a*rad,e*rad
    return np.stack((np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)),axis=-1)
def load(name):
    cfg=json.loads((CONFIGS/(name+'.json')).read_text(encoding='utf-8-sig'))
    cfg['name']=name
    cfg['centre']=np.array(cfg['centre'],'f')
    return cfg

class Scalp:
    """Low-frequency radius of the hair mass by ray casting a BVH of the head's hair-bearing slots."""
    def __init__(self,tree,centre,reach=24.,fallback=10.):
        self.tree=tree;self.C=centre
        from mathutils import Vector as V
        a,e=np.meshgrid(np.arange(-180,180,2),np.arange(0,91,2))
        grid=np.empty(a.shape)
        for i,d in enumerate(direction(a,e).reshape(-1,3)):
            hit,_,_,dist=tree.ray_cast(V(centre+d*reach),V(-d))
            grid.flat[i]=reach-dist if hit is not None else fallback
        for _ in range(6):
            grid=.5*grid+.25*(np.roll(grid,1,1)+np.roll(grid,-1,1))
            b=np.pad(grid,((1,1),(0,0)),mode='edge')
            grid=.5*grid+.25*(b[:-2]+b[2:])
        self.grid=grid
    def radius(self,d):
        a,e=polar(d)
        x=(a+180.)*.5;y=np.clip(e*.5,0,44.999)
        i=x.astype(int);j=y.astype(int);s=x-i;t=y-j
        i%=180;k=(i+1)%180;g=self.grid
        return (g[j,i]*(1-s)+g[j,k]*s)*(1-t)+(g[j+1,i]*(1-s)+g[j+1,k]*s)*t
    def point(self,d,h):
        return self.C+d*(self.radius(d)+h)[...,None]

def ribbon(path,width,twist,centre):
    tangent=unit(np.gradient(path,axis=1))
    side=unit(np.cross(tangent,path-centre))
    v=side*np.cos(twist)[...,None]+np.cross(tangent,side)*np.sin(twist)[...,None]
    return path[:,:,None,:]+v[:,:,None,:]*width[:,:,None,None]*np.array([-.5,.5])[None,None,:,None]

def guide_paths(cfg,bank,roots,t,rng):
    """Strand paths for one bank: knots in azimuth/elevation from the config, spread per strand."""
    knots=np.array(cfg['guides'][bank],'f')          # (k,6,2) azimuth, elevation
    n=len(roots);samples=t.shape[1]
    section=rng.uniform(0,1,n)
    u=section*(len(knots)-1);l=np.minimum(u.astype(int),len(knots)-2);f=u-l
    path_knots=knots[l]*(1-f[:,None,None])+knots[l+1]*f[:,None,None]
    a,e=polar(roots-cfg['centre'])
    path_knots[:,0,0]=a;path_knots[:,0,1]=e
    controls=np.concatenate((2*path_knots[:,:1]-path_knots[:,1:2],path_knots,2*path_knots[:,-1:]-path_knots[:,-2:-1]),axis=1)
    s=t*rng.uniform(cfg['strand']['reach'][0],cfg['strand']['reach'][1],(n,1))
    k=knots.shape[1]-1
    index=np.clip((k*s).astype(int),0,k-1);v=(s*k-index)[...,None]
    p,q,r,h=(controls[np.arange(n)[:,None],index+m] for m in range(4))
    angles=q+.5*v*((r-p)+v*((2*p-5*q+4*r-h)+v*(3*(q-r)+h-p)))
    phase=rng.uniform(0,2*pi,(n,1))
    wave=cfg['strand']['wave']
    angles[:,:,1]+=(wave[0]*np.sin(phase+t*wave[1])+wave[2]*np.sin(section[:,None]*9.3+t*wave[3]))*np.sin(pi*t)
    return angles,phase

def strands(cfg,bank,roots,samples,scalp,rng):
    """Ribbon vertices (n,samples,2,3) for one bank of strands rooted at `roots`."""
    n=len(roots);t=np.linspace(0,1,samples)[None,:].repeat(n,0)
    angles,phase=guide_paths(cfg,bank,roots,t,rng)
    d=direction(angles[:,:,0],angles[:,:,1])
    st=cfg['strand']
    rise=st['lift']*np.sin(t*pi)**.7+rng.uniform(st['lift_jitter'][0],st['lift_jitter'][1],(n,1))+.064*np.cos(phase+t*5.68)
    rise+=st['tip_drop']*smooth((t-.77)/.23)
    path=scalp.point(d,rise)
    path[:,0]=roots
    for _ in range(2):path[:,1:-1]=.22*path[:,:-2]+.56*path[:,1:-1]+.22*path[:,2:]
    width=rng.uniform(st['width'][0],st['width'][1],(n,1))*(.43+.57*smooth(t/.17))*(1.-st['taper']*t**2.)
    twist=rng.uniform(-st['twist'],st['twist'],(n,1))+.27*np.sin(phase+t*5.4)
    return ribbon(path,width,twist,cfg['centre']),path

PLAIT=dict(rows=11,period=664,start=304,count=720,per_segment=30,plies=3,advance=1.028,offset=-.014,
           theta_scale=.131,theta_shift=3.33,theta_jitter=.005,forward=(.596,.029),across=(.805,1.18,11.),
           relief=(.536,.271,.266,.044),crown=(1.49,.49,1.44),width=(.048,.067),twist_jitter=.38)

def plait_select(cfg,n):
    """Positions in a strand batch of `n` that belong to the plait (the rest keep their comb)."""
    p={**PLAIT,**cfg.get('plait',{})}
    pos=np.arange(n)%p['period']
    sel=pos>=p['start']
    assert int(sel.sum())==p['count'],(int(sel.sum()),p['count'])
    return sel

def plait(cfg,u,scalp,rng):
    """Three-ply plait laid over the crown: plies staggered by a third of a turn, the outermost ply
    changing at each crossing so it alternates over and under. Parameterised from ochre_hair.marl
    (the shipped Ochre braid) so that law runs for any head; returns ribbons (m,rows,2,3), centre
    paths (m,rows,3) and a per-sample shade (m,rows) for the dye. Consumes rng in the same order as
    the original so a matching seed reproduces it exactly."""
    p={**PLAIT,**cfg.get('plait',{})}
    m=len(u)
    segment=np.arange(m)//p['per_segment']
    ply=segment%p['plies']
    section=segment//p['plies']
    side=((np.arange(m)%p['per_segment'])/(p['per_segment']-1.)-.5)[:,None]
    phase=.75*pi+(section[:,None]+u*p['advance']+p['offset'])*pi
    skew=.14*np.sin(.23*section[:,None]+u*3.4)
    theta=(phase-.75*pi-ply[:,None]*2*pi/p['plies']-p['theta_shift']*pi)*p['theta_scale']
    theta=theta+rng.uniform(-p['theta_jitter'],p['theta_jitter'],(m,1))
    fw=p['forward'];forward=fw[0]+fw[1]*np.cos(theta*2.)
    d=unit(np.stack((np.sin(theta),-forward,np.cos(theta)),axis=-1))
    cross=unit(np.cross(d,np.gradient(d,axis=1)))
    b=side+.028*np.sin(u*5.+section[:,None])
    ac=p['across'];across=ac[0]*np.sin(phase)+b*ac[1]
    d=unit(d+cross*(across/ac[2])[...,None])
    rl=p['relief'];relief=rl[0]+rl[1]*np.sin(2.*phase)-rl[2]*(2.*b)**2
    relief=relief+rng.uniform(-rl[3],rl[3],(m,1))
    cr=p['crown'];relief=relief-cr[2]*(1.-smooth((cr[0]-np.abs(theta))/cr[1]))
    path=scalp.point(d,relief)
    for _ in range(2):path[:,1:-1]=.2*path[:,:-2]+.6*path[:,1:-1]+.2*path[:,2:]
    w=rng.uniform(p['width'][0],p['width'][1],(m,1))*(.77+.23*np.sin(u*pi))
    w=w*(.63+.37*np.sin(u*pi)**.45)
    w=w*(.32+.68*smooth((1.32-np.abs(theta))/.28))
    verts=ribbon(path,w,skew+.47*b+rng.uniform(-p['twist_jitter'],p['twist_jitter'],(m,1)),cfg['centre'])
    shade=(1.17-.61*(2*b)**2)*(.72+.32*np.sin(2*phase))
    shade=shade*(.41+.59*smooth((1.31-np.abs(theta))/.25))
    return verts,path,shade

def front_fan(verts,paths,fraction,width):
    """Widen ribbons on the front-most `fraction` of braid samples (lowest y) by up to `width`x."""
    y=paths[...,1];q=np.quantile(y,fraction);span=max(1e-6,q-y.min())
    k=1.+(width-1.)*smooth((q-y)/span)
    c=verts.mean(2,keepdims=True)
    return c+(verts-c)*k[...,None,None]

def shield(points,paths,radius):
    """True where a point lies within `radius` cm of any braid centre-path sample."""
    from mathutils.kdtree import KDTree
    flat=paths.reshape(-1,3);tree=KDTree(len(flat))
    for i,p in enumerate(flat):tree.insert(p,i)
    tree.balance()
    return np.array([tree.find(p)[2]<radius for p in points],bool)

def coverage(shell_points,shell_dirs,strand_tree,reach=6.):
    """Fraction of rays from shell vertices (outward) that meet a strand within `reach` cm."""
    from mathutils import Vector as V
    hit=np.zeros(len(shell_points),bool)
    for i,(p,d) in enumerate(zip(shell_points,shell_dirs)):
        h,_,_,dist=strand_tree.ray_cast(V(p),V(d),reach)
        hit[i]=h is not None
    return hit

def shrink_mass(co,ids,scalp,covered,depth,strength,centre,max_pull=1.2):
    """Pull covered shell vertices to the sampled scalp radius minus depth, with soft clipping so
    neighbouring triangles never fold. Never moves a vertex outward."""
    xyz=co[ids].astype('d');d=xyz-centre
    excess=length(d)-scalp.radius(d)+depth
    pull=np.minimum((.055*np.logaddexp(0.,excess/.055))*.96,max_pull)  # a braid or bun is never collapsed onto the skull
    use=covered&(strength>.008)
    co[ids[use]]=xyz[use]-unit(d[use])*(strength[use]*pull[use])[:,None]
    return int(use.sum()),float(pull[use].max()) if use.any() else 0.

def cards(paths,widths,count,centre):
    """Cluster strand centrelines into `count` LOD cards by root direction; returns (count,samples,2,3)."""
    roots=paths[:,0]-centre
    a,e=polar(roots)
    key=np.round(a/(360/count)).astype(int)%count
    out=[]
    for k in range(count):
        m=key==k
        if not m.any():continue
        path=paths[m].mean(0)[None]
        w=np.full((1,path.shape[1]),float(widths[m].max()*2.4))
        out.append(ribbon(path,w,np.zeros((1,path.shape[1])),centre)[0])
    return np.array(out)

def export_groom(paths,widths,out_path):
    """Write strand centrelines as Alembic curves through Blender for Unreal's Groom importer."""
    import bpy
    cu=bpy.data.curves.new('Groom','CURVE');cu.dimensions='3D'
    for p,w in zip(paths,widths):
        s=cu.splines.new('POLY');s.points.add(len(p)-1)
        for k,(x,y,z) in enumerate(p):
            s.points[k].co=(float(x)*.01,float(y)*.01,float(z)*.01,1.);s.points[k].radius=float(w[k])*.5*.01   # metres, like the points
    ob=bpy.data.objects.new('Groom',cu);bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
    bpy.ops.wm.alembic_export(filepath=str(out_path),selected=True,curves_as_mesh=False,start=1,end=1,global_scale=1.)
    bpy.data.objects.remove(ob);bpy.data.curves.remove(cu)
    return out_path

def run(cfg,source,object_name,out):
    """Full stage on a Blender head: re-comb the strand slot, shrink the mass, write cards + groom."""
    import bpy
    from mathutils.bvhtree import BVHTree
    sys.path.insert(0,str(ROOT/'Tools'))
    from sienna_groom import batches,read
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    face=bpy.data.objects[object_name];mesh=face.data
    keys=mesh.shape_keys.key_blocks
    basis=read(keys[0].data);co=basis.copy()
    tri=read(mesh.polygons,'vertices',3,'i');slots=read(mesh.polygons,'material_index',1,'i').ravel()
    head_ids=np.unique(tri[slots==mesh.materials.find('Head')])
    # Scalp from the head shell alone.
    bm_tree=BVHTree.FromPolygons([tuple(v) for v in co[head_ids]],[tuple(np.searchsorted(head_ids,t)) for t in tri[slots==mesh.materials.find('Head')]])
    scalp=Scalp(bm_tree,cfg['centre'])
    rng=np.random.default_rng(cfg['seed'])
    report={'name':cfg['name'],'banks':{}}
    all_paths=[];all_widths=[];plait_paths=None
    dye=mesh.color_attributes.get('Base') if 'plait' in cfg else None
    colour=read(dye.data,'color',4) if dye is not None else None
    for ix,t in batches(mesh,cfg['slot']):
        if 'plait' in cfg and t.shape[1]==cfg['plait'].get('rows',PLAIT['rows']):
            sel=plait_select(cfg,len(ix));ids=ix[sel]
            verts,paths,shade=plait(cfg,t[sel],scalp,rng)
            fr=cfg['plait'].get('front')
            if fr:verts=front_fan(verts,paths,fr['fraction'],fr['width'])
            plait_paths=paths
            co[ids]=verts
            if colour is not None:
                base=np.maximum(colour[ids,:3].max(axis=(1,2)),np.array([.055,.014,.008]))
                colour[ids,:3]=(base[:,None,:]*shade[:,:,None])[:,:,None,:]
            all_paths.append(paths);all_widths.append(length(verts[:,:,1]-verts[:,:,0]))
            report['banks']['plait']=int(sel.sum())
            continue
        if cfg.get('rows') is None or t.shape[1]!=cfg['rows']:continue
        n=len(ix);signed=(co[ix[:,0]].mean(1)[:,0]<0)
        banks=(('crown',np.ones(n,bool)),) if 'crown' in cfg['guides'] else (('left',signed),('right',~signed))
        for bank,m in banks:
            if not m.any():continue
            roots=co[ix[m][:,0]].mean(1)
            verts,paths=strands(cfg,bank,roots,t.shape[1],scalp,rng)
            co[ix[m]]=verts
            all_paths.append(paths);all_widths.append(length(verts[:,:,1]-verts[:,:,0]))
            report['banks'][bank]=int(m.sum())
    paths=np.concatenate(all_paths);widths=np.concatenate(all_widths)
    # Mass shell: shrink where strands cover it.
    strand_ids=np.unique(tri[slots==mesh.materials.find(cfg['slot'])])
    strand_faces=tri[slots==mesh.materials.find(cfg['slot'])]
    stree=BVHTree.FromPolygons([tuple(v) for v in co[strand_ids]],[tuple(np.searchsorted(strand_ids,t)) for t in strand_faces])
    eligible=head_ids[(co[head_ids,2]>cfg['mass']['min_z'])&(np.abs(co[head_ids,0])<cfg['mass']['max_x'])]
    dirs=unit(co[eligible]-cfg['centre'])
    cov=coverage(co[eligible],dirs,stree,cfg['mass']['reach'])
    strength=np.where(cov,1.,0.)*smooth((co[eligible,2]-cfg['mass']['min_z'])/cfg['mass']['fade'])
    sh=cfg.get('plait',{}).get('shield_cm')
    if sh and plait_paths is not None:
        guarded=shield(co[eligible],plait_paths,sh);strength[guarded]=0.
        report['shielded']=int(guarded.sum())
    moved,maxpull=shrink_mass(co,eligible,scalp,cov,cfg['mass']['depth'],strength,cfg['centre'],cfg['mass'].get('max_pull',1.2))
    report['mass']=dict(eligible=int(len(eligible)),covered=int(cov.sum()),moved=moved,max_pull_cm=round(maxpull,4))
    changed=np.any(co!=basis,axis=1);delta=co[changed]-basis[changed]
    for key in keys:
        xyz=read(key.data);xyz[changed]+=delta;key.data.foreach_set('co',xyz.ravel())
    mesh.vertices.foreach_set('co',read(keys[0].data).ravel())
    if colour is not None:dye.data.foreach_set('color',colour.ravel())
    mesh.update()
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    lod=cards(paths,widths,cfg['cards'],cfg['centre'])
    np.savez_compressed(out/'HairCards.npz',cards=lod)
    report['cards']=int(len(lod))
    try:
        export_groom(paths,widths,out/'Groom.abc');report['groom']='Groom.abc'
    except Exception as e:report['groom_error']=str(e)[:200]
    report['strands']=int(len(paths))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hair.blend'),compress=True)
    (out/'Hair.json').write_text(json.dumps(report,indent=2))
    print('HAIR_OK',json.dumps(report),flush=True)
    return report

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    opt={args[i].lstrip('-'):args[i+1] for i in range(0,len(args)-1,2)}
    run(load(opt['config']),ROOT/opt['source'],opt.get('object','SK_Rigger_Ochre'),ROOT/opt['out'])
