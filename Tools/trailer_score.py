"""TORRID • "A Day of Rain" — an original 72-second score and a 16-second Foley bed.

    python Tools/trailer_score.py              Render both masters
    python Tools/trailer_score.py Trailer      Render the film master
    python Tools/trailer_score.py --verify     Check durations, levels and transitions

Use Art/Trailer.wav starting at the first frame. The separate Overture cue
supports the two opening shots in the game beneath its existing court music.
"""
from pathlib import Path
from math import pi, exp
import argparse
import wave

import numpy as np
from scipy import signal, ndimage
from scipy.io import wavfile

import score
import acoustics
from score import (Room, clock, drift, window, noise, phase, freq, HZ, TAU,
                   hit, scrape, bronze, water, band)
from acoustics import felt, strand

ROOT = Path(__file__).resolve().parents[1]
MASTERS = {
    "Overture": (ROOT/"Content/AudioSource/Overture.wav",16),
    "Trailer": (ROOT/"Art/Trailer.wav",72),
}
rng = np.random.default_rng()


def seed(n):
    global rng
    rng = acoustics.rng = score.rng = np.random.default_rng(n)


def transient(sec, lo, hi, life, attack=.004):
    t = clock(sec)
    return noise(t,lo,hi) * window(t,attack,sec*.27) * np.exp(-t/life)


def collapse(sec, bottom=41):
    """A downwards pressure wave with the delayed rubble and bass of a city wall."""
    t = clock(sec)
    sub = np.sin(phase(bottom + 48*np.exp(-7*t) + 7*np.exp(-.91*t)))
    medium = noise(t,58,317)*(.82+.17*drift(t,.14))
    shock = noise(t,210,2463)*np.exp(-t*6.7)
    roll = noise(t,33,116)*(.79+.19*drift(t,.26))
    return (sub*.69 + medium*.78 + shock*.75 + roll*.67)*window(t,.006,1.07)*np.exp(-3.86*t/sec)


def passage(room, end, length, gain, direction=1):
    """Rising air and a low Doppler sweep pass the camera in opposite ears."""
    t = clock(length)
    progress = t/length
    shape = window(t,length*.69,length*.17) * (.31+progress**2)
    f = 89+481*progress**3
    hum = np.sin(phase(f)) + .45*np.sin(phase(f*1.47))
    wind = noise(t,120,738)+noise(t,1290,7070)*.44
    for side in (-1,1):
        pan = side*direction
        weight = progress if side>0 else 1-progress
        room.play(end-length,shape*(hum*.17+wind)*weight,gain,pan*.71,.48)


def escapement(room, start, pressure, pan, teeth=7):
    """Several teeth of a large bronze wheel mesh and load a ratchet."""
    for i in range(teeth):
        t = start + i*.076 + i*i*.0038
        gain = pressure * (.97 if not i%3 else .57) * (1-i/(teeth+2))
        room.play(t,hit(rng.uniform(92,151),.224,.72),gain,pan,.55)
        room.play(t+.014,bronze(rng.uniform(360,701),.59,.58),gain*.93,pan+.06,.68)
        room.play(t+.008,transient(.23,610,6374,.022),gain*.34,pan,.55)


def sky():
    seed(16008)
    room = Room(16)
    # High wind over domes. Thin pennants snap as the camera crosses a roof.
    for j in range(5):
        t = clock(7)
        for lo,hi,g,pan in [(51,286,.096,.27),(313,1322,.043,-.61),(1480,7280,.026,.78)]:
            x = noise(t,lo,hi) * window(t,2.67,3.1) * (.84+.18*drift(t,.39))
            room.play(j*2.65,x,g,pan*(-1)**j,.069)
        slip = np.sin(phase(980+63*drift(t,.39)+119*np.cos(t*.94)))
        room.play(j*2.83,slip*window(t,3.2,3.48),.039,.58*(-1)**j,.47)
    for at,side,n in [(1.92,.63,7),(4.38,-.63,10),(10.3,.38,6),(13.67,-.43,7)]:
        for _ in range(n):
            room.play(at+rng.uniform(0,.72),transient(.184,214,3500,.038,.013),
                      rng.uniform(.045,.094),side,.18)
    # The airship's pulse reaches the terrace before the mechanism is visible.
    t = clock(7.96)
    p = phase(57+8*np.sin(.61*t)+.95*drift(t,.48))
    engine = (.52+.24*np.sin(5.48*t))*(np.sin(p)+.5*np.sin(2.021*p)+.24*np.sin(4.11*p))
    room.play(.32,engine*window(t,2.11,2.83),.287,.07,.37)
    room.play(.277,collapse(4.5,36),.327,.24,.66)
    passage(room,4.29,2.37,.177)
    escapement(room,3.71,.37,-.52,8)
    passage(room,8.22,2.47,.233,-1)
    room.play(7.98,collapse(5.59,39),.551,-.13,.88)
    room.play(8.11,bronze(141,6.76,.41),.409,.36,1.27)
    for at,gain,pan in [(8.14,.51,.21),(10.81,.377,-.44),(12.75,.398,.38),(14.17,.298,.56)]:
        escapement(room,at,gain,pan)
        room.play(at+.048,transient(2.07,194,1791,.38,.069),gain*.38,pan,.51)
        room.play(at+.077,bronze(328,1.88,.71),gain*.52,-pan,.78)
    passage(room,15.86,2.17,.142)
    return room.render(3.37)


def db(power):
    return 10*np.log10(np.maximum(power,1.e-15))


def loudness(x):
    """Stereo gated K-weighted loudness, 400 ms windows with 75% overlap."""
    # 44.1 kHz coefficients for the high shelf and the RLB high pass.
    sos = np.array([[1.530841230,-2.650979996,1.169079080,1,-1.663655113,.712595428],
                    [1,-2,1,1,-1.989169673,.989199035]],dtype='f')
    e = np.zeros(len(x)//4410)
    for ch in range(2):
        y = signal.sosfilt(sos,x[:,ch])
        e += (y*y).reshape(-1,4410).mean(axis=1)
    block = np.convolve(e,np.ones(4)*.25,'valid')
    level = -.691+db(block)
    gate = -.691+db(block[level>-70].mean())-10
    return -.691+db(block[level>max(gate,-70)].mean())


def final_mix(x, target):
    hp = signal.butter(2,27,btype="highpass",fs=HZ,output="sos").astype("f")
    for ch in range(2):
        x[:,ch] = signal.sosfilt(hp,x[:,ch])
    x *= window(clock(len(x)/HZ),.029,.61)[:,None]
    # Link the channels through the same soft compressor so wide impacts stay
    # in place. The broad detector protects the shape of each drum attack.
    x *= 10**((target-loudness(x))/20)
    rms = ndimage.uniform_filter1d((x*x).mean(axis=1),size=5513)
    excess = np.maximum(db(rms)-(target+2.3),0)
    x *= (10**(-.38*ndimage.uniform_filter1d(excess,size=4693)/20))[:,None]
    for _ in range(2):
        x *= 10**((target-loudness(x))/20)
        # Two overlapping lookahead windows keep the ceiling in place even
        # on the first sample of an isolated strike.
        peak = ndimage.maximum_filter1d(np.max(np.abs(x),axis=1),size=3821)
        gain = np.minimum(1,.79/np.maximum(1.e-6,peak))
        x *= ndimage.uniform_filter1d(gain,size=3467)[:,None]
    return x


def export(name, x):
    path, seconds = MASTERS[name]
    assert x.shape==(HZ*seconds,2)
    x = final_mix(x,-20.5 if name=="Overture" else -14.5)
    x *= 32767
    x += rng.random(x.shape,dtype='f') - rng.random(x.shape,dtype='f')
    path.parent.mkdir(exist_ok=True,parents=True)
    wavfile.write(path,HZ,np.rint(x).astype("<i2"))


def verify(name):
    path, seconds = MASTERS[name]
    with wave.open(str(path)) as wav:
        assert wav.getnframes()==seconds*HZ and wav.getframerate()==HZ
        assert wav.getsampwidth()==2 and wav.getnchannels()==2
    assert path.stat().st_size==44+4*HZ*seconds
    _, x = wavfile.read(path)
    x = x.astype('f')/32768
    assert np.max(np.abs(x[[0,-1]]))<.0001
    assert np.min(np.std(x.reshape(seconds,HZ,2),axis=1))>.001
    true_peak = max(np.max(np.abs(signal.resample_poly(x[:,i],4,1))) for i in range(2))
    lu = loudness(x)
    print(f"{name}   {seconds} s   {lu:.1f} LUFS   {20*np.log10(true_peak):.2f} dBTP",flush=True)
    assert true_peak<.95
    assert abs(lu-(-20.5 if name=="Overture" else -14.5))<1
    if name=="Trailer":
        for a,b in [(0,16),(16,36),(36,52),(52,64),(64,72)]:
            part=x[a*HZ:b*HZ]
            print(f"{a:02d}-{b:02d}   {loudness(part):.1f} LUFS")


def string(note, duration, short=False, slide=0):
    """Two desks of bows. The dry attack and bridge modes outlive the bow."""
    release = .117 if short else min(.58,duration*.39)
    t = clock(duration+release)
    f = freq(note)
    pressure = window(t,.021 if short else min(duration*.29,.417),release*1.38)
    if short:
        pressure *= np.exp(-t*6.8)
    else:
        pressure *= .81+.171*np.sin(pi*t/t[-1])+.046*drift(t,.27)
    out = np.zeros_like(t)
    for side in [-1,1]:
        vib = np.sin(t*TAU*rng.uniform(4.75,5.83)+drift(t,.18)*.07)
        detune = side*rng.uniform(.0011,.0043)+drift(t,.134)*.00136
        detune += (2**(slide/12)-1)*np.exp(-t*19)+vib*.0042*(1-np.exp(-t*3))
        p = phase((1+detune)*f)
        for i in range(1,min(19,int(12900/f))):
            hz = f*i
            bridge = 1+.54*exp(-.5*((hz-443)/99)**2)+1.42*exp(-.5*((hz-2710)/640)**2)
            weight = bridge / i**(1.12 if short else 1.265)
            out += np.sin(p*i+rng.uniform(0,TAU))*weight
    out *= .508 / max(.13,out.std())
    out += noise(t,1187,5710)*(.026+.097*np.exp(-t*24))
    return out*pressure


def horn(note, duration, strength=1, scoop=-1.25):
    """Conical brass. As the pressure grows, the lip drives higher harmonics."""
    t = clock(duration+.214)
    f = freq(note)
    attack = min(.135,duration*.274)
    air = window(t,attack,.265)*(.82+.16*np.sin(t*pi/t[-1])+.017*drift(t,.31))
    pitch = 1+drift(t,.153)*.0012+np.sin(t*TAU*5.39)*.0028*air
    pitch += (2**(scoop/12)-1)*np.exp(-t*29)
    p = phase(pitch*f*rng.uniform(.997,1.003))
    x, edge = np.zeros_like(t), np.zeros_like(t)
    for i in range(1,min(26,int(10130/f))):
        hz = f*i
        bloom = 1+1.26*exp(-.5*((hz-683)/263)**2)
        wave = np.sin(p*i+.029*i*i+rng.uniform(-.046,.046))
        x += wave*bloom*i**(-1.52)
        edge += wave*(1-exp(-.24*i))*exp(-hz/3790)*i**(-.63)
    out = .53*x + edge*air**2*strength*.93
    out += noise(t,867,2713)*(.095*np.exp(-27*t)+.026)
    return np.tanh(out*.86)*air


def skin(f, length, power):
    t = clock(length)
    # A loaded membrane relaxes flat after the stick leaves it.
    p = phase(f * (1+.72*np.exp(-t*48)+.21*np.exp(-t*11.9)))
    x = np.zeros_like(t)
    for ratio,amp in ((1,1),(1.594,.59),(2.136,.35),(2.298,.29),(2.65,.2),(3.16,.183),(4.26,.128)):
        x += np.sin(ratio*p+rng.uniform(-.3,.3))*amp*np.exp(-t*ratio*4.65/length)
    x += noise(t,310,3164)*np.exp(-t*52)*.57*power
    x += noise(t,101,741)*np.exp(-t*19)*.58
    return x*window(t,.002,.047)


def drums(room, at, gain, big=False):
    # A central bass drum and two antiphonal sets of players, slightly apart.
    if big:
        room.play(at,skin(48,2.376,1),gain*.94,0,.39)
        room.play(at+.011,transient(1.238,57,351,.238),gain*.449,.03,.72)
    for pan in (-.67,.59):
        root = rng.uniform(71,91) if pan<0 else rng.uniform(98,134)
        delay = rng.uniform(0,.031)
        room.play(at+delay,skin(root,1.13 if big else .91,.72),gain*.53,pan,.73)
        room.play(at+delay+.019,skin(root*1.089,.783,1),gain*.35,-pan,.84)
        room.play(at+delay+.008,transient(.37,2110,7590,.033),gain*.14,pan,.53)


def crash(room, at, level, reverse=False):
    t = clock(2.834)
    for side in (-1,1):
        wash = noise(t,4120,13960)*.73+noise(t,1260,3928)*.44
        for i in range(18):
            f = rng.uniform(1980,7861)
            wash += np.sin(f*TAU*t)*.083*np.exp(-t*f/18830)
        wash *= window(t,.004,.71) * np.exp(-t*1.67)
        room.play(at-t[-1] if reverse else at,wash[::-1] if reverse else wash,
                  level,side*.71,.41)


# Every two seconds is one bar. The same three notes that point toward home
# on the ship become a rising call at the moment the clock releases the rain.
# Entries are (start, length, double bass, cello, viola, divisi I and II).
SCORE = [
    (0,4,38,45,53,57,64), (4,4,34,41,50,57,65),
    (8,4,31,43,50,58,64), (12,3.35,33,45,52,58,61),
    (16,4,38,45,53,57,62), (20,4,36,43,52,55,64),
    (24,4,34,41,50,57,65), (28,4,31,43,53,58,67),
    (32,3.27,33,45,52,58,61), (36,4,26,38,45,50,57),
    (40,4,31,43,50,58,62), (44,2,34,41,53,57,65),
    (46,2,36,43,52,60,67), (48,2,33,45,52,58,64),
    (50,1.17,33,40,49,58,64), (52,2,34,41,50,57,65),
    (54,2,36,43,52,60,67), (56,2,38,45,53,60,69),
    (58,2,41,48,53,57,72), (60,2,31,43,50,58,67),
    (62,1.63,33,45,52,57,64), (64,5.89,38,45,54,57,64)
]


def choir(room):
    # Men's unison in the distance, rising to four-part mixed voices.
    for at,d,*notes in SCORE:
        if not (at in (4,8,12) or at>=36):
            continue
        level = np.interp(at,[4,12,36,40,44,49,52,60,64],[.105,.153,.217,.343,.458,.628,1,1,.39])
        for i in range(1,5):
            if at==36 and i>2:
                continue
            for side in [-1,1]:
                voice = strand(notes[i],d,0 if side<0 else 1,
                               1 if i%2 else 2,.0029*side,-1)
                room.play(at+rng.uniform(-.331,-.091),voice,.159*level,
                          side*(.241+.123*i),.98)
    for at,d,note in [(41.67,2.24,65),(44,2.1,69),(46,2.01,72),(48,2.83,73),
                      (52,3.73,74),(56,2,77),(58,2,76),(60,2,74),(62,1.3,73),(64,3.7,74)]:
        room.play(at-.159,strand(note,d,0,1,.001,-1),.164,.11,1.04)
    return room.render(5.81)


def symphony(room):
    last = [38,45,53,57,64]
    for at,d,*notes in SCORE:
        level = np.interp(at,[0,4,8,12,16,24,32,36,40,44,50,52,60,64],
                          [.317,.382,.536,.642,.27,.326,.61,.192,.274,.566,.824,1,1,.59])
        for i,pan in enumerate([0,.22,-.25,.528,-.597]):
            if 16<=at<24 and i==3:
                continue
            start = max(0,at-rng.uniform(.03,.186))
            scoop = np.clip(last[i]-notes[i],-1.2,1.2)
            part = string(notes[i],d,slide=scoop)
            room.play(start,part,level*(.291 if i<2 else .227),pan,.518)
            if i>=3 and (at>=44 or at==8 or at==12):
                room.play(start+.027,string(notes[i]+12,d),level*.124,-pan,.68)
        last=notes
    # The short bows carry the pursuit. Accents mark 3+3+2 against the clock.
    for at,d,bass,cello,viola,low,high in SCORE:
        if not (16<=at<=32 or 40<=at<64):
            continue
        for i in range(round(d*4)):
            beat = i%8
            time = at+i*.25+rng.uniform(-.014,.014)
            peak = beat in (0,3,6)
            g = (.396 if peak else .194)*(.81 if at<24 else 1)
            room.play(time,string([bass+12,cello,viola,cello,low,viola,cello,viola][beat],
                                  .164 if peak else .093,True),g,-.295,.43)
            if at>=24 and (peak or beat==5):
                room.play(time+.014,string(high,.123,True),g*.62,.45,.61)
    return room.render(3.45)


CALLS = [
    (7.91,1.72,50), (9.91,.72,53), (10.92,1.84,57), (13.21,1.49,52),
    (23.88,1.68,53), (25.95,1.88,57), (27.96,1.37,58), (29.55,.94,55),
    (31,1.24,53), (32.28,2.41,52), (36,2.34,38),
    (43.88,1.82,50), (45.96,1.77,52), (48,1.16,55), (49.27,1.25,61),
    (51.953,1.45,62), (53.48,.48,65), (53.959,1.43,67), (55.495,.46,64),
    (56,2.34,69), (58.46,.47,72), (59,.903,69), (59.976,1.37,67),
    (61.5,.48,65), (62,1.25,64), (63.31,.32,61), (64,3.57,62)
]


def brass(room):
    last = 50
    for at,d,note in CALLS:
        gain = np.interp(at,[8,14,24,33,36,44,50,52,60,64],[.384,.447,.325,.54,.28,.49,.72,1,1,.58])
        for side in (-1,1):
            shift = np.clip(last-note,-2,1.67)
            room.play(at+rng.uniform(-.034,.024),horn(note,d,gain,shift),.38*gain,.37*side,.614)
        room.play(at-.017,horn(note-12,d,gain),.437*gain,.079,.52)
        if 52<=at<64:
            room.play(at+.011,horn(note+12,d,.47,-.57),.137,-.231,.65)
        last = note
    for at,d,bass,cello,viola,low,high in SCORE:
        if at not in (8,12,16,24,32,36,44,46,48,50,52,54,56,58,60,62,64):
            continue
        strength = .679 if at<44 else .94
        room.play(at,horn(bass,min(d,1.92),1.2),.426*strength,-.141,.54)
        room.play(at+.04,horn(cello,min(d,1.84),1),.261*strength,.316,.91)
    return room.render(3.81)


def clockwork(room):
    # Music box reflections above the basin. The emblem recurs after the title.
    for at,note,gain in [(.408,74,.37),(1.406,69,.29),(2.91,64,.283),
                         (4.29,65,.386),(5.02,69,.271),(6.13,74,.417),
                         (10.52,70,.293),(11.23,67,.179),(12.71,64,.225),
                         (18.61,65,.207),(19.45,62,.218),(22.41,67,.188),
                         (26.5,69,.226),(27.46,74,.216),(30.54,70,.238),
                         (37.83,62,.218),(39.01,69,.217),(40.48,76,.231),
                         (64.035,74,.48),(65.031,69,.204),(66.68,76,.33),(67.45,81,.229),(69.219,86,.183)]:
        room.play(at,felt(note,3),gain,-.12,.61)
        room.play(at+.035,felt(note+12,2.41,True),gain*.361,.46,.827)
        room.play(at+.503,felt(note,2.17),gain*.136,.51,1.35)
    for at,n,gain in [(.07,50,.383),(4,53,.237),(8,55,.681),(12,57,.41),
                      (16,50,.33),(24,53,.369),(32,57,.493),(36,38,.61),
                      (40,50,.36),(44,53,.446),(52,62,.531),(64,50,.823),(64.33,69,.405)]:
        room.play(at,bronze(freq(n),7.27,.763),gain,.27,.931)
    for at,note in [(3.569,74),(14.993,64),(35.28,61),(51.15,69),(63.53,69)]:
        room.play(at-2.76,felt(note,2.24,True)[::-1],.273,-.48,.96)
    # Copper escapement counts under the character cuts. Its ticking slows
    # in the well, then tightens as the ninety-ton mechanism engages.
    for start,count,interval,amount in [(8.18,8,.91,.166),(16,40,.5,.324),
                                        (38.69,5,1.11,.154),(44,27,.25,.441)]:
        for i in range(count):
            t = start+interval*i
            side = (-1)**i
            room.play(t,hit(335+side*58,.094,.918),amount*.658,side*.421,.684)
            room.play(t+.023,bronze(811+side*82,.421),amount*.34,-side*.38,.803)
    for start,gain in [(12,.285),(16.507,.482),(25.89,.296),(29.5,.322),(32.29,.491),
                       (36.231,.563),(41.27,.257),(43.908,.674),(47.09,.541),(50.15,.61)]:
        escapement(room,start,gain,rng.uniform(-.57,.57))
    return room.render(3.34)


def battery(room):
    for at in [8,12,16,20,24,28,32,36,40,44,46,48,50,52,54,56,58,60,62,64]:
        amp = np.interp(at,[8,16,20,28,32,36,40,44,50,52,64],
                        [.52,.78,.59,.673,.88,.98,.35,.691,.836,1,1.03])
        drums(room,at,amp,True)
    for start in (16,20,24,28,32,40,44,48,52,56,60):
        amp = np.interp(start,[16,24,32,40,48,52,60],[.51,.628,.83,.36,.774,.892,.967])
        for j in (.775,1.502,2.003,2.751,3.497,3.755):
            if (start==32 or start==48) and j>2.8:
                continue
            if start>=44 and j==2.003:
                continue
            if start in (16,20,40) and j>3:
                continue
            drums(room,start+j,amp*(.952 if j in (1.502,2.003,3.497) else .593))
    for at in [15.41,23.49,27.65,31.56,43.48,47.63,49.52,50.41,55.52,59.49,61.48]:
        for k in range(6):
            onset = at+.069*k+rng.uniform(0,.011)
            room.play(onset,skin(146+k*2,.28,.63),.067+.061*k,.57*(-1)**k,.64)
            room.play(onset+.002,transient(.127,1462,6630,.048),.038+.026*k,-.49*(-1)**k,.48)
    for at in [15.856,23.91,31.96,35.101,43.91,51.097,63.63]:
        crash(room,at,.172,True)
    for at in [8,16,24,32,36,44,52,56,60,64]:
        crash(room,at,.183 if at<52 else .285)
    return room.render(2.792)


def atmosphere(room):
    room.play(.129,collapse(5.617,39),.222,-.15,.641)
    for at,level in [(8,.416),(15.986,.598),(24,.441),(32,.57),(35.981,.781),
                     (44,.562),(48,.42),(51.991,.683),(56,.407),(60,.519),(63.998,1)]:
        room.play(at,collapse(4.34 if at<64 else 6.144),level,0,.61)
    for at,gain,side in [(7.913,.259,1),(11.81,.152,-1),(15.436,.389,1),
                         (19.91,.136,-1),(23.91,.214,1),(27.93,.211,-1),(31.901,.31,1),
                         (35.122,.384,1),(39.952,.163,1),(43.92,.301,-1),
                         (47.906,.227,1),(51.139,.54,-1),(55.983,.187,1),
                         (59.818,.225,-1),(63.51,.432,1)]:
        duration = 1.14 if at in (19.91,27.93,39.952,55.983) else 2.06
        passage(room,at,duration,gain*(.66 if at>32 else .531),side)
    # The lift drops past a column of water. Intake fans come up to speed.
    t = clock(7.51)
    p = phase(55+61*np.exp(-t*.86)+.91*drift(t,.46))
    room.play(35.822,(np.sin(p)+.34*np.sin(p*2.06))*window(t,.258,2.47),.267,.06,.85)
    room.play(36.08,transient(6.97,258,2381,2.46,.379),.117,.47,1)
    for at in (37.21,38.517,39.719,40.311,42.82):
        for j in range(4):
            room.play(at+rng.uniform(0,.263),water(rng.uniform(561,1363)),
                      rng.uniform(.037,.12),rng.uniform(-.75,.75),1.312)
    t = clock(7.29)
    spin = t/t[-1]
    hum = phase(46+spin**2*119)
    room.play(43.845,(np.sin(hum)+.42*np.sin(2*hum))*window(t,3.1,.301),.239,-.18,.372)
    for i in range(36):
        at = 44+7.102*(i/36)**.68
        room.play(at,hit(113+i*2,.209,.732),.102+.006*i,.32*(-1)**i,.391)
    # Released rain spreads over the high score. Last drops outlive the words.
    for start,length,gain in [(51.863,8.5,.113),(54,10.41,.09),(63.904,7.76,.076)]:
        t = clock(length)
        for side in (-1,1):
            rain = noise(t,626,6108)*.74 + noise(t,6197,14130)*.29
            room.play(start,rain*window(t,.41,length*.64),gain,side*.8,.151)
    for i in range(110):
        at = rng.uniform(52,69.7)
        room.play(at,transient(.091,713,7561,.021),rng.uniform(.039,.163),
                  rng.uniform(-.77,.77),.47)
    for at,note in [(67.381,674),(68.624,876),(69.756,1395)]:
        room.play(at,water(note),.094,.43,1.203)
    return room.render(4.42)




def foundation(room):
    """A mono pedal below the brass. Recover between pressure drum attacks."""
    for at,d,bass,cello,viola,low,high in SCORE:
        root = bass if bass<37 else bass-12
        f = freq(root)
        level = np.interp(at,[0,8,16,24,32,36,40,44,50,52,60,64],
                          [.27,.42,.24,.35,.46,.51,.31,.57,.72,.92,.98,.69])
        t = clock(d+.178)
        phi = phase(f*(1+.0012*drift(t,.27)))
        pedal = .85*np.sin(phi)+.24*np.sin(2*phi+.16)+.12*np.sin(3*phi+.29)
        rise = window(t,.39,.37)
        if 16<=at<36 or 40<=at<64:
            rise *= .59+.41*np.sin(pi*t)**2
        room.play(at,pedal*rise,level,0,.047)
    for at in (8,16,24,32,36,44,48,52,54,56,58,60,62,64):
        t = clock(.87)
        p = phase((47.5 if at<52 else 42.3)+67.4*np.exp(-26*t))
        bass = (np.sin(p)+.296*np.sin(2.018*p))*window(t,.006,.18)*np.exp(-t*4.78)
        room.play(at+.008,bass,.821 if at<52 else 1.31,0,.11)
    return room.render(1.43)


def engine(room):
    """Wind a heavy clock key, then bring a hydraulic flywheel up to speed."""
    for at,pan,gain in [(2.99,.47,.39),(6.815,-.34,.53),(8.217,.491,.413),
                        (10.284,-.47,.339),(12.714,.41,.347),(14.531,-.23,.26),
                        (36.157,.61,.51),(38.01,-.53,.379),(39.86,.28,.273),
                        (41.419,.383,.252),(43.59,-.52,.519),(45.19,.26,.357),
                        (46.751,-.41,.36),(47.845,.44,.475),(48.96,-.16,.56)]:
        room.play(at,hit(117,.51,.76),gain,pan,.42)
        ring = 279 + 3.7*pan
        room.play(at+.012,bronze(ring,2.44,.88),gain*.86,-pan,.68)
        room.play(at+.166,bronze(511-2.1*pan,.551,.67),gain*.46,-pan*.33,.52)
        escapement(room,at+.034,gain*.76,pan,4)
    # A single glassy drop hangs against the clock on the second cut.
    shimmer = bronze(freq(86),3.81,.39)
    room.play(8.267,shimmer,.26,.53,1.28)
    room.play(8.621,shimmer,.073,-.61,1.07)
    for at in (37.39,39.743,42.19,45.874):
        room.play(at,water(rng.uniform(440,1477)),.181,.37,1.31)
        room.play(at+.163,water(rng.uniform(921,1711)),.097,-.52,1.34)
    for at,d,gain in [(5.481,2.42,.188),(36.12,2.19,.18),(42.19,2.05,.157),(47.17,3.95,.238)]:
        t = clock(d)
        a = t/d
        spin = phase((99+194*a*a)*(.974+.023*np.sin(21*t)))
        x = np.sin(spin)+.57*np.sin(spin*2.072)+.16*np.sin(spin*6.26)
        room.play(at,x*window(t,d*.42,d*.28),gain,.23,.87)
    return room.render(2.84)


def filigree(room):
    """The clock's fine teeth echo as a high harp and tremolo violins."""
    for at,notes,length,gain in [
        (2.77,[57,62,65,69,74],1.31,.268),(6.94,[53,57,62,65,69,74,77,81],1.017,.418),
        (13.263,[57,61,64,67,70,76,79],1.624,.242),
        (40.927,[50,55,58,62,67,70,74],2.594,.329),
        (48.07,[57,61,64,67,70,76,79],1.831,.389),
        (51.811,[50,53,57,60,62,65,69,72,74,77,81],1.09,.746),
        (55.413,[57,60,64,67,72,76,79,81],1.18,.517),
        (59.636,[53,55,58,62,67,70,74,77],.923,.382),
        (64.061,[50,54,57,62,64,69,74,76],1.27,.455)]:
        for i,note in enumerate(notes):
            u = i/(len(notes)-1)
            room.play(at+length*u**.76+rng.uniform(-.013,.013),
                      felt(note,1.02,True),gain*(.57+.44*u),u*1.18-.59,.736)
    for at,d,bass,cello,viola,low,high in SCORE:
        if not (52<=at<64):
            continue
        # Independent short bows rather than a second held violin section.
        for i in range(round(d*7.8)):
            up = i%2==0
            note = high+12 if up else low+12
            room.play(at+.127*i+rng.uniform(-.018,.013),string(note,.109,True),
                      rng.uniform(.109,.201),.631 if up else -.694,.65)
    return room.render(3.8)


def trailer():
    seed(72036)
    mix = np.zeros((72*HZ,2),dtype='f')
    for index, (fn,level) in enumerate([(atmosphere,-17.8),(battery,-16.7),(clockwork,-19.2),
                                       (symphony,-19.3),(brass,-17.9),(choir,-19.7),
                                       (foundation,-22.6),(engine,-23.1),(filigree,-24.5)]):
        seed(72036+index)
        print("Recording",fn.__name__,flush=True)
        layer = fn(Room(72))
        # Matched half-second bus peaks, retaining the conductor's dynamics.
        peak = np.sqrt((layer*layer).reshape(-1,HZ).mean(axis=1).max())
        mix += layer * (10**(level/20)/peak)
        del layer
    # Let the air clear just before the lift and again before the release.
    shape = [(0,1),(15,1),(15.45,.48),(15.87,.48),(16,1),
             (34.83,1),(35.29,.23),(35.83,.19),(35.965,1),
             (50.91,1),(51.26,.129),(51.801,.119),(51.966,1),
             (63.45,1),(63.712,.4),(63.791,.39),(63.998,1),(72,1)]
    time, value = zip(*shape)
    mix *= np.interp(clock(72),time,value).astype('f')[:,None]
    # A little more focus in the low mids lets the upper strings speak.
    for ch in range(2):
        mid = signal.butter(2,[243,579],btype='bandpass',fs=HZ,output='sos').astype('f')
        mix[:,ch] -= .123*signal.sosfiltfilt(mid,mix[:,ch])
    return mix


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("masters",nargs="*")
    parser.add_argument("--verify",action="store_true")
    args = parser.parse_args()
    for key in args.masters or MASTERS:
        if key not in MASTERS:
            parser.error(f"Choose from {', '.join(MASTERS)}")
        if not args.verify:
            export(key,sky() if key=="Overture" else trailer())
        verify(key)

