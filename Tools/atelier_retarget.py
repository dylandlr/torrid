"""Retarget Atelier hand performance onto a player edition's 64-bone rig.

The Atelier edition (Art/Motion/Editions/Atelier/*_Performance.blend) animates the 61-bone Cast
skeleton (cast_rig.py). Player rigs (player_body.py) share its names for the arm chain and the
fingers (clavicle_X, upper_X, lower_X, hand_X, digit<f>_<k>_X, X in L/R) and add metacarpals
(meta_*), toes, patellae and coat flaps, so a name match covers every bone the hands need and the
extras stay at rest. Rest poses differ (the player's fingers are placed by player_body.wrist from
the owner's hand asset), so rotations are moved rest-relative in armature space:

    R_target = R_source_anim . R_source_rest^-1 . R_target_rest

Translations are not copied: each bone keeps the target's own rest offsets, so finger lengths and
the knuckle line of the player hand survive. Only the hand chain is keyed (`--chain hand`, default:
hand_X and every digit) or the whole arm (`--chain arm`: adds clavicle, upper and lower), so the
clip layers over the player's body clips instead of replacing them.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/atelier_retarget.py -- \
    --source Art/Motion/Editions/Atelier/Sef_Performance.blend --target Art/Player/Oakum/Rigger.blend \
    --out Art/Player/Oakum/A_Rigger_Atelier_Sef.fbx [--chain hand|arm] [--take ACTION]

Writes <out> (FBX, deform bones only, like player_body.py) and <out>.json with the bone map, the
unmatched bones on each side and the frame range. Fails if a hand or digit bone of the target has
no source.
"""
import json,re,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
SIDE=re.compile(r'_(L|R)$')

def chain_names(names,chain='hand'):
    """Bones of `names` that the retarget keys: the hand and digits, plus the arm for chain='arm'."""
    arm=('clavicle_','upper_','lower_') if chain=='arm' else ()
    keep=[]
    for n in names:
        if not SIDE.search(n):continue
        if n.startswith(('hand_','digit'))or n.startswith(arm):keep.append(n)
    return keep

def bone_map(source,target,chain='hand'):
    """Name map for the keyed chain; raises if any keyed target bone has no source of the same name."""
    want=chain_names(target,chain)
    missing=[n for n in want if n not in source]
    if missing:raise KeyError('Atelier has no source for '+', '.join(missing))
    return {n:n for n in want},sorted(set(target)-set(source)),sorted(set(source)-set(target))

def transfer(src_anim,src_rest,tgt_rest):
    """Rest-relative rotation transfer for (...,3,3) armature-space rotations."""
    return src_anim@np.swapaxes(src_rest,-1,-2)@tgt_rest

def _rot(m):
    import numpy as _np
    return _np.array([[m[i][j] for j in range(3)] for i in range(3)])

def run(source,target,out,chain='hand',take=None):
    import bpy
    from mathutils import Matrix
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    src=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action)
    action=bpy.data.actions[take] if take else src.animation_data.action
    src.animation_data.action=action
    f0,f1=(int(round(x)) for x in action.frame_range)
    sc=bpy.context.scene
    rest={b.name:_rot(b.matrix_local) for b in src.data.bones}
    frames={}
    for f in range(f0,f1+1):
        sc.frame_set(f)
        frames[f]={p.name:_rot(p.matrix) for p in src.pose.bones}
    src_names=set(rest)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    tgt=next(o for o in bpy.data.objects if o.type=='ARMATURE')
    mapping,extra_target,extra_source=bone_map(src_names,[b.name for b in tgt.data.bones],chain)
    trest={b.name:_rot(b.matrix_local) for b in tgt.data.bones}
    act=bpy.data.actions.new('A_Rigger_Atelier_'+Path(source).stem.split('_')[0])
    tgt.animation_data_create();tgt.animation_data.action=act
    order=[b.name for b in tgt.data.bones if b.name in mapping]   # parents before children
    sc.frame_start,sc.frame_end=f0,f1
    for f in range(f0,f1+1):
        sc.frame_set(f)
        for n in order:
            pb=tgt.pose.bones[n]
            r=transfer(frames[f][mapping[n]],rest[mapping[n]],trest[n])
            m=pb.matrix.copy()
            head=m.translation.copy()
            rm=Matrix([list(r[0]),list(r[1]),list(r[2])]).to_4x4();rm.translation=head
            pb.matrix=rm
            bpy.context.view_layer.update()
            pb.keyframe_insert('rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler',frame=f)
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT');tgt.select_set(True);bpy.context.view_layer.objects.active=tgt
    bpy.ops.export_scene.fbx(filepath=str(out),use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,
        use_armature_deform_only=True,armature_nodetype='NULL',bake_anim=True,bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,primary_bone_axis='Y',secondary_bone_axis='X')
    rec=dict(source=str(source),target=str(target),action=action.name,frames=[f0,f1],chain=chain,keyed=order,
             target_only=extra_target,source_only=extra_source)
    Path(str(out)+'.json').write_text(json.dumps(rec,indent=2))
    print('ATELIER_RETARGET_OK',json.dumps(dict(keyed=len(order),frames=f1-f0+1)),flush=True)
    return rec

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    opt={args[i].lstrip('-'):args[i+1] for i in range(0,len(args)-1,2)}
    run(ROOT/opt['source'],ROOT/opt['target'],ROOT/opt['out'],opt.get('chain','hand'),opt.get('take'))
