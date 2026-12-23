"""Run import_cuffs.py outside Unreal against small stand-ins and check what it builds, reuses and refuses."""
from pathlib import Path
import hashlib,json,shutil,tempfile
from test_import_tessera import R,Thing,SkeletalMesh,Material,stand_in
OUT='/ThenarHands/Sleeve/SK_CuffsThenar';DONOR='/Game/Workshop/Player/OakumLeather/SK_Rigger_Cuffs'
SLOTS=['OC_Citizen','OC_Edge','OC_Soot']

def sleeve(path,dressed=False):
    return SkeletalMesh(path,skeleton='bones',materials=[Thing(material_slot_name=s,material_interface=Material(DONOR+'/'+s) if dressed else None) for s in SLOTS])
def project(donor=DONOR):
    assets={'/Game/Workshop/FirstPerson/SK_Hands':SkeletalMesh(skeleton='bones')}
    if donor:assets[donor]=sleeve(donor,True)
    return assets
def run(assets,command=''):return stand_in(SCRIPT,assets,'Thenar',command,made=sleeve)

if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);SCRIPT=temp/'Tools/import_cuffs.py';art=temp/'Art/Cuffs/Thenar'
        SCRIPT.parent.mkdir();art.mkdir(parents=True);shutil.copy(R/'Tools/import_cuffs.py',SCRIPT)
        def source(data):
            (art/'SK_CuffsThenar.fbx').write_bytes(data);(art/'Cuffs.json').write_text(json.dumps(dict(fbx=hashlib.sha256(data).hexdigest())))
        source(b'cloth')
        assets=project();did,error=run(assets)
        assert not error,error
        assert did['imported']==[(OUT,'Thenar/SK_CuffsThenar.fbx')] and did['saved']==[OUT] and not did['autosaved'] and not did['built']
        assert [s.props['material_interface'] for s in assets[OUT].props['materials']]==[s.props['material_interface'] for s in assets[DONOR].props['materials']]
        # Again: nothing imported or saved. Any command line gives the stand-in its finished build settings. The check saves nothing.
        did,error=run(assets,'-Again');assert not error and not did['imported'] and not did['saved'],error
        did,error=run(assets,'-CheckCuffs');assert not error and not did['imported'] and not did['saved'],error
        # A refit under the same name stops instead of keeping the old cloth.
        source(b'other cloth');did,error=run(assets,'-CheckCuffs');assert 'different FBX' in str(error)
        did,error=run(assets);assert 'different FBX' in str(error) and not did['saved']
        # A file that is not the one the fit reported, and no sleeve to take the cloth from.
        (art/'SK_CuffsThenar.fbx').write_bytes(b'damaged');did,error=run(project());assert isinstance(error,AssertionError) and not did['imported']
        source(b'cloth');did,error=run(project(None));assert 'missing' in str(error) and not did['imported']
        bare=project();bare[DONOR].props['materials'].pop();did,error=run(bare);assert 'does not wear' in str(error) and not did['imported']
        # The older edition's sleeve is the same mesh and serves as well.
        did,error=run(project('/Game/Workshop/Player/OakumClock/SK_Rigger_Cuffs'));assert not error and did['saved']==[OUT],error
        did,error=run(project(),'-CheckCuffs');assert error and not did['saved']
    print('PASS import_cuffs.py')
