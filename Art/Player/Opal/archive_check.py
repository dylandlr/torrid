"""Independent archive and motion audit of Opal. No changes to source materials."""
from pathlib import Path
import sys, bpy, hashlib,json
import numpy as np
D=Path(__file__).resolve().parent
R=D.parents[2]
assert D==R/'Saved/Studio/Opal'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def snap(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    ob=bpy.data.objects['SK_Rigger_Ochre']
    geo=ob.data
    keys=geo.shape_keys.key_blocks
    def attr(data,kind,n,dtype='f'):
        buf=np.empty(n*len(data),dtype)
        data.foreach_get(kind,buf)
        return hashlib.sha256(buf.tobytes()).hexdigest()
    assert len(ob.parent.data.bones)==64 and len(keys)==39
    iris=geo.materials['Iris'].node_tree.nodes['Iris stroma'].image
    assert iris.packed_file and tuple(iris.size)==(4096,4096)
    maps=[im for im in bpy.data.images if im.source=='FILE' and im.users]
    assert all(im.packed_file for im in maps)
    return dict(shape={key.name:attr(key.data,'co',3) for key in keys},
                topology=attr(geo.polygons,'vertices',3,'i'),
                uv=attr(geo.uv_layers[0].data,'uv',2),
                colors=attr(geo.color_attributes['Base'].data,'color',4),
                iris=hashlib.sha256(iris.packed_file.data).hexdigest(),packed=len(maps))

audit={}
for ed in ['Brine','Marl']:
    d=D/'Seal'/ed
    old=R/'Art/Player/Studio'/ed
    a=snap(old/'Sculpt.blend');b=snap(d/'Sculpt.blend')
    assert set(a['shape'])==set(b['shape'])
    change=[k for k,v in b['shape'].items() if v!=a['shape'][k]]
    assert set(change)=={'LidL','LidR'}
    assert all(a[k]==b[k] for k in ('topology','colors','uv'))
    assert b['iris']==digest(R/'Art/Player/Sienna/StromaBase.png')
    build=json.loads((d/'Sculpt.json').read_text())
    assert build['study']['weights']==json.loads((old/'Sculpt.json').read_text())['study']['weights']
    assert build['sha256']==digest(d/'SK_Rigger_Ochre.fbx')==json.loads((d/'PreviewImport.json').read_text())['sha256']
    audit[ed]=dict(changed=change,geometry=b,blend=digest(d/'Sculpt.blend'),fbx=build['sha256'])
    print('OPAL CHECK',ed,change,b['packed'],b['iris'])
(D/'Seal/Archive.json').write_text(json.dumps(audit,indent=2))

