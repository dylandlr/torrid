import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as g, zoom
rng=np.random.default_rng(4)
N=1400
def f1(n,s): 
    a=np.zeros(n)
    for k,w in ((s,1),(s/3,.55),(s/9,.3),(s/30,.16)):
        v=g(rng.normal(size=n),k,mode='wrap');a+=w*v/v.std()
    return a/a.std()
for k in range(6):
    # edge at the bottom: depth in px from the bottom, streaks run along the edge
    e=f1(N,120)*13+30
    n2=g(rng.normal(size=(N,N)),(1.2,26));n2/=n2.std()
    n3=g(rng.normal(size=(N,N)),(1,2));n3/=n3.std()
    y=np.arange(N)[:,None]
    d=(N-1-y)-e[None,:]+n2*9+n3*2.2
    a=np.clip(d/3+.5,0,1);a[:N-120]=1
    im=np.zeros((N,N,4),np.uint8);im[...,3]=(a*255).astype(np.uint8)
    b=Image.fromarray(im)
    for s,r in (('b',0),('r',90),('t',180),('l',270)): b.rotate(r).save(f'board/m{s}{k}.png',optimize=True)
