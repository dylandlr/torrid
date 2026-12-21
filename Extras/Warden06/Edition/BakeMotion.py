"""Warden 06 | animation adapter for Blender 5.3
Run one copy with --factory-startup --disable-autoexec --background.
Example: blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P BakeMotion.py -- --example
For custom control actions use -- MyTake.blend NameOfTake, with that action active and the timeline range set.
Output goes into Takes beside this file. Originals are never saved over.
"""
import math, json, re, sys
from math import radians as rad
from pathlib import Path
from mathutils import Matrix, Quaternion as Q, Vector as V
import bpy
folder=Path(__file__).resolve().parent
takes=folder/'Takes'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if not args:raise RuntimeError('Pass -- --example or -- YourControlRig.blend NameOfTake')
example=args[0]=='--example'
source=folder/'Warden06_IK.blend' if example else Path(args[0]).resolve(strict=True)
name='Signal' if example else args[1]
if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,32}',name): raise ValueError('Use a short name with simple letters, numbers or underscores.')
takes.mkdir(exist_ok=True)
fb=takes/('A_'+name+'.fbx')
preview=takes/('Warden06_'+name+'.blend')
if example and source.resolve()==preview.resolve():raise RuntimeError('Keep your own .blend separate from the example.')
for f in [fb,takes/('A_'+name+'.json')]+([preview] if example else []):
    if f.exists() and '--replace' not in args:raise FileExistsError(f)
def opened(f):
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    bpy.context.preferences.filepaths.save_version=0
    return bpy.context.scene,bpy.data.objects['Armature']
sc,r=opened(source)
assert (sc.render.fps,sc.render.fps_base)==(60,1.),'Set 60 fps to match the delivery rig.'
assert 'CTL_plant' in r.pose.bones,'Use a control file to bake.'
def sync(f):
    sc.frame_set(f)
    r.update_tag(refresh={'OBJECT'})
    bpy.context.view_layer.update()
pb=r.pose.bones
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
if example:
    sc.frame_start,sc.frame_end=1,157
    # The driver waves a tram through the open gates. Lead with the eyes,
    # compress the bellows, make a positive two-finger dispatch signal.
    # Frame, rise, pointing, eyes, lower, return, fingers, purge, gauge
    keys=[(1,0,0,0,0,0,0,0,0),
          (14,.02,0,.7,.38,0,.11,0,.18),
          (25,.19,0,1,.93,0,.38,.07,.48),
          (39,.77,.18,.92,.81,0,.69,.23,.63),
          (49,1,1,.69,.52,0,.88,.71,.92),
          (56,.98,.97,.54,.45,0,.93,1,.47),
          (70,1,.99,.61,.58,.4,.94,.27,.32),
          (83,1,1,.73,.57,1,.89,0,.19),
          (94,.94,.83,.7,.66,.93,.81,0,.23),
          (113,.66,.26,.33,1,.56,.52,0,.17),
          (132,.15,0,-.09,.45,.14,.31,0,.11),
          (146,.01,0,-.04,.08,.03,.07,0,.02),
          (157,0,0,0,0,0,0,0,0)]
    for f,h,point,look,dip,ret,g,purge,pressure in keys:
        def frame(n,delta=(0,0,0),rot=(0,0,0),**values):
            b=pb['CTL_'+n]
            rest=b.bone.matrix_local.to_quaternion()
            if not all(b.lock_location):
                b.location=rest.inverted()@V(delta)
                b.keyframe_insert('location',frame=f,group=b.name)
            if not all(b.lock_rotation):
                b.rotation_mode='XYZ'
                q=Q(Z,rad(rot[2]))@Q(X,rad(rot[0]))@Q(Y,rad(rot[1]))
                b.rotation_euler=(rest.inverted()@q@rest).to_euler('XYZ',b.rotation_euler)
                b.keyframe_insert('rotation_euler',frame=f,group=b.name)
            for k,v in values.items():
                assert k in b
                b[k]=float(v)
                b.keyframe_insert('["'+k+'"]',frame=f,group=b.name)
        frame('waist',(-2.1*dip,0,-5.2*dip),(0,0,-3*h))
        frame('cuirass',rot=(3*dip,1.6*h,-6*h))
        frame('bellows',rot=(1.6*dip,0,0))
        frame('sallet',rot=(-4.5*look+2*ret,0,13*look+8*ret))
        frame('yoke_l',rot=(0,-3*point,-4*h))
        frame('elbow_l',(27*h,8*h,-19*h))
        frame('hand_l',(-10*h-12*point+17*ret,-31*h-15*point+3*ret,44*h+6*point+3*ret),
             (-75*h-17*point,4*h,12*ret-11*point),Grip=g,Index=-.99*point,Middle=-.91*point,Ring=.15*point,Little=.14*point,Thumb=-.14*h)
        frame('hand_r',(1.9*dip,5*h,-3.4*dip),(-6*dip,-3*h,3*look),Grip=g*.57)
        frame('plant',Turns=4*(f-1)/156,Pressure=pressure,Purge=purge)
    r.animation_data.action.name='Wave through'
    for ly in r.animation_data.action.layers:
        for strip in ly.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for v in fc.keyframe_points:
                        if 'Turns' in fc.data_path:v.interpolation='LINEAR'
                        else:v.handle_left_type='AUTO_CLAMPED';v.handle_right_type='AUTO_CLAMPED'
    sync(56)
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            space=a.spaces.active
            space.shading.color_type='TEXTURE'
            space.overlay.show_overlays=False; space.clip_start=.5
            reg=space.region_3d
            reg.view_location=(0,0,117);reg.view_distance=429
            reg.view_rotation=(V((0,0,117))-V((245,-532,171))).to_track_quat('-Z','Y')
    sc.render.filepath='//Preview/'
    bpy.ops.wm.save_as_mainfile(filepath=str(preview),compress=True,relative_remap=True)
    sc,r=opened(preview);pb=r.pose.bones
    if '--proof' in args:
        for f in [25,39,56,83,111]:
            sync(f)
            sc.render.resolution_x=638;sc.render.resolution_y=743;sc.render.resolution_percentage=100
            sc.render.filepath=str(folder.parent/'Review'/f'10_Signal_{f}.png')
            sc.cycles.samples=7
            bpy.ops.render.render(write_still=True)
        print('BK06 demo proofed')
count=sc.frame_end-sc.frame_start+1
assert 2 <= count <= 7200
names=[b.name for b in r.data.bones if b.use_deform]
assert len(names)==61
# Store world-space poses before removing the IK rig from memory. Never export the controllers.
records=[]
max_target=0
stroke=[float('inf'),0]
for f in range(sc.frame_start,sc.frame_end+1):
    sync(f)
    assert all(driver.driver.is_valid for driver in r.animation_data.drivers)
    row={k:pb[k].matrix.copy() for k in names}
    records.append(row)
    for side in ['_l','_r']:
        for k in ['foot','hand']:
            max_target=max(max_target,(pb[k+side].head-pb['CTL_'+k+side].head).length)
        span=(pb['cylinder'+side].head-pb['plunger'+side].head).length
        stroke[0]=min(stroke[0],span);stroke[1]=max(stroke[1],span)
print('BK06 sampled',count,'target cm',max_target,'ram travel',stroke,flush=True)
if stroke[0] < 24.89 or stroke[1]>50.12:raise ValueError('Pose exceeds mechanical stroke. Adjust knee or hip.')
if max_target>.1:raise ValueError('Target more than 1 mm outside travel. Bring hand or foot nearer.')
sc,r=opened(folder/'Warden06.blend')
assert set(pb.name for pb in r.pose.bones)==set(names)
assert r.scale==V((1,1,1))
sc.frame_start=1;sc.frame_end=count
r.animation_data_clear()
r.animation_data_create()
a=bpy.data.actions.new('A_'+name)
r.animation_data.action=a
prior={}
def getlocal(b):
    p=b.parent
    return p.matrix_local.inverted()@b.matrix_local if p else b.matrix_local
restInv={b.name:getlocal(b).inverted() for b in r.data.bones}
max_scale=0
for n,row in enumerate(records,1):
    for b in r.pose.bones:
        k=b.name
        rel=row[b.parent.name].inverted()@row[k] if b.parent else row[k]
        delta=restInv[k]@rel
        loc,q,scale=delta.decompose()
        max_scale=max(max_scale,max(abs(x-1) for x in scale))
        b.rotation_mode='QUATERNION'
        if k in prior and q.dot(prior[k])<0:q.negate()
        prior[k]=q.copy()
        b.rotation_quaternion=q
        b.keyframe_insert('rotation_quaternion',frame=n,group=k)
        b.location=loc if k in ('pelvis','root') else (0,0,0)
        if k in ('pelvis','root'):b.keyframe_insert('location',frame=n,group=k)
assert max_scale<.001
r.data.pose_position='POSE'
worst=0;rot=0;peak=''
for n,row in enumerate(records,1):
    sync(n)
    for k,m in row.items():
        m2=r.pose.bones[k].matrix
        err=(m2.translation-m.translation).length
        if err>worst:worst=err;peak=k
        rot=max(rot,max(abs(r0[i]-r1[i]) for r0,r1 in zip(m.to_3x3(),m2.to_3x3()) for i in range(3)))
print('BK06 FK reconstruction',worst,peak,rot,flush=True)
assert worst<.005 and rot<.001
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=r;r.select_set(True)
bpy.ops.export_scene.fbx(filepath=str(fb),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,
    use_armature_deform_only=True,armature_nodetype='NULL',bake_anim=True,bake_anim_use_all_bones=True,
    bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,
    bake_anim_step=1.,bake_anim_simplify_factor=0.)
sys.path.insert(0,str(folder))
from Precision import portable_fbx
body,table=portable_fbx(fb.read_bytes())
assert not table['maps']
fb.write_bytes(body)
data=dict(action=name,samples=count,seconds=(count-1)/60,fps=60,bind_bones=len(names),max_ik_target_cm=max_target,
          ram_range_cm=stroke,fk_max_pos_cm=worst,worst_pivot=peak,fk_max_basis_unit=rot,max_scale_error=max_scale)
assert fb.is_file() and fb.stat().st_size>8000
fb.with_suffix('.json').write_text(json.dumps(data,indent=2))
print('BK06_BAKE_OK',data)
