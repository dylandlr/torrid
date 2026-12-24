"""Method 3 fit (coordinator 03:40-03:45Z): try 1's OUTER surface moves only by one uniform scale and placement;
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
rimm=mat('Antique brass • riveted rim',(.55,.40,.18),1.,.32)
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
if os.environ.get('FIT3_DEBUG'):
    for sc in (30.,34.,40.):
        T=placement(sc,0.);L=(HW-T)/sc;m=(L>OLO).all(1)&(L<OHI).all(1)&(L[:,2]>OLO[2]+1./sc);idx=np.where(m)[0][::6]
        cc=Vector(((eyex-T[0])/sc,float((OLO[1]+OHI[1])/2),(eyez+2.-T[2])/sc));R=outer_R(OT_L,cc,L[idx],2.);r=np.linalg.norm(L[idx]-np.array(cc[:]),axis=1)
        bad=idx[(~np.isnan(R))&((R-r)<0)];Wb=HW[bad]
        print('DEBUG s',sc,'T',T.round(2).tolist(),'cc_world',[round(eyex,2),round(float(cc[1]*sc+T[1]),2),round(eyez+2,2)],'n_bad',len(bad),
              'bad x/y/z pct',[np.percentile(Wb[:,i],[5,50,95]).round(1).tolist() for i in range(3)] if len(bad) else None,
              'bbox_world',[(OLO*sc+T).round(1).tolist(),(OHI*sc+T).round(1).tolist()],flush=True)
    raise SystemExit
# ---- s_min: coarse-to-fine over scale and fore/aft
trials=[];best=None
for sc in np.arange(26.,44.01,1.):
    for dy in (-1.,0.,1.5,3.,4.5):
        ok,d,T=feasible(sc,dy,True);trials.append(d)
        if ok and best is None:best=(sc,dy)
    if best:break
if best is None:best=(40.,0.);rep['note']='no scale up to 40 cm/unit cleared the head'
lo_s=best[0]-1.;hi_s=best[0]
for _ in range(5):
    mid=(lo_s+hi_s)/2
    if feasible(mid,best[1]):hi_s=mid
    else:lo_s=mid
S=hi_s;ok,d,T=feasible(S,best[1],True);rep['s_min_cm_per_unit']=round(S,2);rep['fit_check']=d;rep['trials']=trials[-6:]
rep['codex_scale_ref']=[28.3,30.0,26.9]
# ---- apply the uniform scale + placement
G=Matrix.Translation(Vector(T.tolist()))@Matrix.Scale(S,4)
for o in parts:
    if o is wheel:o.matrix_world=G@o.matrix_world;continue
    o.data.transform(G)
bpy.context.view_layer.update()
def lens_world(k):
    co=np.array([v.co[:] for v in lenses[k].data.vertices]);return co.mean(0),(co.max(0)-co.min(0))/2
for k in 'LR':
    c,_=lens_world(k);rep[f'A_lens_{k}_minus_eye_mm']=((c-(eyeL if k=='L' else eyeR))[[0,2]]*10).round(1).tolist()
# ---- outline widths (front silhouette of the outer surface) at brow, ear, mouth, jaw lines
earz=float(HW[(HW[:,2]>156)&(HW[:,2]<166)][np.argmax(np.abs(HW[(HW[:,2]>156)&(HW[:,2]<166)][:,0])),2])
LINES={'brow':eyez+2.5,'ear':earz,'mouth':mouthz,'jaw':152.5+1.}
def widths():
    t,V=outer_tree(1.,np.zeros(3));out={}
    for nm,z in LINES.items():
        band=V[np.abs(V[:,2]-z)<.3];out[nm]=round(float(band[:,0].max()-band[:,0].min()),2) if len(band) else None
    return out
WA=widths();rep['widths_A_cm']=WA;rep['ear_line_z']=round(earz,1)
# ---- variant B: rigid eye-group shift with falloff (outer and inner alike)
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
if VAR=='B':
    groups=[]
    for k,tgt in (('L',eyeL),('R',eyeR)):
        c,ext=lens_world(k);R1=float(max(ext[0],ext[2]))*1.3;groups.append((c,R1,np.array([tgt[0]-c[0],0.,tgt[2]-c[2]])))
    def shift(P,R2=4.5):
        D=np.zeros_like(P)
        for c,R1,t in groups:
            d=P-c;r=np.hypot(d[:,0],d[:,2]);w=1-smooth((r-R1)/R2);wy=1-smooth((P[:,1]-(c[1]+4.))/3.)
            D+=(w*wy)[:,None]*t
        return P+D
    R2=4.5
    for attempt in range(4):
        snap={o.name:np.array([v.co[:] for v in o.data.vertices]) for o in parts if o is not wheel}
        for o in parts:
            if o is wheel:continue
            co=shift(snap[o.name],R2);o.data.vertices.foreach_set('co',co.ravel());o.data.update()
        WB=widths();dmax=max(abs(WB[k]-WA[k]) for k in WA if WA[k] and WB[k])
        rep['widths_B_cm']=WB;rep['B_falloff_cm']=R2;rep['B_outline_change_max_mm']=round(dmax*10,1)
        if dmax<.3:break
        for o in parts:
            if o is wheel:continue
            o.data.vertices.foreach_set('co',snap[o.name].ravel());o.data.update()
        R2*=.7
    rep['B_shift_cm']={k:(g[2][[0,2]]).round(2).tolist() for k,g in zip('LR',groups)}
    for k in 'LR':
        c,_=lens_world(k);rep[f'B_lens_{k}_minus_eye_mm']=((c-(eyeL if k=='L' else eyeR))[[0,2]]*10).round(1).tolist()
# ---- mouthpiece: report; shift rigidly only if > 3 mm off
MV=np.array([v.co[:] for v in mouth.data.vertices]);c2=MV[np.abs(MV[:,0]-eyex)<.8];sp=c2[np.argmin(c2[:,1])]
off=np.array([sp[0]-eyex,sp[2]-mouthz]);rep['speaker_minus_mouth_mm']=(off*10).round(1).tolist();rep['speaker_front_of_lips_cm']=round(float(lips-sp[1]),2)
if np.abs(off).max()>.3:
    d=P=None;t_=np.array([-off[0],0.,-off[1]]);ctr=sp
    for o in (mouth,):
        co=np.array([v.co[:] for v in o.data.vertices]);co+=t_;o.data.vertices.foreach_set('co',co.ravel());o.data.update()
    rep['mouthpiece_shift_mm']=(t_[[0,2]]*10).round(1).tolist()
else:rep['mouthpiece_shift_mm']=[0.,0.]
# ---- inner carve: push inner-surface vertices outward to the clearance target, keeping a 0.4 cm wall
hb=bmesh.new();me=head.evaluated_get(dg).to_mesh();me.transform(head.matrix_world);hb.from_mesh(me);HT=BVHTree.FromBMesh(hb);hb.free()
cush=[o for o in bpy.data.objects if o.type=='MESH' and any('inner cushions' in c.name for c in o.users_collection)]
for o in cush:                          # the lower pads follow Codex's jaw: hidden here, refit later
    if any(k in o.name.lower() for k in ('jaw','cheek','wing','mastoid')):
        if o.animation_data:
            for f in list(o.animation_data.drivers):
                if f.data_path in('hide_render','hide_viewport'):o.animation_data.drivers.remove(f)
        o.hide_render=True;o.hide_viewport=True
FT,FV=full_tree(1.,np.zeros(3));FLO,FHI=FV.min(0),FV.max(0);CCW=Vector((float(eyex),float((FLO[1]+FHI[1])/2),float(eyez+2.)))
ear_c=np.array([0.,float(HW[np.argmax(np.abs(HW[:,0]))][1]),earz])
bm=bmesh.new();bm.from_mesh(H.data);bm.verts.ensure_lookup_table();bm.normal_update()
innerv=[v for v in bm.verts if any(f.material_index==1 for f in v.link_faces)]
disp={};walls=[]
for v in innerv:
    p=v.co;hit=HT.find_nearest(p)
    if hit[0] is None:continue
    gap=(p-hit[0]).length;n_out=-v.normal                   # inner normals face the head
    ear=abs(p.x)>7. and abs(p.z-earz)<4.
    tgt=.6 if ear else 1.0
    Rv=outer_R(FT,CCW,np.array([p[:]]),80.)[0];wall=(Rv-(p-CCW).length) if not np.isnan(Rv) else 2.;walls.append(wall)
    if gap<tgt:disp[v.index]=n_out*min(tgt-gap,max(0.,wall-.4))
for _ in range(6):                                        # smooth the displacement over the inner surface
    nd={}
    for i,dv in disp.items():
        v=bm.verts[i];acc=dv.copy();c_=1
        for e in v.link_edges:
            o_=e.other_vert(v).index
            if o_ in disp:acc+=disp[o_];c_+=1
        nd[i]=acc/c_ if dv.length<acc.length/c_ else dv
    disp=nd
for i,dv in disp.items():bm.verts[i].co+=dv
bm.to_mesh(H.data);bm.free();H.data.update()
rep['inner_carve_verts']=len(disp);rep['wall_cm_before']=dict(p1=round(float(np.percentile(walls,1)),2),median=round(float(np.median(walls)),2))
# ---- clearance after carve: skin to the nearest helmet surface (all parts), and through-shell check
bm=bmesh.new()
for o in parts:
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.transform(e.matrix_world);bm.from_mesh(me);e.to_mesh_clear()
AT=BVHTree.FromBMesh(bm);AV=np.array([v.co[:] for v in bm.verts]);bm.free();lo,hi=AV.min(0),AV.max(0)
sel=np.where((HW>lo).all(1)&(HW<hi).all(1)&(HW[:,2]>153.))[0][::3]
Rh=outer_R(FT,CCW,HW[sel],80.);rh=np.linalg.norm(HW[sel]-np.array(CCW[:]),axis=1);through=int(np.nansum((Rh-rh)<0))
g=[]
for k in sel:
    p=Vector(HW[k].tolist());n=Vector(HN[k].tolist());h=AT.ray_cast(p+n*1e-3,n,10.)
    if h[0] is not None:g.append((h[0]-p).length)
g=np.array(g);rep['clearance_cm']=dict(n=int(len(g)),min=round(float(g.min()),2),p5=round(float(np.percentile(g,5)),2),median=round(float(np.median(g)),2),under_0_5=int((g<.5).sum()),through_outer=through)
rep['helmet_size_cm']=(hi-lo).round(1).tolist();rep['codex_helmet_size_cm']=[19.0,23.8,26.4]
rep['chin_bottom_z']=round(float(lo[2]),1);rep['chin_hangs_below_menton_cm']=round(152.5-float(lo[2]),1)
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
print('FIT3',json.dumps(rep))
