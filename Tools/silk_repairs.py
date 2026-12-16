"""Small defects in the Enamel scan at the nose, temple and brow."""
from pathlib import Path
import sys,bpy,bmesh,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]

def groups(edges):
    links={}
    for e in edges:
        for v in e.verts:
            links.setdefault(v,set()).add(e)
    left=set(edges)
    while left:
        edge=left.pop();isle={edge};stack=[edge]
        while stack:
            for v in stack.pop().verts:
                nxt=links[v]&left
                stack.extend(nxt)
                isle.update(nxt)
                left-=nxt
        yield isle

def loops(b,ed):
    # Genuine holes have three different neighboring triangles. Require
    # closed, consistently wound perimeters. Exclude oral cuts, detached
    # brow clusters and the much larger animated socket openings.
    def local(v):
        x,y,z=v.co
        return y<-4.2 and 162.<z<(166.70 if ed=='Marl' else 169.1) and abs(x)<6.35
    edges={e for e in b.edges if e.is_boundary and e.link_faces[0].material_index==0 and local(e.verts[0]) and local(e.verts[1])}
    for ring in sorted(groups(edges),key=lambda ring:min(e.index for e in ring)):
        if len(ring)!=3 or len({e.link_faces[0] for e in ring})!=3:continue
        reverse={l.link_loop_next.vert:l.vert for e in ring for l in e.link_loops}
        if len(reverse)!=3 or set(reverse)!=set(reverse.values()):continue
        a=min(reverse,key=lambda v:v.index);b1=reverse[a];c=reverse[b1]
        if max(e.calc_length() for e in ring)>.385:continue
        if min(len(v.link_faces) for v in reverse)<2:continue
        yield (a,b1,c),sorted(ring,key=lambda e:e.index)

def patch_uv(verts,ring,uv):
    # Use a single continuous UV chart. Across a cut, extrapolate the
    # closest fitted triangle into that chart's texture gutter. Never
    # interpolate through unrelated texels in a different atlas island.
    import itertools
    from mathutils.geometry import barycentric_transform
    options=[]
    for v in verts:
        candidates={tuple(l[uv].uv) for l in v.link_loops if l.face.material_index==0}
        options.append(sorted(candidates))
    def cost(coords):
        a,b,c=coords
        diameter=max((x-y).length for x,y in ((a,b),(b,c),(c,a)))
        area=abs((b-a).cross(c-a))
        return diameter,area
    best=min((tuple(V(x) for x in q) for q in itertools.product(*options)),
             key=lambda pts:cost(pts)[0])
    span,area=cost(best)
    if span<.006 and area>2.e-9:return best,'continuous'
    trials=[]
    for e in ring:
        f=e.link_faces[0]
        old=[l.vert.co for l in f.loops];st=[l[uv].uv.to_3d() for l in f.loops]
        if (old[1]-old[0]).cross(old[2]-old[0]).length<1.e-8:continue
        pts=tuple(barycentric_transform(v.co,*old,*st).to_2d() for v in verts)
        span,area=cost(pts)
        if span<.008 and area>2.e-9 and all(0<=val<=1 for p in pts for val in p):
            trials.append((span**2/area,pts))
    if trials:return min(trials,key=lambda x:x[0])[1],'gutter'
    # Near-collinear UV slits can be narrower than one texel. Pull the
    # sampled triangle a fraction of a pixel into the neighboring island.
    f=ring[0].link_faces[0]
    p=sum((l[uv].uv for l in f.loops),V((0.,0.)))/3
    return (p,p+V((.000115,0)),p+V((0,.000115))),'micro'

def read(data,attr,n,kind='f'):
    a=np.empty((len(data),n),dtype=kind);data.foreach_get(attr,a.ravel())
    return a

def install(face,rig,ed):
    assert ed in ('Marl','Brine') and rig.data.bones.get('head')
    mesh=face.data
    keys=mesh.shape_keys.key_blocks
    assert len(keys)==39 and mesh.materials.find('Head')==0 and mesh.has_custom_normals
    before=len(mesh.vertices);old_faces=len(mesh.polygons)
    prev=read(mesh.corner_normals,'vector',3)
    order=read(mesh.loops,'vertex_index',1,'i').ravel()
    b=bmesh.new();b.from_mesh(mesh);b.normal_update()
    uv=b.loops.layers.uv.active
    additions=[];custom=[];stats=Counter()
    for verts,ring in list(loops(b,ed)):
        if b.faces.get(verts):continue
        a,bb,c=verts
        normal=(bb.co-a.co).cross(c.co-a.co)
        if normal.length<.0000001:continue
        st,kind=patch_uv(verts,ring,uv)
        triangle=b.faces.new(verts);triangle.material_index=0
        triangle.smooth=True;triangle.normal_update()
        for l,uv_value in zip(triangle.loops,st):
            l[uv].uv=uv_value
            surrounding=[prev[q.index] for q in l.vert.link_loops if q.face!=triangle and q.face.material_index==0 and 0<=q.index<len(prev)]
            n=V(np.mean(surrounding,axis=0)) if surrounding else l.vert.normal.copy()
            if n.length<.01:n=triangle.normal.copy()
            custom.append(n.normalized()[:])
        additions.append([v.index for v in verts])
        stats[kind]+=1
    if not additions:
        b.free();return {'holes':0}
    b.normal_update();b.to_mesh(mesh);b.free();mesh.update()
    assert len(mesh.vertices)==before and len(mesh.polygons)==old_faces+len(additions)
    indices=read(mesh.loops,'vertex_index',1,'i').ravel()
    assert np.array_equal(indices[:len(order)],order)
    assert np.array_equal(indices[len(order):],np.array(additions).ravel())
    new=np.vstack((prev,np.asarray(custom,'f')))
    # Blender encodes split normals relative to their corner fan. Editing a fan
    # invalidates that encoding only at its own vertices. Solve on a copy so
    # that unrelated triangles, including hair cards, keep their exact bytes.
    temp=mesh.copy()
    try:
        temp.normals_split_custom_set(new)
        ids=np.flatnonzero(np.isin(indices,additions))
        for i in ids:
            mesh.attributes['custom_normal'].data[i].value=temp.attributes['custom_normal'].data[i].value[:]
        for i in set(mesh.loops[int(ix)].edge_index for ix in ids):
            mesh.edges[i].use_edge_sharp=temp.edges[i].use_edge_sharp
    finally:
        bpy.data.meshes.remove(temp)
    mesh.update()
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    assert len(mesh.shape_keys.key_blocks)==39 and mesh.has_custom_normals
    return {'holes':len(additions),'charts':dict(stats),'triangles':additions}
def verify(face,ed):
    mesh=face.data
    def stamp():
        return [hash(read(k.data,'co',3).tobytes()) for k in mesh.shape_keys.key_blocks]
    prev=stamp()
    normal=read(mesh.corner_normals,'vector',3)
    uv=read(mesh.uv_layers.active.data,'uv',2)
    report=install(face,face.parent,ed)
    print(ed)
    assert prev==stamp() and np.array_equal(uv,read(mesh.uv_layers.active.data,'uv',2)[:len(uv)])
    drift=np.linalg.norm(normal-read(mesh.corner_normals,'vector',3)[:len(normal)],axis=1)
    print('normal delta',np.max(drift),np.count_nonzero(drift>.001),flush=True)
    assert np.max(drift)<.001
    assert np.max(drift[~np.isin(read(mesh.loops,'vertex_index',1,'i')[:len(normal)].ravel(),report['triangles'])])==0
    
    b=bmesh.new();b.from_mesh(mesh)
    assert not list(loops(b,ed))
    b.free()
    patch=np.array(report['triangles'])
    keys=mesh.shape_keys.key_blocks
    minimum=1.
    for key in keys:
        xyz=read(key.data,'co',3)[patch]
        cp=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        magnitude=np.linalg.norm(cp,axis=1)
        minimum=min(minimum,float(magnitude.min()))
        if key==keys[0]:
            co=read(key.data,'co',3)
            tri=read(mesh.loops,'vertex_index',1,'i').reshape(-1,3)
            # Translate to eye level in the ray test so sub-pixel slivers
            # retain precision in Blender's single-precision BVH.
            co[:,2]-=165.
            xyz[:,:,2]-=165.
            pre=BVHTree.FromPolygons(co,tri[:-len(patch)],all_triangles=True)
            post=BVHTree.FromPolygons(co,tri,all_triangles=True)
            # Cast through each repaired face from the outside, additionally
            # probing the visible defects directly from the front.
            for i,xyz_i in enumerate(xyz):
                direction=V(cp[i]).normalized()
                p=V(xyz_i.mean(0))
                _,_,index,dist=post.ray_cast(p+direction*.00010,-direction)
                if index!=len(tri)-len(patch)+i:
                    local=xyz_i-xyz_i[0]
                    isolated=BVHTree.FromPolygons(local,[(0,1,2)],all_triangles=True)
                    hit=isolated.ray_cast(V(local.mean(0))+direction*.0001,-direction)
                    assert hit[2]==0 and magnitude[i]<1.e-5,(i,index,dist,magnitude[i])
                if abs(p.x)<.7 or abs(p.x)>4.25:
                    pos=(p.x,-22.,p.z)
                    old=pre.ray_cast(pos,(0,1,0))[0]
                    new=post.ray_cast(pos,(0,1,0))[0]
                    print('sample',np.round(p+V((0,0,165)),3),'old',round(old.y,3) if old else 'open','new',round(new.y,3))
                    if abs(p.x)<.7:assert abs(new.y-p.y)<.0001 and old.y>new.y+.01
    print('min cross',minimum,flush=True)
    assert minimum>1.e-8

if __name__=='__main__':
    for ed in ('Marl','Brine'):
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Enamel'/ed/'Sculpt.blend'),load_ui=False)
        face=bpy.data.objects['SK_Rigger_Enamel']
        verify(face,ed)

