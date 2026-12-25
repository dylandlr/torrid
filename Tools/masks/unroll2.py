"""dyl's own shell, fitted, unrolled by bearing and height at 200 px a cm: colour, roughness/metal, and the full surface direction (shape and normal picture together). -> orig_L.npz, orig_R.npz (R mirrored)"""
import bpy,pickle,numpy as np,sys
from multiprocessing import Pool
P=pickle.load(open('wear_oakum.pkl','rb')); CY=P['CY']; S=200; Z0,Z1=151.8,166.; T0,T1=0.,1.62; RR=8.; W,H=int((T1-T0)*RR*S),int((Z1-Z0)*S)
X=np.load('orig_tex.npz'); TX={k:X[k] for k in('B','O','N')}
def bil(A,u,v):
    h,w=A.shape[:2]; x=(u%1)*w-.5; y=(v%1)*h-.5; a=np.floor(x).astype(int); b=np.floor(y).astype(int); fx,fy=(x-a)[:,None],(y-b)[:,None]; g=lambda i,j: A[j%h,i%w].astype('f4')/255; return (g(a,b)*(1-fx)+g(a+1,b)*fx)*(1-fy)+(g(a,b+1)*(1-fx)+g(a+1,b+1)*fx)*fy
def rows(job):
    from mathutils.bvhtree import BVHTree
    sd,y0,y1=job; q=P['parts']['Faceplate_'+sd]; sg=1 if sd=='L' else -1; V=q['co']*[sg,1,1]; F=np.array(q['faces']); T=rows.T if hasattr(rows,'T') and rows.sd==sd else BVHTree.FromPolygons(V.tolist(),F.tolist()); rows.T,rows.sd=T,sd
    uv=q['uv'].reshape(-1,3,2); nn=q['n'].reshape(-1,3,3)*[sg,1,1]; th=T0+(np.arange(W)+.5)/(RR*S); D=[(np.sin(t),-np.cos(t),0.) for t in th]; fi=np.full((y1-y0,W),-1,'i4'); hp=np.zeros((y1-y0,W,3))
    for y in range(y0,y1):
        z=Z1-(y+.5)/S
        for x in range(W):
            d=D[x]; h=T.ray_cast((d[0]*25,CY+d[1]*25,z),(-d[0],-d[1],0),21)
            if h[0] is not None: fi[y-y0,x]=h[2]; hp[y-y0,x]=h[0]
    m=fi>=0; f=fi[m]; p=hp[m]; a,b,c=(V[F[f,k]] for k in range(3)); e1,e2,w=b-a,c-a,p-a; d11,d12,d22=(e1*e1).sum(1),(e1*e2).sum(1),(e2*e2).sum(1); w1,w2=(w*e1).sum(1),(w*e2).sum(1); de=np.maximum(d11*d22-d12**2,1e-12); u=(d22*w1-d12*w2)/de; v=(d11*w2-d12*w1)/de; bc=np.clip(np.stack([1-u-v,u,v],1),0,1)
    t=(uv[f]*bc[...,None]).sum(1); n=(nn[f]*bc[...,None]).sum(1); n/=np.linalg.norm(n,axis=1)[:,None]
    U=uv[f]; du1,du2=U[:,1]-U[:,0],U[:,2]-U[:,0]; det=du1[:,0]*du2[:,1]-du1[:,1]*du2[:,0]; det=np.where(abs(det)<1e-12,1e-12,det); Tg=(e1*du2[:,1:]-e2*du1[:,1:])/det[:,None]; Bt=(e2*du1[:,:1]-e1*du2[:,:1])/det[:,None]; Tg-=n*(Tg*n).sum(1)[:,None]; Tg/=np.maximum(np.linalg.norm(Tg,axis=1),1e-9)[:,None]; B2=np.cross(n,Tg); B2*=np.sign((B2*Bt).sum(1))[:,None]
    nm=bil(TX['N'],t[:,0],t[:,1])*2-1; wn=Tg*nm[:,:1]+B2*nm[:,1:2]+n*nm[:,2:]; wn/=np.linalg.norm(wn,axis=1)[:,None]
    out=np.zeros((y1-y0,W,9),'f4'); out[m]=np.concatenate([bil(TX['B'],t[:,0],t[:,1]),bil(TX['O'],t[:,0],t[:,1])[:,1:],wn,np.hypot(p[:,0],p[:,1]-CY)[:,None]],1); return out.astype('f2')
if __name__=='__main__':
    from scipy.ndimage import distance_transform_edt
    with Pool(4) as pool:
        for sd in 'LR':
            A=np.concatenate(pool.map(rows,[(sd,y,min(H,y+60)) for y in range(0,H,60)],chunksize=1)); np.savez(f'orig_{sd}.npz',A=A); print(sd,A.shape,(A[...,8]>0).mean())
