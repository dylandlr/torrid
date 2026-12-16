"""Fetch original CC0 texture files. See Art/Credits.md."""
from pathlib import Path
from hashlib import md5
from concurrent.futures import ThreadPoolExecutor
import requests
out = Path(__file__).resolve().parents[1]/'Art'
def fetch(asset):
    url='https://api.polyhaven.com/files/'+asset
    tree=requests.get(url,headers={'User-Agent':'Torrid offline game authoring'},timeout=60).json()
    for field in (['hdri'] if 'hdri' in tree else ['Diffuse','nor_dx','Rough']):
        spec=tree[field]['4k']['hdr'] if field=='hdri' else tree[field]['2k']['jpg']
        p=out/spec['url'].rsplit('/',1)[1]
        if not p.exists():
            r=requests.get(spec['url'],timeout=80)
            r.raise_for_status()
            assert md5(r.content).hexdigest()==spec['md5']
            p.write_bytes(r.content)
        print(p.name,p.stat().st_size)
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(fetch,['worn_cracked_plaster','metal_plate','marble_01','qwantani_sunset_puresky','lacquered_cherry_wood','quatrefoil_jacquard_fabric','rock_face_03','granite_tile_02','velour_velvet']))
import numpy as np
from PIL import Image
for path in out.glob('*diff_2k.jpg'):
    im = np.asarray(Image.open(path).convert('RGB'), np.float32)/255.
    print(path.name, (im**2.2).mean(axis=(0,1)))
