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
D=mat.ART/'Player/Loom'
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
records={}
def tile(stem,kind,ed):
    group=ed if stem.startswith('Skin') else 'Shared'
    filename=('Loom/'+ed+'/' if group==ed else 'Loom/')+stem+'.png'
    src=mat.ART/'Player'/filename
    prior=mat.DEST
    mat.DEST=ROOT+'Loom/'+group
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
    m=mat.Material('M_Loom_'+tag)
    def scalar(prop,v,y):m.outputs[prop]=m.node('Constant',-220,y,r=v)
    def paint():
        vc=m.node('VertexColor',-1980,-875)
        c=m.node('Power',-1640,-875,const_exponent=2.2)
        wire(vc,c,'Base')
        return c
    def sample(stem,kind,y):
        return m.node('TextureSample',-1760,y,texture=tile(stem,kind,ed))
    if tag=='Cornea':
        props(m.asset,blend_mode=ue.BlendMode.BLEND_TRANSLUCENT,
              translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        m.outputs[MP.MP_BASE_COLOR]=m.rgb(-470,-550,(.013,.018,.02))
        scalar(MP.MP_ROUGHNESS,.073,-252)
        scalar(MP.MP_SPECULAR,.35,-57)
        rim=m.node('Fresnel',-1040,184,exponent=5.,base_reflect_fraction=0.)
        m.outputs[MP.MP_OPACITY]=m.binary('Add',-422,205,m.binary('Multiply',-742,195,rim,.25),.085)
        # Window catchlight over the curved dome, isolated from the iris.
        view=m.node('CameraVectorWS',-2030,573)
        normal=m.node('PixelNormalWS',-1435,435)
        direction=m.binary('Add',-1730,610,view,m.rgb(-2050,791,(.083,-.205,.257)))
        half=m.node('Normalize',-1470,639)
        wire(direction,half)
        incidence=m.binary('DotProduct',-1180,579,normal,half)
        shine=m.node('Power',-895,577,const_exponent=625.)
        wire(incidence,shine,'Base')
        m.outputs[MP.MP_EMISSIVE_COLOR]=m.binary('Multiply',-475,540,shine,m.rgb(-920,802,(18.,17.,15.)))
    elif tag=='Iris':
        tex=sample('StromaBase',TC.TC_BC7,-560)
        tint=(1.17,1.12,1.06) if ed=='Brine' else (1.05,.81,.74)
        m.outputs[MP.MP_BASE_COLOR]=m.binary('Multiply',-944,-465,tex,m.rgb(-1520,-177,tint))
        scalar(MP.MP_ROUGHNESS,.35,0)
        scalar(MP.MP_SPECULAR,.23,235)
    elif tag in ('Twill','Leather','Head'):
        stem={'Twill':'Weft','Leather':'Grain','Head':'Skin'}[tag]
        tex=sample(stem+'Base',TC.TC_BC7,-560)
        rgb=tex if tag=='Head' else m.binary('Multiply',-1070,-563,tex,paint())
        masks=sample(stem+'Masks',TC.TC_MASKS,0)
        normal=sample(stem+'Normal',TC.TC_NORMALMAP,680)
        m.outputs[MP.MP_BASE_COLOR]=rgb
        m.outputs[MP.MP_NORMAL]=normal
        m.outputs[MP.MP_AMBIENT_OCCLUSION]=m.channel(masks,-840,28,'r')
        m.outputs[MP.MP_ROUGHNESS]=m.channel(masks,-840,209,'g')
        scalar(MP.MP_SPECULAR,{'Twill':.31,'Head':.29,'Leather':.39}[tag],490)
        if tag=='Head':
            props(m.asset,shading_model=ue.MaterialShadingModel.MSM_SUBSURFACE)
            skin=m.channel(masks,-1200,370,'b')
            scatter=m.binary('Multiply',-901,-272,tex,m.rgb(-1398,-293,(.35,.215,.16)))
            m.outputs[MP.MP_SUBSURFACE_COLOR]=m.binary('Multiply',-347,-243,scatter,skin)
            m.outputs[MP.MP_OPACITY]=player_dermis.blend(m,-322,670,m.node('Constant',-783,705,r=1.),.905,skin)
        elif tag=='Twill':
            props(m.asset,shading_model=ue.MaterialShadingModel.MSM_CLOTH)
            m.outputs[MP.MP_SUBSURFACE_COLOR]=m.binary('Multiply',-504,-225,rgb,.32)
            scalar(MP.MP_CUSTOM_DATA0,.26,736)
        else:
            m.outputs[MP.MP_METALLIC]=m.channel(masks,-880,353,'b')
    elif tag=='Groom':
        props(m.asset,blend_mode=ue.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.18)
        masks=sample('StrandMasks',TC.TC_MASKS,0)
        m.outputs[MP.MP_NORMAL]=sample('StrandNormal',TC.TC_NORMALMAP,680)
        m.outputs[MP.MP_OPACITY_MASK]=m.channel(masks,-787,0,'r')
        m.outputs[MP.MP_ROUGHNESS]=m.channel(masks,-787,201,'g')
        val=m.channel(masks,-1135,398,'b')
        hair=m.binary('Multiply',-1210,-749,paint(),m.rgb(-1675,-532,(.034,.028,.024) if ed=='Brine' else (.079,.026,.021)))
        m.outputs[MP.MP_BASE_COLOR]=m.binary('Multiply',-544,-432,hair,val)
        scalar(MP.MP_SPECULAR,.31,483)
    elif tag=='VeyFace':
        m.outputs[MP.MP_BASE_COLOR]=m.binary('Multiply',-825,-501,paint(),m.rgb(-1240,-362,(1.04,1.19,1.18) if ed=='Brine' else (1.06,1.32,1.30)))
        scalar(MP.MP_ROUGHNESS,.565,0)
        scalar(MP.MP_SPECULAR,.27,211)
    elif tag=='Brass':
        m.outputs[MP.MP_BASE_COLOR]=paint()
        scalar(MP.MP_METALLIC,.96,353)
        scalar(MP.MP_ROUGHNESS,.305,58)
    else:raise ValueError(tag)
    for usage in player_dermis.USAGE:GRAPH.set_base_material_usage(m.asset,usage,True)
    m.commit()
    if tag=='Cornea':
        props(m.asset,two_sided=False);save(m.asset)
    return m.asset

for ed in ['Brine','Marl']:
    mat.DEST=dest=ROOT+ed
    owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
    palette={tag:read(dest+'/M_Orbit_'+tag,ue.Material) for tag in ('Sclera',)}
    palette['Thread']=read(dest+'/M_Livery_Thread',ue.Material)
    for tag in ('Head','Twill','Leather','Brass','VeyFace','Groom','Iris','Cornea'):
        palette[tag]=material(tag,ed)
    folder=D/ed
    saved={}
    for key,fb,src in [('LoomBeard' if ed=='Brine' else 'LoomFinish','SK_Rigger_Loom','Sculpt'),('LoomCoat','SK_Rigger_LoomCoat','LoomCoat'),('Fiber','SK_Fiber','Fiber')]:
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
        if key=='LoomFinish':assert len(shapes)==38 and shapes==sorted(meta['shapes'])
        saved[key]=dict(sha256=meta['sha256'],shapes=shapes,slots=names)
        ue.log('LOOM_READY '+ed+' '+key+' '+str(names)+' '+str(len(shapes)))
    receipt.write_text(json.dumps(saved,indent=2))
(D/'Textures.json').write_text(json.dumps(records,indent=2))
ue.log('LOOM_OK')

