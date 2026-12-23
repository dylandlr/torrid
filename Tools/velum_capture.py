"""Fixed-input first-person Unreal verification with isolated user directories."""
from pathlib import Path
from PIL import Image,ImageStat
import os,sys,re,time,json,hashlib,subprocess,shutil
import studio
R=studio.R
D=studio.S/'Velum'
P=studio.S/'Opal/Preview'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def check_hand_pixels(frame,im):
    # Only for this fixed route and light. Gray fallback still reports all 13 mips.
    rect={96:(.389,.506,.474,.61),126:(.371,.47,.454,.615)}[frame]
    patch=im.crop(tuple(round(val*im.size[i%2]) for i,val in enumerate(rect)))
    r,g,b=ImageStat.Stat(patch.convert('RGB')).mean
    if r-g<20 or r-b<30:raise ValueError(f'Check fallback shader on frame {frame}: {r:.1f} {g:.1f} {b:.1f}')

def windows_control(edition):
    recorded=D/('BrineHD' if edition=='Brine' else 'MarlRelay')
    if (recorded/'Result.json').is_file():return recorded
    return studio.S/'Nacre'/(edition+'ControlWindows')

def run(tag):
    allowed={'--tessera','--nacre','--marl','--hd','--windows','--control','--main','--oriel',
             '--relay','--sharp','--witness','--read','--glint','--cold','--uhd','--folio','--legacy-wrist','--lapis','--detail','--gesso'}
    sky=[v for v in sys.argv[2:] if re.fullmatch(r'--sky=\d{1,2}(?:\.\d+)?',v)]
    gesso='--gesso' in sys.argv
    lapis=gesso or '--lapis' in sys.argv
    detail='--detail' in sys.argv
    assert len(sky)<=1 and (not sky or lapis and 0<=float(sky[0][6:])<=36)
    assert not detail or lapis
    legacy_wrist='--legacy-wrist' in sys.argv
    assert not legacy_wrist or (lapis or '--folio' in sys.argv) and not sky
    unknown=set(sys.argv[2:])-allowed-set(sky)
    if unknown:raise ValueError(f'Unknown capture flags {sorted(unknown)}')
    folio=lapis or '--folio' in sys.argv
    glint=folio or '--glint' in sys.argv
    tessera='--tessera' in sys.argv or glint
    nacre=tessera or '--nacre' in sys.argv
    series='Folio' if folio else 'Tessera' if tessera else 'Nacre' if nacre else 'Velum'
    folder_root=studio.S/series
    assert __debug__ and re.fullmatch('[a-zA-Z0-9]+',tag)
    edition='Marl' if '--marl' in sys.argv else 'Brine'
    width,height=(1920,1080) if '--hd' in sys.argv else (1280,720)
    windows='--windows' in sys.argv
    old='--control' in sys.argv
    uhd='--uhd' in sys.argv
    if uhd:
        assert windows and glint and edition=='Brine' and not old and '--hd' not in sys.argv
        width,height=3840,2160
    project=R if nacre or '--main' in sys.argv else P
    user=folder_root/tag
    exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
    log=user/'Run.log'
    folder=user/'Saved/Screenshots'
    cmd=[str(exe),str(project/'Torrid.uproject'),'-game','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache')]
    module=project/'Binaries/Win64/UnrealEditor-Torrid.dll'
    if windows:
        module=R/'Builds'/('Gesso' if gesso else 'Lapis' if lapis else 'Folio' if folio else 'Glint' if glint else series if nacre else 'Oriel' if '--oriel' in sys.argv else 'Relay' if '--relay' in sys.argv else 'Velum')/'Windows/Torrid/Binaries/Win64/Torrid.exe'
        cmd=[str(module)]
    cmd+=['-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm','-RiggerEdition='+edition,'-Weave','-Iris','-Livery','-Ochre','-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',f'-ResX={width}',f'-ResY={height}','-ForceRes','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-UserDir='+str(user),'-AbsLog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
    if nacre and not windows:cmd.insert(-1,'-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False')
    if '--sharp' in sys.argv:cmd[-1]+=',r.DepthOfFieldQuality 0,r.AntiAliasingMethod 1,r.MotionBlurQuality 0'
    if not tessera or old:cmd+=['-LegacyCuffs']
    if old and not tessera:cmd+=['-EmberHands' if nacre else '-LegacyFocus']
    if detail:cmd+=['-FolioSamples']
    if sky:cmd+=['-FolioSky='+sky[0][6:]]
    if legacy_wrist:cmd+=['-LegacyWrist']
    if '--cold' in sys.argv:cmd+=['-LegacyWarmup']
    if tessera and '--witness' in sys.argv:cmd+=['-GaugeWitness']
    before=D/(edition+('Control' if windows else 'EditorControl'))/'Saved/Screenshots'
    if nacre:
        before=(windows_control(edition) if windows else folder_root/(edition+'Control'))/'Saved/Screenshots'
    if tessera:
        baseline=studio.S/'Nacre'/(edition+('Windows' if windows else 'Tint'))
        if not (baseline/'Result.json').is_file():baseline=folder_root/(edition+'Control'+('Windows' if windows else ''))
        before=baseline/'Saved/Screenshots'
    if uhd:
        # Independent native-resolution view. Match inputs only against the same binary.
        before=folder_root/'BrineFullHD/Saved/Screenshots'
    if folio:
        assert windows and not old and '--sharp' not in sys.argv
        base='Native4K' if uhd else 'BrineFullHD' if edition=='Brine' else 'MarlMarket'
        ref=studio.S/'Tessera'/base
        if not (ref/'Result.json').is_file():ref=folder_root/(base+'Control')
        before=ref/'Saved/Screenshots'
    labels={34:'Look down',45:'Stride',96:'Open hand',109:'Close',126:'Knuckles',170:'Seed',210:'Listen',263:'Run',328:'Body check',464:'Reach'}
    if folio:labels.update({115:'Profile',123:'Wrist turn',128:'Nail plates',135:'Release'})
    if tessera and not old and (before.parents[1]/'Result.json').is_file():
        fixture=json.loads((before.parents[1]/'Result.json').read_bytes())
        assert fixture['size']==([1920,1080] if uhd and not folio else [width,height]) and fixture['edition']==edition, 'Check baseline dimensions and player'
    seen=set()
    module_hash=digest(module)
    def report():
        for i,label in labels.items():
            p=folder/f'Rigger{i:04d}.png'
            if i in seen or not p.exists():continue
            try:
                with Image.open(p) as im:im.verify()
            except (OSError,SyntaxError):continue
            seen.add(i)
            studio.event('Unreal',tag+' / '+label,'Scripted player input, '+edition+f' at {width} × {height}.',p,'Reference' if old or legacy_wrist else 'Review',(before/p.name) if not (old or legacy_wrist) and (not uhd or folio) and (before/p.name).is_file() else None)
        studio.job('Unreal',series+' / '+tag,'Camera inspection, sprint and prop contact. '+edition,'running',len(list(folder.glob('Rigger????.png'))),33 if detail else 480)
    if '--read' not in sys.argv:
        assert shutil.disk_usage(R).free>(17 if uhd else 4)*1024**3
        user.mkdir(parents=True,exist_ok=False)
        studio.job('Unreal',series+' / '+tag,'Loading fixed-input route','running',0,33 if detail else 480)
        start=time.monotonic()
        with subprocess.Popen(cmd,cwd=module.parent if windows else project,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            try:
                while proc.poll() is None:
                    report();time.sleep(2)
                    if time.monotonic()-start>1200:raise TimeoutError(tag)
                assert proc.returncode==0,proc.returncode
            finally:
                if proc.poll() is None:proc.kill()
    report()
    t=log.read_text(errors='replace')
    bad=[l[:216] for l in t.splitlines() if re.search(': Error:|Fatal error|Ensure condition failed|Failed to compile Material|missing usage flag|GetInitialMipData failed for /Game/',l) and 'LogHttpConnection: Error: errors.com.epicgames.httpserver.socket_send_failure' not in l]
    assert not bad,bad[:3]
    assert f'RIGGER edition {edition}' in t
    mask=int(re.search(r'RIGGER complete 480 mask (\d+)',t)[1])
    samples=re.findall('RIGGER frame (.*)',t)
    poses=re.findall('WEAVE sample (.*)',t)
    print('mask',mask,'samples',len(samples),'fits',len(poses),flush=True)
    model,material=('Nacre','M_Nacre') if nacre and (tessera or not old) else ('Ember','M_Palm')
    assert f'RILL HANDS {model} paired bind 51 / {material}' in t
    if not old and '--sharp' not in sys.argv:
        maps=re.findall(r'VELUM map (\d+) (\w+) (\w+) (\d+x\d+) mips (\d+/\d+) srgb (\d)',t)
        surfaces=[('M_Patina_Leather','Grain'),('M_Patina_Brass','Alloy')]
        if tessera:
            if glint and '--cold' not in sys.argv:
                assert 'GLINT warm 18/18 maps' in t
            assert re.search('TESSERA fitted SK_Tessera(Thenar)? / 12 pointer keys',t)
            pace=re.findall(r'TESSERA pace (\d+) input ([\d.]+) dial ([\d.]+)',t)
            assert len(pace)>40 and all(0<=float(x[2])<=1 for x in pace)
            print('pace range',min(float(x[2]) for x in pace),max(float(x[2]) for x in pace))
            assert max(float(x[2]) for x in pace)>.25
            surfaces=[('M_Tessera_'+tag,stem) for tag,stem in [('Leather','Grain'),('Brass','Alloy'),('Braid','Braid'),('Piping','Weft'),('Cistern','Cistern'),('Pointer','Alloy')]]
        for j in ('96','126','464'):
            for mat,base in [(material,''),*surfaces]:
                got={name:(size,mips,srgb) for f,m,name,size,mips,srgb in maps if f==j and m==mat}
                names=['Albedo','Normal','Roughness'] if not base else [base+n for n in ('Base','Normal','Masks')]
                assert got=={n:('4096x4096','13/13',str(int(n==names[0]))) for n in names},(j,mat,got)
    if folio:
        arc=re.findall(r'FOLIO wrist (\d+) key ([\d.]+) pitch ([\d.]+)',t)
        if lapis and not legacy_wrist:
            field=float(re.search(r'FOLIO sky ([\d.]+)',t)[1])
            assert abs(field-(float(sky[0][6:]) if sky else 28 if gesso else 8))<.001
        if legacy_wrist:assert not arc and 'FOLIO sky ' not in t
        else:
            pitch=[float(v) for i,k,v in arc if int(i)<149]
            assert len(pitch)>=10 and min(pitch)<3 and max(pitch)==30 and all(0<=v<=30 for v in pitch)
            print('arc',len(pitch),max(pitch),flush=True)
    if not old and not legacy_wrist:
        ref=json.loads((before.parents[1]/'Result.json').read_text())
        if uhd and not folio:assert module_hash==ref['module']
        assert mask==ref['mask'] and samples==ref['samples'] and poses==ref['poses']
    assert len(samples)==len(poses)==80 and all(mask&(1<<k) for k in [0,1,2,6,11,12])
    assert {int(x.split()[4]) for x in samples}=={0,1,2}
    assert {int(x.split()[2]) for x in poses}=={0,1,2}
    files=sorted(folder.glob('Rigger????.png'))
    indices=[96,*range(114,142),170,210,460,464] if detail else list(range(480))
    assert len(files)==len(indices) and module_hash==digest(module)
    for i,p in zip(indices,files):
        assert p.name==f'Rigger{i:04d}.png'
        with Image.open(p) as im:
            assert im.size==(width,height)
            if nacre and i in (96,126):check_hand_pixels(i,im)
            if i in labels:assert max(ImageStat.Stat(im).stddev[:3])>18
    data=dict(size=[width,height],edition=edition,tag=tag,module=module_hash,mask=mask,samples=samples,poses=poses,frames={str(i):digest(p) for i,p in zip(indices,files)} if detail else [digest(p) for p in files],log=digest(log),maps=re.findall(r'VELUM map (.*)',t),models=re.findall(r'RILL HANDS (.*)',t))
    studio.write(user/'Result.json',json.dumps(data,indent=1))
    studio.job('Unreal',series+' / '+tag,f'{len(files)} screenshots and 80 input samples checked','done',len(files),len(files))
if __name__=='__main__':run(sys.argv[1])
