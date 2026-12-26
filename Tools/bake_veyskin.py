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
JOINT={'Render':.5,'RenderWorn':.55,'Brick':.4,'Stone':.5,'BareWood':.35,'Copper':.25,'Slate':.35,'Setts':.8,'Flags':.6}
# The deepest pit in cm, for the depth the game follows into the wall (Tools/VeyRelief.ush). A little over life, as a street is seen from 2 to 10 m.
DEEP={'Render':.8,'RenderWorn':1.3,'Brick':1.6,'Stone':.5,'BareWood':1.,'Copper':2.,'Slate':1.8,'Canvas':0.,'Setts':3.,'Flags':1.4}
# The big maps came back smoother than the drafts on these. Their grit is read out of the picture that came with the maps
# (NAME_final_1), where a pit is a dark speck: how far the darkest specks sink, in cm.
GRIT={'Render':.1,'RenderWorn':.13,'Stone':.1,'Flags':.1,'Setts':.06}
# How rough each is on average. fal's maps are far too glossy (plaster .2), and the tenth film's walls mirrored the sky:
# these follow the city's own finishes (bake_sirocco.py), and fal's map only gives the variation.
ROUGH={'Render':.82,'RenderWorn':.84,'Brick':.84,'Stone':.8,'BareWood':.72,'Copper':.5,'Slate':.62,'Canvas':.86,'Setts':.76,'Flags':.79}
# Single marks that would count the tiles off along a wall: across, down, half width, half height, and how far away the clean piece lies.
HEAL={'Render':[(.5,.675,.06,.035,.12,.07),(.13,.2,.16,.075,.49,.53),(.12,.675,.07,.05,.5,.05),(.122,.488,.05,.05,.53,.262),(.265,.44,.045,.04,.355,.32)],
      'RenderWorn':[(.365,.87,.08,.08,.47,-.24),(.863,.232,.065,.06,-.033,.428),(.925,.683,.05,.115,-.105,0.),(.707,.408,.035,.035,.093,.192),(.38,.31,.06,.06,-.03,-.19),(.72,.69,.045,.045,.1,0.),(.645,.358,.028,.028,-.1,.1),(.47,.383,.04,.03,-.07,-.12),(.53,.705,.07,.05,-.18,.03)],
      'Stone':[(.70,.05,.03,.03,.1,.1),(.44,.16,.06,.06,-.2,.42),(.5,.23,.06,.06,-.2,.42),(.56,.3,.06,.06,-.2,.42)]}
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
def even(x,keep,wide=24):
    """Take out the marks that all run one way: they lie in one narrow wedge of the picture's frequencies."""
    f=np.fft.rfft2(x); y,z=np.meshgrid(np.fft.fftfreq(x.shape[0]),np.fft.rfftfreq(x.shape[1]),indexing='ij'); at=np.degrees(np.arctan2(y,z))%180; far=np.hypot(y,z)
    power,_=np.histogram(at[(far>.004)&(far<.12)],180,(0,180),weights=np.abs(f[(far>.004)&(far<.12)])**2); power=sum(np.roll(power,k) for k in range(-8,9)); peak=int(power.argmax())
    off=np.abs((at-peak+90)%180-90); return np.fft.irfft2(f*np.where(far>.002,1-(1-keep)*np.exp(-(off/wide)**4),1),x.shape).astype('f'),peak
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
        if name=='Stone':   # its tooling ran on across joints and sills like scratches on one sheet
            high,run=even(high,.0,30); rgb=np.clip(np.dstack([even(rgb[...,k],.0,30)[0] for k in range(3)]),0,1); n=np.dstack((even(n[...,0],.0,30)[0],even(n[...,1],.0,30)[0],n[...,2]))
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
        if name=='BareWood':   # dished knots looked like dents in wax
            flat=.8*np.clip((blur(high,3)-.45)/.3,0,1)[...,None]; tilt-=flat*np.dstack([blur(tilt[...,k],5) for k in(0,1)])
        if name=='Setts':
            # Dressed stone, not leather: calm the wrinkles on the faces and leave the edges.
            calm=.85*np.clip((blur(high,4)-.75)/.15,0,1)[...,None]; soft=lambda x,s: x-calm*(x-np.dstack([blur(x[...,k],s) for k in range(x.shape[2])]))
            tilt=soft(tilt,9); rgb=soft(rgb,3); high=soft(high[...,None],6)[...,0]
        if name in GRIT:
            speck=np.random.default_rng(9).random(high.shape,dtype='f') if name=='Setts' else read('1','L'); speck=even(speck,0.,30)[0] if name=='Stone' else speck; speck=blur(speck,1.1 if name=='Setts' else .7)-blur(speck,8); speck=np.clip(speck/max(1e-4,-float(np.percentile(speck[::4,::4],1))),-1.5,.5)*GRIT[name]
            tilt-=np.dstack([(np.roll(speck,-1,k)-np.roll(speck,1,k))/(2*cm) for k in(1,0)])
            high=np.clip(high+speck/DEEP[name],0,1)
            if name=='Setts': rgb=np.clip(rgb*(1+speck[...,None]*1.6),0,1)   # granite's own grain, as the picture's is leathery
        n=np.dstack((tilt,np.ones_like(high))); n/=np.linalg.norm(n,axis=2,keepdims=True)
        lin=np.where(rgb<.04045,rgb/12.92,((rgb+.055)/1.055)**2.4); mean=lin.mean((0,1),dtype='d'); mix,metal,pit=LOOK[name]
        # A tile that is lighter on one side shows as a chequer on a long wall. Keep the detail, level the rest.
        wide=blur(lin.mean(2),220); lin=np.clip(lin*(mean.mean()/np.maximum(.004,wide))[...,None]**.7,0,1)*(1-JOINT.get(name,0.)*(1-high)**1.3)[...,None]; mean=lin.mean((0,1),dtype='d')
        rgb=np.where(lin<.0031308,lin*12.92,1.055*lin**(1/2.4)-.055)
        cavity=np.clip((blur(high,14)-blur(high,1.2))/max(1e-3,float(high.std()))*.5,0,1)
        ao=np.clip(1-cavity*pit*2,.45,1); worn=np.clip(high-blur(high,9),0,1)/max(1e-3,float(high.std()))
        orm=np.stack((ao,np.clip(ROUGH[name]+(rough-rough.mean())*min(1.,.05/max(1e-4,float(rough.std()))),.3,.98),np.clip(metal+worn*(.3 if metal else 0),0,1)),2)
        steps={'colour':seam(rgb),'height':seam(high)}
        if any(u>2.2 and m>1.1 for u,m in steps.values()): bad.append(f'{name}: the tile shows a seam {steps}')
        row={'name':name,'metres':briefs[name]['metres'],'mean':mean.tolist(),'mix':mix,'deep':DEEP.get(name,0.),'lean':np.degrees(np.arctan(np.hypot(*lean))).item(),'green_flipped':flip,'agree':agree,'seam':steps,'maps':{}}
        for k,x in(('B',np.dstack((rgb,blur(high,.8)))),('N',n*.5+.5),('ORM',orm)):
            p=a.to/f'T_Skin_{name}_{k}.png'; Image.fromarray(np.rint(np.clip(x,0,1)*255).astype('u1')).save(p,compress_level=2); row['maps'][k]=sha(p)
        rows.append(row); print(f"{name:12s} mean {np.round(mean,3)} seam {steps['colour'][0]:.2f} {steps['height'][0]:.2f} green {'flipped' if flip else 'kept'}",flush=True)
    (a.to/'Skins.json').write_text(json.dumps(rows,indent=1))
    print('\n'.join('CHECK '+b for b in bad) or 'all clean'); sys.exit(bool(bad))
if __name__=='__main__': main()
