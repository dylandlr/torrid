"""Old Chimes. Fit Orso Moth to the Brine bind in centimetres, facing -Y."""
from pathlib import Path
import sys, json, hashlib, math
from math import sin, cos, pi
import bpy
import numpy as np
from mathutils import Quaternion,Vector
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
from loom import Pattern, trunk, ease
D=R/'Art/Moth'
D.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Player/Flax/Brine/Sculpt.blend'),load_ui=False)
S=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
face=bpy.data.objects['SK_Rigger_Flax']
rig=face.parent
print('MOTH objects',[(o.name,o.type) for o in S.objects][:30],flush=True)
rig.animation_data_clear()
rig.data.pose_position='POSE'
for p in rig.pose.bones:
    p.matrix_basis.identity()
    p.rotation_mode='QUATERNION'
for ob in S.objects:
    ob.hide_render=ob.name not in ['SK_Rigger_'+k for k in ('Flax','Legs','Coat','Boot','Gloves','Sleeves')]
    if ob.type=='MESH' and ob.data.shape_keys:
        ob.data.shape_keys.animation_data_clear()
        for k in ob.data.shape_keys.key_blocks:k.value=0
S.frame_set(1)
bpy.context.view_layer.update()
def output(name,obj,anim=False):
    # Blender 5.3's exporter triangulates a copy of the mesh and samples the shape keys from the copy's Key,
    # which carries no animation, so an animated export keeps the mesh as is and samples the original Key.
    bpy.ops.object.select_all(action='DESELECT')
    for o in [rig,obj] if obj else [rig]:
        o.hide_set(False);o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    file=D/(name+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(file),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'} if obj else {'ARMATURE'},primary_bone_axis='Y',secondary_bone_axis='X',
        add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=not anim,use_tspace=not anim,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=anim,
        bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    return hashlib.sha256(file.read_bytes()).hexdigest()
# Keep every expression, hair root, socket, lid and tooth in the same deformation field.
mesh=face.data
points=np.empty((len(mesh.vertices),3),np.float32)
mesh.vertices.foreach_get('co',points.ravel())
x,y,z=points.T
print('MOTH bounds',points.min(0),points.max(0),flush=True)
def bell(q,c,r):return np.exp(-((q-c)/r)**2)
delta=np.zeros_like(points)
delta[:,0]=x*(.195*bell(z,158,5.6)+.057*bell(z,166,10))+.55*bell(x,0,2)*bell(z,164,2)*bell(y,-11,4)
delta[:,1]=(-1.12*bell(z,164,2.7)*bell(x,0,2.4)-.86*bell(z,156,3.1)+.38*bell(z,161,1.2))*bell(y,-10,6)
delta[:,2]=.69*bell(z,157,3.5)+.45*bell(z,169,1.6)*bell(x,-3,2.8)-1.21*bell(z,180,4)
for key in mesh.shape_keys.key_blocks:
    key.data.foreach_get('co',points.ravel())
    key.data.foreach_set('co',(points+delta).ravel())
mesh.vertices.foreach_get('co',points.ravel())
mesh.shape_keys.key_blocks[0].data.foreach_get('co',points.ravel())
mesh.vertices.foreach_set('co',points.ravel())
mesh.update()
face.name=mesh.name='SK_Orso'
mesh.color_attributes.active_color=mesh.color_attributes['Base']
# Wide stiffened sailcloth. Both bindings follow the actual ripples in the panel.
p=Pattern()
def cut(u,v,off=0):
    a=u*2-1
    z=51+87*v+.82*a+1.6*cos(a*3.8)*(1-v)
    bib=ease(z,95,128)
    width=20-7*bib
    fold=(.74*sin(14*a+3*v)+.29*cos(24*a-4*v))*(1-.67*bib)
    return a*width,-16.25+(5-2*bib)*a*a+fold-.022*max(0,91-z)-off,z
p.panel(84,96,cut,trunk,3)
for u in [0,.977]:
    p.panel(3,88,lambda s,t:cut(u+.023*s,t,.12),trunk,4)
for v in [.015,.041,.52,.978]:
    p.panel(84,3,lambda s,t:cut(s,v+.009*t,.15),trunk,7)
for i in range(48):
    p.stud(*cut((i+.5)/48,.973,.18),.108,trunk,4)
# Recessed pocket with a red repair sewn across the right corner.
p.panel(38,25,lambda u,v:cut(.41+.51*u,.568+.168*v,.42+.64*v*sin(pi*u)),trunk,2)
p.panel(34,3,lambda u,v:cut(.41+.51*u,.717+.015*v,.61+.64*sin(pi*u)),trunk,4)
for j in range(8):p.stud(*cut(.875+.004*j,.574+.01*j,.61),.21,trunk,5)
for i,side in [(-1,'_L'),(1,'_R')]:
    def braces(u,v):
        a=pi*v
        return i*(9.8+3*u+1.7*sin(a)), -15.9*cos(a),135+15.12*sin(a)
    p.panel(6,62,braces,trunk,4,i<0)
    p.stud(11.1*i,-16.17,136,.83,trunk,5)
    def arm(z):return {'lower'+side:1}
    p.tube([(98,26.8*i,-.44,5.94,6),(99,26.7*i,-.43,6.65,6.65),(102,26.3*i,-.3,6.2,6.34),(105,25.7*i,-.2,6.75,6.94),(106,25.4*i,-.1,5.6,5.9)],arm,7,.26)
    for j in range(9 if i==1 else 4):
        z=99+.71*j
        p.stud((27+.14*j)*i,-6.92,z,.33,arm,3)
p.trim(0,0,97,19.6,15.5,4,trunk,4)
p.trim(0,-.3,150.7,10,9.4,5.4,trunk,7)
p.trim(0,-.3,152.2,10.2,9.54,.83,trunk,4)
with bpy.data.libraries.load(str(R/'Art/Player/Brine/Rigger.blend'),link=False) as (src,dst):
    dst.objects=['SK_Rigger_'+name for name in ['Legs','Boot','Coat','Sleeves','Gloves']]
for ob in dst.objects:
    S.collection.objects.link(ob)
    ob.hide_render=False;ob.hide_set(False);ob.parent=rig
    for mod in ob.modifiers:
        if mod.type=='ARMATURE':mod.object=rig
    if ob.data.shape_keys:ob.data.shape_keys.animation_data_clear()
twill=bpy.data.objects['SK_Rigger_Legs'].data.materials[0]
apron=p.make(rig,'SK_Oilskin',twill)
S.render.fps=30
S.frame_start=1;S.frame_end=361
metadata={'SK_Oilskin':output('SK_Oilskin',apron),'SK_Orso':output('SK_Orso',face)}
# Five gestures share the same resting posture. Use a separate animation
# file so that the body and the modular garments need only one evaluation.
S.frame_end=451
bones=rig.pose.bones
def turn(name,q):
    bone=bones[name]
    rest=bone.bone.matrix_local.to_quaternion()
    bone.rotation_quaternion=rest.inverted()@q@rest
    bone.keyframe_insert('rotation_quaternion')
def rot(axis,deg):return Quaternion({'X':(1,0,0),'Y':(0,1,0),'Z':(0,0,1)}[axis],math.radians(deg))
# The face rides in the reel as morph curves on Brine's 38 controls.
morph=mesh.shape_keys.key_blocks
assert {'LidL','LidR','BrowL','BrowR','Smile','CheekL','CheekR','Jaw','Press','ChinRaise'}<=set(morph.keys()),morph.keys()
for frame in range(451):
    S.frame_set(frame+1)
    action=frame//90%5;t=frame%90/90
    a=ease(t,0,.36)*ease(t,.99,.65)
    wave=sin((t-.36)*pi*5)*a
    yaw=[-11,4,5,2,18][action]*a
    pitch=7+[10,13,14,-5,8][action]*a
    body=rot('Z',yaw)@rot('X',pitch)
    turn('spine',body)
    turn('neck',rot('X',10+[6,7,-10,-14,8][action]*a))
    turn('head',rot('Z',-yaw*.52)@rot('X',-4+(6*wave if action==3 else wave*1.9)))
    # One blink in every action, about three seconds apart through the reel. The
    # greeting raises the brows into a smile with the mouth open; serving moves
    # the jaw and lips a little.
    blink=max(math.exp(-((frame-c)/2.6)**2) for c in (45,137,228,318,409))
    greet=a if action==3 else 0.
    serve=a if action==2 else 0.
    for k,w in dict(LidL=.06+.94*blink,LidR=.07+.93*blink,BrowL=.42*greet,BrowR=.36*greet,Smile=.55*greet,
                    CheekL=.3*greet,CheekR=.26*greet,Jaw=greet*(.16+.06*max(0,wave))+serve*(.07+.05*wave),
                    Press=.18*serve,ChinRaise=.12*serve).items():
        morph[k].value=w
        morph[k].keyframe_insert('value')
    for i,s in [(-1,'_L'),(1,'_R')]:
        # Two-link analytic reach. Elbows pivot laterally as wrists converge.
        u,l,h=['upper'+s,'lower'+s,'hand'+s]
        origin=Vector((0,0,103))
        def bind(k):return bones[k].bone.head_local
        shoulder=origin+body@(bind(u)-origin)
        goal=Vector((i*29,-18,101))
        target=[(i*13-12,-30,102+3*wave),(i*(10+5*wave),-34,94+3*wave),
                (i*12,-45,105),(i*26,-27,128 if i==1 else 97),(i*13+10*wave,-33,95)][action]
        goal=goal.lerp(Vector(target),a)
        line=goal-shoulder;v=line.normalized()
        upper=bind(l)-bind(u);lower=bind(h)-bind(l)
        d=min(line.length,upper.length+lower.length-.5)
        along=(upper.length**2-lower.length**2+d*d)/(2*d)
        pole=Vector((i*.65,.55,-1))
        elbow=along*v+(pole-v*v.dot(pole)).normalized()*math.sqrt(max(0,upper.length**2-along**2))
        qu=upper.rotation_difference(elbow)
        ql=lower.rotation_difference(v*d-elbow)
        turn(u,body.inverted()@qu);turn(l,qu.inverted()@ql)
        grip=rot('Z',-i*(9+14*a))@rot('X',-55-15*a-(33*a if action==3 and i==1 else 0))
        turn(h,ql.inverted()@grip)
        for j in range(5):
            for n in range(3):
                flex=9+j*2+a*([17,12,6,-8,11][action]+4*wave)
                turn(f'digit{j}_{n}'+s,rot('Y',i*flex*(.36 if j==0 else 1)))
S.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Orso.blend'),compress=True)
metadata['A_Counter']=output('A_Counter',face,True)
(D/'cuts.json').write_text(json.dumps(metadata,indent=2))
print('MOTH_READY',metadata)
