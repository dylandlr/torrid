"""Read fal mesh data and preserve the original UV chart and metal/roughness channels."""
from pathlib import Path
import json,struct,io
import numpy as np
from PIL import Image
import os,re
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
root=Path(__file__).resolve().parents[1]/'Art/Player'/edition
assert not any((root/name).exists() for name in ('Pending.json','Verified.json'))
def unpack(name):
    b=(root/(name+'.glb')).read_bytes()
    size=struct.unpack_from("<I",b,12)[0]
    d=json.loads(b[20:20+size]);raw=b[28+size:]
    assert len(d['meshes'])==1 and len(d['meshes'][0]['primitives'])==1
    def view(i):
        v=d["bufferViews"][i];a=v.get("byteOffset",0);return raw[a:a+v["byteLength"]]
    p=d["meshes"][0]["primitives"][0]
    def read(i):
        v=d["accessors"][i]
        return np.frombuffer(view(v['bufferView']),{5126:'<f4',5125:'<u4',5123:'<u2'}[v['componentType']]).reshape(v['count'],-1)
    x,up,fwd=read(p["attributes"]["POSITION"]).T
    faces=read(p['indices']).reshape(-1,3).astype('i4')
    uv=read(p["attributes"]["TEXCOORD_0"]).copy();uv[:,1]=1-uv[:,1]
    vertices=np.stack([x,-fwd,up],axis=1)
    np.savez_compressed(root/(name+'.npz'),v=vertices,f=faces,uv=uv)
    pbr=d['materials'][p['material']]['pbrMetallicRoughness']
    for key,tag in [('baseColorTexture','Base'),('metallicRoughnessTexture','MR')]:
        image=d['textures'][pbr[key]['index']]
        source=image['source'] if 'source' in image else image['extensions']['EXT_texture_webp']['source']
        im=Image.open(io.BytesIO(view(d['images'][source]['bufferView']))).convert('RGB')
        assert im.size==(2048,2048)
        im.save(root/('T_Rigger_'+name+'_'+tag+'.png'))
    print(name,len(vertices),len(faces),vertices.min(0),vertices.max(0))
for n in ['Boot','Hood']:unpack(n)
hide=np.asarray(Image.open(root/'T_Rigger_Hide_Base.png').convert('L'),dtype='f')
rough=np.uint8(np.clip(155-.40*hide,70,185))
Image.fromarray(np.stack([np.full_like(rough,255),rough,np.zeros_like(rough)],axis=2)).save(root/'T_Rigger_Hide_MR.png')
cfg=json.loads((root/'Cut.json').read_text(encoding='utf-8-sig'))
if cfg.get('anatomy'):
    import shutil
    cloth=root/'T_Rigger_Ochre_Base.png'
    shutil.copyfile(root.parent/'Weave/T_Loom_Ochre.png',cloth)
    yarn=np.asarray(Image.open(cloth).convert('L'),dtype='f')
    assert yarn.shape==(2048,2048)
    rough=np.uint8(np.clip(205.-.23*yarn,146,209))
    Image.fromarray(np.stack([np.full_like(rough,255),rough,np.zeros_like(rough)],axis=2)).save(root/'T_Rigger_Ochre_MR.png')
if (root/'Head.glb').exists():unpack('Head')
