"""Fit the two eyebrow regions independently against the moving scanned head."""
import bpy,bmesh,numpy as np,sys,random
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
from math import pi,sin,cos,exp
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def probe(face,ed):
    m=face.data
    tri=np.empty((len(m.polygons),3),'i');m.loops.foreach_get('vertex_index',tri.ravel())
    slot=np.empty(len(tri),'i');m.polygons.foreach_get('material_index',slot)
    p=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',p.ravel())
    brow=tri[(slot==1)&(p[tri,2].mean(1)>165.)&(p[tri,2].mean(1)<169.9)]
    print('brows',ed,len(brow),p[brow].min((0,1)),p[brow].max((0,1)),flush=True)
    head=BVHTree.FromPolygons(p,tri[slot==0],all_triangles=True)
    for s in (-1,1):
        misses=[]
        for u in np.arange(.68,6.05,.025):
            for z in np.arange(166.0,168.7,.025):
                pt,n,ix,_=head.ray_cast((s*u,-25,z),(0,1,0))
                if pt is None or pt.y>-4: misses.append((s*u,z))
        if misses:print('miss',len(misses),np.min(misses,0),np.max(misses,0))
        else:print('no misses')
        for x in np.arange(1.0,5.81,.4):
            print('%+.1f'%(s*x),*[round(v.y,1) if v else 99 for v in [head.ray_cast((s*x,-25,z),(0,1,0))[0] for z in np.arange(166.2,168.45,.22)]])
        xp=p[brow].mean(1)
        print('hairs',np.round([[x,*np.percentile(xp[(abs(xp[:,0]-s*x)<.18),2],[2,50,98])] for x in np.arange(1.1,5.6,.3) if np.any(abs(xp[:,0]-s*x)<.18)],3))
def install(face,rig,ed):
    from mathutils.kdtree import KDTree
    man=ed=='Brine'
    m=face.data
    assert 'Brow' not in m.materials and len(m.shape_keys.key_blocks)==39
    mat=bpy.data.materials.new('Brow');mat.use_nodes=True
    g=mat.node_tree;bs=g.nodes['Principled BSDF']
    vc=g.nodes.new('ShaderNodeVertexColor');vc.layer_name='Base';vc.location=(-360,210)
    g.links.new(vc.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.54;bs.inputs['Specular IOR Level'].default_value=.23
    slot=len(m.materials);m.materials.append(mat)
    b=bmesh.new();b.from_mesh(m)
    # Only Loom's unmasked eyebrow ribbons. Keep the scalp groom, beard,
    # lashes, wet lines, lids, and all existing skin untouched.
    old={v for f in b.faces if f.material_index==m.materials.find('VeyFace')
         and 165.1<f.verts[0].co.z<169.5 and f.verts[0].co.y<-4 for v in f.verts}
    assert len(old)==(719 if man else 740)*8,len(old)
    bmesh.ops.delete(b,geom=list(old),context='VERTS')
    b.verts.index_update()
    keys=list(b.verts.layers.shape.values())
    uv=b.loops.layers.uv.active
    cl=b.verts.layers.float_color['Base']
    weights=b.verts.layers.deform.active
    head=face.vertex_groups['head'].index
    rng=random.Random(73057+int(man))
    r=rng.uniform
    def point(p,c):
        v=b.verts.new(p[0])
        v[weights][head]=1.
        v[cl]=(*c,1.)
        for k,t in zip(keys,p):v[k]=t
        return v
    def tri(a,d,c):
        f=b.faces.new([a,d,c]);f.smooth=True;f.material_index=slot
        for l,t in zip(f.loops,[(0,0),(1,0),(1,1)]):l[uv].uv=t
    def surface():
        support=[tuple(v.index for v in f.verts) for f in b.faces if f.material_index in (0,slot,m.materials.find('Fold'))
                 and 164.8<f.verts[0].co.z<169.45 and f.verts[0].co.y<-4]
        verts=list(b.verts)
        tree=BVHTree.FromPolygons([v.co[:] for v in verts],support,all_triangles=True)
        poses={i:np.array([verts[i][k][:] for k in keys]) for i in set(i for t in support for i in t)}
        return tree,support,poses
    tree,support,poses=surface()
    def ray(x,z):
        pt,_,j,_=tree.ray_cast((x,-26,z),(0,1,0))
        if pt is None:return None
        a,d,c=[poses[k] for k in support[j]]
        u,v=d[0]-a[0],c[0]-a[0]
        det=u[0]*v[2]-v[0]*u[2]
        if abs(det)<1.e-10:return None
        i=x-a[0,0];h=z-a[0,2]
        return a+((i*v[2]-h*v[0])/det)*(d-a)+((h*u[0]-i*u[2])/det)*(c-a)

    # Marl's reconstructed forehead has a slit near each nasal end. Span
    # both gaps behind the host skin. Interpolate all expressions from its
    # local surface to avoid an open seam under the brow raise.
    patches=0
    if not man:
        kd=KDTree(len(poses))
        for i,p in poses.items():kd.insert((p[0,0],0,p[0,2]),i)
        kd.balance()
        for s in (-1,1):
            prev=None
            for x in np.linspace(.91,5.91,87):
                row=[]
                centre=np.interp(x,[.91,1.45,2.2,3.6,4.31,4.74,5.4,5.91],[166.72,166.84,167.08,167.43,167.54,167.48,167.01,166.45])
                width=np.interp(x,[.91,1.35,2.2,3.4,4.61,5.35,5.91],[.16,.389,.423,.409,.285,.153,.062])
                front=np.interp(x,[.91,1.42,1.92,2.57,3.0,3.43,3.87,4.22,4.62,5.,5.44,5.91],[-10.91,-11.09,-11.16,-11.092,-11.012,-10.847,-10.679,-10.48,-10.13,-9.68,-8.93,-7.75])
                for f in np.linspace(-1.,1.,21):
                    tail=exp(-((x-3.77)/.56)**2)
                    z=centre+width*f*(1.-(.26 if f>0 else .12))-.207*tail*max(0,-f)+.012*sin(23*x)
                    z+=.109*exp(-((x-2.15)/.48)**2)*max(0.,f)
                    near=kd.find_n((s*x,0,z),10)
                    w=np.array([(.01+q[2])**-1.5 for q in near])
                    p=np.average([poses[q[1]] for q in near],axis=0,weights=w)
                    depth=front+.018+.047*f*f+.191*abs(f)**6+.28*max(0,(1.46-x)/.55)**3+.38*max(0,(x-5.54)/.37)**2
                    p+=np.array([s*x-p[0,0],depth-p[0,1],z-p[0,2]])
                    t=.79+.32*f+.27*abs(f)**3+.15*sin(f*14+x*1.44)
                    row.append(point(p,np.array([.046,.017,.012])*t))
                if prev:
                    for i in range(20):
                        a,d=(prev,row) if s>0 else (row,prev)
                        tri(a[i],d[i],d[i+1]);tri(a[i],d[i+1],a[i+1]);patches+=2
                prev=row
        b.verts.index_update()
        tree,support,poses=surface()
    def guide(x):
        if man:return np.interp(x,[.7,1.22,2.2,3.1,3.86,4.28,4.7,5.37],[166.28,166.4,166.47,166.63,166.78,166.82,166.67,166.22])
        return np.interp(x,[1.,1.41,2.06,3.,4.27,4.64,5.,5.36,5.81],[166.67,166.82,167.05,167.27,167.53,167.5,167.32,167.05,166.52])
    count=0;silver=0
    for s in (-1,1):
        for j in range(785 if man else 1111):
            t=r(0,1)
            x=(.855+4.35*t) if man else (1.125+4.51*t)
            extent=((.284 if man else .297)*(1.-.67*t**2))*(.81+.19*sin(pi*t))
            lane=rng.triangular(-1.34,1.23,0) if man else r(-1.09,1.22)
            z=guide(x)+lane*extent+r(-.036,.036)
            L=r(.228,.49)*(.71+.29*sin(pi*t))
            # Medial hairs rise upright. The lower and upper rows converge
            # towards a common swept arch, then fall with the tapered tail.
            lift=exp(-(t/.20)**2)*r(.62,1.18)-lane*.55+r(-.19,.21)
            dx=L*cos(lift);dz=L*sin(lift)
            if man and s>0 and x+dx>3.60 and x<3.87:continue
            rise=r(.025,.071)
            curl=r(-.032,.061)
            coords=[]
            for f in (0.,.23,.52,.79,1.):
                u=x+dx*f
                h=z+guide(u)-guide(x)+dz*f+curl*sin(pi*f)
                p=ray(s*u,h)
                if p is None or (coords and abs(coords[-1][0,1]-p[0,1])>.27):break
                p[:,1]+=.008*(1-f)-rise*sin(f*2.45)
                coords.append(p)
            if len(coords)!=5:continue
            grey=man and rng.random()<.079
            shade=r(.061,.145) if grey else (r(.012,.049) if man else r(.012,.093))
            rgb=shade*np.array([1,.94,.89] if grey else ([1,.77,.605] if man else [1,.49,.332]))
            width=r(.009,.0175) if man else r(.010,.019)
            prev=None
            for i,f in enumerate((0.,.23,.52,.79,1.)):
                tangent=coords[min(i+1,4)][0]-coords[max(i-1,0)][0]
                cross=np.array([-tangent[2],0,tangent[0]])
                cross*=.5*width*(1-.913*f**1.8)/max(1.e-7,np.linalg.norm(cross))
                tint=rgb*(.54+.57*sin(1.92*f))
                a=point(coords[i]-cross,tint);d=point(coords[i]+cross,tint)
                if prev:
                    tri(prev[0],a,d);tri(prev[0],d,prev[1])
                prev=(a,d)
            count+=1;silver+=grey
    b.normal_update();b.to_mesh(m);b.free();m.update()
    m.color_attributes.active_color=m.color_attributes['Base']
    assert len(m.shape_keys.key_blocks)==39 and m.has_custom_normals
    return dict(old=len(old)//8,fibres=count,grey=silver,inset_triangles=patches)

def test(ed):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Enamel'/ed/'Sculpt.blend'),load_ui=False)
    face=bpy.data.objects['SK_Rigger_Enamel'];rig=face.parent
    if 'probe' in sys.argv:return probe(face,ed)
    print(ed,install(face,rig,ed),flush=True)
    scene=bpy.context.scene
    for ob in list(scene.objects):
        if ob.type=='MESH':ob.hide_render=ob!=face
        if ob.type=='LIGHT':ob.hide_render=True
    face.hide_render=False;rig.data.pose_position='REST'
    target=V((0,-9,166.61 if ed=='Brine' else 167.06))
    def aim(obj):obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=target+V((0,-55,0)))
    cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=13;aim(cam)
    for off,power,size in [((-25,-58,38),54000,36),((45,-40,15),23500,54)]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;aim(light)
    scene.world=bpy.data.worlds.new('Silk');scene.world.color=(.14,.14,.14)
    scene.render.engine='CYCLES';scene.cycles.samples=4;scene.cycles.use_denoising=True
    scene.render.resolution_x=1030;scene.render.resolution_y=262;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    keys=face.data.shape_keys.key_blocks
    for name,values in [('Rest',{}),('Lift',dict(BrowL=.82,BrowR=.74,KnitL=.32,KnitR=.28))]:
        for k in keys:k.value=values.get(k.name,0.)
        scene.render.filepath=str(ROOT/'Saved/Silk'/(ed+'Brow'+name+'.png'))
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    for ed in ('Marl','Brine'):
        if not any(k in sys.argv for k in ('Marl','Brine')) or ed in sys.argv:test(ed)
