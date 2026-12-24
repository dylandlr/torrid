"""Run import_flex.py outside Unreal against small stand-ins and check what it builds, reuses and refuses."""
from pathlib import Path
import hashlib,json,shutil,tempfile
from test_import_tessera import R,Thing,SkeletalMesh,Material,stand_in
OUT='/ThenarHands/Flex/SK_ThenarFlex';BONE=OUT+'_Skeleton';HAND='/ThenarHands/Hand/SK_Thenar'
SHAPES=[f'{n}_{s}' for s in 'RL' for n in ['fist']+[f'roll_{d}_0{j}' for d in('thumb','index','middle','ring','pinky') for j in(2,3)]]
class Shaped(SkeletalMesh):
    names=SHAPES
    def get_all_morph_target_names(self):return ['SK_ThenarFlex_'+n for n in self.names]
def wear(path,skeleton,surface):return Shaped(path,skeleton=skeleton,materials=[Thing(material_slot_name='M_Thenar',material_interface=surface)])
SKIN='/ThenarHands/Hand/M_Thenar'
def project(morphs=True,skin=SKIN):return {HAND:wear(HAND,'bones',Material(skin,morphs=morphs))}
def run(assets,command='',bones=79,skeleton=None):
    def more(ue,materials,did):
        materials.GRAPH.has_material_usage.side_effect=lambda m,u:m.props['morphs']
        materials.GRAPH.set_base_material_usage.side_effect=lambda m,u,on:m.props.update(morphs=on)
        ue.SkeletalMeshComponent.return_value.get_num_bones.return_value=bones
    return stand_in(SCRIPT,assets,'Thenar',command,made=lambda p:wear(p,skeleton or Thing(BONE),None),extend=more)
if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);SCRIPT=temp/'Tools/import_flex.py';art=temp/'Art/Rill/ThenarFlex'
        SCRIPT.parent.mkdir();art.mkdir(parents=True);shutil.copy(R/'Tools/import_flex.py',SCRIPT)
        def source(data,bones=79,**more):
            (art/'SK_ThenarFlex.fbx').write_bytes(data);(art/'Fit.json').write_text(json.dumps(dict(fbx=hashlib.sha256(data).hexdigest(),bones=bones,**more)))
        source(b'hand');assets=project();did,error=run(assets);assert not error,error
        assert did['imported']==[(OUT,'ThenarFlex/SK_ThenarFlex.fbx')] and did['saved']==[BONE,OUT] and not did['autosaved'] and not did['built'],did
        assert assets[OUT].props['materials'][0].props['material_interface'].path==SKIN
        for flag in('-Again','-CheckFlex'):
            did,error=run(assets,flag);assert not error and not did['imported'] and not did['saved'],error
        source(b'other');did,error=run(assets,'-CheckFlex');assert 'different FBX' in str(error)
        did,error=run(assets);assert 'different FBX' in str(error) and not did['saved']
        (art/'SK_ThenarFlex.fbx').write_bytes(b'damaged');did,error=run(project());assert isinstance(error,AssertionError) and not did['imported']
        source(b'hand');did,error=run({});assert HAND in str(error) and not did['imported']
        # The skin gets leave for morph targets once. A skin outside the plugin is not touched on disk, and the check changes nothing.
        a=project(False);did,error=run(a);assert not error and did['saved']==[SKIN,BONE,OUT] and a[HAND].props['materials'][0].props['material_interface'].props['morphs'],error
        a[HAND].props['materials'][0].props['material_interface'].props['morphs']=False;did,error=run(a,'-CheckFlex');assert 'morph targets' in str(error) and not did['saved']
        did,error=run(project(False,'/Game/Skin'));assert 'Refused' in str(error) and not did['saved'] and not did['imported']
        # Never merged into the hands' skeleton, never saved outside the plugin, never short of bones.
        did,error=run(project(),skeleton=Thing('/Game/Workshop/FirstPerson/Bones'));assert 'Refused' in str(error) and not did['saved']
        a=project();shared=Thing('/ThenarHands/Hand/Bones');a[HAND].props['skeleton']=shared;did,error=run(a,skeleton=shared);assert 'shared skeleton' in str(error)
        did,error=run(project(),bones=51);assert isinstance(error,AssertionError)
        # The hand without helpers has 51, and then 79 is wrong.
        source(b'hand',51);did,error=run(project(),bones=51);assert not error and did['saved']==[BONE,OUT],error
        did,error=run(project());assert isinstance(error,AssertionError)
        # Without helpers the four thumb shapes move nothing and Unreal drops them. Any other shape has to arrive, and with helpers all do.
        still=[n for n in SHAPES if 'thumb' not in n];Shaped.names=still;did,error=run(project(),bones=51);assert not error and did['saved']==[BONE,OUT],error
        Shaped.names=[n for n in still if n!='fist_L'];did,error=run(project(),bones=51);assert isinstance(error,AssertionError) and 'fist_L' in str(error)
        Shaped.names=still;source(b'hand',51,empty=[]);did,error=run(project(),bones=51);assert 'roll_thumb_02_L' in str(error)
        source(b'hand',51,empty=['fist_L']);did,error=run(project(),bones=51);assert 'Only the thumb' in str(error)
        source(b'hand');did,error=run(project());assert 'roll_thumb_02_L' in str(error);Shaped.names=SHAPES
        source(b'hand',60);did,error=run(project(),bones=60);assert isinstance(error,AssertionError);source(b'hand')
        Shaped.names=SHAPES[:-1];did,error=run(project());assert isinstance(error,AssertionError) and SHAPES[-1] in str(error);Shaped.names=SHAPES
        did,error=run(project(),'-CheckFlex');assert error and not did['saved']
    print('PASS import_flex.py')
