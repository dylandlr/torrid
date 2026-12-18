"""Hand close-ups of an Atelier retarget: Cast source beside the player rig at the same frames.
Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/atelier_hand_capture.py -- Sef EX_Sef_indicate [Oakum]
Writes Previews/<Ed>/Atelier/<Who>_<frame>_<side>_{Cast,Rigger}.png. The rigger plays the hand layer over its rest
pose, so the camera follows each hand bone and frames the hand from the back of the wrist."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
a=sys.argv[sys.argv.index('--')+1:];who,take=a[0],a[1];ed=a[2] if len(a)>2 else 'Oakum'
OUT=R/'Previews'/ed/'Atelier';OUT.mkdir(parents=True,exist_ok=True)
FRAMES=(1,45,90,135,181)
def setup():
    s=bpy.context.scene
    s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO';s.display.shading.show_cavity=True
    s.render.resolution_x=s.render.resolution_y=500
    cm=bpy.data.cameras.new('C');cm.type='ORTHO';cm.ortho_scale=.32
    cam=bpy.data.objects.new('C',cm);s.collection.objects.link(cam);s.camera=cam
    return s,cam
def shoot(rig,label):
    s,cam=setup()
    unit=1. if rig.dimensions.z<10 else 100.   # metres or centimetres
    cam.data.ortho_scale*=unit
    for f in FRAMES:
        s.frame_set(f)
        for side in 'LR':
            pb=rig.pose.bones['hand_'+side];m=rig.matrix_world@pb.matrix
            c=m@Vector((0,pb.length*.9,0));back=(m.to_3x3()@Vector((0,0,1))).normalized()
            cam.location=c+back*.6*unit;cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
            cam.data.clip_end=5*unit
            s.render.filepath=str(OUT/('%s_%03d_%s_%s.png'%(who,f,side,label)));bpy.ops.render.render(write_still=True)
bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Motion/Editions/Atelier'/(who+'_Performance.blend')),load_ui=False)
src=next(o for o in bpy.data.objects if o.type=='ARMATURE');src.animation_data.action=bpy.data.actions[take]
shoot(src,'Cast')
bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Player'/ed/'Rigger.blend'),load_ui=False)
rig=bpy.data.objects['Armature']
before=set(bpy.data.actions)
bpy.ops.import_scene.fbx(filepath=str(R/'Art/Player'/ed/('A_Rigger_Atelier_%s.fbx'%who)),automatic_bone_orientation=False,primary_bone_axis='Y',secondary_bone_axis='X')
new=[x for x in bpy.data.actions if x not in before]
for o in list(bpy.context.selected_objects):bpy.data.objects.remove(o)
rig.animation_data_create();rig.animation_data.action=new[0]
if hasattr(rig.animation_data,'action_slot') and new[0].slots:rig.animation_data.action_slot=new[0].slots[0]
shoot(rig,'Rigger')
print('ATELIER_CAPTURE_OK',who,new[0].name,flush=True)
