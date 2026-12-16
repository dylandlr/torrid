"""Derive 60 Hz facial channels from the signed Fish Audio takes, never a guide track."""
import hashlib,json,wave,re,sys
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly
from scipy.ndimage import gaussian_filter1d
R=Path(__file__).resolve().parents[1]
# Listening marks in seconds, for these recordings only. Width is coarticulation time.
marks={
 'Brine':dict(round=[(2.22,.101),(2.35,.085)],wide=[(.155,.106),(.325,.087),(.99,.08),(1.47,.10),(2.49,.09),(2.84,.093)],press=[(1.315,.048),(2.686,.036)]),
 'Marl':dict(round=[(2.565,.078),(2.84,.079),(3.12,.077)],wide=[(.35,.125),(.627,.127),(1.985,.114),(2.345,.098),(3.48,.11)],press=[(.482,.041),(2.668,.045),(3.25,.052)])}
answers={
 'Brine':dict(round=[(.125,.095),(1.69,.11),(1.98,.08)],wide=[(.375,.068),(.631,.123),(1.45,.08),(2.17,.097)],press=[(.798,.041),(1.284,.04)]),
 'Marl':dict(round=[(.4,.08)],wide=[(.12,.081),(.848,.12),(1.62,.092),(1.89,.08),(2.43,.13)],press=[(1.231,.056)])}
signals={
 'Brine':dict(round=[(.038,.057),(.69,.079),(.935,.089),(1.32,.076)],wide=[(.12,.082),(1.803,.083),(2.017,.055)],press=[(.394,.04),(1.605,.035)]),
 'Marl':dict(round=[(1.98,.078)],wide=[(.09,.069),(.31,.058),(.64,.078),(1.43,.074),(1.84,.078),(2.145,.097)],press=[(.202,.053),(.79,.039),(1.61,.039),(2.029,.048)])}
def build(ed,reply=False,signal=False):
 cues=(signals if signal else answers if reply else marks)[ed]
 scene='Signal' if signal else 'Below' if reply else 'Bell'
 source='Signal' if signal else 'After' if reply else 'Speech'
 d=R/'Art/Player'/ed
 tag=scene+'_'+ed
 brief=json.loads((d/(source+'.json')).read_text(encoding='utf-8-sig'))
 take=json.loads((d/(source+'.ledger.json')).read_text())[tag]
 wav=d/(tag+'.wav')
 assert take['sha256']==hashlib.sha256(wav.read_bytes()).hexdigest()
 request=dict(voice_id=brief['voice'],model=brief['model'],text=brief['lines'][tag])
 assert take['digest']==hashlib.sha256(json.dumps(request).encode()).hexdigest()
 with wave.open(str(wav)) as w:
    assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,48000)
    samples=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
 pcm=resample_poly(samples,147,160)
 pcm=np.clip(pcm*(28500/np.max(np.abs(pcm))),-32767,32767).astype('<i2')
 out=R/'Content/AudioSource'/('VO_'+tag+'.wav')
 with wave.open(str(out),'wb') as w:
    w.setparams((2,2,44100,0,'NONE',''));w.writeframes(np.repeat(pcm,2).tobytes())
 assert out.stat().st_size==44+4*len(pcm)
 t=np.arange(0,len(samples)/48000+.069,1/60)
 def curve(key):return np.maximum.reduce([np.exp(-((t-c)/w)**2) for c,w in cues[key]])
 frames=np.pad(samples,(0,len(t)*800-len(samples))).reshape(-1,800)
 rms=np.sqrt(np.mean(frames**2,axis=1))
 strength=np.clip((rms-np.percentile(rms,15))/(np.percentile(rms,93)+1),0,1)**.54
 env=gaussian_filter1d(strength,1.49)
 anticipatory=np.maximum(env,np.roll(env,-2)*.95)
 anticipatory[-3:]=0
 press=curve('press')
 wide=curve('wide')*(1-press)
 purse=curve('round')*(1-press)
 jaw=anticipatory*(.84-.28*wide-.25*purse)*(1-press)
 a=np.stack([jaw,purse*.74,wide*.62,press],axis=1).clip(0,1)
 a[-1]=0
 path=R/'Content/Models'/(ed+scene+'.vis')
 path.write_bytes(np.rint(a*255).astype('u1').tobytes())
 data=dict(provider='Fish Audio',voice=brief['voice'],model=brief['model'],source_sha256=take['sha256'],credits=take['credits_charged'],
           seconds=len(samples)/48000,rate=60,keys=len(t),channels=['Jaw','Round','Wide','Press'],markers=cues,
           waveform_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),curves_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
 (d/(scene+'Performance.json')).write_text(json.dumps(data,indent=2))
 print(ed,data['credits'],len(t),a.max(axis=0))
if __name__=='__main__':
 for edition in ([x for x in sys.argv[1:] if x not in ('--reply','--signal')] or marks):build(edition,'--reply' in sys.argv,'--signal' in sys.argv)
