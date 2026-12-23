"""Fix fal try 1 for Oakum (coordinator's 5 faults), on work/t1_base.blend -> work/t1_fix.blend.
blender -b work/t1_base.blend -P fix_t1.py -- work/radial.npz work/t1_fix.blend
1 shell: radial filler panel closes the jaw cutaway and temple slits (gaps with |az|<=128, el>=-62, not the eyes);
  the back opening keeps the reference's size (|az|>128 stays open). Pebbled near-black leather, tucked 3 mm under the shell.
2 right hub: melted spoked wheel flattened into a clean seat; new spoked wheel as its own part, pivot on its axle (local Z).
3 back cavity: inward-facing faces smoothed and given a plain near-black rough 'Recess' material.
4 eyes: dark glass lenses (opaque) recessed 10 mm, pale brass rims; left/right made identical by mirroring the averaged fit.
5 leather: Tripo material split by a brass mask: leather darker, desaturated, rougher, weaker grain; brass brighter, metallic.
Also: mouthpiece separated as its own object."""
import bpy,bmesh,sys,math
import numpy as np
from mathutils import Vector,Matrix
a=sys.argv[sys.argv.index('--')+1:];NPZ,OUT=a[0],a[1]
s=bpy.context.scene;H=bpy.data.objects['Helmet_T1']
z=np.load(NPZ);R=z['R'];NN=z['N'];AZ=z['AZ'];EL=z['EL'];C=Vector(z['c'].tolist())
col=bpy.data.collections.new('Helmet T1');s.collection.children.link(col)
for c in list(H.users_collection):c.objects.unlink(H)
col.objects.link(H)
def d_of(az,el):
    a_,e=math.radians(az),math.radians(el);return Vector((math.sin(a_)*math.cos(e),-math.cos(a_)*math.cos(e),math.sin(e)))
def frame(n):
    zz=n.normalized();x=Vector((0,0,1)).cross(zz)
    if x.length<1e-6:x=Vector((1,0,0))
    x.normalize();y=zz.cross(x);return Matrix((x,y,zz)).transposed()
def mat(name,base,metal,rough,spec=.5):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*base,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
    b.inputs['Specular IOR Level'].default_value=spec;return m,b
# ---------- materials
brass,_=mat('Antique brass • hub',(.50,.34,.13),1.,.33)
pale,_=mat('Pale brass • lens rim',(.72,.55,.28),1.,.25)
glass,gb=mat('Dark lens glass',(.006,.007,.008),0.,.04,.9)
gb.inputs['Coat Weight'].default_value=1.;gb.inputs['Coat Roughness'].default_value=.02
recess,_=mat('Recess • near black',(.010,.009,.008),0.,.92,.2)
leather,lb=mat('Leather • pebbled near black',(.020,.017,.015),0.,.74,.35)
nt=leather.node_tree;tc=nt.nodes.new('ShaderNodeTexCoord');vo=nt.nodes.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=260.
vo.feature='DISTANCE_TO_EDGE'
bu=nt.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.28;bu.inputs['Distance'].default_value=.0008
nt.links.new(tc.outputs['Object'],vo.inputs['Vector']);nt.links.new(vo.outputs['Distance'],bu.inputs['Height']);nt.links.new(bu.outputs['Normal'],lb.inputs['Normal'])
# ---------- 5: Tripo material split by a brass mask
tm=H.data.materials[0];T=tm.node_tree;P=[n for n in T.nodes if n.type=='BSDF_PRINCIPLED'][0]
ctex=[l.from_node for l in T.links if l.to_socket==P.inputs['Base Color']][0]
def node(t,**kw):
    n=T.nodes.new(t)
    for k,v in kw.items():setattr(n,k,v)
    return n
def math_(op,a_,b_):
    n=node('ShaderNodeMath',operation=op)
    for i,v in enumerate((a_,b_)):
        if isinstance(v,(int,float)):n.inputs[i].default_value=v
        else:T.links.new(v,n.inputs[i])
    return n.outputs[0]
sep=node('ShaderNodeSeparateColor',mode='HSV');T.links.new(ctex.outputs['Color'],sep.inputs['Color'])
h,sa,v=sep.outputs[0],sep.outputs[1],sep.outputs[2]
msrc=[l.from_socket for l in T.links if l.to_socket==P.inputs['Metallic']]
hue_m=math_('MULTIPLY',math_('MULTIPLY',math_('GREATER_THAN',h,.04),math_('LESS_THAN',h,.18)),math_('MULTIPLY',math_('GREATER_THAN',sa,.18),math_('GREATER_THAN',v,.16)))
m=math_('GREATER_THAN',msrc[0],.45) if msrc else hue_m   # Tripo's own metal channel; the hue test also caught leather grain highlights
hl=node('ShaderNodeHueSaturation');hl.inputs['Saturation'].default_value=.30;hl.inputs['Value'].default_value=.75;T.links.new(ctex.outputs['Color'],hl.inputs['Color'])
hb=node('ShaderNodeHueSaturation');hb.inputs['Saturation'].default_value=1.35;hb.inputs['Value'].default_value=2.2;T.links.new(ctex.outputs['Color'],hb.inputs['Color'])
mix=node('ShaderNodeMix',data_type='RGBA');T.links.new(m,mix.inputs[0]);T.links.new(hl.outputs['Color'],mix.inputs[6]);T.links.new(hb.outputs['Color'],mix.inputs[7])   # colour A/B sockets (names repeat per type)
warm=node('ShaderNodeMix',data_type='RGBA');warm.inputs[0].default_value=.35;T.links.new(hb.outputs['Color'],warm.inputs[6]);warm.inputs[7].default_value=(.78,.55,.24,1)
T.links.new(warm.outputs[2],mix.inputs[7])
T.links.new(mix.outputs[2],P.inputs['Base Color'])
def rewire(sock,fn):
    ls=[l for l in T.links if l.to_socket==sock]
    src=ls[0].from_socket if ls else None
    if ls:T.links.remove(ls[0])
    out=fn(src if src is not None else sock.default_value);T.links.new(out,sock)
rewire(P.inputs['Roughness'],lambda g:math_('ADD',math_('MULTIPLY',math_('MAXIMUM',g,.74),math_('SUBTRACT',1.,m)),math_('MULTIPLY',math_('MULTIPLY',g,.85),m)))
rewire(P.inputs['Metallic'],lambda b:math_('ADD',math_('MULTIPLY',b,0.),m))
nm=[n for n in T.nodes if n.type=='NORMAL_MAP']
if nm:T.links.new(math_('ADD',.45,math_('MULTIPLY',m,.55)),nm[0].inputs['Strength'])
P.inputs['Specular IOR Level'].default_value=.35
for k in ('Coat Weight','Sheen Weight'):
    if k in P.inputs:P.inputs[k].default_value=0.
# ---------- mesh edits on the shell
H.data.materials.append(recess)
bm=bmesh.new();bm.from_mesh(H.data);bm.verts.ensure_lookup_table();bm.faces.ensure_lookup_table()
# 3: inner faces -> recess, smooth
inner=[f for f in bm.faces if f.normal.dot(f.calc_center_median()-C)<-.3*(f.calc_center_median()-C).length]
for f in inner:f.material_index=1
iv=[v for v in {v for f in inner for v in f.verts} if all(f.material_index==1 for f in v.link_faces)]
for _ in range(15):bmesh.ops.smooth_vert(bm,verts=iv,factor=.6,use_axis_x=True,use_axis_y=True,use_axis_z=True)
print('RECESS faces',len(inner),'smoothed verts',len(iv))
# 2: right hub seat. hub axis from the right-profile pick (az -97, el -1); refine to the local ring normal
def cell(az,el):return int(np.argmin(abs(EL-el))),int(np.argmin(abs(((AZ-az+180)%360)-180)))
i0,j0=cell(-97,-1);ring=[(i,j) for i in range(i0-5,i0+6) for j in range(j0-5,j0+6) if 3<=math.hypot(i-i0,j-j0)<=5 and not np.isnan(R[i%len(EL),j%len(AZ)])]
rr=float(np.median([R[i,j%len(AZ)] for i,j in ring]));hn=Vector(np.mean([NN[i,j%len(AZ)] for i,j in ring],0).tolist()).normalized()
hp=C+d_of(-97,-1)*rr
RAD,FALL=.080,.012;moved=0
for vv in bm.verts:
    q=vv.co-hp;h_=q.dot(hn);rad=(q-hn*h_).length
    if rad<RAD+FALL and h_>-.004 and h_<.05 and vv.normal.dot(hn)>-.2:
        w=1. if rad<RAD else 1-(rad-RAD)/FALL
        vv.co-=hn*((h_+.004)*w);moved+=1
print('HUB seat at',tuple(round(x,4) for x in hp),'normal',tuple(round(x,3) for x in hn),'moved',moved)
# mouthpiece: separate region faces (front, below the nose)
mouth=[f for f in bm.faces if f.material_index==0 and (lambda p:(abs(math.degrees(math.atan2(p.x,-p.y)))<28 and -58<math.degrees(math.asin(max(-1,min(1,p.z/max(p.length,1e-9)))))<-22))(f.calc_center_median()-C)]
ids={f.index for f in mouth}
bm.to_mesh(H.data);bm.free()
mo=H.copy();mo.data=H.data.copy();mo.name='Mouthpiece | pierced brass';mo.data.name='Mouthpiece';col.objects.link(mo)
for ob,keep in ((mo,True),(H,False)):
    b2=bmesh.new();b2.from_mesh(ob.data);b2.faces.ensure_lookup_table()
    kill=[f for f in b2.faces if (f.index in ids)!=keep];bmesh.ops.delete(b2,geom=kill,context='FACES');b2.to_mesh(ob.data);b2.free()
mc=sum((v.co for v in mo.data.vertices),Vector())/max(1,len(mo.data.vertices));mo.data.transform(Matrix.Translation(-mc));mo.matrix_world=Matrix.Translation(mc)
print('MOUTH faces',len(mo.data.polygons),'shell faces',len(H.data.polygons))
# ---------- 1: filler panel
gap=np.isnan(R);AA,EE=np.meshgrid(AZ,EL)
eye=(abs(AA)<45)&(EE>-15)
F=gap&(abs(AA)<=128)&(EE>=-62)&~eye
Rf=np.where(gap,np.nan,R);known=~gap;Rf[gap]=np.nanmean(R)
for _ in range(600):
    nb=(np.roll(Rf,1,1)+np.roll(Rf,-1,1)+np.vstack([Rf[:1],Rf[:-1]])+np.vstack([Rf[1:],Rf[-1:]]))/4
    Rf=np.where(known,R,nb)
Fd=F.copy()
for _ in range(2):Fd=Fd|np.roll(Fd,1,1)|np.roll(Fd,-1,1)|np.vstack([Fd[:1],Fd[:-1]])|np.vstack([Fd[1:],Fd[-1:]])
Fd&=(EE>=-64)&~eye
me=bpy.data.meshes.new('Shell filler');fb=bmesh.new();vid={}
for i,j in zip(*np.where(Fd)):
    vid[(i,j)]=fb.verts.new(C+d_of(AZ[j],EL[i])*(Rf[i,j]-.003))
nA=len(AZ)
for (i,j),v0 in vid.items():
    k=[(i,j),(i,(j+1)%nA),(i+1,(j+1)%nA),(i+1,j)]
    if all(x in vid for x in k):fb.faces.new([vid[x] for x in k])
bmesh.ops.recalc_face_normals(fb,faces=fb.faces)
cen=sum((f.calc_center_median() for f in fb.faces),Vector())/max(1,len(fb.faces))
if sum(f.normal.dot(f.calc_center_median()-C) for f in fb.faces)<0:bmesh.ops.reverse_faces(fb,faces=fb.faces)
fb.to_mesh(me);fb.free();fo=bpy.data.objects.new('Shell filler | jaw and temple',me);col.objects.link(fo);me.materials.append(leather)
for p in me.polygons:p.use_smooth=True
so=fo.modifiers.new('Thick','SOLIDIFY');so.thickness=.010;so.offset=-1.
ss=fo.modifiers.new('Smooth','SUBSURF');ss.levels=ss.render_levels=1
print('FILLER cells',int(F.sum()),'faces',len(me.polygons))
# ---------- 4: lenses
eyes=[]
for sgn in (-1,1):
    E=gap&eye&(np.sign(AA)==sgn)
    ii,jj=np.where(E);az_c,el_c=float(AZ[jj].mean()),float(EL[ii].mean())
    Ed=E.copy()
    for _ in range(3):Ed=Ed|np.roll(Ed,1,1)|np.roll(Ed,-1,1)|np.vstack([Ed[:1],Ed[:-1]])|np.vstack([Ed[1:],Ed[-1:]])
    rg=Ed&~gap;rr_=float(R[rg].mean());n_=Vector(NN[rg].mean(0).tolist()).normalized()
    p=C+d_of(az_c,el_c)*rr_
    rx=rr_*math.radians(AZ[jj].max()-AZ[jj].min()+1.5)/2*math.cos(math.radians(el_c));rz=rr_*math.radians(EL[ii].max()-EL[ii].min()+1.5)/2
    eyes.append(dict(p=p,n=n_,rx=rx,rz=rz))
ax=(abs(eyes[0]['p'].x)+abs(eyes[1]['p'].x))/2;py=(eyes[0]['p'].y+eyes[1]['p'].y)/2;pz=(eyes[0]['p'].z+eyes[1]['p'].z)/2
rx=(eyes[0]['rx']+eyes[1]['rx'])/2;rz=(eyes[0]['rz']+eyes[1]['rz'])/2
nb_=Vector((abs(eyes[1]['n'].x)/2+abs(eyes[0]['n'].x)/2,(eyes[0]['n'].y+eyes[1]['n'].y)/2,(eyes[0]['n'].z+eyes[1]['n'].z)/2))
for sgn,side in ((-1,'R'),(1,'L')):        # +X is the wearer's left
    p=Vector((sgn*ax,py,pz));n_=Vector((sgn*nb_.x,nb_.y,nb_.z)).normalized();F3=frame(n_)
    bl=bmesh.new();bmesh.ops.create_cone(bl,cap_ends=True,segments=40,radius1=1.,radius2=1.,depth=.004);lm=bpy.data.meshes.new(f'Lens {side}');bl.to_mesh(lm);bl.free()
    lo=bpy.data.objects.new(f'Optic {side} | dark lens',lm);col.objects.link(lo);lm.materials.append(glass)
    lo.matrix_world=Matrix.Translation(p-n_*.010)@F3.to_4x4()@Matrix.Diagonal((rx*1.08,rz*1.08,1.,1.))
    rm=(rx+rz)/2;bt=bmesh.new();bmesh.ops.create_circle(bt,segments=48,radius=1.)
    tm_=bpy.data.meshes.new(f'Rim {side}');bt.to_mesh(tm_);bt.free()
    ro=bpy.data.objects.new(f'Optic {side} | brass rim',tm_);col.objects.link(ro);tm_.materials.append(pale)
    ro.matrix_world=Matrix.Translation(p-n_*.002)@F3.to_4x4()@Matrix.Diagonal((rx*1.04,rz*1.04,1.,1.))
    sk=ro.modifiers.new('Tube','SKIN') if False else None
    cv=bpy.data.curves.new(f'RimC {side}','CURVE');cv.dimensions='3D';cv.bevel_depth=.0075;cv.bevel_resolution=3
    sp=cv.splines.new('POLY');pts=[(math.cos(t*2*math.pi/48),math.sin(t*2*math.pi/48),0) for t in range(48)];sp.points.add(47)
    for k_,q in enumerate(pts):sp.points[k_].co=(q[0]*rx*1.04,q[1]*rz*1.04,q[2],1)
    sp.use_cyclic_u=True;bpy.data.objects.remove(ro);ro=bpy.data.objects.new(f'Optic {side} | brass rim',cv);col.objects.link(ro);cv.materials.append(pale)
    ro.matrix_world=Matrix.Translation(p-n_*.002)@F3.to_4x4()
print('LENSES centre x±%.4f y %.4f z %.4f rx %.4f rz %.4f'%(ax,py,pz,rx,rz))
# ---------- 2: spoked wheel part
def box(b,cx,cy,z0,z1,w,l,ang):
    ca,sa_=math.cos(ang),math.sin(ang);vs=[]
    for zz in (z0,z1):
        for dx,dy in ((-l/2,-w/2),(l/2,-w/2),(l/2,w/2),(-l/2,w/2)):
            vs.append(b.verts.new((cx+dx*ca-dy*sa_,cy+dx*sa_+dy*ca,zz)))
    for f in ((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):b.faces.new([vs[k] for k in f])
def ring(b,ri,ro_,z0,z1,seg=64):
    L=[[b.verts.new((r*math.cos(2*math.pi*k/seg),r*math.sin(2*math.pi*k/seg),zz)) for k in range(seg)] for r,zz in ((ri,z0),(ro_,z0),(ro_,z1),(ri,z1))]
    for q in range(4):
        A_,B_=L[q],L[(q+1)%4]
        for k in range(seg):b.faces.new((A_[k],A_[(k+1)%seg],B_[(k+1)%seg],B_[k]))
wb=bmesh.new()
ring(wb,.040,.049,0,.010)
for k in range(24):box(wb,.0535*math.cos(2*math.pi*k/24),.0535*math.sin(2*math.pi*k/24),.001,.009,.0065,.010,2*math.pi*k/24)
for k in range(6):a_=2*math.pi*k/6;box(wb,.027*math.cos(a_),.027*math.sin(a_),.001,.008,.0065,.028,a_)
bmesh.ops.create_cone(wb,cap_ends=True,segments=32,radius1=.014,radius2=.014,depth=.018,matrix=Matrix.Translation((0,0,.009)))
bmesh.ops.create_cone(wb,cap_ends=True,segments=24,radius1=.006,radius2=.006,depth=.006,matrix=Matrix.Translation((0,0,.021)))
wm=bpy.data.meshes.new('Hub R wheel');wb.to_mesh(wm);wb.free();wm.materials.append(brass)
wo=bpy.data.objects.new('Hub R | spoked wheel (turns on local Z)',wm);col.objects.link(wo)
wo.matrix_world=Matrix.Translation(hp-hn*.004)@frame(hn).to_4x4()@Matrix.Diagonal((1.42,1.42,1.2,1.))   # reference wheel is ~0.17 of helmet height across
bw=wo.modifiers.new('Bevel','BEVEL');bw.width=.0008;bw.segments=2
for o in col.objects:
    if o.type=='MESH':
        for p in o.data.polygons:p.use_smooth=True
s['helmet_c']=list(C);bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True);print('SAVED',OUT)
