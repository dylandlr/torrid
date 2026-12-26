"""Turn the fal surfaces of Tools/streets/surfaces into Unreal's three maps. No network calls.

  python Tools/bake_veyskin.py [--from Saved/Streets/Surfaces] [--to Art/VeySkin]

Reads NAME_final_{basecolor,normal,roughness,height}.png and writes T_Skin_NAME_{B,N,ORM}.png and Skins.json.
"""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
# How much of the picture's own colour the house paint lets through, how metallic it is, how far the pits darken.
LOOK={'Render':(.92,0.,.4),'RenderWorn':(.92,0.,.45),'Brick':(.9,0.,.55),'Stone':(.5,0.,.3),'PaintedWood':(.8,0.,.45),'BareWood':(.85,0.,.5),
      'Iron':(.7,.35,.45),'Copper':(.75,.5,.45),'Slate':(.85,0.,.55),'Canvas':(.75,0.,.35),'Setts':(.88,0.,.55),'Flags':(.85,0.,.5)}
# Tooling marks that read as wood grain at full depth.
RELIEF={'Stone':.6,'Render':.9,'RenderWorn':1.,'Setts':1.35,'Flags':1.6,'Brick':1.2}
# Matt walls get no help from glare, so the pits are darkened in the colour too, as dust and soot do it: how much light the deepest loses.
JOINT={'Render':.5,'RenderWorn':.55,'Brick':.4,'Stone':.5,'BareWood':.35,'Copper':.25,'Slate':.35,'Setts':.8,'Flags':.8}
# The deepest pit in cm, for the depth the game follows into the wall (Tools/VeyRelief.ush). A little over life, as a street is seen from 2 to 10 m.
DEEP={'Render':.8,'RenderWorn':1.3,'Brick':1.6,'Stone':.5,'BareWood':1.,'Copper':2.,'Slate':1.8,'Canvas':0.,'Setts':3.,'Flags':1.4}
# The big maps came back smoother than the drafts on these. Their grit is read out of the picture that came with the maps
# (NAME_final_1), where a pit is a dark speck: how far the darkest specks sink, in cm.
GRIT={'Render':.1,'RenderWorn':.13,'Flags':.1,'Setts':.06}
# How rough each is on average. fal's maps are far too glossy (plaster .2), and the tenth film's walls mirrored the sky:
# these follow the city's own finishes (bake_sirocco.py), and fal's map only gives the variation.
ROUGH={'Render':.82,'RenderWorn':.84,'Brick':.84,'Stone':.8,'BareWood':.72,'Copper':.5,'Slate':.62,'Canvas':.86,'Setts':.76,'Flags':.79}
# Single marks that would count the tiles off along a wall: across, down, half width, half height, and how far away the clean piece lies.
HEAL={'Render':[(.5,.675,.06,.035,.12,.07),(.13,.215,.14,.053,.49,.53),(.21,.56,.06,.05,.42,.2),(.12,.675,.07,.05,.5,.05),(.122,.488,.05,.05,.53,.262),(.265,.44,.045,.04,.355,.32)],
      'RenderWorn':[(.365,.87,.08,.08,.47,-.24),(.863,.232,.065,.06,-.033,.428),(.925,.683,.05,.115,-.105,0.),(.707,.408,.035,.035,.093,.192),(.38,.31,.06,.06,-.03,-.19),(.72,.69,.045,.045,.1,0.),(.645,.358,.028,.028,-.1,.1),(.47,.383,.04,.03,-.07,-.12),(.53,.705,.07,.05,-.18,.03)]}
# Soft hollows a trowel left in the height, from one end to the other. The depth sank them into dark slashes like claw marks (eleventh film).
FILL={'Render':[(.675,.305,.90,.46,.035),(.265,.765,.53,.925,.035),(.09,.11,.15,.14,.03)],'RenderWorn':[(.69,.375,.76,.40,.03),(.62,.34,.66,.35,.02)]}
def fill(high,name):
    y,z=np.meshgrid(np.arange(high.shape[0])/high.shape[0],np.arange(high.shape[1])/high.shape[1],indexing='ij')
    for u,v,a,b,w in FILL.get(name,[]):
        s=np.clip(((z-u)*(a-u)+(y-v)*(b-v))/((a-u)**2+(b-v)**2),0,1); k=np.clip((1.4-np.hypot(z-u-s*(a-u),y-v-s*(b-v))/w)/.4,0,1); high=high+(1-high)*k
    return high.astype('f')
def heal(x,name):
    y,z=np.meshgrid(np.arange(x.shape[0])/x.shape[0],np.arange(x.shape[1])/x.shape[1],indexing='ij')
    for u,v,w,h,du,dv in HEAL.get(name,[]):
        far=np.hypot(((z-u+.5)%1-.5)/w,((y-v+.5)%1-.5)/h); k=np.clip((1.-far)/.35,0,1); k=k*k*(3-2*k); k=k[...,None] if x.ndim==3 else k
        x=x*(1-k)+np.roll(x,(-round(dv*x.shape[0]),-round(du*x.shape[1])),(0,1))*k
    return x.astype('f')
def courses(high):
    """Where each course of setts starts and how far to slide it, so that no short joint meets one in the next course.
    In the picture they lined up near the middle, which drew a straight line down the road at every repeat (twelfth film)."""
    size=high.shape[1]; low=blur(high,2.); row=low.mean(1); cuts=[]
    for y in np.argsort(row):   # the long joints are the lowest rows
        if row[y]<np.percentile(row,40) and all(min(abs(y-c),size-abs(y-c))>size*.045 for c in cuts): cuts.append(int(y))
    cuts.sort(); joints=[]; slides=[]
    for a,b in zip(cuts,cuts[1:]+[cuts[0]+size]):
        band=low[np.arange(a+(b-a)//4,b-(b-a)//4)%size].mean(0); joints.append(np.nonzero(band<(band.max()+band.min())/2)[0])
    apart=lambda p,q: np.abs((p[:,None]-q[None]+size/2)%size-size/2).min() if len(p) and len(q) else size
    for k,j in enumerate(joints):
        near=[joints[k-1]+slides[k-1]] if k else []
        if k==len(joints)-1: near.append(joints[0]+slides[0])
        tries=np.arange(0,size,16); score=[min([apart(j+s,q) for q in near] or [0]) for s in tries]; slides.append(int(tries[int(np.argmax(score))]) if near else 0)
    return cuts,slides
def joints(high):
    """Where the slabs' joints lie: [first row, its cross joint, second row, its cross joint], as parts of the picture."""
    size=high.shape[0]; low=blur(high,2.); row=low.mean(1); a=int(row.argmin()); far=np.minimum((np.arange(size)-a)%size,(a-np.arange(size))%size)>size*.2
    a,b=sorted((a,int(np.where(far,row,9).argmin()))); out=[]
    for x,y in((a,b),(b,a+size)): m=(y-x)//5; out+=[x/size,int(low[np.arange(x+m,y-m)%size].mean(0).argmin())/size]
    return out
def slabs(high):
    """Which slab each point belongs to, across the picture's edges too, by spreading the largest number inside the joints."""
    size=high.shape[0]; s=size//8; low=high.reshape(s,8,s,8).min((1,3)); face=low>.5
    mark=np.where(face,np.arange(1,s*s+1).reshape(s,s),0)
    while True:
        new=mark
        for k in(0,1):
            for step in(1,-1): new=np.maximum(new,np.roll(new,step,k))
        new=np.where(face,new,0)
        if (new==mark).all(): break
        mark=new
    keep=[i for i,c in zip(*np.unique(mark,return_counts=True)) if i and c>s*s*.01]; mark=np.where(np.isin(mark,keep),mark,0)
    for _ in range(s):   # the joints themselves go with a neighbour
        if mark.all(): break
        for k in(0,1):
            for step in(1,-1): mark=np.where(mark==0,np.roll(mark,step,k),mark)
    return np.repeat(np.repeat(np.unique(mark,return_inverse=True)[1].reshape(s,s),8,0),8,1)
def slide(x,cuts,slides):
    out=x.copy()
    for a,b,s in zip(cuts,cuts[1:]+[cuts[0]+x.shape[0]],slides): at=np.arange(a,b)%x.shape[0]; out[at]=np.roll(x[at],s,1)
    return out
def stone(rgb):
    """Weathered sandstone: the picture's broad tones, with our own grain and pits. Its scratches ran on across joints and sills,
    and every way of taking them out left streaks."""
    toss=np.random.default_rng(5); size=rgb.shape[:2]; noise=lambda s: (lambda q:q/q.std())(blur(toss.standard_normal(size,dtype='f'),s))
    grain=.55*noise(.8)+.35*noise(2.2)+.25*(noise(6.)-noise(18.)); pits=np.zeros(size,'f')
    for few,s in((900,2.),(170,4.5),(36,9.)):   # small holes crowd, big ones are rare, and none is round
        dots=np.zeros(size,'f'); dots[toss.integers(0,size[0],few),toss.integers(0,size[1],few)]=toss.uniform(.35,1.,few); dots=blur(dots,s)*2*np.pi*s*s
        pits=np.maximum(pits,np.clip((dots*(1+.25*noise(s*.8))-.3)/.4,0,1)*min(1.,s/7))
    broad=np.dstack([blur(rgb[...,k],30) for k in range(3)])
    return np.clip(broad*(1+.055*grain+.05*noise(60.))[...,None],0,1),pits.astype('f'),grain
# Plaster and stone are a flat face with cracks and pits in it, copper is flat pans between raised seams.
PITTED={'Render','RenderWorn','Stone','Flags'}
def face(x,name):
    """The height as the depth reads it: 1 at the face, 0 in the deepest joints. Broad swells are taken out, or a wall would swim."""
    x=blur(x,1.)   # the maps have only 256 steps
    if name in PITTED:
        sink=np.clip(blur(x,45)-x,0,None); sink=np.clip(sink-np.percentile(sink[::4,::4],60),0,None); return 1-np.clip(sink/max(1e-4,np.percentile(sink[::4,::4],99.3)),0,1)
    x=x-blur(x,220); lo,hi=np.percentile(x[::4,::4],(60 if name=='Copper' else 1,97)); return np.clip((x-lo)/max(1e-4,hi-lo),0,1)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def blur(x,s):
    # A wrapped gaussian, done on frequencies so that only numpy is needed.
    y,z=np.fft.fftfreq(x.shape[0]),np.fft.rfftfreq(x.shape[1])
    return np.fft.irfft2(np.fft.rfft2(x)*np.exp(-2*(np.pi*s)**2*(y[:,None]**2+z**2)),x.shape).astype('f')
def seam(x):
    """The step across the tile's edge against the usual step between neighbours, and against the largest one inside."""
    out=[]
    for k in(0,1):
        inner=np.abs(np.diff(x,axis=k)).reshape(x.shape[0]-(k==0),x.shape[1]-(k==1),-1).mean((1-k,2)); edge=float(np.abs(np.take(x,0,k)-np.take(x,-1,k)).mean())
        out.append((edge/max(1e-6,float(inner.mean())),edge/max(1e-6,float(inner.max()))))
    return max(out,key=lambda q:q[1])
def main():
    a=argparse.ArgumentParser(); a.add_argument('--from',dest='src',type=Path,default=ROOT/'Saved/Streets/Surfaces'); a.add_argument('--to',type=Path,default=ROOT/'Art/VeySkin'); a.add_argument('--only',nargs='*'); a=a.parse_args()
    briefs={s['id']:s for s in json.loads((ROOT/'Tools/streets/surfaces/briefs.json').read_text())['surfaces']}
    a.to.mkdir(parents=True,exist_ok=True); rows=[]; bad=[]
    for name in a.only or [n for n in briefs if n not in('PaintedWood','Iron')]:   # those two keep the city's older finish
        def read(kind,mode):
            with Image.open(a.src/f'{name}_final_{kind}.png') as i:
                deep=i.mode.startswith('I'); x=np.asarray(i if deep else i.convert(mode),dtype='f')/(65535. if deep else 255.)
            if x.shape[:2]!=(2048,2048): sys.exit(f'{name} {kind} is {x.shape[1]}x{x.shape[0]}, expected 2048x2048')
            return heal(x,name)
        rgb=read('basecolor','RGB'); n=read('normal','RGB')*2-1; rough=read('roughness','L'); high=read('height','L')
        if name=='Setts':
            laid=courses(high); rgb,n,rough,high=[slide(x,*laid) for x in(rgb,n,rough,high)]
        # Unreal wants green pointing down the picture. The height map says which way this one points.
        h=blur(high,1.5); slope=[np.roll(h,1,k)-np.roll(h,-1,k) for k in(1,0)]
        agree=[float(np.corrcoef(blur(n[...,k],1.5).ravel()[::7],slope[k].ravel()[::7])[0,1]) for k in(0,1)]
        flip=agree[1]<0
        if flip: n[...,1]*=-1
        if agree[0]<.1 or abs(agree[1])<.1: bad.append(f'{name}: normal and height hardly agree {agree}')
        tilt=n[...,:2]/np.maximum(.15,n[...,2:])
        # The maps lean to one side as a whole, which would light entire walls wrongly.
        # The middle value is the faces' own lean; an average would be pulled about by the steep joints.
        lean=np.median(tilt[::3,::3].reshape(-1,2),0); tilt=(tilt-lean)*RELIEF.get(name,1.); cm=briefs[name]['metres']*100/2048; high=fill(face(high,name),name)
        if name in PITTED: tilt-=.75*np.dstack([blur(tilt[...,k],24) for k in(0,1)])   # soft blisters would repeat down a wall
        if name in('Render','RenderWorn'):   # quiet the trowel's strokes, keep the cracks
            tilt*=(.4+.6*np.clip((1-blur(high,3))*4,0,1))[...,None]
        own=np.ones(high.shape,'f'); bond=None
        if name=='Flags':   # slabs worn round at their edges and stained by the street, not cut from one sheet
            worn=blur(high,16)*1.1; tilt+=np.dstack([(np.roll(worn,1,k)-np.roll(worn,-1,k))/(2*cm) for k in(1,0)])
            # Each slab has its own piece of the stain, so no cloud runs on across a joint. Its own shade comes from
            # the material (VeySlab.ush), as two slabs a picture would only draw light and dark rows down a pavement.
            toss=np.random.default_rng(8); stain=sum(w*(lambda q:q/q.std())(blur(toss.standard_normal(high.shape,dtype='f'),s)) for s,w in((9.,.4),(45.,.6)))
            which=slabs(high); bond=joints(high)
            for q in range(which.max()+1): own=np.where(which==q,1+.035*np.roll(stain,tuple(toss.integers(0,2048,2)),(0,1)),own)
        if name=='BareWood':   # dished knots looked like dents in wax
            flat=.8*np.clip((blur(high,3)-.45)/.3,0,1)[...,None]; tilt-=flat*np.dstack([blur(tilt[...,k],5) for k in(0,1)])
        if name=='Setts':
            # Dressed stone, not leather: calm the wrinkles on the faces and leave the edges.
            calm=.85*np.clip((blur(high,4)-.75)/.15,0,1)[...,None]; soft=lambda x,s: x-calm*(x-np.dstack([blur(x[...,k],s) for k in range(x.shape[2])]))
            tilt=soft(tilt,9); rgb=soft(rgb,3); high=soft(high[...,None],6)[...,0]
        if name=='Stone':
            rgb,pits,grain=stone(rgb); deep=-.4*pits+.028*grain   # cm
            tilt=np.dstack([(np.roll(deep,1,k)-np.roll(deep,-1,k))/(2*cm) for k in(1,0)]); high=np.clip(1-pits-.02*np.clip(-grain,0,3),0,1)
        if name in GRIT:
            speck=np.random.default_rng(9).random(high.shape,dtype='f') if name=='Setts' else read('1','L'); speck=blur(speck,1.1 if name=='Setts' else .7)-blur(speck,8); speck=np.clip(speck/max(1e-4,-float(np.percentile(speck[::4,::4],1))),-1.5,.5)*GRIT[name]
            tilt-=np.dstack([(np.roll(speck,-1,k)-np.roll(speck,1,k))/(2*cm) for k in(1,0)])
            high=np.clip(high+speck/DEEP[name],0,1)
            if name=='Setts': rgb=np.clip(rgb*(1+speck[...,None]*1.6),0,1)   # granite's own grain, as the picture's is leathery
        n=np.dstack((tilt,np.ones_like(high))); n/=np.linalg.norm(n,axis=2,keepdims=True)
        lin=np.where(rgb<.04045,rgb/12.92,((rgb+.055)/1.055)**2.4); mean=lin.mean((0,1),dtype='d'); mix,metal,pit=LOOK[name]
        # A tile that is lighter on one side shows as a chequer on a long wall. Keep the detail, level the rest.
        wide=blur(lin.mean(2),220); lin=np.clip(lin*(mean.mean()/np.maximum(.004,wide))[...,None]**.7,0,1)*(own*(1-JOINT.get(name,0.)*(1-high)**1.3))[...,None]; mean=lin.mean((0,1),dtype='d')
        rgb=np.where(lin<.0031308,lin*12.92,1.055*lin**(1/2.4)-.055)
        cavity=np.clip((blur(high,14)-blur(high,1.2))/max(1e-3,float(high.std()))*.5,0,1)
        ao=np.clip(1-cavity*pit*2,.45,1); worn=np.clip(high-blur(high,9),0,1)/max(1e-3,float(high.std()))
        orm=np.stack((ao,np.clip(ROUGH[name]+(rough-rough.mean())*min(1.,.05/max(1e-4,float(rough.std()))),.3,.98),np.clip(metal+worn*(.3 if metal else 0),0,1)),2)
        steps={'colour':seam(rgb),'height':seam(high)}
        if any(u>2.2 and m>1.1 for u,m in steps.values()): bad.append(f'{name}: the tile shows a seam {steps}')
        row={'name':name,'metres':briefs[name]['metres'],'mean':mean.tolist(),'mix':mix,'deep':DEEP.get(name,0.),'lean':np.degrees(np.arctan(np.hypot(*lean))).item(),'green_flipped':flip,'agree':agree,'seam':steps,'maps':{},**({'bond':bond} if bond else {})}
        for k,x in(('B',np.dstack((rgb,blur(high,.8)))),('N',n*.5+.5),('ORM',orm)):
            p=a.to/f'T_Skin_{name}_{k}.png'; Image.fromarray(np.rint(np.clip(x,0,1)*255).astype('u1')).save(p,compress_level=2); row['maps'][k]=sha(p)
        rows.append(row); print(f"{name:12s} mean {np.round(mean,3)} seam {steps['colour'][0]:.2f} {steps['height'][0]:.2f} green {'flipped' if flip else 'kept'}",flush=True)
    (a.to/'Skins.json').write_text(json.dumps(rows,indent=1))
    print('\n'.join('CHECK '+b for b in bad) or 'all clean'); sys.exit(bool(bad))
if __name__=='__main__': main()
