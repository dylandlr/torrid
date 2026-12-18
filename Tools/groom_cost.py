"""Frame-time cost of a strand groom: editor -game runs of a Bistre head with and without the groom.
python Tools/groom_cost.py [Brine] -> Saved/AAA/GroomCost_<Ed>.json
Reads the RIGGER cost ledger (every 6th frame: view, groom, game/render/GPU ms) from PlayerRigger.inl and
reports medians per camera view (3 portrait, 0 street). Real time, no fixed step, so the ms are honest."""
import os,re,sys,json,statistics,subprocess,time
from pathlib import Path
R=Path(__file__).resolve().parents[1]
argv=[a for a in sys.argv[1:] if not a.startswith('--')];PACKAGED='--packaged' in sys.argv
ed=(argv or ['Brine'])[0]
ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
STAGE=R/'Builds/Rigger/Windows'
def run(groom):
    tag=f'GroomCost{"Pkg" if PACKAGED else ""}_{ed}_{"on" if groom else "off"}'
    user=R/'Saved/Studio'/tag;user.mkdir(parents=True,exist_ok=True);log=user/'Run.log'
    head=[str(STAGE/'Torrid.exe')] if PACKAGED else [str(ue),str(R/'Torrid.uproject'),'-game']
    args=[*head,'-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm',f'-RiggerEdition={ed}',
          '-Weave','-Iris','-Livery','-Ochre','-Bistre','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-NoSteam',
          '-NoScreenMessages','-RenderOffscreen','-windowed','-ResX=1920','-ResY=1080','-ForceRes','-Unattended','-NoSound','-NoSplash',
          '-NoLiveCoding','-NoP4',f'-UserDir={user}',f'-Abslog={log}','-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
    if not groom:args.append('-NoGroom')
    t=time.time();subprocess.run(args,cwd=STAGE if PACKAGED else R,timeout=600,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    txt=log.read_text(errors='replace')
    bad=[l[:200] for l in txt.splitlines() if any(k in l for k in ('Fatal error','Assertion failed','Ensure condition failed'))]
    assert not bad,bad[:3]
    rows=[tuple(map(float,m)) for m in re.findall(r'RIGGER cost (-?\d+) view (\d+) groom (\d) game ([\d.]+) render ([\d.]+) gpu ([\d.]+)',txt)]
    bound=re.findall(r'GROOM bound (\S+) groups (\d+)',txt)
    assert bool(bound)==groom,(groom,bound)
    out={}
    for v in sorted({int(r[1]) for r in rows}):
        sel=[r for r in rows if int(r[1])==v and r[0]>40]
        if len(sel)<5:continue
        out[str(v)]=dict(samples=len(sel),game_ms=round(statistics.median(r[3] for r in sel),2),
                         render_ms=round(statistics.median(r[4] for r in sel),2),gpu_ms=round(statistics.median(r[5] for r in sel),2))
    return dict(views=out,bound=bound,seconds=round(time.time()-t),log=str(log.relative_to(R)))
res={'with':run(True),'without':run(False)}
for v in res['with']['views']:
    if v in res['without']['views']:
        a,b=res['with']['views'][v],res['without']['views'][v]
        res.setdefault('delta',{})[v]={k:round(a[k]-b[k],2) for k in ('game_ms','render_ms','gpu_ms')}
p=R/'Saved/AAA'/f'GroomCost{"Street" if PACKAGED else ""}_{ed}.json';p.write_text(json.dumps(res,indent=2))
print('GROOM_COST',json.dumps({k:res[k] for k in ('delta',) if k in res}),json.dumps({k:res[k]['views'] for k in ('with','without')}))
