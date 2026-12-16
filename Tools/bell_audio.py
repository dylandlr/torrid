"""Original bell, air, metal and resonator cues for the clock trial."""
from pathlib import Path
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,resample_poly
from fractions import Fraction
import numpy as np
base=Path(__file__).resolve().parents[1]
out=base/'Content/AudioSource'
r=44100
rng=np.random.default_rng(614)
def write(name,x,amp=.78):
    if x.ndim==1:x=np.stack([x+.16*np.pad(x[:-609],(609,0)),x+.13*np.pad(x[:-821],(821,0))],axis=-1)
    x*=amp/max(abs(x).max(),.001)
    x[:100]*=np.linspace(0,1,100)[:,None]
    x[-500:]*=np.linspace(1,0,500)[:,None]
    wavfile.write(out/(name+'.wav'),r,np.round(x*32767).astype('<i2'))
for file in (base/'Saved/Casting').glob('Trial*.wav'):
    sr,x=wavfile.read(file)
    ratio=Fraction(r/(sr*.931)).limit_denominator(1200)
    x=resample_poly(x.astype(float),ratio.numerator,ratio.denominator)
    if x.ndim==2:x=x.mean(axis=1)
    write(file.stem,x,.88)
def sound(name,seconds,freq,bend,decay,noise,low,metal,swirl):
    t=np.arange(int(r*seconds))/r
    phase=np.cumsum(freq+bend*np.exp(-t*23)+swirl*np.sin(t*16))*np.pi*2/r
    rnd=sosfilt(butter(2,low,fs=r,output='sos'),rng.standard_normal(len(t)))
    tone=np.sin(phase)+.42*np.sin(phase*1.99)+.23*np.sin(phase*3.07)
    tone*=np.exp(-t*decay)
    for i,k in enumerate([1,1.493,2.024,2.71,4.14]):
        tone+=metal/(1+.52*i)*np.sin(t*freq*k*6.28318)*np.exp(-t*(2+i))
    x=tone+noise*rnd*np.exp(-t*(decay+2))
    write(name,x,.86)
sound('Starshot',.53,157,1520,9,1.6,5300,.14,-93)
sound('Fanburst',.85,76,390,7,3.2,3000,.32,19)
sound('CrescentArc',.62,315,-252,6,4.3,3700,.18,181)
sound('IronPeal',1.23,103,147,7,3,1300,.86,7)
sound('StillHour',2.2,412,1280,2,1.8,530,.89,-240)
sound('FullToll',2.2,83,385,2,2.2,1100,1.1,42)
sound('SlipWind',.48,107,-80,5,5,1500,.05,47)
sound('Shard',.54,832,240,13,3,9800,.64,44)
sound('BreakWing',1.02,127,610,6,3.3,6100,.29,66)
sound('StrikeGlass',.69,80,63,6,3,800,.4,12)
sound('Flask',1,621,-434,4,2,1600,.4,166)
sound('ChargeDew',.86,1011,-882,5,3,2500,.33,228)
sound('Chamber',.33,253,240,18,5,2500,.22,8)
sound('MothCall',.68,267,172,5,1.1,1200,.26,82)
# 12-second pulse cue, also used under the trailer gameplay insert.
t=np.arange(12*r)/r
x=np.zeros_like(t)
for i in range(48):
    u=t[:min(len(t)-i*r//4,r*2)]
    kick=np.sin(6.283*(51*u-2*np.exp(-55*u)))*np.exp(-u*7)
    pitch=[146.83,174.61,220,293.67,261.63,220,164.81,146.83][i%8]
    chime=sum(np.sin(6.283*pitch*k*u)/k for k in [1,2.01,3.97,6.03])
    hiss=sosfilt(butter(2,3800,fs=r,output='sos'),rng.standard_normal(len(u)))
    voice=chime*np.exp(-u*5)*.22+(1 if i%4==0 else .45 if i%4==3 else 0)*kick+hiss*np.exp(-u*22)*(.9 if i%4==2 else .18)
    x[i*r//4:i*r//4+len(u)]+=voice
write('BellDrive',x,.63)

