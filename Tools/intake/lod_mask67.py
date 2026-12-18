"""Per-mesh FBX files with LODs for Mask67 and HoodNeck. Unreal merges every mesh in one FBX into a single
skeletal mesh, so each piece is exported on its own with the Armature, as LOD0 plus decimated LOD1/LOD2.
Usage: blender -b -P lod_mask67.py -- (--blend Mask67.blend | --fbx Mask67.fbx) --out DIR [--lod1 0.4 --lod2 0.15]"""
import bpy, sys, os, json
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(k, d=None): return argv[argv.index(k) + 1] if k in argv else d
BLEND = arg('--blend'); OUT = os.path.abspath(arg('--out')); os.makedirs(OUT, exist_ok=True)
RATIOS = {1: float(arg('--lod1', '0.4')), 2: float(arg('--lod2', '0.15'))}
if BLEND:
    bpy.ops.wm.open_mainfile(filepath=BLEND)
else:  # Mask67.fbx as written by build_mask67.py: one Armature, both meshes skinned to it
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=arg('--fbx'))
arm = bpy.data.objects['Armature']
def sel(*objs):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[-1]
stats = {}
for name in ('SK_Rigger_Mask67', 'SK_Rigger_HoodNeck'):
    src = bpy.data.objects[name]; src.name = name + '_src'
    for lod in (0, 1, 2):
        o = src.copy(); o.data = src.data.copy(); bpy.context.scene.collection.objects.link(o)
        o.name = name if lod == 0 else f'{name}_LOD{lod}'
        if lod:
            # Armature modifier must stay last: move decimate to the top before applying
            d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = RATIOS[lod]; d.use_collapse_triangulate = True
            d.vertex_group_factor = 0.0
            sel(o); bpy.ops.object.modifier_move_to_index(modifier='dec', index=0); bpy.ops.object.modifier_apply(modifier='dec')
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        stats[o.name] = tris
        sel(arm, o)
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, o.name + '.fbx'), use_selection=True, add_leaf_bones=False,
                                 mesh_smooth_type='FACE', use_tspace=True, path_mode='STRIP', embed_textures=False, bake_anim=False)
        bpy.data.objects.remove(o)
json.dump(stats, open(os.path.join(OUT, 'lods.json'), 'w'), indent=1); print(stats)
