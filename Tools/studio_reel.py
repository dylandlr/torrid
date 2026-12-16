"""Reproducible Unreal cue reels. Stage a release, record it, then verify the submix."""
from pathlib import Path
import json, sys, wave, re, subprocess, hashlib, shutil, os
from scipy.io import wavfile
from scipy.signal import correlate
import numpy as np
import studio
from check_opal_audio import sha

R=studio.R
D=studio.S/'Mixer'
def master(path):
    fs,z=wavfile.read(path)
    assert z.ndim==2 and z.shape[1]==2 and fs==44100 and z.dtype==np.int16
    step=round(65536*fs/48000)
    phase=np.arange(round(len(z)*48000/fs),dtype=np.int64)*step
    i=phase>>16
    weight=(phase&65535)/65536.
    return z[i].astype(float)*(1-weight[:,None])+z[np.minimum(i+1,len(z)-1)].astype(float)*weight[:,None]

def run(reel,verify):
    if not __debug__:raise RuntimeError('Assertions required')
    assert re.fullmatch('[A-Za-z][A-Za-z0-9]{2,40}',reel)
    recipe=json.loads((D/(reel+'.json')).read_text())
    assert len(recipe)==len(set(recipe)) and 0<len(recipe)<=64
    prov=json.loads((studio.S/'sound/Masters/Provenance.json').read_text())['outputs']
    for ext in ('cpp','h'):
        rel='Source/Torrid/TideAudio.'+ext
        assert sha(R/rel)==sha(D/rel)
    wav=D/'Saved/BouncedWavFiles'/(reel+'.wav')
    log=D/(reel+'.log')
    rows=[];time=.45
    for name in recipe:
        # Area zero is the court. In MixerGame this maps Pulse to itself.
        if name=='Pulse':
            assert 'int32 Area = 0;' in (D/'Source/Torrid/TideAudio.h').read_text()
            assert '{TEXT("Eclipse"), TEXT("Pulse"),' in (D/'Source/Torrid/TideAudio.cpp').read_text()
        assert name in prov and name not in ('Step','Rain','Crick','Select')
        rel='Content/AudioSource/'+name+'.wav'
        path=R/rel
        wanted=prov[name]['sha256']
        assert all(sha(folder/rel)==wanted for folder in (R,studio.S/'Opal/Preview',studio.S/'Final/Preview'))
        if not verify and not (D/rel).exists():shutil.copyfile(path,D/rel)
        assert sha(D/rel)==wanted
        with wave.open(str(path)) as w:duration=w.getnframes()/w.getframerate()
        rows.append((name,path,time,duration))
        time+=duration+.36
    assert time<160
    playlist=''.join(f'{n} {dur:.8f}\n' for n,_,_,dur in rows)
    plan=D/(reel+'.txt')
    if not verify:
        assert not wav.exists() and not log.exists()
        studio.write(plan,playlist)
        exe=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
        studio.job('Audio','Unreal / '+reel,'Recording '+str(len(rows))+' cues at 48 kHz','running')
        flags=['/Engine/Maps/Entry?game=/Script/Torrid.MixerGame','-game','-AudioMixer','-DisablePlugins=ModelContextProtocol','-StudioReel='+reel,'-RenderOffscreen','-NoGamepad','-Unattended','-NoSteam','-NoSplash','-NoP4','-NoLiveCoding','-NoScreenMessages','-windowed','-ResX=640','-ResY=360',f'-Seconds={int(time+24)}','-Abslog='+str(log),'-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(R/'Saved/HandPreviewCache')]
        subprocess.run([str(exe),str(D/'Torrid.uproject'),*flags],cwd=D,check=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=250)
    assert plan.read_text()==playlist
    data=log.read_text(encoding='utf8',errors='replace')
    assert not re.search(r': Error:|Fatal error|Ensure condition failed',data)
    assert "Game class is 'MixerGame'" in data and 'LogAudioMixer: Display: Using Audio Hardware Device' in data and 'LogExit: Exiting.' in data
    assert re.findall(r'STUDIO cue (\w+)',data)==recipe
    fs,y=wavfile.read(wav)
    assert fs==48000 and y.shape[1]==2 and y.dtype==np.int16
    assert abs(len(y)/fs-time-.2)<.3 and np.max(abs(y.astype(float)))<32767
    result={}
    for name,path,at,dur in rows:
        x=master(path)
        i=round((at-.15)*fs)
        z=y[i:i+len(x)+round(.3*fs)].astype(float)
        start=int(correlate(z.mean(1),x.mean(1),mode='valid',method='fft').argmax())
        sample=z[start:start+len(x)]
        corr=[float(np.corrcoef(sample[:,k],x[:,k])[0,1]) for k in (0,1)]
        delay=(start+i)/fs-at
        print(name,round(delay,5),corr)
        assert abs(delay)<.09 and min(corr)>.96,(name,delay,corr)
        result[name]=dict(original=sha(path),at=at,observed_delay=delay,correlation=corr,window_seconds=dur)
    proof=dict(recording=sha(wav),rate=fs,details=result)
    out=studio.D/(reel+'Proof.json')
    if verify:assert json.loads(out.read_text())==proof
    else:
        studio.write(out,json.dumps(proof,indent=2))
        studio.event('Audio','Unreal / '+reel,'Recorded at 48 kHz. Both channels checked for '+', '.join(recipe)+'.',wav,'Listen')
        studio.event('Export',reel+' submix check','Source hashes, stereo correlation and measured time offsets.',out,'Verified')

if __name__=='__main__':run(sys.argv[1],'--verify' in sys.argv)

