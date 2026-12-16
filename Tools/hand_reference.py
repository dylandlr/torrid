"""Read only the selected hand artwork from the user archive. Never load embedded code."""
from pathlib import Path
import io,hashlib,json,struct,zipfile,sys
from PIL import Image
import studio
from png_public import portable_png
def load(path):
    dest=studio.R/'Art/References/HandR'
    sha=lambda b:hashlib.sha256(b).hexdigest()
    allowed=['Hand-R.blend','Hand-R.glb','Studio.png','Palm.png','Detail.png','Open.png','Maps/Albedo.png','Maps/Roughness.png','Maps/Normal.png']
    with zipfile.ZipFile(path) as z:
        expected=json.loads(z.read('Hand-R/arena/Export.json'))
        data={}
        for n in allowed:
            name='Hand-R/'+n
            assert z.namelist().count(name)==1 and z.getinfo(name).file_size<64*1024**2
            data[n]=z.read(name)
        glb=data['Hand-R.glb']
        assert sha(glb)==expected['GLB_sha256'] and sha(data['Hand-R.blend'])==expected['Blend_sha256']
        magic,version,size,n,typ=struct.unpack('<4sIII4s',glb[:20])
        assert magic==b'glTF' and version==2 and size==len(glb) and typ==b'JSON'
        g=json.loads(glb[20:20+n])
        assert not any('uri' in f for f in g['buffers']+g.get('images',[]))
        prim=[q for m in g['meshes'] for q in m['primitives']]
        assert all(q.get('mode',4)==4 and {'NORMAL','POSITION','TEXCOORD_0','WEIGHTS_0','JOINTS_0'}<=q['attributes'].keys() for q in prim)
        tris=sum(g['accessors'][q['indices']]['count'] for q in prim)//3
        assert tris==expected['triangles']
        sizes={}
        for name,b in data.items():
            if name.endswith('.png'):
                with Image.open(io.BytesIO(b)) as im:
                    sizes[name]=im.size
                    im.verify()
        report=dict(zip_sha256=sha(path.read_bytes()),files={k:sha(v) for k,v in data.items()},triangles=tris,bones=[[g['nodes'][j].get('name',str(j)) for j in s['joints']] for s in g['skins']],clips=[a.get('name','unnamed') for a in g.get('animations',[])],sizes=sizes)
        print(tris,'triangles',list(map(len,report['bones'])),'bones',report['clips'],sizes)
        for name,b in data.items():
            target=dest/name
            if target.exists():
                if name.endswith(".png") and "/" not in name and target.read_bytes()==portable_png(b):continue
                assert target.read_bytes()==b
            else:
                target.parent.mkdir(exist_ok=True,parents=True)
                with target.open('xb') as f:f.write(b)
            assert sha(target.read_bytes())==report['files'][name]
        receipt=dest/'Reference.json'
        if receipt.exists():assert json.loads(receipt.read_text())==json.loads(json.dumps(report))
        else:
            with receipt.open('x') as f:json.dump(report,f,indent=2)
        studio.event('Review','Hand R / artist reference','Verified the supplied model, rig data and texture files. Preserved the source ZIP. No gameplay replacement yet.',dest/'Studio.png','Reference',dest/'Palm.png')
if __name__=='__main__':load(Path(sys.argv[1]))
