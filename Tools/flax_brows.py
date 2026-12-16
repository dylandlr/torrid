"""Conform scan high points and brow fibres to the moving supraorbital ridge."""
from pathlib import Path
import sys,bpy,numpy as np
from math import pi,sin,cos
from mathutils import Vector as V
ROOT=Path(__file__).resolve().parents[1]
def data(mesh):
    tri=np.empty((len(mesh.polygons),3),'i')
    mesh.loops.foreach_get('vertex_index',tri.ravel())
    slot=np.empty(len(tri),'i')
    mesh.polygons.foreach_get('material_index',slot)
    tag=np.zeros(len(mesh.vertices),'i')
    tag[tri]=slot[:,None]
    p=np.empty((len(tag),3),'f')
    mesh.shape_keys.key_blocks[0].data.foreach_get('co',p.ravel())
    return p,tag
def probe(face):
    p,tag=data(face.data);x,y,z=p.T
    names=list(face.data.materials.keys())
    if 'tip' in sys.argv:
        ids=np.flatnonzero((x>2.0)&(z>166.31)&(z<166.64)&(x*.616-y*.788>9.05))
        print('tips',len(ids),flush=True)
        for i in ids[::max(1,len(ids)//25)]:print(i,names[tag[i]],p[i].round(3))
        return
    print(names)
    for s in (-1,1):
        for angle in (50,):
            q=abs(x)*cos(angle*pi/180)-y*sin(angle*pi/180)
            for h in np.arange(165.8,168.9,.13):
                active=(x*s>0)&(abs(z-h)<.065)&(y<-4)
                ids=np.nonzero(active)[0]
                i=ids[np.argmax(q[ids])]
                print(s,round(h,2),round(float(q[i]),3),names[tag[i]],i,p[i].round(2))
def smooth(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)

def install(face,rig,ed):
    m=face.data
    p,tag=data(m)
    names=list(m.materials.keys())
    assert len(m.shape_keys.key_blocks)==39 and m.has_custom_normals
    brow=names.index('Brow')
    tri=np.empty((len(m.polygons),3),'i')
    m.loops.foreach_get('vertex_index',tri.ravel())
    BT=tri[tag[tri[:,0]]==brow]
    # Connected components, since previous edits can reorder BMesh indices.
    adj={}
    for a,b,c in BT.tolist():
        for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):
            adj.setdefault(i,set()).update((j,k))
    covered=set();hairs=[];patch=[]
    for i in adj:
        if i in covered:continue
        todo=[i];group=set()
        while todo:
            v=todo.pop()
            if v in group:continue
            group.add(v);todo.extend(adj[v]-group)
        covered.update(group)
        if len(group)==10:hairs.append(sorted(group))
        else:
            assert len(group)==1827,len(group)
            patch.extend(group)
    hairs=np.asarray(hairs,dtype='i')
    man=ed=='Brine'
    assert (len(patch)==0 if man else len(patch)==3654)
    vc=m.color_attributes['Base']
    colors=np.empty((len(vc.data),4),'f');vc.data.foreach_get('color',colors.ravel())
    x,y,z=p.T
    a=abs(x)
    theta=50*pi/180
    proj=a*cos(theta)-y*sin(theta)
    weight=smooth((a-2.17)/1.13)*smooth((6.51-a)/1.13)*smooth((-y-5.3)/1.25)
    weight*=smooth((z-166.24)/.43)*smooth((168.53-z)/.45)*((tag==brow)|(tag==0))
    if man:
        # The left scar has a jutting scan shelf. Use the opposite intact
        # ridge to estimate the expected turn into the frontal bone.
        limit=np.interp(z,[166.25,166.84,167.22,167.45,167.63,167.83,168.01,168.38],
                           [9.19,9.39,9.38,9.27,9.13,8.99,8.91,8.79])
        limit-=.165*(a-4.31)**2
    else:
        limit=np.interp(z,[166.24,166.68,167.,167.35,167.6,167.85,168.27],
                           [10.4,10.43,10.40,10.38,10.32,10.24,10.05])
        limit-=.202*(a-4.46)**2
    # A continuously differentiable envelope leaves real surface variation
    # underneath the coat of short brow fibres.
    drop=.90*np.logaddexp(0,(proj-limit)*14)/14
    offset=np.zeros_like(p)
    offset[:,1]=weight*drop/sin(theta)
    if man:
        # One quadrant of the high orbital return was sampled from the
        # raised scar, leaving a small exposed triangle below the right brow.
        upper=(tag==names.index('Fold'))*(x>0)*smooth((z-166.01)/.29)
        offset[:,1]+=upper*np.maximum(proj-8.762,0.)/sin(theta)
    rng=np.random.default_rng(129741 if man else 52913)
    if patch:
        patch=np.array(sorted(patch))
        xx=a[patch]
        centre=np.interp(xx,[.91,1.45,2.2,3.6,4.31,4.74,5.4,5.91],[166.72,166.84,167.08,167.43,167.54,167.48,167.01,166.45])
        width=np.interp(xx,[.91,1.35,2.2,3.4,4.61,5.35,5.91],[.16,.389,.423,.409,.285,.153,.062])
        u=(z[patch]-centre)/width
        rough=.111*np.sin(xx*15.2)+.053*np.cos(xx*24.4+.48)+.047*np.sin(xx*48.1)
        t=abs(u+rough)
        # Warm sparse transitions at the temples and upper margin. The
        # shafts have their own pigment. Sink the last row into the skin.
        feather=smooth((t-.17)/.78)
        roots=smooth((1.91-xx)/.86)
        field=np.clip(.04+.32*feather+.11*roots,0,.9)
        dye=np.array([.062,.024,.017])+field[:,None]*np.array([.246,.109,.069])
        dye*=rng.uniform(.76,1.15,(len(patch),1))
        colors[patch,:3]=dye
        offset[patch,1]+=.019+.047*feather+.021*roots+.675*smooth((xx-5.16)/.636)
    pigment=colors[hairs][:,:,:3]
    mul=rng.lognormal(-.104,.39,(len(hairs),1,1)).clip(.36,2.5)
    tint=np.array([1,.93,.81] if man else [1,.76,.62])
    pigment*=mul
    highlight=rng.random(len(hairs))<(.042 if man else .127)
    pigment[highlight]+=rng.uniform(.031,.12,(highlight.sum(),1,1))*tint
    colors[hairs,:3]=np.clip(pigment,.001,.49)
    if not man:
        # Strands emerge near the skin, then bend towards the combed part.
        # Keep the shafts clear of the slightly recessed undergrowth.
        offset[hairs,1]+=np.array([.056,.056,.018,.018,.008,.008,0,0,0,0])
        offset[hairs,1]+=.32*smooth((a[hairs]-5.23)/.62)
    keys=m.shape_keys.key_blocks
    for k in keys:
        q=np.empty_like(p)
        k.data.foreach_get('co',q.ravel())
        k.data.foreach_set('co',(q+offset).ravel())
    m.vertices.foreach_set('co',(p+offset).ravel())
    vc.data.foreach_set('color',colors.ravel())
    m.update()
    assert len(keys)==39 and m.has_custom_normals
    region=(a>2.91)&(a<5.63)&(z>167.41)&(z<167.9)&((tag==0)|(tag==brow))
    return dict(shafts=len(hairs),patch=len(patch),peak_before=float(proj[region].max()),
                peak_after=float((proj-offset[:,1]*sin(theta))[region].max()),adjustment=float(offset[:,1].max()))

def render(face,ed):
    scene=bpy.context.scene
    for ob in list(scene.objects):
        if ob.type=='MESH':ob.hide_render=ob!=face
        if ob.type=='LIGHT':ob.hide_render=True
    face.hide_render=False;face.parent.data.pose_position='REST'
    target=V((0,-9,166.61 if ed=='Brine' else 167.06))
    def aim(obj):obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=target+V((0,-55,0)))
    cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=13;aim(cam)
    for off,power,size in [((-25,-58,38),54000,36),((45,-40,15),23500,54)]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;aim(light)
    scene.world=bpy.data.worlds.new('FlaxReview');scene.world.color=(.165,.165,.165)
    scene.render.engine='CYCLES';scene.cycles.samples=3;scene.cycles.use_denoising=True
    scene.render.resolution_x=870;scene.render.resolution_y=294;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    keys=face.data.shape_keys.key_blocks
    for name,angle in [('Quiet',0),('Starboard',52),('Port',-52)]:
        cam.location=target+V((55*sin(angle*pi/180),-55*cos(angle*pi/180),1.2))
        aim(cam)
        for k in keys:k.value={'BrowL':.102,'BrowR':.13,'LidL':.117,'LidR':.116}.get(k.name,0.)
        scene.render.filepath=str(ROOT/'Saved/Flax'/(ed+'Brow'+name+'.png'))
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    for ed in ('Brine','Marl'):
        if any(k in sys.argv for k in ('Brine','Marl')) and ed not in sys.argv:continue
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Silk'/ed/'Sculpt.blend'),load_ui=False)
        face=bpy.data.objects['SK_Rigger_Silk']
        if 'probe' in sys.argv:probe(face)
        else:
            print(ed,install(face,face.parent,ed),flush=True)
            render(face,ed)
