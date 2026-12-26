"""Helpers for master.py: load audio and find the spoken stretches. Run on its own with audio files it prints and transcribes them."""
import sys,numpy as np,subprocess,parselmouth

SR=48000
def load(p):
    r=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    return np.frombuffer(r,np.float32).astype(float)
def env(x,w=.01):
    n=int(SR*w);return 20*np.log10(np.sqrt(np.convolve(x*x,np.ones(n)/n,'same'))+1e-9)
def segments(x,floor=-48,gap=.09):
    e=env(x);on=e>floor;i=np.flatnonzero(on);
    if not len(i):return []
    out=[];s=p=i[0]
    for k in i[1:]:
        if k-p>gap*SR:out.append((s/SR,p/SR));s=k
        p=k
    return out+[(s/SR,p/SR)]
if __name__=='__main__':
    from faster_whisper import WhisperModel
    m=WhisperModel('small.en',compute_type='int8')
    for p in sys.argv[1:]:
        x=load(p);print(p,len(x)/SR,'peak',abs(x).max())
        
        for a,b in segments(x,gap=.17):
            y=x[int(a*SR):int(b*SR)];f=parselmouth.Sound(y,SR).to_pitch_ac(pitch_floor=60,pitch_ceiling=350).selected_array['frequency'];f=f[f>0]
            print('   %.2f-%.2f %.2fs rms %.1f'%(a,b,b-a,20*np.log10(np.sqrt((y*y).mean())+1e-9)),'f0 med %.0f range %.0f-%.0f end %.0f'%(np.median(f),*np.percentile(f,[5,95]),np.median(f[-6:])) if len(f)>5 else 'unvoiced')
        segs,_=m.transcribe(np.interp(np.arange(0,len(x),3),np.arange(len(x)),x).astype(np.float32),word_timestamps=True,condition_on_previous_text=False)
        for s in segs:print('  %.2f-%.2f %s'%(s.start,s.end,s.text))
