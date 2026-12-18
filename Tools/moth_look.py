"""Matched Cycles tests for the counter and actual returned FBX files."""
from pathlib import Path
import bpy,sys,math
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
D=R/'Art/Moth'
folder=R/'Saved/Studio/Moth/Blender'
folder.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(D/'Orso.blend'),load_ui=False)
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.seed=45
s.cycles.use_denoising=True;s.render.resolution_percentage=100
s.render.resolution_x=768;s.render.resolution_y=768
s.world=bpy.data.worlds.new('Warm floor');s.world.color=(.17,.15,.12)
def aim(o,at):o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
s.camera=cam=bpy.context.object
cam.data.lens=68;cam.data.clip_end=3000
for loc,energy,size,color in [((-125,-190,243),950000,155,(1,.85,.69)),((126,-110,155),410000,90,(.68,.85,1)),((0,115,221),920000,105,(1,.81,.48))]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    lit=bpy.context.object;aim(lit,(0,0,144))
    lit.data.energy=energy;lit.data.shape='DISK';lit.data.size=size;lit.data.color=color
def take(name,frame,loc,at):
    cam.location=loc;aim(cam,at);s.frame_set(frame)
    s.render.filepath=str(folder/(name+'.png'))
    bpy.ops.render.render(write_still=True)
def views(stage):
    take(stage+'Face',1,(27,-95,164),(0,-10,163))
    take(stage+'Work',135,(36,-242,160),(0,-19,124))
    take(stage+'Back',223,(-111,219,149),(0,0,122))
    take(stage+'Serve',228,(-36,-250,145),(0,-24,128))
rig=bpy.data.objects['Armature']
head=bpy.data.objects['SK_Orso']
# Orso.blend now keys the face for A_Counter (blinks at the Work and Serve
# frames). These stills compare the fit with the returned meshes, which carry
# no face keys, so hold the face at rest as before.
head.data.shape_keys.animation_data_clear()
for k in head.data.shape_keys.key_blocks:k.value=0
with bpy.data.libraries.load(str(R/'Art/Player/Flax/Brine/Sculpt.blend'),link=False) as (src,dst):
    dst.objects=['SK_Rigger_Flax']
old=dst.objects[0]
s.collection.objects.link(old)
def fit(o,t):
    o.parent=rig;o.hide_render=False
    for m in o.modifiers:
        if m.type=='ARMATURE':m.object=rig
    for n in range(len(o.data.materials)):
        o.data.materials[n]=t.data.materials[n]
    if o.data.color_attributes:
        print('MOTH color',list(o.data.color_attributes.keys()),flush=True)
        o.data.color_attributes[0].name='Base'
fit(old,head)
head.hide_render=True
take('SourceFace',1,(27,-95,164),(0,-10,163))
old.hide_render=True;head.hide_render=False
views('Fit')
for title in ('SK_Oilskin','SK_Orso'):
    ref=bpy.data.objects[title];ref.hide_render=True
    bpy.ops.import_scene.fbx(filepath=str(D/(title+'.fbx')),colors_type='SRGB',use_custom_normals=True)
    item=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    # FBX may sort material IDs, so replace each slot by name.
    slots={m.name:m for m in ref.data.materials}
    for j,mat in enumerate(item.data.materials):item.data.materials[j]=slots[mat.name.split('.')[0]]
    fit(item,item)
views('Return')
