"""Exercise real player input, body views and camera performances on a clean isolated save path."""
import time,json,subprocess,os,sys,re
from pathlib import Path
from PIL import Image,ImageStat,ImageChops
from movies import executable
R=Path(__file__).resolve().parents[1]
editor='--editor' in sys.argv
record='--record' in sys.argv  # editor run that writes the reference stills instead of comparing
tag_override=sys.argv[sys.argv.index('--tag')+1] if '--tag' in sys.argv else ''  # separate output folder and flags for a face study
extra=sys.argv[sys.argv.index('--flags')+1].split() if '--flags' in sys.argv else []
edition=sys.argv[sys.argv.index('--edition')+1] if '--edition' in sys.argv else 'Rigger'
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
weave='--weave' in sys.argv or edition in ('Brine','Marl')
length=480 if weave else 338
tag=(tag_override or edition)+('EditorQA' if editor else 'Play')
user=R/'Saved'/tag
out=R/'Previews'/(tag_override or edition)
log=R/'Saved/Logs'/(tag+'.log')
user.mkdir(exist_ok=True);out.mkdir(exist_ok=True)
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
stage=R/('Builds/Weave/Windows' if weave else 'Builds/Rigger/Windows')
args=[str(ue),str(R/'Torrid.uproject'),'-game'] if editor else [str(stage/'Torrid.exe')]
args+=['-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm',f'-RiggerEdition={edition}','-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice','-NoSteam',
       '-NoScreenMessages','-RenderOffscreen','-windowed','-ResX=1600','-ResY=900','-ForceRes','-Unattended',
       '-NoSound','-NoSplash','-NoLiveCoding','-NoP4',f'-UserDir={user}',f'-Abslog={log}']
if weave:args+=['-Weave']
args+=extra
flags=dict(check=True,creationflags=subprocess.CREATE_NO_WINDOW)
if '--read' not in sys.argv:
    start=time.time()
    subprocess.run(args,cwd=R if editor else stage,timeout=420,**flags)
else:start=0
txt=log.read_text(errors='replace')
bad=[l[:210] for l in txt.splitlines() if any(t in l for t in (': Error:','Fatal error','Ensure condition failed','Failed to compile Material','missing usage flag SkeletalMesh'))]
assert not bad,bad[:5]
assert txt.count('RIGGER fitted ')==(12 if weave else 10)
assert f'RIGGER edition {edition}' in txt
m=re.search(r'RIGGER complete %d mask (\d+)'%length,txt)
assert m,'incomplete player test'
mask=int(m[1])
actions=[i for i in range(13) if mask>>i&1]
print('ACTIONS',actions,flush=True)
samples=re.findall(r'RIGGER frame (\d+) action (\d+) view (\d+) move ([.\d]+) run ([.\d]+) phase ([.\d]+)',txt)
assert {int(row[2]) for row in samples}=={0,1,2}
assert all(int(view)==(1 if 225<=int(idx)<283 else 2 if 283<=int(idx)<(447 if weave else 307) else 0) for idx,_,view,*_ in samples if int(idx) not in (222,228,282,306))
assert max(float(row[4]) for row in samples)>.66,'sprint failed'
files=sorted(p for p in user.rglob('Rigger????.png') if p.stat().st_mtime>=start-1)
assert len(files)==length,len(files)
stats={}
shots=[(0,'Rest'),(34,'Feet'),(45,'Stride'),(102,'Palm'),(124,'Knuckles'),(170,'Seed'),(210,'Listen'),(245,'Walk'),(263,'Sprint'),(297,'Outfit')]
if weave:
    shots+=[(308,'Unhood'),(328,'Inspect'),(358,'Turn'),(395,'Extend'),(424,'Foundation'),(444,'Dressed'),(464,'Reach')]
    fits=re.findall(r'WEAVE sample (\d+) fit (\d+) gesture (\d+) mix ([.\d]+) impulse ([-.\d]+)',txt)
    assert [int(x[0]) for x in fits]==list(range(0,length,6)) and {x[1] for x in fits}=={'0','1','2'}
    assert all(any(int(g)==key and float(a)>.98 and 313<int(f)<410 for f,_,g,a,_ in fits) for key in (3,4))
    assert max(abs(float(row[-1])) for row in fits)>.05
else:
    fits=[]
    shots.append((324,'Reach'))
for index,label in shots:
    p=files[index];assert p.stem=='Rigger%04d'%index
    size=(1600,900)
    with Image.open(p) as frame:
        assert frame.size==size and ImageStat.Stat(frame.convert('L')).stddev[0]>10,(index,label)
        crop=frame.convert('RGB').crop((340,68,1260,890))
        dest=out/(label+'.png')
        if editor and not record:
            with Image.open(dest) as ref:
                diff=ImageChops.difference(crop,ref.convert('RGB').crop((340,68,1260,890)))
                stats[label]=round(sum(ImageStat.Stat(diff).mean)/3,4)
        else:frame.save(dest)
    print('PASS',label,stats.get(label,''),flush=True)
assert {0,1,2,3,4,5,6,11,12}.issubset(actions),actions
(out/(tag+'.json')).write_text(json.dumps(dict(actions=actions,frames=length,fit=fits,clock=24,parity=stats,samples=samples),indent=2))
if editor and not record:assert max(stats.values())<8,stats
else:
    ff=str(executable())
    dst=out/(edition+'.mp4')
    subprocess.run([ff,'-v','error','-xerror','-y','-framerate','24','-i',str(files[0].parent/'Rigger%04d.png'),'-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(dst)],timeout=280,**flags)
    decoded=subprocess.run([ff,'-v','error','-xerror','-i',str(dst),'-progress','pipe:1','-f','null','-'],capture_output=True,timeout=120,**flags)
    assert ('frame=%d'%length).encode() in decoded.stdout and b'progress=end' in decoded.stdout
    print('PASS',length,'game frames, 24 fps')
