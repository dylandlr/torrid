import bpy,math,numpy as np
from math import sin,pi
from mathutils import Vector
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sc=bpy.context.scene
sc.view_settings.view_transform='AgX'
sc.world=bpy.data.worlds.new('High dust');sc.world.color=(.42,.35,.30)
sc.render.image_settings.file_format='PNG'
sc.render.threads_mode='FIXED';sc.render.threads=3
sc.render.engine='CYCLES';sc.cycles.samples=8
sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.render.resolution_percentage=100
def look(obj,at):obj.rotation_euler=(Vector(at)-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,-7.1,1.4))
cam=sc.camera=bpy.context.object;cam.data.lens=35;look(cam,(0,0,1.33))
bpy.ops.object.light_add(type='AREA',location=(-2.9,-3.1,4.8))
key=bpy.context.object;key.data.energy=440;key.data.size=2.7;look(key,(0,0,1.5))
def tex(name):
    im=bpy.data.images.load(str(R/('Art/Sirocco/T_Dust_Sail_'+name+'.png')))
    if name=='N':im.colorspace_settings.name='Non-Color'
    im.pack();return im
cloth=tex('B');normal=tex('N')
plate=bpy.data.images.get('T_Suncloth') or bpy.data.images.load(str(R/'Art/Canopy/T_Suncloth.png'))
plate.colorspace_settings.name='Non-Color';plate.pack()
dyes=[(.51,.26,.085),(.098,.37,.36),(.051,.13,.19),(.365,.065,.024)]
weights=[]
for k,dye in enumerate(dyes):
    m=bpy.data.materials.new('Print '+str(k));m.use_nodes=True
    nt=m.node_tree;nodes=nt.nodes
    def node(name,x,y):
        a=nodes.new('ShaderNode'+name);a.location=(x,y);return a
    def conn(src,dst):
        if isinstance(src,bpy.types.NodeSocket):nt.links.new(src,dst)
        else:dst.default_value=src
    def calc(op,a,b,x,y):
        d=node('Math',x,y);d.operation=op;conn(a,d.inputs[0]);conn(b,d.inputs[1]);return d.outputs[0]
    def blend(op,a,b,w,x,y):
        d=node('MixRGB',x,y);d.blend_type=op;conn(w,d.inputs[0]);conn(a,d.inputs[1]);conn(b,d.inputs[2]);return d.outputs[0]
    def sample(im,layer,x,y):
        c=node('UVMap',x-210,y);c.uv_map=layer
        d=node('TexImage',x,y);d.image=im;conn(c.outputs[0],d.inputs[0]);return d.outputs[0]
    bs=nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.78
    weave=sample(cloth,'Grain',-1560,750)
    grain=blend('DIVIDE',weave,(.615128,.537881,.418899,1),1.,-1060,760)
    channels=node('SeparateXYZ',-1180,240);conn(sample(plate,'Cut',-1560,290),channels.inputs[0])
    tint=(*dye,1.)
    w=node('Value',-1170,30);weights.append(w.outputs[0])
    for j,ink in enumerate([(.014,.017,.019,1.),(.87,.622,.301,1.)]):
        alpha=calc('MULTIPLY',w.outputs[0],channels.outputs[j],-945,300-j*240)
        tint=blend('MIX',tint,ink,alpha,-710+j*185,300-j*140)
    base=blend('MULTIPLY',grain,channels.outputs[2],1.,-650,590)
    conn(blend('MULTIPLY',tint,base,1.,-265,420),bs.inputs['Base Color'])
    bump=node('NormalMap',-645,-220);conn(sample(normal,'Grain',-1000,-330),bump.inputs['Color'])
    conn(bump.outputs[0],bs.inputs['Normal'])
    verts=[];faces=[];steps=36
    for j in range(steps+1):
        for i in range(steps+1):
            x=i/steps;y=j/steps
            slack=sin(pi*y)
            verts.append((-3.06+k*1.55+x*1.47,.071*sin(x*pi*5+.8*y)*slack+.018*sin(x*pi*15-3*y),.18+(1-y)*2.33-.075*sin(x*pi)**2-.058*sin(3*pi*x)**2*y))
            a=j*(steps+1)+i
            if i*j:faces.append((a-steps-2,a-1,a,a-steps-1))
    mesh=bpy.data.meshes.new('Cut');mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new(['Storm cicada','Cistern','High sun','Salt bloom'][k],mesh);sc.collection.objects.link(ob);mesh.materials.append(m)
    for f in mesh.polygons:f.use_smooth=True
    for name in ['Grain','Cut']:
        uv=mesh.uv_layers.new(name=name)
        for l in mesh.loops:
            j,i=divmod(l.vertex_index,steps+1)
            uv.data[l.index].uv=(i/steps*1.2,1-j/steps*1.6) if name=='Grain' else ((k%2+i/steps*.992+.004)*.5,1-(k//2+j/steps*.992+.004)*.5)
for name,w in [('Plain',0.),('Deep',.95),('Faded',.59)]:
    for s in weights:s.default_value=w
    sc.render.filepath=str(R/('Saved/Studio/frames/Blender/Suncloth_'+name+'.png'))
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(R/'Art/Canopy/PrintHall.blend'),compress=True)
