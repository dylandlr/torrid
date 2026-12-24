"""Build an additive first person skin in UE using the existing immutable bind.

TORRID_PALM=Thenar writes to the ThenarHands plugin, never to /Game, and refuses to stand in for an SK_Thenar made from
another FBX. With SkinAlbedo, SkinNormal and SkinRoughness.png (Tools/skin_detail.py) beside the FBX it wears those
instead of the plain maps, under their own names, so the plain ones stay and taking the three files away goes back to them.
With those three and no FBX, only the skin of the SK_Thenar already in the project changes.
"""
import unreal as ue
from pathlib import Path
import sys,os,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,save as keep
base=Path(__file__).resolve().parents[1]/'Art'
variant=os.environ.get('TORRID_PALM','Nacre')
assert variant in ('Nacre','Thenar')
TAG=variant.upper()
thenar=variant=='Thenar'
mat.DEST=dest='/ThenarHands/Hand' if thenar else '/Game/Workshop/Rill/'+variant
src=base/'Rill'/variant
name='SK_'+variant
path=src/(name+'.fbx')
def save(asset):
    # The Thenar run reads /Game and writes only to its own plugin.
    if thenar and not asset.get_path_name().startswith('/ThenarHands/'):raise RuntimeError('Refused to save '+asset.get_path_name())
    keep(asset)
verify='-checknacre' in ue.SystemLibrary.get_command_line().lower()
skin_only=thenar and not path.exists()
if not verify:
    if not skin_only:
        report=json.loads((src/'Fit.json').read_text())
        assert hashlib.sha256(path.read_bytes()).hexdigest()==report['fbx']
        sweep=report.get('contacts') or json.loads((base.parent/'Saved/Studio/Rill'/(variant+'Full.json')).read_text())   # rill_sweep.py
        assert sum(map(len,sweep.values()))==632 and not any(y for x in sweep.values() for y in x.values())
    if not ED.does_directory_exist(dest) and not ED.make_directory(dest) and thenar:raise RuntimeError('The ThenarHands plugin is not mounted')
if thenar:
    # A commandlet may not have scanned these yet, and does_asset_exist then answers no for assets that are there.
    ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/ThenarHands','/Game/Workshop'],True)
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj
if thenar:
    # Checked before anything is made.
    digest=None if skin_only else hashlib.sha256(path.read_bytes()).hexdigest()
    made=ED.does_asset_exist(dest+'/'+name)
    if skin_only and not (made and ED.get_metadata_tag(read(dest+'/'+name,ue.SkeletalMesh),'TorridFbx')):
        raise RuntimeError('There is no '+path.name+', and no SK_Thenar in the project that this importer made.')
    if made and not skin_only and ED.get_metadata_tag(read(dest+'/'+name,ue.SkeletalMesh),'TorridFbx')!=digest:
        raise RuntimeError(dest+'/'+name+' was made from a different FBX. Delete that asset and import again.')
MAPS=('Albedo','Normal','Roughness')
worn=read(dest+'/M_'+variant,ue.Material) if thenar and verify else None
detail=thenar and (any(t.get_path_name().split('.')[0].endswith('/SkinAlbedo') for t in GRAPH.get_material_used_textures(worn)) if verify else (src/'SkinAlbedo.png').exists())
if skin_only and not verify and not detail:raise FileNotFoundError(path)
stamp={}
if detail and not verify:
    for tag in MAPS:
        stamp[tag]=hashlib.sha256((src/f'Skin{tag}.png').read_bytes()).hexdigest();old=dest+'/Skin'+tag
        if ED.does_asset_exist(old) and ED.get_metadata_tag(read(old,ue.Texture2D),'TorridPng')!=stamp[tag]:
            raise RuntimeError(old+' was made from a different picture. Delete that asset and import again.')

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
        props(obj,vertex_color_import_option=ue.VertexColorImportOption.REPLACE,import_morph_targets=False,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,
              convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
    else:
        props(opt,skeleton=bind)
        obj=opt.get_editor_property('anim_sequence_import_data')
        props(obj,use_default_sample_rate=False,custom_sample_rate=60,remove_redundant_keys=False,
              import_bone_tracks=True,convert_scene=True,convert_scene_unit=True)
    job=props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=dest,destination_name=name,
              factory=ue.FbxFactory(),automated=True,replace_existing=False,save=not thenar,options=opt)
    TOOLS.import_asset_tasks([job])
    ue.log('TORRID_ARMS_LOAD '+name+' '+str([i.get_name() for i in job.get_objects()]))
    return read(target,kind)



skeleton=read('/Game/Workshop/FirstPerson/SK_Hands',ue.SkeletalMesh).get_editor_property('skeleton')
tex={}
for tag,comp in [('Albedo',TC.TC_BC7),('Normal',TC.TC_NORMALMAP),('Roughness',TC.TC_MASKS)]:
    # Thenar brings its own normal and roughness. The skin colour is shared unless the detailed skin is there.
    own=thenar and (detail or tag!='Albedo');label=('Skin' if detail else '')+tag
    if own and not verify:
        mat.ART=src
        t=mat.texture(label+'.png',comp)
        props(t,srgb=tag=='Albedo',max_texture_size=4096,lod_bias=0)
        if tag=='Normal':props(t,flip_green_channel=True)
        if detail:ED.set_metadata_tag(t,'TorridPng',stamp[tag])
        save(t)
    t=read((dest if own else '/Game/Workshop/Rill/Ember')+'/'+label,ue.Texture2D)
    assert t.get_editor_property('compression_settings')==comp
    assert t.blueprint_get_size_x()==t.blueprint_get_size_y()==4096
    assert t.get_editor_property('srgb')==(tag=='Albedo')
    if tag=='Normal':assert t.get_editor_property('flip_green_channel')
    tex[tag]=t
usage=ue.MaterialUsage.MATUSAGE_SKELETAL_MESH
if not verify:
    m=mat.Material('M_'+variant)
    mode=ue.MaterialSamplerType
    props(m.asset,shading_model=ue.MaterialShadingModel.MSM_SUBSURFACE)
    albedo=m.node('TextureSample',-1400,-600,texture=tex['Albedo'])
    tint=m.node('VertexColor',-1400,-890)
    rgb=m.binary('Multiply',-970,-620,albedo,tint)
    # Calibrate the fitted tint for Torrid's amber key and film curve.
    # Keep the three source textures and all other characters' lighting untouched.
    dermis=m.binary('Multiply',-618,-730,rgb,m.rgb(-984,-854,(.715,.695,1.02)))
    n=m.node('TextureSample',-980,510,texture=tex['Normal'],sampler_type=mode.SAMPLERTYPE_NORMAL)
    norm=m.binary('Multiply',-596,495,n,m.rgb(-920,855,(1.04,1.04,1.) if variant=='Nacre' else (1.,1.,1.)))
    m.outputs[MP.MP_NORMAL]=m.node('Normalize',-378,490)
    mat.wire(norm,m.outputs[MP.MP_NORMAL])
    r=m.node('TextureSample',-1410,-154,texture=tex['Roughness'],sampler_type=mode.SAMPLERTYPE_MASKS)
    rough=m.channel(r,-990,-19,'r')
    m.outputs[MP.MP_ROUGHNESS]=rough
    m.outputs[MP.MP_SPECULAR]=m.node('Constant',-318,-164,r=.375)
    # The source paint already encodes smoother nail plates. Suppress scattering there.
    skin=m.node('Saturate',-420,179)
    mat.wire(m.binary('Multiply',-620,179,m.binary('Subtract',-838,179,rough,.37),10),skin)
    plate=m.binary('Multiply',-610,-1001,rgb,m.rgb(-915,-1137,(.85,.85,1.18)))
    m.outputs[MP.MP_BASE_COLOR]=m.binary('LinearInterpolate',-285,-682,plate,dermis)
    mat.wire(skin,m.outputs[MP.MP_BASE_COLOR],'Alpha')
    scatter=m.binary('Multiply',-661,-427,dermis,m.rgb(-961,-348,(.27,.16,.12)))
    m.outputs[MP.MP_SUBSURFACE_COLOR]=m.binary('Multiply',-311,-403,scatter,skin)
    m.outputs[MP.MP_OPACITY]=m.binary('LinearInterpolate',-221,191,m.node('Constant',-477,318,r=1.),.88)
    mat.wire(skin,m.outputs[MP.MP_OPACITY],'Alpha')
    m.commit()
    GRAPH.set_base_material_usage(m.asset,usage,True)
    props(m.asset,two_sided=False)
    save(m.asset)
surface=read(dest+'/M_'+variant,ue.Material)
assert GRAPH.has_material_usage(surface,usage)
if verify:
    assert not GRAPH.recompile_material(surface)
    assert set(GRAPH.get_material_used_textures(surface))==set(tex.values())
mesh=fbx(name,path,skeleton)
if thenar and not verify and not made:
    ED.set_metadata_tag(mesh,'TorridFbx',digest)
    save(mesh)
assert mesh.get_editor_property('skeleton')==skeleton
editor=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
keys=dict(use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,recompute_tangents=False)
settings=editor.get_lod_build_settings(mesh,0)
ue.log(TAG+'_LOD '+str(settings))
if not verify:
    props(settings,**keys)
    editor.set_lod_build_settings(mesh,0,settings)
else:
    for k,value in keys.items():assert settings.get_editor_property(k)==value,k
    assert surface.get_editor_property('shading_model')==ue.MaterialShadingModel.MSM_SUBSURFACE
c=ue.SkeletalMeshComponent()
c.set_skinned_asset_and_update(mesh)
assert c.get_num_bones()==51,c.get_num_bones()
slots=mesh.get_editor_property('materials')
assert len(slots)==1
if verify:assert slots[0].get_editor_property('material_interface')==surface
else:
    slots[0]=props(slots[0].copy(),material_interface=surface)
    props(mesh,materials=slots)
    save(mesh)
ue.log(TAG+'_OK '+str(editor.get_num_verts(mesh,0))+' vertices, 51 bones, three 4K maps'+(', detailed skin' if detail else ''))
