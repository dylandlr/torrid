"""Capture every worker's full cycle with the staged game and encode the ungraded frames."""
from pathlib import Path
from movies import executable
import time,subprocess
from PIL import Image,ImageStat,ImageChops
root=Path(__file__).resolve().parents[1]
exe=root/'Builds/AshStairs/Windows/Torrid.exe'
user=root/'Saved/ReedMotion'
log=root/'Saved/Logs/ReedMotion.log'
dst=root/'Previews/Reeds/Keepers.mp4'
dst.parent.mkdir(exist_ok=True,parents=True)
start=time.time()
args=[str(exe),'-AshStairs','-WideCity','-ReedCheck','-ReedMotion','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
       '-ResX=1600','-ResY=900','-ForceRes','-unattended','-NoSound','-NoSplash','-NoP4','-NoLiveCoding',
       '-UserDir='+str(user),'-Abslog='+str(log)]
subprocess.run(args,cwd=exe.parent,check=True,timeout=330,creationflags=subprocess.CREATE_NO_WINDOW)
assert 'REEDS PASS' in log.read_text(errors='replace')
folder=next(p.parent for p in user.rglob('Keeper0000.png') if p.stat().st_mtime>start-1)
def frame(i):return folder/('Keeper%04d.png'%i)
assert all(frame(i).stat().st_mtime>start-1 for i in range(432))
for n,length in [(0,96),(96,144),(240,192)]:
    ims=[Image.open(frame(i)).convert('RGB') for i in (n+5,n+length//2)]
    delta=ImageStat.Stat(ImageChops.difference(*ims)).mean
    print(n,delta)
    assert sum(delta)>1.5
subprocess.run([str(executable()),'-nostdin','-v','error','-y','-framerate','24','-i',str(folder/'Keeper%04d.png'),
    '-frames:v','432','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(dst)],check=True)
print(dst,dst.stat().st_size)
