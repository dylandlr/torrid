"""Follow-up checks on /Game/Workshop/TripoTest imports: Nanite state, LOD0 triangles, bounds after the
GLB build-scale fix, and wiring Tripo's metallic map into the legacy-FBX material."""
import unreal as ue, json
ED = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
GRAPH = ue.MaterialEditingLibrary
out = {}
for p in ED.list_assets('/Game/Workshop/TripoTest', recursive=True, include_folder=False):
    a = ED.load_asset(p)
    if isinstance(a, ue.StaticMesh):
        ns = a.get_editor_property('nanite_settings')
        box = a.get_bounding_box()
        out[p.split('/')[4]] = {
            'nanite': ns.get_editor_property('enabled'),
            'lod0_tris_fallback_or_full': a.get_num_triangles(0),
            'size_cm': [round(box.max.x - box.min.x, 1), round(box.max.y - box.min.y, 1), round(box.max.z - box.min.z, 1)],
        }
ue.log('TRIPO_CHECK_MESHES ' + json.dumps(out, default=str))
# metallic wiring on the fixed FBX material
try:
    mat = ED.load_asset('/Game/Workshop/TripoTest/FBX_Fixed/tripo_mat_01a2889b')
    tex = ED.load_asset('/Game/Workshop/TripoTest/FBX_Fixed/bell_r2a_metallic')
    before = GRAPH.get_material_property_input_node(mat, ue.MaterialProperty.MP_METALLIC)
    out['fbx_metallic_input_before'] = before.get_class().get_name() if before else None
    if tex:
        tex.set_editor_property('srgb', False)
        node = GRAPH.create_material_expression(mat, ue.MaterialExpressionTextureSample, -420, 220)
        node.set_editor_property('texture', tex)
        node.set_editor_property('sampler_type', ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        ok = GRAPH.connect_material_property(node, 'R', ue.MaterialProperty.MP_METALLIC)
        GRAPH.recompile_material(mat)
        ED.save_loaded_asset(tex); ED.save_loaded_asset(mat)
        after = GRAPH.get_material_property_input_node(mat, ue.MaterialProperty.MP_METALLIC)
        out['fbx_metallic_wired'] = bool(ok) and after is not None and after.get_class().get_name()
        out['fbx_textures_after'] = sorted(t.get_name() for t in GRAPH.get_material_used_textures(mat))
except Exception as e:
    out['fbx_metallic_error'] = repr(e)
ue.log('TRIPO_CHECK ' + json.dumps(out, default=str))
ue.log('TRIPO_UE_OK')
