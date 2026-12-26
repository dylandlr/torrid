import bpy, sys, os, mathutils
argv=sys.argv[sys.argv.index('--')+1:]; BLEND, IDLE, PNG = argv
bpy.ops.wm.open_mainfile(filepath=BLEND)
sc=bpy.context.scene; sef=bpy.data.objects['Armature']; body=bpy.data.objects['SK_EX_Vendor50']
for o in bpy.data.objects:
    if o.type=='MESH' and o!=body: o.hide_render=True
before=set(bpy.data.actions)
bpy.ops.import_scene.fbx(filepath=IDLE)
acts=[a for a in bpy.data.actions if a not in before]
for o in list(bpy.context.selected_objects): bpy.data.objects.remove(o)
sef.animation_data_create(); sef.animation_data.action=acts[0]
try: sef.animation_data.action_slot=acts[0].slots[0]
except Exception as e: print('slot',e)
fr=acts[0].frame_range; print('idle frames',fr, acts[0].name)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=24; sc.render.resolution_x=500; sc.render.resolution_y=900
w=bpy.data.worlds.new('W'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.18,0.18,0.2,1); sc.world=w
for name,loc,e in [('K',(-150,-250,300),2.5e6),('R',(200,150,250),1.2e6)]:
    L=bpy.data.lights.new(name,'POINT'); L.energy=e; o=bpy.data.objects.new(name,L); o.location=loc; sc.collection.objects.link(o)
cam=bpy.data.objects.new('C',bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=50; cam.data.clip_end=1e5
from PIL import Image
tiles=[]
for i,(f,d) in enumerate([(None,(0,-1,0.12)),(int(fr[0]+(fr[1]-fr[0])*0.3),(0.6,-0.8,0.12)),(int(fr[0]+(fr[1]-fr[0])*0.7),(-0.6,-0.8,0.12)),(int(fr[1]),(1,0,0.1))]):
    if f is None: sef.data.pose_position='REST'
    else: sef.data.pose_position='POSE'; sc.frame_set(f)
    dv=mathutils.Vector(d).normalized(); c=mathutils.Vector((0,0,92)); cam.location=c+dv*430; cam.rotation_euler=(-dv).to_track_quat('-Z','Y').to_euler()
    p=os.path.join(os.path.dirname(os.path.abspath(PNG)), f'_p{i}.png'); sc.render.filepath=p; bpy.ops.render.render(write_still=True); tiles.append(p)
W=Image.new('RGB',(2000,900))
for i,p in enumerate(tiles): W.paste(Image.open(p).convert('RGB'),(i*500,0))
W.save(PNG)
