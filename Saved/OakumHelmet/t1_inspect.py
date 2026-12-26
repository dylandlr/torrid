import bpy,bmesh,sys,math,json
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=a[0])
ms=[o for o in s.objects if o.type=='MESH'];print('OBJS',[(o.name,len(o.data.polygons),[m.name for m in o.data.materials]) for o in ms])
o=ms[0];mw=o.matrix_world
bm=bmesh.new();bm.from_mesh(o.data);bm.transform(mw)
from mathutils import Matrix
bm.transform(Matrix.Rotation(math.radians(-90),4,'Z'))
bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-4);bm.verts.ensure_lookup_table();bm.edges.ensure_lookup_table()
import collections
lab={};nxt=0
for f in bm.faces:
    pass

vs=[v.co for v in bm.verts];lo=Vector([min(v[i] for v in vs) for i in range(3)]);hi=Vector([max(v[i] for v in vs) for i in range(3)])
print('BBOX',tuple(round(x,4) for x in lo),tuple(round(x,4) for x in hi),'tris',len(bm.faces),'verts',len(bm.verts))
be=[e for e in bm.edges if e.is_boundary];print('BOUNDARY edges',len(be))
seen=set();loops=[]
adj={}
for e in be:
    for v in e.verts:adj.setdefault(v.index,[]).append(e)
for e in be:
    if e.index in seen:continue
    stack=[e];comp=[]
    while stack:
        x=stack.pop()
        if x.index in seen:continue
        seen.add(x.index);comp.append(x)
        for v in x.verts:
            for y in adj[v.index]:
                if y.index not in seen:stack.append(y)
    pts=[v.co for x in comp for v in x.verts];L=sum(x.calc_length() for x in comp)
    c=sum(pts,Vector())/len(pts);l2=Vector([min(p[i] for p in pts) for i in range(3)]);h2=Vector([max(p[i] for p in pts) for i in range(3)])
    loops.append((L,len(comp),tuple(round(x,3) for x in c),tuple(round(x,3) for x in l2),tuple(round(x,3) for x in h2)))
loops.sort(reverse=True)
for L in loops[:16]:print('LOOP len %.3f edges %d centre %s lo %s hi %s'%L)
print('NLOOPS',len(loops))
for im in bpy.data.images:print('IMG',im.name,tuple(im.size))
for m in bpy.data.materials:
    if m.use_nodes:print('MAT',m.name,[n.type for n in m.node_tree.nodes])
