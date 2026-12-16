"""Small closed lash strands, curved lower waterline, and medial caruncles.
Append after shaping the two 15 x 96 Fold components. Blender units are centimetres.
Both slots use linear Base vertex colors. For FBX sRGB colors decode RGB with pow(2.2).
Lash roughness .49 and specular .30. Meniscus roughness .13 and specular .54.
"""
from collections import Counter
from pathlib import Path
from math import sin,cos,tau,pi
import bpy,bmesh,numpy as np
from mathutils import Vector as V
import random,sys
ROOT=Path(__file__).resolve().parents[1]
def components(b,slot):
    pool=set(v for f in b.faces if f.material_index==slot for v in f.verts)
    while pool:
        todo=[pool.pop()];seen=set(todo)
        while todo:
            v=todo.pop()
            for edge in v.link_edges:
                w=edge.other_vert(v)
                if w in pool:pool.remove(w);seen.add(w);todo.append(w)
        yield sorted(seen,key=lambda v:v.index)

def material(key):
    mat=bpy.data.materials.new(key)
    assert mat.name==key
    mat.use_nodes=True
    g=mat.node_tree;bs=g.nodes.get('Principled BSDF')
    color=g.nodes.new('ShaderNodeVertexColor');color.layer_name='Base'
    color.location=(-370,240)
    g.links.new(color.outputs['Color'],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.49 if key=='Lash' else .13
    bs.inputs['Specular IOR Level'].default_value=.30 if key=='Lash' else .54
    return mat

def install(face,rig,ed,fitted=False):
    assert ed in ('Brine','Marl')
    mesh=face.data
    assert face.active_shape_key_index==0 and mesh.has_custom_normals
    start=len(mesh.vertices);first=len(mesh.polygons)
    slot=mesh.materials.find('Fold')
    assert slot>=0
    for key in ('Lash','Meniscus'):
        assert key not in mesh.materials
        mesh.materials.append(material(key))
    b=bmesh.new();b.from_mesh(mesh);b.verts.ensure_lookup_table()
    cl=b.verts.layers.float_color['Base']
    uv=b.loops.layers.uv.active;bone=b.verts.layers.deform.active
    head=face.vertex_groups['head'].index
    keys=dict(b.verts.layers.shape.items())
    assert len(keys)==39 and 'Basis' in keys
    order=['Basis']+[k for k in keys if k!='Basis']
    layers=[keys[k] for k in order]
    groups=[g for g in components(b,slot) if len(g)==1440]
    assert len(groups)==2,[(len(c),tuple(c[0].co)) for c in components(b,slot)]
    stats=Counter();fibre_roots=[]
    def vert(p,rgb):
        v=b.verts.new(p[0])
        v[cl]=(*rgb,1.)
        v[bone][head]=1.
        for layer,point in zip(layers,p):v[layer]=point
        return v
    def tube(cat,coords,dye,sl):
        # coords[arclength,side,pose,xyz]. Angular winding is consistent in
        # bind space, and all additional morphs carry the source skin delta.
        stats[cat]+=1
        count,n=coords.shape[:2]
        rings=[[vert(p,c) for p,c in zip(row,colors)] for row,colors in zip(coords,dye)]
        def tri(v,st):
            f=b.faces.new(v)
            f.material_index=sl;f.smooth=True
            for loop,t in zip(f.loops,st):loop[uv].uv=t
        for j in range(1,count):
            a0=(j-1)/(count-1);a1=j/(count-1)
            for i in range(n):
                k=(i+1)%n;t=i/n;s=(i+1)/n
                a,c=rings[j-1][i],rings[j-1][k];d,e=rings[j][k],rings[j][i]
                tri((a,c,d),((a0,t),(a0,s),(a1,s)))
                tri((a,d,e),((a0,t),(a1,s),(a1,t)))
        for j,sign in ((0,-1),(-1,1)):
            for i in range(1,n-1):
                tri((rings[j][0],rings[j][i],rings[j][i+1])[::sign],((0,0),(1,0),(1,1)))
        return rings
    for g in groups:
        sign=1 if g[0].co.x>0 else -1
        side='R' if sign>0 else 'L'
        rng=random.Random(1697+sign*107+(123 if ed=='Marl' else 0))
        rand=rng.uniform
        # The 96 angular samples run from the lateral canthus through the
        # upper lid to the medial canthus, then back along the lower lid.
        samples=np.array([[v[k][:] for k in layers] for v in g[:4*96]],float).reshape(4,96,len(layers),3)
        edge=samples[0,:,0]
        assert (edge[0,0]-edge[48,0])*sign>1.4 and edge[24,2]>edge[72,2]+.33,(ed,side,edge[::24])
        def at(r,u):
            j=int(u);a=u-j
            return samples[r,j%96]*(1.-a)+samples[r,(j+1)%96]*a
        closing=order.index('Lid'+side)
        # Irregular bunches meet near the tips. The short secondary row lies
        # closer to the edge. Lengths taper off along both canthi.
        for upper in (True,False):
            clusters=38 if upper else 25
            for ci in range(clusters):
                # Uniform spacing on the horizontal chord avoids pole clumping.
                h=(ci+rand(.12,.88))/clusters
                outer=.945-h*(1.767 if upper else 1.69)
                u0=float(np.arccos(outer)*96/tau)
                count=rng.choice((2,3,3,4,4,5) if upper else (1,2,2,3,3))
                fan=(.32+.65*outer) if upper else (.22+.73*outer)
                stride=.30+.70*(1.-outer*outer)**.62
                nominal=((.688 if ed=='Marl' else .636) if upper else (.316 if ed=='Marl' else .28))
                length=nominal*stride*rand(.79,1.14)*(1.+.16*outer)
                for li in range(count):
                    t=(li+.5)/count-.5
                    u=u0+t*rand(.63,1.03)+rand(-.045,.045)
                    if not upper:u=96-u
                    row=2 if li%3 else (3 if upper else 1)
                    home=at(row,u)
                    L=length*(rand(.74,1.1) if upper else rand(.54,1.2))
                    radius=rand(.0046,.0066) if upper else rand(.0034,.0053)
                    drift=fan+.08*t+rand(-.084,.084)+(0 if upper else .105*sin(3.597*ci))
                    curl=rand(.46,.72) if upper else rand(.32,.52)
                    kink=rand(-.042,.042)
                    dz=rand(-.24,-.11) if upper else rand(-.41,-.25)
                    ring=[];colors=[]
                    shade=rand(.011,.032) if ed=='Brine' else rand(.008,.024)
                    strand=np.array([shade,shade*.52,shade*.29])
                    for a in (0,.19,.47,.76,1.):
                        # Emerges just below the surface then sweeps up and
                        # out. During closure the lash rotates down with its lid.
                        p=home.copy()
                        p[:,0]+=L*a*sign*(drift+kink*a-.21*t*a)
                        p[:,1]+=.012*(1-a)-L*a*(.90-.23*a*a)
                        p[:,2]+=L*a*(dz+(curl if upper else -curl)*a)
                        p[closing,2]+=L*a*(-.76 if upper else -.085)
                        p[closing,1]+=L*a*(.122 if upper else .075)
                        r=radius*(1.-.729*a**1.85)
                        # A tiny triangular section keeps this single-sided
                        # geometry visible in grazing views from every angle.
                        ring.append(np.array([p+[r*cos(q),0,r*sin(q)] for q in (0,tau/3,2*tau/3)]))
                        colors.append([strand*(.69+.64*a)]*3)
                    rings=tube('upper' if upper else 'lower',np.array(ring),colors,mesh.materials.find('Lash'))
                    fibre_roots.append((rings[0],home))
        # The curved meniscus rests on the actual lower margin, lifting by
        # a fraction of a millimetre toward the sclera in the open pose.
        rows=[];dyes=[]
        for u in np.linspace(51,94,87):
            t=(u-51)/43.
            f=.18+.82*sin(pi*t)**.45
            p=at(0,u)
            p[:,1]-=.008;p[:,2]+=.003
            p[closing,1]+=.023
            rows.append([p+[0,.021*f*cos(q),sign*.014*f*sin(q)] for q in np.arange(6)*tau/6])
            dyes.append([np.array([.355,.166,.114])*(.86+.1*sin(q)) for q in np.arange(6)*tau/6])
        tube('wet_lines',np.array(rows),dyes,mesh.materials.find('Meniscus'))
        # A small bulge of perfused tissue sits just inside the nasal corner.
        # Blend its centre towards the opposing lid and tuck it behind both
        # margins on closure instead of turning it inside out.
        rows=[];dyes=[]
        for t in np.linspace(0.,1.,21):
            offset=.3+8.8*t if fitted else 1.04+8.14*t
            f=.08+.92*sin(pi*t)**.72
            a=at(0,48+offset);z=at(0,48-offset)
            p=(.61+.13*t)*a+(.39-.13*t)*z
            p[:,1]+=(-.008+.222*t*t if fitted else .024+.124*t*t)
            p[closing,1]+=.112
            height=np.maximum(.016,(z[:,2]-a[:,2])*((.87-.39*t) if fitted else (.57-.155*t)))
            pts=[];shades=[]
            for q in np.arange(10)*tau/10:
                pp=p.copy()
                pp[:,1]+=(.037 if fitted else .055)*f*cos(q)
                pp[:,2]+=height*f*sign*sin(q)
                pts.append(pp)
                shades.append(np.array([.368,.117,.086])*(.86+.106*f-.096*cos(q)))
            rows.append(pts);dyes.append(shades)
        tube('ducts',np.array(rows),dyes,mesh.materials.find('Meniscus'))
    # Validate the centre of every strand's root against every shape sample.
    gap=max(np.linalg.norm(np.array([[v[k][:] for k in layers] for v in row]).mean(0)-home,axis=1).max() for row,home in fibre_roots)
    assert gap<.0121,gap
    b.normal_update();b.to_mesh(mesh);b.free();mesh.update()
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    assert mesh.has_custom_normals and len(mesh.shape_keys.key_blocks)==39
    added=list(mesh.polygons)[first:]
    assert min(p.area for p in added)>1e-8
    return dict(stats,vertices=len(mesh.vertices)-start,triangles=len(added),max_inset_cm=float(gap))

def diagnose(ed,use_new=False):
    src=ROOT/'Art/Player'/('Kohl' if use_new else 'Loom')/ed/('Fold.blend' if use_new else 'Sculpt.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    face=bpy.data.objects['SK_Rigger_Kohl' if use_new else 'SK_Rigger_Loom']
    mesh=face.data;rig=face.parent;rig.data.pose_position='REST'
    if not use_new:
        m=mesh.materials['VeyFace'].copy();m.name='Fold';mesh.materials.append(m)
        b=bmesh.new();b.from_mesh(mesh);b.verts.ensure_lookup_table()
        remove=[]
        for group in components(b,mesh.materials.find('VeyFace')):
            if len(group)==1440:
                for v in group:
                    for f in v.link_faces:f.material_index=mesh.materials.find('Fold')
                remove.extend(list(b.verts)[group[0].index+1440:group[0].index+1776])
        assert len(remove)==672
        bmesh.ops.delete(b,geom=remove,context='VERTS')
        b.to_mesh(mesh);b.free();mesh.update()
    keys=mesh.shape_keys.key_blocks
    def read(k):
        xyz=np.empty((len(k.data),3),'f')
        k.data.foreach_get('co',xyz.ravel())
        return xyz
    initial=len(mesh.vertices);first=len(mesh.polygons)
    pre=[hash(read(k).tobytes()) for k in keys]
    result=install(face,rig,ed)
    assert pre==[hash(read(k)[:initial].tobytes()) for k in keys]
    idx=np.array([p.vertices[:] for p in list(mesh.polygons)[first:]])-initial
    base=read(keys[0])[initial:]
    change={k.name:read(k)[initial:]-base for k in list(keys)[1:]}
    np.set_printoptions(precision=4)
    min_area=1e6
    for a in [0,.125,.25,.375,.5,.625,.75,.875,1.]:
        deltas=sum(change['Lid'+s]*a+change['Brow'+s]*.42+change['Cheek'+s]*.4 for s in ('L','R'))
        tri=(base+deltas)[idx]
        area=.5*np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
        min_area=min(float(area.min()),min_area)
    assert min_area>1e-8,min_area
    print('LASH PASS',ed,result,'minimum posed triangle area',min_area,flush=True)
    out=ROOT/'Saved/KohlLashes'
    out.mkdir(exist_ok=True,parents=True)
    sc=bpy.context.scene
    for ob in list(sc.objects):
        if ob.type in ('LIGHT','CAMERA'):bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.type=='MESH':ob.hide_render=ob!=face
    face.hide_set(False);face.hide_render=face.hide_viewport=False
    target=V((2.87 if ed=='Brine' else 3.11,-8.06 if ed=='Brine' else -9.83,165.5 if ed=='Brine' else 165.23))
    def aim(o):o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=target+V((5,-42,0)))
    cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=3.78;aim(cam)
    for off,power,size,tint in [((-23,-51,22),44300,24,(1,.9,.8)),((46,-42,-8),21500,52,(.66,.86,1)),((15,-27,6),5600,5,(1,.96,.87))]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;light.data.color=tint;aim(light)
    sc.world=bpy.data.worlds.new('Lab');sc.world.color=(.22,.22,.22)
    sc.render.engine='CYCLES';sc.cycles.samples=7;sc.cycles.use_denoising=True;sc.cycles.device='CPU'
    sc.render.resolution_x=860;sc.render.resolution_y=428;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    for k in keys:k.value=0.
    for a in (0.,1.):
        keys['LidR'].value=a
        sc.render.filepath=str(out/(ed+('Fold' if use_new else 'Test')+('Closed' if a else 'Open')+'.png'))
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for ed in ('Brine','Marl'):
        if 'Brine' in args or 'Marl' in args:
            if ed not in args:continue
        diagnose(ed,'--fold' in args)
