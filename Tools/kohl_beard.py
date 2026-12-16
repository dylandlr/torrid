"""Barycentrically rooted salt-and-pepper strands, measured in bind centimetres."""
import bpy,bmesh,random
from math import sin,cos,pi,exp
from pathlib import Path
from collections import Counter
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def install(face,rig,ed):
    if ed!='Brine':return dict(vertices=0,triangles=0)
    mesh=face.data
    assert 'Whisker' not in mesh.materials and mesh.has_custom_normals
    mat=bpy.data.materials.new('Whisker');assert mat.name=='Whisker'
    mat.use_nodes=True
    g=mat.node_tree;bs=g.nodes.get('Principled BSDF')
    color=g.nodes.new('ShaderNodeVertexColor');color.layer_name='Base'
    color.location=(-350,200)
    g.links.new(color.outputs['Color'],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.47
    bs.inputs['Specular IOR Level'].default_value=.30
    slot=len(mesh.materials);mesh.materials.append(mat)
    start=len(mesh.vertices);first=len(mesh.polygons)
    bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
    cl=bm.verts.layers.float_color['Base'];uv=bm.loops.layers.uv.active;bone=bm.verts.layers.deform.active
    head=face.vertex_groups['head'].index
    shapekeys=dict(bm.verts.layers.shape.items());layers=list(shapekeys.values())
    assert len(layers)==39 and face.active_shape_key_index==0
    verts=list(bm.verts)
    # Include the skinned lip repair as the underlying support in the old cut.
    seal=set()
    for v in verts:
        if abs(v.co.x+2.02)<.015 and abs(v.co.z-155.17)<.015 and v.co.y<-8 and v.link_faces[0].material_index==1 and abs(verts[v.index+34].co.x-2.02)<.015:
            seal=set(range(v.index,v.index+665));break
    shell=[tuple(v.index for v in f.verts) for f in bm.faces if f.material_index==0 or (f.material_index==1 and f.verts[0].index in seal)]
    tree=BVHTree.FromPolygons([v.co[:] for v in verts],shell,all_triangles=True)
    def cast(x,z):return tree.ray_cast((x,-24,z),(0,1,0))
    rng=random.Random(741536);r=rng.uniform
    stats=Counter()
    def strand(kind,x,z,flow,L,w,silver,front):
        p,n,idx,_=cast(x,z)
        if p is None or p.y>-3.35 or (kind=='chin' and p.y>-8.05):return
        a,b,c=[verts[i] for i in shell[idx]]
        da=[barycentric_transform(p,a.co,b.co,c.co,a[k],b[k],c[k])-p for k in layers]
        # Most speech motion originates at the root, with a small contribution
        # from the surface at the tip to prevent strands disappearing into the chin.
        phi=r(-pi,pi)
        bend=r(.051,.124)
        tone=r(.117,.356) if silver else r(.009,.041)
        rgb=V((1.,1.015,1.055) if silver else (1.,.833,.771))*tone
        guide=V((sin(flow),0,-cos(flow)))
        cross=V((cos(flow),0,sin(flow)))
        side=(cross+V((0,r(-.49,.49),0))).normalized()
        pts=[]
        for t in (0.,.22,.49,.764,1.):
            q=p+L*(guide*t+cross*bend*(sin(phi+t*5.11)-sin(phi))*t)
            surf,_,ix,_=cast(q.x,q.z)
            if surf is not None:
                q.y+=min(.145*t,max(-.85*t,surf.y-p.y))
            q.y+=.009*(1-t)-front*(sin(t*2.18)+.25*t)
            pts.append(q)
        end=da
        if surf is not None and abs(surf.y-p.y)<1.5:
            d,f,h=[verts[i] for i in shell[ix]]
            end=[barycentric_transform(surf,d.co,f.co,h.co,d[k],f[k],h[k])-surf for k in layers]
        prev=None
        for i,t in enumerate((0.,.22,.49,.764,1.)):
            q=pts[i];row=[]
            span=w*.5*(1.-.92*t**1.82)
            pigment=rgb*(.38+.62*sin(t*2.02))
            motion=[j.lerp(k,.34*t) for j,k in zip(da,end)]
            for sign in (-1,1):
                v=bm.verts.new(q+side*(span*sign))
                v[cl]=(*pigment,1.);v[bone][head]=1.
                for layer,delta in zip(layers,motion):v[layer]=v.co+delta
                row.append((v,(.5+.49*sign,t)))
            if prev:
                # cross x guide points +Y, front normals face -Y.
                for tri in ((prev[0],row[0],row[1]),(prev[0],row[1],prev[1])):
                    f=bm.faces.new([item[0] for item in tri]);f.material_index=slot;f.smooth=True
                    for loop,item in zip(f.loops,tri):loop[uv].uv=item[1]
            prev=row
        stats[kind]+=1
        if silver:stats['silver']+=1
    # Stagger roots across the whole exposed chin. Fine silver outer fibres
    # sweep toward the centre in alternating fans over a darker undercoat.
    for i in range(3570):
        x=r(-2.67,2.67)
        top=156.73+.42*exp(-(x/.67)**2)+.171*sin(2.69*x+.2)**2+.25*exp(-((abs(x)-2.28)/.52)**2)+r(-.105,.145)
        z=top-r(0,2.6)
        flow=-.117*x+.159*sin(4.21*x+.85*z)+r(-.13,.13)
        silver=r(0,1)<.074+.183*exp(-((abs(x)-1.48)/.51)**2)+.117*exp(-(x/.61)**2)
        strand('chin',x,z,flow,r(.56,1.27),r(.014,.027) if silver else r(.021,.045),silver,r(.126,.35) if silver else r(.057,.256))
    for sign in (-1,1):
        for i in range(1070):
            x=r(1.88,5.94)
            z=154.4+.116*x*x+r(-.66,1.61)
            flow=-sign*(.162+.077*x+.12*sin(x*4.5)+r(-.176,.18))
            silver=r(0,1)<(.106+.13*exp(-((x-2.7)/.8)**2))
            strand('sides',sign*x,z,flow,r(.55,1.27),r(.015,.031),silver,r(.12,.42))
        for i in range(328):
            x=r(.056,3.11)
            z=159.94-.117*x*x+r(-.27,.145)
            strand('moustache',sign*x,z,sign*(.306+.169*x+r(-.121,.14)),r(.35,.71),r(.014,.025),r(0,1)<.094,r(.066,.182))
    for i in range(275):
        x=r(-1.10,1.10)
        z=r(157.48,158.02)-.103*x*x
        strand('soul',x,z,-.45*x+r(-.15,.15),r(.44,.86),r(.013,.028),r(0,1)<.29,r(.104,.212))
    bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    count=len(mesh.vertices)-start
    assert mesh.has_custom_normals and 42000<count<65000
    assert len(mesh.shape_keys.key_blocks)==39
    return dict(stats,vertices=count,triangles=len(mesh.polygons)-first,backing=bool(seal))
def test():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Kohl/Brine/Sculpt.blend'),load_ui=False)
    sc=bpy.context.scene;face=sc.objects['SK_Rigger_Kohl'];rig=face.parent
    rig.data.pose_position='REST'
    mesh=face.data
    start=len(mesh.vertices);first=len(mesh.polygons)
    keys=mesh.shape_keys.key_blocks
    def snapshot():
        res=[]
        for k in keys:
            pts=np.empty((len(mesh.vertices),3),'f');k.data.foreach_get('co',pts.ravel())
            res.append(hash(pts[:start].tobytes()))
        return res
    old=snapshot();stats=install(face,rig,'Brine')
    assert old==snapshot()
    print('BEARD',stats,flush=True)
    for ob in list(sc.objects):
        if ob.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.type=='MESH':ob.hide_set(False);ob.hide_render=ob!=face
    target=V((0,-9,157.1))
    def aim(ob):ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(1,-60,159))
    cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=13.9;aim(cam)
    for off,power,size,tint in [((-23,-51,22),37000,24,(1,.9,.8)),((46,-42,-8),17800,52,(.66,.86,1)),((15,-27,6),4300,5,(1,.96,.87))]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;light.data.color=tint;aim(light)
    sc.world=bpy.data.worlds.new('BeardLab');sc.world.color=(.22,.22,.22)
    sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True;sc.cycles.device='CPU'
    sc.render.resolution_x=900;sc.render.resolution_y=574;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    for k in keys:k.value=0.
    for a in (0.,.81):
        keys['Jaw'].value=a
        sc.render.filepath=str(ROOT/'Saved/KohlLashes'/('BeardJaw.png' if a else 'BeardRest.png'))
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':test()

