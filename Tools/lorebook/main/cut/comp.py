import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter as G
r=np.random.default_rng(8);im=Image.open('sec_hi.png').convert('RGB');a=np.asarray(im).astype(np.float32)/255;h,w=a.shape[:2]
def n(s):
    k=max(1,int(s/3));q=G(r.normal(size=(h//k+3,w//k+3)).astype(np.float32),s/k);q/=q.std()
    return np.asarray(Image.fromarray(q).resize((w,h),3)) if k>1 else q[:h,:w]
n1,n3,n50,n250=n(1),n(3.5),n(50),n(260);P=np.array([.937,.914,.855]);cov=1-np.minimum(a/P,1)
# washes pool and thin like watercolour; fine lines keep their strength
dark=np.clip((cov.mean(-1)-.45)/.2,0,1);k=1+(1-dark)*(.10*n50+.07*n3+.05*n250);cov=cov*np.clip(k,.6,1.35)[...,None]
base=P*(1+.010*n1+.008*n3+.010*n50+.014*n250)[...,None];o=base*(1-np.clip(cov,0,1)*.975)
Y,X=np.mgrid[0:h,0:w].astype(np.float32);sh=np.ones((h,w),np.float32)
for i,f in enumerate((.25,.5,.75)):
    d=X-f*w+3*np.sin(Y/330+i);s=1 if i%2 else -1
    sh+=s*.045*np.sign(d)*np.exp(-np.abs(d)/100)-.07*np.exp(-(d/3)**2)+.05*np.exp(-((d-s*6)/4)**2)
o=np.clip(o*sh[...,None],0,1);im=Image.fromarray((o*255).astype(np.uint8))
im.save('cut_spread.png');im.resize((2000,1333),3).save('cut_view.jpg',quality=90)
