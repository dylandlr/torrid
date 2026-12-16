"""Import the fitted cast and both takes into a dedicated UE 5.9 library."""
import sys,json,hashlib
from pathlib import Path
import unreal as ue
sys.path.insert(0,str(Path(__file__).parent))
import materials as mat
from materials import ED,TOOLS,GRAPH,MP,TC,wire,save,props
dest=mat.DEST='/Game/Workshop/Cast'
base=mat.ART/'Cast'
cmd=ue.SystemLibrary.get_command_line().lower()
verify='-verifycast' in cmd
if not ED.does_directory_exist(dest):ED.make_directory(dest)
usage=ue.MaterialUsage.MATUSAGE_SKELETAL_MESH
def ready(m):
    if not verify and '-onlygeometry' not in cmd:
        GRAPH.set_base_material_usage(m,usage,True)
        save(m)
    assert GRAPH.has_material_usage(m,usage)
    if verify:
        errors=GRAPH.recompile_material(m)
        if errors: raise RuntimeError(m.get_name()+str(errors))

def fbx(name,kind,skeleton=None):
    target=dest+'/'+name
    if not verify and not ED.does_asset_exist(target):
        skin=kind!=ue.StaticMesh;anim=kind==ue.AnimSequence
        opt=ue.FbxImportUI()
        props(opt,automated_import_should_detect_type=False,import_as_skeletal=skin,import_mesh=not anim,import_animations=anim,create_physics_asset=False,
              import_materials=False,import_textures=False,override_full_name=True,
              mesh_type_to_import=ue.FBXImportType.FBXIT_ANIMATION if anim else ue.FBXImportType.FBXIT_SKELETAL_MESH if skin else ue.FBXImportType.FBXIT_STATIC_MESH)
        if anim:
            props(opt,skeleton=skeleton)
            props(opt.get_editor_property('anim_sequence_import_data'),use_default_sample_rate=False,custom_sample_rate=60,remove_redundant_keys=False,import_bone_tracks=True,convert_scene=True,convert_scene_unit=True)
        elif skin:
            props(opt.get_editor_property('skeletal_mesh_import_data'),import_morph_targets=False,normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
        else:
            props(opt.get_editor_property('static_mesh_import_data'),combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False,remove_degenerates=False,
                  normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS if name.endswith("_V2") else ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,convert_scene=True,convert_scene_unit=True)
        task=props(ue.AssetImportTask(),filename=(base/(name+'.fbx')).as_posix(),destination_path=dest,destination_name=name,
                     factory=ue.FbxFactory(),automated=True,replace_existing=False,save=True,options=opt)
        TOOLS.import_asset_tasks([task])
    asset=ED.load_asset(target)
    assert isinstance(asset,kind),(name,asset)
    return asset

def look(role,slot,dim):
    label=role+'_'+slot
    maps={}
    for k,tc in [('Base',TC.TC_BC7),('MR',TC.TC_MASKS),('Normal',TC.TC_NORMALMAP)]:
        key='T_'+label+'_'+k
        if verify:tex=ED.load_asset(dest+'/'+key)
        else:
            tex=mat.texture((base/(key+'.png')).relative_to(mat.ART).as_posix(),tc)
            props(tex,srgb=k=='Base',flip_green_channel=k=='Normal',max_texture_size=dim,lod_bias=0,never_stream=False)
            save(tex)
        assert isinstance(tex,ue.Texture2D) and tex.blueprint_get_size_x()==tex.blueprint_get_size_y()==dim
        assert tex.get_editor_property('compression_settings')==tc and tex.get_editor_property('srgb')==(k=='Base')
        assert tex.get_editor_property('flip_green_channel')==(k=='Normal')
        maps[k]=tex
    key='M_Cast_'+label
    if not verify:
        m=mat.Material(key)
        coord=m.node('TextureCoordinate',-1230,60,coordinate_index=0)
        nodes={}
        for y,(k,t) in enumerate(maps.items()):
            nodes[k]=m.node('TextureSample',-790,y*370-410,texture=t)
            wire(coord,nodes[k],'UVs')
        m.outputs[MP.MP_BASE_COLOR]=nodes['Base']
        m.outputs[MP.MP_NORMAL]=nodes['Normal']
        m.outputs[MP.MP_ROUGHNESS]=m.channel(nodes['MR'],-415,-90,'g')
        m.outputs[MP.MP_METALLIC]=m.channel(nodes['MR'],-415,120,'b')
        m.outputs[MP.MP_SPECULAR]=m.node('Constant',-332,310,r=.32 if slot=='Skin' else .24 if slot=='Coat' else .41)
        m.commit()
    material=ED.load_asset(dest+'/'+key)
    ready(material)
    if verify:
        assert set(GRAPH.get_material_used_textures(material))==set(maps.values())
        for pin in [MP.MP_NORMAL,MP.MP_BASE_COLOR,MP.MP_ROUGHNESS,MP.MP_METALLIC]:assert GRAPH.get_material_property_input_node(material,pin)
    return material

catalog=base
roles=json.loads((catalog/'Roles.json').read_text(encoding='utf-8-sig'))
import re
match=re.search(r'(?:^|\s)-castroles=([a-z0-9_,]+)',cmd)
chosen=set(match[1].split(',')) if match else {k.lower() for k in roles}
assert chosen and chosen.issubset({k.lower() for k in roles})
for role in roles:
    if role.lower() not in chosen:continue
    assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,39}',role)
    base=catalog/role
    record=json.loads((base/'Bind.json').read_text())
    receipt=base/'Verified.json'
    signatures={**record['maps'],**record['fbx']}
    if receipt.exists():assert json.loads(receipt.read_text())['hashes']==signatures,role+' requires a new asset revision'
    for f,signature in signatures.items():assert hashlib.sha256((base/f).read_bytes()).hexdigest()==signature
    # Keep a pending receipt until a separate process has reloaded and verified the packages.
    pending=base/'Pending.json'
    if not receipt.exists():
        if pending.exists():assert json.loads(pending.read_text())==signatures,'Interrupted import has different inputs'
        elif verify:raise ValueError('Run Import before Verify for '+role)
        else:
            for f in signatures:
                assert not ED.does_asset_exist(dest+'/'+Path(f).stem),'Asset ID already in use: '+f
            pending.write_text(json.dumps(signatures,indent=2))
    if receipt.exists() and not verify and ED.does_asset_exist(dest+'/SK_'+role):
        ue.log('CAST_PASS existing '+role+' will be checked by Verify')
        continue
    palette={k:look(role,k,w) for k,w in [('Coat',4096),('Skin',2048),('Wire',1024)]}
    mesh=fbx('SK_'+role,ue.SkeletalMesh)
    slots=mesh.get_editor_property('materials')
    assert len(slots)==3
    for index,slot in enumerate(slots):
        label=str(slot.get_editor_property('material_slot_name')).split('.')[0]
        if not verify:
            change=slot.copy()
            props(change,material_interface=palette[label]);slots[index]=change
        else:assert slot.get_editor_property('material_interface')==palette[label]
    sk=mesh.get_editor_property('skeleton')
    if not verify:
        props(mesh,materials=slots);save(sk);save(mesh)
    comp=ue.SkeletalMeshComponent();comp.set_skinned_asset_and_update(mesh)
    count=comp.get_num_bones()
    names=[str(comp.get_bone_name(i)) for i in range(count)]
    assert set(names)==set(record['bones']),(role,names)
    times={}
    for prefix,want in [('A_',8.),('A_Reply_',(record['voice_frames']-1)/60.)]:
        clip=fbx(prefix+role,ue.AnimSequence,sk)
        assert clip.get_editor_property('skeleton')==sk
        times[prefix+role]=clip.get_play_length()
        assert abs(clip.get_play_length()-want)<.04,(times,want)
    height=mesh.get_bounds().box_extent.z*2
    assert abs(height-record['height_cm'])<4.,height
    if verify:receipt.write_text(json.dumps(dict(hashes=signatures,bones=names,seconds=times,height=height),indent=2))
    if verify and pending.exists():pending.unlink()
    ue.log(f'CAST_PASS {role} {count} bones height {height} {times}')
ue.log('CAST_OK')
