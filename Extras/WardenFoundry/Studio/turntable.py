"""Render the saved Blender model with the same light rig at each review angle."""
import bpy
import math
import sys
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
name = sys.argv[sys.argv.index('--') + 1]
model = bpy.data.objects[name]
scene = bpy.context.scene
size = 39 if name == 'WatchHelm' else 228
target = Vector((0, 0, size * .5))
scene.world = bpy.data.worlds.new('Neutral softbox surround')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.61, .65, .70, 1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value = .65
for pos, power, spread in [((-1.4,-2,2), 1.7, 1.3),((1.2,-1,1.2),.9,1.2),((.6,1.8,1.6),2,1.1)]:
    lamp = bpy.data.lights.new('Softbox', 'AREA')
    lamp.energy, lamp.shape, lamp.size = power * size**2 * 35, 'DISK', size * spread
    o=bpy.data.objects.new('Softbox',lamp)
    scene.collection.objects.link(o)
    o.location=target+Vector(pos)*size
    o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
cam = bpy.data.cameras.new('Inspection')
cam.type,cam.ortho_scale,cam.clip_end='ORTHO',size*1.14,size*12
camera=bpy.data.objects.new('Inspection',cam)
scene.collection.objects.link(camera)
scene.camera=camera
scene.render.engine='CYCLES'
scene.cycles.samples=4
scene.cycles.use_denoising=True
scene.render.resolution_x=scene.render.resolution_y=600
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='AgX'
scene.view_settings.exposure=0
dest=root/'Review'/name
dest.mkdir(parents=True,exist_ok=True)
for view,angle in [('Front',0),('Left',90),('Back',180),('Right',270)]:
    a=math.radians(angle)
    camera.location=target+Vector((math.sin(a),-math.cos(a),0))*size*3
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(dest/(view+'.png'))
    bpy.ops.render.render(write_still=True)
