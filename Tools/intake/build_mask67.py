"""Build Oakum Rigger's respirator hood from Tripo #67 and bake its 5M-triangle detail.

Oakum's SK_Rigger_Hood already models the same leather hood, round goggles and grille respirator as #67,
but as a 1,916-piece triangle soup with stacked layers and mixed winding, which cannot take a clean
bake. So the head part is rebuilt from #67:

 1. Fit #67 to the hood (one uniform scale ~0.32 from width/depth, centred, crown on crown).
 2. SK_Rigger_Mask67 = #67 decimated to --tris (default 40k), welded, normals outward, Smart UV.
 3. Bake from #67 (selected to active): tangent normal (OpenGL + DirectX green), AO.
 4. Bake from the current hood onto the mask: base colour and metal/rough (so the dye, wear and leather
    read the same) and the Lens slot (mask faces whose nearest hood face is Lens get M_Rigger_Lens).
 5. Skin weights copied from the hood (nearest face, interpolated): head/neck/chest as today.
 6. SK_Rigger_HoodNeck = the hood minus every triangle the mask covers (its outward ray meets the
    mask within --cover cm), so the neck flare and anything #67 lacks stay and nothing z-fights.

Run (bpy 5.3 or Blender 5.3 -b -P):
    python Tools/build_mask67.py -- --rigger Art/Player/Oakum/Rigger.blend --hp "<#67>.glb" \
        --out Art/Player/Oakum/Mask67 [--tris 40000] [--res 2048] [--samples 64]
Writes Mask67.blend (Armature + SK_Rigger_Mask67 + SK_Rigger_HoodNeck), Mask67.fbx, the T_Rigger_Mask67_*
maps and Mask67.json (fit, counts, UV overlap, coverage). Rigger.blend is only read.
"""
import bpy, bmesh, mathutils, sys, os, json, numpy as np
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None): return argv[argv.index(k) + 1] if k in argv else d
RIG = arg('--rigger'); HP = arg('--hp'); OUT = os.path.abspath(arg('--out'))
TRIS = int(arg('--tris', '40000')); RES = int(arg('--res', '2048')); SAMPLES = int(arg('--samples', '64'))
COVER = float(arg('--cover', '2.5')); VOXEL = float(arg('--voxel', '0.25'))
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fit_common import bbox, place
from hood_uv import overlap_fraction, lining_faces

def sel(*objs, active=None):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]

bpy.ops.wm.open_mainfile(filepath=RIG)
arm = bpy.data.objects['Armature']
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name != 'SK_Rigger_Hood': bpy.data.objects.remove(o)
    elif o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o)
hood = bpy.data.objects['SK_Rigger_Hood']
for m in hood.modifiers: m.show_viewport = m.show_render = False
bpy.ops.import_scene.gltf(filepath=HP)
hp = [o for o in bpy.context.selected_objects if o.type == 'MESH'][0]; hp.name = 'HP67'
for o in list(bpy.context.selected_objects):
    if o.type != 'MESH': bpy.data.objects.remove(o)
hp.parent = None
scale = place(hood, hp)
# bake the fit into the HP so the low copy inherits world-space verts
sel(hp); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# 2. low-poly mask
low = hp.copy(); low.data = hp.data.copy(); low.name = 'SK_Rigger_Mask67'; low.data.name = 'SK_Rigger_Mask67'
bpy.context.scene.collection.objects.link(low)
hp_tris = len(hp.data.polygons)
# a straight decimate keeps the sculpt noise, and Smart UV then cuts ~4,500 confetti islands (13-43% used,
# black seams in the bake). Voxel remesh first (VOXEL cm), then decimate: ~1,300 islands, ~66% used.
d = low.modifiers.new('dec', 'DECIMATE'); d.ratio = min(1.0, 1.5e6 / max(hp_tris, 1))
sel(low); bpy.ops.object.modifier_apply(modifier='dec')
r = low.modifiers.new('vox', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = VOXEL; r.use_smooth_shade = True
bpy.ops.object.modifier_apply(modifier='vox')
d = low.modifiers.new('dec', 'DECIMATE'); d.ratio = min(1.0, TRIS / max(len(low.data.polygons) * 2, 1)); d.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier='dec')
bm = bmesh.new(); bm.from_mesh(low.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(low.data); bm.free()
low.data.shade_smooth()
for l in list(low.data.uv_layers): low.data.uv_layers.remove(l)
low.data.uv_layers.new(name='UV0')
sel(low); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT')
# smart_project's own packing left 13% of the square used; a concave, any-angle repack gets ~43% (2 px margin at 2K)
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False, margin_method='FRACTION', margin=0.001, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
uvl = low.data.uv_layers['UV0']; uva = np.zeros(len(low.data.loops) * 2, np.float32); uvl.data.foreach_get('uv', uva)
tri_ok = all(len(p.vertices) == 3 for p in low.data.polygons)
ov = overlap_fraction(uva) if tri_ok else (None, None)
print('low tris', len(low.data.polygons), 'uv overlap/coverage', ov)

# 3/4. bakes
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
def image(name, color, data=True):
    im = bpy.data.images.new(name, RES, RES, alpha=False); im.generated_color = color
    if data: im.colorspace_settings.name = 'Non-Color'
    return im
def save(im):
    im.filepath_raw = os.path.join(OUT, im.name + '.png'); im.file_format = 'PNG'; im.save(); return im.filepath_raw
bake_mat = bpy.data.materials.new('M_Rigger_Mask67'); bake_mat.use_nodes = True
low.data.materials.clear(); low.data.materials.append(bake_mat)
def target(im):
    nt = bake_mat.node_tree
    n = nt.nodes.get('BakeTarget') or nt.nodes.new('ShaderNodeTexImage'); n.name = 'BakeTarget'; n.image = im
    nt.nodes.active = n
def bake(kind, src, im, extrude, ray, samples, **kw):
    target(im); sc.cycles.samples = samples
    sel(src, low, active=low)
    bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=extrude, max_ray_distance=ray,
                        margin=16, margin_type='EXTEND', use_clear=True, **kw)
    print('baked', kind, save(im))
N = image('T_Rigger_Mask67_N', (0.5, 0.5, 1, 1)); bake('NORMAL', hp, N, 0.4, 1.5, SAMPLES, normal_space='TANGENT')
A = image('T_Rigger_Mask67_AO', (1, 1, 1, 1))
hp_m = bpy.data.materials.new('HPclay'); hp_m.use_nodes = True; hp.data.materials.clear(); hp.data.materials.append(hp_m)
bake('AO', hp, A, 0.4, 1.5, SAMPLES)
px = np.array(N.pixels[:], np.float32).reshape(-1, 4); px[:, 1] = 1 - px[:, 1]
DX = image('T_Rigger_Mask67_N_DX', (0.5, 0.5, 1, 1)); DX.pixels.foreach_set(px.ravel()); save(DX)
# #67 is geometry only (no UVs, no maps), so colour + MR come from the Oakum hood it was fitted to,
# by nearest visible hood point per texel (see nearest_transfer.py for why not a ray bake)
from nearest_transfer import transfer
hidden, outward = lining_faces(hood.data)
hm = bpy.data.materials['Hood']; nt = hm.node_tree
texs = [n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image]
base_img = [i for i in texs if 'Base' in i.name][0]; mr_img = [i for i in texs if 'MR' in i.name][0]
hood_uv = hood.data.uv_layers.active.name
(Bp, MRp), hit = transfer(low, 'UV0', hood, [not h for h in hidden], hood_uv, [base_img, mr_img], RES)
print('colour transfer hit', hit, 'from', base_img.name, mr_img.name, hood_uv)
B = image('T_Rigger_Mask67_Base', (0.2, 0.15, 0.1, 1), data=False); B.pixels.foreach_set(Bp.ravel()); save(B)
MR = image('T_Rigger_Mask67_MR', (1, 0.7, 0, 1)); MR.pixels.foreach_set(MRp.ravel()); save(MR)

# Lens slot: the goggle glass only, from Oakum's Cut.json lens centres (x, z cm) and radius. Taking the
# nearest hood face instead spread the glass over the respirator (836 faces, black mirror in render).
cut = json.load(open(os.path.join(os.path.dirname(RIG), 'Cut.json')))
lens_mat = bpy.data.materials['Lens']; low.data.materials.append(lens_mat)
mw = low.matrix_world; R = cut['lens_cm'] * 0.92
nlens = 0
for cx, cz in cut['lens_centres']:
    disk = []
    for p in low.data.polygons:
        c = mw @ p.center; n = (mw.to_3x3() @ p.normal).normalized()
        if (c.x - cx) ** 2 + (c.z - cz) ** 2 < R * R and n.y < -0.3: disk.append((c.y, p))
    if not disk: continue
    front = min(y for y, _ in disk)
    for y, p in disk:
        if y < front + 0.8: p.material_index = 1; nlens += 1
# final mask material: baked maps on UV0
nt = bake_mat.node_tree; nt.nodes.remove(nt.nodes['BakeTarget']); b = nt.nodes['Principled BSDF']
def tex(im, nc=True):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
    if nc: im.colorspace_settings.name = 'Non-Color'
    return t
tb = tex(B, False); tm = tex(MR); tn = tex(N); ta = tex(A)
sp = nt.nodes.new('ShaderNodeSeparateColor'); nmap = nt.nodes.new('ShaderNodeNormalMap'); nmap.uv_map = 'UV0'
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
L = nt.links.new
L(tb.outputs[0], mul.inputs[6]); L(ta.outputs[0], mul.inputs[7]); L(mul.outputs[2], b.inputs['Base Color'])
L(tm.outputs[0], sp.inputs[0]); L(sp.outputs['Green'], b.inputs['Roughness']); L(sp.outputs['Blue'], b.inputs['Metallic'])
L(tn.outputs[0], nmap.inputs['Color']); L(nmap.outputs[0], b.inputs['Normal'])

# 5. weights from the hood
for vg in hood.vertex_groups: low.vertex_groups.new(name=vg.name)
dt = low.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = hood; dt.use_vert_data = True
dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
sel(low); bpy.ops.object.modifier_apply(modifier='dt')
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
low.parent = arm; am = low.modifiers.new('Armature', 'ARMATURE'); am.object = arm

# 6. hood minus what the mask covers
mb = BVHTree.FromObject(low, bpy.context.evaluated_depsgraph_get())
neck = hood.copy(); neck.data = hood.data.copy(); neck.name = 'SK_Rigger_HoodNeck'; neck.data.name = 'SK_Rigger_HoodNeck'
bpy.context.scene.collection.objects.link(neck)
bm = bmesh.new(); bm.from_mesh(neck.data); bm.faces.ensure_lookup_table()
drop = []
for f in bm.faces:
    c = f.calc_center_median(); o = mathutils.Vector(outward[f.index]) if not hidden[f.index] else None
    near = mb.find_nearest(c, COVER)[0] is not None
    # visible faces go only if the mask sits over them along their outward direction; lining only if the mask is
    # within 0.5 cm (nearest-only dropped the collar front, leaving holes where #67 ends above the collar)
    covered = (mb.find_nearest(c, 0.5)[0] is not None) if o is None else (near and mb.ray_cast(c + o * 1e-3, o, COVER)[0] is not None)
    if covered: drop.append(f)
nd = len(drop)
bmesh.ops.delete(bm, geom=drop, context='FACES')
bm.to_mesh(neck.data); bm.free()
for m in neck.modifiers: m.show_viewport = m.show_render = True
bpy.data.objects.remove(hood)
bpy.data.objects.remove(hp)
stats = dict(fit_scale=scale, hp_tris=hp_tris, mask_tris=len(low.data.polygons), mask_uv_overlap=ov[0], mask_uv_coverage=ov[1],
             lens_faces=nlens, hood_tris_removed=nd, hoodneck_tris=len(neck.data.polygons), res=RES, samples=SAMPLES)
json.dump(stats, open(os.path.join(OUT, 'Mask67.json'), 'w'), indent=1); print(stats)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'Mask67.blend'), compress=True)
sel(arm, low, neck, active=arm)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'Mask67.fbx'), use_selection=True, add_leaf_bones=False,
                         mesh_smooth_type='FACE', use_tspace=True, path_mode='COPY', embed_textures=False, bake_anim=False)
print('done')
