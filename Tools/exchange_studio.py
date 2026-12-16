import bpy,sys,math
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root/'Art/Exchange/SaltExchange.blend'))
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True
try:
    p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.refresh_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in p.devices):s.cycles.device='GPU'
except Exception:pass
s.world=bpy.data.worlds.new('Dust');s.world.use_nodes=True
bg=s.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.57,.68,.79,1);bg.inputs[1].default_value=.87
m=bpy.data.lights.new('Sun','SUN');m.energy=4.4;m.color=(1,.81,.62);m.angle=.082
o=bpy.data.objects.new('Sun',m);s.collection.objects.link(o);o.rotation_euler=Vector((-.68,.62,-1.1)).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Street'));s.collection.objects.link(cam);s.camera=cam;cam.data.clip_end=40000
s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
def photo(name,eye,focus,lens=39,w=1920,h=1080,ortho=0):
    cam.location=eye;cam.rotation_euler=(Vector(focus)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO' if ortho else 'PERSP';cam.data.ortho_scale=max(1,ortho);cam.data.lens=lens
    s.render.resolution_x=w;s.render.resolution_y=h;s.render.filepath=str(root/'Previews/Exchange'/(name+'.png'))
    bpy.ops.render.render(write_still=True)
photo('Quay',(-472,-1760,327),(858,96,647),29)
photo('Market',(1395,-2050,354),(3240,33,715),31)
photo('Hours',(3941,-2580,524),(5645,211,835),29)
for c in bpy.data.collections:c.hide_render=c.name!='Fenn'
for o in bpy.data.collections['Fenn'].objects:o.hide_render='Level0' not in o.name
photo('Cutaway',(1370,-788,1940),(2308,529,103),w=1460,h=1350,ortho=1880)
for c in bpy.data.collections:c.hide_render=c.name!='Individual modules'
for j,o in enumerate(bpy.data.collections['Individual modules'].objects):
    o.location=((j%5)*650, (j//5)*880,0)
photo('Kit',(2100,-3400,3900),(1450,1270,157),w=1840,h=1300,ortho=4870)
