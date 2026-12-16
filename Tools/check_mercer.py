"""Verify source, images, door checks and packaged audio for Mercer."""
from studio_streets import R,D,P,digest
from PIL import Image, ImageStat, ImageChops
import studio, json
C=D/'Cases'
def read(path):
    return json.loads(path.read_text())
def mae(a,b):
    with Image.open(a) as x, Image.open(b) as y:
        return round(sum(ImageStat.Stat(ImageChops.difference(x.convert('RGB'),y.convert('RGB'))).mean)/3,5)
def check():
    assert __debug__
    source=read(C/'Source.json')
    for file,h in source.items():assert h==digest(R/'Source/Torrid'/file)==digest(P/'Source/Torrid'/file)
    win=R/'Builds/Mercer/Windows'
    stage=read(C/'Stage.json')
    game='Torrid/Binaries/Win64/Torrid.exe'
    old=R/'Builds/Canopy/Windows'
    assert stage['old']==digest(old/game) and stage['binary']==digest(win/game)==digest(R/'Binaries/Win64/Torrid.exe')
    assert stage['launcher']==digest(win/'Walk the Shops.cmd')
    for path,h in stage['shared'].items():
        assert (old/path).samefile(win/path) and h==digest(win/path)
    audio=read(studio.D/'CanopyAudio.json')
    assert stage['shared']['Torrid/Content/Paks/Torrid-Windows.pak']==audio['pak']
    for path,h in audio['files'].items():
        relative='Art/Crick.pcm' if path=='Crick.pcm' else 'Content/AudioSource/'+path
        assert digest(R/relative)==digest(D/'CanopyReadback/Torrid'/relative)==h,path
    assert len(audio['files'])==audio['effects']+audio['protected_music']+audio['protected_speech']==346
    stageinfo=read(C/'Control/Proof.json')
    street=read(D/'ShadeCity/Receipt.json')
    pathref=read(D/'ShadeCity/Paths.json')
    geometry=read(D/'CasesFit/Receipt.json')
    result=dict(added=geometry['addedFraction'],doors=pathref['doors'],source=source,windows=stage['binary'],audio=audio['pak'])
    assert max(result['added'])<.10 and min(result['added'])>=0
    for tag,exe,route in [('Control',C/'Control/UnrealEditor-Torrid.dll',None),('Turned',C/'Turned/UnrealEditor-Torrid.dll',None),('Seal',P/'Binaries/Win64/UnrealEditor-Torrid.dll','CasesFit'),('Main',R/'Binaries/Win64/UnrealEditor-Torrid.dll','CasesMain'),('Live',win/game,'CasesLive')]:
        q=read(C/tag/'Proof.json')
        assert digest(exe)==q['module'] and digest(C/tag/'Run.log')==q['run']
        assert digest(C/tag/'Pavement.mp4')==q['movie']
        assert len(q['frames'])==384 and stageinfo['poses']==q['poses'] and stageinfo['shops']==q['shops']
        for i,h in enumerate(q['frames']):assert h==digest(C/tag/f'Saved/Cabinet/Shop{i:03}.jpg')
        if not route:continue
        a=read(D/route/'Receipt.json')
        b=read(D/route/'Paths.json')
        assert a['run']==b['log']==digest(D/route/'Run.log')
        assert a['module']==q['module'] and a['sites']==geometry['sites']
        for k in ['rooms','walkers','room_mesh']:assert a[k]==street[k]
        assert b['rooms']==pathref['rooms'] and b['doors']==36
        for i,item in enumerate(a['shots']):assert item['hash']==digest(D/route/f'Saved/Screenshots/Hall{i:02}.png')
    for label,left,right in [('editor','Seal','Main'),('windows','Main','Live'),('change','Control','Live')]:
        # All front and both oblique views at each window.
        errors=[]
        for i in range(8):
            for f in (0,23,47):
                rel=f'Saved/Cabinet/Shop{i*48+f:03}.jpg'
                errors.append(mae(C/left/rel,C/right/rel))
        result[label]=errors
        print(label,'max mean RGB difference',max(errors))
        if label!='change':assert max(errors)<4.
    result['districts']=[mae(D/'CasesMain'/p,D/'CasesLive'/p) for p in [f'Saved/Screenshots/Hall{i:02}.png' for i in range(28)]]
    assert max(result['districts'])<4.
    print('door count',result['doors'],'geometry maximum',max(result['added']),'audio',len(audio['files']))
    studio.write(studio.D/'MercerProof.json',json.dumps(result,indent=2))
if __name__=='__main__':check()
