"""Offline mastering of approved ElevenLabs effect recordings for Torrid.

python -B Tools/eleven_master.py                  # available groups only
python -B Tools/eleven_master.py --verify         # audit saved PCM and sources
python -B Tools/eleven_master.py --require-all    # release gate
There is no upload, synthesis, voice path or installation step. The existing
game files supply only sample counts. All mastering happens under Saved.
"""
from pathlib import Path
from collections import defaultdict
import argparse
import hashlib
import json
import re
import struct
import subprocess
import wave

import numpy as np
from scipy import ndimage, signal

import acoustics
import bell
import footfall
import market_score
import score
import service_audio
import trailer_score
from movies import executable

ROOT = Path(__file__).resolve().parents[1]
TAKES = ROOT / 'Art/ElevenEffects'
OUT = ROOT / 'Saved/Studio/sound/Masters'
REPORT = OUT / 'Provenance.json'
R = 44100
FOLEY_FILE = TAKES / 'Arrangements.json'
FOLEY = json.loads(FOLEY_FILE.read_text(encoding='utf-8-sig'))
# Explicit allowlist. No VO, Trial dialogue, area scores, BellDrive or End.
GROUPS = {name: [name] for name in """
Alarm BreakWing Chamber ChargeDew Chime CrescentArc Fanburst Find Flask FullToll
Gate IronPeal Lift MothCall Overture PortHorn PortPaddle PortPiston PortWhistle
Rain Reveal Select Shard SlipWind Starshot StillHour StormWings StrikeGlass
WardBird WardChime WardCoin WardHammer WardLoom WardWood WorksDew WorksMole
WorksPorter WorksSweep Crick""".split()}
GROUPS['Pulse'] = ['Pulse', 'PulseDeck', 'PulseQuay', 'PulseStone']
GROUPS['Bell'] = list(bell.RHYTHMS)
for floor in ('Court', 'Deck', 'Stone', 'Quay'):
    key = 'Step' + floor
    GROUPS[key] = ['Step' if floor == 'Court' else key, key+'2', key+'3']
for key, _, _, _ in footfall.inventory():
    GROUPS.setdefault(key[:-1], []).append(key)
NAMES = {n for names in GROUPS.values() for n in names}
ALIASES = {k.casefold(): k for k in GROUPS}
ALIASES.update(selectjob='Select', step='StepCourt')
assert len(NAMES) == 106 and sum(map(len, GROUPS.values())) == 106
# RMS targets in dBFS and soft peak limits. Honor existing per-bus gain staging.
MIX = {
    'Walk': (-23.7, .421), 'Step': (-27, .313), 'Select': (-27, .32),
    'WardBird': (-33, .17), 'WardChime': (-30, .24), 'WardHammer': (-32, .34),
    'WardWood': (-32, .28), 'WardLoom': (-29, .33), 'WardCoin': (-34, .22),
    'PortPaddle': (-25, .24), 'PortPiston': (-27, .245), 'Port': (-21, .36),
    'Works': (-29, .285), 'StormWings': (-22, .78), 'Crick': (-23, .7),
    'Rain': (-26, .519), 'Pulse': (-21, .511), 'Lift': (-20, .517),
    'Chime': (-21, .56), 'Gate': (-20, .555), 'Find': (-20, .518),
    'Reveal': (-21, .547), 'Alarm': (-20, .518), 'Bell': (-20, .562),
}
# Contact points are in seconds from the animation event.
STROKES = {
    'WorksDew': (.009, .045, .29, .636, .94, 1.197, 1.443, 1.58, 1.795, 2.183),
    'WorksSweep': (.014, .114, .423, .776, 1.086, 1.383, 1.722, 2.112),
    'WorksPorter': (.011, .081, .863, 1.316, 1.505, 1.587, 1.669),
    'WorksMole': (.013, .044, .568, .978, 1.006, 1.792, 2.051),
    'WardChime': (.07, 1.48), 'WardBird': (.08, .41, .67, 1.75, 2.08),
    'WardHammer': (.08, .61, 1.08, 2.23),
    'WardLoom': (.12, .42, .83, 1.13, 1.55, 1.85, 2.28, 2.58),
    'WardWood': (.15, .38, 1.09, 1.55, 2.5),
    'WardCoin': (.1, .28, .35, .88, 1.12, 1.87),
    'PortPiston': (0., .087, .17), 'PortPaddle': (0., .138, .266, .348),
    'Gate': (.0, .127, .39, 2.75, 2.86), 'Alarm': (.043, .289),
    'Overture': (1.92, 4.38, 8., 8.14, 10.81, 12.75, 14.17),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def frames(name):
    if name == 'Crick':
        return 288000
    assert name in NAMES
    with wave.open(str(ROOT/'Content/AudioSource'/(name+'.wav')), 'rb') as w:
        assert w.getparams()[:3] == (2, 2, R)
        return w.getnframes()


def destination(name):
    assert name in NAMES
    return OUT / (name + ('.pcm' if name == 'Crick' else '.wav'))


def manifests():
    pool = defaultdict(list)
    seen = set()
    for src in sorted(TAKES.glob('*.json')):
        try:
            rows = json.loads(src.read_text(encoding='utf-8-sig'))
        except (ValueError, OSError):
            print('Pending manifest', src.name)
            continue
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict):
                continue
            key = ALIASES.get(str(row.get('key')).casefold())
            uid = row.get('id', '')
            if not key or not isinstance(uid, str) or not re.fullmatch(r'[a-zA-Z0-9_-]{3,128}', uid):
                continue
            path = TAKES/'Originals'/(uid+'.mp3')
            if not path.is_file() or path.stat().st_size < 512 or uid in seen:
                continue
            data = path.read_bytes()
            pool[key].append(dict(id=uid, source=src.name, key=row['key'],
                                  model=row.get('model'), prompt=row.get('prompt'),
                                  length=row.get('length'), sha256=digest(data)))
            seen.add(uid)
    return pool


def rms(x):
    return max(1e-12, np.sqrt(np.mean(x*x)))


def peak(x):
    return max(1e-12, np.abs(x).max())


def hp(x, hz, rate=R):
    return signal.sosfilt(signal.butter(2, hz, 'highpass', fs=rate, output='sos'), x, axis=0)


def lp(x, hz):
    return signal.sosfilt(signal.butter(2, hz, fs=R, output='sos'), x, axis=0)


def fade(x, start=.001, end=.02):
    a = min(len(x), max(2, round(R*start)))
    b = min(len(x), max(2, round(R*end)))
    x[:a] *= np.sin(np.linspace(0, np.pi/2, a))[:, None]**2
    x[-b:] *= np.cos(np.linspace(0, np.pi/2, b))[:, None]**2
    x[0] = x[-1] = 0
    return x


def put(dest, src, at, gain=1., pan=0.):
    i = round(at*R)
    n = min(len(src), len(dest)-i)
    if n > 0:
        dest[i:i+n] += src[:n] * (gain * np.sqrt([1-pan, 1+pan]))


def decode(row, key):
    path = TAKES/'Originals'/(row['id']+'.mp3')
    args = [str(executable()), '-nostdin', '-v', 'error', '-threads', '1',
            '-f', 'mp3', '-i', str(path), '-vn', '-t', '90', '-ac', '2',
            '-ar', str(R), '-f', 'f32le', 'pipe:1']
    out = subprocess.run(args, check=True, capture_output=True, timeout=45)
    x = np.frombuffer(out.stdout, '<f4').reshape(-1, 2).astype('f8')
    if len(x) < R//9 or not np.isfinite(x).all() or peak(x) < .001:
        raise ValueError('empty or silent take')
    x = hp(x, 32 if key.startswith(('Walk','Step')) else 24)
    # Find significant attacks on 5 ms windows. Prefer the first clean event
    # over a louder subsequent rattle, keeping a few ms of natural lead-in.
    block = 220
    level = np.sqrt(np.mean(x[:len(x)//block*block].reshape(-1, block*2)**2, axis=1))
    top = max(level)
    first = int(np.flatnonzero(level >= .13*top)[0])
    if key.startswith(('Walk','Step')) or key in ('Bell','Select','Pulse'):
        first = int(np.flatnonzero(level >= .31*top)[0])
        while first > 0 and level[first-1] > .045*top:
            first -= 1
    i = max(0, first*block - 160)
    active = x[i:]
    target = min(len(active), frames(GROUPS[key][0]))
    vol = rms(active[:target])
    # Rank on usable attack, clipping, foreground-to-floor ratio and whether
    # the selected event fits the original cue. Never average independent takes.
    floor = np.percentile(level, 12)
    snr = np.clip(20*np.log10(top/max(1e-8, floor)), 0, 45)
    quality = min(0., 20*np.log10(vol/peak(active[:target])) + 12)
    quality -= min(12., 600*np.mean(abs(x) > .995))
    if key in ('Rain', 'StormWings', 'Crick', 'Overture'):
        quality += 15*np.percentile(level, 10)/top + min(2, len(x)/R/4)
    else:
        quality += .08*snr - min(1, i/R)
        quality -= 4*max(0, 1-len(active)/frames(GROUPS[key][0]))
        quality -= 2*rms(active[max(0, target-1323):target])/top
        if key == 'Bell':
            quality += 10*min(1, rms(active[8820:17640])/top) if len(active)>17640 else -10
    return dict(row=row, quality=round(float(quality), 6), onset=i, audio=x/peak(x))


def portion(take, n, trim=True):
    a = take['onset'] if trim else 0
    value = take['audio'][a:a+n].copy()
    if len(value) < n:
        value = np.pad(fade(value, end=.012), ((0, n-len(value)), (0, 0)))
    return value


def loop(takes, n):
    # Overlap consecutive takes on equal-power curves. A final overlap
    # connects the end back to sample zero without fading through silence.
    if abs(len(takes[0]['audio'])-n) < R//15:
        # Preserve the phase of a full-length animation take. Extend only
        # encoder padding if necessary, and undo the 24 Hz high-pass startup.
        src = takes[0]['audio']
        x = np.take(src, np.arange(n), axis=0, mode='wrap')
        # A short transition around the loop start preserves mechanical beats.
        b = round(.009*R)
        weights = np.cos(np.linspace(0, np.pi/2, b))[:, None]**2
        half_jump = (x[0]-x[-1])/2
        x[:b] -= half_jump*weights
        x[-b:] += half_jump*weights[::-1]
        return x, [takes[0]]
    blend = min(R*2, n//7, min(len(t['audio']) for t in takes)//5)
    curves = np.linspace(0, np.pi/2, blend)[:, None]
    x = np.empty((n+blend, 2))
    end = 0
    used = []
    while end < len(x):
        t = takes[len(used) % len(takes)]
        src = t['audio']
        # Prevent the 15 s weather bed from retriggering at a fixed cadence.
        # Move the splice by a different amount on each subsequent pass.
        if used and n > 20*R:
            offset = round(len(src)*(.12, .04, .18, .08)[len(used)%4])
            src = src[offset:, ::-1 if len(used)%2 else 1]
        src = src / rms(src)
        start = max(0, end-blend)
        size = min(len(src), len(x)-start)
        if end:
            x[start:end] = x[start:end]*np.cos(curves) + src[:blend]*np.sin(curves)
        x[end:start+size] = src[end-start:size]
        end = start+size
        used.append(t)
    x[:blend] = x[n:]*np.cos(curves) + x[:blend]*np.sin(curves)
    return x[:n], used

def bell_signal(name, take):
    # One physical bell across all three puzzle signals. The short blows
    # are damped at the prescribed open time. The pilot replies from the quay.
    seconds, strikes = bell.RHYTHMS[name]
    x = np.zeros((round(seconds*R), 2))
    strike = portion(take, 2*R)
    # Reduce differences in the clapper peak and early ring without flattening
    # the later natural decay. No replacement oscillator or noise bed.
    power = ndimage.uniform_filter1d(np.mean(strike**2, axis=1), 2425)
    strike /= (np.maximum(power, .0025*max(power))**.34 * max(power)**.16)[:, None]
    strike = .33*np.tanh(.34*strike)
    stamp = np.arange(len(strike))/R
    for j, (at, length, strength) in enumerate(strikes):
        gate = np.exp(-.82*stamp - 54*np.maximum(0, stamp-length))
        body = fade(strike*gate[:, None], .001, .17)
        put(x, body, at, strength, .09*(-1)**j)
        put(x, lp(body, 4600), at+.077, .10*strength, -.47*(-1)**j)
    events = [s[0] for s in strikes]
    if name == 'BellCall':
        pilot = signal.resample_poly(strike, 2, 3, axis=0)
        pilot = fade(lp(pilot, 3600), .006, .41)
        put(x, pilot, bell.ANSWER, .52, .44)
        put(x, pilot, bell.ANSWER+.193, .133, -.61)
        events.append(bell.ANSWER)
    return x, events


def pulse(name, take, n):
    # Preserve a common heartbeat. Reflection times and bandwidth distinguish
    # the open court, wooden ferry, market awnings and long vaulted chapel.
    cutoff, delay, decay, pan = {
        'Pulse': (4800, .081, .31, .23), 'PulseDeck': (2100, .054, .42, -.37),
        'PulseQuay': (6200, .138, .39, .62), 'PulseStone': (3150, .217, .58, -.51)
    }[name]
    x = np.zeros((n, 2))
    src = fade(portion(take, round(1.05*R)), .001, .22)
    events = [0, .174, 1.12, 1.294]
    for at, amp in zip(events, (1., .51, .39, .19)):
        put(x, src, at, amp)
        shadow = lp(src, cutoff)
        for i in range(1, 10):
            put(x, shadow, at+delay*i, amp*decay**i, pan*(-1)**i)
    return x, events


# Auditioned choices. Exclude the sustained buzz in the fourth deck take.
# Derived shoe groups only apply until a dedicated take is available.
DERIVED = {'WalkBoot','WalkHeel','StepStone','StepCourt'}
DECK_NOISE = 'cuQTQ7GFUCqgqj74qlsk'
CICADA = ['YahlEFaUgchWdwHMm5DO','7Vasq7b6opqQ6LoJmOTP','8Mqg1j8GzvF8tJsuurOB']

def flight(takes,n):
    # Two close, narrow mechanical passes over a dimmer distant wing cloud.
    pool={i['row']['id']:i for i in takes}
    chosen=[pool[k] for k in CICADA if k in pool]
    if len(chosen)<2:return portion(takes[0],n,False),[takes[0]]
    sec=np.arange(n)/R
    bed=np.zeros((n,2))
    for j,take in enumerate(chosen):
        a=portion(take,n,False)
        air=lp(a,(5500,6900,4100)[j])
        air/=rms(air)
        drift=np.sin(2*np.pi*sec*(.143,.112,.073)[j]+j*2.)
        motion=(.38,.51,.21)[j]*drift
        stereo=np.sqrt(np.stack((1.-motion,1.+motion),axis=1))
        envelope=.35+.55*np.exp(-((sec-(2.15,6.42,4.1)[j])/(1.48,1.84,3.87)[j])**2)
        bed+=stereo*air*envelope[:,None]*(.9,.8,.32)[j]
    return fade(bed,.035,.29),chosen

def street_contact(key,takes,j,n):
    # Real heel, sole and cloth recordings aligned separately. Preserve the
    # attack at frame zero and leave room for the game's own pitch variation.
    deck,sole,cloth=([t for t in takes if t['row']['key']==k] for k in ('StepDeck','WalkSoft','WalkCloth'))
    h=deck[(j+1)%len(deck)]
    s=sole[(j+2)%len(sole)]
    c=cloth[(j+3)%len(cloth)]
    out=np.zeros((n,2))
    def layer(t,rate,duration,at,db,lo,hi):
        v=portion(t,round(duration*R))
        v=signal.resample_poly(v,100,rate,axis=0)
        v=hp(lp(v,hi),lo)
        v=fade(v,.001,min(.093,len(v)/R*.53))
        put(out,v/max(peak(v),.0001),at,10**(db/20))
    if key=='StepQuay':
        # A boot comes down first. The water leaves the sole a little later.
        water=[t for t in takes if t['row']['key']==key]
        w=water[j%len(water)]
        follow=(.031,.058,.044)[j]
        layer(h,(99,113,95)[j],.176,.004,-2,78,3750)
        layer(s,(92,103,98)[j],.25,.016,0,69,2950)
        layer(w,(84,117,97)[j],(.36,.21,.31)[j],follow,(-8,-13,-10)[j],280,6100)
        layer(c,104-j*4,.18,.107,-16,420,5600)
        put(out,lp(out.copy(),2400),.072+.007*j,.12,(-1)**j*.45)
        return out,[h,s,w,c],[.004,follow]
    if key=='WalkHeel':
        layer(h,153+4*j,.156,.002,0,280,8500)
        layer(s,116+j*2,.175,.058+j*.004,-7,140,5600)
        layer(c,99-j,.181,.071,-15,500,3800)
    elif key=='WalkBoot':
        layer(h,92-2*j,.18,.008,-2,55,1800)
        layer(s,87+j*2,.275,.005,0,64,2800)
        layer(c,95-3*j,.179,.078-j*.004,-11,170,3800)
    else:
        stone=key=='StepStone'
        layer(h,131-j*5 if stone else 111+4*j,.18,.004,-1.5,115,5300)
        layer(s,104+4*j,.287,.023,-3 if stone else 0,97,4700)
        layer(c,107-j*4,.16,.116,-13 if stone else -7,340,5500)
        # Early wall returns then a short, decorrelated chamber decay.
        dry=out.copy()
        rng=np.random.default_rng(938+j)
        times=(.043,.072,.106,.131) if stone else (.036,.071)
        for i,at in enumerate(times):put(out,lp(dry,4200/(1.+.17*i)),at,.21/(1+.42*i),(-1)**i*.61)
        if stone:
            for at in rng.uniform(.12,1.19,126):
                put(out,dry[:round(.36*R)],at,.059*np.exp(-at*3.9),rng.uniform(-.8,.8))
    if key.startswith('Walk'):out=np.repeat(out.mean(1,keepdims=True),2,axis=1)
    return out,[h,s,c],[.004]

def cargo_body(x, take):
    # Use the recorded clamp as an impulse through the resonant cargo frame.
    # Shorter, more distant reflections accompany the two foot contacts.
    x=.58*x+.42*lp(x,4200)
    for j,(at,gain) in enumerate(((.011,.86),(.863,1.),(1.669,.39))):
        dry=portion(take,int(.345*R))
        slow=signal.resample_poly(dry,183-10*j,100,axis=0)
        metal=fade(hp(lp(slow,1960),65),.003,.175)
        foot=fade(lp(signal.resample_poly(dry,355+j*14,100,axis=0),360)[:int(.26*R)],.002,.195)
        ring=np.zeros_like(foot)
        for freq,q,weight in [(98+j*4,12,1.),(161,15,.64),(259-j*2,26,.36)]:
            b,a=signal.iirpeak(freq,q,fs=R)
            mode=signal.lfilter(b,a,foot,axis=0)
            ring+=weight*mode/peak(mode)
        side=(-1)**j*.15
        put(x,metal,at,.25*gain/peak(metal),side)
        put(x,foot,at+.013,.32*gain/peak(foot),side)
        put(x,ring,at+.019,.26*gain/peak(ring),side)
        put(x,lp(metal,1100),at+.061,.13*gain/peak(metal),-side)
    return x

def workshop_strikes(takes,n):
    # Each blow has a short hammer contact and the longer ring of the work.
    lookup={v['row']['id']:v for v in takes}
    iron=lookup['8X85ZzIgOmuBFn3uSg5o']
    contact=lookup['3xuc4afC7WJ0ERmg4DMJ']
    ring=(.13,1.56,2.95,4.03)
    heel=(.50,1.81,2.35,2.90,3.44,4.37)
    events=[.08,.61,1.08,2.23,2.84,3.95]
    # Millisecond timing is taken from the beginning of each individual attack.
    def cut(t,at,span):
        src=t['audio']
        start=round(R*(at-.045))
        window=src[start:start+round(.09*R)]
        env=abs(window).max(1)
        i=start+max(0,int(np.flatnonzero(env>.12*env.max())[0])-50)
        return fade(src[i:i+round(span*R)].copy(),.0006,.08)
    out=np.zeros((n,2))
    for j,(time_s,gain) in enumerate(zip(events,[.85,1.,.68,.96,.74,.48])):
        a=cut(iron,ring[j%4],.75)
        b=cut(contact,heel[j],.215)
        v=signal.resample_poly(a,123+j%3*4,100,axis=0)
        body=lp(signal.resample_poly(b,185-j%2*7,100,axis=0),1700)
        put(out,v,time_s,.73*gain/peak(v))
        put(out,body,time_s,.46*gain/peak(body))
        put(out,lp(v,3250),time_s+.047,.12*gain/peak(v),.6)
        put(out,lp(v,2600),time_s+.089,.087*gain/peak(v),-.51)
    return out,[iron,contact],events

def compose(name, t, takes, n):
    if name=='Lift':
        # Keep the pawl clacks and the final latch. Offset a muted cable
        # rattle underneath the moving portion, leaving the stop exposed.
        rack=next((v for v in takes if v['row']['id']=='NIPgTF8Bg0FWRJmPspXv'),None)
        cable=next((v for v in takes if v['row']['id']=='lmYGyxgTI6FzKorKGpuT'),None)
        if rack and cable:
            x=portion(rack,n)
            chain=signal.resample_poly(portion(cable,round(R*1.618)),165,100,axis=0)
            chain=fade(lp(chain,2600),.25,.389)
            put(x,chain,.681,.29*peak(x)/peak(chain))
            return x,[rack,cable],[.0,.681]
    if name=='Alarm':
        # Shift the air column down and gate it with two mechanical valve strokes.
        reed=next((v for v in takes if v['row']['id']=='L4G5nfqJptLxT6r1JRqr'),t)
        horn=next((v for v in takes if v['row']['key']=='PortHorn'),None)
        if horn:
            x=np.zeros((n,2))
            for j,at in enumerate((.006,.802)):
                length=round(R*(.576 if j==0 else .716))
                for src,num,gain in ((horn,178,.85),(reed,224,.275)):
                    voice=signal.resample_poly(portion(src,length),num+j*6,100,axis=0)
                    voice=fade(lp(voice[:length],3200),.032,.153)
                    put(x,voice,at,gain/peak(voice))
            dry=x.copy()
            for at,db,pan in ((.082,.193,.6),(.164,.139,-.62),(.258,.076,.32)):
                put(x,lp(dry,1800),at,db,pan)
            return x,[horn,reed],[.006,.802]
    if name=='Gate':
        # Let the tail of the door settle. Reuse the first heavy contact at
        # reduced speed when the pin takes the weight at the end of the travel.
        x=fade(portion(t,n),.002,.64)
        stop=signal.resample_poly(portion(t,round(.36*R)),146,100,axis=0)
        stop=fade(lp(stop,2100),.007,.247)
        put(x,stop,3.017,.84*peak(x)/peak(stop))
        put(x,stop,3.126,.18*peak(x)/peak(stop),-.41)
        return x,[t],[.004,3.017]
    if name=="WardHammer" and {"8X85ZzIgOmuBFn3uSg5o","3xuc4afC7WJ0ERmg4DMJ"} <= {v["row"]["id"] for v in takes}:
        return workshop_strikes(takes,n)
    events = []
    used = [t]
    if name in ('Rain', 'Crick'):
        x, used = loop(takes, n)
        if name=='Rain':
            # Reduce the hard hiss on metal roofs without dulling individual impacts.
            pad=R//4
            smooth=lp(np.pad(x,((pad,pad),(0,0)),mode='wrap'),2750)[pad:-pad]
            x=.27*x+.73*smooth
    elif name=='StormWings':
        x,used=flight(takes,n)
    elif name in bell.RHYTHMS:
        x, events = bell_signal(name, t)
    elif name.startswith('Pulse'):
        x, events = pulse(name, t, n)
        # Each site answers the same listening impulse with its own recorded
        # resonance. Use a short wood return, a high open-air ring, or a deep
        # reverberant stone tail without moving the four gameplay accents.
        response = {
            'PulseDeck': ('ooFgQPIFoIPZmUm5VnCs', .046, .54, .61, -.31),
            'PulseQuay': ('G2gk0gN09pxwQDLsPJLp', .131, .74, .57, .40),
            'PulseStone': ('pzzVxLNE4uhMarpgzZ48', .203, 1.72, .86, -.51)
        }.get(name)
        if response:
            source,wait,span,level,side=response
            second=next((v for v in takes if v['row']['id']==source),None)
            if second and second is not t:
                used.append(second)
                echo=fade(portion(second, round(span*R)),.005,span*.44)
                scale=level*peak(x)/peak(echo)
                for index,(offset,vol) in enumerate(((0.,1.),(.209,.38),(1.12,.46))):
                    put(x,echo,wait+offset,vol*scale,side*(-1)**index)
                if name=='PulseStone':
                    put(x,lp(echo,850),1.82,.33*scale,-side)
    else:
        x = portion(t, n, name not in ('StormWings', 'Overture'))
        if name in STROKES:
            # Keep the continuous performance beneath short, sample-aligned
            # accents. Use different contact transients for successive strokes.
            events = list(STROKES[name])
            for j, at in enumerate(events):
                a = takes[j % len(takes)]
                used.append(a)
                dur = .24 if name.startswith('Ward') else .084
                accent = fade(portion(a, round(R*dur)), .001, dur*.69)
                volume = .23 if name.startswith(('Works','Ward')) else .14
                put(x, accent, at, volume, (-1)**j*.21)
        if name.startswith('Step'):
            # Short diffuse returns on the market steps and stone landing.
            delay, mix = ((.103, .24) if name.startswith('StepStone') else (.038, .095))
            shadow = lp(x, 3200)
            put(x, shadow, delay, mix, .34)
            put(x, shadow, delay*2.6, mix*.55, -.55)
    if name.startswith('WalkNeedle'):
        # Retain the leather puncture but remove the hollow thud. A faster
        # second pass of the fibre noise catches the pull through the eye.
        back=name.endswith('2')
        drag=.119 if back else .079
        s=hp(x,590 if back else 760)
        tip=signal.resample_poly(s,100,146 if back else 133,axis=0)
        tip=fade(tip[:int(.092*R)],.0004,.059)
        pull=fade(hp(s[:int(.238*R)],1450),.007,.084)
        x=np.zeros_like(x)
        put(x,tip,.002,1./peak(tip))
        put(x,pull,drag,.48/peak(pull))
        events=[.002,drag]
    if name.startswith('Walk'):
        mid = x.mean(1)
        if rms(mid) < .3*rms(x):
            mid = x[:, 0]
        x = np.column_stack((mid, mid))
    if name.startswith('Works'):
        mid = x.mean(1)
        side = hp(x[:, 0]-x[:, 1], 120)*.17
        side[237:] += mid[:-237]*.115
        side *= min(1., .225*rms(mid)/rms(side))
        x = np.column_stack((mid+side, mid-side))
    return x, used, events


def master(name, x):
    if name == 'Overture':
        return trailer_score.final_mix(x, -20.5)
    looping = name in ('Rain', 'Crick')
    if not looping:
        x = fade(hp(x, 23), .0007, min(.17, len(x)/R*.125))
    target, ceiling = next((v for k, v in MIX.items() if name.startswith(k)), (-20.5, .795))
    # Lower only the largest transients before peak matching. Avoid applying
    # compression to the natural room tail between impulses.
    gain = 10**(target/20)/rms(x)
    x *= gain
    if name in bell.RHYTHMS:
        x *= ceiling/peak(x)
    else:
        for _ in range(3):
            env = ndimage.maximum_filter1d(abs(x).max(1), 674, mode='wrap' if looping else 'nearest')
            gain = np.minimum(1., ceiling/np.maximum(env, 1.e-9))
            x *= ndimage.uniform_filter1d(gain, 585, mode='wrap' if looping else 'nearest')[:, None]
            if peak(x) < ceiling*.999 and rms(x) >= 10**(target/20)*.995:
                break
            x *= min(1.75, 10**(target/20)/rms(x))
        x *= min(1., ceiling/peak(x))
        # Keep sufficient headroom for dynamically panned footfalls. Older
        # area gates also impose a lower bound on maximum absolute amplitude.
        if name.startswith(('Pulse','Step')) or name in ('Alarm','Find','Chime','Gate','Lift','Reveal','Rain','Select'):
            if peak(x) < .28:
                x *= .28/peak(x)
    if not looping:
        # Exact zero endpoints and low DC even on very short impacts.
        x -= np.mean(x, axis=0)
        x = fade(x, .0002, .009)
    return x


def pack(name, x):
    if name == 'Crick':
        x = signal.resample_poly(x, 160, 147, axis=0, padtype='wrap')
    assert x.shape == (frames(name), 2), (name, x.shape, frames(name))
    assert np.isfinite(x).all() and peak(x) < .99 and rms(x) > .002, name
    pcm = np.rint(x*32767).astype('<i2').tobytes()
    if name == 'Crick':
        return pcm
    return struct.pack('<4sI8sIHHIIHH4sI', b'RIFF', len(pcm)+36, b'WAVEfmt ',
                       16, 1, 2, R, R*4, 4, 16, b'data', len(pcm)) + pcm


def stats(name, data):
    offset = 0 if name == 'Crick' else 44
    if offset:
        count = len(data)-44
        assert data[:44] == struct.pack('<4sI8sIHHIIHH4sI', b'RIFF', count+36, b'WAVEfmt ',
                                        16, 1, 2, R, R*4, 4, 16, b'data', count)
    x = np.frombuffer(data, '<i2', offset=offset).reshape(-1, 2).astype('f8')/32768
    assert len(x) == frames(name), name
    assert rms(x) > .002 and peak(x) < .99 and max(abs(x.mean(0))) < .003, name
    if name not in ('Rain','Crick'):
        assert peak(x[[0, -1]]) < .0001, name
    else:
        assert np.all(abs(x[0]-x[-1]) <= np.percentile(abs(np.diff(x[:8*R], axis=0)), 99.9, axis=0)), name
    if name.startswith('Walk'):
        assert np.array_equal(x[:, 0], x[:, 1])
        assert .018 < rms(x) < .114 and peak(x) < .47 and peak(x[:round(.073*R)]) > .019, name
    if name == 'StormWings':
        assert len(x) == 441000
    if name == 'Crick':
        assert len(data) == 1152000
    return dict(frames=len(x), sample_rate=48000 if name == 'Crick' else R,
                peak_dbfs=round(float(20*np.log10(peak(x))), 3),
                rms_dbfs=round(float(20*np.log10(rms(x))), 3), sha256=digest(data))


def run_gates(names):
    # Existing check-only functions use module-level paths. Redirect every
    # relevant module inside this process, never write any game assets.
    score.OUT = acoustics.ROOT = market_score.OUT = footfall.ROOT = service_audio.OUT = OUT
    trailer_score.MASTERS['Overture'] = (destination('Overture'), 16)
    for name in sorted(names):
        if name in score.DURATIONS:
            score.verify(name)
        elif name in acoustics.LENGTHS:
            acoustics.verify(name, acoustics.LENGTHS[name])
        elif name in market_score.LENGTH:
            market_score.verify(name)
        elif name in bell.RHYTHMS:
            bell.verify(name, *bell.RHYTHMS[name])
        elif name in ('Overture',):
            trailer_score.verify(name)
        elif name.startswith('Works'):
            service_audio.check(destination(name), next(v for k, _, v, _ in service_audio.CUES if k==name))
    if all(k in names for k, *_ in footfall.inventory()):
        footfall.verify()

def variant(take, index):
    # If fewer performances than slots were delivered, vary only the
    # physical contact speed, reflectivity and first bounce of that recording.
    num = (100, 104, 97, 102)[index]
    x = signal.resample_poly(take['audio'], num, 100, axis=0)
    warmth = lp(x, (8000, 2600, 3900, 5600)[index])
    x = .78*x + .22*warmth
    put(x, warmth, (.01, .023, .016, .032)[index], (.0, .12, .073, .105)[index])
    return dict(take, audio=x, onset=round(take['onset']*num/100), speed=100/num)


def arrange(name, takes, n):
    score=FOLEY['tracks'][name]
    source={v['row']['id']:v for v in takes}
    used=[];marks=[]
    out=np.zeros((n,2))
    def layer(label, at, duration, speed, gain, offset=0., pan=0., cutoff=12600, attack=.0012):
        t=source[FOLEY['byId'][label]]
        first=t['onset']+round(offset*R)
        last=first+round(duration*R*abs(speed)/100)
        v=t['audio'][first:last].copy()
        if len(v)<R*.014:raise ValueError('Short recording '+label)
        if speed<0:v=v[::-1]
        v=signal.resample_poly(v,100,abs(speed),axis=0)
        v=hp(lp(v,cutoff),52 if name.startswith('Walk') else 36)
        v=fade(v,attack,min(duration*.32,len(v)/R*.44))
        if peak(v)<.0001:raise ValueError('Empty source '+label)
        put(out,v,at,10**(gain/20)/peak(v),pan)
        used.append(t);marks.append(at)
    for row in score:layer(*row)
    if name.startswith('Walk'):
        out=np.repeat(out.mean(axis=1,keepdims=True),2,axis=1)
    else:
        body=lp(out,2900)
        for dt,g,pan in ((.034,.12,-.45),(.069,.074,.62),(.13,.043,-.54)):
            put(out,body,dt,g,pan)
    return out,used,marks


def render_group(key, rows):
    takes = []
    for row in rows:
        try:
            t = decode(row, key)
            if not any(u['row']['sha256'] == row['sha256'] for u in takes):
                takes.append(t)
        except (ValueError, subprocess.SubprocessError, OSError) as exc:
            print('Unusable take', row['id'], str(exc))
    if any(v['row']['key']=='StepDeck' and v['row']['id']!=DECK_NOISE for v in takes):
        takes=[v for v in takes if v['row']['id']!=DECK_NOISE]
    takes.sort(key=lambda t: (-t['quality'], t['row']['id']))
    if not takes:
        raise ValueError('no usable local audio')
    result = {}
    for j, name in enumerate(GROUPS[key]):
        index = j if key.startswith(('Step','Walk')) else 0
        t = takes[index % len(takes)]
        if index >= len(takes):
            t = variant(t, index)
        n = 6*R if name == 'Crick' else frames(name)
        derived=key in DERIVED and not any(v['row']['key']==key for v in takes)
        wet=key=='StepQuay' and all(any(v['row']['key']==k for v in takes) for k in ('StepDeck','WalkCloth','WalkSoft'))
        arranged=name in FOLEY['tracks'] and not any(q['key']==key for q in rows)
        if arranged:
            x,used,events=arrange(name,takes,n)
            t=used[0]
        elif derived or wet:
            x,used,events=street_contact(key,takes,j,n)
            t=used[0]
        else:
            x, used, events = compose(name, t, takes, n)
        if name=='WorksPorter':x=cargo_body(x,t)
        data = pack(name, master(name, x))
        info = stats(name, data)
        info.update(group=key, file=destination(name).name, takes=[v['row']['id'] for v in used],
                    contact_speed=t.get('speed', 1.), events_s=events, onset_frame=t['onset'])
        if name=='WorksPorter':info.update(arrangement='damped cargo frame',contacts_s=[.011,.863,1.669])
        if arranged:info.update(arrangement=FOLEY['labels'][name],layers=FOLEY['tracks'][name],
                                onset_frame=0,contact_speed=None,recipe_sha256=digest(FOLEY_FILE.read_bytes()))
        if wet:info.update(arrangement='deck + suede + displaced water + canvas',onset_frame=0,contact_speed=None)
        if derived:info.update(arrangement='deck + suede + canvas',onset_frame=0,contact_speed=None)
        result[name] = (data, info)
    return result


def atomic(path, data):
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_bytes(data)
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='read existing scratch masters only')
    parser.add_argument('--require-all', action='store_true', help='fail if any effect group is absent')
    parser.add_argument('--force', action='store_true', help='ignore validated incremental results')
    args = parser.parse_args()
    assert not (args.verify and args.force)
    if not __debug__:
        raise RuntimeError('Mastering requires Python assertions')
    # Nothing may escape the scratch tree through a pre-existing junction.
    if OUT.resolve() != OUT:
        raise ValueError('Unexpected scratch directory redirect')
    if not args.verify:
        OUT.mkdir(parents=True, exist_ok=True)
    old = json.loads(REPORT.read_text(encoding='utf8')) if REPORT.is_file() else {}
    script_hash = digest(Path(__file__).read_bytes())
    rows = manifests()
    report = dict(provider='ElevenLabs', script_sha256=script_hash, sources={}, outputs={})
    failed = {}
    for key, names in GROUPS.items():
        sources = rows.get(key, [])
        if not sources and all(n in FOLEY['tracks'] for n in names):
            indexed={r['id']:r for group in rows.values() for r in group}
            ids={FOLEY['byId'][layer[0]] for n in names for layer in FOLEY['tracks'][n]}
            sources=[indexed[i] for i in sorted(ids)]

        if key=='Alarm' and sources and rows.get('PortHorn'):sources=sources+rows['PortHorn']
        if key=='StepQuay' and sources and all(rows.get(k) for k in ('StepDeck','WalkSoft','WalkCloth')):
            sources=sources+[t for k in ('StepDeck','WalkSoft','WalkCloth') for t in rows[k]]
        if key in DERIVED and not sources and all(rows.get(k) for k in ('StepDeck','WalkSoft','WalkCloth')):
            sources=[t for k in ('StepDeck','WalkSoft','WalkCloth') for t in rows[k]]
        if not sources:
            continue
        try:
            current = (not args.force and script_hash == old.get('script_sha256')
                       and old.get('sources', {}).get(key) == sources
                       and all(v.get('recipe_sha256',digest(FOLEY_FILE.read_bytes()))==digest(FOLEY_FILE.read_bytes())
                               for v in (old.get('outputs',{}).get(n,{}) for n in names))
                       and all(n in old.get('outputs', {}) and destination(n).is_file() and
                               old['outputs'][n]['sha256'] == digest(destination(n).read_bytes()) for n in names))
            if args.verify and not current:
                raise ValueError('masters missing, stale, or altered')
            if current:
                info = {name: old['outputs'][name] for name in names}
                for name in names:
                    stats(name, destination(name).read_bytes())
            else:
                result = render_group(key, sources)
                for name, (data, meta) in result.items():
                    atomic(destination(name), data)
                info = {name: meta for name, (_, meta) in result.items()}
            run_gates(names)
            report['sources'][key] = sources
            report['outputs'].update(info)
            print('PASS', key, len(names), 'cached' if current else 'mastered', flush=True)
        except (AssertionError, ValueError, OSError, RuntimeError) as exc:
            failed[key] = repr(exc)
            print('FAIL', key, repr(exc), flush=True)
    outputs = report['outputs']
    if all(k in outputs for k, *_ in footfall.inventory()):
        footfall.verify()
    hashes = [v['sha256'] for v in outputs.values()]
    if len(set(hashes)) != len(hashes):
        raise ValueError('Duplicate PCM in mastered cues')
    report['pending_groups'] = sorted(set(GROUPS)-set(report['sources']))
    report['failed_groups'] = failed
    report['complete'] = set(outputs) == NAMES
    if args.verify:
        if report != old:
            raise ValueError('provenance or input inventory changed')
    else:
        atomic(REPORT, (json.dumps(report, indent=2, ensure_ascii=False)+'\n').encode('utf8'))
    print(len(outputs), '/', len(NAMES), 'mastered. Pending:', ', '.join(report['pending_groups']) or 'none')
    if failed or (args.require_all and not report['complete']):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
