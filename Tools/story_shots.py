"""Film the story people in the game, once with the old movement and once with the captured one (Source/Torrid/StoryFilm.inl).

python -B Tools/story_shots.py OUTDIR [old] [new] [snap] [cart] [plaincart]      (default: old and new; snap is new without
the soft changes; cart and plaincart film the ice porter's cart, about 25 s, with the thaw cart and with the plain one)
Needs the `unreal` claim, a build of this checkout and, for new, the clips from Tools/ImportStoryClips.ps1. Writes OUTDIR/<run>.mp4
(1280 x 720, 30 pictures a second, under 20 MB), <run>.log and <run>.json with the first picture of each view. Pictures are deleted
as they are encoded. Each run films about 75 s; one picture is a thirtieth of a second for the people, however long it takes to draw.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from movies import executable

R = Path(__file__).resolve().parents[1]
RATE, END = 30, bytes.fromhex('49454e44ae426082')


def film(run, out):
    root = Path(os.environ.get('UE_ROOT', r'C:\Program Files\Epic Games\UE_5.9'))
    exe = root / 'Engine/Binaries/Win64/UnrealEditor.exe'
    if shutil.disk_usage(R).free < 41 * 1024**3:
        raise RuntimeError('less than 41 GiB free')
    with tempfile.TemporaryDirectory(dir=R / 'Saved', prefix='Story_') as folder:
        dest, log = Path(folder), Path(folder) / 'Run.log'
        cmd = [str(exe), str(R / 'Torrid.uproject'), '-game', '-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False',
               '-AshStairs', '-WideCity', '-SpindleCheck', '-StoryFilm', '-MarketPhase=Morning', '-GuildAudit', '-NoSteam', '-NoScreenMessages',
               '-RenderOffscreen', '-windowed', '-ResX=1280', '-ResY=720', '-ForceRes', '-unattended', '-AudioMixer',
               '-AudioMixerPlatform=AudioMixerNull', '-NoSplash', '-NoLiveCoding', '-NoP4', '-usefixedtimestep', '-fps=%d' % RATE, '-NoGamepad',
               '-DisablePlugins=XInputDevice,ModelContextProtocol', '-UserDir=' + str(dest), '-Abslog=' + str(log),
               '-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100'] + {'old': ['-LegacyStory'], 'snap': ['-StorySnap'], 'cart': ['-CartFilm'], 'plaincart': ['-CartFilm', '-PlainCart']}.get(run, [])
        enc = [str(executable()), '-v', 'error', '-nostdin', '-y', '-framerate', str(RATE), '-f', 'image2pipe', '-vcodec', 'png', '-i', 'pipe:0',
               '-threads', '4', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '22', '-maxrate', '1800k', '-bufsize', '3600k', '-preset', 'fast',
               '-movflags', '+faststart', str(out / (run + '.mp4'))]
        shots, n, stop = dest / 'Saved/Screenshots', 0, time.monotonic() + 1800
        quiet = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        play = subprocess.Popen(cmd, cwd=R, creationflags=quiet)
        encoder = subprocess.Popen(enc, stdin=subprocess.PIPE)
        try:
            while True:
                here, after = (shots / ('Story%05d.png' % i) for i in (n, n + 2))
                over = play.poll() is not None
                if after.exists() or (over and here.exists()):
                    data = here.read_bytes()
                    if not data.endswith(END):
                        raise RuntimeError(here.name + ' is not whole')
                    encoder.stdin.write(data)
                    here.unlink()
                    n += 1
                elif over:
                    break
                elif time.monotonic() > stop:
                    raise TimeoutError('no picture %d after 30 minutes' % n)
                else:
                    time.sleep(.05)
            encoder.stdin.close()
            if encoder.wait(timeout=90):
                raise RuntimeError('the encoder failed')
        finally:
            for p in (play, encoder):
                if p.poll() is None:
                    p.terminate()
            if log.exists():
                shutil.copy(log, out / (run + '.log'))
    text = (out / (run + '.log')).read_text(errors='replace')
    done = re.search(r'STORYFILM complete (\d+) pictures human (\d) porter (\d) lost (\d+)', text)
    if not done or int(done[1]) != n or int(done[2]) != (run != 'old'):
        raise RuntimeError('%s did not finish: %s, %d pictures' % (run, re.findall('STORYFILM fail.*', text) or done, n))
    cuts = [(m[1], int(m[2])) for m in re.finditer(r'STORYFILM cut (\w+) at (\d+)', text)]
    faults = sorted({l.split('] ')[-1][:240] for l in text.splitlines() if re.search('STORY clip|STORY porter|: Error:|Ensure condition failed|Fatal error', l)})
    # Her clip has to move on from picture to picture; one that starts again on every frame looks like a statue on wheels.
    clip = {m[1] for m in re.finditer(r'STORYFILM clip at ([\d.]+) rate (?!0\.00)', text)}
    if len(clip) < 3:
        faults.append(f'the porter stands still in her clip: {sorted(clip)}')
    if run == 'cart' and 'CART thaw cart hung' not in text:
        faults.append('the thaw cart is not on the porter: is it imported?')
    record = dict(pictures=n, lost=int(done[4]), porterHuman=done[3] == '1', cuts=cuts, faults=faults, exit=play.returncode)
    (out / (run + '.json')).write_text(json.dumps(record, indent=1))
    print(run, json.dumps(record), flush=True)


if __name__ == '__main__':
    if len(sys.argv) < 2 or set(sys.argv[2:]) - {'old', 'new', 'snap', 'cart', 'plaincart'}:
        sys.exit(__doc__)
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:] or ['old', 'new']:
        film(name, folder)
