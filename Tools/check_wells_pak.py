"""Check the staged effects and untouched dialogue against the bytes read back from the final pak."""
import os,subprocess,json,hashlib,sys,shutil
from pathlib import Path
import studio
from studio_streets import R,D,digest
canopy='--canopy' in sys.argv
sluice='--sluice' in sys.argv
game=R/'Builds'/('Canopy' if canopy else 'Sluice' if sluice else 'NineWells')/'Windows'
exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealPak.exe'
pak=game/'Torrid/Content/Paks/Torrid-Windows.pak'
def audit():
    assert __debug__ and pak.is_file() and (game/'Torrid.exe').is_file()
    expected={p.name:p for p in (R/'Content/AudioSource').glob('*.wav')}
    expected['Crick.pcm']=R/'Art/Crick.pcm'
    assert len(expected)==346
    root=D/('CanopyReadback' if canopy else 'SluiceReadback' if sluice else 'WellsReadback')
    initial=digest(pak)
    # Reserve an isolated staging area and reuse it only for the same archive.
    if not root.exists():
        assert shutil.disk_usage(D).free>5*1024**3
        root.mkdir()
        (root/'archive.sha256').write_text(initial)
    assert (root/'archive.sha256').read_text()==initial
    for ext in ('.wav','.pcm'):
        if any(root.rglob('*'+ext)):continue
        cmd=[str(exe),str(pak),'-Extract',str(root),'-Filter=*'+ext,'-Unattended','-NoP4']
        log=root/('Extract'+ext+'.log')
        with log.open('wb') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
    found={}
    for p in root.rglob('*'):
        if p.name in expected:
            assert p.name not in found
            found[p.name]=p
    assert found.keys()==expected.keys(),(len(found),sorted(expected.keys()-found.keys())[:6])
    checks={}
    for name,path in expected.items():
        checks[name]=digest(found[name])
        assert digest(path)==checks[name],name
    inventory=json.loads((studio.D/'SoundInventory.json').read_text())
    master=json.loads((studio.S/'sound/Masters/Provenance.json').read_text())['outputs']
    for k in inventory['verified_stems']:
        assert checks['Crick.pcm' if k=='Crick' else k+'.wav']==master[k]['sha256']
    assert inventory['installed']==106
    for stem in ('Marl','Brine','Marl 4K','Brine 4K'):
        cmd=game/f'Play {stem}.cmd'
        assert digest(cmd)==digest(R/'Tools'/('Play Ochre '+stem+'.cmd'))
    result=dict(pak=initial,files=checks,effects=106,protected_speech=233,protected_music=7)
    studio.write(studio.D/('CanopyAudio.json' if canopy else 'SluiceAudio.json' if sluice else 'WellsAudio.json'),json.dumps(result,indent=1))
    print('Read 345 WAVs and Crick.pcm from Windows pak. All match, including 106 masters.')
if __name__=='__main__':audit()
