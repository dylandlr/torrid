"""Validate the actual Canopy stage against the retained Sluice binary and fixed 28-stop route."""
import json,sys,re
from PIL import Image,ImageStat,ImageChops
import studio
from studio_streets import R,D,P,digest
def get(tag,doc='Receipt'):
    return json.loads((D/tag/(doc+'.json')).read_text())
def diff(a,b,i):
    f=lambda q:D/q/'Saved/Screenshots'/('Hall%02d.png'%i)
    with Image.open(f(a)) as x,Image.open(f(b)) as y:
        return round(sum(ImageStat.Stat(ImageChops.difference(x.convert('RGB'),y.convert('RGB'))).mean)/3,5)
def check(windows):
    assert __debug__
    base=get('ShadeBase')
    refpaths=get('ShadeBase','Paths')
    assert refpaths['doors']==36
    editor='Binaries/Win64/UnrealEditor-Torrid.dll'
    win='Windows/Torrid/Binaries/Win64/Torrid.exe'
    versions=dict(ShadeBase=R/'Builds/Sluice'/win,ShadeLinen=D/'CanopyStudy/Linen/UnrealEditor-Torrid.dll',ShadeSpandrel=D/'Cases/Archive/Preview.dll',ShadeMain=D/'Cases/Archive/UnrealEditor-Torrid.dll')
    if windows:versions['ShadeCity']=R/'Builds/Canopy'/win
    result={}
    for tag,module in versions.items():
        receipt=get(tag);paths=get(tag,'Paths')
        assert receipt['module']==digest(module),tag
        assert receipt['run']==paths['log']==digest(D/tag/'Run.log')
        assert receipt['walkers']==base['walkers'] and receipt['rooms']==base['rooms']
        assert receipt['room_mesh']==base['room_mesh'] and paths['rooms']==refpaths['rooms']
        assert len(receipt['shots'])==28
        for i,q in enumerate(receipt['shots']):
            f=D/tag/f'Saved/Screenshots/Hall{i:02}.png'
            assert q['hash']==digest(f)
        assert len(receipt['sites'])==16 and all(a[:-1]==b[:-1] for a,b in zip(receipt['sites'],base['sites']))
        if tag in ('ShadeMain','ShadeCity'):assert receipt['sites']==get('ShadeSpandrel')['sites']
        frac=[round((int(a[-1])/int(b[-1])-1)*100,5) for a,b in zip(receipt['sites'],base['sites'])]
        assert max(frac)<7.5 and frac[-1]==0
        if tag!='ShadeBase':assert all(d>0 for d in frac[:-1])
        result[tag]=dict(module=receipt['module'],triangles_pct=frac,log=receipt['run'])
        print(tag,'peak triangles added %',max(frac))
    for n in ['Source/Torrid/Borough.cpp','Source/Torrid/BoroughCanopy.inl','Source/Torrid/BoroughHalls.inl','Content/Workshop/Canopy/T_Suncloth.uasset','Content/Workshop/Canopy/M_Suncloth.uasset']:
        assert digest(R/n)==digest(P/n),n
    with Image.open(R/'Art/Canopy/T_Suncloth.png') as tex:assert tex.size==(2048,2048)
    assert 'SUN_CLOTH_OK' in (R/'Saved/Logs/CanopyCheck.log').read_text(errors='replace')
    result['preview_main']=[diff('ShadeSpandrel','ShadeMain',i) for i in range(28)]
    print('Preview vs main, peak frame mean RGB difference',max(result['preview_main']))
    if windows:
        result['main_windows']=[diff('ShadeMain','ShadeCity',i) for i in range(28)]
        result['old_windows']=[diff('ShadeBase','ShadeCity',i) for i in range(28)]
        print('Windows vs main',result['main_windows'])
        print('Windows vs earlier package',result['old_windows'])
        audio=json.loads((studio.D/'CanopyAudio.json').read_text())
        assert audio['files']==json.loads((studio.D/'SluiceAudio.json').read_text())['files']
        assert audio['pak']==digest(R/'Builds/Canopy/Windows/Torrid/Content/Paks/Torrid-Windows.pak')
        result['sounds']=audio['effects']
        launch=(R/'Builds/Canopy/Windows/Walk the Exchanges.cmd').read_text()
        assert all(k in launch for k in ['-AshStairs','-WideCity','FramesForFullUpdate=1','ExchangeVisit']) and '-AtDunborne' not in launch
    result['doors']=refpaths['doors']
    studio.write(studio.D/('CanopyProof.json' if windows else 'CanopyEditor.json'),json.dumps(result,indent=2))
    assert max(result['preview_main'])<4
    if windows:assert max(result['main_windows'])<4
if __name__=='__main__':check('--windows' in sys.argv)
