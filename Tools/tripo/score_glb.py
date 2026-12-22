"""Headless GLB scorer + turntable for the Tripo trial.

blender -b --factory-startup -P score_glb.py -- <in.glb> <render_dir> <scores.jsonl> <candidate_id> [extra_json]

Writes one JSON line per model: geometry, UV, PBR and scale metrics, plus
4-view turntable (front, 3/4, side, top) and two close-ups at 1024px.
"""
import bpy, bmesh, json, math, os, sys, time
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
glb, render_dir, scores_path, cand = argv[:4]
glb, render_dir, scores_path = (os.path.abspath(p) for p in (glb, render_dir, scores_path))
extra = json.loads(argv[4]) if len(argv) > 4 else {}
os.makedirs(render_dir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
t0 = time.time()
if glb.lower().endswith(".fbx"):
    bpy.ops.import_scene.fbx(filepath=glb)
else:
    bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
dg = bpy.context.evaluated_depsgraph_get()

tris = quads = faces = nonman = loose = islands = boundary = 0
uv_islands = 0
uv_overlap_area = uv_total_area = 0.0
mins = Vector((1e9,) * 3); maxs = Vector((-1e9,) * 3)
for o in meshes:
    bm = bmesh.new(); bm.from_object(o, dg); bm.transform(o.matrix_world)
    bm.faces.ensure_lookup_table()
    for v in bm.verts:
        mins = Vector(map(min, mins, v.co)); maxs = Vector(map(max, maxs, v.co))
    faces += len(bm.faces)
    quads += sum(1 for f in bm.faces if len(f.verts) == 4)
    tris += sum(len(f.verts) - 2 for f in bm.faces)
    # geometry checks on a welded copy (glTF splits vertices at UV seams)
    wb = bm.copy()
    bmesh.ops.remove_doubles(wb, verts=wb.verts, dist=1e-5)
    wb.faces.ensure_lookup_table()
    nonman += sum(1 for e in wb.edges if not e.is_manifold and not e.is_boundary)
    boundary += sum(1 for e in wb.edges if e.is_boundary)
    loose += sum(1 for v in wb.verts if not v.link_edges)
    seen = set()
    for f in wb.faces:
        if f.index in seen: continue
        islands += 1; stack = [f]
        while stack:
            g = stack.pop()
            if g.index in seen: continue
            seen.add(g.index)
            for e in g.edges:
                stack.extend(x for x in e.link_faces if x.index not in seen)
    wb.free()
    uv = bm.loops.layers.uv.active
    if uv:
        parent = {}
        def find(a):
            while parent.setdefault(a, a) != a:
                parent[a] = parent.setdefault(parent[a], parent[a]); a = parent[a]
            return a
        face_cells = []
        for f in bm.faces:
            ks = [(round(l[uv].uv.x, 5), round(l[uv].uv.y, 5)) for l in f.loops]
            for k in ks[1:]:
                ra, rb = find(k), find(ks[0])
                if ra != rb: parent[ra] = rb
            pts = [l[uv].uv for l in f.loops]
            cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
            face_cells.append(((int(cx * 1024), int(cy * 1024)), ks[0]))
        # overlap: texels (1024 grid, face centroids) claimed by more than one UV island
        owners = {}
        for cell, k in face_cells:
            owners.setdefault(cell, set()).add(find(k))
        shared = sum(1 for s in owners.values() if len(s) > 1)
        uv_overlap_area += shared; uv_total_area += len(owners)
        uv_islands += len({find(k) for _, k in face_cells})
    bm.free()

maps = {img.name: list(img.size) for img in bpy.data.images if img.size[0]}
links = set()
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            for sock, tag in (("Base Color", "base"), ("Normal", "normal"),
                              ("Roughness", "roughness"), ("Metallic", "metallic")):
                if n.inputs[sock].is_linked: links.add(tag)
        if n.type == "GROUP" and n.node_tree and "gltf" in n.node_tree.name.lower():
            if any(i.is_linked for i in n.inputs): links.add("ao")

if any(("orm" in n.lower() or "occlusion" in n.lower()) for n in maps): links.add("ao")
dims = maxs - mins
rec = {
    "candidate": cand, "glb": glb, "file_mb": round(os.path.getsize(glb) / 2**20, 2),
    "objects": len(meshes), "tris": tris, "faces": faces,
    "quads_pct": round(100 * quads / max(faces, 1), 1),
    "non_manifold_edges": nonman, "boundary_edges": boundary, "loose_verts": loose,
    "mesh_islands": islands,
    "uv_islands": uv_islands,
    "uv_overlap_pct": round(100 * uv_overlap_area / max(uv_total_area, 1e-9), 1),
    "textures": maps, "pbr_maps": sorted(links),
    "dims_m": [round(x, 3) for x in dims], "max_dim_m": round(max(dims), 3),
    "import_s": round(time.time() - t0, 1),
}
rec.update(extra)

sc = bpy.context.scene
engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
sc.render.engine = next(e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES") if e in engines)
sc.render.resolution_x = sc.render.resolution_y = 1024
w = bpy.data.worlds.new("Neutral"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.42, 0.42, 0.42, 1); bg.inputs[1].default_value = 0.8
for name, rot, e in (("Key", (50, 0, 35), 3.5), ("Fill", (60, 0, -120), 1.2), ("Rim", (20, 0, 180), 2.0)):
    L = bpy.data.lights.new(name, "SUN"); L.energy = e
    ob = bpy.data.objects.new(name, L); sc.collection.objects.link(ob)
    ob.rotation_euler = [math.radians(a) for a in rot]
center = (mins + maxs) / 2; R = max(dims) or 1.0
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam)
sc.camera = cam; cam.data.lens = 50; cam.data.clip_end = R * 100

def shoot(tag, az, el, dist, target=center):
    az, el = math.radians(az), math.radians(el)
    cam.location = target + Vector((dist * math.cos(el) * math.sin(az),
                                    -dist * math.cos(el) * math.cos(az), dist * math.sin(el)))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(render_dir, f"{cand}_{tag}.png")
    bpy.ops.render.render(write_still=True)

if os.environ.get("TRIPO_NO_RENDER") != "1":
    radius = dims.length / 2
    d = radius / math.sin(math.radians(19.8)) * 1.08   # fit bounding sphere in 50 mm / 36 mm FOV
    # "front" faces the long side of the object (yoke broadside), whichever axis is longer
    base = 90 if dims.x < dims.y else 0
    shoot("front", base, 5, d); shoot("q34", base + 45, 20, d); shoot("side", base + 90, 5, d)
    shoot("top", base, 85, d)
    shoot("lip", 30, 10, d * 0.4, center - Vector((0, 0, dims.z * 0.25)))
    shoot("rope", -30, 15, d * 0.4, center + Vector((0, 0, dims.z * 0.25)))

with open(scores_path, "a", encoding="utf-8") as f:
    f.write(json.dumps(rec) + "\n")
print("SCORED", json.dumps(rec))
