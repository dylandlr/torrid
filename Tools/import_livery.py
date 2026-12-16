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
def dye(tag,ed):
    m=mat.Material('M_Livery_'+tag)
    src=m.node('VertexColor',-1500,-172)
    color=m.node('Power',-1230,-174,const_exponent=2.2)
    wire(src,color,'Base')
    if tag=='Groom':
        props(m.asset,blend_mode=ue.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.18)
        tex=m.node('TextureSample',-1100,104,texture=player_dermis.texture('Weave','Locks',TC.TC_MASKS))
        m.outputs[MP.MP_OPACITY_MASK]=m.channel(tex,-668,121,'r')
        shade=(.023,.017,.015) if ed=='Brine' else (.055,.019,.014)
        color=m.binary('Multiply',-630,-229,color,m.rgb(-987,-416,shade))
    if tag=='Twill':
        tex=m.node('TextureSample',-1030,-600,texture=player_dermis.texture('Weave','Twill',TC.TC_BC7))
        color=m.binary('Multiply',-635,-287,color,tex)
    m.outputs[MP.MP_BASE_COLOR]=color
    for prop,v,y in ((MP.MP_ROUGHNESS,dict(Groom=.485,Twill=.68,Leather=.43,Brass=.32,Thread=.71)[tag],364),
                     (MP.MP_SPECULAR,.265 if tag=='Groom' else .37,516),(MP.MP_METALLIC,.8 if tag=='Brass' else 0.,678)):
        m.outputs[prop]=m.node('Constant',-368,y,r=v)
    for usage in player_dermis.USAGE:GRAPH.set_base_material_usage(m.asset,usage,True)
    m.commit()
    return m.asset

for edition in ['Brine','Marl']:
    mat.DEST=dest='/Game/Workshop/Player/'+edition
    base=mat.ART/'Player'/edition
    owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
    palette=player_dermis.build(edition,dest)
    for tag in ('Groom','Twill','Leather','Brass','Thread'):
        palette[tag]=dye(tag,edition)
    if os.getenv('TORRID_LIVERY_MATERIALS'):continue
    for key in ('Livery','Groom','Signal'):
        stem=('A_Rigger_' if key=='Signal' else 'SK_Rigger_')+key
        path=base/(stem+'.fbx')
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        info=json.loads((base/('SignalMotion.json' if key=='Signal' else key+'.json')).read_text())
        assert info.get('sha256',digest)==digest
        receipt=base/(key+'Import.json')
        if ED.does_asset_exist(dest+'/'+stem) and receipt.exists():
            assert json.loads(receipt.read_text())['sha256']==digest,'New asset name required'
        asset=fbx(stem,path,owner)
        assert asset.get_editor_property('skeleton')==owner
        tags=[];names=[]
        if key!='Signal':
            slots=asset.get_editor_property('materials')
            for j,slot in enumerate(slots):
                tag=str(slot.get_editor_property('material_slot_name')).split('.')[0]
                val=slot.copy()
                props(val,material_interface=palette[tag]);slots[j]=val;tags.append(tag)
            assert set(tags)==set(info.get('materials',info.get('slots'))),tags
            props(asset,materials=slots)
            save(asset)
            names=sorted(i.get_name() for i in asset.get_editor_property('morph_targets'))
            if key=='Groom':assert names==sorted(info['shapes']) and len(names)==38,names
        else:
            assert abs(asset.get_play_length()-3.)<.01,asset.get_play_length()
        receipt.write_text(json.dumps(dict(sha256=digest,shapes=names,slots=tags),indent=2))
        ue.log('RIGGER_READY '+edition+' '+key+' '+str(tags)+' '+str(len(names)))
ue.log('RIGGER_OK')
