"""Build the canal rigger from the Blender study without controls, reference props, lighting or cameras.
Run Blender in background against Art/HandsRig.blend. Never save this staging scene.
"""
import bpy
import json
import math
import sys
import numpy as np
from pathlib import Path
from mathutils import Vector as V

ROOT=Path(__file__).resolve().parents[1]
import os,re
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
OUT=ROOT/'Art/Player'/edition
assert not (OUT/'Pending.json').exists() and not (OUT/'Verified.json').exists()
S=bpy.context.scene
rig=bpy.data.objects["SK_Vey_FP_PROXY"]
rig.name="Armature"
assert S.unit_settings.scale_length < .01001 and abs(S.unit_settings.scale_length-.01)<1.e-6
assert S.render.fps==60
for n in ("vis_seed","vis_bead"):
    rig.data.bones[n].use_deform=False
rig.data.bones["root"].use_deform=True
slot_ids={0:"Skin",2:"Nail",3:"Selvedge",4:"Leather",5:"Brass",6:"Piping",7:"Scion",8:"Kiln",11:"Cuticle",12:"Edge"}
meshes=[o for o in rig.children if o.type=="MESH" and not o.name.startswith("Prop")]
assert len(meshes)==6

def tighten(o):
    if not o.name.startswith(("Nails","Cuff")):
        return
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(o.data)
    # Convert very small terminal polygons to single weighted poles. A fan of
    # hairline triangles on each rivet gives unstable tangents in the engine.
    tiny=[]
    for face in bm.faces:
        if len(face.verts)<=8:
            continue
        mid=face.calc_center_median()
        if max((v.co-mid).length for v in face.verts)<.12:
            tiny.append((list(face.verts),mid))
    for vs,mid in tiny:
        bmesh.ops.pointmerge(bm,verts=vs,merge_co=mid)
    bmesh.ops.triangulate(bm,faces=bm.faces[:])
    for iteration in range(3):
        small=[face for face in bm.faces if face.calc_area()<.00016]
        if not small:
            break
        selected=[]
        taken=set()
        for face in sorted(small,key=lambda x:x.calc_area()):
            edge=min(face.edges,key=lambda e:e.calc_length())
            if not any(v in taken for v in edge.verts):
                selected.append(edge)
                taken.update(edge.verts)
        bmesh.ops.collapse(bm,edges=selected,uvs=False)
        bmesh.ops.triangulate(bm,faces=bm.faces[:])
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()

def fix_caps(mesh):
    # Preserve cylindrical cloth charts and the top of each ornament. Project
    # flat endcaps and side triangles into a stable local plane where needed.
    uv=mesh.uv_layers[0].data
    for p in mesh.polygons:
        a,b,c=[uv[i].uv.copy() for i in p.loop_indices]
        if abs((b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x))>2.e-7:
            continue
        n=max(range(3),key=lambda j:abs(p.normal[j]))
        for j in p.loop_indices:
            v=mesh.vertices[mesh.loops[j].vertex_index].co
            uv[j].uv=(.5+v[(n+1)%3]/20.,.5+v[(n+2)%3]/20.)

def prep_uv(obj):
    mesh=obj.data
    if len(mesh.uv_layers):
        assert obj.name.startswith("Cuff")
        mesh.uv_layers[0].name="UVMap"
        fix_caps(mesh)
    else:
        # Tiling coordinates for a temporary detail layer. A hero unwrap replaces these.
        dst=mesh.uv_layers.new(name="UVMap")
        verts=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get("co",verts)
        pos=verts.reshape((-1,3))
        corner=np.empty(len(mesh.loops),dtype=np.int32)
        mesh.loops.foreach_get("vertex_index",corner)
        n=np.empty(len(mesh.polygons)*3,dtype=np.float32)
        mesh.polygons.foreach_get("normal",n)
        count=np.empty(len(mesh.polygons),dtype=np.int32)
        mesh.polygons.foreach_get("loop_total",count)
        axis=np.repeat(np.argmax(np.abs(n.reshape((-1,3))),axis=1),count)
        co=np.stack((pos[corner,(axis+1)%3],pos[corner,(axis+2)%3]),axis=1)
        uv=(co*.018+.8).astype(np.float32)
        dst.data.foreach_set("uv",uv.ravel())
    # A project material can use this as its fallback vertex colour in a single pass.
    palette=np.array([mat.diffuse_color[:3] for mat in mesh.materials],dtype=np.float32)
    old=mesh.color_attributes.get("Fold")
    if old is not None:
        rgba=np.empty(len(mesh.vertices)*4,dtype=np.float32)
        old.data.foreach_get("color",rgba)
        col=rgba.reshape((-1,4))
        col[:,:3]*=palette[0]
        mesh.color_attributes.remove(old)
    else:
        col=np.ones((len(mesh.vertices),4),dtype=np.float32)
        uv=mesh.uv_layers[0].data
        for poly in mesh.polygons:
            for j in poly.loop_indices:
                i=mesh.loops[j].vertex_index
                col[i,:3]=palette[poly.material_index]
    attr=mesh.color_attributes.new(name="Base",domain="POINT",type="FLOAT_COLOR")
    attr.data.foreach_set("color",col.ravel())
    mesh.color_attributes.active_color=attr
    mesh.update()


from mathutils import Quaternion as Q
from math import cos,sin,radians as rad,pi,exp
A=rig.data;PB=rig.pose.bones
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
sides=[(-1,'.L'),(1,'.R')]
names=('index','middle','ring','pinky')
W={t:A.bones['hand'+t].head_local.copy() for _,t in sides}
def key(b,attr,f):
    b.keyframe_insert(data_path=attr,frame=f,group=b.name)

def rot(name,q,f):
    b=PB[name]
    b.rotation_mode="QUATERNION"
    rest=A.bones[name].matrix_local.to_quaternion()
    q=rest.inverted()@q@rest
    if q.dot(b.rotation_quaternion)<0:
        q.negate()
    b.rotation_quaternion=q
    key(b,"rotation_quaternion",f)

def target(t,f,p,angles):
    b=PB["ik_wrist"+t]
    b.location=V(p)-W[t]
    key(b,"location",f)
    pitch,roll,yaw=angles
    rot(b.name,Q(Z,rad(yaw))@Q(X,rad(pitch))@Q(Y,rad(roll)),f)

def pose_digits(s,t,f,curl,spread,thumb,delay=0,point=False):
    # Curl is a unit interval. Thumb opposition rotates the basal joint before tip flexion.
    for i,digit in enumerate(names):
        v=(.025 if point and i==0 else curl*(.78,.92,1.025,1.12)[i])
        k=f+delay*(3-i)
        rot("meta_"+digit+t,Q(Y,rad(s*curl*(3,1,-3,-7)[i]))@Q(X,rad(v*(1,2,4,7)[i])),k)
        for j,a in enumerate((61,76,40)):
            u=Q(X,rad((4,3,2)[j]+a*v))
            if j==0:
                u=Q(Z,rad(-s*spread*(8,2,-3,-9)[i]))@u
            # Cancel the modelling fan in the rest pose before applying the performance.
            basis=Q(Z,s*(math.atan((1.4-i)*.024)-math.atan((1.4-i)*.19)))
            u=(u if j==0 else basis@u)@basis.inverted()
            rot(f"{digit}_0{j+1}"+t,u,k+j*abs(delay))
    for j,(elev,turn) in enumerate(((27,43),(2,10),(33,14))):
        bend=Q(X,rad((1,0,1)[j]+elev*thumb))
        rot(f"thumb_0{j+1}"+t,Q(Z,rad(s*(turn*thumb)))@bend,f+(j+1)*abs(delay))

def pose(f,side,data,delay=0,point=False):
    pos,angles,curl,spread,thumb=data
    s,t=sides[side]
    target(t,f,pos,angles)
    pose_digits(s,t,f,curl,spread,thumb,delay,point)

low_l=((-14,31,-22), (8,42,-14), .37,.16,.52)
low_r=((14,31,-22), (8,-42,14), .4,.15,.54)

import hashlib
S.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
rig['scope']='Canal rigger. Wrist targets and elbow poles drive the arm chains. Finger controls are local.'
# Model tendon relief over the moving metacarpals. Preserve contact pads and nail beds.
for o in meshes:
    t=o.name[-2:];s=-1 if t=='.L' else 1
    if o.name.startswith('Skin'):
        for v in o.data.vertices:
            x,y,z=v.co-W[t];x*=s
            if .3<y<9 and z<-.32:
                a=max(0,min(1,(-z-.32)*1.65))*sin(pi*(y-.3)/8.7)
                tendon=sum(exp(-((x-k*(.40+.065*y))/.265)**2) for k in (2.75,.92,-.95,-2.61))
                head=sum(exp(-((x-k)/.66)**2-((y-7.86+.05*x*x)/.70)**2) for k in (2.75,.92,-.95,-2.61))
                v.co.z-=a*(.115*tendon+.24*head-.035)
            if 8.5<y<15 and z<-.29:
                knuckle=min((abs(y-(A.bones[d+'_02'+t].head_local.y-32))+.36*abs(x-s*(A.bones[d+'_02'+t].head_local.x-W[t].x))) for d in names)
                v.co.z-=.045*exp(-(knuckle/.52)**2)
    if o.name.startswith('Cuff'):
        for v in o.data.vertices:
            x,y,z=v.co-W[t]
            if y<-10:
                a=math.atan2(z,x)
                d=.137*sin(4*a+y*.77)+.086*sin(7*a-y*.59)+.091*cos(10*a+.13*y)
                v.co+=V((cos(a),0,sin(a)))*d
    o.data.update()
    tighten(o)
    prep_uv(o)
def join(part,objects):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active
    o.name=o.data.name=part
    for i,n in slot_ids.items():
        old=o.data.materials[i]
        key='M_FP_'+n
        m=bpy.data.materials.get(key) or bpy.data.materials.new(key)
        m.diffuse_color=old.diffuse_color
        o.data.materials[i]=m
    bpy.ops.object.material_slot_remove_unused()
    assert all(1<=len(v.groups)<=4 for v in o.data.vertices)
    return o
sleeves=[o for o in meshes if o.name.startswith('Cuff')]
skin=join('SK_Rigger_Hands',[o for o in meshes if o not in sleeves])
cuff=join('SK_Rigger_Cuffs',sleeves)
bpy.context.view_layer.objects.active=rig
def export(key,ob=None):
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    if ob:ob.select_set(True)
    p=OUT/(key+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(p),check_existing=False,use_selection=True,global_scale=1.,
          apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
          object_types={'ARMATURE','MESH'} if ob else {'ARMATURE'},
          primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,
          use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,
          mesh_smooth_type='FACE',use_triangles=True,prioritize_active_color=True,use_tspace=True,
          colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=not ob,
          bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
          bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    return hashlib.sha256(p.read_bytes()).hexdigest()
record={}
A.pose_position='REST'
for obj in [skin,cuff]:
    record[obj.name]=dict(vertices=len(obj.data.vertices),slots=[m.name for m in obj.data.materials],
                          sha=export(obj.name,obj))
A.pose_position='POSE'
def start(name,frames):
    act=bpy.data.actions.new('A_Rigger_'+name)
    rig.animation_data.action=act;act.use_fake_user=True
    S.frame_start=1;S.frame_end=frames+1
    for b in PB:b.matrix_basis.identity()
    for s,t in sides:
        b=PB['pole_elbow'+t];b.location=V((0,0,0));key(b,'location',1)
    return act
def finish(act):
    S.frame_set(1)
    samples=[]
    for k in range(1,S.frame_end+1):
        S.frame_set(k)
        pts=[]
        for s,t in sides:
            hand=PB['hand'+t]
            assert abs(PB['lowerarm'+t].length-27)<.04
            pts.extend([list(hand.head),list(PB['index_03'+t].tail)])
        samples.append(pts)
    drift=np.linalg.norm(np.diff(np.array(samples),axis=0),axis=2)
    assert np.isfinite(drift).all() and drift.max()<7.,(act.name,drift.max())
    if act.name.split('_')[-1] in ['stride','dash','rest']:
        assert np.max(abs(np.array(samples[0])-np.array(samples[-1])))<.01
    S.frame_set(1)
    record[act.name]=dict(frames=S.frame_end-1,max_delta_cm=float(drift.max()),sha=export(act.name))
for name,N in [('rest',216),('stride',56),('dash',38)]:
    a=start(name,N)
    for i in range(N+1):
        phase=i*2*pi/N
        for j,(s,t) in enumerate(sides):
            # At left heel strike the right arm leads. The wrist trails the elbow.
            v=s*cos(phase-.24);beat=sin(phase*2-.74)
            if name=='rest':
                pos=(s*(17.8+.36*sin(phase)),28+.4*s*cos(phase),-24+.51*sin(phase-.41))
                ang=(6,-s*61,s*7)
                curl=.46+.035*sin(phase+.35*s)
            else:
                fast=name=='dash'
                pos=(s*(17.7-v*2.85),29+(6 if fast else 4.7)*v,-22+(5.65 if fast else 3.7)*v+.61*beat+(3.4 if fast else 0))
                ang=(9+5*s*cos(phase-.57),-s*((83 if fast else 64)+v*5),s*(11-4*v))
                curl=(.69 if fast else .46)+.051*s*cos(phase-.65)
            pose(i+1,j,(pos,ang,curl,.14,.54+.23*curl))
    finish(a)
neutral=((-17.8,28,-24),(6,61,-7),.46,.13,.55)
right=((17.8,28,-24),(6,-61,7),.46,.13,.55)
def arc(name,frames,tracks,marks):
    a=start(name,frames)
    for f,m in marks:a.pose_markers.new(m).frame=f+1
    for side,keys in enumerate(tracks):
        idle=right if side else neutral
        for k,data in [(0,idle)]+keys+[(frames,idle)]:
            pose(k+1,side,data,1 if 7<k<frames-7 else 0)
    finish(a)
arc('examine',174,[
 [(11,((-18,27,-21),(0,65,-13),.59,.1,.62)),
  (26,((-10,32,-11),(10,42,-14),.28,.34,.28)),
  (43,((-7,32,-7),(20,15,-13),.07,.68,.13)),
  (59,((-7,31,-6),(26,9,-12),.18,.46,.27)),
  (76,((-6,30,-5),(14,15,-16),.75,.18,.72)),
  (90,((-6,31,-6),(10,41,-18),.55,.19,.54)),
  (112,((-7,32,-7),(14,128,-21),.13,.48,.25)),
  (130,((-7.7,32,-8),(17,150,-17),.09,.31,.22)),
  (145,((-8,32,-9),(10,118,-12),.27,.23,.34)),
  (158,((-13,31,-14),(8,77,-7),.44,.13,.48))],
 [(47,((19,28,-24),(6,-65,10),.49,.12,.55)),(103,((16,30,-20),(5,-57,12),.43,.15,.41))]],
 [(43,'Study the line'),(76,'Close'),(121,'Turn over')])
arc('reach',46,[
 [(15,((-20,25,-23),(0,63,-15),.48,.13,.56))],
 [(6,((18,26,-22),(3,-86,11),.46,.11,.55)),
  (16,((11,40,-10),(7,-143,12),.075,.37,.2)),
  (22,((10,43,-9),(3,-154,13),.17,.24,.39)),
  (28,((11,40,-10),(5,-147,14),.56,.14,.69)),
  (37,((15,33,-16),(7,-93,11),.58,.15,.64))]],[(22,'Contact'),(28,'Pull')])
rig.animation_data.action=bpy.data.actions['A_Rigger_examine']
S.frame_start=1;S.frame_end=175;S.frame_set(44)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'RiggerHands.blend'),compress=True)
(OUT/'Hands.json').write_text(json.dumps(record,indent=2))
print('RIGGER_HANDS_OK',len(record))
