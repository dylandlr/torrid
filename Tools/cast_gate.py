"""Fail fast on invalid landmarks, missing layers and unsuitable portrait plates."""
from cast_measure import *
import re
from PIL import Image
if not __debug__:raise RuntimeError('Assertions are required')
roles=json.loads((D/'Roles.json').read_text(encoding='utf-8-sig'))
assert len(set(k.lower() for k in roles))==len(roles)
for n in sys.argv[1:] or roles:
    c=roles[n]
    assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,39}',n)
    assert 0<c['forehead']<c['brow']<c['eyes']<c['nose']<c['mouth']<c['chin']<600,n
    assert 140<c['center']<460 and 32<c['pitch']<86 and 0<c['depth']<22
    u,eye,p,nose,mouth,chin,brow,hair=c['portrait']
    assert 0<hair<brow<eye<nose<mouth<chin<520 and p>0 and 0<u-p<u+p<520
    assert c['blinks'] and all(.1<t<7.9 for t in c['blinks'])
    assert c['turn'] in [-1,1] and 10<c['armSplit']<25 and 0<=c['reach']<=28
    assert len(c['tint'])==3 and (c.get('hairCount',1140)>0 or c.get('glasses'))
    plate=c.get('facePlate',n)
    assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,39}',plate)
    with Image.open(D/(plate+'.png')) as im:assert im.width==im.height>=1024,(plate,im.size)
    a,tr,h,face,first,piv,digits=load(n)
    dep=np.load(D/(n+'Depth.npy'))
    for x in [-c['pitch'],0,c['pitch']]:
        assert dep[c['eyes'],c['center']+x]>c['depth'],(n,'check surface depth')
    print('Fit passed',n,'source',round(h,1),'cm',flush=True)
