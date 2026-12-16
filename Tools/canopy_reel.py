"""Edit verified, existing game cues against the five 96-frame comparison takes."""
from studio_streets import D,R,digest
import studio
from movies import executable
import json,subprocess,re,wave,sys
import numpy as np
from scipy.signal import butter,sosfilt
folder=D/'CanopyStudy'
sound=folder/'Exchanges.wav'
def mix():
    if sound.exists() and not (folder/'Dry.wav').exists():
        import shutil
        shutil.copyfile(sound,folder/'Dry.wav')
        shutil.copyfile(folder/'CueSheet.json',folder/'Dry.json')
    hz=44100
    v=np.zeros((hz*20,2),dtype=np.float64)
    master=json.loads((studio.D/'SluiceAudio.json').read_text())['files']
    names=set(json.loads((studio.D/'SoundInventory.json').read_text())['verified_stems'])
    sheet=[]
    def add(name,at,level,pan=0,span=20,offset=0):
        assert name=='StreetSong' or name in names
        path=R/'Content/AudioSource'/(name+'.wav')
        assert digest(path)==master[path.name]
        start=int(round(at*hz))
        with wave.open(str(path)) as f:
            assert f.getparams()[:3]==(2,2,hz)
            f.setpos(int(offset*hz))
            x=np.frombuffer(f.readframes(min(len(v)-start,round(span*hz))),'<i2').reshape(-1,2)/32768.
        n=min(int(.26*hz),len(x)//7)
        fade=np.sin(np.linspace(0,np.pi*.5,n))**2
        x[:n]*=fade[:,None];x[-n:]*=fade[::-1,None]
        x*=10**(level/20)/max(.001,np.sqrt((x*x).mean()))
        if name.startswith('Ward'):
            level-=5 if name in ('WardHammer','WardBird','WardChime') else 4
            x=sosfilt(butter(2,3700,fs=hz,output='sos'),x,axis=0)*10**((-5 if name in ('WardHammer','WardBird','WardChime') else -4)/20)
            for dt,g in [(.057,.19),(.112,.106),(.168,.067)]:
                i=start+round(hz*dt)
                n=min(len(x),len(v)-i)
                if n>0:v[i:i+n]+=x[:n,::-1]*g
        v[start:start+len(x)]+=x*np.sqrt([1-pan,1+pan])
        sheet.append(dict(cue=name,at=at,pan=pan,rms_db=level,samples=len(x),offset=offset))
    add('StreetSong',0,-22,offset=4.)
    add('WardBird',0,-35,-.61)
    add('WalkCasters1',1.35,-36,.55)
    add('WardChime',2.7,-30,.38)
    add('WardLoom',4.55,-33,-.7)
    add('WardHammer',7.94,-31,.64,4.4)
    add('PortPiston',9.83,-32,-.48)
    add('WardCoin',11.94,-36,-.34,3.6)
    add('WardBird',14.85,-36,.53)
    add('WardWood',16.72,-35,-.5)
    # Each half-step covers just under a metre on the fixed approach.
    for i in range(49):
        at=.12+.405*i+.015*np.sin(i*2.3)
        add('WalkBoot'+str(1+i%4),at,-37+(i%3),.13*(-1)**i)
        if i%5==3:add('WalkCloth'+str(1+(i//5)%4),at-.092,-42,.29)
    v[:11025]*=np.linspace(0,1,11025)[:,None]
    v[-66150:]*=np.linspace(1,0,66150)[:,None]
    v*=.77/np.max(abs(v))
    with wave.open(str(sound),'wb') as f:
        f.setparams((2,2,hz,0,'NONE',''))
        f.writeframes(np.rint(v*32767).astype('<i2').tobytes())
    studio.write(folder/'CueSheet.json',json.dumps(dict(audio=digest(sound),cues=sheet),indent=1))
    print('mix db rms',20*np.log10(np.mean(v*v)**.5),'music and effects',len(set(q['cue'] for q in sheet)))
def make():
    ff=str(executable())
    assert digest(sound)==json.loads((folder/'CueSheet.json').read_text())['audio']
    for edition in ('Sluice','Canopy'):
        r=json.loads((D/(edition+'Crossing')/'Checks.json').read_text())
        assert len(r['frames'])==480 and r['cuts']==[4,8,12,16]
        assert digest(studio.D/(edition+'Crossing.mp4'))==r['video']
        assert r['module']==digest(R/f'Builds/{edition}/Windows/Torrid/Binaries/Win64/Torrid.exe')
    after=studio.D/'CanopyCrossing.mp4'
    reel=studio.D/'Exchanges.mp4'
    proof=studio.D/'CanopyPair.mp4'
    def encode(args,path):
        subprocess.run([ff,'-v','error','-nostdin','-n',*args,'-movflags','+faststart',str(path)],check=True)
        decoded=subprocess.run([ff,'-xerror','-i',str(path),'-af','volumedetect','-progress','pipe:1','-f','null','-'],capture_output=True,text=True,check=True)
        assert 'frame=480\n' in decoded.stdout and '24 fps' in decoded.stderr
        assert ('1600x900' if path==reel else '3200x900') in decoded.stderr
        if path==reel:
            assert '44100 Hz, stereo' in decoded.stderr
            peak=float(re.findall(r'max_volume: (-?\d+\.\d+) dB',decoded.stderr)[-1]);assert -5<peak<-.2
        print(path.name,digest(path))
    encode(['-i',str(after),'-i',str(sound),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','224k'],reel)
    studio.event('Export','Walk the exchanges','Five packaged game captures. The edit uses the existing score and ElevenLabs effects.',reel,'Verified')
    encode(['-i',str(studio.D/'SluiceCrossing.mp4'),'-i',str(after),'-filter_complex','hstack=inputs=2','-an','-c:v','libx264','-preset','veryfast','-g','24','-threads','5','-crf','16','-pix_fmt','yuv420p'],proof)
if __name__=='__main__':
    if '--mix' in sys.argv:mix()
    else:make()
