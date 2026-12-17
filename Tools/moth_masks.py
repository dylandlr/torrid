"""Draw the 2K brine-ring and salt-crust masks for the Moth counter decals. Local, free."""
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1]
OUT=R/'Art/Moth'
N=2048
rng=np.random.default_rng(1207)
y,x=np.mgrid[0:N,0:N].astype(np.float32)/N
def noise(scale,octaves=4):
    acc=np.zeros((N,N),np.float32);amp=1.
    for o in range(octaves):
        s=int(scale*2**o)
        g=rng.random((s+1,s+1)).astype(np.float32)
        img=Image.fromarray((g*255).astype(np.uint8)).resize((N,N),Image.BICUBIC)
        acc+=amp*np.asarray(img,np.float32)/255.;amp*=.5
    return acc/acc.max()
# The counter decal covers 2.5 m by 1.02 m; work in metres so the rings sit on the trays.
mx=(x-.5)*2.5; my=(y-.5)*1.02
def ring(cx,cy,r,w):return np.exp(-((np.hypot(mx-cx,my-cy)-r)/w)**2)
# Brine: a ring at each tray lip where the zinc sweats, a wider spill under the middle tray,
# drips towards the vendor side.
brine=np.zeros((N,N),np.float32)
for cx,r in ((-.844,.39),(0.,.39),(.844,.39)):
    brine=np.maximum(brine,ring(cx,0.,r,.035)*(.7+.3*noise(6)))
    brine=np.maximum(brine,ring(cx,.03,r*.82,.02)*.5*(noise(9)>.4))
pool=np.clip(1-np.hypot(mx-.1,my-.25)/.55,0,1)**1.4*.45*(noise(7)>.38)
drips=np.clip(noise(5)-.6,0,1)*2.*np.clip((my-.1)/.3,0,1)*np.clip(1-abs(mx)/1.2,0,1)
brine=np.clip(np.maximum(np.maximum(brine,pool),drips)*(.65+.35*noise(40)),0,1)
Image.fromarray((brine*255).astype(np.uint8)).save(OUT/'T_Brine_Mask.png')
# Salt: a thin dry crust just outside each lip, broken, and specks across the top.
salt=np.zeros((N,N),np.float32)
for cx in (-.844,0.,.844):
    salt=np.maximum(salt,ring(cx,0.,.415,.012)*(noise(28)>.45))
grain=(noise(140,3)>.82).astype(np.float32)*np.clip(noise(8)-.35,0,1)*1.3
salt=np.clip(np.maximum(salt*.8,grain*.7),0,1)
Image.fromarray((salt*255).astype(np.uint8)).save(OUT/'T_Salt_Mask.png')
print('MASKS',brine.mean().round(3),salt.mean().round(3))
