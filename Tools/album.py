"""Render the game's local scores as a chaptered, continuous stereo album."""
from movies import ROOT, executable
import subprocess, wave
source=ROOT/'Content/AudioSource'
tracks=[('Overture','The Day of Sale'),('Eclipse','The Exchange'),('Quay','Small Change'),
        ('Undercroft','A Pear in Winter'),('Deck','Little Mercy'),
        ('Rain','Rain on the Ledger'),('Trailer','A Day of Rain')]
def main():
    args=[str(executable()),'-loglevel','error','-y','-nostdin']
    meta=[';FFMETADATA1','title=TORRID • The Last Rain','album=TORRID • Original Game Score','genre=Soundtrack']
    previous='[0:a]'
    cross=[]
    time=0
    for i,(name,title) in enumerate(tracks):
        file=(ROOT/'Art/Trailer.wav') if name=='Trailer' else source/(name+'.wav')
        with wave.open(str(file),'rb') as w:
            length=round(w.getnframes()*1000/w.getframerate())
        args+=['-i',str(file)]
        duration=length-(1000 if i else 0)-(1000 if i<len(tracks)-1 else 0)
        meta+=['[CHAPTER]','TIMEBASE=1/1000',f'START={time}',f'END={time+duration}',f'title={title}']
        time+=duration
        if i:
            label=f'[fade{i}]'
            cross.append(f'{previous}[{i}:a]acrossfade=d=2:c1=qsin:c2=qsin{label}')
            previous=label
    cross.append(previous+'alimiter=limit=0.89:level=0:latency=1[music]')
    m=ROOT/'Saved/Album.ffmeta'
    m.write_text('\n'.join(meta)+'\n',encoding='utf8')
    dest=ROOT/'Previews/Torrid-Score.m4a'
    subprocess.run(args+['-f','ffmetadata','-i',str(m),'-i',str(ROOT/'Art/Torrid.png'),
        '-filter_complex',';'.join(cross),'-map','[music]','-map','8:v:0','-map_metadata','7','-map_chapters','7',
        '-c:a','aac','-b:a','288k','-c:v','copy','-disposition:v','attached_pic','-movflags','+faststart',str(dest)],check=True)
    print('Score',time/1000,'seconds',dest.stat().st_size,'bytes')
if __name__=='__main__':main()
