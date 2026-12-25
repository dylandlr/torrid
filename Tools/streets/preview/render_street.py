"""Render views of a street drawn by draw_street.py, in Blender's Cycles.

Stand-in materials, real sun angle. For judging shape before a turn on Unreal, never for
showing what the game looks like.   python render_street.py in.bin outdir [view ...] [--grey] [--size W H] [--samples N]
Needs `pip install bpy`.
"""
import argparse, re, json, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
a=argparse.ArgumentParser(); a.add_argument('bin'); a.add_argument('out'); a.add_argument('views',nargs='*'); a.add_argument('--skins',type=Path,help='folder with one picture per surface (Render.png, Brick.png ...), as -VeySkins would show them'); a.add_argument('--grey',action='store_true'); a.add_argument('--lamp',type=float,default=110.); a.add_argument('--holes',action='store_true'); a.add_argument('--size',nargs=2,type=int,default=[800,450]); a.add_argument('--samples',type=int,default=12); a.add_argument('--threads',type=int,default=0)
a=a.parse_args(); HERE=Path(__file__).resolve().parent
views=json.loads((HERE/'views.json').read_text())
# The sixteen places the game films, read from the game's own table.
for k,*v in re.findall(r'\{TEXT\("(\w+)"\),'+','.join([r'([-\d.]+)']*4)+r'\}',(HERE.parents[2]/'Source/Torrid/StreetViews.inl').read_text()): views['Film'+k]=[*map(float,v),82]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
# style: roughness, metallic, fine grain
LOOK={0:(.92,0,.10),1:(.45,.7,.05),2:(.35,0,.02),3:(.8,0,.02),4:(.6,.15,.06),5:(.95,0,.08),6:(.95,0,.2),7:(.85,0,.12),8:(.9,0,.05),9:(.85,0,.25),10:(.85,0,.2)}
SKIN={0:'Render',19:'RenderWorn',20:'Brick',21:'Stone',4:'PaintedWood',22:'BareWood',1:'Iron',23:'Copper',24:'Slate',5:'Canvas',9:'Setts',10:'Flags'}
for new,old in {19:0,20:0,21:0,22:4,23:1,24:4}.items(): LOOK[new]=LOOK[old]
if a.skins: LOOK[1]=(.5,.25,0); LOOK[23]=(.55,.3,0)
def picture(s):
    f=a.skins/(SKIN[s]+'.png') if a.skins and s in SKIN else None
    if not f or not f.exists(): return None
    i=bpy.data.images.load(str(f)); w=np.empty(len(i.pixels),'f4'); i.pixels.foreach_get(w); w=w.reshape(-1,4)[:,:3]; return i,np.where(w<.04045,w/12.92,((w+.055)/1.055)**2.4).mean(0)
mats={}
def mat(s):
    if s in mats: return mats[s]
    m=bpy.data.materials.new(f'style{s}'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; r,me,g=LOOK.get(s,(.7,0,.05))
    c=n.new('ShaderNodeVertexColor'); c.layer_name='c'; e=n.new('ShaderNodeAttribute'); e.attribute_name='glow'
    b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=0 if a.grey else me
    t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=.9; t.inputs['Detail'].default_value=6; geo=n.new('ShaderNodeNewGeometry'); l.new(geo.outputs['Position'],t.inputs['Vector'])
    mp=n.new('ShaderNodeMapRange'); mp.inputs['To Min'].default_value=1-3*g; mp.inputs['To Max'].default_value=1+2*g; l.new(t.outputs['Fac'],mp.inputs['Value'])
    mul=n.new('ShaderNodeVectorMath'); mul.operation='SCALE'; l.new(c.outputs['Color'],mul.inputs[0]); l.new(mp.outputs['Result'],mul.inputs['Scale'])
    got=picture(s)
    if got:
        # What Unreal's material does: the picture over its own mean, times the house's paint. The grey of the picture stands in for the relief.
        uv=n.new('ShaderNodeUVMap'); uv.uv_map='uv'; i=n.new('ShaderNodeTexImage'); i.image=got[0]; l.new(uv.outputs[0],i.inputs['Vector'])
        d=n.new('ShaderNodeVectorMath'); d.operation='DIVIDE'; l.new(i.outputs['Color'],d.inputs[0]); d.inputs[1].default_value=[float(x) for x in got[1]]
        k=n.new('ShaderNodeVectorMath'); k.operation='MULTIPLY'; l.new(d.outputs[0],k.inputs[0]); l.new(c.outputs['Color'],k.inputs[1]); mul=k
        bump=n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.35; bump.inputs['Distance'].default_value=.01; l.new(i.outputs['Color'],bump.inputs['Height']); l.new(bump.outputs[0],b.inputs['Normal'])
    if a.grey: b.inputs['Base Color'].default_value=(.45,.45,.45,1)
    else:
        l.new(mul.outputs['Vector'],b.inputs['Base Color']); l.new(c.outputs['Color'],b.inputs['Emission Color']); l.new(e.outputs['Fac'],b.inputs['Emission Strength'])
    out=n['Material Output']; mix=n.new('ShaderNodeMixShader'); haze=n.new('ShaderNodeEmission'); haze.inputs['Color'].default_value=(.60,.47,.34,1); haze.inputs['Strength'].default_value=.55
    lp=n.new('ShaderNodeLightPath'); f=n.new('ShaderNodeMath'); f.operation='MULTIPLY'; f.inputs[1].default_value=-.0042; l.new(lp.outputs['Ray Length'],f.inputs[0])
    x=n.new('ShaderNodeMath'); x.operation='EXPONENT'; l.new(f.outputs[0],x.inputs[0]); o=n.new('ShaderNodeMath'); o.operation='SUBTRACT'; o.inputs[0].default_value=1; l.new(x.outputs[0],o.inputs[1])
    k=n.new('ShaderNodeMath'); k.operation='MULTIPLY'; l.new(o.outputs[0],k.inputs[0]); l.new(lp.outputs['Is Camera Ray'],k.inputs[1])
    l.new(k.outputs[0],mix.inputs[0]); l.new(b.outputs[0],mix.inputs[1]); l.new(haze.outputs[0],mix.inputs[2]); l.new(mix.outputs[0],out.inputs['Surface']); 
    # Unreal does not draw the back of a face. --holes paints those magenta to find mistakes.
    bad=n.new('ShaderNodeEmission' if a.holes else 'ShaderNodeBsdfTransparent'); bad.inputs['Color'].default_value=(1,0,1,1) if a.holes else (1,1,1,1); pick=n.new('ShaderNodeMixShader'); nb=n.new('ShaderNodeMath'); nb.operation='MULTIPLY'; l.new(geo.outputs['Backfacing'],nb.inputs[0]); l.new(lp.outputs['Is Camera Ray'],nb.inputs[1])
    l.new(nb.outputs[0],pick.inputs[0]); l.new(mix.outputs[0],pick.inputs[1]); l.new(bad.outputs[0],pick.inputs[2]); l.new(pick.outputs[0],out.inputs['Surface']); mats[s]=m; return m
raw=open(a.bin,'rb').read(); p=0; pool={}
V=np.dtype([('p','<f4',3),('uv','<f4',2),('g','<f4',2),('c','u1',4)])
while p<len(raw):
    s,nv,ni,lod=np.frombuffer(raw,'<i4',4,p); p+=16; v=np.frombuffer(raw,V,nv,p); p+=nv*V.itemsize; i=np.frombuffer(raw,'<i4',ni,p); p+=ni*4
    pool.setdefault(int(s),[]).append((v,i))
for s,parts in pool.items():
    off=np.cumsum([0]+[len(v) for v,_ in parts[:-1]]); v=np.concatenate([x for x,_ in parts]); i=np.concatenate([y+o for (_,y),o in zip(parts,off)])
    q=v['p'].copy(); q[:,1]*=-1; me=bpy.data.meshes.new(f's{s}'); me.vertices.add(len(v)); me.vertices.foreach_set('co',q.ravel()); me.loops.add(len(i)); me.loops.foreach_set('vertex_index',i)
    me.polygons.add(len(i)//3); me.polygons.foreach_set('loop_start',np.arange(0,len(i),3)); me.update()
    w=me.uv_layers.new(name='uv'); w.data.foreach_set('uv',(v['uv'][i]*[1,-1]).astype('f4').ravel())
    c=me.color_attributes.new('c','FLOAT_COLOR','POINT'); c.data.foreach_set('color',(v['c'].astype('f4')/255).ravel()); g=me.attributes.new('glow','FLOAT','POINT')
    glow=v['g'][:,0].copy() if s!=18 else v['g'][:,1].copy(); g.data.foreach_set('value',np.clip(glow,0,4)*.7)
    me.materials.append(mat(s)); sc.collection.objects.link(bpy.data.objects.new(f's{s}',me))
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sc.collection.objects.link(sun); sun.data.energy=5.2; sun.data.color=(1,.743,.496); sun.data.angle=math.radians(1.1)
def look(pitch,yaw): y,q=math.radians(yaw),math.radians(pitch); return Vector((math.cos(q)*math.cos(y),-math.cos(q)*math.sin(y),math.sin(q)))
sun.rotation_euler=look(-32,223).to_track_quat('-Z','Y').to_euler()
# The game hangs an 18 candela lamp at each of these.
for q in Path(a.bin+'.lamps').read_text().split('\n') if Path(a.bin+'.lamps').exists() else []:
    if not q: continue
    x,y,z,dim=(*map(float,q.split()),1.)[:4]; b=bpy.data.lights.new('lamp','POINT'); b.energy=a.lamp*dim; b.color=(1,.56,.225); b.shadow_soft_size=.19; o=bpy.data.objects.new('lamp',b); o.location=(x,-y,z); sc.collection.objects.link(o)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; bg=n['Background']; bg.inputs[1].default_value=1.5
# The game's sky picture is bright on one side only, about yaw -110 (measured on the film). Fronts that face it glow; the others are nearly black.
tc=n.new('ShaderNodeTexCoord'); dot=n.new('ShaderNodeVectorMath'); dot.operation='DOT_PRODUCT'; dot.inputs[1].default_value=(-.342,.940,0); l.new(tc.outputs['Generated'],dot.inputs[0])
ramp=n.new('ShaderNodeValToRGB'); half=n.new('ShaderNodeMapRange'); half.inputs['From Min'].default_value=-1; l.new(dot.outputs['Value'],half.inputs['Value']); l.new(half.outputs['Result'],ramp.inputs[0]); l.new(ramp.outputs[0],bg.inputs[0])
ramp.color_ramp.elements[0].position=.4; ramp.color_ramp.elements[0].color=(.16,.20,.30,1); ramp.color_ramp.elements[1].position=.95; ramp.color_ramp.elements[1].color=(1.7,1.45,.85,1)
sc.render.engine='CYCLES'; sc.render.threads_mode='FIXED' if a.threads else 'AUTO'; sc.render.threads=a.threads or 4; sc.cycles.samples=a.samples; sc.cycles.use_denoising=True; sc.cycles.max_bounces=4; sc.render.use_persistent_data=True
sc.render.resolution_x,sc.render.resolution_y=a.size; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.35
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_end=2000; cam.data.sensor_fit='HORIZONTAL'
def height(x,y): return 6.6*math.sin(x*.0033+y*.002)+3.4*math.cos(y*.0051)+.14*math.sin(x*.018-y*.027)+.042*math.sin(y*.089+x*.052)
for name in a.views or views:
    x,y,pitch,yaw,*rest=views[name]; fov=rest[0] if rest else 84; up=rest[1] if len(rest)>1 else 1.64
    cam.location=(x,-y,(0 if name.startswith('Room') else height(x,y))+up); cam.data.angle=math.radians(fov); cam.rotation_euler=look(pitch,yaw).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(Path(a.out).resolve()/f'{name}.png'); bpy.ops.render.render(write_still=True)
