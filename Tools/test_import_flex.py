"""Run import_flex.py outside Unreal against small stand-ins and check what it builds, reuses and refuses."""
from pathlib import Path
import hashlib,json,shutil,tempfile
from test_import_tessera import R,Thing,SkeletalMesh,Material,stand_in
OUT='/ThenarHands/Flex/SK_ThenarFlex';BONE=OUT+'_Skeleton';HAND='/ThenarHands/Hand/SK_Thenar'
def wear(path,skeleton,surface):return SkeletalMesh(path,skeleton=skeleton,materials=[Thing(material_slot_name='M_Thenar',material_interface=surface)])
def project():return {HAND:wear(HAND,'bones',Material('/M/Skin'))}
def run(assets,command='',bones=79,skeleton=None):
    def more(ue,materials,did):ue.SkeletalMeshComponent.return_value.get_num_bones.return_value=bones
    return stand_in(SCRIPT,assets,'Thenar',command,made=lambda p:wear(p,skeleton or Thing(BONE),None),extend=more)
if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);SCRIPT=temp/'Tools/import_flex.py';art=temp/'Art/Rill/ThenarFlex'
        SCRIPT.parent.mkdir();art.mkdir(parents=True);shutil.copy(R/'Tools/import_flex.py',SCRIPT)
        def source(data):
            (art/'SK_ThenarFlex.fbx').write_bytes(data);(art/'Fit.json').write_text(json.dumps(dict(fbx=hashlib.sha256(data).hexdigest())))
        source(b'hand');assets=project();did,error=run(assets);assert not error,error
        assert did['imported']==[(OUT,'ThenarFlex/SK_ThenarFlex.fbx')] and did['saved']==[BONE,OUT] and not did['autosaved'] and not did['built'],did
        assert assets[OUT].props['materials'][0].props['material_interface'].path=='/M/Skin'
        for flag in('-Again','-CheckFlex'):
            did,error=run(assets,flag);assert not error and not did['imported'] and not did['saved'],error
        source(b'other');did,error=run(assets,'-CheckFlex');assert 'different FBX' in str(error)
        did,error=run(assets);assert 'different FBX' in str(error) and not did['saved']
        (art/'SK_ThenarFlex.fbx').write_bytes(b'damaged');did,error=run(project());assert isinstance(error,AssertionError) and not did['imported']
        source(b'hand');did,error=run({});assert HAND in str(error) and not did['imported']
        # Never merged into the hands' skeleton, never saved outside the plugin, never short of bones.
        did,error=run(project(),skeleton=Thing('/Game/Workshop/FirstPerson/Bones'));assert 'Refused' in str(error) and not did['saved']
        a=project();shared=Thing('/ThenarHands/Hand/Bones');a[HAND].props['skeleton']=shared;did,error=run(a,skeleton=shared);assert 'shared skeleton' in str(error)
        did,error=run(project(),bones=51);assert isinstance(error,AssertionError)
        did,error=run(project(),'-CheckFlex');assert error and not did['saved']
    print('PASS import_flex.py')
