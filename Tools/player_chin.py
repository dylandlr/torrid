"""Inset beard lining for the holes under the Brine scan, in rest centimetres."""
import bmesh
import numpy as np
from mathutils.kdtree import KDTree
from mathutils import Vector


def install(face,rig,ed):
    if ed=='Marl':
        return dict(vertices=0,triangles=0)
    assert ed=='Brine' and rig.data.bones.get('head')
    m=face.data
    before=len(m.vertices)
    start=len(m.polygons)
    slot=m.materials.find('VeyFace')
    assert slot>=0 and m.has_custom_normals
    head=face.vertex_groups['head'].index
    b=bmesh.new()
    b.from_mesh(m)
    b.verts.ensure_lookup_table()
    verts=list(b.verts)
    deform=b.verts.layers.deform.active
    uv=b.loops.layers.uv.active
    colors=b.verts.layers.float_color['Base']
    shapes=dict(b.verts.layers.shape.items())
    tree=KDTree(before)
    for v in verts:
        x,y,z=v.co
        if -10.5<y<-1 and 152.7<z<158.5 and v[deform].get(head,0)>.9:
            tree.insert(v.co,v.index)
    tree.balance()
    # A continuous U section running from beneath the chin into the neck.
    # Widths are inset from the intact left and right cheek silhouettes.
    path=[-9.32,-9.,-8.5,-8.,-7.,-6.,-5.,-4.,-.98]
    levels=[153.085,153.19,153.44,154.,154.7,155.6,156.6,157.6]
    radii=np.array([[0,.55,1.,1.25,1.35,1.45,1.45,1.2],
                    [0,.8,1.46,1.85,1.85,1.56,1.6,1.46],
                    [0,1.14,1.84,2.24,2.41,2.38,2.45,2.31],
                    [0,1.28,2.1,2.59,2.8,2.87,2.99,2.9],
                    [0,1.26,2.05,2.94,3.28,3.49,3.69,3.57],
                    [0,1.14,1.98,2.92,3.53,3.91,4.18,4.01],
                    [0,1.29,2.08,2.89,3.54,4.18,4.45,4.15],
                    [0,1.47,2.28,2.86,3.44,4.03,4.56,4.5],
                    [0,1.8,2.63,3.14,3.67,4.22,4.57,4.35]])
    rng=np.random.default_rng(5171)
    previous=None
    ny,nz=58,22
    tone=rng.uniform(.65,1.35,ny+1)
    for j,y in enumerate(np.linspace(path[0],path[-1],ny+1)):
        row=[]
        widths=[np.interp(y,path,col) for col in radii.T]
        for i in range(-nz,nz+1):
            rise=np.clip((y+3.)/1.24,0.,1.)
            z=153.045+(157.6-153.045+rise*1.96)*(i/nz)**2
            x=np.sign(i)*np.interp(z,levels,widths)
            # Keep the front edge recessed behind the painted goatee.
            p=Vector((x,y+max(0.,-8.5-y)*.63,z))
            v=b.verts.new(p)
            v[deform][head]=1.
            tint=tone[j]*rng.uniform(.85,1.13)
            v[colors]=(.025*tint,.016*tint,.012*tint,1.)
            near=tree.find_n(p,12)
            weights=[1/(d+.31)**2 for _,idx,d in near]
            total=sum(weights)
            for key in shapes.values():
                delta=Vector()
                for (_,idx,_),weight in zip(near,weights):
                    src=verts[idx]
                    delta+=(src[key]-src.co)*weight
                v[key]=p+delta/total
            row.append((v,(j/ny,.5+.5*i/nz)))
            if previous and i>-nz:
                k=i+nz
                quad=(previous[k-1],row[-2],row[-1],previous[k])
                for inds in ((0,1,2),(0,2,3)):
                    tri=[quad[t] for t in inds]
                    f=b.faces.new([a for a,_ in tri])
                    f.material_index=slot
                    f.smooth=True
                    for l,(_,st) in zip(f.loops,tri):
                        l[uv].uv=st
        previous=row
    b.normal_update()
    b.to_mesh(m)
    b.free()
    m.update()
    m.color_attributes.active_color=m.color_attributes['Base']
    keys=m.shape_keys.key_blocks
    motion=max((keys['Jaw'].data[i].co-keys['Basis'].data[i].co).length for i in range(before,len(m.vertices)))
    assert m.has_custom_normals and 0<motion<3.
    assert all(v.groups[0].group==head and v.groups[0].weight==1 for v in list(m.vertices)[before:])
    return dict(vertices=len(m.vertices)-before,triangles=len(m.polygons)-start,jaw_motion=motion,shapes=len(keys))

