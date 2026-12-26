import numpy as np,sys
from PIL import Image
from scipy.ndimage import gaussian_filter as G
P=np.array([.937,.914,.855])
for f in (sys.argv[1:] or 'sky street door works under deep clock'.split()):
    r=np.random.default_rng(len(f));a=np.asarray(Image.open(f'{f}_raw.png').convert('RGB')).astype(np.float32)/255;h,w=a.shape[:2]
    def n(s):
        k=max(1,int(s/3));q=G(r.normal(size=(h//k+3,w//k+3)).astype(np.float32),s/k);q/=q.std();return np.asarray(Image.fromarray(q).resize((w,h),3)) if k>1 else q[:h,:w]
    n3,n50,n250=n(3.5),n(50),n(260);cov=1-np.minimum(a/P,1);d=np.clip((cov.mean(-1)-.45)/.2,0,1);cov*=np.clip(1+(1-d)*(.10*n50+.07*n3+.05*n250),.6,1.35)[...,None]
    o=P*(1+.008*n3+.010*n50+.014*n250)[...,None]*(1-np.clip(cov,0,1)*.975);Image.fromarray((np.clip(o,0,1)*255).astype(np.uint8)).resize((3000,round(3000*h/w)),3).save(f'{f}.jpg',quality=92);print(f,h/w)
