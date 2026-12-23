"""Thickness cutaway on version A worn on Oakum (dyl 04:21Z). blender -b work/Helmet_fit3A.blend -P cutaway.py -- <out_dir> work/face.json
Horizontal cut at the nose bridge (helmet below removed, head kept) and a vertical centre-line cut. Cut caps: wall
coloured by thickness; the air gap to the skin as a cyan band. Zone stats -> CUT json."""
import bpy,bmesh,sys,math,os,json
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index('--')+1:];out=a[0];F=json.load(open(a[1]));os.makedirs(out,exist_ok=True);s=bpy.context.scene
for k,v in (('Helmet',True),('Lower piece',True),('Eye mask',False),('Long coat',False)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
hel=[o for o in bpy.data.collections['Helmet T1'].all_objects if o.type=='MESH']
head=bpy.data.objects['OC   /   Seed3D HD']
def tree_of(objs):
    bm=bmesh.new()
    for o in objs:
        e=o.evaluated_get(dg);me=e.to_mesh();me.transform(e.matrix_world);bm.from_mesh(me);e.to_mesh_clear()
    t=BVHTree.FromBMesh(bm);V=np.array([v.co[:] for v in bm.verts]);bm.free();return t,V
HT,HV=tree_of(hel);KT,KV=tree_of([head])
eyez=(F['eye_L'][2]+F['eye_R'][2])/2;cx=(F['eye_L'][0]+F['eye_R'][0])/2;cy=(F['nose_tip'][1]+F['head_back_y'])/2
def radial(c,d):
    """outer radius (first helmet hit from outside), inner radius (first helmet hit from inside), skin radius"""
    o=HT.ray_cast(c+d*80.,-d,80.);Ro=(o[0]-c).length if o[0] is not None else np.nan
    i=HT.ray_cast(c,d,80.);ri=(i[0]-c).length if i[0] is not None else np.nan
    k=KT.ray_cast(c+d*40.,-d,40.);rk=(k[0]-c).length if k[0] is not None else np.nan
    if not np.isnan(ri) and not np.isnan(rk) and ri<rk:ri=np.nan        # the inside hit is behind the skin: an opening at this angle
    return Ro,ri,rk
def ramp(t):                        # wall thickness (cm) -> colour: 0.4 red, 1 orange, 2 yellow, 3 green, 4.5+ blue
    stops=[(0.,(.75,0,0)),(.4,(1,.1,.1)),(1.,(1,.55,0)),(2.,(1,1,.2)),(3.,(.2,.85,.25)),(4.5,(.15,.4,1))]
    t=float(np.clip(t,0,4.5))
    for (a0,c0),(a1,c1) in zip(stops,stops[1:]):
        if t<=a1:f=(t-a0)/(a1-a0);return tuple(c0[i]+(c1[i]-c0[i])*f for i in range(3))
    return stops[-1][1]
def cap(name,c,dirs):
    me=bpy.data.meshes.new(name);bm=bmesh.new();cl=bm.loops.layers.color.new('Col');rows=[]
    for d in dirs:rows.append(radial(c,d))
    for i in range(len(dirs)):
        j=(i+1)%len(dirs);(Ro0,ri0,rk0),(Ro1,ri1,rk1)=rows[i],rows[j];d0,d1=dirs[i],dirs[j]
        if np.isnan(Ro0) or np.isnan(Ro1):continue
        if not(np.isnan(ri0) or np.isnan(ri1)):
            f=bm.faces.new([bm.verts.new(c+d0*ri0),bm.verts.new(c+d0*Ro0),bm.verts.new(c+d1*Ro1),bm.verts.new(c+d1*ri1)])
            col=ramp(((Ro0-ri0)+(Ro1-ri1))/2)
            for l in f.loops:l[cl]=(*col,1.)
            if not(np.isnan(rk0) or np.isnan(rk1)) and ri0>rk0 and ri1>rk1:
                g=bm.faces.new([bm.verts.new(c+d0*rk0),bm.verts.new(c+d0*ri0),bm.verts.new(c+d1*ri1),bm.verts.new(c+d1*rk1)])
                gap=((ri0-rk0)+(ri1-rk1))/2;cc=(0.,.55+.45*min(1,gap/3.),.9)
                for l in g.loops:l[cl]=(*cc,1.)
    bm.to_mesh(me);bm.free();ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob)
    m=bpy.data.materials.new(name+' mat');m.use_nodes=True;nt=m.node_tree;nt.nodes.remove(nt.nodes['Principled BSDF']);at=nt.nodes.new('ShaderNodeVertexColor');at.layer_name='Col'
    em=nt.nodes.new('ShaderNodeEmission');em.inputs['Strength'].default_value=1.;nt.links.new(at.outputs['Color'],em.inputs['Color']);nt.links.new(em.outputs['Emission'],nt.nodes['Material Output'].inputs['Surface'])     # unlit: matches the legend
    me.materials.append(m);return ob,rows
# zone stats from inner-surface samples (directions from the head centre)
C=Vector((cx,cy,eyez+.5))
def zone_stats():
    zones={'nose':[],'brow':[],'temples':[],'cheeks':[],'ears':[],'back':[]};thin=[];grid={}
    for az in np.arange(-180,180,2.):
        for el in np.arange(-40,61,2.):
            ar,er=math.radians(az),math.radians(el);d=Vector((math.sin(ar)*math.cos(er),-math.cos(ar)*math.cos(er),math.sin(er)))
            Ro,ri,rk=radial(C,d);grid[(az,el)]=not(np.isnan(Ro) or np.isnan(ri) or np.isnan(rk))
            if not grid[(az,el)]:continue
            p=C+d*ri;w=Ro-ri;g=ri-rk;aa=abs(az)
            if w<.1:thin.append((az,el))
            if aa<12 and 157.<p.z<eyez-.5:zones['nose'].append((w,g))
            elif aa<30 and 1.<p.z-eyez<5.:zones['brow'].append((w,g))
            elif 35<aa<75 and abs(p.z-eyez)<3.5:zones['temples'].append((w,g))
            elif aa<55 and 154.<p.z<eyez-2.:zones['cheeks'].append((w,g))
            elif 75<=aa<=110 and 153.<p.z<166.:zones['ears'].append((w,g))
            elif aa>125:zones['back'].append((w,g))
    r={}
    for k,v in zones.items():
        if not v:r[k]=None;continue
        A=np.array(v);r[k]={'wall_cm':[round(float(A[:,0].min()),2),round(float(np.median(A[:,0])),2),round(float(A[:,0].max()),2)],
                           'gap_to_skin_cm':[round(float(A[:,1].min()),2),round(float(np.median(A[:,1])),2),round(float(A[:,1].max()),2)],'n':len(v)}
    graze=sum(1 for az,el in thin if any(not grid.get((az+da,el+de),False) for da in (-4,-2,0,2,4) for de in (-4,-2,0,2,4)))
    r['_thin_under_0_1cm']={'samples':len(thin),'beside_an_opening_edge':graze,'away_from_openings':len(thin)-graze}
    return r
rep={'zones_min_median_max':zone_stats()}
# keep originals, then cut
orig={o.name:o.data for o in hel}
def cut(plane_co,plane_no):
    for o in hel:
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=bpy.data.meshes.new_from_object(e,depsgraph=bpy.context.evaluated_depsgraph_get())
        me.transform(o.matrix_world);bm=bmesh.new();bm.from_mesh(me)
        bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=plane_co,plane_no=plane_no,clear_inner=True)
        bm.to_mesh(me);bm.free();me.transform(o.matrix_world.inverted());o.data=me
        if o.animation_data:
            for f in list(o.animation_data.drivers):o.animation_data.drivers.remove(f)
        o.hide_render=False
def restore():
    for o in hel:o.data=orig[o.name]
others=[o for o in s.objects if o.type=='MESH' and o not in hel and o is not head and not any(k in o.name for k in ('Hairline','beard','Lashes'))]
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=24;s.render.resolution_x=s.render.resolution_y=1024;s.render.image_settings.file_format='PNG'
for L in [o for o in s.objects if o.type=='LIGHT' and o.data.type=='AREA']:L.data.size*=3.
cd=bpy.data.cameras.new('CUT');cd.type='ORTHO';cd.clip_start=1.;cd.clip_end=100000.;cam=bpy.data.objects.new('CUT',cd);s.collection.objects.link(cam);s.camera=cam
def shot(name,target,az,el,scale,dist=150.):
    d=Vector((math.sin(math.radians(az)),-math.cos(math.radians(az)),0))*math.cos(math.radians(el));d.z=math.sin(math.radians(el))
    cd.ortho_scale=scale;cam.location=target+d*dist;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=os.path.join(out,name+'.png');bpy.ops.render.render(write_still=True)
# 1. horizontal cut at the nose bridge
zc=eyez-.8;cut(Vector((0,0,zc)),Vector((0,0,1)))
hc=Vector((cx,cy,zc));dirs=[Vector((math.sin(math.radians(t)),-math.cos(math.radians(t)),0.)) for t in np.arange(0,360,1.)]
capH,rowsH=cap('Cut cap | horizontal',hc,dirs)
hidden=[(o,o.hide_render) for o in others]
for o in others:
    if o.animation_data:
        for f in list(o.animation_data.drivers):
            if f.data_path=='hide_render':o.animation_data.drivers.remove(f)
    o.hide_render=True
shot('cut_h_below_looking_up',hc,0,-89.5,34.);shot('cut_h_three_quarter_below',hc,35,-40,38.);shot('cut_h_front',hc+Vector((0,0,3)),0,0,36.)
for o,h in hidden:o.hide_render=h
shot('cut_h_front_with_body',hc+Vector((0,0,-4)),0,4,48.)
bpy.data.objects.remove(capH);restore()
A=np.array(rowsH);ok=~np.isnan(A).any(1)&(A[:,1]<A[:,0])
W=(A[ok,0]-A[ok,1]);G=(A[ok,1]-A[ok,2])
rep['horizontal_cut_z']=round(zc,1);rep['horizontal_wall_cm']=[round(float(W.min()),2),round(float(np.median(W)),2),round(float(W.max()),2)];rep['horizontal_gap_cm']=[round(float(G.min()),2),round(float(np.median(G)),2),round(float(G.max()),2)]
# 2. vertical centre-line cut, seen from the side
cut(Vector((cx,0,0)),Vector((1,0,0)))
vc=Vector((cx,cy,eyez));dirs=[Vector((0.,-math.cos(math.radians(t)),math.sin(math.radians(t)))) for t in np.arange(0,360,1.)]
capV,rowsV=cap('Cut cap | vertical',vc,dirs)
shot('cut_v_side',vc+Vector((0,0,-3)),270,0,40.)
shot('cut_v_side_close_brow_socket',vc+Vector((0,-8,0)),270,0,18.)
B=np.array(rowsV);okv=~np.isnan(B).any(1)&(B[:,1]<B[:,0])
rep['vertical_wall_cm']=[round(float((B[okv,0]-B[okv,1]).min()),2),round(float(np.median(B[okv,0]-B[okv,1])),2),round(float((B[okv,0]-B[okv,1]).max()),2)]
print('CUT',json.dumps(rep))
