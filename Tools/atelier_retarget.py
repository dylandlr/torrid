"""Retarget Atelier hand performance onto a player edition's 64-bone rig.

The Atelier edition (Art/Motion/Editions/Atelier/*_Performance.blend) animates the 61-bone Cast
skeleton (cast_rig.py). Player rigs (player_body.py) share its names for the arm chain and the
fingers (clavicle_X, upper_X, lower_X, hand_X, digit<f>_<k>_X, X in L/R) and add metacarpals
(meta_*), toes, patellae and coat flaps, so a name match covers every bone the hands need and the
extras stay at rest. Rest poses differ (the player's fingers are placed by player_body.wrist from
the owner's hand asset), so rotations are moved rest-relative in armature space:

    R_target = F^-1 . R_source_anim . R_source_rest^-1 . R_target_rest

F is the source's own delta from rest of the chain's anchor (the parent of hand_X, or of clavicle_X
for `--chain arm`), so the clip carries the hand relative to its forearm and not the performer's
forearm swing: layered over a body clip, the hand follows whatever forearm the body clip supplies.

Finger joints are copied parent-relative instead (`--fingers local`, the default): the Cast rest pose
already holds the relaxed curl (11-15 degrees at the knuckles) where the player rest is straight, so a
delta from rest would drop it and the player hand would play flat. Bone rolls of the two rigs agree on
the digits to within that curl; the thumb root (digit0_0, 59 degrees apart, placed from the owner's
hand) and the hand bone keep the delta transfer. `--fingers delta` restores the old behaviour.

Translations are not copied: each bone keeps the target's own rest offsets, so finger lengths and
the knuckle line of the player hand survive. Only the hand chain is keyed (`--chain hand`, default:
hand_X and every digit) or the whole arm (`--chain arm`: adds clavicle, upper and lower), so the
clip layers over the player's body clips instead of replacing them.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/atelier_retarget.py -- \
    --source Art/Motion/Editions/Atelier/Sef_Performance.blend --target Art/Player/Oakum/Rigger.blend \
    --out Art/Player/Oakum/A_Rigger_Atelier_Sef.fbx [--chain hand|arm] [--take ACTION] [--fingers local|delta]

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

def transfer(src_anim,src_rest,tgt_rest,anchor=None):
    """Rest-relative rotation transfer for (...,3,3) armature-space rotations. `anchor` is the source
    anchor's delta from rest (F above); its motion is taken out so the chain is relative to it."""
    out=src_anim@np.swapaxes(src_rest,-1,-2)@tgt_rest
    return out if anchor is None else np.swapaxes(anchor,-1,-2)@out

LOCAL_EXCEPT=('digit0_0_',)
def local_bone(n):
    """Digits whose source pose is copied parent-relative (every digit but the thumb root)."""
    return n.startswith('digit') and not n.startswith(LOCAL_EXCEPT)

def local_transfer(tgt_parent,src_parent_anim,src_anim):
    """Target armature rotation that repeats the source's parent-relative rotation under the target parent."""
    return tgt_parent@np.swapaxes(src_parent_anim,-1,-2)@src_anim

def anchor_of(names,parents,chain='hand'):
    """Per side, the source bone whose motion the keyed chain is made relative to."""
    head='clavicle_' if chain=='arm' else 'hand_'
    return {n[-1]:parents[n] for n in names if n.startswith(head) and SIDE.search(n)}

def _rot(m):
    import numpy as _np
    return _np.array([[m[i][j] for j in range(3)] for i in range(3)])

def run(source,target,out,chain='hand',take=None,fingers='local'):
    import bpy
    from mathutils import Matrix
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    src=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action)
    action=bpy.data.actions[take] if take else src.animation_data.action
    src.animation_data.action=action
    f0,f1=(int(round(x)) for x in action.frame_range)
    take=action.name
    sc=bpy.context.scene
    rest={b.name:_rot(b.matrix_local) for b in src.data.bones}
    parents={b.name:b.parent.name if b.parent else None for b in src.data.bones}
    frames={}
    for f in range(f0,f1+1):
        sc.frame_set(f)
        frames[f]={p.name:_rot(p.matrix) for p in src.pose.bones}
    src_names=set(rest)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    sc=bpy.context.scene      # the source file's scene is gone once the target opens
    tgt=next(o for o in bpy.data.objects if o.type=='ARMATURE')
    mapping,extra_target,extra_source=bone_map(src_names,[b.name for b in tgt.data.bones],chain)
    trest={b.name:_rot(b.matrix_local) for b in tgt.data.bones}
    tparent={b.name:b.parent.name if b.parent else None for b in tgt.data.bones}
    act=bpy.data.actions.new('A_Rigger_Atelier_'+Path(source).stem.split('_')[0])
    tgt.animation_data_create();tgt.animation_data.action=act
    order=[b.name for b in tgt.data.bones if b.name in mapping]   # parents before children
    anchors=anchor_of(order,parents,chain)
    sc.frame_start,sc.frame_end=f0,f1
    for f in range(f0,f1+1):
        sc.frame_set(f)
        cur={}
        for n in order:
            pb=tgt.pose.bones[n]
            a=anchors[n[-1]];P=parents[mapping[n]]
            if fingers=='local' and local_bone(n) and P in cur:
                Q=cur[P]
                if tparent[n]!=P:   # digit*_0 hangs from meta_* (held at rest on the hand) on the player rig
                    Q=Q@trest[P].T@trest[tparent[n]]
                r=local_transfer(Q,frames[f][P],frames[f][mapping[n]])
            else:
                r=transfer(frames[f][mapping[n]],rest[mapping[n]],trest[n],frames[f][a]@rest[a].T)
            cur[n]=r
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
    # The keyed rig as a .blend beside the FBX: re-importing the FBX onto Rigger.blend does not drive its bones
    # (the importer folds the pose into its own bone rest), so captures read this file instead.
    bpy.ops.wm.save_as_mainfile(filepath=str(out.with_suffix('.blend')),compress=True)
    rec=dict(source=str(source),target=str(target),action=take,frames=[f0,f1],chain=chain,fingers=fingers,keyed=order,anchors=anchors,
             target_only=extra_target,source_only=extra_source)
    Path(str(out)+'.json').write_text(json.dumps(rec,indent=2))
    print('ATELIER_RETARGET_OK',json.dumps(dict(keyed=len(order),frames=f1-f0+1)),flush=True)
    return rec

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    opt={args[i].lstrip('-'):args[i+1] for i in range(0,len(args)-1,2)}
    run(ROOT/opt['source'],ROOT/opt['target'],ROOT/opt['out'],opt.get('chain','hand'),opt.get('take'),opt.get('fingers','local'))
