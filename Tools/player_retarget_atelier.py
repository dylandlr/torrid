"""Retarget Atelier (61-bone Cast) performances onto a player edition's 64-bone skeleton.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/player_retarget_atelier.py -- [Sef_indicate Sef_walk ...]
Reads TORRID_PLAYER (default Oakum). The Cast and player skeletons share names for the trunk, arms and
digits; the player adds meta_* bones between hand and finger roots, patella/flap/toe bones, and lacks
the face bones. For every shared bone the world-space delta from its rest orientation in the source
is applied to the same bone in the player rest frame, frame by frame, so hand and glove gestures carry
over regardless of the differing rest poses. Root travel is copied. Writes A_Rigger_Atelier_<take>.fbx
(armature only) and Atelier.blend beside the edition, and Atelier.json with shas, frame counts and joint sweep checks.
"""
from pathlib import Path
import bpy,json,hashlib,os,re,sys
import numpy as np
from mathutils import Quaternion as Q,Vector as V,Matrix
R=Path(__file__).resolve().parents[1]
edition=os.getenv('TORRID_PLAYER','Oakum')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
D=R/'Art/Player'/edition;SRC=R/'Art/Motion/Editions/Atelier'
takes=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Sef_indicate','Sef_walk','Sef_hurry']
bpy.ops.wm.open_mainfile(filepath=str(D/'Rigger.blend'),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
S=bpy.context.scene;rig=bpy.data.objects['Armature'];A=rig.data
S.render.fps=60
rest={b.name:(rig.matrix_world@b.matrix_local).to_quaternion() for b in A.bones}
def export(name):
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
    p=D/(name+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(p),check_existing=False,use_selection=True,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
        axis_forward='Y',axis_up='Z',object_types={'ARMATURE'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,
        use_armature_deform_only=True,armature_nodetype='NULL',bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    return hashlib.sha256(p.read_bytes()).hexdigest()
report={'source':'Atelier','target_bones':len(A.bones),'takes':{}}
for take in takes:
    fbx=SRC/('A_EX_'+take+'.fbx')
    assert fbx.exists(),fbx
    before=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(fbx),use_anim=True,automatic_bone_orientation=False)
    new=[o for o in bpy.data.objects if o not in before]
    src=[o for o in new if o.type=='ARMATURE'][0]
    bpy.context.view_layer.update()
    src_rest={b.name:(src.matrix_world@b.matrix_local).to_quaternion() for b in src.data.bones}
    shared=[b.name for b in A.bones if b.name in src_rest]
    act=src.animation_data.action
    f0,f1=int(act.frame_range[0]),int(act.frame_range[1])
    N=f1-f0
    out=bpy.data.actions.new('A_Rigger_Atelier_'+take);out.use_fake_user=True
    rig.animation_data_create();rig.animation_data.action=out
    for pb in rig.pose.bones:pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Q();pb.location=V()
    sweep={}
    for f in range(f0,f1+1):
        S.frame_set(f)
        bpy.context.view_layer.update()
        world={}
        # Parent-first order so each bone's parent world pose is final before the child is solved.
        for name in [b.name for b in A.bones]:
            pb=rig.pose.bones[name]
            if name in src_rest:
                sb=src.pose.bones[name]
                delta=(src.matrix_world@sb.matrix).to_quaternion()@src_rest[name].inverted()
                target_world=delta@rest[name]
            else:
                target_world=(world[pb.parent.name]@rest[pb.parent.name].inverted()@rest[name]) if pb.parent else rest[name]
            world[name]=target_world
            parent_world=world[pb.parent.name] if pb.parent else Q()
            local_rest=(rest[pb.parent.name].inverted()@rest[name]) if pb.parent else rest[name]
            # pose = rest_local^-1 * parent_world^-1 * target_world, in the bone's rest-local frame
            pose=local_rest.inverted()@parent_world.inverted()@target_world
            pb.rotation_quaternion=pose.normalized()
            pb.keyframe_insert('rotation_quaternion',frame=f-f0+1)
        root=src.pose.bones['root'];rig.pose.bones['root'].location=(src.matrix_world@root.matrix).to_translation()
        rig.pose.bones['root'].keyframe_insert('location',frame=f-f0+1)
        for name in ('hand_L','digit1_2_L','digit0_2_L','hand_R'):
            sweep.setdefault(name,[]).append(list(rig.matrix_world@rig.pose.bones[name].head))
    S.frame_start=1;S.frame_end=N+1
    sha=export('A_Rigger_Atelier_'+take)
    spans={k:round(float(np.linalg.norm(np.array(v)-np.array(v)[0],axis=1).max()),2) for k,v in sweep.items()}
    assert all(np.isfinite(list(spans.values()))) and max(spans.values())<200,spans
    report['takes'][take]=dict(sha=sha,frames=N+1,shared_bones=len(shared),unmapped=[b.name for b in A.bones if b.name not in src_rest],joint_sweep_cm=spans)
    print('RETARGET',take,json.dumps(report['takes'][take]),flush=True)
    for o in new:bpy.data.objects.remove(o,do_unlink=True)
rig.animation_data.action=bpy.data.actions['A_Rigger_Atelier_'+takes[0]]
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Atelier.blend'),compress=True)  # the edition's Rigger.blend stays as built
(D/'Atelier.json').write_text(json.dumps(report,indent=2))
print('RETARGET_OK',len(report['takes']))
