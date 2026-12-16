"""Clockwork study sound. Original mechanical Foley and a separate camera review mix."""
from movies import ROOT, executable
from pathlib import Path
import subprocess as sp, numpy as np, sys, tempfile,shutil
ff=str(executable())
def signal(path):
    b=sp.check_output([ff,'-nostdin','-v','error','-i',str(path),'-vn','-ac','2','-ar','48000','-f','s16le','-'])
    return np.frombuffer(b,'<i2').reshape(-1,2)
six=signal(ROOT/'Previews/Crick.mp4')[:288000]
assert len(six)==288000
if '--pcm' in sys.argv:
    # Stereo 48 kHz 16-bit, starts at sample zero of the recorded loop.
    (ROOT/'Art/Crick.pcm').write_bytes(six.tobytes())
    print('Wrote six-second editor loop')
    sys.exit()
sec=17.0
n=int(sec*48000)
t=np.arange(n,dtype='f8')/48000
def source(name):return signal(ROOT/'Content/AudioSource'/(name+'.wav')).astype('f8')/32768
def envelope(a):return np.interp(t,*zip(*a))[:,None]
score=source('StreetSong')
bed=np.tile(score,(4,1))[4*48000:4*48000+n]*.30
phase=80*2000
mechanism=np.tile(six,(4,1))[phase:phase+n].astype('f8')/32768
bed+=mechanism*envelope([(0,.072),(3.89,.11),(4,.025),(6.9,.03),(7.07,.37),(9.9,.3),(10.03,.055),(12.9,.06),(13.04,.76),(16.7,.80),(17.,0)])
def put(at,sample,gain):
    i=round(at*2000)
    value=sample[:max(0,n-i)]
    bed[i:i+len(value)]+=value*gain
for i,frame in enumerate((18,46,71,109,137,176,209,259,281,323,352)):
    put(frame,source('StepCourt'+str(2+i%2)),.33)
put(334,source('PulseQuay'),.115)
bed*=envelope([(0,0),(.38,1),(16.25,1),(17,0)])
bed*=envelope([(0,0),(.18,1),(10.86,1),(17.0,0)])
bed*=min(1.18,.84/max(.01,np.max(np.abs(bed))))
assert np.isfinite(bed).all() and np.max(abs(bed))>.15
out=ROOT/'Previews'/'AshWalk.mp4'
with tempfile.TemporaryDirectory(dir=ROOT/'Saved') as temp:
    path=Path(temp)/'HandsSound.mp4'
    sp.run([ff,'-v','error','-nostdin','-i',str(out),'-f','f32le','-ac','2','-ar','48000','-i','pipe:0','-map','0:v:0','-map','1:a:0',
            '-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',str(path)],input=bed.astype('<f4').tobytes(),check=True)
    assert len(signal(path))>=n
    sp.run([ff,'-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
    shutil.copyfile(path,out)
print('PASS 17.0 seconds with separate Foley mix. Peak %.2f dB'%(20*np.log10(abs(bed).max())))
