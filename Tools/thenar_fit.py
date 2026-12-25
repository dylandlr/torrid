"""Give the first-person hands back their depth.

The Ember fit laid the artist's relaxed hand flat with one smooth warp that was pinned only along the bone lines. Nothing
held the back and the palm apart, so the hand came out about half as thick as the source. From above and below it still
looked right. This script keeps the Nacre outline, UVs, finger weights and bind, and measures each vertex's height above its
own source bone to restore the depth. It also moves the bend of the skin from the middle of the forearm to the wrist, fills
the pinch at the wrist crease, and writes less glossy roughness and firmer normals. Tools/wrist_check.py tests the wrist.
Needs Nacre, Hand-R.glb, numpy, scipy and Pillow. Run with Blender 5.3 or the bpy wheel, from the project root:

    blender -b --factory-startup --disable-autoexec --python-exit-code 5 --python Tools/thenar_fit.py
"""
from pathlib import Path
import bpy,numpy as np,json,hashlib,sys
from PIL import Image
from scipy import ndimage as nd
from scipy.interpolate import PchipInterpolator
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
from wrist_shape import fuller
base=R/'Art/References/HandR';src=R/'Art/Rill/Nacre/Hands.blend';out=R/'Art/Rill/Thenar'
assert not out.exists(),f'{out} already exists. Move it aside, then run this again.'
DEPTH=.86                       # source hand to game hand, across the bone
WRIST=np.array((18.,32.,-40.));LEVEL=-39.98
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
unit=lambda a:a/np.linalg.norm(a)
mapping=np.array([-100.,100.,-100.])
assert sha(base/'Hand-R.glb')==json.loads((base/'Reference.json').read_text())['files']['Hand-R.glb']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(base/'Hand-R.glb'),bone_heuristic='BLENDER')
D,=[o.data for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.polygons)==56416]
donor,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
S={b.name:np.array(b.head_local)*mapping for b in donor.data.bones}
points=np.array([v.co[:] for v in D.vertices])*mapping
corners=np.array([p.vertices[:] for p in D.polygons])
uv=np.array([l.uv[:] for l in D.uv_layers[0].data])

bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
scene=bpy.context.scene;rig=bpy.data.objects['Armature'];obj=bpy.data.objects['SK_Nacre'];mesh=obj.data
rig.data.pose_position='REST'
n=len(mesh.vertices)//2;assert n==28210
f=np.array([p.vertices[:] for p in mesh.polygons])[:len(corners)]
assert np.array_equal(uv,np.array([l.uv[:] for l in mesh.uv_layers[0].data])[:len(uv)])
x=np.zeros((n,3));x[f.ravel()]=points[corners.ravel()]          # same face order, so corners pair the vertices
v=np.array([q.co[:] for q in mesh.vertices])[:n]
group=[g.name for g in obj.vertex_groups];W=np.zeros((n,len(group)))
for q in mesh.vertices[:n]:
    for g in q.groups:W[q.index,g.group]=g.weight
W/=W.sum(1,keepdims=True)
J={b.name:np.array(b.head_local) for b in rig.data.bones}
edges=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]));count=np.bincount(edges[:,0],minlength=n)[:,None]
def relax(q,times):
    for _ in range(times):
        q=q+(np.column_stack([np.bincount(edges[:,0],c[edges[:,1]],minlength=n) for c in q.T])/count-q)*.5
    return q

# Palm and four fingers: height above the source bone, and position along it.
depth=np.zeros(n);total=np.zeros(n);slide=np.zeros((n,3))
for digit,name in (('Index','index'),('Middle','middle'),('Ring','ring'),('Little','pinky')):
    p=[S[digit+'.Metacarpal.R']]+[S[f'{digit}.0{i}.R'] for i in (1,2,3)];p.append(p[3]+unit(p[3]-p[2])*2)
    joints=[J[f'{name}_0{i}.R'] for i in (1,2,3)]+[J[f'tip_{name}.R']]
    for i,bone in enumerate(('meta_'+name,name+'_01',name+'_02',name+'_03')):
        axis=unit(p[i+1]-p[i]);side=np.array((1.,0,0));side=unit(side-side@axis*axis);palm=np.cross(side,axis);palm*=np.sign(palm[2])
        w=W[:,group.index(bone+'.R')];depth+=w*((x-p[i])@palm);total+=w
        if i<2:continue
        ahead=unit(joints[i]-joints[i-1]);along=(x-p[i])@axis;now=(v-joints[i-1])@ahead;core=w>.5
        ratio=np.quantile(now[core],.998)/np.quantile(along[core],.998) if i==3 else np.linalg.norm(joints[i]-joints[i-1])/np.linalg.norm(p[i+1]-p[i])
        slide+=(w*(along*ratio-now))[:,None]*ahead
w=W[:,group.index('hand.R')];depth+=w*(x[:,2]-.45);total+=w
finger=W[:,[i for i,b in enumerate(group) if b in [f'{a}_0{k}.R' for a in ('index','middle','ring','pinky') for k in (2,3)]]].sum(1)
flat=v+slide*np.clip(finger*1.5,0,1)[:,None];flat[:,2]=np.where(total>1e-6,depth/np.maximum(total,1e-6),0)*DEPTH+LEVEL
# Thumb: turn each source segment onto the current one, with one scale in every direction across the bone.
ends=[J[f'thumb_0{i}.R'] for i in (1,2,3)]+[J['tip_thumb.R']];T=W[:,[group.index(f'thumb_0{i}.R') for i in (1,2,3)]];turned=np.zeros((n,3))
for i in range(3):
    core=T[:,i]>.55;a,b=x[core].mean(0),v[core].mean(0);u,_,vt=np.linalg.svd((x[core]-a).T@(v[core]-b))
    y=(x-a)@(u@np.diag([1,1,np.linalg.det(u@vt)])@vt);axis=unit(ends[i+1]-ends[i]);along=y@axis
    y=(y-along[:,None]*axis)*DEPTH+(along*np.ptp((v[core]-b)@axis)/np.ptp(along[core]))[:,None]*axis;turned+=T[:,[i]]*(y+b)
t=T.sum(1);whole=np.maximum(total+t,1e-6)
target=(flat*total[:,None]+turned)/whole[:,None]
# Ease in from the sleeve, which must not move, to the heel of the hand.
ramp=np.clip((v[:,1]-WRIST[1]+2.2)/5.2,0,1);ramp=ramp*ramp*(3-2*ramp)*(1-W[:,group.index('twist_02.R')])
move=relax((target-v)*ramp[:,None],6);local=v-WRIST
near=lambda c,r:np.exp(-(((local-np.array(c))/r)**2).sum(1))[:,None]
mix=lambda a,b,k:a+(b-a)*np.clip(k,0,1)
# The thumb web already folds as tightly as it can, so it keeps its shape. The flesh around it eases in.
soft=relax(move,60);move=mix(move,soft,near((3.7,6.3,.5),1.3)*1.3);move=mix(move,0,near((3.85,6.65,.5),(.95,.8,.8))*1.25)
move=mix(move,soft,near((.5,9.5,.8),.6)*1.2);move=mix(move,relax(move,160),near((2.7,1.2,0),(1.2,1.4,1.5)))
fit=v+relax(move,3)
fit=mix(fit,relax(fit,20),near((.5,9.5,.85),(.6,.75,.5))*1.3)   # between the first two knuckles
fit=mix(fit,relax(fit,70),near((2.75,1.1,.1),(1.,1.3,1.1)))     # hollow on the thumb side of the wrist
# Fill the pinch at the wrist crease. Only the height of the palm and the back changes, so the outline from above stays.
ease=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
dy=fit[:,1]-WRIST[1];high=fit[:,2]-WRIST[2];line=np.linspace(-5,5,1001);window=np.hanning(43)/np.hanning(43).sum()
for face,knots in ((1,((-3.5,0),(-2.5,.04),(-1.5,.10),(-.5,.21),(.25,.34),(.75,.43),(1,.43),(1.25,.37),(1.75,.21),(2.25,.08),(2.75,.02),(3.5,0))),
        (-1,((-3.5,0),(-2.5,.04),(-1.25,.10),(-.25,.07),(.75,.04),(2,0)))):
    at,add=np.array(knots).T;add=np.convolve(PchipInterpolator(at,add)(np.clip(line,at[0],at[-1])),window,'same')
    fit[:,2]+=face*np.interp(dy,line,add)*ease((dy+3.5)*2)*ease((face*high+.3)/1.6)
# Bend at the wrist. The forearm twist bone carries the skin up to FOLD[0] below the joint and lets go at FOLD[1] past it.
# The hand-over is a straight ramp with rounded ends: a plain S curve folds the back of the wrist into a corner,
# and a quicker start leaves a hump on the forearm.
FOLD=(-3.5,3.);SOFT=(.42,.25)
t=np.clip((dy-FOLD[0])/(FOLD[1]-FOLD[0]),0,1);rate=1/(1-sum(SOFT)/2)
held=1-np.where(t<SOFT[0],rate*t*t/(2*SOFT[0]),np.where(t>1-SOFT[1],1-rate*(1-t)**2/(2*SOFT[1]),rate*(t-SOFT[0]/2)))
palm,arm=group.index('hand.R'),group.index('twist_02.R');share=W[:,palm]+W[:,arm];held=np.minimum(held,share);held[held<1e-4]=0
bent=np.flatnonzero((dy<FOLD[1])&(share>0));B=W.copy();B[bent,arm]=held[bent];B[bent,palm]=(share-held)[bent]
cost=np.array([5 if j==arm else 3 if b.startswith('thumb') else 1 for j,b in enumerate(group)])
for i in bent[(B[bent]>0).sum(1)>4]:                             # a fifth bone: the hand takes over the share that shows least, at times twist_02's (0.026 at most)
    k=[j for j in np.flatnonzero(B[i]) if j!=palm];k=k[(B[i]*cost)[k].argmin()];B[i,palm]+=B[i,k];B[i,k]=0
fit=fuller(fit)                                                  # a man's wrist: girth and depth, see wrist_shape.py
shift=np.linalg.norm(fit-v,axis=1);print('FIT max shift cm',shift.max().round(3),flush=True)

out.mkdir(exist_ok=False,parents=True)
N=np.asarray(Image.open(base/'Maps/Normal.png').convert('RGB')).astype('f4')/255*2-1;N[...,:2]*=1.45;N/=np.linalg.norm(N,axis=2,keepdims=True)
Image.fromarray(((N*.5+.5)*255+.5).astype('u1')).save(out/'Normal.png')
# Pores and creases scatter light, so they read rougher. The nails keep their polish.
rough=np.asarray(Image.open(base/'Maps/Roughness.png').convert('L')).astype('f4')/255
slope=np.hypot(N[...,0],N[...,1]);relief=np.clip((slope-nd.gaussian_filter(slope,24))*.55,-.05,.12)
drift=nd.zoom(nd.gaussian_filter(np.random.default_rng(3).standard_normal((512,512)).astype('f4'),5,mode='wrap'),8,order=1);drift/=drift.std()
yy,xx=np.mgrid[:4096,:4096];nail=np.zeros((4096,4096),'f4')
for cx,cy in [(831,2525),(924,3296),(1451,3941),(2368,3902),(2961,3053)]:nail=np.maximum(nail,np.clip((75-np.hypot(xx-cx,yy-cy))/18,0,1))
Image.fromarray((np.clip(rough+(1-nail)*(.075+relief+.022*drift),.2,.85)*255+.5).astype('u1')).save(out/'Roughness.png')

obj.name=mesh.name='SK_Thenar'
mesh.vertices.foreach_set('co',np.vstack([fit,fit*[-1,1,1]]).astype(np.float32).ravel());mesh.update()
for name in {group[j] for j in np.flatnonzero((B!=W).any(0))}:
    j=group.index(name);changed=bent[B[bent,j]!=W[bent,j]].tolist()
    for g,first in ((obj.vertex_groups[name],0),(obj.vertex_groups[name[:-1]+'L'],n)):
        for i in changed:g.add([first+i],B[i,j],'REPLACE') if B[i,j] else g.remove([first+i])
tree=mesh.materials[0].node_tree;tree.nodes['Normal Map'].inputs['Strength'].default_value=1
for node in list(tree.nodes):
    if node.type!='TEX_IMAGE':continue
    to=[l.to_node.type if l.to_node.type=='NORMAL_MAP' else l.to_socket.name for o in node.outputs for l in o.links]
    name='Normal' if 'NORMAL_MAP' in to else 'Roughness' if 'Roughness' in to else None
    if name:node.image=bpy.data.images.load(str(out/(name+'.png')));node.image.colorspace_settings.name='Non-Color';node.image.pack()
bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=rig;rig.select_set(True);obj.select_set(True)
fbx=out/'SK_Thenar.fbx'
bpy.ops.export_scene.fbx(filepath=str(fbx),check_existing=False,use_selection=True,global_scale=1.,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,
    use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,
    mesh_smooth_type='FACE',use_triangles=True,prioritize_active_color=True,use_tspace=True,
    colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
(out/'Fit.json').write_text(json.dumps(dict(source=sha(src),fbx=sha(fbx),vertices=2*n,triangles=len(mesh.polygons),max_shift_mm=round(float(shift.max()*10),2)),indent=1))
rig.data.pose_position='POSE';rig.animation_data.action=bpy.data.actions['A_Rigger_examine'];scene.frame_set(44)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hands.blend'),compress=True)
