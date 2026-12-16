"""Check the playable Brine deliveries together after the three Unreal runs."""
from pathlib import Path
import hashlib,json
from PIL import Image, ImageChops, ImageStat
R=Path(__file__).resolve().parents[1]
P=R/'Previews'
stage=R/'Builds/Weave/Windows'
exe=Path('Torrid/Binaries/Win64/Torrid.exe')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sleeve_motion(ed):
    # Front camera, subject's right arm at screen left. Compare to the
    # stationary unhooded pose before either shoulder is lifted.
    boxes=((650,223,750,377),(850,223,950,377))
    result={}
    with Image.open(P/ed/'Unhood.png') as base:
        for label in ('Inspect','Turn','Extend'):
            with Image.open(P/ed/(label+'.png')) as frame:
                delta=ImageChops.difference(base.convert('RGB'),frame.convert('RGB'))
                right,left=(round(sum(ImageStat.Stat(delta.crop(box)).mean)/3,3) for box in boxes)
                result[label]=dict(right=right,left=left)
                active,still=(right,left) if label=='Extend' else (left,right)
                assert active>still+1.5,(ed,label,right,left)
    return result
def diff(label):
    box=(640,95,960,847)
    with Image.open(P/'Brine'/(label+'.png')) as a, Image.open(P/'Marl'/(label+'.png')) as b:
        delta=ImageChops.difference(a.convert('RGB').crop(box),b.convert('RGB').crop(box))
        return round(sum(ImageStat.Stat(delta).mean)/3,5)
assert digest(stage/exe)==digest(R/'Binaries/Win64/Torrid.exe')
assert (stage/'Play Brine.cmd').is_file()
assert '-RiggerEdition=Marl' in (stage/'Play Marl.cmd').read_text(encoding='utf-8-sig')
pak=stage/'Torrid/Content/Paks'
latest=max(p.stat().st_mtime for p in pak.glob('*.ucas'))
palm=(R/'Content/Workshop/Player/M_Rigger_WorldSkin.uasset')
assert latest>palm.stat().st_mtime,'repackage the world material'
audit={'build_sha256':digest(stage/exe),'editions':{}}
reference=read(P/'Brine/BrinePlay.json')
for path in ['Brine/BrinePlay','Marl/MarlPlay','Brine/BrineEditorQA']:
    file=P/(path+'.json')
    assert file.stat().st_mtime>latest,'stale replay '+path
    run=read(file)
    assert (run['frames'],run['clock'])==(480,24)
    assert run['actions']==reference['actions']==[0,1,2,3,4,5,6,11,12]
    rows=run['samples']
    assert len(rows)==len(reference['samples'])==80
    for x,y in zip(rows,reference['samples']):
        assert x[:3]==y[:3] and max(abs(float(u)-float(v)) for u,v in zip(x[3:],y[3:]))<.01,(path,x,y)
    assert len(run['fit'])==80 and {v[1] for v in run['fit']}=={'0','1','2'}
    for a,b in zip(run['fit'],reference['fit']):
        assert a[:3]==b[:3] and abs(float(a[4])-float(b[4]))<.03 and abs(float(a[3])-float(b[3]))<.03
    if path.endswith('EditorQA'):
        assert len(run['parity'])==17 and max(run['parity'].values())<8
        audit['editor_mean_absolute_rgb']=run['parity']
        break
    ed=path.split('/')[0]
    video=P/ed/(ed+'.mp4')
    assert video.stat().st_mtime>latest and video.stat().st_size>500000
    geometry=read(P/ed/'Geometry.json')
    base=R/'Art/Player'/ed
    cloth=read(R/'Saved/ClothQA'/(ed+'.json'))
    assert cloth['blend_sha256']==digest(base/'Rigger.blend')
    assert not cloth['resimulated'] and len(cloth['clips'])==5
    assert all(not v['behind_surface'] and v['loop_delta_cm']<.001 for v in cloth['clips'].values())
    assert len(geometry)==4 and all(len(g['frames'])==5 for g in geometry.values())
    assert (base/'Verified.json').is_file()
    for file in ('Foundation','Rigger','Unhood','RiggerHands'):
        assert (P/ed/(file+'.glb')).stat().st_mtime>=(base/'Rigger.blend').stat().st_mtime
    form=read(P/ed/'Tailor.json')
    assert form['nonmanifold_edges']==form['nonmanifold_vertices']==0 and form['euler']==2
    assert len(form['joint_travel_m'])==5 and form['weight_error']<.0001
    assert sum(n.startswith('digit') for n in form['weighted_bones'])==30
    assert (P/ed/'Tailor.json').stat().st_mtime>=(P/ed/'Tailor.glb').stat().st_mtime
    audit['editions'][ed]=dict(
        sleeve_delta=sleeve_motion(ed),form_vertices=form['vertices'],form_sha256=digest(P/ed/'Tailor.glb'),
        apron_samples=sum(row['vertex_samples'] for row in cloth['clips'].values()),
        animation_samples=sum(row['frames'] for row in cloth['clips'].values()),
        deepest_penetration_cm=max(row['max_overlap_cm'] for row in cloth['clips'].values()),
        live_response_degrees=max(abs(float(row[4])) for row in run['fit']),
        cloth_swing_degrees={k:v['excursion_deg'] for k,v in cloth['clips'].items()},
        video_sha256=digest(video),frames=run['frames'],actions=run['actions'],
        triangles={k:sum(m['triangles'] for m in g['meshes'].values()) for k,g in geometry.items()})
audit['wardrobe_change_center_crop']={label:diff(label) for label in ('Palm','Feet','Walk','Sprint','Outfit','Unhood','Foundation','Inspect','Extend')}
d=audit['wardrobe_change_center_crop']
assert d['Outfit']>d['Palm']+.5 and d['Foundation']>d['Palm']+.5,d
short=P/'Weave.mp4'
assert short.stat().st_mtime>max((P/ed/(ed+'.mp4')).stat().st_mtime for ed in ('Brine','Marl'))
audit['comparison_sha256']=digest(short)
(P/'WeaveQA.json').write_text(json.dumps(audit,indent=2))
print('PASS matching action, view and gait samples across three runs')
print('PASS wardrobe changes pixels on the body, close-camera palm retained',d)
print('Largest sampled editor vs packaged mean difference',max(run['parity'].values()))
