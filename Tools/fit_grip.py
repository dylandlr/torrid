"""Fit the right hand of ViewHands::Hilt round a sword handle, on the skin of the first-person hands.

    python fit_grip.py skin.npz meta.json grip.json [thick deep]      (needs numpy and scipy, about 20 s)

Same inputs as fit_fist.py, whose hand model this uses. Thick and deep are the handle's section in cm, 2.7 by 3.4 if left out.
Writes the finger angles and the handle's place in the hand: y, z, yaw, pitch and roll in the bind pose. Prints how far each part
of the hand is from the handle, below zero inside it.
"""
import sys,json,pathlib,numpy as np
src=(pathlib.Path(__file__).parent/'fit_fist.py').read_text();src=src[:src.index('def unpack')]
SKIN,MOVED,OUT=sys.argv[1:4];TH,DP=(float(sys.argv[4]),float(sys.argv[5])) if len(sys.argv)>5 else (2.7,3.4)
sys.argv=['x',SKIN,MOVED];exec(src)
FI={'thumb':[(-5,10,-31),(24,0,-7),(12,24,-13)],'index':[(83,0,-17),(111,0,1),(54,0,0)],'middle':[(85,0,-11),(115,0,2),(56,0,0)],'ring':[(84,0,-1),(113,0,4),(50,0,0)],'pinky':[(75,0,11),(108,0,-1),(45,0,0)]}
PR={'index':(62,72,34),'middle':(66,76,36),'ring':(66,76,34),'pinky':(62,72,30)}
def handle(h):
    y,z,yaw,pit,rol=h;a=rot((0,0,1),yaw)@rot((0,1,0),pit)@np.array([1.,0,0]);u=np.array([0,1.,0]);u-=a*(u@a);u/=np.linalg.norm(u);u=rot(a,rol)@u;return np.array([18.,y,z]),a,u,np.cross(a,u)
def sd(v,h):
    c,a,u,w=handle(h);d=v-c;p,q=d@u/(DP/2),d@w/(TH/2);n=2.5;r=(np.abs(p)**n+np.abs(q)**n)**(1/n)+1e-9;L=np.hypot(d@u,d@w);return L*(1-1/r)   # superellipse, exact on the axis' normals only
KS=[(d,j) for d in ALL for j in(1,2,3)]
ALLI=np.concatenate([SET[k][:220] for k in KS]+[PALM[:700]]);lab=np.concatenate([[i]*min(220,len(SET[k])) for i,k in enumerate(KS)]+[[99]*min(700,len(PALM))])
def unp(x):
    A={};k=5
    for d in F:A[d]=[(x[k],0,x[k+3]),(x[k+1],0,x[k+4]),(x[k+2],0,0)];k+=5
    A['thumb']=[tuple(x[k:k+3]),tuple(x[k+3:k+6]),tuple(x[k+6:k+9])];return A,x[:5]
x0=[40.0,-36.6,14,0,0]
for d in F:x0+=[*PR[d],FI[d][0][2]*.8,FI[d][1][2]]
x0+=[v for j in FI['thumb'] for v in j];x0=np.array(x0,float);p0=x0.copy()
def parts(x):
    A,h=unp(x);v,n=pose(A,ALLI);return A,h,v,n,sd(v,h)
def res(x):
    A,h,v,n,s=parts(x);r=[]
    for i,(d,j) in enumerate(KS):
        q=np.sort(s[lab==i]);r+=[4*min(0,q[:12].mean()+.08)]
        want=1.0 if (d!='thumb' or j==3) else .15
        if not(d=='thumb' and j==1):r+=[want*q[:12].mean()]
    q=np.sort(s[lab==99]);r+=[5*min(0,q[:20].mean()+.1),1.2*q[:60].mean()]
    th=(lab<3);fi=(lab>=3)&(lab<99);t=np.sort(signed(v[th],v[fi],n[fi]));r+=[4*min(0,t[:8].mean()+.08),.35*max(0,t[:8].mean()-.1)]
    for a,b in(((3,4,5),(6,7,8)),((6,7,8),(9,10,11)),((9,10,11),(12,13,14))):
        m,k=np.isin(lab,a),np.isin(lab,b);t=np.sort(signed(v[m],v[k],n[k]));r+=[3*min(0,t[:8].mean()+.1),.3*max(0,t[:8].mean()-.15)]
    dx=x-p0;w=np.r_[.05,.05,.03,.04,.02,np.tile([.012,.012,.016,.05,.06],4),np.full(9,.018)]
    r+=list(w*dx);r+=[.02*(x[5+5*i]-x[10+5*i]) for i in range(3)]
    return np.array(r)
best=None
for y0,yw in((40.2,14),(39.4,20),(41,10)):
    s=x0.copy();s[0]=y0;s[2]=yw;q=least_squares(res,s,diff_step=1e-3,max_nfev=60);print('try',y0,yw,round(q.cost,3),np.round(q.x[:5],1),flush=True)
    if best is None or q.cost<best.cost:best=q
x=best.x;A,h,v,n,s=parts(x)
for i,k in enumerate(KS):print(k,np.round(A[k[0]][k[1]-1],0),'nearest',round(float(np.sort(s[lab==i])[:5].mean()),2))
print('palm',np.sort(s[lab==99])[:5].mean().round(2),'handle',np.round(h,1))
json.dump(dict(A={k:[list(map(float,j)) for j in a] for k,a in A.items()},h=list(map(float,h)),TH=TH,DP=DP),open(OUT,'w'))
