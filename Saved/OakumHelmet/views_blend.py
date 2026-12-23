"""Render the helmet blend from frozen cameras: blender -b <blend> -P views_blend.py -- <out_dir> <cams.json> [res]
Helmet only (collection 'Helmet T1'), Eevee, transparent, same lights and framing as tripo_views.py 'final'."""
import bpy,sys,math,json,os
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];out,cams=a[0],json.load(open(a[1]));res=int(a[2]) if len(a)>2 else 1024;os.makedirs(out,exist_ok=True)
s=bpy.context.scene;c=Vector(s['helmet_c']);size=.9812
cm=bpy.data.cameras.new('C');cm.type='ORTHO';cm.ortho_scale=size*1.25;cam=bpy.data.objects.new('C',cm);s.collection.objects.link(cam);s.camera=cam
s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=32;s.view_settings.view_transform='Standard';s.render.resolution_x=s.render.resolution_y=res
w=bpy.data.worlds.new('W');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[1].default_value=1.0
for e,r in (((50,0,30),3.),((-40,0,-120),1.5),((60,0,160),2.)):
    L=bpy.data.lights.new('L','SUN');L.energy=r;lo=bpy.data.objects.new('L',L);s.collection.objects.link(lo);lo.rotation_euler=[math.radians(x) for x in e]
def aim(az,el):
    d=Vector((math.sin(math.radians(az)),-math.cos(math.radians(az)),0))*math.cos(math.radians(el));d.z=math.sin(math.radians(el))
    cam.location=c+d*size*3;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
for k,v in cams['views'].items():aim(v['az'],v['el']);s.render.filepath=f'{out}/view_{k}.png';bpy.ops.render.render(write_still=True)
