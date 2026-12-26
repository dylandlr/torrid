"""Run import_arm.py outside Unreal against small stand-ins and check what it builds, reuses and refuses."""
from pathlib import Path
import hashlib,json,shutil,tempfile
from test_import_tessera import R,Thing,SkeletalMesh,Material,stand_in
OUT='/ThenarHands/Arm/SK_CuffsArm';BONE=OUT+'_Skeleton';BRACER='/ThenarHands/Bracer/SK_CuffsBracer';HAND='/ThenarHands/Hand/SK_Thenar'
LEATHER=['OC_Citizen','OC_Edge','OC_Soot','OL_Buff','OL_Espresso','OL_Ecru','OL_Brightbrass']

WORN=[s for s in LEATHER if s not in('OC_Edge','OC_Soot')]   # the slots that have faces

def wear(path,slots,skeleton,dressed):
    return SkeletalMesh(path,skeleton=skeleton,materials=[Thing(material_slot_name=s,material_interface=Material('/M/'+s) if dressed else None) for s in slots])
def project():return {BRACER:wear(BRACER,LEATHER,'bones',True),HAND:wear(HAND,['M_Thenar'],'bones',True)}
def run(assets,command='',bones=603,skeleton=None):
    def more(ue,materials,did):ue.SkeletalMeshComponent.return_value.get_num_bones.return_value=bones
    return stand_in(SCRIPT,assets,'Thenar',command,made=lambda p:wear(p,WORN+['M_Palm'],skeleton or Thing(BONE),False),extend=more)

if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);SCRIPT=temp/'Tools/import_arm.py';art=temp/'Art/Cuffs/Arm'
        SCRIPT.parent.mkdir();art.mkdir(parents=True);shutil.copy(R/'Tools/import_arm.py',SCRIPT)
        def source(data):
            (art/'SK_CuffsArm.fbx').write_bytes(data);(art/'Arm.json').write_text(json.dumps(dict(fbx=hashlib.sha256(data).hexdigest())))
        source(b'arm');assets=project();did,error=run(assets);assert not error,error
        assert did['imported']==[(OUT,'Arm/SK_CuffsArm.fbx')] and did['saved']==[BONE,OUT] and not did['autosaved'] and not did['built']
        got={s.props['material_slot_name']:s.props['material_interface'].path for s in assets[OUT].props['materials']}
        assert got=={**{s:'/M/'+s for s in WORN},'M_Palm':'/M/M_Thenar'},got
        for flag in('-Again','-CheckArm'):
            did,error=run(assets,flag);assert not error and not did['imported'] and not did['saved'],error
        source(b'other');did,error=run(assets,'-CheckArm');assert 'different FBX' in str(error)
        did,error=run(assets);assert 'different FBX' in str(error) and not did['saved']
        (art/'SK_CuffsArm.fbx').write_bytes(b'damaged');did,error=run(project());assert isinstance(error,AssertionError) and not did['imported']
        source(b'arm')
        for gone in(BRACER,HAND):
            a=project();del a[gone];did,error=run(a);assert gone in str(error) and not did['imported']
        a=project();a[BRACER].props['materials'].pop();did,error=run(a);assert 'does not wear' in str(error) and not did['imported']
        # Never merged into the hands' skeleton, never saved outside the plugin, never short of bones.
        did,error=run(project(),skeleton=Thing('/Game/Workshop/FirstPerson/Bones'));assert 'Refused' in str(error) and not did['saved']
        a=project();shared=Thing('/ThenarHands/Hand/Bones');a[HAND].props['skeleton']=shared;did,error=run(a,skeleton=shared);assert 'shared skeleton' in str(error)
        did,error=run(project(),bones=51);assert isinstance(error,AssertionError)
        did,error=run(project(),'-CheckArm');assert error and not did['saved']
    print('PASS import_arm.py')
