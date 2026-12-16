"""Onboard a new, upright, neutral single-atlas resident without modifying Content/Models."""
from pathlib import Path
import json,struct,io,sys,re
import numpy as np
from PIL import Image
import principal_rig as hands
from cast_measure import D

def prepare(n,p,c):
    assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,39}',n)
    data=(p/'Body.glb').read_bytes()
    tag,ver,size,m,kind=struct.unpack_from('<4sIII4s',data)
    assert tag==b'glTF' and ver==2 and size==len(data) and kind==b'JSON'
    doc=json.loads(data[20:20+m]);buf=memoryview(data)[28+m:]
    assert not doc.get('skins') and not doc.get('animations'),'Provide the unrigged rest mesh'
    for node in doc['nodes']:
        assert np.allclose(node.get('scale',[1]*3),1.) and np.allclose(node.get('rotation',[0,0,0,1]),[0,0,0,1])
        assert np.allclose(np.array(node.get('matrix',np.eye(4))).reshape(4,4),np.eye(4)),'Apply transforms'
    mesh,=doc['meshes'];part,=mesh['primitives']
    assert part.get('mode',4)==4 and 'indices' in part
    def view(i):
        v=doc['bufferViews'][i]
        assert v['buffer']==0
        a=v.get('byteOffset',0)
        return buf[a:a+v['byteLength']]
    def get(i,k):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
        dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
        x=np.ndarray((a['count'],k),dtype=dt,buffer=view(a['bufferView']),offset=a.get('byteOffset',0),strides=(v.get('byteStride',k*dt.itemsize),dt.itemsize))
        assert np.isfinite(x).all()
        return x
    mat=doc['materials'][part['material']]['pbrMetallicRoughness']
    for chan,suffix in [('baseColorTexture','Color'),('metallicRoughnessTexture','ORM')]:
        t=mat[chan]
        assert t.get('texCoord',0)==0 and 'extensions' not in t
        tex=doc['textures'][t['index']]
        src=tex.get('extensions',{}).get('EXT_texture_webp',tex)['source']
        im=doc['images'][src]
        with Image.open(io.BytesIO(view(im['bufferView']))) as pic:
            assert min(pic.size)>=1024,('Low-resolution source',pic.size)
            pic.convert('RGB').save(p/(n+suffix+'.png'))
    attr=part['attributes']
    v=get(attr['POSITION'],3);normal=get(attr['NORMAL'],3);uv=get(attr['TEXCOORD_0'],2)
    tri=get(part['indices'],1).reshape(-1,3).astype('<i4')
    height=float(c['heightCm'])
    assert 145<=height<=202 and len(v)==len(normal)==len(uv) and 0<=tri.min()<=tri.max()<len(v)
    assert np.ptp(v[:,1])>0 and uv.min()>=-.001 and uv.max()<=1.001
    origin=(v.max(axis=0)+v.min(axis=0))*.5;origin[1]=v[:,1].min()
    xyz=((v-origin)*((height/100.)/np.ptp(v[:,1])))[:,[0,2,1]]*[1,-1,1]
    nz=normal[:,[0,2,1]]*[1,-1,1]
    profile=c['hands']
    assert profile in ('Iona','Mara','Sef')
    wrists=np.array(c['wrists'])
    assert wrists.shape==(2,3) and wrists[0,1]<0<wrists[1,1]
    for wrist in wrists:
        gap=np.linalg.norm(xyz[:,[1,0,2]]*100-wrist,axis=1).min()
        assert gap<5,('Recheck wrist in centimetres',wrist,gap)
    xyz,nz,uv,tri,_=hands.tailor(profile,xyz,nz,uv,tri,custom=(n,p,wrists))
    out=np.column_stack([xyz[:,[1,0,2]]*100,nz[:,[1,0,2]],uv]).astype('<f4')
    # Use atlas colours unmodified unless the artist provides a paired garment registration.
    if (p/'Garment.face').exists():
        field=np.fromfile(p/'Garment.face','<f4').reshape(len(out),3)
        assert (p/(n+'.png')).exists()
    else:field=np.zeros((len(out),3),dtype='<f4')
    field.tofile(p/(n+'.face'))
    with (p/(n+'.tide')).open('wb') as f:
        f.write(struct.pack('<4siif',b'FIG1',len(out),tri.size,height));f.write(out.tobytes());f.write(tri.astype('<i4').tobytes())
    print(n,'raw body prepared',len(tri),'triangles')
if __name__=='__main__':
    for n in sys.argv[1:]:
        p=D/'Inputs'/n
        if (p/'Body.glb').exists():prepare(n,p,json.loads((p/'Body.json').read_text(encoding='utf-8-sig')))
