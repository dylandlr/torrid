"""Build independently mounted foundry tools in centimetres. Local -Y is forward."""
import math
from pathlib import Path
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[1]
folder=root/'Edition'/'Equipment'
folder.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
palette={'Enamel':(.045,.105,.107,.6,.39),'Brass':(.51,.30,.105,.82,.32),
    'Iron':(.11,.12,.125,.83,.32),'Boot':(.031,.028,.026,.08,.72),
    'Lens':(.043,.16,.15,.28,.14),'Red':(.23,.055,.049,.58,.42)}
mats={}
for name,(r,g,b,m,q) in palette.items():
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    node=mat.node_tree.nodes['Principled BSDF']
    node.inputs['Base Color'].default_value=(r,g,b,1)
    node.inputs['Metallic'].default_value=m
    node.inputs['Roughness'].default_value=q
    mats[name]=mat
parts=[]
def finish(o,name,metal):
    o.name=name
    o.data.materials.append(mats[metal])
    parts.append(o)
    return o
def box(name,at,dims,metal,bevel=.35):
    bpy.ops.mesh.primitive_cube_add(size=1,location=at)
    o=bpy.context.object
    o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    mod=o.modifiers.new('Rolled plate edge','BEVEL');mod.width=bevel;mod.segments=3
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return finish(o,name,metal)
def bar(name,a,b,rad,metal,r2=None,n=32):
    a,b=Vector(a),Vector(b)
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=rad,radius2=rad if r2 is None else r2,
        depth=(b-a).length,location=(a+b)*.5)
    o=bpy.context.object;o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
    for f in o.data.polygons:f.use_smooth=len(f.vertices)<=4
    return finish(o,name,metal)
def ellipsoid(name,at,scale,metal):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=at)
    o=bpy.context.object;o.scale=scale
    for f in o.data.polygons:f.use_smooth=True
    return finish(o,name,metal)
def bolt(x,y,z):
    bar('Captive collar',(x,y+.30,z),(x,y-.50,z),.83,'Iron',n=24)
    bar('Hex head',(x,y-.50,z),(x,y-1.0,z),.60,'Brass',n=6)
def cuff():
    bar('Ferrule',(0,3,0),(0,-4,0),6,'Iron')
    for y in (2,-3):bar('Clamp',(0,y+.55,0),(0,y-.55,0),6.5,'Brass')
def export(name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:o.select_set(True)
    bpy.context.view_layer.objects.active=parts[0]
    bpy.ops.object.join();o=bpy.context.object;o.name=name
    scene.cursor.location=(0,0,0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    bpy.ops.export_scene.fbx(filepath=str(folder/('SM_'+name+'.fbx')),use_selection=True,
        object_types={'MESH'},apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        use_triangles=True,use_tspace=True,bake_anim=False)
    parts.clear()
    return o

cuff()
box('Lift backplate',(0,-6,-1),(29,5,17),'Enamel',1)
for x in (-10,10):
    box('Lift tine heel',(x,-7,-6),(3.8,6,9),'Iron')
    box('Fork blade',(x,-24,-9),(3.8,37,2.5),'Iron',.55)
    for z in (-5,4):bolt(x,-8.7,z)
    box('Wear shoe',(x,-35,-7.9),(2.8,8,.55),'Brass',.12)
export('DockFork')
cuff()
bar('Geared drive',(0,-4,0),(0,-15,0),7.2,'Enamel',5.8)
for y in (-6,-9,-12):bar('Housing rings',(0,y+.35,0),(0,y-.35,0),7.1+(y+6)*.12,'Brass')
bar('Auger shaft',(0,-14,0),(0,-45,0),2.1,'Iron',1.4)
verts=[];faces=[]
for i in range(161):
    t=i/160;ang=2*math.pi*3.3*t;y=-15-30*t
    for radius,dy in [(1.6,-.52),(5.5-2.8*t,-.52),(5.5-2.8*t,.52),(1.6,.52)]:
        verts.append((radius*math.cos(ang),y+dy,radius*math.sin(ang)))
    if i:
        a=(i-1)*4
        for j in range(4):faces.append((a+j,a+(j+1)%4,a+4+(j+1)%4,a+4+j))
mesh=bpy.data.meshes.new('Helical flight');mesh.from_pydata(verts,[],faces);mesh.update()
o=bpy.data.objects.new('Cut flight',mesh);scene.collection.objects.link(o);finish(o,'Spiral blade','Iron')
bar('Pilot bit',(0,-44,0),(0,-49,0),2,'Brass',0)
export('BoreAuger')
cuff()
box('Rescue foam manifold',(0,-11,0),(14,18,14),'Red',1.5)
for x in (-4,4):
    bar('Foam reservoir',(x,-8,6),(x,-19,6),2.8,'Iron')
    bar('Seal',(x,-17.5,6),(x,-19,6),3,'Brass')
    bolt(x,-20,-3)
bar('Nozzle',(0,-17,0),(0,-29,0),4,'Brass',2.9)
bar('Foam outlet',(0,-28.5,0),(0,-29.5,0),2.25,'Boot')
export('RescueProjector')
box('Relay surround',(0,0,0),(16.3,2.8,3.4),'Brass',.55)
box('Sight glass gasket',(0,-1.42,0),(14.9,.40,2.60),'Boot',.28)
box('Recessed sight glass',(0,-1.64,0),(14.1,.28,1.98),'Lens',.23)
for side in (-1,1):
    shoulder=(side*7.8,0,0)
    knee=(side*10.8,1.4,-6.9)
    foot=(side*13.1,1.4,-15.6)
    bar('Upper yoke',shoulder,knee,1.00,'Iron',.79)
    bar('Yoke socket',knee,foot,1.18,'Enamel',1.42)
    bar('Gland ring',knee,(side*11.07,1.4,-7.9),1.32,'Brass')
    box('Collar mounting shoe',foot,(4.0,4.2,2.5),'Iron',.4)
    bolt(side*13.1,-.8,-15.6)
    bar('Optic pivot',(side*7.8,-1.32,0),(side*7.8,-1.66,0),.59,'Iron',n=12)
export('Eyepiece')
box('Seat pan',(0,2,3),(27,22,6),'Enamel',1.4)
box('Runner',(0,11,22),(24,4,38),'Iron',1)
ellipsoid('Padded work coat',(0,2,26),(12,8.3,19),'Boot')
ellipsoid('Leather pilot hood',(0,0,49),(8,7.8,10.5),'Boot')
box('Goggles',(0,-6.8,50),(13,2.1,3.2),'Brass',.8)
for x in (-1,1):
    bar('Sleeve',(10*x,1,37),(13*x,-6,23),4,'Enamel',3.3)
    bar('Sleeve',(13*x,-6,23),(8*x,-12,29),3.3,'Enamel',2.3)
    bar('Seated thigh',(7*x,0,12),(8*x,-13,8),5.1,'Boot',4.5)
    bar('Lower leg',(8*x,-13,8),(8*x,-15,-11),3.9,'Boot',3.2)
export('OccupiedSeat')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'FoundryTools.blend'),compress=True)
