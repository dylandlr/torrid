"""Run import_bracer.py outside Unreal against small stand-ins and check what it builds, reuses and refuses."""
from pathlib import Path
import hashlib,json,shutil,tempfile
from test_import_tessera import R,Thing,SkeletalMesh,Material,Texture2D,stand_in
OUT='/ThenarHands/Bracer';MESH=OUT+'/SK_CuffsBracer';CLOTH=OUT+'/M_Bracer_Cloth'
MAPS=[OUT+'/T_Bracer_'+k for k in ('Pigment','Grain','ORM')]
OWN=['/Game/Workshop/Player/OakumClock/M_OC_Edge','/Game/Workshop/Player/OakumClock/M_OC_Soot',
    *('/Game/Workshop/Player/OakumLeather/M_OL_'+k for k in ('Buff','Espresso','Ecru','Brightbrass'))]
SLOTS=['OC_Citizen','OC_Edge','OC_Soot','OL_Buff','OL_Espresso','OL_Ecru','OL_Brightbrass']

def made(path):
    if '/T_' in path:return Texture2D(path)
    return SkeletalMesh(path,skeleton='bones',materials=[Thing(material_slot_name=s+'_001'*(s[:2]=='OC')) for s in SLOTS])
def project():return {'/Game/Workshop/FirstPerson/SK_Hands':SkeletalMesh(skeleton='bones'),**{p:Material(p) for p in OWN}}
def run(assets,command=''):
    def extend(ue,materials,did):
        def build(label):
            did['built'].append(label);m=materials.MagicMaterial();m.asset=assets[materials.DEST+'/'+label]=Material(materials.DEST+'/'+label);return m
        from unittest.mock import MagicMock
        materials.MagicMaterial=MagicMock;materials.Material=build
        materials.GRAPH.get_material_used_textures.side_effect=lambda s:[assets[p] for p in MAPS]
    return stand_in(SCRIPT,assets,'Thenar',command,made=made,extend=extend)

if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);SCRIPT=temp/'Tools/import_bracer.py';art=temp/'Art/Cuffs/Bracer'
        SCRIPT.parent.mkdir();art.mkdir(parents=True);shutil.copy(R/'Tools/import_bracer.py',SCRIPT)
        def source(data):
            names=['SK_CuffsBracer.fbx',*(p.split('/')[-1]+'.png' for p in MAPS)]
            for n in names:(art/n).write_bytes(data+n.encode())
            (art/'Bracer.json').write_text(json.dumps(dict(files={n:hashlib.sha256((art/n).read_bytes()).hexdigest() for n in names})))
        source(b'one')
        assets=project();did,error=run(assets);assert not error,error
        assert [p for p,_ in did['imported']]==[*MAPS,MESH] and did['saved']==[*MAPS,CLOTH,MESH] and not did['autosaved'],did
        assert all(p.startswith('/ThenarHands/') for p in did['saved'])
        assert [s.props['material_interface'].path for s in assets[MESH].props['materials']]==[CLOTH,*OWN]
        assert [str(s.props['material_slot_name']) for s in assets[MESH].props['materials']]==SLOTS
        # Again, and the check: nothing imported or saved.
        for command in ('-Again','-CheckBracer'):
            did,error=run(assets,command);assert not error and not did['imported'] and not did['saved'] and not did['built'],error
        # Without the files the finished assets can still be checked.
        shutil.rmtree(art);did,error=run(assets,'-CheckBracer');assert not error,error
        art.mkdir()
        # New files under the same names stop the run instead of keeping the old ones.
        source(b'two')
        for command in ('','-CheckBracer'):
            did,error=run(assets,command);assert 'different file' in str(error) and not did['saved'],error
        # A damaged file, a missing material and an empty project.
        (art/'T_Bracer_ORM.png').write_bytes(b'damaged');did,error=run(project());assert isinstance(error,AssertionError) and not did['imported']
        source(b'one');bare=project();del bare[OWN[2]];did,error=run(bare);assert 'Missing' in str(error) and not did['imported']
        did,error=run(project(),'-CheckBracer');assert error and not did['saved']
    print('PASS import_bracer.py')
