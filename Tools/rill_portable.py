"""Rebase import metadata in the preview project before public distribution."""
import unreal as ue
from pathlib import Path
import shutil,hashlib
R=Path(__file__).resolve().parents[1]
P=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
assert P==(R/'Saved/Studio/Opal/Preview').resolve()
A=ue.get_editor_subsystem(ue.EditorAssetSubsystem)
for name in ['Albedo','Roughness','Normal','SK_Ember']:
    src=R/'Art'/('Rill/Ember/SK_Ember.fbx' if name=='SK_Ember' else 'References/HandR/Maps/'+name+'.png')
    dest=P/'Content/Workshop/Rill/Ember/Sources'/src.name
    dest.parent.mkdir(exist_ok=True,parents=True)
    if not dest.exists():shutil.copyfile(src,dest)
    assert src.read_bytes()==dest.read_bytes()
    asset=A.load_asset('/Game/Workshop/Rill/Ember/'+name)
    data=asset.get_editor_property('asset_import_data')
    data.scripted_add_filename(dest.as_posix(),0,'')
    assert A.save_loaded_asset(asset,only_if_is_dirty=False)
    raw=(dest.parent.parent/(name+'.uasset')).read_bytes()
    assert b'users/' not in raw.lower() and b'users\\' not in raw.lower(),name
    ue.log('RILL PORTABLE '+name)
