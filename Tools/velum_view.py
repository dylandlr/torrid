"""Render a matched inspection with the separate original cuff, in cm."""
from pathlib import Path
import bpy,os,math
from mathutils import Matrix
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
variant=os.environ.get('TORRID_PALM','Ember')
bpy.ops.wm.open_mainfile(filepath=str(root/'Art/Rill'/variant/'Hands.blend'),load_ui=False,use_scripts=False)
S=bpy.context.scene
rig=bpy.data.objects['Armature']
hands=bpy.data.objects['SK_'+variant]
old=bpy.data.objects['SK_Rigger_Hands']
cuff=bpy.data.objects['SK_Rigger_Cuffs']
for obj in S.objects:obj.hide_render=obj!=cuff and obj!=rig
old.hide_set(False)
def attach(data):
    ob=bpy.data.objects.new(data.name,data);S.collection.objects.link(ob);return ob
cam=attach(bpy.data.cameras.new("Inspection"));cam.data.lens=48;S.camera=cam
S.render.engine='CYCLES';S.cycles.samples=6;S.cycles.use_denoising=True
S.render.resolution_x=1280;S.render.resolution_y=720;S.render.resolution_percentage=100
S.render.film_transparent=False
S.world=bpy.data.worlds.new('Blue gray');S.world.color=(.075,.09,.12)
S.render.image_settings.file_format='PNG';S.render.use_sequencer=False
S.view_settings.view_transform='AgX';S.view_settings.exposure=0
out=root/'Saved/Studio/frames/Blender'
out.mkdir(parents=True,exist_ok=True)
def aim(obj,target,delta):
    obj.location=target+Vector(delta)
    obj.rotation_euler=(-Vector(delta)).to_track_quat('-Z','Y').to_euler()
lights=[]
for i,(delta,w,size,color) in enumerate([((-22,-18,26),27000,22,(1,.82,.64)),((16,14,15),24000,12,(1,.62,.34)),((17,-20,9),13500,15,(.65,.79,1))]):
    ob=attach(bpy.data.lights.new(str(i),'AREA'));ob.data.energy=w;ob.data.size=size;ob.data.color=color
    lights.append((ob,delta))
cam.data.angle=math.radians(82)
for frame in (51,83,126):
    S.frame_set(frame)
    pt=rig.matrix_world@rig.pose.bones['middle_01.L'].head
    # Mirror the camera-space arc in Blender's right, forward, up axes.
    back=1 if frame==126 else 0
    turn=Matrix.Rotation(math.radians(27*back),3,'Z')@Matrix.Rotation(math.radians(38+22*back),3,'X')
    wrist=Vector((-7,31,-7))
    shift=Vector((2.7+.4*back,5-12-back,-1+.45-.45*back))+wrist-turn@wrist
    cam.location=turn.inverted()@(-shift)
    cam.rotation_euler=(turn.inverted()@Matrix.Rotation(math.pi/2,3,'X')).to_euler()
    for ob,delta in lights:aim(ob,pt,delta)
    for model in (hands,):
        old.hide_render=model!=old;hands.hide_render=model!=hands
        name='Legacy' if model==old else variant
        S.render.filepath=str(out/f'VelumTurn{name}{frame}.png')
        print('VELUM VIEW',S.render.filepath,flush=True)
        bpy.ops.render.render(write_still=True)
