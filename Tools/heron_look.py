"""Quick Workbench look sheets of the heron rig: blender -b -P Tools/heron_look.py -- Perch 1 Flap 10"""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1];OUT=R/'Saved/AAA';OUT.mkdir(parents=True,exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Perch','1']
bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Heron/Heron.blend'),load_ui=False)
s=bpy.context.scene;rig=bpy.data.objects['Armature']
s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL';s.display.shading.show_cavity=True
s.render.resolution_x=900;s.render.resolution_y=700
cm=bpy.data.cameras.new('C');cm.type='ORTHO';cam=bpy.data.objects.new('C',cm);s.collection.objects.link(cam);s.camera=cam
def aim(p,t):cam.location=Vector(p);cam.rotation_euler=(Vector(t)-cam.location).to_track_quat('-Z','Y').to_euler()
for name,frame in zip(args[::2],args[1::2]):
    rig.animation_data.action=bpy.data.actions['A_Heron_'+name];s.frame_set(int(frame))
    for view,loc,scale in (('Side',(300,0,60),190),('Front',(0,-300,60),190),('Top',(0,0,360),190),('Quarter',(200,-220,150),190)):
        cm.ortho_scale=scale;aim(loc,(0,0,60))
        s.render.filepath=str(OUT/('Heron_%s%s_%s.png'%(name,frame,view)));bpy.ops.render.render(write_still=True)
print('LOOK_OK')
