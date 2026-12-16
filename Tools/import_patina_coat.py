"""Cook the Patina collar and additive thread geometry on the original body skeleton."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import patina_ue as kit
from patina_ue import mat,ue,ROOT,D,ED,read,fbx,hashfile,props,save,material,records

for ed in ['Brine','Marl']:
    mat.DEST=kit.dest=dest=ROOT+ed
    owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
    palette={'Thread':read(dest+'/M_Livery_Thread',ue.Material)}
    for slot in ('Twill','Leather','Brass'):palette[slot]=material(slot,ed)
    folder=D/ed
    saved={}
    for src in ('Coat','Thread'):
        key='Patina'+src
        stem='SK_Rigger_'+key
        file=folder/(stem+'.fbx')
        meta=json.loads((folder/(src+'.json')).read_text())
        assert hashfile(file)==meta['sha256']
        receipt=folder/'Tailoring.json'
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

        assert not obj.get_editor_property('morph_targets')
        assert all(s.get_editor_property('material_interface') for s in obj.get_editor_property('materials'))
        saved[key]=dict(sha256=meta['sha256'],slots=names,materials={k:palette[k].get_name() for k in names})
        ue.log('PATINACOAT_READY '+ed+' '+key+' '+str(names))
    receipt.write_text(json.dumps(saved,indent=2))
assert len(records)==9
(D/'Tailoring.json').write_text(json.dumps(records,indent=2))
ue.log('PATINACOAT_OK')
