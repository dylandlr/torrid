"""Cut The Price of Rain from the verified local camera passes, voiced performances,
original story films and the gameplay trial. No network or service access.
"""
import subprocess as sp
from pathlib import Path
import numpy as np
import re

from movies import ROOT, executable
from trailer import clock

P=ROOT/'Previews'
OUT=P/'ThePriceOfRain.mp4'
T,PORTRAITS,STREET=[P/(name+'.mp4') for name in ('Torrid','Performances','WorkingVey')]
FF=str(executable())
FPS=24
RATE=48000
# Source seconds, duration. Sound carries across the hospital and quay cutaways.
PICTURE=[
 (T,0,4),(T,8,4),
 (PORTRAITS,0,2),(STREET,8.75,1.5),(T,25,1.75),
 (PORTRAITS,5.25,3.75),(PORTRAITS,9,2.125),(PORTRAITS,13.75,1.625),
 (STREET,12.75,2),(STREET,16.75,2),(STREET,24.75,2),
 (PORTRAITS,18.75,3),(STREET,20.875,2.25),
 (T,32,16),(PORTRAITS,21.75,4),(T,64,20)
]
DURATION=sum(length for _,_,length in PICTURE)
assert DURATION==72

def audio(file):
    data=sp.check_output([FF,'-v','error','-nostdin','-threads','1','-i',str(file),'-vn',
                          '-f','f32le','-ac','2','-ar',str(RATE),'-'])
    return np.frombuffer(data,'<f4').reshape(-1,2)

def sound():
    output=np.zeros((int(RATE*DURATION),2),np.float32)
    def add(track,first,at,length,level=1.,attack=.02,release=.03):
        n=round(length*RATE)
        p=round(first*RATE)
        q=round(at*RATE)
        a,b=round(attack*RATE),round(release*RATE)
        x=track[p:p+n].copy()
        x[:a]*=np.linspace(0.,1.,a)[:,None]
        x[-b:]*=np.linspace(1.,0.,b)[:,None]
        output[q:q+len(x)]+=x*level
    score=audio(ROOT/'Saved/Score84.wav')
    time=np.arange(len(score))/RATE
    gain=np.interp(time,[0,3.65,4.1,7.25,8,20.75,21.55,26,26.8,30,30.8,32],
                  [.82,.82,.31,.34,.27,.27,.65,.65,.27,.27,.71,1.])
    add(score*gain[:,None],0,0,32.01,.96,.03,.022)
    add(audio(ROOT/'Art/LocalCast/VO_rain.wav'),0,4.31,3.16,1.23)
    lead=audio(PORTRAITS)
    add(lead,0,8,12.75,1.03,.04,.027)
    add(lead,18.75,26.75,3.,1.09)
    add(lead,21.75,47.99,4.25,1.11,.13,.035)
    amb=audio(STREET)
    for src,when,span in [(8.75,10,1.5),(12.75,20.75,2),(16.75,22.75,2),(24.75,24.75,2),(20.875,29.75,2.25)]:
        add(amb,src,when,span,.28,.15,.11)
    old=audio(T)
    add(old,31.99,31.99,16.01,1.,.016,.31)
    add(old,63.75,51.75,20.25,.97,.35,.04)
    # Preserve headroom for the AAC encode and avoid a hard clip on transitions.
    assert np.isfinite(output).all()
    for start in range(0,len(output),RATE):
        assert np.abs(output[start:start+RATE]).max()>.001
    output*=min(1.,.89/np.abs(output).max())
    return output.astype('<f4').tobytes()

def titles():
    cues=[(4.31,7.47,'Iona  ·  Everything caught in the rain stays there.'),
          (8.125,9.795,'Iona  ·  The hospital bids its silver.'),
          (9.905,13.08,'The quays bid the weight of that silver in copper.'),
          (13.417,14.188,'Sef  ·  Hang on.'),
          (14.262,16.945,'Got half the quay trying to listen down this pipe.'),
          (17.167,18.99,'Mara  ·  This is Mara, fever ward.'),
          (19.105,20.731,'Keep talking if I go quiet.'),
          (26.917,29.79,'Osric  ·  How many people may travel\non a ticket with no name on it?'),
          (32,34.35,'[The Ninth Bell rings]'),
          (39.208,42.198,'Iona  ·  Look up! The second flight.'),
          (48.407,50.202,'Keeper  ·  The rich sent their clerks.'),
          (50.315,52.22,'The dead sent their daughters.')]
    return '\n'.join(f'{i}\n{clock(a)} --> {clock(b)}\n{text}\n' for i,(a,b,text) in enumerate(cues,1))

def main():
    pending=OUT.with_suffix('.tmp.mp4')
    argv=[FF,'-y','-hide_banner','-nostdin','-loglevel','error','-xerror','-filter_complex_threads','2']
    streams=[]
    for i,(source,first,length) in enumerate(PICTURE):
        frames=round(length*FPS)
        assert frames==length*FPS and first*FPS==round(first*FPS)
        argv+=['-threads','1','-ss',str(first),'-t',str(length),'-i',str(source)]
        streams.append(f'[{i}:v]trim=end_frame={frames},setpts=N/(24*TB),setsar=1,format=yuv420p[c{i}]')
    streams.append(''.join(f'[c{i}]' for i in range(len(PICTURE)))+f'concat=n={len(PICTURE)}:v=1:a=0,fps=24[v]')
    argv+=['-f','f32le','-ar',str(RATE),'-ac','2','-i','pipe:0','-filter_complex',';'.join(streams),'-map','[v]',
           '-map',f'{len(PICTURE)}:a','-c:v','libx264','-preset','veryfast','-threads','4','-crf','15',
           '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-metadata','title=TORRID | The Price of Rain',
           '-c:a','aac','-b:a','256k','-movflags','+faststart',str(pending)]
    sp.run(argv,input=sound(),check=True)
    check=sp.run([FF,'-nostdin','-hide_banner','-xerror','-threads','2','-i',str(pending),'-af','volumedetect',
                  '-progress','pipe:1','-f','null','-'],check=True,capture_output=True,text=True)
    frames=int(re.findall(r'^frame=(\d+)',check.stdout,re.M)[-1])
    assert frames==1728,frames
    assert '1920x1080' in check.stderr and '48000 Hz, stereo' in check.stderr
    print(frames,'frames, 24 fps, 1080p, 72 s')
    print('\n'.join(line for line in check.stderr.splitlines() if '_volume:' in line))
    pending.replace(OUT)
    OUT.with_suffix('.srt').write_text(titles(),encoding='utf8')
    print(OUT,OUT.stat().st_size)

if __name__=='__main__':
    main()
