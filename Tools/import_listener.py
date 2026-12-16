"""Load the cast mechanism into Unreal, preserving all three PBR maps."""
import os,re,sys,json,hashlib
from pathlib import Path
import unreal as ue
sys.path.insert(0,str(Path(__file__).parent))
import materials as mat
from materials import ED,TOOLS,GRAPH,MP,TC,wire,save,props
dest=mat.DEST='/Game/Workshop/Listener'
base=mat.ART/'Listener'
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
            props(opt.get_editor_property('anim_sequence_import_data'),use_default_sample_rate=False,custom_sample_rate=30,remove_redundant_keys=False,import_bone_tracks=True,convert_scene=True,convert_scene_unit=True)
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
    key='M_'+label
    if not verify:
        m=mat.Material(key)
        props(m.asset,two_sided=False)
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


mesh=fbx('SK_Listener',ue.SkeletalMesh)
bind=mesh.get_editor_property('skeleton')
assert bind
if not verify:save(bind)
component=ue.SkeletalMeshComponent()
component.set_skinned_asset_and_update(mesh)
bones=[str(component.get_bone_name(i)) for i in range(component.get_num_bones())]
ue.log('LISTENER_BONES '+str(bones))
assert len(bones)==19 and len([n for n in bones if n.startswith('Shoe')])==6
slots=mesh.get_editor_property('materials')
assert len(slots)==1
surface=look('Listener','Shell',2048)
if not verify:
    slot=slots[0].copy()
    props(slot,material_interface=surface)
    slots[0]=slot
    props(mesh,materials=slots)
    save(mesh)
assert mesh.get_editor_property('materials')[0].get_editor_property('material_interface')==surface
walk=fbx('A_Listener',ue.AnimSequence,bind)
assert walk.get_editor_property('skeleton')==bind
assert abs(walk.get_play_length()-1.)<.001
ue.log('LISTENER_OK 19 bones 30 Hz')
