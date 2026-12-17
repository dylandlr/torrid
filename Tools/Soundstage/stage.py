"""Build a non-destructive Torrid listening scene. See README.md."""
import argparse
import base64
import json
import re
from pathlib import Path
import tempfile

import numpy as np
from scipy import signal

import bank as b
from bank import RATE, amp, check, db, seconds


def travel(path, t):
    frames = np.array([list(row)+([0] if len(row) == 4 else []) for row in path])
    check(frames.shape[1] == 5 and frames[0,0] == 0 and np.all(np.diff(frames[:,0]) > 0)
          and np.isfinite(frames).all() and np.all((frames[:,4] >= 0) & (frames[:,4] <= 1)), "Invalid movement")
    return [np.interp(t, frames[:,0], axis) for axis in frames.T[1:]]


def spatial(x, profile, curve, path):
    """Stereo reference with continuous fractional delays and changing head shadow."""
    t = np.arange(len(x))/RATE
    front, right, up, wall = travel(path, t)
    radius = np.sqrt(front**2 + right**2 + up**2)
    inner, outer, cutoff = profile
    u = np.clip((100*radius-inner)/(outer-inner), 0, 1)
    gain = np.interp(u, *np.transpose(curve)) * (1-.44*wall)
    pan = right / np.maximum(radius, .72)
    low = 20000 * (cutoff/20000)**u
    low = np.minimum(low, 20000 * (.12**wall))
    out = np.zeros((len(x), 2))
    for ear, side in enumerate([-1, 1]):
        shadow = np.maximum(-side*pan, 0)
        # Continuous arrival times avoid discrete shifts at control points.
        arrival = t + .00032*(1-side*pan)
        dry = np.interp(t, arrival, x, left=0, right=0)
        # Crossfade fixed one-pole low passes in log frequency.
        hz = np.log(low * .18**shadow * .64**(front < 0))
        bands = np.geomspace(250, 20000, 9)
        index = np.interp(hz, np.log(bands), np.arange(len(bands)))
        for i, f in enumerate(bands):
            weight = np.maximum(1-np.abs(i-index), 0)
            if weight.any():
                pole = np.exp(-2*np.pi*f/RATE)
                out[:,ear] += weight * signal.lfilter([1-pole],[1,-pole], dry)
        out[:,ear] *= gain*np.sqrt((1+.84*side*pan)/2)
    return out, out.mean(axis=1)*(.035+.135*u)


def response(room):
    decay, delay, high, wet = room
    rng = np.random.default_rng(194)
    t = np.arange(seconds(decay))/RATE
    noise = rng.normal(size=(len(t), 2))
    low = signal.sosfilt(signal.butter(2, 2450, fs=RATE, output="sos"), noise, axis=0)
    ir = low * .001**(t[:,None]/decay) + (noise-low)*.001**(t[:,None]/(decay*high))
    return np.pad(ir / np.linalg.norm(ir, axis=0)*wet, ((seconds(delay),0),(0,0)))


def mix(scene, sounds, params):
    n = scene["frames"]
    t = np.arange(n)/RATE
    duck = np.ones(n)
    bus = {k:np.zeros((n,2)) for k in ["Dialogue", "Effects", "Music", "Room"]}
    sends = np.zeros(n)
    for start, key, space, level, path in scene["events"]:
        check(-60 <= level <= 12 and np.isfinite(start), "Invalid event level or time")
        speech = key in scene["speech"]
        check((speech and space == "Voice") or (not speech and key in scene["effects"] and space != "Voice"),
              "Speech and effects must use separate buses")
        x = sounds[key].mean(axis=1)*amp(level)
        i = seconds(start)
        j = i+len(x)
        check(i >= 0 and j <= n, "Event extends outside phrase: "+key)
        dry, send = spatial(x, params["spaces"][space], params["curve"], path)
        bus["Dialogue" if speech else "Effects"][i:j] += dry
        sends[i:j] += send
        if speech:
            duck = np.minimum(duck, np.interp(t,[start-.19,start,j/RATE,j/RATE+.64],[1,.33,.33,1]))
    ir = response(params["rooms"][scene["room"]])
    for ch in range(2):
        bus["Room"][:,ch] = signal.oaconvolve(sends, ir[:,ch])[:n]
    intensity = np.interp(t, *np.transpose(scene["intensity"]))
    for key, part in scene["music"].items():
        weight = intensity[:,None] if part.get("dynamic") else 1
        bus["Music"] += sounds[key]*weight
    bus["Music"] *= duck[:,None]
    bus["Effects"] *= (.55+.45*duck[:,None])
    total = sum(bus.values())
    total *= np.interp(t, [0,.12,t[-1]-.8,t[-1]], [0,1,1,0])[:,None]
    return b.master(total, -19, -1.5), bus


def handoff(scene, data, faces, out):
    """Prepare a private, uninstalled bank. Point cues remain dual mono."""
    dest = out/"Unreal"
    dest.mkdir()
    safe_id = b.safe(scene["bank"])
    routes = {}
    used = {p.stem.casefold() for p in b.AUDIO.glob("*.wav")}
    def stage(name, x, **routing):
        check(name.casefold() not in used, "Would shadow existing cue "+name)
        used.add(name.casefold())
        raw = ((out/(routing["source"]+".wav")).read_bytes() if "source" in routing else b.encode(x))
        (dest/(name+".wav")).write_bytes(raw)
        routes[name] = dict(routing, sha256=b.sha(raw), frames=len(x))
    tracks = {}
    for key in scene["speech"]:
        node = safe_id+"_"+key
        tracks[node] = faces[key]
        stage("VO_"+node, data[key], source=key, node=node, profile="Voice", bus="Dialogue")
    for key in scene["effects"]:
        spaces = sorted({s for _,k,s,_,_ in scene["events"] if k==key})
        stage(safe_id+"_"+key, data[key], source=key, profiles=spaces, bus="Effects")
    # Matched samples share the same gain so a linear blend leaves common
    # instruments fixed and moves only the dynamic parts.
    calm = sum((data[k] for k,v in scene["music"].items() if not v.get("dynamic")),
               np.zeros((scene["frames"],2)))
    full = sum(data[k] for k in scene["music"])
    check(np.any(calm) and np.any(full), "Score needs a permanent bed")
    gain = min(amp(-24-b.integrated(full)), amp(-3.1)/max(b.peak(calm), b.peak(full)))
    for tag, x in [("Calm",calm),("Pursuit",full)]:
        stage(safe_id+"_"+tag, x*gain, bus="Music", bpm=scene["beat"], loop_frames=len(x))
    (dest/"speech.patch.json").write_text(json.dumps(dict(fps=50,stride=4,lines=tracks)))
    (dest/"routing.json").write_text(json.dumps(routes,indent=2))


def check_handoff(out, m):
    dest = out/"Unreal"
    routes = b.load(dest/"routing.json")
    tracks = b.load(dest/"speech.patch.json")
    check(tracks["fps"] == 50 and tracks["stride"] == 4, "Invalid face metadata")
    nodes = set()
    for key, row in routes.items():
        raw = (dest/(b.safe(key)+".wav")).read_bytes()
        x = b.decode(raw)
        check(b.sha(raw) == row["sha256"] and len(x) == row["frames"], "Delivery changed")
        if row["bus"] == "Music":
            check(len(x) == m["scene"]["frames"] and np.max(np.abs(x[-1]-x[0])) < .01,
                  "Unreal loop mismatch")
        else:
            check(np.array_equal(x[:,0], x[:,1]), "Point source must be dual mono")
            if row["bus"] == "Dialogue":
                node = row["node"]
                nodes.add(node)
                check(key == "VO_"+node and len(tracks["lines"][node]) == 4*((len(x)+881)//882+1),
                      "Voice and face timing differ")
    check(nodes == tracks["lines"].keys(), "Orphan speech timing")


def build(recipe):
    scene = b.load(recipe)
    params = b.profiles()
    beats = 4*scene["bars"]
    check(1 <= scene["bars"] <= 32 and 60 <= scene["beat"] <= 220, "Invalid score length")
    sec = 60/scene["beat"]
    scene["frames"] = seconds(beats*sec)
    check(0 < scene["frames"] <= RATE*90, "Scene must fit a 90-second review")
    points = np.asarray(scene["intensity"])
    check(points[0,0] == 0 and np.all(np.diff(points[:,0])>0) and np.all((points[:,1] >= 0)&(points[:,1] <= 1)),
          "Invalid intensity fade")
    check(scene["room"] in params["rooms"] and scene["music"], "Missing room or score")
    keys = [b.safe(k) for group in ("speech","effects","music") for k in scene[group]]
    check(len(set(k.lower() for k in keys) | {"twoknocks"}) == len(keys)+1, "Cue names collide")
    outputs, originals = b.proof()
    checked = set()
    data, index, faces, packed = {}, {}, {}, {}
    # Every run has a private directory, including failed runs. Only a run with
    # a final manifest and matching file digests is eligible for review.
    b.OUT.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="review-", dir=b.OUT))

    def emit(name, x, **meta):
        raw = b.encode(x)
        data[name] = y = b.decode(raw)
        p = out/(name+".wav")
        p.write_bytes(raw)
        packed[name] = base64.b64encode(raw).decode()
        index[name] = dict(meta, frames=len(y), lufs=round(b.integrated(y),2),
                           peak4x_db=round(float(db(b.peak(y))),2), sha256=b.sha(raw))
        return p

    def get(key):
        return b.effect(key, outputs, originals, checked)
    for key, layers in scene["effects"].items():
        refs = [dict(at=at, name=k, gain_db=gain, takes=outputs[k]["takes"],
                     master=outputs[k]["sha256"], contacts=outputs[k].get("events_s", []))
                for at,k,gain in layers]
        emit(key, b.layers(layers, get), bus="Effects", provider="ElevenLabs", layers=refs)
    for key, spec in scene["speech"].items():
        x, meta = b.voice(spec)
        path = emit(key, x, bus="Dialogue", **meta)
        faces[key] = b.face(path, key, meta["text"])
    for key, x in b.compose(scene, beats, sec).items():
        emit(key, x, bus="Music", composer="Torrid", loop_frames=len(x))
    final, buses = mix(scene, data, params)
    for key,x in buses.items():
        if np.max(np.abs(x)) > 0:
            (out/("bus-"+key+".wav")).write_bytes(b.encode(x))
    reference = b.encode(final)
    (out/"TwoKnocks.wav").write_bytes(reference)
    master = b.decode(reference)
    report = dict(lufs=round(b.integrated(master), 2), peak4x_db=round(float(db(b.peak(master))),2))
    check(report["peak4x_db"] <= -1.4 and -23 <= report["lufs"] <= -18.9, "Review mix out of bounds")
    (out/"articulation.json").write_text(json.dumps(dict(fps=50,stride=4,lines=faces)))
    payload = dict(scene=scene, params=params, clips=packed, text={k:index[k]["text"] for k in faces})
    html = b.read(b.HERE/"stage.html").replace("/*DATA*/null",json.dumps(payload).replace("<",r"\u003c"))
    (out/"Listen.html").write_text(html, encoding="utf-8")
    handoff(scene, data, faces, out)
    files = {p.relative_to(out).as_posix():b.sha(p.read_bytes()) for p in out.rglob("*") if p.is_file()}
    manifest = dict(scene=scene, profiles=params, cues=index, mix=report, files=files)
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2,allow_nan=False))
    verify(out)
    print(out, report)
    return out


def verify(out):
    m = b.load(out/"manifest.json")
    check(set(m["files"]) == {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()
                              and p != out/"manifest.json"}, "Unexpected or missing output")
    check(m["profiles"] == b.profiles(), "Runtime spatial profiles changed")
    for name, digest in m["files"].items():
        check((out/name).resolve().is_relative_to(out.resolve()) and b.sha((out/name).read_bytes()) == digest,
              "Changed output "+name)
    check_handoff(out, m)
    outputs, originals = b.proof()
    verified = set()
    for name, row in m["cues"].items():
        if row["bus"] == "Effects":
            for layer in row["layers"]:
                k = layer["name"]
                b.effect(k, outputs, originals, verified)
                check(outputs[k]["sha256"] == layer["master"], "New master for "+k)
        if row["bus"] == "Dialogue":
            _, meta = b.voice(m["scene"]["speech"][name])
            check(all(row[k] == v for k,v in meta.items()), "Fish take changed")
        x = b.decode((out/(b.safe(name)+".wav")).read_bytes())
        check(len(x)==row["frames"] and row["peak4x_db"] <= -2.9, "Cue failed level or timing check")
        if row["bus"] == "Music":
            check(len(x)==m["scene"]["frames"] and np.max(np.abs(x[-1]-x[0])) < .01, "Loop seam "+name)
        else:
            b.validate_mono(x)
    print("Verified", len(m["cues"]), "cues and",len(m["files"]),"review files")


def engine(log):
    text = b.read(log)
    run = text.rsplit("TORRID SPATIAL stereo=",1)[-1]
    meters = re.findall(r"TORRID SPATIAL left ([\d.]+)/([\d.]+) right ([\d.]+)/([\d.]+) distant ([\d.]+)/([\d.]+)",run)
    check(meters and run.startswith("2 point=1 playing=1 spatial=1 attached=1 location=1 initial=1")
          and "moved=1 fixed=1" in run and "TORRID SPATIAL PASS" in run and "TORRID SPATIAL FAIL" not in run,
          "Incomplete or failed spatial run: "+log.name)
    rows = re.findall(r"TORRID SPATIAL profile (\d+) near ([\d.]+) mid ([\d.]+) far ([\d.]+)", run)
    check(sorted(int(r[0]) for r in rows)==list(range(len(b.profiles()["spaces"]))) and
          all(float(a)>.99 and .1<float(c)<.7 and float(d)<.001 for _,a,c,d in rows), "Profile failure")
    ll,lr,rl,rr,_,far = map(float,meters[-1])
    check(ll>2*lr and rr>2*rl and 0<far<.45*rr, "Stereo separation or attenuation failure")
    print(log.name, "PASS. Distant right energy", round(far/rr*100,2), "% of near right")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--build",type=Path)
    group.add_argument("--verify",type=Path)
    group.add_argument("--engine",type=Path)
    group.add_argument("--audit",action="store_true")
    opts = parser.parse_args()
    if opts.build:
        build(opts.build)
    elif opts.verify:
        verify(opts.verify)
    elif opts.engine:
        engine(opts.engine)
    else:
        b.audit()
