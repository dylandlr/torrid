"""Render the fitted Blender albedo. Optional --body and --angle flags."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.deps'))
import bpy, math
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Art/Figures.blend'))
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=1
s.cycles.use_denoising=False
full="--body" in sys.argv
s.render.resolution_x=600
s.render.resolution_y=1500 if full else 600
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='Standard'
bpy.ops.object.camera_add(rotation=(math.pi/2,0,0))
cam=bpy.context.object
cam.data.type='ORTHO'
s.camera=cam
for ob in s.objects:
    if ob.type=='MESH': ob.hide_render=True
for name,h in zip(['Iona','Mara','Sef','Keeper'],[1.75,1.69,1.82,2.65]):
    ob=bpy.data.objects[name]
    ob.hide_render=False
    if '--angle' in sys.argv: ob.rotation_euler.z=math.radians(-60 if '--hands' in sys.argv else 48)
    cam.location=(ob.location.x,-5,h*(.50 if full else .90))
    cam.data.ortho_scale=(1 if full else .20)*h
    if '--hands' in sys.argv:
        cam.data.ortho_scale=.35
        x,y,z={'Iona':(.25,-.04,.755),'Sef':(.3,0,.845),'Mara':(.27,-.06,.776),'Keeper':(0,-.38,1.82)}[name]
        angle=ob.rotation_euler.z
        cam.location=(ob.location.x+x*math.cos(angle)-y*math.sin(angle),-5,z)
    g=ob.data.materials[0].node_tree
    c=g.nodes.get('Principled BSDF').inputs[0].links[0].from_node
    shader=g.nodes.new('ShaderNodeEmission')
    g.links.new(c.outputs[0],shader.inputs[0])
    g.links.new(shader.outputs[0],g.nodes.get('Material Output').inputs[0])
    s.render.filepath=str(ROOT/'Saved/Logs'/(('Oblique' if '--angle' in sys.argv else '')+('Hands' if '--hands' in sys.argv else 'Body' if full else 'Fitted')+name+'.png'))
    bpy.ops.render.render(write_still=True)
    ob.hide_render=True
