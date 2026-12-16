"""Validate a staged copy of the Ash Stairs workbench, or record it with --film."""
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
import time

from PIL import Image, ImageChops, ImageStat
from movies import executable

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('Dew', 'Sweep', 'Porter', 'Mole')
from test_service import check
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--standalone',type=Path,default=ROOT/'Builds/AshStairs/Windows')
    p.add_argument('--film',action='store_true')
    opts=p.parse_args()
    stage=opts.standalone.resolve()
    mode='WorksFilm' if opts.film else 'WorksCheck'
    folder = ROOT/'Saved'/mode
    log = ROOT/'Saved/Logs'/(mode+'.log')
    folder.mkdir(exist_ok=True,parents=True)
    log.parent.mkdir(exist_ok=True,parents=True)
    args = [str(stage/'Torrid.exe'),'-AshStairs','-WideCity','-'+mode,'-usefixedtimestep','-fps=30',
            '-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed','-ResX=1600','-ResY=900',
            '-ForceRes','-unattended','-NoSplash','-NoP4','-NoLiveCoding','-NoSound',
            '-UserDir='+str(folder),'-Abslog='+str(log)]
    start=time.time()
    result=subprocess.run(args,cwd=stage,timeout=480,creationflags=subprocess.CREATE_NO_WINDOW)
    check(log.is_file() and log.stat().st_mtime>=start-1, 'No fresh service log')
    text=log.read_text(errors='replace')
    errors=[line for line in text.splitlines() if any(word in line for word in
            ('VEY bench unavailable','Fatal error','Ensure condition failed',': Error:'))]
    check(result.returncode==0 and not errors, ('runtime failure', result.returncode, errors[:5]))
    cuts=re.findall(r'VEY bench cut (\d+) moving=(\d+) speed=([\d.]+)',text)
    check('VEY bench complete' in text and len(cuts)==8,('incomplete',cuts))
    dest=ROOT/'Previews/Foundry'
    dest.mkdir(exist_ok=True,parents=True)
    frames=[s for s in folder.rglob('Foundry0000.png') if s.stat().st_mtime>=start-1]
    check(len(frames)==1,'Missing first frame')
    source=frames[0].parent
    length=90 if opts.film else 1
    for cut,(number,moving,speed) in enumerate(cuts):
        check(int(number)==cut and int(moving)>=(6 if cut%2 else 3) and float(speed)>0.,(number,moving,speed))
        name=NAMES[cut//2]+('Drive' if cut%2 else '')
        changes=[]
        prev=None
        for f in range(length):
            frame=source/f'Foundry{cut*length+f:04d}.png'
            check(frame.stat().st_mtime>=start-1,frame)
            if not f:shutil.copyfile(frame,dest/(name+'UE.png'))
            if f%15:continue
            with Image.open(frame) as image:
                check(image.size==(1600,900),image.size)
                im=image.convert('L')
                sd=ImageStat.Stat(im).stddev[0]
                check(sd>4.,(name,sd))
                if prev is not None:changes.append(round(ImageStat.Stat(ImageChops.difference(im,prev)).mean[0],3))
                prev=im
        if changes:check(min(changes)>.12,(name,changes))
        print('PASS',name,moving,'in motion, luma delta',changes,flush=True)
    if opts.film:
        temp = folder / 'Foundry.pending.mp4'
        ffmpeg = str(executable())
        flags = dict(check=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=240)
        # Restore the game cues against the accelerated offscreen clock.
        cues = []
        lanes = []
        for i, name in enumerate(NAMES):
            cues.extend(['-i', str(ROOT/'Content/AudioSource'/('Works'+name+'.wav'))])
            lanes.append(f'[{i+1}:a]adelay={6000*i+260}:all=1[s{i}]')
        mix = ';'.join(lanes+['[s0][s1][s2][s3]amix=inputs=4:normalize=0,volume=1.6,apad=whole_dur=24[a]'])
        subprocess.run([ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-y', '-framerate', '30',
            '-i', str(source/'Foundry%04d.png'), *cues, '-filter_complex', mix, '-map', '0:v', '-map','[a]', '-t','24', '-c:a','aac','-b:a','192k', '-c:v','libx264',
            '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)], **flags)
        decode = subprocess.run([ffmpeg,'-nostdin','-v','error','-xerror','-i',str(temp),
            '-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-'],capture_output=True, **flags)
        check(b'frame=720' in decode.stdout and b'progress=end' in decode.stdout, 'Short encode')
        temp.replace(dest/'Foundry.mp4')
        print('PASS 720 recorded frames, 30 fps with audio')
if __name__=='__main__':main()
