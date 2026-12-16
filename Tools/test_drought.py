"""Read-only checks for physically distinct tile sets. No service access."""
import numpy as np
from PIL import Image
from pathlib import Path
from hashlib import sha256
import json
base=Path(__file__).resolve().parents[1]/'Art'/'Drought'
tiles=json.loads((base/'Index.json').read_text(encoding='utf-8-sig'))
assert len(tiles)==6
seen=set()
for item in tiles:
    code=item['code']
    peak=0
    assert item['period_cm']>0
    for kind in ('B','NDX','ORM'):
        p=base/f'T_{code}_{kind}.png'
        digest=sha256(p.read_bytes()).hexdigest()
        assert digest==item['sha256'][kind] and digest not in seen,p
        seen.add(digest)
        with Image.open(p) as im:
            assert im.size==(1024,1024) and im.mode=='RGB',p
            a=np.array(im,dtype=np.float32)
        if kind=='NDX':
            v=a/127.5-1.0
            assert v[:,:,2].min()>0 and np.abs(np.linalg.norm(v,axis=-1)-1).max()<.008
            assert v[:,:,0].std()>.017 and v[:,:,1].std()>.017
        elif kind=='ORM':
            assert a[:,:,0].min()>100 and a[:,:,1].std()>4 and a[:,:,1].min()>=30
        else:
            assert a.std(axis=(0,1)).max()>6
        # Compare both wrap transitions against the distribution of all
        # neighbouring column/row differences in this specific pattern.
        for k in (0,1):
            d=np.abs(a-np.roll(a,1,k)).mean(axis=(1-k,2))
            ratio=d[0]/max(1,np.percentile(d,99.95))
            peak=max(ratio,peak)
            assert ratio<1.3,(code,kind,k,ratio)
    print('PASS',code,'seam / near-maximum interior gradient %.2f'%peak)
print('PASS',len(seen),'distinct maps, 6 full material groups, correct dimensions and normal lengths')

