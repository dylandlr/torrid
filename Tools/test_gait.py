"""Run the seven architecture and movement cameras in the packaged game. Optionally capture a full take."""
from pathlib import Path
import json,argparse, subprocess, shutil, time, re, os
from PIL import Image, ImageChops, ImageStat
from movies import executable
from test_service import check

ROOT=Path(__file__).resolve().parents[1]
names=('Docks','Shops','Civic','Inside','Walk','Hurry','Speak')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--standalone',type=Path,default=ROOT/'Builds/Gait/Windows')
    p.add_argument('--film',action='store_true')
    p.add_argument('--publish',action='store_true')
    p.add_argument('--editor',action='store_true',help='Compare editor gameplay with the seven published Windows views')
    opts=p.parse_args()
    if opts.editor:check(not opts.publish and not opts.film,'Editor is a still comparison only')
    stage=opts.standalone.resolve()
    task='GaitFilm' if opts.film else 'GaitReview'
    if opts.editor:task='GaitEditorProof'
    folder=ROOT/'Saved'/task
    folder.mkdir(exist_ok=True,parents=True)
    log=ROOT/'Saved/Logs'/(task+'.log')
    out=ROOT/'Previews/Gait'
    out.mkdir(exist_ok=True,parents=True)
    args=[str(stage/'Torrid.exe'),'-AshStairs','-WideCity','-ExchangeCheck','-usefixedtimestep','-fps=24',
        '-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed','-ResX=1920','-ResY=1080','-ForceRes',
        '-unattended','-NoSound','-NoSplash','-NoP4','-NoLiveCoding',f'-UserDir={folder}',f'-Abslog={log}']
    if opts.editor:
        ue=Path(os.getenv('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
        args=[str(ue),str(ROOT/'Torrid.uproject'),'-game']+args[1:]
        stage=ROOT
    if opts.film:args.append('-ExchangeFilm')
    start=time.time()
    flags=dict(check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    subprocess.run(args,cwd=stage,timeout=540,**flags)
    txt=log.read_text(errors='replace')
    bad=[l for l in txt.splitlines() if any(t in l for t in ['Fatal error','Ensure condition failed',': Error:','Failed to compile Material'])]
    check(not bad,bad[:4])
    for part in ['Silk','Belt','Jacket','Breeches','Boots']:
        check('LOOM fitted '+part in txt,part+' missing')
    check('EXCHANGE take Sef_survey' in txt,'missing long take')
    count=383 if opts.film else len(names)
    check(f'EXCHANGE complete {count}' in txt and txt.count('EXCHANGE asset ')==7,'set incomplete')
    paths={p.name:p for p in folder.rglob('Exchange????.png') if p.stat().st_mtime>start-1}
    check(len(paths)==count,len(paths))
    drift={};seen=[]
    for idx,n in enumerate(names if not opts.film else ('Docks','Civic','Walk','Speak')):
        offset=(0,72,132,216)[idx] if opts.film else idx
        size=(72,60,84,167)[idx] if opts.film else 1
        for f in sorted({0,size//2,size-1}):
            file=paths[f'Exchange{offset+f:04}.png']
            with Image.open(file) as im:
                check(im.size==(1920,1080),im.size)
                small=im.convert('L').resize((384,216))
                check(ImageStat.Stat(small).stddev[0]>9.,('blank',n))
                if not f:
                    for other in seen:check(ImageStat.Stat(ImageChops.difference(other,small)).mean[0]>2.5,('duplicate',n))
                    seen.append(small)
                else:check(ImageStat.Stat(ImageChops.difference(seen[-1],small)).mean[0]>.75,('frozen',n))
                if opts.editor:
                    with Image.open(out/(n+'.png')) as ref:
                        crop=(360,180,1560,900)
                        diff=ImageChops.difference(im.convert('RGB').crop(crop),ref.convert('RGB').crop(crop))
                        drift[n]=round(sum(ImageStat.Stat(diff).mean)/3,4)
                        check(drift[n]<8.,(n,'parity',drift[n]))
                if opts.publish and not opts.film:shutil.copyfile(file,out/(n+'.png'))
        print('PASS',n,drift.get(n,''),flush=True)
    if opts.editor:(out/'Parity.json').write_text(json.dumps(drift,indent=2))
    if opts.film:
        ff=str(executable());dest=folder/'Exchange.mp4'
        cues=[]
        for c in ['Quay','StreetSong','VO_EX_Gait_Sef1']:
            cues+=['-i',str(ROOT/'Content/AudioSource'/(c+'.wav'))]
        mix='[1:a]volume=.32[a1];[2:a]volume=.26[a2];[3:a]volume=.92,adelay=9000:all=1[a3];[a1][a2][a3]amix=inputs=3:normalize=0,afade=t=in:d=.22,afade=t=out:st=15.78:d=.17,alimiter=limit=.94[a]'.replace('d=.','d=0.')
        stride=json.loads((ROOT/'Art/Motion/Editions/Gait/Takes.json').read_text())['Sef_survey']
        voices=[]
        for j,(frame,tag) in enumerate(stride['markers']):
            if frame>=210:continue
            cues+=['-i',str(ROOT/'Content/AudioSource'/('WalkBoot'+str(1+j%4)+'.wav'))]
            voices.append(f'[{4+j}:a]volume=0.37,adelay={5500+round(frame*1000/60)}:all=1[boot{j}];')
        mix=''.join(voices)+mix.replace('[a3]amix=inputs=3','[a3]'+''.join(f'[boot{k}]' for k in range(len(voices)))+'amix=inputs='+str(3+len(voices)))
        subprocess.run([ff,'-v','error','-xerror','-y','-framerate','24','-i',str(file.parent/'Exchange%04d.png'),*cues,
            '-filter_complex',mix,'-map','0:v','-map','[a]','-t','15.958333','-c:a','aac','-b:a','192k','-c:v','libx264',
            '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],timeout=300,**flags)
        decoded=subprocess.run([ff,'-v','error','-xerror','-i',str(dest),'-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-'],capture_output=True,timeout=120,**flags)
        check(b'frame=383' in decoded.stdout and b'progress=end' in decoded.stdout,'Short film')
        if opts.publish:shutil.copyfile(dest,out/'Exchange.mp4')
        print('PASS 383 frames, 24 fps, AAC')
if __name__=='__main__':main()
