"""Run two unmodified game cameras against the original head and isolated Blender fit."""
from pathlib import Path
import time
import sys,json,os,hashlib,subprocess,re,datetime
from PIL import Image
D=Path(__file__).resolve().parent
R=D.parents[2]
sys.path.insert(0,str(R/'Tools'))
import studio
UE=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
def sha(file):
    with open(file,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(ed,view,version):
    assert ed in ('Brine','Marl') and version in ('Original','Fit')
    assert view in ('Portrait','Loupe','Port','Starboard','Collar')
    root=R/'Saved/Ochre/Fit/Preview' if version=='Original' else D/'Preview'
    assert D==R/'Saved/Studio/Opal'
    mesh=Path('Content/Workshop/Player')/ed/'SK_Rigger_Ochre.uasset'
    if version=='Fit':
        report=json.loads((D/'Seal'/ed/'PreviewImport.json').read_text())
        assert report['sha256']==sha(D/'Seal'/ed/'SK_Rigger_Ochre.fbx')
        assert len(report['shapes'])==38 and sha(root/mesh)!=sha(R/mesh)
    trial=json.loads((D/'PearlInputs.json').read_text())['id']
    assert trial=='Pearl'
    user=D/trial/'Matched'/ed/(version+view)
    log=user/'Run.log'
    if '--read' not in sys.argv:
        user.mkdir(exist_ok=False,parents=True)
        flags=['-AshStairs','-WideCity','-HandsStudy','-Rigger','-RiggerFilm','-RiggerEdition='+ed,
               '-Weave','-BellFilm','-Iris','-Livery','-Loom','-Kohl','-Sable','-Enamel','-Silk','-Umber','-Wick',
               '-Glaze','-Patina','-Sienna','-Ochre','-LoomReview','-usefixedtimestep','-fps=24',
               '-ini:Engine:[SystemSettings]:r.PSOPrecaching=0','-NoGamepad','-DisablePlugins=XInputDevice','-NoSteam','-NoScreenMessages','-RenderOffscreen',
               '-windowed','-ResX=3840','-ResY=2160','-ForceRes','-Unattended','-NoSound','-NoSplash',
               '-NoP4','-NoLiveCoding','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False','-asynctexturecompilation=0','-asyncskeletalmeshcompilation=0','-UserDir='+str(user),'-Abslog='+str(log),
               '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache'),
               '-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
        if view in ('Loupe','Collar'):flags+=['-Loom'+view]
        if view in ('Port','Starboard'):flags+=['-SilkAngle='+('42' if view=='Port' else '-42')]
        print('Starting',user,flush=True)
        start=time.monotonic()
        label=ed+' / '+view+' / '+trial
        studio.job('Unreal',label,'Starting 4K capture')
        old=R/'Saved/Studio/Final/Matched'/ed/('Fit'+view)/'Saved/Screenshots'
        posted=set()
        if view=='Loupe':old=R/'Saved/Ochre/Fit/Matched'/ed/('Fit'+view)/'Saved/Screenshots'
        names={v:k for k,v in json.loads((R/'Previews/Ochre'/ed/(view+'.json')).read_text())['stills'].items()}
        def live():
            if log.exists():
                ids=re.findall('BELL frame ([0-9]+) view',log.read_text(encoding='utf-8',errors='replace'))
                if ids:studio.job('Unreal',label,'Frame '+str(len(ids))+' of 558 at 3840 × 2160','running',len(ids),558)
            for p in sorted((user/'Saved/Screenshots').glob('Bell*.png')):
                if p in posted:continue
                try:
                    with Image.open(p) as im:im.verify()
                except (SyntaxError,OSError):continue
                frame=int(p.stem[4:])
                tag=names.get(frame,'Frame '+str(frame))
                if tag in ('Quiet','Blink','Jaw','Round','Signal') or frame==1:
                    studio.event('Unreal',label+' / '+tag,'Unreal Engine 5.9 game capture. Select to compare with the previous fit.',p,'4K',old/p.name if (old/p.name).is_file() else None)
                posted.add(p)
        with subprocess.Popen([str(UE),str(root/'Torrid.uproject'),'-game',*flags],cwd=root,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            try:
                while proc.poll() is None:
                    if time.monotonic()-start>480:raise TimeoutError(label)
                    live();time.sleep(1.4)
                live()
                assert proc.returncode==0,proc.returncode
            finally:
                if proc.poll() is None:proc.kill()

    data=log.read_text(encoding='utf-8',errors='replace')
    bad=[x[:220] for x in data.splitlines() if any(e in x for e in (': Error:','Fatal error','Assertion failed','Ensure condition failed','Failed to compile Material','missing usage flag SkeletalMesh'))]
    assert not bad,bad[:5]
    for flag in ['TORRID ASH loaded AshRow.study 273166 triangles','TORRID ASH start X=-55.835 Y=-7.739','BELL complete','BELL shapes 38','RIGGER edition '+ed,'RIGGER fitted Ochre 64','RIGGER fitted PatinaThread 64','WICK window 84.0','r.DynamicRes.OperationMode = "0"','r.ScreenPercentage = "100"']:
        assert flag in data,flag
    poses=re.findall(r'BELL frame (\d+) view (\d+) fit (\d+) action (\d+) voice ([\d.-]+) jaw ([\d.-]+) blink ([\d.-]+)',data)
    assert [int(p[0]) for p in poses]==list(range(558))
    assert max(float(p[5]) for p in poses)>.5 and max(float(p[6]) for p in poses)==1.
    maps={}
    for num,slot,name,w,h,res,mips,srgb,fmt in re.findall(r'LOOM map (\d+) (\w+) (\w+) (\d+)x(\d+) mips (\d+)/(\d+) srgb (\d) format (\d+)',data):
        maps.setdefault(num,{})[name]=dict(slot=slot,w=int(w),h=int(h),resident=int(res),levels=int(mips),srgb=int(srgb),pixel_format=int(fmt))
    compare=json.loads((R/'Previews/Ochre'/ed/'PortraitTextures.json').read_text())
    assert set(compare)==set(maps),(maps.keys(),compare.keys())
    for t in compare:
        assert len(compare[t])==19
        for k,item in compare[t].items():
            assert maps[t][k]==item,(t,k,item,maps[t][k])
    shots={int(p.stem[4:]):p for p in user.rglob('Bell*.png')}
    assert len(shots)==14,list(shots)
    for path in shots.values():
        with Image.open(path) as im:
            assert im.size==(3840,2160)
            im.verify()
    # Fully resident texture data does not guarantee a compiled shader.
    # Compare actual character pixels to cooked output at the same simulation frame.
    import numpy as np
    refs={v:k for k,v in json.loads((R/'Previews/Ochre'/ed/(view+'.json')).read_text())['stills'].items() if k in ('Quiet','Blink','Jaw','Round','Signal')}
    checks={}
    for frame,key in refs.items():
        source=R/'Previews/Ochre'/ed/(view+key+'.png')
        if not source.is_file():continue
        with Image.open(source) as a,Image.open(shots[frame]) as b:
            box=(1200,720,2640,1520) if view!='Loupe' else (1100,840,2500,1240)
            x,y=[np.asarray(p.crop(box).convert('RGB'),dtype='f') for p in [a,b]]
            diff=float(np.abs(x-y).mean())
            checks[key]={'mean_abs_error':round(diff,4),'saturation':round(float(np.ptp(y,axis=2).mean()),3)}
            assert diff<10,(ed,key,diff)
            if frame==1 and view in ('Portrait','Loupe'):
                assert checks[key]['saturation']>20,checks
                for region in ([(1700,875,1810,974),(1990,875,2120,974)] if view=='Portrait' else [(1330,1030,1540,1160),(2150,1030,2360,1160)]):
                    q=[np.array(p.crop(region).convert('RGB'),dtype='f') for p in (a,b)]
                    assert np.mean(abs(q[0]-q[1]))<9,(region,np.mean(abs(q[0]-q[1])))
    assert 'GLAZE film 4 radiance 830.0' in data
    assert 'Quiet' in checks
    meta=json.loads((D/'PearlReceipt.json').read_text())
    assert meta['parameters']==json.loads((D/'PearlInputs.json').read_text())
    cwd=root/'Content/Workshop/Player'
    assert meta['materials']['window']==sha(cwd/'M_Glaze_Window.uasset')
    for key,val in meta['materials'][ed].items():
        assert val['after']==sha(cwd/ed/(key+'.uasset'))
    if view=='Portrait':
        # Verify the film in actual pixels in both eyes from the first frame.
        for f in (1,12,60,75):
            with Image.open(shots[f]) as im:
                count=[]
                for box in [(1630,870,1843,992),(1950,870,2163,992)]:
                    a=np.asarray(im.crop(box).convert('RGB'))
                    count.append(int((a.min(axis=2)>190).sum()))
                assert all(2<=q<150 for q in count),(ed,'glint',f,count)
                checks['glint'+str(f)]=count
    stats=dict(pixels=checks,character=ed,view=view,stage=version,frames=len(poses),registered=maps,mesh=sha(root/mesh),
               images={i:dict(file=str(p.relative_to(user)),sha256=sha(p)) for i,p in shots.items()})
    (user/'Study.json').write_text(json.dumps(stats,indent=2))
    studio.job('Unreal',ed+' / '+view,'14 stills verified at 4K','done',558,558)
    studio.event('Export',trial+' / '+ed+' / '+view+' verified','558 frames. 19 texture maps at each checkpoint. Blink and speech controls active.',user/'Study.json','Passed')
    print('Passed',ed,version,view,flush=True)
if __name__=='__main__':
    for name in [s for s in sys.argv[1:] if not s.startswith('--')]:
        try:run(*name.split('/'))
        except Exception as e:
            studio.job('Unreal',name,str(e)[:160],'failed')
            raise

