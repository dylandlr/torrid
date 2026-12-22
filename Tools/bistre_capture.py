"""Matched Blender profile and crown views: Ochre head beside the Bistre hair-pipeline result.
Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/bistre_capture.py -- [Brine]
Writes Previews/Bistre/<Ed>_<View>_{Ochre,Bistre}.png with identical cameras and lights.
"""
import bpy,math,sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1];OUT=R/'Previews/Bistre';OUT.mkdir(parents=True,exist_ok=True)
ed=(sys.argv[sys.argv.index('--')+1:] or ['Brine'])[0]
VIEWS=[('Profile',(140,2,167),(0,2,167),34),('Rear',(0,120,170),(0,0,166),36),('Crown',(60,-30,215),(0,0,170),34),('Front',(0,-120,166),(0,0,166),36)]
def shoot(blend,obj_name,label):
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    s=bpy.context.scene
    for o in s.objects:
        if o.type=='MESH':o.hide_render=o.name!=obj_name
    s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO';s.display.shading.color_type='TEXTURE';s.display.shading.show_cavity=True
    s.render.resolution_x=900;s.render.resolution_y=900
    cm=bpy.data.cameras.new('C');cm.type='ORTHO';cam=bpy.data.objects.new('C',cm);s.collection.objects.link(cam);s.camera=cam
    for name,loc,target,scale in VIEWS:
        cm.ortho_scale=scale;cam.location=Vector(loc);cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
        s.render.filepath=str(OUT/('%s_%s_%s.png'%(ed,name,label)));bpy.ops.render.render(write_still=True)
shoot(R/'Art/Player/Ochre'/ed/'Sculpt.blend','SK_Rigger_Ochre','Ochre')
shoot(R/'Art/Player/Bistre'/ed/'Hair.blend','SK_Rigger_Ochre','Bistre')
print('BISTRE_CAPTURE_OK')
