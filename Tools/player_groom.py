"""Head-bound detail ribbons for Brine's brushed-back cut and Marl's braided crown.
Run after the socket edits. All lengths are rest-pose centimetres.
"""
from math import sin,cos,pi,tau,sqrt
from pathlib import Path
from random import Random
from collections import Counter
import bpy,bmesh
from mathutils import Vector as V,geometry
from mathutils.bvhtree import BVHTree
import numpy as np


def _material(man):
    mat=bpy.data.materials.new('Groom')
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    def node(kind,x,y):
        n=tree.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        return n
    link=tree.links.new
    out=node('OutputMaterial',600,200)
    bs=node('BsdfPrincipled',260,200)
    link(bs.outputs[0],out.inputs['Surface'])
    bs.inputs['Roughness'].default_value=.485
    bs.inputs['Specular IOR Level'].default_value=.265
    tex=node('TexImage',-780,-95)
    path=Path(__file__).resolve().parents[1]/'Art/Player/Weave/Locks.png'
    tex.image=bpy.data.images.load(str(path),check_existing=True)
    tex.image.colorspace_settings.name='Non-Color'
    tex.image.pack()
    cut=node('Math',-300,-85)
    cut.operation='GREATER_THAN'
    cut.inputs[1].default_value=.18
    link(tex.outputs['Color'],cut.inputs[0])
    link(cut.outputs[0],bs.inputs['Alpha'])
    tint=node('VertexColor',-770,290)
    tint.layer_name='Base'
    pigment=node('VectorMath',-315,340)
    pigment.operation='MULTIPLY'
    pigment.inputs[1].default_value=(.023,.017,.015) if man else (.055,.019,.014)
    link(tint.outputs['Color'],pigment.inputs[0])
    link(pigment.outputs[0],bs.inputs['Base Color'])
    return mat


def install(face,rig,ed):
    assert ed in ('Brine','Marl') and rig.data.bones.get('head')
    man=ed=='Brine'
    rng=Random(51901 if man else 89134)
    rand=rng.uniform
    mesh=face.data
    assert 'Groom' not in mesh.materials
    assert 'Groom' not in bpy.data.materials, 'Unbound Groom already present in scene'
    keys=mesh.shape_keys.key_blocks
    n=len(mesh.vertices)
    nf=len(mesh.polygons)
    def positions(k):
        arr=np.empty((len(k.data),3),dtype='f')
        k.data.foreach_get('co',arr.ravel())
        return arr
    original={k.name:positions(k) for k in keys}
    image=next(t.image for t in mesh.materials['Head'].node_tree.nodes
               if t.type=='TEX_IMAGE' and t.image.colorspace_settings.name=='sRGB')
    w,h=image.size
    pixels=np.empty((h,w,4),dtype='f')
    image.pixels.foreach_get(pixels.ravel())
    b=bmesh.new()
    b.from_mesh(mesh)
    tree=BVHTree.FromBMesh(b)
    painted=list(b.faces)
    uv=b.loops.layers.uv.active
    layers=list(b.verts.layers.shape.values())
    assert len(layers)==len(keys)
    colors=b.verts.layers.float_color['Base']
    deform=b.verts.layers.deform.active
    head=face.vertex_groups['head'].index
    mat_index=len(mesh.materials)
    mesh.materials.append(_material(man))
    counts=Counter()
    centre=V((0,.5,166))
    def sample(p,idx):
        poly=painted[idx]
        if poly.material_index!=mesh.materials.find('Head'):
            return False
        ls=poly.loops
        st=geometry.barycentric_transform(p,*(l.vert.co for l in ls),*(l[uv].uv.to_3d() for l in ls))
        u,v=int(st.x*w)%w,int(st.y*h)%h
        r,g,blue=pixels[max(0,v-2):v+3,max(0,u-2):u+3,:3].mean(axis=(0,1))
        return (r<.32 and (r-g<.091 or r<.21)) if man else (r<.325 and g<.15)

    def ribbon(kind,points,normals,width,twist):
        # Rotate the strip gently about its own tangent, leaving the root
        # under the sculpt and tapering to a real, nondegenerate final edge.
        col=rng.randrange(8)
        mid=(col+.5)/8
        span=rand(.048,.058)*rng.choice((-1,1))
        tone=rand(.73,1.02)
        tint=V((1,rand(.88,1.04),rand(.84,1.10)))
        prev=None
        for i,(p,normal) in enumerate(zip(points,normals)):
            t=i/(len(points)-1)
            axis=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
            side=axis.cross(normal).normalized()
            if abs(side.length)<.5:
                return
            angle=twist*(.24+.76*t)
            side=side*cos(angle)+axis.cross(side)*sin(angle)
            if prev and side.dot(last)<0:
                side=-side
            last=side
            half=width*.5*(.88+.16*sin(pi*t)-.77*t*t)
            shade=tint*(tone*(.59+.41*sqrt(t)))
            row=[]
            for s in (-1,1):
                pt=p+side*(s*half)
                vert=b.verts.new(pt)
                vert[colors]=(*shade,1.)
                vert[deform][head]=1.
                for layer in layers:
                    vert[layer]=pt
                row.append((vert,(mid+s*span,.95-.877*t)))
            if prev:
                # tangent x (tangent x normal) points inward
                quad=(prev[0],prev[1],row[1],row[0])
                for a,c,d in ((0,1,2),(0,2,3)):
                    tri=[quad[idx] for idx in (a,c,d)]
                    f=b.faces.new([item[0] for item in tri])
                    f.material_index=mat_index
                    f.smooth=True
                    for loop,item in zip(f.loops,tri):
                        loop[uv].uv=item[1]
            prev=row
        counts[kind]+=1

    def scalp(root,radial,kind):
        # Combing follows the painted arch. At the part, separate the
        # left and right flows. Behind the ears gather into the nape.
        x,y,z=root
        sign=-1 if x<0 else 1
        stray=kind=='flyaway'
        temple=kind=='temple'
        if man:
            flow=V((.28*sign+.14,1.0,min(.78,max(.06,(z-170)*.23)) if y<0 else -.8))
        else:
            flow=V((sign*(.91 if y<1 else -.26),1.,.35 if y<0 else -1.35))
        if temple:
            flow=V((.06*sign,1.,.065 if man else -.29))
        if y>3 and z<169:
            flow=V((-.11*x,0,-1))
        phase=rand(0,tau)
        slope=flow-radial*flow.dot(radial)
        if slope.length<.25:
            return
        along=slope.normalized()
        across=radial.cross(along)
        size=rand(2.35,4.65) if man else rand(1.36,3.13)
        height=rand(.11,.29) if man else rand(.085,.18)
        width=rand(.22,.48) if man else rand(.115,.25)
        if temple:
            size*=.69
            width*=.64
        if kind=='fringe':
            size*=.57
            width*=.58
            height*=1.18
        if stray:
            height*=rand(1.85,2.6)
            width=rand(.045,.137)
            size*=1.18
        bend=rand(-.19,.19)
        if not man:
            bend*=.72
        pts=[]
        normals=[]
        # Project a gently waved guide at each station. Blend toward the
        # underlying arc to cross grooves instead of folding into them.
        radius=(root-centre).length
        stations=8 if stray else 6
        for j in range(stations+1):
            t=j/stations
            travel=t*size
            side=bend*travel+.105*(sin(5*t+phase)-sin(phase))
            direction=(root-centre+along*travel+across*side).normalized()
            q,_,idx,_=tree.ray_cast(centre+direction*24,-direction)
            if q is None or abs((q-centre).length-radius)>(3.4 if kind=='fringe' else 1.38):
                return
            if kind!='fringe' and j==stations//2 and q.y<3 and q.z<172 and not sample(q,idx):
                return
            offset=height*(sin(pi*t*.94)+(.5*t if stray else 0))-.082*(1-t)**6
            pts.append(q+direction*offset)
            normals.append(direction)
        # Smooth the projected paths and keep roots pinned. Adjacent
        # painted locks can have deep valleys when crossing the part.
        for _ in range(2):
            pts=[pts[0]]+[(a+2*b+c)*.25 for a,b,c in zip(pts,pts[1:],pts[2:])]+[pts[-1]]
        ribbon(kind,pts,normals,width,rand(-.54,.54))

    # Equal-area seeds ensure the crown and sides receive comparable density.
    count=4950 if man else 3200
    for i in range(count):
        a=i*2.3999632297+rand(-.012,.012)
        z=(i+.5)*2/count-1
        r=sqrt(1-z*z)
        direction=V((r*cos(a),r*sin(a),z))
        p,_,idx,_=tree.ray_cast(centre+direction*24,-direction)
        if p is None:
            continue
        x,y,z=p
        if y<2 and z<165 or y>=2 and z<(159 if man else 155):
            continue
        if y<0 and z<170.7 and abs(x)<(5.6 if man else 5.9):
            continue
        if not sample(p,idx):
            continue
        temple=y<0 and z<171
        kind='temple' if temple else ('crown' if z>171 else 'nape')
        scalp(p,direction,kind)
        if rng.random()<(.175 if man else .128):
            scalp(p,direction,'flyaway')

    # Locate the actual forehead transition by walking up the front of
    # the painted scalp, then draw a sparse leading edge below the cut.
    for j in range(195):
        x=rand(-5.5,5.5)
        for k in range(44):
            z=170.9+.098*k+rand(-.032,.032)
            q,_,idx,_=tree.ray_cast((x,-25,z),(0,1,0))
            if q is None or q.y>-3 or not sample(q,idx):
                continue
            p,_,_,_=tree.ray_cast((x,-25,z-rand(.06,.28)),(0,1,0))
            if p and (p-q).length<.74:
                scalp(p,(p-centre).normalized(),'fringe')
            break

    if man:
        # Along the downward-facing jaw band, curl the beard under the
        # mandible. Rays from below avoid picking the cheek or lower lip.
        for _ in range(460):
            side=rng.choice((-1,1))
            x=side*rand(1.1,5.9)
            y=-9.58+abs(x)*.65+rand(-1.35,.12)
            root,nrm,idx,_=tree.ray_cast((x,y,149),(0,0,1))
            if root is None or root.z>156.65 or root.z<152 or nrm.z>-.25:
                continue
            if not sample(root,idx):
                continue
            axis=V((rand(-.32,.32)-side*.30,1.,.23)).normalized()
            d=V((side*.23,-.26,-1)).normalized()
            length=rand(.47,1.1)
            pts=[root+axis*(length*t)+d*(.27*sin(t*2.48)-.04) for t in (0,.28,.5,.79,1)]
            ribbon('jaw',pts,[d]*5,rand(.11,.26),rand(-.58,.58))
        # Fill short side whiskers around the shadow of the jawbone.
        for side in (-1,1):
            for _ in range(135):
                y=rand(-7.96,-4.48)
                z=rand(154.17,155.59)+.16*(y+7.)
                root,nrm,idx,_=tree.ray_cast((20*side,y,z),(-side,0,0))
                if root is None or abs(root.x)<2 or abs(root.x)>5.85:
                    continue
                d=V((side,-.25,0)).normalized()
                downward=V((-.26*side,rand(-.06,.44),-1)).normalized()
                length=rand(.44,.86)
                pts=[root+downward*(length*t)+d*(.215*sin(t*2.5)-.033) for t in (0,.28,.5,.79,1)]
                ribbon('jaw',pts,[d]*5,rand(.13,.255),rand(-.44,.44))
        # Short downturned hairs in the painted beard only. Keep clear
        # of mobile lips and the opening between the jaw and the neck.
        for _ in range(2600):
            angle=rand(-1.27,1.27)
            z=rand(153.3,161.55)
            d=V((sin(angle),-cos(angle),0))
            anchor=V((0,0,z))
            p,normal,idx,_=tree.ray_cast(anchor+d*22,-d)
            if p is None or not sample(p,idx):
                continue
            x,y,z=p
            if abs(x)<3.1 and z>155.45 or abs(x)>6.4 or y>-2.25 or y<-10.8:
                continue
            if abs(x)>3 and z>158.4+.83*(abs(x)-3):
                continue
            if normal.dot(d)<.18:
                continue
            direction=V((-.105*x+rand(-.23,.23),-.12,-1)).normalized()
            size=rand(.34,.92)
            points=[]
            normals=[]
            for t in (0,.23,.48,.75,1):
                points.append(p+direction*(size*t)+d*(-.045+.22*sin(t*2.05)))
                normals.append(d)
            ribbon('beard',points,normals,rand(.08,.23),rand(-.68,.68))

    b.normal_update()
    b.to_mesh(mesh)
    b.free()
    mesh.update()
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    assert mesh.has_custom_normals
    basis=positions(keys['Basis'])[n:]
    for k in keys:
        pos=positions(k)
        assert np.array_equal(pos[:n],original[k.name]),k.name
        assert np.array_equal(pos[n:],basis),k.name
    assert all(len(v.groups)==1 and v.groups[0].group==head and v.groups[0].weight==1
               for v in list(mesh.vertices)[n:])
    assert counts['crown'] and counts['flyaway'] and counts['temple']
    return dict(cards=dict(counts),vertices=len(basis),triangles=len(mesh.polygons)-nf,
                unchanged_shapes=len(keys),mask='Locks.png',seed=51901 if man else 89134)

