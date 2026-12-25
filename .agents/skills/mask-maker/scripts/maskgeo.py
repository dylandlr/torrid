"""Load a mask model, turn it to the standard pose, draw it and measure it. CPU only (embree ray casting).

Standard pose: front faces +Z, up is +Y, +X is the wearer's left, bounding box height 1, centre at 0.
Measurements are ratios of the core height or width, so they do not depend on the units of the file."""
import numpy as np, trimesh, json
from PIL import Image
from scipy import ndimage as nd
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
Image.MAX_IMAGE_PIXELS=None
def load(path,maxtex=2048,only=None):
    """only: names of the parts to keep, e.g. ('shell',)"""
    sc=trimesh.load(path,force='scene',process=False)
    V=[];F=[];UV=[];M=[];mats=[];VC=[];names=[];off=0
    for node in sc.graph.nodes_geometry:
        if only and str(node) not in only: continue
        T,g=sc.graph[node]; m=sc.geometry[g]
        if not isinstance(m,trimesh.Trimesh) or len(m.faces)==0: continue
        v=trimesh.transform_points(m.vertices,T); f=np.asarray(m.faces)
        if np.linalg.det(T[:3,:3])<0: f=f[:,::-1]
        uv=None; tex=None; col=np.array([200,200,200,255.])
        vis=m.visual
        if vis.kind=='texture':
            uv=vis.uv; mat=vis.material
            bc=getattr(mat,'baseColorTexture',None) or getattr(mat,'image',None)
            fac=getattr(mat,'baseColorFactor',None)
            if fac is None: fac=getattr(mat,'main_color',None) if bc is None else None
            if fac is not None: col=np.asarray(fac,float); col=col*255 if col.max()<=1.0 and col.dtype!=np.uint8 and np.asarray(fac).dtype.kind=='f' else col
            else: col=np.array([255,255,255,255.])
            if bc is not None and uv is not None:
                im=bc.convert('RGB'); s=max(im.size)
                if s>maxtex: im=im.resize([max(1,int(x*maxtex/s)) for x in im.size])
                tex=np.asarray(im,float)
        vc=None
        if vis.kind=='vertex': vc=np.asarray(vis.vertex_colors[:,:3],float)
        V.append(v);F.append(f+off);off+=len(v)
        UV.append(uv if uv is not None and len(uv)==len(v) else np.zeros((len(v),2)))
        VC.append(vc if vc is not None else np.full((len(v),3),255.))
        M.append(np.full(len(f),len(mats)));mats.append((tex,col[:3]));names.append(str(node))
    if not V: raise ValueError('no mesh')
    return dict(V=np.vstack(V),F=np.vstack(F),UV=np.vstack(UV),VC=np.vstack(VC),M=np.concatenate(M),mats=mats,names=names)
DIRS={'front':(0,0),'back':(180,0),'left':(90,0),'right':(-90,0),'top':(0,90),'tq':(35,12),'under':(0,-90)}
def rot(yaw,pitch):
    y,p=np.radians([yaw,pitch]); Ry=np.array([[np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]])
    return Ry@np.array([[1,0,0],[0,np.cos(p),np.sin(p)],[0,-np.sin(p),np.cos(p)]])
class Ray:
    """view 'left' = the wearer's own left (+X); model faces +Z, Y up."""
    def __init__(s,m):
        s.m=m; from trimesh.ray.ray_pyembree import RayMeshIntersector
        s.t=trimesh.Trimesh(m['V'],m['F'],process=False); s.r=RayMeshIntersector(s.t)
        a=s.t.triangles; n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); s.fn=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-20)
        s.c=(m['V'].min(0)+m['V'].max(0))/2; s.e=np.linalg.norm(m['V'].max(0)-m['V'].min(0))
        # smooth normals on position-merged vertices
        _,inv=np.unique(np.round((m['V']-s.c)/s.e*1e5).astype(np.int64),axis=0,return_inverse=True); inv=inv.ravel()
        s.vn=np.zeros((inv.max()+1,3)); 
        for k in range(3): np.add.at(s.vn,inv[m['F'][:,k]],n)
        s.vn/=np.maximum(np.linalg.norm(s.vn,axis=1,keepdims=True),1e-20); s.inv=inv
    def view(s,yaw,pitch,n=512,half=None,clay=False,ao=8,centre=None,shine=1):
        R=rot(yaw,pitch); half=half or (np.abs((s.m['V']-(s.c if centre is None else centre))@R).max(0)[:2].max()*1.06)
        g=(np.arange(n)+.5)/n*2-1; X,Y=np.meshgrid(g,-g)
        o=(np.c_[X.ravel()*half,Y.ravel()*half,np.full(n*n,s.e*2)])@R.T+(s.c if centre is None else centre)
        d=np.tile(R@[0,0,-1.],(n*n,1))
        idx,ray,loc=s.r.intersects_id(o,d,return_locations=True,multiple_hits=False)
        img=np.full((n*n,3),245.); depth=np.full(n*n,np.nan); fid=np.full(n*n,-1)
        if len(idx):
            z=(loc-(s.c if centre is None else centre))@R[:,2]; depth[ray]=z; fid[ray]=idx
            tri=s.t.triangles[idx]; b=trimesh.triangles.points_to_barycentric(tri,loc); b=np.clip(np.nan_to_num(b,nan=1/3),0,1); b/=b.sum(1,keepdims=True)+1e-12
            f=s.m['F'][idx]; fnr=s.fn[idx]; N=(s.vn[s.inv[f]]*b[:,:,None]).sum(1); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-20)
            crease=(N*fnr).sum(1)<.8; N[crease]=fnr[crease]
            v=R[:,2]; fl=np.where((N@v)<0,-1,1)[:,None]; N=N*fl
            alb=np.full((len(idx),3),205.)
            if not clay:
                uv=(s.m['UV'][f]*b[:,:,None]).sum(1); vc=(s.m['VC'][f]*b[:,:,None]).sum(1)/255
                for k in np.unique(s.m['M'][idx]):
                    q=s.m['M'][idx]==k; tex,col=s.m['mats'][k]
                    if tex is None: alb[q]=col
                    else:
                        h,w=tex.shape[:2]; u=uv[q]%1; alb[q]=tex[np.minimum(((1-u[:,1])*h).astype(int),h-1)%h,np.minimum((u[:,0]*w).astype(int),w-1)]*col/255
                alb=alb*vc
            L1=R@np.array([-.45,.6,.66]);L2=R@np.array([.8,.1,.4]);L1/=np.linalg.norm(L1);L2/=np.linalg.norm(L2)
            sh=.30+.72*np.clip(N@L1,0,1)+.22*np.clip(N@L2,0,1)
            if ao:
                rng=np.random.default_rng(0);occ=np.zeros(len(idx))
                for _ in range(ao):
                    r=rng.normal(size=N.shape);r/=np.linalg.norm(r,axis=1,keepdims=True);r=N+r*.98
                    p=loc+N*s.e*2e-3; hit=s.r.intersects_first(p,r); q=hit>=0
                    occ+=q
                sh=sh*(1-.55*occ/ao)
            h=(L1+v);h/=np.linalg.norm(h); sp=np.clip(N@h,0,1)**40*45*shine
            lin=alb if clay else 255*(np.clip(alb/255,0,1)**.85)
            img[ray]=np.clip(lin*sh[:,None]+sp[:,None],0,255)
        return Image.fromarray(img.reshape(n,n,3).astype(np.uint8)),depth.reshape(n,n),fid.reshape(n,n),half
def core(mask,r=.07):
    """bbox (x0,x1,y0,y1 px) of the front silhouette after removing thin parts (antennas, horns, straps)"""
    f=nd.binary_fill_holes(mask); ys,xs=np.where(f); H=np.ptp(ys)+1; k=max(2,int(H*r))
    yy,xx=np.mgrid[-k:k+1,-k:k+1]; P=np.pad(f,k+1); o=nd.binary_opening(P,yy**2+xx**2<=k*k)[k+1:-k-1,k+1:-k-1]
    l,n=nd.label(o)
    if n==0: o=f
    elif n>1: o=l==1+np.argmax(nd.sum(o,l,range(1,n+1)))
    if o.sum()<.6*f.sum() or n==0:   # split masks: bridge the gap first
        c=nd.binary_closing(P,yy**2+xx**2<=k*k); o=nd.binary_opening(c,yy**2+xx**2<=(k//2)**2)[k+1:-k-1,k+1:-k-1]
    ys,xs=np.where(o); return xs.min(),xs.max()+1,ys.min(),ys.max()+1
N=256; TS=np.linspace(.04,.96,24)
def topo(m):
    V,F=m['V'],m['F']; q=np.round(V*2e4).astype(np.int64); _,first,inv=np.unique(q,axis=0,return_index=True,return_inverse=True); inv=inv.ravel()
    f=inv[F]; ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2]); f=f[ok]; P=V[first]
    t=trimesh.Trimesh(P,f,process=False); e=np.sort(f[:,[0,1,1,2,2,0]].reshape(-1,2),1); ue,cnt=np.unique(e,axis=0,return_counts=True)
    L=np.linalg.norm(P[ue[:,0]]-P[ue[:,1]],axis=1); val=np.bincount(ue.ravel(),minlength=len(P)); val=val[val>0]
    a=t.triangles; l=np.linalg.norm(a-np.roll(a,1,1),axis=2); s=l.sum(1)/2; ar=np.maximum(t.area_faces,1e-14); asp=l.max(1)*s/(2*np.sqrt(3)*ar)
    ang=t.face_adjacency_angles; ed=t.face_adjacency_edges; el=np.linalg.norm(P[ed[:,0]]-P[ed[:,1]],axis=1); A=t.area
    comp=len(trimesh.graph.connected_components(t.face_adjacency,nodes=np.arange(len(f)),min_len=1)) if len(f)<2e6 else -1
    return dict(triangles=len(F),vertices_welded=len(P),components=int(comp),boundary_edge_pct=100*float((cnt==1).mean()),nonmanifold_edge_pct=100*float((cnt>2).mean()),watertight=bool((cnt==2).all()),
      euler=int(len(P)-len(ue)+len(f)),valence_mean=float(val.mean()),valence6_pct=100*float((val==6).mean()),tri_aspect_median=float(np.median(asp)),tri_aspect_p95=float(np.percentile(asp,95)),
      edge_len_cv=float(L.std()/L.mean()),edge_len_median_H=float(np.median(L)),area_H2=float(A),hard_edge_length_H=float(el[ang>np.radians(30)].sum()/np.sqrt(A)),hard_edge_pct=100*float((ang>np.radians(30)).mean()) if len(ang) else 0,
      materials=len(m['mats']),textured=any(x[0] is not None for x in m['mats']),texture_px=max([x[0].shape[0] for x in m['mats'] if x[0] is not None] or [0]))
def measure(m):
    r=Ray(m); o={}; c=np.zeros(3); h=.5*1.06*max(1,np.ptp(m['V'][:,0]),np.ptp(m['V'][:,2]),2*np.abs(m['V'][:,0]).max(),2*np.abs(m['V'][:,2]).max()); px=2*h/N
    D={k:r.view(*DIRS[k],n=N,half=h,ao=0,clay=True,centre=c)[1] for k in('front','back','left','right')}
    g=(np.arange(N)+.5)/N*2*h-h
    f=~np.isnan(D['front']); x0,x1,y0,y1=core(f); s=~np.isnan(D['left']); sx0,sx1,sy0,sy1=core(s)
    top=h-y0*px; bot=h-y1*px; H=top-bot; W=(x1-x0)*px
    # left view: camera at +X, picture right = -Z
    zf=h-sx0*px; zb=h-sx1*px; DD=zf-zb
    o.update(_top=float(top),_zf=float(zf),_zb=float(zb)); o.update(W_H=W/H,D_H=DD/H,D_W=DD/W,core_H_frac=H,full_W_H=float(np.ptp(m['V'][:,0])/H))
    cx=np.zeros_like(f); cx[y0:y1,x0:x1]=1; o['appendage_pct']=100*float((f&~cx).sum()/f.sum())
    filled=nd.binary_fill_holes(f); o['front_fill']=float((filled&cx).sum()/cx.sum()); o['through_hole_pct']=100*float((filled&~f).sum()/filled.sum())
    sym=f&f[:,::-1]; o['front_sym_iou']=float(sym.sum()/(f|f[:,::-1]).sum()); o['sym_err_pct']=100*float(m['sym'])
    rows=[int(np.clip(round((h-(top-t*H))/px),0,N-1)) for t in TS]
    w=np.array([ (lambda q:(np.abs(g[q]).max()) if len(q) else 0)(np.where(filled[i,x0:x1])[0]+x0) for i in rows])/H   # half width / H
    sf=nd.binary_fill_holes(s); fr=[];bk=[]
    for i in rows:
        q=np.where(sf[i])[0]; fr.append((h-(q.min()+.0)*px) if len(q) else np.nan); bk.append((h-(q.max()+1)*px) if len(q) else np.nan)
    # midline profile from the front depth map (median of the central 6% of the width)
    k=max(1,int(.03*W/px)); mid=N//2; dm=[]
    for i in rows:
        q=D['front'][i,mid-k:mid+k+1]; dm.append(np.nanmedian(q) if (~np.isnan(q)).any() else np.nan)
    dm=np.array(dm,float); ii=np.arange(len(TS)); good=~np.isnan(dm); dm=np.interp(ii,ii[good],dm[good]) if good.any() else np.zeros(len(TS))
    fr=np.array(fr);bk=np.array(bk); bk=np.interp(ii,ii[~np.isnan(bk)],bk[~np.isnan(bk)])
    ref=np.percentile(dm,90); zp=(dm-ref)/H; o['_w']=w.round(4).tolist(); o['_zmid']=zp.round(4).tolist(); o['_zback']=((bk-ref)/H).round(4).tolist()
    wm=w.max() or 1; o['widest_t']=float(TS[int(np.argmax(w))]); o['w_top_ratio']=float(np.interp(.1,TS,w)/wm); o['w_brow_ratio']=float(np.interp(.35,TS,w)/wm); o['w_jaw_ratio']=float(np.interp(.8,TS,w)/wm); o['w_chin_ratio']=float(np.interp(.95,TS,w)/wm)
    o['nose_t']=float(TS[int(np.argmax(dm))]); o['muzzle_proj']=float((dm[(TS>.5)&(TS<.95)].max()-np.interp(.42,TS,dm))/H); o['chin_setback']=float((dm.max()-np.interp(.94,TS,dm))/H); o['forehead_slope']=float((np.interp(.35,TS,dm)-np.interp(.08,TS,dm))/H)
    # surface: relief and facets from the front depth map
    d=D['front'].copy(); ok=~np.isnan(d); d0=np.where(ok,d,0); 
    def sm(s): return nd.gaussian_filter(d0,s)/np.maximum(nd.gaussian_filter(ok.astype(float),s),1e-3)
    inn=nd.binary_erosion(filled,iterations=max(2,int(.02*H/px)))&ok
    if inn.sum()>50:
        for nm,a in(('relief_1pct',.01),('relief_3pct',.03),('relief_8pct',.08)): o[nm]=100*float(np.sqrt(np.mean((d-sm(a*H/px))[inn]**2))/H)
        gy,gx=np.gradient(sm(.6),px); nrm=np.dstack([-gx,-gy,np.ones_like(gx)]); nrm/=np.linalg.norm(nrm,axis=2,keepdims=True); sh=2
        dots=np.minimum((nrm*np.roll(nrm,sh,0)).sum(2),(nrm*np.roll(nrm,sh,1)).sum(2)); an=np.degrees(np.arccos(np.clip(dots,-1,1))); o['crease_pct']=100*float((an[inn]>25).mean()); o['flat_pct']=100*float((an[inn]<3).mean())
    b=D['back']; bo=~np.isnan(b); 
    yy,xx=np.mgrid[:N,:N]; u=np.abs((xx-N/2)*px)/(W/2); v=np.abs((top+bot)/2-(h-yy*px))/(H/2); ce=bo&(u<.35)&(v<.45); ri=bo&(u>.62)&(u<1)&(v<.6)
    o['back_bulge']=float((np.median(b[ce])-np.median(b[ri]))/H) if ce.any() and ri.any() else -.1
    o['back_open_pct']=100*float(1-ce.sum()/max(1,((u<.35)&(v<.45)).sum()))
    # section exponent and lofted formula error on outer hits of the four views
    P=[]
    for kx,(yaw,_) in {k:DIRS[k] for k in D}.items():
        R=rot(yaw,0); yy,xx=np.where(~np.isnan(D[kx])); P.append(np.c_[g[xx],-g[yy],D[kx][yy,xx]]@R.T)
    P=np.vstack(P); rng=np.random.default_rng(0); P=P[rng.permutation(len(P))[:6000]]
    t=(top-P[:,1])/H; q=(t>.04)&(t<.96)&(np.abs(P[:,0])<W/2*1.02); P=P[q];t=t[q]
    full=o['back_bulge']>.0
    ws=np.interp(t,TS,w)*H; zfr=np.interp(t,TS,dm); zbk=np.interp(t,TS,bk)
    z0=(zfr+zbk)/2 if full else np.full(len(t),np.nan)
    def err(p,ret=False):
        n=p[0]
        if full: cz=z0+p[1]*H; dep=np.where(P[:,2]>=cz,np.maximum(zfr-cz,.02),np.maximum(cz-zbk,.02))
        else: cz=zbk; dep=np.maximum(zfr-zbk,.02)   # open mask: a half section that starts at the rim
        rho=((np.abs(P[:,0])/np.maximum(ws,.02))**n+(np.abs(P[:,2]-cz)/dep)**n+1e-9)**(1/n); e=(rho-1)*np.minimum(ws,dep)/H
        e=np.clip(e,-.25,.25); return e if (full or True) and not ret else e
    best=None
    for n0 in(2,3):
        z=least_squares(err,[n0,0. if full else .35],bounds=([1.2,-.3 if full else .08],[8,.3 if full else 1.2]),loss='soft_l1',f_scale=.03)
        if best is None or z.cost<best.cost: best=z
    o['section_n']=float(best.x[0]); o['section_p2']=float(best.x[1]); o['section_mode']='closed' if full else 'shell'; e=np.abs(err(best.x)); o['formula_err_median_pct']=100*float(np.median(e)); o['formula_err_p90_pct']=100*float(np.percentile(e,90))
    X=np.cos(np.pi*np.outer(TS,np.arange(8)))
    for nm,y in(('w',w),('zf',zp),('zb',(bk-ref)/H)):
        cf=np.linalg.lstsq(X,y,rcond=None)[0]; o['_c_'+nm]=cf.round(4).tolist(); o['fit_'+nm+'_rms_pct']=100*float(np.sqrt(np.mean((X@cf-y)**2)))
    o['_core']=[x0,x1,y0,y1]
    return o
def rotY(d):
    a=np.radians(d);return np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
def symfit(V,F,span=12):
    t=trimesh.Trimesh(V,F,process=False); np.random.seed(0)
    P=t.sample(6000); c=np.median(P,0); H=np.ptp(V[:,1]); best=None
    def cost(y,tx,P):
        Q=(P-c)@rotY(-y).T; Q[:,0]-=tx; R=Q*[-1,1,1]; d=cKDTree(Q).query(R,k=1)[0]; return np.minimum(d,.05*H).mean()/H
    S=P[:1500]
    for y in np.arange(-span,span+.1,3):
        w=(S-c)@rotY(-y).T; mid=(np.percentile(w[:,0],1)+np.percentile(w[:,0],99))/2
        for tx in mid+np.linspace(-.06,.06,5)*H:
            k=cost(y,tx,S)
            if best is None or k<best[0]: best=(k,y,tx)
    st=[1.5,.015*H]
    b=(cost(best[1],best[2],P[:4000]),best[1],best[2])
    for _ in range(7):
        for dy in(-1,0,1):
            for dx in(-1,0,1):
                k=cost(b[1]+dy*st[0],b[2]+dx*st[1],P[:4000])
                if k<b[0]: b=(k,b[1]+dy*st[0],b[2]+dx*st[1])
        st=[s/2 for s in st]
    return b,c
def pose(m, yaw=0, fit=True, height=1.0):
    """turn by yaw, find the mirror plane, centre and scale"""
    V=m['V'].astype(float)@rotY(-yaw).T; k,y,tx=9.,0.,0.
    if fit: (k,y,tx),c=symfit(V,m['F'])
    else: c=(V.min(0)+V.max(0))/2
    V=(V-c)@rotY(-y).T; V[:,0]-=tx; lo,hi=V.min(0),V.max(0); V[:,1:]-=((lo+hi)/2)[1:]; s=hi[1]-lo[1]
    if not fit: k=0.
    return dict(m,V=V/s*height,sym=k,yawfix=y,src_scale=s)
def silhouettes(m,n=192):
    r=Ray(m); h=max(np.abs(m['V']).max(),.55); return [r.view(y,0,n=n,half=h,ao=0,clay=True,centre=np.zeros(3))[1] for y in(0,90)]
def autopose(m,ref=None):
    """image-to-3D services return models turned by any multiple of 90 degrees: pick the turn that agrees best with the blockout"""
    if ref is None: return pose(m,0,True)
    best=None; h=.9
    def dep(q): r=Ray(q); return [r.view(y,0,n=128,half=h,ao=0,clay=True,centre=np.zeros(3))[1] for y in(0,90,180)]
    R=dep(ref)
    for y in(0,90,180,270):
        q=pose(m,y,False); Q=dep(q); s=0
        for a,b in zip(R,Q): u=~np.isnan(a);v=~np.isnan(b); o=u&v; s+=o.sum()/max(1,(u|v).sum())-(np.abs(a[o]-b[o]).mean() if o.any() else 1)
        if best is None or s>best[0]: best=(s,y)
    # centring on the mirror plane helps a slightly turned model and spoils a lopsided one, so keep whichever agrees better
    def score(q): return sum((o:=~np.isnan(a)&~np.isnan(b)).sum()/max(1,(~np.isnan(a)|~np.isnan(b)).sum()) for a,b in zip(R,dep(q)))
    q,f=pose(m,best[1],False),pose(m,best[1],True); q=f if score(f)>score(q)+.003 else q; q['turn']=best[1]; return q
