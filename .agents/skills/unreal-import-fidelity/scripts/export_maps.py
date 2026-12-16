"""Export the original 2D texture sources in an Unreal checkout for Blender review."""
import os,re,unreal as ue
from pathlib import Path

root=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()))/'ImportReview/Textures'
paths=os.environ['IMPORT_REVIEW_TEXTURES'].split()
assert paths and len(set(paths))==len(paths)
for src in paths:
    if not re.fullmatch('/Game/(?:[a-zA-Z0-9_]+/)*[a-zA-Z0-9_]+',src):
        raise ValueError(src)
    obj=ue.EditorAssetLibrary.load_asset(src)
    if not isinstance(obj,ue.Texture2D):raise ValueError(src)
    out=root/(src[6:]+'.png')
    out.parent.mkdir(exist_ok=True,parents=True)
    task=ue.AssetExportTask()
    task.object=obj
    task.automated=True
    task.prompt=False
    task.replace_identical=True
    task.filename=out.as_posix()
    task.exporter=ue.TextureExporterPNG()
    if not ue.Exporter.run_asset_export_task(task) or not out.is_file():raise ValueError(src)
    ue.log('SOURCE_MAP '+src+' '+str(out.stat().st_size))
