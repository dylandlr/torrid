"""The Red Awnings • market dance and environmental cues for TORRID.

python Tools/market_score.py             Regenerate all Quay assets
python Tools/market_score.py --verify    Offline PCM checks
"""
import argparse
import math
from pathlib import Path
import wave

import numpy as np
from scipy.io import wavfile
from scipy import signal

import score
from score import HZ, TAU, Room, freq, clock, window, drift, noise, phase, hit, bronze, scrape
from acoustics import plank
from trailer_score import skin, loudness

OUT = Path(__file__).resolve().parents[1] / "Content" / "AudioSource"
LENGTH = {"Quay": 126, "Alarm": 1.64, "Find": 1.79, "PulseQuay": 2.67,
          "StepQuay": .62, "StepQuay2": .62, "StepQuay3": .62}
rng = np.random.default_rng()


def wind(note, duration, reed=False, scoop=0):
    """A small wooden flute and its lower, reedy partner."""
    t = clock(duration+.071)
    color = window(t,min(.064,duration*.23),min(.152,duration*.374))
    wobble = np.sin(TAU*rng.uniform(5.1,5.97)*t+.123*drift(t,.11))
    tuning = 1+.00124*drift(t,.144)+.0042*wobble*(1-np.exp(-8*t))
    tuning += (2**(scoop/12)-1)*np.exp(-37*t)
    p = phase(freq(note)*tuning)
    if reed:
        x = np.sin(p)+.29*np.sin(2*p)+.51*np.sin(3*p)+.214*np.sin(5*p)+.079*np.sin(7*p)
    else:
        x = np.sin(p)+.241*np.sin(2*p+.31)+.116*np.sin(3*p)+.079*np.sin(4*p)
    breath = noise(t,1221,4720)*(.055+.122*np.exp(-t*22))
    return (.944+.053*wobble+.027*drift(t,.136))*color*(x+breath)


def fiddle(note, duration, scoop=0):
    t = clock(duration+.081)
    shape = window(t,min(.074,duration*.31),min(.114,duration*.417))
    vib = np.sin(TAU*t*rng.uniform(5.41,6.24)+drift(t,.118)*.24)
    slope = 1+.0059*vib*(1-np.exp(-t*7))+.0019*drift(t,.136)
    p = phase(freq(note)*(slope+(2**(scoop/12)-1)*np.exp(-t*33)))
    x = np.zeros_like(t)
    for k in range(1, min(16,int(13800/freq(note)))):
        f = k*freq(note)
        bridge = 1+.67*math.exp(-.5*((f-568)/121)**2)+1.09*math.exp(-.5*((f-2461)/494)**2)
        x += np.sin(p*k+.102*k*k)*bridge*k**(-1.216)
    ros = noise(t,1108,5513)*(.064+.124*np.exp(-t*23))
    return shape*(x*.77+ros)*(.97+.04*vib)


def oud(note, decay=.857):
    """Two lightly detuned strings on a fretless lute, damped with the palm."""
    t = clock(decay+.21)
    f = freq(note)
    pick = rng.uniform(.14,.23)
    x = np.zeros_like(t)
    for side in (-1,1):
        p = TAU*f*(1+side*rng.uniform(.00068,.00174))*(t+.00026*(1-np.exp(-t*63)))
        for k in range(1,min(13,int(13200/f))):
            amp = math.sin(math.pi*pick*k)/k**1.327
            x += np.sin(p*k*(1+.000018*k*k))*np.exp(-t*(2.49+.32*k**1.61)/decay)*amp
    x += noise(t,438,4900)*np.exp(-137*t)*.087
    return x*window(t,.0042,.181)


# 9/8, grouped 2 + 2 + 2 + 3. Each bar spans 2.25 seconds. Voices trade
# four-bar phrases across the canal. Pitches are MIDI note numbers.
CHORDS = {
    "d": (38,45,53,57,62), "a": (33,45,52,55,61), "b": (34,41,50,57,62),
    "g": (31,43,50,58,62), "c": (36,43,52,55,60), "f": (29,41,48,57,60),
    "e": (40,47,55,58,62), "x": (39,46,55,58,63), "m": (33,45,52,57,60),
}
CHANGES = ["dabgdcad", "fcdgxbad", "gdgcbxad", "dabgdcad", "dbgabgea",
           "fgmcdbga", "dabgdcad"]

# Each (eighth-note index, note) pair changes the lead. Zero is a breath.
A = [
    [(0,62),(2,65),(3,67),(4,69),(6,74),(8,72)],
    [(0,73),(2,69),(4,64),(6,67),(7,65),(8,64)],
    [(0,62),(2,65),(4,70),(6,69),(8,65)],
    [(0,67),(3,62),(4,58),(6,62),(8,64)],
    [(0,65),(2,69),(3,72),(4,74),(6,77),(8,74)],
    [(0,76),(2,72),(4,67),(6,64),(8,67)],
    [(0,69),(2,70),(3,69),(4,67),(6,64),(7,61),(8,64)],
    [(0,62),(4,0),(6,57),(8,60)]
]
B = [
    [(0,65),(2,64),(4,65),(6,69),(7,72)],
    [(0,67),(2,64),(4,60),(6,64),(7,65),(8,67)],
    [(0,69),(3,65),(4,62),(6,65),(8,69)],
    [(0,70),(2,74),(4,72),(6,70),(7,69),(8,67)],
    [(0,67),(2,63),(4,62),(6,58),(8,63)],
    [(0,65),(2,62),(4,58),(6,62),(7,65),(8,69)],
    [(0,67),(2,64),(3,61),(4,64),(6,61),(8,57)],
    [(0,62),(5,0),(7,65),(8,69)]
]
C = [
    [(0,70),(4,67),(6,62),(8,67)],[(0,69),(3,65),(6,62)],
    [(0,58),(2,62),(4,67),(6,65),(8,62)],[(0,60),(2,64),(4,67),(6,72)],
    [(0,70),(4,65),(6,62)],[(0,63),(2,67),(4,70),(6,67),(7,65),(8,63)],
    [(0,64),(3,61),(6,57),(8,61)],[(0,62),(4,0)]
]
D = [
    [(0,65),(4,69),(6,72),(8,69)],[(0,70),(2,67),(4,65),(6,62),(7,65),(8,67)],
    [(0,69),(2,72),(4,76),(6,72)],[(0,79),(2,76),(4,72),(6,67),(8,64)],
    [(0,65),(2,69),(4,74),(6,72),(8,69)],[(0,70),(2,69),(3,65),(4,62),(6,65),(8,69)],
    [(0,67),(3,65),(4,62),(6,58),(8,62)],[(0,61),(2,64),(4,67),(6,69),(8,61)]
]


def melody(room, section, bar, start, level):
    if section==4 or (section==6 and bar>3):
        return
    tune = (A,B,C,A,None,D,A)[section][bar]
    high = section in (1,5) and bar in (0,1,3,6)
    solo = ("reed","flute","fiddle","flute","","fiddle","reed")[section]
    if section in (0,3) and bar>3:
        solo = "fiddle" if section==0 else "reed"
    previous = 0
    for (i,n),(j,_) in zip(tune,tune[1:]+[(9,0)]):
        if not n:
            previous=0
            continue
        at = start+i*.25+rng.uniform(-.012,.012)
        length = (j-i)*.25*rng.uniform(.76,.987)
        offset = np.clip(previous-n,-1.71,1.24) if previous else -.74
        previous=n
        amp = (.91 if i%2==0 else .74)*rng.uniform(.871,1.094)*level
        if i==6 and length>.4 and section not in (0,2,6):
            room.play(at-.071,wind(n+2,.073),.067*amp,-.37,.43)
        if solo=="fiddle":
            room.play(at,fiddle(n,length,offset),amp*.168,.229,.45)
        else:
            room.play(at,wind(n,length,solo=="reed",offset),amp*.185,-.247,.451)
        if high and i in (0,4,6):
            room.play(at+.019,oud(n+12,.629),amp*.103,.449,.516)
        if (section==3 or section==5) and i in (0,6):
            room.play(at+.033,wind(n-12,length*.93,True),amp*.091,.478,.44)


def hand_drums(room, section, bar, start, level):
    # Small frame drum, ceramic goblet, brass jingles and dried seeds.
    if section==4 and bar in (1,3,6):
        return
    pattern = [(0,78,.273),(2,186,.147),(4,93,.19),(6,162,.221),(7.53,223,.093)]
    if bar%4==3:
        pattern.extend([(5.43,211,.121),(8.08,203,.111),(8.49,244,.094)])
    for i,f,g in pattern:
        if section in (4,6) and i not in (0,4,6):
            continue
        at = start+.25*i+rng.uniform(-.012,.013)
        room.play(at,skin(f*rng.uniform(.95,1.052),.68 if f<110 else .353,.46),
                  g*level*rng.uniform(.91,1.08),.16 if f<110 else -.34,.29)
    for i in (1,2.1,3,5,6,7,8):
        at = start+.25*i+rng.uniform(-.018,.013)
        room.play(at,scrape(.13,2810,11710,29),level*rng.uniform(.019,.037),.564,.24)
        if i in (3,6) and section not in (2,4,6):
            for _ in range(3):
                room.play(at+rng.uniform(0,.036),bronze(rng.uniform(1018,2603),.197,.92),
                          level*.023,.497,.35)


def ensemble(room):
    for section, phrase in enumerate(CHANGES):
        for bar,key in enumerate(phrase):
            bass, fifth, low, top, color = CHORDS[key]
            at = (section*8+bar)*2.25
            level = (.83,.951,.683,1,.463,.971,.738)[section]
            if section==6 and bar>3:
                level *= .63
            melody(room,section,bar,at,level)
            hand_drums(room,section,bar,at,level)
            # Strings answer on the open beat. When the market thins, sparse
            # low bows leave only the irregular footsteps and canopy sounds.
            room.play(at,oud(bass,1.327),.267*level,-.125,.432)
            room.play(at+1.002,oud(fifth,.853),.189*level,-.159,.351)
            if section in (2,4,5) or bar%4==0:
                room.play(at-.077,fiddle(bass+12,2.08),.077,.32,.514)
            if section==4:
                for i,n in [(2,low),(6,top),(8,color)]:
                    room.play(at+i*.25,oud(n,.672),.114,-.395,.479)
            else:
                for i in (1,3,5,6,8):
                    if (bar+i)%7==0:
                        continue
                    q = low if i in (1,5,6) else top
                    room.play(at+.25*i+rng.uniform(-.014,.016),oud(q,.596),
                              level*(.121 if i==6 else .096),-.456,.371)
                    if i in (3,6):
                        room.play(at+.25*i+.021,oud(color,.694),.092*level,-.522,.421)
            if section in (1,3,5) and bar%2==0:
                room.play(at+1.52,fiddle(color,.411),.082,.517,.52)


def shoppers(room, start, pan):
    """Soft indistinct vocal formants in short overlapping groups, no words."""
    root = rng.uniform(113,229)
    t = clock(rng.uniform(1.32,2.76))
    pitch = root*(1+.092*drift(t,.268)-.094*t/t[-1])
    p = phase(pitch)
    pulses = (.53+.391*np.sin(phase(3.59+.84*drift(t,.37))))*window(t,.253,.391)
    x = np.zeros_like(t)
    formant = rng.uniform(492,912)
    for k in range(1,9):
        amp = .227 + math.exp(-.5*((root*k-formant)/192)**2)
        x += np.sin(k*p+rng.uniform(-1,1))*amp/k**.69
    x += noise(t,1060,3570)*.127
    room.play(start,x*pulses,rng.uniform(.011,.029),pan,.723)



def bazaar(room, seconds=126):
    """Overlapping snippets of speech-like sound at a distance. Short voiced
    syllables have two mobile resonances. A vendor carries above the throng."""
    chatter = np.random.default_rng(753211)
    vowels = ((712,1132),(315,972),(449,1810),(591,965),(334,2017))
    for index in range(round(seconds*2.91)):
        seller = index%27==0
        start = chatter.uniform(0,seconds)
        side = chatter.uniform(-.88,.88)
        tone = chatter.uniform(166,233) if chatter.random()<.47 else chatter.uniform(104,149)
        prominence = .028 if seller else chatter.uniform(.009,.019)
        n = chatter.integers(3,8)
        for i in range(n):
            first,second = vowels[chatter.integers(len(vowels))]
            if tone>161:
                first,second = first*1.11,second*1.17
            f = tone*chatter.uniform(.899,1.098)*(1.082-i/n*.173)
            held = i==1 and seller
            span = chatter.uniform(.093,.201)* (1.822 if held else 1)
            t=clock(span+.031)
            u=t/t[-1]
            contour = f*(.972+chatter.uniform(-.103,.231)*np.sin(np.pi*u)-u*.078)
            p = phase(contour*(1+.041*drift(t,.051)))
            x = np.zeros_like(t)
            for k in range(1,min(24,int(3880/f))):
                lo=math.exp(-.5*((f*k-first)/91)**2)
                hi=math.exp(-.5*((f*k-second)/153)**2)
                x+=(.173+1.27*lo+1.29*hi)*np.sin(k*p-.117*k*k)/k**.722
            x+=noise(t,890,3770)*(.137+.442*np.exp(-23*t))
            x*=window(t,span*.211,span*.213)
            room.play(start,x,prominence*(1.24 if held else .896),side,.723)
            start+=span*chatter.uniform(.918,1.194)
    # Trays, cups and loose change near one stall. A cart passes on the far side.
    for j in range(round(seconds/7)):
        at = 7*j+chatter.uniform(1,3.6)
        side = chatter.choice([-.66,.71])
        for i in range(4):
            room.play(at,bronze(chatter.uniform(574,1358),.562,.716),.051,side,.54)
            room.play(at+.009,hit(chatter.uniform(241,389),.119,.88),.061,side,.291)
            at+=chatter.uniform(.069,.282)
        if j%3==1:
            for i in range(16):
                t=at+.197*i+chatter.uniform(-.04,.04)
                room.play(t,hit(chatter.uniform(73,124),.326,.61),
                          .066*math.sin(i*math.pi/16),side*(i/8-1),.61)


def canopy(room):
    # Breezes filtered through silk above the market. Rigging moves in a
    # different rhythm from the musicians on the other bank.
    for i in range(28):
        start = i*4.5
        t = clock(10)
        for lo,hi,gain,side in ((65,247,.023,-.18),(311,978,.018,.416),(1150,6320,.011,-.62)):
            x = noise(t,lo,hi)*window(t,4.79,4.51)*(.86+.119*drift(t,.52))
            room.play(start-1.41,x,gain,side*(-1)**i,0)
        for _ in range(rng.integers(5,10)):
            shoppers(room,start+rng.uniform(0,4.38),rng.uniform(-.931,.931))
        for _ in range(8):
            room.play(start+rng.uniform(0,1.22),scrape(.229,121,2181,18.4),
                      rng.uniform(.013,.042),.71*(-1)**i,.293)
        if i%3==1:
            for j in range(6):
                room.play(start+.089*j,bronze(rng.uniform(832,1886),.486,.76),
                          rng.uniform(.026,.055),-.58,.382)
    for i in range(9):
        start = i*14+.223
        t = clock(10.12)
        phi = phase(58+6.7*np.sin(.87*t)+1.3*drift(t,.327))
        motor = (np.sin(phi)+.29*np.sin(2.031*phi))*(.71+.19*np.sin(7.41*t))
        room.play(start,motor*window(t,4.711,4.328),.051,.11,.19)
        room.play(start+5.71,plank(1.37,rng.uniform(117,186)),.054,-.571,.49)
    # The posted heron moves along a cable. Cast feathers rattle across
    # the stereo field and the high note of its bearings dips as it passes.
    for start in (13.17,32.51,55.64,74.161,89.33,119.97):
        t = clock(2.64)
        pan = t/t[-1]
        phi = phase(911-191*pan+33*drift(t,.39))
        bird = (np.sin(phi)+.28*np.sin(1.77*phi))*window(t,1.58,.941)
        for weight,side in [(1-pan,-.71),(pan,.71)]:
            room.play(start,bird*weight,.028,side,.77)
        for i in range(7):
            at=start+i*.41
            side=i*.209-.63
            room.play(at,hit(180,.137,.66),.046,side,.43)
            room.play(at+.027,bronze(678+i*22,.286,.27),.047,side,.58)
            room.play(at+.014,scrape(.247,780,3587,13)[::-1],.037,side,.38)


def effects(room,name):
    if name=="Alarm":
        # Two broken notes from a mechanical whistle with a hard brass catch.
        room.play(.001,hit(118,.53,.88),.609,.074,.39)
        room.play(.076,scrape(.47,511,3471,8),.237,.19,.42)
        for at,f,pan in [(.043,651,-.35),(.289,866,.33)]:
            t=clock(.356)
            p=phase(f*(1-.32*np.exp(-t*38)-.216*t*t))
            chirp=(np.sin(p)+.41*np.sin(2*p)+.28*np.sin(3.01*p))*window(t,.013,.183)
            room.play(at,chirp,.371,pan,.63)
            room.play(at+.013,bronze(f*.721,.815),.289,-pan,.52)
        room.play(.302,skin(61,1.02,.79),.471,.07,.59)
        return room.render(1.58)
    if name=="Find":
        room.play(.002,scrape(.158,1153,6907,27)[::-1],.119,-.43,.29)
        room.play(.076,hit(214,.152,.67),.324,.24,.35)
        for j,n in enumerate([62,69,74,81]):
            room.play(.088+.067*j,oud(n,1.26),.361,-.471+.263*j,.512)
        room.play(.266,bronze(freq(86),1.421,.57),.338,.113,.644)
        return room.render(1.87)
    if name=="PulseQuay":
        room.play(.011,hit(57,.736,.21),.449,.086,.48)
        for i,n in enumerate([62,65,69,74]):
            room.play(.223+.161*i,oud(n,1.409),.214,-.57+.362*i,.82)
        room.play(.649,wind(69,.58,False,-1),.123,.213,.896)
        room.play(1.124,wind(74,.538,False,-1),.095,-.164,.917)
        return room.render(2.283)
    # A light scuff and crunch under the dry leather sole.
    pan = rng.uniform(-.147,.146)
    room.play(.004,scrape(.148,719,3247,14),.066,pan,.14)
    room.play(.027,hit(rng.uniform(69,83),.214,.081),.436,pan,.17)
    room.play(.031,scrape(.169,101,413,17),.351,pan,.171)
    room.play(.139,scrape(.237,137,726,16),.267,pan,.216)
    room.play(.081,scrape(.26,1356,5213,6),.063,pan,.133)
    for _ in range(22):
        room.play(rng.uniform(.026,.267),scrape(.031,1274,6030,89),
                  rng.uniform(.019,.119),rng.uniform(-.32,.32),.149)
    return room.render(.718)


def render(name):
    global rng
    rng = score.rng = np.random.default_rng(23451+list(LENGTH).index(name))
    loop = name=="Quay"
    room = Room(LENGTH[name],loop)
    if loop:
        canopy(room)
        ensemble(room)
        bazaar(room)
        x=room.render(2.486)
    else:
        x=effects(room,name)
    hp=signal.butter(2,37,btype="highpass",fs=HZ,output="sos").astype("f")
    for channel in range(2):
        y=x[:,channel]
        padded=np.hstack((y[-HZ:],y)) if loop else y
        y[:]=signal.sosfilt(hp,padded)[-len(y):]
    if not loop:
        x*=window(clock(LENGTH[name]),.002,min(.307,LENGTH[name]*.246))[:,None]
    drive=1.69 if loop else 1.22
    x*=drive/np.max(np.abs(x))
    np.tanh(x,out=x)
    peak=-10.5 if name.startswith("Step") else -5.72
    x*=32767*10**(peak/20)/np.max(np.abs(x))
    x+=rng.random(x.shape,dtype="f")-rng.random(x.shape,dtype="f")
    OUT.mkdir(exist_ok=True,parents=True)
    wavfile.write(OUT/f"{name}.wav",HZ,np.rint(x).astype("<i2"))


def verify(name):
    path=OUT/f"{name}.wav"
    with wave.open(str(path)) as f:
        assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(HZ,2,2)
        assert f.getnframes()==round(LENGTH[name]*HZ)
    assert path.stat().st_size==44+4*round(LENGTH[name]*HZ)
    _,x=wavfile.read(path)
    x=x.astype("f")/32768
    peak=np.max(np.abs(x))
    rms=np.sqrt((x*x).mean())
    assert .236<peak<.621 and .011<rms<.21
    if name=="Quay":
        assert np.min(np.std(x.reshape(126,HZ,2),axis=1))>.012
        change=np.percentile(np.abs(np.diff(x[:HZ*8],axis=0)),99.9,axis=0)
        assert np.all(np.abs(x[0]-x[-1])<change)
        print(f"Quay integrated {loudness(x):.1f} LUFS")
    else:
        assert np.max(np.abs(x[[0,-1]]))<.0001
    print(f"{name:12} {LENGTH[name]:6.2f} s  peak {20*np.log10(peak):5.1f} dBFS  RMS {20*np.log10(rms):5.1f} dBFS",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names",nargs="*")
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    for key in args.names or LENGTH:
        if key not in LENGTH:
            parser.error(f"Choose from {', '.join(LENGTH)}")
        if not args.verify:
            render(key)
        verify(key)
    total=sum((OUT/f"{name}.wav").stat().st_size for name in LENGTH if (OUT/f"{name}.wav").exists())
    assert total<27_000_000
    print(f"{total:,} bytes")

