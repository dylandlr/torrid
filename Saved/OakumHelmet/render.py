"""Matched helmet views for the hill-climb: front, right 3/4, back, left 3/4 (as Reference_0..3), helmet only.
blender -b <scene.blend> -P render.py -- <out_dir> [res]"""
import bpy,sys,math,json
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];out=a[0];res=int(a[1]) if len(a)>1 else 512
s=bpy.context.scene
for k,v in (('Helmet',True),('Eye mask',False),('Lower piece',True),('Long coat',False)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start);bpy.context.view_layer.update()
keep=[c for c in bpy.data.collections if 'Clockwork helmet' in c.name]
helm=set()
for c in keep:
    for o in c.all_objects:helm.add(o)
for o in s.objects:                                 # hide everything outside the helmet; keep the helmet's own visibility
    if o.type in ('MESH','CURVE','SURFACE','META','FONT') and o not in helm:o.hide_render=True
dg=bpy.context.evaluated_depsgraph_get()
pts=[o.matrix_world@Vector(b) for o in helm if o.type=='MESH' and not o.hide_render and o.visible_get() for b in o.bound_box]
lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);c=(lo+hi)/2;size=max(hi-lo)
# face direction: the Head Mount empty's -Y (rig faces -Y); fall back to -Y
face=Vector((0,-1,0))
hm=bpy.data.objects.get('Head Mount')
if hm:face=(hm.matrix_world.to_3x3()@Vector((0,-1,0))).normalized();face.z=0;face.normalize()
s.render.engine='BLENDER_EEVEE';s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.resolution_x=s.render.resolution_y=res
s.eevee.taa_render_samples=16;s.view_settings.view_transform='Standard'
cm=bpy.data.cameras.new('HC');cm.type='ORTHO';cm.ortho_scale=size*1.12
cam=bpy.data.objects.new('HC',cm);s.collection.objects.link(cam);s.camera=cam
# reference azimuths: 0 front, 1 the helmet's right side 3/4, 2 back, 3 left side 3/4
up=Vector((0,0,1));side=face.cross(up).normalized()
for i,(az,el) in enumerate(((0,0),(-62,6),(180,4),(62,6))):
    d=(face*math.cos(math.radians(az))+side*math.sin(math.radians(az)));d.z=math.tan(math.radians(el));d.normalize()
    cam.location=c+d*size*3;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=f'{out}/view_{i}.png';bpy.ops.render.render(write_still=True)
print('HELMET_RENDER',json.dumps(dict(objects=len(helm),size=round(size,4),centre=[round(x,4) for x in c],face=[round(x,3) for x in face])))
