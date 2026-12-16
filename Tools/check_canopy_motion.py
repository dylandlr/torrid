from pathlib import Path
import sys,json,subprocess,hashlib
import numpy as np
sys.path.insert(0,'Tools')
from movies import executable
from studio_streets import digest
import studio
d=studio.D
# Decode frames on both sides of every cut and halfway through each walk.
def read(name,width):
    p=d/(name+'.mp4')
    raw=subprocess.check_output([str(executable()),'-v','error','-i',str(p),'-vf',r'select=eq(mod(n\,96)\,0)+eq(mod(n\,96)\,95)+eq(mod(n\,96)\,48),scale='+str(width)+':180','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'])
    return np.frombuffer(raw,dtype=np.uint8).reshape(15,180,width,3).astype('f')
a=read('SluiceCrossing',320);b=read('Exchanges',320);joined=read('CanopyPair',640)
def err(frames):
    d=np.abs(frames).mean((1,2,3))
    assert d.max()<4,d
    return d.tolist()
proof=dict(left=err(joined[:,:,:320]-a),right=err(joined[:,:,320:]-b),frames=[i for i in range(480) if i%96 in (0,48,95)],films={n:digest(d/(n+'.mp4')) for n in ['Exchanges','CanopyPair','CanopyCrossing','SluiceCrossing']})
print('Matched',len(proof['frames']),'pairs. Max downsampled mean difference:',max(proof['left']+proof['right']))
studio.write(d/'CanopyMotion.json',json.dumps(proof,indent=2))
