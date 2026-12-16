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
D=mat.ART/'Player/Sable'
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
records={}
def tile(stem,kind,ed):
    group=ed if stem.startswith('Skin') else 'Shared'
    filename=('Sable/'+ed+'/' if group==ed else 'Sable/')+stem+'.png'
    src=mat.ART/'Player'/filename
    prior=mat.DEST
    mat.DEST=ROOT+'Sable/'+group
    path=mat.DEST+'/'+stem
    try:
        previous=D/'Textures.json'
        if ED.does_asset_exist(path) and previous.exists():
            before=json.loads(previous.read_text()).get(path)
            if before:assert before['sha256']==hashfile(src),'changed source requires revision '+path
        if ED.does_asset_exist(path):
            t=read(path,ue.Texture2D)
        else:
            t=mat.texture('Player/'+filename,kind)
        props(t,srgb=kind==TC.TC_BC7,lod_bias=0,max_texture_size=4096,never_stream=True,
              lod_group=ue.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if kind==TC.TC_NORMALMAP else ue.TextureGroup.TEXTUREGROUP_CHARACTER)
        save(t)
        assert t.blueprint_get_size_x()==4096==t.blueprint_get_size_y(),path
        assert t.get_editor_property('compression_settings')==kind
        assert t.get_editor_property('srgb')==(kind==TC.TC_BC7)
        assert t.get_editor_property("never_stream")
        records[path]=dict(resident=True,sha256=hashfile(src),mode=str(kind),srgb=kind==TC.TC_BC7)
        return t
    finally:mat.DEST=prior

def material(tag,ed):
    m=mat.Material('M_Sable_'+tag)
    def scalar(prop,v,y):m.outputs[prop]=m.node('Constant',-220,y,r=v)
    def paint():
        vc=m.node('VertexColor',-1980,-875)
        c=m.node('Power',-1640,-875,const_exponent=2.2)
        wire(vc,c,'Base')
        return c
    def sample(stem,kind,y):
        return m.node('TextureSample',-1760,y,texture=tile(stem,kind,ed))
    if tag=='Sclera':
        m.outputs[MP.MP_BASE_COLOR]=sample('VeilBase',TC.TC_BC7,-470)
        scalar(MP.MP_ROUGHNESS,.31,80)
        scalar(MP.MP_SPECULAR,.18,310)
    elif tag=='Iris':
        tex=m.node('TextureSample',-1760,-560,texture=read(ROOT+'Loom/Shared/StromaBase',ue.Texture2D))
        tint=(.87,.75,.63) if ed=='Brine' else (.69,.43,.4)
        m.outputs[MP.MP_BASE_COLOR]=m.binary('Multiply',-944,-465,tex,m.rgb(-1520,-177,tint))
        scalar(MP.MP_ROUGHNESS,.35,0)
        scalar(MP.MP_SPECULAR,.23,235)
    elif tag in ('Lash','Whisker'):
        props(m.asset,two_sided=True)
        m.outputs[MP.MP_BASE_COLOR]=paint()
        scalar(MP.MP_ROUGHNESS,.47 if tag=='Whisker' else .62,0)
        scalar(MP.MP_SPECULAR,.30 if tag=='Whisker' else .15,211)
    else:raise ValueError(tag)
    for usage in player_dermis.USAGE:GRAPH.set_base_material_usage(m.asset,usage,True)
    m.commit()
    return m.asset

for ed in ['Brine','Marl']:
    mat.DEST=dest=ROOT+ed
    owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
    palette={tag:read(dest+'/M_Kohl_'+tag,ue.Material) for tag in ('Fold','Meniscus')}
    for tag in ('Head','VeyFace','Groom','Cornea'):
        palette[tag]=read(dest+'/M_Loom_'+tag,ue.Material)
    for tag in (['Sclera','Iris','Lash']+(['Whisker'] if ed=='Brine' else [])):
        palette[tag]=material(tag,ed)
    folder=D/ed
    saved={}
    for key,fb,src in [('Sable','SK_Rigger_Sable','Sculpt')]:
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
        ue.log('SABLE_READY '+ed+' '+key+' '+str(names)+' '+str(len(shapes)))
    receipt.write_text(json.dumps(saved,indent=2))
(D/'Textures.json').write_text(json.dumps(records,indent=2))
ue.log('SABLE_OK')

