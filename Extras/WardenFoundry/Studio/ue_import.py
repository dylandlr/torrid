"""Run inside Unreal. All content is new and lives under /Game/WardenFoundry."""
import json
import os
from pathlib import Path
import unreal as ue

root = Path(__file__).resolve().parents[1]
ed = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
tools = ue.AssetToolsHelpers.get_asset_tools()
graph = ue.MaterialEditingLibrary
dest = '/Game/WardenFoundry'


def set_props(obj, **values):
    for k,v in values.items():
        obj.set_editor_property(k,v)
    return obj


def save(obj):
    if not ed.save_loaded_asset(obj, only_if_is_dirty=False):
        raise RuntimeError(obj.get_path_name())


def load_or_import(path, name, folder, factory, options=None):
    target = folder + '/' + name
    replace = ((name == 'SK_Warden06' and os.environ.get('WARDEN_REIMPORT_CARRIAGE') == '1') or
               (name == 'SM_Eyepiece' and os.environ.get('WARDEN_REIMPORT_OPTIC') == '1'))
    if ed.does_asset_exist(target) and not replace:
        return ed.load_asset(target)
    task = set_props(ue.AssetImportTask(), filename=str(path), destination_path=folder,
                     destination_name=name, automated=True, save=True, factory=factory,
                     replace_existing=replace,replace_existing_settings=replace)
    if options:
        set_props(task, options=options)
    tools.import_asset_tasks([task])
    obj = ed.load_asset(target)
    if not obj:
        raise RuntimeError('Could not import '+target)
    return obj


def build_material(folder, name, record, vertex_color):
    mat_name='M_'+name
    path=dest+'/'+mat_name
    mat=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(mat_name,dest,ue.Material,ue.MaterialFactoryNew())
    set_props(mat,two_sided=record['double_sided'])
    if name.startswith('Warden'):
        set_props(mat,used_with_skeletal_mesh=True)
    graph.delete_all_material_expressions(mat)
    MP=ue.MaterialProperty
    report={}
    for index,(role,data) in enumerate(record['maps'].items()):
        assert data['uv']==0
        path=folder/data['file']
        tex=load_or_import(path,path.stem,dest,ue.TextureFactory())
        compression={'Color':ue.TextureCompressionSettings.TC_DEFAULT,'Normal':ue.TextureCompressionSettings.TC_NORMALMAP}.get(role,ue.TextureCompressionSettings.TC_MASKS)
        set_props(tex, compression_settings=compression, srgb=role=='Color', lod_bias=0,
                  max_texture_size=0, lod_group=ue.TextureGroup.TEXTUREGROUP_CHARACTER)
        if role=='Normal':
            set_props(tex,flip_green_channel=False)
        save(tex)
        node=graph.create_material_expression(mat,ue.MaterialExpressionTextureSample,-500,index*220)
        sampler={'Color':ue.MaterialSamplerType.SAMPLERTYPE_COLOR,'Normal':ue.MaterialSamplerType.SAMPLERTYPE_NORMAL}.get(role,ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
        set_props(node,texture=tex,sampler_type=sampler)
        outputs={'Color':[('RGB',MP.MP_BASE_COLOR)],'Normal':[('RGB',MP.MP_NORMAL)],
                 'MR':[('G',MP.MP_ROUGHNESS),('B',MP.MP_METALLIC)],'AO':[('R',MP.MP_AMBIENT_OCCLUSION)]}
        for pin,prop in outputs[role]:
            assert graph.connect_material_property(node,pin,prop)
        dims=[tex.blueprint_get_size_x(),tex.blueprint_get_size_y()]
        if dims!=data['size']:
            raise ValueError((path,dims,data['size']))
        report[role]=dict(size=dims,srgb=tex.get_editor_property('srgb'),compression=str(compression))
    if vertex_color or record['base_factor']!=[1,1,1,1] or record['metallic_factor']!=1 or record['roughness_factor']!=1:
        raise ValueError('This material needs an explicit additional multiplier')
    # Shader residency is verified in the real viewport after the packages are saved.
    save(mat)
    return mat,report


def fbx(folder, name, kind, skeleton=None):
    skin=kind=='skin'
    anim=kind=='animation'
    opt=set_props(ue.FbxImportUI(),automated_import_should_detect_type=False,import_as_skeletal=skin or anim,
        import_mesh=not anim,import_animations=anim,create_physics_asset=False,
        import_materials=False,import_textures=False,override_full_name=True,
        mesh_type_to_import={'skin':ue.FBXImportType.FBXIT_SKELETAL_MESH,
            'static':ue.FBXImportType.FBXIT_STATIC_MESH,'animation':ue.FBXImportType.FBXIT_ANIMATION}[kind])
    if skeleton:
        set_props(opt,skeleton=skeleton)
    if anim:
        settings=opt.get_editor_property('anim_sequence_import_data')
        set_props(settings,custom_sample_rate=60,use_default_sample_rate=False,remove_redundant_keys=False)
    else:
        settings=opt.get_editor_property('skeletal_mesh_import_data' if skin else 'static_mesh_import_data')
        set_props(settings,normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        if not skin:
            set_props(settings,combine_meshes=True,auto_generate_collision=False,generate_lightmap_u_vs=False)
    set_props(settings,convert_scene=True,convert_scene_unit=True)
    return load_or_import(folder/(name+'.fbx'),name,dest,ue.FbxFactory(),opt)


def import_tools():
    palette={'Enamel':(.045,.105,.107,.6,.39),'Brass':(.51,.30,.105,.82,.32),
        'Iron':(.11,.12,.125,.83,.32),'Boot':(.031,.028,.026,.08,.72),
        'Lens':(.043,.16,.15,.28,.14),'Red':(.23,.055,.049,.58,.42)}
    surfaces={}
    for key,(r,g,b,metal,rough) in palette.items():
        asset='M_Tool'+key
        path=dest+'/'+asset
        mat=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(asset,dest,ue.Material,ue.MaterialFactoryNew())
        graph.delete_all_material_expressions(mat)
        pigment=graph.create_material_expression(mat,ue.MaterialExpressionConstant3Vector)
        set_props(pigment,constant=ue.LinearColor(r,g,b,1))
        assert graph.connect_material_property(pigment,'',ue.MaterialProperty.MP_BASE_COLOR)
        for value,prop in [(metal,ue.MaterialProperty.MP_METALLIC),(rough,ue.MaterialProperty.MP_ROUGHNESS)]:
            scalar=graph.create_material_expression(mat,ue.MaterialExpressionConstant)
            set_props(scalar,r=value)
            assert graph.connect_material_property(scalar,'',prop)
        save(mat)
        surfaces[key]=mat
    assigned={}
    for item in ('DockFork','BoreAuger','RescueProjector','OccupiedSeat','Eyepiece'):
        mesh=fbx(root/'Edition'/'Equipment','SM_'+item,'static')
        slots=mesh.get_editor_property('static_materials')
        assert slots,item
        assigned[item]=[]
        for index,slot in enumerate(slots):
            name=str(slot.get_editor_property('material_slot_name'))
            mesh.set_material(index,surfaces[name])
            assert mesh.get_material(index)==surfaces[name],(item,index,name)
            assigned[item].append(surfaces[name].get_name())
        save(mesh)
    return assigned


report={}
for name in os.environ.get('WARDEN_MODELS','Warden06,WatchHelm,WardenHero').replace(' ',',').split(','):
    if name=='Equipment':
        report[name]=import_tools()
        continue
    folder=root/'Edition'/name
    data=json.loads((folder/'material.json').read_text())
    proof=json.loads((folder/'mesh.json').read_text())
    mats={}
    for i,record in enumerate(data['materials']):
        mat,channels=build_material(folder,name+'_'+str(i),record,data['vertex_color'])
        mats[mat.get_name()]=mat
        report[mat.get_name()]=channels
    skin=name!='WatchHelm'
    key=('SK_' if skin else 'SM_')+name
    previous_skeleton=dest+'/SK_Warden06_Skeleton'
    skeleton=ed.load_asset(previous_skeleton) if skin and ed.does_asset_exist(previous_skeleton) else None
    mesh=fbx(folder,key,'skin' if skin else 'static',skeleton)
    slotkey='materials' if skin else 'static_materials'
    slots=mesh.get_editor_property(slotkey)
    for slot in slots:
        slot_name=str(slot.get_editor_property('material_slot_name'))
        assert slot_name in mats,slot_name
        set_props(slot,material_interface=mats[slot_name])
    set_props(mesh,**{slotkey:slots})
    if skin:
        bound=mesh.get_editor_property('skeleton')
        if not bound or not bound.get_path_name().startswith(dest+'/'):
            raise RuntimeError(('missing local skeleton',key,str(bound)))
        save(bound)
        ue.log('WARDEN_FOUNDRY_BOUND '+key+' '+bound.get_path_name())
    save(mesh)
    if skin:
        comp=ue.SkeletalMeshComponent()
        comp.set_skinned_asset_and_update(mesh)
        assert comp.get_num_bones()==proof['bones']
        if name=='Warden06':
            clips=root.parent/'Bellkeeper06'/'Edition'/'FBX'
            for action in ('Idle','Walk','Drive','Vent','Signal'):
                sequence=fbx(clips,'A_'+action,'animation',bound)
                assert sequence.get_editor_property('skeleton')==bound
                save(sequence)
    report[key]=dict(slots=[s.material_interface.get_path_name() for s in slots],bones=proof['bones'])
(root/'Review'/('UE_'+os.environ.get('WARDEN_MODELS','All').replace(',','_')+'.json')).write_text(json.dumps(report,indent=2))
ed.save_directory(dest,only_if_is_dirty=True,recursive=True)
ue.log('WARDEN_FOUNDRY_IMPORTED '+str(list(report)))
