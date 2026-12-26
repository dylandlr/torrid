"""Film the crosshairs in the gun test, in first person and in the real game, 1080p at 60 frames a second. Needs the steam guns (PR 24).

python Tools/sight_film.py lacquer tour --more=-SightTour=1.6     The Last Drop, Still Water and Mended by turns
python Tools/sight_film.py capstan water --more=-Sight=Water
Writes Saved/SightFilm/<name>/ with the frames, the log and film.mp4. An existing folder is never overwritten."""
from pathlib import Path
import argparse,os,re,shutil,subprocess
from movies import executable
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('kind',choices=('lacquer','capstan'));p.add_argument('name')
p.add_argument('--more',default='',help='further game switches, separated by commas')
p.add_argument('--size',default='1920x1080')
p.add_argument('--cache',default=str(R/'Saved/HandPreviewCache'),help='folder for compiled shaders')
a=p.parse_args()
assert shutil.disk_usage(R).free>40*1024**3,'Less than 40 GB free'
dest=R/'Saved'/'SightFilm'/a.name;dest.mkdir(parents=True);log=dest/'Torrid.log';w,h=a.size.split('x')
look=re.search(r'set "LOOK=(.*)"',(R/'Tools'/'Play OakumMotion.cmd').read_text()).group(1).split()
look=[x for x in look if not x.lower().startswith(('-resx=','-resy=')) and x not in ('-OakumMotion','-AshStairs')]
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
# The switches of Tools/third_film.py, without the third person.
cmd=[str(ue),str(R/'Torrid.uproject'),'-game',*look,'-TideTest=Bell','-LacquerShots','-JpgFrames',*(['-Capstan'] if a.kind=='capstan' else []),
     '-benchmark','-fps=60','-ResX='+w,'-ResY='+h,'-ForceRes',
     '-RenderOffscreen','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoCrashDialog','-NoGamepad','-DisablePlugins=ModelContextProtocol,XInputDevice',
     '-asynctexturecompilation=0','-asyncskeletalmeshcompilation=0',
     '-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False,[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=7,[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=7',
     '-ini:Engine:[SystemSettings]:r.PSOPrecaching=0,[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192',
     '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+a.cache,
     '-UserDir='+str(dest),'-Abslog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100',*[x for x in a.more.split(',') if x]]
subprocess.run(cmd,cwd=R,check=True,timeout=1500,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
text=log.read_text(errors='replace')
for line in text.splitlines():
    if any(k in line for k in ('LACQUER SHOTS','TORRID GUN TEST','Error:','Ensure condition failed')):print(line[-200:])
frames=sorted(x for x in dest.rglob('*.jpg') if re.fullmatch(r'\d{3}\.jpg',x.name))
assert 'TORRID LACQUER SHOTS clip=' in text and len(frames)>500,len(frames)
subprocess.run([str(executable()),'-v','error','-nostdin','-framerate','60','-i',str(frames[0].parent/'%03d.jpg'),
    '-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-movflags','+faststart',str(dest/'film.mp4')],check=True)
print(dest/'film.mp4')
