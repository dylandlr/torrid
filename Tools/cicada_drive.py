"""Blender 5.3 background tool. Run after storm_rig.py. All original files stay untouched."""
import bpy, bmesh, math, sys
from pathlib import Path
from math import sin, cos, asin, acos, atan, tan, sqrt, pi, tau
from mathutils import Vector, Matrix
root=Path(__file__).resolve().parents[1]
out=root/'Art/Service'
out.mkdir(exist_ok=True,parents=True)
src=root/'Art/Flight/StormCicada.blend'
assert not bpy.data.filepath
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.frame_start=0
s.frame_end=119
s.render.fps=60
s.unit_settings.system='METRIC'
s.unit_settings.length_unit='MILLIMETERS'
s.unit_settings.scale_length=1
root_obj=bpy.data.objects['Storm cicada']
root_obj.scale=(.02,)*3
root_obj.name='01  |  Cicada   80 mm'
assert sum(len(o.data.polygons) for o in s.objects if o.type=='MESH')==50627
hinges=[bpy.data.objects['Hinge Wing'+side] for side in 'LR']
for h in hinges:
    h.animation_data_clear()
    h.empty_display_size=.023
for action in list(bpy.data.actions):
    if not action.users:bpy.data.actions.remove(action)
parts=bpy.data.collections.new('02  |  Water office    •    escapement')
s.collection.children.link(parts)
def node(name,parent=None,at=(0,0,0),mesh=None):
    o=bpy.data.objects.new(name,mesh)
    parts.objects.link(o)
    if parent:o.parent=parent
    if mesh is None:o.empty_display_size=1.2
    o.location=at
    return o
# Convert centimetres in the large foundry drawing to Blender metres in
# the local frame. Parent scale supplies the 1:50 reduction.
gearbox=node('Train  |  nominal cm',root_obj)
gearbox.scale=(.01,)*3
def metal(name,color,metallicity=.83,rough=.33):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*color,1.)
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*color,1.)
    b.inputs['Metallic'].default_value=metallicity
    b.inputs['Roughness'].default_value=rough
    return m
gold=metal('Straw brass  |  burnished',(.75,.423,.108),.88,.24)
pearl=metal('Blue porcelain  |  fired',(.065,.31,.29),.24,.20)
iron=metal('Baked iron',(.064,.073,.06),.68,.36)
copper=metal('Rose copper',(.56,.202,.071),.85,.26)
steel=metal('Pale nickel silver',(.61,.592,.502),.91,.22)
ruby=metal('Garnet  |  oiler',(.54,.031,.012),.43,.19)
def meshobj(name,parent,at,bm,mat,bevel):
    m=bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(m)
    bm.free()
    m.update()
    m.materials.append(mat)
    o=node(name,parent,at,m)
    if bevel:
        mod=o.modifiers.new('Polished edges','BEVEL')
        mod.width=bevel
        mod.segments=2
        mod.limit_method='ANGLE'
        mod.angle_limit=.68
        mod.harden_normals=True
    return o
def tube(name,parent,at,r,d,m,axis='Y',bevel=.08,n=36):
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=n,radius1=r,radius2=r,depth=d)
    o=meshobj(name,parent,at,bm,m,min(bevel,r*.32,d*.22))
    if axis=='Y':o.rotation_euler.x=pi/2
    if axis=='X':o.rotation_euler.y=pi/2
    return o
def strip(name,parent,at,w,d,h,m,bevel=.095):
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1.)
    bm.transform(Matrix.Diagonal((w,d,h,1.)))
    return meshobj(name,parent,at,bm,m,bevel)
master=node('DRIVE  |  turn Phase to articulate',gearbox)
master['Phase']=0.
master['Reduction']='1:50   •   24 / 16   •   crank 1 mm   •   connecting rod 4 mm'
master.keyframe_insert(data_path='["Phase"]',frame=0)
master['Phase']=tau*6
master.keyframe_insert(data_path='["Phase"]',frame=120)
act=master.animation_data.action
for layer in act.layers:
    for st in layer.strips:
        for bag in st.channelbags:
            for curve in bag.fcurves:
                for point in curve.keyframe_points:point.interpolation='LINEAR'
                curve.modifiers.new('CYCLES')
def drive(obj,key,expr,k=None,target=master,prop='Phase'):
    c=obj.driver_add(key) if k is None else obj.driver_add(key,k)
    d=c.driver
    d.type='SCRIPTED'
    v=d.variables.new()
    v.name='th'
    v.type='SINGLE_PROP'
    v.targets[0].id=target
    v.targets[0].data_path='["'+prop+'"]'
    d.expression=expr
    return c
# All animation uses Blender simple expressions. No Python handlers
# or imported libraries are necessary to scrub the finished file.
cam=node('Crank travel  |  cm',gearbox)
cam['Stroke']=0.
drive(cam,'["Stroke"]','5*sin(th)+sqrt(400-25*cos(th)*cos(th))')
zc=90-93.993
strip('Case back',gearbox,(0,-10.4,zc),40.,2.,13.,iron,.62)
for x in (-8.,12.):
    tube('Axle bearing',gearbox,(x,-10.6,zc),4.21,6.1,pearl)
    tube('Bearing lip',gearbox,(x,-13.1,zc),3.99,.46,gold)
# 20 degree pressure angle, module 1, relieved root fillets and
# involute flanks. Both pitch circles meet exactly at nominal x=4.
def wheel(n,x,mat,arms):
    r=n*.5
    base=r*cos(pi/9)
    add=r+.92
    ded=r-1.19
    def half(q):
        alpha=acos(min(1.,base/q))
        return pi/(2*n)+tan(pi/9)-pi/9-(tan(alpha)-alpha)-.019/r
    shell=[]
    for j in range(n):
        a=tau*j/n
        shell.append((a-pi/n,ded))
        shell.append((a-half(base)-.07/r,ded))
        for k in range(5):
            q=base+(add-base)*k/4
            shell.append((a-half(q),q))
        for k in reversed(range(5)):
            q=base+(add-base)*k/4
            shell.append((a+half(q),q))
        shell.append((a+half(base)+.07/r,ded))
    bm=bmesh.new()
    rings=[]
    for a,q in shell:
        rings.append([bm.verts.new((rad*cos(a),y,rad*sin(a))) for rad,y in ((q,-1.16),(q,1.16),(ded-1.31,1.16),(ded-1.31,-1.16))])
    for j,l in enumerate(rings):
        p=rings[j-1]
        for i in range(4):bm.faces.new((l[i-1],l[i],p[i],p[i-1]))
    o=meshobj('Involute    •    %dT'%n,gearbox,(x,-15.,zc),bm,mat,.055)
    for j in range(arms):
        a=tau*j/arms
        spoke=strip('Rim spoke',o,((r-2.)*.5*cos(a),0,(r-2.)*.5*sin(a)),r-1.9,1.81,1.07,mat)
        spoke.rotation_euler.y=-a
        tube('Spoke rivet',o,((ded-.73)*cos(a),-1.2,(ded-.73)*sin(a)),.25,.27,steel)
    tube('Boss',o,(0,0,0),2.45,2.71,mat)
    tube('Polished shoulder',o,(0,-1.51,0),1.87,.51,steel)
    tube('Split screw',o,(0,-1.91,0),1.09,.5,iron)
    strip('Screw slot',o,(0,-2.177,0),1.62,.095,.22,gold)
    return o
large=wheel(24,-8.,gold,6)
small=wheel(16,12.,copper,4)
drive(large,'rotation_euler','-th',1)
drive(small,'rotation_euler','1.5*th+pi/16',1)
tube('Crank journal',large,(5,-2.5,0),.894,4.92,copper)
tube('Crank bush',large,(5,-5.71,0),1.107,.46,gold)
tube('Crank bearing stone',large,(5,-6.08,0),.674,.277,ruby)
rod=node('Connecting rod  |  4 mm',gearbox,(-8.,-19.,zc))
drive(rod,'location','-8+5*cos(th)',0)
drive(rod,'location',f'{zc}+5*sin(th)',2)
drive(rod,'rotation_euler','-asin(0.25*cos(th))',1)
strip('Rod web',rod,(0,0,10.),1.68,1.42,20.,steel)
strip('Inset',rod,(0,-.71,10.),.682,.092,15.,iron)
for z in (0.,20.):
    tube('Big end',rod,(0,0,z),1.742,1.85,steel)
yoke=node('Crosshead  |  plane Z',gearbox,(-8.,-19.,zc+20.))
drive(yoke,'location',f'{zc}+th',2,cam,'Stroke')
tube('Sliding pin',yoke,(0,.36,0),.85,4.0,copper)
tube('Pin washer',yoke,(0,-1.26,0),1.16,.52,gold)
tube('Pin cap',yoke,(0,-1.62,0),.57,.4,ruby)
strip('Equaliser',yoke,(8.,2.01,0),86.,1.73,1.641,copper)
strip('Equaliser bead',yoke,(8.,1.11,0),83.,.15,.31,gold)
for x in (-24.,24.):
    tube('Slide',gearbox,(x,-16.99,zc+20.),.69,16.5,steel,'Z')
    tube('Slide sleeve',yoke,(x+8.,2.01,0),1.25,3.28,gold,'Z')
    for h in (11.58,28.42):
        tube('Rail cap',gearbox,(x,-16.99,zc+h),1.15,1.09,pearl,'Z')
        tube('Case foot',gearbox,(x,-10.6,zc+h),.67,12.8,copper)
links=[]
for side,h in zip((-1,1),hinges):
    drive(h,'rotation_euler',f'{side}*(.12+.11*(th-20))',2,cam,'Stroke')
    arm=node('Wing crank',h)
    arm.scale=(.01,)*3
    tube('Hinge boss',arm,(0,0,0.),1.87,8.16,gold,'Z')
    strip('Wing heel',arm,(-side*3,0,3.5),6.1,1.86,1.18,copper)
    ends=[node('Clevis',yoke,(side*43+8,2.01,0)),node('Knuckle',arm,(-side*6.,0.,3.5))]
    for i,q in enumerate(ends):
        tube('Bushing',q,(0,0,0),1.21,2.54,pearl)
        tube('Pivot',q,(0,-1.36,0),.71,.52,gold)
        line=node('Travel sleeve' if not i else 'Pushrod',q)
        aim=line.constraints.new('DAMPED_TRACK')
        aim.target=ends[1-i]
        aim.track_axis='TRACK_Z'
        g=12.4 if i else 12.9
        tube('Link',line,(0,0,g*.5),.374 if i else .637,g,steel if i else gold,'Z')
        if not i:
            tube('Gland',line,(0,0,g),.78,1.27,copper,'Z')
    links.append(ends)

# Make animation and physical scale verifiable after reopening without auto-run.
def test():
    o=bpy.data.objects
    lm=[]
    hm=[]
    to_world=.0002
    for f in range(121):
        s.frame_set(f)
        a=o['DRIVE  |  turn Phase to articulate']['Phase']
        l=o['Involute    •    24T']
        p=o['Involute    •    16T']
        rod=o['Connecting rod  |  4 mm']
        head=o['Crosshead  |  plane Z']
        assert abs(l.rotation_euler.y+a)<.00008,(f,a,l.rotation_euler.y)
        assert abs(p.rotation_euler.y-(1.5*a+pi/16))<.00008
        crank=l.matrix_world@Vector((5.,-4.,0.))
        tip=rod.matrix_world@Vector((0.,0.,20.))
        err=max((crank-rod.matrix_world.translation).length,(tip-head.matrix_world.translation).length)
        assert err<.00000005,(f,err)
        h=(head.location.z-zc)
        hm.append(h)
        for sign,wing in ((-1,'L'),(1,'R')):
            assert abs(o['Hinge Wing'+wing].rotation_euler.z-sign*(.12+.11*(h-20)))<.00001
        for pair in links:
            dist=(o[pair[0]].matrix_world.translation-o[pair[1]].matrix_world.translation).length/to_world
            lm.append(dist)
    assert max(lm)<24.7 and min(lm)>14.,(min(lm),max(lm))
    assert abs(max(hm)-min(hm)-10)<.00001
    xs=[v.co.x for name in ('WingL','WingR') for v in o[name].data.vertices]
    assert abs((max(xs)-min(xs))*.02-.08)<.000001
    print('PASS 121 poses. Rest span 80 mm. Slider stroke 2 mm. Link range (mm)',min(lm)*.2,max(lm)*.2,flush=True)
links=[[x.name for x in pair] for pair in links]
test()
s.frame_set(8)
# Macro studio, millimetre-scale illumination.
s.world=bpy.data.worlds.new('Studio')
s.world.use_nodes=True
bg=s.world.node_tree.nodes['Background']
bg.inputs[0].default_value=(.16,.19,.24,1)
bg.inputs[1].default_value=.52
def point(o,at):
    o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,size,power,color):
    d=bpy.data.lights.new(name,'AREA')
    d.shape='DISK'
    d.energy=power
    d.color=color
    d.size=size
    l=bpy.data.objects.new(name,d)
    s.collection.objects.link(l)
    l.location=loc
    point(l,(0.,0.,0.))
light('Softbox   •   linen',(-.044,-.058,.062),.074,.128,(1.,.78,.52))
light('Softbox   •   reflected sky',(.058,-.028,.012),.035,.073,(.48,.78,1.))
light('Edge   •   sun',(.021,.017,.049),.039,.231,(1.,.714,.401))
light('Watch glass',(-.004,-.069,-.019),.029,.031,(1.,.89,.75))
back=metal('Slate',(.008,.017,.021),.09,.78)
strip('Backdrop',gearbox,(0,123,0),1200.,6.,860.,back,0.)
def camera(name,location,aim,width):
    lens=bpy.data.cameras.new(name)
    lens.type='ORTHO'
    lens.ortho_scale=width
    lens.clip_start=.0001
    lens.clip_end=1.
    eye=bpy.data.objects.new(name,lens)
    s.collection.objects.link(eye)
    eye.location=location
    point(eye,aim)
    return eye
wide=camera('Wingspan',(.011,-.15,.014),(0.,0.,0.),.088)
close=camera('Drive',(-.057,-.17,.027),(0.,-.003,.00082),.0172)
s.camera=wide
s.render.engine='CYCLES'
s.cycles.samples=20
s.cycles.use_denoising=True
s.cycles.max_bounces=4
s.render.image_settings.file_format='PNG'
s.render.resolution_x=1600
s.render.resolution_y=900
s.render.resolution_percentage=100
s.render.filepath='//Clockwork.png'
s.view_settings.look='AgX - Medium High Contrast'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active
            v.clip_start=.0001
            v.clip_end=100.
            v.region_3d.view_distance=.085
            v.region_3d.view_location=(0.,0.,0.)
            v.region_3d.view_perspective='CAMERA'
            v.overlay.show_overlays=False
            v.shading.color_type='TEXTURE'
s.view_layers[0].objects.active=master
master.select_set(True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Clockwork.blend'))
bpy.ops.wm.open_mainfile(filepath=str(out/'Clockwork.blend'),load_ui=False,use_scripts=False)
s=bpy.context.scene
test()
smooth='--smooth' in sys.argv
resume='--interleave' in sys.argv
movie='--movie' in sys.argv or smooth or resume
if movie:
    pref=bpy.context.preferences.addons['cycles'].preferences
    for name in ('OPTIX','CUDA'):
        pref.compute_device_type=name
        pref.refresh_devices()
        if any(d.type==name for d in pref.devices):break
    assert any(d.type==name for d in pref.devices)
    for d in pref.devices:d.use=d.type==name
    s.cycles.device='GPU'
    s.cycles.denoiser='OPTIX' if name=='OPTIX' else 'OPENIMAGEDENOISE'
    s.cycles.samples=32
    s.render.use_persistent_data=True
    print('DEVICE',name,flush=True)
if '--check-only' not in sys.argv:
    for name,frame,filename in [('Wingspan',8,'Clockwork'),('Drive',3,'ClockworkDrive')]:
        s.frame_set(frame)
        s.camera=bpy.data.objects[name]
        s.render.filepath=str(out/(filename+'.png'))
        bpy.ops.render.render(write_still=True)
if movie:
    images=root/'Saved/CicadaDrive'
    images.mkdir(exist_ok=True)
    ticks=2 if smooth or resume else 1
    for k in range(80*ticks):
        if resume and k%2==0:
            assert (images/('Stroke%03d.png'%(k//2))).is_file()
            continue
        i=k/ticks
        eye=bpy.data.objects['Wingspan' if i<40 else 'Drive']
        u=(i%40)/39.
        t=u*u*(3-2*u)
        if i<40:
            eye.location=(.049-.084*t,-.15,.021-.009*t)
            point(eye,(0,0,0))
        else:
            eye.location=(-.059+.115*t,-.17,.029-.019*t)
            point(eye,(0.,-.003,.00082))
        s.camera=eye
        s.frame_set(int(i),subframe=i%1.)
        s.render.filepath=str(images/(('Stroke%03d.png' if i%1.==0. else 'Sub%03d.png')%int(i)))
        bpy.ops.render.render(write_still=True)
    import subprocess
    sys.path.insert(0,str(root/'Tools'))
    from movies import executable
    dst=root/'Previews/City/Clockwork.mp4'
    proc=subprocess.Popen([str(executable()),'-v','error','-y','-f','image2pipe','-framerate',str(15*ticks),'-vcodec','png','-i','-',
                          '-frames:v',str(80*ticks),'-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(dst.with_suffix('.tmp.mp4'))],
                          stdin=subprocess.PIPE)
    for i in range(80):
        proc.stdin.write((images/('Stroke%03d.png'%i)).read_bytes())
        if ticks>1:proc.stdin.write((images/('Sub%03d.png'%i)).read_bytes())
    proc.stdin.close()
    assert proc.wait()==0
    dst.with_suffix('.tmp.mp4').replace(dst)
    print(dst,dst.stat().st_size,flush=True)
print('CLOCKWORK PASS',flush=True)

