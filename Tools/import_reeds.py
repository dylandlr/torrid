"""Import Reeds authored geometry and rigged characters into a dedicated UE 5.9 library."""
import sys,json,hashlib
from pathlib import Path
import unreal as ue
sys.path.insert(0,str(Path(__file__).parent))
import materials as mat
from materials import ED,TOOLS,GRAPH,MP,TC,wire,save,props
dest=mat.DEST='/Game/Workshop/Reeds'
base=mat.ART/'Reeds'
cmd=ue.SystemLibrary.get_command_line().lower()
verify='-verifyreeds' in cmd
if not ED.does_directory_exist(dest):ED.make_directory(dest)
cfg=json.loads((base/'Finishes.json').read_text())
usage=ue.MaterialUsage.MATUSAGE_SKELETAL_MESH
def ready(m):
    if not verify and '-onlygeometry' not in cmd:
        GRAPH.set_base_material_usage(m,usage,True)
        save(m)
    assert GRAPH.has_material_usage(m,usage)
    if verify:
        errors=GRAPH.recompile_material(m)
        if errors: raise RuntimeError(m.get_name()+str(errors))

def make(scene,k,d):
    name='M_Reed_'+scene+'_'+k
    if not verify and '-onlygeometry' not in cmd:
        m=mat.Material(name)
        color=m.rgb(-920,-480,d['color'])
        if 'texture' in d:
            t=ED.load_asset('/Game/Court/'+d['texture'])
            assert t and t.blueprint_get_size_x()==2048
            tex=m.node('TextureSample',-1930,-240,texture=t)
            lum=m.binary('DotProduct',-1600,-270,tex,m.rgb(-1940,70,(.2126,.7152,.0722)))
            a,b,c,e=d['remap']
            alpha=m.node('Saturate',-1140,-195)
            wire(m.binary('Divide',-1300,-200,m.binary('Subtract',-1450,-210,lum,a),b-a),alpha)
            mod=m.node('LinearInterpolate',-860,-230,const_a=c,const_b=e)
            wire(alpha,mod,'Alpha')
            color=m.binary('Multiply',-550,-360,color,mod)
        m.outputs[MP.MP_BASE_COLOR]=color
        m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-545,90,r=d['rough'])
        m.outputs[MP.MP_METALLIC]=m.node('Constant',-545,240,r=d['metal'])
        if d['emission'] and max(d['light'])>0:
            m.outputs[MP.MP_EMISSIVE_COLOR]=m.rgb(-390,430,tuple(c*d['emission'] for c in d['light']))
        m.commit()
    m=ED.load_asset(dest+'/'+name)
    assert m,name
    ready(m)
    if verify and 'texture' in d:assert ED.load_asset('/Game/Court/'+d['texture']) in GRAPH.get_material_used_textures(m)
    return m

def visitor():
    name='M_Reed_Sef'
    if not verify and '-onlygeometry' not in cmd:
        m=mat.Material(name)
        def tex(n,y,index):
            t=ED.load_asset('/Game/Court/Sef'+n)
            a=m.node('TextureSample',-1100,y,texture=t)
            wire(m.node('TextureCoordinate',-1430,y,coordinate_index=index),a,'UVs')
            return a
        cloth=tex('Color',-560,0);face=tex('',-230,1);mask=tex('ORM',120,0)
        weight=m.channel(m.node('TextureCoordinate',-1300,550,coordinate_index=2),-990,550,'r')
        mix=m.node('LinearInterpolate',-595,-310)
        wire(cloth,mix,'A');wire(face,mix,'B');wire(weight,mix,'Alpha')
        m.outputs[MP.MP_BASE_COLOR]=mix
        m.outputs[MP.MP_ROUGHNESS]=m.binary('Max',-490,0,m.channel(mask,-730,25,'g'),.30)
        m.outputs[MP.MP_METALLIC]=m.channel(mask,-723,249,'b')
        m.outputs[MP.MP_EMISSIVE_COLOR]=m.binary('Multiply',-390,400,mix,.085)
        m.commit()
    m=ED.load_asset(dest+'/'+name);ready(m);return m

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

tools=ue.get_default_object(ue.StaticMeshEditorSubsystem)
sets={key:{k:make(key,k,d) for k,d in scene.items()} for key,scene in cfg.items()}
sets['Rigger']={'Sef':visitor()}
if verify:assert len(GRAPH.get_material_used_textures(sets['Rigger']['Sef']))==3
ue.log('REEDS_PALETTE '+str(sum(len(v) for v in sets.values())))
if '-paletteonly' not in cmd:
    stamps=base/'Imports.json'
    receipt=json.loads(stamps.read_text()) if stamps.exists() else {}
    for key in ('Scale','Token','Bench','Phial','Orr','Reeds','Sedge','Nib','Sef'):
        skin=key in ('Sedge','Nib','Sef')
        name=('SK_' if skin else 'SM_')+key
        if key in ('Orr','Reeds'):name+='_V2'
        sources=[name]+(['A_'+key] if skin else [])
        if '-availableonly' in cmd and not all((base/(s+'.fbx')).exists() for s in sources):continue
        current={s:hashlib.sha256((base/(s+'.fbx')).read_bytes()).hexdigest() for s in sources}
        if name in receipt:assert current==receipt[name],name+' was revised, reimport a new version before validation'
        if '-onlygeometry' in cmd and name in receipt:continue
        mesh=fbx(name,ue.SkeletalMesh if skin else ue.StaticMesh)
        palette=sets['Rigger' if key=='Sef' else 'Keepers' if skin else 'Houses' if key in ('Orr','Reeds') else 'Tools']
        slots=mesh.get_editor_property('materials' if skin else 'static_materials')
        assert len(slots)
        for i,slot in enumerate(slots):
            keyname=str(slot.get_editor_property('material_slot_name')).split('.')[0]
            if keyname not in palette:raise ValueError((name,keyname))
            material=palette[keyname]
            if verify:assert slot.get_editor_property('material_interface')==material
            elif skin:
                updated=slot.copy();props(updated,material_interface=material);slots[i]=updated
            else:mesh.set_material(i,material)
        if skin:
            sk=mesh.get_editor_property('skeleton')
            if not verify:
                props(mesh,materials=slots);save(sk);save(mesh)
            asset=fbx('A_'+key,ue.AnimSequence,sk)
            comp=ue.SkeletalMeshComponent();comp.set_skinned_asset_and_update(mesh)
            count=comp.get_num_bones()
            assert count>=5 and asset.get_editor_property('skeleton')==sk and asset.get_play_length()>1
            ue.log('REEDS_RIG '+name+' bones '+str(count)+' seconds '+str(asset.get_play_length())+' '+str(mesh.get_bounds().box_extent))
        else:
            settings=tools.get_lod_build_settings(mesh,0)
            if not verify:
                props(settings,use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,
                      recompute_normals=False,recompute_tangents=not name.endswith("_V2"),use_mikk_t_space=True,generate_lightmap_u_vs=False)
                tools.set_lod_build_settings(mesh,0,settings);save(mesh)
            assert settings.get_editor_property('use_full_precision_u_vs')
            if name.endswith('_V2'):
                assert not settings.get_editor_property('recompute_tangents')
            ue.log('REEDS_STATIC '+name+' '+str(len(slots))+' slots '+str(mesh.get_bounds().box_extent))
        if not verify:
            receipt[name]=current
            stamps.write_text(json.dumps(receipt,indent=2))
ue.log('REEDS_OK')
