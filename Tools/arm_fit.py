"""Build SK_CuffsArm: the strapped sleeve run on over the elbow, a bare arm inside it, and bones for the cloth.

    TORRID_CUFFS=<SK_Rigger_Cuffs.fbx> TORRID_SLEEVES=<SK_Rigger_Sleeves.fbx> python3 Tools/arm_fit.py

Starts from Bracer.blend and its three T_Bracer pictures in Art/Cuffs/Bracer (SK_CuffsBracer). The first-person cuff was
once cut from the outside sleeve, and the two still share their UVs, so the missing cloth is laid back by UV and joined at the
cut. The sleeve's shape, its rings and its bones come from SleeveCloth.h, so the mesh and the solver cannot drift apart.
Writes SK_CuffsArm.fbx, Arm.blend and Arm.json to Art/Cuffs/Arm. Needs bpy, NumPy, SciPy and a C++ compiler. See Docs/SleeveCloth.md.
"""
import sys,math,hashlib,json,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,numpy as np
from scipy.spatial import cKDTree
from mathutils import Vector
from sleeve_cloth import Sleeve,arm_of,RN,AN,CUFF,RS,FIRM,NAMES,L
from wrist_shape import fuller
R0=Path(__file__).resolve().parents[1];ART=R0/'Art/Cuffs/Bracer';OUT=R0/'Art/Cuffs/Arm';OUT.mkdir(parents=True,exist_ok=True)
SOURCES=dict(TORRID_CUFFS='dc81a68d62f0a0f95fb1ccdead9d4a4761185a1913076798dfb03db03e8675c6',TORRID_SLEEVES='c5807e3b9b9a19d383d8e97582f141ca7221650efed083ab4f6c9b42d80e37ca')
for k,h in SOURCES.items():assert hashlib.sha256(Path(os.environ[k]).read_bytes()).hexdigest()==h,k+' is not the sleeve this was made for'
def source(key):
    """Points in centimetres, then UV, point and material of every corner."""
    before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=os.environ[key]);o=next(x for x in set(bpy.data.objects)-before if x.type=='MESH');me=o.data
    v=np.array([o.matrix_world@p.co for p in me.vertices])*100;uv=np.array([l.vector[:] for l in me.uv_layers[0].uv]);lv=np.array([l.vertex_index for l in me.loops]);ml=np.zeros(len(lv),int)
    for p in me.polygons:ml[list(p.loop_indices)]=p.material_index
    return v,uv,lv,ml
bpy.ops.wm.read_factory_settings(use_empty=True)
A0,A1,A2,A3=source('TORRID_CUFFS');B0,B1,B2,B3=source('TORRID_SLEEVES')
bpy.ops.wm.open_mainfile(filepath=str(ART/'Bracer.blend'),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Armature'];br=bpy.data.objects['SK_CuffsBracer'];th=bpy.data.objects['SK_Thenar']
rig.data.pose_position='REST'
# Bracer.blend holds the hand as it was before its wrist was made fuller
hand=np.array([v.co for v in th.data.vertices]);deep=np.ptp(hand[(hand[:,0]>0)&(abs(hand[:,1]-31)<.3)][:,2]);assert deep<4.6,deep
if deep<3.9:th.data.vertices.foreach_set('co',fuller(hand).astype(np.float32).ravel());th.data.update();th.data.normals_split_custom_set_from_vertices([v.normal[:] for v in th.data.vertices]) if th.data.has_custom_normals else None
S={sd:Sleeve(arm_of([rig.data.bones[n+'.'+sd].matrix_local for n in NAMES]),sd=='R') for sd in 'RL'}
sg={'R':1,'L':-1};elbowY=rig.data.bones['lowerarm.R'].head_local.y;arc=L.from_joint(S['R'].h,0.)
me=br.data;V=np.array([v.co for v in me.vertices]);F=[tuple(p.vertices) for p in me.polygons];FM=[p.material_index for p in me.polygons]
UV=np.array([l.vector[:] for l in me.uv_layers[0].uv]);N0=np.array([c.vector[:] for c in me.corner_normals])
gn={g.index:g.name for g in br.vertex_groups};W=[{gn[g.group]:g.weight for g in v.groups if g.weight>0} for v in me.vertices]
nA=len(A0)
# ---- the rest of the full sleeve, laid in line with the forearm and joined at the cut ----
d,j=cKDTree(A1).query(B1);b2a=np.full(len(B0),-1);hit=d<1e-6
Bx=np.zeros_like(B0)
for s in(1,-1):
    k=hit&(B0[B2][:,0]*s>0)&(A0[A2[j]][:,0]*s>0);X=np.c_[B0[B2[k]],np.ones(k.sum())];M,*_=np.linalg.lstsq(X,A0[A2[j[k]]],rcond=None);m=B0[:,0]*s>0;Bx[m]=np.c_[B0[m],np.ones(m.sum())]@M
near=hit&(np.linalg.norm(Bx[B2]-A0[A2[j]],axis=1)<1.3);b2a[B2[near]]=A2[j[near]]
have={frozenset(f) for f in A2.reshape(-1,3)}
new=[]
for i,f in enumerate(B2.reshape(-1,3)):
    if B3[3*i]!=0:continue
    t=[b2a[v] for v in f]
    if min(t)>=0 and frozenset(t) in have:continue
    if Bx[f][:,1].mean()>6:continue
    new.append(i)
used=np.unique(B2.reshape(-1,3)[new]);seam=np.array([v for v in used if b2a[v]>=0]);print('upper sleeve faces',len(new),'verts',len(used),'joined at',len(seam),'seam gap before',np.linalg.norm(Bx[seam]-V[b2a[seam]],axis=1).max().round(2))
free=np.array([v for v in used if b2a[v]<0])
for s in(1,-1):
    q=seam[Bx[seam][:,0]*s>0];f=free[Bx[free][:,0]*s>0];dd,jj=cKDTree(Bx[q]).query(Bx[f],k=6);w=1/(dd+.05);w/=w.sum(1,keepdims=True)
    Bx[f]+=((V[b2a[q]]-Bx[q])[jj]*w[...,None]).sum(1)*np.exp(-(dd[:,0]/4)**2)[:,None]
idx=b2a.copy();idx[free]=np.arange(len(free))+len(V)
nb=len(V);V=np.r_[V,Bx[free]];cloth=np.r_[np.zeros(nb,bool),np.ones(len(free),bool)]
layer=np.full(len(V),0)
for f,m in zip(F,FM):
    for i in f:layer[i]=max(layer[i],m)
cloth=layer<3
F+=[tuple(int(idx[v]) for v in B2.reshape(-1,3)[i]) for i in new];FM+=[0]*len(new);UV=np.r_[UV,B1.reshape(-1,3,2)[new].reshape(-1,2)]
W+=[{} for _ in free]
# ---- place on the arm: S along, angle around, radius ----
side=np.where(V[:,0]>0,1,-1);X=V[:,0]*side-18;Z=V[:,2]+40
s_=V[:,1]-elbowY+arc;ang=np.arctan2(X,Z);r=np.hypot(X,Z)
smooth=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
# The bracer was made for a much thicker sleeve. It keeps its place at the elbow end and is drawn in lengthways as much as it is
# drawn in round the arm, so nothing on it is squashed and there is room for loose cloth in front of it.
FRONT=20.3;REST=.02;far=s_[layer==4].max();old=s_.copy();s_=np.where(s_>9,9+(s_-9)*(FRONT-9)/(far-9),s_)
base=np.zeros(len(V));tight=np.zeros(len(V));sk=np.zeros(len(V))
for i in range(len(V)):
    tight[i]=L.cloth(s_[i],ang[i]);sk[i]=L.skin(s_[i],ang[i])
for q in(1,-1):
    m=np.flatnonzero((side==q)&(layer==0));P=np.c_[old[m]/1.3,np.cos(ang[m])/.42,np.sin(ang[m])/.42];t=cKDTree(P)
    al=np.flatnonzero(side==q);A=np.c_[old[al]/1.3,np.cos(ang[al])/.42,np.sin(ang[al])/.42]
    for k0 in range(0,len(al),400):
        a=A[k0:k0+400];dd,jj=t.query(a,k=500);w=np.exp(-dd**2*1.5);base[al[k0:k0+400]]=(r[m][jj]*w).sum(1)/w.sum(1)
# How high the bracer's cloth lies without its peaks: averaged round about, three times, each time with the peaks cut to the last average.
band=cloth&(layer==0)&(old>6)&(old<24.2);low=base.copy()
for q in(1,-1):
    m=np.flatnonzero((side==q)&band);al=np.flatnonzero((side==q)&(old>6)&(old<24.2));at=lambda k:np.c_[old[k]/1.6,np.cos(ang[k])/.5,np.sin(ang[k])/.5]
    G=np.exp(-((at(al)[:,None]-at(m)[None])**2).sum(2)*1.5);G/=G.sum(1,keepdims=True);own=np.searchsorted(al,m);x=r[m]
    for _ in range(3):x=np.minimum(r[m],(G@x)[own])
    low[al]=G@x
# Everything is laid on the arm again: the cloth close to it, the leather on the cloth, each as thick as it was.
detail=np.clip((r-base)*.85,-.3,1.3);strapped=smooth(8.4,11,s_)
under=np.clip((r-low)*.5,-.12,.10)-.07
rn=np.where(cloth,tight+detail*(1-strapped)+under*strapped,tight+.05+np.maximum(r-low,-.02)*.8)
for q in(1,-1):   # straps and plate stood off the thick sleeve in places: they come down onto the cloth, together, so none goes through another
    k=np.flatnonzero((side==q)&(layer==3));P=np.c_[s_[k],3*np.cos(ang[k]),3*np.sin(ang[k])];by=cKDTree(P).query_ball_point(P,.8);h=(rn-tight)[k]
    # The cloth as it really lies there, not as it was cut
    c=np.flatnonzero((side==q)&(layer==0)&(old>6)&(old<24.2));C_=cKDTree(np.c_[s_[c],3*np.cos(ang[c]),3*np.sin(ang[c])]);d,j=C_.query(P,k=6);w=1/(d+.05);h=h-((rn-tight)[c][j]*w).sum(1)/w.sum(1)
    low_=np.array([h[j].min() for j in by])
    soft=np.array([np.average(low_[j],weights=np.exp(-((P[j]-P[i])**2).sum(1)/.16)) for i,j in enumerate(by)]);down=np.maximum(soft-REST,0);rn[k]-=down
    m=np.flatnonzero((side==q)&(layer>4)&(s_<FRONT+.5));d,j=cKDTree(P).query(np.c_[s_[m],3*np.cos(ang[m]),3*np.sin(ang[m])],k=4);w=1/(d+.02);rn[m]-=(down[j]*w).sum(1)/w.sum(1)   # rivets and thread go with them
for q in(1,-1):   # the rolled edge in front lies on the cuff all round
    k=np.flatnonzero((side==q)&(layer==4));d=(ang[k][:,None]-ang[k][None]+np.pi)%(2*np.pi)-np.pi;g=np.exp(-(d/.1)**2);rn[k]=tight[k]+.06+(r[k]-(g@r[k])/g.sum(1))
print('leather above the skin: least',(rn-sk)[layer>2].min().round(2),'most',(rn-sk)[layer>2].max().round(2),'mean',(rn-sk)[layer>2].mean().round(2))
# Rivets and thread keep their shape: each piece is set down whole where its middle goes
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
e_=np.array([(f[j],f[(j+1)%len(f)]) for f in F for j in range(len(f))]);_,piece=connected_components(sp.coo_matrix((np.ones(len(e_)),(e_[:,0],e_[:,1])),shape=(len(V),)*2),directed=False)
whole=[]
for l in(5,6):
    m=np.flatnonzero(layer==l);o=m[np.argsort(piece[m],kind='stable')];whole+=np.split(o,np.flatnonzero(np.diff(piece[o]))+1)
for k in whole:
    a0=np.angle(np.exp(1j*ang[k]).mean());da=(ang[k]-a0+np.pi)%(2*np.pi)-np.pi;r0=r[k].mean();R=rn[k].mean();scale=.9 if layer[k[0]]==6 else 1.
    x,h=r[k]*np.sin(da)*scale,(r[k]*np.cos(da)-r0)*scale;s_[k]=s_[k].mean()+(old[k]-old[k].mean())*scale;rn[k]=np.hypot(R+h,x);ang[k]=(a0+np.arctan2(x,R+h)+np.pi)%(2*np.pi)-np.pi
# ---- small folds the cloth keeps, raised only, so they never go nearer the arm ----
# Each is a ridge that runs part of the way round, leans, and fades at both ends. Closest together where the elbow bends.
folds=np.random.default_rng(5);crease=np.zeros(len(V))
for q in(1,-1):
    for c in range(38):
        at=-6+20*(c+folds.uniform(.2,.8))/38;mid=c*2.4+folds.uniform(-.5,.5);reach=folds.uniform(.6,1.2);lean=folds.uniform(-1.3,1.3);tall=folds.uniform(.26,.48);wide=folds.uniform(.26,.42)
        d=(ang-mid+np.pi)%(2*np.pi)-np.pi;x=s_-at-lean*np.sin(d)-.35*np.sin(2.3*d+c)
        # Steep on one side and soft on the other, as cloth that has slid down against itself
        x=np.where(x>0,x/wide,x/(wide*2.1));crease=np.where((side==q)&cloth,np.maximum(crease,tall*np.exp(-x*x)*np.exp(-(d/reach)**4)),crease)
    # Nothing under or against the leather, or the fold would come through it
    m=(side==q)&cloth;hide=np.flatnonzero((side==q)&(layer>2));flat=lambda k:np.c_[s_[k],2.9*np.cos(ang[k]),2.9*np.sin(ang[k])]
    crease[m]*=smooth(.35,1.5,cKDTree(flat(hide)).query(flat(np.flatnonzero(m)))[0])
print('folds: tallest',crease.max().round(2),'raised points by S',[(a,int((crease[cloth&(abs(s_-a)<1)]>.1).sum())) for a in range(-6,20,2)])
rn=np.where(cloth,rn+crease*(1-smooth(10.5,11.5,s_)),rn)
# The old cuff goes. A new one, longer and evenly woven, starts under the leather.
gone=np.array([m<3 and s_[list(f)].max()>FRONT-.9 for f,m in zip(F,FM)]);UV=UV[~np.repeat(gone,[len(f) for f in F])];F=[f for f,g in zip(F,gone) if not g];FM=[m for m,g in zip(FM,gone) if not g]
nv=np.zeros_like(V);
for i in range(len(V)):nv[i]=S['R' if side[i]>0 else 'L'].place(s_[i],ang[i],rn[i])
V=nv
# ---- close the pinholes left where the upper sleeve was joined on ----
def holes(points,faces,mats,most=8):
    """Small open loops in the cloth, each as corners in the order that faces the same way as the cloth round it."""
    _,w=np.unique(points.round(3),axis=0,return_inverse=True);w=w.ravel();once={}
    for f,m in zip(faces,mats):
        if m>1:continue
        for x,y in zip(f,(*f[1:],f[0])):
            if w[x]==w[y]:continue
            if (w[y],w[x]) in once:once.pop((w[y],w[x]))
            else:once[(w[x],w[y])]=(x,y)
    after={}
    for (x,y),e in once.items():after.setdefault(y,[]).append((x,e[1]))
    out=[];seen=set()
    for y0 in after:
        if y0 in seen:continue
        y=y0;loop=[]
        while y in after and y not in seen and len(loop)<=most:seen.add(y);x,real=after[y][0];loop.append(real);y=x
        if y==y0 and 3<=len(loop)<=most:out.append(loop)
    return out
def facing(f):
    """How far a small face looks away from the arm: 1 straight out, -1 straight in."""
    p=V[list(f)];n=sum(np.cross(p[j]-p[0],p[j+1]-p[0]) for j in range(1,len(f)-1));i=f[0];o=S['R' if side[i]>0 else 'L'].place(s_[i],ang[i],rn[i]+.1)-V[i]
    return float(n@o/max(np.linalg.norm(n)*np.linalg.norm(o),1e-12))
# Where the cloth already lies folded over itself, a patch would show its back. There the corners are drawn together instead.
drawn=0
for again in range(12):
    back=[l for l in holes(V,F,FM) if any(facing((l[0],l[j],l[j+1]))<.3 for j in range(1,len(l)-1))]
    if not back:break
    for l in back:
        drawn+=1;w=np.unique(V.round(3),axis=0,return_inverse=True)[1].ravel();every=np.flatnonzero(cloth&np.isin(w,w[l]));a0=ang[l[0]]
        s_[every]=s_[l].mean();rn[every]=rn[l].mean();ang[every]=(a0+((ang[l]-a0+np.pi)%(2*np.pi)-np.pi).mean()+np.pi)%(2*np.pi)-np.pi
        V[every]=S['R' if side[l[0]]>0 else 'L'].place(s_[l[0]],ang[l[0]],rn[l[0]])
    w=np.unique(V.round(3),axis=0,return_inverse=True)[1].ravel();ok=[FM[k]>1 or len({w[i] for i in f})==len(f) for k,f in enumerate(F)]
    UV=UV[np.repeat(ok,[len(f) for f in F])];F=[f for f,k in zip(F,ok) if k];FM=[m for m,k in zip(FM,ok) if k]
corner={}
for lo,f,m in zip(np.cumsum([0]+[len(f) for f in F]),F,FM):
    if m<2:
        for j,i in enumerate(f):corner.setdefault(i,UV[lo+j])
shut=holes(V,F,FM);more=[];assert all(facing((l[0],l[j],l[j+1]))>=.3 for l in shut for j in range(1,len(l)-1)),'a patch in the cloth faces the arm'
for loop in shut:
    u=np.array([corner[i] for i in loop]);u=u if np.ptp(u,axis=0).max()<.03 else np.repeat(u[:1],len(u),0)
    for j in range(1,len(loop)-1):F.append((loop[0],loop[j],loop[j+1]));FM.append(0);more+=[u[0],u[j],u[j+1]]
UV=np.r_[UV,np.array(more).reshape(-1,2)];print('pinholes drawn together',drawn,'closed',len(shut),[V[l].mean(0).round(1).tolist() for l in shut]);assert not holes(V,F,FM),'the cloth still has pinholes'
# ---- the hem: a doubled band rolled over the cuff's cut edge, held by two rows of thread ----
EDGE=25.95
folds=np.random.default_rng(11);LINES=[(folds.uniform(20.6,24.6),folds.uniform(-np.pi,np.pi),folds.uniform(.5,1.1),folds.uniform(-1.1,1.1),folds.uniform(.05,.11),folds.uniform(.16,.26)) for _ in range(26)]
def cuff(s,a):
    """How far out the new cuff's cloth lies: as the solver has it, with small creases."""
    c=0.
    for at,mid,reach,lean,tall,wide in LINES:
        d=(a-mid+np.pi)%(2*np.pi)-np.pi;x=(s-at-lean*np.sin(d))/wide;c=max(c,tall*np.exp(-x*x-(d/reach)**4))
    return L.cloth(float(s),float(a))-.05*(1-smooth(20.3,21.,s))+c*smooth(20.6,21.2,s)*(1-smooth(24.3,24.7,s))
def rim(q):
    """Where the cuff ends, how far out its cloth lies behind the edge, and the skin, all round the wrist."""
    out=lambda a,b:cuff(EDGE-b,a);G=np.linspace(0,2*np.pi,90,endpoint=False)
    return (lambda a:EDGE),(lambda a:L.skin(EDGE,float(a))),out,np.mean([out(a,.7) for a in G])*2*np.pi
add=dict(v=[],s=[],a=[],r=[],q=[],l=[],f=[],m=[],uv=[]);ROWS=(.26,.92);PITCH=.36
def put(sd,s,a,r,l):add['v'].append(S[sd].place(float(s),float(a),float(r)));add['s'].append(s);add['a'].append((a+np.pi)%(2*np.pi)-np.pi);add['r'].append(r);add['q'].append(1 if sd=='R' else -1);add['l'].append(l);return len(V)+len(add['v'])-1
thread=np.concatenate([UV[Lo_:Lo_+len(f)] for Lo_,f,m in zip(np.cumsum([0]+[len(f) for f in F]),F,FM) if m==5]).mean(0)
for q,sd in((1,'R'),(-1,'L')):
    # The cloth of the cuff. Its picture is a plain stretch of the old one, turned so that the ribs run along the arm.
    ss=np.arange(FRONT-2.,EDGE-1.0,.14);C=160;grid=[[put(sd,s,2*np.pi*c/C-np.pi,cuff(s,2*np.pi*c/C-np.pi),0) for c in range(C)] for s in ss]
    def weave(j,c):
        x=(ss[j]-ss[0]-3.4)*22;y=(abs((c/C*4)%2-1)-.5)*110;return ((142+.73*x+.68*y)/4096,1-(500-.68*x+.73*y)/4096)
    for j in range(len(ss)-1):
        for c in range(C):add['f'].append((grid[j][c],grid[j+1][c],grid[j+1][(c+1)%C],grid[j][(c+1)%C]));add['m'].append(0);add['uv']+=[weave(j,c),weave(j+1,c),weave(j+1,c+1),weave(j,c+1)]
    edge,skin,out,length=rim(q);count=int(round(length/PITCH));C=count*4
    # (behind the edge, above the cloth); the last ones turn under, towards the wrist
    front=[(1.24,-.05),(1.22,.045),(1.12,.095),(ROWS[1],.075),(.72,.11),(.50,.115),(ROWS[0],.08),(.12,.105),(-.02,.075),(-.10,-.01)]
    grid=[]
    for i in range(C+1):
        a=2*np.pi*i/C-np.pi;e=edge(a);k=skin(a);pull=.018*np.cos(2*np.pi*i/4);col=[]
        pts=[(e-b,out(a,max(b,.1))+h+(pull if 0<b<1.2 else 0)) for b,h in front];o=pts[-1][1];n=max(k+.13,o-.34)
        pts+=[(e+.10,(o+n)/2),(e+.03,n),(e-.25,n+.01),(e-.8,min(n+.04,out(a,.8)-.03))]
        for j,(s,r) in enumerate(pts):
            col.append(put(sd,s,a,r,0) if i<C else grid[0][j])
        grid.append(col)
    J=len(grid[0]);run=np.r_[0,np.cumsum([np.hypot(front[j+1][0]-front[j][0],front[j+1][1]-front[j][1]) if j+1<len(front) else .2 for j in range(J-1)])]
    # Its cloth comes from a plain stretch of the cuff's own picture, at the cuff's own scale
    tri=lambda x:np.abs((x/2)%2-1)
    for i in range(C):
        for j in range(J-1):
            f=(grid[i][j],grid[i][j+1],grid[i+1][j+1],grid[i+1][j]);add['f'].append(f);add['m'].append(0)
            add['uv']+=[(.0255+.0057*run[jj],.853+.0135*tri(length*ii/C/1.9*2)) for ii,jj in((i,j),(i,j+1),(i+1,j+1),(i+1,j))]
    for row,b in enumerate(ROWS):
        for c in range(count):
            mid=(c+.5*row)/count*2*np.pi-np.pi+.25*2*np.pi/count;half_=.12/length*2*np.pi;R=[]
            for x,w,h in((-1,.018,-.03),(-.72,.036,.022),(0,.038,.045),(.72,.036,.022),(1,.018,-.03)):
                a=mid+x*half_;s=edge(a)-b+.02*x;r=out(a,b)+.082+h
                R.append([put(sd,s+w*np.cos(u),a,r+w*np.sin(u),5) for u in np.linspace(0,2*np.pi,6,endpoint=False)])
            for x in range(4):
                for u in range(6):add['f'].append((R[x][u],R[x][(u+1)%6],R[x+1][(u+1)%6],R[x+1][u]));add['m'].append(5);add['uv']+=[tuple(thread)]*4
nb=len(V);V=np.r_[V,np.array(add['v'])];s_=np.r_[s_,add['s']];ang=np.r_[ang,add['a']];side=np.r_[side,add['q']];layer=np.r_[layer,add['l']];cloth=np.r_[cloth,np.ones(len(add['v']),bool)]
rn=np.r_[rn,add['r']];sk=np.r_[sk,[L.skin(float(s),float(a)) for s,a in zip(add['s'],add['a'])]];W+=[{} for _ in add['v']]
# Faces look outward: a band face away from the arm's middle line, a stitch away from its own middle
hemF=add['f'];hemU=np.array(add['uv']).reshape(-1,4,2);cross=lambda f:np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]])
for q in(1,-1):
    for l in(0,5):
        k=[i for i in range(len(hemF)) if add['m'][i]==l and side[hemF[i][0]]==q]
        if l==5:k1=k[:24];mid=V[[v for i in k1 for v in hemF[i]]].mean(0)
        else:k1=k[4:5];mid=S['R' if q>0 else 'L'].line(float(s_[hemF[k[4]][0]]))[0]
        if sum(cross(hemF[i])@(V[list(hemF[i])].mean(0)-mid) for i in k1)<0:
            for i in k:hemF[i]=hemF[i][::-1];hemU[i]=hemU[i][::-1].copy()
F+=hemF;FM+=add['m'];UV=np.r_[UV,hemU.reshape(-1,2)]
print('hem and stitches: faces',len(hemF),'points',len(add['v']),'least room to the skin',round(float((rn-sk)[nb:].min()),3))
drop=-12.6;keep=[k for k,f in enumerate(F) if min(s_[list(f)])>drop];print('radius ease now, by S:',[(int(a),round(float((rn-sk)[cloth&(abs(s_-a)<.6)].min()),2),round(float((rn-sk)[cloth&(abs(s_-a)<.6)].mean()),2)) for a in(-18,-10,-3,0,3,6,8,10,11,13,15,18,20,22,23,24,25)])
# ---- the arm ----
tv=np.array([th.matrix_world@v.co for v in th.data.vertices]);aS=np.r_[np.arange(-12.2,8,.6),np.arange(8,20.8,.8),21.];K=36;aV=[];aF=[];aU=[];aW=[];aSd=[]
def thenar(q,y,a):
    m=(tv[:,0]*q>0)&(abs(tv[:,1]-y)<.35);p=tv[m];b=np.arctan2(p[:,0]*q-18,p[:,2]+40);R=np.hypot(p[:,0]*q-18,p[:,2]+40);w=np.exp(-((b-a+np.pi)%(2*np.pi)-np.pi)**2/.02);return (R*w).sum()/w.sum()
def twist(s):
    y=s-arc;o=y/27.
    if s<4.5:b=L.bent(float(s));return {'upperarm':1-b,'lowerarm':b}
    if o<1/3:return {'lowerarm':1-3*o,'twist_01':3*o}
    k=min(1,3*o-1);return {'twist_01':1-k,'twist_02':k}
for q,sd in((1,'R'),(-1,'L')):
    o=len(aV)
    for i,s in enumerate(aS):
        for c in range(K+1):
            a=2*np.pi*c/K-np.pi;R=min(L.flesh(s,a),(.18*abs(s)+.45)/max(math.cos(a),1e-3) if math.cos(a)>0 and abs(s)<11 else 99)-.75*(1-smooth(4,9,abs(s)));k=smooth(18.5,20.8,s)
            if k>0:R=R*(1-k)+k*.965*thenar(q,max(26.,s-arc+elbowY),a)
            aV.append(S[sd].place(s,a,R));u=abs(((s/3.2)%2)-1);aU.append((.858+.045*u,.36+.55*abs(c/K*2-1)));aW.append({n+'.'+sd:x for n,x in twist(s).items() if x>1e-4});aSd.append(q)
    for i in range(len(aS)-1):
        for c in range(K):
            a,b,e,f=o+i*(K+1)+c,o+i*(K+1)+c+1,o+(i+1)*(K+1)+c+1,o+(i+1)*(K+1)+c;aF.append((a,b,e,f))
aV=np.array(aV)
t=aF[0];nn=np.cross(aV[t[1]]-aV[t[0]],aV[t[3]]-aV[t[0]]);
half=len(aF)//2
def outward(f,sd):
    c=aV[list(f)].mean(0);n=np.cross(aV[f[1]]-aV[f[0]],aV[f[3]]-aV[f[0]]);s=aS[0]+.3;return n@(c-S[sd].line(float(s))[0])>0
aF=[f if outward(aF[0],'R') else f[::-1] for f in aF[:half]]+[f if outward(aF[half],'L') else f[::-1] for f in aF[half:]]
# ---- weights: cloth between the firm rings hangs on its own bones ----
def rows(s):
    for R in range(RN-1):
        if s<=RS[R+1] or R==RN-2:return R,float(np.clip((s-RS[R])/(RS[R+1]-RS[R]),0,1))
def name(sd,R,A):return f'cloth_{R:02d}_{A%AN:02d}.{sd}'
at_=np.c_[s_,ang]
for k in whole:at_[k]=s_[k].mean(),np.angle(np.exp(1j*ang[k]).mean())   # a rivet is hard
m=(layer>2)&(layer!=4)&(s_<FRONT+.5);at_[m,0]=np.minimum(at_[m,0],RS[CUFF-1])   # the leather's front edge moves with its last ring
for i in range(len(V)):
    s,a_=at_[i];sd='R' if side[i]>0 else 'L'
    if s<=RS[0]:W[i]={'upperarm.'+sd:1.};continue
    R,k=rows(s);u=(a_/(2*np.pi)*AN)%AN;A=int(u);h=u-A;w={}
    k,h=(x*x*(3-2*x) for x in(k,h))   # every bone also turns with the cloth, so this way the folds are round between them
    for RR,kr in((R,1-k),(R+1,k)):
        if RR in FIRM:
            f={'upperarm.'+sd:1.}
            for n,x in f.items():w[n]=w.get(n,0)+x*kr
        else:
            for AA,ka in((A,1-h),(A+1,h)):n=name(sd,RR,AA);w[n]=w.get(n,0)+kr*ka
    W[i]={n:x for n,x in w.items() if x>1e-3}
# ---- bones ----
bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT');eb=rig.data.edit_bones
for sd in 'RL':
    H=S[sd].home()
    for R in range(RN):
        if R in FIRM:continue
        for A in range(AN):
            b=eb.new(name(sd,R,A));b.head=H[R*AN+A];b.tail=Vector(H[R*AN+A])+Vector((0,1,0));b.parent=eb[('twist_02' if R>CUFF else 'lowerarm' if RS[R]>0 else 'upperarm')+'.'+sd];b.use_connect=False
bpy.ops.object.mode_set(mode='OBJECT')
# ---- one mesh ----
loops=[];st=0
Lo=np.cumsum([0]+[len(f) for f in F]);F2=[F[k] for k in keep];UV2=np.concatenate([UV[Lo[k]:Lo[k]+len(F[k])] for k in keep]);FM2=[FM[k] for k in keep]
n0=len(V);allV=np.r_[V,aV];allF=F2+[tuple(n0+i for i in f) for f in aF];allU=np.r_[UV2,np.array([aU[i] for f in aF for i in f])]
mats=[m for m in me.materials]+[th.data.materials[0]]
SLOTS=['OC_Citizen','OC_Edge','OC_Soot','OL_Buff','OL_Espresso','OL_Ecru','OL_Brightbrass','M_Palm']
live=np.unique([i for f in allF for i in f]);re=np.full(len(allV),-1);re[live]=np.arange(len(live));allV=allV[live];allF=[tuple(int(re[i]) for i in f) for f in allF];allW=(W+aW);allW=[allW[i] for i in live]
M=bpy.data.meshes.new('SK_CuffsArm');M.from_pydata(allV.tolist(),[],allF)
for m in mats:M.materials.append(m)
M.uv_layers.new(name='UVMap').data.foreach_set('uv',allU.ravel());fm=FM2+[7]*len(aF);M.polygons.foreach_set('material_index',fm);M.polygons.foreach_set('use_smooth',[True]*len(M.polygons));M.update()
P=allV;lay=np.zeros(len(P),int)
for f,m in zip(allF,fm):
    for i in f:lay[i]=max(lay[i],m)
_,wd=np.unique(np.c_[P.round(3),lay],axis=0,return_inverse=True);wd=wd.ravel();N=np.zeros((wd.max()+1,3))
for p,f in zip(M.polygons,allF):
    q=P[list(f)];k=len(q);pn=np.array(p.normal)
    for i in range(k):
        e1,e2=q[(i+1)%k]-q[i],q[i-1]-q[i];l1,l2=np.linalg.norm(e1),np.linalg.norm(e2)
        if l1>1e-7 and l2>1e-7:N[wd[f[i]]]+=pn*np.arccos(np.clip(e1@e2/l1/l2,-1,1))
N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);M.normals_split_custom_set_from_vertices(N[wd].tolist())
for a in th.data.color_attributes:
    c=M.color_attributes.new(a.name,'BYTE_COLOR','CORNER');c.data.foreach_set('color',[1.]*4*len(M.loops))
O=bpy.data.objects.new('SK_CuffsArm',M);bpy.context.scene.collection.objects.link(O);vg={}
for i,w in enumerate(allW):
    k=sum(w.values());assert k>.98,(i,w)
    for n,x in w.items():
        if n not in vg:vg[n]=O.vertex_groups.new(name=n)
        vg[n].add([i],x/k,'REPLACE')
O.parent=rig;O.modifiers.new('Native pose','ARMATURE').object=rig
for im in bpy.data.images:
    for k in('Pigment','Grain','ORM'):
        if im.name.startswith('Citizen_'+k):im.filepath=str(ART/f'T_Bracer_{k}.png');im.reload()
for o in list(bpy.data.objects):
    if o.name in('SK_CuffsBracer','SK_Rigger_Hands','SK_Rigger_Cuffs'):bpy.data.objects.remove(o)
M.calc_loop_triangles();print('ARM verts',len(P),'triangles',len(M.loop_triangles),'bones',len(rig.data.bones),'most weights on a vertex',max(len(w) for w in allW))
for m,n in zip(mats,SLOTS):
    assert m.name.split('.')[0]==n,(m.name,n)
    old=bpy.data.materials.get(n)
    if old and old!=m:old.name=n+'_unused'
    m.name=n
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Arm.blend'),compress=False)
for o in bpy.data.objects:o.select_set(o in(rig,O))
# The exporter's own triangles bend normals that were set on quads, here by up to 80 degrees round the cuff. So cut them first.
bpy.context.view_layer.objects.active=O;cut=O.modifiers.new('Triangles','TRIANGULATE');cut.keep_custom_normals=True
bpy.ops.object.modifier_move_to_index(modifier=cut.name,index=0);bpy.ops.object.modifier_apply(modifier=cut.name)
meant=np.array([n.vector[:] for n in M.corner_normals]);at=P[np.array([l.vertex_index for l in M.loops])]
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.fbx(filepath=str(OUT/'SK_CuffsArm.fbx'),check_existing=False,use_selection=True,global_scale=1.,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',object_types={'ARMATURE','MESH'},
    primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,embed_textures=False,path_mode='STRIP',bake_anim=False)
# ---- read it back ----
want={b.name:np.array(b.head_local) for b in rig.data.bones if b.use_deform};tris=len(M.loop_triangles);size=[P.min(0),P.max(0)]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=str(OUT/'SK_CuffsArm.fbx'))
bone=next(o for o in bpy.data.objects if o.type=='ARMATURE');mesh=next(o for o in bpy.data.objects if o.type=='MESH')
got={b.name:np.array(b.head_local) for b in bone.data.bones};assert set(got)==set(want) and len(got)==51+2*AN*(RN-len(FIRM)),len(got)
off=max(np.linalg.norm(got[n]-want[n]) for n in want);assert off<.01,off
v=np.array([p.co[:] for p in mesh.data.vertices]);assert np.abs(np.array([v.min(0),v.max(0)])-size).max()<.01,(v.min(0),v.max(0),size)
assert len(mesh.data.polygons)==tris and [m.name.split('.')[0] for m in mesh.data.materials]==SLOTS,[m.name for m in mesh.data.materials]
assert max(len([g for g in p.groups if g.weight>0]) for p in mesh.data.vertices)<=4
came=np.array([n.vector[:] for n in mesh.data.corner_normals])@np.linalg.inv(np.array(mesh.matrix_world)[:3,:3]);came/=np.linalg.norm(came,axis=1)[:,None]
near,who=cKDTree(at).query(v[np.array([l.vertex_index for l in mesh.data.loops])],k=12);bent=np.where(near<.001,(meant[who]*came[:,None]).sum(-1),-1).max(1)<np.cos(np.radians(2))
print('ARM corners with a bent normal',int(bent.sum()),'of',len(bent));assert bent.mean()<.003,'The export bent the normals'
report=dict(fbx=hashlib.sha256((OUT/'SK_CuffsArm.fbx').read_bytes()).hexdigest(),vertices=len(P),triangles=tris,bones=len(got),slots=SLOTS)
(OUT/'Arm.json').write_text(json.dumps(report,indent=1)+'\n');print('ARM_OK',report)
