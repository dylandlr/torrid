"""Local-only Torrid cue preparation and source checks. Never calls a provider."""
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import wave

import numpy as np
from scipy import signal
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
import acoustics
import articulation
import score
from trailer_score import loudness

ART = ROOT / "Art"
AUDIO = ROOT / "Content/AudioSource"
PROOF = ROOT / "Saved/Studio/sound/Masters/Provenance.json"
OUT = ROOT / "Saved/Soundstage"
RATE = 44100
MUSIC = set("StreetSong Undercroft Deck Quay Eclipse End BellDrive".split())


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(p):
    return p.read_text(encoding="utf-8-sig")


def load(p):
    return json.loads(read(p))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def safe(key):
    check(isinstance(key, str) and re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,60}", key), "Invalid cue name")
    return key


def amp(db):
    return 10 ** (db / 20)


def db(x):
    return 20 * np.log10(np.maximum(1e-12, x))


def seconds(t):
    return round(t * RATE)


def stereo(x):
    return np.repeat(x[:, None], 2, axis=1) if x.ndim == 1 else x


def encode(x):
    check(np.isfinite(x).all() and np.max(np.abs(x)) < 1, "Invalid or overloaded PCM")
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setparams((2, 2, RATE, 0, "NONE", ""))
        w.writeframes(np.rint(stereo(x) * 32767).astype("<i2").tobytes())
    return out.getvalue()


def decode(b):
    # TidePcm::IsClip consumes a fixed 44-byte header. Reject even valid WAVs
    # with extra chunks, as well as short data or incorrect byte rates.
    fmt = bytes.fromhex("57415645666d7420100000000100020044ac000010b102000400100064617461")
    check(b[:4] == b"RIFF" and len(b) > 44 and len(b) % 4 == 0 and b[8:40] == fmt
          and int.from_bytes(b[4:8], "little") == len(b)-8
          and int.from_bytes(b[40:44], "little") == len(b)-44, "Invalid Tide PCM")
    return np.frombuffer(b, "<i2", offset=44).reshape(-1, 2).astype("f") / 32768


def peak(x):
    return float(np.max(np.abs(signal.resample_poly(x, 4, 1, axis=0))))


def integrated(x):
    # Existing K-weighted project meter expects complete 100 ms hops.
    pad = max(17640, ((len(x)+4409)//4410)*4410)-len(x)
    return float(loudness(np.pad(stereo(x), ((0, pad), (0, 0)))))


def master(x, target, ceiling=-3):
    check(np.isfinite(x).all() and np.max(np.abs(x)) > .0001, "Silent or invalid source")
    delta = min(target-integrated(x), ceiling-db(peak(x)))
    check(np.isfinite(delta), "Unmeasurable source")
    return x * amp(delta)


def validate_mono(x):
    mid = x.mean(axis=1)
    ratio = db(np.linalg.norm(mid) / max(1e-10, np.linalg.norm(x) / np.sqrt(2)))
    check(ratio > -9, "Point source loses more than 9 dB when folded to mono")
    return mid


def proof():
    p = load(PROOF)
    check(p["provider"] == "ElevenLabs" and p["complete"], "Incomplete ElevenLabs inventory")
    originals = {}
    for group in p["sources"].values():
        for row in group:
            key = row["id"]
            check(re.fullmatch("[A-Za-z0-9_-]+", key), "Invalid source ID")
            check(originals.setdefault(key, row["sha256"]) == row["sha256"], "Conflicting take digest")
    return p["outputs"], originals


def effect(name, outputs, originals, verified):
    safe(name)
    check(name not in MUSIC and not name.startswith(("Trial", "VO_")) and name in outputs,
          "Use a verified ElevenLabs effect only: " + name)
    row = outputs[name]
    b = (AUDIO/(name+".wav")).read_bytes()
    check(sha(b) == row["sha256"] and row["takes"], "Recheck installed effect " + name)
    for key in row["takes"]:
        check(key in originals, "Missing ElevenLabs source")
        if key not in verified:
            path = ART/"ElevenEffects/Originals"/(key+".mp3")
            check(sha(path.read_bytes()) == originals[key], "Corrupt ElevenLabs source for " + name)
            verified.add(key)
    x = decode(b)
    check(len(x) == row["frames"], "Effect timing changed")
    return x


def layers(recipe, get):
    clips = []
    for offset, key, level in recipe:
        check(0 <= offset <= 30 and -60 <= level <= 12, "Invalid layer")
        clips.append((seconds(offset), validate_mono(get(key)) * amp(level)))
    y = np.zeros(max(i+len(x) for i, x in clips))
    for i, x in clips:
        y[i:i+len(x)] += x
    return master(y, -23)


def voice(spec):
    brief = (ART/spec["brief"]).resolve()
    take = safe(spec["take"])
    check(brief.is_relative_to(ART.resolve()) and brief.suffix == ".json", "Invalid Fish brief")
    info = load(brief)
    rec = load(brief.with_suffix(".ledger.json"))[take]
    args = dict(voice_id=info["voice"], model=info["model"], text=info["lines"][take])
    check(sha(json.dumps(args).encode()) == rec["digest"], "Fish brief and booked take differ")
    b = (brief.parent/(take+".wav")).read_bytes()
    check(sha(b) == rec["sha256"], "Unverified Fish source")
    sr, raw = wavfile.read(io.BytesIO(b))
    check(raw.dtype == np.int16 and sr == 48000 and raw.ndim == 1, "Expected fish_batch mono PCM")
    x = signal.resample_poly(raw / 32768., 147, 160)
    # No trim, time stretch, spatial effects or baked speaking-tube processing.
    x = signal.sosfilt(signal.butter(2, 65, "highpass", fs=RATE, output="sos"), x)
    meta = dict(provider="Fish Audio", take=take, source_sha256=sha(b), **args)
    return master(x, -20), meta


def face(path, key, text):
    f = articulation.features(path)
    pose = articulation.pose(f, articulation.align(articulation.gestures(text), f))
    articulation.check(key, f, pose)
    check(len(pose) <= 6000, "Speech exceeds Tide gesture capacity")
    return pose.ravel().tolist()


def compose(recipe, beats, beat):
    n = seconds(beats*beat)
    result = {}
    for key, part in recipe["music"].items():
        safe(key)
        # Independent seeds mean adding an instrument never changes another take.
        seed = recipe["seed"] + int(sha(key.encode())[:8], 16)
        score.rng = acoustics.rng = np.random.default_rng(seed)
        x = np.zeros((n, 2))
        pan = part["pan"]
        check(-1 <= pan <= 1, "Invalid instrument position")
        balance = np.sqrt([1-pan, 1+pan])
        step = part.get("repeatBeats", beats)
        check(step > 0 and beats % step == 0, "Pattern must divide phrase")
        for at, midi, length, gain in part["notes"]:
            check(0 <= at < step and 0 < length <= beats and 24 <= midi <= 96, "Invalid score note")
            instrument = part["instrument"]
            check(instrument in ("felt", "bow", "toy"), "Unknown instrument")
            note = (score.bow(midi, length*beat) if instrument == "bow"
                    else acoustics.felt(midi, length*beat, instrument == "toy"))
            for start in range(0, beats, step):
                # Wrap ringing tails across the loop boundary with no retrigger.
                index = (np.arange(len(note)) + seconds((start+at)*beat)) % n
                np.add.at(x, index, note[:, None]*gain*balance)
        result[key] = master(x, part["db"], -6)
    return result


def profiles():
    # Consume the project's authored numbers and fail on unrecognized table edits.
    cpp = read(ROOT/"Source/Torrid/TideAudio.cpp")
    header = read(ROOT/"Source/Torrid/TideAudio.h")
    def rows(name, keys):
        table = cpp.split(name+"[] = {", 1)[1].split("};", 1)[0]
        data = [[float(s.strip().rstrip("f")) for s in row.split(",")]
                for row in re.findall(r"\{([^{}]+)\}", table)]
        return dict(zip(keys, data, strict=True))
    names = header.split("enum class ESpace", 1)[1].split("{", 1)[1].split("Count", 1)[0]
    spaces = rows("Ranges", re.findall(r"\w+", names))
    rooms = rows("Spaces", re.findall(r'(?m)^\s*\{TEXT\("(\w+)"\)', cpp.split("Locations[] = {")[1].split("};")[0]))
    curve = [[float(v) for v in pair] for pair in re.findall(r"Curve->AddKey\(([\d.]+)f, ([\d.]+)f\)", cpp)]
    check(len(curve) >= 2 and curve[0] == [0,1] and curve[-1] == [1,0], "Unknown attenuation curve")
    return dict(spaces=spaces, rooms=rooms, curve=curve)


def audit():
    outputs, originals = proof()
    verified = set()
    seen = set()
    counts = dict(music=0, speech=0, effects=0)
    for p in sorted(AUDIO.glob("*.wav")):
        name = p.stem
        if name in MUSIC or name.startswith(("Trial", "VO_")):
            x = decode(p.read_bytes())
            counts["music" if name in MUSIC else "speech"] += 1
        else:
            x = effect(name, outputs, originals, verified)
            validate_mono(x)
            seen.add(name)
            counts["effects"] += 1
        check(np.isfinite(x).all() and np.max(np.abs(x)) > .0001, "Empty file " + name)
    check(seen == outputs.keys()-{"Crick"} and all((AUDIO/(k+".wav")).exists() for k in MUSIC),
          "Missing installed cues")
    reserved = sum(int(row["reserved"]) for p in ART.rglob("*.ledger.json") for row in load(p).values())
    print(counts, len(verified), "unique verified effect takes. Fish reservations", reserved, "/ 1000")
    return counts
