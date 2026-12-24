"""Helmet edge vs collars at neutral, head turn +-60 deg and nod +-30 deg (head bone only; long coat on).
blender -b work/Helmet_fit2.blend -P collar_check.py -- <out_dir>  -> COLLAR json + a still per pose"""
import bpy,bmesh,sys,math,os,json
import numpy as np
from mathutils import Vector,Euler
from mathutils.bvhtree import BVHTree
out=sys.argv[sys.argv.index('--')+1];os.makedirs(out,exist_ok=True);s=bpy.context.scene
for k,v in (('Helmet',True),('Lower piece',True),('Eye mask',False),('Long coat',True)):
    if k in s.keys():s[k]=v
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];pb=arm.pose.bones['head'];pb.rotation_mode='XYZ'
helmet=[o for o in bpy.data.collections['Helmet T1'].all_objects if o.type=='MESH']
collars=[o for o in bpy.data.objects if o.type=='MESH' and any(k in o.name for k in ('Folded neckline','Collar, cuffs','Split coat'))]
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=16;s.render.resolution_x=s.render.resolution_y=768
cd=bpy.data.cameras.new('CC');cd.type='ORTHO';cd.ortho_scale=55.;cd.clip_start=1.;cd.clip_end=100000.;cam=bpy.data.objects.new('CC',cd);s.collection.objects.link(cam);s.camera=cam
def pts(objs,dg,zmax=None):
    bm=bmesh.new()
    for o in objs:
        e=o.evaluated_get(dg)
        if e.hide_render:continue
        me=e.to_mesh();me.transform(e.matrix_world);bm.from_mesh(me);e.to_mesh_clear()
    return bm
res={}
for name,rx,ry in (('neutral',0,0),('turn_left_60',0,60),('turn_right_60',0,-60),('nod_down_30',30,0),('nod_up_30',-30,0)):
    pb.rotation_euler=Euler((math.radians(rx),math.radians(ry),0),'XYZ');s.frame_set(s.frame_start);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    cb=pts(collars,dg);ct=BVHTree.FromBMesh(cb);cb.free()
    hb=pts(helmet,dg);V=np.array([v.co[:] for v in hb.verts]);ht=BVHTree.FromBMesh(hb);hb.free()
    low=V[V[:,2]<V[:,2].min()+10.][::3]
    d=np.array([ct.find_nearest(Vector(q.tolist()))[3] for q in low])
    inter=len(ht.overlap(ct))
    res[name]=dict(min_cm=round(float(d.min()),2),p1_cm=round(float(np.percentile(d,1)),2),touching_under_0_3cm=int((d<.3).sum()),intersecting_tri_pairs=inter)
    c=Vector((0,-1,158));dd=Vector((-1,-.35,.12)).normalized();cam.location=c+dd*300;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=os.path.join(out,f'collar_{name}.png');bpy.ops.render.render(write_still=True)
pb.rotation_euler=Euler((0,0,0))
print('COLLAR',json.dumps(res))
