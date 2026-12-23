"""(setup shared with fit3) Method 3 fit (coordinator 03:40-03:45Z): try 1's OUTER surface moves only by one uniform scale and placement;
clearance comes from carving the INNER surface (wall >= 0.4 cm). One allowed local exception: version B moves each
eye group (socket, lens, rim, brow) inward as a rigid group with a smooth falloff.
blender -b OakumLeather_src.blend -P fit3_oakum.py -- work/t1_fix.blend work/face.json <variant A|B> <out.blend>
Writes FIT3 json: s_min, placement, lens/eye and speaker offsets, chin hang, clearance, wall, outline widths."""
import bpy,bmesh,sys,math,os,json
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
bpy.context.preferences.filepaths.save_version=0
a=sys.argv[sys.argv.index('--')+1:];SRC,FACE,VAR,OUT=a[0],a[1],a[2],a[3]
F=json.load(open(FACE));s=bpy.context.scene;rep={'variant':VAR}
for k,v in (('Helmet',True),('Lower piece',True),('Eye mask',False),('Long coat',False)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start);bpy.context.view_layer.update()
def lc_find(lc,name):
    if lc.collection.name==name:return lc
    for c in lc.children:
        r=lc_find(c,name)
        if r:return r
old=[c for c in bpy.data.collections if 'Clockwork helmet' in c.name][0]
lc_find(bpy.context.view_layer.layer_collection,old.name).exclude=True
with bpy.data.libraries.load(SRC,link=False) as (src,dst):dst.collections=['Helmet T1']
new=dst.collections[0];s.collection.children.link(new);bpy.context.view_layer.update()
H=bpy.data.objects['Helmet_T1'];mouth=[o for o in new.objects if o.name.startswith('Mouthpiece')][0]
filler=[o for o in new.objects if o.name.startswith('Shell filler')][0]
wheel=[o for o in new.objects if o.name.startswith('Hub R')][0]
lenses={k:[o for o in new.objects if o.name.startswith(f'Optic {k} | dark lens')][0] for k in 'LR'}
for o in [o for o in new.objects if 'brass rim' in o.name]:bpy.data.objects.remove(o)          # rebuilt below, thicker and riveted
# ---- materials: smoky lens, riveted rim
def mat(name,base,metal,rough,alpha=1.):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*base,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
    if alpha<1:
        b.inputs['Alpha'].default_value=alpha
        try:m.surface_render_method='BLENDED'
        except Exception:m.blend_method='BLEND'
    return m
smoke=mat('Smoky lens glass',(.04,.04,.05),0.,.04,alpha=.55);smoke.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=1.
rimm=mat('Antique brass â€¢ riveted rim',(.55,.40,.18),1.,.32)
# ---- rims: thick ring tube + 12 rivets at try 1's own sockets (Tripo frame, before scaling)
def frame(n):
    z=n.normalized();x=Vector((0,0,1)).cross(z)
    if x.length<1e-6:x=Vector((1,0,0))
    x.normalize();return Matrix((x,z.cross(x),z)).transposed()
for k,lo in lenses.items():
    lo.data.materials.clear();lo.data.materials.append(smoke)
    M=lo.matrix_world;c=M.translation.copy();n=(M.to_3x3()@Vector((0,0,1))).normalized();sc=M.to_scale();rx,rz=sc[0]/1.08,sc[1]/1.08
    F3=frame(n);bm=bmesh.new();seg=48;tube=.0165;ring=[]
    for i in range(seg):
        t=2*math.pi*i/seg;ring.append((math.cos(t)*rx*1.06,math.sin(t)*rz*1.06))
    for i in range(seg):
        (x0,y0),(x1,y1)=ring[i],ring[(i+1)%seg]
        m_=Matrix.Translation((x0,y0,0))@Matrix.Rotation(math.atan2(y1-y0,x1-x0),4,'Z')@Matrix.Rotation(math.pi/2,4,'Y')
        bmesh.ops.create_cone(bm,cap_ends=False,segments=10,radius1=tube/2,radius2=tube/2,depth=math.hypot(x1-x0,y1-y0)*1.05,matrix=m_@Matrix.Translation((0,0,math.hypot(x1-x0,y1-y0)/2)))
    for i in range(12):
        t=2*math.pi*i/12;bmesh.ops.create_uvsphere(bm,u_segments=8,v_segments=5,radius=.0052,matrix=Matrix.Translation((math.cos(t)*rx*1.06,math.sin(t)*rz*1.06,tube*.45)))
    me=bpy.data.meshes.new(f'Rim {k}');bm.to_mesh(me);bm.free();me.materials.append(rimm)
    ro=bpy.data.objects.new(f'Optic {k} | riveted rim',me);new.objects.link(ro);ro.matrix_world=Matrix.Translation(c+n*.006)@F3.to_4x4()
    for p in me.polygons:p.use_smooth=True
dg=bpy.context.evaluated_depsgraph_get()
parts=[o for o in new.objects if o.type=='MESH']
# bake every non-rigid part into the Tripo frame (filler with its modifiers applied)
for o in parts:
    if o is wheel:continue
    if o.modifiers:
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg);old_=o.data;o.modifiers.clear();o.data=me
    if o.data.users>1:o.data=o.data.copy()
    o.data.transform(o.matrix_world);o.matrix_world=Matrix()
bpy.context.view_layer.update()
# ---- outer / inner split (Tripo frame): inner = 'Recess' faces of the shell
def faces_np(o):
    me=o.data;n=len(me.polygons);c=np.empty(n*3);me.polygons.foreach_get('center',c);nn=np.empty(n*3);me.polygons.foreach_get('normal',nn);mi=np.empty(n,dtype=np.int32);me.polygons.foreach_get('material_index',mi)
    return c.reshape(-1,3),nn.reshape(-1,3),mi
def outer_tree(scale,T,extra=()):
    bm=bmesh.new()
    for o in [H,filler,mouth,*extra]:
        b=bmesh.new();b.from_mesh(o.data)
        if o is H:
            rec=[f for f in b.faces if f.material_index==1];bmesh.ops.delete(b,geom=rec,context='FACES')
        b.transform(Matrix.Translation(Vector(T))@Matrix.Scale(scale,4));me=bpy.data.meshes.new('tmp');b.to_mesh(me);b.free();bm.from_mesh(me);bpy.data.meshes.remove(me)
    t=BVHTree.FromBMesh(bm);V=np.array([v.co[:] for v in bm.verts]);bm.free();return t,V
# ---- head data (world cm)
def wpts(o,normals=False):
    e=o.evaluated_get(dg);me=e.to_mesh();n=len(me.vertices);co=np.empty(n*3);me.vertices.foreach_get('co',co);M=np.array(e.matrix_world);P=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    if normals:
        nv=np.empty(n*3);me.vertex_normals.foreach_get('vector',nv);N=nv.reshape(-1,3)@np.linalg.inv(M[:3,:3]);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    e.to_mesh_clear();return (P,N) if normals else P
head=bpy.data.objects['OC   /   Seed3D HD'];HW,HN=wpts(head,True)
eyeL=np.array(F['eye_L']);eyeR=np.array(F['eye_R']);eyez=(eyeL[2]+eyeR[2])/2;eyex=(eyeL[0]+eyeR[0])/2
lensc={k:np.array(lo.matrix_world.translation[:]) if False else np.array([v.co[:] for v in lo.data.vertices]).mean(0) for k,lo in lenses.items()}
lens_mid=(lensc['L']+lensc['R'])/2
MV=np.array([v.co[:] for v in mouth.data.vertices]);cen=MV[np.abs(MV[:,0])<.03];spk=cen[np.argmin(cen[:,1])]
mouthz=float(np.mean([z for z,y in F['profile_front_y'] if 155.5<=z<=157.5]));lips=min(y for z,y in F['profile_front_y'] if 154.<=z<=159.)
def placement(sc,dy):
    T=np.array([eyex-sc*lens_mid[0],0.,eyez-sc*lens_mid[2]])
    T[1]=(lips-3.5)-sc*spk[1]+dy                  # speaker 3.5 cm in front of the lips at dy=0
    return T
def full_tree(scale,T):
    bm=bmesh.new()
    for o in [H,filler,mouth]:
        b=bmesh.new();b.from_mesh(o.data);b.transform(Matrix.Translation(Vector(T))@Matrix.Scale(scale,4));me=bpy.data.meshes.new('tmp');b.to_mesh(me);b.free();bm.from_mesh(me);bpy.data.meshes.remove(me)
    t=BVHTree.FromBMesh(bm);V=np.array([v.co[:] for v in bm.verts]);bm.free();return t,V
def outer_R(tree,cc,P,far):
    # radius of the outer surface from cc in the direction of each point (nan = opening: nothing hit)
    out=np.full(len(P),np.nan)
    for i,q in enumerate(P):
        d=Vector(q.tolist())-cc;L=d.length
        if L<1e-6:continue
        d/=L;h=tree.ray_cast(cc+d*far,-d,far)
        if h[0] is not None:out[i]=(h[0]-cc).length
    return out
OT_L,OV_L=full_tree(1.,np.zeros(3));OLO,OHI=OV_L.min(0),OV_L.max(0)
def feasible(sc,dy,return_detail=False):
    T=placement(sc,dy);L=(HW-T)/sc
    m=(L>OLO).all(1)&(L<OHI).all(1)&(HW[:,2]>153.);idx=np.where(m)[0][::6]          # neck and under-chin (below his chin line) are checked by the neck carve and collar test
    cc=Vector(((eyex-T[0])/sc,float((OLO[1]+OHI[1])/2),(eyez+2.-T[2])/sc))
    R=outer_R(OT_L,cc,L[idx],2.);r=np.linalg.norm(L[idx]-np.array(cc[:]),axis=1)
    ok_=~np.isnan(R);room=(R[ok_]-r[ok_])*sc;need=0.9                         # radial room to the outer surface; 0.4 wall + 0.5 clearance
    outside=int((room<0).sum())
    ok=outside<=max(2,int(.002*len(room))) and (room>=need).mean()>=.995
    d=dict(s=round(float(sc),2),dy=dy,outside=outside,room_p05=round(float(np.percentile(room,.5)),2),room_min=round(float(room.min()),2),short=int((room<need).sum()),n=int(len(room)))
    return (ok,d,T) if return_detail else ok

# ===================== version C =====================
def aspect(o):
    P=np.array([v.co[:] for v in o.data.vertices]) if o is not wheel else np.array([(o.matrix_world@v.co)[:] for v in o.data.vertices])
    sv=np.linalg.svd(P-P.mean(0),compute_uv=False);return float(sv[1]/sv[0])
roundp=[o for o in parts if 'riveted rim' in o.name or o in lenses.values() or o is wheel]
asp0={o.name:aspect(o) for o in roundp}
rep['variant']='C'
HC=np.array([eyex,(F['nose_tip'][1]+F['head_back_y'])/2.,163.])           # head centre for the radial wrap
eyeMid=np.array([eyex,(eyeL[1]+eyeR[1])/2.,eyez])
lensL0,lensR0=lensc['L'],lensc['R'];lens_sp=float(lensL0[0]-lensR0[0]);sF=float((eyeL[0]-eyeR[0])/lens_sp)
TF=np.array([eyex-sF*lens_mid[0],(eyeMid[1]-3.1)-sF*lens_mid[1],eyez-sF*lens_mid[2]])         # lens plane 3.5 cm in front of the lash line (clears the nose)
spkF=TF+sF*spk;dz_m=float(mouthz-spkF[2]);rep['front_scale_cm_per_unit']=round(sF,2);rep['mouth_shift_down_cm']=round(-dz_m,2)
sB=30.;TB=np.array([eyex-sB*lens_mid[0],HC[1]-sB*float((OLO[1]+OHI[1])/2),eyez-sB*lens_mid[2]])
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def w_front(P):                    # Tripo-frame weight of the rigid front group (face plate between brows and chin)
    bx=1-smooth((np.abs(P[:,0])-.22)/.10);by=1-smooth((P[:,1]-(-.20))/.10);bz=(1-smooth((P[:,2]-.20)/.08))*(1-smooth((-.44-P[:,2])/.06))
    return bx*by*bz
def F_front(P):                    # front transform: uniform sF; each lens group shrunk 25 % about its centre; mouth group moved down
    Q=P.copy()
    for c in (lensL0,lensR0):
        d=Q-c;r=np.hypot(d[:,0],d[:,2]);R1=.0819*1.75;w=1-smooth((r-R1)/.05)
        Q=Q+(w*(LENS_K-1))[:,None]*d                             # uniform 3D scale about the lens centre (with the brow plate): stays round
    W=TF+sF*Q
    wm=smooth((-.10-P[:,2])/.08);W[:,2]+=wm*dz_m                 # below the nose line: mouthpiece group onto the mouth
    W=W+(wm*(MOUTH_K-1))[:,None]*(W-SPK_W)                       # mouth group scaled uniformly about the speaker
    return W
LENS_K=1.22;MOUTH_K=1.;SPK_W=TF+sF*spk+np.array([0.,0.,dz_m])
def base(P):return TB+sB*P
# radial wrap field from the inner surface (base placement) to the head + 1.5 cm
AZ=np.radians(np.arange(-180,180,3.));EL=np.radians(np.arange(-84,85,3.))
def dirs(az,el):return np.stack([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)],-1)
AA,EE=np.meshgrid(AZ,EL);DD=dirs(AA,EE).reshape(-1,3)
FTb,FVb=full_tree(sB,TB)
hb=bmesh.new();me=head.evaluated_get(dg).to_mesh();me.transform(head.matrix_world);hb.from_mesh(me);HTr=BVHTree.FromBMesh(hb);hb.free()
c0=Vector(HC.tolist());rin=np.full(len(DD),np.nan);rh=np.full(len(DD),np.nan)
for i,d in enumerate(DD):
    v=Vector(d.tolist());h=FTb.ray_cast(c0,v,80.)
    if h[0] is not None:rin[i]=(h[0]-c0).length
    h=HTr.ray_cast(c0+v*60.,-v,60.)
    if h[0] is not None:rh[i]=(h[0]-c0).length
target=rh+1.0;delta=(target-rin).reshape(AA.shape)
valid=~np.isnan(delta)
for _ in range(300):                 # fill gaps (openings, below the neck) from the neighbours
    nb=np.nanmean(np.stack([np.roll(delta,1,1),np.roll(delta,-1,1),np.vstack([delta[:1],delta[:-1]]),np.vstack([delta[1:],delta[-1:]])]),0)
    delta=np.where(valid,delta,nb);valid=~np.isnan(delta)
delta=np.nan_to_num(delta)
delta=np.clip(delta,-3.,3.)
lowfade=1-smooth(((np.degrees(EE)-(-58.))/-20.))                    # wrap reaches the jaw and nape onto the neck; fades out by el -78
delta=delta*lowfade
k=np.exp(-np.arange(-3,4)**2/(2*1.5**2));k/=k.sum()                   # smooth on the sphere grid
for ax in (0,1):delta=np.apply_along_axis(lambda r:np.convolve(np.concatenate([r[-3:],r,r[:3]]) if ax==1 else np.pad(r,3,mode='edge'),k,'valid'),ax,delta)
def wrap(Pw):
    d=Pw-HC;n=np.linalg.norm(d,axis=1,keepdims=True);u=d/np.maximum(n,1e-6)
    az=np.arctan2(u[:,0],-u[:,1]);el=np.arcsin(np.clip(u[:,2],-1,1))
    fi=(az-AZ[0])/np.radians(3.);fj=(el-EL[0])/np.radians(3.);i0=np.floor(fi).astype(int);j0=np.clip(np.floor(fj).astype(int),0,len(EL)-2);ti=fi-i0;tj=np.clip(fj-j0,0,1)
    nA=len(AZ);i0%=nA;i1=(i0+1)%nA
    D=(delta[j0,i0]*(1-ti)*(1-tj)+delta[j0,i1]*ti*(1-tj)+delta[j0+1,i0]*(1-ti)*tj+delta[j0+1,i1]*ti*tj)
    return Pw+u*D[:,None]
Hl=np.array([v.co[:] for v in H.data.vertices]);Ml=np.array([v.co[:] for v in mouth.data.vertices])
def band_w(P,z,tol):b=P[np.abs(P[:,2]-z)<tol];return float(b[:,0].max()-b[:,0].min()) if len(b) else np.nan
zl=float(spk[2]);ratio_ref=(Ml[:,0].max()-Ml[:,0].min())/band_w(Hl,zl,.01)
def placed(P):w=w_front(P)[:,None];return w*F_front(P)+(1-w)*wrap(base(P))
Hc=placed(Hl);Mc=placed(Ml);ratio_now=(Mc[:,0].max()-Mc[:,0].min())/band_w(Hc,mouthz,.3)
MOUTH_K=float(np.clip(ratio_ref/ratio_now,1.,1.6));rep['mouth_scale_up']=round(MOUTH_K,3);rep['mouth_width_ratio_ref_vs_before']=[round(ratio_ref,3),round(ratio_now,3)]
rep['wrap_delta_cm']=dict(min=round(float(delta.min()),2),median=round(float(np.median(delta)),2),max=round(float(delta.max()),2))
# ===================== C2: plain leather bends; metal pieces stay rigid =====================
rep['variant']='C2'
def taper(W):
    tz=smooth((mouthz-W[:,2])/(mouthz-151.5));ty=smooth((HC[1]-W[:,1])/4.);k_=1-.25*tz*ty
    W=W.copy();W[:,0]=eyex+(W[:,0]-eyex)*k_;return W
def M(P):w=w_front(P)[:,None];return taper(w*F_front(P)+(1-w)*wrap(base(P)))
def jac(p,eps=.004):
    J=np.zeros((3,3))
    for k_ in range(3):
        e=np.zeros(3);e[k_]=eps;J[:,k_]=(M(np.array([p+e]))[0]-M(np.array([p-e]))[0])/(2*eps)
    U,S,Vt=np.linalg.svd(J);R=U@Vt
    if np.linalg.det(R)<0:U[:,-1]*=-1;R=U@Vt
    return R,float(np.sqrt(S[0]*S[1]))
# 1. classify outer faces of the shell by try 1's metal channel
orm=[im for im in bpy.data.images if im.name.startswith('ORM_')][0];W_,H_=orm.size
px=np.empty(W_*H_*4,np.float32);orm.pixels.foreach_get(px);blue=px.reshape(H_,W_,4)[...,2];del px
bm=bmesh.new();bm.from_mesh(H.data);bm.faces.ensure_lookup_table();bm.verts.ensure_lookup_table();uvl=bm.loops.layers.uv.active
nF=len(bm.faces);metal=np.zeros(nF,bool)
for f in bm.faces:
    if f.material_index==1:continue
    u=sum(l[uvl].uv.x for l in f.loops)/len(f.loops);v=sum(l[uvl].uv.y for l in f.loops)/len(f.loops)
    metal[f.index]=blue[int(np.clip(v,0,1)*(H_-1)),int(np.clip(u,0,1)*(W_-1))]>.45
comp=-np.ones(nF,int);groups=[]
for f in bm.faces:
    if not metal[f.index] or comp[f.index]>=0:continue
    cid=len(groups);comp[f.index]=cid;st=[f];mem=[]
    while st:
        g=st.pop();mem.append(g.index)
        for e in g.edges:
            for h in e.link_faces:
                if metal[h.index] and comp[h.index]<0:comp[h.index]=cid;st.append(h)
    groups.append(mem)
big=[g for g in groups if len(g)>=40];rep['metal_faces']=int(metal.sum());rep['metal_groups']=len(groups);rep['pieces_lifted']=len(big)
# 2. build a piece object per group (verts, faces, UVs, material), keeping the Tripo frame
def piece_from(faces,name):
    vm={};verts=[];polys=[];uvs=[]
    for fi in faces:
        f=bm.faces[fi];idx=[]
        for l in f.loops:
            k_=l.vert.index
            if k_ not in vm:vm[k_]=len(verts);verts.append(l.vert.co[:])
            idx.append(vm[k_]);uvs.append(l[uvl].uv[:])
        polys.append(idx)
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],polys);uv=me.uv_layers.new();uv.data.foreach_set('uv',np.array(uvs).ravel())
    me.materials.append(H.data.materials[0]);[setattr(p,'use_smooth',True) for p in me.polygons]
    ob=bpy.data.objects.new(name,me);new.objects.link(ob);return ob,np.array(verts)
pieces=[]
for n_,g in enumerate(big):
    ob,V=piece_from(g,f'Piece {n_:03d}');sv=np.linalg.svd(V-V.mean(0),compute_uv=False)
    kind='pipe' if sv[0]/max(sv[1],1e-9)>5. else 'part'
    pieces.append(dict(ob=ob,V=V,kind=kind,c=V.mean(0),asp0=float(sv[1]/sv[0])))
# 3. lift them and fill the leather behind (the shell was closed: every boundary comes from a lift)
lift=set(i_ for g in big for i_ in g)
bmesh.ops.delete(bm,geom=[bm.faces[i_] for i_ in lift],context='FACES_ONLY')
bnd=[e for e in bm.edges if e.is_boundary];rep['hole_edges']=len(bnd)
res=bmesh.ops.holes_fill(bm,edges=bnd,sides=0);nf=res['faces']
if nf:bmesh.ops.triangulate(bm,faces=nf)
for f in bm.faces:
    if f.material_index not in (0,1):f.material_index=0
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
bm.faces.ensure_lookup_table();seen=set();kill=[]
for f in bm.faces:
    if f.index in seen:continue
    st=[f];isl=[];seen.add(f.index)
    while st:
        g=st.pop();isl.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen:seen.add(h.index);st.append(h)
    if len(isl)<300:kill+=isl
bmesh.ops.delete(bm,geom=kill,context='FACES');rep['leather_islands_removed_faces']=len(kill)
bnd=[e for e in bm.edges if e.is_boundary]
if bnd:
    r2=bmesh.ops.holes_fill(bm,edges=bnd,sides=0)
    if r2['faces']:bmesh.ops.triangulate(bm,faces=r2['faces'])
bm.to_mesh(H.data);bm.free();H.data.update()
bm=bmesh.new();bm.from_mesh(H.data);rep['leather_boundary_edges_after_fill']=sum(1 for e in bm.edges if e.is_boundary);bm.free()
# 4. bend the plain leather (shell, filler); lenses and rims ride the rigid front transform
for o in parts:
    if o is wheel or o is mouth:continue
    co=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',co);P=co.reshape(-1,3)
    w=w_front(P)[:,None] if o not in lenses.values() and 'riveted rim' not in o.name else np.ones((len(P),1))
    o.data.vertices.foreach_set('co',taper(w*F_front(P)+(1-w)*wrap(base(P))).ravel());o.data.update()
# chin: trim the leather below 0.8 cm under his chin at the front, close the cut as a floor
for o in (H,filler):
    bm=bmesh.new();bm.from_mesh(o.data)
    cut=[f for f in bm.faces if all(v.co.z<151.7 and v.co.y<HC[1]-2. for v in f.verts)]
    bmesh.ops.delete(bm,geom=cut,context='FACES');bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bnd=[e for e in bm.edges if e.is_boundary]
    if bnd:
        r3=bmesh.ops.holes_fill(bm,edges=bnd,sides=0)
        if r3['faces']:bmesh.ops.triangulate(bm,faces=r3['faces'])
    rep[f'chin_trim_faces_{o.name[:8]}']=len(cut);bm.to_mesh(o.data);bm.free();o.data.update()
# 5. seat every rigid piece: v' = M(c) + s R (v - c)
copper=bpy.data.materials.new('Fire copper • tube');copper.use_nodes=True;bc=copper.node_tree.nodes['Principled BSDF']
bc.inputs['Base Color'].default_value=(.72,.36,.20,1);bc.inputs['Metallic'].default_value=1.;bc.inputs['Roughness'].default_value=.3
def centerline(V,step):
    q=np.round(V/step).astype(int);_,ix=np.unique(q,axis=0,return_index=True);Pp=V[ix]
    if len(Pp)<3:return Pp
    n=len(Pp);Dm=np.linalg.norm(Pp[:,None]-Pp[None],axis=2);inT=np.zeros(n,bool);inT[0]=True;par=np.full(n,-1);best=Dm[0].copy();adj=[[] for _ in range(n)]
    for _ in range(n-1):
        b=np.where(inT,np.inf,best);k_=int(np.argmin(b));inT[k_]=True;p_=int(np.argmin(np.where(inT,Dm[k_],np.inf))) if par[k_]<0 else par[k_]
        adj[k_].append(p_);adj[p_].append(k_);upd=(~inT)&(Dm[k_]<best);best[upd]=Dm[k_][upd];par[upd]=k_
    def far(s0):
        d=np.full(n,-1.);d[s0]=0;st=[s0];pr=np.full(n,-1)
        while st:
            a=st.pop()
            for b_ in adj[a]:
                if d[b_]<0:d[b_]=d[a]+Dm[a,b_];pr[b_]=a;st.append(b_)
        return int(np.argmax(d)),pr
    a,_=far(0);b,pr=far(a);path=[b]
    while path[-1]!=a and pr[path[-1]]>=0:path.append(int(pr[path[-1]]))
    return Pp[path]
rr=[];pipes=0
for pc in pieces:
    ob,V,c=pc['ob'],pc['V'],pc['c'];R,s_=jac(c);Mc=M(np.array([c]))[0]
    if pc['kind']=='pipe':
        cl=centerline(V,.006)
        if len(cl)>=3:
            rad=float(np.median([np.min(np.linalg.norm(cl-v,axis=1)) for v in V[::7]]))*s_*1.15
            Wc=M(cl);cv=bpy.data.curves.new(ob.name+' tube','CURVE');cv.dimensions='3D';cv.bevel_depth=max(rad,.25);cv.bevel_resolution=4;cv.use_fill_caps=True
            sp=cv.splines.new('NURBS');sp.points.add(len(Wc)-1)
            for k_,q in enumerate(Wc):sp.points[k_].co=(*q,1.)
            sp.order_u=3;sp.use_endpoint_u=True
            to=bpy.data.objects.new(ob.name+' | copper tube',cv);new.objects.link(to);cv.materials.append(copper);bpy.data.objects.remove(ob);pipes+=1;continue
    Vw=Mc+s_*(V-c)@R.T;me=ob.data;me.vertices.foreach_set('co',Vw.ravel());me.update()
    sv=np.linalg.svd(Vw-Vw.mean(0),compute_uv=False);rr.append(round(float((sv[1]/sv[0])/pc['asp0']),3))
rep['pipes_resweept']=pipes;rep['pieces_rigid']=len(rr);rep['piece_roundness_worst']=round(min(min(x,1/x) for x in rr),3) if rr else None
# the grille + speaker + mouthpiece: one rigid piece, nose bridge to chin
Vm=np.array([v.co[:] for v in mouth.data.vertices]);cm=Vm.mean(0);Rm,_=jac(cm);hl=float(Vm[:,2].max()-Vm[:,2].min())
z_top=eyez-1.5;z_bot=152.5;sm=(z_top-z_bot)/hl;Mcm=M(np.array([cm]))[0];Mcm[0]=eyex;Mcm[2]=(z_top+z_bot)/2
Vmw=Mcm+sm*(Vm-cm)@Rm.T;mouth.data.vertices.foreach_set('co',Vmw.ravel());mouth.data.update();rep['grille_scale_cm_per_unit']=round(sm,2);rep['grille_height_cm']=round(z_top-z_bot,1)
# ship's wheel: rigid, from the bend at its axle
p=np.array(o.matrix_world.translation[:]) if False else np.array(wheel.matrix_world.translation[:]);Rw,sw=jac(p);R3=wheel.matrix_world.to_3x3().normalized();sc=wheel.matrix_world.to_scale()[0]
wheel.matrix_world=Matrix.Translation(Vector(M(np.array([p]))[0].tolist()))@Matrix(Rw.tolist()).to_4x4()@R3.to_4x4()@Matrix.Scale(sc*sw,4)
parts=[o for o in new.objects if o.type in('MESH','CURVE')]
for o in [o for o in parts if o.type=='CURVE']:
    me_=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));m_=bpy.data.objects.new(o.name,me_);new.objects.link(m_);me_.materials.append(copper);bpy.data.objects.remove(o)
parts=[o for o in new.objects if o.type=='MESH']
bpy.context.view_layer.update()
def lens_world(k_):
    co=np.array([v.co[:] for v in lenses[k_].data.vertices]);return co.mean(0),(co.max(0)-co.min(0))/2
cl_,el_=lens_world('L');cr_,er_=lens_world('R')
rep['lens_L_minus_eye_mm']=((cl_-eyeL)[[0,2]]*10).round(1).tolist();rep['lens_R_minus_eye_mm']=((cr_-eyeR)[[0,2]]*10).round(1).tolist()
rep['lens_size_cm']=[round(float(el_[0]*2),2),round(float(el_[2]*2),2)]
rims=[o for o in parts if 'riveted rim' in o.name];RV=[np.array([v.co[:] for v in o.data.vertices]) for o in rims]
inner_edges=sorted([float(r[:,0].min()) if r[:,0].mean()>eyex else float(r[:,0].max()) for r in RV])
rep['bridge_clear_between_rims_cm']=round(abs(max(r[:,0].min() for r in RV if r[:,0].mean()>eyex)-min(r[:,0].max() for r in RV if r[:,0].mean()<eyex)),2)
MV=np.array([v.co[:] for v in mouth.data.vertices]);c2=MV[np.abs(MV[:,0]-eyex)<.8];sp=c2[np.argmin(c2[:,1])]
rep['speaker_minus_mouth_mm']=[round(float(sp[0]-eyex)*10,1),round(float(sp[2]-mouthz)*10,1)];rep['speaker_front_of_lips_cm']=round(float(lips-sp[1]),2)
rep['wall_trim']='reverted: it thinned walls below 0.1 cm in 60 spots'
# cushions: refit every pad to fill the gap, touching the head (0.02 cm) and the shell (0.05 cm short), radially
FTc,_=full_tree(1.,np.zeros(3));dgc=bpy.context.evaluated_depsgraph_get();contact=[]
pads=[o for o in bpy.data.objects if o.type=='MESH' and any('inner cushions' in c.name for c in o.users_collection)]
for o in pads:
    if o.animation_data:
        for f in list(o.animation_data.drivers):
            if f.data_path in('hide_render','hide_viewport'):o.animation_data.drivers.remove(f)
    o.hide_render=False;o.hide_viewport=False
for o in pads:
    e=o.evaluated_get(dgc);me=e.to_mesh();n=len(me.vertices);co=np.empty(n*3);me.vertices.foreach_get('co',co);M=np.array(e.matrix_world);e.to_mesh_clear()
    if n!=len(o.data.vertices):continue
    P=co.reshape(-1,3)@M[:3,:3].T+M[:3,3];U=P-HC;Rr=np.linalg.norm(U,axis=1);U/=np.maximum(Rr,1e-6)[:,None]
    rk=np.full(n,np.nan);ri=np.full(n,np.nan)
    for i in range(n):
        u=Vector(U[i].tolist());h=HTr.ray_cast(c0+u*40.,-u,40.)
        if h[0] is not None:rk[i]=(h[0]-c0).length
        h=FTc.ray_cast(c0,u,80.)
        if h[0] is not None:ri[i]=(h[0]-c0).length
    ok=~(np.isnan(rk)|np.isnan(ri))
    if ok.sum()<4:continue
    hgt=Rr-rk;lo_,hi_=np.nanpercentile(hgt[ok],3),np.nanpercentile(hgt[ok],97);gap=ri-rk
    t_=np.clip((hgt-lo_)/max(1e-3,hi_-lo_),0,1);newh=.02+t_*np.clip(gap-.07,.05,None)
    D=np.where(ok[:,None],U*(newh-hgt)[:,None],0.)
    Dl=D@np.linalg.inv(M[:3,:3]).T;lc=np.empty(n*3);o.data.vertices.foreach_get('co',lc);o.data.vertices.foreach_set('co',(lc.reshape(-1,3)+Dl).ravel());o.data.update()
    contact.append((o.name,round(float(np.nanmin((Rr+(newh-hgt))[ok]-rk[ok])),2),round(float(np.nanmin(ri[ok]-(Rr+(newh-hgt))[ok])),2)))
rep['cushions_refit']=len(contact);rep['cushion_contact_head_shell_cm_worst']=[max(c[1] for c in contact),max(c[2] for c in contact)] if contact else None
rep['cushion_contact_all_touch']=bool(contact) and all(c[1]<=.15 and c[2]<=.15 for c in contact)
# clearance, through-shell, size, outline widths
bm=bmesh.new()
for o in parts:
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.transform(e.matrix_world);bm.from_mesh(me);e.to_mesh_clear()
AT=BVHTree.FromBMesh(bm);AV=np.array([v.co[:] for v in bm.verts]);bm.free();lo,hi=AV.min(0),AV.max(0)
FT,FV=full_tree(1.,np.zeros(3))
sel=np.where((HW>lo).all(1)&(HW<hi).all(1)&(HW[:,2]>153.)&~((HW[:,2]<156.)&(HW[:,1]>-4.)))[0][::3]        # neck behind the jaw exits the open bottom: not a penetration
Rh=outer_R(FT,c0,HW[sel],80.);rr=np.linalg.norm(HW[sel]-HC,axis=1);through=int(np.nansum((Rh-rr)<0))
TB_=HW[sel][(Rh-rr)<0];rep['through_where']=[np.percentile(TB_[:,i],[5,50,95]).round(1).tolist() for i in range(3)] if len(TB_) else None
rep['through_depth_cm_p95']=round(float(np.nanpercentile(rr-Rh,95)),2) if len(TB_) else 0
g=[]
for k_ in sel:
    p=Vector(HW[k_].tolist());n=Vector(HN[k_].tolist());h=AT.ray_cast(p+n*1e-3,n,10.)
    if h[0] is not None:g.append((h[0]-p).length)
g=np.array(g);rep['clearance_cm']=dict(n=int(len(g)),min=round(float(g.min()),2),p5=round(float(np.percentile(g,5)),2),median=round(float(np.median(g)),2),under_0_6=int((g<.6).sum()),through_outer=through)
rep['helmet_size_cm']=(hi-lo).round(1).tolist();rep['codex_helmet_size_cm']=[19.0,23.8,26.4];rep['chin_bottom_z']=round(float(lo[2]),1);rep['chin_below_menton_cm']=round(152.5-float(lo[2]),1)
earz=float(HW[(HW[:,2]>156)&(HW[:,2]<166)][np.argmax(np.abs(HW[(HW[:,2]>156)&(HW[:,2]<166)][:,0])),2])
LINES={'brow':eyez+2.5,'ear':earz,'mouth':mouthz,'jaw':153.5};wd={}
for nm,z in LINES.items():
    band=FV[np.abs(FV[:,2]-z)<.3];wd[nm]=round(float(band[:,0].max()-band[:,0].min()),2) if len(band) else None
rep['widths_C_cm']=wd;rep['widths_A_cm']={'brow':26.92,'ear':23.97,'mouth':24.03,'jaw':22.36}
cush=[o for o in bpy.data.objects if o.type=='MESH' and any('inner cushions' in c.name for c in o.users_collection) and not o.hide_render]
hidden=[]
for o in cush:
    Pc=wpts(o)[::5];Rc=outer_R(FT,c0,Pc,80.);rc=np.linalg.norm(Pc-HC,axis=1);out_=np.nanmean((Rc-rc)<0.15) if len(Pc) else 0
    if out_>.1:
        if o.animation_data:
            for f in list(o.animation_data.drivers):
                if f.data_path in('hide_render','hide_viewport'):o.animation_data.drivers.remove(f)
        o.hide_render=True;o.hide_viewport=True;hidden.append(o.name)
rep['cushions_hidden_outside_shell']=len(hidden);rep['cushions_kept']=len(cush)-len(hidden)
# LOD2 count (quick decimate of a merged copy)
dg2=bpy.context.evaluated_depsgraph_get();tot=0
bud={'Helmet_T1':2000,'Mouthpiece':220,'Shell filler':220,'Hub R':120,'Optic':32}
for o in parts:
    key=next((k_ for k_ in bud if o.name.startswith(k_)),None);n0=sum(len(p_.vertices)-2 for p_ in o.data.polygons);tot+=(min(n0,bud[key]) if key!='Hub R' else n0) if key else min(n0,20)
rep['LOD2_estimate_tris']=tot
rr_={o.name:round(aspect(o)/asp0[o.name],3) for o in roundp};rep['roundness_ratio_after_over_before']=rr_;rep['roundness_worst']=round(min(min(v,1/v) for v in rr_.values()),3)
# ---- bind and drivers
root=bpy.data.objects.new('Helmet T1 | root',None);new.objects.link(root)
for o in parts:o.parent=root
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];root.parent=arm;root.parent_type='BONE';root.parent_bone='head'
bpy.context.view_layer.update();root.matrix_world=Matrix();bpy.context.view_layer.update()
def drive(o,expr,jaw=False):
    for prop in ('hide_render','hide_viewport'):
        fc=o.driver_add(prop);d_=fc.driver;d_.type='SCRIPTED';d_.expression=expr
        v=d_.variables.new();v.name='hat';v.type='SINGLE_PROP';v.targets[0].id_type='SCENE';v.targets[0].id=s;v.targets[0].data_path='["Helmet"]'
        if jaw:
            v=d_.variables.new();v.name='jaw';v.type='SINGLE_PROP';v.targets[0].id_type='SCENE';v.targets[0].id=s;v.targets[0].data_path='["Lower piece"]'
for o in parts:drive(o,'not (hat and jaw)' if o is mouth else 'not hat',o is mouth)
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
print('FIT5',json.dumps(rep))
