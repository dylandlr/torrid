"""Film a story person's clip in plain colours, with what they hold, over ground that moves at the speed the game moves them.
    python story_film.py BODY.fbx RIG.npz CLIP OUTDIR [--with cart|ice] [--speed M/S] [--clothes A.fbx,B.fbx] [--view three] [--seconds 6] [--fps 30] [--part 0/4]
--cycle 1 films one turn of the clip that joins up with itself.
CLIP is a present clip's name in RIG.npz, or a file from story_walk.py or story_stand.py."""
import argparse,os
import bpy
import numpy as np
from mathutils import Matrix,Vector
from story_rig import cm,free_hands
a=argparse.ArgumentParser();[a.add_argument(x) for x in('body','rig','clip','out')]
for k,v in {'with':'','speed':0.,'clothes':'','view':'three','seconds':6.,'fps':30,'part':'0/1','size':'540x760','samples':12,'threads':1,'only':'','rate':1.,'loose':0,'hands':1,'bounces':3,'cycle':0,'keep':1.,'start':0.,'zoom':1.,'height':.86}.items():a.add_argument('--'+k,default=v,type=type(v))
a=a.parse_args();rig=np.load(a.rig);z=np.load(a.clip) if a.clip.endswith('.npz') else None
names=[str(n) for n in(z['names'] if z else rig['names'])];M=(z['walk'] if z else rig[a.clip])[:-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in[a.body]+[c for c in a.clothes.split(',') if c]:bpy.ops.import_scene.fbx(filepath=f)
sc=bpy.context.scene;arms=[o for o in bpy.data.objects if o.type=='ARMATURE']
def mat(n,c,rough=.8,metal=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;return m
LOOK=dict(Coat=(.16,.075,.05),Skin=(.42,.24,.17),Wire=(.30,.20,.09),Twill=(.10,.09,.085));cloth=dict(Boots=(.05,.03,.02),Breeches=(.09,.085,.08),Jacket=(.07,.10,.12),Belt=(.12,.05,.02),Silk=(.25,.04,.04))
for o in bpy.data.objects:
    if o.type=='MESH':
        if a.hands:print(o.name,'points freed from the legs',free_hands(o))
        for s in o.material_slots:
            n=s.material.name.split('.')[0] if s.material else '';c=next((v for k,v in cloth.items() if k in o.name),None) or next((v for k,v in LOOK.items() if k in n),(.2,.15,.12));s.material=mat('look '+n,c)
if a.keep<1:                                                 # fewer faces, for speed
    for o in[o for o in bpy.data.objects if o.type=='MESH' and len(o.data.polygons)>4000]:
        d=o.modifiers.new('fewer','DECIMATE');d.ratio=a.keep;bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_move_to_index(modifier=d.name,index=0);bpy.ops.object.modifier_apply(modifier=d.name)
rigs=[]
for A in arms:
    if A.animation_data:A.animation_data_clear()
    bpy.context.view_layer.objects.active=A;bpy.ops.object.mode_set(mode='EDIT')
    for b in A.data.edit_bones:b.use_connect=False               # a connected bone would ignore where the hips are
    bpy.ops.object.mode_set(mode='OBJECT')
    order=[b.name for b in A.data.bones];par=[order.index(b.parent.name) if b.parent else -1 for b in A.data.bones];rest=np.array([b.matrix_local for b in A.data.bones]);rigs.append((A,order,par,rest,np.linalg.inv(np.array(A.matrix_world))))
def pose(m):
    for A,order,par,rest,wi in rigs:
        W={b:np.array(m[names.index(b)]) for b in order};G=[]
        for b in order:g=W[b].copy();g[:3]/=100;g=wi@g;g[:3,:3]/=np.linalg.norm(g[:3,:3],axis=0);G.append(g)
        for n,b in enumerate(order):
            q=par[n];A.pose.bones[b].matrix_basis=Matrix(np.linalg.inv(rest[n])@G[n] if q<0 else np.linalg.inv(np.linalg.inv(rest[q])@rest[n])@np.linalg.inv(G[q])@G[n])
def box(x,y,zc,w,d,h,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,zc));o=bpy.context.object;o.scale=(w,d,h);o.data.materials.append(m);return o
def beam(p,q,r,m):
    p,q=Vector(p),Vector(q);bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=(q-p).length,location=(p+q)/2,vertices=20);o=bpy.context.object;o.rotation_euler=(q-p).to_track_quat('Z','Y').to_euler();o.data.materials.append(m);return o
wheels=[];ice=[]
if a.__dict__['with']=='cart':                                   # DrawCart in Porter.inl. Its y points backwards from her, 1.25 m behind
    oak,coal,brass,sack,wh=mat('oak',(.13,.04,.015)),mat('coal',(.03,.035,.05)),mat('brass',(.5,.23,.05),.35,1),mat('sack',(.35,.26,.13)),mat('ice',(.65,.8,.83),.15)
    Y=1.25;box(0,Y,.62,.72,1.5,.08,oak);box(0,Y+.75,.78,.72,.05,.24,oak);box(-.1,Y+.25,.74,.3,.42,.16,sack);box(.16,Y-.1,.69,.22,.2,.06,wh);beam((-.43,Y-.35,.36),(.43,Y-.35,.36),.03,coal);beam((-.41,Y-1.5,.98),(.41,Y-1.5,.98),.03,oak)
    for s in(-1,1):
        box(s*.34,Y,.78,.05,1.5,.24,oak);beam((s*.3,Y-.75,.74),(s*.41,Y-1.5,.98),.03,oak);beam((s*.3,Y+.7,.17),(s*.3,Y+.7,.6),.04,coal)
        bpy.ops.mesh.primitive_torus_add(major_radius=.335,minor_radius=.025,location=(s*.405,Y-.35,.36),rotation=(0,np.pi/2,0));w=bpy.context.object;w.data.materials.append(coal);wheels.append(w)
        for k in range(4):e=beam((s*.405,Y-.35-.33*np.cos(k*np.pi/4),.36-.33*np.sin(k*np.pi/4)),(s*.405,Y-.35+.33*np.cos(k*np.pi/4),.36+.33*np.sin(k*np.pi/4)),.012,oak);e.parent=w;e.matrix_parent_inverse=w.matrix_world.inverted() if False else Matrix.LocRotScale(w.location,w.rotation_euler,None).inverted()
if a.__dict__['with']=='ice':
    ice=[box(0,-.34,.96+.13,.338,.26,.26,mat('ice',(.65,.8,.83),.12)),box(0,-.34,.96+.13,.3484,.052,.2704,mat('strap',(.25,.14,.05)))]
    bpy.context.view_layer.update();home=[np.array(o.matrix_world) for o in ice]
c=M[:,names.index('chest')].copy();c[:,:3,3]/=100;c0=np.linalg.inv(c[0])
far_=a.speed*len(M)/60/a.rate;D=far_/4 if a.cycle else .42;v,f,mi=[],[],[]
for i in range(-13,14):
    for k in range(-14,14):
        n=len(v);x,y=i*.42+(k%2)*.21,k*D;v+=[(x,y,0),(x+.41,y,0),(x+.41,y+D-.01,0),(x,y+D-.01,0)];f.append((n,n+1,n+2,n+3));mi.append((i*7+(k%4)*5)%3)
n=len(v);v+=[(-90,-90,-.004),(90,-90,-.004),(90,90,-.004),(-90,90,-.004)];f.append((n,n+1,n+2,n+3));mi.append(3)
me=bpy.data.meshes.new('paving');me.from_pydata(v,[],f)
for q in(mat('p1',(.36,.35,.33)),mat('p2',(.31,.30,.29)),mat('p3',(.40,.39,.36)),mat('gap',(.16,.155,.15))):me.materials.append(q)
for p,q in zip(me.polygons,mi):p.material_index=q
ground=bpy.data.objects.new('paving',me);sc.collection.objects.link(ground)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.68,.75,1);w.node_tree.nodes['Background'].inputs[1].default_value=1.3
su=bpy.data.lights.new('sun','SUN');su.energy=5.;su.angle=.05;so=bpy.data.objects.new('sun',su);so.rotation_euler=(.75,-.45,-.5);sc.collection.objects.link(so)
way={'side':(-1,0),'three':(-.66,-.75),'front':(0,-1),'back':(.35,.94)}[a.view];cd=bpy.data.cameras.new('c');cd.lens=70*a.zoom;cam=bpy.data.objects.new('c',cd);sc.collection.objects.link(cam);sc.camera=cam
far=6.6 if a.__dict__['with']=='cart' else 5.4;mid=Vector((0,(.45 if a.zoom==1 else -.15) if a.__dict__['with']=='cart' else 0,a.height));eye=mid+Vector((way[0]*far,way[1]*far,.45));cam.location=eye;cam.rotation_euler=(mid-eye).to_track_quat('-Z','Y').to_euler()
W,H=map(int,a.size.split('x'));r=sc.render;r.resolution_x,r.resolution_y=W,H;r.engine='CYCLES';sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=a.bounces;r.threads_mode='FIXED';r.threads=a.threads;r.image_settings.file_format='JPEG';r.image_settings.quality=95;sc.view_settings.view_transform='AgX';sc.view_settings.exposure=.3
i,n=map(int,a.part.split('/'));N=int(round(len(M)*a.fps/60/a.rate));todo=list(range(N if a.cycle else int(a.seconds*a.fps)))[i::n] if not a.only else [int(x) for x in a.only.split(',')];os.makedirs(a.out,exist_ok=True)
for t in todo:
    s=a.start+t/a.fps;k=int(round(s*60*a.rate))%len(M);roll=s*a.speed/.36
    if a.cycle:s=t/N;k=int(round(s*len(M)))%len(M);roll=s*np.pi*max(1,round(far_/.36/np.pi*4)/4);s*=far_/max(a.speed,1e-9)   # one turn of the clip, ground and wheels, that can be shown again and again
    pose(M[k]);ground.location.y=(s*a.speed)%(4*D)
    for q in wheels:q.rotation_mode='XYZ';q.rotation_euler=Matrix(Matrix.Rotation(roll,3,'X')@Matrix.Rotation(np.pi/2,3,'Y')).to_euler()
    for o,h in zip(ice,home if ice else []):o.matrix_world=Matrix((c[k]@c0@h) if not a.loose else h)
    bpy.context.view_layer.update()
    if t==todo[0]:
        A=rigs[0][0];off=max(np.abs(np.array(A.matrix_world@A.pose.bones[b].matrix)[:3,3]*100-M[k,names.index(b),:3,3]).max() for b in rigs[0][1]);assert off<.1,'the body does not take the clip: %.1f cm off'%off
    r.filepath='%s/%04d.jpg'%(os.path.abspath(a.out),t);bpy.ops.render.render(write_still=True)
