"""Inspect service reservations in Unreal or record four 120-frame service cycles.

python -B Tools/test_service.py --standalone Builds/AshStairs/Windows
python -B Tools/test_service.py --film --stops 0 2 3
Use --strict to require all 45 outdoor assignments and all four underground walks.
"""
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
PEOPLE = (15, 18, 6, 3)
STOPS = 15

def check(condition, message):
    if not condition:
        raise RuntimeError(message)

def survey(text, strict):
    visits = [(int(i), int(f)) for i, f in re.findall(r'VEY service visited (\d+) floor=(-?\d+)', text)]
    check(visits == [(i, -1 if i<STOPS else i-STOPS+101) for i in range(19)], ('arrival or descent', visits))
    expected = {(i, k) for i in range(STOPS) for k in range(3)} | {(i, 3) for i in range(15, 19)}
    seen = {}
    for cut, kind, person, work in re.findall(
            r'VEY service route (\d+) (\d+) person=(-?\d+) work=([-\d.]+)', text):
        i, k, p = map(int, (cut, kind, person))
        check((i, k) in expected and (i, k) not in seen, ('unexpected or repeated service', i, k))
        check(p == (PEOPLE[k] if k<3 or i==16 else -1), ('wrong attendant', i, k, p))
        seen[i, k] = float(work)
    missing = [(int(i),int(k)) for i,k in re.findall(r'VEY service gap (\d+) (\d+)', text)]
    check(len(set(missing)) == len(missing) and set(missing) == expected - set(seen),
          ('inconsistent service log', missing, sorted(expected - set(seen))))
    station_names = [str(i) for i in range(STOPS)]
    names = ROOT / 'Previews/City/City.json'
    if names.exists():
        station_names = json.loads(names.read_text(encoding='utf-8-sig'))['names'][:STOPS]
    def where(i):
        return station_names[i] if i<STOPS else f'level {101+i-STOPS}'
    print('Visited 15 stops and four underground levels, then returned to the street')
    for k, name in enumerate(NAMES):
        valid = [i for (i, role) in sorted(seen) if role == k]
        gaps = [where(i) for (i, role) in sorted(missing) if role == k]
        print(name, len(valid), '/', STOPS if k<3 else 4, 'working routes',
              ' | no placement at ' + ', '.join(gaps) if gaps else '')
    check(all(any(role==k for _, role in seen) for k in range(3)) and (16,3) in seen,
          'Missing coverage for at least one resident exchange. See listed gaps.')
    if strict:
        check(not missing, f'{len(missing)} placement gaps under --strict')
    print('PASS', len(seen), 'active rig checks,', len(missing), 'placement gaps')

def encode(text, folder, start):
    cuts = [tuple(map(int, match)) for match in re.findall(
        r'VEY service film (\d+) stop=(-?\d+) person=(-?\d+)', text)]
    check(len(cuts)==4 and all(c==i and p==PEOPLE[i] and (0<=s<STOPS if i<3 else s==-1)
          for i,(c,s,p) in enumerate(cuts)), ('film coverage', cuts))
    folders = [p.parent for p in folder.rglob('Service0000.png') if p.stat().st_mtime >= start-1]
    check(len(folders)==1, ('missing or ambiguous capture', folders))
    source = folders[0]
    def frame(i):
        return source / f'Service{i:04d}.png'
    for i in range(480):
        f = frame(i)
        check(f.is_file() and f.stat().st_mtime >= start-1, f'Missing or stale capture {f}')
    for k, name in enumerate(NAMES):
        samples = []
        for i in (0, 20, 60, 100, 119):
            with Image.open(frame(k*120+i)) as image:
                check(image.size==(1600,900), ('wrong size', name, i))
                sample = image.convert('L')
                check(ImageStat.Stat(sample).stddev[0]>8, ('low contrast', name, i))
                samples.append(sample)
        changes = [ImageStat.Stat(ImageChops.difference(a,b)).mean[0] for a,b in zip(samples,samples[1:])]
        check(min(changes)>.15, ('no visible movement', name, changes))
        print(name, 'stop', cuts[k][1], 'resident', cuts[k][2], 'mean luma changes', [round(x,2) for x in changes])
    dest = ROOT / 'Previews/City/Service.mp4'
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Keep the last good encode in place until all 480 frames decode cleanly.
    temp = folder / 'Service.pending.mp4'
    ffmpeg = str(executable())
    flags = dict(check=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=240)
    # Restore the game cues against the accelerated offscreen clock.
    cues = []
    lanes = []
    for i, name in enumerate(NAMES):
        cues.extend(['-i', str(ROOT/'Content/AudioSource'/('Works'+name+'.wav'))])
        lanes.append(f'[{i+1}:a]adelay={4000*i+160}:all=1[s{i}]')
    mix = ';'.join(lanes+['[s0][s1][s2][s3]amix=inputs=4:normalize=0,volume=1.6,apad=whole_dur=16[a]'])
    subprocess.run([ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-y', '-framerate', '30',
        '-i', str(source/'Service%04d.png'), *cues, '-filter_complex', mix, '-map', '0:v', '-map','[a]', '-t','16', '-c:a','aac','-b:a','192k', '-c:v','libx264',
        '-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)], **flags)
    decode = subprocess.run([ffmpeg,'-nostdin','-v','error','-xerror','-i',str(temp),
        '-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-'],capture_output=True, **flags)
    check(b'frame=480' in decode.stdout and b'progress=end' in decode.stdout, 'Short encode')
    temp.replace(dest)
    for i, name in enumerate(NAMES):
        # Follow the water line up to the heron before taking its portrait.
        shutil.copyfile(frame(116 if i==0 else 120*i+60),dest.parent/(name+'.png'))
    print('PASS 480 frames with service cues at 30 fps',dest)

def default_stage():
    preferred = ROOT/'Builds/AshStairs/Windows'
    if (preferred/'Torrid.exe').is_file():
        return preferred
    found = sorted(ROOT.glob('Builds/*/Windows/Torrid.exe'), key=lambda exe: exe.stat().st_mtime, reverse=True)
    return found[0].parent if found else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--standalone', type=Path, default=None,
                        help='packaged Windows folder holding Torrid.exe (default Builds/AshStairs/Windows, else the newest Builds/*/Windows)')
    parser.add_argument('--film', action='store_true')
    parser.add_argument('--strict', action='store_true')
    parser.add_argument('--stops', type=int, nargs=3, choices=range(15), metavar=('DEW','SWEEP','PORTER'))
    opts = parser.parse_args()
    if opts.stops and not opts.film:
        parser.error('--stops selects the first filming location for each exterior role. Include --film.')
    stage = opts.standalone or default_stage()
    check(stage is not None and (stage/'Torrid.exe').is_file(), ('No packaged Torrid.exe. Package first or pass --standalone', stage))
    stage = stage.resolve()
    mode = 'ServiceFilm' if opts.film else 'ServiceCheck'
    folder = ROOT/'Saved'/mode
    log = ROOT/'Saved/Logs'/(mode+'.log')
    folder.mkdir(exist_ok=True,parents=True)
    log.parent.mkdir(exist_ok=True,parents=True)
    args = [str(stage/'Torrid.exe'),'-AshStairs','-WideCity','-'+mode,'-usefixedtimestep','-fps=30',
            '-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed','-ResX=1600','-ResY=900',
            '-ForceRes','-unattended','-NoSplash','-NoP4','-NoLiveCoding','-NoSound',
            '-UserDir='+str(folder),'-Abslog='+str(log)]
    if opts.stops:
        args.extend(f'-{k}Stop={n}' for k,n in zip(NAMES,opts.stops))
    start=time.time()
    result=subprocess.run(args,cwd=stage,timeout=480,creationflags=subprocess.CREATE_NO_WINDOW)
    check(log.is_file() and log.stat().st_mtime>=start-1, 'No fresh service log')
    text=log.read_text(errors='replace')
    errors=[line for line in text.splitlines() if any(word in line for word in
            ('VEY service fail','Fatal error','Ensure condition failed',': Error:'))]
    check(result.returncode==0 and not errors, ('runtime failure', result.returncode, errors[:5]))
    check('VEY service pass '+('4' if opts.film else '19') in text, ('incomplete service pass',log))
    if opts.film:
        encode(text,folder,start)
    else:
        survey(text,opts.strict)

if __name__=='__main__':
    main()
