"""Check the playable Rigger deliveries together after the three Unreal runs."""
from pathlib import Path
import hashlib,json
from PIL import Image, ImageChops, ImageStat
R=Path(__file__).resolve().parents[1]
P=R/'Previews'
stage=R/'Builds/Rigger/Windows'
exe=Path('Torrid/Binaries/Win64/Torrid.exe')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def diff(label):
    box=(640,95,960,847)
    with Image.open(P/'Rigger'/(label+'.png')) as a, Image.open(P/'SaltRunner'/(label+'.png')) as b:
        delta=ImageChops.difference(a.convert('RGB').crop(box),b.convert('RGB').crop(box))
        return round(sum(ImageStat.Stat(delta).mean)/3,5)
assert digest(stage/exe)==digest(R/'Binaries/Win64/Torrid.exe')
assert (stage/'Visit Ash Stairs.cmd').is_file()
assert '-RiggerEdition=SaltRunner' in (stage/'Play Salt Runner.cmd').read_text(encoding='utf-8-sig')
pak=stage/'Torrid/Content/Paks'
latest=max(p.stat().st_mtime for p in pak.glob('*.ucas'))
palm=(R/'Content/Workshop/Player/M_Rigger_WorldSkin.uasset')
assert latest>palm.stat().st_mtime,'repackage the world material'
audit={'build_sha256':digest(stage/exe),'editions':{}}
reference=read(P/'Rigger/RiggerPlay.json')
for path in ['Rigger/RiggerPlay','SaltRunner/SaltRunnerPlay','Rigger/RiggerEditorQA']:
    file=P/(path+'.json')
    assert file.stat().st_mtime>latest,'stale replay '+path
    run=read(file)
    assert (run['frames'],run['clock'])==(338,24)
    assert run['actions']==reference['actions']==[0,1,2,3,4,5,6,11,12]
    rows=run['samples']
    assert len(rows)==len(reference['samples'])==57
    for x,y in zip(rows,reference['samples']):
        assert x[:3]==y[:3] and max(abs(float(u)-float(v)) for u,v in zip(x[3:],y[3:]))<.01,(path,x,y)
    if path.endswith('EditorQA'):
        assert len(run['parity'])==11 and max(run['parity'].values())<8
        audit['editor_mean_absolute_rgb']=run['parity']
        break
    ed=path.split('/')[0]
    video=P/ed/(ed+'.mp4')
    assert video.stat().st_mtime>latest and video.stat().st_size>500000
    geometry=read(P/ed/'Geometry.json')
    audit['editions'][ed]=dict(video_sha256=digest(video),frames=run['frames'],actions=run['actions'],
        triangles={k:sum(m['triangles'] for m in g['meshes'].values()) for k,g in geometry.items()})
audit['wardrobe_change_center_crop']={label:diff(label) for label in ('Palm','Feet','Walk','Sprint','Outfit')}
d=audit['wardrobe_change_center_crop']
assert d['Outfit']>d['Palm']+.5,d
(P/'PlayerQA.json').write_text(json.dumps(audit,indent=2))
print('PASS matching action, view and gait samples across three runs')
print('PASS wardrobe changes pixels on the body, close-camera palm retained',d)
print('Largest sampled editor vs packaged mean difference',max(run['parity'].values()))

