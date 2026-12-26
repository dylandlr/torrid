"""Film the third-person view in the street, in the real game, at 60 frames a second, the walk and the blade at 30.

python Tools/third_film.py walk walk1                     look about, walk, run, sidestep, 14 s
python Tools/third_film.py blade blade1                   the blade put away and drawn, a walk, a run, 13 s
python Tools/third_film.py lacquer lacquer1               the gun test: aim, fire, reload, fire, swap, 9.5 s
python Tools/third_film.py capstan capstan1 --more=-GunWalk    the same on the move
python Tools/third_film.py lacquer side1 --more=-ThirdOrbit=90,-BareShots    from the body's right side
python Tools/third_film.py lacquer near1 --more=-ThirdOrbit=225,-ThirdNear=110    a close-up of both hands from the front left
Writes Saved/ThirdFilm/<name>/ with the frames, the log, film.mp4 and sheet.jpg. An existing folder is never overwritten.
The frames are JPG, a ninth of the disk space of PNG."""
from pathlib import Path
import argparse,os,re,shutil,subprocess
from movies import executable
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('kind',choices=('walk','blade','lacquer','capstan'));p.add_argument('name')
p.add_argument('--more',default='',help='further game switches, separated by commas')
p.add_argument('--cache',default=str(R/'Saved/HandPreviewCache'),help='folder for compiled shaders')
a=p.parse_args()
assert shutil.disk_usage(R).free>30*1024**3,'Less than 30 GB free'
dest=R/'Saved'/'ThirdFilm'/a.name;dest.mkdir(parents=True);log=dest/'Torrid.log'
look=re.search(r'set "LOOK=(.*)"',(R/'Tools'/'Play OakumMotion.cmd').read_text()).group(1).split()
look=[x for x in look if not x.lower().startswith(('-resx=','-resy=')) and x not in ('-OakumMotion','-AshStairs')]
walk=a.kind in ('walk','blade')
# The walk is about 20 m, and the street by the stop has a post after 7.
take=['-HandsFilm','-ViewWalk','-PaceStreet',*(['-ViewBlade'] if a.kind=='blade' else [])] if walk else ['-TideTest=Bell','-LacquerShots','-JpgFrames',*(['-Capstan'] if a.kind=='capstan' else [])]
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
cmd=[str(ue),str(R/'Torrid.uproject'),'-game',*look,'-ClockHelmet','-ThirdPerson',*take,'-benchmark','-fps=60','-ResX=1280','-ResY=720','-ForceRes',
     '-RenderOffscreen','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoCrashDialog','-NoGamepad','-DisablePlugins=ModelContextProtocol,XInputDevice',
     '-asynctexturecompilation=0','-asyncskeletalmeshcompilation=0',
     '-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False,[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=7,[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=7',
     '-ini:Engine:[SystemSettings]:r.PSOPrecaching=0,[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192',
     '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+a.cache,
     '-UserDir='+str(dest),'-Abslog='+str(log),'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100',*[x for x in a.more.split(',') if x]]
subprocess.run(cmd,cwd=R,check=True,timeout=1500,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
text=log.read_text(errors='replace')
for line in text.splitlines():
    if any(k in line for k in ('TORRID THIRD','VIEW WALK','PACEFILM street','LACQUER SHOTS','TORRID GUN TEST','Error:','Ensure condition failed')):print(line[-200:])
pattern,count,done=('Walk%04d.jpg',390 if a.kind=='blade' else 420,'VIEW WALK finished') if walk else ('%03d.jpg',640 if a.kind=='capstan' else 570,'TORRID LACQUER SHOTS clip=')
frames=sorted(x for x in dest.rglob('*.jpg') if re.fullmatch(r'Walk\d{4}\.jpg' if walk else r'\d{3}\.jpg',x.name))
assert done in text and len(frames)==count,(done in text,len(frames))
assert not walk or 'PACEFILM street found' in text,'No clear street: he would walk into something'
assert 'TORRID THIRD body fitted' in text or walk,'the body was never fitted, so this is not the third-person view'
source=['-framerate','30' if walk else '60','-i',str(frames[0].parent/pattern)]
def ffmpeg(*x):subprocess.run([str(executable()),'-v','error','-nostdin',*source,*x],check=True)
ffmpeg('-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-movflags','+faststart',str(dest/'film.mp4'))
step=count//24
ffmpeg('-vf',f'select=not(mod(n\\,{step})),scale=480:-1,tile=6x4','-frames:v','1','-q:v','3',str(dest/'sheet.jpg'))
print(dest/'film.mp4')
