"""The reworked masks as skeletal meshes for Unreal: cm, 60 fps, origin at the wearer's head joint, facing -Y. python export.py oakum|nerys|esc"""
import sys,json; sys.path.insert(0,'/root/w')
from view import *
K=sys.argv[1]; NAME={'oakum':'SK_Blacktide_Oakum','nerys':'SK_Blacktide_Nerys','esc':'SK_Escapement_Nerys'}[K]; OUT=os.environ.get('OUT','/root/w/pack4/')
s,P,parts,O=build(K)
if K=='oakum': H=M.Vector((0,-1.0,157.0)); back=M.Matrix()
else:
    a=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; back=SQUARE.inverted() if K=='nerys' else M.Matrix(); H=back@(a.matrix_world@a.data.bones['Head'].head_local)
A=M.Matrix.Translation(-H)@back; AI=A.inverted(); An=np.array(A); print('RESULT head joint',tuple(round(x,3) for x in H))
s.unit_settings.system='METRIC'; s.unit_settings.scale_length=.01; s.render.fps=60; names=list(O)
def posed(clip,f):
    D,kv=P['frames'][clip][f]; Q=[]
    for n in names:
        q=parts[n]; c=q['co'].astype(float)
        if q.get('keys'):
            for v,w in zip(q['keys'].values(),kv[n]): c=c+w*(v-q['co'])
        m=An@D.get(n,np.eye(4)); Q.append(c@m[:3,:3].T+m[:3,3])
    return np.concatenate(Q)
CL={k:len(F)-1 for k,F in P['frames'].items()}; np.savez(f'/root/w/truth2_{K}.npz',**{f'{k}|{f}':posed(k,f) for k,L in CL.items() for f in(0,L//4,L//2,L)})
new=[]
for n in names:
    o=O[n]; q=parts[n]; o.matrix_world=M.Matrix(); 
    if q.get('keys'):
        o.shape_key_add(name='Basis')
        for i,v in enumerate(q['keys'].values()): kb=o.shape_key_add(name=f'{n}_{i+1:02d}'); kb.data.foreach_set('co',v.astype('f').ravel()); kb.value=0
    o.data.transform(A,shape_keys=True)
    if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    o.vertex_groups.new(name=n).add(range(len(o.data.vertices)),1,'REPLACE'); new.append(o)
used={m for o in new for m in o.data.materials}
for m in list(bpy.data.materials):
    if m not in used: m.name='unused '+m.name
for m in used: m.name=m.name.split('.0')[0]
bpy.ops.object.select_all(action='DESELECT')
for c in new: c.select_set(True)
bpy.context.view_layer.objects.active=[o for o in new if o.data.shape_keys][0]; bpy.ops.object.join(); mesh=bpy.context.object; mesh.name=mesh.data.name=NAME
ad=bpy.data.armatures.new('Root'); rig=bpy.data.objects.new('Root',ad); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT')
b=ad.edit_bones.new('Base'); b.head=(0,0,0); b.tail=(0,2,0)
for n in names: e=ad.edit_bones.new(n); e.head=A@M.Vector(parts[n].get('pivot',np.array(H))) if 'pivot' in parts[n] else M.Vector((0,0,0)); e.tail=e.head+M.Vector((0,1,0)); e.parent=b
bpy.ops.object.mode_set(mode='OBJECT'); mesh.parent=rig; mesh.modifiers.new('a','ARMATURE').object=rig
for o in list(bpy.data.objects):
    if o not in(mesh,rig): bpy.data.objects.remove(o)
B={n:ad.bones[n].matrix_local.copy() for n in names}; sk=mesh.data.shape_keys
for p in rig.pose.bones: p.rotation_mode='QUATERNION'
def export(path,anim):
    bpy.ops.object.select_all(action='DESELECT'); mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,object_types={'ARMATURE','MESH'},use_mesh_modifiers=False,mesh_smooth_type='FACE',use_tspace=False,add_leaf_bones=False,bake_anim=anim,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,bake_anim_force_startend_keying=True)
s.frame_set(0); export(OUT+NAME+'.fbx',False)
for k,F in P['frames'].items():
    rig.animation_data_clear(); sk.animation_data_clear(); last={}
    for f,(D,W) in enumerate(F):
        for n in names:
            if n not in D or(f and np.allclose(D[n],np.eye(4)) and all(np.allclose(G_[n],np.eye(4)) for G_,_ in F[::20])): continue
            q=B[n].inverted()@(A@M.Matrix(np.asarray(D[n]).tolist())@AI)@B[n]; l,r,_=q.decompose(); p=rig.pose.bones[n]
            if n in last and last[n].dot(r)<0: r.negate()
            last[n]=r; p.location=l; p.rotation_quaternion=r; p.keyframe_insert('location',frame=f); p.keyframe_insert('rotation_quaternion',frame=f)
        for n,v in W.items():
            for i,x in enumerate(v): kb=sk.key_blocks[f'{n}_{i+1:02d}']; kb.value=x; kb.keyframe_insert('value',frame=f)
    s.frame_start,s.frame_end=0,len(F)-1; export(OUT+'A_'+NAME[3:]+'_'+k+'.fbx',True)
# Unreal drops a morph target that moves nothing visible, so count those that move less than 0.02 cm.
g_=lambda k:np.array([v.co for v in k.data]); b_=g_(sk.key_blocks[0]); still=sum(bool(np.linalg.norm(g_(k)-b_,axis=1).max()<.02) for k in sk.key_blocks[1:])
mesh.data.calc_loop_triangles(); co=np.array([v.co for v in mesh.data.vertices]); R=dict(size=np.ptp(co,0).round(2).tolist(),name=NAME,tris=len(mesh.data.loop_triangles),bones=len(names)+1,morphs=len(sk.key_blocks)-1,still=still,frames=CL,slots=[m.name for m in mesh.data.materials]); json.dump(R,open(OUT+NAME+'.json','w')); print('RESULT',json.dumps(R))
