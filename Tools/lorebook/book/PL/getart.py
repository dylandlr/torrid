import json,glob,os
from PIL import Image
os.makedirs('PL/art',exist_ok=True);U=set(['c0_wayin','c4_handcart'])
import sys;sys.path.insert(0,'PL')
from plans import XP
U|={v[0] for v in XP.values()}|{'c2_tramnight'}
for i in range(1,13):
    for e in json.load(open(f'../plain/c{i}.json'))['entries']:
        p=e.get('pic') or {}
        if p.get('reuse'):U.add(p['reuse'])
for u in sorted(U):
    o=f'PL/art/{u}.jpg'
    g=[x for x in glob.glob(f'../art/**/{u}.*',recursive=True)+glob.glob(f'../masks/**/{u}.*',recursive=True) if x.endswith(('webp','png','jpg'))]
    if not g: g=glob.glob(f'art/{u}.jpg')
    if not g: print('none',u);continue
    im=Image.open(sorted(g,key=lambda x:-Image.open(x).size[0])[0]).convert('RGB')
    if not os.path.exists(o): im.save(o,quality=92)
    print(u,im.size,round(im.size[0]/im.size[1],2),end='; ')
