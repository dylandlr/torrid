"""Grey massing of one Kettle Mile street, for Docs/Streets/Massing.webp.

Usage: python mass.py FOLDER now|all SHOT   (needs Blender's bpy module)
FOLDER holds now.jsonl and all.jsonl, made with measure_streets.py --dump 0 0, the second
with --trial all. SHOT counts the long block edges, longest first. Writes FOLDER/mass_*.png.
"""
import bpy,json,sys,math
from mathutils import Vector
S,which,shot=sys.argv[1:4]
C=[json.loads(l) for l in open(f'{S}/{which}.jsonl')]
edges=[]
for c in C:
  if abs(c['i'])<=2 and abs(c['j'])<=2:
    e=c['edge']
    for k in range(len(e)):
      a,b=e[k],e[(k+1)%len(e)];L=math.dist(a,b)
      if 80<L<140:edges.append((round(L,1),c['i'],c['j'],a,b))
edges.sort(key=lambda e:-e[0]);edges=edges[::2]
L,i,j,a,b=edges[int(shot)];print('EDGE',L,i,j)
sw=lambda p:(p[1],p[0])
a,b=sw(a),sw(b);o=a
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def mat(n,v):
  m=bpy.data.materials.new(n);m.use_nodes=True;s=m.node_tree.nodes.get('Principled BSDF');s.inputs['Base Color'].default_value=(*v,1);s.inputs['Roughness'].default_value=.9;return m
wall,walk,road=mat('w',(.55,.5,.44)),mat('k',(.42,.4,.36)),mat('r',(.2,.19,.18))
def mesh(v,f,m):
  me=bpy.data.meshes.new('m');me.from_pydata(v,[],f);ob=bpy.data.objects.new('m',me);me.materials.append(m);sc.collection.objects.link(ob)
mesh([(-500,-500,0),(500,-500,0),(500,500,0),(-500,500,0)],[(0,1,2,3)],road)
V=[];F=[]
for c in C:
  k=[sw(p) for p in c['kerb']];n=len(k)
  mesh([(x-o[0],y-o[1],h) for h in(0,.15) for x,y in k],[tuple(range(n,2*n))]+[(q,(q+1)%n,(q+1)%n+n,q+n) for q in range(n)],walk)
  for x,y,ax,ay,w,D,fl,_ in c['lots']:
    z=len(V)
    for h in(0,fl*3.6):
      for u,v in((-w/2,0),(w/2,0),(w/2,D),(-w/2,D)):V.append((y+ay*u+ax*v-o[0],x+ax*u-ay*v-o[1],h))
    F+=[(z+4,z+5,z+6,z+7)]+[(z+q,z+(q+1)%4,z+(q+1)%4+4,z+q+4) for q in range(4)]
mesh(V,F,wall)
d=Vector((b[0]-a[0],b[1]-a[1],0)).normalized()
cam=bpy.data.cameras.new('c');cam.angle=math.radians(75);co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co
co.location=d*6+Vector((0,0,1.7));co.rotation_euler=(d+Vector((0,0,.12))).to_track_quat('-Z','Y').to_euler()
su=bpy.data.lights.new('s','SUN');su.energy=3.2;su.angle=.02;so=bpy.data.objects.new('s',su);sc.collection.objects.link(so)
side=Vector((-d.y,d.x,0));so.rotation_euler=(-(side*.75-d*.35+Vector((0,0,.75)))).to_track_quat('-Z','Y').to_euler()
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.82,.9,1);w.node_tree.nodes['Background'].inputs[1].default_value=.7
sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=True;sc.render.resolution_x=960;sc.render.resolution_y=540
sc.view_settings.view_transform='AgX';sc.render.filepath=f'{S}/mass_{which}_{shot}.png';bpy.ops.render.render(write_still=True)
