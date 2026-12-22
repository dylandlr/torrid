"""Import the Atelier hand clips (Tools/atelier_retarget.py) as animation assets on a player edition's skeleton.

TORRID_PLAYER names the edition, TORRID_ATELIER_TAKES the performers (default Sef,Mara). Each
A_Rigger_Atelier_<Who>.fbx carries its .fbx.json record (frames, keyed hand chain); the clip's sha is
taken at import and written to Atelier.import.json, the receipt. Clips are 60 fps, like FTake's timeline.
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
takes=os.getenv('TORRID_ATELIER_TAKES','Sef,Mara').split(',')
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj
owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
done={}
for take in takes:
    name='A_Rigger_Atelier_'+take;src=base/(name+'.fbx')
    rec=json.loads(Path(str(src)+'.json').read_text());info=dict(frames=rec['frames'][1]-rec['frames'][0]+1)
    assert len(rec['keyed'])==32,take
    sha=hashlib.sha256(src.read_bytes()).hexdigest()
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
