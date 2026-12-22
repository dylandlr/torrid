"""Restore dielectric paint in the single-view fal materials, keeping raw maps intact."""
from pathlib import Path
import json

import numpy as np
from PIL import Image


def ramp(values, low, high):
    t=np.clip((values-low)/(high-low),0,1)
    return t*t*(3-2*t)


def enamel(folder):
    prefix='T_'+folder.name+'_0_'
    color=Image.open(folder/(prefix+'Color.png')).convert('RGB')
    source=Image.open(folder/(prefix+'MR.png')).convert('RGB')
    assert color.size==source.size==(4096,4096)
    result=Image.new('RGB',color.size)
    for row in range(0,4096,128):
        box=(0,row,4096,row+128)
        r,g,b=np.asarray(color.crop(box),dtype='float32').transpose(2,0,1)
        data=np.array(source.crop(box))
        # Deep blue-green paint, red unit livery and white markings scatter light.
        blue=ramp(np.maximum(g,b)-r,2,17)
        red=ramp(r-g,7,31)*(1-ramp(g-b,3,20))
        white=ramp(np.minimum(np.minimum(r,g),b),105,185)*(1-ramp(np.maximum(r,b)-np.minimum(r,b),10,37))
        paint=np.maximum(np.maximum(blue,red),white)
        # Exposed yellow-brass edges retain the authored metal and roughness.
        brass=ramp(r-b,14,50)*ramp(g-b,3,19)
        metal=data[:,:,2].astype('float32')*(1-.92*paint)*(0.70+.30*brass)
        data[:,:,2]=np.rint(metal).astype('uint8')
        result.paste(Image.fromarray(data),box)
    name=prefix+'EnamelMR.png'
    result.save(folder/name,compress_level=3)
    manifest=folder/'material.json'
    record=json.loads(manifest.read_text())
    record['materials'][0]['maps']['MR']['file']=name
    manifest.write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]/'Edition'
    for name in ('WardenHero','WatchHelm'):
        enamel(root/name)
