"""Blender 5.3. Match the floor mixes at two strengths under a raking softbox."""
import bpy,math,os,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
A=R/'Art/Inlay'
D=R/'Saved/Studio/frames/Blender'
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.engine='CYCLES'
S.cycles.samples=5
S.cycles.use_denoising=True
S.render.resolution_x=1376;S.render.resolution_y=820;S.render.resolution_percentage=100
S.world=bpy.data.worlds.new('Courtyard')
S.world.color=(.17,.2,.24)
S.view_settings.view_transform='AgX'
S.render.image_settings.file_format='PNG'
def attach(data,xyz,aim):
    ob=bpy.data.objects.new(data.name,data)
    S.collection.objects.link(ob);ob.location=xyz
    ob.rotation_euler=(Vector(aim)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    return ob
S.camera=attach(bpy.data.cameras.new('Inspect'),(0,-4.8,8.1),(0,0,0))
S.camera.data.type='ORTHO';S.camera.data.ortho_scale=9.1
light=attach(bpy.data.lights.new('Warm window','AREA'),(-3.3,1,5),(0,0,0))
light.data.size=5;light.data.energy=840;light.data.color=(1,.84,.72)
fill=attach(bpy.data.lights.new('Clerestory','AREA'),(3.8,-1,3.3),(0,0,0))
fill.data.size=4;fill.data.energy=475;fill.data.color=(.91,.96,1)
tiles={r['name']:r for r in json.loads((R/'Art/Sirocco/Tiles.json').read_text())}
names=json.loads((A/'Patterns.json').read_text())
ground=[0x8e442c,0x84455a,0x5b5550,0x275552,0xa8c2b7,0x8f2336,0xb06331,0x283b64]
inks=[];grains=[]
for i,r in enumerate(names):
    x=2.17*(i%4-1.5);y=1.465 if i<4 else -1.465
    bpy.ops.mesh.primitive_plane_add(size=2,location=(x,y,0))
    o=bpy.context.object;o.name=r['name'];o.scale=(1,1.31,1)
    thick=o.modifiers.new('Bound edge','SOLIDIFY');thick.thickness=.041
    m=bpy.data.materials.new(o.name);o.data.materials.append(m);m.use_nodes=True
    g=m.node_tree;bs=g.nodes.get('Principled BSDF')
    bs.location=(150,0);g.nodes.get('Material Output').location=(540,0)
    def node(t,x,y):
        n=g.nodes.new('ShaderNode'+t);n.location=(x,y);return n
    wire=g.links.new
    uv=node('TexCoord',-1770,400).outputs['UV']
    def scaled(scale,y):
        v=node('VectorMath',-1540,y);v.operation='MULTIPLY';v.inputs[1].default_value=scale
        wire(uv,v.inputs[0]);return v.outputs[0]
    warp=1.25 if i==4 else 1.22 if i==2 else 1.35
    grain=scaled((2/warp,2.62/warp,1),132)
    def tex(path,y,coord,data=False):
        n=node('TexImage',-1270,y)
        n.image=bpy.data.images.load(str(path),check_existing=True)
        if data:n.image.colorspace_settings.name='Non-Color'
        wire(coord,n.inputs[0]);return n.outputs[0]
    def mix(op,a,b,t,x,y):
        n=node('MixRGB',x,y);n.blend_type=op;n.inputs[0].default_value=t
        for src,dest in [(a,n.inputs[1]),(b,n.inputs[2])]:
            if isinstance(src,tuple):dest.default_value=(*src,1)
            else:wire(src,dest)
        return n
    item=tiles[r['base']]
    al,nm,orm=[tex(R/'Art/Sirocco'/('T_Dust_'+r['base']+'_'+k+'.png'),300-j*385,grain,j>0) for j,k in enumerate(('B','N','ORM'))]
    plate=tex(A/f'T_Bolt{i}.png',684,uv)
    linear=tuple(((c/255+.055)/1.055)**2.4 for c in ground[i].to_bytes(3,'big'))
    pigment=mix('MIX',linear,plate,.87,-666,678);inks.append(pigment)
    tooth=mix('DIVIDE',al,tuple(item['mean']),1,-814,226)
    wash=mix('MIX',(1,1,1),tooth.outputs[0],.82,-545,226);grains.append(wash)
    end=mix('MULTIPLY',pigment.outputs[0],wash.outputs[0],1,-204,380)
    wire(end.outputs[0],bs.inputs['Base Color'])
    inv=node('SeparateColor',-867,-131);wire(nm,inv.inputs[0])
    invert=node('Math',-672,-166);invert.operation='SUBTRACT';invert.inputs[0].default_value=1
    wire(inv.outputs[1],invert.inputs[1])
    rgb=node('CombineColor',-476,-114)
    for k,v in enumerate([inv.outputs[0],invert.outputs[0],inv.outputs[2]]):wire(v,rgb.inputs[k])
    normal=node('NormalMap',-207,-78);wire(rgb.outputs[0],normal.inputs['Color']);wire(normal.outputs[0],bs.inputs['Normal'])
    split=node('SeparateColor',-842,-512);wire(orm,split.inputs[0]);wire(split.outputs[1],bs.inputs['Roughness'])
    if i==2:wire(split.outputs[2],bs.inputs['Metallic'])
def render(label):
    S.render.filepath=str(D/f'Inlay_{label}.png')
    bpy.ops.render.render(write_still=True)
    print('INLAY FRAME',label,flush=True)
if os.getenv('INLAY_TRIALS'):
    for label,alpha,factor in [('Press',1.,0.),('Weather',.87,.82),('Worn',.51,.6)]:
        for v in inks:v.inputs[0].default_value=alpha
        for v in grains:v.inputs[0].default_value=factor
        render(label)

import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inlay_path import abrade
abrade(inks,grains,names)
render('Path')
S.render.filepath='//Review/'
bpy.ops.wm.save_as_mainfile(filepath=str(A/'Path.blend'),compress=True,relative_remap=True)
