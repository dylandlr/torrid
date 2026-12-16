"""Reversible offline character mix. Originals remain in Art/SessionVoices."""
from pathlib import Path
import json,shutil,subprocess,sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt
from movies import ROOT,executable
out=ROOT/'Content/AudioSource'
raw=ROOT/'Art/SessionVoices'
raw.mkdir(exist_ok=True)
scripts={}
for name in ('story','quay','undercroft'):
    scripts.update(json.loads((ROOT/'Content/Story'/(name+'.json')).read_text(encoding='utf-8-sig'))['nodes'])
rate=44100
def tone(x,hz,kind='low'):
    return sosfilt(butter(2,hz,fs=rate,output='sos',btype=kind),x)
def take(p):
    role=scripts[p.stem[3:]]['speaker']
    src=raw/p.name
    if not src.exists(): shutil.copyfile(p,src)
    sr,a=wavfile.read(src)
    assert sr==rate and a.dtype==np.int16
    x=a.mean(axis=1)/32768.
    t=np.arange(len(x))/sr
    # Preserve cue lengths and caption anchors. Shift large-scale pitch
    # independently from smaller, phrase-local changes of pace.
    pitch,tract,body,air,grain,drift={
      'Iona':(.865,.948,.37,-.16,.085,.036),
      'Mara':(.947,.985,.17,-.08,.029,.028),
      'Sef':(1.074,1.035,.08,.07,.037,.032),
      'Keeper':(.934,1.018,.12,.035,.0,.018)
    }[role]
    data=subprocess.check_output([str(executable()),'-loglevel','error','-i',str(src),
        '-af',f'asetrate={round(rate*tract)},aresample=44100,rubberband=tempo={1/tract}:pitch={pitch/tract}:formant=preserved:pitchq=quality:transients=mixed',
        '-f','f32le','-ac','1','-'])
    y=np.frombuffer(data,dtype='<f4')
    seed=sum(map(ord,p.stem))
    r=np.random.default_rng(seed)
    knots=np.arange(0,t[-1]+.44,.43)
    # Subtle syllable-length fluctuations with exact endpoints.
    shift=np.cumsum(1+np.interp(t,knots,r.uniform(-drift,drift,len(knots)))+.004*np.sin(2*np.pi*5.2*t))
    y=np.interp(shift/shift[-1]*(len(y)-1),np.arange(len(y)),y)
    y=tone(y,66,'high')
    y+=body*tone(y,560)+air*tone(y,4400,'high')
    env=np.sqrt(np.maximum(0,tone(y*y,18)))
    y+=grain*(tone(y,1900)*tone(r.normal(0,1,len(y)),2500))
    y*=1+.07*np.sin(t*4.1+seed)*np.minimum(env*20,1)
    y*=.117/max(.002,np.sqrt(np.mean(y*y)))
    def echo(dt):
        n=int(dt*rate)
        return np.pad(y[:-n],(n,0))
    if role=='Keeper':
        # The porcelain automaton speaks through resonating metal.
        ring=tone(y,3100,'low')
        y+=.095*ring*np.sin(2*np.pi*37*t)
        a=y+.17*echo(.027)+.093*echo(.088)+.055*echo(.166)
        b=y+.17*echo(.034)+.093*echo(.094)+.055*echo(.172)
    else:
        a=y+.029*echo(.031)
        b=y+.029*echo(.038)
    samples=np.column_stack((a,b))
    samples=np.tanh(samples*1.12)*.92
    dest=p.with_suffix('.work.wav')
    wavfile.write(dest,rate,np.round(samples*32767).astype('<i2'))
    dest.replace(p)
    print(role,p.name,flush=True)
for f in sorted(out.glob('VO_*.wav')):
    if len(sys.argv)==1 or f.stem[3:] in sys.argv[1:]: take(f)
