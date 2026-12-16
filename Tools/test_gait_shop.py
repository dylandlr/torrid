"""Exercise both actual shop doors, worker animation, counters, lift stops and exits."""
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
    args=[str(exe),str(root/'Torrid.uproject'),'-game','-NoAsyncShaderCompiling']
key='ReedGame' if game else 'ReedEditor'
key='GaitShop'
user=root/'Saved'/(key+'QA')
log=root/'Saved/Logs'/(key+'.log')
out=root/'Previews/Reeds' if game else user/'Proof'
out=root/'Previews/Gait/Shop'
out.mkdir(exist_ok=True,parents=True)
args+=['-AshStairs','-WideCity','-ReedCheck','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
       '-ResX=1600','-ResY=900','-ForceRes','-unattended','-NoSound','-NoSplash','-NoP4','-NoLiveCoding',
       '-UserDir='+str(user),'-Abslog='+str(log)]
start=time.time()
subprocess.run(args,cwd=Path(args[0]).parent,check=True,timeout=390,creationflags=subprocess.CREATE_NO_WINDOW)
txt=log.read_text(errors='replace')
for line in txt.splitlines():
    if 'REEDS ' in line or 'Error:' in line:print(line[:220])
assert 'EXCHANGE spoken 1' in txt and txt.count('LOOM fitted ')>=5
assert 'REEDS PASS' in txt and 'REEDS check failed' not in txt
assert 'Failed to compile Material' not in txt and 'Fatal error' not in txt
for item in ['Orr_V2','Reeds_V2','Scale','Token','Bench','Phial']:
    assert 'TORRID NATIVE SM_'+item+' ' in txt,item
assert txt.count('REEDS playing')>=5
names='Orr Reeds Exchange Nib Token Workshop Sedge Sef Phial Return Gallery Assay Pipes Linen Dorm Tank'.split()
for i,name in enumerate(names):
    f='Reed%02d.png'%i
    path=next(p for p in user.rglob(f) if p.stat().st_mtime>=start-1)
    with Image.open(path) as im:
        assert im.size==(1600,900) and ImageStat.Stat(im.convert('L')).stddev[0]>8,name
        # A lit gray checker can have excellent luminance contrast. Require both
        # the enamel/scarf hue and the warm highlights in their respective shots.
        if name in ('Nib','Token','Phial','Sedge','Sef','Exchange','Workshop'):
            import numpy as np
            rgb=np.array(im.convert('RGB').crop((560,190,1040,720)),dtype=np.int16)
            r,g,b=rgb.transpose(2,0,1)
            cool=np.mean((g-r>15)&(b-r>10))
            warm=np.mean((r-g>22)&(r-b>45))
            assert cool>.03 and warm>.075,(name,cool,warm,'check for fallback material')
    shutil.copyfile(path,out/(name+'.png'))
print('16 fresh frames in',out)
