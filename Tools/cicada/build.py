"""Put the cicada together from its fal pieces and its exact Blender parts.

blender -b --factory-startup -P Tools/cicada/build.py -- [out folder] [views]
Units while building are millimetres on a 46 mm body; +X is forward, +Y is the
insect's left, +Z is up.
"""
import json, math, os, sys
from pathlib import Path
import bmesh, bpy
sys.path.insert(0, str(Path(__file__).parent))
import works, rig
from mathutils import Matrix, Vector as V

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Docs/Cicada/Source"
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
CHEST = V((15.8, 18.9, 18.9))
HEAD, HEAD_AT = 17.0, V((13.3, 0, -1.5))
RING_AT = V((-8.9, 0, 0))
WING_PIVOT = V((.137 * 15.8, .40 * 18.9, .121 * 18.9))
HIND_PIVOT = WING_PIVOT + V((-4.4, -.4, -2.0))
FACES = {"head": 60000, "chest": 45000, "back_plate": 14000, "belly_ring": 26000, "eye_cup": 7000, "tank_cage": 22000,
         "voice_ring": 14000, "forewing": 26000, "hindwing": 20000, "singing_plate": 8000, "beak": 9000,
         "front_thigh": 9000, "belly_flap": 7000, "front_shin": 11000, "thigh": 6000, "shin": 11000}
LEVEL = int(sys.argv[sys.argv.index("lod") + 1]) if "lod" in sys.argv else 0      # 0 is the full model, 3 the lightest
SHARE = (1, .155, .053, .0128)[LEVEL]
INSIDE = ("muscle_up", "muscle_long", "guide", "valve", "trip_rod", "belly_wall", "steam_pipe", "control_rod", "pump_rods", "rocker")
SMALL = INSIDE + ("gut", "eardrum", "vents", "fold", "iris", "pump", "muscle_sing", "eye_glass", "eye_water", "hind_socket", "tank_glass")
GONE = ((), INSIDE, SMALL, SMALL + ("hip", "sound_chamber"))[LEVEL]
if "export" in sys.argv or LEVEL:      # about half as heavy for the game
    FACES = {k: v // 2 for k, v in FACES.items()}
if LEVEL:
    FACES = {k: max(int(v * SHARE), 40) for k, v in FACES.items()}
meshes = {}
pivots = {}       # piece name -> (pivot, axis) in build space


def frame(x=None, y=None, z=None):
    """Rotation whose given local axes point along the given world directions; the first given wins."""
    given = [(i, V(a).normalized()) for i, a in enumerate((x, y, z)) if a is not None]
    (i, a), (j, b) = given[0], given[1]
    b = (b - a * a.dot(b)).normalized()
    out = [None] * 3
    out[i], out[j] = a, b
    k = 3 - i - j
    out[k] = out[(k + 1) % 3].cross(out[(k + 2) % 3])
    return Matrix(out).transposed()


def weld(mesh):
    b = bmesh.new(); b.from_mesh(mesh)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    b.to_mesh(mesh); b.free()


def lighten():
    """Thin the exact parts and empty the ones nobody can see at this distance. Every bone stays, so all levels share the clips."""
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        if o.name.startswith(GONE):
            b = bmesh.new(); b.to_mesh(o.data); b.free()
        elif not o.data.materials[0].name.replace("M_Cicada_", "").islower():      # the fal pieces are thin already
            weld(o.data)
            bpy.context.view_layer.objects.active = o
            thin = o.modifiers.new("thin", "DECIMATE"); thin.ratio = max(SHARE * 1.3, .03)
            bpy.ops.object.modifier_apply(modifier=thin.name)
        if len(o.data.polygons):
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))


def source(name):
    if name not in meshes:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(SRC / f"cicada_{name}.glb"))
        new = [o for o in bpy.data.objects if o not in before]
        ob = next(o for o in new if o.type == "MESH")
        ob.data.transform(ob.matrix_world)
        ob.parent, ob.matrix_world = None, Matrix()
        if LEVEL:      # close the texture seams first, or thinning opens cracks along them
            weld(ob.data)
        many = len(ob.data.polygons)
        if many > FACES[name]:
            bpy.context.view_layer.objects.active = ob
            thin = ob.modifiers.new("thin", "DECIMATE")
            thin.ratio = FACES[name] / many
            bpy.ops.object.modifier_apply(modifier=thin.name)
        ob.data.materials[0].name = "M_Cicada_" + name
        meshes[name] = ob.data.copy()
        for o in new:
            bpy.data.objects.remove(o)
    return meshes[name].copy()


def piece(label, name, turn, scale, at, anchor=(0, 0, 0), pivot=None, axis=None, flip=False):
    """Put the local anchor point at `at`; flip mirrors the finished piece to the right side."""
    s = Matrix.Diagonal(V((scale,) * 3 if isinstance(scale, (int, float)) else scale))
    m = turn @ s
    mesh = source(name)
    move = Matrix.Translation(V(at) - m @ V(anchor)) @ m.to_4x4()
    if flip:
        move = Matrix.Diagonal((1, -1, 1, 1)) @ move
    mesh.transform(move)
    if move.determinant() < 0:
        mesh.flip_normals()
    return add(label, mesh, pivot or at, axis, flip)


def add(label, mesh, pivot, axis=None, flip=False):
    ob = bpy.data.objects.new(label, mesh)
    bpy.context.scene.collection.objects.link(ob)
    p, a = V(pivot), V(axis) if axis else X.copy()
    if flip:
        p.y = -p.y
        a = V((-a.x, a.y, -a.z))      # a hinge direction mirrors the other way round
    pivots[label] = (p, a)
    return ob


def fal_pieces():
    piece("chest", "chest", frame(x=X, y=Y), CHEST, (0, 0, 0))
    piece("back_plate", "back_plate", frame(x=X, y=Y), (13.4, 17.8, 11.5), (-.1, 0, 5.35), pivot=(0, 0, 5))
    piece("head", "head", frame(x=X, y=Y), HEAD, HEAD_AT, pivot=(7, 0, 0))
    piece("belly_ring", "belly_ring", frame(x=X, y=Y), (10.9, 14.0, 14.0), RING_AT, pivot=(-7, 0, 0))
    piece("tank_cage", "tank_cage", frame(y=-X, z=Z), (29.5, 17.5, 29.5), (-11.7, 0, 0), anchor=(0, -.30, 0), pivot=(-11, 0, 0))
    down = V((-.42, 0, -.91))
    piece("beak", "beak", frame(y=down, x=Y), (9, 9.5, 9), HEAD_AT + V((.235, 0, -.235)) * HEAD, anchor=(0, -.44, 0), axis=Y)
    throat = V((.9, 0, -.43))
    piece("voice_ring", "voice_ring", frame(z=throat, y=Z) @ frame(z=(0, -.57, .82), x=X).transposed(), 4.1,
          HEAD_AT + V((.045, 0, -.317)) * HEAD)
    for side, flip in (("L", False), ("R", True)):
        gaze = V((.51, .85, .08))
        piece("eye_" + side, "eye_cup", frame(x=gaze, z=Z), (4.0, 8.6, 8.6), HEAD_AT + V((.052, .392, .157)) * HEAD,
              anchor=(.48, 0, 0), flip=flip)
        piece("forewing_" + side, "forewing", frame(z=X, y=Y), (14, 41, 41), WING_PIVOT, anchor=(0, -.465, 0), axis=X, flip=flip)
        flat = frame(z=X, y=Y) @ Matrix.Rotation(math.radians(14), 3, "Y")
        piece("hindwing_" + side, "hindwing", flat, (14, 27, 27), HIND_PIVOT, anchor=(0, -.353, .09), axis=X, flip=flip)
        out = V((0, 1, .0))
        piece("singing_plate_" + side, "singing_plate", frame(x=out, y=X) @ frame(x=(.85, 0, .5), y=Y).transposed(),
              5.0, RING_AT + V((0, 6.75, 0)), flip=flip)
        low = V((0, .42, -.91))
        piece("belly_flap_" + side, "belly_flap", frame(x=low, z=X) @ Matrix.Rotation(math.radians(16), 3, "Y"),
              4.4, RING_AT + V((2.0, 2.9, -6.6)), anchor=(-.13, 0, .45), axis=Y, flip=flip)
        for n, (hip, d1, d2, long1, long2) in enumerate((
                (.226, (.62, .75, .10), (.42, .42, -.80), 7.4, 12.0),
                (-.016, (-.05, .95, .22), (-.12, .50, -.86), 6.6, 13.0),
                (-.25, (-.62, .76, .18), (-.60, .34, -.72), 7.4, 15.0))):
            d1, d2 = V(d1).normalized(), V(d2).normalized()
            bend = d1.cross(d2).normalized()
            root = V((hip * 15.8, .345 * 18.9, -.255 * 18.9))
            knee = root + d1 * long1
            tag = f"{('front', 'mid', 'back')[n]}_{side}"
            if n == 0:
                piece("thigh_" + tag, "front_thigh", frame(y=d1, x=bend), (long1 / .835,) * 3, root, anchor=(-.02, -.405, 0), axis=bend, flip=flip)
            else:
                piece("thigh_" + tag, "thigh", frame(y=d1, z=bend), (long1 / .81 * 1.15, long1 / .81, long1 / .81 * 1.15), root,
                      anchor=(.035, -.405, 0), axis=bend, flip=flip)
            piece("shin_" + tag, "front_shin" if n == 0 else "shin", frame(x=d2, y=-bend), (long2, long2, long2), knee,
                  anchor=(-.42, 0, -.02), axis=bend, flip=flip)


def exact_parts():
    w, at = works, {o.name: o for o in bpy.data.objects}
    top, floor = 4.7, -5.9
    for side, y in (("L", 3.3), ("R", -3.3)):
        add("muscle_up_" + side, w.muscle("m", (1.0, y, floor), (1.0, y, top), 1.55), (1.0, y, floor), Z)
    for n, z in enumerate((-3.4, -.4, 2.6)):
        add(f"muscle_long_{n}", w.muscle("m", (-6.4, 0, z), (6.2, 0, z), 1.35), (-.1, 0, z), X)
        add(f"guide_{n}", w.pipe("g", [(-7.0, 0, z), (6.9, 0, z)], .34, "Steel", 12), (0, 0, z))
    # Valve: a box on the floor, a slide inside it and the trip rod up to the back plate
    add("valve", w.join("v", [w.lathe("v", (-4.6, -2.6, -5.0), X, [(0, .9), (.1, 1), (3.0, 1), (3.1, .9)], "Brass", 24),
                              w.pipe("v", [(-3, -2.6, -4.1), (-3, -2.4, -2.6), (1, -3.3, -4.9)], .28, "Brass"),
                              w.pipe("v", [(-3, -2.6, -5), (-5, -1, -5), (-5.8, 0, -3.4)], .28, "Brass")]), (-3, -2.6, -5))
    add("valve_slide", w.lathe("v", (-5.6, -2.6, -5.0), X, [(0, .32), (5.2, .32)], "Steel", 14), (-3, -2.6, -5), X)
    add("trip_rod", w.pipe("t", [(-3.6, -2.6, -4.6), (-3.6, -2.0, 5.2)], .16, "Steel", 10, 0), (-3.6, -2.6, -4.6), Y)
    # Tank glass and water follow the inside of the lead cage
    cage = at["tank_cage"]
    near, far = -11.3, min(v.co.x for v in cage.data.vertices) + 3.6
    shape = w.profile(cage, near, far, 9)
    shape = [(x, r) for x, r in shape if r > 1.5]
    smooth = []
    for i in range(41):      # one even curve through the hoops
        t = i / 40
        x = near + (far - near) * t
        a, b, c = shape[0][1], max(r for _, r in shape), shape[-1][1]
        k = .30
        smooth.append((x, b - (b - a) * ((k - t) / k) ** 2 if t < k else b - (b - c) * ((t - k) / (1 - k)) ** 2.1))
    add("tank_glass", w.lathe("g", (0, 0, 0), X, smooth, "AmberGlass", 48), (-11, 0, 0))
    water = w.lathe("w", (0, 0, 0), X, [(x, r * .955) for x, r in smooth], "Water", 48)
    add("tank_water", w.cut(water, (0, 0, .6), Z), (-11, 0, 0))
    # Hollow sound chamber lined with silver, with a wall at each end
    add("sound_chamber", w.lathe("s", (0, 0, 0), X, [(-5.9, 5.0), (-5.9, 5.9), (-11.1, 5.9), (-11.1, 0)], "Silver", 48), (-8, 0, 0))
    add("belly_wall", w.lathe("b", (0, 0, 0), X, [(-6.4, 4.9), (-5.9, 4.9), (-5.9, 6.7), (-6.4, 6.7), (-6.4, 4.9)], "Brass", 48), (-6, 0, 0))
    for side, s in (("L", 1), ("R", -1)):
        add("muscle_sing_" + side, w.muscle("m", (-8.9, .5 * s, -5.2), (-8.9, 5.3 * s, .6), .62, .5), (-8.9, .5 * s, -5.2), X)
        add("eardrum_" + side, w.lathe("e", (-8.9, 2.4 * s, -6.15), (0, .34 * s, -1), [(0, 1.35), (.06, 1.35)], "Mica", 28), (-8.9, 2.4 * s, -6))
        add("vents_" + side, w.join("v", [w.lathe("v", (x, 6.55 * s, -2.9), (0, s, -.45), [(0, .30), (.25, .42), (.36, .36), (.30, .22), (.05, .2)], "Brass", 16)
                                          for x in (-7.3, -8.4, -9.5, -10.6)]), (-8.9, 0, 0))
        for n, hip in enumerate((.226, -.016, -.25)):
            add(f"hip_{n}_{side}", w.ball("h", (hip * 15.8, .335 * 18.9 * s, -.25 * 18.9), 1.05, "Brass"), (hip * 15.8, .335 * 18.9 * s, -.25 * 18.9))
        p = V((HIND_PIVOT.x, HIND_PIVOT.y * s, HIND_PIVOT.z))
        add("hind_socket_" + side, w.lathe("h", p - Y * s * 2.2, Y * s, [(0, 1.15), (1.9, 1.15), (2.1, .95), (2.1, 0)], "Brass", 24), p)
        gaze = V((.51, .85 * s, .08))
        e = HEAD_AT + V((.052, .392, .157)) * HEAD
        w.eye(side, add, V((e.x, e.y * s, e.z)) - gaze.normalized() * .18, gaze)
    # Heart, nerve cord, gut with its filter coil
    add("steam_pipe", w.pipe("p", [(-13.5, 0, 4.4), (-11, 0, 4.7), (-7, 0, 4.6), (-4.6, -1.6, 4.0), (-4.4, -4.6, 1), (-3.4, -4.2, -3.6), (-3, -2.6, -4.6)], .42, "Copper", 12), (0, 0, 0))
    add("control_rod", w.pipe("p", [(7, 0, -3.4), (4.5, 0, -5.4), (-12, 0, -5.4)], .17, "Steel", 8), (0, 0, 0))
    coil = [(-12.0 - .05 * i, math.cos(i * .5) * (2.3 - i * .035), -.6 + math.sin(i * .5) * (2.3 - i * .035)) for i in range(48)]
    add("gut", w.pipe("p", [(13, .6, -3.2), (9, 1.5, -1.6), (3, 2.0, -1.6), (-6, 1.9, -1.4), (-10.6, 2.2, -1.0)] + coil, .24, "Brass", 8, 4), (0, 0, 0))
    # Face pump: diaphragm and six rods to the ribs
    face = HEAD_AT + V((.20, 0, -.06)) * HEAD
    drum = HEAD_AT + V((-.02, 0, -.02)) * HEAD
    add("pump", w.join("p", [w.lathe("p", drum, face - drum, [(-1.2, 1.2), (-.4, 1.9), (0, 1.9), (.1, 1.6)], "Brass", 28),
                             w.ball("p", drum + (face - drum).normalized() * .1, 1.55, "Leather", .4, face - drum)]), drum, X)
    add("pump_rods", w.join("p", [w.pipe("p", [drum + V((.6, (i % 2 - .5) * 1.0, (i // 2 - 1) * .6)), face + V((-.3, (i % 2 - .5) * 3.0, (i // 2 - 1) * 1.4))], .13, "Steel", 8, 0)
                                  for i in range(6)]), drum, face - drum)
    throat = V((.9, 0, -.43))
    w.folds(add, HEAD_AT + V((.045, 0, -.317)) * HEAD, throat)


def clear_wings():
    """Let light through the glass panes and keep the lead lines and brass solid."""
    for name in ("forewing", "hindwing"):
        m = bpy.data.materials.get("M_Cicada_" + name)
        nodes, links = m.node_tree.nodes, m.node_tree.links
        shade = nodes["Principled BSDF"] if "Principled BSDF" in nodes else next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        art = shade.inputs["Base Color"].links[0].from_node
        metal = shade.inputs["Metallic"].links[0].from_socket
        # A pane is bright and not metal
        bright = nodes.new("ShaderNodeRGBToBW"); ramp = nodes.new("ShaderNodeMapRange")
        links.new(art.outputs[0], bright.inputs[0]); links.new(bright.outputs[0], ramp.inputs[0])
        ramp.inputs[1].default_value, ramp.inputs[2].default_value = .16, .34
        ramp.inputs[3].default_value, ramp.inputs[4].default_value = 1, .38
        both = nodes.new("ShaderNodeMath"); both.operation = "MAXIMUM"
        links.new(ramp.outputs[0], both.inputs[0]); links.new(metal, both.inputs[1])
        links.new(both.outputs[0], shade.inputs["Alpha"])
        m.surface_render_method = "DITHERED"


def stage():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "GPU", 96, True
    scene.cycles.transparent_max_bounces, scene.cycles.transmission_bounces = 24, 16
    scene.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("w"); scene.world = world
    world.use_nodes = True
    n = world.node_tree.nodes; links = world.node_tree.links
    sky = n.new("ShaderNodeTexGradient"); ramp = n.new("ShaderNodeValToRGB"); co = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ")
    links.new(co.outputs["Generated"], sep.inputs[0]); links.new(sep.outputs["Z"], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (.10, .085, .07, 1); ramp.color_ramp.elements[1].color = (.95, 1, 1.05, 1)
    links.new(ramp.outputs[0], n["Background"].inputs[0]); n["Background"].inputs[1].default_value = .55
    for at, power, size, tint in (((60, 50, 90), 160000, 45, (1, .93, .82)), ((-60, -70, 40), 90000, 40, (.75, .88, 1)), ((50, -80, 10), 45000, 30, (1, .9, .8)), ((5, 90, 5), 30000, 60, (1, .95, .88))):
        light = bpy.data.lights.new("l", "AREA"); light.energy, light.size, light.color = power, size, tint
        ob = bpy.data.objects.new("l", light); scene.collection.objects.link(ob); ob.location = at
        ob.rotation_euler = (-V(at)).to_track_quat("-Z", "Y").to_euler()


CUT = ("chest", "back_plate", "belly_ring", "head", "sound_chamber")
SHOTS = {"open": ((14, 120, 16), 70), "film": ((80, 62, 34), 84), "three": ((70, 62, 48), 66), "front": ((120, 0, 6), 60), "side": ((-4, 120, 0), 56), "top": ((-4, .01, 120), 96),
         "below": ((0, .01, -120), 60), "back": ((-85, 60, 60), 70), "face": ((60, 30, -6), 24), "eye": ((40, 62, 8), 9)}


def open_side():
    """Cut the left half of the shells away to show the works."""
    for label in CUT:
        works.cut(bpy.data.objects[label].data, (0, .15, 0), Y) if label != "back_plate" else None
    for o in list(bpy.data.objects):
        if o.name.startswith(("forewing_L", "hindwing_L", "thigh", "shin", "singing_plate_L", "hind_socket_L", "hip", "vents_L", "eye", "iris")) and "_R" not in o.name:
            o.hide_render = True


def shoot(out, names, size=(1100, 800)):
    scene = bpy.context.scene
    cam = bpy.data.cameras.get("cam") or bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.clip_end = 1000
    ob = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", cam)
    if ob.name not in scene.collection.objects:
        scene.collection.objects.link(ob)
    scene.camera = ob
    scene.render.resolution_x, scene.render.resolution_y = size
    for name in names:
        if name == "open" and "chest" in bpy.data.objects:
            open_side()
        at, wide = SHOTS[name]
        look = {"face": V((13, 0, -2)), "eye": V((14.2, 6.7, 1.2)), "open": V((-3, 0, 4))}.get(name, V((-4, 0, 0)))
        ob.location = V(at) + (look if name in ("face", "eye", "open") else V())
        cam.ortho_scale = wide
        ob.rotation_euler = (look - ob.location).to_track_quat("-Z", "Y").to_euler() if name not in ("top", "below") else \
            Matrix.Rotation(math.radians(-90), 3, "Z").to_euler() if name == "top" else (math.pi, 0, math.radians(90))
        scene.render.filepath = str(Path(out) / f"{name}.png")
        bpy.ops.render.render(write_still=True)


def beside(rows, out):
    """Paste finished renders into one contact sheet."""
    import numpy as np
    grid = []
    for row in rows:
        tiles = []
        for path in row:
            i = bpy.data.images.load(path)
            tiles.append(np.array(i.pixels[:]).reshape(i.size[1], i.size[0], 4))
        grid.append(np.hstack(tiles))
    whole = np.vstack(grid[::-1])
    i = bpy.data.images.new("sheet", whole.shape[1], whole.shape[0])
    i.pixels = whole.ravel(); i.file_format = "PNG"; i.filepath_raw = out; i.save()


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fal_pieces()
    exact_parts()
    out = os.path.abspath(args[0]); os.makedirs(out, exist_ok=True)
    if "still" in args:      # unrigged views, including the cut open one
        clear_wings(); stage()
        shoot(out, [a for a in args[1:] if a in SHOTS] or SHOTS)
        sys.exit()
    if "open" in args:      # cut away the near half, for the film of the works
        args.remove("open")
        open_side()
        for o in [o for o in bpy.data.objects if o.hide_render]:
            bpy.data.objects.remove(o)
    if LEVEL:
        args = [a for i, a in enumerate(args) if a != "lod" and args[i - 1] != "lod"]
        lighten()
    rig.one_skin()
    size = 200 / 45.3 if "export" in args else 1      # the game keeps its cicadas at 50 times life size and scales them down
    if "export" in args or LEVEL:
        import collections
        count = collections.Counter()
        for o in bpy.data.objects:
            if o.type == "MESH":
                count[o.name.split("_")[0]] += sum(len(f.vertices) - 2 for f in o.data.polygons)
        print("triangles", sum(count.values()), count.most_common(12))
        if "export" in args:      # the city budget reads this
            note = Path(out) / "levels.json"
            levels = json.loads(note.read_text()) if note.exists() else [0] * 4
            levels[LEVEL] = sum(count.values())
            note.write_text(json.dumps(levels) + "\n")
    bones, body, axes = rig.rig(pivots, size)
    clips = [rig.bake(bones, axes, rig.fly, "Fly", 24, size), rig.bake(bones, axes, rig.sing, "Sing", 96, size),
             rig.bake(bones, axes, (rig.sing, rig.fly), "Spread", 12, size)]
    if "export" in args:
        rig.export(bones, body, clips, out, LEVEL)
        sys.exit()
    stage()
    if "film" in args:      # film CLIP FRAMES VIEW TURN: one picture for each frame, the camera turning by TURN degrees
        _, clip, count, view, sweep = args[args.index("film"):][:5]
        action = bpy.data.actions[clip]
        bones.animation_data.action = action
        beat, (at, wide) = int(action.frame_range[1]), SHOTS[view]
        bpy.context.scene.render.use_persistent_data = True
        bpy.context.scene.cycles.samples = 32
        step = 2 if clip == "Sing" else 1
        for f in range(int(count)):
            bpy.context.scene.frame_set(f * step % beat)
            SHOTS[view] = (Matrix.Rotation(math.radians(float(sweep) * (f / int(count) - .5)), 3, "Z") @ V(at), wide)
            shoot(out, [view], (1280, 720)); os.replace(f"{out}/{view}.png", f"{out}/f{f:04d}.png")
        sys.exit()
    for name in args[1:]:      # for example Fly:0:three
        clip, f, view = name.split(":")
        bones.animation_data.action = bpy.data.actions[clip]
        bpy.context.scene.frame_set(int(f))
        shoot(out, [view]); os.replace(f"{out}/{view}.png", f"{out}/{clip}{f}{view}.png")
    bpy.ops.wm.save_as_mainfile(filepath=out + "/cicada.blend")
