"""Verify fal -> Blender -> Unreal handoff and compare source texture digests."""
from pathlib import Path
import hashlib, json, struct, wave
from PIL import Image
root=Path(__file__).resolve().parents[1]
folder=root/'Art/Service'
native=folder/'Native'
read=lambda name:json.loads(name.read_text(encoding='utf-8-sig'))
jobs=read(folder/'Receipts.json')
assert len(jobs)==len(set(r['request_id'] for r in jobs))==8
urls={j['file']:j['original'] for j in jobs}
records=read(native/'Verified.json')
indexed={r['code']:r for r in read(native/'Index.json')}
assert set(indexed)==set(records)=={'Mole','Dew','Sweep','Porter'}
digest=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
engine=root/'Content/Workshop/Service'
log=(root/'Saved/Logs/ServiceVerify.log').read_text(errors='replace')
assert log.count('VEY_NATIVE matching XYZ N UV 80')==4 and 'VEY_NATIVE_OK' in log
for role,mesh in indexed.items():
    with Image.open(folder/(role+'.png')) as ref:
        assert ref.size==(2048,2048)
        ref.verify()
    job=next(j for j in jobs if j['file']==role+'.glb')
    assert job['input']['image_urls']==[urls[role+'.png']]
    glb=folder/job['file']
    assert digest(glb)==records[role]['glb']==mesh['original']
    with glb.open('rb') as f:
        assert struct.unpack('<4sII',f.read(12))==(b'glTF',2,glb.stat().st_size)
    assert mesh['triangles']==50_000
    assert f'VEY_NATIVE PASS {role} 50000' in log and f'VEY_NATIVE tangents {role} suspect 0 /' in log
    for filename, h in mesh['files'].items():
        assert digest(native/filename)==h
    for suffix in ('Base','MR','Normal'):
        filename=f'T_Vey_{role}_{suffix}.png'
        assert mesh['files'][filename]==records[role]['maps'][filename]
        with Image.open(native/filename) as tex:
            assert tex.size==(2048,2048)
            tex.verify()
        assert (engine/(filename[:-4]+'.uasset')).is_file()
    for prefix in ('M_Vey_','SM_Vey_'):assert (engine/(prefix+role+'.uasset')).is_file()
    with wave.open(str(root/'Content/AudioSource'/f'Works{role}.wav')) as w:
        assert w.getparams()[:3]==(2,2,44100) and 2*44100<w.getnframes()<3*44100
    print('PASS',role,'50K faces, 80 UE samples, 3x2K maps, verified source and PCM')

