"""Sienna ear cartilage, collar clearance and facial silhouette fitting."""
from pathlib import Path
import bmesh, bpy, numpy as np, math,sys
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
def meshdata(face):
    m=face.data
    keys=m.shape_keys.key_blocks
    p=np.empty((len(m.vertices),3),'f')
    keys[0].data.foreach_get('co',p.ravel())
    tri=np.empty((len(m.polygons),3),'i')
    m.loops.foreach_get('vertex_index',tri.ravel())
    mat=np.empty(len(tri),'i')
    m.polygons.foreach_get('material_index',mat)
    members={s.name:np.unique(tri[mat==i]) for i,s in enumerate(m.materials)}
    return p,tri,members

def refine(ob):
    """Split both sides of all long edges crossing the two pinnae.
    New vertices carry the same interpolated Atlas UVs and shape deltas.
    Triangulate only newly generated faces to preserve other mesh islands.
    """
    mesh=ob.data
    p,t,ids=meshdata(ob)
    n0=len(p)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    edges=np.empty((len(mesh.edges),2),'i')
    mesh.edges.foreach_get('vertices',edges.ravel())
    inside=np.zeros(n0,bool)
    inside[ids['Head']]=True
    a,b=p[edges.T]
    x,y,z=((a+b)*.5).T
    select=(np.abs(x)>6.15)&(z>159.15)&(z<166.62)&(y>-2.41)&(y<2.53)&inside[edges[:,0]]
    select&=np.linalg.norm(a-b,axis=1)>.095
    bm.edges.ensure_lookup_table()
    work=[bm.edges[i] for i in np.flatnonzero(select)]
    # The source Marl scan carries one reversed copy of the same tiny
    # lower lid triangle. Match by position in case hair indexing changes.
    eye=np.where(np.linalg.norm(p-np.array([4.278356,-9.215751,164.45340]),axis=1)<.003)[0]
    if len(eye):
        candidates=np.where(np.isin(t,eye).any(1))[0]
        bm.faces.ensure_lookup_table()
        pairs={}
        for idx in candidates:
            signature=tuple(sorted(t[idx]))
            pairs.setdefault(signature,[]).append(bm.faces[idx])
        repeated=[pair for pair in pairs.values() if len(pair)==2]
        if repeated:
            assert len(repeated)==1
            pair=repeated[0]
            assert all(f.material_index==mesh.materials.find('Head') for f in pair)
            reference=sum((v.normal for v in pair[0].verts),Vector((0,0,0)))
            drop=min(pair,key=lambda f:f.normal.dot(reference))
            bm.faces.remove(drop)
    info=bmesh.ops.subdivide_edges(bm,edges=work,cuts=2,use_grid_fill=True,smooth=0.)
    polys=set(f for v in info['geom_inner'] if isinstance(v,bmesh.types.BMVert) for f in v.link_faces if len(f.verts)>3)
    if polys:
        bmesh.ops.triangulate(bm,faces=list(polys))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    q,t0,_=meshdata(ob)
    assert np.max(abs(q[:n0]-p))<1.e-6 and np.min(q[n0:,2])>144.
    assert len(mesh.loops)==3*len(mesh.polygons)
    return len(q)-n0

sys.path.insert(0,str(ROOT/'Tools'))
from patina_form import protect_slivers

def gate(v,lo,hi):
    t=np.clip((v-lo)/(hi-lo),0,1)
    return t*t*(3-2*t)

def bell(v,c,w):
    return np.exp(-((v-c)/w)**2)

def auricle(p,man):
    """Sculpt in the inclined plane of the pinna, mirrored about the face.
    Coordinates follow the scan in centimeters. The two hero heads have
    distinct auricular roots, lobules and upper ear heights.
    """
    x,y,z=p.T
    a=np.abs(x)
    x0,y0=(7.27,.36) if man else (7.83,-.34)
    u=.714*(a-x0)+.7*(y-y0)
    d=.7*(a-x0)-.714*(y-y0)
    v=z-162.80
    def region(i,j,ru,rv):
        return bell(u,i,ru)*bell(v,j,rv)
    def ridge(nodes,r):
        dist=np.full(len(u),100.,dtype='f')
        for (ax,ay),(bx,by) in zip(nodes,nodes[1:]):
            dx,dy=bx-ax,by-ay
            w=np.clip(((u-ax)*dx+(v-ay)*dy)/(dx*dx+dy*dy),0.,1.)
            dist=np.minimum(dist,(u-ax-w*dx)**2+(v-ay-w*dy)**2)
        return np.exp(-dist/(r*r))
    # The outer roll hooks back in front of the superior crus. A second
    # longer, softer branch of the same Y climbs out of the ear bowl.
    helix=ridge([(-.58,1.57),(-.29,2.2),(.28,2.72),(.88,2.96),
                 (1.50,2.88),(1.92,2.48),(2.075,1.84),(2.,1.22),
                 (1.74,.48),(1.29,-.26),(.87,-1.03),(.42,-1.59)],.225)
    inner=ridge([(-.36,-1.16),(.11,-.83),(.42,-.34),(.57,.26),
                 (.46,.90),(.18,1.39),(-.09,1.57)],.245)
    branch=ridge([(.49,.63),(.92,.96),(1.18,1.41),(1.26,1.83)],.199)
    scapha=ridge([(1.41,2.16),(1.58,1.68),(1.39,.99),(1.11,.26),(.74,-.54)],.292)
    tragus=region(-1.07,-.14,.325,.438)
    lobe=region(-.57,-2.16,.66,.55)
    antitragus=region(-.59,-1.16,.378,.271)
    hollow=region(-.45,.018,.51,.554)
    fossa=region(.56,1.84,.48,.56)
    # Smooth, bounded weights on both surfaces. Keep the rear skin intact
    # where the bowl is thinnest and taper out before the sideburn roots.
    body=gate(a,6.22 if man else 6.44,6.92 if man else 7.09)*gate(v,-3.76,-2.81)*gate(v,3.95,3.04)
    body*=gate(y,-2.43,-1.26)*gate(y,2.82,1.83)*gate(d,-1.13,-.47)
    face=body*gate(d,1.42,.65)*gate(d,-.77,-.26)
    relief=(.168*helix+.178*inner+.217*branch-.113*scapha+.244*tragus+
            .104*antitragus+.144*lobe-.099*hollow-.128*fossa)*face*(1. if man else .78)
    top=gate(v,-1.81,.84)
    # Turn the top forward and compress the lowest part of Brine's ear.
    dx=(.26*relief+body*((.102 if man else -.047)*top
        +(.053 if man else -.087)*(1-top)-.107*gate(u,1.42,2.24)))
    dy=-.976*relief-body*((.285 if man else .082)*top*gate(u,-1.01,1.17)+.062)
    dz=body*((.184 if man else .053)*gate(v,-1.14,-2.63)-(.103 if man else .023)*gate(v,1.62,2.91))
    return np.column_stack((dx*np.sign(x),dy,dz)).astype('f'),face

def install(face,rig,ed):
    if ed not in ('Brine','Marl'):
        raise ValueError(ed)
    man=ed=='Brine'
    mesh=face.data
    start_tri=len(mesh.polygons)
    extra=refine(face)
    p,tri,ids=meshdata(face)
    delta=np.zeros_like(p)
    x,y,z=p.T
    a=np.abs(x)
    area=(a>6.2)&(y>-2.45)&(y<2.84)&(z>159.)&(z<166.77)
    aur=np.intersect1d(ids['Head'],np.flatnonzero(area))
    delta[aur],detail=auricle(p[aur],man)
    # Broaden the curve rather than moving the hairline. Let every strand
    # share its root's rest-space field. The orbital rim remains untouched.
    outer=gate(a,5.71,6.38)*gate(-y,1.08,4.)*gate(z,162.62,164.19)*gate(z,169.,167.14)
    temple=outer*((-.171 if man else -.08)*bell(z,164.19,.984)+(.107 if man else .056)*bell(z,165.69,.763))
    delta[:,0]+=np.sign(x)*temple
    delta[:,1]-=.089*outer*bell(z,165.38,1.17)
    # Tuck the masseter and keep the lower arc continuous with the chin.
    if not man:
        mask=gate(a,2.72,4.42)*gate(-y,.93,4.73)*gate(z,154.43,156.39)*gate(z,161.1,159.84)
        jaw=mask*bell(z,157.44,1.94)*bell(a,5.38,1.96)
        chin=gate(z,153.81,154.96)*gate(z,156.99,155.73)*gate(-y,5.3,8.57)*bell(a,0.,3.76)
        delta[:,0]-=np.sign(x)*(.316*jaw+.088*chin*gate(a,.12,2.81))
        delta[:,1]+=.101*jaw-.049*chin
        delta[:,2]+=.118*jaw-.185*chin
    # A common transform per connected fitting keeps hoops and bezels round.
    if man:
        delta[ids['Chased']]=(.042,-.076,.157)
    else:
        brass=ids['Chased']
        assert len(brass)==9048
        hoops=brass[:2400]
        sleeve=brass[2400:4980]
        pendant=np.r_[brass[4980:],ids['Faience']]
        def resize(j,pivot,factor,offset):
            delta[j]=(1.-factor)*(np.asarray(pivot)-p[j])+np.asarray(offset)
        resize(hoops,(7.37,-1.71,160.72),.872,(-.061,-.112,.014))
        resize(sleeve,(8.0,-.59,161.8),.925,(-.075,-.069,.032))
        resize(pendant,(7.31,-1.68,159.70),.793,(-.128,-.064,.032))
    fixed=np.concatenate([ids[n] for n in ('Iris','Brow','Sclera','Cornea','Fold','Meniscus','Enamel','Lash')])
    delta[fixed]=0.
    # Keep coincident skin points synchronized across split UV islands.
    # Projection can move an individual point on a needle triangle, so
    # reconcile the offsets after each local correction.
    head=ids['Head']
    active=head[np.any(delta[head]!=0,axis=1)]
    _,groups,count=np.unique(p[active],axis=0,return_inverse=True,return_counts=True)
    groups=groups.ravel()
    duplicate=count[groups]>1
    dup=active[duplicate]
    buckets=groups[duplicate]
    for iteration in range(4):
        protect_slivers(mesh,p,tri,delta)
        sums=np.zeros((len(count),3),'f')
        np.add.at(sums,buckets,delta[dup])
        aligned=sums[buckets]/count[buckets,None]
        max_gap=np.max(abs(aligned-delta[dup]),initial=0.)
        delta[dup]=aligned
        if max_gap<.000003:
            break
    assert np.max(abs(delta[fixed]))==0.
    assert np.max(abs(delta[(a<2.72)&(z>=156.99)&(y<-5.)]))==0.
    assert np.max(abs(delta))<.79
    keys=mesh.shape_keys.key_blocks
    q=np.empty_like(p)
    for key in keys:
        key.data.foreach_get('co',q.ravel())
        key.data.foreach_set('co',(q+delta).ravel())
    mesh.vertices.foreach_set('co',(p+delta).ravel())
    mesh.update()
    return dict(vertices=len(mesh.vertices),triangles=len(mesh.polygons),added=extra,shape_keys=len(keys),eye_duplicate_removed=int(ed=='Marl' and len(mesh.polygons)-start_tri==36163),
                auricle_samples=int((detail>.08).sum()),max_delta_cm=float(np.max(abs(delta))))

def validate(ed):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Patina'/ed/'Sculpt.blend'),load_ui=False)
    face=bpy.data.objects['SK_Rigger_Patina']
    keys=face.data.shape_keys.key_blocks
    def sample(k):
        q=np.empty((len(k.data),3),'f')
        k.data.foreach_get('co',q.ravel())
        return q
    original=[sample(k) for k in keys]
    p=original[0]
    stats=install(face,face.parent,ed)
    q,tri,ids=meshdata(face)
    offset=q[:len(p)]-p
    drift=max(np.max(abs(sample(k)[:len(p)]-before-offset)) for k,before in zip(keys,original))
    print(ed,stats,'max key drift',drift,flush=True)
    assert drift<2.e-5
    assert not face.data.validate(verbose=True)
    print('normals',face.data.has_custom_normals,'weights',min(sum(g.weight for g in face.data.vertices[i].groups) for i in range(len(p),len(q))))
def compare(ed):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Previews/Patina'/ed/'Studio.blend'),load_ui=False)
    scene=bpy.context.scene
    face=scene.objects['SK_Rigger_Patina']
    rig=face.parent
    rig.data.pose_position='REST'
    keys=face.data.shape_keys
    keys.animation_data_clear()
    scene.cycles.samples=3
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3
    scene.render.resolution_x=512
    scene.render.resolution_y=512
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    cam=scene.camera
    cam.parent=None
    cam.constraints.clear()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=12.25
    dest=ROOT/'Saved/Sienna/Form'
    dest.mkdir(parents=True,exist_ok=True)
    for phase in ('Form',):
        if phase=='Form':
            install(face,rig,ed)
        for angle in (0,32):
            for key in keys.key_blocks:
                key.value=0.
            if angle:
                for name,value in [('Jaw',.62),('Wide',.20),('CheekL',.23),('TongueTip',.27)]:
                    keys.key_blocks[name].value=value
            for s in 'LR':
                keys.key_blocks['Lid'+s].value=.135
            at=Vector((5.65,-2.09,162.91))
            rad=math.radians(angle)
            cam.location=at+Vector((94*math.sin(rad),-94*math.cos(rad),2))
            cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
            bpy.context.view_layer.update()
            scene.render.filepath=str(dest/f'{ed}{phase}{angle}.png')
            bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    for edition in ('Brine','Marl'):
        validate(edition)
    if '--angles' in sys.argv:
        for edition in ('Brine','Marl'):
            compare(edition)

