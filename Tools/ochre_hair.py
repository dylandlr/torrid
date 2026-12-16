"""Ochre comb for the existing Sienna head assets, rest space centimeters.
Blender 5.3 -b --factory-startup -P Tools/ochre_hair.py -- [--proof] [Brine Marl]
"""
import bpy,sys
import numpy as np
from pathlib import Path
from mathutils import Vector as V
R=Path(__file__).resolve().parents[1]
OUT=R/'Saved/Ochre/Hair'
sys.path.insert(0,str(R/'Tools'))
from sienna_groom import batches,read,smooth
from silk_hair import sample

C=np.array([0.,.55,166.5])
pi=np.pi
rad=pi/180.
def length(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/np.maximum(1.e-10,length(x)[...,None])
def polar(d):
    return np.arctan2(d[...,0],-d[...,1])/rad,np.arctan2(d[...,2],length(d[...,:2]))/rad
def direction(a,e):
    a,e=a*rad,e*rad
    return np.stack((np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)),axis=-1)
class Scalp:
    """Sample low frequencies of the hair mass, not individual ridges."""
    def __init__(self,mesh):
        self.tree,_=sample(mesh)
        a,e=np.meshgrid(np.arange(-180,180,2),np.arange(0,91,2))
        grid=np.empty(a.shape)
        for i,d in enumerate(direction(a,e).reshape(-1,3)):
            hit,_,_,dist=self.tree.ray_cast(V(C+d*24),V(-d))
            grid.flat[i]=24-dist if hit is not None else 10.
        for _ in range(6):
            grid=.5*grid+.25*(np.roll(grid,1,1)+np.roll(grid,-1,1))
            b=np.pad(grid,((1,1),(0,0)),mode='edge')
            grid=.5*grid+.25*(b[:-2]+b[2:])
        self.grid=grid
    def radius(self,d):
        a,e=polar(d)
        x=(a+180.)*.5;y=np.clip(e*.5,0,44.999)
        i=x.astype(int);j=y.astype(int);s=x-i;t=y-j
        i%=180;k=(i+1)%180
        g=self.grid
        return (g[j,i]*(1-s)+g[j,k]*s)*(1-t)+(g[j+1,i]*(1-s)+g[j+1,k]*s)*t
    def point(self,d,h):
        return C+d*(self.radius(d)+h)[...,None]

def ribbon(path,width,twist):
    tangent=unit(np.gradient(path,axis=1))
    side=unit(np.cross(tangent,path-C))
    v=side*np.cos(twist)[...,None]+np.cross(tangent,side)*np.sin(twist)[...,None]
    return path[:,:,None,:]+v[:,:,None,:]*width[:,:,None,None]*np.array([-.5,.5])[None,None,:,None]

def tuck(mesh,co,scalp,man):
    # Restrict the adjustment of the original shell to dark dyed hair.
    # No forehead, eyebrow, eyelash, ear or lower-face vertex is eligible.
    tri=read(mesh.polygons,'vertices',3,'i')
    slots=read(mesh.polygons,'material_index',1,'i').ravel()
    material=mesh.materials['Head']
    tex=next(n.image for n in material.node_tree.nodes if n.type=='TEX_IMAGE' and n.image.colorspace_settings.name=='sRGB')
    w,h=tex.size
    pixels=np.empty((h,w,4),'f');tex.pixels.foreach_get(pixels.ravel())
    uv=read(mesh.uv_layers.active.data,'uv',2).reshape(-1,3,2)
    changed={}
    for name in ('Head','Groom','Silk'):
        mask=slots==mesh.materials.find(name)
        ids=np.unique(tri[mask])
        xyz=co[ids].astype('d')
        x,y,z=xyz.T
        d=xyz-C
        a,e=polar(d)
        if man:
            # Ease sharp tips behind the smooth leading wave and compact
            # the heavy right hook where it crosses the swept-back locks.
            hook=np.exp(-((x-5.33)/3.46)**6-((z-172.88)/2.88)**6)*smooth((-y-.81)/2.4)
            front=smooth((z-171.72)/2.09)*smooth((3.-y)/2.42)
            strength=np.maximum(front,hook*smooth((z-170.63)/.7))
            depth=.13+hook*.57
        else:
            strip=np.arctan2(x,z-166.5)
            band=np.exp(-((y+5.3-1.4*np.abs(np.sin(strip)))/2.08)**4)
            strength=band*smooth((z-167.75)/2.62)
            depth=.08
        if name=='Head':
            u,v=uv[mask].reshape(-1,2).T
            colors=pixels[(v*h).astype(int)%h,(u*w).astype(int)%w,:3]
            dark=np.zeros(len(co),bool)
            dark[tri[mask].ravel()]=(colors[:,0]<.37)&(colors[:,1]<.31)
            hair=dark[ids]|(z>172.89)
            if man:hair|=(x>5.29)&(z>171.14)&(length(d)>9.42)&(y<0)
            strength*=hair
        # Soft clipping avoids collapsing surface triangles onto each other.
        excess=length(d)-scalp.radius(d)+depth
        pull=(.055*np.logaddexp(0.,excess/.055))*.96
        if name!='Head':pull+=.11
        use=strength>.008
        co[ids[use]]=xyz[use]-unit(d[use])*(strength[use]*pull[use])[:,None]
        changed[name]=int(use.sum())
    return changed

# Control paths in azimuth/elevation. Right-hand waves crest high, turn
# down over the temple and curl back. The left bank breaks more steeply.
RIGHT=np.array([
 [[0,29],[-4,43],[-2,56],[15,69],[53,76],[100,76]],
 [[8,32],[12,42],[23,53],[44,62],[80,63],[109,57]],
 [[17,35],[23,43],[36,49],[55,52],[79,46],[108,46]],
 [[26,36],[33,41],[46,44],[61,40],[79,35],[103,39]],
 [[35,34],[41,38],[53,38],[65,32],[79,27],[99,32]],
 [[44,31],[48,34],[57,33],[69,27],[84,22],[102,25]]],float)
LEFT=np.array([
 [[0,29],[-3,43],[.1,56],[17,69],[60,76],[105,76]],
 [[-8,32],[-14,41],[-17,55],[-10,70],[-13,83],[-98,87]],
 [[-17,34],[-27,41],[-30,51],[-35,62],[-74,65],[-106,59]],
 [[-26,34],[-33,39],[-45,46],[-61,45],[-78,38],[-103,42]],
 [[-35,34],[-44,38],[-58,40],[-71,34],[-83,31],[-100,32]],
 [[-44,31],[-52,35],[-60,34],[-68,29],[-83,25],[-105,25]]],float)

def brine(co,c,ix,t,scalp,rng):
    n=len(ix)
    assert n==2210
    # The Patina file stores each half as 23 frontal groups of 31 followed
    # by 14 shorter groups of 28. Use the latter to fill behind the crests.
    signed=np.arange(n)//1105
    j=np.arange(n)%1105
    front=j<713
    k=np.where(front,j//31,(j-713)//28)
    section=np.where(front,(k+.5)/23,(k+.5)/14)
    spread=rng.uniform(-.49,.49,n)
    u=(section+spread/np.where(front,23.,14.))*5.
    l=np.minimum(u.astype(int),4)
    f=u-l
    skeleton=np.stack([LEFT,RIGHT])
    knots=skeleton[signed,l]*(1-f[:,None,None])+skeleton[signed,l+1]*f[:,None,None]
    yoke=co[ix[:,0]].mean(1)
    a,e=polar(yoke-C)
    knots[front,0,0]=a[front]
    knots[front,0,1]=e[front]
    phase=rng.uniform(0,2*pi,(n,1))
    s=np.where(front[:,None],0.,.185)+t*rng.uniform(.75,.955,(n,1))*np.where(front[:,None],1.,.915)
    controls=np.concatenate((2*knots[:,:1]-knots[:,1:2],knots,2*knots[:,-1:]-knots[:,-2:-1]),axis=1)
    index=np.clip((5*s).astype(int),0,4)
    v=(s*5-index)[...,None]
    p,q,r,h=(controls[np.arange(n)[:,None],index+m] for m in range(4))
    angles=q+.5*v*((r-p)+v*((2*p-5*q+4*r-h)+v*(3*(q-r)+h-p)))
    angles[:,:,1]+=(.95*np.sin(phase+t*4.64)+1.57*np.sin(k[:,None]*1.23+t*2.28))*np.sin(pi*t)
    d=direction(angles[:,:,0],angles[:,:,1])
    # Give each bunch a rounded section. Centers lift above the valleys,
    # individual fibers approaching and leaving the shell at different phases.
    crown=.41+.14*np.sin(pi*u*1.84)+.085*np.cos(u*7.61)
    rise=crown[:,None]*np.sin(t*pi)**.7+rng.uniform(.035,.21,(n,1))
    rise+=.064*np.cos(phase+t*5.68)
    rise+=.13*signed[:,None]*np.sin(pi*t)
    rise-=.56*(1.-smooth(t/.21))*(~front)[:,None]+.54*smooth((t-.77)/.23)
    path=scalp.point(d,rise)
    path[front,0]=yoke[front]
    for _ in range(2):
        path[:,1:-1]=.22*path[:,:-2]+.56*path[:,1:-1]+.22*path[:,2:]
    width=rng.uniform(.023,.045,(n,1))*(.43+.57*smooth(t/.17))*(1.-.87*t**2.)
    twist=rng.uniform(-.69,.69,(n,1))+.27*np.sin(phase+t*5.4)
    co[ix]=ribbon(path,width,twist)
    return int(n)

def part(co,c,ix,t,scalp,rng):
    # Wrap narrow, offset strips around the actual scan to reveal the
    # warm scalp between roots. Taper and darken toward the first crossover.
    p=co[ix[:,0]].mean(1)
    select=np.argsort(abs(p[:,0])+abs(p[:,2]-173.7)*.21)[:24]
    ids=ix[select];u=t[select]
    offsets=np.linspace(-1.,1.,len(select))[:,None]
    e=27.71+20.15*u+rng.uniform(-.31,.31,u.shape)
    half=(.117-.063*u)*(1.-.86*smooth((u-.77)/.23))
    x=offsets*half+.022*np.sin(u*11.2)+.008*np.sin(u*24.1)
    points=np.zeros((*u.shape,3))
    for i,j in np.ndindex(u.shape):
        angle=e[i,j]*rad
        d=V((0,-np.cos(angle),np.sin(angle)))
        at=V(C)+d*24;at.x=x[i,j]
        q,_,_,_=scalp.tree.ray_cast(at,-d)
        points[i,j]=q+d*(.042-.029*abs(offsets[i,0])-.079*(1.-smooth(u[i,j]*11)))
    width=half*.162
    co[ids]=ribbon(points,width,np.zeros_like(u))
    edge=1.-.84*smooth((np.abs(offsets)-.23)/.77)
    diffuse=edge*(1.-.49*u)*rng.uniform(.86,1.09,u.shape)
    c[ids,:3]=(diffuse[:,:,None]*np.array([.315,.126,.071]))[:,:,None,:]
    return len(select)

def regrowth(co,c,ix,t,scalp,rng):
    # Feather both banks along the exposed part with individually rooted
    # fine hairs. Their first few millimeters break up the straight line.
    old=co[ix[:,0,0]]
    sel=np.argsort(np.abs(old[:,0]))[:308]
    ids=ix[sel];u=t[sel]
    side=np.where(np.arange(len(sel))%2==0,-1.,1.)[:,None]
    u0=rng.uniform(.012,.99,(len(sel),1))
    e=27.71+20.15*u0
    d=direction(e*0,e)
    roots=[]
    for i in range(len(sel)):
        ray=V(d[i,0])
        v=V(C)+ray*24
        v.x=(.117-.063*u0[i,0])*side[i,0]*rng.uniform(.45,1.51)+.022*np.sin(11.2*u0[i,0])
        q,_,_,_=scalp.tree.ray_cast(v,-ray)
        roots.append(q)
    a0,e0=polar(np.array(roots)-C)
    a=a0[:,None]+side*u*rng.uniform(5.8,18.1,(len(sel),1))
    e=e0[:,None]+rng.uniform(2.46,7.42,(len(sel),1))*np.sin(1.93*u)
    path=scalp.point(direction(a,e),.086+.124*np.sin(pi*u))
    path[:,0]=roots
    path[:,1]=path[:,1]*.54+path[:,0]*.28+path[:,2]*.18
    width=rng.uniform(.013,.024,(len(sel),1))*(.69+.31*np.sin(u*pi))*(1.-.71*u*u)
    co[ids]=ribbon(path,width,.27*side)
    return len(sel)

def temple(co,c,ix,t,scalp,rng):
    # Fill the once exposed underside of the hook with a gentler sweep.
    current=co[ix]
    n=len(ix)
    side=np.where(np.arange(n)<304,-1.,1.)[:,None]
    frac=((np.arange(n)%304)+rng.uniform(.01,.99,n))[:,None]/304.
    a0=side*(54.-13.4*frac+rng.uniform(-1.45,1.45,(n,1)))
    e0=4.+28.2*frac+rng.uniform(-.91,.91,(n,1))
    a=a0+t*rng.uniform(36.,58.,(n,1))*side
    e=e0+(9.8-13.*frac)*t+(3.06+2.7*frac)*np.sin(t*3.96)+rng.uniform(-.52,.52,(n,1))
    height=.11+.31*np.sin(t*pi)+rng.uniform(-.103,.145,(n,1))-.15*smooth((t-.74)/.26)
    height+=.21*frac**3
    path=scalp.point(direction(a,e),height)
    path[:,0]=current[:,0].mean(1)
    for _ in range(2):path[:,1:-1]=.23*path[:,:-2]+.54*path[:,1:-1]+.23*path[:,2:]
    width=rng.uniform(.016,.031,(n,1))*(1.-.87*t*t)
    coiled=rng.uniform(0.,2*pi,(n,1))
    path[:,:,2]+=.071*np.sin(coiled+5.38*t)*np.sin(t*pi)
    co[ix]=ribbon(path,width,rng.uniform(-.57,.57,(n,1)))
    return n

def marl(co,c,ix,t,scalp,rng):
    # Stagger the three plies by a third of a turn. The outermost strand
    # changes at each crossing, alternating over and under the others.
    n=len(ix);assert n==1328
    pos=np.arange(n)%664
    ids=ix[pos>=304];u=t[pos>=304]
    m=len(ids);assert m==720
    segment=np.arange(m)//30
    ply=segment%3
    section=segment//3
    side=((np.arange(m)%30)/29.-.5)[:,None]
    phase=.75*pi+(section[:,None]+u*1.028-.014)*pi
    skew=.14*np.sin(.23*section[:,None]+u*3.4)
    theta=(phase-.75*pi-ply[:,None]*2*pi/3.-3.33*pi)*.131
    theta+=rng.uniform(-.005,.005,(m,1))
    forward=.596+.029*np.cos(theta*2.)
    d=unit(np.stack((np.sin(theta),-forward,np.cos(theta)),axis=-1))
    cross=unit(np.cross(d,np.gradient(d,axis=1)))
    b=side+.028*np.sin(u*5.+section[:,None])
    across=.805*np.sin(phase)+b*1.18
    d=unit(d+cross*(across/11.)[...,None])
    relief=.536+.271*np.sin(2.*phase)-.266*(2.*b)**2
    relief+=rng.uniform(-.044,.044,(m,1))
    relief-=1.44*(1.-smooth((1.49-np.abs(theta))/.49))
    path=scalp.point(d,relief)
    for _ in range(2):path[:,1:-1]=.2*path[:,:-2]+.6*path[:,1:-1]+.2*path[:,2:]
    w=rng.uniform(.048,.067,(m,1))*(.77+.23*np.sin(u*pi))
    w*=.63+.37*np.sin(u*pi)**.45
    w*=.32+.68*smooth((1.32-np.abs(theta))/.28)
    co[ids]=ribbon(path,w,skew+.47*b+rng.uniform(-.38,.38,(m,1)))
    # Keep the inherited copper lights, with darker edges and roots at
    # the buried crossover. The color is linear, ready for FBX encoding.
    values=c[ids,:3]
    dye=np.maximum(values.max(axis=(1,2)),np.array([.055,.014,.008]))
    shade=(1.17-.61*(2*b)**2)*(.72+.32*np.sin(2*phase))
    shade*=.41+.59*smooth((1.31-np.abs(theta))/.25)
    c[ids,:3]=(dye[:,None,:]*shade[:,:,None])[:,:,None,:]
    return int(m)

def install(face,rig,ed):
    assert face.parent==rig and ed in ('Brine','Marl')
    mesh=face.data
    keys=mesh.shape_keys.key_blocks
    assert len(keys)==39 and mesh.has_custom_normals and face.active_shape_key_index==0
    basis=read(keys[0].data);co=basis.copy()
    c=read(mesh.color_attributes['Base'].data,'color',4)
    scalp=Scalp(mesh)
    man=ed=='Brine'
    rng=np.random.default_rng(57091 if man else 50189)
    info={'tucked':tuck(mesh,co,scalp,man)}
    for ix,t in batches(mesh,'Silk'):
        if man and t.shape[1]==11:
            info['temple']=temple(co,c,ix,t,scalp,np.random.default_rng(528))
        if not man and t.shape[1]==7:
            info['regrowth']=regrowth(co,c,ix,t,scalp,np.random.default_rng(17323))
        if man and t.shape[1]==15:
            info['waves']=brine(co,c,ix,t,scalp,rng)
        if not man and t.shape[1]==11:
            info['plait']=marl(co,c,ix,t,scalp,rng)
        if not man and t.shape[1]==15:
            info['part']=part(co,c,ix,t,scalp,rng)
    moved=np.any(co!=basis,axis=1)
    delta=co[moved]-basis[moved]
    for key in keys:
        xyz=read(key.data)
        xyz[moved]+=delta
        key.data.foreach_set('co',xyz.ravel())
    mesh.vertices.foreach_set('co',read(keys[0].data).ravel())
    mesh.color_attributes['Base'].data.foreach_set('color',c.ravel())
    mesh.update()
    info.update(vertices=int(moved.sum()),added_triangles=0)
    return info

def test(ed,proof):
    bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Player/Sienna'/ed/'Sculpt.blend'),load_ui=False)
    face=bpy.data.objects['SK_Rigger_Sienna'];rig=face.parent
    rig.data.pose_position='REST'
    m=face.data;keys=m.shape_keys.key_blocks
    for key in keys:key.value=0.
    sc=bpy.context.scene
    for ob in list(sc.objects):
        if ob.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.type=='MESH':ob.hide_render=ob!=face
    face.hide_set(False);face.hide_render=False
    target=V((0,-6,165))
    def aim(ob):ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(0,-82,169))
    cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO'
    for off,power,size,tint in [((-35,-61,35),61300,31,(1,.92,.81)),((31,-52,2),24100,45,(.74,.86,1)),((14,32,31),24400,27,(1,.91,.81))]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;light.data.color=tint;aim(light)
    sc.world=bpy.data.worlds.new('OchreHair');sc.world.color=(.19,.19,.19)
    sc.render.engine='CYCLES';sc.cycles.samples=4;sc.cycles.use_denoising=True;sc.cycles.device='CPU'
    sc.cycles.max_bounces=3;sc.render.resolution_x=980;sc.render.resolution_y=644;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    tri=read(m.polygons,'vertices',3,'i')
    slots=read(m.polygons,'material_index',1,'i').ravel()
    scalp=tri[slots==m.materials.find('Silk')]
    def render(tag):
        # Recreate the FBX sRGB transfer in
        # this temporary Cycles scene. These changes are never exported.
        values=m.color_attributes['Base'].data
        colors=read(values,'color',4)
        vis=colors.copy()
        for ids in (np.unique(scalp),):
            linear=colors[ids,:3].astype(float)
            srgb=np.where(linear<=.0031308,linear*12.92,1.055*linear**(1/2.4)-.055)
            dye=(np.round(srgb*255.)/255.)**2.2
            vis[ids,:3]=dye
        values.foreach_set('color',vis.ravel());m.update()
        nonlocal target
        for view in ('Front','Profile'):
            target=V((0,-3,172.1))
            cam.location=(0,-82,177.) if view=='Front' else (54,-56,189.)
            cam.data.ortho_scale=22.2 if view=='Front' else 24.
            aim(cam);bpy.context.view_layer.update()
            sc.render.filepath=str(OUT/(ed+view+tag+'.png'))
            bpy.ops.render.render(write_still=True)
        values.foreach_set('color',colors.ravel());m.update()
    if proof:render('Before')
    old=read(keys[0].data)
    before=[read(k.data) for k in keys]
    slots_before=list(m.materials.keys())
    colors=read(m.color_attributes['Base'].data,'color',4)
    info=install(face,rig,ed)
    now=read(keys[0].data)
    permitted=np.isin(slots,[m.materials.find(n) for n in ('Silk','Head','Groom')])
    protected=np.unique(tri[~permitted])
    mask=np.any(now!=old,axis=1)
    assert np.array_equal(now[protected],old[protected])
    assert np.array_equal(now,read(m.vertices))
    assert slots_before==list(m.materials.keys()) and m.has_custom_normals
    assert np.array_equal(tri,read(m.polygons,'vertices',3,'i'))
    assert np.array_equal(slots,read(m.polygons,'material_index',1,'i').ravel())
    head=np.unique(tri[slots==m.materials.find('Head')])
    assert np.all(old[head[mask[head]],2]>167.7)
    off=now-old
    peak=0.
    for i,k in enumerate(keys):
        xyz=read(k.data)
        assert np.array_equal(xyz[~mask],before[i][~mask])
        peak=max(peak,float(np.max(np.abs((xyz-before[i])-off))))
    assert peak<.00003,peak
    color=read(m.color_attributes['Base'].data,'color',4)
    assert np.array_equal(colors[protected],color[protected]) and np.isfinite(color).all()
    changed=tri[mask[tri].any(axis=1)]
    a,b,c=now[changed].transpose(1,0,2)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    print('OCHRE CHECK',ed,info,'min z',old[mask,2].min(),'max morph error',peak,'min area',area.min(),flush=True)
    assert np.min(area)>1.e-9
    render('After')

if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    for ed in [e for e in sys.argv if e in ('Brine','Marl')] or ['Brine','Marl']:
        test(ed,'--proof' in sys.argv)

