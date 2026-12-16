"""Run as a UE Python commandlet with IMPORT_REVIEW_ASSETS set to space-separated /Game paths."""
import os, json, re
from pathlib import Path
import unreal as ue

dest=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()))/'ImportReview'
dest.mkdir(parents=True,exist_ok=True)
db=ue.get_editor_subsystem(ue.EditorAssetSubsystem)
for path in os.environ['IMPORT_REVIEW_ASSETS'].split():
    if not re.fullmatch('/Game/[a-zA-Z0-9_/]+',path):raise ValueError(path)
    obj=db.load_asset(path)
    if not isinstance(obj,(ue.StaticMesh,ue.SkeletalMesh)):raise TypeError(path)
    rigged=isinstance(obj,ue.SkeletalMesh)
    subsystem=ue.SkeletalMeshEditorSubsystem if rigged else ue.StaticMeshEditorSubsystem
    tools=ue.get_editor_subsystem(subsystem) or ue.get_default_object(subsystem)
    cfg=tools.get_lod_build_settings(obj,0)
    report=dict(path=path,rigged=rigged,settings={},materials=[])
    for key in ['use_full_precision_u_vs','use_high_precision_tangent_basis','recompute_normals','recompute_tangents']:
        report['settings'][key]=cfg.get_editor_property(key)
    for slot in obj.get_editor_property('materials' if rigged else 'static_materials'):
        surface=slot.get_editor_property('material_interface')
        entry={'surface':surface.get_path_name() if surface else None,'maps':[]}
        report['materials'].append(entry)
        if isinstance(surface,ue.Material):
            for tex in ue.MaterialEditingLibrary.get_material_used_textures(surface):
                if isinstance(tex,ue.Texture2D):
                    entry['maps'].append(dict(name=tex.get_path_name(),size=[tex.blueprint_get_size_x(),tex.blueprint_get_size_y()],
                        srgb=tex.get_editor_property('srgb'),compression=str(tex.get_editor_property('compression_settings')),
                        green_flip=tex.get_editor_property('flip_green_channel')))
        if not entry['maps']:entry['maps']=None  # null RHI or unresolved instance, do not infer a pass
    out=dest/(path[6:].replace('/','__')+'.fbx')
    task=ue.AssetExportTask()
    opt=ue.FbxExportOption()
    for k,v in dict(ascii=False,vertex_color=True,level_of_detail=False,collision=False,export_source_mesh=False).items():
        opt.set_editor_property(k,v)
    for k,v in dict(object=obj,filename=str(out),automated=True,prompt=False,replace_identical=True,options=opt).items():
        task.set_editor_property(k,v)
    if not ue.Exporter.run_asset_export_task(task) or not out.stat().st_size:raise RuntimeError(path)
    out.with_suffix('.json').write_text(json.dumps(report,indent=2))
    ue.log('IMPORT_REVIEW '+path+' '+str(report['settings']))
