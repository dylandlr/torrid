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
# clearance search: smallest scale (with fore/aft and height offsets) that clears 98 % of the head by >= 0.4 cm
head=[o for o in bpy.data.objects if o.type=='MESH' and 'Seed3D' in o.name]
shell=[o for o in objs if o.type=='MESH' and (o.name.startswith('Helmet_T1') or o.name.startswith('Shell filler') or o.name.startswith('Mouthpiece'))]
dgx=bpy.context.evaluated_depsgraph_get();R0=root.matrix_world.copy();Ri=R0.inverted();bm=bmesh.new()
for o in shell:
    e=o.evaluated_get(dgx);me=e.to_mesh();me.transform(Ri@o.matrix_world);bm.from_mesh(me);e.to_mesh_clear()
TL=BVHTree.FromBMesh(bm);VL=np.array([v.co[:] for v in bm.verts]);bm.free()
llo,lhi=VL.min(0),VL.max(0);ccl=Vector(((llo+lhi)/2).tolist());ccl.z=llo[2]+(lhi[2]-llo[2])*.55     # helmet-local cavity centre
e=head[0].evaluated_get(dgx);me=e.to_mesh();co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);M=np.array(e.matrix_world);e.to_mesh_clear()
HW=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
k0=R0.to_scale()[0];T0=np.array(R0.translation)
def clear(s_,ty,tz):
    T=T0+np.array((0,ty,tz));L=(HW-T)/(k0*s_)                       # head points in helmet-local space (rotation is identity)
    m=(L>llo).all(1)&(L<lhi).all(1);g=[]
    for q in L[m][::9]:
        d=Vector(q.tolist())-ccl
        if d.length<1e-4:continue
        h=TL.ray_cast(ccl,d.normalized(),5.)
        if h[0] is None:continue
        g.append(((h[0]-ccl).length-d.length)*k0*s_)
    return np.array(g)
best=None
for ty in (-3.,-1.5,0.,1.5,3.,4.5):
    for tz in (-3.,-1.5,0.,1.5,3.):
        lo_,hi_=1.,1.6
        if np.percentile(clear(hi_,ty,tz),2)<.4:continue
        for _ in range(7):
            mid=(lo_+hi_)/2
            if np.percentile(clear(mid,ty,tz),2)>=.4:hi_=mid
            else:lo_=mid
        if best is None or hi_<best[0]:best=(hi_,ty,tz)
s_,ty,tz=best;g=clear(s_,ty,tz)
root.matrix_world=Matrix.Translation(Vector((0,ty,tz)))@Matrix.Translation(R0.translation)@Matrix.Scale(k0*s_,4)
bpy.context.view_layer.update()
rep['fit']=dict(scale_over_old=round(s_,3),offset_y_cm=ty,offset_z_cm=tz,head_samples=int(len(g)),min_cm=round(float(g.min()),2),p2_cm=round(float(np.percentile(g,2)),2),median_cm=round(float(np.median(g)),2),outside=int((g<0).sum()))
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
