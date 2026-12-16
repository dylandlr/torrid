"""Retarget Hand R to Torrid's centimetre armature. Run via headless Blender."""
from pathlib import Path
import bpy,numpy as np,json,os,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1]
variant=os.environ.get('TORRID_PALM','Ember')
assert variant in ('Rill','Reed','Shade','Trace','Spring','Ember')
out=R/'Art/Rill'/variant
out.mkdir(exist_ok=False,parents=True)
base=R/'Art/References/HandR'
remap=json.loads((R/'Docs/HandR/Spring.json').read_text())['correspondence']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(base/'Hand-R.glb')==json.loads((base/'Reference.json').read_text())['files']['Hand-R.glb']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(base/'Hand-R.glb'),bone_heuristic='BLENDER',import_pack_images=True)
donor,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
skin,=[o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.polygons)==56416]
D=skin.data
mapping=np.array([-100.,100.,-100.])
joints={b.name:np.array(b.head_local)*mapping for b in donor.data.bones}
assert joints.keys()==remap.keys()
xyz=np.array([v.co[:] for v in D.vertices])*mapping
uv=np.array([loop.uv[:] for loop in D.uv_layers[0].data]).reshape(-1,3,2)
faces=np.array([p.vertices[:] for p in D.polygons])
weights=np.zeros((len(xyz),len(joints)))
for v in D.vertices:
    for el in v.groups:weights[v.index,el.group]=el.weight
assert np.max(np.abs(weights.sum(axis=1)-1))<1.e-5
vg=[g.name for g in skin.vertex_groups]
# Reunite UV splits without averaging positions or losing per-corner coordinates.
xyz,keep,inverse=np.unique(xyz,axis=0,return_index=True,return_inverse=True)
assert len(xyz)==28210 and np.max(abs(weights-weights[keep][inverse]))<.00002
weights=weights[keep];faces=inverse[faces]
src=R/'Art/Player/Brine/RiggerHands.blend'
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
S=bpy.context.scene
rig=bpy.data.objects['Armature']
rig.data.pose_position='REST'
old=bpy.data.objects['SK_Rigger_Hands'];old.hide_render=True;old.hide_set(True)
cuff=bpy.data.objects['SK_Rigger_Cuffs']
A=rig.data.bones
assert abs(S.unit_settings.scale_length-.01)<.00001
w=np.array(A['hand.R'].head_local)
def warp(points):
    # Smooth 3D radial basis extension. Finger landmarks match the native rig,
    # with cuff rings pinning the source wrist under the separate sleeve.
    a=[];b=[]
    def pin(p,q):
        a.append(p);b.append(q)
    for n,g in remap.items():
        if n in ['Forearm.R','Hand.R'] or '.Metacarpal' in n:continue
        pin(joints[n],np.array(A[g].head_local)-w)
        if '.03.' in n:
            axis=joints[n]-joints[n.replace('.03.','.02.')]
            axis/=np.linalg.norm(axis)
            cloud=points[weights[:,vg.index(n)]>.5]-joints[n]
            length=((cloud)@axis).max()
            pin(joints[n]+axis*length,np.array(A[g].tail_local)-w+np.array((0,.14,0)))
    for y in (-7.,-3.,0.):
        for x,z in [(0,0),(2.3,0),(-2.3,0),(0,-1.65),(0,1.65)]:
            pin((x,y,z),(x*(1.14 if y<0 else 1.065),y,z*.94))
    # Preserve the heel and thenar pad instead of projecting onto a flat palm.
    pin((-.2,4,.18),(0,3.78,0))
    pin((-3.4,4,0.),(-3.12,3.84,0.))
    a=np.array(a);b=np.array(b)
    def terms(x):
        return np.c_[np.linalg.norm(x[:,None,:]-a[None,:,:],axis=2),np.ones(len(x)),x]
    M=terms(a)
    M[:,:len(a)]-=np.eye(len(a))*.12
    system=np.vstack((M,np.c_[M[:,-4:].T,np.zeros((4,4))]))
    coef=np.linalg.solve(system,np.vstack((b-a,np.zeros((4,3)))))
    result=points+terms(points)@coef
    print('landmark error cm',np.linalg.norm(a+terms(a)@coef-b,axis=1).max())
    return result
fit=warp(xyz)
assert np.isfinite(fit).all()
if variant!='Rill':
    remap['Forearm.R']='twist_02.R'
    i,j=vg.index('Forearm.R'),vg.index('Hand.R')
    total=weights[:,i]+weights[:,j]
    weights[:,i]=total*np.clip((1-fit[:,1])/10,0,1)
    weights[:,j]=total-weights[:,i]
    fx=fit[:,0].copy()
    for k,digit in enumerate(['Index','Middle','Ring','Little']):
        names=[digit+'.0%d.R'%n for n in (1,2,3)]
        srcs=np.array([joints[n] for n in names])
        srcs=np.vstack((srcs,2*srcs[-1]-srcs[-2]))
        axis=np.interp(xyz[:,1],srcs[:,1],srcs[:,0])
        bone=A[remap[names[0]]]
        t=np.array(bone.head_local)-w
        d=np.array(bone.tail_local)-w-t
        s=fit[:,1]-t[1]
        tx=t[0]+d[0]*s/d[1]+.18*(1.5-k)+.79*(xyz[:,0]-axis)
        f=np.clip((s+.52)/1.36,0,1)*weights[:,[vg.index(n) for n in names]].sum(axis=1)
        fit[:,0]+=(tx-fx)*f
    thumb=weights[:,[vg.index('Thumb.0%d.R'%n) for n in (1,2,3)]].sum(axis=1)
    fit[:,0]+=thumb*.48
    edges=np.vstack((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
    a,b=edges.T
    count=np.bincount(a,minlength=len(fit))[:,None]
    def relax(values,n):
        for _ in range(n):
            avg=np.column_stack([np.bincount(a,column[b],minlength=len(fit)) for column in values.T])
            values+=(avg-count*values)/np.maximum(count,1)*.48
    relax(weights,8)
    relax(fit,2)
    if variant!='Reed':
        # Diffuse only the web where thumb abduction and index flex compete.
        amount=np.minimum(1.,np.maximum(0.,(fit[:,0]-.5)/1.2))*np.clip((9.-fit[:,1])/2.,0,1)
        amount*=np.clip((fit[:,1]-2.)/1.45,0,1)
        amount=amount[:,None]
        def blend(values,iterations):
            smooth=values.copy()
            relax(smooth,iterations)
            values+=(smooth-values)*amount
        blend(weights,52 if variant=='Shade' else 100)
        blend(fit,6 if variant=='Shade' else 11)
    np.put_along_axis(weights,np.argsort(weights,axis=1)[:,:-4],0,axis=1)
    weights[weights<.0001]=0
    weights/=weights.sum(axis=1,keepdims=True)
if variant in ('Spring','Ember'):
    # Recover pad depth lost to the wide splay of the old rig. Do not move the webs.
    normal=np.zeros_like(fit)
    pt=fit[faces]
    cross=np.cross(pt[:,1]-pt[:,0],pt[:,2]-pt[:,0])
    for col in faces.T:np.add.at(normal,col,cross)
    normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1.e-7)
    relax(normal,2)
    pigment=np.ones_like(fit)*[.78,.70,.64]
    radius=np.zeros(len(fit))
    for digit in ['Index','Middle','Ring','Little','Thumb']:
        names=[digit+'.0%d.R'%n for n in (1,2,3)]
        t=np.array(A[remap[names[0]]].head_local)-w
        end=np.array(A[remap[names[-1]]].tail_local)-w
        axis=(end-t)/np.linalg.norm(end-t)
        s=(fit-t)@axis
        mask=weights[:,[vg.index(n) for n in names]].sum(axis=1)
        pad=mask*np.clip((s-1.1)/1.6,0,1)
        if digit=='Thumb':pad*=np.clip((fit[:,0]-4.3)/1.35,0,1)
        radius+=pad
        for n in names:
            center=np.array(A[remap[n]].head_local)-w
            distance=(fit-center)@axis
            f=np.exp(-((distance-.11)/.16)**2)*mask
            pigment-=f[:,None]*[.24,.28,.26]
        pigment+=pad[:,None]*[.08,.04,.036]
    fit+=normal*radius[:,None]*[.096,.075,.183]
    # Concave folds and the cuff-facing wrist keep a trace of iron dust.
    sm=fit.copy();relax(sm,10)
    soot=np.clip(np.sum((sm-fit)*normal,axis=1)*5.,0,.36)
    pigment-=soot[:,None]*[.87,.92,.86]
    pigment-=np.exp(-((fit[:,1]-.55)/.17)**2)[:,None]*[.11,.13,.12]
    if variant=='Ember':
        # The rigger's three principal palm folds sit on the palmar side only.
        # Dust collects in the valleys and falls away toward the pads.
        x,y,z=fit.T
        def ramp(x):return np.clip(x,0,1)
        front=ramp(normal[:,2]*2)
        noise=np.sin(17*y+3*x)*np.sin(12*x-5*z)
        crease=np.zeros(len(x))
        def mark(distance,depth):
            crease[:]+=depth*np.exp(-((distance+.021*noise)/.13)**2)
        mark(x+.22-.18*(y-2.04)**2,ramp((y-1.3)*.9)*ramp((6.15-y)*1.55))
        mark(y-5.32+.167*x-.045*x*x,.84*ramp((1.95-x)*.79)*ramp(x+3.68))
        mark(y-6.55-.16*x+.01*x*x,.77*ramp(x+1)*ramp(3.8-x))
        mark(y+.09+.035*x*x,.65)
        mark(y+.55+.024*x*x,.42)
        grit=np.sin(x*10+11*z)*np.cos(y*7-2*x)*np.sin(y*2.5+x*4)
        wear=.37*front*np.clip(crease,0,1)+.075*noise+.16*grit
        pigment-=wear[:,None]*[.91,.89,.83]
        pigment*=np.array([.88,.81,.79])
    pigment=np.clip(pigment,.14,1.)
v=len(fit)
coords=np.vstack([fit+w,(fit+w)*[-1,1,1]])
tri=np.vstack([faces,faces[:,::-1]+v])
mesh=bpy.data.meshes.new('SK_'+variant)
mesh.from_pydata(coords.tolist(),[],tri.tolist());mesh.update()
mesh.polygons.foreach_set('use_smooth',np.ones(len(tri),dtype=bool))
u=mesh.uv_layers.new(name='UVMap')
u.data.foreach_set('uv',np.vstack([uv,uv[:,::-1,:]]).astype(np.float32).ravel())
mesh.update()
obj=bpy.data.objects.new(mesh.name,mesh);S.collection.objects.link(obj)
obj.parent=rig;obj.modifiers.new('Native pose','ARMATURE').object=rig
for i,t in enumerate(['.R','.L']):
    for j,n in enumerate(vg):
        group=remap[n].replace('.R',t)
        assert A[group].use_deform
        g=obj.vertex_groups.new(name=group)
        for k in np.flatnonzero(weights[:,j]>0):g.add([int(k)+i*v],float(weights[k,j]),'REPLACE')
assert len(obj.vertex_groups)==42 and max(len(x.groups) for x in mesh.vertices)<=4
mat=bpy.data.materials.new('M_Palm');mat.use_nodes=True
tree=mat.node_tree;bs=tree.nodes.get('Principled BSDF')
for i,(filename,slot) in enumerate([('Albedo','Base Color'),('Roughness','Roughness'),('Normal','Normal')]):
    tex=tree.nodes.new('ShaderNodeTexImage');tex.location=(-780,160-310*i)
    tex.image=bpy.data.images.load(str(base/'Maps'/(filename+'.png')),check_existing=False)
    if i:tex.image.colorspace_settings.name='Non-Color'
    tex.image.pack()
    if i==2:
        normal=tree.nodes.new('ShaderNodeNormalMap');normal.location=(-400,-340)
        tree.links.new(tex.outputs[0],normal.inputs['Color'])
        tex=normal
    tree.links.new(tex.outputs[0],bs.inputs[slot])
if variant in ('Spring','Ember'):
    layer=mesh.color_attributes.new(name='Dust',type='FLOAT_COLOR',domain='POINT')
    colors=np.column_stack((np.vstack([pigment,pigment]),np.ones(2*v)))
    layer.data.foreach_set('color',colors.astype(np.float32).ravel())
    c=tree.nodes.new('ShaderNodeVertexColor');c.layer_name='Dust'
    albedo=bs.inputs['Base Color'].links[0].from_socket
    mix=tree.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
    tree.links.new(albedo,mix.inputs[1]);tree.links.new(c.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],bs.inputs['Base Color'])
mesh.materials.append(mat)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=rig
rig.select_set(True);obj.select_set(True)
f=out/(mesh.name+'.fbx')
bpy.ops.export_scene.fbx(filepath=str(f),check_existing=False,use_selection=True,global_scale=1.,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,
    use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,
    mesh_smooth_type='FACE',use_triangles=True,prioritize_active_color=True,use_tspace=True,
    colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
rig.data.pose_position='POSE'
tests={}
shared=[set(face) for face in tri.tolist()]
strong=np.argmax(weights,axis=1)
def view(label):
    deps=bpy.context.evaluated_depsgraph_get()
    data=obj.evaluated_get(deps).data
    pos=[v.co.copy() for v in data.vertices]
    tree=BVHTree.FromPolygons(pos,tri.tolist(),all_triangles=True)
    bad=[(j,k) for j,k in tree.overlap(tree) if j<k and shared[j].isdisjoint(shared[k])]
    from collections import Counter
    source=lambda j:vg[strong[tri[j,0]%v]]
    groups=Counter((source(j),source(k)) for j,k in bad)
    tests[label]=dict(pairs=len(bad),zones=groups.most_common(8))
    print('CHECK',label,len(bad),groups.most_common(3),flush=True)
rig.data.pose_position="REST";S.frame_set(1);view("Bind");rig.data.pose_position="POSE"
for action,frames in [('A_Rigger_rest',[1]),('A_Rigger_examine',[44,77,122]),('A_Rigger_reach',[17,23,29]),('seed',[1,7,51,85,91,97]),('A_Rigger_dash',[12])]:
    rig.animation_data.action=bpy.data.actions[action]
    for frame in frames:
        S.frame_set(frame);view(action+str(frame))
rig.animation_data.action=bpy.data.actions['A_Rigger_examine'];S.frame_set(44)
(out/'Fit.json').write_text(json.dumps(dict(source=sha(src),fbx=sha(f),vertices=len(coords),triangles=len(tri),motion=tests),indent=1))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hands.blend'),compress=True)
print('RILL FIT OK',variant)
