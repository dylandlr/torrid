"""Give the Thenar hand's skin the detail that shows at arm's length: knuckle wrinkles, fine lines, uneven colour.

    python3 Tools/skin_detail.py <hand.npz> <Albedo.png> <Normal.png> <Roughness.png> <out folder>

hand.npz holds the hand mesh in its bind pose (v, n, t, uv by corner, bn and bp for the bones). Everything is laid out on the
hand in centimetres, not on the picture, so it crosses UV seams. Writes SkinAlbedo, SkinNormal and SkinRoughness.png, all 4096. Green points up,
as in the plain maps. import_nacre.py takes them from Art/Rill/Thenar. The pictures are art: keep them out of git.
"""
import sys,numpy as np
from pathlib import Path
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt,gaussian_filter
Image.MAX_IMAGE_PIXELS=None
hand,A0,N0,R0,out=sys.argv[1:6];out=Path(out);out.mkdir(parents=True,exist_ok=True);SIZE=4096;rng=np.random.default_rng(11)
z=np.load(hand);v,n,t,uv=(z[k] for k in('v','n','t','uv'));bone={k:p for k,p in zip(z['bn'],z['bp'])}
keep=v[t][:,:,0].mean(1)>0;t,uv=t[keep],uv[keep]
# ---- the point and the facing of every texel ----
P=np.zeros((SIZE,SIZE,3),np.float32);G=np.zeros((SIZE,SIZE,3),np.float32);on=np.zeros((SIZE,SIZE),bool)
px=np.stack([uv[:,:,0]*SIZE-.5,(1-uv[:,:,1])*SIZE-.5],2)
for f,c in zip(t,px):
    x0,y0=np.maximum(np.floor(c.min(0)).astype(int),0);x1,y1=np.minimum(np.ceil(c.max(0)).astype(int),SIZE-1)
    d=(c[1,0]-c[0,0])*(c[2,1]-c[0,1])-(c[2,0]-c[0,0])*(c[1,1]-c[0,1])
    if abs(d)<1e-9:continue
    Y,X=np.mgrid[y0:y1+1,x0:x1+1];b=((X-c[0,0])*(c[2,1]-c[0,1])-(c[2,0]-c[0,0])*(Y-c[0,1]))/d;g=((c[1,0]-c[0,0])*(Y-c[0,1])-(X-c[0,0])*(c[1,1]-c[0,1]))/d;a=1-b-g
    m=(a>=-.02)&(b>=-.02)&(g>=-.02);w=np.stack([a[m],b[m],g[m]],1);P[Y[m],X[m]]=w@v[f];G[Y[m],X[m]]=w@n[f];on[Y[m],X[m]]=True
I=np.flatnonzero(on);p=P.reshape(-1,3)[I].astype(float);g=G.reshape(-1,3)[I].astype(float);g/=np.linalg.norm(g,axis=1,keepdims=True)
print('texels',len(I),flush=True)
smooth=lambda a,b,x:(lambda s:s*s*(3-2*s))(np.clip((x-a)/(b-a),0,1))
def noise(q,cell,seed):
    """Smooth value noise in space, about -1 to 1."""
    r=np.random.default_rng(seed);T=r.uniform(-1,1,(64,64,64));x=q/cell+r.uniform(0,64,3);i=np.floor(x).astype(int);f=x-i;f=f*f*(3-2*f);o=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):o=o+T[(i[:,0]+a)%64,(i[:,1]+b)%64,(i[:,2]+c)%64]*(f[:,0] if a else 1-f[:,0])*(f[:,1] if b else 1-f[:,1])*(f[:,2] if c else 1-f[:,2])
    return o
def cells(cell,seed):
    """The net of fine lines that skin is folded along: 1 on a line, 0 inside a cell."""
    r=np.random.default_rng(seed);k=rng.choice(len(p),min(len(p),400000),replace=False);s=p[k]
    grid=np.unique(np.floor(s/cell).astype(int),axis=0);seeds=(grid+r.uniform(0,1,grid.shape))*cell
    w=p+.12*cell*np.stack([noise(p,cell*1.5,seed+j) for j in range(3)],1);d,_=cKDTree(seeds).query(w,k=2,workers=-1);return 1-smooth(0,.28*cell,d[:,1]-d[:,0])
back=smooth(.1,.6,-g[:,2])              # the back of the hand faces down in the bind pose
palm=smooth(.1,.6,g[:,2])
h=np.zeros(len(p));red=np.zeros(len(p));dark=np.zeros(len(p));worn=np.zeros(len(p))
warp=noise(p,.35,1)*.05+noise(p,.12,2)*.018
# ---- knuckles ----
def knuckle(name,before,long,wide,lines,depth,flush):
    o=bone[name+'.R'][:3];a=bone[name+'.R'][3:]-bone[before+'.R'][:3];a=a/np.linalg.norm(a);side=np.cross(a,[0,0,1.]);side/=np.linalg.norm(side)
    q=p-o;s=q@a;w=q@side;near=np.abs(w)<wide*2.2
    window=np.exp(-(s/long)**2-(w/(wide*1.25))**4)*back*near
    # Wrinkles bow around the joint, close together at the middle, each of its own depth and reach
    x=s+warp+np.sign(s)*.10*(w/wide)**2
    for k in range(lines):
        u=(k-(lines-1)/2)/max(lines-1,1)*2;at=u*long*(.55+.35*abs(u))+rng.uniform(-.02,.02);deep=(1-.45*abs(u))*rng.uniform(.7,1.1);thin=.028+.014*rng.random();reach=wide*rng.uniform(.75,1.2)
        line=np.exp(-((x-at)/thin)**2)*window**.5*np.exp(-(w/reach)**4);h[:]-=depth*deep*line;dark[:]+=.8*deep*line
    # The loose pads between them
    h[:]+=depth*.6*np.cos((x)/long*np.pi*lines*.5)*window*.5
    red[:]+=flush*np.exp(-(s/(long*1.5))**2-(w/(wide*1.2))**2)*back;worn[:]+=np.exp(-(s/long)**2-(w/wide)**2)*back
for f,wide in(('index',.72),('middle',.74),('ring',.7),('pinky',.6)):
    knuckle(f+'_02',f+'_01',.52,wide,7,.040,.5);knuckle(f+'_03',f+'_02',.26,wide*.85,4,.026,.35);knuckle(f+'_01','meta_'+f,.62,.75,6,.013,.45)
knuckle('thumb_03','thumb_02',.45,.85,6,.036,.5);knuckle('thumb_02','thumb_01',.5,.9,5,.008,.35)
# ---- finger pads and the heel of the hand are redder ----
for f in('index','middle','ring','pinky','thumb'):
    e=bone[f+'_03.R'][3:];red+=.45*np.exp(-(np.linalg.norm(p-e,axis=1)/.8)**2)
red+=.25*palm*np.exp(-((p[:,1]-34.5)/1.8)**2)
# ---- the net of lines, coarse on the back, fine elsewhere; stretched skin over the bones shows less ----
coarse=cells(.17,21);fine=cells(.085,31);calm=.65+.35*noise(p,.9,41)
h-=(coarse*.0042*back+fine*.0030*(1-.55*palm))*calm;dark+=(coarse*.09*back+fine*.07)*calm
pore=noise(p,.045,51);h+=.0014*pore
# ---- colour ----
blotch=.6*noise(p,.55,61)+.4*noise(p,.21,62);tone=noise(p,1.7,63)
load=lambda f:np.asarray(Image.open(f).convert('RGB'),dtype=np.float32).reshape(-1,3)[I]/255
alb=load(A0).astype(float);lin=alb**2.2;grey=lin@np.array([.2126,.7152,.0722]);lin=grey[:,None]+(lin-grey[:,None])*.86      # the source skin is a touch too orange
red=np.clip(red,0,1)*(.75+.6*blotch)+.2*np.clip(blotch,0,1)
lin*=1-red[:,None]*np.array([.02,.27,.24])                       # blood under the skin takes green and blue
lin*=(1+.07*tone)[:,None];lin*=1-np.clip(-blotch,0,1)[:,None]*np.array([.10,.06,.03])
lin*=1-np.clip(dark,0,1)[:,None]*np.array([.30,.42,.44])
alb=np.clip(lin,0,1)**(1/2.2)
rough=load(R0)[:,0].astype(float);nail=(rough<.37).astype(float)
def whole(x,fill=0.):
    o=np.full((SIZE*SIZE,)+x.shape[1:],fill,np.float32);o[I]=x;return o.reshape((SIZE,SIZE)+x.shape[1:])
rough=np.where(nail>0,rough,np.clip(rough+.10*np.clip(dark,0,1)-.07*np.clip(worn,0,1)-.05*palm+.03*pore+.05*blotch,.38,1))
# ---- heights to a normal, per texel size on the hand ----
H=whole(h*(1-nail));Pw=whole(p)
def slope(A,axis):
    o=np.zeros_like(A);a,b=[slice(None)]*2,[slice(None)]*2;a[axis]=slice(2,None);b[axis]=slice(None,-2);c=[slice(None)]*2;c[axis]=slice(1,-1);ok=on[tuple(a)]&on[tuple(b)];d=(A[tuple(a)]-A[tuple(b)])/2
    o[tuple(c)]=np.where(ok[...,None] if A.ndim==3 else ok,d,0);return o
su,sv=np.linalg.norm(slope(Pw,1),axis=2),np.linalg.norm(slope(Pw,0),axis=2);med=np.median(su[on])
du=np.clip(slope(H,1)/np.maximum(su,med*.35),-1.4,1.4);dv=np.clip(slope(H,0)/np.maximum(sv,med*.35),-1.4,1.4)
nm=load(N0).astype(float)*2-1;nx=nm[:,0]/np.maximum(nm[:,2],.2)*1.35-du.reshape(-1)[I];ny=nm[:,1]/np.maximum(nm[:,2],.2)*1.35+dv.reshape(-1)[I]
N=np.stack([nx,ny,np.ones_like(nx)],1);N/=np.linalg.norm(N,axis=1,keepdims=True)
print('one texel is',round(float(med)*10,3),'mm, steepest added slope',float(np.abs(du).max()))
# ---- save, with every island grown outward over its edge ----
near=distance_transform_edt(~on,return_distances=False,return_indices=True);far=distance_transform_edt(~on)<48
def save(name,x,base):
    im=whole(x);im=im[near[0],near[1]];b=np.asarray(Image.open(base).convert('RGB'),np.float32)/255;im=im if im.ndim==3 else np.repeat(im[...,None],3,2)
    im=np.where(far[...,None],im,b);Image.fromarray((np.clip(im,0,1)*255+.5).astype(np.uint8)).save(out/(name+'.png'))
save('SkinAlbedo',alb,A0);save('SkinNormal',N*.5+.5,N0);save('SkinRoughness',rough,R0)
