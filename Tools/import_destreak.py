"""Swap Brine's skin base for the destreaked map (Tools/skin_streak.py), keeping the original as SkinBase_Original.
Reversible: duplicate back from SkinBase_Original. Same compression (BC7) and sRGB as the original."""
import unreal as ue
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,TOOLS,props,save
src=mat.ART/'Player/Ochre/Brine/SkinBase_Destreaked.png'
folder='/Game/Workshop/Player/Ochre/Brine';path=folder+'/SkinBase';keep=folder+'/SkinBase_Original'
old=ED.load_asset(path);assert isinstance(old,ue.Texture2D),old
if not ED.does_asset_exist(keep):assert ED.duplicate_asset(path,keep) is not None,'backup failed'
task=props(ue.AssetImportTask(),filename=src.as_posix(),destination_path=folder,destination_name='SkinBase',automated=True,replace_existing=True,save=False)
TOOLS.import_asset_tasks([task])
tex=ED.load_asset(path)
props(tex,compression_settings=ue.TextureCompressionSettings.TC_BC7,srgb=True)
save(tex)
sha=hashlib.sha256(src.read_bytes()).hexdigest()
(src.with_suffix('.import.json')).write_text(json.dumps(dict(asset=path,backup=keep,sha256=sha),indent=2))
ue.log('DESTREAK_OK '+path+' '+sha[:12]+' size '+str(tex.blueprint_get_size_x()))
