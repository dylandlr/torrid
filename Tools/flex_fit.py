"""Build the first-person hands with real sizes and joints that keep their shape: SK_ThenarFlex.

    TORRID_FLEX=<folder> python flex_fit.py      (Blender 5 or its Python module, about 40 s)

Reads Art/Rill/Thenar/Hands.blend and the learned shape Art/Rill/ThenarPhoto/Photo.npz (or TORRID_PHOTO, or - for none), writes SK_ThenarFlex.fbx, Fit.json and Hands.blend to Art/Rill/ThenarFlex or TORRID_FLEX.
TORRID_HAND=<rig.npz> builds the hand that is worn now instead: Thenar's own joints with a new skin, ten joint shapes, a fist
and skin weights (v, mor, big and W with bone names g in that file, which stays out of the repository like Photo.npz). It has no helper bones.
The file may cut the skin finer where it folds (f, own, B, f0: each new face lies in face own of f0, its corners at the weights B), give each hand
a fist of its own (bigR, bigL), and say how far each point sinks into a fold of the closed fist (sunk): that becomes Creases.png beside the FBX.
hand_flex.py holds the shape. The mesh keeps Thenar's vertices, faces, UVs, material and 51 bones; the knuckles sit up to 5 mm
further out, 28 helper bones and 11 corrective shapes a hand are new. In the game it follows the plain hand by bone name (FlexHand.inl), so no clip changes.
"""
import bpy,os,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'Tools'))
from hand_flex import Hand,DIGITS,ROLLS,shape,weights,helper,unit,learn,bent,share,closed,FINGERS,HEEL
JOINTS=('{}_01.R','{}_02.R','{}_03.R','tip_{}.R')
def read(rig,obj):
    """The right hand of a two-handed mesh: its first half of the vertices."""
    m=obj.data;n=len(m.vertices)//2;v=np.array([q.co[:] for q in m.vertices]);assert np.abs(v[:n]*[-1,1,1]-v[n:]).max()<1e-4,'The left hand does not mirror the right'
    f=np.array([p.vertices[:] for p in m.polygons]);f=f[(f<n).all(1)];names=[g.name for g in obj.vertex_groups];W=np.zeros((n,len(names)))
    for q in m.vertices[:n]:
        for a in q.groups:W[q.index,a.group]=a.weight
    K=m.shape_keys;extra={}
    if K:
        for k in [*ROLLS,'fist']:q=np.empty(6*n);K.key_blocks[key(k,'R')].data.foreach_get('co',q);extra[k]=q.reshape(-1,3)[:n]-v[:n]
    keep=[i for i,x in enumerate(names) if x.endswith('.R')];assert np.allclose(W[:,keep].sum(1),1,atol=1e-4)
    return Hand(v[:n],f,W[:,keep],[names[i] for i in keep],{d:[rig.data.bones[j.format(d)].head_local[:] for j in JOINTS] for d in DIGITS},
        {b.name:b['push'] for b in rig.data.bones if b.name.startswith('mid_') and b.name.endswith('.R')},extra)
def solve(rig,H):
    """Set the helper bones of both hands from the finger joints as posed now. FlexHand.inl does this in the game."""
    for b in rig.data.bones:
        if not b.name.startswith('mid_'):continue
        side=b.name[-1];d,j=b.name[4:-5],int(b.name[-3]);c=rig.data.bones[b.name[4:]];q=rig.pose.bones[c.name]
        # the joint's turn, in the frame of the bone above it
        up=rig.pose.bones[c.parent.name];R=np.array((up.matrix@c.parent.matrix_local.inverted()).inverted()@q.matrix@c.matrix_local.inverted())[:3,:3]
        flip=np.array((1. if side=='R' else -1.,1,1));along=H.along(d,j-1)*flip;p=H.P[d][j-1]*flip;h,o=helper(R,along,b['push']);M=np.eye(4);M[:3,:3]=h;M[:3,3]=p+o-h@p
        rig.pose.bones[b.name].matrix_basis=b.matrix_local.inverted()@Matrix(M)@b.matrix_local
def key(k,side):return f'{k if isinstance(k,str) else "roll_%s_0%d"%(k[0],k[1]+1)}_{side}'
def amounts(rig,H):
    """How much of each corrective shape both hands need as posed now. FlexHand.inl does this in the game."""
    n=H.palm();out={}
    for side,flip in(('R',np.ones(3)),('L',np.array((-1.,1,1)))):
        def bend(d,j):
            c=rig.data.bones[f'{d}_0{j+1}.{side}'];q=rig.pose.bones[c.name];up=rig.pose.bones[c.parent.name];R=np.array((up.matrix@c.parent.matrix_local.inverted()).inverted()@q.matrix@c.matrix_local.inverted())[:3,:3]
            return bent(R,H.along(d,j)*flip,n*flip)
        out.update({(k,side):share(bend(*k)) for k in ROLLS});out['fist',side]=closed([bend(d,0) for d in FINGERS],H.late(),[bend(d,1) for d in FINGERS])
    return out
def correct(rig,obj,H):
    if obj.data.shape_keys:
        for k,a in amounts(rig,H).items():obj.data.shape_keys.key_blocks[key(*k)].value=a
def finer(obj,z):
    """The plain mesh cut into the finer faces of a file, with everything it carries: UVs, painted colours, materials and weights."""
    m=obj.data;n=len(m.vertices)//2;f,own,B,f0=(z[k] for k in('f','own','B','f0'));new=int(f.max())+1;first=np.unique(f.ravel(),return_index=True)[1];at,low=np.divmod(first,3)
    corner=f0[own[at]];mix=B[at,low];spread=lambda q:np.einsum('nk,nk...->n...',mix,q[corner]);assert np.allclose(B.sum(2),1) and (B>-1e-6).all()
    v=np.array([q.co[:] for q in m.vertices]);groups=[g.name for g in obj.vertex_groups];W=np.zeros((2*n,len(groups)));faces={}
    for q in m.vertices:
        for a in q.groups:W[q.index,a.group]=a.weight
    for q in m.polygons:faces[frozenset(q.vertices)]=q
    made=bpy.data.meshes.new(m.name+'_fine');made.from_pydata(np.vstack([spread(v[:n]),spread(v[n:])]).tolist(),[],np.vstack([f,f[:,::-1]+new]).tolist());old=[]
    for a in(0,n):   # which loop of the plain mesh each corner of f0 is
        row=[]
        for t in f0:q=faces[frozenset(int(i)+a for i in t)];o=list(q.vertices);row.append([q.loop_start+o.index(int(i)+a) for i in t]+[q.material_index])
        old.append(np.array(row))
    def carry(q):
        a,b=(np.einsum('nij,njk->nik',B,q[o[own,:3]]) for o in old);return np.vstack([a,b[:,::-1]]).astype('f4').ravel()
    for u in m.uv_layers:q=np.empty(2*len(m.loops));u.data.foreach_get('uv',q);made.uv_layers.new(name=u.name).data.foreach_set('uv',carry(q.reshape(-1,2)))
    made.uv_layers.active_index=m.uv_layers.active_index
    where=np.array([l.vertex_index for l in m.loops])
    for c in m.color_attributes:
        q=np.empty(4*len(c.data));c.data.foreach_get('color',q);q=q.reshape(-1,4);made.color_attributes.new(c.name,c.data_type,'CORNER').data.foreach_set('color',carry(q[where] if c.domain=='POINT' else q))
    if m.color_attributes:made.color_attributes.active_color_index=m.color_attributes.active_color_index;made.color_attributes.render_color_index=m.color_attributes.render_color_index
    for x in m.materials:made.materials.append(x)
    made.polygons.foreach_set('material_index',np.concatenate([o[own,3] for o in old]));obj.data=made;W=np.vstack([spread(W[:n]),spread(W[n:])])
    for k,name in enumerate(groups):   # they live on the mesh, so the new one has none yet
        g=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
        for i in np.flatnonzero(W[:,k]):g.add([int(i)],float(W[i,k]),'REPLACE')
    made.update()
def creases(mesh,sunk,path,size=2048):
    """How deep in a fold of the closed fist the skin lies, 0 to 1, painted over the UVs. Both hands share them, so one hand's is enough."""
    import cv2
    u=np.empty(2*len(mesh.loops));mesh.uv_layers.active.data.foreach_get('uv',u);u=u.reshape(-1,2);o=np.zeros((size,size));seen=np.zeros((size,size),bool);n=len(sunk)
    for q in mesh.polygons:
        i=np.array(q.vertices)
        if i.max()>=n:continue
        p=u[q.loop_start:q.loop_start+3]*[size,-size]+[-.5,size-.5];a,b=np.floor(p.min(0)).astype(int),np.ceil(p.max(0)).astype(int)+1;a,b=np.clip(a,0,size),np.clip(b,0,size);D=np.linalg.det(np.c_[p,np.ones(3)])
        if (b<=a).any() or abs(D)<1e-9:continue
        x,y=np.meshgrid(np.arange(a[0],b[0]),np.arange(a[1],b[1]));w=np.stack([x,y,np.ones_like(x)],-1)@np.linalg.inv(np.c_[p,np.ones(3)]);k=(w>-1e-3).all(-1);o[y[k],x[k]]=w[k]@sunk[i];seen[y[k],x[k]]=True
    for _ in range(12):   # past the seams, for the smaller sizes of the picture
        near=cv2.dilate(o,np.ones((3,3)));wide=cv2.dilate(seen.astype('u1'),np.ones((3,3)))>0;o=np.where(seen,o,np.where(wide,near,0));seen=wide
    cv2.imwrite(str(path),np.round(np.clip(o,0,1)*255).astype('u1'))
def heel(z):return float(z['heel']) if 'heel' in z else HEEL
def skinned(old,path):
    """The plain hand with the skin and the corrective shapes of a file. Nothing below the heel moves, because the sleeve sits there, unless the file sets a lower heel of its own."""
    z=np.load(path);q=(old.v[:,1]>heel(z))[:,None];W=old.W
    if 'W' in z.files:   # its own skin weights, by bone name
        g=[str(x) for x in z['g']];assert all(x in old.g or not z['W'][:,k].any() for k,x in enumerate(g)),'A weight for a bone this hand has not got'
        W=np.where(q,np.stack([z['W'][:,g.index(x)] if x in g else np.zeros(len(old.v)) for x in old.g],1),old.W);assert np.allclose(W.sum(1),1,atol=1e-4)
    return Hand(np.where(q,z['v'],old.v),old.f,W,old.g,old.P,{},{**{k:D*q for k,D in zip(ROLLS,z['mor'])},'fist':z['bigR' if 'bigR' in z.files else 'big']*q})
def main():
    src=root/'Art/Rill/Thenar/Hands.blend';out=Path(os.environ.get('TORRID_FLEX',root/'Art/Rill/ThenarFlex'));assert not out.exists(),f'{out} already exists. Move it aside, then run this again.'
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False);scene=bpy.context.scene;rig=bpy.data.objects['Armature'];obj=bpy.data.objects['SK_Thenar'];mesh=obj.data
    photo=os.environ.get('TORRID_PHOTO',root/'Art/Rill/ThenarPhoto/Photo.npz');hand=os.environ.get('TORRID_HAND');fine=dict(np.load(hand,allow_pickle=True)) if hand else {}
    if 'own' in fine:finer(obj,fine);mesh=obj.data
    old=read(rig,obj);new=skinned(old,hand) if hand else weights(shape(old));new=new if hand or str(photo)=='-' else learn(new,photo);n=len(new.v);moved=np.linalg.norm(new.v-old.v,axis=1);joint=max(np.abs(new.P[d]-old.P[d]).max() for d in DIGITS)
    out.mkdir(parents=True)
    rig.animation_data.action=None;rig.data.pose_position='REST';bpy.context.view_layer.objects.active=rig
    for o in bpy.context.selected_objects:o.select_set(False)
    rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT');E=rig.data.edit_bones
    for side,flip in(('R',(1,1,1)),('L',(-1,1,1))):
        shift={}
        for d in DIGITS:
            for k,j in enumerate(JOINTS):shift[j.format(d)[:-1]+side]=Vector((new.P[d][k]-old.P[d][k])*flip)
        for b in list(E):b.use_connect=False
        for name,s in shift.items():b=E[name];roll=b.roll;b.head+=s;b.tail+=s;b.roll=roll
        for name in new.push:
            c=E[name[4:-1]+side];b=E.new(name[:-1]+side);b.head=c.head;b.tail=c.head+(c.tail-c.head).normalized();b.roll=c.roll;b.parent=c.parent;b.use_deform=True
    bpy.ops.object.mode_set(mode='OBJECT')
    for name,p in new.push.items():
        for side in 'RL':rig.data.bones[name[:-1]+side]['push']=float(p)
    obj.name=mesh.name='SK_ThenarFlex';mesh.vertices.foreach_set('co',np.vstack([new.v,new.v*[-1,1,1]]).astype('f4').ravel())
    every=list(range(2*n))
    for g in obj.vertex_groups:g.remove(every)
    for k,name in enumerate(new.g):
        for side,first in(('R',0),('L',n)):
            g=obj.vertex_groups.get(name[:-1]+side) or obj.vertex_groups.new(name=name[:-1]+side)
            for i in np.flatnonzero(new.W[:,k]):g.add([int(i)+first],float(new.W[i,k]),'REPLACE')
    if new.extra:
        left={'fist':np.where((old.v[:,1]>heel(fine))[:,None],fine['bigL'],0)} if 'bigL' in fine else {}
        obj.shape_key_add(name='Basis',from_mix=False)
        for k,D in new.extra.items():
            D,E=(np.where(np.linalg.norm(x,axis=1)[:,None]<.0005,0,x) for x in(D,left.get(k,D)))
            for side,q in(('R',np.vstack([new.v+D,new.v*[-1,1,1]])),('L',np.vstack([new.v,(new.v+E)*[-1,1,1]]))):
                b=obj.shape_key_add(name=key(k,side),from_mix=False);b.slider_max=2.;b.data.foreach_set('co',q.astype('f4').ravel());b.value=0.
    if mesh.has_custom_normals:mesh.attributes.remove(mesh.attributes['custom_normal'])
    mesh.polygons.foreach_set('use_smooth',[True]*len(mesh.polygons));mesh.update();bpy.context.view_layer.update()
    rig.select_set(True);obj.select_set(True);fbx=out/'SK_ThenarFlex.fbx'
    bpy.ops.export_scene.fbx(filepath=str(fbx),check_existing=False,use_selection=True,global_scale=1.,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
        axis_forward='Y',axis_up='Z',object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,
        armature_nodetype='NULL',use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,prioritize_active_color=True,use_tspace=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
    if 'sunk' in fine:creases(mesh,fine['sunk'],out/'Creases.png')
    (out/'Fit.json').write_text(json.dumps(dict(source=sha(src),fbx=sha(fbx),vertices=2*n,triangles=len(mesh.polygons),bones=sum(b.use_deform for b in rig.data.bones),max_shift_mm=round(float(moved.max()*10),2),joint_shift_mm=round(float(joint*10),2),
        joints={d:new.P[d].round(4).tolist() for d in DIGITS},push=new.push,shapes=[key(k,side) for k in new.extra for side in 'RL'],
        empty=[key(k,side) for k,D in new.extra.items() for side in 'RL' if np.linalg.norm(D,axis=1).max()<.0005]),indent=1))
    rig.data.pose_position='POSE';bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hands.blend'),compress=True)
    print('FLEX',sum(b.use_deform for b in rig.data.bones),'bones, skin moved up to %.1f mm, joints %.1f mm'%(moved.max()*10,joint*10),sha(fbx)[:8],flush=True)
if __name__=='__main__':main()
