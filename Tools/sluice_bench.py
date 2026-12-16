# Add the independent wheel, menisci and ruler marks to the keyed bench mechanism.
import bpy,math,json
from math import pi,sin,cos
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
sc=bpy.context.scene
def empty(name,at):
    obj=bpy.data.objects.new(name,None);sc.collection.objects.link(obj);obj.location=at;obj.empty_display_size=.04
    return obj
def skin(obj,material,bevel,owner=None):
    obj.parent=owner
    obj.data.materials.append(bpy.data.materials[material])
    m=obj.modifiers.new('Break edge','BEVEL');m.width=bevel;m.segments=3
    obj.modifiers.new('Burnish','WEIGHTED_NORMAL')
    return obj
gold='Brass';black='Black iron';pat='Oxidised copper'
def bar(name,at,dim,m,owner=None,a=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at,rotation=(0,-a,0));o=bpy.context.object;o.name=name
    for v in o.data.vertices:
        for i in range(3):v.co[i]*=dim[i]
    return skin(o,m,.0014,owner)
def disc(at,r,d,m,owner=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=r,depth=d,rotation=(pi/2,0,0),location=at)
    return skin(bpy.context.object,m,.0016,owner)
wheel=empty('Valve | spring return',(0,-.43,-1.022))
paint=bpy.data.materials[pat].copy();paint.name='Oxide red'
node=paint.node_tree.nodes.get('Principled BSDF')
for wire in list(node.inputs['Base Color'].links):paint.node_tree.links.remove(wire)
node.inputs['Base Color'].default_value=(.39,.047,.01,1)
bpy.ops.mesh.primitive_torus_add(major_radius=.138,minor_radius=.014,major_segments=80,minor_segments=14,rotation=(pi/2,0,0))
rim=bpy.context.object;rim.parent=wheel;rim.data.materials.append(paint)
for f in rim.data.polygons:f.use_smooth=True
for j in range(5):
    a=2*pi*j/5
    bar('Web',(-.08*cos(a),0,.08*sin(a)),(.116,.016,.016),gold,wheel,pi-a)
disc((0,-.355,-1.022),.065,.14,pat)
disc((0,0,0),.04,.045,'Oxide red',wheel)
disc((0,-.029,0),.018,.02,gold,wheel)
disc((-.138,-.023,0),.011,.055,gold,wheel)
disc((-.138,-.077,0),.017,.071,'Ivory',wheel)
floats=empty('Float carriage',(0,0,0))
columns=empty('Glass columns',(0,0,.501-2.107))
for x in (-.876,.876):
    bar('Turquoise water',(x,-.312,.68),(.103,.019,1.36),'Enamel',columns)
    bar('Float',(x,-.328,0),(.117,.018,.034),gold,floats)
    for side in [-1,1]:bar('Ruler',(x+side*.063,-.31,-.926),(.015,.009,1.36),gold)
    for i in range(1,9):bar('Scale',(x+.038*(1 if x>0 else -1),-.351,-1.606+1.36*i/9),(.044,.009,.009),'Ivory')
def smooth(t):
    t=max(0,min(t,1));return t*t*(3-2*t)
for frame,level,*_ in json.loads((root/'Art/Lathe/ValveMotion.json').read_text()):
    age=(frame-9)/24
    wheel.rotation_euler.y=-2.35*(smooth(age/.18)-smooth((age-.86)/.25))
    columns.scale.z=level
    floats.location.z=-1.606+1.36*level
    for o,ch in [(wheel,'rotation_euler'),(columns,'scale'),(floats,'location')]:o.keyframe_insert(ch,frame=frame+1)
cam=sc.camera.copy();cam.data=sc.camera.data.copy();cam.animation_data_clear()
sc.collection.objects.link(cam);sc.camera=cam;cam.location=(0,-3.596,-.47)
cam.rotation_euler=(Vector((0,-.346,-.384))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=18/math.tan(pi/5)
sc.render.threads=3
for frame in (0,19,45):
    sc.frame_set(frame+1);sc.render.filepath=str(root/f'Saved/Studio/frames/Blender/Sluice_{frame:02d}.png')
    bpy.ops.render.render(write_still=True)
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Art/Lathe/Sluice.blend'),compress=True)
