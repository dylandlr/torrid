"""Verify all poses, locations and room entries in the editor or an isolated standalone install."""
from pathlib import Path
import sys,os,time,json,subprocess,shutil
from PIL import Image,ImageStat
from movies import executable
root=Path(__file__).resolve().parents[1]
exe=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
log=root/'Saved/Logs/AshCamera.log'
user=root/'Saved/HandQA'
cache=root/'Saved/HandPreviewCache'
names=list(json.loads((root/'Art/FirstPerson/Export.json').read_text(encoding='utf-8-sig'))['clips'])
if shutil.disk_usage(root).free<530*1024**2:raise RuntimeError('Limited space for editor QA')
args=[str(exe),str(root/'Torrid.uproject'),'-game','-AshStairs','-AshCheck','-HandsStudy','-WideCity','-HandsQA',
      '-windowed','-ResX=1600','-ResY=900','-ForceRes','-RenderOffscreen','-Unattended',
      '-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoScreenMessages','-NoSteam',
      '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(cache),
      '-UserDir='+str(user),'-Abslog='+str(log)]
standalone='--standalone' in sys.argv
output=root/'Previews'
if standalone:
    stage=Path(sys.argv[sys.argv.index('--standalone')+1]).resolve()
    exe=stage/'Torrid.exe'
    assert exe.is_file(),exe
    log=root/'Saved/Logs/AshPortable.log'
    user=root/'Saved/AshStandaloneQA'
    output=user/'Proof'
    output.mkdir(exist_ok=True,parents=True)
    args=[str(exe)]+[x for x in args[3:] if not x.startswith(('-DDC=', '-LocalDataCachePath=', '-Abslog=', '-UserDir='))]
    args.extend(['-Abslog='+str(log),'-UserDir='+str(user)])
reference='--reference' in sys.argv
details=reference or '--details' in sys.argv
if reference:
    assert not standalone
    args.append('-AshReference')
if details:
    # Keep pedestrians at the same point in their route during each prop
    # close-up, independent of asset load time or GPU speed.
    # This tour injects numeric keys and Q. A connected controller can take
    # input ownership or move the camera during a simulated key press.
    args.extend(['-AshDetails','-usefixedtimestep','-fps=60','-NoGamepad'])
    if not standalone:
        user=root/'Saved'/('SurfaceBefore' if reference else 'SurfaceAfter')
        output=user/'Proof'
        output.mkdir(exist_ok=True,parents=True)
        log=root/'Saved/Logs'/(user.name+'.log')
        args=[x for x in args if not x.startswith(('-DDC=', '-LocalDataCachePath=', '-Abslog=', '-UserDir='))]
        args.extend(['-Abslog='+str(log),'-UserDir='+str(user)])
if '--audio' in sys.argv:
    args.remove('-NoSound')
    args.extend(['-AudioMixer','-AudioMixerPlatform=AudioMixerNull'] if standalone else ['-AudioMixer','-DeterministicAudio'])
start=time.time()
subprocess.run(args,cwd=exe.parent,check=True,timeout=520,creationflags=subprocess.CREATE_NO_WINDOW)
text=log.read_text(errors='replace')
assert 'VEY SIROCCO 15 regional finishes' in text
assert 'TORRID NATIVE SM_Vey_Cicada 50000 triangles M_Vey_Cicada' in text
assert 'TORRID INSPECTOR built 246836 triangles in 29 parts' in text, 'Incomplete street machine'
assert 'TORRID ASH start' in text and 'TORRID ASH loaded AshRow.study 273166 triangles' in text
assert 'TORRID ASH PASS three entrances and nine levels' in text
assert 'TORRID STUDY PASS 11 camera poses' in text,'No end marker'
assert 'TORRID STUDY failed' not in text and 'Ensure condition failed' not in text and 'Fatal error' not in text
assert 'missing usage flag SkeletalMesh' not in text and 'Ensure condition failed' not in text
assert not any(('LogMaterial: Warning:' in ln or 'LogMaterial: Error:' in ln) and '/Game/Workshop/' in ln for ln in text.splitlines())
targets=[user/'Saved/Screenshots',root/'Saved/Screenshots']
if standalone:
    assert text.count('TORRID STUDY clip ')==11
    assert not any(k in text for k in ('Failed to compile Material','LogTemp: Error','LogStreaming: Error','LogAudio: Error'))
    targets=[p.parent for folder in (user,stage/'Torrid/Saved') for p in folder.rglob('Hands_seed.png')]
folder=next((d for d in targets if (d/'Hands_seed.png').is_file() and (d/'Hands_seed.png').stat().st_mtime>=start),None)
assert folder is not None,targets
for k in names:
    p=folder/('Hands_'+k+'.png')
    assert p.stat().st_mtime>=start and 'TORRID STUDY shot '+k in text
    with Image.open(p) as im:
        assert im.size==(1600,900) and max(ImageStat.Stat(im).stddev[:3])>18,k
print('PASS',len(names),'views from',folder)
for k in ('breath','seed','listen_wait','walk'):
    subprocess.run([str(executable()),'-loglevel','error','-nostdin','-y','-i',str(folder/('Hands_'+k+'.png')),
      '-frames:v','1','-q:v','2',str(output/('AshView_'+k+'.jpg'))],check=True)

assert 'TORRID ASH PASS five readings' in text
assert 'TORRID ASH DRY 5 studies' in text
for index,tag in enumerate(('Street','Pilot','Glass','Condenser','Orchard','Assay','Pear','Bell')):
    f=folder/f'Site{index}.png'
    assert f.stat().st_mtime>=start
    if 0<index<5:
        assert f'TORRID ASH visit {index} clear 1' in text
    subprocess.run([str(executable()),'-loglevel','error','-nostdin','-y','-i',str(f),
      '-frames:v','1','-q:v','2',str(output/('Ash'+tag+'.jpg'))],check=True)
ids=['S08','S09','S11','S06','S04','S05','S01','S02','S03','A08','S10','S07']
if reference:
    assert all('Commissions/'+code+'.study' in text for code in ids)
    # Adjacent buildings and the municipal crest remain native in both passes.
    native={line.split('TORRID NATIVE ')[1].split()[0] for line in text.splitlines() if 'TORRID NATIVE ' in line}
    assert native=={'SM_Orr_V2','SM_Reeds_V2','SM_Vey_Cicada','SM_Vey_Roost'},native
else:
    rows=json.loads((root/'Art/Commissions/Native/Index.json').read_text())
    assert len(rows)==12 and set(ids)=={r['code'] for r in rows}
    for r in rows:
        k=r['code']
        assert f"TORRID NATIVE SM_Vey_{k} {r['triangles']} triangles M_Vey_{k}" in text,k
    assert 'TORRID ASH loaded Commissions/' not in text
if details:
    assert 'TORRID LENS 1' in text and 'TORRID LENS 0' in text
    for i,k in enumerate(ids):
        f=folder/f'Detail{i:02}.png'
        assert f.stat().st_mtime>=start and 'TORRID REVIEW '+k+' range' in text
        with Image.open(f) as im:
            assert im.size==(1600,900) and max(ImageStat.Stat(im).stddev[:3])>10,k
        shutil.copyfile(f,output/(k+'.png'))
    print('PASS',len(ids),'same-camera surface checks',output)
print('PASS five location captures, three shops, twelve assets and five readings')
