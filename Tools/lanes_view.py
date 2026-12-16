"""Independent perspective studies of the six lane crossings in the Blender master.
Run python -B Tools/lanes_view.py. This does not save the Blender document.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'.deps'))
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root/'Art/Streets.blend'), load_ui=False)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=6
scene.cycles.max_bounces=2
scene.cycles.diffuse_bounces=1
scene.cycles.glossy_bounces=1
scene.cycles.use_denoising=True
scene.cycles.use_adaptive_sampling=True
scene.render.threads_mode='FIXED'
scene.render.threads=3
scene.render.use_persistent_data=True
scene.render.resolution_x=900
scene.render.resolution_y=704
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.world=bpy.data.worlds.new('Porcelain sky')
scene.world.use_nodes=True
env=scene.world.node_tree.nodes.get('Background')
env.inputs[0].default_value=(.67,.79,1.,1.)
env.inputs[1].default_value=1.36
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.02
sun=next(o for o in scene.objects if o.type=='LIGHT')
sun.data.energy=4.8
sun.data.color=(1.,.758,.503)
sun.data.angle=.16
scene.camera.data.lens=24.
scene.camera.data.sensor_width=36
scene.camera.data.clip_end=290
for i in [2,0,1,3,4,5]:
    x=19.5*(1 if i%2 else -1)
    direction=-1 if (3*i+1)%4<2 else 1
    y=350+32-32*(i//2)
    scene.camera.location=(x+.38*direction,y+.095*direction,1.67)
    scene.camera.rotation_euler=(Vector((x,y+direction*6.61,3.663))-scene.camera.location).to_track_quat('-Z','Y').to_euler()
    sun.rotation_euler=Vector((.17*(-1 if i%2 else 1),direction*.94,-1.1)).to_track_quat('-Z','Y').to_euler()
    path=root/f'Previews/Lane{i+1}.png'
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    print('Rendered',path,flush=True)
