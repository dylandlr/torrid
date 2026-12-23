"""Method 3 stills (1024 px): blender -b <fit3 blend> -P fit3_views.py -- <out_dir> work/face.json <tag>"""
import bpy,sys,math,os,json
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:];out,F,tag=a[0],json.load(open(a[1])),a[2];os.makedirs(out,exist_ok=True)
s=bpy.context.scene
for k,v in (('Helmet',True),('Lower piece',True),('Eye mask',False),('Long coat',False)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start)
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=24;s.render.resolution_x=s.render.resolution_y=1024
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
sw=[o for o in bpy.data.objects if 'Sweep' in o.name]
cd=bpy.data.cameras.new('F3');cd.clip_start=1.;cd.clip_end=100000.;cam=bpy.data.objects.new('F3',cd);s.collection.objects.link(cam);s.camera=cam
eye=Vector(((F['eye_L'][0]+F['eye_R'][0])/2,-9.4,(F['eye_L'][2]+F['eye_R'][2])/2));headc=Vector((eye.x,-1.5,162.));mouth=Vector((eye.x,-11.,156.5));jaw=Vector((eye.x,-4.,153.))
def shot(name,target,az,el,scale,hide_sweep=False):
    for o in sw:o.hide_render=hide_sweep
    d=Vector((math.sin(math.radians(az)),-math.cos(math.radians(az)),0))*math.cos(math.radians(el));d.z=math.sin(math.radians(el))
    cd.type='ORTHO';cd.ortho_scale=scale;cam.location=target+d*150.;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=os.path.join(out,f'{tag}_{name}.png');bpy.ops.render.render(write_still=True)
shot('worn_front',headc+Vector((0,0,-5)),0,3,48.)
shot('worn_side',headc+Vector((0,0,-5)),270,2,48.)
shot('worn_three_quarter',headc+Vector((0,0,-5)),40,5,48.)
shot('worn_back_three_quarter',headc+Vector((0,0,-5)),150,8,48.,hide_sweep=True)
shot('eyes_front',eye,0,0,16.)
shot('eyes_side',eye+Vector((0,-2,0)),270,0,18.)
shot('jaw_front',jaw,0,0,22.)
shot('jaw_side',jaw,270,0,24.)
shot('mouth_front',mouth,0,-4,14.)
print('VIEWS3 done')
