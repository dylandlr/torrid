"""Verify offline sources, materials, provider accounting, rendered takes and review links."""
from pathlib import Path
import json, hashlib, re
from PIL import Image
root=Path(__file__).resolve().parents[1]
review=root/'Previews/Iris'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
account=dict(new_credits=0,visual_cost=0.,sources={},bodies={})
for name in ['Iris','Pores']:
    p=root/'Art/Player/Weave'/name
    receipt=read(p.with_suffix('.json'))
    meta=receipt['result']['images'][0]
    with Image.open(p.with_suffix('.png')) as im:
        assert im.size==(meta['width'],meta['height'])==(2048,2048)
        im.verify()
    account['visual_cost']+=receipt['result']['usage']['cost']
    account['sources'][name]=dict(sha256=sha(p.with_suffix('.png')),request_id=receipt['request_id'])
for ed in ['Brine','Marl']:
    folder=root/'Art/Player'/ed
    for batch,take in [('After','Below'),('Speech','Bell')]:
        stem=take+'_'+ed
        art=read(folder/(batch+'.json'))
        ledger=read(folder/(batch+'.ledger.json'))[stem]
        perf=read(folder/(take+'Performance.json'))
        assert perf['provider']=='Fish Audio' and perf['voice']==art['voice'] and perf['model']==art['model']
        assert perf['source_sha256']==ledger['sha256']==sha(folder/(stem+'.wav'))
        assert perf['credits']==ledger['credits_charged']
        if batch=='After':account['new_credits']+=perf['credits']
    report=read(folder/'Blend.json')
    receipt=read(folder/'BlendImport.json')
    assert report['transferred_normals'] and len(report['shapes'])==38
    assert sorted(report['shapes'])==receipt['shapes']
    assert set(receipt['slots'])==set(report['materials'])=={'Iris','Cornea','Head','VeyFace','Sclera'}
    assert sha(folder/'SK_Rigger_Blend.fbx')==report['sha256']==receipt['sha256']
    account['bodies'][ed]=dict(triangles=report['triangles'],controls=len(report['shapes']),materials=receipt['slots'])
print(json.dumps(account,indent=2))
if __name__=='__main__':
    import sys
    if '--sources' in sys.argv:sys.exit(0)
    for path in re.findall(r'(?:src|href)="([^"]+)"',(review/'index.html').read_text(encoding='utf-8-sig')):
        assert (review/path).is_file(),path
    for ed in ('Marl','Brine'):
        for state in ('Open','Shut'):
            with Image.open(review/ed/('Blender'+state+'.png')) as im:
                assert im.size==(960,430)
                im.verify()
    (review/'Assets.json').write_text(json.dumps(account,indent=2))
    print('All sources, packed performances and linked local files passed')
