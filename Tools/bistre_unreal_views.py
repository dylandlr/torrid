"""Matched Unreal portrait stills: Ochre head vs Bistre head + groom for one edition, from the Bell film.
python Tools/bistre_unreal_views.py Marl -> Previews/Bistre/Unreal/<Ed>_<frame>_{Ochre,Bistre}.png"""
import os,sys,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];ed=(sys.argv[1:] or ['Marl'])[0]
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
OUT=R/'Previews/Bistre/Unreal';OUT.mkdir(parents=True,exist_ok=True)
for label,flags in (('Ochre',['-Ochre']),('Bistre',['-Ochre','-Bistre'])):
    user=R/'Saved/Studio'/f'BistreViews_{ed}_{label}'
    if user.exists():shutil.rmtree(user)
    user.mkdir(parents=True);log=user/'Run.log'
    args=[str(ue),str(R/'Torrid.uproject'),'-game','-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm',f'-RiggerEdition={ed}','-Weave','-BellFilm','-Iris','-Livery',*flags,
          '-usefixedtimestep','-fps=24','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
          '-ResX=1600','-ResY=900','-ForceRes','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4',f'-UserDir={user}',f'-Abslog={log}',
          '-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
    subprocess.run(args,cwd=R,timeout=900,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    txt=log.read_text(errors='replace');assert 'BELL complete' in txt,label
    assert ('GROOM bound' in txt)==(label=='Bistre'),label
    shots=sorted(user.rglob('Bell????.png'))
    for p in shots:shutil.copy(p,OUT/f'{ed}_{p.stem[4:]}_{label}.png')
    print('VIEWS',label,len(shots),flush=True)
