"""Run import_nacre.py outside Unreal against the stand-ins of test_import_tessera.py and check what it refuses."""
from pathlib import Path
from unittest.mock import MagicMock
import hashlib,json,shutil,tempfile
from test_import_tessera import R,Thing,SkeletalMesh,Material,Texture2D,stand_in

EMBER='/Game/Workshop/Rill/Ember';HANDS='/Game/Workshop/FirstPerson/SK_Hands'
MAPS={'Albedo':'BC7','Normal':'NORMALMAP','Roughness':'MASKS'}

def texture(path,comp):
    return Texture2D(path,compression_settings=comp,srgb=path.endswith('Albedo'),flip_green_channel=path.endswith('Normal'))

def hand(path):return SkeletalMesh(path,skeleton='bones',materials=[Thing()])

def home(variant):return '/ThenarHands/Hand' if variant=='Thenar' else '/Game/Workshop/Rill/'+variant

def project(variant,sleeve=False):
    """Editor content with the hands and the shared skin maps, and the variant's own assets if asked."""
    dest=home(variant)
    assets={HANDS:SkeletalMesh(skeleton='bones'),**{EMBER+'/'+t:texture(EMBER+'/'+t,c) for t,c in MAPS.items()}}
    if sleeve:
        assets[dest+'/SK_'+variant]=hand(dest+'/SK_'+variant)
        surface=assets[dest+'/M_'+variant]=Material(dest+'/M_'+variant,shading_model='subsurface')
        assets[dest+'/SK_'+variant].props['materials']=[Thing(material_interface=surface)]
        for t in ('Normal','Roughness'):
            if variant=='Thenar':assets[dest+'/'+t]=texture(dest+'/'+t,MAPS[t])
    return assets

def run(assets,variant,verify=False,wears=True):
    dest=home(variant);skin=lambda a:dest+'/SkinAlbedo' in a and wears
    def extend(ue,materials,did):
        ue.MaterialShadingModel.MSM_SUBSURFACE='subsurface'
        for c in MAPS.values():setattr(ue.TextureCompressionSettings,'TC_'+c,c)
        ue.SkeletalMeshComponent.return_value.get_num_bones.return_value=51
        materials.ED.does_directory_exist.side_effect=lambda d:any(p.startswith(d+'/') for p in assets)
        materials.ED.make_directory.side_effect=lambda d:did['built'].append(d) or True
        def own(name,comp):
            path=dest+'/'+name.removesuffix('.png');did['built'].append(path)
            if path not in assets:assets[path]=texture(path,comp)   # an asset that is there is not read again
            return assets[path]
        def surface(label):
            did['built'].append(label)
            m=MagicMock();m.asset=assets[dest+'/'+label]=Material(dest+'/'+label,shading_model='subsurface')
            return m
        materials.texture,materials.Material=own,surface
        materials.GRAPH.get_material_used_textures.side_effect=lambda _:[
            assets[dest+'/Skin'+t] if skin(assets) else assets[(dest if variant=='Thenar' and t!='Albedo' else EMBER)+'/'+t] for t in MAPS]
    return stand_in(SCRIPT,assets,variant,'-CheckNacre' if verify else '',hand,extend)

def source(root,variant,data):
    folder=root/'Art/Rill'/variant;folder.mkdir(parents=True,exist_ok=True)
    (folder/('SK_'+variant+'.fbx')).write_bytes(data)
    (folder/'Fit.json').write_text(json.dumps(dict(fbx=hashlib.sha256(data).hexdigest())))
    sweep=root/'Saved/Studio/Rill';sweep.mkdir(parents=True,exist_ok=True)
    (sweep/(variant+'Full.json')).write_text(json.dumps(dict(clip={str(i):0 for i in range(632)})))

if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);SCRIPT=temp/'Tools/import_nacre.py'
        SCRIPT.parent.mkdir();shutil.copy(R/'Tools/import_nacre.py',SCRIPT)
        source(temp,'Thenar',b'first hand')
        asset='/ThenarHands/Hand/SK_Thenar'

        # The contact record may come with the hand instead of lying in Saved; one with a contact in it stops the import
        fit=temp/'Art/Rill/Thenar/Fit.json';beside=temp/'Saved/Studio/Rill/ThenarFull.json';held=beside.read_text();beside.unlink()
        for hit in (1,0):
            fit.write_text(json.dumps(dict(fbx=hashlib.sha256(b'first hand').hexdigest(),contacts=dict(clip={str(i):hit*(i==9) for i in range(632)}))))
            content=project('Thenar');did,error=run(content,'Thenar');assert bool(error)==bool(hit),(hit,error)
        source(temp,'Thenar',b'first hand')
        print('a contact record beside the FBX counts')

        content=project('Thenar')
        did,error=run(content,'Thenar')
        assert not error,error
        assert [p for p,_ in did['imported']]==[asset] and asset in did['saved'],did
        assert not did['autosaved'] and did['saved'] and all(p.startswith('/ThenarHands/') for p in did['saved']),did
        assert content[asset].tags=={'TorridFbx':hashlib.sha256(b'first hand').hexdigest()},content[asset].tags
        print('first import makes SK_Thenar and stores the FBX hash')

        for verify in (False,True):
            did,error=run(content,'Thenar',verify)
            assert not error and not did['imported'],(error,did)
            assert any(line.startswith('THENAR_OK') for line in did['log']),did
            if verify:assert not did['saved'] and not did['built'],did
        print('the same FBX passes, in import and verify')

        maps=[temp/f'Art/Rill/Thenar/Skin{t}.png' for t in MAPS]
        for m in maps:m.write_bytes(m.name.encode())
        did,error=run(content,'Thenar')
        assert not error and not did['imported'],(error,did)
        assert [p for p in did['built'] if '/' in p]==['/ThenarHands/Hand/'+m.stem for m in maps],did
        assert content['/ThenarHands/Hand/SkinAlbedo'].props['srgb'] and all(p.startswith('/ThenarHands/') for p in did['saved']),did
        for verify in (False,True):
            did,error=run(content,'Thenar',verify)
            assert not error and any('detailed skin' in line for line in did['log']),(error,did)
        fbx=temp/'Art/Rill/Thenar/SK_Thenar.fbx';fit=fbx.with_name('Fit.json');kept=fbx.read_bytes(),fit.read_text();fbx.unlink();fit.unlink()
        for verify in (False,True):
            did,error=run(content,'Thenar',verify)
            assert not error and not did['imported'] and any('detailed skin' in line for line in did['log']),(error,did)
        for assets in (project('Thenar'),project('Thenar',True)):  # no hand, and one this importer did not make
            did,error=run(assets,'Thenar')
            assert isinstance(error,RuntimeError) and 'no SK_Thenar in the project' in str(error) and not did['saved'] and not set(did['built'])-{'/ThenarHands/Hand'},(error,did)
        for m in maps:m.rename(m.with_suffix('.off'))
        did,error=run(content,'Thenar',wears=False)
        assert isinstance(error,FileNotFoundError) and not did['saved'] and not did['built'],(error,did)
        for m in maps:m.with_suffix('.off').rename(m)
        fbx.write_bytes(kept[0]);fit.write_text(kept[1])
        print('without the FBX only the skin of a hand already there changes')
        maps[1].write_bytes(b'another normal')
        did,error=run(content,'Thenar')
        assert isinstance(error,RuntimeError) and 'different picture' in str(error) and not did['saved'] and not did['built'],(error,did)
        for m in maps:m.unlink()
        for verify in (False,True):
            did,error=run(content,'Thenar',verify,wears=False)
            assert not error and not any('detailed skin' in line for line in did['log']),(error,did)
        print('the detailed skin goes on, is checked by hash, and comes off again')

        source(temp,'Thenar',b'rebuilt hand')
        for assets in (content,project('Thenar',True)):  # the second carries no hash at all
            for verify in (False,True):
                did,error=run(assets,'Thenar',verify)
                assert isinstance(error,RuntimeError) and 'different FBX' in str(error) and 'Delete' in str(error),(error,did)
                assert not did['imported'] and not did['saved'] and not did['built'],did
        print('an SK_Thenar from another FBX, or with no hash, stops before anything is made')

        source(temp,'Nacre',b'nacre hand')
        content=project('Nacre',True)
        for verify in (False,True):
            did,error=run(content,'Nacre',verify)
            assert not error and not did['imported'],(error,did)
            assert not content['/Game/Workshop/Rill/Nacre/SK_Nacre'].tags,content
        shutil.rmtree(temp/'Art')
        did,error=run(content,'Nacre',True)
        assert not error,error
        print('Nacre still reuses an untagged SK_Nacre and verifies without the FBX')
    print('PASS')
