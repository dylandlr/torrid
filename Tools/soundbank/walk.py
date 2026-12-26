"""What the recorded test walk really sounds like: direction, distance, walls, travel time, pitch and echo, each measured on the tape.

python Tools/soundbank/walk.py TAPE.wav TORRID.log     the tape and log of PlaySpeed.py --runs now+soundwalk
python Tools/soundbank/walk.py --self-test             a made-up tape with known faults, to check the measuring itself
The stops come from Source/Torrid/SoundWalk.inl. Each line says what was expected, what the tape has, and ok or NO.
"""
import argparse,re,sys,wave
import numpy as np
from scipy.signal import butter,sosfiltfilt,hilbert,correlate,lfilter
SPEED=343.
FADES=[(0,1),(.25,.65),(.55,.32),(.85,.09),(1,0)]
INNER,OUTER=3.,26. # ESpace::Bell
def fade(m):return float(np.interp((m-INNER)/(OUTER-INNER),[a for a,_ in FADES],[b for _,b in FADES]))
db=lambda v:20*np.log10(max(float(v),1e-7))
rms=lambda x:np.sqrt(np.mean(np.square(x)))
def band(x,lo,hi,rate):return sosfiltfilt(butter(4,[lo,min(hi,rate*.45)],'band',fs=rate,output='sos'),x,axis=0)
def stops(log):
    out=[]
    for m in re.finditer(r'TORRID SOUNDWALK stop (\w+) from ([\d.]+) to ([\d.]+) on (\d) clear (\d) straight ([\d.]+) way ([\d.]+) gain ([\d.]+) cutoff (\d+) side (-?[\d.]+) voice (\d)',log):
        k='name from to on clear straight way gain cutoff side voice'.split()
        out.append(dict(zip(k,[m[1],*map(float,m.groups()[1:])])))
    return out
class Report:
    def __init__(s):s.bad=0;s.lines=[]
    def __call__(s,good,what,want,got):
        s.bad+=not good;s.lines.append(('ok ' if good else 'NO ',what,want,got));print(f"{'ok ' if good else 'NO '} {what:<44} wanted {want:<26} tape {got}")
def measure(tape,rate,log):
    R=Report();every=stops(log);by={};phones='headphones=1' in log
    for s in every:by.setdefault(s['name'],[]).append(s)
    if not every:raise SystemExit('the log has no test walk in it')
    gone=[n for n in 'ahead left right behind near8 near12 farthest walkaway corner corner_off house house_off pass pass_off late late_off echo_wide echo_narrow'.split() if n not in by]
    least=dict(silence=.65,ahead=1.7,walkaway=6.7,corner=2.7,corner_off=2.7,house=2.7,house_off=2.7);slow=[s['name'] for s in every if s['to']-s['from']<least.get(s['name'],.8)]
    # (The silence is measured from .35 s on; before that the game is still choosing its place.)
    if gone or slow:raise SystemExit(f'the walk is not whole, record it again. Missing: {gone or "none"}. Started late: {slow or "none"}')
    # The tape starts within a frame or two of the log. The first noise says by how much.
    a=by['ahead'][0];n=int(.005*rate);mono=tape.mean(1)
    level=np.sqrt(np.convolve(mono**2,np.ones(n)/n,'same'))
    here=slice(int(max(0,a['from']-.6)*rate),int((a['from']+1.)*rate))
    loud=np.median(level[int((a['from']+1.)*rate):int((a['to']-.5)*rate)])
    shift=here.start/rate+np.argmax(level[here]>loud*.4)/rate-a['from']
    print(f'the tape runs {shift*1000:.0f} ms behind the log')
    cut=lambda s,lead=.5,tail=.15:tape[int((s['from']+shift+lead)*rate):int((s['to']+shift-tail)*rate)]
    quiet=rms(tape[int((max(0,.35+shift))*rate):int((a['from']+shift-.1)*rate)])
    R(db(quiet)<db(rms(cut(a)))-30,'silence before the test','30 dB under it',f'{db(rms(cut(a)))-db(quiet):.0f} dB')
    side=lambda x:db(rms(x[:,1]))-db(rms(x[:,0]))
    R(abs(side(cut(a)))<2,'source ahead: right minus left','0 dB',f'{side(cut(a)):+.1f} dB')
    for name,sign in (('left',-1),('right',1)):
        v=side(cut(by[name][0]));least=2 if phones else 6;R(v*sign>least,f'head turned, source on the {name}',f'over {least} dB to the {name}',f'{v:+.1f} dB')
    v=side(cut(by['behind'][0]));R(abs(v)<2,'source behind: right minus left','0 dB',f'{v:+.1f} dB')
    # The ears point forwards: the same sound from behind has less treble.
    top=lambda s:db(rms(band(cut(s),9000,14000,rate)))-db(rms(band(cut(s),300,2000,rate)))
    v=top(by['behind'][0])-top(a);R(v<-2,'source behind: duller than ahead','over 2 dB less treble',f'{v:+.1f} dB')
    def ears(s):
        x=cut(s)[:rate//2];c=correlate(band(x[:,1],200,1500,rate),band(x[:,0],200,1500,rate),'full');m=len(x)-1;k=int(.0015*rate)
        return float(np.argmax(c[m-k:m+k+1])-k)/rate*1000 # above 0: the right ear hears it later
    l,r=ears(by['left'][0]),ears(by['right'][0])
    if phones:R(.6<l<.95 and -.95<r<-.6,'headphones: the far ear hears it later','0.6 to 0.95 ms each side',f'{l:.2f} and {-r:.2f} ms')
    # In between, a sound has to move across, not jump to one side, and left has to mirror right. (Speakers stand at 30 degrees: beyond that, all to one side is right.)
    if phones and 'left30' in by:
        turn={a:(ears(by[f'left{a}'][0]),-ears(by[f'right{a}'][0]),-side(cut(by[f'left{a}'][0],.35)),side(cut(by[f'right{a}'][0],.35))) for a in (30,60)}
        turn[90]=(l,-r,-side(cut(by['left'][0])),side(cut(by['right'][0])))
        for turned,(want,room) in {30:(.31,.09),60:(.60,.12)}.items():
            x,y=turn[turned][:2];R(abs(x-want)<room and abs(y-want)<room,f'headphones, {turned} degrees: the far ear is later',f'{want:.2f} ms each side',f'{x:.2f} and {y:.2f} ms')
        level=lambda k:' '.join(f'{turn[a][k]:.1f}' for a in (30,60,90))
        R(all(abs(turn[a][2]-turn[a][3])<1.5 for a in turn),'headphones: left and right mirror each other','the same at 30, 60, 90',f'{level(2)} and {level(3)} dB')
        R(all(2<turn[30][k]<turn[60][k]-1 and turn[60][k]<turn[90][k]-.5 and turn[90][k]<25 for k in (2,3)),'headphones: clearer the further round','rising, 2 to 25 dB',f'{level(2)} dB')
    total=lambda s:db(np.sqrt((cut(s)**2).mean(0).sum()))
    near=total(a)
    for name in ('near8','near12','farthest'):
        s=by[name][0];want=db(fade(s['way'])/fade(a['way']));got=total(s)-near
        R(abs(got-want)<3,f"{s['way']:.0f} m away instead of {a['way']:.0f}",f'{want:+.1f} dB',f'{got:+.1f} dB')
    s=by['walkaway'][0];x=cut(s,.3);parts=[db(rms(p)) for p in np.array_split(x,6)]
    R(all(b<c+.5 for b,c in zip(parts[1:],parts)) and parts[0]-parts[-1]>5,'walking away: quieter at each sixth','falls all the way',' '.join(f'{p-parts[0]:+.1f}' for p in parts))
    for name in ('corner','house'):
        on,off=by[name][0],by[name+'_off'][0]
        low=lambda s:db(rms(band(cut(s),150,600,rate)));high=lambda s:db(rms(band(cut(s),5000,12000,rate)))
        dl,dh=low(on)-low(off),high(on)-high(off)
        want=db(fade(on['way'])*on['gain']/fade(off['straight']))
        R(abs(dl-want)<4,f'{name}: quieter than without walls',f'{want:+.1f} dB',f'{dl:+.1f} dB')
        R(dh<dl-(6 if name=='house' else 3),f"{name}: the top goes first ({on['cutoff']:.0f} Hz)",'more loss above 5 kHz',f'{dh:+.1f} dB against {dl:+.1f}')
        v=side(cut(on))-side(cut(off))
        if abs(on['side'])>.3:
            least=1 if phones else 2;t=ears(on) if phones else 0
            R(v*on['side']>0 and abs(v)>least and t*on['side']<=0,f'{name}: heard from the corner',f"{'right' if on['side']>0 else 'left'}",f'{v:+.1f} dB'+(f', {-t:+.2f} ms' if phones else ''))
        else:print(f'    {name}: the corner lies straight ahead, so its direction says nothing')
    for name,moves in (('pass',True),('pass_off',False)):
        s=by[name][0];x=band(cut(s,.15,.05).sum(1),850,1200,rate);f=np.diff(np.unwrap(np.angle(hilbert(x))))*rate/(2*np.pi)
        env=np.abs(hilbert(x))[1:];w=lambda a,b:float(np.average(f[int(a):int(b)],weights=env[int(a):int(b)]**2+1e-12))
        # The source passes when it is loudest. Take the pitch well before and well after it.
        k=int(.1*rate);mid=int(np.argmax(np.convolve(env,np.ones(k)/k,'same')))
        up,down=w(.05*mid,.6*mid),w(1.4*mid,1.9*mid)
        if moves:R(up>1025 and down<975,'passing at 15 m/s: pitch before and after','1046 and 958 Hz at most',f'{up:.0f} and {down:.0f} Hz')
        else:R(abs(up-1000)<8 and abs(down-1000)<8,'the same without physics','1000 and 1000 Hz',f'{up:.0f} and {down:.0f} Hz')
    def gap(s):
        # The click in the ear is the same left and right. The one in the street is to the right, so it is what is left of right minus left.
        x=tape[int((s['from']+shift-.05)*rate):int((s['from']+shift+.3)*rate)];ref=x[:,0]*1.;far=x[:,1]-x[:,0]
        c=np.abs(hilbert(correlate(far,ref,'full')))[len(ref)-1:len(ref)-1+int(.2*rate)]
        return float(np.argmax(c))/rate*1000
    for name in ('late','late_off'):
        want=by[name][0]['way']/SPEED*1000 if name=='late' else 0.
        got=float(np.median([gap(s) for s in by[name]]))
        R(abs(got-want)<8,'click '+('arrives late from %.0f m'%by[name][0]['way'] if want else 'without physics'),f'{want:.0f} ms',f'{got:.0f} ms')
    def tail(s):
        x=tape[int((s['from']+shift-.02)*rate):int((s['to']+shift-.1)*rate)];p=(x**2).sum(1);k=int(np.argmax(p>p.max()*.05))
        return 10*np.log10((p[k+int(.03*rate):k+int(.5*rate)].sum()+1e-12)/p[k:k+int(.03*rate)].sum())
    echo={k:float(np.mean([tail(s) for s in by[k]])) for k in ('echo_wide','echo_narrow')}
    lines=re.findall(r'TORRID ECHO place=0 decay=([\d.]+) delay=([\d.]+) wet=([\d.]+)',log)
    R(echo['echo_narrow']>echo['echo_wide']+.5,'echo in the narrow place against the wide one','stronger',f"{echo['echo_narrow']:+.1f} dB against {echo['echo_wide']:+.1f} ({len(lines)} settings)")
    print('all good' if not R.bad else f'{R.bad} of {len(R.lines)} NOT as expected');return R
def fake(broken=(),phones=False):
    rate=48000;rng=np.random.default_rng(3);T=np.zeros((61*rate,2));log=['TORRID SOUND OUT headphones=%d wanted=0'%phones]
    noise=lambda n:.15*rng.uniform(-1,1,n)
    def put(t,x):
        i=int((t+.07)*rate);T[i:i+len(x)]+=x
    def pan(x,side):
        if phones:
            # The head again, written differently from EarModel.h: moved in the spectrum, and the treble taken from what the pole lets pass.
            q=np.clip(side if 'jump' not in broken else np.sign(side)*min(1,9*abs(side)),-1,1);out=[]
            for ear in (-1,1):
                a=q*ear;late=.0875/SPEED*(1-a if a>=0 else 1+np.arcsin(-a)) if 'delay' not in broken else 0
                n=2**int(np.ceil(np.log2(len(x)+4800)));y=np.fft.irfft(np.fft.rfft(x,n)*np.exp(-2j*np.pi*np.fft.rfftfreq(n,1/rate)*late),n)[:len(x)]
                k=1-np.exp(-2*SPEED/.0875/rate);low=lfilter([k],[1,k-1],y);treble=1+.9*a if 'level' not in broken else 1
                out.append((low+treble*(y-low))*(1+.25*ear*('lean' in broken))*.5)
            return np.stack(out,1)
        a=(side+1)*np.pi/4;return np.stack([x*np.cos(a),x*np.sin(a)],1)
    def lp(x,f):return sosfiltfilt(butter(2,f,fs=rate,output='sos'),x) if f<20000 else x
    def stop(name,t0,t1,on,straight,way=None,gain=1.,cut=20000,side=0.,clear=1):
        way=way or straight
        log.append(f'TORRID SOUNDWALK stop {name} from {t0+.1:.3f} to {t1:.3f} on {on} clear {clear} straight {straight:.2f} way {way:.2f} gain {gain:.3f} cutoff {cut} side {side:.2f} voice 1')
        n=int((t1-t0-.1)*rate)
        if on:put(t0+.1,pan(lp(noise(n)*fade(way)*gain,cut if 'walls' not in broken or clear else 20000),side if 'corner' not in broken or clear else 0))
        else:put(t0+.1,pan(noise(n)*fade(straight),0))
    stop('ahead',1,3,1,4);stop('left',3,5,1,4,side=-1 if 'sides' not in broken else 1);stop('right',5,7,1,4,side=1);stop('behind',7,9,1,4,cut=7000 if 'rear' not in broken else 20000)
    for i,(n,v) in enumerate((('left30',-.5),('left60',-.866),('right30',.5),('right60',.866))):stop(n,9+i,10+i,1,4,side=v)
    for n,t,d in (('near8',13,8),('near12',15,12),('farthest',17,18)):stop(n,t,t+2,1,d) if 'distance' not in broken else (stop(n,t,t+2,1,d),put(t+.1,pan(noise(int(1.9*rate)),0)))
    t=np.arange(int(6.9*rate))/rate;log.append('TORRID SOUNDWALK stop walkaway from 19.100 to 26.000 on 1 clear 1 straight 4.00 way 4.00 gain 1.000 cutoff 20000 side 0.00 voice 1')
    put(19.1,pan(noise(len(t))*np.array([fade(4+1.5*v) for v in t[::480]]).repeat(480)[:len(t)],0))
    stop('corner',26.5,29.5,1,6,7,.6,3800,.6,0);stop('corner_off',29.5,32.5,0,6,7,.6,3800,.6,0)
    stop('house',33,36,1,9,16,.3,1400,-.8,0);stop('house_off',36,39,0,9,16,.3,1400,-.8,0)
    for n,t0,on in (('pass',40,1),('pass_off',44,0)):
        t=np.arange(int(2.6*rate))/rate;x=15*t-18;d=np.hypot(x,2);v=-15*x/d
        f=1000*(SPEED/(SPEED-v) if on and 'pitch' not in broken else np.ones_like(t));put(t0+.1,pan(.15*np.sin(2*np.pi*np.cumsum(f)/rate)*np.interp((d-INNER)/(OUTER-INNER),*zip(*FADES)),0))
        log.append(f'TORRID SOUNDWALK stop {n} from {t0+.1:.3f} to {t0+3:.3f} on {on} clear 1 straight 18.00 way 18.00 gain 1.000 cutoff 20000 side 0.00 voice 1')
    click=rng.uniform(-1,1,int(.004*rate))
    for n,t0,on in (('late',48,1),('late',49,1),('late_off',50,0),('late_off',51,0)):
        put(t0+.1,pan(.3*click,0));put(t0+.1+(18/SPEED if on and 'late' not in broken else 0),pan(.5*click*fade(18),.95))
        log.append(f'TORRID SOUNDWALK stop {n} from {t0+.1:.3f} to {t0+1:.3f} on {on} clear 1 straight 18.00 way 18.00 gain 1.000 cutoff 20000 side 0.95 voice 1')
    for n,t0,w in (('echo_wide',53.5,.05),('echo_wide',55,.05),('echo_narrow',58,.15),('echo_narrow',59,.15)):
        k=np.arange(int(.6*rate))/rate;put(t0+.1,pan(.5*click,0));put(t0+.12,pan(.1*(w if 'echo' not in broken else .05)*rng.normal(size=len(k))*10**(-3*k/.8),0))
        log.append(f'TORRID SOUNDWALK stop {n} from {t0+.1:.3f} to {t0+1:.3f} on 1 clear 1 straight 1.50 way 1.50 gain 1.000 cutoff 20000 side 0.00 voice 1')
    return T+rng.normal(size=T.shape)*1e-5,rate,'\n'.join(log)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('tape',nargs='?');p.add_argument('log',nargs='?');p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:
        good=measure(*fake()).bad==0;print('--- on headphones');good&=measure(*fake(phones=True)).bad==0
        for fault in 'sides rear distance walls corner pitch late echo level delay lean jump'.split():
            print('--- with a fault:',fault);found=measure(*fake((fault,),fault in ('level','delay','lean','jump'))).bad>0;good&=found
            if not found:print('NOT FOUND:',fault)
        print('self-test',"passed" if good else 'FAILED');sys.exit(not good)
    with wave.open(a.tape) as w:rate=w.getframerate();x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())/32768.
    sys.exit(measure(x,rate,open(a.log,errors='replace').read()).bad>0)
