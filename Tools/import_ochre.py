"""Import the two Ochre heads on the original body skeleton."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import patina_ue as kit
from patina_ue import mat,ue,ROOT,D,ED,read,fbx,hashfile,props,save,material,records
kit.D=D=mat.ART/'Player/Ochre'

for ed in ['Brine','Marl']:
    mat.DEST=kit.dest=dest=ROOT+ed
    owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
    base=read(dest+'/SK_Rigger_Sienna',ue.SkeletalMesh)
    palette={str(s.get_editor_property('material_slot_name')).split('.')[0]:s.get_editor_property('material_interface') for s in base.get_editor_property('materials')}
    assert all(palette.values())
    palette['Head']=material('Head',ed)
    palette['Fold']=material('Fold',ed)
    folder=D/ed
    saved={}
    for key,fb,src in [('Ochre','SK_Rigger_Ochre','Sculpt')]:
        stem='SK_Rigger_'+key
        file=folder/(fb+'.fbx')
        meta=json.loads((folder/(src+'.json')).read_text())
        assert hashfile(file)==meta['sha256']
        receipt=folder/'Import.json'
        if ED.does_asset_exist(dest+'/'+stem) and receipt.exists():
            history=json.loads(receipt.read_text())
            if key in history:assert history[key]['sha256']==meta['sha256']
        obj=fbx(stem,file,owner)
        assert obj.get_editor_property('skeleton')==owner
        slots=obj.get_editor_property('materials')
        names=[]
        for j,slot in enumerate(slots):
            tag=str(slot.get_editor_property('material_slot_name')).split('.')[0]
            val=slot.copy()
            props(val,material_interface=palette[tag]);slots[j]=val;names.append(tag)
        assert set(names)==set(meta['slots']),names
        props(obj,materials=slots)
        save(obj)
        if ed=='Brine':
            assert obj.get_editor_property('materials')[names.index('Whisker')].get_editor_property('material_interface').get_name()=='M_Flax_Whisker'
        shapes=sorted(i.get_name() for i in obj.get_editor_property('morph_targets'))
        assert len(shapes)==38 and shapes==sorted(meta['shapes'])
        saved[key]=dict(sha256=meta['sha256'],shapes=shapes,slots=names,materials={k:palette[k].get_name() for k in names})
        ue.log('OCHRE_READY '+ed+' '+key+' '+str(names)+' '+str(len(shapes)))
    receipt.write_text(json.dumps(saved,indent=2))
assert len(records)==9
(D/'Textures.json').write_text(json.dumps(records,indent=2))
ue.log('OCHRE_OK')
