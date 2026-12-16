"""Read actual GLB accessors, weights, clocks and dependencies, without launching a renderer."""
import hashlib, json, sys, struct, io
from pathlib import Path
import numpy as np
from PIL import Image
from cast_measure import D
def check(n,verified=False):
    p=D/n
    meta=json.loads((p/'Bind.json').read_text())
    hashes={**meta['maps'],**meta['fbx']}
    assert len(hashes)==12
    for k,h in hashes.items():assert hashlib.sha256((p/k).read_bytes()).hexdigest()==h,k
    if verified:
        receipt=json.loads((p/'Verified.json').read_text())
        assert receipt['hashes']==hashes and set(receipt['bones'])==set(meta['bones'])
    assert (p/(n+'.blend')).stat().st_size>1_000_000
    data=(p/(n+'.glb')).read_bytes()
    tag,ver,size,m,kind=struct.unpack_from('<4sIII4s',data)
    assert tag==b'glTF' and ver==2 and size==len(data) and kind==b'JSON'
    doc=json.loads(data[20:20+m])
    buf=memoryview(data)[28+m:]
    def view(i):
        v=doc['bufferViews'][i]
        assert v['buffer']==0 and 'byteStride' not in v
        a=v.get('byteOffset',0)
        return buf[a:a+v['byteLength']]
    def get(i):
        a=doc['accessors'][i]
        dt={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        x=np.frombuffer(view(a['bufferView']),dt,a['count']*width,a.get('byteOffset',0)).reshape(-1,width)
        assert np.isfinite(x).all()
        return x
    dims=sorted([Image.open(io.BytesIO(view(v['bufferView']))).size for v in doc['images']])
    assert dims==sorted([(k,k) for k in [1024,2048,4096]]*3),dims
    nodes=doc['nodes']
    root=nodes[doc['scenes'][0]['nodes'][0]]
    assert np.allclose(root['scale'],.01)
    skin,=doc['skins']
    joints=[nodes[i]['name'] for i in skin['joints']]
    assert len(joints)==61 and set(joints)==set(meta['bones'])
    assert len(get(skin['inverseBindMatrices']))==61
    assert len(doc['materials'])==3
    used=set(); y=[];count=0
    for part in doc['meshes'][0]['primitives']:
        mat=doc['materials'][part['material']]
        assert 'normalTexture' in mat and 'metallicRoughnessTexture' in mat['pbrMetallicRoughness']
        a={k:get(v) for k,v in part['attributes'].items()}
        pnt=a['POSITION'];y.extend([float(pnt[:,1].min()),float(pnt[:,1].max())])
        tri=get(part['indices']).reshape(-1,3);count+=len(tri)
        assert tri.max()<len(pnt) and np.all(np.diff(np.sort(tri,1),axis=1)>0)
        w=a['WEIGHTS_0'];j=a['JOINTS_0']
        assert j.max()<len(joints) and w.min()>=0 and np.allclose(w.sum(1),1.,atol=1e-4)
        used.update(joints[i] for i in np.unique(j[w>0]))
        assert 'WEIGHTS_1' not in a and 'TANGENT' in a
    assert count==meta['triangles'],count
    assert abs(max(y)-min(y)-meta['height_cm'])<3
    assert set(meta['drivers'])<=used
    assert sum(k.startswith('digit') for k in used)==30
    takes={a['name']:a for a in doc['animations']}
    for k,seconds in [('AtWork_',8.),('Reply_',(meta['voice_frames']-1)/60.)]:
        action=takes[k+n]
        delta={}
        for ch in action['channels']:
            samp=action['samplers'][ch['sampler']]
            key=nodes[ch['target']['node']]['name']
            t=get(samp['input']).flatten();v=get(samp['output'])
            assert len(v)==len(t) and np.all(np.diff(t)>0)
            assert abs(t[-1]-t[0]-seconds)<.035,(k,t[-1],t[0])
            if ch['target']['path']=='translation':delta[key]=float(np.ptp(v,axis=0).max())
        assert min(delta['lidHigh_L'],delta['lidHigh_R'])>.35,delta
        if k=='Reply_':assert delta['jaw']>.2 and delta['lip']>.04,delta
    print(n,count,'triangles,',round((max(y)-min(y))/100,3),'m, 30 finger segments, 11 facial controls, 2 animated takes, 9 embedded maps',flush=True)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Validation requires assertions')
    roles=json.loads((D/'Roles.json').read_text(encoding='utf-8-sig'))
    for n in [v for v in sys.argv[1:] if not v.startswith('-')] or roles:check(n,'--verified' in sys.argv)
