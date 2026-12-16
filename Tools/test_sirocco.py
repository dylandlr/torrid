"""Verify local source provenance, material baking, UE imports and portable comparisons."""
from pathlib import Path
import json,hashlib,struct
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parents[1]
base=root/'Art/Sirocco'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=json.loads((base/'Receipts.json').read_text(encoding='utf-8-sig'))
assert len(rows)==len(set(j['request_id'] for j in rows))==14
materials=json.loads((base/'Tiles.json').read_text())
assert len(materials)==8
for row in rows:
    src=base/row['file']
    if src.suffix=='.png':
        with Image.open(src) as im:
            assert im.size==(2048,2048)
            im.verify()
    else:
        assert src.name=='Cicada.glb'
        with src.open('rb') as f:assert struct.unpack('<4sII',f.read(12))==(b'glTF',2,src.stat().st_size)
        receipt=json.loads((base/'Native/Verified.json').read_text())['Cicada']
        assert sha(src)==receipt['glb']
        for name,digest in receipt['maps'].items():assert sha(base/'Native'/name)==digest
        assert row['input']['image_urls']==[next(r['original'] for r in rows if r['file']=='Keeper.png')]
for mat in materials:
    name=mat['name']
    assert sha(base/(name+'.png'))==mat['source']
    report=[]
    for suffix,digest in mat['maps'].items():
        p=base/('T_Dust_'+name+'_'+suffix+'.png')
        assert sha(p)==digest
        with Image.open(p) as im:
            assert im.size==(2048,2048)
            rgb=np.asarray(im)
            if suffix=='B':
                assert np.max(abs(rgb[0].astype(int)-rgb[-1]))<=1 and np.max(abs(rgb[:,0].astype(int)-rgb[:,-1]))<=1
            if suffix=='N':
                sampled=rgb[::7,::7].astype(float)/127.5-1
                assert np.max(np.abs(np.linalg.norm(sampled,axis=2)-1))<.007 and sampled[:,:,2].min()>0
            assert (root/'Content/Workshop/Sirocco'/(p.stem+'.uasset')).is_file()
    print(name,'2048, periodic base, unit normals, verified hashes')
for file,needle in [('NativeCheck','VEY_NATIVE matching XYZ N UV 80'),('NativeCheck','VEY_NATIVE PASS Cicada 50000'),('NativeCheck','VEY_NATIVE tangents Cicada suspect 0 /'),('DustCheck','SIROCCO_OK'),('HallGame','VEY HALL PASS'),('ReedGame','REEDS PASS')]:
    log=(root/'Saved/Logs'/(file+'.log')).read_text(encoding='utf-8',errors='ignore').replace('\0','')
    assert needle in log,(file,needle)
print('PASS 13 generated sources, 24 baked maps, four enamels and one 50K casting')
