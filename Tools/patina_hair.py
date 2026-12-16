"""Patina scalp. Lay cohesive long fibers over the existing short Silk groom.
Rest-space centimeters. All new points are rigidly attached to the head bone.
"""
from pathlib import Path
from math import sin,cos,pi
from random import Random
from collections import Counter
import sys,bpy,bmesh,numpy as np
from mathutils import Vector as V
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Tools'))
from silk_hair import sample

def install(face,rig,ed):
    mesh=face.data
    begin=len(mesh.vertices);nf=len(mesh.polygons)
    assert mesh.has_custom_normals and face.active_shape_key_index==0
    assert ed in ('Brine','Marl') and rig.data.bones.get('head')
    man=ed=='Brine'
    tree,tone=sample(mesh)
    slot=mesh.materials.find('Silk')
    assert slot>=0
    bm=bmesh.new();bm.from_mesh(mesh)
    cl=bm.verts.layers.float_color['Base'];uv=bm.loops.layers.uv.active
    bone=bm.verts.layers.deform.active;head=face.vertex_groups['head'].index
    shapes=list(bm.verts.layers.shape.values());assert len(shapes)==39
    rng=Random(7182 if man else 2205);r=rng.uniform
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
    # Locate the painted hairline with paired samples of the baked albedo.
    def trace(a):
        deg=abs(a)*180/pi
        lowest=float(np.interp(deg,[0,27,35,40,44],[169.4,169.7,169.1,167.1,166.1]))
        for z in np.arange(lowest,174.5,.087):
            p,i=hor(a,z)
            if hair(p,i) and hair(*hor(a,z+.143)):
                return z
        return np.nan

    angles=np.linspace(-.79,.79,211)
    raw=[trace(a) for a in angles]
    roots=[np.nanmedian(raw[max(0,i-4):i+5]) for i in range(len(raw))]
    def grow(kind,p,flow,length,bend,depth,count,span,wave=.0):
        if p is None:return
        axis=(p-center).normalized()
        along=(flow-axis*axis.dot(flow)).normalized()
        across=axis.cross(along)
        if across.length<.97:return
        n=6 if kind=='fringe' else 10 if kind in ('braid','side') else 14
        phase=r(-.53,.53)
        for k in range(count):
            # A loose halo around a darker, denser central group. Reproject
            # each root individually and gather the tails into smaller curls.
            outer=r(0,1)<.075
            jitter=r(-1.,1.)
            transverse=span*jitter
            drift=r(-.34,.34) if outer else r(-.14,.14)
            start=span*r(-.53,.53)
            L=length*r(.83,1.17)
            height=depth*(1.-.4*abs(jitter))*r(.7,1.2)*(1.55 if outer else 1)
            stations=[]
            for j in range(n+1):
                t=j/n
                turn=(start+t*L)/11.
                offset=transverse*(1.-.74*t)+drift*t
                offset+=bend*sin(pi*t)+wave*(sin(5.7*t+phase)-sin(phase))
                d=(axis*cos(turn)+along*sin(turn)+across*(offset/11.)).normalized()
                q,_,_,_=tree.ray_cast(center+d*23,-d)
                if q is None:break
                if j==0 and kind=='fringe' and q.z<166.8:break
                stations.append((d,(q-center).length))
            if len(stations)!=n+1:continue
            # Fit over narrow valleys in the sculpt without reproducing its
            # angular facets. Keep the root exactly on the sampled surface.
            radii=[v for d,v in stations]
            for _ in range(4):
                radii=[radii[0]]+[max(b-.018,.26*a+.48*b+.26*c) for a,b,c in zip(radii,radii[1:],radii[2:])]+[radii[-1]]
            curve=[]
            for j,(d,radius) in enumerate(stations):
                t=j/n
                z=radii[j]+height*sin(pi*t)**.79-.036*(1-t)**4
                curve.append(center+d*z)
            for _ in range(2):
                curve=[curve[0]]+[.2*a+.6*b+.2*c for a,b,c in zip(curve,curve[1:],curve[2:])]+[curve[-1]]
            if any((a-b).length<.028 for a,b in zip(curve,curve[1:])):continue
            if man:
                grey=r(0,1)<(.21 if kind=='side' else .07)
                rgb=V((.98,.98,1.0))*r(.09,.24) if grey else V((1.,.88,.82))*r(.012,.059)
            else:
                rgb=V((1.,r(.21,.35),r(.14,.22)))*r(.035,.155)
            width=r(.009,.017) if outer or kind=='fringe' else r(.016,.034)
            tilt=r(-.59,.59)
            prev=None
            for j,q in enumerate(curve):
                t=j/n
                tangent=(curve[min(j+1,n)]-curve[max(j-1,0)]).normalized()
                side=tangent.cross(stations[j][0]).normalized()
                twist=tilt+.32*sin(t*5.5+phase)
                side=side*cos(twist)+tangent.cross(side)*sin(twist)
                row=[]
                pigment=rgb*(.56+.6*sin(pi*t*.93))
                taper=(1.-.89*t*t)*(.34+.66*min(1.,t*5.))
                for sign in (-1,1):
                    v=bm.verts.new(q+side*(sign*.5*width*taper))
                    v[bone][head]=1.;v[cl]=(*pigment,1.)
                    for shape in shapes:v[shape]=v.co
                    row.append((v,(.5+.49*sign,t)))
                if prev:
                    for items in ((prev[0],prev[1],row[1]),(prev[0],row[1],row[0])):
                        f=bm.faces.new([v for v,uvs in items])
                        f.material_index=slot;f.smooth=True
                        for loop,item in zip(f.loops,items):loop[uv].uv=item[1]
                prev=row
            stats[kind]+=1

    # Irregular groups of new growth at the exposed hairline.
    for i in range(195):
        a=r(-.78,.78)
        if not man and abs(a)<.05:continue
        s=1 if a>0 else -1
        z=np.interp(a,angles,roots)+.12*sin(31*a)-r(.08,.83 if man else .52)
        if not np.isfinite(z):continue
        p,_=hor(a,z)
        direction=V((s*r(.07,.8)+.14,.65,1.25)) if man else V((s*1.1,.6,r(.18,.69)))
        grow('fringe',p,direction,r(.91,2.2),r(-.22,.22),r(.086,.23),5,.121)
    for s in (-1,1):
        for i in range(23):
            a=s*(i+r(.4,.9))*.77/23
            z=np.interp(a,angles,roots)+r(-.38,.19)
            if not np.isfinite(z):continue
            p,_=hor(a,z)
            if man:
                flow=V((.21+s*(.14+abs(a)*1.86),1.02,1.43-abs(a)*1.92))
                grow('crest',p,flow,r(7.1,10.6),s*(.91+.14*sin(i*.9)),r(.27,.47),31,.358,s*.047)
            else:
                flow=V((s*1.42,.89,.67-.51*abs(a)))
                grow('crest',p,flow,r(3.39,4.74),s*.37,r(.12,.23),27,.34,s*.045)
        for i in range(16):
            z=166.8+.33*i
            a=np.interp(z,[166.8,169,172],[.88,.81,.73])+r(.024,.119)
            p,_=hor(s*a,z)
            grow('side',p,V((s*.18,1.1,.23 if man else .35)),r(4.,6.8)*(1. if man else .67),s*.24,.24,19,.34,.11)
        if man:
            for i in range(14):
                p,_=hor(s*(i+.2)*.085,174+r(-.26,.27))
                grow('wave',p,V((s*.60+.29,1.2,.16)),r(6.2,9.3),s*.38,.34,28,.41,s*.22)
        else:
            # From the part out to the plait, then follow raised twists.
            for i in range(10):
                p,_=hor(s*.035,172.65+i*.443)
                grow('part',p,V((s*1.4,.46,.69)),r(3.71,5.3),s*.32,.192,28,.41)
            for i in range(24):
                a=(i+.4)*.062
                d=V((s*sin(a),-.35-.12*cos(a*7),cos(a))).normalized()
                p,_,_,_=tree.ray_cast(center+d*23,-d)
                flow=V((s*cos(a),.53*sin(9*a),-sin(a)))
                grow('braid',p,flow,r(1.68,2.62),-.19*s,.13,15,.52)
    bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    assert mesh.has_custom_normals and 45000<len(mesh.polygons)-nf<100000
    return dict(stats,vertices=len(mesh.vertices)-begin,triangles=len(mesh.polygons)-nf)

def test(ed):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Umber'/ed/'Sculpt.blend'),load_ui=False)
    ob=bpy.data.objects['SK_Rigger_Umber'];rig=ob.parent;mesh=ob.data;sc=bpy.context.scene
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
    assert len(old)==39 and delta.max()<.0001
    assert all(len(v.groups)==1 and v.groups[0].group==ob.vertex_groups['head'].index for v in list(mesh.vertices)[nv:])
    print('PATINA',ed,stats,'normals',np.percentile(delta,[50,99,100]),flush=True)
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
    sc.render.engine='CYCLES';sc.cycles.samples=3;sc.cycles.use_denoising=True;sc.cycles.transparent_max_bounces=32
    sc.cycles.device='CPU';sc.render.resolution_x=816;sc.render.resolution_y=540;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    for tag in ('Front','Side'):
        if tag=='Side':
            target=V((0,0,171));cam.location=(-61,-49,193);aim(cam);cam.data.ortho_scale=25
        sc.render.filepath=str(ROOT/'Saved/Patina/Hair'/(ed+'Final'+tag+'.png'))
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    (ROOT/'Saved/Patina/Hair').mkdir(parents=True,exist_ok=True)
    for ed in ('Brine','Marl'):test(ed)



