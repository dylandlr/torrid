"""Offscreen E, gamepad, exit and re-entry checks through the actual input handler."""
from studio_streets import P,R,D,digest
import studio,os,subprocess,re,sys,json
from pathlib import Path
from PIL import Image,ImageStat
tag=sys.argv[1]
assert __debug__ and tag.isalpha()
build=R/'Builds'/('Mercer' if '--mercer' in sys.argv else 'Canopy' if '--canopy' in sys.argv else 'Sluice')/'Windows'
windows='--windows' in sys.argv
project=R if '--main' in sys.argv else P
exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
cmd=[str(build/'Torrid/Binaries/Win64/Torrid.exe')] if windows else [str(exe),str(project/'Torrid.uproject'),'-game','-DisablePlugins=ModelContextProtocol','-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache')]
dst=D/('Input'+tag)
log=dst/'Run.log'
cmd+=['-AshStairs','-WideCity','-AtDunborne','-ValveInput','-NoSteam','-NoScreenMessages','-NoSound','-NoP4','-NoSplash','-Unattended','-RenderOffscreen','-usefixedtimestep','-fps=24','-windowed','-ResX=1600','-ResY=900','-ForceRes','-NoLiveCoding','-AbsLog='+str(log),'-UserDir='+str(dst),'-ini:Engine:[SystemSettings]:r.Streaming.Boost=2.5,[SystemSettings]:r.Streaming.FramesForFullUpdate=2']
if '--rapid' in sys.argv:
    cmd[-1]=cmd[-1].replace('FramesForFullUpdate=2','FramesForFullUpdate=1,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192')
    cmd=[a.replace('ResX=1600','ResX=1920').replace('ResY=900','ResY=1080') for a in cmd]
if '--read' not in sys.argv:
    dst.mkdir(exist_ok=False)
    studio.job('Unreal','Valve / '+tag,'Test keyboard, then controller. Exit and come back through the same door.','running')
    subprocess.run(cmd,cwd=build if windows else project,creationflags=subprocess.CREATE_NO_WINDOW,timeout=450,check=True)
t=log.read_text(errors='replace')
for s in ['VEY interactive meter reach=1','VEY VALVE INPUT keyboard','VEY VALVE INPUT pad','VEY VALVE INPUT PASS','LogExit: Exiting.']:
    assert s in t,s
assert not re.search('Fatal error|: Error:|Ensure condition failed|Failed to compile Material|GetInitialMipData failed for /Game/',t)
images={}
for i in (29,49,105,136,165):
    f=dst/f'Saved/Screenshots/Pressure{i:03}.png'
    with Image.open(f) as im:assert im.size==((1920,1080) if '--rapid' in sys.argv else (1600,900)) and ImageStat.Stat(im.convert('L')).stddev[0]>10
    images[i]=digest(f)
assert len(set(images.values()))==5
data=dict(tag=tag,frames=images,log=digest(log))
studio.write(dst/'Proof.json',json.dumps(data,indent=2))
studio.job('Unreal','Valve / '+tag,'Keyboard, pad, exit and re-entry passed.','done',5,5)
print(tag,'input passed')
