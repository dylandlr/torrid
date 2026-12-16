"""Separate Marl's mobile lips at the original scan seam."""
import bpy,bmesh
from mathutils.bvhtree import BVHTree
import numpy as np
from pathlib import Path
import sys
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
def xyz(k):
    p=np.empty((len(k.data),3),'f');k.data.foreach_get('co',p.ravel())
    return p
def probe(mesh):
    keys=mesh.shape_keys.key_blocks
    p=xyz(keys[0])
    d=xyz(keys['Jaw'])-p
    f=np.array([q.vertices[:] for q in mesh.polygons])
    m=np.array([q.material_index for q in mesh.polygons])
    low=np.empty(len(p),'f')
    mesh.attributes['LowerLip'].data.foreach_get('value',low)
    print('mixed',Counter(m[np.ptp(low[f],axis=1)>.5]),flush=True)
    x,y,z=p.T
    oral=(abs(x)<2.5)&(y<-3)&(abs(z-158.8)<1.6)
    for k in (0,1):
        hit=f[(m==k)&oral[f].all(1)]
        print(k,'xyz',p[hit].min((0,1)),p[hit].max((0,1)),'triangles',len(hit), 'mixed',(np.ptp(low[hit],axis=1)>.5).sum())
        print('jump',np.percentile(np.ptp(d[hit,2],axis=1),[0,50,90,95,99,100]))
    b=bmesh.new();b.from_mesh(mesh)
    edge=[e for e in b.edges if e.is_boundary and all(oral[v.index] for v in e.verts) and e.link_faces[0].material_index==0]
    print('edge',len(edge),Counter(low[e.verts[0].index] for e in edge))
    print('examples',[(v.index,tuple(round(x,3) for x in v.co),round(float(d[v.index,2]),2)) for v in [e.verts[0] for e in edge][:10]])
    for q in [0.,.7]:
        pt=p+d*q
        tree=BVHTree.FromPolygons(pt,f,all_triangles=True)
        for z in np.arange(159.1,157.7,-.075):
            pos,_,ix,_=tree.ray_cast((.14,-23,z),(0,1,0))
            print(round(z,3),round(pos.y,3),m[ix],f[ix],np.round(p[f[ix],2],3),low[f[ix]],d[f[ix],2].round(3))
    b.free()
def install(face,rig,ed):
    assert ed=='Marl'
    mesh=face.data
    assert 'Enamel' not in mesh.materials and len(mesh.shape_keys.key_blocks)==39
    mat=bpy.data.materials.new('Enamel');mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    attr=mat.node_tree.nodes.new('ShaderNodeVertexColor');attr.layer_name='Base'
    mat.node_tree.links.new(attr.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.29
    bs.inputs['Specular IOR Level'].default_value=.37
    mesh.materials.append(mat)
    enamel=mesh.materials.find('Enamel')
    flesh=mesh.materials.find('VeyFace')
    bm=bmesh.new();bm.from_mesh(mesh)
    lower=bm.verts.layers.float['LowerLip']
    colors=bm.verts.layers.float_color['Base']
    weights=bm.verts.layers.deform.active
    keys=dict(bm.verts.layers.shape.items())
    uv=bm.loops.layers.uv.active
    head=face.vertex_groups['head'].index
    # A secondary scan cleanup welded bridges across the anatomical slit.
    # Retain the existing lip geometry, including its atlas and expression keys.
    links=[]
    for f in bm.faces:
        if f.material_index!=0:continue
        x,y,z=f.calc_center_median()
        if abs(x)>2.33 or y>-8.5 or abs(z-158.75)>.75:continue
        if len({v[lower]>.5 for v in f.verts})==2:links.append(f)
    assert len(links)>65,len(links)
    bridge=set(links)
    seam=set(v for f in links for v in f.verts)
    def lip(x):return 158.838-.30*(x/2.38)**2+.041*np.sin(3.1*abs(x))
    # The initial Round key used sign(height) and assigned opposite signs
    # on neighboring seam samples within a few microns of one another.
    candidates=[]
    for v in bm.verts:
        x,y,z=v.co;h=z-lip(x)
        if abs(x)>2.6 or y>-9. or abs(h)>.33:continue
        if not any(f.material_index==0 for f in v.link_faces):continue
        lo=v[lower]>.5
        k=keys['Round']
        v[k].z=z+(-1 if lo else 1)*.094*np.exp(-(x/2.42)**4-(h/.99)**2)
        if v in seam or (abs(h)<.066 and v.is_boundary):
            candidates.append(v)
            dz=(lip(x)+(.014 if lo else -.014)-z)*.84
            for layer in keys.values():v[layer].z+=dz
            v.co=v[keys['Basis']]
            v[colors]=(.126,.033,.029,1.) if lo else (.087,.018,.014,1.)
    arch=np.polyfit([v.co.x for v in candidates],[v.co.y for v in candidates],4)
    guides=[]
    for lo in (False,True):
        run=[q for q in candidates if (q[lower]>.5)==lo]
        guides.append((np.array([q.co.x for q in run]),np.array([[np.asarray(q[k])-np.asarray(q.co) for k in keys.values()] for q in run])))
    rims=[]
    for f in links:
        for l in f.loops:
            a,b=l.vert,l.link_loop_next.vert
            if (a[lower]>.5)==(b[lower]>.5) and any(other not in bridge for other in l.edge.link_faces):
                rims.append((a,b))
    bmesh.ops.delete(bm,geom=links,context='FACES')
    # Roll the exposed cut back into the mouth. Inner lip retains each
    # corner's own shape offsets, including speech and asymmetric stress.
    ring={}
    def roll(v):
        if v in ring:return ring[v]
        lo=v[lower]>.5
        group=[v]
        for i,(dy,dz) in enumerate(((.044,.022),(.132,.051),(.265,.018),(.46,-.035))):
            shift=np.array([0,dy,dz if lo else -dz])
            pt=bm.verts.new(v.co)
            pt[weights][head]=1.;pt[lower]=v[lower]
            for k in keys.values():pt[k]=np.asarray(v[k])+shift
            pt.co=pt[keys['Basis']]
            color=(.213,.054,.042) if lo else (.128,.025,.019)
            pt[colors]=(*(np.array(color)*[.72,.44,.20,.10][i]),1)
            group.append(pt)
        ring[v]=group
        return group
    added=[]
    for a,b in rims:
        ra,rb=roll(a),roll(b)
        for i in range(4):
            quad=(ra[i],rb[i],rb[i+1],ra[i+1])
            for ids in ((0,1,2),(0,2,3)):
                f=bm.faces.new([quad[j] for j in ids])
                f.smooth=True;f.material_index=flesh
                for l,j in zip(f.loops,ids):l[uv].uv=((0,0),(1,0),(1,1),(0,1))[j]
                added.append(f)
    # Continuous inner returns below the disconnected UV chart ends.
    # Each arch borrows only the corresponding lip's motion.
    for lo,(xx,ds) in enumerate(guides):
        prev=None
        for x in np.linspace(-2.36,2.36,89):
            weights0=np.exp(-((xx-x)/.127)**2)
            disp=np.average(ds,axis=0,weights=weights0)
            row=[]
            for dy,dz,tone in [(.058,-.26,.65),(.074,-.024,.8),(.129,.056,.64),(.22,.048,.33),(.37,-.11,.14)]:
                recess=.107+.154*(abs(x)/2.36)**4
                p=np.array([x,np.polyval(arch,x)+dy+recess,lip(x)+(1 if lo else -1)*dz])
                v=bm.verts.new(p)
                v[weights][head]=1.
                v[colors]=(*(np.array([.17,.043,.035] if lo else [.103,.022,.019])*tone),1.)
                for k,d in zip(keys.values(),disp):v[k]=p+d
                row.append(v)
            if prev:
                for j in range(4):
                    q=(prev[j],row[j],row[j+1],prev[j+1])
                    for ix in ((0,1,2),(0,2,3)):
                        f=bm.faces.new([q[i] for i in (ix if lo else ix[::-1])])
                        f.material_index=flesh;f.smooth=True
                        for l,t in zip(f.loops,[(0,0),(1,0),(1,1)]):l[uv].uv=t
                        added.append(f)
            prev=row
    # The upper arch was eight uniformly flat rectangles. Recess and
    # soften their incisal edges, shade the contact points, and preserve
    # the articulated lower arch and independent tongue.
    teeth=[v for v in bm.verts if abs(v.co.x)<2. and abs(v.co.z-158.8)<1. and v.co.y<-8.
           and abs(v[colors][0]-.33)<.0001 and abs(v[colors][1]-.25)<.0001]
    assert len(teeth)==80,len(teeth)
    for v in teeth:
        for f in v.link_faces:f.material_index=enamel;f.smooth=True
        j=teeth.index(v)%10
        side=abs((j//2)-2)/2
        outer=abs(v.co.x)/1.80
        light=(1.-.32*outer**1.4)*(1.-.27*side**2)*(.64 if j%2==0 else 1.)
        v[colors]=(.34*light,.265*light,.199*light,1.)
        for key in keys.values():
            v[key].y+=.131+.054*side**2+.028*outer
            v[key].z+=(.047*side**3+.014*np.sin(11*v.co.x)) if j%2 else .02
        v.co=v[keys['Basis']]
    bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
    mesh.color_attributes.active_color=mesh.color_attributes['Base']
    assert len(mesh.shape_keys.key_blocks)==39 and mesh.has_custom_normals
    return dict(severed=len(links),lip_edges=len(rims),added=len(added),teeth=len(teeth))

def render(face):
    from mathutils import Vector as V
    scene=bpy.context.scene
    for o in list(scene.objects):
        if o.type=='MESH':o.hide_render=o!=face
        if o.type=='LIGHT':o.hide_render=True
    face.hide_render=False;face.parent.data.pose_position='REST'
    target=V((0,-10.5,158.4))
    def aim(obj):
        obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=target+V((0,-40,0)))
    cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=7.2;aim(cam)
    for off,power,size in [((-28,-58,38),54000,36),((55,-35,5),23500,54)]:
        bpy.ops.object.light_add(type='AREA',location=target+V(off))
        light=bpy.context.object;light.data.energy=power;light.data.size=size;aim(light)
    scene.world=bpy.data.worlds.new('Enamel');scene.world.color=(.14,.14,.14)
    scene.render.engine='CYCLES';scene.cycles.samples=4;scene.cycles.use_denoising=True
    scene.render.resolution_x=580;scene.render.resolution_y=326;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    keys=face.data.shape_keys.key_blocks
    for label,values in [('Open',dict(Jaw=.70392,Wide=.17255,TongueTip=.79437,SneerL=.14453,SneerR=.09279,ChinRaise=.01426)),('Rest',{}),('Round',dict(Jaw=.58,Round=.73))]:
        for k in keys:k.value=values.get(k.name,0)
        scene.render.filepath=str(ROOT/'Saved/Enamel'/(label+'.png'))
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Player/Sable/Marl/Sculpt.blend'),load_ui=False)
    face=bpy.data.objects['SK_Rigger_Sable']
    if 'probe' in sys.argv:probe(face.data)
    else:
        print(install(face,face.parent,'Marl'),flush=True)
        render(face)
