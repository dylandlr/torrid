"""Import a separate player edition. Share the camera hand skeleton and check all body followers."""
import unreal as ue
from pathlib import Path
import sys,json,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save
import os,re
verify=False
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj

def fbx(name,path,bind=None):
    target=dest+'/'+name
    kind=ue.SkeletalMesh if name.startswith('SK_') else ue.AnimSequence
    if ED.does_asset_exist(target) or verify:return read(target,kind)
    opt=ue.FbxImportUI()
    skin=kind==ue.SkeletalMesh
    props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,
        import_mesh=skin,import_animations=not skin,create_physics_asset=False,
        import_materials=False,import_textures=False,override_full_name=True,
        mesh_type_to_import=(ue.FBXImportType.FBXIT_SKELETAL_MESH if skin else ue.FBXImportType.FBXIT_ANIMATION))
    if skin:
        if bind:props(opt,skeleton=bind)
        obj=opt.get_editor_property('skeletal_mesh_import_data')
        props(obj,vertex_color_import_option=ue.VertexColorImportOption.REPLACE,import_morph_targets=True,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,
              convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
    else:
        props(opt,skeleton=bind)
        obj=opt.get_editor_property('anim_sequence_import_data')
        props(obj,use_default_sample_rate=False,custom_sample_rate=60,remove_redundant_keys=False,
              import_bone_tracks=True,convert_scene=True,convert_scene_unit=True)
    job=props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=dest,destination_name=name,
              factory=ue.FbxFactory(),automated=True,replace_existing=False,save=True,options=opt)
    TOOLS.import_asset_tasks([job])
    ue.log('TORRID_ARMS_LOAD '+name+' '+str([i.get_name() for i in job.get_objects()]))
    return read(target,kind)



import hashlib,player_dermis
ROOT='/Game/Workshop/Player/'
D=mat.ART/'Player/Silk'
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def surface(tag,roughness,specular,metal):
    m=mat.Material('M_Silk_'+tag)
    vc=m.node('VertexColor',-1140,-310)
    rgb=m.node('Power',-650,-310,const_exponent=2.2)
    wire(vc,rgb,'Base')
    m.outputs[MP.MP_BASE_COLOR]=rgb
    m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-450,0,r=roughness)
    m.outputs[MP.MP_SPECULAR]=m.node('Constant',-450,190,r=specular)
    m.outputs[MP.MP_METALLIC]=m.node('Constant',-450,390,r=metal)
    props(m.asset,two_sided=True)
    for usage in player_dermis.USAGE:GRAPH.set_base_material_usage(m.asset,usage,True)
    m.commit()
    return m.asset
for ed in ['Brine','Marl']:
    mat.DEST=dest=ROOT+ed
    owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
    base=read(dest+'/SK_Rigger_Enamel',ue.SkeletalMesh)
    palette={str(s.get_editor_property('material_slot_name')).split('.')[0]:s.get_editor_property('material_interface') for s in base.get_editor_property('materials')}
    assert all(palette.values())
    palette['Silk']=surface('Scalp',.43,.32,0.)
    palette['Brow']=surface('Brow',.54,.23,0.)
    palette['Chased']=surface('Chased',.282,.46,.86)
    if ed=='Marl':palette['Faience']=surface('Faience',.176,.46,.075)
    folder=D/ed
    saved={}
    for key,fb,src in [('Silk','SK_Rigger_Silk','Sculpt')]:
        stem='SK_Rigger_'+key
        file=folder/(fb+'.fbx')
        meta=json.loads((folder/(src+'.json')).read_text())
        assert hashfile(file)==meta['sha256']
        receipt=folder/'Import.json'
        if ED.does_asset_exist(dest+'/'+stem) and receipt.exists():
            history=json.loads(receipt.read_text())
            if key in history:assert history[key]['sha256']==meta['sha256']
        obj=fbx(stem,file,owner)
        assert obj.get_editor_property('skeleton')==owner
        slots=obj.get_editor_property('materials')
        names=[]
        for j,slot in enumerate(slots):
            tag=str(slot.get_editor_property('material_slot_name')).split('.')[0]
            val=slot.copy()
            props(val,material_interface=palette[tag]);slots[j]=val;names.append(tag)
        assert set(names)==set(meta['slots']),names
        props(obj,materials=slots)
        save(obj)
        shapes=sorted(i.get_name() for i in obj.get_editor_property('morph_targets'))
        assert len(shapes)==38 and shapes==sorted(meta['shapes'])
        saved[key]=dict(sha256=meta['sha256'],shapes=shapes,slots=names)
        ue.log('SILK_READY '+ed+' '+key+' '+str(names)+' '+str(len(shapes)))
    receipt.write_text(json.dumps(saved,indent=2))
ue.log('SILK_OK')
