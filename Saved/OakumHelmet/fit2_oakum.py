"""Round 2 face fit of the rebuilt helmet on Oakum (the Warden), on a COPY of Codex's file.
blender -b OakumLeather_src.blend -P fit2_oakum.py -- work/t1_fix.blend work/Helmet_fit2.blend export_dir work/face.json
Steps (all distances in the scene's cm):
1. Place: per-axis scale near Codex's helmet size; the lens line on the eye line; the crown over the head top.
2. Face warps on every part: the lens openings move onto the eye centres and shrink to 85 %; the speaker moves onto
   the mouth. Smooth falloff, front of the helmet only.
3. Clearance warp: a smooth spatial field from head, hair-mesh and cushion constraints. Target 1.2 cm off the skin;
   it pushes out anywhere under 0.8 cm and tightens only over the cranium. Iterated.
4. Codex's cushions (08) and neck support (09) stay on and are measured against the new shell; Codex's helmet (04) is
   excluded in this copy (the render script can switch it back for the comparison views).
5. Head-bone bind, 'not hat' / 'not (hat and jaw)' drivers, LOD0/1/2 (<=40k/15k/5k), FBX.
Writes FIT2 json with every fit measure."""
import bpy,bmesh,sys,math,os,json
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
bpy.context.preferences.filepaths.save_version=0
a=sys.argv[sys.argv.index('--')+1:];SRC,OUT,EXP,FACE=a[0],a[1],a[2],a[3];os.makedirs(EXP,exist_ok=True)
F=json.load(open(FACE));s=bpy.context.scene;rep={}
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
# ---- append the helmet, turn curves into meshes
with bpy.data.libraries.load(SRC,link=False) as (src,dst):dst.collections=['Helmet T1']
new=dst.collections[0];s.collection.children.link(new);bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
for o in list(new.all_objects):
    if o.type=='CURVE':
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg);m=bpy.data.objects.new(o.name,me);new.objects.link(m);m.matrix_world=o.matrix_world
        for mt in o.data.materials:
            if mt and mt.name not in [x.name for x in me.materials]:me.materials.append(mt)
        bpy.data.objects.remove(o)
parts=[o for o in new.all_objects if o.type=='MESH']
wheel=[o for o in parts if o.name.startswith('Hub R')][0]
rigid=[wheel]
lensL=[o for o in parts if o.name.startswith('Optic L | dark lens')][0];lensR=[o for o in parts if o.name.startswith('Optic R | dark lens')][0]
mouth=[o for o in parts if o.name.startswith('Mouthpiece')][0]
shell=[o for o in parts if o.name.startswith('Helmet_T1') or o.name.startswith('Shell filler') or o.name.startswith('Mouthpiece')]
# speaker: front-most mouthpiece point near the centre line (local)
MV=np.array([(mouth.matrix_world@v.co)[:] for v in mouth.data.vertices])
cen=MV[np.abs(MV[:,0])<.03];spk=cen[np.argmin(cen[:,1])]
cL=np.array(lensL.matrix_world.translation[:]);cR=np.array(lensR.matrix_world.translation[:])
lens_local=(cL+cR)/2;rep['lens_local']=lens_local.round(4).tolist();rep['speaker_local']=spk.round(4).tolist()
# ---- 1 place
eyeL=np.array(F['eye_L']);eyeR=np.array(F['eye_R']);eyez=(eyeL[2]+eyeR[2])/2;eyex=(eyeL[0]+eyeR[0])/2
S=np.array([28.,32.,(F['head_top_z']+2.0-eyez)/(0.4907-lens_local[2])])
T=np.array([eyex,0.,eyez-S[2]*lens_local[2]]);T[1]=F['head_back_y']+0.66-S[1]*0.3966
rep['scale_xyz']=S.round(3).tolist();rep['codex_scale_ref']=[28.3,30.0,26.9]
def G(P):return P*S+T
for o in parts:
    if o in rigid:
        loc=G(np.array(o.matrix_world.translation[:]));sm=float(np.mean(S));R3=o.matrix_world.to_3x3().normalized()
        o.matrix_world=Matrix.Translation(Vector(loc.tolist()))@R3.to_4x4()@Matrix.Scale(sm*o.matrix_world.to_scale()[0],4)
        continue
    me=o.data
    if me.users>1:o.data=me=me.copy()
    co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    M=np.array(o.matrix_world);co=co@M[:3,:3].T+M[:3,3];co=G(co)
    me.vertices.foreach_set('co',co.ravel());me.update();o.matrix_world=Matrix()
bpy.context.view_layer.update()
# ---- 2 face warps (analytic, on vertices; rigid parts move with their origin)
def lens_world(o):
    co=np.array([v.co[:] for v in o.data.vertices]);return co.mean(0),(co.max(0)-co.min(0))/2
cLw,eL=lens_world(lensL);cRw,eR=lens_world(lensR)
spw=G(spk)
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def face_warp(P):
    D=np.zeros_like(P)
    for c,ext,tgt in ((cLw,eL,eyeL),(cRw,eR,eyeR)):
        R1=float(max(ext[0],ext[2]))*1.15;R2=R1+2.2
        d=P-c;r=np.hypot(d[:,0],d[:,2]);w=1-smooth((r-R1)/(R2-R1));wy=1-smooth((P[:,1]-(c[1]+3.))/3.)
        t=np.array([tgt[0]-c[0],0.,tgt[2]-c[2]]);sc=np.zeros_like(P);sc[:,0]=d[:,0]*(0.85-1);sc[:,2]=d[:,2]*(0.85-1)
        D+=(w*wy)[:,None]*(t+sc)
    R1,R2=2.5,6.0;d=P-spw;r=np.hypot(d[:,0],d[:,2]);w=1-smooth((r-R1)/(R2-R1));wy=1-smooth((P[:,1]-(spw[1]+4.))/3.)
    mouthz=float(np.mean([z for z,y in F['profile_front_y'] if 155.5<=z<=157.5]))
    D+=(w*wy)[:,None]*np.array([0.-spw[0],0.,mouthz-spw[2]])
    zc=mouthz;below=np.clip((zc-P[:,2])/1.,0,None)   # cm below the mouth line
    D[:,2]+=np.where(P[:,2]<zc,(zc-P[:,2])*0.20,0.)        # jaw 20 % shorter: chin 1.5-2 cm under the menton instead of 3.6
    return P+D
rep['mouth_target_z']=round(float(np.mean([z for z,y in F['profile_front_y'] if 155.5<=z<=157.5])),2)
for o in parts:
    if o in rigid:
        p=face_warp(np.array([o.matrix_world.translation[:]]))[0];o.matrix_world=Matrix.Translation(Vector(p.tolist())-o.matrix_world.translation)@o.matrix_world;continue
    co=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',co);co=face_warp(co.reshape(-1,3));o.data.vertices.foreach_set('co',co.ravel());o.data.update()
bpy.context.view_layer.update()
# ---- 3 clearance warp
dg=bpy.context.evaluated_depsgraph_get()
def wpts(o,normals=False):
    e=o.evaluated_get(dg);me=e.to_mesh();n=len(me.vertices);co=np.empty(n*3);me.vertices.foreach_get('co',co);M=np.array(e.matrix_world)
    P=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    if normals:
        nv=np.empty(n*3);me.vertex_normals.foreach_get('vector',nv);N=nv.reshape(-1,3)@np.linalg.inv(M[:3,:3]);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    e.to_mesh_clear();return (P,N) if normals else P
head=bpy.data.objects['OC   /   Seed3D HD'];HW,HN=wpts(head,True)
hairs=[o for o in bpy.data.objects if o.type=='MESH' and ('Hairline' in o.name or 'beard' in o.name.lower())]
cush_all=[o for o in bpy.data.objects if o.type=='MESH' and any('inner cushions' in c.name for c in o.users_collection)]
lower=('jaw','cheek','wing','mastoid')                     # Codex's lower pads follow his wider jaw: hidden in this copy, refit next round
cush=[o for o in cush_all if not any(k in o.name.lower() for k in lower)]
for o in cush_all:
    if o not in cush:
        if o.animation_data:
            for f in list(o.animation_data.drivers):
                if f.data_path in('hide_render','hide_viewport'):o.animation_data.drivers.remove(f)
        o.hide_render=True;o.hide_viewport=True
rep['cushions_hidden_lower']=sorted(o.name for o in cush_all if o not in cush)
nape=[o for o in bpy.data.objects if o.type=='MESH' and any('Neck support' in c.name for c in o.users_collection)]
HC=np.vstack([wpts(o) for o in hairs]) if hairs else np.zeros((0,3))
CU=np.vstack([wpts(o) for o in cush]) if cush else np.zeros((0,3))
rep['hair_proxies']=[o.name for o in hairs];rep['cushions']=len(cush);rep['neck_support_parts']=len(nape)
def tree():
    bm=bmesh.new()
    for o in shell:
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.transform(e.matrix_world);bm.from_mesh(me);e.to_mesh_clear()
    t=BVHTree.FromBMesh(bm);V=np.array([v.co[:] for v in bm.verts]);bm.free();return t,V
t0,V0=tree();slo,shi=V0.min(0),V0.max(0)
inside=lambda P:(P>slo).all(1)&(P<shi).all(1)
sel=np.where(inside(HW)&(HW[:,2]>slo[2]+1.5))[0][::3]
cc=Vector((float(eyex),float((slo[1]+shi[1])/2),float(eyez+2.)))
def meas(t):
    out=[]
    for k in sel:
        p=Vector(HW[k].tolist());n=Vector(HN[k].tolist())
        h=t.ray_cast(p+n*1e-3,n,10.)
        if h[0] is not None:out.append((k,(h[0]-p).length,h[0],'head'));continue
        dc=p-cc;L_=dc.length
        if L_<1e-3:continue
        h=t.ray_cast(cc,dc/L_,L_)
        if h[0] is not None:out.append((k,-(p-h[0]).length-0.8,h[0],'head'))      # shell lies between centre and skin: skin is through it
    for P_,tag,need in ((HC[inside(HC)][::4],'hair',0.3),(CU[inside(CU)][::3],'cushion',0.05)):
        for q in P_:
            p=Vector(q.tolist());d=(p-cc).normalized();h=t.ray_cast(p+d*1e-3,d,10.)
            if h[0] is not None:out.append((-1,(h[0]-p).length-need+1.2 if tag!='head' else 0,h[0],tag,d[:]))
            else:
                h=t.ray_cast(p,-d,10.)
                if h[0] is not None:out.append((-1,-(h[0]-p).length-0.8-need+1.2,h[0],tag,d[:]))
    return out
eye_z=eyez+1.;face_y=float(np.percentile(HW[:,1],12))
TARGET=1.2;SIG=2.5;Gd=1.0
def reaim(P):
    D=np.zeros_like(P)
    for o,tgt in ((lensL,eyeL),(lensR,eyeR)):
        c,ext=lens_world(o);R1=float(max(ext[0],ext[2]))*1.15;R2=R1+2.2
        d=P-c;r=np.hypot(d[:,0],d[:,2]);w=1-smooth((r-R1)/(R2-R1));wy=1-smooth((P[:,1]-(c[1]+3.))/3.)
        D+=(w*wy)[:,None]*np.array([tgt[0]-c[0],0.,tgt[2]-c[2]])
    MV=np.array([v.co[:] for v in mouth.data.vertices]);c2=MV[np.abs(MV[:,0]-float(eyex))<.8];sp=c2[np.argmin(c2[:,1])]
    d=P-sp;r=np.hypot(d[:,0],d[:,2]);w=1-smooth((r-2.5)/3.5);wy=1-smooth((P[:,1]-(sp[1]+4.))/3.)
    D+=(w*wy)[:,None]*np.array([float(eyex)-sp[0],0.,rep['mouth_target_z']-sp[2]])
    return P+D
for it in range(7):
    if it==4:
        for o in parts:
            if o in rigid:continue
            co=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',co);co=reaim(co.reshape(-1,3));o.data.vertices.foreach_set('co',co.ravel());o.data.update()
        bpy.context.view_layer.update()
    t,V=tree();cl=meas(t);hs=np.array([c[1] for c in cl if c[3]=='head'])
    rep[f'it{it}']=dict(n=int(len(hs)),min=round(float(hs.min()),2),p5=round(float(np.percentile(hs,5)),2),median=round(float(np.median(hs)),2),inside=int((hs<0).sum()),
        hair_or_cushion_short=int(sum(1 for c in cl if c[3]!='head' and c[1]<1.2)))
    if it==6:break
    lo_=slo-8;dims=np.ceil((shi+8-lo_)/Gd).astype(int)+1;acc=np.zeros(tuple(dims)+(3,));wsum=np.zeros(tuple(dims))
    r=int(np.ceil(3*SIG/Gd));ax=np.arange(-r,r+1)*Gd;gx,gy,gz=np.meshgrid(ax,ax,ax,indexing='ij');Wk=np.exp(-(gx**2+gy**2+gz**2)/(2*SIG**2))
    for c in cl:
        k,h,q,tag=c[:4]
        if tag=='head':
            crown=HW[k,1]>face_y+1.5;n=HN[k]          # tighten anywhere behind the face plate (sides, ears, cranium)
        else:
            crown=False;n=np.array(c[4])
        d=TARGET-h
        if d<0 and (not crown or it>=4):continue
        d=max(d,-3.);cidx=np.round((np.array(q[:])-lo_)/Gd).astype(int)
        if (cidx<r).any() or (cidx+r+1>dims).any():continue
        sl=tuple(slice(cidx[i]-r,cidx[i]+r+1) for i in range(3));acc[sl]+=Wk[...,None]*(d*n);wsum[sl]+=Wk
    field=acc/(wsum[...,None]+(.15 if it<4 else .08))
    def warp(P):
        f=(P-lo_)/Gd;i0=np.clip(np.floor(f).astype(int),0,dims-2);fr=np.clip(f-i0,0,1);out=np.zeros_like(P)
        for dx in (0,1):
            for dy in (0,1):
                for dz in (0,1):
                    w=(fr[:,0] if dx else 1-fr[:,0])*(fr[:,1] if dy else 1-fr[:,1])*(fr[:,2] if dz else 1-fr[:,2]);out+=w[:,None]*field[i0[:,0]+dx,i0[:,1]+dy,i0[:,2]+dz]
        return P+out
    for o in parts:
        if o in rigid:
            p=warp(np.array([o.matrix_world.translation[:]]))[0];o.matrix_world=Matrix.Translation(Vector(p.tolist())-o.matrix_world.translation)@o.matrix_world;continue
        co=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',co);co=warp(co.reshape(-1,3));o.data.vertices.foreach_set('co',co.ravel());o.data.update()
    bpy.context.view_layer.update()
rep['clearance_before_final_aim_cm']=rep['it6']
for o in parts:
    if o in rigid:continue
    co=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',co);co=reaim(co.reshape(-1,3));o.data.vertices.foreach_set('co',co.ravel());o.data.update()
bpy.context.view_layer.update()
t,V=tree();cl=meas(t);hs=np.array([c[1] for c in cl if c[3]=='head'])
rep['clearance_cm']=dict(n=int(len(hs)),min=round(float(hs.min()),2),p5=round(float(np.percentile(hs,5)),2),median=round(float(np.median(hs)),2),inside=int((hs<0).sum()))

# ---- fit marks
cLw,eL=lens_world(lensL);cRw,eR=lens_world(lensR)
rep['lens_vs_eye_mm']={'L':((cLw-eyeL)[[0,2]]*10).round(1).tolist(),'R':((cRw-eyeR)[[0,2]]*10).round(1).tolist()}
rep['lens_front_of_lashline_cm']={'L':round(float(eyeL[1]-cLw[1]),2),'R':round(float(eyeR[1]-cRw[1]),2)}
rep['lens_size_cm']={'L':(eL[[0,2]]*2).round(2).tolist(),'R':(eR[[0,2]]*2).round(2).tolist()}
MV=np.array([v.co[:] for v in mouth.data.vertices]);c2=MV[np.abs(MV[:,0]-float(eyex))<.8];sp2=c2[np.argmin(c2[:,1])]
rep['speaker_vs_mouth_mm']=[round(float(sp2[0]-eyex)*10,1),round(float(sp2[2]-rep['mouth_target_z'])*10,1)]
lips=[y for z,y in F['profile_front_y'] if 154.<=z<=159.];rep['speaker_front_of_lips_cm']=round(float(min(lips)-sp2[1]),2)
t,V=tree();lo2,hi2=V.min(0),V.max(0);rep['helmet_size_cm']=(hi2-lo2).round(1).tolist();rep['codex_helmet_size_cm']=[19.0,23.8,26.4]
rep['chin_bottom_z']=round(float(lo2[2]),1);rep['menton_z']=152.5
# cushions and neck support against the new shell (distance from each cushion vertex outward to the shell)
def gap(P,tag):
    g=[]
    for q in P[::5]:
        p=Vector(q.tolist());d=(p-cc).normalized();h=t.ray_cast(p+d*1e-3,d,10.)
        if h[0] is not None:g.append((h[0]-p).length)
        else:
            h=t.ray_cast(p,-d,10.)
            if h[0] is not None:g.append(-(h[0]-p).length)
    g=np.array(g) if g else np.array([np.nan]);return dict(n=int(len(g)),min=round(float(np.nanmin(g)),2),median=round(float(np.nanmedian(g)),2),outside=int((g<0).sum()))
rep['cushion_to_shell_cm']=gap(CU[inside(CU)],'cushion')
NP=np.vstack([wpts(o) for o in nape]) if nape else np.zeros((1,3))
rep['nape_to_shell_cm']=gap(NP[inside(NP)],'nape') if inside(NP).any() else 'outside the shell bbox'
# head-to-cushion gap (does the helmet rest on the cushions?)
hb=bmesh.new();me=head.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();me.transform(head.matrix_world);hb.from_mesh(me);ht=BVHTree.FromBMesh(hb);hb.free()
dd=[ht.find_nearest(Vector(q.tolist()))[3] for q in CU[::7]] if len(CU) else [np.nan]
rep['cushion_to_head_cm']=dict(min=round(float(np.min(dd)),2),median=round(float(np.median(dd)),2))
# ---- bind, drivers
root=bpy.data.objects.new('Helmet T1 | root',None);new.objects.link(root)
for o in parts:o.parent=root
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];root.parent=arm;root.parent_type='BONE';root.parent_bone='head'
bpy.context.view_layer.update();root.matrix_world=Matrix();bpy.context.view_layer.update()
for o in parts:o.matrix_parent_inverse=root.matrix_world.inverted()
bpy.context.view_layer.update()
def drive(o,expr,jaw=False):
    for prop in ('hide_render','hide_viewport'):
        fc=o.driver_add(prop);d=fc.driver;d.type='SCRIPTED';d.expression=expr
        v=d.variables.new();v.name='hat';v.type='SINGLE_PROP';v.targets[0].id_type='SCENE';v.targets[0].id=s;v.targets[0].data_path='["Helmet"]'
        if jaw:
            v=d.variables.new();v.name='jaw';v.type='SINGLE_PROP';v.targets[0].id_type='SCENE';v.targets[0].id=s;v.targets[0].data_path='["Lower piece"]'
for o in parts:drive(o,'not (hat and jaw)' if o is mouth else 'not hat',o is mouth)
# ---- LODs
budget={'LOD0':{'Helmet_T1':27500,'Mouthpiece':4000,'Shell filler':4200,'Hub R':2600,'Optic':400},
        'LOD1':{'Helmet_T1':10000,'Mouthpiece':1500,'Shell filler':1600,'Hub R':1000,'Optic':200},
        'LOD2':{'Helmet_T1':2000,'Mouthpiece':220,'Shell filler':220,'Hub R':120,'Optic':32}}
lods={}
for L,bud in budget.items():
    lc=bpy.data.collections.new(f'Helmet T1 {L}');s.collection.children.link(lc);total=0
    for o in parts:
        key=[k for k in bud if o.name.startswith(k)][0];dg2=bpy.context.evaluated_depsgraph_get()
        sub=o.modifiers.get('Smooth')
        if sub:sub.show_render=sub.show_viewport=False;dg2=bpy.context.evaluated_depsgraph_get()
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg2),depsgraph=dg2);c=bpy.data.objects.new(f'{o.name} {L}',me);lc.objects.link(c);c.matrix_world=o.matrix_world
        if sub:sub.show_render=sub.show_viewport=True
        n0=sum(len(p.vertices)-2 for p in me.polygons)
        if n0>bud[key]:
            dm=c.modifiers.new('Dec','DECIMATE');dm.ratio=bud[key]/n0;dg3=bpy.context.evaluated_depsgraph_get()
            me2=bpy.data.meshes.new_from_object(c.evaluated_get(dg3),depsgraph=dg3);c.modifiers.remove(dm);om=c.data;c.data=me2;bpy.data.meshes.remove(om)
        total+=sum(len(p.vertices)-2 for p in c.data.polygons)
    lods[L]=total
    bpy.ops.object.select_all(action='DESELECT')
    for c in lc.objects:c.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(EXP,f'SM_OakumHelmet_R2_{L}.fbx'),use_selection=True,apply_unit_scale=True,mesh_smooth_type='FACE',add_leaf_bones=False,path_mode='COPY',embed_textures=False)
    lc.hide_render=True;lc.hide_viewport=True
rep['lods']=lods
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
print('FIT2',json.dumps(rep))
