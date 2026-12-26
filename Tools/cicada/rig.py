"""One bone for every moving piece, and the clips: fly, and perch and sing.

Bones point along +Y with no roll, so a pose turn is a turn about the insect's own axes.
"""
import json, math
from collections import defaultdict
from pathlib import Path
import bpy
from mathutils import Matrix, Quaternion, Vector as V

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
ATLAS = Path(__file__).resolve().parents[2] / "Docs/Cicada/Model"
UP, DOWN, ARM = 42, 28, 2.2      # the same stroke as flap.py
HEAD = ("eye_L", "eye_R", "eye_glass", "eye_lens", "eye_water", "voice_ring", "pump_rods")
BELLY = ("tank", "sound_chamber", "eardrum", "vents", "gut")
CHEST = ("valve", "steam_pipe", "control_rod", "hip", "hind_socket", "belly_wall", "guide")
MOVING = ("iris", "fold", "rocker", "thigh", "shin", "forewing", "hindwing", "singing_plate", "belly_flap", "muscle", "beak", "pump", "trip_rod", "valve_slide", "back_plate")


def home(label):
    """Which bone carries this object."""
    if label in ("chest", "head", "belly_ring"):
        return "belly" if label == "belly_ring" else label
    if label.startswith(HEAD):
        return "head"
    if label.startswith(MOVING):
        return label
    if label.startswith(BELLY):
        return "belly"
    if label.startswith(CHEST):
        return "chest"
    raise KeyError(label)


def parent(bone):
    if bone == "chest":
        return "root"
    if bone.startswith("shin"):
        return "thigh" + bone[4:]
    if bone.startswith(("iris", "fold", "rocker", "beak", "pump")):
        return "head"
    if bone.startswith(("singing_plate", "belly_flap", "muscle_sing")):
        return "belly"
    return "chest"


def one_skin():
    """Point every solid piece at the shared textures."""
    spots = json.load(open(ATLAS / "atlas.json"))
    big = spots["size"]
    skin, wing = bpy.data.materials.new("M_Cicada"), bpy.data.materials.new("M_CicadaWing")
    art = {k: bpy.data.images.load(str(ATLAS / f"T_Cicada_{k}.jpg")) for k in ("B", "ORM", "N")}
    for m in (skin, wing):
        m.use_nodes = True
        n, l = m.node_tree.nodes, m.node_tree.links
        shade = n["Principled BSDF"]
        t = {}
        for k in art:
            t[k] = n.new("ShaderNodeTexImage"); t[k].image = art[k]
            if k != "B":
                art[k].colorspace_settings.name = "Non-Color"
        split, bump = n.new("ShaderNodeSeparateColor"), n.new("ShaderNodeNormalMap")
        l.new(t["B"].outputs[0], shade.inputs["Base Color"])
        l.new(t["ORM"].outputs[0], split.inputs[0])
        l.new(split.outputs[1], shade.inputs["Roughness"]); l.new(split.outputs[2], shade.inputs["Metallic"])
        l.new(t["N"].outputs[0], bump.inputs["Color"]); l.new(bump.outputs[0], shade.inputs["Normal"])
        if m is wing:
            grey, ramp, both = n.new("ShaderNodeRGBToBW"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeMath")
            both.operation = "MAXIMUM"
            l.new(t["B"].outputs[0], grey.inputs[0]); l.new(grey.outputs[0], ramp.inputs[0])
            for i, v in enumerate((.16, .34, 1, .38)):
                ramp.inputs[i + 1].default_value = v
            l.new(ramp.outputs[0], both.inputs[0]); l.new(split.outputs[2], both.inputs[1]); l.new(both.outputs[0], shade.inputs["Alpha"])
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        me = ob.data
        uv = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        uv.name = "UVMap"
        names = [m.name.replace("M_Cicada_", "") for m in me.materials]
        for f in me.polygons:
            name = names[f.material_index]
            if name not in spots["spot"]:
                continue
            x, y, side = spots["spot"][name]
            for i in f.loop_indices:
                u, v = uv.data[i].uv if name.islower() else (.5, .5)
                assert -.001 <= u <= 1.001 and -.001 <= v <= 1.001, (name, u, v)
                uv.data[i].uv = ((x + u * side) / big, 1 - (y + (1 - v) * side) / big)
        for i, name in enumerate(names):
            if name in spots["spot"]:
                me.materials[i] = wing if name in ("forewing", "hindwing") else skin


def rig(pivots, scale):
    """Join the pieces into one skinned mesh with a skeleton."""
    arm = bpy.data.armatures.new("Cicada")
    bones = bpy.data.objects.new("CicadaRig", arm)
    bpy.context.scene.collection.objects.link(bones)
    pieces = [o for o in bpy.data.objects if o.type == "MESH"]
    where = {"root": (V(), X), "belly": (V((-6, 0, 0)), Y)}
    for o in pieces:
        b = home(o.name)
        if b not in where or b == o.name:
            where[b] = pivots[o.name] if b != "belly" else where[b]
    bpy.context.view_layer.objects.active = bones
    bpy.ops.object.mode_set(mode="EDIT")
    for b, (p, axis) in where.items():
        e = arm.edit_bones.new(b)
        e.head = p
        e.tail = p + (sing_axis(b) if b.startswith("muscle_sing") else Y) * .8
        e.roll = 0
    for b in where:
        if b != "root":
            arm.edit_bones[b].parent = arm.edit_bones[parent(b)]
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in pieces:
        g = o.vertex_groups.new(name=home(o.name))
        g.add(range(len(o.data.vertices)), 1, "REPLACE")
    bpy.ops.object.select_all(action="DESELECT")
    for o in pieces:
        o.select_set(True)
    body = bpy.data.objects["chest"]
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    body.name = body.data.name = "SK_Cicada"
    slots = {}
    for i, m in enumerate(body.data.materials):      # one slot for each material
        slots.setdefault(m.name, i)
    remap = [slots[m.name] for m in body.data.materials]
    for f in body.data.polygons:
        f.material_index = remap[f.material_index]
    keep = sorted(slots.values())
    for f in body.data.polygons:
        f.material_index = keep.index(f.material_index)
    mats = [body.data.materials[i] for i in keep]
    index = [f.material_index for f in body.data.polygons]
    body.data.materials.clear()
    for m in mats:
        body.data.materials.append(m)
    body.data.polygons.foreach_set("material_index", index)
    body.parent = bones
    body.modifiers.new("rig", "ARMATURE").object = bones
    if scale != 1:
        grow = Matrix.Scale(scale, 4)
        body.data.transform(grow); arm.transform(grow)
    for p in bones.pose.bones:
        p.rotation_mode = "QUATERNION"
    print("bones", len(arm.bones), "materials", [m.name for m in mats], "faces", len(body.data.polygons))
    return bones, body, {b: a for b, (p, a) in where.items()}


def sing_axis(b):
    s = 1 if b.endswith("L") else -1
    return V((0, 4.8 * s, 5.8)).normalized()


def soft(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def turn(axis, degrees):
    return Quaternion(V(axis).normalized(), math.radians(degrees))


def side_of(b):
    return 1 if "_L" in b else -1


def drive(pose, lift):
    """Everything in the chest that follows the wings. lift is the wing angle in degrees."""
    drop = ARM * 1.13 * (math.sin(math.radians(lift)) + math.sin(math.radians(DOWN)))      # how far the back plate has gone down
    full = ARM * 1.13 * (math.sin(math.radians(UP)) + math.sin(math.radians(DOWN)))
    pose["back_plate"]["scale"] = (1 + .035 * drop / full, 1, 1.22 - .44 * drop / full)
    up = 1 - drop / 10.6
    for s in "LR":
        pose["muscle_up_" + s]["scale"] = (up ** -.9, up ** -.9, up)
    along = 1 - .16 * (1 - drop / full)
    for n in range(3):
        pose[f"muscle_long_{n}"]["scale"] = (along, along ** -1.1, along ** -1.1)
    pose["trip_rod"]["move"] = (0, 0, -drop)


def legs(pose, tuck):
    """0 stands, 1 is folded for flight."""
    for b in list(pose):
        if b.startswith("thigh"):
            s = side_of(b)
            back = {"front": 38, "mid": -30, "back": -28}[b.split("_")[1]]
            pose[b]["turn"] = turn(Z, back * s * tuck) @ turn(X, -16 * s * tuck)
            pose["shin" + b[5:]]["bend"] = 46 * tuck


def fly(pose, t):
    """One wing beat; t runs 0 to 1. The downstroke is a little longer than the upstroke."""
    ph = t / .55 * .5 if t < .55 else .5 + (t - .55) / .45 * .5
    lift = (UP - DOWN) / 2 + (UP + DOWN) / 2 * math.cos(2 * math.pi * ph)
    twist = math.sin(2 * math.pi * ph)      # leading edge down while the wing comes down
    for s in ("L", "R"):
        k = 1 if s == "L" else -1
        sweep = 7 * math.cos(2 * math.pi * ph)
        pose["forewing_" + s]["turn"] = turn(X, k * lift) @ turn(Z, -k * sweep) @ turn(Y, 17 * twist)
        late = (UP - DOWN) / 2 + (UP + DOWN) / 2 * math.cos(2 * math.pi * ph - .16)
        pose["hindwing_" + s]["turn"] = turn(X, k * late) @ turn(Z, -k * sweep) @ turn(Y, 21 * math.sin(2 * math.pi * ph - .25))
    drive(pose, lift)
    pose["valve_slide"]["move"] = (.55 * math.tanh(4 * math.sin(2 * math.pi * ph)), 0, 0)
    legs(pose, 1)
    pose["beak"]["turn"] = turn(Y, 3)      # any further back and it would cross the throat ring
    pose["root"]["move"] = (0, 0, .55 * math.cos(2 * math.pi * ph + .9))
    pose["belly"]["turn"] = turn(Y, 1.6 * math.sin(2 * math.pi * ph))
    pose["pump"]["scale"] = (1, 1, 1)
    iris(pose, 0)


def iris(pose, shut):
    for b in pose:
        if b.startswith("iris"):
            pose[b]["spin"] = -20 * shut * (1 if "_L_" in b else 1)


def sing(pose, t):
    """Standing on a pipe with its wings folded, drinking and singing; t runs 0 to 1."""
    w = 2 * math.pi * t
    for s in ("L", "R"):
        k = 1 if s == "L" else -1
        pose["forewing_" + s]["turn"] = turn(Z, k * 68) @ turn(Y, 0) @ turn(X, 0)
        pose["forewing_" + s]["turn"] = turn(X, -k * 24) @ turn(Z, k * 70)
        pose["hindwing_" + s]["turn"] = turn(X, -k * 20) @ turn(Z, k * 60)
        click = max(0, math.sin(8 * w + (0 if s == "L" else .5)))
        pose["singing_plate_" + s]["scale"] = (1, 1 - .30 * click, 1)
        pose["muscle_sing_" + s]["scale"] = (1 + .15 * click, 1 - .07 * click, 1 + .15 * click)
        gape = .5 + .5 * math.sin(6 * w)
        pose["fold_" + s]["spin"] = k * 15 * gape
        pose["rocker_" + s]["spin"] = k * 18 * gape
        pose["belly_flap_" + s]["turn"] = turn(Y, 16 + 9 * math.sin(w))
    drive(pose, -8 + 1.5 * math.sin(2 * w))
    legs(pose, 0)
    pose["head"]["turn"] = turn(Z, 5 * math.sin(w)) @ turn(Y, 2 * math.sin(2 * w))
    pose["belly"]["turn"] = turn(Y, 3 + 2.5 * math.sin(w))
    pose["beak"]["turn"] = turn(Y, -14 + 4 * math.sin(2 * w))
    p = 1 + .16 * math.sin(4 * w)
    pose["pump"]["scale"] = (p, 1, 1)
    iris(pose, .5 + .5 * math.sin(w + 1))


def set_pose(bones, axes, clip, t, scale=1):
    pose = defaultdict(dict, {b.name: {} for b in bones.pose.bones})
    clip(pose, t)
    for name, p in pose.items():
        if name not in bones.pose.bones:      # the cut open model leaves some pieces out
            continue
        b = bones.pose.bones[name]
        axis = axes[name]
        q = p.get("turn", Quaternion())
        if "spin" in p:
            q = turn(axis, p["spin"])
        if "bend" in p:
            q = turn(axis, p["bend"])
        b.rotation_quaternion = q
        b.location = V(p.get("move", (0, 0, 0))) * scale
        b.scale = p.get("scale", (1, 1, 1))


def bake(bones, axes, clip, name, frames, scale=1):
    """Key every bone on every frame; the last frame repeats the first so the clip loops. A pair of clips makes the change between them."""
    action = bpy.data.actions.new(name)
    bones.animation_data_create()
    bones.animation_data.action = action
    last = {}
    ends = []
    if isinstance(clip, tuple):      # go from the start of one clip to the start of the other
        for c in clip:
            set_pose(bones, axes, c, 0, scale)
            ends.append([(b.rotation_quaternion.copy(), b.location.copy(), b.scale.copy()) for b in bones.pose.bones])
    for f in range(frames + 1):
        if ends:
            u = soft(0, 1, f / frames)
            for b, (q, p, s), (q2, p2, s2) in zip(bones.pose.bones, *ends):
                b.rotation_quaternion, b.location, b.scale = q.slerp(q2, u), p.lerp(p2, u), s.lerp(s2, u)
        else:
            set_pose(bones, axes, clip, (f % frames) / frames, scale)
        for b in bones.pose.bones:
            if b.name in last and last[b.name].dot(b.rotation_quaternion) < 0:
                b.rotation_quaternion.negate()
            last[b.name] = b.rotation_quaternion.copy()
            for path in ("rotation_quaternion", "location", "scale"):
                b.keyframe_insert(path, frame=f)
    action.use_fake_user = True
    return action


def export(bones, body, clips, out, level=0):
    """One FBX with the mesh, then one for each clip. The scene is in centimetres, as Unreal is."""
    s = bpy.context.scene
    s.unit_settings.system, s.unit_settings.scale_length = "METRIC", .01
    s.render.fps = 24
    bpy.ops.object.select_all(action="DESELECT")
    bones.select_set(True); body.select_set(True)
    bpy.context.view_layer.objects.active = bones
    same = dict(use_selection=True, add_leaf_bones=False, object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE", use_tspace=False,
                axis_forward="X", axis_up="Z", primary_bone_axis="Y", secondary_bone_axis="X", apply_scale_options="FBX_SCALE_NONE", path_mode="STRIP")
    bones.animation_data.action = None
    for p in bones.pose.bones:
        p.matrix_basis = Matrix()
    bpy.ops.export_scene.fbx(filepath=f"{out}/SK_Cicada{f'_LOD{level}' if level else ''}.fbx", bake_anim=False, **same)
    if level:      # the clips are the same for every level
        return
    body.select_set(False)
    for a in clips:
        bones.animation_data.action = a
        s.frame_start, s.frame_end = 0, int(a.frame_range[1])
        bpy.ops.export_scene.fbx(filepath=f"{out}/A_Cicada_{a.name}.fbx", bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
                                 bake_anim_simplify_factor=0, bake_anim_force_startend_keying=True, **same)
