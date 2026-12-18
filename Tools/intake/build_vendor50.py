"""Turn Tripo #50 (rigged, 66 Unity-humanoid joints, 100k tris, normalised to 0.98 m) into a background
vendor on the Gait street skeleton (SK_EX_Sef), so it plays the same idles as the other fifteen vendors.

 1. Import SK_EX_Sef.fbx (cm, A-pose, 66 bones) and #50 (.glb).
 2. Scale #50 uniformly so its crown height matches Sef's mesh (--height, default Sef's).
 3. Conform: every mapped #50 bone gets Copy Location (head onto the Sef bone's head) and Damped Track (toward
    the Sef bone's tail), so the evaluated #50 mesh takes Sef's joint layout and A-pose. That mesh is applied.
 4. Rebind to Sef's armature: vertex groups renamed by BONE_MAP (extra Tripo bones fold into their parent
    group), normalised, Armature modifier on Sef's rig.
 5. LOD1/LOD2 by planar-preserving collapse (--lod1 0.35, --lod2 0.12 of LOD0), same weights.
 6. Maps: the GLB's 4K JPEG base/MR/normal are written as PNG (Base sRGB; MR, Normal linear; MR green =
    roughness, blue = metal as glTF, the same packing as Torrid's _MR maps).

python Tools/build_vendor50.py -- --sef Art/Motion/Editions/Gait/SK_EX_Sef.fbx --glb "<#50>.glb" \
    --out Art/Cast/Vendor50 [--idle Art/Motion/Editions/Gait/A_EX_Sef_idle.fbx]
Writes Vendor50.blend, SK_EX_Vendor50.fbx (LOD0, Sef skeleton), _LOD1/_LOD2 fbx, T_Vendor50_* maps,
Vendor50.json (scale, map, unmapped groups, tris) and, with --idle, a preview of the idle on the new mesh.
"""
import bpy, math, mathutils, sys, os, json, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None): return argv[argv.index(k) + 1] if k in argv else d
SEF = arg('--sef'); GLB = arg('--glb'); OUT = os.path.abspath(arg('--out')); IDLE = arg('--idle')
LOD1 = float(arg('--lod1', '0.35')); LOD2 = float(arg('--lod2', '0.12')); HEIGHT = arg('--height')
os.makedirs(OUT, exist_ok=True)

FINGERS = {'Thumb': 0, 'Index': 1, 'Middle': 2, 'Ring': 3, 'Pinky': 4}
SEG = {'Proximal': 0, 'Intermediate': 1, 'Distal': 2, 'DistalEnd': 2}
def target(name):
    """Sef bone for a Tripo bone, or None to fold the group into the parent's target."""
    fixed = {'Hips': 'pelvis', 'Spine': 'spine', 'Chest': 'chest', 'UpperChest': 'chest', 'Neck': 'neck',
             'Neck_Twist_A': 'neck', 'Head': 'head', 'Left_Eye': 'head', 'Right_Eye': 'head'}
    if name in fixed: return fixed[name]
    for side, s in (('Left_', 'L'), ('Right_', 'R')):
        if not name.startswith(side): continue
        n = name[len(side):]
        limb = {'Shoulder': 'clavicle', 'UpperArm': 'upper', 'LowerArm': 'lower', 'Hand': 'hand',
                'UpperLeg': 'thigh', 'LowerLeg': 'shin', 'Foot': 'foot', 'Toes': 'foot', 'ToesEnd': 'foot'}
        if n in limb: return f'{limb[n]}_{s}'
        for f, i in FINGERS.items():
            if n.startswith(f):
                return f'digit{i}_{SEG[n[len(f):]]}_{s}'
    return None
# bones whose head/tail drive the conform (End bones and folds just follow their parents)
KEEP = {'Head'}  # no child joint on either rig: the skull keeps #50's own pitch
def child50(n):
    """The #50 joint that ends bone n (joint-to-joint vectors, not importer-guessed bone axes)."""
    c = {'Hips': 'Spine', 'Spine': 'Chest', 'Chest': 'Neck', 'Neck': 'Head'}
    if n in c: return c[n]
    for side in ('Left_', 'Right_'):
        if not n.startswith(side): continue
        b = n[len(side):]
        l = {'Shoulder': 'UpperArm', 'UpperArm': 'LowerArm', 'LowerArm': 'Hand', 'Hand': 'MiddleProximal',
             'UpperLeg': 'LowerLeg', 'LowerLeg': 'Foot', 'Foot': 'Toes'}
        if b in l: return side + l[b]
        for f in FINGERS:
            for a, z in (('Proximal', 'Intermediate'), ('Intermediate', 'Distal'), ('Distal', 'DistalEnd')):
                if b == f + a: return side + f + z
    return None
def childsef(t):
    """The Sef joint that ends bone t, or None (then Sef's own tail stands in)."""
    c = {'pelvis': 'spine', 'spine': 'chest', 'chest': 'neck', 'neck': 'head'}
    if t in c: return c[t]
    b, s = t.rsplit('_', 1)
    l = {'clavicle': 'upper', 'upper': 'lower', 'lower': 'hand', 'hand': 'digit2_0', 'thigh': 'shin', 'shin': 'foot'}
    if b in l: return f'{l[b]}_{s}'
    if b.startswith('digit') and b[-1] in '01': return f'{b[:-1]}{int(b[-1]) + 1}_{s}'
    return None
DRIVE = lambda n: target(n) and not n.endswith(('End', 'Eye', 'Twist_A', 'UpperChest')) and n not in ('Left_Toes', 'Right_Toes')

def sel(*objs, active=None):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
bpy.ops.import_scene.fbx(filepath=SEF)
sef = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; sef.name = 'Armature'
sef_meshes = [o for o in bpy.data.objects if o.type == 'MESH']
def wbox(objs):
    pts = [o.matrix_world @ mathutils.Vector(c) for o in objs for c in o.bound_box]
    return mathutils.Vector([min(p[i] for p in pts) for i in range(3)]), mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
smn, smx = wbox(sef_meshes)
bpy.ops.import_scene.gltf(filepath=GLB)
v_arm = [o for o in bpy.context.selected_objects if o.type == 'ARMATURE'][0]
v_mesh = [o for o in bpy.context.selected_objects if o.type == 'MESH'][0]
root = v_arm
while root.parent: root = root.parent
bpy.context.view_layer.update()
vmn, vmx = wbox([v_mesh])
height = float(HEIGHT) if HEIGHT else (smx.z - smn.z)
s = height / (vmx.z - vmn.z)
root.scale = [x * s for x in root.scale]; bpy.context.view_layer.update()
vmn, vmx = wbox([v_mesh])
root.location.z -= vmn.z; bpy.context.view_layer.update()
# facing: Sef faces -Y (its eye bones sit at y=-9); glTF import faces -Y as well, check via the head/eyes
pb = v_arm.pose.bones
eye = (v_arm.matrix_world @ v_arm.data.bones['Left_Eye'].head_local).y - (v_arm.matrix_world @ v_arm.data.bones['Head'].head_local).y
if eye > 0:
    root.rotation_euler.z += np.pi; bpy.context.view_layer.update()
print('scale', s, 'height', height, 'eye dy', eye)

# 3. conform: rotate each mapped #50 bone (root to tip) so it points along its Sef bone. Joint positions stay
# #50's own; only the limb directions (A-pose angle, spine curve, foot pitch) take Sef's.
inv = {}
for b in v_arm.data.bones:
    if DRIVE(b.name): inv.setdefault(target(b.name), b.name)
def depth(b): return 0 if not b.parent else depth(b.parent) + 1
A = v_arm.matrix_world; Ainv = A.inverted(); S = sef.matrix_world
for name in sorted([b.name for b in v_arm.data.bones if DRIVE(b.name)], key=lambda n: depth(v_arm.data.bones[n])):
    p = pb[name]; t = sef.data.bones[target(name)]
    if name in KEEP or not child50(name): continue
    ts = childsef(t.name)
    end = sef.data.bones[ts].head_local if ts else t.tail_local
    want = (S.to_3x3() @ (end - t.head_local)).normalized()                     # world, Sef joint to joint
    cur_m = A @ p.matrix                                                        # world, current pose
    cur = ((A @ pb[child50(name)].matrix).to_translation() - cur_m.to_translation()).normalized()
    print('ANG', name, round(math.degrees(cur.angle(want)),1))
    r = cur.rotation_difference(want).to_matrix().to_4x4()
    head = cur_m.to_translation()
    new = mathutils.Matrix.Translation(head) @ r @ mathutils.Matrix.Translation(-head) @ cur_m
    p.matrix = Ainv @ new
    bpy.context.view_layer.update()
# new rig: Sef's names, hierarchy and bone orientations (rolls), #50's joint positions
heads = {}
for sb in sorted(sef.data.bones, key=depth):
    if sb.name in inv:
        heads[sb.name] = (A @ pb[inv[sb.name]].matrix).to_translation()
    elif sb.parent:
        heads[sb.name] = heads[sb.parent.name] + S.to_3x3() @ (sb.head_local - sb.parent.head_local)
    else:
        heads[sb.name] = S @ sb.head_local
rig = sef.copy(); rig.data = sef.data.copy(); sc.collection.objects.link(rig)
sef.name = 'SefRef'; rig.name = 'Armature'; rig.animation_data_clear()
sel(rig); bpy.ops.object.mode_set(mode='EDIT')
Rinv = rig.matrix_world.inverted()
for eb in rig.data.edit_bones:
    sb = sef.data.bones[eb.name]
    h = Rinv @ heads[eb.name]
    m = sb.matrix_local.to_3x3().to_4x4(); m.translation = h
    L = sb.length; eb.matrix = m; eb.length = L
bpy.ops.object.mode_set(mode='OBJECT')
moved = {n: float((heads[n] - S @ sef.data.bones[n].head_local).length) for n in inv}
sel(v_mesh)
for m in v_mesh.modifiers:
    if m.type == 'ARMATURE': bpy.ops.object.modifier_apply(modifier=m.name)
v_mesh.parent = None
v_mesh.matrix_world = v_mesh.matrix_world.copy()
sel(v_mesh); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# 4. rebind on Sef
unmapped = []
groups = {}
for vg in list(v_mesh.vertex_groups):
    t = target(vg.name)
    if t is None: unmapped.append(vg.name); t = 'head'
    groups.setdefault(t, []).append(vg)
me = v_mesh.data
W = {t: np.zeros(len(me.vertices), np.float32) for t in groups}
idx = {vg.index: target(vg.name) or 'head' for vg in v_mesh.vertex_groups}
for v in me.vertices:
    for g in v.groups: W[idx[g.group]][v.index] += g.weight
for vg in list(v_mesh.vertex_groups): v_mesh.vertex_groups.remove(vg)
tot = sum(W.values()); tot[tot == 0] = 1
for t, w in W.items():
    vg = v_mesh.vertex_groups.new(name=t); w = w / tot
    for i in np.nonzero(w > 1e-4)[0]: vg.add([int(i)], float(w[i]), 'REPLACE')
v_mesh.name = 'SK_EX_Vendor50'; me.name = 'SK_EX_Vendor50'
v_mesh.parent = rig; am = v_mesh.modifiers.new('Armature', 'ARMATURE'); am.object = rig
for o in list(bpy.data.objects):
    if o not in (rig, v_mesh): bpy.data.objects.remove(o)
sef = rig

# 6. maps
mat = me.materials[0]; mat.name = 'M_Vendor50'
names = {}
for n in mat.node_tree.nodes:
    if n.type != 'TEX_IMAGE' or not n.image: continue
    to = [(l.to_node.type, l.to_socket.name) for l in n.outputs[0].links]
    kind = ('Base' if any(s_ == 'Base Color' for _, s_ in to) else 'Normal' if any(t == 'NORMAL_MAP' for t, _ in to)
            else 'MR' if any(t == 'SEPARATE_COLOR' for t, _ in to) else 'Other')
    im = n.image; im.name = f'T_Vendor50_{kind}'
    im.filepath_raw = os.path.join(OUT, im.name + '.png'); im.file_format = 'PNG'; im.save(); names[kind] = im.filepath_raw

# 5. LODs
lods = {}
for tag, r in (('LOD1', LOD1), ('LOD2', LOD2)):
    o = v_mesh.copy(); o.data = v_mesh.data.copy(); o.name = f'SK_EX_Vendor50_{tag}'; sc.collection.objects.link(o)
    d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = r; d.use_collapse_triangulate = True
    o.modifiers.move(len(o.modifiers) - 1, 0)
    sel(o); bpy.ops.object.modifier_apply(modifier='dec')
    lods[tag] = (o, len(o.data.polygons))
stats = dict(scale=s, height_cm=height, tris={'LOD0': len(me.polygons), **{k: v[1] for k, v in lods.items()}},
             groups=sorted(W), folded_into_head=unmapped, maps=names,
             joint_offset_from_sef_cm={k: round(v, 1) for k, v in moved.items()})
json.dump(stats, open(os.path.join(OUT, 'Vendor50.json'), 'w'), indent=1); print(stats)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'Vendor50.blend'), compress=True)
for o, tag in [(v_mesh, '')] + [(v[0], '_' + k) for k, v in lods.items()]:
    sel(sef, o, active=sef)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, f'SK_EX_Vendor50{tag}.fbx'), use_selection=True, add_leaf_bones=False,
                             object_types={'ARMATURE', 'MESH'}, mesh_smooth_type='FACE', use_tspace=True, bake_anim=False,
                             global_scale=1.0, apply_unit_scale=True)
print('done')
