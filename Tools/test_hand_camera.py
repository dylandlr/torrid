"""Photograph each arm performance in the editor game. Does not touch the staged build."""
from pathlib import Path
import sys,os,time,json,subprocess,shutil
from PIL import Image,ImageStat
from movies import executable
root=Path(__file__).resolve().parents[1]
exe=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
log=root/'Saved/Logs/HandCamera.log'
user=root/'Saved/HandQA'
cache=root/'Saved/HandPreviewCache'
names=list(json.loads((root/'Art/FirstPerson/Export.json').read_text(encoding='utf-8-sig'))['clips'])
if shutil.disk_usage(root).free<530*1024**2:raise RuntimeError('Limited space for editor QA')
args=[str(exe),str(root/'Torrid.uproject'),'-game','-HandsStudy','-WideCity','-HandsQA',
      '-windowed','-ResX=1600','-ResY=900','-ForceRes','-RenderOffscreen','-Unattended',
      '-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoScreenMessages','-NoSteam',
      '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(cache),
      '-UserDir='+str(user),'-Abslog='+str(log)]
if '--audio' in sys.argv:
    args.remove('-NoSound')
    args.extend(['-AudioMixer','-DeterministicAudio'])
start=time.time()
subprocess.run(args,cwd=root,check=True,timeout=520,creationflags=subprocess.CREATE_NO_WINDOW)
text=log.read_text(errors='replace')
assert 'TORRID INSPECTOR built 246836 triangles in 29 parts' in text, 'Incomplete street machine'
assert 'TORRID STUDY PASS 11 camera poses' in text,'No end marker'
assert 'TORRID STUDY failed' not in text and 'Ensure condition failed' not in text and 'Fatal error' not in text
assert 'missing usage flag SkeletalMesh' not in text and 'Ensure condition failed' not in text
assert not any(('LogMaterial: Warning:' in ln or 'LogMaterial: Error:' in ln) and '/Game/Workshop/' in ln for ln in text.splitlines())
targets=[user/'Saved/Screenshots',root/'Saved/Screenshots']
folder=next((d for d in targets if (d/'Hands_seed.png').is_file() and (d/'Hands_seed.png').stat().st_mtime>=start),None)
assert folder is not None,targets
for k in names:
    p=folder/('Hands_'+k+'.png')
    assert p.stat().st_mtime>=start and 'TORRID STUDY shot '+k in text
    with Image.open(p) as im:
        assert im.size==(1600,900) and max(ImageStat.Stat(im).stddev[:3])>18,k
print('PASS',len(names),'views from',folder)
for k in ('seed','listen_wait','walk'):
    subprocess.run([str(executable()),'-loglevel','error','-nostdin','-y','-i',str(folder/('Hands_'+k+'.png')),
      '-frames:v','1','-q:v','2',str(root/'Previews'/('InGame_'+k+'.jpg'))],check=True)

