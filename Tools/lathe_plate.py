"""Cycles albedo plate. Kiln-fired copper green under a worn nine-sector transfer."""
import bpy,math
from pathlib import Path
from math import pi,sin,cos
out=Path(__file__).resolve().parents[1]/'Art/Lathe'
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=4;sc.cycles.use_denoising=False
sc.render.resolution_x=sc.render.resolution_y=2048;sc.render.resolution_percentage=100
sc.render.threads_mode='FIXED';sc.render.threads=5
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='Standard'
cam=bpy.data.objects.new('Plate',bpy.data.cameras.new('Plate'));sc.collection.objects.link(cam)
sc.camera=cam;cam.location=(0,0,2);cam.data.type='ORTHO';cam.data.ortho_scale=2.
def lin(rgb):return tuple((((rgb>>k)&255)/255.)**2.2 for k in (16,8,0))+(1.,)
def mat(name,stops,scale,grain):
    m=bpy.data.materials.new(name);m.use_nodes=True
    g=m.node_tree;g.nodes.clear();wire=g.links.new
    def n(kind,x,y):
        u=g.nodes.new('ShaderNode'+kind);u.location=(x,y);return u
    coords=n('NewGeometry',-980,0).outputs['Position']
    def noise(hz,y):
        node=n('TexNoise',-770,y)
        node.inputs['Scale'].default_value=hz;node.inputs['Detail'].default_value=6;node.inputs['Roughness'].default_value=.69
        wire(coords,node.inputs['Vector']);return node.outputs['Fac']
    mask=n('MixRGB',-520,0);mask.inputs[0].default_value=grain
    wire(noise(scale,0),mask.inputs[1]);wire(noise(122,-400),mask.inputs[2])
    ramp=n('ValToRGB',-275,0);wire(mask.outputs[0],ramp.inputs[0])
    r=ramp.color_ramp.elements
    for k,(at,c) in enumerate(stops):
        a=r[k] if k<2 else r.new(at);a.position=at;a.color=lin(c)
    ink=n('Emission',70,0);wire(ramp.outputs[0],ink.inputs['Color'])
    wire(ink.outputs[0],n('OutputMaterial',300,0).inputs[0]);return m
base=mat('Pool of copper',[(.31,0x092d33),(.68,0x105155),(.42,0x11474a),(.54,0x1b575b),(.625,0x327475)],4.,.23)
dark=mat('Recess',[(.28,0x051b1c),(.68,0x17474a)],10.,.29)
aqua=mat('Transfer',[(.35,0x103339),(.64,0x639993),(.49,0x285c5e)],25.,.4)
gold=mat('Worn gilt',[(.36,0x174d50),(.67,0xd6ad66),(.456,0x1f5357),(.498,0x987542)],42.,.3)
def ribbon(name,edges,z,m):
    vs=[(r*cos(a),r*sin(a),z) for a,l,u in edges for r in (l,u)]
    fs=[(i,i+1,i+3,i+2) for i in range(0,len(vs)-2,2)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.materials.append(m);mesh.update()
    obj=bpy.data.objects.new(name,mesh);sc.collection.objects.link(obj)
def band(r,width,z,m):
    ribbon('Turned border',[(i*pi/512,r-width/2,r+width/2) for i in range(1025)],z,m)
bpy.ops.mesh.primitive_plane_add(size=2.2);bpy.context.object.data.materials.append(base)
# Rings lie inside the brass lip and gear. Artwork aligned to runtime spokes.
for r,w,m in [(.443,.029,dark),(.469,.004,gold),(.485,.0025,aqua),(.889,.016,dark),(.889,.004,gold),(.911,.002,aqua),(.986,.03,dark)]:
    band(r,w,.001 if m==dark else .002,m)
for j in range(9):
    mid=(j+.5)*2*pi/9
    # A double pointed needle is the mark of the nine well leases.
    for side in (-1,1):
        p=[]
        for i in range(65):
            u=i/64
            a=mid+side*(.019+.264*u)
            lo=.524+.328*u
            p.append((a,lo,lo+.008+.082*sin(pi*u)**2))
        ribbon('Lease',p if side==1 else p[::-1],.002,aqua)
    ribbon('Lozenge',[(mid-.049,.736,.737),(mid,.67,.802),(mid+.049,.736,.737)],.003,gold)
    ribbon('Seed',[(mid-.023,.736,.737),(mid,.705,.767),(mid+.023,.736,.737)],.004,dark)
    for k in range(-3,4):
        a=mid+k*.056
        ribbon('Waterline',[(a-.004,.854,.88),(a+.004,.854,.88)],.003,gold if k==0 else aqua)
sc.render.filepath=str(out/'T_NineWells.png')
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'NineWells.blend'),compress=True)
