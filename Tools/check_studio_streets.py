"""Audit the published Vey street comparison against the source game and the recorded visits."""
import json
from PIL import Image, ImageChops, ImageStat
import studio
from studio_streets import D, P, R, digest

def compare():
    if not __debug__:raise RuntimeError('Assertions required')
    def read(tag,what):return json.loads((D/tag/(what+'.json')).read_text())
    tags=['Original','OchreWash','Castings','Finished','MainGame']
    receipts=[read(t,'Receipt') for t in tags]
    base,washed,raised,lowered,live=receipts
    mats=read(tags[0],'Materials')
    current=read('MainGame','Materials')
    assert all(read(t,'Materials')==current for t in tags[1:])
    assert set(mats)==set(current)
    changed=sorted(k for k in mats if current[k]!=mats[k])
    assert changed==['M_Dust_Flags.uasset','M_Dust_Setts.uasset']
    for root,rec in [(P,lowered),(R,live)]:
        # These were the last street-study binaries before the merchant build.
        archive=D/'MainGame/Baseline'/('Game' if root==R else 'Preview')/'UnrealEditor-Torrid.dll'
        assert digest(archive)==rec['module']
        for k,v in current.items():assert digest(root/'Content/Workshop/Sirocco'/k)==v
    files=['BoroughHalls.inl','BoroughFinishes.inl','BoroughKerbs.inl']
    for name in files:
        rel='Source/Torrid/'+name
        def content(root):return (root/rel).read_text(encoding='utf-8-sig').strip()
        assert content(P)==content(R)!=content(D/'Original')
    for tag,record in zip(tags,receipts):
        assert record['tag']==tag and len(record['shots'])==28
        assert record['rooms']==base['rooms'] and record['walkers']==base['walkers']
        assert record['sites']==(base if tag in tags[:2] else live)['sites']
        for i,shot in enumerate(record['shots']):
            assert shot['id']==i and shot['name']==f'Hall{i:02}.png'
            assert digest(D/tag/'Saved/Screenshots'/shot['name'])==shot['hash']
    deltas=live['triangle_increase']
    assert all(x>0 for x in deltas[:15]) and deltas[15]==0
    pct=[100*d/int(site[-1]) for d,site in zip(deltas,base['sites'])]
    differences=[]
    for shot in live['shots']:
        f='Saved/Screenshots/'+shot['name']
        with Image.open(D/'MainGame'/f) as a, Image.open(D/'Finished'/f) as b:
            diff=ImageChops.difference(a.convert('RGB'),b.convert('RGB'))
            differences.append(round(sum(ImageStat.Stat(diff).mean)/3,5))
    assert max(differences)<4,differences
    checks=(D/'CacheCheck.log').read_text(encoding='utf8',errors='replace')
    assert 'SIROCCO_OK' in checks and checks.count('SIROCCO PASS M_Dust_')==12
    for log in (checks,(D/'MainGame/Run.log').read_text(errors='replace')):
        assert 'GetInitialMipData failed for /Game/Workshop/Sirocco/' not in log
    report=dict(passes=tags,screenshots=140,viewpoints=28,surfaces=changed,source=files,
        matched_room_names=len(base['rooms']),matched_walk_counts=len(base['walkers']),
        new_triangles=deltas,percent_increase=[round(x,3) for x in pct],
        preview_to_main_mean_absolute_rgb_error_0_to_255=differences,verified_materials=12)
    studio.write(studio.D/'StreetsProof.json',json.dumps(report,indent=2))
    print('Verified 140 frames. Max triangle delta %.3f percent. Max mean RGB delta %.5f.'%(max(pct),max(differences)))
if __name__=='__main__':compare()
