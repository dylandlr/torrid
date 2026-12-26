"""Film Oakum walking in the real game, 1280x720 at 30 pictures a second, with the game's own step sound.

python Tools/pace_film.py walk|run|stand|body|turn|turnrun|uturn|gear|mask|eye|down NAME --more=-HumanWalk,-HumanStand
Writes Saved/PaceFilm/NAME/ with the pictures, the log, film.mp4 and pace.json. Never overwrites a folder.
pace.json compares each step sound with the moment a boot comes down."""
import argparse, array, json, re, shutil, subprocess, sys, wave
from pathlib import Path
R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R / 'Tools'), str(R / 'Tools' / 'OakumMotion')]
RATE = 60


def read(text):
    """Frames, step sounds and boot landings, all in seconds from the first picture."""
    rows, cues = [], []
    for line in text.splitlines():
        m = re.search(r'PACEFILM (\d+) frame (\d+) cut (\d+) speed (\S+) phase (\S+) foot (\S+) (\S+) (\S+) (\S+)', line)
        if m:
            rows.append([int(m[1]), int(m[2]), int(m[3])] + [float(m[i]) for i in range(4, 10)])
        m = re.search(r'PACEFILM cue Step frame (\d+)', line)
        if m:
            cues.append(int(m[1]))
    first = rows[0][1]
    steps = [(c - first) / RATE for c in cues if c >= first]
    lands = []
    for a, b in zip(rows, rows[1:]):
        # The heel of one foot lands at phase 0, the other's at .5, on kerbs too.
        if b[3] > 60:
            if b[4] < a[4] - .5:
                lands.append((b[0] / RATE, 0))
            elif a[4] < .5 <= b[4]:
                lands.append((b[0] / RATE, 1))
    return rows, steps, sorted(lands)


def hips(text):
    """Per cut: the lowest and highest his hips stand above the ground, cm, and their worst jolt, cm a frame squared.
    An even walk gives about .2; 3 or more is a visible drop."""
    cuts, last = {}, []
    for m in re.finditer(r'PACEFILM \d+ frame \d+ cut (\d+) .* hip (\S+) heading', text):
        last = last[-2:] + [float(m[2])]
        jolt = abs(last[0] - 2 * last[1] + last[2]) if len(last) == 3 else 0.
        cuts.setdefault(int(m[1]), []).append((last[-1], jolt))
    return [(min(h for h, _ in c), max(h for h, _ in c), round(max(j for _, j in c), 2)) for _, c in sorted(cuts.items())]


def check(rows, steps, lands):
    gaps = [min(((t - s), t) for t, _ in lands if abs(t - s) == min(abs(u - s) for u, _ in lands))[0] for s in steps] if lands else []
    walk = [s for s in steps if 100 < rows[min(len(rows) - 1, round(s * RATE))][3] < 200]
    every = [b - a for a, b in zip(walk, walk[1:]) if b - a < 1]
    return dict(steps=steps, landings=lands, sound_to_nearest_landing=gaps, walking_steps_a_minute=60 * len(every) / sum(every) if every else None,
                sound_phase=[(round(s, 3), rows[min(len(rows) - 1, round(s * RATE))][4]) for s in steps],
                speeds=[max(r[3] for r in rows if r[2] == c) for c in sorted({r[2] for r in rows})])


def track(steps, seconds, out):
    source = R / 'Content/AudioSource'
    hits = []
    for name in ('Step', 'StepCourt2', 'StepCourt3'):
        if (source / (name + '.wav')).is_file():
            with wave.open(str(source / (name + '.wav'))) as w:
                if w.getsampwidth() == 2:
                    hits.append((w.getframerate(), w.getnchannels(), array.array('h', w.readframes(w.getnframes()))))
    if not hits:
        return False
    rate, channels, _ = hits[0]
    hits = [h for h in hits if h[:2] == (rate, channels)]
    mix = [0] * (int(seconds * rate) * channels)
    for i, s in enumerate(steps):
        at = int(s * rate) * channels
        for k, v in enumerate(hits[i % len(hits)][2]):
            if at + k < len(mix):
                mix[at + k] += v
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(channels), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(array.array('h', (max(-32768, min(32767, v)) for v in mix)).tobytes())
    return True


def film(kind, name, more):
    import Verify
    from movies import executable
    assert shutil.disk_usage(R).free > 40.3 * 1024 ** 3, 'Less than 40.3 GB free'
    Verify.DEST = R / 'Saved' / 'PaceFilm'
    real = subprocess.run

    def run(cmd, **k):
        # Level ground: the stair start would hide what the feet do.
        cmd = [x for x in cmd if x not in ('-OakumCheck', '-OakumGeometry', '-AshStairs')]
        return real(cmd + ['-PaceStreet', '-ClockShots', '-ClockHelmet', '-ClockSet=' + kind] + {'gear': ['-NoTestKeys'], 'mask': ['-NoTestKeys', '-Headgear=blacktide'], 'uturn': ['-PaceAcross']}.get(kind, []) + [x for x in more.split(',') if x], **{**k, 'timeout': 1200})
    Verify.subprocess.run = run
    try:
        dest = Verify.run_game(name, 'expressions', RATE, 1280, 'cycle')
    finally:
        Verify.subprocess.run = real
    text = (dest / 'Torrid.log').read_text(errors='replace')
    for line in text.splitlines():
        if any(k in line for k in ('RIGGER WALK', 'RIGGER RUN', 'RIGGER STAND', 'RIGGER BUILD', 'CLOCKHELMET', 'HEADGEAR', 'PACEFILM complete', 'PACEFILM street', 'Error:', 'Ensure condition failed')):
            print(line[-220:])
    assert 'PACEFILM complete' in text, 'The run did not finish'
    assert 'PACEFILM street found' in text, 'No clear street: he would walk into something'
    rows, steps, lands = read(text)
    pictures = sorted(dest.rglob('Pace*.jpg'))
    assert len(pictures) == (len(rows) + 1) // 2, (len(pictures), len(rows))
    result = check(rows, steps, lands)
    result['hips_lowest_highest_jolt'] = hips(text)
    (dest / 'pace.json').write_text(json.dumps(result, indent=1))
    sound = track(steps, len(pictures) / 30, dest / 'steps.wav')
    real([str(executable()), '-v', 'error', '-nostdin', '-framerate', '30', '-i', str(pictures[0].parent / 'Pace%04d.jpg'),
          *(['-i', str(dest / 'steps.wav'), '-c:a', 'aac', '-b:a', '160k', '-shortest'] if sound else []),
          '-vf', 'scale=in_range=full:out_range=tv', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(dest / 'film.mp4')], check=True)
    print('steps a minute', result['walking_steps_a_minute'], 'top speed in each cut', result['speeds'], 'step sound', sound)
    print('hips in each cut: lowest, highest, worst jolt', result['hips_lowest_highest_jolt'])
    print(dest / 'film.mp4')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('kind', choices=['walk', 'run', 'stand', 'body', 'turn', 'turnrun', 'uturn', 'gear', 'mask', 'eye', 'down'])
    p.add_argument('name')
    p.add_argument('--more', default='', help='further game switches, separated by commas')
    a = p.parse_args()
    film(a.kind, a.name, a.more)
