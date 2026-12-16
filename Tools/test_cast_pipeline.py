"""Run the eight resident cameras in the packaged game. Optionally capture a full take."""
from pathlib import Path
import json, argparse, subprocess, shutil, time, re, os
from PIL import Image, ImageChops, ImageStat
from movies import executable
from test_service import check

ROOT=Path(__file__).resolve().parents[1]
def cameras(residents):
    return [n+k for n in residents for k in ('Game','Turn','Lids','Counter')]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--standalone',type=Path,default=ROOT/'Builds/Cast/Windows')
    p.add_argument('--film',action='store_true')
    p.add_argument('--publish',action='store_true')
    p.add_argument('--editor',action='store_true',help='Compare editor gameplay with the eight published Windows views')
    p.add_argument('--resident',help='Audition one imported ID at Nine Reeds, separate from story captures')
    opts=p.parse_args()
    names=cameras(('Sef','Mara'))
    if opts.resident:
        check(re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,39}',opts.resident) and not opts.film,'Use a valid asset ID for stills')
        folder=ROOT/'Art/Cast'
        role=json.loads((folder/'Roles.json').read_text(encoding='utf-8-sig'))[opts.resident]
        source=json.loads((folder/opts.resident/'Bind.json').read_text())
        eyes=source['height_cm']-role['eyes']/20.-.8
        names=cameras((opts.resident,))
    if opts.editor:check(not opts.publish and not opts.film,'Editor is a still comparison only')
    stage=opts.standalone.resolve()
    task='CastFilm' if opts.film else 'CastReview'
    if opts.editor:task='CastEditorProof'
    if opts.resident:task+='_'+opts.resident
    folder=ROOT/'Saved'/task
    folder.mkdir(exist_ok=True,parents=True)
    log=ROOT/'Saved/Logs'/(task+'.log')
    out=ROOT/'Previews/Cast'
    if opts.resident:out=out/'Auditions'/opts.resident
    out.mkdir(exist_ok=True,parents=True)
    args=[str(stage/'Torrid.exe'),'-AshStairs','-WideCity','-CastCheck','-usefixedtimestep','-fps=24',
        '-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed','-ResX=1920','-ResY=1080','-ForceRes',
        '-unattended','-NoSound','-NoSplash','-NoP4','-NoLiveCoding',f'-UserDir={folder}',f'-Abslog={log}']
    if opts.editor:
        ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
        args=[str(ue),str(ROOT/'Torrid.uproject'),'-game']+args[1:]
        stage=ROOT
    if opts.resident:args += ['-CastResident='+opts.resident,f'-CastEyes={eyes:.3f}','-CastBlink='+str(role['blinks'][0])]
    if opts.film:args.append('-CastFilm')
    start=time.time()
    flags=dict(check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    subprocess.run(args,cwd=stage,timeout=540,**flags)
    txt=log.read_text(errors='replace')
    bad=[l for l in txt.splitlines() if any(t in l for t in ['Fatal error','Ensure condition failed',': Error:','Failed to compile Material'])]
    check(not bad,bad[:4])
    total=381 if opts.film else len(names)
    check(f'CAST reviewed {total} shots' in txt,'no completion')
    files={q.name:q for q in folder.rglob('Cast????.png') if q.stat().st_mtime>start-1}
    check(len(files)==total,len(files))
    seen=[];drifts={}
    for i,n in enumerate(['Sef','Mara'] if opts.film else names):
        count=(207 if not i else 174) if opts.film else 1
        start_index=i*207 if opts.film else i
        first=None
        for j in sorted({0,count//2,count-1}):
            src=files[f'Cast{start_index+j:04}.png']
            with Image.open(src) as im:
                check(im.size==(1920,1080),im.size)
                small=im.convert('L').resize((384,216))
                check(ImageStat.Stat(small).stddev[0]>6.,('blank',n))
                if first is None:first=small
                else:check(ImageStat.Stat(ImageChops.difference(first,small)).mean[0]>1.,('no motion',n))
                if j==count//2:
                    for prev in (seen if not n.endswith('Lids') else []):check(ImageStat.Stat(ImageChops.difference(prev,small)).mean[0]>2.,('duplicate',n))
                    if n.endswith('Lids'):
                        centre=(142,54,242,158)
                        gap=ImageStat.Stat(ImageChops.difference(small.crop(centre),seen[-2].crop(centre))).mean[0]
                        check(1.<gap<48.,(n,'missing portrait or frozen face',gap))
                    seen.append(small)
                    if opts.editor:
                        with Image.open(out/(n+'.png')) as game:
                            crop=(360,180,1560,900)
                            diff=ImageChops.difference(im.convert('RGB').crop(crop),game.convert('RGB').crop(crop))
                            drift=sum(ImageStat.Stat(diff).mean)/3
                            drifts[n]=round(drift,4)
                            print('Editor vs Windows, centre 1200x720 RGB MAE',n,round(drift,3),flush=True)
                            check(drift<8.,(n,'lighting or alignment changed',drift))
                    if opts.publish and not opts.film:shutil.copyfile(src,out/(n+'.png'))
        print('PASS',n,flush=True)
    if drifts:(out/'Parity.json').write_text(json.dumps(drifts,indent=2))
    if opts.film:
        ff=str(executable())
        dest=folder/'Cast.mp4'
        cues=['-i',str(ROOT/'Content/AudioSource/VO_sef.wav'),'-i',str(ROOT/'Content/AudioSource/VO_mara.wav')]
        mix='[1:a]aresample=48000,apad,atrim=end_sample=414000[first];[2:a]aresample=48000,apad,atrim=end_sample=348000[last];[first][last]concat=n=2:v=0:a=1[a]'
        subprocess.run([ff,'-v','error','-xerror','-y','-framerate','24','-i',str(src.parent/'Cast%04d.png'),*cues,
            '-filter_complex',mix,'-map','0:v','-map','[a]','-t','15.875','-c:a','aac','-b:a','192k','-c:v','libx264',
            '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],timeout=300,**flags)
        decoded=subprocess.run([ff,'-v','error','-xerror','-i',str(dest),'-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-'],capture_output=True,timeout=120,**flags)
        check(b'frame=381' in decoded.stdout and b'progress=end' in decoded.stdout,'Short film')
        if opts.publish:shutil.copyfile(dest,out/'Cast.mp4')
        print('PASS 381 frames, 24 fps, AAC')
if __name__=='__main__':main()
