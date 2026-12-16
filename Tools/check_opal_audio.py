"""Verify the captured Unreal submix against the installed Opal cues."""
from pathlib import Path
import numpy as np,json,hashlib
from scipy.io import wavfile
from scipy.signal import correlate

R=Path(__file__).resolve().parents[1]
D=R/'Saved/Studio/Mixer'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def run():
    log=(D/'OpalAudio.log').read_text(encoding='utf8',errors='replace')
    errors=[s for s in log.splitlines() if ': Error:' in s or 'Fatal error' in s]
    assert not errors,errors[:4]
    assert "Game class is 'MixerGame'" in log and 'LogAudioMixer: Display: Using Audio Hardware Device' in log
    assert 'LogExit: Exiting.' in log
    path=D/'Saved/BouncedWavFiles/OpalAudition.wav'
    sr,y=wavfile.read(path)
    assert sr==48000 and y.shape[1]==2 and y.dtype==np.int16
    assert 55<len(y)/sr<58 and np.max(abs(y.astype(float)))<32767
    y=y.astype(float).mean(1)
    result={}
    timing=json.loads((D/'Timing.json').read_text())
    for name,at in timing:
        rel='Art/Crick.pcm' if name=='Crick' else 'Content/AudioSource/'+name+'.wav'
        orig=R/rel
        staged=D/('Content/AudioSource/CourtContact.wav' if name=='Step' else rel)
        assert sha(staged)==sha(orig)
        for preview in ('Final','Opal'):
            assert sha(R/'Saved/Studio'/preview/'Preview'/rel)==sha(orig)
        if name=='Crick':
            x=np.fromfile(orig,dtype='<i2').reshape(-1,2).mean(1)
        else:
            fs,z=wavfile.read(orig)
            assert fs==44100 and z.shape[1]==2
            # UE 5.9 FRuntimeResampler uses a rounded 16.16 increment with
            # linear interpolation. An ideal ratio drifts by 1.59 samples
            # over ten seconds and incorrectly fails high-frequency cues.
            step=round(fs*65536/sr)
            n=round(len(z)*sr/fs) if name!='Rain' else sr*4
            phase=np.arange(n,dtype=np.int64)*step
            i=phase>>16
            weight=(phase&65535)/65536.
            mono=z.astype(float).mean(1)
            x=mono[i]*(1-weight)+mono[np.minimum(i+1,len(mono)-1)]*weight
        # Mixer fades weather in over 1.14 s. Measure the steady region.
        offset=2 if name=='Rain' else 0
        if offset:x=x[sr*offset:sr*(offset+2)]
        lo=round((at+offset-.13)*sr);hi=round((at+offset+.15)*sr)+len(x)
        window=y[lo:hi]
        idx=int(correlate(window,x,mode='valid',method='fft').argmax())
        captured=window[idx:idx+len(x)]
        peak=float(np.max(abs(captured)))
        match=float(x.dot(captured)/(np.linalg.norm(x)*np.linalg.norm(captured)+1e-10))
        error=round((idx+lo)/sr-(at+offset),6)
        print(name,round(match,4),error)
        result[name]=dict(original=sha(orig),at=at,observed_delay=error,correlation=match,peak=peak,window_seconds=len(x)/sr)
    assert len(result)==29
    failed=[name for name,row in result.items() if abs(row['observed_delay'])>.09 or row['correlation']<.96]
    assert not failed,failed
    output=dict(resampler='UE 5.9 linear 16.16',recording=sha(path),rate=sr,details=result)
    (R/'Previews/Studio/OpalAudioProof.json').write_text(json.dumps(output,indent=2))
    print('PASS 29 effects from installed audio in the 48 kHz submix.')
if __name__=='__main__':run()
