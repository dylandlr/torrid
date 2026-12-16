"""Sienna brow adjustment, bind space in centimeters."""
from pathlib import Path
from math import sin,cos,pi
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import bpy,sys,numpy as np
ROOT=Path(__file__).resolve().parents[1]
PREVIEW=ROOT/'Saved/Sienna/Brow'
sys.path.insert(0,str(ROOT/'Tools'))
from flax_brows import data,smooth
from umber_lips import read

def parts(m,ed):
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
    return p,tri,tag,hairs,np.array(sorted(patch),'i')

def install(face,rig,ed):
    m=face.data
    assert rig==face.parent and ed in ('Brine','Marl')
    p,tri,tag,hairs,patch=parts(m,ed)
    vc=m.color_attributes['Base']
    colors=np.empty((len(p),4),'f');vc.data.foreach_get('color',colors.ravel())
    q=p.copy()
    man=ed=='Brine'
    rng=np.random.default_rng(33428 if man else 54182)
    def guide(a):
        if man:
            return np.interp(a,[.62,1.22,2.2,3.1,3.86,4.28,4.7,5.37],
                             [166.29,166.41,166.49,166.64,166.79,166.84,166.66,166.19])
        return np.interp(a,[.91,1.41,2.06,3.,4.27,4.64,5.,5.36,5.85],
                         [166.63,166.81,167.04,167.26,167.49,167.47,167.31,167.03,166.54])
    def front(a):
        return np.interp(a,[.91,1.32,1.66,2.,2.4,2.65,3.12,3.76,4.36,4.97,5.30,5.62,5.90,6.1],
                         [10.92,11.,11.073,11.10,10.99,10.87,10.61,10.30,9.91,9.37,8.89,8.18,7.45,6.89])
    if not man:
        # Marl's scanned ridge has narrow openings. Keep the backing across
        # these slits and let the edges sink gently beneath healthy skin.
        a=abs(p[patch,0]);h=p[patch,2]-guide(a)
        v=h/np.interp(a,[.91,1.35,2.2,3.4,4.61,5.35,5.91],[.17,.365,.392,.383,.272,.175,.07])
        root=smooth((1.69-a)/.66)
        f=abs(v+.044*np.sin(19*a)+.026*np.sin(56*a))
        edge=smooth((f-.26)/.73)
        depth=front(a)+.040-.062*v**2-.073*abs(v)**5-.136*root-.41*smooth((a-4.5)/1.22)
        q[patch,1]=-np.clip(depth,-p[patch,1]-.17,-p[patch,1]+.16)
        blend=np.clip(.035+.29*edge+.15*root+.055*np.sin(48*a+v*12),0,.82)
        pigment=np.array([.053,.019,.014])+blend[:,None]*np.array([.313,.143,.090])
        colors[patch,:3]=pigment*rng.uniform(.88,1.1,(len(patch),1))
        # Depress only the small detached lip of the scan at each temple.
        a=abs(p[:,0])
        h=p[:,2]-guide(a)
        shells=tri[(tag[tri[:,0]]==0)&((a[tri]>5.38)&(p[tri,2]>165.8)&(p[tri,2]<167.38)).all(1)]
        connected={}
        for ia,ib,ic in shells.tolist():
            for i,j in ((ia,ib),(ib,ic),(ic,ia)):
                connected.setdefault(i,set()).add(j)
                connected.setdefault(j,set()).add(i)
        seen=set()
        for i in connected:
            if i in seen:continue
            active=[i];island=set()
            while active:
                cur=active.pop()
                if cur in island:continue
                island.add(cur);active.extend(connected[cur]-island)
            seen.update(island)
            ix=np.array(list(island))
            if p[ix,1].max()<-7. and len(ix)>20:
                w=smooth((a[ix]-5.38)/.3)
                q[ix,0]-=.071*w*np.sign(p[ix,0])
                q[ix,1]+=.67*w
        # Fan the upper backing edge over the small open scan wedges.
        q[patch,2]+=.10*np.exp(-((a[patch]-1.84)/.57)**2)*smooth((v-.43)/.37)
        # Round the swollen lower edge of the nasal brow into the socket.
        w=smooth((a-.88)/.52)*smooth((4.83-a)/1.3)*smooth((.79-abs(h+.18))/.36)
        w*=smooth((.27-h)/.51)*smooth((-q[:,1]-8.87)/.8)*((tag==0)|(tag==m.materials.find('Brow')))
        shape=front(a)-.104+.39*np.minimum(h,.13)
        q[:,1]+=w*np.clip(-q[:,1]-shape,-.147,.288)
    subset=tag[tri[:,0]]==0
    if len(patch):
        support=np.zeros(len(p),bool);support[patch]=True
        subset|=support[tri[:,0]]
    region=(q[:,1]<-4)&(q[:,2]>165.3)&(q[:,2]<168.37)
    skin=tri[subset&region[tri].any(1)]
    tree=BVHTree.FromPolygons(q,skin,all_triangles=True)
    # The existing five stations are stored backwards in some exports.
    # Find the root by width, keep both winding and relative key vectors.
    H=hairs.reshape(-1,5,2)
    widths=np.linalg.norm(p[H[:,:,0]]-p[H[:,:,1]],axis=2)
    rev=widths[:,0]<widths[:,-1]
    H[rev]=H[rev,::-1].copy()
    old=p[H].mean(axis=2)
    n=len(H)
    side=np.sign(old[:,0,0])
    a=abs(old[:,0,0])
    root=smooth(((1.84 if man else 2.31)-a)/1.1)
    outer=smooth((a-(4.1 if man else 4.32))/.95)
    width=(.23 if man else .287)*(1.-.51*outer)
    lane=np.clip((old[:,0,2]-guide(a))/width,-1.18,1.18)
    # Medial shafts fan upright. Mid-brow tips gather into an arch, then
    # turn with the orbital rim at the temple. Keep Brine's scar clear.
    a=a-root*(rng.uniform(.008,.118 if man else .059,n)+.028*lane)
    length=rng.uniform(.35,.67,n)*(1.-.28*outer)
    theta=root*rng.uniform(.71,1.32,n)-lane*.34+rng.uniform(-.22,.22,n)
    dx=length*np.cos(theta)
    dh=length*np.sin(theta)
    if man:
        dx*=(1.-.31*outer)
        dx=np.where((side>0)&(a<3.61),np.minimum(dx,3.592-a),dx)
    f=np.array([0,.23,.52,.79,1.])[None,:]
    u=a[:,None]+dx[:,None]*f
    start=width*lane*(1.-.19*root)-.16*root+.013*outer
    if not man:start-=.036*(1.-outer)
    h=guide(u)+start[:,None]+dh[:,None]*f+rng.uniform(-.037,.083,(n,1))*np.sin(np.pi*f)
    xx=side[:,None]*u
    depth=q[H].mean(axis=2)[:,:,1].copy()
    for i in range(n):
        for j in range(5):
            hit=tree.ray_cast((xx[i,j],-22.,h[i,j]),(0,1,0))[0]
            if hit is not None and abs(hit.y-depth[i,j])<(.63 if man else 1.15):depth[i,j]=hit.y
    # Avoid reproducing a sharp fold in the scan as a kink in each hair.
    for _ in range(3):
        depth[:,1:-1]=np.minimum(depth[:,1:-1]+.014,.28*depth[:,:-2]+.44*depth[:,1:-1]+.28*depth[:,2:])
    depth+=.019*(1.-f)**5-rng.uniform(.047,.104,(n,1))*np.sin(2.33*f)
    if not man:depth+=.19*smooth((u-5.55)/.32)
    tangent=np.gradient(xx,axis=1),np.gradient(h,axis=1)
    norm=np.maximum(.00001,np.hypot(*tangent))
    perp=np.stack([-tangent[1]/norm,np.zeros_like(norm),tangent[0]/norm],axis=2)
    across=p[H[:,0,1]]-p[H[:,0,0]]
    winding=np.sign(np.sum(across*perp[:,0],axis=1))
    radius=rng.uniform(.0041,.0077,(n,1))*(1.-.92*f**1.6)
    half=perp*(radius*winding[:,None])[:,:,None]
    path=np.stack([xx,depth,h],axis=2)
    q[H[:,:,0]]=path-half;q[H[:,:,1]]=path+half
    tone=rng.lognormal(-3.5 if man else -3.12,.51,n).clip(.011,.115)
    dye=tone[:,None]*np.array([1,.78,.65] if man else [1,.451,.322])
    glint=rng.random(n)<(.085 if man else .099)
    dye[glint]+=rng.uniform(.038,.129,(glint.sum(),1))*np.array([1,.94,.89] if man else [1,.69,.48])
    tint=dye[:,None,:]*(.56+.66*np.sin(f*2.16))[:,:,None]
    colors[H,:3]=tint[:,:,None,:]
    d=q-p
    assert np.isfinite(d).all() and abs(d).max()<1.55
    assert not d[(tag!=0)&(tag!=m.materials.find('Brow'))].any()
    assert not d[tag==0].any() if man else not d[p[:,2]<165.61].any()
    for k in m.shape_keys.key_blocks:k.data.foreach_set('co',(read(k)+d).ravel())
    m.vertices.foreach_set('co',q.ravel());vc.data.foreach_set('color',colors.ravel());m.update()
    return dict(shafts=n,glints=int(glint.sum()),backing=len(patch),max_shift=float(abs(d).max()))
def setup(face,ed):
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
    scene.world=bpy.data.worlds.new('Sienna');scene.world.color=(.165,.165,.165)
    scene.render.engine='CYCLES';scene.cycles.samples=3;scene.cycles.use_denoising=True
    scene.render.resolution_x=1024;scene.render.resolution_y=240;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    keys=face.data.shape_keys.key_blocks
    return scene,keys,cam,target

def render(context,ed,label,angle=0,values=None):
    sc,keys,cam,target=context
    cam.location=target+V((55*sin(angle*pi/180),-55*cos(angle*pi/180),1.2))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    for k in keys:k.value=(values or {}).get(k.name,0.)
    sc.render.filepath=str(PREVIEW/(ed+label+'.png'))
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    PREVIEW.mkdir(parents=True,exist_ok=True)
    for ed in ('Marl','Brine'):
        if any(k in sys.argv for k in ('Brine','Marl')) and ed not in sys.argv:continue
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Patina'/ed/'Sculpt.blend'),load_ui=False)
        face=bpy.data.objects['SK_Rigger_Patina']
        ctx=setup(face,ed)
        test=dict(BrowL=.82,BrowR=.74,KnitL=.32,KnitR=.28)
        if 'full' in sys.argv:
            render(ctx,ed,'Before')
            render(ctx,ed,'BeforeLift',0,test)
            render(ctx,ed,'BeforeSide',46)
        print('brows',ed,install(face,face.parent,ed),flush=True)
        render(ctx,ed,'After')
        render(ctx,ed,'Lift',0,test)
        render(ctx,ed,'Side',46)

