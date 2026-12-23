"""Oakum wearing the rebuilt helmet: blender -b work/Helmet_fit.blend -P fit_views.py -- <out_dir>
Front, 3/4 (wearer's left), side (wearer's right), back; framed on head and shoulders; Eevee, transparent."""
import bpy,sys,math,os
from mathutils import Vector
out=sys.argv[sys.argv.index('--')+1];os.makedirs(out,exist_ok=True);s=bpy.context.scene
for k,v in (('Helmet',True),('Lower piece',True),('Eye mask',False),('Long coat',False)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start);bpy.context.view_layer.update()
hel=[o for o in bpy.data.collections['Helmet T1'].all_objects if o.type in('MESH','CURVE')]
P=[o.matrix_world@Vector(b) for o in hel for b in o.bound_box];lo=Vector([min(p[i] for p in P) for i in range(3)]);hi=Vector([max(p[i] for p in P) for i in range(3)])
c=(lo+hi)/2;h=hi.z-lo.z;c.z-=h*.35;size=h*2.0
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=24;s.render.film_transparent=True;s.view_settings.view_transform='AgX' if 'AgX' in [x.identifier for x in s.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
s.render.resolution_x=s.render.resolution_y=1024;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
cm=bpy.data.cameras.new('FitCam');cm.type='ORTHO';cm.ortho_scale=size;cm.clip_start=1.;cm.clip_end=100000.;cam=bpy.data.objects.new('FitCam',cm);s.collection.objects.link(cam);s.camera=cam
for i,(name,az,el) in enumerate((('front',0,4),('three_quarter_left',40,6),('side_right',270,2),('back',180,6))):
    d=Vector((math.sin(math.radians(az)),-math.cos(math.radians(az)),0))*math.cos(math.radians(el));d.z=math.sin(math.radians(el))
    cam.location=c+d*size*3;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=f'{out}/fit_{i}_{name}.png';bpy.ops.render.render(write_still=True)
