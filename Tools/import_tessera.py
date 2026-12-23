"""Build an additive first person skin in UE using the existing immutable bind.

TORRID_PALM=Thenar brings the refitted sleeve into the ThenarHands plugin as SK_TesseraThenar. It wears the materials
and textures that the default Nacre import built. It saves nothing in /Game, and refuses to stand in for an asset made
from another FBX.
"""
import unreal as ue
from pathlib import Path
import sys,os,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,save as keep
base=Path(__file__).resolve().parents[1]/'Art'
variant='Tessera'
mat.DEST=dest='/Game/Workshop/Tessera'
palm=os.environ.get('TORRID_PALM','Nacre')
assert palm in ('Nacre','Thenar')
thenar=palm=='Thenar'
out='/ThenarHands/Sleeve' if thenar else dest
src=base/'Tessera'
fit=src/'Thenar' if thenar else src
name='SK_TesseraThenar' if thenar else 'SK_Tessera'
path=fit/(name+'.fbx')
def save(asset):
    # The Thenar run reads /Game and writes only to its own plugin.
    if thenar and not asset.get_path_name().startswith('/ThenarHands/'):raise RuntimeError('Refused to save '+asset.get_path_name())
    keep(asset)
verify='-checktessera' in ue.SystemLibrary.get_command_line().lower()
build=not verify and not thenar                      # only the Nacre import makes the shared surfaces
if not verify:
    report=json.loads((fit/'Gauge.json').read_text())
    assert hashlib.sha256(path.read_bytes()).hexdigest()==report['fbx']
    if build:tiles=json.loads((src/'Tiles.json').read_text())
    if not ED.does_directory_exist(out) and not ED.make_directory(out) and thenar:raise RuntimeError('The ThenarHands plugin is not mounted')
if thenar:
    # A commandlet may not have scanned these yet, and does_asset_exist then answers no for assets that are there.
    ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/ThenarHands','/Game/Workshop'],True)
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj

def fbx(name,path,bind=None):
    target=out+'/'+name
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
    job=props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=out,destination_name=name,
              factory=ue.FbxFactory(),automated=True,replace_existing=False,save=not thenar,options=opt)
    TOOLS.import_asset_tasks([job])
    ue.log('TORRID_ARMS_LOAD '+name+' '+str([i.get_name() for i in job.get_objects()]))
    return read(target,kind)



stems={'Leather':'Grain','Brass':'Alloy','Braid':'Braid','Piping':'Weft','Cistern':'Cistern','Pointer':'Alloy'}
def home(stem):return dest if stem in ['Cistern','Braid'] else '/Game/Workshop/Player/Patina/Shared'
if thenar:
    # Everything that could stop the run is checked before anything is made.
    need=[dest+'/M_Tessera_'+tag for tag in stems]
    need+=sorted({home(s)+'/'+s+k for s in stems.values() for k in ('Base','Normal','Masks')})
    missing=[p for p in need if not ED.does_asset_exist(p)]
    if missing:raise RuntimeError('Run ImportTessera.ps1 for Nacre first. Missing '+', '.join(missing))
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    made=ED.does_asset_exist(out+'/'+name)
    if made and ED.get_metadata_tag(read(out+'/'+name,ue.SkeletalMesh),'TorridFbx')!=digest:
        raise RuntimeError(out+'/'+name+' was made from a different FBX. Delete that asset and import again.')

skeleton=read('/Game/Workshop/FirstPerson/SK_Hands',ue.SkeletalMesh).get_editor_property('skeleton')
mesh=fbx(name,path,skeleton)
if thenar and not verify and not made:
    ED.set_metadata_tag(mesh,'TorridFbx',digest)
    save(mesh)
assert mesh.get_editor_property('skeleton')==skeleton
editor=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
keys=dict(use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,recompute_tangents=False)
cfg=editor.get_lod_build_settings(mesh,0)
if not verify:
    props(cfg,**keys)
    editor.set_lod_build_settings(mesh,0,cfg)
else:
    for key,value in keys.items():assert cfg.get_editor_property(key)==value
shapes=sorted(i.get_name() for i in mesh.get_editor_property('morph_targets'))
slots=mesh.get_editor_property('materials')
names=[str(slot.get_editor_property('material_slot_name')) for slot in slots]
ue.log('TESSERA_LOD '+str(names)+' '+str(shapes))
assert shapes==['Pace%02d'%i for i in range(13) if i!=6]
assert len(names)==6 and len(set(names))==6
usage=[ue.MaterialUsage.MATUSAGE_SKELETAL_MESH,ue.MaterialUsage.MATUSAGE_MORPH_TARGETS]
mat.ART=src
channels=[('Base',TC.TC_BC7,ue.MaterialSamplerType.SAMPLERTYPE_COLOR),
          ('Normal',TC.TC_NORMALMAP,ue.MaterialSamplerType.SAMPLERTYPE_NORMAL),
          ('Masks',TC.TC_MASKS,ue.MaterialSamplerType.SAMPLERTYPE_MASKS)]
def texture(stem,suffix,kind):
    label=stem+suffix
    folder=home(stem)
    if folder==dest and build:
        f=label+'.png'
        assert hashlib.sha256((src/f).read_bytes()).hexdigest()==tiles[f]
        if not ED.does_asset_exist(folder+'/'+label):
            t=mat.texture(f,kind)
            props(t,srgb=suffix=='Base',max_texture_size=4096,lod_bias=0,
                lod_group=ue.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP if suffix=='Normal' else ue.TextureGroup.TEXTUREGROUP_CHARACTER)
            save(t)
    t=read(folder+'/'+label,ue.Texture2D)
    assert t.blueprint_get_size_x()==t.blueprint_get_size_y()==4096
    assert t.get_editor_property('compression_settings')==kind
    assert t.get_editor_property('srgb')==(suffix=='Base')
    if suffix=='Normal':assert not t.get_editor_property('flip_green_channel')
    return t
for i,label in enumerate(names):
    tag=label.removeprefix('M_Tessera_')
    stem=stems[tag]
    maps=[texture(stem,suffix,k) for suffix,k,_ in channels]
    if build:
        m=mat.Material(label)
        rgb,n,mask=[m.node('TextureSample',-1250,y,texture=t,sampler_type=mode)
            for t,(_,_,mode),y in zip(maps,channels,(-630,460,-90))]
        if tag not in ['Braid','Cistern']:
            vc=m.node('VertexColor',-1240,-954)
            tint=m.node('Power',-960,-938,const_exponent=2.2)
            mat.wire(vc,tint,'Base')
            rgb=m.binary('Multiply',-632,-570,rgb,tint)
        m.outputs[MP.MP_BASE_COLOR]=rgb
        m.outputs[MP.MP_NORMAL]=n
        m.outputs[MP.MP_AMBIENT_OCCLUSION]=m.channel(mask,-763,-105,'r')
        m.outputs[MP.MP_ROUGHNESS]=m.channel(mask,-755,79,'g')
        if tag in ['Braid','Piping']:
            props(m.asset,shading_model=ue.MaterialShadingModel.MSM_CLOTH)
            m.outputs[MP.MP_SUBSURFACE_COLOR]=m.binary('Multiply',-329,-289,rgb,.24)
            m.outputs[MP.MP_CUSTOM_DATA0]=m.node('Constant',-325,325,r=.225)
        elif tag=='Pointer':
            m.outputs[MP.MP_METALLIC]=m.node('Constant',-318,290,r=.34)
        else:m.outputs[MP.MP_METALLIC]=m.channel(mask,-764,267,'b')
        for use in usage:GRAPH.set_base_material_usage(m.asset,use,True)
        m.commit()
        props(m.asset,two_sided=False)
        save(m.asset)
    surface=read(dest+'/'+label,ue.Material)
    assert all(GRAPH.has_material_usage(surface,use) for use in usage)
    if verify:
        assert not GRAPH.recompile_material(surface)
        assert set(GRAPH.get_material_used_textures(surface))==set(maps)
        assert slots[i].get_editor_property('material_interface')==surface
    else:slots[i]=props(slots[i].copy(),material_interface=surface)
if not verify:
    props(mesh,materials=slots)
    save(mesh)
c=ue.SkeletalMeshComponent()
c.set_skinned_asset_and_update(mesh)
assert c.get_num_bones()==51
ue.log('TESSERA_OK '+str(editor.get_num_verts(mesh,0))+' vertices, 51 bones, 12 pointer keys and 6 surfaces')
