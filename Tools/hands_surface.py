"""Local material and proxy hand surfacing for hands_rig.py. Runs inside Blender."""
import bpy
import numpy as np
import bmesh
import math
from mathutils import Vector as V
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))

def material_study(mats,art):
    # The cuff and ornament study reference three actual 1k project materials.
    for i,name,power in ((3,"Selvedge",.87),(7,"Scion",.93),(8,"Kiln",.5)):
        shader=mats[i].node_tree
        bs=shader.nodes.get("Principled BSDF")
        tex=shader.nodes.new("ShaderNodeTexImage")
        tex.image=bpy.data.images.load(str(art/"Drought"/f"T_{name}_B.png"))
        tex.image.pack()
        tex.location=(-710,330)
        mix=shader.nodes.new("ShaderNodeMixRGB")
        mix.inputs[0].default_value=power
        mix.inputs[1].default_value=bs.inputs["Base Color"].default_value
        shader.links.new(tex.outputs["Color"],mix.inputs[2])
        shader.links.new(mix.outputs["Color"],bs.inputs["Base Color"])
        mix.location=(-355,390)
        bump=shader.nodes.new("ShaderNodeBump")
        bump.location=(-330,-120)
        bump.inputs["Strength"].default_value=.23
        bump.inputs["Distance"].default_value=.043
        shader.links.new(tex.outputs["Color"],bump.inputs["Height"])
        shader.links.new(bump.outputs["Normal"],bs.inputs["Normal"])
    for i in (0,1,4,5,6):
        shader=mats[i].node_tree
        bs=shader.nodes.get("Principled BSDF")
        if i<2:
            bs.inputs["Subsurface Weight"].default_value= .09
            bs.inputs["Subsurface Scale"].default_value=.21
        coord=shader.nodes.new("ShaderNodeTexCoord")
        coord.location=(-930,120)
        noise=shader.nodes.new("ShaderNodeTexNoise")
        noise.location=(-710,200)
        noise.inputs["Scale"].default_value=196 if i<2 else 83
        noise.inputs["Detail"].default_value=3
        shader.links.new(coord.outputs["Generated"],noise.inputs["Vector"])
        bump=shader.nodes.new("ShaderNodeBump")
        bump.location=(-338,-71)
        bump.inputs["Strength"].default_value=.19 if i<2 else .38
        bump.inputs["Distance"].default_value=.019 if i<2 else .058
        shader.links.new(noise.outputs["Fac"],bump.inputs["Height"])
        shader.links.new(bump.outputs["Normal"],bs.inputs["Normal"])
        ramp=shader.nodes.new("ShaderNodeValToRGB")
        ramp.location=(-384,363)
        col=bs.inputs["Base Color"].default_value[:]
        ramp.color_ramp.elements[0].color=tuple(c*.68 for c in col[:3])+(1.,)
        ramp.color_ramp.elements[1].color=tuple(c*1.16 for c in col[:3])+(1.,)
        shader.links.new(noise.outputs["Fac"],ramp.inputs[0])
        shader.links.new(ramp.outputs["Color"],bs.inputs["Base Color"])

def cuff_uv(obj,w):
    m=obj.data
    layer=m.uv_layers.new(name="Cuff study")
    uv=layer.data
    for p in m.polygons:
        pp=[m.vertices[m.loops[j].vertex_index].co-w for j in p.loop_indices]
        theta=[math.atan2(v.z,v.x)/(2*math.pi) for v in pp]
        for k,j in enumerate(p.loop_indices):
            if p.material_index==3:
                u=theta[k]
                if max(theta)-min(theta)>.5 and u<0:
                    u+=1
                v=.46+pp[k].y/20.
            else:
                u=.27+pp[k].x/6.
                v=.44+(pp[k].y+6.)/6.
            uv[j].uv=(u,v)

def pad(skin,points,parent,pad):
    a,b=points[-2:]
    d=(b-a).normalized()
    z=d.cross(Z).normalized().cross(d)
    skin.oval(a.lerp(b,.57)+z*pad*.28,pad*.68,(b-a).length*.385,pad*.58,
              {parent:1},0,Y.rotation_difference(d))

def web(skin,w,t,s):
    skin.oval(w+V((1.88*s,3.35,.67)),1.65,2.62,1.39,{"hand"+t:.71,"thumb_01"+t:.29},0)
    skin.oval(w+V((-1.84*s,3.7,.5)),1.42,2.54,1.23,{"hand"+t:.83,"meta_pinky"+t:.17},0)
    skin.oval(w+V((3.39*s,5.38,.45)),1.2,1.75,.81,{"meta_index"+t:.47,"thumb_01"+t:.53},0)

def surface(obj,src,w,t,s,digits,rig,mats):
    # Fuse pads into the palm for this bake. Skin transfer is a starting point for retopology.
    obj.modifiers.clear()
    obj.vertex_groups.clear()
    obj.data.remesh_voxel_size=.135
    obj.data.use_remesh_preserve_volume=True
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.ops.object.voxel_remesh()
    m=obj.data
    bm=bmesh.new()
    bm.from_mesh(m)
    for _ in range(5):
        bmesh.ops.smooth_vert(bm,verts=bm.verts[:],factor=.53,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.to_mesh(m)
    bm.free()
    m.materials.clear()
    for mat in mats:
        m.materials.append(mat)
    tree=KDTree(len(src.v))
    for i,p in enumerate(src.v):
        tree.insert(p,i)
    tree.balance()
    vg={n:obj.vertex_groups.new(name=n) for n in sorted({n for v in src.weights for n in v})}
    # Brush-like contact folds are shallow on purpose. Keep the silhouette legible at camera distance.
    tint=m.color_attributes.new(name="Fold",type="FLOAT_COLOR",domain="POINT")
    groups=list(vg)
    columns={n:i for i,n in enumerate(groups)}
    ws=np.zeros((len(groups),len(m.vertices)),dtype=np.float64)
    for v in m.vertices:
        weights={}
        for _,j,distance in tree.find_n(v.co,8):
            for n,u in src.weights[j].items():
                weights[n]=weights.get(n,0.)+u/(.0036+distance*distance)
        weights=sorted(weights.items(),key=lambda x:-x[1])[:4]
        total=sum(u for n,u in weights)
        for n,u in weights:
            if u>0:
                ws[columns[n],v.index]=u/total
        x,y,z=v.co-w
        x*=s
        depth=0.
        if z>.1 and -1.45<y<8.:
            if y<1.25:
                depth+=.041*math.exp(-((y+.13+.038*x*x)/.094)**2)
                depth+=.027*math.exp(-((y+.57+.026*x*x)/.127)**2)
            if y>1:
                if 1.25<y<6.55:
                    depth+=.074*math.exp(-((x+.09-.194*(y-2.07)**2)/.114)**2)*min(1.,y-1.22,6.61-y)
                if x<2.12:
                    depth+=.059*math.exp(-((y-5.47+.167*x-.05*x*x)/.105)**2)*min(1.,2.14-x)
                if x>-.95:
                    depth+=.056*math.exp(-((y-6.42-.19*x+.011*x*x)/.113)**2)*min(1.,x+.96)
            v.co.z-=depth
        if y>7.6:
            for i,(name,joints) in enumerate(digits.items()):
                faces=(joints[1:3] if i!=4 else joints[2:3])
                for joint in faces:
                    a,b,c=v.co-joint
                    if abs(a)<.86 and abs(b)<.5:
                        crease=.048*math.exp(-((b+.11*a*a)/.088)**2)+.019*math.exp(-((b+.2)/.071)**2)
                        depth+=crease
                        v.co-=V((a,b,c)).normalized()*crease
        tint.data[v.index].color=(max(.29,1.-depth*9),)*3+(1.,)
    # Diffuse each weight across connected surface neighbours only, then renormalize
    # the four dominant influences. The web and opposing thumb follow both adjacent bones.
    links=np.empty(len(m.edges)*2,dtype=np.int32)
    m.edges.foreach_get("vertices",links)
    u=links[::2]
    v=links[1::2]
    one=np.concatenate((u,v))
    two=np.concatenate((v,u))
    count=len(m.vertices)
    degree=np.maximum(1,np.bincount(one,minlength=count))
    for i,column in enumerate(ws):
        active=np.flatnonzero(column>0)
        if len(active)==0:
            continue
        for _ in range(55 if "thumb" in groups[i] or "meta_" in groups[i] else 23):
            column[:]=.11*column+.89*(np.bincount(one,weights=column[two],minlength=count)/degree)
    selected=np.argpartition(ws,-4,axis=0)[-4:,:].T
    for index,ids in enumerate(selected):
        norm=sum(ws[g,index] for g in ids)
        for g in ids:
            if ws[g,index]>0:
                vg[groups[g]].add([index],ws[g,index]/norm,"REPLACE")
    if not mats[0].node_tree.nodes.get("Folds"):
        shader=mats[0].node_tree
        bs=shader.nodes.get("Principled BSDF")
        fold=shader.nodes.new("ShaderNodeVertexColor")
        fold.layer_name="Fold"
        fold.location=(-540,641)
        fold.name="Folds"
        mix=shader.nodes.new("ShaderNodeMixRGB")
        mix.blend_type="MULTIPLY"
        mix.inputs[0].default_value=1
        mix.location=(-63,643)
        shader.links.new(bs.inputs["Base Color"].links[0].from_socket,mix.inputs[1])
        shader.links.new(fold.outputs["Color"],mix.inputs[2])
        shader.links.new(mix.outputs["Color"],bs.inputs["Base Color"])
    for poly in m.polygons:
        poly.material_index=0
        poly.use_smooth=True
    m.update()
    obj.modifiers.new("Weighted deformation","ARMATURE").object=rig

def nail(details,points,parent,pad):
    # Curved nail bed, pale free edge and translucent-looking cuticle rim.
    a,b=points[-2:]
    q=Y.rotation_difference((b-a).normalized())
    dx,dy,dz=q@X,q@Y,q@Z
    last=None
    for u,width,mat in ((.235,.06,11),(.27,.26,11),(.316,.49,11),(.37,.552,12),(.47,.56,2),
                        (.68,.56,2),(.766,.54,2),(.818,.48,12),(.85,.28,12),(.86,.08,12)):
        depth=.747-.105*((u-.45)/.43)**2
        c=a.lerp(b,u)-dz*pad*depth
        def bevel(theta):
            return dz*(.145*pad*(math.cos(theta)**2))
        last=details.ring(c,dx*pad*width,dz*.046,{parent:1.},mat,last,20,bevel)
    details.cap(last,20)
