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
D=mat.ART/'Player/Flax'
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def silver():
    # Finer, curved whiskers cover less screen area. Adjust the diffuse
    # pigment in linear space while keeping roots black and highlights bounded.
    m=mat.Material('M_Flax_Whisker')
    vc=m.node('VertexColor',-1640,-390)
    dye=m.node('Power',-1320,-390,const_exponent=2.2)
    wire(vc,dye,'Base')
    a=m.binary('Multiply',-1030,-490,dye,5.4)
    b=m.binary('Multiply',-1030,-180,dye,4.7)
    den=m.binary('Add',-755,-180,b,1.)
    m.outputs[MP.MP_BASE_COLOR]=m.binary('Divide',-475,-390,a,den)
    m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-475,-70,r=.485)
    m.outputs[MP.MP_SPECULAR]=m.node('Constant',-475,126,r=.30)
    for usage in player_dermis.USAGE:GRAPH.set_base_material_usage(m.asset,usage,True)
    m.commit()
    return m.asset
for ed in ['Brine','Marl']:
    if ed=='Marl' and '-flaxbeardonly' in ue.SystemLibrary.get_command_line().lower():continue
    mat.DEST=dest=ROOT+ed
    owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
    base=read(dest+'/SK_Rigger_Silk',ue.SkeletalMesh)
    palette={str(s.get_editor_property('material_slot_name')).split('.')[0]:s.get_editor_property('material_interface') for s in base.get_editor_property('materials')}
    assert all(palette.values())
    if ed=='Brine':palette['Whisker']=silver()
    folder=D/ed
    saved={}
    for key,fb,src in [('Flax','SK_Rigger_Flax','Sculpt')]:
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
        if ed=='Brine':
            assert obj.get_editor_property('materials')[names.index('Whisker')].get_editor_property('material_interface').get_name()=='M_Flax_Whisker'
        shapes=sorted(i.get_name() for i in obj.get_editor_property('morph_targets'))
        assert len(shapes)==38 and shapes==sorted(meta['shapes'])
        saved[key]=dict(sha256=meta['sha256'],shapes=shapes,slots=names,materials={k:palette[k].get_name() for k in names})
        ue.log('FLAX_READY '+ed+' '+key+' '+str(names)+' '+str(len(shapes)))
    receipt.write_text(json.dumps(saved,indent=2))
ue.log('FLAX_OK')
