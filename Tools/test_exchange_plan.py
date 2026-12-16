"""Determinism, physical clearance, variation and negative cases for the building compiler."""
from exchange_plan import *
from copy import deepcopy
def run():
    if not __debug__:raise RuntimeError('Checks require assertions')
    cfg=json.loads((ART/'Brief.json').read_text(encoding='utf-8-sig'))
    p=compile_set(cfg);gold=json.loads((ART/'Plans.json').read_text(encoding='utf-8-sig'))
    p['paths']=validate(p)
    assert p==gold,'stale plans'
    if (ART/'Meshes.json').exists():
        rows=json.loads((ART/'Meshes.json').read_text())
        for name,r in rows['assets'].items():
            f=ART/'Native'/('SM_EX_'+name+'.fbx')
            assert r['sha']==hashlib.sha256(f.read_bytes()).hexdigest(),name
            assert r['triangles']>10 and set(r['materials'])<=rows['surfaces'].keys()
        for b in p['plots']:assert rows['assets'][b['id']]['origin']==[b['x'],b['y'],0]
        assert sum(r['kind']=='module' for r in rows['assets'].values())==19
        if (ART/'Imported.json').exists():
            seen=json.loads((ART/'Imported.json').read_text())
            assert seen['signature']==hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
            assert set(seen['metrics'])==set(rows['assets'])
            for k,row in rows['assets'].items():
                assert set(seen['metrics'][k]['materials'])==set(row['materials'])
    def reject(fn):
        try:fn()
        except (AssertionError,ValueError,KeyError):return
        raise AssertionError('fault passed')
    reject(lambda:compile_set(dict(seed=0,plots=cfg['plots']*2)))
    for key,value in [('levels',10),('depth',488),('bays',1),('id','../Test'),('crown','unknown')]:
        b=dict(cfg['plots'][0]);b[key]=value
        reject(lambda:compile_set(dict(seed=3,plots=[b])))
    bad=deepcopy(p);bad['plots'][0]['floors'][0]['objects'].append(['wall',bad['plots'][0]['width']/2,90,bad['plots'][0]['width'],100])
    reject(lambda:validate(bad))
    variation=set()
    for i in range(12):
        b=dict(cfg['plots'][0],levels=2,depth=831+i*45,bays=2+i%6)
        solo=compile_set(dict(seed=i,plots=[b]))
        assert validate(solo)==3
        variation.add((solo['plots'][0]['width'],solo['plots'][0]['door']))
    assert len(variation)>=6
    print('PASS',len(p['plots']),'lots',p['paths'],'clear paths, 12 variations, 7 rejected faults')
if __name__=='__main__':run()
