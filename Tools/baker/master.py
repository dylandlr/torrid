"""Cut and master Baker's gun lines from the raw takes. Every take is used: NN.wav is take A, NNB.wav take B. python3 master.py RAW OUT"""
import sys,os,json,subprocess,numpy as np,soundfile as sf,pyloudnorm,parselmouth
from scipy.signal import butter,sosfiltfilt,resample_poly
from cut import load,segments,SR
RAW,OUT=sys.argv[1:3]
# take prefix -> (file name, words, islands that make up the line, longest allowed s)
L={'A':[('LacquerDraw_01','Black lacquer. Somebody polished this every night.',(0,1),0),('LacquerDraw_02','Listen. It hums before it bites.',(2,3),0),
('LacquerReload_01','Fresh glass.',(4,4),1.7),('LacquerReload_02',"That's six. Give me a second.",(5,6),1.7),('CapstanReload_05','Come on... seat.',(7,7),1.98),
('LacquerReload_03','Still warm, this one.',(8,8),1.7),('LacquerReload_04',"Easy. Don't crack it.",(9,9),1.7),('LacquerDry_01','Dead glass.',(10,10),1.7),
('LacquerDry_02','Empty. Of course.',(11,12),1.7),('LastShot_01','One glass left.',(13,13),0)],
'B':[('CapstanDraw_01','Five barrels. Seems like plenty.',(0,1),0),('CapstanDraw_02','Whoever built this had neighbours. And a grudge.',(2,3),0),
('CapstanDry_01',"Hopper's dry.",(4,4),1.98),('CapstanDry_02',"That's the lot.",(5,5),1.98),('CapstanReload_01','Up... and off.',(6,6),1.98),
('CapstanReload_02','Twenty more. Hold still.',(7,8),1.98),('CapstanReload_03','Heavy old thing.',(9,9),1.98),('CapstanReload_04','Come on, sit down.',(10,10),1.98),
('LongBurst_01',"That'll wake the stairs.",(11,11),0),('LongBurst_02','My ears are ringing.',(12,12),0)],
'C':[('Kill_01','Got you.',(0,0),0),('Kill_02','There.',(1,1),0),('Kill_03','One down.',(2,2),0),('Kill_07','Down you come.',(3,3),0),
('Kill_04','Sorry, little one.',(4,4),0),('Kill_05','That was good clockwork.',(5,5),0),('Kill_06','Somebody wound you this morning.',(6,6),0),
('Miss_01','Wide. Slow down.',(7,7),0),('Miss_02','Quick little thing.',(8,8),0)],
'D':[('Effort_01','(sharp breath out)',(0,1),0),('Effort_02','(grunt of effort)',(2,3),0),('Effort_03','(long sigh) Alright.',(4,4),0)]}
N={'A':14,'B':13,'C':9,'D':5}
# which raw take is A. Chosen by measurement, then fixed so the names stay put.
A={'LacquerDraw_01':2,'LacquerDraw_02':1,'LacquerReload_01':1,'LacquerReload_02':1,'LacquerReload_03':2,'LacquerReload_04':1,'LacquerDry_01':1,'LacquerDry_02':2,'LastShot_01':1,'CapstanDraw_01':1,'CapstanDraw_02':2,'CapstanDry_01':1,'CapstanDry_02':1,'CapstanReload_01':2,'CapstanReload_02':2,'CapstanReload_03':2,'CapstanReload_04':1,'LongBurst_01':2,'LongBurst_02':2,'Kill_01':1,'Kill_02':2,'Kill_03':2,'Kill_04':1,'Kill_05':2,'Kill_06':1,'Miss_01':2,'Miss_02':2,'Effort_01':1,'Effort_02':1,'Effort_03':1,'Kill_07':1,'CapstanReload_05':2}
meter=pyloudnorm.Meter(SR)
def loud(x):
    y=np.r_[x,np.zeros(max(0,int(.45*SR)-len(x)))];return meter.integrated_loudness(y)
def tp(x):return 20*np.log10(abs(resample_poly(x,4,1)).max()+1e-9)
def limit(x,ceil=-3.2):
    c=10**(ceil/20);n=int(.003*SR);pk=abs(resample_poly(x,4,1))[:len(x)*4].reshape(-1,4).max(1)
    g=np.minimum(1,c/np.maximum(pk,1e-9))
    from scipy.ndimage import minimum_filter1d
    g=minimum_filter1d(g,2*n+1);w=np.hanning(2*n+1);g=np.convolve(np.pad(g,n,mode='edge'),w/w.sum(),'valid');return x*g,20*np.log10(g.min())
def tighten(x,want):
    """Shorten pauses inside a line, never below .16 s, until it fits."""
    cut=0
    while len(x)/SR>want:
        s=segments(x,floor=-42,gap=.05);gaps=[(b[0]-a[1],a[1],b[0]) for a,b in zip(s,s[1:])]
        if not gaps or max(gaps)[0]<.17:break
        g,a,b=max(gaps);k=min(g-.16,len(x)/SR-want+.005);m=(a+b)/2;i=int((m-k/2)*SR);j=int((m+k/2)*SR);f=int(.012*SR);r=np.linspace(0,1,f)
        x=np.r_[x[:i-f],x[i-f:i]*(1-r)+x[j-f:j]*r,x[j:]];cut+=k
    return x,cut
def quicken(x,want):
    """Last resort for a reload line: speak it up to 8% faster at the same pitch."""
    k=len(x)/SR/want
    if k<=1.001:return x,1
    assert k<1.08,k
    r=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-af',f'rubberband=tempo={k}:formant=preserved:pitchq=quality','-f','f32le','-'],input=x.astype(np.float32).tobytes(),capture_output=True,check=True).stdout
    return np.frombuffer(r,np.float32).astype(float)[:int(want*SR)],round(k,3)
def pitch(x):
    f=parselmouth.Sound(x,SR).to_pitch_ac(pitch_floor=60,pitch_ceiling=350).selected_array['frequency'];f=f[f>0]
    if len(f)<8:return None
    m=np.median(f);return dict(median=int(round(m)),spread_st=round(float(12*np.log2(np.percentile(f,90)/np.percentile(f,10))),1),fall_st=round(float(12*np.log2(m/np.median(f[-8:]))),1))
hp=butter(2,75,'high',fs=SR,output='sos');rows=[]
for t in L:
    takes=[n for n in(1,2) if os.path.exists(f'{RAW}/{t}{n}.mp3')]
    src={n:load(f'{RAW}/{t}{n}.mp3') for n in takes};isl={n:segments(src[n],gap=.17) for n in takes}
    for n in takes:assert len(isl[n])==N[t],(t,n,len(isl[n]))
    for name,words,(a,b),cap in L[t]:
        got=[]
        for n in takes:
            s=isl[n];x=src[n];lo=s[a][0]-min(.03 if cap else .07,(s[a][0]-(s[a-1][1] if a else 0))/2);hi=s[b][1]+min(.07 if cap and s[b][1]-s[a][0]>cap-.25 else .14,((s[b+1][0] if b+1<len(s) else len(x)/SR)-s[b][1])/2)
            y=sosfiltfilt(hp,x[int(lo*SR):int(hi*SR)]);cut=0;quick=1
            if cap:y,cut=tighten(y,cap-.02);y,quick=quicken(y,cap-.02)
            i=int(.006*SR);o=int(.05*SR);y=y.copy();y[:i]*=np.linspace(0,1,i);y[-o:]*=np.cos(np.linspace(0,np.pi/2,o))**2
            target=-29 if t=='D' and b<4 else -24 if t=='D' else -23 if name=='Kill_01' else -20
            for _ in range(4):y=y*10**((target-loud(y))/20);y,gr=limit(y)
            p=pitch(y);d=len(y)/SR
            got.append(dict(take=n,sec=round(d,2),lufs=round(loud(y),1),dbtp=round(tp(y),1),limited_db=round(gr,1),pause_cut=round(cut,2),faster=quick,pitch=p,y=y))
        got.sort(key=lambda g:g['take']!=A[name])
        for k,g in enumerate(got):
            y=g.pop('y');stem='VO_Baker_'+name+' B'[k].strip();folder='picked'
            for d in('masters_48k24_mono','game_44k16_stereo'):os.makedirs(f'{OUT}/{folder}/{d}',exist_ok=True)
            sf.write(f'{OUT}/{folder}/masters_48k24_mono/{stem}.wav',y,SR,'PCM_24')
            z=resample_poly(y,147,160);z=z+(np.random.default_rng(1).random(len(z))-np.random.default_rng(2).random(len(z)))/32768
            sf.write(f'{OUT}/{folder}/game_44k16_stereo/{stem}.wav',np.c_[z,z],44100,'PCM_16')
        rows.append(dict(file='VO_Baker_'+name,group=name[:-3],words=words,limit_s=cap or None,source=t,takes=got))
json.dump(rows,open(f'{OUT}/lines.json','w'),indent=1)
for r in rows:print(r['file'][9:].ljust(17),*(f"| t{g['take']} {g['sec']:.2f}s {g['lufs']} {g['dbtp']}tp gr{g['limited_db']} cut{g['pause_cut']} {tuple(g['pitch'].values()) if g['pitch'] else None} x{g['faster']}" for g in r['takes']))
