"""Read the shipped GLB streams independently of Blender's scene and evaluated rig."""
import os,re,struct,json
from pathlib import Path
import numpy as np
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
root=Path(__file__).resolve().parents[1]
out=root/'Previews'/edition
art=root/'Art/Player'/edition
layered='SK_Rigger_Base' in json.loads((art/'Body.json').read_text())['assets']
def audit(hands,variant=None):
    name='RiggerHands' if hands else 'Rigger'
    meta=json.loads((art/('Hands.json' if hands else 'Body.json')).read_text())
    if not hands:meta=meta['assets']
    if layered and not hands:
        if variant=='Foundation':meta={k:v for k,v in meta.items() if not k.startswith('SK_') or k in ('SK_Rigger_Base','SK_Rigger_Gloves')}
        else:
            meta.pop('SK_Rigger_Base')
            meta.pop('SK_Rigger_Hood' if variant=='Unhood' else 'SK_Rigger_Face')
        name=variant or name
    source=(out/(name+'.glb')).read_bytes()
    magic,version,total,n,tag=struct.unpack_from('<4sIII4s',source)
    assert (magic,version,total,tag)==(b'glTF',2,len(source),b'JSON')
    doc=json.loads(source[20:20+n])
    binary=memoryview(source)[28+n:]
    assert not any('uri' in obj for obj in doc.get('images',[])+doc['buffers'])
    def read(i):
        item=doc['accessors'][i]
        view=doc['bufferViews'][item['bufferView']]
        assert 'byteStride' not in view and not item.get('normalized')
        dtype={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[item['componentType']]
        width=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)[item['type']]
        offset=item.get('byteOffset',0)+view.get('byteOffset',0)
        a=np.frombuffer(binary,dtype,count=item['count']*width,offset=offset).reshape((-1,width))
        assert np.isfinite(a).all(),(name,i)
        return a
    meshes={}
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        k=node['name']
        skin=doc['skins'][node['skin']]
        joints=skin['joints']
        assert len(joints)==len(set(joints))==(51 if hands else 64)
        assert len(read(skin['inverseBindMatrices']))==len(joints)
        used=set()
        count=0
        for part in doc['meshes'][node['mesh']]['primitives']:
            a=part['attributes']
            assert 'JOINTS_1' not in a and part.get('mode',4)==4
            xyz=read(a['POSITION'])
            uv=read(a['TEXCOORD_0'])
            normals=read(a['NORMAL'])
            weights=read(a['WEIGHTS_0'])
            ids=read(a['JOINTS_0'])
            assert len(normals)==len(ids)==len(weights)==len(uv)==len(xyz)
            assert (weights>=0).all() and np.max(abs(weights.sum(axis=1)-1))<1e-4,k
            assert ids.max()<len(joints)
            used.update(np.unique(ids[weights>.0001]).tolist())
            tri=read(part['indices'])
            assert len(tri)%3==0 and tri.max()<len(xyz)
            count+=len(tri)//3
        meshes[k]=dict(triangles=count,influencing_bones=len(used))
    assert set(meshes)=={k for k in meta if k.startswith('SK_')}
    clips={}
    for clip in doc['animations']:
        k=clip['name']
        end=0.
        for part in clip['samplers']:
            ts=read(part['input'])[:,0]
            assert np.all(np.diff(ts)>0)
            assert len(read(part['output']))==len(ts)
            end=max(end,float(ts[-1]-ts[0]))
        clips[k]=round(end*60)
        assert clips[k]==meta[k]['frames'],(k,clips[k],meta[k]['frames'])
    assert set(clips)=={k for k in meta if k.startswith('A_')}
    print('PASS',name,len(meshes),'mesh parts',sum(m['triangles'] for m in meshes.values()),'triangles',len(clips),'clips')
    return dict(meshes=meshes,frames=clips)
result=dict(body=audit(False),camera=audit(True))
if layered:
    for variant in ('Foundation','Unhood'):result[variant]=audit(False,variant)
(out/'Geometry.json').write_text(json.dumps(result,indent=2))
