"""Film a clip on Oakum's real body, walking on the spot over moving paving, so that a sliding boot shows.
    python film_body.py Oakum_current.blend RIG.npz CLIP OUTDIR --view side|three|front|back [--step 1] [--part 0/4]
CLIP is the name of a present clip in RIG.npz, or the file on_body.py wrote. One picture for each frame of one stride.
The coat follows its bones here; the game's cloth is not in this film."""
import argparse,os
import bpy
import numpy as np
from mathutils import Matrix,Vector
a=argparse.ArgumentParser();a.add_argument('blend');a.add_argument('rig');a.add_argument('clip');a.add_argument('out')
for k,v in dict(view='side',step=1,part='0/1',size='420x720',samples=10,only=None,threads=1).items():a.add_argument('--'+k,default=v,type=type(v) if v is not None else str)
a=a.parse_args();rig=np.load(a.rig);new=a.clip.endswith('.npz');z=np.load(a.clip) if new else None
M=z['walk'] if new else rig[a.clip];stride=float(z['stride']) if new else 144.;names=list(rig['names']);K=len(M)-1;way_there=z['travel'] if new and 'travel' in z else None
os.makedirs(a.out,exist_ok=True);bpy.ops.wm.open_mainfile(filepath=a.blend);sc=bpy.context.scene;A=bpy.data.objects['Armature']
for o in list(bpy.data.objects):
    if o.type in('LIGHT','CAMERA'):bpy.data.objects.remove(o)
if A.animation_data:A.animation_data_clear()
loose=[(o,o.matrix_world.copy()) for o in bpy.data.objects if o.type=='MESH' and not o.parent];hd=names.index('head');back=np.linalg.inv(rig['rest'][hd])
order=[b.name for b in A.data.bones];par=[names.index(b.parent.name) if b.parent else -1 for b in A.data.bones];rest=rig['rest'];ri=np.linalg.inv(rest)
def pose(m):
    for n,b in enumerate(order):
        g=m[n];q=par[n];L=ri[n]@g if q<0 else np.linalg.inv(ri[q]@rest[n])@np.linalg.inv(m[q])@g
        A.pose.bones[b].matrix_basis=Matrix(L)
    for o,w in loose:o.matrix_world=Matrix(m[hd]@back)@w
def mat(n,c):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=.9;return m
D=(stride or 144.)/4;v,f,mi=[],[],[]
for i in range(-14,14):
    for k in range(-16,16):
        n=len(v);x,y=i*42+(k%2)*21,k*D;v+=[(x,y,0),(x+41,y,0),(x+41,y+D-1,0),(x,y+D-1,0)];f.append((n,n+1,n+2,n+3));mi.append((i*7+(k%4)*5)%3)
n=len(v);v+=[(-9000,-9000,-.4),(9000,-9000,-.4),(9000,9000,-.4),(-9000,9000,-.4)];f.append((n,n+1,n+2,n+3));mi.append(3)
me=bpy.data.meshes.new('paving');me.from_pydata(v,[],f)
for q in(mat('p1',(.36,.35,.33)),mat('p2',(.31,.30,.29)),mat('p3',(.40,.39,.36)),mat('gap',(.16,.155,.15))):me.materials.append(q)
for p,q in zip(me.polygons,mi):p.material_index=q
G=bpy.data.objects.new('paving',me);sc.collection.objects.link(G)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.68,.75,1);w.node_tree.nodes['Background'].inputs[1].default_value=1.6
su=bpy.data.lights.new('sun','SUN');su.energy=6.;su.angle=.05;so=bpy.data.objects.new('sun',su);so.rotation_euler=(.75,-.45,-.5);sc.collection.objects.link(so)
c=bpy.data.cameras.new('c');c.lens=70;c.clip_end=1e5;cam=bpy.data.objects.new('c',c);sc.collection.objects.link(cam);sc.camera=cam
way={'side':(-1,0),'three':(-.66,-.75),'front':(0,-1),'back':(.35,.94)}[a.view];eye=Vector((way[0]*560,way[1]*560,125));cam.location=eye;cam.rotation_euler=(Vector((0,0,92))-eye).to_track_quat('-Z','Y').to_euler()
W,H=map(int,a.size.split('x'));r=sc.render;r.resolution_x,r.resolution_y,r.resolution_percentage=W,H,100;r.engine='CYCLES';sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
r.threads_mode='FIXED';r.threads=a.threads;r.use_persistent_data=False;r.image_settings.file_format='JPEG';r.image_settings.quality=95;sc.view_settings.view_transform='AgX';sc.view_settings.exposure=.2
i,n=map(int,a.part.split('/'));todo=list(range(0,K,a.step))[i::n] if a.only is None else [int(x) for x in a.only.split(',')]
for t in todo:
    pose(M[t]);G.location.y=t/K*stride if way_there is None else way_there[t]%(4*D);bpy.context.view_layer.update();r.filepath='%s/%04d.jpg'%(os.path.abspath(a.out),t);bpy.ops.render.render(write_still=True)
