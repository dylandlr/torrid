"""Import and round-trip the Ash Stairs building modules into UE 5.9."""
import unreal as ue
from pathlib import Path
import os,re,sys,json,hashlib,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save
mat.DEST=dest='/Game/Workshop/Exchange'
base=mat.ART/'Exchange/Native'
batch=os.environ.get('TORRID_BLOCK','')
if batch:
    assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,35}',batch)
    base=base.parent/'Editions'/batch/'Native'
    mat.DEST=dest=dest+'/Editions/'+batch
command=ue.SystemLibrary.get_command_line().lower()
rows=json.loads((base.parent/'Meshes.json').read_text())
verify='-checknative' in command
probe='-probenative' in command
meshes=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem) or ue.get_default_object(ue.StaticMeshEditorSubsystem)
if not verify and not ED.does_directory_exist(dest):ED.make_directory(dest)
def static(name):
    target=dest+'/'+name
    authored=True
    refresh=False
    if not verify and (refresh or not ED.does_asset_exist(target)):
        opt=ue.FbxImportUI()
        props(opt,automated_import_should_detect_type=False,import_as_skeletal=False,import_mesh=True,
            import_animations=False,import_materials=False,import_textures=False,override_full_name=True,
            mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH)
        props(opt.get_editor_property('static_mesh_import_data'),combine_meshes=True,
              auto_generate_collision=False,generate_lightmap_u_vs=False,remove_degenerates=False,
              normal_import_method=(ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS if authored else ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS),
              convert_scene=True,convert_scene_unit=True)
        job=props(ue.AssetImportTask(),filename=(base/(name+'.fbx')).as_posix(),destination_path=dest,destination_name=name,
                  factory=ue.FbxFactory(),automated=True,replace_existing=refresh,replace_existing_settings=refresh,save=False,options=opt)
        TOOLS.import_asset_tasks([job])
        mesh=job.get_objects()[0]
        assert mesh.get_name()==name
        config=meshes.get_lod_build_settings(mesh,0)
        props(config,use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,
              recompute_tangents=not authored,use_mikk_t_space=True,remove_degenerates=False,generate_lightmap_u_vs=False)
        meshes.set_lod_build_settings(mesh,0,config)
        save(mesh)
    return ED.load_asset(target)

def surface(k,desc):
    src,col,rough,metal,glow,scale,avg=desc
    key='M_EX_'+k
    maps=[ED.load_asset('/Game/Workshop/Sirocco/T_Dust_'+src+'_'+s) for s in ['B','N','ORM']]
    assert all(maps)
    if not verify and not ED.does_asset_exist(dest+'/'+key):
        m=mat.Material(key)
        rgb=[((int(col[i:i+2],16)/255+.055)/1.055)**2.4 for i in [0,2,4]]
        tint=m.rgb(-810,-80,[v/x for v,x in zip(rgb,avg)])
        a,b,c=[m.node('TextureSample',-1140,y,texture=t) for t,y in zip(maps,[-365,120,535])]
        diffuse=m.binary('Multiply',-480,-240,a,tint)
        grit=m.binary('LinearInterpolate',-437,169,m.node('Constant',-795,117,r=rough),m.channel(c,-774,413,'g'),const_alpha=.29)
        m.outputs={MP.MP_BASE_COLOR:diffuse,MP.MP_NORMAL:b,MP.MP_ROUGHNESS:grit,MP.MP_METALLIC:m.node('Constant',-453,364,r=metal),
            MP.MP_AMBIENT_OCCLUSION:m.channel(c,-480,565,'r')}
        if glow:m.outputs[MP.MP_EMISSIVE_COLOR]=m.binary('Multiply',-259,-510,diffuse,glow)
        m.commit()
    result=ED.load_asset(dest+'/'+key)
    assert result
    if verify:
        assert set(GRAPH.get_material_used_textures(result))==set(maps),key
        assert not GRAPH.recompile_material(result)
    return result
manifest=base.parent/'Imported.json'
signature=hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
if manifest.exists():assert json.loads(manifest.read_text())['signature']==signature,'Use a new package revision'
pending=base.parent/'Pending.json'
if pending.exists():assert pending.read_text()==signature
if not verify and not manifest.exists():pending.write_text(signature)
palette={k:surface(k,s) for k,s in rows['surfaces'].items()}
metrics={}
for name,row in rows['assets'].items():
    key='SM_EX_'+name
    assert hashlib.sha256((base/(key+'.fbx')).read_bytes()).hexdigest()==row['sha']
    obj=static(key)
    assert isinstance(obj,ue.StaticMesh)
    labels=[str(slot.get_editor_property('material_slot_name')).split('.')[0] for slot in obj.get_editor_property('static_materials')]
    assert set(labels)==set(row['materials']),(name,labels,row['materials'])
    for idx,k in enumerate(labels):
        if verify:assert obj.get_material(idx)==palette[k]
        else:obj.set_material(idx,palette[k])
    if not verify:
        # Use the triangle shell for complex queries so entrances and stair openings stay clear.
        body=obj.get_editor_property('body_setup')
        props(body,collision_trace_flag=ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        save(obj)
    else:
        assert obj.get_editor_property('body_setup').get_editor_property('collision_trace_flag')==ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    box=obj.get_bounds()
    conf=meshes.get_lod_build_settings(obj,0)
    assert conf.get_editor_property('use_full_precision_u_vs')
    metrics[name]=dict(materials=labels,centre=box.origin.to_tuple(),extent=box.box_extent.to_tuple(),vertices=meshes.get_number_verts(obj,0))
    assert metrics[name]['vertices']>10
    ue.log('EX_PASS '+name+' '+str(box.origin)+' '+str(box.box_extent))
if verify:manifest.write_text(json.dumps(dict(signature=signature,metrics=metrics),indent=2))
if verify and pending.exists():pending.unlink()
ue.log('EX_OK')
