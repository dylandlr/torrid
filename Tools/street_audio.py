"""Vey after the bells. Seamless chamber music and ward-specific sounds."""
from pathlib import Path
import wave, numpy as np
from scipy.signal import butter,sosfilt
R=44100
rng=np.random.default_rng(2705)
path=Path(__file__).resolve().parents[1]/'Content/AudioSource'
def new(seconds):
    global y
    y=np.zeros((int(seconds*R),2))
def event(t,x,gain,pan):
    x=x*gain
    pan=np.array([1-pan,1+pan])**.5
    for dt,amp,p in [(0,1,pan),(.062,.19,pan[::-1]),(.133,.082,pan),(.27,.045,pan[::-1])]:
        a=round((t+dt)*R)%len(y)
        size=min(len(y)-a,len(x))
        y[a:a+size]+=amp*x[:size,None]*p
        if size<len(x):y[:len(x)-size]+=amp*x[size:,None]*p
def save(name,level):
    with wave.open(str(path/(name+'.wav')),'wb') as f:
        f.setparams((2,2,R,0,'NONE','NONE'))
        f.writeframes((y*(level*32767/np.max(abs(y)))).astype('<i2').tobytes())
def noise(t,lo,hi):
    return sosfilt(butter(2,(lo,hi),btype='band',fs=R,output='sos'),rng.standard_normal(len(t)))
def tone(at,f,length,amp,pan,attack=.014,ratios=(1,2.005,3.02),fall=4,impact=0):
    t=np.arange(int(length*R))/R
    s=sum(np.sin(2*np.pi*f*h*t+.07*np.sin(t*28))*np.exp(-t/length*(fall+i*1.4))/(1+i*1.8) for i,h in enumerate(ratios))
    s*=np.minimum(1,t/attack)*np.clip((length-t)*10,0,1)
    if impact:s+=noise(t,245,6950)*np.exp(-52*t)*impact
    event(at,s,amp,pan)
def hz(m):return 440*2**((m-69)/12)
new(48)
for i,chord in enumerate([(38,45,53,60),(34,41,50,57),(41,48,57,64),(36,43,52,62),(38,45,53,64),(31,43,58,65),(34,46,53,60),(33,45,52,62)]):
    for j,m in enumerate(chord):
        tone(i*6+j*.12,hz(m),8,.18 if j<2 else .11,(-1)**j*.36,1.64,(1,2.001,2.998,4.009,5.01),1.7)
    for j,k in enumerate([0,1,2,3,1,2,0,3]):
        tone(i*6+.75*j,hz(chord[k]+12),2.5,.06+.055*(j%3==0),.39,.004,(1,2,3.01,4.04),6,.27)
for i,m in enumerate([69,72,74,0,65,64,62,0,60,65,67,69,72,67,64,0,69,62,65,72,70,69,65,62,60,62,65,0,64,61,57,0]):
    if m:tone(i*1.5+.31,hz(m),2.4,.14,-.45,.39,(1,2.001,3.002),2)
for i in range(145):
    t=np.arange(R*3)/R
    x=noise(t,100,765)*np.sin(np.pi*t/3)**2
    event(rng.random()*48,x,.095,rng.uniform(-.85,.85))
save('StreetSong',.67)
for i,(n,f,times) in enumerate([('Chime',584,[.07,1.48]),('Bird',1730,[.08,.41,.67,1.75,2.08]),('Hammer',203,[.08,.61,1.08,2.23]),('Loom',98,[.12,.42,.83,1.13,1.55,1.85,2.28,2.58]),('Wood',139,[.15,.38,1.09,1.55,2.5]),('Coin',1232,[.1,.28,.35,.88,1.12,1.87])]):
    new(5)
    for j,at in enumerate(times):
        p=rng.uniform(-.53,.53)
        if i==1:
            t=np.arange(10500)/R
            event(at,np.sin(2*np.pi*(f*(1+j%2*.13)*t+16*np.sin(t*24)))*np.sin(13.2*t)**2,.47,p)
        else:
            tone(at,f*(1+.16*(j%2)),[3.1,.3,1.12,.33,.67,.51][i],.46,p,.002,(1,1.507,2.3,3.11,5.01),5,1.65 if i>=2 else .18)
        if i in (3,4):
            t=np.arange(12500)/R
            event(at,noise(t,215,3140)*np.sin(t*11)**2,.76,p)
    save('Ward'+n,[.24,.125,.42,.39,.28,.23][i])
