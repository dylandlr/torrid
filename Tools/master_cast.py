"""Master locally rendered voices for Unreal. Preserve every source take."""
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,resample_poly
from fractions import Fraction
from movies import ROOT
source=ROOT/'Art/LocalCast'
out=ROOT/'Content/AudioSource'
def filt(data,hz,kind='low'):
    return sosfilt(butter(2,hz,btype=kind,fs=44100,output='sos'),data)
def mix(key,who,clip):
    sr,a=wavfile.read(source/(key+'.wav'))
    if a.ndim==2:a=a[:,0]
    x=a.astype(np.float64)/(32768 if a.dtype==np.int16 else 1)
    audible=np.flatnonzero(np.abs(x)>.009*np.max(np.abs(x)))
    x=x[max(0,audible[0]-int(sr*.055)):audible[-1]+int(sr*.145)]
    rate={'Iona':.931,'Mara':.977,'Sef':1.043,'Keeper':1.0}[who]
    ratio=Fraction(44100/(sr*rate)).limit_denominator(1200)
    x=resample_poly(x,ratio.numerator,ratio.denominator)
    x=filt(x,68,'high')
    if who=='Iona':x+=.26*filt(x,440)-.15*filt(x,5200,'high')
    if who=='Sef':x+=.06*filt(x,2700,'high')
    if who=='Mara':x+=.14*filt(x,680)
    x*=.137/max(.001,np.sqrt(np.mean(x*x)))
    def delay(t):
        n=int(44100*t)
        return np.pad(x[:-n],(n,0))
    if who=='Keeper':
        x+=.062*filt(x,3300)*np.sin(2*np.pi*32*np.arange(len(x))/44100)
        pair=np.column_stack((x+.135*delay(.031)+.08*delay(.092),x+.122*delay(.037)+.085*delay(.106)))
    else:pair=np.column_stack((x,x))
    pair=np.tanh(pair)*.94
    pair[:441]*=np.linspace(0,1,441)[:,None]
    pair[-441:]*=np.linspace(1,0,441)[:,None]
    name=(source if clip else out)/('VO_'+key+'.wav')
    tmp=name.with_suffix('.pending')
    wavfile.write(tmp,44100,np.round(pair*32767).astype('<i2'))
    tmp.replace(name)
    return round(len(pair)/44100,4)
nodes={}
for name in ('story','quay','undercroft'):
    nodes.update(json.loads((ROOT/'Content/Story'/(name+'.json')).read_text(encoding='utf-8-sig'))['nodes'])
items={n:v['speaker'] for n,v in nodes.items() if v['speaker'] in ('Iona','Mara','Sef','Keeper')}
spots={'salt':'Keeper','rain':'Iona','blink':'Iona','ionaprice':'Iona'}
assert len(items)==42
if __name__=='__main__':
    import sys
    demo='--demo' in sys.argv
    plan={**items,**spots}
    if not demo:assert all((source/(k+'.wav')).exists() for k in plan)
    for key,who in plan.items():
        if demo and key not in ('iona','mara','sef','keeper','seal','summons',*spots):continue
        print(key,mix(key,who,demo or key in spots),flush=True)

