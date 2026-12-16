"""Steam machinery, launch propeller and a paired harbour call for the vehicle controls."""
from pathlib import Path
import numpy as np
import wave
base=Path(__file__).resolve().parents[1]/'Content/AudioSource'
rate=44100
rng=np.random.default_rng(8308)
def emit(name,sec,basehz,mix):
    t=np.arange(int(rate*sec))/rate
    q=t/sec
    def air(hz):
        v=np.interp(t,np.arange(int(sec*hz)+2)/hz,rng.normal(size=int(sec*hz)+2))
        return v*.38
    def tone(f):return np.sin(2*np.pi*f*t)
    if name in ('Piston','Paddle'):
        out=np.zeros_like(t)
        for i,dt in enumerate((0,.087,.17) if name=='Piston' else (0,.138,.266,.348)):
            u=np.maximum(0,t-dt)
            env=(1-np.exp(-u*430))*np.exp(-u*mix)
            out+=env*(.38*tone(basehz*(1+.05*i))+.19*tone(basehz*2.07)+air(500)+air(3300)*.4+
                    (.12*tone(743+179*i)*np.exp(-u*44) if name=='Piston' else air(1250)*.31))
        out+=air(215)*.22+air(1666)*.056
    else:
        bell=np.exp(-np.maximum(0,q-.61)*12)*np.minimum(1,q*8)
        out=bell*(air(1650)*.084+.6*tone(basehz+1.2*tone(4))+.4*tone(basehz*mix)+.22*tone(basehz*2.01)+.24*tone(basehz*3.002))
        out+=np.roll(out,int(rate*.128))*.11
    out*=np.minimum(1,t*90)*np.minimum(1,(1-q)*6)
    out=out/np.max(np.abs(out))*(.34 if name in ('Whistle','Horn') else .23)
    data=np.column_stack((out,.88*out+.12*np.roll(out,73)))
    with wave.open(str(base/('Port'+name+'.wav')),'wb') as f:
        f.setparams((2,2,rate,0,'NONE',''))
        f.writeframes((data*32767).astype('<i2').tobytes())
    print(name,len(data),np.max(np.abs(data)))
emit('Piston',.39,87,24)
emit('Paddle',.56,66,14)
emit('Whistle',.91,421,1.248)
emit('Horn',1.42,142,1.496)

