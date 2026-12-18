"""Groom frame cost in the packaged Rigger build: Bell film in real time with csvprofile, with and without -NoGroom.
python Tools/groom_cost_packaged.py [Brine] -> Saved/AAA/GroomCostPackaged_<Ed>.json
Close-up = Bell portrait camera (view 3), street = view 0 frames of the same film. Medians of FrameTime and GPUTime
over frames at least 12 frames away from screenshot readbacks; csv row = Bell frame + 80 (ExecCmds start)."""
import csv,json,math,os,re,statistics,subprocess,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[1];ed=(sys.argv[1:] or ['Brine'])[0]
STAGE=R/'Builds/Rigger/Windows';EXE=STAGE/'Torrid.exe';TOTAL=520   # the Bell film ends at engine frame 638
SHOTS=[1,12,29,35,60,75,146,173,265,280,302,427,499,540]
def run(groom):
    folder=Path(tempfile.mkdtemp(dir=R/'Saved',prefix=f'GroomCostPkg_{ed}_{"on" if groom else "off"}_'));log=folder/'Run.log'
    flags=['-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm',f'-RiggerEdition={ed}','-Weave','-BellFilm','-LoomReview','-Iris','-Livery','-Ochre','-Bistre',
           '-RenderOffscreen','-Unattended','-NoSplash','-NoGamepad','-DisablePlugins=XInputDevice','-NoSound','-windowed','-ResX=1920','-ResY=1080','-ForceRes',
           f'-UserDir={folder}',f'-Abslog={log}','-csvNoProcessingThread',f'-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100,csvprofile frames={TOTAL}']
    if not groom:flags.append('-NoGroom')
    subprocess.run([str(EXE),*flags],cwd=STAGE,timeout=600,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    t=log.read_text(encoding='utf-8',errors='replace')
    assert 'BELL complete' in t and 'Capture Ended. Writing CSV' in t,'run incomplete'
    assert ('GROOM bound' in t)==groom
    view={int(f):int(v) for f,v in re.findall(r'BELL frame (\d+) view (\d+)',t)}
    rows=list(csv.DictReader(next(folder.rglob('*.csv')).open(encoding='utf-8-sig',errors='replace',newline='')))
    out={}
    for name,want in (('closeup',3),('street',0)):
        idx=[f for f,v in view.items() if v==want and min(abs(f-s) for s in SHOTS)>12 and f>20 and f+80<len(rows)]
        sel=[rows[f+80] for f in idx]
        if len(sel)<10:out[name]=dict(frames=len(sel));continue
        ft=sorted(float(x['FrameTime']) for x in sel)
        out[name]=dict(frames=len(sel),median_frame_ms=round(statistics.median(ft),3),p95_ms=ft[math.ceil(.95*len(ft))-1],
                       median_gpu_ms=round(statistics.median(float(x['GPUTime']) for x in sel),3))
    return dict(views=out,log=str(log.relative_to(R)))
res={'with':run(True),'without':run(False)}
res['delta']={k:{m:round(res['with']['views'][k][m]-res['without']['views'][k][m],3) for m in ('median_frame_ms','median_gpu_ms')}
              for k in ('closeup','street') if 'median_gpu_ms' in res['with']['views'][k] and 'median_gpu_ms' in res['without']['views'][k]}
(R/'Saved/AAA'/f'GroomCostPackaged_{ed}.json').write_text(json.dumps(res,indent=2))
print('GROOM_COST_PACKAGED',json.dumps(res))
