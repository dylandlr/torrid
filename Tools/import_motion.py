"""Import the fitted cast and both takes into a dedicated UE 5.9 library."""
import os,re,sys,json,hashlib
from pathlib import Path
import unreal as ue
sys.path.insert(0,str(Path(__file__).parent))
import materials as mat
from materials import ED,TOOLS,GRAPH,MP,TC,wire,save,props
dest=mat.DEST='/Game/Workshop/Motion'
base=mat.ART/'Motion'
edition=os.environ.get('TORRID_TAKE','')
if edition:
    assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,35}',edition)
    base=base/'Editions'/edition
    mat.DEST=dest=dest+'/Editions/'+edition
cmd=ue.SystemLibrary.get_command_line().lower()
verify='-verifymotion' in cmd
if not ED.does_directory_exist(dest):ED.make_directory(dest)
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
            if skeleton:props(opt,skeleton=skeleton)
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


usage=ue.MaterialUsage.MATUSAGE_SKELETAL_MESH
def ready(m):
    if not verify and '-onlygeometry' not in cmd:
        GRAPH.set_base_material_usage(m,usage,True)
        save(m)
    assert GRAPH.has_material_usage(m,usage)
    if verify:
        errors=GRAPH.recompile_material(m)
        if errors: raise RuntimeError(m.get_name()+str(errors))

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
    key='M_Outfit_'+label
    if not verify:
        m=mat.Material(key)
        props(m.asset,two_sided=True)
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


items=json.loads((base/'Takes.json').read_text())
cfg=json.loads((base/'Choreography.json').read_text(encoding='utf-8-sig'))
layered=cfg.get('layered',[])
skeletons={}
for actor in layered:
    outfit=json.loads((base/(actor+'_Outfit.json')).read_text())
    original=ED.load_asset('/Game/Workshop/Cast/SK_'+actor)
    palette={str(a.get_editor_property('material_slot_name')).split('.')[0]:a.get_editor_property('material_interface') for a in original.get_editor_property('materials')}
    palette.update({k:look('Loom',k,2048) for k in ('Cicada','Twill')})
    for name,entry in outfit.items():
        key=entry['key']
        assert hashlib.sha256((base/(key+'.fbx')).read_bytes()).hexdigest()==entry['sha256']
        mesh=fbx(key,ue.SkeletalMesh,skeletons.get(actor))
        if name=='Body':
            skeletons[actor]=mesh.get_editor_property('skeleton')
            assert skeletons[actor] is not None,'Missing body skeleton'
            if not verify:save(skeletons[actor])
        check_component=ue.SkeletalMeshComponent()
        check_component.set_skinned_asset_and_update(mesh)
        bone_names={str(check_component.get_bone_name(i)) for i in range(check_component.get_num_bones())}
        assert {'silk0','silk4','thigh_L','foot_R','pelvis','head'}.issubset(bone_names),(key,bone_names)
        assert mesh.get_editor_property('skeleton')==skeletons[actor]
        slots=mesh.get_editor_property('materials')
        assert slots
        for j,slot in enumerate(slots):
            tag=str(slot.get_editor_property('material_slot_name')).split('.')[0]
            material=palette[tag]
            if not verify:
                val=slot.copy();props(val,material_interface=material);slots[j]=val
            else:assert slot.get_editor_property('material_interface')==material,(key,tag)
        if not verify:props(mesh,materials=slots);save(mesh)
        ue.log('MOTION_PASS separated '+key)
for actor in cfg.get('profiles',{}):
    if actor in layered:continue
    if actor not in cfg['actors']:continue
    key='SK_EX_'+actor
    original=ED.load_asset('/Game/Workshop/Cast/SK_'+actor)
    skeleton=original.get_editor_property('skeleton')
    body=fbx(key,ue.SkeletalMesh,skeleton)
    assert body.get_editor_property('skeleton')==skeleton
    expected={str(a.get_editor_property('material_slot_name')):a.get_editor_property('material_interface') for a in original.get_editor_property('materials')}
    slots=body.get_editor_property('materials')
    assert len(slots)==len(expected)
    for j,x in enumerate(slots):
        wanted=expected[str(x.get_editor_property('material_slot_name'))]
        if verify:assert x.get_editor_property('material_interface')==wanted
        else:
            val=x.copy();props(val,material_interface=wanted);slots[j]=val
    if not verify:props(body,materials=slots);save(body)
    ue.log('MOTION_PASS wardrobe '+actor)
receipt=base/'Verified.json'
pending=base/'Pending.json'
if (receipt.exists() or pending.exists()):
    checked=json.loads((receipt if receipt.exists() else pending).read_text())
    assert all(checked[k]['hash']==item['hash'] for k,item in items.items() if k in checked),'Use a fresh take ID'
if not verify:pending.write_text(json.dumps(items))
for k,item in items.items():
    actor=item['actor']
    key='A_EX_'+k
    assert hashlib.sha256((base/(key+'.fbx')).read_bytes()).hexdigest()==item['hash']
    mesh=ED.load_asset('/Game/Workshop/Cast/SK_'+actor)
    sk=skeletons.get(actor) or mesh.get_editor_property('skeleton')
    clip=fbx(key,ue.AnimSequence,sk)
    assert clip.get_editor_property('skeleton')==sk
    assert abs(clip.get_play_length()-item['seconds'])<.019,k
    if not verify:
        for frame,label in item['markers']:
            # Preserve contact labels and timing for animation blueprints.
            if label.startswith('plant'):
                lib=getattr(ue,'AnimationLibrary',None)
                if lib and hasattr(lib,'add_animation_sync_marker') and hasattr(lib,'get_animation_sync_markers'):
                    if not any(str(m.get_editor_property('marker_name'))==label for m in lib.get_animation_sync_markers(clip)):
                        lib.add_animation_sync_marker(clip,label,frame/60.,'1')
        save(clip)
    ue.log('MOTION_PASS '+k+' '+str(clip.get_play_length()))
if verify and pending.exists():pending.unlink()
if verify:receipt.write_text(json.dumps(items,indent=2))
ue.log('MOTION_OK')
