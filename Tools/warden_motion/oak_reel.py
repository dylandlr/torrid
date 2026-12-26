"""Run the existing Oakum controller test with isolated saves and an eye-level lens.
Example: python -B Tools/warden_motion/oak_reel.py Comb01 OakComb --film
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'Saved/WardenDetail'
ENGINE = Path(os.getenv('UE_ROOT', 'C:/Program Files/Epic Games/UE_5.9'))/'Engine/Binaries/Win64'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('take')
parser.add_argument('groom')
parser.add_argument('--size',type=int,default=960)
parser.add_argument('--film',action='store_true')
parser.add_argument('--quick',action='store_true')
parser.add_argument('--gust',action='store_true')
parser.add_argument('--still',action='store_true')
parser.add_argument('--wide',action='store_true')
parser.add_argument('--pigment',type=float)
parser.add_argument('--bend',type=float)
args=parser.parse_args()
assert re.fullmatch('[A-Za-z0-9_]+',args.take) and 640<=args.size<=4096
assert args.groom=='Original' or re.fullmatch(r'Oak[A-Za-z0-9]{1,21}',args.groom)
out=OUT/args.take
user=out/'Game'
user.mkdir(parents=True, exist_ok=False)
log=out/'Torrid.log'
flags=['-game','-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm','-Weave','-Loom','-Silk',
       '-RiggerEdition=OakumLeather','-OakumCheck','-OakumMotion','-usefixedtimestep','-fps=24',
       '-NoGamepad','-DisablePlugins=ModelContextProtocol,XInputDevice','-NoSteam','-NoScreenMessages',
       '-RenderOffscreen','-windowed','-ResX='+str(args.size),'-ResY='+str(args.size),'-ForceRes',
       '-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4','-NoCrashDialog','-UserDir='+str(user),
       '-Abslog='+str(log),'-NoAnalytics','-NoLogTimes','-asynctexturecompilation=0','-asyncskeletalmeshcompilation=0',
       '-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False,[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=8,[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=8',
       '-ini:Engine:[SystemSettings]:r.PSOPrecaching=0,[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192',
       '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(ROOT/'Saved/HandPreviewCache'),
       '-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100','-LogCmds=LogMaterial Verbose']
flags.append('-WardenNoGroom' if args.groom=='Original' else '-WardenGroom='+args.groom)
for condition,flag in ((args.film,'OakumFilm'),(args.quick,'OakumQuick'),(args.gust,'WardenWindTest'),
                       (args.still,'WardenStillLocks'),(not args.still and args.groom!='Original','WardenSimLocks'),
                       (not args.wide,'LoomLoupe')):
    if condition:
        flags.append('-'+flag)
for value,param in ((args.pigment,'Pigment'),(args.bend,'Bend')):
    if value is not None:
        flags.append('-Warden'+param+'='+str(value))

result=subprocess.run([str(ENGINE/'UnrealEditor.exe'),str(ROOT/'Torrid.uproject'),*flags],cwd=ROOT,
                      creationflags=subprocess.CREATE_NO_WINDOW,timeout=7200)
s=log.read_text(errors='replace')
pictures=sorted(user.rglob('Motion????.png'))
frames=85 if args.quick else 360
events=[x for x in s.splitlines() if 'WARDEN ' in x or 'OAKUM complete' in x]
issues=[x[:320] for x in s.splitlines() if any(t in x for t in
        ('Error:','Fatal error','Ensure condition failed','Failed to compile Material','missing usage flag',
         'Failed to load /Game/Workshop/Player/','OAKUM CPU data unavailable','Failed to find object'))]
status=dict(exit=result.returncode,settings=vars(args),events=events,screens=len(pictures),
            poses=len(list(user.rglob('Pose????.dat'))),issues=issues[:24])
(out/'status.json').write_text(json.dumps(status,indent=2))
print(json.dumps(status,indent=2))
assert result.returncode==0 and f'OAKUM complete {frames} ' in s and status['poses']==frames
assert pictures and (not args.film or len(pictures)==frames)
if args.groom!='Original':
    assert f'WARDEN locks {args.groom} ' in s and 'shader M_FlowLocks' in s
    assert ' sim '+str(int(not args.still))+' bend ' in s
    if not args.still:
        assert any('solver ' in x and 'active 1' in x for x in events)
