"""Local audition edits of authenticated Fish takes. No network or runtime writes."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
from scipy.ndimage import map_coordinates

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
import articulation as face

# Original low-energy windows in centiseconds and change in milliseconds.
# Each directed inflection is (time in original seconds, radius, cents, dB).
# Tiny local changes in playback speed link emphasis to timing.
CUTS = {
    "Sef0": ([(209,270,-300)], [(1.79,.24,-22,-.9),(3.91,.28,23,.8),(5.68,.24,-27,-1)]),
    "Sef1": ([(111,170,-245),(357,374,-65)], [(.83,.13,31,.6),(3.21,.25,-30,-.8),(4.31,.31,21,1)]),
    "Sef2": ([(213,250,95)], [(1.84,.19,-22,-.7),(2.89,.21,24,.9),(3.78,.23,-33,-1.4)]),
    "SefPail": ([(109,129,82)], [(.88,.17,-25,-.5),(1.59,.19,16,.45),(2.34,.22,-29,-1.65)]),
    "SefQueue": ([(112,129,-58)], [(.69,.19,22,.95),(1.56,.2,12,.5),(2.51,.23,-24,-.85)]),
    "SefTap": ([(115,124,230),(181,199,115)], [(.68,.18,19,.75),(1.58,.15,32,.2),(2.8,.26,-24,-1.35)]),
    "Bell_Brine": ([(51,71,70),(162,197,120)], [(.36,.12,19,0),(1.32,.21,-16,-1),(2.43,.21,27,.7)]),
    "Below_Brine": ([(94,128,140)], [(.25,.15,23,1),(1.67,.18,-21,-1.65),(2.12,.12,-28,-2)]),
    "Signal_Brine": ([(36,67,105),(160,180,-104)], [(.16,.1,28,.85),(1.39,.16,17,.55),(2.18,.14,-21,-1)]),
    "Bell_Marl": ([(114,175,-265)], [(.85,.21,-20,-.55),(2.11,.23,-17,-1),(3.67,.26,-24,-1.5)]),
    "Below_Marl": ([(125,159,-225)], [(.98,.2,-23,0),(1.85,.19,27,1),(2.72,.18,-19,-.55)]),
    "Signal_Marl": ([(81,136,-182)], [(.56,.14,-13,-1),(1.62,.16,23,.6),(2.16,.16,-24,-.4)])
}


def edit(x, gaps, gestures):
    t = np.arange(len(x))/48000
    cents, gain = np.zeros_like(t), np.zeros_like(t)
    for centre, width, pitch, level in gestures:
        shape = .5 + .5*np.cos(np.pi*np.minimum(1, abs(t-centre)/width))
        cents += shape*pitch
        gain += shape*level
    clock = np.cumsum(2**(-cents/1200))
    clock -= clock[0]
    src = np.interp(np.arange(int(clock[-1])+1), clock, np.arange(len(x)))
    y = map_coordinates(x*10**(gain/20), [src], order=3, mode="nearest")
    marks = []
    for left, right, ms in reversed(gaps):
        a,b = (int(clock[k*480]) for k in (left,right))
        step, fade = ms*48, 240
        # Pick quiet boundaries. Preserve the original inhales around them.
        size = max(0,-step)
        choices = range(a,b-size-fade,48)
        def energy(i):
            return np.mean(y[i:i+fade]**2 + y[i+size:i+size+fade]**2)
        i = min(choices,key=energy)
        if energy(i) > .0001:
            raise ValueError("Review edit boundary")
        w = np.sin(np.linspace(0,np.pi/2,fade))**2
        if step > 0:
            y = np.r_[y[:i],y[i:i+fade]*(1-w),np.zeros(step-fade),y[i:i+fade]*w,y[i+fade:]]
        else:
            y = np.r_[y[:i],y[i:i+fade]*(1-w)+y[i+size:i+size+fade]*w,y[i+size+fade:]]
        marks.append([left,right,ms])
    return y, marks[::-1]


def stereo(x):
    pcm = resample_poly(x,147,160)
    pcm *= .85/max(abs(pcm))
    return np.repeat(np.rint(32767*pcm).astype('<i2')[:,None],2,axis=1)


def render():
    tracks, waves = {}, {}
    for folder in ("Motion","Player/Brine","Player/Marl"):
        for ledger in sorted((ROOT/"Art"/folder).glob("*.ledger.json")):
            entries = json.loads(ledger.read_text(encoding="utf-8-sig"))
            brief = json.loads(ledger.with_name(ledger.name.replace(".ledger","")).read_text(encoding="utf-8-sig"))
            for name in sorted(entries.keys() & CUTS.keys()):
                raw = (ledger.parent/(name+".wav")).read_bytes()
                sha = hashlib.sha256(raw).hexdigest()
                if entries[name]["sha256"] != sha or name in tracks:
                    raise ValueError(name)
                rate, data = wavfile.read(io.BytesIO(raw))
                if (rate,data.ndim,data.dtype) != (48000,1,np.dtype("int16")):
                    raise ValueError(name)
                x = data.astype(float)/32768
                y, marks = edit(x,*CUTS[name])
                pcm = stereo(y)
                out = io.BytesIO()
                wavfile.write(out,44100,pcm)
                waves[name+".wav"] = out.getvalue()
                f = face.features(io.BytesIO(out.getvalue()))
                line = re.sub(r"\[.*?\]", "", brief["lines"][name]).strip()
                pose = face.pose(f,face.align(face.gestures(line),f))
                rest = face.check(name,f,pose)
                tracks[name] = dict(provider="Fish Audio",voice=brief["voice"],model=brief["model"],
                    source=sha,words=line,frames=len(pcm),edits=marks,face=pose.ravel().tolist())
                print(name,round(len(x)/rate,3),round(len(pcm)/44100,3),rest,"silent frames")
                if name in ("SefTap","Below_Brine","Below_Marl"):
                    pair = np.vstack([stereo(x),np.zeros((26460,2),dtype='<i2'),pcm])
                    buf = io.BytesIO()
                    wavfile.write(buf,44100,pair)
                    waves[name+"_AB.wav"] = buf.getvalue()
    if tracks.keys()!=CUTS.keys():
        raise ValueError("Fish take missing")
    waves["cues.json"] = json.dumps(dict(fps=face.FPS,stride=4,lines=tracks),allow_nan=False).encode()
    return waves


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render",action="store_true",help="Create Auditions once. Default checks in memory.")
    args = parser.parse_args()
    files = render()
    dest = HERE/"Auditions"
    if args.render:
        dest.mkdir()
        for name,blob in files.items():
            with (dest/name).open("xb") as out:
                out.write(blob)
    if dest.exists():
        for name,blob in files.items():
            if (dest/name).read_bytes()!=blob:
                raise ValueError(name+" differs from the current edit")
        print("Verified",len(files),"files")

