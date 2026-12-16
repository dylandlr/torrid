"""Inset ocular anatomy for the two cut heads. Rest space is centimetres, front -Y."""
from math import pi, sin, cos, asin, sqrt, tau
from pathlib import Path
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, geometry
from mathutils.bvhtree import BVHTree


def _material(name, iris):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.inputs['Roughness'].default_value = dict(Cornea=.066, Sclera=.25, Iris=.32, VeyFace=.57)[name]
    if name == 'Iris':
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(Path(iris).resolve()), check_existing=True)
        links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    elif name == 'Cornea':
        shader.inputs['Base Color'].default_value = (.01, .01, .01, 1)
        glass = nodes.new('ShaderNodeBsdfTransparent')
        mix = nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = .22
        links.new(glass.outputs[0], mix.inputs[1])
        links.new(shader.outputs[0], mix.inputs[2])
        shader = mix
    else:
        attr = nodes.new('ShaderNodeVertexColor')
        attr.layer_name = 'Base'
        links.new(attr.outputs['Color'], shader.inputs['Base Color'])
    links.new(shader.outputs[0], out.inputs['Surface'])
    return mat


def install(face, rig, ed, iris_path):
    """Preserve the player's mesh, head weights, UVs and speech shapes."""
    assert ed in ('Brine','Marl') and rig.data.bones.get('head')
    assert 'Iris' not in face.data.materials, 'An orbit is already installed on this head'
    man = ed == 'Brine'
    ex, ez, front, width, R = (2.74,165.53,-8.06,1.065,1.235) if man else (3.03,165.25,-9.83,1.185,1.30)
    mesh = face.data
    keys = mesh.shape_keys.key_blocks
    directions = dict(LookX=(.242,'Z'),LookNX=(-.242,'Z'),LookUp=(-.177,'X'),LookDown=(.192,'X'))
    ocular = ['LidL','LidR'] + [name+side for name in directions for side in ('','L','R')]
    coords = np.empty(3 * len(mesh.vertices),dtype='f')
    keys['Basis'].data.foreach_get('co', coords)
    for name in ocular:
        if name not in keys:
            face.shape_key_add(name=name,from_mix=False)
        keys[name].data.foreach_set('co',coords)
    for name in ('VeyFace','Iris','Sclera','Cornea'):
        mat = _material(name,iris_path)
        if name not in mesh.materials:
            mesh.materials.append(mat)
    # Sample the actual texture along the orbital margin for the skin transition.
    # The original source atlas is an 8-bit sRGB paint layer. Decode its
    # sampled values before writing to linear point color attributes.
    image = next(n.image for n in mesh.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image.colorspace_settings.name=='sRGB')
    w,h = image.size
    pixels = np.empty(h*w*4,dtype='f')
    image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(h,w,4)
    b = bmesh.new()
    b.from_mesh(mesh)
    tree = BVHTree.FromBMesh(b)
    skin_faces = list(b.faces)
    uv = b.loops.layers.uv.active
    colors = b.verts.layers.float_color['Base']
    deform = b.verts.layers.deform.active
    head = face.vertex_groups['head'].index
    layers = dict(b.verts.layers.shape.items())

    # Original coordinates and smooth normals stay immutable while the
    # underlying socket is recessed, including UVs split across seams.
    skin_cache = {}
    feather = []
    def surface(x,z):
        p, _, index, _ = tree.ray_cast((x,-25,z),(0,1,0))
        if p is None:
            return front, Vector((.21,.11,.08)), Vector((0,-1,0))
        if index not in skin_cache:
            tri = skin_faces[index].loops
            skin_cache[index] = ([mesh.vertices[l.vert.index].co.copy() for l in tri],
                                 [l[uv].uv.to_3d() for l in tri],
                                 [mesh.vertices[l.vert.index].normal.copy() for l in tri])
        verts, tex, normals = skin_cache[index]
        st = geometry.barycentric_transform(p,*verts,*tex)
        normal = geometry.barycentric_transform(p,*verts,*normals).normalized()
        i,j = int(st.x*w)%w,int(st.y*h)%h
        rgb = pixels[max(0,j-3):j+4,max(0,i-3):i+4,:3].mean(axis=(0,1))
        return p.y, Vector(((rgb+.055)/1.055)**2.4), normal

    def vertex(p, color, poses=None):
        v = b.verts.new(p)
        v[colors] = (*color,1)
        v[deform][head] = 1
        for layer in layers.values():
            v[layer] = p
        if poses:
            for name,target in poses.items():
                v[layers[name]] = target
        return v

    def polygon(vs, name, st=None, reverse=False):
        f = b.faces.new(vs[::-1] if reverse else vs)
        f.material_index = mesh.materials.find(name)
        f.smooth = True
        if st is None:
            st = ((0,0),(1,0),(1,1),(0,1))[:len(vs)]
        for l,t in zip(f.loops,st[::-1] if reverse else st):
            l[uv].uv = t

    # Remove the illustrated eyes including the deep folds of the scanned shell.
    cut = []
    for f in b.faces:
        x,y,z = f.calc_center_median()
        socket = ((abs(x)-ex)/(1.29 if man else 1.675))**2 + ((z-ez)/(.685 if man else .72))**2
        # Brine has a raised scar fragment embedded in the right upper lid.
        fragment = man and ((x-3.08)/.26)**2+((z-ez-.755)/.212)**2<1
        if y < -4 and (socket<1 or fragment):
            cut.append(f)
    assert len(cut)>100
    # Keep the original BVH indices stable while sampling the skin.
    # Recess the surviving scanned tissue just beneath the rim. This keeps
    # protruding fragments of the illustrated waterline from cutting through
    # a closed eyelid, including while eyebrows and cheek poses are active.
    outer = 1.72 if man else 2.075
    for v in b.verts:
        x,y,z = v.co
        if y >= -4 or abs(z-ez)>1.18:
            continue
        d = sqrt(((abs(x)-ex)/outer)**2 + ((z-ez-.045*(abs(x)-ex)/outer)/1.09)**2)
        weight = min(1,max(0,(.938-d)/.145))
        if weight:
            push = (.217 if man else .27)*weight**2*(3-2*weight)
            v.co.y += push
            for layer in layers.values():
                v[layer].y += push
    rotations = {name:Matrix.Rotation(a,3,axis) for name,(a,axis) in directions.items()}
    for s,side in ((-1,'L'),(1,'R')):
        center = Vector((s*ex,front+R,ez))
        def eye_vertex(q,col):
            poses = {}
            for name,matrix in rotations.items():
                poses[name] = poses[name+side] = center + matrix @ q
            return vertex(center+q,col,poses)

        # Shared limbus between iris and sclera. The transparent dome bridges
        # the lens recess and the shallow ring along the limbus.
        radius = .571 if man else .595
        edge = asin(radius/R)
        step = 64
        for cap in (False,True):
            angles = [edge*i/10 for i in range(11)]
            if not cap:
                angles += [edge+(pi-edge)*i/33 for i in range(1,34)]
            prev = None
            for j,a in enumerate(angles):
                ring, sts = [], []
                r = R*sin(a)
                axis = -R*cos(a)
                if cap:
                    axis -= .009 + .073*(1-(r/radius)**2)**2
                elif a<edge:
                    axis += .049*(1-(r/radius)**2)
                for i in range(step):
                    phi = tau*i/step
                    dx,dz = r*cos(phi),r*sin(phi)
                    q = Vector((dx,axis,dz))
                    tint = min(1, max(0, (abs(dx)-.48)*1.48))
                    occlusion = 1 - .50*max(0,min(1,dz/.46)) - .42*tint
                    color = Vector((.49,.423-.086*tint,.37-.075*tint))*occlusion
                    if j in (0,len(angles)-1) and i and (not cap or j==0):
                        ring.append(ring[0])
                    else:
                        ring.append(eye_vertex(q,color))
                    sts.append((.5+.496*dx/radius,.5+.496*dz/radius))
                if prev:
                    for i in range(step):
                        k = (i+1)%step
                        vs = [prev[i],ring[i],ring[k],prev[k]]
                        st = [last[i],sts[i],sts[k],last[k]]
                        if vs[0]==vs[-1]:
                            vs.pop(); st.pop()
                        if vs[1]==vs[2]:
                            vs.pop(2); st.pop(2)
                        material = 'Cornea' if cap else ('Iris' if a<=edge else 'Sclera')
                        polygon(vs,material,st if material=='Iris' else None)
                prev,last = ring,sts

        # Lids wrap the spherical support during both blink poses. Root and
        # margin sit at different depths, so their swept surfaces overlap.
        n = 96
        prev = None
        for j,t in enumerate((0,.022,.05,.09,.15,.24,.34,.44,.54,.65,.76,.84,.90,.95,1)):
            ring = []
            for i in range(n):
                ph = i*tau/n
                u,v = cos(ph),sin(ph)
                top = v>=0
                raise_z = .045*u
                edge_z = raise_z + v*(.402 if top else .352)*(1-.125*u)*abs(v)**.37
                seam = raise_z - .102*v*v - .041*v
                border_z = (1.09 if top else 1.25)*v + raise_z
                x = s*(ex+u*(width+(outer-width)*t))
                y_skin,tone,normal = surface(s*(ex+u*outer),ez+border_z)
                _,cheek,_ = surface(s*(ex+u*(outer+.12)),ez-1.61+.31*u*u)
                # A narrow transition across the lower orbital ridge picks
                # up the surrounding cheek tone instead of a dark painted ring.
                wrap = min(1,max(0,(t-.33)/.57))
                wrap = wrap*wrap*(3-2*wrap)
                # A softly recessed sulcus above the upper lid and a flatter
                # lower lid transition both run out into the sampled skin.
                def eyelid(dz):
                    z = dz*(1-t) + border_z*t
                    support = front + R - sqrt(max(.02,R*R-(x-s*ex)**2-z*z))
                    base = front + (.27 if u>0 else .19)*u*u
                    margin = min(support,base)
                    weight = min(1,max(0,(t-.16)/.72))
                    weight = weight**2*(3-2*weight)
                    offset = (.094,.135,.166,.18,.19,.175,.15,.123,.117,.102,.084,.05,.029,.012,-.023)[j]
                    if not top:
                        offset = (.095,.121,.132,.13,.119,.11,.096,.08,.063,.054,.043,.029,.018,.008,-.022)[j]
                    local,_,_ = surface(x,ez+z)
                    local_weight = max(0,min(1,(t-.46)/.47))
                    depth = y_skin*(1-local_weight)+local*local_weight
                    y = margin*(1-weight) + depth*weight - offset
                    if top:
                        y += .046*max(0,1-abs(t-.44)/.12)*v
                    return Vector((x,y,ez+z))
                p = eyelid(edge_z)
                closed = eyelid(seam)
                if j<=1:
                    color = Vector((.105,.03,.022) if top else (.308,.128,.104))
                elif j==2 and top:
                    color = Vector((.018,.007,.005))
                else:
                    local, sampled, normal = surface(x,p.z)
                    # Stay clear of the old painted waterline. Fade into
                    # spatially local albedo only on the final blending rings.
                    skin = tone.lerp(sampled,.84*wrap)
                    if top:
                        color = skin.lerp(cheek,.19*(1-wrap))*(.86+.14*t)
                    else:
                        color = skin.lerp(cheek,(.55+.09*sin(t*pi))*(1-wrap))
                    color += Vector((.013,.003,.001))*(1-wrap)
                brow = p + Vector((s*.05,0,.49))*(t*t*max(0,v))
                ring.append(vertex(p,color,{'Lid'+side:closed,'Brow'+side:brow}))
                if wrap and normal.y<-.15:
                    feather.append((ring[-1],normal,wrap))
            if prev:
                for i in range(n):
                    k = (i+1)%n
                    polygon([prev[i],ring[i],ring[k],prev[k]],'VeyFace',reverse=s<0)
            if j==2:
                roots = ring
            prev = ring
        # Tapered swept upper lashes on the same mobile margin.
        for i in range(2,n//2-4):
            root = roots[i]
            k = i+1
            dv = (roots[k].co-root.co)*.23
            u = cos(tau*i/n)
            length = (.205 if man else .266)*(1+.18*sin(2.31*i))*(1+.28*u)
            prev = None
            for t in (0,.45,.76,1):
                row = []
                for sign in (-1,1):
                    shift = sign*dv*(1-.95*t)
                    delta = Vector((.4*u+.32,-1,.51*t-.13))*length*t
                    p = root.co + shift + delta
                    q = root[layers['Lid'+side]] + shift + Vector((delta.x,delta.y,-length*t*.5))
                    row.append(vertex(p,(.015,.005,.003),{'Lid'+side:q}))
                if prev:
                    polygon([prev[0],row[0],row[1],prev[1]],'VeyFace',reverse=s<0)
                prev = row
    bmesh.ops.delete(b,geom=cut,context='FACES')
    bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
    b.normal_update()
    b.verts.index_update()
    # Transfer only the custom normals needed at the skin contact, leaving
    # the globe, tear film, lashes and the entire original head untouched.
    blends = [(v.index,v.normal.lerp(n,a).normalized()) for v,n,a in feather]
    b.to_mesh(mesh)
    b.free()
    mesh.update()
    normals = np.zeros((len(mesh.vertices),3),dtype='f')
    for idx,n in blends:
        normals[idx] = n
    mesh.normals_split_custom_set_from_vertices(normals)
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    coords = np.empty(3*len(mesh.vertices),dtype='f')
    keys['Basis'].data.foreach_get('co',coords)
    result = {}
    for name in ocular:
        arr = np.empty_like(coords)
        keys[name].data.foreach_get('co',arr)
        delta = np.linalg.norm((arr-coords).reshape(-1,3),axis=1)
        assert np.isfinite(delta).all() and .12 < delta.max() < 1.1, (name,delta.max())
        result[name] = int((delta>.01).sum())
    for key in list(keys)[1:]:
        key.value = 0.
    return result

