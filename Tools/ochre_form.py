"""Ochre. Fit the nasal cartilage and upper vermilion in rest space."""
from pathlib import Path
import bpy,sys,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Tools'))
from umber_lips import read

def ease(a,start,end):
    t=np.clip((a-start)/(end-start),0.,1.)
    return t*t*(3.-2.*t)

def bell(a,w):
    return np.exp(-(a/w)**2)

def nasal_support(p,man):
    """Coordinate frame follows scan around the alae, in centimeters."""
    x,y,z=p.T
    a=np.abs(x)
    depth=-y
    def area(x0,z0,rx,rz):
        return bell(a-x0,rx)*bell(z-z0,rz)
    # The frontal plane of Brine's moustache is part of the head itself.
    # Keep the entire beard interface fixed, including the discontinuous
    # scanned skin directly behind the ribbons.
    if man:
        gate=ease(z,160.84,161.25)*ease(z,163.44,162.51)*ease(depth,8.99,9.79)
        tip=area(0.,161.56,.80,.66)
        col=area(0.,161.16,.43,.29)
        wing=area(1.38,161.74,.42,.68)
        rim=area(1.015,161.36,.245,.265)
        dx=-.035*x*tip-.023*x*wing
        dy=-.064*area(0.,161.88,.68,.49)-.126*wing+.084*rim
        dz=.081*tip-.061*area(1.44,161.38,.36,.285)+.043*rim-.039*col
    else:
        # A rounded pair of domes, a narrower columella and an elevated
        # opening on each side of the septum break the flat lower shadow.
        gate=ease(z,160.12,160.86)*ease(z,163.66,162.56)*ease(depth,9.34,9.97)
        domes=area(.329,161.76,.527,.628)
        wing=area(1.249,161.61,.412,.566)
        tip=area(.0,161.64,.874,.749)
        col=area(0.,161.027,.408,.438)
        rim=area(.829,161.241,.334,.197)
        inlet=area(.831,161.103,.291,.204)*ease(depth,11.26,10.53)
        sill=area(.881,160.861,.471,.189)
        dx=(.154*x*tip+.034*x*wing+.072*x*rim-.018*x*col)
        dy=(-.119*domes-.133*wing-.095*col+.101*inlet
            -.081*sill+.047*area(0.,161.15,.61,.31))
        dz=(.085*domes-.188*col+.048*rim-.078*area(1.385,161.214,.354,.391)
            -.034*sill-.060*area(0.,160.698,.41,.244))
    gate*=ease(a,2.07,1.57)
    return np.column_stack((dx*gate,dy*gate,dz*gate)).astype('f')

def profile(a,z):
    """Depth of the philtrum and upper lip in 7 transverse sections.
    Values are measured in cm from the bind origin. Interpolate the
    controls in Z and then laterally with C1 Hermite splines.
    """
    depth=np.array([
        #     arch   crest   roll   side   wing    tail
        [10.76,10.67,10.59,10.53,10.47,10.34,10.18],
        [10.965,10.88,10.775,10.678,10.575,10.43,10.23],
        [11.104,11.042,10.935,10.864,10.736,10.538,10.301],
        [11.123,11.074,10.988,10.933,10.778,10.526,10.291],
        [11.048,11.035,10.952,10.870,10.674,10.457,10.251],
        [10.886,10.925,10.852,10.764,10.533,10.346,10.169],
        [10.713,10.799,10.772,10.592,10.349,10.233,10.049],
        [10.585,10.689,10.632,10.469,10.249,10.146,9.883],
        [10.575,10.643,10.548,10.360,10.122, 9.970,9.881],
        [10.593,10.625,10.547,10.293,10.073, 9.882,9.796]],dtype='f')

    def cubic(pos,knots,sections,mirror=False):
        knots=np.asarray(knots,'f')
        slope=np.gradient(sections,knots,axis=0)
        if mirror:
            slope[0]=0.
        j=np.clip(np.searchsorted(knots,pos)-1,0,len(knots)-2)
        k=np.arange(len(pos))
        span=knots[j+1]-knots[j]
        t=np.clip((pos-knots[j])/span,0.,1.)
        def at(row):
            return sections[row,k],span*slope[row,k]
        left,m=at(j)
        right,n=at(j+1)
        return left+(right-left)*t*t*(3-2*t)+m*t*(1.-t)**2-n*(1.-t)*t*t
    heights=[158.92,159.15,159.34,159.53,159.78,160.00,160.20,160.41,160.62,160.83]
    sections=np.stack([cubic(z,heights,np.broadcast_to(row[:,None],(len(row),len(z)))) for row in depth.T])
    return cubic(a,[0.,.318,.589,.86,1.226,1.615,2.12],sections,True)

def upper_lip(p):
    """Round three cushions, retaining both banks at the cut and at rest."""
    x,y,z=p.T
    a=np.abs(x)
    h=z-158.902+.046*x*x
    gate=(ease(h,.092,.302)*ease(z,160.87,160.40)*
          ease(-y,9.74,10.21)*ease(a,2.16,1.48))
    bow=bell(a-.548,.408)
    dx=.037*x*bell(h-.509,.431)*bell(a,1.52)
    dz=(.127+.021*bow-.039*bell(a,.37))*bell(h-.786,.401)*bell(a,1.646)
    # Leave buried returns alone. Retain some of each side's asymmetry
    # rather than forcing every surface point directly onto the guide.
    depth=profile(abs(x+dx*gate),z+dz*gate)
    dy=np.clip(-y-depth,-.23,.26)*.865
    return np.column_stack((dx*gate,dy*gate,dz*gate)).astype('f')

def install(face,rig,ed):
    assert face.parent==rig and ed in ('Brine','Marl')
    man=ed=='Brine'
    m=face.data
    ks=m.shape_keys.key_blocks
    assert len(ks)==39 and m.has_custom_normals
    p=read(ks[0])
    tri=np.empty((len(m.polygons),3),'i')
    m.loops.foreach_get('vertex_index',tri.ravel())
    mat=np.empty(len(tri),'i')
    m.polygons.foreach_get('material_index',mat)
    skin=tri[mat==m.materials.find('Head')]
    head=np.unique(skin)
    low=np.empty(len(p),'f')
    m.attributes['LowerLip'].data.foreach_get('value',low)
    x,y,z=p[head].T
    selection=(abs(x)<2.45)&(y<-8.9)&(z>158.66)&(z<163.72)
    select=head[selection]
    delta=np.zeros_like(p)
    delta[select]=nasal_support(p[select],man)
    if not man:
        upper=select[low[select]<.5]
        delta[upper]+=.52*upper_lip(p[upper])
    shared=np.unique(tri[mat!=m.materials.find('Head')])
    delta[shared]=0.
    affected=np.flatnonzero(np.any(delta,axis=1))
    assert not np.any(delta[shared])
    assert not np.any(delta[low>.5])
    assert not np.any(delta[p[:,2]<158.66])
    assert np.max(abs(delta))<.36
    for k in ks:
        q=read(k)
        q[affected]+=delta[affected]
        k.data.foreach_set('co',q.ravel())
    m.vertices.foreach_set('co',(p+delta).ravel())
    m.update()
    return dict(changed_vertices=len(affected),
                peak_mm=(np.max(abs(delta),axis=0)*10).round(3).tolist(),
                topology_changes=0,shape_keys=len(ks))

def verify(ed):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Sienna'/ed/'Sculpt.blend'),load_ui=False)
    face=bpy.data.objects['SK_Rigger_Sienna']
    m=face.data
    ks=m.shape_keys.key_blocks
    p=read(ks[0])
    tri=np.empty((len(m.polygons),3),'i')
    m.loops.foreach_get('vertex_index',tri.ravel())
    mat=np.empty(len(tri),'i')
    m.polygons.foreach_get('material_index',mat)
    x,y,z=p.T
    roi=((abs(x)<3.8)&(y<-3.)&(z>156.)&(z<164.))[tri].any(1)
    tri,mat=tri[roi],mat[roi]
    verts,local=np.unique(tri,return_inverse=True)
    local=local.reshape(-1,3)
    original=np.array([read(k)[verts] for k in ks])
    enamel=m.materials.find('Enamel')
    def hits(q):
        tree=BVHTree.FromPolygons(q,local,all_triangles=True)
        return sum(1 for z in np.arange(157.96,159.66,.028) for x in np.arange(-2.42,2.42,.028)
                   if (i:=tree.ray_cast((x,-25.,z),(0,1,0))[2]) is not None and mat[i]==enamel)
    stats=install(face,face.parent,ed)
    print(ed,stats,flush=True)
    updated=np.array([read(k)[verts] for k in ks])
    drift=np.max(abs((original-original[0])-(updated-updated[0])))
    print('key drift cm',drift,flush=True)
    assert drift<2.e-5
    assert np.array_equal(original[:,local[mat==enamel]],updated[:,local[mat==enamel]])
    offset=updated[0]-original[0]
    moved=local[np.any(np.any(offset[local]!=0,axis=2),axis=1)]
    def norm(q):
        a,b,c=q[moved.T]
        return np.cross(b-a,c-a)
    bad={}
    for k,a,b in zip(ks,original,updated):
        reverse=np.sum(norm(a)*norm(b),axis=1)<0
        if reverse.any():
            bad[k.name]=int(reverse.sum())
            if k.name in ('Basis','Jaw'):
                print(k.name,'fold',a[moved[reverse]].mean(1)[:6],flush=True)
    print('triangle reversals',bad,flush=True)
    assert not bad
    _,idx=np.unique(original[0],axis=0,return_inverse=True)
    order=np.argsort(idx.ravel())
    gap=np.abs(np.diff(offset[order],axis=0))[np.diff(idx.ravel()[order])==0]
    print('seam drift cm',gap.max(initial=0.),flush=True)
    assert np.max(gap,initial=0.)<2.e-5
    def pose(q,fields):
        return q[0]+sum((q[ks.find(n)]-q[0])*v for n,v in fields.items())
    for fields in ({},{'Press':1.},{'Jaw':.76},{'Jaw':.68,'Round':.55,'Wide':.16},
                   {'Jaw':.82,'Wide':.84,'CheekL':.22,'SneerR':.32},
                   {'Jaw':.55,'Round':.8,'NostrilL':.84,'NostrilR':.84},
                   {'Jaw':.62,'TongueTip':.86,'Press':.31}):
        before,after=pose(original,fields),pose(updated,fields)
        reversals=(norm(before)*norm(after)).sum(axis=1)<0
        assert not reversals.any(),(ed,fields,int(reversals.sum()))
        a=hits(before)
        b=hits(after)
        print('enamel rays',ed,fields,a,b,flush=True)
        assert a==b

def compare(ed):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Previews/Sienna'/ed/'Studio.blend'),load_ui=False)
    sc=bpy.context.scene
    face=sc.objects['SK_Rigger_Sienna']
    rig=face.parent
    rig.data.pose_position='REST'
    keys=face.data.shape_keys
    keys.animation_data_clear()
    sc.cycles.samples=4
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=4
    sc.render.resolution_x=468
    sc.render.resolution_y=416
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    cam=sc.camera
    cam.parent=None
    cam.constraints.clear()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=7.74
    if '--skin' in sys.argv:
        for node in face.data.materials['Head'].node_tree.nodes:
            if node.type!='TEX_IMAGE' or not node.image:
                continue
            name=Path(node.image.filepath).name
            if name in ('SkinMasks.png','SkinBase.png','SkinNormal.png'):
                im=bpy.data.images.load(str(ROOT/'Art/Player/Ochre'/ed/name),check_existing=False)
                im.colorspace_settings.name=node.image.colorspace_settings.name
                node.image=im
    dest=ROOT/'Saved/Ochre/Form'
    dest.mkdir(exist_ok=True,parents=True)
    at=Vector((0,-10.8 if ed=='Marl' else -10.,160.32))
    for phase in ('Prior','Form'):
        if phase=='Form':
            install(face,rig,ed)
        elif '--reuse' in sys.argv:
            continue
        for angle in (0,36,14):
            for k in keys.key_blocks:
                k.value=0.
            if angle==14:
                for name,w in [('Jaw',.68),('Wide',.16),('Round',.55)]:
                    keys.key_blocks[name].value=w
            rad=math.radians(angle)
            cam.location=at+Vector((64*math.sin(rad),-64*math.cos(rad),.6 if angle!=36 else -3.1))
            cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
            bpy.context.view_layer.update()
            sc.render.filepath=str(dest/f'{ed}{phase}{angle}.png')
            bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    for edition in ('Marl','Brine'):
        verify(edition)
    if '--angles' in sys.argv:
        for edition in ('Marl','Brine'):
            compare(edition)

