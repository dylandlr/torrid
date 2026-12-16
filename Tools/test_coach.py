"""Exercise the staged Copper coach and verify four fresh, distinct Unreal views."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import time

from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[1]
VIEWS = {46: 'Front', 93: 'Starboard', 122: 'Brake', 172: 'Port'}


def check(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def verify(folder, log, start, publish):
    check(log.is_file() and log.stat().st_mtime >= start - 1, 'Missing fresh log')
    text = log.read_text(errors='replace')
    errors = [line for line in text.splitlines() if any(term in line for term in
              ('VEY coach fail', 'Fatal error', 'Ensure condition failed', ': Error:'))]
    check(not errors, errors[:5])
    built = re.findall(r'VEY coach built model=(\d+) frame=(\d+) cabin=(\d+)', text)
    check(built and 'VEY coach pass 177 poses' in text, 'Missing vehicle pass')
    model, frame, cabin = map(int, built[0])
    check(model in range(6) and min(frame, cabin) > 1000, built)
    photos, sources = [], {}
    for number, title in VIEWS.items():
        frames = [p for p in folder.rglob(f'Coach{number:03d}.png')
                  if p.stat().st_mtime >= start - 1]
        check(len(frames) == 1, ('Missing or duplicate capture', title, frames))
        sources[title] = frames[0]
        with Image.open(frames[0]) as image:
            check(image.size == (1600, 900), (title, image.size))
            gray = image.convert('L').resize((400, 225))
            check(ImageStat.Stat(gray).stddev[0] > 4, ('Blank frame', title))
            for prev in photos:
                diff = ImageStat.Stat(ImageChops.difference(gray, prev)).mean[0]
                check(diff > 1., ('Repeated view', title, diff))
            photos.append(gray)
    if publish:
        dest = ROOT / 'Previews/Copper'
        dest.mkdir(exist_ok=True, parents=True)
        for title, source in sources.items():
            shutil.copyfile(source, dest / f'Coach{title}.png')
    print(f'PASS 177 poses and four views, district {model}, {frame:,} frame + {cabin:,} cabin triangles')
    print(sources['Front'].parent)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--standalone', type=Path, default=ROOT / 'Builds/AshStairs/Windows')
    parser.add_argument('--publish', action='store_true', help='Copy checked captures to Previews/Copper')
    opts = parser.parse_args()
    stage = opts.standalone.resolve()
    folder, log = ROOT / 'Saved/CoachCheck', ROOT / 'Saved/Logs/CoachCheck.log'
    folder.mkdir(exist_ok=True, parents=True)
    log.parent.mkdir(exist_ok=True, parents=True)
    cmd = [str(stage / 'Torrid.exe'), '-AshStairs', '-WideCity', '-CoachCheck',
           '-usefixedtimestep', '-fps=60', '-NoSteam', '-NoScreenMessages',
           '-RenderOffscreen', '-windowed', '-ResX=1600', '-ResY=900', '-ForceRes',
           '-unattended', '-NoSplash', '-NoP4', '-NoLiveCoding', '-NoSound',
           f'-UserDir={folder}', f'-Abslog={log}']
    start = time.time()
    subprocess.run(cmd, cwd=stage, timeout=300, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
    verify(folder, log, start, opts.publish)


if __name__ == '__main__':
    main()
