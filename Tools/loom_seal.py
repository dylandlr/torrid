"""Close the gap below Brine's lower lip. All distances are in bind centimetres.
A shallow inner chin patch follows sampled displacement along the scan rim.
Test on an in-memory copy of the assembled rig via blender -b -P Tools/loom_seal.py
"""
from pathlib import Path
import bpy,bmesh
import numpy as np
from mathutils import Vector as V
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[1]
def install(face,rig,ed):
    if ed!='Brine':return dict(vertices=0,triangles=0)
    mesh=face.data
    assert len(mesh.shape_keys.key_blocks)==39 and mesh.has_custom_normals
    assert face.active_shape_key_index==0
    head=face.vertex_groups['head'].index
    before=len(mesh.vertices);start=len(mesh.polygons)
    surface=mesh.materials.find('Head')
    slot=mesh.materials.find('VeyFace')
    assert surface==0 and slot==1
    bm=bmesh.new()
    bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
    verts=list(bm.verts)
    shades=bm.verts.layers.float_color['Base']
    bone=bm.verts.layers.deform.active
    uv=bm.loops.layers.uv.active
    shapes=dict(bm.verts.layers.shape.items())
    assert len(shapes)==39
    # Perform interpolation in the facial tangent plane. Only sample vertices in
    # the anterior surface so the hidden oral cavity cannot pull this patch back.
    tree=KDTree(before)
    for v in verts:
        x,y,z=v.co
        if abs(x)<3.1 and y<-8.47 and 154.0<z<157.95 and any(f.material_index==surface for f in v.link_faces):
            tree.insert((x,0,z),v.index)
    tree.balance()
    nx,nz=34,18
    previous=None
    for j in range(nz+1):
        row=[]
        z=155.17+j/nz*1.78
        for i in range(nx+1):
            x=4.04*(i/nx-.5)
            samples=tree.find_n((x,0,z),10)
            assert len(samples)==10
            weights=np.array([1./(.083+d)**2 for _,k,d in samples])
            weights/=weights.sum()
            ns=[(verts[k],float(w)) for (_,k,_),w in zip(samples,weights)]
            y=sum(v.co.y*w for v,w in ns)
            # Sit within the shell. Round the outer lip back into the enclosed chin.
            inset=.046+.203*(abs(x/2.02)**4+abs(2*j/nz-1)**4)
            p=V((x,y+inset,z))
            v=bm.verts.new(p)
            v[bone][head]=1.
            # Tawny under-beard tint and a slightly deeper line under the soul patch.
            light=.80+.22*abs(x/2.)+.06*np.cos(35*x+13*z)
            v[shades]=(.265*light,.108*light,.064*light,1.)
            for layer in shapes.values():
                d=V()
                for a,w in ns:d+=(a[layer]-a.co)*w
                v[layer]=p+d
            row.append((v,(i/nx,j/nz)))
            if j and i:
                quad=(previous[i-1],previous[i],row[i],row[i-1])
                for ix in ((0,1,2),(0,2,3)):
                    f=bm.faces.new([quad[k][0] for k in ix])
                    f.material_index=slot;f.smooth=True
                    for loop,k in zip(f.loops,ix):
                        loop[uv].uv=quad[k][1]
        previous=row
    bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    assert mesh.has_custom_normals
    keys=mesh.shape_keys.key_blocks
    assert len(keys)==39
    motion=max((keys['Jaw'].data[i].co-keys[0].data[i].co).length for i in range(before,len(mesh.vertices)))
    assert motion>.03 and all(len(v.groups)==1 and v.groups[0].group==head and v.groups[0].weight==1. for v in list(mesh.vertices)[before:])
    return dict(vertices=len(mesh.vertices)-before,triangles=len(mesh.polygons)-start,jaw_motion=motion)

def verify():
    scene_path=ROOT/'Previews/Loom/Brine/Studio.blend'
    bpy.ops.wm.open_mainfile(filepath=str(scene_path),load_ui=False)
    scene=bpy.context.scene
    face=scene.objects['SK_Rigger_Loom'];mesh=face.data;rig=face.parent
    graph=bpy.context.evaluated_depsgraph_get()
    sealed=all(abs(mesh.vertices[len(mesh.vertices)-665+i].co.x-4.04*(i/34-.5))<1e-5 for i in range(35))
    before=len(mesh.vertices);start=len(mesh.polygons)
    def snapshot():
        data=[]
        for key in mesh.shape_keys.key_blocks:
            values=np.empty((len(key.data),3),'f')
            key.data.foreach_get('co',values.ravel())
            data.append(hash(values[:before].tobytes()))
        return data
    def camholes():
        scene.frame_set(21);graph.update()
        cam=scene.camera;neg=(cam.matrix_world.to_3x3() @ V((0.,0.,-1.))).normalized()
        holes=0
        for y in range(472,483):
            for x in range(649,680):
                ray=cam.matrix_world@V(((x+.5-608)*91/1216,(608-y-.5)*91/1216,0.))
                ok,pt,n,idx,ob,m=scene.ray_cast(graph,ray,neg,distance=340)
                if not ok or ob!=face or pt.y>-13.95:holes+=1
        return holes
    if not sealed:saved=snapshot()
    old='already sealed' if sealed else camholes()
    active=[mesh.shape_keys.animation_data.action]
    mesh.shape_keys.animation_data.action=None
    for k in mesh.shape_keys.key_blocks:k.value=0.
    graph.update()
    if sealed:
        before-=665;start-=1224
        stats=dict(vertices=665,triangles=1224)
    else:stats=install(face,rig,'Brine')
    if not sealed:assert snapshot()==saved
    print('SEAL PROJECT',stats,'initial holes',old,flush=True)
    # Restore the actual authoring and game-channel animation on the new shape keys.
    mesh.shape_keys.animation_data.action=active[0]
    new=camholes()
    print('CAMERA before/after',old,new,flush=True)
    assert new==0
    # Restrict the collision mesh to the near shell to exclude oral cavity surfaces.
    near={v.index for v in mesh.vertices if v.co.y<-8.0 and abs(v.co.x)<3.0 and 154.1<v.co.z<158.0}
    faces=[tuple(p.vertices) for p in mesh.polygons if (p.material_index==0 or p.index>=start) and all(i in near for i in p.vertices)]
    assert len(faces)>stats['triangles']
    def probe(label):
        graph.update()
        now=face.evaluated_get(graph)
        xyz=np.empty((len(mesh.vertices),3),'f')
        now.data.vertices.foreach_get('co',xyz.ravel())
        # Follow the sampling patch in pose space, casting in a 27-degree cone
        # from in front of the shell. Test the previously empty chin region.
        tree=BVHTree.FromPolygons(xyz,faces,all_triangles=True)
        patch=xyz[before:].reshape(19,35,3)
        misses=0;casts=0
        for j in range(5,14,2):
            for i in range(5,30,2):
                pt=V(patch[j,i])*.73+V(patch[j+1,i+1])*.27
                up=V(patch[j+1,i]-patch[j-1,i]).normalized()
                cross=V(patch[j,i+1]-patch[j,i-1]).normalized()
                normal=cross.cross(up).normalized()
                for angle in (-.5,0.,.5):
                    d=(normal+cross*angle).normalized()
                    at,n,k,depth=tree.ray_cast(pt+d*1.44,-d,2.05)
                    casts+=1
                    if at is None:misses+=1
        assert misses==0,(label,misses)
        return casts
    total=0
    for frame in [1,7,13,21,30,38,47,54,63,71,81,96,106,120,145,161,181]:
        scene.frame_set(frame);total+=probe(frame)
    mesh.shape_keys.animation_data.action=None
    for pose in ({'Jaw':1.},{'Jaw':1.,'Round':.71,'ChinRaise':.24},{'Jaw':.97,'Wide':.81,'FrownL':.46,'FrownR':.46}):
        for key in mesh.shape_keys.key_blocks:key.value=pose.get(key.name,0.)
        total+=probe(str(pose))
    print('SEAL PASS',total,flush=True)
if __name__=='__main__':verify()
