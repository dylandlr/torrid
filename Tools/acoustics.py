"""Offline sound design for Torrid's hydraulic chapel, ferry and final storm.

    python Tools/acoustics.py                 # All layers and effects
    python Tools/acoustics.py Lift Rain       # Selected assets
    python Tools/acoustics.py --verify        # Check existing PCM exports

The court score, brass, wood and impulse response primitives live in score.py.
"""
from pathlib import Path
import argparse
import math
import wave

import numpy as np
from scipy import signal
from scipy.io import wavfile

import score
from score import (clock, freq, noise, drift, window, phase, scrape, hit,
                   bronze, water, bow, Room, HZ, TAU)

ROOT = Path(__file__).resolve().parents[1] / "Content" / "AudioSource"
LOOPS = {"Undercroft": 128, "Deck": 105, "Rain": 56}
STEPS = {f"Step{floor}{n}": duration for floor, duration in
         (("Deck", .85), ("Stone", 1.51)) for n in ("", "2", "3")}
STEPS.update({"StepCourt2": .56, "StepCourt3": .56})
LENGTHS = {**LOOPS, "Lift": 4.52, **STEPS, "PulseDeck": 3.48, "PulseStone": 4.26}
rng = np.random.default_rng()


def strand(note, length, start, end, width, legato=0):
    """One sustained sung vowel. Source harmonics pass between two vocal shapes."""
    t = clock(length + .58)
    base = freq(note)
    attack = .24 + rng.uniform(.05, .33)
    breath = window(t, attack, .9) * (.92+.056*drift(t,.31))
    travel = .5-.5*np.cos(np.pi * np.clip(t/t[-1], 0, 1))
    trem = np.sin(TAU*t*rng.uniform(4.54,5.83) + drift(t,.23)*.37)
    bend = np.exp(-t*9.8)*(2**(legato/12)-1)
    pitch = base * (1 + bend + width + .0029*drift(t,.19) + trem*.0057*(1-np.exp(-t*2)))
    phi = phase(pitch)
    # Rounded oo, open ah, silvery eh. Upper resonances give the choir
    # consonant-free diction without relying on a voice or sample library.
    formants = ((335,860,2230,3010), (754,1196,2520,3370), (492,1855,2500,3410))
    scale = 1.115 if note > 55 else .98
    def weight(hz, shape):
        peaks = zip(formants[shape], (91,136,206,300), (1.0,.54,.27,.124))
        return (.065+sum(g*math.exp(-.5*((hz-f*scale)/bw)**2)
                         for f,bw,g in peaks)) / (hz/base)**.98
    out = np.zeros_like(t)
    for p in range(1, min(30, int(5400/base))):
        u, v = weight(p*base,start), weight(p*base,end)
        if max(u,v)>.003:
            out += np.sin(phi*p+rng.uniform(-.44,.44)) * (u + (v-u)*travel)
    out /= max(.035,out.std())
    air = noise(t,1130,3720) * (.035+.068*np.exp(-t*3.2))
    return (out + air) * breath * (.98+.055*trem)


def vault(room):
    """Water channel, relief valves and drips beneath the organ gallery."""
    for i in range(32):
        t = clock(9.2)
        for lo, hi, level, pan in [(65,257,.047,-.21), (392,1345,.018,.63),
                                   (2220,8130,.009,-.64)]:
            x = noise(t,lo,hi) * window(t,3.9,4.1) * (.83+.131*drift(t,.49))
            room.play(i*4+rng.uniform(-.44,.44),x,level,pan*(-1)**i,.17)
        # Suspended drops produce rising bubble chirps and two distinct echoes.
        for j in range(rng.integers(1,4)):
            at = i*4 + rng.uniform(0,3.72)
            pan = rng.uniform(-.85,.85)
            drop = water(rng.uniform(380,1310))
            room.play(at,drop,rng.uniform(.049,.148),pan,.96)
            room.play(at+.137,drop,.023,-pan,.86)
            room.play(at+.351,drop,.016,pan*.31,.93)
    for i in (5,22,48,74,97,121):
        hiss = scrape(3.18,522,6320,1.15)
        room.play(i-.12,hit(73,1.17,.64),.085,.34,1.1)
        room.play(i,hiss,.026,-.34,.72)
        room.play(i+.22,bronze(205,4.1,.31),.042,-.44,1.35)


# Dark pedal point in the lower voices. The top line rises into the nave
# after the second verse and falls by step through a plagal cadence.
CHAPEL = [
    (38,45,53,57,64), (36,43,52,55,62), (34,41,50,57,65), (31,43,50,58,64),
    (38,45,53,60,62), (41,48,53,57,65), (36,43,52,55,67), (33,40,52,58,64),
    (34,41,50,57,65), (31,43,53,58,67), (29,41,53,57,69), (36,43,52,60,67),
    (34,41,50,57,65), (31,43,50,58,64), (38,45,53,57,62), (33,45,52,57,62)
]

# A solo line answers the ensemble, then the valves fall silent.
CANTUS = [
    (9,62,3), (12,60,2), (14,57,2), (16,58,4), (20,62,2), (22,65,3),
    (25,64,3), (28,60,2), (30,62,4), (38,57,2), (40,60,4), (44,65,4),
    (48,67,5), (53,65,2), (55,64,4), (59,61,3),
    (64,65,3), (67,69,3), (70,72,2), (72,70,4), (76,67,3),
    (79,69,5), (84,72,3), (87,76,3), (90,74,2), (92,72,4),
    (96,69,4), (100,65,4), (104,64,3), (107,62,3), (110,60,2), (112,62,6)
]


def undercroft(room):
    vault(room)
    for k, chord in enumerate(CHAPEL):
        at = 8*k
        arc = np.interp(k,[0,3,5,7,9,11,14,15],[.32,.62,.58,.43,.83,.94,.52,.29])
        # Choir halves sing different vowels and breathe independently.
        for voice in range(1,5):
            if (k==0 and voice>2) or (k==15 and voice>1):
                continue
            note = chord[voice]
            level = (.0,.053,.059,.061,.052)[voice]*arc
            for side in (-1,1):
                start = at-.33 + rng.uniform(-.204,.186)
                vowel = 1 if (k+voice)%3 else 2
                lift = np.clip(CHAPEL[k-1][voice]-note,-2,2)
                x = strand(note, 8.13, 0 if side<0 else vowel, vowel if side<0 else 0,
                           .0033*side,lift)
                room.play(start,x,level,side*(.31+.10*voice),.95)
        # Organ, viols and a pair of great hammered pipes.
        room.play(at-.67,bow(chord[0],8.96),.117+.157*arc,-.05,.62)
        room.play(at-.29,bow(chord[1]+12,8.48),.091*arc,.22,.79)
        room.play(at-.75,bow(chord[2],8.83),.134*arc,-.41,.64)
        if 3<=k<=13:
            room.play(at-.37,bow(chord[4],8.68),.085*arc,.43,.85)
        if k%2==0:
            room.play(at+.136,bronze(freq(chord[0]+12),9,.52),.139,-.55,1.24)
        if k in (1,4,8,10,14):
            room.play(at-.074,bronze(freq(chord[3]+12),7,.42),.071,.39,1.18)
        if 7<=k<=13:
            for j in (0,3,4,6.5):
                room.play(at+j,hit(48 if j%4==0 else 66,1.35,.061),
                          (.21 if j%4==0 else .105)*arc,.12,.91)
    previous = 62
    for onset,note,dur in CANTUS:
        slide = np.clip(previous-note,-1.8,1.8)
        room.play(onset-.092,bow(note,dur+.05,True,slide),.137,-.15,1.18)
        if 63<onset<112:
            room.play(onset-.18,strand(note,dur,0,1,.0015,slide),.042,.05,1.31)
        previous = note
    return room.render(6.55)


def felt(note, hold=2.9, toy=False):
    """A muted upright and the thinner music box in the child's lunch pail."""
    f = freq(note)
    t = clock(hold+.53)
    out = np.zeros_like(t)
    stretch = .000157 if toy else .000042
    pick = .162 if toy else .111
    for k in (-1, 1):
        root = f*(1+k*rng.uniform(.00041,.00114))
        axis = t + .000105*(1-np.exp(-t*41))
        for p in range(1,min(13,int(12200/f))):
            ratio = p*math.sqrt(1+stretch*p*p)
            a = math.sin(p*np.pi*pick) / (p**(1.36 if toy else 1.78))
            rate = (.54+.134*p**1.55)*(f/250)**.19*(1.35 if toy else 1)
            out += np.sin(axis*TAU*root*ratio+.13*k)*np.exp(-t*rate)*a
    out *= np.exp(-np.maximum(0,t-hold)*10.3)
    out += noise(t,360,3910 if toy else 2140)*np.exp(-t*96)*.041
    return out*window(t,.0038 if toy else .009,.23)


def plank(duration, base):
    t = clock(duration)
    # Slip and catch of timber under tension.
    bend = np.sin(np.pi*t/duration)
    k = phase(base*(.86+.21*bend+.042*drift(t,.06)))
    tooth = .48+.42*np.cos(phase(63+18*bend))
    x = np.sin(k)+.36*np.sin(k*2.047)+.28*np.sin(k*3.25)
    return (x*tooth+.24*noise(t,331,1272))*window(t,duration*.27,duration*.51)


def crossing(room):
    for j in range(21):
        at = j*5
        t = clock(12.5)
        for lo, hi, gain, pan in ((93,387,.036,-.28),(440,1821,.014,.64),
                                  (2103,7123,.006,-.55)):
            gust = noise(t,lo,hi) * window(t,6,5.4)*(.87+.153*drift(t,.54))
            room.play(at-2.4,gust,gain,pan*(-1)**j,0)
        if j%2:
            a = at+rng.uniform(-1,1)
            room.play(a,plank(rng.uniform(.73,1.61),rng.uniform(146,296)),
                      .048,.51*(-1)**(j//2),.4)
            room.play(a+.057,hit(87,.78,.11),.063,-.2,.38)
        else:
            for k in range(3):
                room.play(at+.213*k,bronze(rng.uniform(874,1125),.68,.41),
                          .018+.009*k,-.52,.84)
    # One call on the wind, drawn out over the instant that never ends.
    for at in [8.5,45.,88.]:
        t = clock(4)
        f = 733+125*np.tanh(t*4)-95*t+17*drift(t,.21)
        k = phase(f)
        y = (.82*np.sin(k)+.28*np.sin(2.04*k)+.11*noise(t,880,2620))*window(t,.67,2.95)
        room.play(at,y,.021,.55,1.15)


# Seven phrases in six. The homeward answer uses the three landmarks
# heard in reverse. The child's high notes move across the stereo field.
QUAY = [
    (38,53,57,64), (36,52,55,62), (34,50,57,65), (33,49,55,64),
    (38,53,57,62), (29,48,57,65), (31,50,58,65), (36,52,55,62),
    (29,48,57,65), (28,48,55,64), (38,53,57,62), (36,52,55,64),
    (34,50,53,60), (33,48,53,60), (31,50,58,64), (33,49,55,64),
    (34,50,57,65), (36,52,55,67), (38,53,57,69), (41,53,57,60),
    (31,50,58,65), (36,52,55,67), (29,48,57,65), (33,49,55,64),
    (38,53,57,62), (34,50,53,60), (31,50,58,64), (33,50,57,64),
]
LULLABY = [
    [(1,69),(2,72),(3,74)], [(0,67),(4,64)], [(0,65),(3,69),(5,65)], [(0,64),(4,61)],
    [(0,62),(3,65),(4,69)], [(0,72),(4,69)], [(0,70),(3,67),(4,65)], [(0,64),(4,60)],
    [(0,65),(2,67),(3,69)], [(0,67),(4,64)], [(0,65),(2,64),(3,62)], [(0,60),(4,64)],
    [(0,65),(2,69),(3,72)], [(0,69),(4,65)], [(0,67),(3,64),(4,62)], [(0,61),(4,57)],
    [(1,69),(2,72),(3,74)], [(0,76),(2,74),(4,72)], [(0,77),(2,76),(3,74)], [(0,72)],
    [(0,70),(3,74),(5,70)], [(0,67),(3,64)], [(0,65),(1,67),(2,69),(4,72)], [(0,69),(5,61)],
    [(0,62),(3,57)], [(0,53),(4,57)], [(0,58),(3,55),(4,52)], [(0,50)]
]


def deck(room):
    crossing(room)
    for k, (bass,third,fifth,ninth) in enumerate(QUAY):
        at = k*3.75
        arc = np.interp(k,[0,4,8,13,16,19,22,24,27],[.47,.64,.52,.78,.83,.99,.62,.5,.29])
        room.play(at+rng.uniform(0,.028),felt(bass,3.65),.216*arc,-.29,.36)
        room.play(at+.633,felt(fifth,2.01),.132*arc,-.26,.46)
        room.play(at+1.87,felt(third,1.76),.173*arc,-.31,.44)
        if 2<=k<24 and k not in (8,15,19):
            room.play(at+2.499,felt(ninth,1.28),.108*arc,.27,.53)
        if k>=3 and k<25:
            room.play(at-.43,bow(bass,4.05),.146*arc,-.18,.32)
            room.play(at-.28,bow(third,4.11),.077*arc,.43,.56)
        if 11<=k<24:
            room.play(at-.53,bow(fifth,4.22),.09*arc,-.52,.49)
            room.play(at-.27,bow(ninth,3.97),.049*arc,.58,.69)
        for i,(beat,note) in enumerate(LULLABY[k]):
            start = at + beat*.625 + rng.uniform(-.042,.051)
            weight = .39 if beat in (0,1,3) else .304
            # The deliquescent high voice remembers the outward passage.
            room.play(start,felt(note,2.34),weight*(.69+arc*.44),.04,.53)
            if k in (0,4,8,12,16,26):
                backward = k>=16
                pan = (-.62,.6,.64) if backward else (-.64,-.6,.62)
                boxnote = (86,84,81) if backward else (81,84,86)
                room.play(start+.038,felt(boxnote[i],1.92,True),.091,pan[i],.71)
        if k in (4,8,16,20,24):
            wisp = felt(ninth+12,2.1,True)[::-1]
            room.play(at-2.51,wisp,.048,-.35,.82)
    for at,note,duration in [(14.7,50,6),(21.5,53,3),(24.5,57,3.5),(28,55,2),
                             (43,60,2),(45,62,5),(50,60,3),(53,58,4),(57,57,3),
                             (60,65,4),(64,64,4),(68,62,4),(72,60,3.5),
                             (76,58,3),(79,55,3),(82,57,5),(87,55,2),(89,53,4)]:
        room.play(at,bow(note,duration,True,-1),.111,.25,.55)
    return room.render(3.71)


def thunder(room, at, side, strength):
    """Direct fracture, low rolling gusts, then returns from the valley rim."""
    t = clock(7.8)
    roll = window(t,.17,2.44) * np.exp(-.33*t)
    low = noise(t,32,114) * (.57+.24*drift(t,.181))
    hum = np.sin(phase(43+17*np.exp(-1.7*t)+2.38*drift(t,.18)))
    room.play(at, (low+hum*.28)*roll, strength, .21*side,.48)
    for k in range(9):
        onset = .07*k**1.84
        tremor = scrape(2.94,59,178+561/(k+1),2.48-.16*k)
        room.play(at+onset,tremor,.39*strength*math.exp(-.17*k),
                  side*(.38-.12*k),.58)
    crack = scrape(1.78,116,1250,5.26)
    for i,(delay,pan,level) in enumerate([(.0,.55,.27),(.09,-.46,.21),(.31,.66,.13),(.88,-.53,.084)]):
        room.play(at+delay,crack,level*strength,pan*side,.88)


def rain(room):
    # Overlapping sheets strike water, limestone and the metal dome. Near
    # drops have their own random positions and ringing impact surfaces.
    for i in range(14):
        at = i*4
        t = clock(10.8)
        for lo,hi,gain,pan in [(168,568,.031,.27),(714,2140,.044,-.68),
                               (1980,6310,.038,.82),(6510,15100,.026,-.58)]:
            gust = window(t,4.8,5.1)*(.86+.14*drift(t,.28))
            room.play(at-3.4,noise(t,lo,hi)*gust,gain,pan*(-1)**i,.071)
        for _ in range(184):
            start = at + rng.uniform(0,4)
            pan = rng.uniform(-.95,.95)
            r = rng.random()
            if r<.027:
                # Surface tension draws the bubble closed as its note rises.
                drop = .54*water(rng.uniform(465,1270))
            elif r<.32:
                drop = hit(rng.uniform(290,1031),rng.uniform(.037,.119),.56)
            else:
                drop = scrape(rng.uniform(.043,.112),rng.uniform(1010,2410),9270,
                              rng.uniform(44,91))
            room.play(start,drop,.024+rng.random()**2*.124,pan,.31)
    for start,pan,gain in [(1.46,-1,.627),(18.11,1,.251),(36.77,1,.459),(41.14,-1,.245)]:
        thunder(room,start,pan,gain)
    return room.render(3.61)


def lift(room):
    # Clutch shudders, pressure equalises, chain winds under load, then a
    # mechanical safety stop lands short of the little arrival bell.
    for start,gain in [(.036,1),(.257,.55),(.504,.69),(2.921,.85),(3.113,1)]:
        room.play(start,hit(67,.78,.41),gain*.78,.05,.36)
        room.play(start+.014,hit(137,.28,.59),gain*.34,.37,.46)
        room.play(start+.022,scrape(.34,172,1462,14),gain*.21,-.39,.42)
        room.play(start+.005,bronze(182,.78,.63),gain*.23,-.14,.34)
    hiss = scrape(2.14,860,6720,2.87)
    room.play(.21,hiss,.116,-.59,.39)
    room.play(2.76,hiss,.082,.57,.44)
    t = clock(2.92)
    speed = window(t,.73,.81)
    drum = phase(37+speed*52+2.18*drift(t,.31))
    motor = np.sin(drum)+.38*np.sin(drum*2.005)+.15*np.sin(drum*5.003)
    room.play(.274,speed*motor,.211,-.14,.32)
    room.play(.229,speed*noise(t,36,232),.152,.21,.34)
    room.play(.312,speed*noise(t,270,1900),.064,-.19,.32)
    for i in range(27):
        at = .42 + math.acos(1-(i+.5)/13.5)*2.537/np.pi
        side = (-1)**i
        room.play(at,hit(rng.uniform(145,209),.162,.71),rng.uniform(.109,.231),.37*side,.38)
        room.play(at+.008,bronze(rng.uniform(526,819),.314,.75),.074,-.32*side,.65)
    room.play(3.32,bronze(freq(74),1.24,.73),.217,.39,.78)
    return room.render(2.97)




def listen(room, name):
    """The deck remembers the homebound route. The chapel answers in pipes."""
    room.play(.016,hit(55,.697,.12),.381,-.12,.41)
    room.play(.201,hit(63,.422,.06),.217,.12,.48)
    room.play(.048,scrape(.77,170,2230,3.4),.031,.19,.51)
    if name=="PulseDeck":
        # The three landmarks now pass to port, starboard, starboard.
        for i,(note,pan) in enumerate([(86,-.74),(84,.66),(81,.74)]):
            at = .551 + .377*i
            room.play(at-.49,felt(note,.16,True)[::-1],.067,pan,.63)
            room.play(at,felt(note,1.71,True),.321,pan,.73)
        room.play(.227,bow(62,1.61,True,-1),.061,-.22,.93)
        return room.render(2.47)
    room.play(.047,bronze(freq(50),2.53,.69),.233,-.18,.8)
    room.play(.313,bronze(freq(57),1.97,.56),.105,.47,1.15)
    for i,note in enumerate([50,57,64]):
        room.play(.51+.089*i,strand(note,1.25,0,1,.001,-1),.031,-.54+.51*i,1.23)
    room.play(1.29,water(845),.078,.56,1.34)
    return room.render(4.15)


def step(room, name):
    wood = "Deck" in name
    pan = rng.uniform(-.153,.153)
    room.play(0,scrape(.127,870,5380,17),.031,-pan,.24)
    room.play(.024,hit(rng.uniform(74,91),.234,.106),.58,pan,.33)
    room.play(.028,scrape(.212,89,518,20),.35,pan,.33)
    room.play(.115,scrape(.218,141,913,16),.218,pan,.36)
    if wood:
        root = rng.uniform(107,167)
        room.play(.019,hit(root,.219,.38),.34,pan,.27)
        room.play(.091,hit(root*1.203,.193,.16),.21,pan,.25)
        room.play(.072,plank(rng.uniform(.14,.39),rng.uniform(244,476)),.081,pan,.17)
        return room.render(1.16)
    if "Court" in name:
        room.play(.078,scrape(.187,874,4998,8),.057,pan,.19)
        for _ in range(14):
            room.play(rng.uniform(.042,.215),scrape(.025,1570,6630,72),
                      rng.uniform(.02,.086),pan,.15)
        return room.render(.55)
    # Low hard heel echo, wet toe lift, scattered grit and a stone reflection.
    room.play(.062,scrape(.274,949,4870,7.52),.047,pan,.57)
    for _ in range(17):
        room.play(rng.uniform(.06,.235),scrape(.035,2180,7920,83),
                  rng.uniform(.027,.104),rng.uniform(-.49,.49),.57)
    room.play(.229,water(rng.uniform(438,915)),.043,-pan,.63)
    room.play(.198,hit(116,.279,.33),.12,.35,.55)
    return room.render(3.11)


def write(name, seconds):
    global rng
    rng = score.rng = np.random.default_rng(95421 + list(LENGTHS).index(name))
    loop = name in LOOPS
    room = Room(seconds, loop)
    render = {"Deck": deck, "Undercroft": undercroft, "Rain": rain, "Lift": lift}
    if name in render:
        audio = render[name](room)
    else:
        audio = step(room,name) if name in STEPS else listen(room,name)
    # Gentle bus compression. Filter past the seam using the previous bar as
    # pre-roll. Each side keeps its gain relative to the other stereo channel.
    hp = signal.butter(2,28,'highpass',fs=HZ,output='sos').astype('f')
    for channel in range(2):
        x = audio[:,channel]
        padded = np.concatenate((x[-HZ:],x)) if loop else x
        x[:] = signal.sosfilt(hp,padded)[-len(x):]
    if not loop:
        audio *= window(clock(seconds),.001,min(seconds*.267,.45))[:,None]
    # Different crest factors for music, distant weather and close contacts.
    drive = 1.68 if name in ("Deck","Undercroft") else 1.15
    level = -10 if name in STEPS else -5.7
    audio *= drive/np.max(np.abs(audio))
    np.tanh(audio,out=audio)
    audio *= 32767 * 10**(level/20) / np.max(np.abs(audio))
    audio += rng.random(audio.shape,dtype='f') - rng.random(audio.shape,dtype='f')
    ROOT.mkdir(exist_ok=True,parents=True)
    wavfile.write(ROOT/f"{name}.wav",HZ,np.rint(audio).astype("<i2"))


def verify(name, seconds):
    path = ROOT/f"{name}.wav"
    with wave.open(str(path)) as f:
        assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (2, 2, HZ)
        assert f.getnframes()==round(HZ*seconds)
    assert path.stat().st_size == 44+4*round(seconds*HZ)
    _, data = wavfile.read(path)
    x = data.astype("f") / 32768
    peak = np.max(np.abs(x))
    rms = np.sqrt(np.mean(x*x))
    assert .26<peak<.64 and .005<rms<.239
    assert np.max(np.abs(x.mean(axis=0))) < .001
    if name in LOOPS:
        assert np.min(np.std(x.reshape(seconds,HZ,2),axis=1)) > .005
        jump = np.abs(x[0]-x[-1])
        typical = np.percentile(np.abs(np.diff(x[:HZ*8],axis=0)),99.9,axis=0)
        assert np.all(jump < typical), (name, jump, typical)
    else:
        assert np.max(np.abs(x[[0,-1]])) < .0001
    print(f"{name:14} {seconds:6.2f} s    peak {20*np.log10(peak):5.1f} dBFS    "
          f"RMS {20*np.log10(rms):5.1f} dBFS",flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names",nargs="*")
    parser.add_argument("--verify",action="store_true")
    args = parser.parse_args()
    for key in args.names or LENGTHS:
        if key not in LENGTHS:
            parser.error(f"Choose from {', '.join(LENGTHS)}")
        if not args.verify:
            print("Rendering",key,flush=True)
            write(key,LENGTHS[key])
        verify(key,LENGTHS[key])
    total = sum((ROOT/f"{n}.wav").stat().st_size for n in LENGTHS if (ROOT/f"{n}.wav").is_file())
    assert total<60_000_000
    print(f"{total:,} bytes")

