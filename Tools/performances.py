"""Mix the 24 fps game pass from Tools/Perform.ps1.

Run with --check to verify the cut list and PCM masters without any captures.
The .face animation clock and the start of each WAV share the same edit list.
"""
from pathlib import Path
import argparse
import json
import math
import re
import subprocess
import wave

import numpy as np

from movies import ROOT, executable

SHOTS = ROOT / 'Saved' / 'TorridQA-Performance' / 'Saved' / 'Acting'
AUDIO = ROOT / 'Content' / 'AudioSource'
MOVIE = ROOT / 'Previews' / 'Performances.mp4'
FPS, RATE = 24, 44100


def sample(frame):
    return round(frame * RATE / FPS)


def edit_list():
    source = (ROOT / 'Source/Torrid/Reel.cpp').read_text(encoding='utf-8-sig')
    total = int(re.search(r'PerformanceFrames\s*=\s*(\d+)', source)[1])
    listing = re.search(r'FPerformanceCut\s+Acting\[\]\s*=\s*\{(.*?)\};', source, re.S)[1]
    rows = re.findall(r'\{\s*(\d+),\s*(\d+),\s*(-?\d+),\s*TEXT\("(\w*)"\)\s*\}', listing)
    if len(rows) != 7 or total != 26*FPS:
        raise ValueError('Unexpected performance edit in Reel.cpp')
    # A new camera angle during the same speech leaves the recording unbroken.
    cuts = []
    for frame, cue, _, node in rows:
        if not cuts or cuts[-1][1:] != (int(cue), node):
            cuts.append((int(frame), int(cue), node))
    for (start, cue, line), (stop, _, _) in zip(cuts, cuts[1:]+[(total,0,'')]):
        if not start <= cue < stop <= total:
            raise ValueError(f'Out-of-order cut for {line}')
    return total, cuts


def read(name):
    with wave.open(str(AUDIO / (name+'.wav')), 'rb') as clip:
        if clip.getparams()[:3] != (2, 2, RATE):
            raise ValueError(f'Expected stereo 16-bit 44.1 kHz PCM for {name}')
        data = clip.readframes(clip.getnframes())
    return np.frombuffer(data, '<i2').reshape(-1, 2).astype(float)/32768.


def mix(total, cuts):
    tracks = json.loads((ROOT/'Content/Story/articulation.json').read_text(encoding='utf-8'))
    n = sample(total)
    out = np.zeros((n, 2))
    def place(x, offset, volume, attack=.008, release=.026):
        count = min(len(x), n-offset)
        segment = x[:count]*volume
        a, b = round(attack*RATE), round(release*RATE)
        segment[:a] *= np.linspace(0., 1., a)[:, None]
        segment[-b:] *= np.linspace(1., 0., b)[:, None]
        out[offset:offset+count] += segment

    # Keep the score well below the cast. This is the in-game Undercroft cue.
    place(read('Undercroft')[:n], 0, .083, .35, .62)
    for (start, cue, node), (stop, _, _) in zip(cuts, cuts[1:]+[(total,0,'')]):
        if not node:
            # Tovan's walk uses the gait and clock in Citizens.cpp and Reel.cpp.
            # At this point of the route he is already at full speed.
            speed = 115
            period = 4900/speed+.67+2.71
            phase = 3+start/FPS+.20*period-.335
            step = 113*1.02/(2*speed)
            delay = math.ceil(phase/step)*step-phase
            place(read('WardChime'), sample(start), .33, .17, .31)
            for i, t in enumerate(np.arange(start/FPS+delay, stop/FPS, step)):
                name = ('StepCourt2', 'Step', 'StepCourt3')[i % 3]
                place(read(name), round(t*RATE), .55, .002)
            continue

        pcm = read('VO_'+node)
        length = sample(stop)-sample(cue)
        curves = np.reshape(tracks['lines'][node], (-1, tracks['stride']))
        if len(curves) != math.ceil(len(pcm)*tracks['fps']/RATE)+1:
            raise ValueError(f'Stale voice animation for {node}')
        if length < len(pcm):
            # Inspect both acoustic energy and face motion around the out point.
            margin = round(.036*RATE)
            rms = np.sqrt(np.mean(pcm[length-margin:length+margin]**2))
            pose = curves[round(length*tracks['fps']/RATE)]
            if rms > .008 or abs(pose).max() > .09:
                raise ValueError(f'{node} cut outside a pause at {length/RATE:.3f}s')
        elif length-len(pcm) > .4*RATE:
            raise ValueError(f'Unexpected dead air after {node}')
        place(pcm[:length], sample(cue), .95 if node.startswith('neighbor') else 1.)
        print(f'{node:16} {cue/FPS:7.3f}s + {min(length,len(pcm))/RATE:.3f}s')
    peak = abs(out).max()
    if peak < .3 or not np.isfinite(peak):
        raise ValueError('Unexpected mix level')
    out *= min(1., .91/peak)
    print(f'{total} frames, {n} samples per channel, peak {20*np.log10(abs(out).max()):.1f} dBFS')
    return np.round(out*32767.).astype('<i2').tobytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='verify the dialogue edit without saving')
    args = parser.parse_args()
    total, cuts = edit_list()
    sound = mix(total, cuts)
    if args.check:
        return
    for i in range(total):
        path = SHOTS/f'Take{i:04d}.jpg'
        if not path.is_file() or path.stat().st_size < 1024:
            raise FileNotFoundError(f'Incomplete performance capture at {path}')
    MOVIE.parent.mkdir(parents=True, exist_ok=True)
    pending = MOVIE.with_suffix('.pending.mp4')
    vf = ('scale=iw:ih:in_range=full:out_range=tv:in_color_matrix=bt601:'
          'out_color_matrix=bt709,setsar=1,format=yuv420p,'
          'fade=t=in:st=0:d=0.125,fade=t=out:st=25.75:d=0.25')
    command = [str(executable()), '-y', '-nostdin', '-hide_banner', '-loglevel', 'error',
               '-xerror', '-framerate', str(FPS), '-start_number', '0', '-i', str(SHOTS/'Take%04d.jpg'),
               '-f', 's16le', '-ar', str(RATE), '-ac', '2', '-i', 'pipe:0',
               '-map', '0:v:0', '-map', '1:a:0', '-vf', vf, '-t', str(total/FPS),
               '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709',
               '-metadata', 'title=TORRID | Performances', '-c:v', 'libx264',
               '-preset', 'fast', '-crf', '15', '-threads', '7',
               '-c:a', 'aac', '-ar', '48000', '-b:a', '256k', '-movflags', '+faststart', str(pending)]
    subprocess.run(command, input=sound, check=True)
    pending.replace(MOVIE)
    print(MOVIE)


if __name__ == '__main__':
    main()
