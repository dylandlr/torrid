"""A shared display of the actual animated GLBs for the studio register."""
from pathlib import Path
import bpy, math, sys
from mathutils import Vector
from math import radians
R=Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.render.fps=60
s.cycles.samples=26
s.cycles.max_bounces=5
s.cycles.use_denoising=True
s.render.resolution_x=2880
s.render.resolution_y=1440
s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Foundry')
s.world.use_nodes=True
w=s.world.node_tree.nodes.get('Background')
w.inputs[0].default_value=(.51,.57,.61,1.)
w.inputs[1].default_value=.195
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX';prefs.refresh_devices()
    for dev in prefs.devices:dev.use=dev.type=='OPTIX'
    if any(dev.use for dev in prefs.devices):s.cycles.device='GPU'
except Exception:pass
def mat(name,col,m,r):
    ob=bpy.data.materials.new(name);ob.use_nodes=True
    sh=ob.node_tree.nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=(*col,1.)
    sh.inputs['Metallic'].default_value=m
    sh.inputs['Roughness'].default_value=r
    return ob
def disk(x,y,z,d,h,surface):
    bpy.ops.mesh.primitive_cylinder_add(vertices=160,radius=d/2,depth=h,location=(x,y,z))
    o=bpy.context.object
    o.data.materials.append(surface)
    m=o.modifiers.new('Rolled edge','BEVEL');m.width=min(.015,h/4);m.segments=4
    for p in o.data.polygons:p.use_smooth=abs(p.normal.z)<.5
slate=mat('Oilstone',(.048,.055,.06),.22,.48)
brass=mat('Wire',(.51,.255,.082),.8,.31)
ink=mat('India ink',(.012,.02,.024),.12,.53)
# Compose in studio units. Display risers and magnification are for visual comparison.
roles=[('Dew',-.64,.18,.10,.925,.924,4),('Porter',-1.674,-.18,.11,1.4,1.04,5),
       ('Mole',.55,-.31,.13,1.4,1.38,1),('Sweep',1.819,.31,.53,1.85,1.323,-27)]
for name,x,y,h,size,d,yaw in roles:
    before=set(s.objects)
    bpy.ops.import_scene.gltf(filepath=str(R/'Art/Service/Rigged'/(name+'.glb')),import_pack_images=True)
    root,=[ob for ob in set(s.objects)-before if not ob.parent]
    root.location=(x,y,h);root.rotation_mode='XYZ';root.rotation_euler.z=radians(yaw)
    root.scale=(size,)*3
    disk(x,y,h/2,d-.039,h,slate)
    disk(x,y,h-.025,d,.047,ink)
    disk(x,y,h-.046,d+.004,.009,brass)
    disk(x,y,h-.007,d-.019,.014,slate)
    if h>.18:
        for zc in (.039,.066,h-.103):disk(x,y,zc,d-.03,.009,brass)
    if name=='Mole':
        # Reuse the running movement above its housing, including fitted mounting posts.
        gear=next(ob for ob in root.children if 'Clockwork' in ob.name)
        gear.parent=None;gear.scale=(1.87,)*3;gear.rotation_mode='XYZ';gear.rotation_euler.z=radians(-9)
        gear.location=(.65,.50,1.13)
s.frame_set(0)
bpy.ops.mesh.primitive_plane_add(size=160,location=(0,0,-.001))
bpy.context.object.data.materials.append(slate)
bpy.ops.mesh.primitive_plane_add(size=120,location=(0,2.75,0),rotation=(math.pi/2,0,0))
bpy.context.object.data.materials.append(ink)
def look(o,at):
    o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(pos,at,sz,power,col):
    light=bpy.data.lights.new('Sidelight','AREA')
    light.energy=power;light.color=col;light.shape='DISK';light.size=sz
    o=bpy.data.objects.new('Sidelight',light);s.collection.objects.link(o)
    o.location=pos;look(o,at)
lamp((-3.5,-3.9,5.32),(0,0,1.2),3.3,354,(1.,.932,.84))
lamp((2.9,-2.2,2.98),(.7,0,.94),2.,141,(.77,.86,1.))
lamp((.87,1.43,3.68),(0,0,.85),2.12,284,(1.,.78,.5))
lamp((-.14,-4.04,1.72),(-.3,0,1.),1.19,83,(1.,.939,.84))
lamp((-2.,1.14,2.4),(-.15,2.75,.92),2.,44,(.45,.75,.94))
cam=bpy.data.cameras.new('Inventory');cam.lens=88
o=bpy.data.objects.new('Inventory',cam);s.collection.objects.link(o)
s.camera=o;o.location=(.06,-13.01,2.87);look(o,(.06,0,1.115))
s.render.filepath=str(R/'Previews/Foundry/Collection.png')
bpy.ops.render.render(write_still=True)
