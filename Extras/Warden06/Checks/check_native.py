"""Read assets directly from an unpacked BK06 project, without saving changes."""
from pathlib import Path
from collections import Counter
import unreal as ue, json
root=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
content=root/'Content'
library=ue.get_editor_subsystem(ue.EditorAssetSubsystem)
klass=Counter()
skeletons=set()
slots={}
textures={}
paths=sorted((content/'Bellkeeper').rglob('*.uasset'))
for p in paths:
    name='/Game/'+p.relative_to(content).with_suffix('').as_posix()
    obj=library.load_asset(name)
    assert obj is not None,name
    k=obj.get_class().get_name()
    klass[k]+=1
    if k in ('SkeletalMesh','AnimSequence'):
        skeletons.add(obj.get_editor_property('skeleton').get_path_name())
    if k=='SkeletalMesh':
        assigned=[x.get_editor_property('material_interface') for x in obj.get_editor_property('materials')]
        assert assigned and all(assigned),name
        slots[p.stem]=[a.get_name() for a in assigned]
    if k=='Texture2D' and p.stem.startswith(('T_Enamel_','T_Works_')):
        textures[p.stem]=[obj.blueprint_get_size_x(),obj.blueprint_get_size_y()]
assert len(paths)==42 and klass['SkeletalMesh']==12 and klass['Skeleton']==1 and klass['AnimSequence']==5,klass
assert len(skeletons)==1 and next(iter(skeletons)).endswith('SK_Warden_Skeleton.SK_Warden_Skeleton'),skeletons
assert len(textures)==6 and all(dim==[4096,4096] for dim in textures.values()),textures
assert sorted(slots['SK_Warden'])==['M_Enamel','M_PilotGlass','M_Works'],slots
out=dict(assets=len(paths),classes=klass,slots=slots,shared_skeleton=next(iter(skeletons)),texture_dimensions=textures)
(root.parent/'readback.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
ue.log('BK06_PORTABLE_OK')
