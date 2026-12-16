"""Render the ten Unreal street shots with a separate local stereo mix."""
from movies import ROOT, executable
import subprocess
import re

def make_film():
    folder=ROOT/'Saved/WardFilm'
    for i in range(960):
        f=folder/f'Take{i:04}.jpg'
        assert f.stat().st_size>8000, f
    to=ROOT/'Previews/TheSixWards.mp4'
    ff=str(executable())
    args=[ff,'-y','-loglevel','error','-framerate','24','-i',str(folder/'Take%04d.jpg')]
    wav=ROOT/'Content/AudioSource'
    args+=['-i',str(wav/'StreetSong.wav')]
    cues=[('Chime',80,.37),('Wood',4200,.44),('Loom',9570,.27),
          ('Loom',12560,.15),('Hammer',16300,.38),('Chime',20600,.52),
          ('Bird',24200,.28),('Coin',28500,.49),('Chime',32900,.61),('Bird',36700,.16)]
    tracks=['[1:a]volume=1.04,afade=t=in:d=0.55[music]']
    sources=['[music]']
    for i,(name,when,vol) in enumerate(cues,2):
        args+=['-i',str(wav/f'Ward{name}.wav')]
        sources.append(f'[a{i}]')
        tracks.append(f'[{i}:a]volume={vol},adelay={when}:all=1[a{i}]')
    tracks.append(''.join(sources)+f'amix=inputs={len(sources)}:duration=first:normalize=0,atrim=end=40,afade=t=out:st=37.3:d=2.7,alimiter=limit=0.89:level=0:latency=1[final]')
    tracks.append('[0:v]trim=end_frame=960,setsar=1,fade=t=in:d=0.5,fade=t=out:st=39:d=1,format=yuv420p[v]')
    subprocess.run(args+['-filter_complex',';'.join(tracks),'-map','[v]','-map','[final]','-t','40',
        '-c:v','libx264','-threads','6','-crf','16','-preset','fast','-c:a','aac','-b:a','224k',
        '-metadata','title=TORRID · The Six Wards','-movflags','+faststart',str(to)],check=True)
    qc=subprocess.run([ff,'-nostats','-xerror','-i',str(to),'-af','volumedetect','-progress','pipe:1','-f','null','-'],text=True,capture_output=True,check=True)
    assert re.findall(r'^frame=(\d+)',qc.stdout,re.M)[-1]=='960'
    assert all(t in qc.stderr for t in ['1920x1080','24 fps','44100 Hz','stereo'])
    print('PASS 960 Unreal frames at 1080p24 with stereo AAC',to.stat().st_size)
    for line in qc.stderr.splitlines():
        if 'volume:' in line: print(line.split('] ')[-1])

if __name__=='__main__': make_film()

