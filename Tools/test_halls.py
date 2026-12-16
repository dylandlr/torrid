"""Capture ordinary walking-height views from all 16 stations, every building use, and four cross streets."""
from pathlib import Path
import time,sys,os,subprocess,shutil
from PIL import Image,ImageStat
root=Path(__file__).resolve().parents[1]
game='--standalone' in sys.argv
if game:
    stage=Path(sys.argv[sys.argv.index('--standalone')+1]).resolve()
    args=[str(stage/'Torrid.exe')]
else:
    exe=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
    args=[str(exe),str(root/'Torrid.uproject'),'-game']
key='HallGame' if game else 'HallEditor'
user=root/'Saved'/(key+'QA')
log=root/'Saved/Logs'/(key+'.log')
out=root/'Previews/City' if game else user/'Proof'
out.mkdir(exist_ok=True,parents=True)
args+=['-AshStairs','-WideCity','-HallCheck','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
       '-ResX=1600','-ResY=900','-ForceRes','-unattended','-NoSound','-NoSplash','-NoP4','-NoLiveCoding',
       '-UserDir='+str(user),'-Abslog='+str(log)]
start=time.time()
subprocess.run(args,cwd=Path(args[0]).parent,check=True,timeout=390,creationflags=subprocess.CREATE_NO_WINDOW)
txt=log.read_text(errors='replace')
import re,json
assert 'VEY SIROCCO 15 regional finishes' in txt
assert 'TORRID NATIVE SM_Vey_Cicada 50000 triangles M_Vey_Cicada' in txt
assert 'VEY HALL PASS' in txt and 'VEY HALL FAIL' not in txt, [l for l in txt.splitlines() if 'VEY HALL' in l][-4:]
assert not any(s in txt for s in ['Ensure condition failed','Fatal error','LogTemp: Error','Failed to compile Material'])
data=re.findall(r'VEY HALL (\d+) (.+?) blocks=(\d+) lots=(\d+) infill=(\d+) close=(\d+) triangles=(\d+)',txt)
assert len(data)==16
routes=re.findall(r'VEY WALKERS (\d+) active=(\d+) visible=(\d+)',txt)
assert len(routes)==16 and all(int(i)==j and (a,v)==(('0','0') if j==15 else ('22','1')) for j,(i,a,v) in enumerate(routes)),routes
assert all(0<int(r[4])<int(r[3]) and int(r[5])>0 for r in data),data
names=[r[1] for r in data]+['Apartments','Arcade','Works','Offices','Infirmary','Playhouse','Market','Hotel','Kettle side street','Foundry side street','Orchard side street','Toll End side street']
for i,label in enumerate(names):
    f='Hall%02d.png'%i
    path=next(p for p in user.rglob(f) if p.stat().st_mtime>=start-1)
    with Image.open(path) as im:
        assert im.size==(1600,900) and ImageStat.Stat(im.convert('L')).stddev[0]>8,label
    shutil.copyfile(path,out/f)
(out/'City.json').write_text(json.dumps(dict(names=names,counts=data,walkers=routes),indent=2))
print('PASS 28 live views',out)
print('Infill range and total',min(int(r[4]) for r in data),max(int(r[4]) for r in data),sum(int(r[4]) for r in data))
