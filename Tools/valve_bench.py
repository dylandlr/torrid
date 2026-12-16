"""Key the nine-lease collector at 24 Hz using the same pressure curve as the live valve."""
import bpy,math,json
from pathlib import Path
from math import pi,sin,cos,sqrt,atan2,acos,tan,exp
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
folder=root/'Art/Lathe'
sc=bpy.context.scene
for name in [f'Cube.{n:03}' for n in range(98,122)]+['Cylinder.050','Cylinder.051','Cylinder.052']:
    bpy.data.objects[name].hide_render=True
    bpy.data.objects[name].hide_set(True)
def empty(name,at):
    obj=bpy.data.objects.new(name,None);sc.collection.objects.link(obj);obj.location=at;obj.empty_display_size=.04
    return obj
hand=empty('Spindle | 26 teeth',(0,0,0))
idler=empty('Pinion | 13 teeth',(-.234,0,0))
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
def profile(n):
    pitch=.006*n;base=pitch*cos(pi*25/180)
    inner=pitch-.015;outer=pitch+.011
    def flank(r):
        a=acos(min(1,base/r));p=pi*25/180
        return pi/(2*n)+tan(p)-p-tan(a)+a-.00065/pitch
    radii=[inner]+[max(inner,base)+(outer-max(inner,base))*j/5 for j in range(6)]
    for k in range(n):
        for side,rs in ((-1,radii),(1,radii[::-1])):
            for r in rs:
                t=k*2*pi/n+side*flank(r)
                yield (-cos(t),sin(t),r)
def wheel(n,owner):
    big=n==26; bore=.109 if big else .047
    v=[];f=[]
    for x,z,r in profile(n):
        for radius,y in [(bore,-.363),(r,-.363),(r,-.383),(bore,-.383)]:
            v.append((radius*x,y,radius*z))
    for j in range(0,len(v),4):
        for i in range(4):
            q=(i+1)%4
            f.append((j+i,j+q,(j+4+q)%len(v),(j+4+i)%len(v)))
    mesh=bpy.data.meshes.new('Involute');mesh.from_pydata(v,[],f);mesh.update()
    w=bpy.data.objects.new('Well gear '+str(n),mesh);sc.collection.objects.link(w);skin(w,gold if big else pat,.001,owner)
    for i in range(6 if big else 4):
        a=i*2*pi/(6 if big else 4)
        length=bore+.012
        bar('Web',(-.5*length*cos(a),-.373,.5*length*sin(a)),(length,.017,.017 if big else .01),pat if big else gold,owner,pi-a)
    disc((0,-.375,0),.064 if big else .024,.036,pat,owner)
    disc((0,-.399,0),.047 if big else .014,.018,gold,owner)
wheel(26,hand);wheel(13,idler)
for name in ['Cube.158','Cube.159','Cylinder.053','Cylinder.054','Cylinder.055']:
    obj=bpy.data.objects[name];obj.parent=hand;obj.location.y-=.023
disc((-.032,-.391,0),.009,.036,gold,idler)
link=empty('Connecting rod',(0,0,0))
bar('Clevis',(0,0,-.085),(.014,.012,.17),gold,link)
for z in [0,-.17]:
    disc((0,0,z),.015,.014,pat,link)
    disc((0,-.01,z),.007,.009,gold,link)
bar('Guide seat',(-.234,-.384,-.19),(.053,.035,.14),black)
for x in (-.264,-.204):bar('Piston guide',(x,-.403,-.19),(.008,.014,.155),gold)
shoe=bar('Slide',(-.234,-.395,0),(.046,.015,.036),pat)
for o in list(sc.objects):
    if o.name.startswith('Cylinder') and o.active_material and o.active_material.name=='Milkglass' and abs(o.location.y+.354)<.001:
        dim=o.copy();dim.data=o.data.copy();sc.collection.objects.link(dim);dim.data.materials[0]=bpy.data.materials[pat]
        o['lease']=round(atan2(o.location.z,-o.location.x)*9/(2*pi))%9
        dim['lease']=o['lease'];dim['dim']=True
def step(t):
    return 0. if t<0 else 1-exp(-5*t)*(cos(7.5*t)+2*sin(7.5*t)/3)
samples=[]
for i in range(72):
    t=i/24;age=t-.375
    level=.65625+.013*sin(1.8*t)+.005*sin(3.6*t)-.255*(step(age)-step(age-.9))
    angle=2*pi*level
    hand.rotation_euler.y=angle
    # Existing pointer artwork was already authored at its rest angle.
    if i==0:
        offset=empty('Rest offset',(0,0,0));offset.parent=hand;offset.rotation_euler.y=-2*pi*.65625
        for name in ['Cube.158','Cube.159','Cylinder.053','Cylinder.054','Cylinder.055']:bpy.data.objects[name].parent=offset
    idler.rotation_euler.y=-2*angle
    u=.032*cos(-2*angle);v=.032*sin(-2*angle);l=sqrt(.17**2-u**2)
    link.location=(-.234-u,-.407,v)
    link.rotation_euler.y=-atan2(u,l);shoe.location.z=v-l
    for o in [hand,idler,link]:o.keyframe_insert('rotation_euler',frame=i+1)
    for o in [link,shoe]:o.keyframe_insert('location',frame=i+1)
    for o in sc.objects:
        if 'lease' in o:
            o.hide_render=(o['lease']>=round(level*9))!=bool(o.get('dim',False))
            o.keyframe_insert('hide_render',frame=i+1)
    samples.append([i,level,angle,-2*angle,v-l])
sc.frame_start=1;sc.frame_end=72;sc.render.fps=24
sc.render.threads_mode='FIXED';sc.render.threads=4;sc.cycles.samples=9
for frame in (0,24,40,71):
    sc.frame_set(frame+1)
    sc.render.filepath=str(root/f'Saved/Studio/frames/Blender/Valve_{frame:02d}.png')
    bpy.ops.render.render(write_still=True)
sc.frame_set(41)
(folder/'ValveMotion.json').write_text(json.dumps(samples))
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Valve.blend'),compress=True)
