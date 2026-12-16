"""Refine the Umber oral seal in bind space. Units are cm."""
from pathlib import Path
import sys,bpy,numpy as np
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Tools'))
from umber_lips import read,region

def install(face,rig,ed):
    m=face.data;ks=m.shape_keys.key_blocks
    p=read(ks[0]);t,mat=region(m,p)
    low=np.empty(len(p),'f')
    m.attributes['LowerLip'].data.foreach_get('value',low)
    x,y,z=p.T
    colors=np.empty((len(p),4),'f');m.color_attributes['Base'].data.foreach_get('color',colors.ravel())
    assert ed in ('Brine','Marl') and face.parent==rig
    skin=np.zeros(len(p),bool);skin[t[mat==m.materials.find('Head')]]=True
    returns=t[mat==m.materials.find('VeyFace')]
    mobile=skin.copy()
    for i in range(5):mobile[returns[mobile[returns].any(axis=1)]]=True
    lips=np.zeros(len(p),bool);lips[returns]=True
    def bell(a,w):return np.exp(-(a/w)**2)
    def ease(a):
        a=np.clip(a,0.,1.)
        return a*a*(3.-2.*a)
    delta=np.zeros_like(p)
    a=np.abs(x)
    if ed=='Brine':
        h=z-158.965+.046*x*x
        # Reduce exposed band of untextured return at the vermilion.
        ids=np.flatnonzero(lips & mobile)
        colors[ids,:3]*=np.where((low[ids]>.5)[:,None],[.374,.242,.239],[.57,.46,.44])
        w=ease((2.56-a)/.77)*ease((-y-7.6)/.76)*ease((.97-abs(h))/.33)*mobile
        lower=low>.5
        delta[:,2]=w*(-.045*bell(h,.264)+.225*bell(h+.371,.282))
        delta[:,1]=w*np.where(lower,.107*bell(h,.228)-.182*bell(h+.424,.285),-.048*bell(h-.1,.31))
        # Support the crease below the lower lip from behind the scan.
        # A discontinuous outer beard shell leaves the underlying jaw
        # almost a centimetre behind the chin. Fit just the recessed
        # surface to the underside of the cushion, preserving the beard.
        support=skin*(y< -7.8)*ease((1.84-a)/.51)*ease((.62-abs(z-157.96))/.31)
        target=-9.845+.135*x*x+.36*(157.98-z)+.152*ease((z-158.02)/.20)
        delta[:,1]-=support*np.clip(y-target,0.,1.06)
    else:
        h=z-158.902+.046*x*x
        arch=lips & ~mobile & (a<2.37)&(abs(h)<.41)&(y<-9.78+.127*x*x)
        ids=np.flatnonzero((lips & mobile)|arch)
        colors[arch,:3]*=1.+bell(x[arch]+.115,.23)[:,None]*[.15,.02,.01]
        # Bring the continuous return out under the discontinuous central
        # UV seam and round the transition into both commissures.
        delta[:,1]-=.133*arch*bell(x+.115,.39)
        delta[:,2]+=.032*arch*bell(x+.115,.34)
        w=ease((3.-a)/.75)*ease((-y-8.44)/.71)*ease((1.52-abs(h))/.51)*(mobile|arch)
        delta[:,2]+=w*(.047*bell(x,.41)*bell(h+.86,.48)-.066*bell(a-1.87,.49)*bell(h+.02,.45))
        delta[:,1]-=w*.044*bell(a-1.80,.55)*bell(h+.39,.37)
    assert not delta[t[mat==m.materials.find('Enamel')]].any()
    assert not delta[z>=161].any()
    m.color_attributes['Base'].data.foreach_set('color',colors.ravel())
    for k in ks:k.data.foreach_set('co',(read(k)+delta).ravel())
    m.vertices.foreach_set('co',(p+delta).ravel());m.update()
    return dict(seal=int(len(ids)),peak_mm=float(abs(delta).max()*10))

def check(face,ed):
    m=face.data;ks=m.shape_keys.key_blocks
    p=read(ks[0]);t,mat=region(m,p)
    teeth=m.materials.find('Enamel')
    refs=[read(k)-p for k in ks]
    def pose(q,fields):
        for name,w in fields.items():q+=refs[ks.find(name)]*w
        return q
    verts,local=np.unique(t,return_inverse=True)
    def hits(q):
        tree=BVHTree.FromPolygons(q[verts],local.reshape(-1,3),all_triangles=True)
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
        assert b>max(50,.90*a) if fields.get('Jaw') else b<=a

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
        sc.world=bpy.data.worlds.new('Patina');sc.world.color=(.14,.14,.14)
        sc.render.engine='CYCLES';sc.cycles.samples=2;sc.cycles.use_denoising=True
        sc.render.resolution_x=480;sc.render.resolution_y=258;sc.render.resolution_percentage=100
        sc.render.image_settings.file_format='PNG'
    if suffix.endswith('Jaw'):keys['Jaw'].value=.76
    folder=ROOT/'Saved/Patina/Seal';folder.mkdir(parents=True,exist_ok=True)
    sc.render.filepath=str(folder/(ed+'Mouth'+suffix+'.png'))
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    for ed in ['Brine','Marl']:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Umber'/ed/'Sculpt.blend'),load_ui=False)
        face=bpy.data.objects['SK_Rigger_Umber']
        if 'render' in sys.argv:render(face,ed,'Before');render(face,ed,'BeforeJaw')
        check(face,ed)
        if 'render' in sys.argv:
            render(face,ed,'After')
            render(face,ed,'Jaw')
