"""Repair open scan charts and refine the expression cage in rest space (cm)."""
import bmesh
import numpy as np
from mathutils.kdtree import KDTree


def _array(data, key, columns, dtype='f'):
    result = np.empty((len(data),columns),dtype=dtype)
    data.foreach_get(key,result.ravel())
    return result


def _smooth(x):
    x = np.clip(x,0.,1.)
    return x*x*(3-2*x)


def install(face, rig, ed):
    mesh = face.data
    slots = list(mesh.materials.keys())
    assert slots == ['Head','VeyFace','Iris','Sclera','Cornea']
    assert ed in ('Brine','Marl') and rig.data.bones.get('head')
    assert face.active_shape_key_index==0
    keys = mesh.shape_keys.key_blocks
    assert len(keys)==39
    shape_names = list(keys.keys())
    before = len(mesh.vertices)
    ex,ez,rx = (2.74,165.53,1.72) if ed=='Brine' else (3.03,165.25,2.075)
    # Preserve the projected upper-lid normals where the brow overhang would
    # otherwise pull a closest-surface transfer into the underside of hair.
    old_xyz = _array(mesh.vertices,'co',3)
    old_idx = _array(mesh.loops,'vertex_index',1,'i').ravel()
    old_norm = _array(mesh.corner_normals,'vector',3)
    old_lids = {tuple(old_xyz[i]):old_norm[k] for k,i in enumerate(old_idx)
                if ez+.14<old_xyz[i,2]<ez+1.3 and old_xyz[i,1]<-4}
    b = bmesh.new()
    b.from_mesh(mesh)
    # The source GLB duplicated vertices along every chart edge. Blender UV
    # coordinates live on face corners, so the chart cuts can stay in place
    # while the underlying expression surface is made continuous again.
    skin = {v for f in b.faces if f.material_index==0 for v in f.verts
            if v.co.y < -1 and 155<v.co.z<173.8
            and (v.co.z>159.8 or abs(v.co.x)>2.9)}
    cut_verts = [v for v in skin if v.is_boundary]
    bmesh.ops.remove_doubles(b,verts=cut_verts,dist=.00008)
    welded = before-len(b.verts)
    # Refine long triangles along the mobile cheek, temple and nasal bridge.
    # Subdivision interpolates all 39 shape layers, deform weights and UV loops.
    edges = []
    for e in b.edges:
        if e.calc_length()<.215 or not e.is_manifold:
            continue
        p = (e.verts[0].co+e.verts[1].co)*.5
        if p.y<-4.5 and 160.5<p.z<169.75 and abs(p.x)<6.3 and all(f.material_index==0 for f in e.link_faces):
            edges.append(e)
    refined = len(edges)
    bmesh.ops.subdivide_edges(b,edges=edges,cuts=1,use_grid_fill=True)
    bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3],quad_method='BEAUTY')
    # Welding coincident chart corners can collapse pre-existing slivers.
    # Drop those triangles before creating masks indexed by the final mesh.
    slivers = [f for f in b.faces if f.calc_area() < 5.e-10]
    if slivers:
        bmesh.ops.delete(b,geom=slivers,context='FACES')
    b.verts.index_update()
    skin = np.zeros(len(b.verts),bool)
    rim = np.zeros(len(b.verts),bool)
    for f in b.faces:
        if f.material_index==0:
            for v in f.verts:
                skin[v.index] = True
        elif f.material_index==1:
            for v in f.verts:
                rim[v.index] = True
    b.normal_update()
    b.to_mesh(mesh)
    b.free()
    mesh.update()
    assert shape_names==list(keys.keys()) and slots==list(mesh.materials.keys())
    count = len(mesh.vertices)
    xy = _array(keys['Basis'].data,'co',3)
    assert np.isfinite(xy).all()
    x,y,z = xy.T
    d = np.hypot((np.abs(x)-ex)/rx,(z-ez)/1.19)
    rim &= (d<1.17)&(d>.54)&(y<-4)
    blend = _smooth((d-.585)/.336)*rim
    active = (skin | rim)&(y<-3)&(z>159.9)&(z<172)&(np.abs(x)<7.5)
    # A constrained, depth-biased relaxation evens the cheek curvature while
    # keeping the lips, tear line, lashes, eyeballs and nostril openings fixed.
    edge = _array(mesh.edges,'vertices',2,'i')
    i,j = edge[active[edge].all(axis=1)].T
    i,j = np.r_[i,j],np.r_[j,i]
    degree = np.bincount(i,minlength=count).clip(1)
    def mean(a):
        return np.column_stack([np.bincount(i,weights=v[j],minlength=count)/degree for v in a.T])
    weight = _smooth((z-160.2)/1.7)*_smooth((171.7-z)/2.1)*_smooth((-y-3.8)/1.6)
    weight *= _smooth((7.2-np.abs(x))/1.4)*_smooth((np.abs(x)-.5)/1.25+(z-162).clip(0,1))
    weight *= active*(degree>=3)*np.where(rim,blend,1.)
    brow = _smooth((z-ez-.22)/.57)*_smooth((ez+1.75-z)/.56)*_smooth((2.3-np.abs(np.abs(x)-ex))/.6)
    weight *= (1-brow)
    shift = np.zeros_like(xy)
    for _ in range(4):
        points = xy+shift
        delta = (mean(points)-points)*weight[:,None]
        shift += delta*np.array([.124,.34,.124])
    shift *= np.minimum(1,.054/(np.linalg.norm(shift,axis=1)+1e-9))[:,None]
    coords = xy+shift
    # Couple only the outermost lid rows to the repaired skin for cheek and
    # brow poses. The mobile water line remains exclusively driven by blink.
    tree = KDTree(int((skin&active).sum()))
    for index in np.where(skin&active)[0]:
        tree.insert(coords[index],int(index))
    tree.balance()
    rings = np.where(blend>0)[0]
    nn = [tree.find_n(coords[index],8) for index in rings]
    ids = np.asarray([[n for _,n,_ in row] for row in nn])
    falloff = np.asarray([[1./(.035+r)**2 for _,_,r in row] for row in nn])
    falloff /= falloff.sum(axis=1,keepdims=True)
    mesh.vertices.foreach_set('co',coords.ravel())
    for k in keys:
        p = _array(k.data,'co',3)
        drift = np.linalg.norm(p-xy,axis=1)
        assert np.isfinite(p).all() and drift.max()<3.,(k.name,drift.max())
        if k.name.startswith(('Cheek','Brow','Knit')):
            carry = ((p[ids]-xy[ids])*falloff[:,:,None]).sum(axis=1)
            p[rings] += (carry-(p[rings]-xy[rings]))*blend[rings,None]
        k.data.foreach_set('co',(p+shift).ravel())
    mesh.update()
    normals = _array(mesh.vertices,'normal',3)
    for _ in range(3):
        normals += (mean(normals)-normals)*weight[:,None]*.52
        normals /= np.maximum(1e-9,np.linalg.norm(normals,axis=1))[:,None]
    smoothed = (normals[ids]*falloff[:,:,None]).sum(axis=1)
    smoothed /= np.maximum(1e-9,np.linalg.norm(smoothed,axis=1))[:,None]
    normals[rings] += (smoothed-normals[rings])*blend[rings,None]
    for idx in np.where(rim&(z>ez+.14))[0]:
        source = old_lids.get(tuple(xy[idx]))
        if source is not None:
            normals[idx] += (source-normals[idx])*min(1.,(z[idx]-ez-.14)/.24)
    normals[~active]=0
    mesh.normals_split_custom_set_from_vertices(normals)
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    mesh.update()
    # A tiny subset of thin scan triangles can collapse at float precision
    # after smoothing. Check the final single-precision coordinates as well.
    triangles = _array(mesh.loops,'vertex_index',1,'i').reshape(-1,3)
    a,c,d = _array(mesh.vertices,'co',3)[triangles].transpose(1,0,2)
    degenerate = np.where(np.linalg.norm(np.cross(c-a,d-a),axis=1)<1e-9)[0]
    if len(degenerate):
        cleanup = bmesh.new()
        cleanup.from_mesh(mesh)
        cleanup.faces.ensure_lookup_table()
        bmesh.ops.delete(cleanup,geom=[cleanup.faces[i] for i in degenerate],context='FACES')
        cleanup.to_mesh(mesh)
        cleanup.free()
        mesh.update()
    assert mesh.has_custom_normals and mesh.uv_layers.active.name=='Atlas'
    assert all(v.groups for v in mesh.vertices)
    return dict(vertices=len(mesh.vertices),source_vertices=before,chart_welds=welded,collapsed_faces=len(slivers)+len(degenerate),
                bisected_edges=refined,refined_vertices=int((weight>.01).sum()),
                orbital_transfer=int((blend>0).sum()),morphs=len(keys)-1)

