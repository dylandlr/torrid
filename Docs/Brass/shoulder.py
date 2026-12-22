"""Run in Blender with --background --factory-startup --python-exit-code 1 --python shoulder.py"""
from pathlib import Path
from math import sin, cos, pi, sqrt, atan2
import bpy
from mathutils import Vector

assert bpy.app.background and not bpy.data.filepath, "Use a fresh background session"
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system='METRIC'
s.unit_settings.scale_length=.001
s.unit_settings.length_unit='MILLIMETERS'
s.frame_start=1
s.frame_end=121
s.render.fps=30
def finish(name,rgb):
    o=bpy.context.object
    o.name=name
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,1)
    o.data.materials.append(m)
    return o
def block(name,dims,col):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o=finish(name,col)
    for v in o.data.vertices:
        for i in range(3):v.co[i]*=dims[i]
    mod=o.modifiers.new('Rolled edge','BEVEL')
    mod.width=1
    mod.segments=3
    return o
brass=(.85,.39,.09)
iron=(.07,.21,.21)
bpy.ops.mesh.primitive_uv_sphere_add(radius=80,segments=64,ring_count=32)
body=finish('Shoulder proxy R80',(.36,.43,.45))
bars=[block('Link '+str(i),(90,6,9),brass) for i in range(2)]
tracks=[block('Guide '+str(i),(8,4,94),iron) for i in range(2)]
plate=block('Moving shell',(6,54,104),iron)
pins=[]
for i in range(5):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=5,depth=34 if i<4 else 21,rotation=(pi/2,0,0))
    pins.append(finish('Pin '+str(i),(.67,.55,.3)))
def key(o,pos):
    o.location=pos
    o.keyframe_insert(data_path='location')
gap=1e9
for frame in range(1,122):
    s.frame_set(frame)
    w=53-23*cos(2*pi*(frame-1)/120)
    h=sqrt(90**2-w**2)
    for i,sign in enumerate((-1,1)):
        b=bars[i]
        b.rotation_euler.y=sign*atan2(h,w)
        b.keyframe_insert(data_path='rotation_euler')
        key(b,(94+w/2,sign*5,0))
        key(tracks[i],(94+i*w,12,0))
        for j in range(2):key(pins[i*2+j],(94+i*w,0,(j-.5)*h))
    key(pins[4],(94+w/2,0,0))
    key(plate,(94+w+9,0,0))
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    for obj in bars+tracks+pins+[plate]:
        ev=obj.evaluated_get(dg)
        gap=min(gap,min((ev.matrix_world@v.co).x for v in ev.data.vertices)-80)
    for i,b in enumerate(bars):
        for j in range(2):
            tip=b.matrix_world@Vector(((j-.5)*90,0,0))
            pin=pins[2*j+(j if i==0 else 1-j)]
            assert abs(tip.x-pin.location.x)+abs(tip.z-pin.location.z)<.001
assert gap>=8.99,gap
print('121 frames, minimum X separation from proxy tangent plane (mm)',gap)
s.frame_set(31)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.clip_end=5000
        sp.region_3d.view_distance=420
        sp.region_3d.view_location=(50,0,0)
        sp.region_3d.view_rotation=Vector((-.45,1,-.28)).to_track_quat('-Z','Y')
        sp.shading.color_type='MATERIAL'
        sp.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_name('Shoulder.blend')),compress=True)
