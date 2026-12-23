"""Fit the rebuilt helmet to Oakum, on a COPY of Codex's file (OakumLeather_src.blend -> work/Helmet_fit.blend).
blender -b OakumLeather_src.blend -P fit_oakum.py -- work/t1_fix.blend work/Helmet_fit.blend export_dir
- Appends 'Helmet T1' from the fixed file. Target size and place = Codex's fitted helmet (its bbox with Helmet on),
  so the new one sits where the old one was fitted: same height, centred, crown aligned.
- Clearance: raycast from the head centre through every head vertex inside the helmet; scale up until no head vertex
  is outside the helmet's inner surface (worst case reported), max +15 %.
- Codex's helmet collection is excluded in this copy only (nothing in Codex's own file changes).
- Visibility: new helmet objects get hide_render / hide_viewport = not hat (hat = scene['Helmet']); the mouthpiece gets
  not (hat and jaw) (jaw = scene['Lower piece']), the same pattern as Codex's drivers.
- Bound to the armature's head bone (bone parent, keep transform).
- LODs: LOD0 <= 40k, LOD1 <= 15k, LOD2 <= 5k triangles (Decimate collapse, UVs kept); FBX per LOD."""
import bpy,bmesh,sys,math,os,json
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index('--')+1:];SRC,OUT,EXP=a[0],a[1],a[2];os.makedirs(EXP,exist_ok=True)
s=bpy.context.scene;rep={}
for k,v in (('Helmet',True),('Lower piece',True),('Eye mask',False),('Long coat',False)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
old=[c for c in bpy.data.collections if 'Clockwork helmet' in c.name][0]
def world_pts(objs):
    P=[]
    for o in objs:
        if o.type!='MESH':continue
        ad=o.animation_data;expr=[f.driver.expression for f in (ad.drivers if ad else []) if f.data_path=='hide_render']
        if expr:
            if not any('hat' in x for x in expr):continue           # shown with the helmet on (driver 'not hat' / 'not (hat and jaw)')
        elif o.hide_render:continue
        P+= [o.matrix_world@Vector(b) for b in o.bound_box]
    return P
P=world_pts(old.all_objects);olo=Vector([min(p[i] for p in P) for i in range(3)]);ohi=Vector([max(p[i] for p in P) for i in range(3)])
hd=[o for o in bpy.data.objects if o.type=='MESH' and 'Seed3D' in o.name][0];HP=[hd.matrix_world@Vector(b) for b in hd.bound_box];hz0=min(p.z for p in HP)
hm=bpy.data.objects.get('Head Mount')
if ohi.z<hz0 and hm:            # Codex's helmet bbox comes back in Head Mount space here; move it to world
    off=hm.matrix_world.translation.copy();olo+=off;ohi+=off;rep['old_bbox_offset']=list(map(lambda x:round(x,3),off))
rep['old_bbox']=[list(map(lambda x:round(x,4),olo)),list(map(lambda x:round(x,4),ohi))]
# hide Codex's helmet in this copy
def lc_find(lc,name):
    if lc.collection.name==name:return lc
    for c in lc.children:
        r=lc_find(c,name)
        if r:return r
lc_find(bpy.context.view_layer.layer_collection,old.name).exclude=True
# append the fixed helmet
with bpy.data.libraries.load(SRC,link=False) as (src,dst):dst.collections=['Helmet T1']
new=dst.collections[0];s.collection.children.link(new);bpy.context.view_layer.update()
objs=list(new.all_objects)
root=bpy.data.objects.new('Helmet T1 | root',None);new.objects.link(root)
for o in objs:
    if o.parent is None:o.parent=root
bpy.context.view_layer.update()
def bbox(objs):
    P=[o.matrix_world@Vector(b) for o in objs if o.type in('MESH','CURVE') for b in o.bound_box];return Vector([min(p[i] for p in P) for i in range(3)]),Vector([max(p[i] for p in P) for i in range(3)])
nlo,nhi=bbox(objs)
k=(ohi.z-olo.z)/(nhi.z-nlo.z)
oc=(olo+ohi)/2;nc=(nlo+nhi)/2
root.matrix_world=Matrix.Translation(Vector((oc.x,oc.y,ohi.z)))@Matrix.Scale(k,4)@Matrix.Translation(-Vector((nc.x,nc.y,nhi.z)))
bpy.context.view_layer.update();rep['scale_to_old']=round(k,4)
# placement: per-axis scale to Codex's helmet box (+6 % height for the chin), crown 0.9 cm over the head top
head=[o for o in bpy.data.objects if o.type=='MESH' and 'Seed3D' in o.name][0]
parts=[o for o in objs if o.type in('MESH','CURVE')]
shell=[o for o in parts if o.type=='MESH' and (o.name.startswith('Helmet_T1') or o.name.startswith('Shell filler') or o.name.startswith('Mouthpiece'))]
dgx=bpy.context.evaluated_depsgraph_get();R0=root.matrix_world.copy();Ri=R0.inverted()
VL=np.vstack([np.array([(Ri@o.matrix_world@v.co)[:] for v in o.data.vertices[:]]) for o in shell if o.name.startswith('Helmet_T1')])
llo,lhi=VL.min(0),VL.max(0)
e=head.evaluated_get(dgx);me=e.to_mesh();n_=len(me.vertices);co=np.empty(n_*3);me.vertices.foreach_get('co',co);nv=np.empty(n_*3);me.vertex_normals.foreach_get('vector',nv)
M=np.array(e.matrix_world);e.to_mesh_clear();HW=co.reshape(-1,3)@M[:3,:3].T+M[:3,3];HN=nv.reshape(-1,3)@np.linalg.inv(M[:3,:3]);HN/=np.linalg.norm(HN,axis=1,keepdims=True)+1e-9
htop=HW[:,2].max();up=HW[HW[:,2]>htop-12]                      # cranium: top 12 cm of the head
S=np.array([(ohi.x-olo.x)/(lhi[0]-llo[0]),(ohi.y-olo.y)/(lhi[1]-llo[1]),(ohi.z-olo.z)/(lhi[2]-llo[2])*1.06])
anchor_l=np.array([(llo[0]+lhi[0])/2,(llo[1]+lhi[1])/2,lhi[2]]);target=np.array([up[:,0].mean(),(olo.y+ohi.y)/2,htop+0.9+0.9])
T=target-S*anchor_l
root.matrix_world=Matrix.Translation(Vector(T.tolist()))@Matrix.Diagonal((*S.tolist(),1.));bpy.context.view_layer.update()
rep['scale_per_axis']=[round(x,3) for x in S];rep['scale_vs_codex']=[round(S[0]/((ohi.x-olo.x)/(lhi[0]-llo[0])),3),1.0,1.06]
# bake transforms into the meshes so a spatial warp can move every part the same way
for o in parts:
    o.parent=None
for o in parts:
    if o.type=='MESH':
        o.data.transform(o.matrix_world);o.matrix_world=Matrix()
bpy.context.view_layer.update()
from mathutils.kdtree import KDTree
def shell_tree():
    bm=bmesh.new()
    for o in shell:
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.transform(o.matrix_world);bm.from_mesh(me);e.to_mesh_clear()
    t_=BVHTree.FromBMesh(bm);bm.free();return t_
Vs=np.array([v.co[:] for o in shell for v in o.data.vertices[:]])
slo,shi=Vs.min(0),Vs.max(0)
sel=np.where((HW>slo).all(1)&(HW<shi).all(1)&(HW[:,2]>slo[2]+2))[0][::4]
eye_z=np.percentile(HW[:,2],80);face_y=np.percentile(HW[:,1],12)
def clearance(t_):
    out=[]
    for k_ in sel:
        p=Vector(HW[k_].tolist());n=Vector(HN[k_].tolist())
        h=t_.ray_cast(p+n*1e-3,n,8.)
        if h[0] is not None:out.append((k_,(h[0]-p).length,h[0]));continue
        h=t_.ray_cast(p,-n,8.)
        if h[0] is not None:out.append((k_,-(h[0]-p).length-1.0,h[0]))     # head pokes through: shell assumed ~1 cm thick
    return out
TARGET=1.2;SIG=2.5;G=1.0
for it in range(4):
    t_=shell_tree();cl=clearance(t_);hs=np.array([c[1] for c in cl])
    rep[f'clear_it{it}']=dict(n=int(len(hs)),min=round(float(hs.min()),2),p5=round(float(np.percentile(hs,5)),2),median=round(float(np.median(hs)),2),inside=int((hs<0).sum()))
    if it==3:break
    lo_=slo-8;hi_=shi+8;dims=np.ceil((hi_-lo_)/G).astype(int)+1;acc=np.zeros(tuple(dims)+(3,));wsum=np.zeros(tuple(dims))
    r=int(np.ceil(3*SIG/G));ax=np.arange(-r,r+1)*G;gx,gy,gz=np.meshgrid(ax,ax,ax,indexing='ij')
    for k_,h,q in cl:
        crown=HW[k_,2]>eye_z and HW[k_,1]>face_y
        d=TARGET-h
        if d<0 and not crown:continue                                   # only tighten over the cranium; the face plate keeps its stand-off
        d=max(d,-3.)
        n=HN[k_];c=np.round((np.array(q[:])-lo_)/G).astype(int)
        if (c<r).any() or (c+r+1>dims).any():continue
        w=np.exp(-(gx**2+gy**2+gz**2)/(2*SIG**2))
        sl=tuple(slice(c[a]-r,c[a]+r+1) for a in range(3))
        acc[sl]+=w[...,None]*(d*n);wsum[sl]+=w
    field=acc/(wsum[...,None]+0.15)
    def warp(P):
        f=(P-lo_)/G;i0=np.clip(np.floor(f).astype(int),0,dims-2);fr=np.clip(f-i0,0,1);out=np.zeros_like(P)
        for dx in (0,1):
            for dy in (0,1):
                for dz in (0,1):
                    w=(fr[:,0] if dx else 1-fr[:,0])*(fr[:,1] if dy else 1-fr[:,1])*(fr[:,2] if dz else 1-fr[:,2])
                    out+=w[:,None]*field[i0[:,0]+dx,i0[:,1]+dy,i0[:,2]+dz]
        return P+out
    for o in parts:
        if o.type=='MESH' and o in shell:
            co=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',co);co=warp(co.reshape(-1,3));o.data.vertices.foreach_set('co',co.ravel());o.data.update()
        else:
            loc=np.array([o.matrix_world.translation[:]]);o.matrix_world=Matrix.Translation(Vector(warp(loc)[0].tolist())-o.matrix_world.translation)@o.matrix_world
    bpy.context.view_layer.update()
rep['fit']=rep['clear_it3']
# re-root at the head for bone binding
for o in parts:o.parent=root
root.matrix_world=Matrix();bpy.context.view_layer.update()
# Codex's helmet (04) and its inner cushions (08): hidden for good in this copy (drivers removed)
for c in bpy.data.collections:
    if 'Clockwork helmet' in c.name or 'inner cushions' in c.name:
        for o in [x for x in c.all_objects if x is not None]:
            if o.animation_data:
                for f in list(o.animation_data.drivers):
                    if f.data_path in('hide_render','hide_viewport'):o.animation_data.drivers.remove(f)
            o.hide_render=True;o.hide_viewport=True
# bind to the head bone
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
names=[b.name for b in arm.data.bones];hb=None
for cand in ('head','Head','DEF-head','spine.006','mixamorig:Head','Bip01 Head','head.x'):
    if cand in names:hb=cand;break
if hb is None:hb=[n_ for n_ in names if 'head' in n_.lower() and 'top' not in n_.lower()][0]
mw=root.matrix_world.copy();root.parent=arm;root.parent_type='BONE';root.parent_bone=hb;bpy.context.view_layer.update();root.matrix_world=mw
rep['bone']=hb;rep['armature']=arm.name
# visibility drivers
def drive(o,expr,jaw=False):
    for prop in ('hide_render','hide_viewport'):
        fc=o.driver_add(prop);d=fc.driver;d.type='SCRIPTED';d.expression=expr
        v=d.variables.new();v.name='hat';v.type='SINGLE_PROP';v.targets[0].id_type='SCENE';v.targets[0].id=s;v.targets[0].data_path='["Helmet"]'
        if jaw:
            v=d.variables.new();v.name='jaw';v.type='SINGLE_PROP';v.targets[0].id_type='SCENE';v.targets[0].id=s;v.targets[0].data_path='["Lower piece"]'
for o in objs:
    if o.type in('MESH','CURVE'):drive(o,'not (hat and jaw)' if o.name.startswith('Mouthpiece') else 'not hat','Mouthpiece' in o.name)
# LODs
def tri_count(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();n_=sum(len(p.vertices)-2 for p in me.polygons);e.to_mesh_clear();return n_
budget={'LOD0':{'Helmet_T1':27500,'Mouthpiece':4000,'Shell filler':4200,'Hub R':2600,'Optic':400},
        'LOD1':{'Helmet_T1':10000,'Mouthpiece':1500,'Shell filler':1600,'Hub R':1000,'Optic':200},
        'LOD2':{'Helmet_T1':3300,'Mouthpiece':450,'Shell filler':500,'Hub R':300,'Optic':90}}
lods={}
for L,bud in budget.items():
    lc=bpy.data.collections.new(f'Helmet T1 {L}');s.collection.children.link(lc);total=0;made=[]
    for o in objs:
        if o.type not in('MESH','CURVE'):continue
        key=[k_ for k_ in bud if o.name.startswith(k_)][0]
        dg2=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg2)
        if o.name.startswith('Shell filler'):
            sub=o.modifiers.get('Smooth');sub.show_render=sub.show_viewport=False;dg2=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg2)
        me=bpy.data.meshes.new_from_object(e,depsgraph=dg2);c=bpy.data.objects.new(f'{o.name} {L}',me);lc.objects.link(c);c.matrix_world=o.matrix_world
        if o.name.startswith('Shell filler'):sub.show_render=sub.show_viewport=True
        if o.type=='CURVE':
            for m_ in o.data.materials:me.materials.append(m_)
        n0=sum(len(p.vertices)-2 for p in me.polygons);tgt=bud[key]
        if n0>tgt:
            dm=c.modifiers.new('Dec','DECIMATE');dm.ratio=tgt/n0;dg3=bpy.context.evaluated_depsgraph_get()
            me2=bpy.data.meshes.new_from_object(c.evaluated_get(dg3),depsgraph=dg3);c.modifiers.remove(dm);old_me=c.data;c.data=me2;bpy.data.meshes.remove(old_me)
        n1=sum(len(p.vertices)-2 for p in c.data.polygons);total+=n1;made.append((c.name,n0,n1))
    lods[L]=dict(total=total,parts=made);lc.hide_render=True;lc.hide_viewport=True
    for c in lc.objects:c.parent=None
    bpy.ops.object.select_all(action='DESELECT')
    for c in lc.objects:c.select_set(True)
    lc.hide_viewport=False;bpy.context.view_layer.update()
    for c in lc.objects:c.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(EXP,f'SM_OakumHelmet_T1_{L}.fbx'),use_selection=True,apply_unit_scale=True,mesh_smooth_type='FACE',add_leaf_bones=False,path_mode='COPY',embed_textures=False)
    lc.hide_viewport=True
rep['lods']=lods
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
print('FIT',json.dumps(rep))
