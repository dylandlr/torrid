"""Brine oral anatomy and fitting. cm, -Y front, +Z up."""
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from math import sin,cos,tau,pi,sqrt
import sys
ROOT=Path(__file__).resolve().parents[1]
def read(k):
    v=np.empty((len(k.data),3),'f')
    k.data.foreach_get('co',v.ravel());return v
def install(face,rig,ed):
    if ed!='Brine':return {}
    mesh=face.data;assert mesh.has_custom_normals
    mat=bpy.data.materials.new('Enamel');assert mat.name=='Enamel'
    mat.use_nodes=True;g=mat.node_tree;bs=g.nodes.get('Principled BSDF')
    color=g.nodes.new('ShaderNodeVertexColor');color.layer_name='Base'
    color.location=(-350,200);g.links.new(color.outputs['Color'],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.29;bs.inputs['Specular IOR Level'].default_value=.37
    slot=len(mesh.materials);mesh.materials.append(mat)
    bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
    cols=bm.verts.layers.float_color['Base'];uv=bm.loops.layers.uv.active
    weights=bm.verts.layers.deform.active;head=face.vertex_groups['head'].index
    low=bm.verts.layers.float['LowerLip']
    layers=dict(bm.verts.layers.shape.items());assert len(layers)==39
    def point(p,rgb,ref=None):
        v=bm.verts.new(p);v[cols]=(*rgb,1);v[weights][head]=1.
        for name,k in layers.items():
            v[k]=v.co if ref is None else v.co+(ref[k]-ref.co)
        return v
    def poly(a,b,c,d=None,lip=False):
        f=bm.faces.new(list(dict.fromkeys([a,b,c]+([d] if d else []))))
        f.material_index=1 if lip else slot;f.smooth=True
        if lip and f.calc_center_median().y<0:
            f.normal_update()
            if f.normal.y>0:f.normal_flip()
        for loop,u in zip(f.loops,[(0,0),(1,0),(1,1),(0,1)]):loop[uv].uv=u
    def seam(x):return 159.082-.043*x*x+.039*sin(abs(x)*3.06)
    # Only cut the web that stretched over the oral aperture. Keep its two
    # boundaries and curl each towards the inside of the mouth.
    cut=set()
    for f in bm.faces:
        if f.material_index:continue
        p=f.calc_center_median()
        if abs(p.x)>2.14 or abs(p.z-159.0)>.62 or p.y>-7:continue
        if min(v[low] for v in f.verts)<.5<=max(v[low] for v in f.verts):cut.add(f)
    boundary=set(e for f in cut for e in f.edges if any(q not in cut for q in e.link_faces) and (e.verts[0][low]>=.5)==(e.verts[1][low]>=.5))
    assert len(cut)>60 and len(boundary)>50
    # Move the old flat enamel decals into the back of the mouth.
    legacy=0
    for v in bm.verts:
        if abs(v.co.x)>2 or not 158.6<v.co.z<159.6:continue
        if abs(v[cols][0]-.33)<.00001 and abs(v[cols][1]-.25)<.00001:
            legacy+=1;v.co.y+=2.
            for k in layers.values():v[k].y+=2.
    assert legacy==80,legacy
    bm.verts.ensure_lookup_table()
    # Set the mandibular teeth back slightly behind the rounded lip.
    for i in range(129835,130523):
        v=bm.verts[i]
        assert v.co.z>158. and v.co.y<-7 and abs(v.co.x)<1.7
        v.co.y+=.245
        for k in layers.values():v[k].y+=.245
    bmesh.ops.delete(bm,geom=list(cut),context='FACES_ONLY')
    rows={}
    for e in boundary:
        for v in e.verts:
            if v in rows:continue
            bot=v[low]>=.5
            rows[v]=[v]
            # Scan material reads UV albedo. The adjoining lip return reads Base instead.
            v[cols]=(.273,.11,.083,1.) if bot else (.168,.049,.037,1.)
            for t,dy,l in ((.46,.014,.97),(.83,.053,.93),(1.,.146,.54),(1.,.276,.26)):
                p=v.co.copy()
                p.y+=dy
                p.z+=(seam(p.x)+(.090 if bot else -.090)-p.z)*t
                rgb=(.279,.108,.075) if bot else (.211,.062,.049)
                w=point(p,[i*l for i in rgb],v);w[low]=float(bot)
                w[layers['Press']].z+=t*(.043 if bot else -.043)
                rows[v].append(w)
        a,b=e.verts
        for i in range(4):
            poly(rows[a][i],rows[b][i],rows[b][i+1],rows[a][i+1],True)
    # Independently rounded central, lateral and canine crowns. The arch is
    # fixed to the maxilla. Diffuse pigment darkens toward the gum and sides.
    def arch(x):return -9.35+.263*x*x+.025*x
    for side in (-1,1):
        for j,(cx,width,h) in enumerate(((.359,.705,158.765),(1.007,.57,158.844),(1.555,.511,158.81))):
            rings=[]
            for n in range(13):
                a=pi*n/12-pi/2
                row=[]
                def sh(x):return np.sign(x)*abs(x)**.49
                z=sh(sin(a))
                for k in range(1 if n in (0,12) else 24):
                    angle=tau*k/24
                    u=sh(cos(angle)*cos(a));v=sh(sin(angle)*cos(a))
                    x=side*(cx+width*.5*u*(1.-.057*z))
                    y=arch(x)+.177+.172*v+.055*z*z
                    height=h+.263*(1+z)+.015*side+.021*u+.058*abs(u)**3
                    if j==2:height+=.14*abs(u)
                    shade=(1.-.31*abs(u)**3)*(.92-.22*z)*(.99-.17*j)
                    row.append(point((x,y,height),(.52*shade,.401*shade,.282*shade)))
                if rings:
                    last=rings[-1]
                    for i in range(24):
                        q=[last[i%len(last)],last[(i+1)%len(last)],row[(i+1)%len(row)],row[i%len(row)]]
                        poly(*q[::side])
                rings.append(row)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    assert mesh.has_custom_normals and len(mesh.shape_keys.key_blocks)==39
    return dict(opened=len(cut),returns=len(rows),crowns=6)
def source():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Sable/Brine/Sculpt.blend'),load_ui=False)
    return bpy.context.scene.objects['SK_Rigger_Sable']

def test():
    face=source();rig=face.parent;rig.data.pose_position='REST'
    print('ENAMEL',install(face,rig,'Brine'),flush=True)
    mesh=face.data;sc=bpy.context.scene;keys=mesh.shape_keys.key_blocks
    xyz=read(keys[0]);tri=np.empty((len(mesh.polygons),3),'i')
    mesh.polygons.foreach_get('vertices',tri.ravel())
    mat=np.array([p.material_index for p in mesh.polygons])
    x,y,z=xyz.T
    sel=((abs(x)<3.4)&(y<0)&(z>156)&(z<161))[tri].all(1)
    ts=tri[sel];mi=mat[sel]
    for pose in ({},{'Press':1.},{'Jaw':.76},{'Jaw':.68,'Round':.55,'Wide':.16}):
        p=xyz.copy()
        for k,w in pose.items():p+=(read(keys[k])-xyz)*w
        tree=BVHTree.FromPolygons(p,ts,all_triangles=True)
        count=0
        for h in np.arange(158.2,159.45,.025):
            for u in np.arange(-2.,2.,.025):
                pt,n,ix,_=tree.ray_cast((u,-24,h),(0,1,0))
                if ix is not None and mi[ix]==len(mesh.materials)-1:
                    count+=1
                    if not pose.get('Jaw',0):print('problem',u,h,pt,ts[ix])
        print('visible',pose,count,flush=True)
        assert count>100 if pose.get('Jaw',0)>.5 else count==0
    for ob in list(sc.objects):
        if ob.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.type=='MESH':ob.hide_set(False);ob.hide_render=ob!=face
    target=V((0,-9,158.88))
    def aim(ob):ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(1,-60,159))
    cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=6.81;aim(cam)
    for off,power,size,tint in [((-23,-51,22),37000,24,(1,.9,.8)),((46,-42,-8),17800,52,(.66,.86,1)),((15,-27,6),4300,5,(1,.96,.87))]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;light.data.color=tint;aim(light)
    sc.world=bpy.data.worlds.new('OralLab');sc.world.color=(.22,.22,.22)
    sc.render.engine='CYCLES';sc.cycles.samples=4;sc.cycles.use_denoising=True;sc.cycles.device='CPU'
    sc.render.resolution_x=900;sc.render.resolution_y=574;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    for k in keys:k.value=0.
    for a in (.770,0.):
        keys['Jaw'].value=a
        sc.render.filepath=str(ROOT/'Saved/Enamel'/('OralJaw.png' if a else 'OralRest.png'))
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':test()

