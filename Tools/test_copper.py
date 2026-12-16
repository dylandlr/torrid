"""Run the six street and counter cameras in the packaged game. Optionally capture a full take."""
from pathlib import Path
import argparse, subprocess, shutil, time, re, os
from PIL import Image, ImageChops, ImageStat
from movies import executable
from test_service import check

ROOT=Path(__file__).resolve().parents[1]
names=('Frontage','Ornament','Font','Shop','Registry','Coach')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--standalone',type=Path,default=ROOT/'Builds/AshStairs/Windows')
    p.add_argument('--film',action='store_true')
    p.add_argument('--publish',action='store_true')
    p.add_argument('--editor',action='store_true',help='Compare editor gameplay with the six published Windows views')
    opts=p.parse_args()
    if opts.editor:check(not opts.publish and not opts.film,'Editor is a still comparison only')
    stage=opts.standalone.resolve()
    task='CopperFilm' if opts.film else 'CopperReview'
    if opts.editor:task='CopperEditorProof'
    folder=ROOT/'Saved'/task
    folder.mkdir(exist_ok=True,parents=True)
    log=ROOT/'Saved/Logs'/(task+'.log')
    out=ROOT/'Previews/Copper'
    out.mkdir(exist_ok=True,parents=True)
    args=[str(stage/'Torrid.exe'),'-AshStairs','-WideCity','-CopperCheck','-usefixedtimestep','-fps=24',
        '-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed','-ResX=1920','-ResY=1080','-ForceRes',
        '-unattended','-NoSound','-NoSplash','-NoP4','-NoLiveCoding',f'-UserDir={folder}',f'-Abslog={log}']
    if opts.editor:
        ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
        args=[str(ue),str(ROOT/'Torrid.uproject'),'-game']+args[1:]
        stage=ROOT
    if opts.film:args.append('-CopperFilm')
    start=time.time()
    flags=dict(check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    subprocess.run(args,cwd=stage,timeout=540,**flags)
    txt=log.read_text(errors='replace')
    bad=[l for l in txt.splitlines() if any(t in l for t in ['Fatal error','Ensure condition failed',': Error:','Failed to compile Material'])]
    check(not bad,bad[:4])
    check('VEY Copper passed 6 views' in txt,'no completion')
    count=72 if opts.film else 1
    files={q.name:q for q in folder.rglob('Copper????.png') if q.stat().st_mtime>start-1}
    check(len(files)==count*6,len(files))
    seen=[]
    for i,n in enumerate(names):
        first=None
        for j in sorted({0,count//2,count-1}):
            src=files[f'Copper{i*count+j:04}.png']
            with Image.open(src) as im:
                check(im.size==(1920,1080),im.size)
                small=im.convert('L').resize((384,216))
                check(ImageStat.Stat(small).stddev[0]>6.,('blank',n))
                if first is None:first=small
                else:check(ImageStat.Stat(ImageChops.difference(first,small)).mean[0]>1.,('no motion',n))
                if j==count//2:
                    for prev in seen:check(ImageStat.Stat(ImageChops.difference(prev,small)).mean[0]>2.,('duplicate',n))
                    seen.append(small)
                    if opts.editor:
                        with Image.open(out/(n+'.png')) as game:
                            crop=(360,180,1560,900)
                            diff=ImageChops.difference(im.convert('RGB').crop(crop),game.convert('RGB').crop(crop))
                            drift=sum(ImageStat.Stat(diff).mean)/3
                            print('Editor vs Windows, centre 1200x720 RGB MAE',n,round(drift,3),flush=True)
                            check(drift<8.,(n,'lighting or alignment changed',drift))
                    if opts.publish and not opts.film:shutil.copyfile(src,out/(n+'.png'))
        print('PASS',n,flush=True)
    if opts.film:
        ff=str(executable())
        dest=folder/'Copper.mp4'
        # Match game cues to the fixed step, independent of the recorder clock.
        cues=[];layers=[]
        for idx,(clip,ms,gain) in enumerate([('StreetSong',0,.56),('Quay',0,.37),('PortPiston',6140,.6),
            ('Lift',12050,.65),('PortWhistle',14970,.5)]+[('PortPiston',t,.62) for t in (15420,16130,16670,17150,17570)],1):
            cues+=['-i',str(ROOT/'Content/AudioSource'/(clip+'.wav'))]
            layers.append(f'[{idx}:a]volume={gain},adelay={ms}:all=1[s{idx}]')
        mix=';'.join(layers)+';'+''.join(f'[s{i+1}]' for i in range(len(layers)))+f'amix=inputs={len(layers)}:normalize=0,afade=t=in:d=0.4,afade=t=out:st=17:d=1,alimiter=limit=0.9[a]'
        subprocess.run([ff,'-v','error','-xerror','-y','-framerate','24','-i',str(src.parent/'Copper%04d.png'),*cues,
            '-filter_complex',mix,'-map','0:v','-map','[a]','-t','18','-c:a','aac','-b:a','192k','-c:v','libx264',
            '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],timeout=300,**flags)
        decoded=subprocess.run([ff,'-v','error','-xerror','-i',str(dest),'-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-'],capture_output=True,timeout=120,**flags)
        check(b'frame=432' in decoded.stdout and b'progress=end' in decoded.stdout,'Short film')
        if opts.publish:shutil.copyfile(dest,out/'Copper.mp4')
        print('PASS 432 frames, 24 fps, AAC')
if __name__=='__main__':main()
