"""Mix the 32-second RoundsTour capture with its camera-relative contact log.

    python -B Tools/rounds_film.py --self-test
    python -B Tools/rounds_film.py

The frame sequence, log, game score and dry resident recordings stay untouched.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import argparse
import math
import re
import subprocess
import tempfile
import wave

import numpy as np
from scipy.signal import lfilter

from movies import ROOT, executable
from footfall import TRADES, RATE

FRAMES = ROOT / "Saved/TorridQA-Rounds/Saved/RoundsFilm"
LOG = ROOT / "Saved/Logs/RoundsFilm.log"
AUDIO = ROOT / "Content/AudioSource"
DEST = ROOT / "Previews/WorkingVey.mp4"
FPS, SHOT, CUTS = 24, 96, 8
COUNT = CUTS * SHOT
SECONDS = COUNT // FPS
SAMPLES = SECONDS * RATE
# Match TidePcm::Residents. Heel and toe are one contact in the dry takes.
SHOES = ("Heel", "Soft", "Boot", "Heel", "Boot", "Cloth", "Boot", "Soft",
         "Heel", "Soft", "Boot", "Cloth", "Boot", "Heel", "Cloth", "Soft")
PITCH = (.967, 1.062, .943, 1.038, .918, .982, .981, .953,
         1.014, 1.028, 1.032, 1.051, .930, .987, 1.022, .964)


@lru_cache(maxsize=56)
def recording(name):
    with wave.open(str(AUDIO / (name + ".wav")), "rb") as f:
        if (f.getsampwidth(), f.getframerate(), f.getnchannels()) != (2, RATE, 2):
            raise ValueError(f"Unexpected master format for {name}")
        return np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1,2).astype("f") / 32768


def contacts(lines):
    # A second view update can repeat a contact on the same capture frame.
    # Preserve two different actors, or a step and hand action, on that frame.
    seen = set()
    result = []
    for line in lines:
        row = line.partition("TORRID CONTACT ")[2].split()
        if len(row) < 6:
            continue
        try:
            frame, who, job, left = map(int, row[:4])
            distance, pan = map(float, row[4:6])
        except ValueError:
            continue
        key = frame, who, job
        if (key in seen or not 0 <= frame < COUNT or not 0 <= who < len(TRADES)
                or job not in (0,1) or left not in (0,1)
                or not math.isfinite(pan) or not 0 <= distance < (9 if job else 8)):
            continue
        seen.add(key)
        result.append((frame, who, job, left, distance, max(-1., min(1., pan))))
    return sorted(result)


def add(bus, start, x, level, pan):
    n = min(len(x), len(bus)-start)
    if n > 0:
        bus[start:start+n] += x[:n] * (level*np.sqrt([1-pan, 1+pan])).astype("f")


def ramp(n):
    return np.sin(np.linspace(0, math.pi*.5, n, dtype="f"))**2


def foreground(events):
    out = np.zeros((SAMPLES, 2), dtype="f")
    takes = Counter()
    rng = np.random.default_rng(1928)
    for frame, who, job, left, distance, pan in events:
        counter = who, job, left if not job else 0
        alt = (takes[counter] + who) % 2
        takes[counter] += 1
        take = 1 + alt if job else 2*alt + (1 if left else 2)
        name = TRADES[who] if job else SHOES[who]
        x = recording(f"Walk{name}{take}")[:,0]
        pitch = (1 if job else PITCH[who]) * rng.uniform(.979, 1.021)
        x = np.interp(np.arange(0,len(x),pitch), np.arange(len(x)), x)
        reach = 9 if job else 8
        r = max(0., distance-.8)
        t = max(0., (distance/reach-.55)/.45)
        rolloff = (1-t*t*(3-2*t)) / math.sqrt(1+.275*r*r)
        damping = .11 + .57*r/reach
        x = lfilter([1-damping], [1.,-damping], x).astype("f")[:,None]
        # No cumulative rounding. 44,100 / 24 is a half-integral frame stride.
        start = round(frame*RATE/FPS)
        gain = rolloff*(.75 if job else .39)
        add(out, start, x, gain, pan)
        # Lower and later opposite-wall return in the open street.
        inside = frame//SHOT in (2,3,4,6)
        for ms, weight in (((19,.119),(43,.074)) if inside else ((48,.071),(81,.036))):
            add(out, start+round(ms*RATE/1000), x, gain*weight, -pan*.57)
    return out


def mix(events):
    # StreetSong cycles in 48 seconds. Starting on the C chord at 18 s
    # resolves the last dominant into D minor as Osric opens the register.
    score = recording("StreetSong")
    music = np.concatenate((score[18*RATE:], score[:2*RATE]))
    if len(music) != SAMPLES:
        raise ValueError("StreetSong must be the 48-second loop")
    air = np.zeros_like(music)
    # Soft local bends between shots. A bell crosses into the coach stand,
    # shuttle noise leads into the dyeworks and the foundry dies behind the book.
    for cut, offset, source, level, pan, duration in (
        (0, .13, "Chime",  .34,-.36, 4.51),
        (0,1.09, "Bird",   .38, .58, 2.94),
        (1, .06, "Wood",   .43,-.56, 3.29),
        (1, .81, "Coin",   .31, .36, 2.63),
        (2,-.09, "Bird",   .32, .59, 1.94),
        (2, .53, "Chime",  .25,-.67, 3.06),
        (3,-.18, "Loom",   .48, .38, 4.02),
        (4, .22, "Coin",   .16,-.63, 2.18),
        (5,-.11, "Bird",   .36,-.54, 2.54),
        (5, .09, "Chime",  .27, .48, 3.64),
        (6,-.14, "Hammer", .52,-.48, 4.18),
        (6, .71, "Wood",   .28, .67, 2.79),
        (7, .09, "Chime",  .30, .27, 3.88),
    ):
        x = recording("Ward"+source)[:round(duration*RATE)].copy()
        x[-RATE//2:] *= ramp(RATE//2)[::-1,None]
        add(air, round((cut*SHOT/FPS+offset)*RATE), x, level, pan)

    direct = foreground(events)
    # Ease the score back a little under nearby hands and feet, preserving
    # attacks and letting the music breathe when a shot has no contacts.
    energy = np.sqrt(np.mean(direct.reshape(-1, RATE//100, 2)**2, axis=(1,2)))
    kernel = np.hanning(37)
    pressure = np.convolve(np.minimum(1, energy/.026), kernel/kernel.sum(), mode="same")
    duck = np.interp(np.arange(SAMPLES)/(RATE//100), np.arange(len(pressure)), pressure).astype("f")
    music *= (.974-.131*duck)[:,None]
    music[:RATE//3] *= ramp(RATE//3)[:,None]
    tail = round(1.53*RATE)
    music[-tail:] *= ramp(tail)[::-1,None]
    y = music + air*.56 + direct
    y[:128] *= ramp(128)[:,None]
    y[-RATE//4:] *= ramp(RATE//4)[::-1,None]
    y *= min(1.48, .119 / max(.001, float(np.sqrt(np.mean(y*y)))))
    # Round only peaks above the knee, leaving headroom for AAC overshoot.
    hot = np.abs(y) > .69
    y[hot] = np.sign(y[hot])*(.69+.168*np.tanh((np.abs(y[hot])-.69)/.168))
    return y.astype("<f4")

def encode(audio, target=None):
    ff = str(executable())
    check = target is None
    image_source = (["-f", "lavfi", "-i", f"color=c=black:s=256x144:r={FPS}:d={SECONDS}"]
                    if check else ["-framerate", str(FPS), "-start_number", "0",
                                   "-t", str(SECONDS), "-i", str(FRAMES/"Take%04d.jpg")])
    grade = ["setsar=1", "fade=t=in:d=0.28", "fade=t=out:st=31.20:d=0.76", "format=yuv420p"]
    if not check:
        grade.insert(0, "scale=1920:1080:flags=lanczos:in_range=full:out_range=tv:"
                        "in_color_matrix=bt601:out_color_matrix=bt709")
    output = (["-movflags", "+frag_keyframe+empty_moov+default_base_moof", "-f", "mp4", "pipe:1"]
              if check else ["-movflags", "+faststart", str(target)])
    cmd = [ff, "-hide_banner", "-nostdin", "-loglevel", "error", "-xerror", "-y", *image_source,
           "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "pipe:0",
           "-map", "0:v:0", "-map", "1:a:0", "-t", str(SECONDS), "-vf", ",".join(grade),
           "-c:v", "libx264", "-threads", "6", "-crf", "16", "-preset", "fast",
           "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
           "-c:a", "aac", "-b:a", "224k", "-metadata", "title=TORRID · Working Vey", *output]
    return subprocess.run(cmd, input=audio.tobytes(), stdout=subprocess.PIPE, check=True).stdout


def inspect(target=None, blob=None):
    width = "256x144" if blob is not None else "1920x1080"
    scan = subprocess.run(
        [str(executable()), "-hide_banner", "-nostats", "-xerror", "-i",
         "pipe:0" if blob is not None else str(target), "-af", "volumedetect",
         "-progress", "pipe:1", "-f", "null", "-"],
        input=blob, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    log = scan.stderr.decode(errors="replace")
    frames = re.findall(rb"^frame=\s*(\d+)", scan.stdout, re.M)
    samples = re.findall(r"n_samples:\s*(\d+)", log)
    if (not frames or int(frames[-1]) != COUNT or not samples
            or abs(int(samples[-1])-2*SAMPLES) > 4096
            or not all(s in log for s in (width, "24 fps", "44100 Hz", "stereo", "Audio: aac"))):
        raise ValueError("Unexpected frame or stereo audio count\n"+log[-1700:])
    print(f"PASS {COUNT} frames, {width} at {FPS} fps, {SECONDS} s, 44.1 kHz stereo AAC")
    for line in log.splitlines():
        if "volume:" in line:
            print(line.partition("] ")[2])


def self_test():
    # A complete stereo render and low-resolution encode/decode in memory.
    rows = ["[test] TORRID CONTACT -1 0 0 0 1 0",
            "TORRID CONTACT 768 5 1 0 0 0", "TORRID CONTACT 6 17 0 1 1.0 0",
            "TORRID CONTACT 24 7 1 1 10 0", "TORRID CONTACT 24 0 0 0 2 nan"]
    for i in range(len(TRADES)):
        frame = 7+i*48
        rows.extend([f"TEST: TORRID CONTACT {frame} {i} 0 1 1.5 -1",
                     f"TEST: TORRID CONTACT {frame+14} {i} 0 0 1.8 .8",
                     f"TEST: TORRID CONTACT {frame+25} {i} 1 1 1.1 .4"])
    rows.append("TORRID CONTACT 32 6 1 0 2.1 .08")
    events = contacts(rows+rows)
    assert len(events) == 49
    dry = foreground(events[:1])
    start = round(events[0][0]*RATE/FPS)
    assert not np.any(dry[:start]) and not np.any(dry[start:start+800,1])
    assert np.max(abs(dry[start:start+1400,0])) > .12
    audio = mix(events)
    assert audio.shape == (SAMPLES,2) and np.max(np.abs(audio)) <= .859
    assert not np.any(audio[[0,-1]]) and np.isfinite(audio).all()
    inspect(blob=encode(audio))


def make_film():
    for frame in range(COUNT):
        path = FRAMES / f"Take{frame:04d}.jpg"
        if not path.is_file() or not path.stat().st_size:
            raise FileNotFoundError(path)
    with LOG.open(encoding="utf-8-sig", errors="replace") as stream:
        events = contacts(stream)
    if not events:
        raise ValueError(f"No usable TORRID CONTACT rows found in {LOG}")
    for shot in range(CUTS):
        selected = [row for row in events if row[0]//SHOT == shot]
        jobs = sum(row[2] for row in selected)
        print(f"Shot {shot+1}: {len(selected)-jobs} footfalls and {jobs} work contacts")
    audio = mix(events)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    # Only replace the prior preview after a complete decode, including audio.
    with tempfile.TemporaryDirectory(dir=DEST.parent) as stage:
        target = Path(stage) / DEST.name
        encode(audio, target)
        inspect(target)
        target.replace(DEST)
    print(f"{DEST} ({DEST.stat().st_size:,} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    self_test() if args.self_test else make_film()
