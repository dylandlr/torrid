"""Import and round-trip the Ash Stairs native GLB derivatives into UE 5.9."""
import unreal as ue
from pathlib import Path
import sys,json,hashlib,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save
mat.DEST=dest='/Game/Workshop/Exhibits'
base=mat.ART/'Commissions/Native'
command=ue.SystemLibrary.get_command_line().lower()
if '-cicada' in command:
    mat.DEST=dest='/Game/Workshop/Sirocco'
    base=mat.ART/'Sirocco/Native'
flight='-stormflight' in command
if flight:
    mat.DEST=dest='/Game/Workshop/Flight'
    base=mat.ART/'Flight/Native'
service='-serviceworks' in command
if service:
    mat.DEST=dest='/Game/Workshop/Service'
    base=mat.ART/'Service/Native'
rows=json.loads((base/'Index.json').read_text())
verify='-checknative' in command
probe='-probenative' in command
meshes=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem) or ue.get_default_object(ue.StaticMeshEditorSubsystem)
if not verify and not ED.does_directory_exist(dest):ED.make_directory(dest)
def static(name):
    target=dest+'/'+name
    authored=flight or service or name in ('SM_Vey_S08','SM_Vey_S07','SM_Vey_Cicada')
    refresh='-repairnative' in command and authored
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
def check(mesh,row):
    assert isinstance(mesh,ue.StaticMesh)
    cfg=meshes.get_lod_build_settings(mesh,0)
    assert cfg.get_editor_property('use_full_precision_u_vs') and cfg.get_editor_property('use_high_precision_tangent_basis')
    assert not cfg.get_editor_property('recompute_normals') and cfg.get_editor_property('use_mikk_t_space')
    b=mesh.get_bounds()
    ue.log('VEY_NATIVE bounds '+str(b.origin)+' '+str(b.box_extent))
    v,idx,n,uv,tan=ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,0)
    ue.log('VEY_NATIVE counts '+str([len(l) for l in (v,idx,n,uv,tan)]))
    assert len(idx)==3*row['triangles'] and len(v)==len(n)==len(uv)==len(tan)
    assert max(abs(2*d-e) for d,e in zip((b.box_extent.x,b.box_extent.y,b.box_extent.z),row['cm']))<.04
    invalid=0
    for j,t in enumerate(tan):
        x=t.tangent_x
        if not (.98<x.x*x.x+x.y*x.y+x.z*x.z<1.02 and abs(x.x*n[j].x+x.y*n[j].y+x.z*n[j].z)<.02):
            if invalid<3:ue.log('VEY_NATIVE suspect '+str(v[j])+' UV '+str(uv[j])+' '+str(x))
            invalid+=1
    ue.log('VEY_NATIVE tangents '+row['code']+' suspect '+str(invalid)+' / '+str(len(tan)))
    assert not invalid,(row['code'],invalid)
    table={}
    def key(x,y,z):return round(x,2),round(y,2),round(z,2)
    for i,p in enumerate(v):table.setdefault(key(p.x,p.y,p.z),[]).append(i)
    found=0
    for x,y,z,a,b,c,u,w in row['probes']:
        for j in table.get(key(x,y,z),[]):
            if abs(uv[j].x-u)<.00002 and abs(uv[j].y-w)<.00002 and n[j].x*a+n[j].y*b+n[j].z*c>.995:
                found+=1;break
    ue.log('VEY_NATIVE matching XYZ N UV '+str(found))
    assert found==80,(found,row['code'])
def surface(mesh,code):
    textures={}
    for role,format in [('Base',TC.TC_BC7),('Normal',TC.TC_NORMALMAP),('MR',TC.TC_MASKS)]:
        name=f'T_Vey_{code}_{role}'
        if verify:
            tex=ED.load_asset(dest+'/'+name)
        else:
            tex=mat.texture((base/(name+'.png')).relative_to(mat.ART).as_posix(),format)
            props(tex,srgb=role=='Base',flip_green_channel=role=='Normal',max_texture_size=2048,
                  lod_bias=0,never_stream=False)
            save(tex)
        assert isinstance(tex,ue.Texture2D) and tex.blueprint_get_size_x()==tex.blueprint_get_size_y()==2048
        assert tex.get_editor_property('compression_settings')==format
        assert tex.get_editor_property('srgb')==(role=='Base') and tex.get_editor_property('flip_green_channel')==(role=='Normal')
        textures[role]=tex
    name='M_Vey_'+code
    if not verify:
        m=mat.Material(name)
        uv=m.node('TextureCoordinate',-1180,30,coordinate_index=0)
        for (role,tex),y in zip(textures.items(),(-410,-55,325)):
            node=m.node('TextureSample',-780,y,texture=tex)
            wire(uv,node,'UVs')
            if role=='MR':
                for channel,slot in [('g',MP.MP_ROUGHNESS),('b',MP.MP_METALLIC)]:
                    mask=m.node('ComponentMask',-350,300 if channel=='g' else 525,r=False,g=channel=='g',b=channel=='b',a=False)
                    wire(node,mask)
                    m.outputs[slot]=mask
            else:m.outputs[MP.MP_BASE_COLOR if role=='Base' else MP.MP_NORMAL]=node
        m.commit()
        mesh.set_material(0,m.asset)
        save(mesh)
    m=ED.load_asset(dest+'/'+name)
    assert mesh.get_material(0)==m
    for pin in (MP.MP_BASE_COLOR,MP.MP_NORMAL,MP.MP_METALLIC,MP.MP_ROUGHNESS):
        assert GRAPH.get_material_property_input_node(m,pin)
    if verify:
        assert not GRAPH.recompile_material(m)
        assert set(GRAPH.get_material_used_textures(m))==set(textures.values())
# Never silently validate a different source against an older cached import.
receipt=base/'Verified.json'
bound=json.loads(receipt.read_text()) if receipt.exists() else {}
checked={}
for row in (rows[:1] if probe else rows):
    code=row['code']
    if '-repairnative' in command and code not in ('S07','S08'):continue
    for src,h in [(base.parent/row['source'],row['original'])]+[(base/f,d) for f,d in row['files'].items()]:
        assert hashlib.sha256(src.read_bytes()).hexdigest()==h,src
    signature={'glb':row['original'],'maps':{n:h for n,h in row['files'].items() if n.endswith('.png')}}
    if code in bound and bound[code]!=signature:
        raise RuntimeError('New source for '+code+' needs a fresh asset revision. Existing UE import is bound to a different GLB or map.')
    checked[code]=signature
    mesh=static('SM_Vey_'+code)
    check(mesh,row)
    if not probe:
        if flight and code!='Roost':
            enamel=ED.load_asset('/Game/Workshop/Sirocco/M_Vey_Cicada')
            assert enamel
            if not verify:
                mesh.set_material(0,enamel)
                save(mesh)
            assert mesh.get_material(0)==enamel
        else:surface(mesh,code)
    ue.log('VEY_NATIVE PASS '+code+' '+str(row['triangles']))
if verify and not probe and '-repairnative' not in command:
    assert len(checked)==len(rows)
    receipt.write_text(json.dumps(checked,indent=2,sort_keys=True))
ue.log('VEY_NATIVE_OK')
