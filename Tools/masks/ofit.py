"""Fit Blacktide to a face: hill climb over size, place and depth so every point clears the skin (or helmet) by a set gap. python ofit.py bare|helm|nerys"""
import sys,json,math,random; sys.path.insert(0,'/root/w')
from lib import *; import lib, numpy as np
from mathutils.bvhtree import BVHTree
K=sys.argv[1]; GO='go' in sys.argv
if K=='nerys':
    s=load('/root/w/Mara-Rigged.glb'); s.unit_settings.scale_length=.01
    for o in list(bpy.data.objects):
        if o.parent is None: o.matrix_world=SQUARE@M.Matrix.Scale(100,4)@o.matrix_world
    bpy.context.view_layer.update(); tgt=[bpy.data.objects['Mesh_0']]
else:
    bpy.ops.wm.open_mainfile(filepath='/root/w/'+('Oakum_head_fit' if K=='bare' else 'Oakum_folding_mask_open')+'.blend'); s=bpy.context.scene
    H=[o for o in bpy.data.objects if 'elmet' in o.name and o.type=='MESH'][0]; F=[o for o in bpy.data.objects if 'Seed3D' in o.name or o.name=='Oakum_head'][0]
    print('F objs',[o.name for o in bpy.data.objects if o.type=='MESH'][:12])
    keep=('OC   /','Leather','Split','Baldric','Belt','Chain •','Collar, cuffs')
    for o in list(bpy.data.objects):
        if o.type in('LIGHT','CAMERA'): bpy.data.objects.remove(o); continue
        if K!='bare' and o.type=='MESH' and not o.name.startswith(keep): o.hide_render=True
    H.hide_render=K=='bare'; tgt=[F] if K=='bare' else [F,H]
d=bpy.context.evaluated_depsgraph_get(); Vs=[];Ps=[]
for o in tgt:
    e=o.evaluated_get(d); m=e.matrix_world; b=len(Vs); Vs+=[m@v.co for v in e.data.vertices]; Ps+=[[i+b for i in p.vertices] for p in e.data.polygons]
z0=145; T=BVHTree.FromPolygons(Vs,Ps); 
A=M.Vector((0,-1.5,0)); CL_,CL2_=(146.5,160) if K=='nerys' else (153,168)
def clear(p):
    "distance outside the surface, measured along the line from the middle of the head"
    c=M.Vector((0,-1.5,min(max(p.z,CL_),CL2_))); r=p-c; L=r.length; r/=L; best=0
    o=c+r*30; h=T.ray_cast(o,-r,30)
    return L-(30-h[3]) if h[0] is not None else L
# Blacktide in cm about its own centre, z up, facing -Y
s.unit_settings.scale_length=1; s0=set(bpy.data.objects); fps=s.render.fps=60; bpy.ops.import_scene.gltf(filepath='/root/w/Blacktide-v2.glb'); N=[o for o in bpy.data.objects if o not in s0]
play=lib.play
for o in N:
    if o.animation_data:
        o.animation_data.action=None
        for t in o.animation_data.nla_tracks: t.mute=t.name!='Blacktide_Cycle'
s.frame_set(0); bpy.context.view_layer.update()
meshes=[o for o in N if o.type=='MESH']; W0={o.name:o.matrix_world.copy() for o in meshes}
plates=[o for o in meshes if 'Faceplate' in o.name]
P=np.array([tuple((W0[o.name]@v.co)*100) for o in plates for v in list(o.data.vertices)[::97]]); hinge=np.array([6.8337,2.6424,6.0683])
print('F pts',len(P))
RIM=P[abs(P[:,0])<.7][:,2].max(); LOW=P[:,2].min(); print('F local rim %.2f low %.2f'%(RIM,LOW))
W={'bare':dict(hy=-4.2,rim=162.9,bot=151.2,gap=.22),'nerys':dict(hy=-5.4,rim=152.3,bot=142.9,gap=.2)}.get(K)
def cost(q,full=False):
    sx,sy,sz,y,z=q; p=P*[sx,sy,sz]+[0,y,z]; g=np.array([clear(M.Vector(a)) for a in p]); h=hinge*[sx,sy,sz]+[0,y,z]
    bad=np.clip(W['gap']-g,0,None); mean=np.log([sx,sy,sz]).mean()
    c=60*bad.mean()+14*bad.max()+.25*np.clip(g,0,4).mean()+2*np.abs(np.log([sx,sy,sz])-mean).sum()+.25*abs(h[1]-W['hy'])+.6*abs(RIM*sz+z-W['rim'])+.4*abs(LOW*sz+z-W['bot'])
    if K=='nerys': c+=.9*abs(clear(M.Vector(h))-.75)
    return (c,g,h) if full else c
if K!='helm':
    random.seed(4); best=None
    for start in range(3):
        q=[1.1,1.1,.8,W['hy']-3.2,W['rim']-RIM*.8]; c=cost(q); st=.08
        for i in range(420):
            n=[a+random.gauss(0,st*(1 if j<3 else 9)) for j,a in enumerate(q)]; cn=cost(n)
            if cn<c: q,c=n,cn; st=min(st*1.25,.12)
            else: st=max(st*.96,.002)
        if best is None or c<best[0]: best=(c,q)
    c,g,h=cost(best[1],True); sx,sy,sz,y,z=best[1]
    print('F',K,'cost %.2f scale %.3f %.3f %.3f place y %.2f z %.2f'%(c,sx,sy,sz,y,z),'hinge',h.round(2),'clear min %.2f mean %.2f inside%% %.1f'%(g.min(),g.mean(),100*(g<0).mean()),'bottom',round(P[:,2].min()*sz+z,2))
    json.dump(best[1],open(f'/root/w/fit_{K}.json','w'))
else: sx,sy,sz,y,z=json.load(open('/root/w/fit_bare.json')); y-=1.0
root=[o for o in N if o.parent is None][0]; root.matrix_world=M.Matrix.Translation((0,y,z))@M.Matrix.Diagonal((sx*100,sy*100,sz*100,1))@root.matrix_world
s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.look='None'; s.view_settings.exposure=0; s.unit_settings.scale_length=1; s.render.engine='CYCLES'; s.cycles.samples=20; s.cycles.use_denoising=True; s.render.threads_mode='FIXED'; s.render.threads=2; s.render.image_settings.file_format='PNG'
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.56,.58,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
hc=M.Vector((0,-2,160 if K!='nerys' else 155)); light(M.Vector((0,0,90)),100)
for i,(a,f) in enumerate(((0,0),(40,0),(90,0))): s.frame_set(f); shot(hc,a,3,36,f'/root/w/o/fit_{K}{i}.png',(520,520))
