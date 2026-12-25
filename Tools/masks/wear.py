"""Make a mask into headwear for one head. python wear.py oakum|nerys|esc
Reads dyl's own files, fits them, adds arms and a strap that follow the head, checks the opening, writes /root/w/wear_<K>.pkl"""
import sys,json,math,random,pickle; sys.path.insert(0,'/root/w')
import bpy, numpy as np, mathutils as M
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter,maximum_filter,minimum_filter,distance_transform_edt
K=sys.argv[1]; HEAD='oakum' if K=='oakum' else 'nerys'
def verts(o,d=None):
    e=(o.evaluated_get(d) if d else o).data; a=np.empty(len(e.vertices)*3,'f'); e.vertices.foreach_get('co',a); return a.reshape(-1,3).astype(float)
def app(m,p): m=np.array(m); return p@m[:3,:3].T+m[:3,3]
from lib import SQUARE
# ---------- the head as a radius for every bearing and height
if HEAD=='oakum': bpy.ops.wm.open_mainfile(filepath='/root/w/Oakum_head_fit_bare.blend'); o=bpy.data.objects['Oakum_head']; d=bpy.context.evaluated_depsgraph_get(); V=app(o.evaluated_get(d).matrix_world,verts(o,d)); F=[tuple(p.vertices) for p in o.evaluated_get(d).data.polygons]; CY,Z0,Z1=-1.5,150,177
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='/root/w/Mara-Rigged.glb'); o=bpy.data.objects['Mesh_0']; d=bpy.context.evaluated_depsgraph_get(); V=app(o.evaluated_get(d).matrix_world,verts(o,d))*100; V=app(SQUARE,V) if K=='nerys' else V; F=[tuple(p.vertices) for p in o.evaluated_get(d).data.polygons]; CY,Z0,Z1=-2.5,141,168
T=BVHTree.FromPolygons([tuple(v) for v in V],F)
TH=np.radians(np.arange(-180,180,1.5)); ZZ=np.arange(Z0,Z1,.25); G=np.zeros((len(TH),len(ZZ)))
for i,t in enumerate(TH):
    r=M.Vector((math.sin(t),-math.cos(t),0))
    for j,z in enumerate(ZZ):
        h=T.ray_cast(M.Vector((0,CY,z))+r*30,-r,30); G[i,j]=30-h[3] if h[0] is not None else 0
COLLAR=None
if HEAD=='oakum':
    # his turned-up collar is part of the head's mesh and stands off his jaw up to the ear: below its edge take the skin inside it, and keep how much room there is
    top=lambda t: np.interp(abs(t),[.50,.75,1.0,1.3,1.7,2.0,2.5,3.15],[150,155.2,157.6,158.9,160.3,161.0,162.3,162.9]); COLLAR=np.full(G.shape,99.); G0_=G.copy()
    for i,t in enumerate(TH):
        r=M.Vector((math.sin(t),-math.cos(t),0))
        for j,z in enumerate(ZZ):
            if z>top(t): continue
            o_=M.Vector((0,CY,z)); hs=[]; at=2.5
            while at<20 and len(hs)<8:
                h=T.ray_cast(o_+r*at,r,30)
                if h[0] is None: break
                at+=h[3]+.002; hs.append((at,h[1].dot(r)))
            outw=[x for x,n in hs if n>0]
            nxt=[x for x,n in hs if outw and x>outw[0]+.05]
            if nxt: G[i,j]=outw[0]; COLLAR[i,j]=nxt[0]
def look(A,th,z):
    i=((th-TH[0])/math.radians(1.5))%len(TH); j=np.clip((z-Z0)/.25,0,len(ZZ)-1.001); a=np.floor(i).astype(int); b=np.floor(j).astype(int); u,v=i-a,j-b; a2=(a+1)%len(TH); a=a%len(TH)
    return (A[a,b]*(1-u)+A[a2,b]*u)*(1-v)+(A[a,b+1]*(1-u)+A[a2,b+1]*u)*v
def polar(p): return np.arctan2(p[...,0],-(p[...,1]-CY)),np.hypot(p[...,0],p[...,1]-CY)
def gap(p): t,r=polar(p); return np.where(p[...,2]<Z0,9,np.where(p[...,2]>Z1-.3,9,r-look(G,t,p[...,2])))
# ---------- dyl's mask, in cm, in the wearer's space
sc=bpy.context.scene
if K!='esc':
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps=60
    bpy.ops.import_scene.gltf(filepath='/root/w/Blacktide-v2.glb'); CLIP='Blacktide_Cycle'
else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps=60; bpy.ops.import_scene.gltf(filepath='/root/w/Mara-Escapement.glb'); CLIP='Escapement_Cycle'
s=bpy.context.scene
obs=[o for o in bpy.data.objects if o.type=='MESH' and o.name!='Mesh_0' and 'Icosphere' not in o.name and o.users_scene]

def tracks():
    for o in bpy.data.objects:
        yield o.animation_data
        if o.type=='MESH' and o.data.shape_keys: yield o.data.shape_keys.animation_data
def play(n):
    for a in filter(None,tracks()):
        a.action=None
        for t in a.nla_tracks: t.mute=t.name!=n
CL={'Retract':'Retract','Deploy':'Deploy','Cycle':CLIP}
play('Deploy'); LEN={k:round(max(t.strips[0].frame_end for a in filter(None,tracks()) for t in a.nla_tracks if t.name==n)) for k,n in CL.items()}
arm=next((o for o in bpy.data.objects if o.type=='ARMATURE'),None)
def headm(): return arm.matrix_world@arm.pose.bones['Head'].matrix if arm else M.Matrix()
s.frame_set(LEN['Deploy']); H0=headm()
def local(): q=H0@headm().inverted(); return {o.name:q@o.matrix_world for o in obs}
rest=local(); S=M.Matrix.Scale(100,4); SI=S.inverted()
parts={}
for o in obs:
    m=S@rest[o.name]; me=o.data; q=dict(co=app(m,verts(o)),faces=[tuple(p.vertices) for p in me.polygons],slot=[me.materials[p.material_index].name for p in me.polygons],pivot=np.array(m.to_translation()))
    if me.uv_layers: a=np.empty(len(me.loops)*2,'f'); me.uv_layers[0].data.foreach_get('uv',a); q['uv']=a.reshape(-1,2)
    a=np.empty(len(me.loops)*3,'f'); me.corner_normals.foreach_get('vector',a); n3=np.linalg.inv(np.array(m.to_3x3())).T; a=a.reshape(-1,3)@n3.T; q['n']=a/np.linalg.norm(a,axis=1)[:,None]
    if me.shape_keys:
        q['keys']={}
        for kb in me.shape_keys.key_blocks[1:]:
            a=np.empty(len(me.vertices)*3,'f'); kb.data.foreach_get('co',a); q['keys'][kb.name]=app(m,a.reshape(-1,3).astype(float))
    parts[o.name]=q
frames={}
for k,n in CL.items():
    play(n); L=[]
    for f in range(LEN[k]+1):
        s.frame_set(f); W=local(); L.append(({o.name:np.array(S@(W[o.name]@rest[o.name].inverted())@SI) for o in obs},{o.name:[b.value for b in o.data.shape_keys.key_blocks[1:]] for o in obs if o.data.shape_keys}))
    frames[k]=L
print('W',K,len(parts),LEN)
def move(q,fn):
    "bend a part through fn; normals follow by the local change of shape"
    e=1e-2; J=np.stack([(fn(q['co']+e*np.eye(3)[a])-fn(q['co']-e*np.eye(3)[a]))/(2*e) for a in range(3)],2); C=np.linalg.inv(J).transpose(0,2,1)
    li=np.concatenate([np.array(f) for f in q['faces']]); n=np.einsum('nij,nj->ni',C[li],q['n']); q['n']=n/np.linalg.norm(n,axis=1)[:,None]
    for k in q.get('keys',{}): q['keys'][k]=fn(q['keys'][k])
    q['co']=fn(q['co'])
def about(D,p,p2,slide=1.,extra=None):
    "same turn, about the moved pivot"
    l=D[:3,:3]@p+D[:3,3]-p; U_,_,W_=np.linalg.svd(D[:3,:3]); R=U_@W_; R=R if extra is None else extra@R; m=np.eye(4); m[:3,:3]=R; m[:3,3]=p2+l*slide-R@p2; return m
def rotv(v): return np.array(M.Matrix.Rotation(np.linalg.norm(v) or 0,3,M.Vector(v) if np.linalg.norm(v)>1e-9 else M.Vector((1,0,0))))
if K!='esc':
    sx,sy,sz,y,z=json.load(open(f'/root/w/fit_{"bare" if K=="oakum" else "nerys"}.json')); A=np.array([sx,sy,sz]); t0=np.array([0,y,z]); u=float(np.cbrt(sx*sy*sz)); hp={}
    for sd in 'LR':
        h=parts['Temple_'+sd]['pivot']; hp[sd]=(h,h*A+t0)
    gem=parts['Faceplate_L']
    def fit(p):
        out=p*A+t0
        for h,h2 in hp.values(): # the amber stones and their brass rings keep their round shape
            r=np.hypot(p[:,1]-h[1],p[:,2]-h[2]); w=np.where(np.sign(p[:,0])==np.sign(h[0]),np.clip((2.6-r)/1.3,0,1),0); w=(w*w*(3-2*w))[:,None]; q=h2+(p-h)*[sx,u,u]; out=out*(1-w)+q*w
        return out
    for n,q in parts.items():
        sd=n.split('_')[1]; h,h2=hp[sd]
        if 'Faceplate' in n: move(q,fit)
        else: move(q,lambda p: h2+(p-h)*u)
        q['pivot0'],q['pivot']=h,h2
    # ---- close fit: the shell follows her or his own cheeks and jaw, the leather touches the nose
    from scipy.spatial import ConvexHull
    allp=np.concatenate([parts['Faceplate_'+sd]['co'] for sd in 'LR']); h0=hp['L'][1]; ZL,ZH=(151.,166.5) if K=='oakum' else (143.6,156.)
    keep=lambda p: np.hypot(p[:,1]-h0[1],p[:,2]-h0[2])
    shell=allp[(keep(allp)>1.9)&~((allp[:,1]>h0[1])&(allp[:,2]>h0[2]-1.3))]; ta,ra=polar(shell); bn=np.radians(np.arange(0,93,3)); 
    lo_=np.array([shell[abs(abs(ta)-b)<.03][:,2].min() if (abs(abs(ta)-b)<.03).any() else np.nan for b in bn]); hi_=np.array([shell[abs(abs(ta)-b)<.03][:,2].max() if (abs(abs(ta)-b)<.03).any() else np.nan for b in bn]); okb=~np.isnan(lo_); lo_=gaussian_filter(np.interp(bn,bn[okb],lo_[okb]),.7,mode='nearest'); hi_=gaussian_filter(np.interp(bn,bn[okb],hi_[okb]),.7,mode='nearest')
    Gs=np.maximum(G,gaussian_filter(maximum_filter(G,(1,3)),(1,1),mode=('wrap','nearest'))); Gs[np.abs(TH)>np.radians(64)]=gaussian_filter(G,(1,1),mode=('wrap','nearest'))[np.abs(TH)>np.radians(64)]; jz=[]
    for b in bn:
        zz=np.arange(ZL-1,ZL+(8 if K=='oakum' else 6),.25); g=look(Gs,np.full(len(zz),b),zz); rm=g[zz>ZL+2].max(); ok=(g>rm-(1.2 if K=='oakum' else 3.6))&(zz>ZL); jz.append(zz[ok].min())
    new=np.where(bn<np.radians(47),np.maximum(lo_,np.array(jz)-.55),lo_); new=gaussian_filter(np.maximum.accumulate(new),2.6,mode='nearest'); top=hi_+.75*np.exp(-(bn/np.radians(10))**2)
    print('W bottom edge',new[::3].round(1),'was',lo_[::3].round(1),'jaw',np.array(jz)[::3].round(1))
    G2=gaussian_filter(G,(2.5,2.5),mode=('wrap','nearest'))
    # skin with the hollows between nose, lips and chin bridged over
    E=Gs.copy(); fr=np.abs(TH)<np.radians(100); fi=np.where(fr)[0]
    for j in range(len(ZZ)):
        x=np.stack([E[fi,j]*np.sin(TH[fi]),E[fi,j]*np.cos(TH[fi])],1); v=np.sort(ConvexHull(np.r_[x,[[0,-.5]]]).vertices); v=v[v<len(fi)]; X=x[v]; a=np.arctan2(X[:,0],X[:,1]); k=np.clip(np.searchsorted(a,TH[fi]),1,len(a)-1); p,q_=X[k-1],X[k]; d_=np.stack([np.sin(TH[fi]),np.cos(TH[fi])],1); e_=q_-p; E[fi,j]=np.maximum(E[fi,j],(p[:,0]*e_[:,1]-p[:,1]*e_[:,0])/(d_[:,0]*e_[:,1]-d_[:,1]*e_[:,0]))
    jj=np.where((ZZ>=ZL)&(ZZ<=ZH))[0]
    for i in fi:
        g=E[i,jj]; z=ZZ[jj]; v=np.sort(ConvexHull(np.r_[np.stack([z,g],1),[[z[0],-5],[z[-1],-5]]]).vertices); v=v[v<len(jj)]; E[i,jj]=np.maximum(g,np.interp(z,z[v],g[v]))
    E[:,:jj[0]]=E[:,jj[0]][:,None]; E=gaussian_filter(E,(3,3),mode=('wrap','nearest')); E=np.maximum(E,Gs)
    Rb=np.full(G.shape,np.nan); ii=np.round((ta-TH[0])/math.radians(1.5)).astype(int)%len(TH); jb=np.clip(np.round((shell[:,2]-Z0)/.25).astype(int),0,len(ZZ)-1); f_=np.full(G.shape,-1e9); np.maximum.at(f_,(ii,jb),ra); Rb=np.where(f_>0,f_,np.nan); nn=distance_transform_edt(np.isnan(Rb),return_distances=False,return_indices=True); Rb=gaussian_filter(Rb[tuple(nn)],(5,5),mode=('wrap','nearest'))
    ss=lambda x: (lambda y:y*y*(3-2*y))(np.clip(x,0,1))
    def hug(p):
        t,r=polar(p); at=np.abs(t); a0,a1,b0,b1=[np.interp(at,bn,q_) for q_ in(lo_,hi_,new,top)]; w=(p[:,2]-a0)/np.maximum(a1-a0,.5); z=np.where(w<0,p[:,2]-a0+b0,np.where(w>1,p[:,2]-a1+b1,b0+w*(b1-b0))); far=1-ss((at-np.radians(60))/np.radians(14)); z=p[:,2]+(z-p[:,2])*np.maximum(far,0)
        up,dn=b1-z,z-b0; e1=ss((up-.15)/1.9); skin,env=look(Gs,t,z),look(E,t,z); bk=ss((at-np.radians(42))/np.radians(26)); env=env*(1-bk)+(look(G2,t,z)-.1)*bk; base=(skin+.30)*(1-e1)+(env+.42)*e1; base=base-.12*(1-ss(dn/1.2))
        rel=r-look(Rb,t,p[:,2]); x=base+np.where(rel>.5,.5+.3*(rel-.5),rel)*.85-skin; c=.2; x=np.where(x<c,.045+(c-.045)*np.exp((x-c)/(c-.045)),x); r2=skin+x; a_=np.abs(t)*r2; a_=a_*(.5+.5*ss((a_-.12)/1.0)); t=np.sign(t)*a_/r2; return np.stack([r2*np.sin(t),CY-r2*np.cos(t),z],1)
    before=gap(shell)
    import bmesh
    def fine(q,L=.22):
        "split long edges, so large triangles bend with the fine ones over them"
        me=bpy.data.meshes.new('t'); keep_f=[i for i,x in enumerate(q['slot']) if not x.startswith('Seam')]; st=np.cumsum([0]+[len(f) for f in q['faces']]); li=np.concatenate([np.arange(st[i],st[i+1]) for i in keep_f]); me.from_pydata(q['co'].tolist(),[],[q['faces'][i] for i in keep_f]); me.uv_layers.new(name='u').data.foreach_set('uv',q['uv'][li].astype('f').ravel()); me.attributes.new('nn','FLOAT_VECTOR','CORNER').data.foreach_set('vector',q['n'][li].astype('f').ravel())
        b=bmesh.new(); b.from_mesh(me); bmesh.ops.triangulate(b,faces=b.faces[:])
        for k in range(5):
            e=[e for e in b.edges if e.calc_length()>L]
            if not e: break
            bmesh.ops.subdivide_edges(b,edges=e,cuts=1,use_grid_fill=False); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
        b.to_mesh(me); n0=len(q['faces']); q['co']=app(M.Matrix(),verts(type('x',(),dict(data=me))())); q['faces']=[tuple(p.vertices) for p in me.polygons]; q['slot']=[q['slot'][keep_f[0]]]*len(q['faces']); a=np.empty(len(me.loops)*2,'f'); me.uv_layers['u'].data.foreach_get('uv',a); q['uv']=a.reshape(-1,2); a=np.empty(len(me.loops)*3,'f'); me.attributes['nn'].data.foreach_get('vector',a); a=a.reshape(-1,3); q['n']=a/np.maximum(np.linalg.norm(a,axis=1),1e-6)[:,None]; print('W finer mesh',n0,'->',len(q['faces']),'longest edge',round(max(e.calc_length() for e in b.edges),2))
    for sd in 'LR':
        h2=hp[sd][1]; b0_=h2.copy(); t_,r_=polar(h2[None]); q=parts['Faceplate_'+sd]; bez=q['co'][keep(q['co'])<1.75]; inner=np.percentile(gap(bez),4); dr=.12-inner-.38; rr=r_+dr; n2=np.array([rr[0]*math.sin(t_[0]),CY-rr[0]*math.cos(t_[0]),h2[2]]); sh=n2-h2; print('W hinge',sd,'moves in',round(-dr,2))
        fine(q)
        def f2(p,sh=sh): w=ss((keep(p)-1.72)/.75)[:,None]; v=hug(p)*w+(p+sh)*(1-w); t,r=polar(v); fl=look(Gs,t,v[:,2]); x=r-fl; x=np.where(x<.3,.05+.25*np.exp((x-.3)/.25),x); r2=np.where(np.abs(t)<np.radians(88),fl+x,r); return np.stack([r2*np.sin(t),CY-r2*np.cos(t),v[:,2]],1)
        move(q,f2); q['pivot']=n2
        for n,o_ in parts.items():
            if n.split('_')[1]==sd and 'Faceplate' not in n: o_['co']=o_['co']+sh; o_['pivot']=n2
        hp[sd]=(hp[sd][0],n2)
    q_=np.concatenate([parts['Faceplate_'+sd]['co'] for sd in 'LR']); g_=gap(q_); b_=q_[g_<0]; print('W inside skin',len(b_),b_[:6].round(1).tolist(),g_[g_<0][:6].round(2))
    aft=np.concatenate([parts['Faceplate_'+sd]['co'] for sd in 'LR']); aft=aft[(keep(aft)>2.5)&~((aft[:,1]>h0[1]))]; print('W gap mask to skin: before mean %.2f max %.2f, now min %.2f mean %.2f p99 %.2f'%(before.mean(),before.max(),gap(aft).min(),gap(aft).mean(),np.percentile(gap(aft),99)))
    # how the halves fold: hill climb over a small extra turn and the slide outwards
    pl={sd:parts['Faceplate_'+sd]['co'][::61] for sd in 'LR'}; FR=frames['Retract']; idx=np.linspace(0,len(FR)-1,12).astype(int); full=2*math.acos(min(1,abs(M.Matrix(FR[-1][0]['Faceplate_L'][:3,:3].tolist()).to_quaternion().w)))
    def prog(D): w=2*math.acos(min(1,abs(M.Matrix(D[:3,:3].tolist()).normalized().to_quaternion().w)))/full; w=min(1,w); return w*w*(3-2*w)
    def turn(D,sd,e,k): 
        w=prog(D); v=np.array(e[:3])*w*(1 if sd=='L' else np.array([1,-1,-1])); h,h2=hp[sd]; return about(D,h,h2,k,rotv(v))
    def score(e,full=False):
        bad=0;out=0;lo=9
        for sd in 'LR':
            for i in idx[1:]:
                m=turn(FR[i][0]['Faceplate_'+sd],sd,e,e[3]); g=gap(app(m,pl[sd])); lo=min(lo,g.min()); bad+=np.clip(.12-g,0,None).max()+4*np.clip(.12-g,0,None).mean()
            out+=abs(app(m,pl[sd])[:,0]).max()-abs(hp[sd][1][0])+.6*abs(app(m,pl[sd])[:,0]).mean()-.6*abs(hp[sd][1][0])
        c=6*bad+out+.4*np.abs(e[:3]).sum()+.5*max(0,e[3]-1); return (c,lo,bad,abs(app(m,pl['R'])[:,0]).max()) if full else c
    random.seed(2); e=[0,0,0,1.]; c=score(e); print('W open before',np.round(score(e,True),2)); st=.2
    for i in range(0):
        n=[a+random.gauss(0,st) for a in e]; n[3]=min(max(n[3],.4),1.8); cn=score(n)
        if cn<c: e,c=n,cn; st=min(st*1.2,.4)
        else: st=max(.01,st*.985)
    print('W open after',np.round(score(e,True),2),'turn deg',np.round(np.degrees(e[:3]),1),'slide',round(e[3],2))
    for k,L in frames.items():
        for D,_ in L:
            for n in D:
                sd=n.split('_')[1]; h,h2=hp[sd]; D[n]=turn(D[n],sd,e,e[3]) if 'Faceplate' in n else about(D[n],h,h2,e[3])
    ends={sd:hp[sd][1] for sd in 'LR'}
else:
    # pull the frame in until it rests on her: a smooth inward shift for every bearing and height
    # the arms rise over the top of the ear, as the arms of spectacles do
    def lift(p): w=np.clip((p[...,1]+4.6)/4.6,0,1); q=p.copy(); q[...,2]+=2.0*w*w*(3-2*w); return q
    for n,q in parts.items():
        q['pivot00']=q['pivot'].copy()
        if any(w in n for w in('Orbital','Shutter','Carrier')): move(q,lift)
        else:
            c=q['co'].mean(0); dz=lift(c)-c; q['co']=q['co']+dz; q['pivot']=q['pivot']+dz
            if any(w in n for w in('Drive','spring','Transfer','Caps','Crank')): q['co'][:,1]=c[1]+(q['co'][:,1]-c[1])*.939   # true round wheels (the file has them 6% flat)
    C=np.full(G.shape,np.nan)
    for n,q in parts.items():
        if any(w in n for w in('Orbital','Shutter','Carrier')):
            p=q['co']; t,_=polar(p); g=gap(p); want=.12 if 'Orbital' in n else .10 if 'Carrier' in n else .45; i=np.round((t-TH[0])/math.radians(1.5)).astype(int)%len(TH); j=np.clip(np.round((p[:,2]-Z0)/.25).astype(int),0,len(ZZ)-1)
            for a,b,v in zip(i,j,g-want):
                if v>-1 and not C[a,b]<=v: C[a,b]=v
    ok=~np.isnan(C); near=distance_transform_edt(~ok,return_distances=False,return_indices=True); C=C[tuple(near)]
    C=gaussian_filter(minimum_filter(C,(5,5)),(3,3)); C=np.clip(C,-.3,1.6); print('W inward shift cm: at the nose %.2f, eye corner %.2f, above the ear %.2f'%(look(C,np.array([0.]),np.array([154.]))[0],look(C,np.array([.9]),np.array([154.5]))[0],look(C,np.array([1.7]),np.array([156.]))[0]))
    before={n:gap(q['co']).copy() for n,q in parts.items()}
    def pull(p): t,r=polar(p); r2=r-look(C,t,np.clip(p[:,2],Z0,Z1-.5)); return np.stack([r2*np.sin(t),CY-r2*np.cos(t),p[:,2]],1)
    for n,q in parts.items():
        q['pivot0']=q['pivot'].copy()
        q['pivot1']=q['pivot00']
        if any(w in n for w in('Orbital','Shutter','Carrier')): move(q,pull); q['pivot']=pull(q['pivot'][None])[0] if 'Shutter' in n else q['pivot0']
        else: sh=None
    for sd in 'LR':  # the clockwork moves with its plate, undistorted
        p=parts[sd+'_Fan_Drive_28T']['pivot0']; sh=pull(p[None])[0]-p
        for n,q in parts.items():
            if n.startswith(sd+'_') and not any(w in n for w in('Orbital','Shutter','Carrier')):
                q['co']=q['co']+sh; q['pivot']=q['pivot0']+sh
    for n in ('L_Orbital_Frame','R_Orbital_Frame','L_Temple_Carrier','R_Temple_Carrier','L_Shutter_01','L_Shutter_04'):
        g=gap(parts[n]['co']); print('W gap',n,'was min %.2f median %.2f'%(before[n].min(),np.median(before[n])),'now min %.2f median %.2f'%(g.min(),np.median(g)))
    for L in frames.values():
        for D,_ in L:
            for n in D: D[n]=about(D[n],parts[n]['pivot1'],parts[n]['pivot'])
    ends={}
    for sd in 'LR': p=parts[sd+'_Temple_Carrier']['co']; b=p[p[:,1]>p[:,1].max()-.6]; ends[sd]=b.mean(0); print('W arm end',sd,ends[sd].round(2))
pickle.dump(dict(K=K,parts=parts,frames=frames,ends=ends,G=G,TH=TH,ZZ=ZZ,CY=CY,Z0=Z0,Z1=Z1,head=(V,F),collar=COLLAR),open(f'/root/w/wear_{K}.pkl','wb'))
