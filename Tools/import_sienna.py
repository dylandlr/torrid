"""Import the two Sienna heads on the original body skeleton."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import patina_ue as kit
from patina_ue import mat,ue,ROOT,D,ED,read,fbx,hashfile,props,save,material,records
import umber_eyes
kit.D=D=mat.ART/'Player/Sienna'

for ed in ['Brine','Marl']:
    mat.DEST=kit.dest=dest=ROOT+ed
    owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
    base=read(dest+'/SK_Rigger_Patina',ue.SkeletalMesh)
    palette={str(s.get_editor_property('material_slot_name')).split('.')[0]:s.get_editor_property('material_interface') for s in base.get_editor_property('materials')}
    assert all(palette.values())
    palette['Head']=material('Head',ed)
    stroma=kit.tile('StromaBase',mat.TC.TC_BC7,ed)
    gain=(1.10,1.02,.95) if ed=='Brine' else (.86,.5,.69)
    palette['Iris']=umber_eyes._iris(stroma,gain,'M_Sienna_Iris')
    coat=read(dest+'/SK_Rigger_PatinaCoat',ue.SkeletalMesh)
    for s in coat.get_editor_property('materials'):
        k=str(s.get_editor_property('material_slot_name')).split('.')[0]
        palette[k]=s.get_editor_property('material_interface')
    folder=D/ed
    saved={}
    for key,fb,src in [('Sienna','SK_Rigger_Sienna','Sculpt'),('SiennaCoat','SK_Rigger_SiennaCoat','Coat')]:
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
        if key=='Sienna' and ed=='Brine':
            assert obj.get_editor_property('materials')[names.index('Whisker')].get_editor_property('material_interface').get_name()=='M_Flax_Whisker'
        shapes=sorted(i.get_name() for i in obj.get_editor_property('morph_targets'))
        if key=='Sienna':assert len(shapes)==38 and shapes==sorted(meta['shapes'])
        else:assert not shapes
        saved[key]=dict(sha256=meta['sha256'],shapes=shapes,slots=names,materials={k:palette[k].get_name() for k in names})
        ue.log('SIENNA_READY '+ed+' '+key+' '+str(names)+' '+str(len(shapes)))
    receipt.write_text(json.dumps(saved,indent=2))
assert len(records)==7
(D/'Textures.json').write_text(json.dumps(records,indent=2))
ue.log('SIENNA_OK')
