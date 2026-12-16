"""Conforming edge splits, expression zones and facial modelling in rest space."""
from cast_finish import *
def split(a,tr,c,h):
    for it in range(4):
        sides=np.stack([tr,np.roll(tr,-1,axis=1)],2)
        pos=a[sides,:3]
        avg=pos.mean(2)
        X=avg[:,:,0]*20+300-c['center'];Y=(h-avg[:,:,2])*20
        region=(np.abs(X)<162)&(Y>c['forehead']-32)&(Y<c['chin']+12)&(-avg[:,:,1]>c['depth']-1.9)
        fine=((np.abs(Y-c['eyes'])<29)&(abs(X)<113))|((np.abs(Y-c['mouth'])<23)&(abs(X)<68))
        take=region&(np.linalg.norm(pos[:,:,0]-pos[:,:,1],axis=2)>np.where(fine,.199,.60))
        if not take.any():break
        pairs,idx=np.unique(np.sort(sides[take],1),axis=0,return_inverse=True)
        mid=np.zeros_like(tr);mid[take]=len(a)+idx.flatten()
        a=np.vstack([a,a[pairs].mean(1)])
        out=[tr[~take.any(1)]]
        for k in range(3):
            def section(mask):
                i,j,l=np.roll(tr[mask],-k,1).T
                p,q,r=np.roll(mid[mask],-k,1).T
                return i,j,l,p,q,r
            def add(*v):out.append(np.stack(v,1))
            i,j,l,p,q,r=section((take.sum(1)==1)&take[:,k])
            add(i,p,l);add(p,j,l)
            i,j,l,p,q,r=section((take.sum(1)==2)&~take[:,(k+2)%3])
            add(i,p,l);add(p,q,l);add(p,j,q)
        i,j,l,p,q,r=(*tr[take.all(1)].T,*mid[take.all(1)].T)
        add(i,p,r);add(j,q,p);add(l,r,q);add(p,q,r)
        tr=np.vstack(out)
    return a,tr
def model(n,c):
    a,tr,h,face,first,piv,digits=load(n)
    original=len(a)
    # Remove coincident polygons while keeping the first winding and atlas seams.
    keep=np.unique(np.sort(tr,axis=1),axis=0,return_index=True)[1]
    tr=tr[np.sort(keep)]
    a,tr=split(a,tr,c,h)
    assert len(np.unique(np.sort(tr,axis=1),axis=0))==len(tr)
    X=a[:,0]*20+300;Y=(h-a[:,2])*20;Z=-a[:,1]
    uv=np.stack((X/600,Y/600),1)
    U=X-c['center'];E=Y-c['eyes'];N=Y-c['nose'];L=Y-c['mouth']
    Dp=np.load(D/(n+'Depth.npy'))
    # Only sculpt the outward-facing portion. Keep the head's back, silhouette and neck untouched.
    zz=Dp[np.rint(Y).astype(int).clip(0,599),np.rint(X).astype(int).clip(0,599)]
    zone=ease((Z-c['depth']+1.4)/1.8)*ease((155-abs(U))/30)*ease((Y-c['forehead']+26)/48)*ease((c['chin']+8-Y)/20)
    zone*=ease((Z-zz+1.45)/.98)
    smooth=cv.GaussianBlur(np.maximum(Dp,0),(17,17),2.85)
    xx=np.rint(X).astype(int).clip(0,599);yy=np.rint(Y).astype(int).clip(0,599)
    depth=Z+zone*.73*(smooth[yy,xx]-Z)
    q=abs(U)-c['pitch']
    arc=E+2.7*q/31.
    lid=11.*np.clip(1.-(q/34.)**2,0.,1.)**.6
    # Globe, lid margins, tear trough, brows and malar planes.
    d=.49*gauss(q,E,26.,18.)+.145*gauss(q,arc+lid+2.,32,4)
    d+=.083*gauss(q,arc-lid-2.,30,4)-.083*gauss(q,arc+lid+8.,29,3)
    d+=.146*gauss(q,E+28,39,12)+.12*gauss(q-6,E-35,39,22)
    # Alae, nostrils, philtrum, vermilion border and dimple.
    d+=.19*gauss(abs(U)-21,N,11,8)-.225*gauss(abs(U)-17,N-3,6,4)
    d+=.119*gauss(U,N+7,14,13)-.084*gauss(U,L+21,5,12)
    seam=L-.0012*U**2
    d+=.227*gauss(U,seam+6,41,5.8)+.254*gauss(U,seam-8,36,6.8)-.203*gauss(U,seam,47,2.48)
    d-=.11*gauss(abs(U)-45,L-2,6,9)+.114*gauss(U,L-24,30,6)
    a[:,1]=-(depth+zone*d)
    # Recompute area normals after sculpting. Share normals across the old atlas seams.
    b=a[tr,:3]
    fn=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0])
    _,index=np.unique(a[:,:3].round(4),axis=0,return_inverse=True)
    index=index.ravel()
    normals=np.zeros_like(a[:,:3])
    for i in range(3):np.add.at(normals,index[tr[:,i]],fn)
    norm=normals[index]
    norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),.000001)
    blend=zone[:,None]
    a[:,3:6]=blend*norm+(1.-blend)*a[:,3:6]
    a[:,3:6]/=np.maximum(.00001,np.linalg.norm(a[:,3:6],axis=1,keepdims=True))
    # Skin region includes a margin textured with the garment donor at the boundary.
    on=(Z>c['depth']-1.3)&(abs(U)<171)&(Y>c['forehead']-47)&(Y<c['chin']+14)&(Z>zz-1.48)
    skin=on[tr].all(1)
    layer=a[tr,6:8].copy()
    layer[skin]=uv[tr[skin]]
    # Blinks compress the textured palpebral opening while the upper and lower folds slide over it.
    weights={}
    for sign,s in [(-1,'L'),(1,'R')]:
        side=(U*sign>0)*zone
        gate=side*ease((36-abs(q))/13)
        meet=.22*lid
        weights['lidHigh_'+s]=gate*np.clip((meet-arc)/14.,0.,1.)*ease((arc+33)/19.)
        weights['lidLow_'+s]=gate*np.clip((arc-meet)/11.,0.,1.)*ease((32-arc)/19.)
        weights['brow_'+s]=side*gauss(q,E+27,36.,12.)*.75
        weights['smile_'+s]=side*gauss(abs(U)-44,L,20.,18.)*.72
    weights['jaw']=zone*ease((seam+1.9)/3.8)*ease((81-abs(U))/35.)
    weights['lip']=zone*gauss(U,seam+7.,37.,8.)
    weights['breath']=zone*gauss(U,N+6.,21.,13.)
    cycle=envelope(n)
    np.savez_compressed(D/n/'Fitted.npz',a=a,tr=tr,uv=layer,skin=skin,h=h,piv=piv,first=first,original=original,digits=digits,voice=cycle,**weights)
    print(n,len(tr),'triangles',sum(skin),'skin',len(a)-original,'new vertices',flush=True)
if __name__=='__main__':
    cfg=json.loads((D/'Roles.json').read_text(encoding='utf-8-sig'))
    for n in sys.argv[1:] or cfg:model(n,cfg[n])
