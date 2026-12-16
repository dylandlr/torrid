"""Bind-space contour and seal fitting for Flax heads. Distances in cm."""
from pathlib import Path
import sys,bpy,numpy as np
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
def read(k):
    p=np.empty((len(k.data),3),'f')
    k.data.foreach_get('co',p.ravel())
    return p

def region(m,p):
    tri=np.empty((len(m.polygons),3),'i');m.polygons.foreach_get('vertices',tri.ravel())
    mat=np.empty(len(tri),'i');m.polygons.foreach_get('material_index',mat)
    x,y,z=p.T
    sel=((abs(x)<3.8)&(y<-3.)&(abs(z-159)<2.6))[tri].any(1)
    return tri[sel],mat[sel]


def install(face,rig,ed):
    assert ed in ('Marl','Brine') and rig==face.parent
    m=face.data
    keys=m.shape_keys.key_blocks
    assert len(keys)==39 and m.has_custom_normals
    p=read(keys[0]);t,mat=region(m,p)
    def members(name):return np.unique(t[mat==m.materials.find(name)])
    def ramp(u):
        u=np.clip(u,0.,1.)
        return u*u*(3.-2.*u)
    brine=ed=='Brine'
    # Work in a local frame centered on the existing upper/lower seal.
    # Map both banks with the same continuous field. A closing shape therefore
    # retains the contact built into the cut lip rolls, including UV seams.
    x,y,z=p.T
    a=abs(x);h=z-(158.965 if brine else 158.902)+.046*x*x
    outer=ramp((3.74-a)/1.34)*ramp((2.04-abs(h))/.87)*ramp((-y-7.12)/1.21)*ramp((160.9-z)/.65)
    # Distinguish the original flexible returns from rigid back teeth, the
    # tongue and other VeyFace inserts via connectivity with the skin.
    live=np.zeros(len(p),bool);live[members('Head')]=True
    if brine:
        live[members('Groom')]=True
        whiskers=members('Whisker');live[whiskers]=True
    returns=t[mat==m.materials.find('VeyFace')]
    for j in range(5):live[returns[live[returns].any(axis=1)]]=True
    if not brine:
        # The second continuous arch created in enamel_marl.py sits
        # immediately behind the cut. Its vertices follow the same field.
        flesh=members('VeyFace')
        arch=flesh[(a[flesh]<2.37)&(abs(h[flesh])<.41)&(y[flesh]<-9.78+.127*x[flesh]**2)]
        live[arch]=True
    live[members('Enamel')]=False
    ids=np.flatnonzero(live & (outer>0))
    u=x[ids];v=h[ids];d=a[ids];f=outer[ids]
    def bell(r,w):return np.exp(-((r/w)**2))
    center=bell(d,1.52)
    bow=bell(d-.61,.37)
    corner=bell(d-2.08,.63)
    cupid=bell(v-.54,.43)
    if brine:
        # Broaden the upper vermilion, retain a shallow central break,
        # then graduate each commissure into the cheek.
        dx=.066*u*bell(v,.96)
        dy=-.111*bell(v-.297,.25)*(.71+.29*center)-.064*bell(v+.44,.34)*center
        dz=(.170+.068*bow-.081*bell(d,.265))*cupid-.081*bell(v+.028,.307)-.12*corner*bell(v-.044,.49)
        dz-=.091*center*bell(v+.64,.49)
    else:
        # Shorten the span to match the narrower mouth in the painting.
        # Lower the seam centrally, preserve the bow and round the bottom
        # of the lower cushion through the small central cleft.
        dx=-.123*u*bell(v,1.23)
        dy=-.086*bell(v-.4,.32)*(.64+.36*bow)-.082*bell(v+.56,.29)*center
        dz=-(.032+.012*center)*bell(v,.449)+(.135+.082*bow)*bell(v-.73,.355)
        dz-=.073*bell(v+.88,.314)*bell(d,.294)
        dz+=.042*bell(v+.61,.38)*bell(d-1.56,.55)
    delta=np.zeros_like(p)
    delta[ids]=np.column_stack((f*dx,f*dy,f*dz))
    if brine:
        # Shorten only the free ends of the 654 moustache ribbons.
        # Root pairs follow the underlying head exactly.
        full=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',full)
        tris=np.empty((len(full),3),'i');m.polygons.foreach_get('vertices',tris.ravel())
        hair=np.unique(tris[full==m.materials.find('Whisker')])[:64030].reshape(-1,10)
        root=hair[:,0]
        lip=hair[(z[root]>158.39)&(a[root]<3.33)]
        tip=np.linspace(0,1,10)**1.72
        delta[lip,2]+=.146*tip*bell(x[lip],2.25)
    # Preserve every existing relative deformation vector, including
    # separately authored jaw, tongue, press and corner actions.
    assert not np.any(delta[members('Enamel')])
    assert np.max(abs(delta))<.435
    for k in keys:
        q=read(k)
        k.data.foreach_set('co',(q+delta).ravel())
    m.vertices.foreach_set('co',(p+delta).ravel());m.update()
    return dict(vertices=int(len(ids)),peak_mm=(10*np.abs(delta).max(axis=0)).round(3).tolist(),
                enamel_fixed=len(members('Enamel')),groomed=int(len(lip)) if brine else 0)

def check(face,ed):
    m=face.data;ks=m.shape_keys.key_blocks
    p=read(ks[0]);t,mat=region(m,p)
    teeth=m.materials.find('Enamel')
    refs=[read(k)-p for k in ks]
    def pose(q,fields):
        for name,w in fields.items():q+=refs[ks.find(name)]*w
        return q
    def hits(q):
        tree=BVHTree.FromPolygons(q,t,all_triangles=True)
        return sum(1 for z in np.arange(157.96,159.66,.028) for x in np.arange(-2.42,2.42,.028)
            if (i:=tree.ray_cast((x,-25.,z),(0,1,0))[2]) is not None and mat[i]==teeth)
    print('installed',ed,install(face,face.parent,ed),flush=True)
    r=read(ks[0]);err=max(np.abs(read(k)-r-v).max() for v,k in zip(refs,ks))
    print('morph drift cm',err,flush=True)
    assert err<.00002
    assert np.array_equal(p[t[mat==teeth]],r[t[mat==teeth]])
    for fields in ({},{'Press':1.},{'Jaw':.76},{'Jaw':.68,'Round':.55,'Wide':.16}):
        left=pose(p.copy(),fields);right=pose(r.copy(),fields)
        a=hits(left);b=hits(right)
        print('enamel rays',ed,fields,a,b,flush=True)
        assert b>max(50,.55*a) if fields.get('Jaw') else b<=a

def render(face,ed,suffix):
    from mathutils import Vector
    sc=bpy.context.scene
    keys=face.data.shape_keys.key_blocks
    for k in keys:k.value=0.
    if suffix=='Before':
        for ob in list(sc.objects):
            if ob.type in ('LIGHT','CAMERA'):ob.hide_render=True
            if ob.type=='MESH':ob.hide_render=ob!=face
        face.hide_render=False;face.parent.data.pose_position='REST'
        point=Vector((0,-10.,158.91))
        def aim(ob):ob.rotation_euler=(point-ob.location).to_track_quat('-Z','Y').to_euler()
        bpy.ops.object.camera_add(location=point+Vector((0,-40,0)))
        c=bpy.context.object;sc.camera=c;c.data.type='ORTHO';c.data.ortho_scale=7.25;aim(c)
        for off,power,size in [((-28,-58,38),54000,36),((55,-35,5),23500,54)]:
            bpy.ops.object.light_add(type='AREA',location=point+Vector(off))
            light=bpy.context.object;light.data.energy=power;light.data.size=size;aim(light)
        sc.world=bpy.data.worlds.new('Umber');sc.world.color=(.14,.14,.14)
        sc.render.engine='CYCLES';sc.cycles.samples=2;sc.cycles.use_denoising=True
        sc.render.resolution_x=480;sc.render.resolution_y=258;sc.render.resolution_percentage=100
        sc.render.image_settings.file_format='PNG'
    if suffix=='Jaw':keys['Jaw'].value=.76
    folder=ROOT/'Saved/Umber';folder.mkdir(parents=True,exist_ok=True)
    sc.render.filepath=str(folder/(ed+'Mouth'+suffix+'.png'))
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    for ed in ['Brine','Marl']:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Flax'/ed/'Sculpt.blend'),load_ui=False)
        face=bpy.data.objects['SK_Rigger_Flax']
        if 'render' in sys.argv:render(face,ed,'Before')
        check(face,ed)
        if 'render' in sys.argv:
            render(face,ed,'After')
            render(face,ed,'Jaw')

