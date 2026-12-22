"""Run and re-evaluate the local Oakum leather tests in the actual Torrid player."""
from pathlib import Path
from datetime import datetime
import argparse, json, hashlib, os, sys, re, subprocess
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
DEST=PROJECT/'Saved'/'OakumMotion'

def run_game(tag,preset,rate,width,fit,realtime=False):
 # Keep the user's normal save/settings slot and screenshots untouched.
 dest=DEST/tag
 user=dest/'Game';user.mkdir(exist_ok=False,parents=True)
 log=dest/'Torrid.log'
 binary=Path(os.getenv('UE_ROOT','C:/Program Files/Epic Games/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
 launcher=PROJECT/'Tools'/'Play OakumMotion.cmd'
 options=re.search(r'set "LOOK=(.*)"',launcher.read_text()).group(1)
 keys=[x for x in options.split() if not x.lower().startswith(('-resx=','-resy='))]
 cmd=[str(binary),str(PROJECT/'Torrid.uproject'),'-game',*keys,
      '-RiggerFilm','-OakumCheck','-OakumGeometry','-usefixedtimestep','-fps='+str(rate),
      '-NoGamepad','-DisablePlugins=ModelContextProtocol,XInputDevice','-RenderOffscreen',
      '-ini:EditorPerProjectUserSettings:[/Script/ModelContextProtocol.ModelContextProtocolSettings]:bAutoStartServer=False',
      '-ResX='+str(width),'-ResY='+str(width*9//16),'-ForceRes','-Unattended','-NoSound',
      '-NoSplash','-NoLiveCoding','-NoP4','-NoCrashDialog','-UserDir='+str(user),
      '-Abslog='+str(log),'-NoAnalytics','-NoLogTimes','-asynctexturecompilation=0',
      '-asyncskeletalmeshcompilation=0',
      '-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False,[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=7,[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=7',
      '-ini:Engine:[SystemSettings]:r.PSOPrecaching=0,[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192',
      '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(PROJECT/'Saved/HandPreviewCache'),
      '-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
 if realtime:
  cmd.remove('-usefixedtimestep')
  cmd.remove('-fps='+str(rate))
  cmd[-1]+=',t.MaxFPS '+str(rate)
 if preset!='expressions':cmd.append('-Oakum'+preset.capitalize())
 if fit!='cycle':cmd.append('-OakumFit='+fit)
 print('Running',tag,'up to' if realtime else 'at',rate,'fps. Log',log,flush=True)
 subprocess.run(cmd,check=True,cwd=PROJECT,timeout=7200,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 return dest

def check(path):
 import stream
 s=(path/'Torrid.log').read_text(errors='replace')
 match=re.search(r'OAKUM complete (\d+) steps (\d+) projected (\d+)',s)
 if not match or 'OAKUM live ready' not in s:raise ValueError('The player did not finish the run')
 errors=[x[:230] for x in s.splitlines() if any(q in x for q in ('Error:','Ensure condition failed','OAKUM missing ','Failed to compile Material','missing usage flag','Failed to load /Game/Workshop/Player/','OAKUM CPU data unavailable'))]
 if errors:raise ValueError(errors[:4])
 stream.F=path.parent
 fixed=re.search(r'OAKUM fit (\d+)',s)
 stream.check_streams(path,int(match[1]),int(fixed[1]) if fixed else None)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--run',choices=['stress','sweep','tour','expressions'],default='stress')
 p.add_argument('--fit',choices=['cycle','vesper','helmet','bare'],default='cycle',help='Keep the outfit fixed or test transitions')
 p.add_argument('--realtime',action='store_true',help='Use actual game frame intervals and set the frame-rate cap with --rate')
 p.add_argument('--rate',type=int,default=30,choices=range(12,121),metavar='12..120')
 p.add_argument('--width',type=int,default=1152,choices=[960,1152,1280,1920])
 p.add_argument('--inspect',type=Path,help='Existing run directory with its own Saved/Oakum mesh data')
 args=p.parse_args()
 if not __debug__:p.error('Run without -O so geometry assertions remain enabled')
 if not args.inspect:
  tag=datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+args.run+'-'+args.fit
  dest=run_game(tag+('-live' if args.realtime else ''),args.run,args.rate,args.width,args.fit,args.realtime)
 else:dest=args.inspect.resolve()
 check(dest)
