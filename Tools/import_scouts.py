"""Import only the three scout meshes. Reuse the exact leader material."""
import json,sys,hashlib,unreal as ue
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from materials import ART, ED, TOOLS, props, save
base=ART/'Copper/Native'
dest='/Game/Workshop/Flight'
verify='-checknative' in ue.SystemLibrary.get_command_line().lower()
meshes=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem) or ue.get_default_object(ue.StaticMeshEditorSubsystem)
results={}
for row in json.loads((base/'ScoutSources.json').read_text()):
    code=row['code']
    assert code in ('Carapace','WingL','WingR')
    leader=ED.load_asset(dest+'/SM_Vey_'+code)
    name='SM_Vey_Scout'+code
    fbx=base/(name+'.fbx')
    assert hashlib.sha256(fbx.read_bytes()).hexdigest()==row['sha256']
    if not verify:
        opt=ue.FbxImportUI()
        props(opt,automated_import_should_detect_type=False,import_as_skeletal=False,import_mesh=True,
              import_animations=False,import_materials=False,import_textures=False,override_full_name=True,
              mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH)
        props(opt.get_editor_property('static_mesh_import_data'),combine_meshes=True,auto_generate_collision=False,
              generate_lightmap_u_vs=False,remove_degenerates=False,convert_scene=True,convert_scene_unit=True,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        job=props(ue.AssetImportTask(),filename=fbx.as_posix(),destination_path=dest,destination_name=name,
                  factory=ue.FbxFactory(),automated=True,replace_existing=True,replace_existing_settings=True,save=False,options=opt)
        TOOLS.import_asset_tasks([job])
        mesh=job.get_objects()[0]
        assert mesh.get_name()==name
        cfg=meshes.get_lod_build_settings(mesh,0)
        props(cfg,use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,
              recompute_tangents=False,use_mikk_t_space=True,remove_degenerates=False,generate_lightmap_u_vs=False)
        meshes.set_lod_build_settings(mesh,0,cfg)
        mesh.set_material(0,leader.get_material(0))
        save(mesh)
    mesh=ED.load_asset(dest+'/'+name)
    assert mesh.get_material(0) and mesh.get_material(0)==leader.get_material(0)
    if verify:
        v,idx,n,uv,tan=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
        assert len(idx)==3*row['triangles'] and len(v)==len(n)==len(uv)==len(tan)
        cfg=meshes.get_lod_build_settings(mesh,0)
        assert cfg.get_editor_property('use_full_precision_u_vs') and cfg.get_editor_property('use_high_precision_tangent_basis')
        a,b=mesh.get_bounds(),leader.get_bounds()
        delta=max(abs(getattr(c,k)-getattr(d,k)) for c,d in [(a.origin,b.origin),(a.box_extent,b.box_extent)] for k in 'xyz')
        assert delta<1.,(code,delta)
        results[code]=dict(triangles=len(idx)//3,full=row['full'],max_bounds_delta_cm=delta,material=mesh.get_material(0).get_path_name())
        ue.log('SCOUT '+str(results[code]))
if verify:
    assert len(results)==3
    saved=10*sum(p['full']-p['triangles'] for p in results.values())
    assert saved>=380000
    (base/'Scouts.json').write_text(json.dumps(results,indent=2))
    ue.log('SCOUT saved '+str(saved))
ue.log('SCOUT_OK')

