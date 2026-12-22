"""One groom-visibility attempt: Bell portrait film with the Bistre head, ribbons hidden, extra flags as given.
python Tools/groom_check.py <Ed> <tag> [flags...]  -> Previews/Bistre/Unreal/GroomCheck_<Ed>_<tag>.png and the GROOM log lines."""
import os,sys,subprocess,shutil,re
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1];ed,tag,extra=sys.argv[1],sys.argv[2],sys.argv[3:]
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
user=R/'Saved/Studio'/f'GroomCheck_{ed}_{tag}';shutil.rmtree(user,ignore_errors=True);user.mkdir(parents=True);log=user/'Run.log'
args=[str(ue),str(R/'Torrid.uproject'),'-game','-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm',f'-RiggerEdition={ed}','-Weave','-BellFilm','-LoomReview','-Iris','-Livery','-Ochre','-Bistre','-GroomOnly',*extra,
      '-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
      '-ResX=1600','-ResY=900','-ForceRes','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4',f'-UserDir={user}',f'-Abslog={log}','-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
subprocess.run(args,cwd=R,timeout=1800,creationflags=subprocess.CREATE_NO_WINDOW)
t=log.read_text(errors='replace')
for l in t.splitlines():
    if 'GROOM ' in l or re.search(r'(HairStrands|Groom|SkinCache).*(Warning|Error)',l):print(l[l.find('Log'):][:400])
p=next(user.rglob('Bell0146.png'),None)
if p:
    out=R/'Previews/Bistre/Unreal'/f'GroomCheck_{ed}_{tag}.png';Image.open(p).crop((350,20,950,470)).save(out);print('STILL',out.name)
print('COMPLETE','BELL complete' in t)
