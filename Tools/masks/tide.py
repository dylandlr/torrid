"""Blacktide's new opening: each half becomes N thin plates that slide back over one another along the cheek
and settle as one slim crescent round the hinge, in front of and under the ear. python tide.py oakum|nerys  -> /root/w/tide_K.pkl"""
import sys,pickle,numpy as np
from scipy.ndimage import gaussian_filter,maximum_filter,minimum_filter,distance_transform_edt
K=sys.argv[1]; P=pickle.load(open(f'/root/w/wear_{K}.pkl','rb')); G,TH,ZZ,CY,Z0=[P[k] for k in('G','TH','ZZ','CY','Z0')]; N,KEYS=5,12; dth=np.radians(1.5); T_=.11; STEP=.15
rng=len(TH)//2
half=G.copy(); half=np.maximum(gaussian_filter(maximum_filter(half,(3,3)),(2,2),mode=('wrap','nearest')),0) # smooth skin, never inside it
def idx(th,z): return (th-TH[0])/dth, np.clip((z-Z0)/.25,0,len(ZZ)-1.001)
def look(A,th,z):
    i,j=idx(th,z); a=np.floor(i).astype(int); b=np.floor(j).astype(int); u,v=i-a,j-b; a2=(a+1)%len(TH); a=a%len(TH)
    return (A[a,b]*(1-u)+A[a2,b]*u)*(1-v)+(A[a,b+1]*(1-u)+A[a2,b+1]*u)*v
def smooth(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def field(th,z,val,op=np.fmax):
    i,j=idx(th,z); F=np.full(G.shape,np.nan); i=np.round(i).astype(int)%len(TH); j=np.round(j).astype(int); f=np.full(G.shape,-1e9 if op is np.fmax else 1e9)
    (np.maximum if op is np.fmax else np.minimum).at(f,(i,j),val); return np.where(abs(f)>1e8,np.nan,f)
def fill(F): n=distance_transform_edt(np.isnan(F),return_distances=False,return_indices=True); return F[tuple(n)]
def cut(S,seg,f):
    "split a triangle soup (t,3,8) where the field f (t,3) changes sign -> negative side, positive side, cut segments"
    neg=[S[(f<=0).all(1)]]; pos=[S[(f>0).all(1)]]; m=~((f<=0).all(1)|(f>0).all(1)); A,g=S[m],f[m]; seg=[]
    for k in range(3):   # corner k alone on its side
        a,b,c=k,(k+1)%3,(k+2)%3; s=(g[:,a]>0)!=(g[:,b]>0); s&=(g[:,a]>0)!=(g[:,c]>0); X,h=A[s],g[s]
        if not len(X): continue
        ab=X[:,a]+(X[:,b]-X[:,a])*(h[:,a]/(h[:,a]-h[:,b]))[:,None]; ac=X[:,a]+(X[:,c]-X[:,a])*(h[:,a]/(h[:,a]-h[:,c]))[:,None]
        one=np.stack([X[:,a],ab,ac],1); two=np.concatenate([np.stack([ab,X[:,b],X[:,c]],1),np.stack([ab,X[:,c],ac],1)]); up=h[:,a]>0; u2=np.concatenate([up,up])
        pos+=[one[up],two[~u2]]; neg+=[one[~up],two[u2]]; seg.append(np.stack([ab,ac],1))
    return np.concatenate(neg),np.concatenate(pos),np.concatenate(seg) if seg else np.zeros((0,2,8))
out={}; info=[]
for sd,sg in(('L',1),('R',-1)):
    q=P['parts']['Faceplate_'+sd]; hy,hz=P['parts']['Faceplate_'+sd]['pivot'][1:]; sl=np.array(q['slot']); tri=[];lo=0;ms=[]
    co,nn,uv=q['co'],q['n'],q['uv']
    for f,s in zip(q['faces'],q['slot']):
        for k in range(1,len(f)-1): tri.append([(f[0],lo),(f[k],lo+k),(f[k+1],lo+k+1)]); ms.append(s.startswith('Seam'))
        lo+=len(f)
    tri=np.array(tri)[~np.array(ms)]; S=np.concatenate([co[tri[:,:,0]],nn[tri[:,:,1]],uv[tri[:,:,1]]],2); S[:,:,0]*=sg; S[:,:,3]*=sg; S=S if sg>0 else S[:,::-1].copy()
    th=lambda X: np.arctan2(X[...,0],-(X[...,1]-CY))
    # the hinge, its amber and the leather tab behind it stay where they are
    def hold(X): y,z=X[...,1],X[...,2]; c=np.hypot(y-hy,z-hz)-1.72; return c
    S=S[~((S[...,1]>hy+.6)&(S[...,2]>hz-1.3)&(np.hypot(S[...,1]-hy,S[...,2]-hz)>1.72)).all(1)]; body_neg,body,s0=cut(S,None,hold(S)); anchor=body_neg
    # u runs from the middle seam (0) to the back edge (1) at every height
    b=th(body); z=body[...,2]; bins=np.arange(z.min(),z.max()+.3,.3); back=np.array([b[(z>=a)&(z<a+.3)].max() if ((z>=a)&(z<a+.3)).any() else np.nan for a in bins]); ok=~np.isnan(back); zb=bins[ok]+.15; back=back[ok]
    top=zb>hz-1.2; back[top]=np.minimum(back[top],np.arctan2(7,-(hy-1.7-CY))); back=np.maximum.accumulate(back); back=gaussian_filter(back,1.5); back=np.maximum(back,.10)
    U=lambda X: th(X)/np.interp(X[...,2],zb,back)
    edges=np.linspace(0,1,N+1); edges=edges**.92; rest=body; plates=[]; segs=[]
    for i in range(1,N): a,rest,s=cut(rest,None,U(rest)-edges[i]); plates.append(a); segs.append(s)
    plates.append(rest); segs=[np.zeros((0,2,8))]+segs
    r=np.hypot(body[...,0],body[...,1]-CY); R0=gaussian_filter(fill(field(th(body).ravel(),z.ravel(),r.ravel())),1.2)   # the mask's own outer surface
    # crescent round the hinge, drawn in side view, laid on the smooth skin
    ear=(hy+2.45,hz-.75); RI=4.3; WID=1.45; tab_t=np.radians(np.arange(20,150,1.5))
    def side(y,zz):
        "bearing at which the skin (plus a little) has this y"
        R=look(half,tab_t[None,:],np.repeat(zz[:,None],len(tab_t),1))+.4; Y=np.maximum.accumulate(CY-R*np.cos(tab_t)[None],1); o=np.empty(len(y)); k=(Y<y[:,None]).sum(1).clip(1,len(tab_t)-1); ii=np.arange(len(y)); y0,y1=Y[ii,k-1],Y[ii,k]; return tab_t[k-1]+dth*np.clip((y-y0)/np.maximum(y1-y0,1e-6),0,1)
    st=[]
    zlo,zhi=body[...,2].min(),None
    for i,A in enumerate(plates):
        # brass edge: a wall down the cut and a fine raised line on the front edge
        extra=[]; 
        for s,lead in((segs[i],True),(segs[i+1] if i+1<N else segs[0],False)):
            if len(s)==0: continue
            rad=np.stack([np.sin(th(s)),-np.cos(th(s)),0*th(s)],-1); on=((s[...,3:6]*rad).sum(-1)>.25).all(1)&((R0_:=look(R0,th(s),s[...,2]))-np.hypot(s[...,0],s[...,1]-CY)<.25).all(1); s,rad=s[on],rad[on]
            tng=np.stack([np.cos(th(s)),np.sin(th(s)),0*th(s)],-1)*(1 if lead else -1); w=[s[...,:3]-rad*.14,s[...,:3]-rad*.004]
            nr=[-tng,rad*.7-tng*.7,rad*.7+tng*.7,tng]
            for k in range(len(w)-1):
                a0,a1,b0,b1=w[k][:,0],w[k][:,1],w[k+1][:,0],w[k+1][:,1]; n=nr[k] if k else -tng; z2=np.zeros((len(s),2)); mk=lambda p,e: np.concatenate([p,n[:,e],z2],1); extra+=[np.stack([mk(a0,0),mk(a1,1),mk(b1,1)],1),np.stack([mk(a0,0),mk(b1,1),mk(b0,0)],1)]
        E=np.concatenate(extra) if extra else np.zeros((0,3,8)); X=np.concatenate([A,E]); slot=['Blacktide | Weathered steel, leather and amber']*len(A)+['Strap brass']*len(E)
        key=np.round(X[...,:3].reshape(-1,3)*2e3).astype(np.int64); _,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); V=X[...,:3].reshape(-1,3)[first]; F=inv.reshape(-1,3); good=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])
        F=F[good]; X=X[good]; slot=[s for s,g in zip(slot,good) if g]
        # wind every triangle to agree with its stored normal
        fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); wall=np.array([x=='Strap brass' for x in slot]); bad=(fn*X[...,3:6].sum(1)).sum(1)<=0; un=fn/np.maximum(np.linalg.norm(fn,axis=1),1e-12)[:,None]; X[bad&~wall,:,3:6]=un[bad&~wall][:,None]; fl=bad&wall; F[fl]=F[fl][:,::-1]; X[fl]=X[fl][:,::-1]
        t0,z0,r0=th(V),V[:,2],np.hypot(V[:,0],V[:,1]-CY); u=np.clip(U(V),0,1.05); a=np.clip((u-edges[i])/(edges[i+1]-edges[i]),-.05,1.05)
        # height along the plate: bottom 0, top 1, measured column by column
        cb=np.clip((a*8).astype(int),0,7); lohi=np.array([[z0[cb==c].min(),z0[cb==c].max()] if (cb==c).any() else [np.nan]*2 for c in range(8)]); x8=(np.arange(8)+.5)/8; okc=~np.isnan(lohi[:,0]); lz,hzz=np.interp(a,x8[okc],lohi[okc,0]),np.interp(a,x8[okc],lohi[okc,1]); p=(z0-lz)/(hzz-lz)
        prof=.16+.84*np.sin(np.pi*np.clip(.05+.86*p,0,1))**.75; ang=np.radians(-122+143*p); Rr=RI+(N-1-0)*0+STEP*i*prof+WID*prof*(1-a); ye=ear[0]-Rr*np.cos(ang); ze=ear[1]+Rr*np.sin(ang); t1=side(ye,ze)
        dep=np.clip(look(R0,t0,z0)-r0,-.12,None); thin=np.where(dep>0,T_*(1-np.exp(-dep/T_)),dep*.25)
        st.append(dict(a=a,p=p,u=u,lz=lz,hz=hzz,V=V,F=F,X=X,slot=slot,t0=t0,z0=z0,r0=r0,t1=t1,z1=ze,dep=dep,thin=thin,c=(edges[i]+edges[i+1])/2,k=N-1-i))
    al=np.concatenate([np.stack([s['u'],s['z0']],1) for s in st]); UB=np.arange(.0,1.001,.05); LO,HI=[gaussian_filter(np.array([fn(al[abs(al[:,0]-x)<.04,1]) for x in UB]),.8) for fn in(np.min,np.max)]
    for s in st: s['p']=np.clip((s['z0']-np.interp(s['u'],UB,LO))/(np.interp(s['u'],UB,HI)-np.interp(s['u'],UB,LO)),-.02,1.02)
    # move them: the front plate first, each one picked up as the plate before it arrives
    keys=[[] for _ in st]; low=9; tight=9
    for n in range(1,KEYS+1):
        g=n/KEYS; F0=None
        for i in range(N-1,-1,-1):
            s=st[i]; m=smooth(g/.62)                                  # first the plates slide back along the mask's own shape
            du=max(0.,m*(1-edges[N-1])*0+m*(st[-1]['c']-st[0]['c'])-(s['c']-st[0]['c'])); w=min(1.,du*6); f=smooth(w); u2=s['u']+du
            if i<N-1: u2=np.where(w>0,(edges[i]+du)+s['a']*((edges[i+1]-edges[i])*(1-f)+(1-edges[N-1])*f)-f*STEP*.12*(N-1-i)*0,u2)
            u2=np.minimum(u2,np.maximum(1.0,s['u'])); lo_,hi_=np.interp(u2,UB,LO),np.interp(u2,UB,HI); lo0,hi0=np.interp(s['u'],UB,LO),np.interp(s['u'],UB,HI)
            zz=s['z0']+f*(lo_+s['p']*(hi_-lo_)-(lo0+s['p']*(hi0-lo0))); t=s['t0']+f*(u2*np.interp(zz,zb,back)-s['u']*np.interp(s['z0'],zb,back))
            e=smooth((g-.40)/.60); t=t*(1-e)+s['t1']*e; zz=zz*(1-e)+s['z1']*e   # then the whole stack draws up round the hinge
            r_open=look(half,s['t1'],s['z1'])+.10+T_+s['k']*(T_+.05); w=max(w,e); f=max(f,smooth(e*3))
            top0=s['r0']+np.maximum(s['dep'],0); on=top0*(1-f)+f*np.maximum(look(R0,t,zz)+.02,look(half,t,zz)+.2); topr=on*(1-e)+r_open*e; r=topr-(s['dep']*(1-f)+s['thin']*f)
            if w>0:
                base=look(half,t,zz)+.10; flo=base if F0 is None else np.maximum(base,look(F0,t,zz)+.045)
                need=fill(field(t,zz,flo-r)); need=gaussian_filter(maximum_filter(need,(3,5)),(1.5,2)); r=r+np.maximum(look(need,t,zz),0)*f*(1-smooth((e-.55)/.45))
            if w>0:
                r=np.maximum(r,look(G,t,zz)+.05)
                y=CY-r*np.cos(t); dy,dz=y-hy,zz-hz; q_=np.hypot(dy,dz); near=(q_<2.1)&(t>.6); q2=np.where(near,1.74+.36*(q_/2.1)**2,q_)/np.maximum(q_,1e-3); flip=np.where(near&(dy>-.2),-1.,1.)   # go round the hinge, never over it
                y2=hy+dy*q2; zz=hz+dz*q2; t=np.where(near,np.arccos(np.clip((CY-y2)/r,-1,1)),t)
                r=np.maximum(r,look(G,t,zz)+.05)
            C=np.stack([r*np.sin(t),CY-r*np.cos(t),zz],1); keys[i].append(C); low=min(low,(r-look(G,t,zz)).min())
            top=field(t,zz,r); near=distance_transform_edt(np.isnan(top)); top=np.where(near<=2.5,fill(top),0); F0=top if F0 is None else np.maximum(F0,top)
    s_=np.array([sg,1,1.])
    for i,s in enumerate(st):
        F=s['F'] if sg>0 else s['F'][:,::-1]; X=s['X'] if sg>0 else s['X'][:,::-1]
        out[f'Plate_{sd}_{i+1}']=dict(co=s['V']*s_,faces=F,slot=s['slot'],n=(X[...,3:6]*s_).reshape(-1,3),uv=X[...,6:].reshape(-1,2),keys={f'Slide_{n+1:02d}':c*s_ for n,c in enumerate(keys[i])},pivot=q['pivot'],pivot0=q['pivot0'])
    A=anchor; key=np.round(A[...,:3].reshape(-1,3)*2e3).astype(np.int64); _,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); V=A[...,:3].reshape(-1,3)[first]; F=inv.reshape(-1,3); good=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); F,A=F[good],A[good]
    F,A=(F,A) if sg>0 else (F[:,::-1],A[:,::-1]); out['Anchor_'+sd]=dict(co=V*s_,faces=F,slot=['Blacktide | Weathered steel, leather and amber']*len(F),n=(A[...,3:6]*s_).reshape(-1,3),uv=A[...,6:].reshape(-1,2),pivot=q['pivot'],pivot0=q['pivot0'])
    e=np.concatenate([k[-1] for k in keys]); print('W',sd,'plates',[len(s['F']) for s in st],'anchor',len(F),'open: widest x %.2f'%e[:,0].max(),'y %.1f..%.1f z %.1f..%.1f'%(e[:,1].min(),e[:,1].max(),e[:,2].min(),e[:,2].max()),'closest to skin over the whole slide %.2f'%low)
# clips: how far open the maker's own clips are, played on the new plates
fr={}
for k,L in P['frames'].items():
    a=np.array([np.arccos(np.clip((np.trace(D['Faceplate_L'][:3,:3])-1)/2,-1,1)) for D,_ in L]); a=np.clip(a/a.max(),0,1); fr[k]=[]
    if k!='Cycle': x=np.linspace(0,1,len(L)); a=smooth(np.clip((x-.12)/.80,0,1)); a=a if k=='Retract' else a[::-1]
    for (D,_),v in zip(L,a):
        x=v*KEYS; w=[max(0.,1-abs(x-n)) for n in range(1,KEYS+1)]; D={n:np.eye(4) for n in D if 'Faceplate' not in n}; D.update({n:np.eye(4) for n in out}); fr[k].append((D,{n:w for n in out if 'keys' in out[n]}))
P['parts']={**{n:q for n,q in P['parts'].items() if 'Faceplate' not in n},**out}; P['frames']=fr; pickle.dump(P,open(f'/root/w/tide_{K}.pkl','wb'))
