"""Directional scalp microgroom. Rest centimetres, double-sided linear Silk pigment."""
from pathlib import Path
from math import sin,cos,pi,tau,sqrt,exp,atan2,acos
import bpy,bmesh,sys,numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
from random import Random
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
def sample(mesh):
    tex=next(n.image for n in mesh.materials['Head'].node_tree.nodes if n.type=='TEX_IMAGE' and n.image.colorspace_settings.name=='sRGB')
    w,h=tex.size
    pixels=np.empty((h,w,4),'f')
    tex.pixels.foreach_get(pixels.ravel())
    tri=np.empty((len(mesh.polygons),3),'i');mesh.polygons.foreach_get('vertices',tri.ravel())
    mats=np.empty(len(tri),'i');mesh.polygons.foreach_get('material_index',mats)
    uv=np.empty((len(mesh.loops),2),'f');mesh.uv_layers.active.data.foreach_get('uv',uv.ravel())
    co=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',co.ravel())
    select=(mats==0)&(co[tri,2].max(1)>157)
    tri=tri[select];uv=uv.reshape(-1,3,2)[select]
    tree=BVHTree.FromPolygons(co,tri,all_triangles=True)
    def tone(p,i):
        a,b,c=tri[i]
        pos=barycentric_transform(p,V(co[a]),V(co[b]),V(co[c]),*(V(t).to_3d() for t in uv[i]))
        u,v=int(pos.x*w)%w,int(pos.y*h)%h
        return pixels[v,u,:3]
    return tree,tone
def source(ed):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Enamel'/ed/'Sculpt.blend'),load_ui=False)
    return bpy.data.objects['SK_Rigger_Enamel']

def install(face,rig,ed):
    man=ed=='Brine'
    mesh=face.data
    assert rig.data.bones.get('head') and face.active_shape_key_index==0
    assert mesh.has_custom_normals and 'Silk' not in mesh.materials
    begin=len(mesh.vertices);nf=len(mesh.polygons)
    tree,tone=sample(mesh)
    mat=bpy.data.materials.new('Silk');assert mat.name=='Silk'
    mat.use_nodes=True
    g=mat.node_tree;bs=g.nodes.get('Principled BSDF')
    color=g.nodes.new('ShaderNodeVertexColor');color.layer_name='Base'
    color.location=(-350,200);g.links.new(color.outputs['Color'],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.43
    bs.inputs['Specular IOR Level'].default_value=.32
    slot=len(mesh.materials);mesh.materials.append(mat)
    bm=bmesh.new();bm.from_mesh(mesh)
    cl=bm.verts.layers.float_color['Base'];uv=bm.loops.layers.uv.active
    bone=bm.verts.layers.deform.active;head=face.vertex_groups['head'].index
    shapes=list(bm.verts.layers.shape.values());assert len(shapes)==39
    rng=Random(95641 if man else 27054);r=rng.uniform
    center=V((0,.55,166.5))
    stats=Counter()
    def hair(p,i):
        if p is None:return False
        red,green,blue=tone(p,i)
        if man:return (red<.30 and red-green<.085) or (abs(red-green)<.048 and red<.58)
        return red<.341 and green<.15
    def hor(a,z):
        rad=V((sin(a),-cos(a),0))
        p,_,i,_=tree.ray_cast(V((0,.55,z))+rad*24,-rad)
        return p,i
    # Locate the actual painted roots using the baked head texture. Fit
    # the front crest and the temporal hairline on different ray families.
    def trace(a,man):
        deg=abs(a)*180/pi
        lowest=float(np.interp(deg,[0,27,35,40,44],[169.4,169.7,169.1,167.1,166.1]))
        for z in np.arange(lowest,174.5,.087):
            p,i=hor(a,z)
            if hair(p,i) and hair(*hor(a,z+.143)):
                return z
        return np.nan
    def temporal(s,z):
        begin=np.interp(z,[163,164,165,166,167,169,171],[58,55,48,44,42,33,28])
        for a in np.arange(begin,81,.61):
            if hair(*hor(s*a*pi/180,z)) and hair(*hor(s*(a+1.1)*pi/180,z)):
                return a*pi/180
        return np.nan
    def smooth(ys):
        a=np.asarray(ys,float)
        return np.array([np.nanmedian(a[max(0,i-3):i+4]) if np.isfinite(a[max(0,i-3):i+4]).any() else np.nan for i in range(len(a))])
    def emit(kind,p,L,count,flow,lift,width,amount=1.0):
        if p is None:return
        radial=(p-center).normalized()
        slope=flow-radial*flow.dot(radial)
        if slope.length<.22:return
        slope.normalize()
        tangent=radial.cross(slope)
        # Per-lock wave frequency and tangent jitter let the strands follow
        # existing braided channels without laying a wire grid over them.
        wav=r(.032,.104)*amount
        phase=r(-pi,pi)
        bend=r(-.078,.078)*amount
        curl=sin(.72*p.z+.48*p.y+.84*abs(p.x))*.09
        stations=[];normals=[]
        for j in range(count):
            t=j/(count-1)
            lateral=(bend+curl*t)*L*t+wav*(sin(4.85*t+phase)-sin(phase))
            direction=(p-center+slope*(L*t)+tangent*lateral).normalized()
            q,_,i,_=tree.ray_cast(center+direction*24,-direction)
            if q is None or (q-p).length>1.65*L+.33:return
            if j==0:q=p
            if j>0 and (q-stations[-1]).length>1.91*L/(count-1)+.53:return
            stations.append(q);normals.append(direction)
        for _ in range(2):
            stations=[stations[0]]+[.20*a+.6*b+.2*c for a,b,c in zip(stations,stations[1:],stations[2:])]+[stations[-1]]
        if man:
            silver=r(0,1)<dict(temple=.132,fringe=.013,forelock=.042,crown=.047,back=.036)[kind]
            rgb=(V((.97,1.,1.04))*r(.114,.286) if silver else V((.86,.81,.824))*r(.009,.064))
        else:
            rgb=V((1.,r(.222,.322),r(.150,.232)))*r(.029,.106)
        angle=r(-.67,.67)
        layers=[]
        for j,(q,normal) in enumerate(zip(stations,normals)):
            t=j/(count-1)
            axis=(stations[min(j+1,count-1)]-stations[max(j-1,0)]).normalized()
            side=axis.cross(normal).normalized()
            if side.length<.6:return
            if j and side.dot(last)<0.:side=-side
            last=side
            twist=angle+.14*sin(5.42*t+phase)
            side=side*cos(twist)+axis.cross(side)*sin(twist)
            depth=lift*(sin(pi*.831*t)**.75+.18*t)-.024*(1.-t)
            pos=q+normal*depth
            if j and (layers[-1][0]-pos).length<.018:return
            layers.append((pos,side,t))
        prev=None
        for pos,side,t in layers:
            row=[]
            pigment=rgb*(.59+.54*sin(t*2.36))
            for sign in (-1,1):
                v=bm.verts.new(pos+side*(sign*.5*width*(1.-.86*t**1.5)))
                v[bone][head]=1.;v[cl]=(*pigment,1.)
                for k in shapes:v[k]=v.co
                row.append((v,(.5+.49*sign,t)))
            if prev:
                for items in ((prev[0],prev[1],row[1]),(prev[0],row[1],row[0])):
                    f=bm.faces.new([a for a,b in items])
                    f.material_index=slot;f.smooth=True
                    for loop,item in zip(f.loops,items):loop[uv].uv=item[1]
            prev=row
        stats[kind]+=1
    angles=np.linspace(-.758,.758,267)
    edge=smooth([trace(a,man) for a in angles])
    # Break the hard painted edge with tapering short growth and longer
    # feathers. Marl keeps a small centre part, Brine a shallow widow's peak.
    for i in range(1780):
        a=r(angles[0],angles[-1])
        crest=np.interp(a,angles,edge)
        if not np.isfinite(crest):continue
        short=i<880
        delta=r(-.38,.115) if short else r(-.098,.64)
        if abs(a)<.028 and not man:a+=.022*np.sign(a)
        p,idx=hor(a,crest+delta+.077*sin(47*a))
        if p is None or p.z<166.48 or (p.z<169.1 and abs(p.x)<5.4):continue
        s=-1 if a<0 else 1
        flow=V((s*(.39+.29*sin(5.5*a))+.17,1.,1.36-.93*abs(a))) if man else V((s*1.35,.92,.54+.12*cos(a*7)))
        L=r(.48,1.69) if short else r(2.5,4.78) if man else r(1.62,3.02)
        emit('fringe' if short else 'forelock',p,L,5 if short else 8,flow,
             r(.061,.177) if short else r(.134,.34),r(.008,.016) if short else r(.012,.025))
    for sign in (-1,1):
        zs=np.linspace(163.84 if man else 164.55,170.56,153)
        sides=smooth([temporal(sign,z) for z in zs])
        for i in range(758):
            z=r(zs[0],zs[-1])
            a=np.interp(z,zs,sides)
            if not np.isfinite(a):continue
            leading=i<337
            a+=r(-.044,.039) if leading else r(.019,.35)
            p,idx=hor(sign*a,z)
            if p is None or abs(p.x)<5.47 or (p.y>-.9 and z<166):continue
            if z<165.4 and p.y>-2.21:continue
            if z<165.7 and not leading:continue
            L=r(.48,1.57) if leading else r(1.46,3.08)
            flow=V((sign*.17,1.,(.345 if man else -.13)+.211*sin(z*2.94)))
            if z<166.31:L*=.57;flow.z=max(.42,flow.z)
            emit('temple',p,L,6,flow,r(.06,.218),r(.008,.019))
    # Sample the upper dome and nape. The braided crown is dressed with
    # alternating left and right diagonal comb strokes about its long axis.
    for i in range(3540):
        a=r(-pi,pi);h=r(.09,1.)
        if i<1410:a=r(-1.49,1.49);h=r(.562,1.)
        back=i>=2950
        if back:a=r(1.88,4.39);h=r(-.65,.34)
        d=V((sin(a)*sqrt(1-h*h),-cos(a)*sqrt(1-h*h),h))
        p,n,idx,_=tree.ray_cast(center+d*24,-d)
        if not hair(p,idx):continue
        x,y,z=p;s=-1 if x<0 else 1
        if z<164 and y<2.8 or z<169.5 and y<0 and abs(x)<5.51:continue
        if back:
            flow=V((-.106*x,.04,-1.19));L=r(1.11,2.73)
        elif man:
            flow=V((s*.29+.23,1.21,.87 if y<0 else -.977))
            L=r(2.25,5.05)
        else:
            # Travel diagonally around each twist, guiding with the actual
            # ridge normal where it differs from the head's radial direction.
            across=V((s*.74,1.02,.33)) if y<0 else V((-s*.35,1.03,-.94))
            twist=np.clip(n.dot(across),-.5,.5)
            flow=across-d.cross(across)*(.98*twist+.38*sin(.79*x+.57*y))
            L=r(.89,2.09)
        fly=r(0,1)<.059
        lift=r(.088,.244) if man else r(.057,.174)
        emit('back' if back else 'crown',p,L,6 if back else 8,flow,
             lift*(1.98 if fly else 1.),r(.007,.012) if fly else r(.012,.026),1.65 if fly else .78)
    if man:
        # The high crest curls forward over the scalp. Start wisps just
        # outside its projected edge and arc them up onto the rising wave.
        for _ in range(1550):
            a=r(-.725,.725)
            z=np.interp(a,angles,edge)-r(.205,.693)
            if not np.isfinite(z) or z<169.05:continue
            p,idx=hor(a,z)
            if p is None:continue
            s=-1 if a<0 else 1
            flow=V((s*r(.19,.69)+.15,.70,1.82))
            emit('fringe',p,r(1.12,2.24),6,flow,r(.11,.247),r(.009,.017),.56)
    else:
        # Dress individual high points of the plait. Rotate along the local
        # braid tangent, avoiding long straight hairs between adjacent ridges.
        for _ in range(1110):
            a=r(-1.84,1.84);h=r(.31,1.)
            d=V((sin(a)*sqrt(1-h*h),-cos(a)*sqrt(1-h*h),h))
            p,n,idx,_=tree.ray_cast(center+d*24,-d)
            if not hair(p,idx) or abs(p.x)<.37 or n.dot(d)<.53:continue
            s=-1 if p.x<0 else 1
            along=V((s*.55,1.,-.63))
            tangent=along-d*along.dot(d)
            if tangent.length<.18:continue
            tangent.normalize()
            twist=d.cross(tangent)
            winding=.39*sin(2.43*p.y-1.73*abs(p.x))+.38*twist.dot(n)
            emit('crown',p,r(.72,1.49),6,tangent+twist*winding,r(.04,.144),r(.009,.017),.44)
    bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    assert mesh.has_custom_normals and 60000<len(mesh.vertices)-begin<=100000
    return dict(stats,vertices=len(mesh.vertices)-begin,triangles=len(mesh.polygons)-nf)

def test(ed):
    ob=source(ed);rig=ob.parent;mesh=ob.data;sc=bpy.context.scene
    rig.data.pose_position='REST'
    nv=len(mesh.vertices);nl=len(mesh.loops)
    def coords(k):
        xyz=np.empty((len(k.data),3),'f');k.data.foreach_get('co',xyz.ravel());return xyz
    def normals():
        n=np.empty((len(mesh.loops),3),'f');mesh.corner_normals.foreach_get('vector',n.ravel());return n
    old=[hash(coords(k).tobytes()) for k in mesh.shape_keys.key_blocks]
    ns=normals()
    stats=install(ob,rig,ed)
    basis=coords(mesh.shape_keys.key_blocks[0])[nv:]
    for i,k in enumerate(mesh.shape_keys.key_blocks):
        p=coords(k)
        assert hash(p[:nv].tobytes())==old[i] and np.array_equal(p[nv:],basis)
    delta=np.linalg.norm(ns-normals()[:nl],axis=1)
    assert all(len(v.groups)==1 and v.groups[0].group==ob.vertex_groups['head'].index for v in list(mesh.vertices)[nv:])
    print('SILK',ed,stats,'normals',np.percentile(delta,[50,99,100]),flush=True)
    for other in list(sc.objects):
        if other.type in ('LIGHT','CAMERA'):bpy.data.objects.remove(other,do_unlink=True)
        elif other.type=='MESH':other.hide_render=other!=ob
    ob.hide_set(False);ob.hide_render=False
    target=V((0,-3,172))
    def aim(o):o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(0,-85,181))
    cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=23.5;aim(cam)
    for off,power,size,tint in [((-39,-67,42),74000,38,(1,.9,.8)),((36,-57,24),52000,52,(.76,.89,1)),((15,27,26),47800,25,(1,.91,.81))]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;light.data.color=tint;aim(light)
    sc.world=bpy.data.worlds.new('SilkLab');sc.world.color=(.22,.22,.22)
    sc.render.engine='CYCLES';sc.cycles.samples=4;sc.cycles.use_denoising=True;sc.cycles.transparent_max_bounces=32
    sc.cycles.device='CPU';sc.render.resolution_x=1010;sc.render.resolution_y=650;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    for tag in ('Front','Side'):
        if tag=='Side':
            target=V((0,0,171));cam.location=(-61,-49,193);aim(cam);cam.data.ortho_scale=25
        sc.render.filepath=str(ROOT/'Saved/Silk'/(ed+tag+'.png'))
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':test(sys.argv[-1])

