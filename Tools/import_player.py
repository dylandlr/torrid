"""Import a separate player edition. Share the camera hand skeleton and check all body followers."""
import unreal as ue
from pathlib import Path
import sys,json,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save
import os,re
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
mat.DEST=dest='/Game/Workshop/Player/'+edition
base=mat.ART/'Player'/edition
import hashlib
body=json.loads((base/'Body.json').read_text())
hands=json.loads((base/'Hands.json').read_text())
assets={**hands,**body['assets']}
verify='-checkarms' in ue.SystemLibrary.get_command_line().lower()
if not verify and not ED.does_directory_exist(dest):ED.make_directory(dest)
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
        props(obj,vertex_color_import_option=ue.VertexColorImportOption.REPLACE,import_morph_targets=False,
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


signature={}
for k,v in assets.items():
    signature[k]=hashlib.sha256((base/(k+'.fbx')).read_bytes()).hexdigest()
    assert signature[k]==v['sha']
for t in [*base.glob('T_Rigger*.png'),*base.glob('SK_Rigger_*_LOD*.fbx'),*(f for f in (base/'Tile.json',base/'Budget.json') if f.exists()),base/'Cut.json',base/'Body.json',base/'Hands.json']:
    signature[t.name]=hashlib.sha256(t.read_bytes()).hexdigest()
pending=base/'Pending.json';receipt=base/'Verified.json'
if receipt.exists() or pending.exists():
    assert signature==json.loads((receipt if receipt.exists() else pending).read_text()),'Use fresh package for further edits'
elif not verify:pending.write_text(json.dumps(signature))
else:raise RuntimeError('No import receipt')
def look(k,into=None):
    """Painted 2K surface. With `into`, only add its samples to that material and return them."""
    tag='M_Rigger_'+k
    sources={}
    roles=[('Base',TC.TC_BC7),('MR',TC.TC_MASKS)]
    if (base/('T_Rigger_'+k+'_Normal.png')).exists():roles.append(('Normal',TC.TC_NORMALMAP))
    for role,mode in roles:
        name='T_Rigger_'+k+'_'+role
        if verify or ED.does_asset_exist(dest+'/'+name):t=read(dest+'/'+name,ue.Texture2D)
        else:
            t=mat.texture((base/(name+'.png')).relative_to(mat.ART).as_posix(),mode)
            props(t,srgb=role=='Base',max_texture_size=2048,lod_bias=0)
            if role=='Normal':props(t,flip_green_channel=False)
            save(t)
        assert t.blueprint_get_size_x()==t.blueprint_get_size_y()==2048
        assert t.get_editor_property('srgb')==(role=='Base')
        sources[role]=t
    if into is not None:
        return {role:into.node('TextureSample',-1020,-280+j*370,texture=t) for j,(role,t) in enumerate(sources.items())}
    usage=ue.MaterialUsage.MATUSAGE_SKELETAL_MESH
    if not verify:
        m=mat.Material(tag);props(m.asset,two_sided=True)
        b=m.node('TextureSample',-1020,-280,texture=sources['Base'])
        mr=m.node('TextureSample',-1020,90,texture=sources['MR'])
        m.outputs[MP.MP_BASE_COLOR]=b
        m.outputs[MP.MP_ROUGHNESS]=m.channel(mr,-445,100,'g')
        m.outputs[MP.MP_METALLIC]=m.channel(mr,-445,280,'b')
        if 'Normal' in sources:m.outputs[MP.MP_NORMAL]=m.node('TextureSample',-1020,460,texture=sources['Normal'])
        m.commit();GRAPH.set_base_material_usage(m.asset,usage,True);save(m.asset)
    surface=read(dest+'/'+tag,ue.Material)
    assert GRAPH.has_material_usage(surface,usage)
    if verify:
        assert not GRAPH.recompile_material(surface)
        assert set(GRAPH.get_material_used_textures(surface))==set(sources.values())
    return surface
palette={name:look(name) for name in ('Hide','Boot','Hood')}
if body.get('schema')==2:
    palette['Ochre']=look('Ochre')
    if 'Head' in assets['SK_Rigger_Face']['slots']:palette['Head']=look('Head')
    usage=ue.MaterialUsage.MATUSAGE_SKELETAL_MESH
    if not verify:
        m=mat.Material('M_VeyFace')
        m.outputs[MP.MP_BASE_COLOR]=m.node('VertexColor',-650,-80)
        m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-410,210,r=.61)
        m.commit();GRAPH.set_base_material_usage(m.asset,usage,True);save(m.asset)
    face=read(dest+'/M_VeyFace',ue.Material)
    assert GRAPH.has_material_usage(face,usage)
    if verify:assert not GRAPH.recompile_material(face)
    palette['VeyFace']=face
palette['Twill']=read('/Game/Workshop/Motion/Editions/Gait/M_Outfit_Loom_Twill',ue.Material)
if (base/'Tile.json').exists():
    import player_tiles
    palette.update(player_tiles.build(dest,base,verify,look))
fp='/Game/Workshop/FirstPerson/'
from player_palm import palm_surface
palette['RiggerPalm']=palm_surface(verify)
def paint(k):
    if k in palette:return palette[k]
    return read(fp+{'M_FP_Skin':'M_FP_Palm'}.get(k,k),ue.Material)
upper=read(fp+'SK_Hands',ue.SkeletalMesh).get_editor_property('skeleton')
full=None
def order(k):return (0 if k=='SK_Rigger_Legs' else 1 if k.startswith('SK_') else 2,k)
for key in sorted(assets,key=order):
    meta=assets[key]
    skeleton=upper if key in hands else full
    asset=fbx(key,base/(key+'.fbx'),skeleton)
    if key=='SK_Rigger_Legs':
        full=skeleton=asset.get_editor_property('skeleton')
        assert full and full.get_path_name().startswith(dest)
        if not verify:save(full)
    assert asset.get_editor_property('skeleton')==skeleton,key
    if key.startswith('SK_'):
        component=ue.SkeletalMeshComponent()
        component.set_skinned_asset_and_update(asset)
        count=component.get_num_bones()
        assert count==(51 if key in hands else len(body['bones'])),(key,count)
        if key not in hands:assert {str(component.get_bone_name(j)) for j in range(count)}==set(body['bones'])
        slots=asset.get_editor_property('materials')
        assert len(slots)==len(meta['slots']),(key,len(slots))
        for j,slot in enumerate(slots):
            tag=str(slot.get_editor_property('material_slot_name')).split('.')[0]
            assert tag in meta['slots'],(key,tag)
            target=paint(tag)
            if verify:
                bound=slot.get_editor_property('material_interface')
                if bound is None or bound.get_path_name()!=target.get_path_name():
                    raise AssertionError((key,tag,bound.get_path_name() if bound else None,target.get_path_name()))
            else:
                val=slot.copy();props(val,material_interface=target);slots[j]=val
        if not verify:props(asset,materials=slots);save(asset)
        levels=sorted(base.glob(key+'_LOD*.fbx'))
        if levels:
            sub=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
            if not verify and sub.get_lod_count(asset)<=1:
                for level,path in enumerate(levels,1):
                    got=sub.import_lod(asset,level,path.as_posix())
                    assert got==level,(key,level,got)
                save(asset)
            assert sub.get_lod_count(asset)==1+len(levels),(key,sub.get_lod_count(asset))
            ue.log('RIGGER_LODS '+key+' '+str(sub.get_lod_count(asset)))
    else:
        assert abs(asset.get_play_length()-meta['frames']/60)<.0006,key
        if not verify:save(asset)
    ue.log('RIGGER_PART '+key)
if verify:
    receipt.write_text(json.dumps(signature,indent=2))
    if pending.exists():pending.unlink()
ue.log('RIGGER_OK '+str(len(assets)))
