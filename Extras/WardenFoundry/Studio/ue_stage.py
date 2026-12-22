"""Create an additive gallery map in Torrid. Open it to inspect both fal candidates."""
import unreal as ue
from pathlib import Path

levels=ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors=ue.get_editor_subsystem(ue.EditorActorSubsystem)
assets=ue.get_editor_subsystem(ue.EditorAssetSubsystem)
root='/Game/WardenFoundry/'
level=root+'FoundryInspection'
if assets.does_asset_exist(level):
    assert levels.load_level(level)
    for item in actors.get_all_level_actors():
        if item.get_actor_label().startswith('Foundry / '):
            actors.destroy_actor(item)
else:
    assert levels.new_level(level)

def spawn(kind,name,xyz,rot=None):
    item=actors.spawn_actor_from_class(kind,ue.Vector(*xyz),ue.Rotator(*(rot or (0,0,0))))
    item.set_actor_label('Foundry / '+name)
    return item
def sculpture(name,x):
    actor=spawn(ue.SkeletalMeshActor,name,(x,0,0))
    comp=actor.get_component_by_class(ue.SkeletalMeshComponent)
    comp.set_skinned_asset_and_update(assets.load_asset(root+'SK_'+name))
    return actor

world=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
world.get_world_settings().set_editor_property('default_game_mode',ue.GameModeBase)
sculpture('Warden06',105)
sculpture('WardenHero',-105)
ground=spawn(ue.StaticMeshActor,'Gallery floor',(0,0,-6))
floor=ground.get_component_by_class(ue.StaticMeshComponent)
floor.set_static_mesh(assets.load_asset('/Engine/BasicShapes/Cube'))
floor.set_material(0,assets.load_asset(root+'M_ToolIron'))
ground.set_actor_scale3d(ue.Vector(21,20,.12))
helmet=spawn(ue.StaticMeshActor,'Watch hood',(0,83,82))
helmet.get_component_by_class(ue.StaticMeshComponent).set_static_mesh(assets.load_asset(root+'SM_WatchHelm'))
plinth=spawn(ue.StaticMeshActor,'Hood plinth',(0,83,40))
post=plinth.get_component_by_class(ue.StaticMeshComponent)
post.set_static_mesh(assets.load_asset('/Engine/BasicShapes/Cylinder'))
post.set_material(0,assets.load_asset(root+'M_ToolEnamel'))
plinth.set_actor_scale3d(ue.Vector(.55,.55,.8))
for name,loc,power,temp,extent in [('North window',(210,300,360),46,5100,250),
    ('Tungsten fill',(-210,260,190),27,3900,182),('Rim',(0,-230,300),45,6600,200)]:
    light=spawn(ue.RectLight,name,loc)
    light.set_actor_rotation(ue.MathLibrary.find_look_at_rotation(ue.Vector(*loc),ue.Vector(0,0,132)),False)
    comp=light.get_component_by_class(ue.RectLightComponent)
    comp.set_mobility(ue.ComponentMobility.MOVABLE)
    for key,value in dict(intensity_units=ue.LightUnits.CANDELAS,intensity=power,source_width=extent,source_height=extent,attenuation_radius=1200,
                          use_temperature=True,temperature=temp).items():comp.set_editor_property(key,value)
sky=spawn(ue.SkyLight,'Sky',(0,0,350)).get_component_by_class(ue.SkyLightComponent)
sky.set_mobility(ue.ComponentMobility.MOVABLE)
sky.set_editor_property('source_type',ue.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
env=root+'T_Worklight'
if not assets.does_asset_exist(env):
    source=Path(__file__).resolve().parents[2]/'Bellkeeper06/Edition/StationArt/T_Worklight.hdr'
    assert source.is_file(),source
    task=ue.AssetImportTask()
    for key,value in dict(filename=str(source),destination_path=root.rstrip('/'),automated=True,save=True).items():
        task.set_editor_property(key,value)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
cube=assets.load_asset(env)
assert isinstance(cube,ue.TextureCube)
sky.set_editor_property('cubemap',cube)
sky.set_editor_property('lower_hemisphere_is_black',False)
sky.set_editor_property('intensity',1.14)
camera=spawn(ue.CameraActor,'Inspection camera',(0,538,143))
rotation=ue.MathLibrary.find_look_at_rotation(camera.get_actor_location(),ue.Vector(0,0,112))
camera.set_actor_rotation(rotation,False)
camera.set_editor_property('auto_activate_for_player',ue.AutoReceiveInput.PLAYER0)
camera_comp=camera.get_component_by_class(ue.CameraComponent)
camera_comp.set_editor_property('field_of_view',47)
settings=camera_comp.get_editor_property('post_process_settings')
for prop,value in dict(override_auto_exposure_bias=True,auto_exposure_bias=-.5,
        override_bloom_intensity=True,bloom_intensity=.23).items():
    settings.set_editor_property(prop,value)
camera_comp.set_editor_property('post_process_settings',settings)
spawn(ue.PlayerStart,'Viewer',(0,790,143)).set_actor_rotation(rotation,False)
assert levels.save_current_level()
for label in ['SK_Warden06','SK_WardenHero','A_Idle','A_Walk','A_Signal','A_Vent','A_Drive']:
    mesh=assets.load_asset(root+label)
    skeleton=mesh.get_editor_property('skeleton')
    ue.log('WARDEN_FOUNDRY_SKELETON '+label+' '+str(skeleton.get_path_name() if skeleton else None))
ue.log('WARDEN_FOUNDRY_STAGE '+level)
