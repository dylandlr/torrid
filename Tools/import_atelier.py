"""Import the Atelier retargets (Tools/player_retarget_atelier.py) as animation assets on a player edition's skeleton.

TORRID_PLAYER names the edition. Atelier.json carries shas and frame counts; Atelier.import.json is the receipt.
"""
import unreal as ue
from pathlib import Path
import sys,json,hashlib,os,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,TOOLS,props,save
edition=os.getenv('TORRID_PLAYER','Oakum')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
dest=mat.DEST='/Game/Workshop/Player/'+edition
base=mat.ART/'Player'/edition
meta=json.loads((base/'Atelier.json').read_text())
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj
owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
done={}
for take,info in meta['takes'].items():
    name='A_Rigger_Atelier_'+take;src=base/(name+'.fbx')
    sha=hashlib.sha256(src.read_bytes()).hexdigest();assert sha==info['sha'],take
    target=dest+'/'+name
    if not ED.does_asset_exist(target):
        opt=ue.FbxImportUI()
        props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=False,import_animations=True,create_physics_asset=False,
              import_materials=False,import_textures=False,override_full_name=True,skeleton=owner,mesh_type_to_import=ue.FBXImportType.FBXIT_ANIMATION)
        props(opt.get_editor_property('anim_sequence_import_data'),use_default_sample_rate=False,custom_sample_rate=60,remove_redundant_keys=False,import_bone_tracks=True,convert_scene=True,convert_scene_unit=True)
        job=props(ue.AssetImportTask(),filename=src.as_posix(),destination_path=dest,destination_name=name,factory=ue.FbxFactory(),automated=True,replace_existing=False,save=True,options=opt)
        TOOLS.import_asset_tasks([job])
    anim=read(target,ue.AnimSequence)
    assert anim.get_editor_property('skeleton')==owner
    assert abs(anim.get_play_length()-(info['frames']-1)/60)<.02,(take,anim.get_play_length())
    save(anim);done[take]=dict(sha=sha,seconds=round(anim.get_play_length(),3))
    ue.log('ATELIER_CLIP '+take+' '+str(anim.get_play_length()))
(base/'Atelier.import.json').write_text(json.dumps(done,indent=2))
ue.log('ATELIER_OK '+str(len(done)))
