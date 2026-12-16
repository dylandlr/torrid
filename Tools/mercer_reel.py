"""Edit verified, existing game cues against the eight 48-frame comparison takes."""
from studio_streets import D,R,digest
import studio
from movies import executable
import json,subprocess,re,wave,sys
import numpy as np
from scipy.signal import butter,sosfilt
folder=D/'Cases'
sound=folder/'Mercer.wav'
def mix():
    assert not sound.exists()
    hz=44100
    v=np.zeros((hz*16,2),dtype=np.float64)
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
    add('StreetSong',0,-23,offset=6.)
    add('WardChime',.3,-31,-.38,2.7)
    add('WalkCloth2',2.16,-38,.25)
    add('WardBird',3.76,-32,.56,3.1)
    add('WardWood',5.94,-30,-.46,2.6)
    add('WardCoin',7.65,-32,.38,2.1)
    add('WardChime',10.06,-34,.31,2.2)
    add('WardLoom',11.76,-29,-.52,3.3)
    add('WalkCloth3',12.47,-38,-.37)
    add('WardBird',14.27,-36,.5)
    for i in range(8):
        for j in range(3):
            add('WalkBoot'+str(1+(i*3+j)%4),i*2+.48+.47*j,-39+j,.11*(-1)**j)
    v[:11025]*=np.linspace(0,1,11025)[:,None]
    v[-66150:]*=np.linspace(1,0,66150)[:,None]
    v*=.77/np.max(abs(v))
    with wave.open(str(sound),'wb') as f:
        f.setparams((2,2,hz,0,'NONE',''))
        f.writeframes(np.rint(v*32767).astype('<i2').tobytes())
    studio.write(folder/'CueSheet.json',json.dumps(dict(audio=digest(sound),cues=sheet),indent=1))
    print('mix db rms',20*np.log10(np.mean(v*v)**.5),'music and effects',len(set(q['cue'] for q in sheet)))

def film():
    src=folder/'Live/Pavement.mp4'
    assert digest(src)==json.loads((folder/'Live/Proof.json').read_text())['movie']
    assert digest(sound)==json.loads((folder/'CueSheet.json').read_text())['audio']
    dst=studio.D/'Mercer.mp4'
    ff=str(executable())
    subprocess.run([ff,'-n','-loglevel','error','-i',str(src),'-i',str(sound),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','224k','-movflags','+faststart',str(dst)],check=True)
    test=subprocess.run([ff,'-loglevel','error','-xerror','-i',str(dst),'-map','0:v','-map','0:a','-progress','pipe:1','-f','null','-'],capture_output=True,text=True,check=True)
    assert 'frame=384\n' in test.stdout
    studio.event('Export','The shop windows / Windows','16 s at 24 fps. The picture is a straight capture. The score and ElevenLabs effects were mixed separately.',dst,'Verified')
if __name__=='__main__':
    if '--mix' in sys.argv:mix()
    else:film()
