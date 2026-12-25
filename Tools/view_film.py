"""Film the first-person walk in the street, in the real game, 14 s, 30 frames a second.

python Tools/view_film.py new
python Tools/view_film.py old --more=-LegacyView
Writes Saved/ViewFilm/<name>/ with the frames, the log and walk.mp4. An existing folder is never overwritten."""
from pathlib import Path
import argparse,os,re,shutil,subprocess
from movies import executable
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('name');p.add_argument('--more',default='',help='further game switches, separated by commas');p.add_argument('--idle',action='store_true',help='22 s of standing still and a few steps');p.add_argument('--sleeve',action='store_true',help='10 s of the left arm carried out to show its elbow and upper sleeve');p.add_argument('--wrist',action='store_true',help='9 s of the left wrist close to the eye, then the inside of the forearm with its straps, 2560 by 1440');p.add_argument('--blade',action='store_true',help='13 s of the blade: away, out, walk, run and the seed');p.add_argument('--calm',action='store_true',help='27 s without the blade: standing, running and walking, ahead and straight down');p.add_argument('--hud',action='store_true',help='with the crosshair and the rest of the display on');p.add_argument('--png',action='store_true',help='frames without loss, nine times the size');p.add_argument('--stairs',action='store_true',help='start at the Ash stairs')
a=p.parse_args()
assert shutil.disk_usage(R).free>30*1024**3,'Less than 30 GB free'
dest=R/'Saved'/'ViewFilm'/a.name;dest.mkdir(parents=True);log=dest/'Torrid.log'
look=re.search(r'set "LOOK=(.*)"',(R/'Tools'/'Play OakumMotion.cmd').read_text()).group(1).split()
look=[x for x in look if not x.lower().startswith(('-resx=','-resy=')) and (a.stairs or x!='-AshStairs')]
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
cmd=[str(ue),str(R/'Torrid.uproject'),'-game',*look,'-HandsFilm','-ViewWalk','-benchmark','-fps=60',*(['-ResX=2560','-ResY=1440'] if a.wrist else ['-ResX=1280','-ResY=720']),'-ForceRes',
     '-RenderOffscreen','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoCrashDialog','-NoGamepad','-DisablePlugins=ModelContextProtocol,XInputDevice',
     '-asynctexturecompilation=0','-asyncskeletalmeshcompilation=0',
     '-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False,[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=7,[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=7',
     '-ini:Engine:[SystemSettings]:r.PSOPrecaching=0,[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192',
     '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache'),
     '-UserDir='+str(dest),'-Abslog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100',*(['-ViewIdle'] if a.idle else []),*(['-ViewSleeve'] if a.sleeve else []),*(['-ViewWrist'] if a.wrist else []),*(['-ViewBlade'] if a.blade else []),*(['-ViewCalm'] if a.calm else []),*(['-ViewHud'] if a.hud else []),*(['-PngFrames'] if a.png else []),*[x for x in a.more.split(',') if x]]
subprocess.run(cmd,cwd=R,check=True,timeout=1500,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
text=log.read_text(errors='replace')
for line in text.splitlines():
    if any(k in line for k in ('VIEW WALK','VIEW HANDS','VIEW BLADE','Error:','Ensure condition failed')):print(line[-200:])
kind='png' if a.png else 'jpg';frames=sorted(dest.rglob('Walk*.'+kind))
assert 'VIEW WALK finished' in text and len(frames)==(390 if a.blade else 270 if a.wrist else 300 if a.sleeve else 810 if a.idle or a.calm else 420),len(frames)
subprocess.run([str(executable()),'-v','error','-nostdin','-framerate','30','-i',str(frames[0].parent/('Walk%04d.'+kind)),*([] if a.png else ['-vf','scale=in_range=full:out_range=tv']),'-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-movflags','+faststart',str(dest/'walk.mp4')],check=True)
print(dest/'walk.mp4')
