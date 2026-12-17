"""Canal rigger full body. Game centimetres, -Y forward, +Z up."""
import bpy,bmesh,json,math,sys,hashlib
from mathutils import Vector as V,Quaternion as Q,Matrix
from math import pi,sin,cos,radians,sqrt
import numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[1]
import os,re
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
D=R/'Art/Player'/edition
sys.path.insert(0,str(R/'Tools'))
from loom import Pattern,ease,trunk,limb,material
from motion_gait import Walk,Boot,spline,turn,X,Y,Z
assert not any((D/name).exists() for name in ('Pending.json','Verified.json'))
spec=json.loads((D/'Cut.json').read_text(encoding='utf-8-sig'))
tailored=bool(spec.get('anatomy'))
if tailored:
    from player_anatomy import build as anatomy
    from player_motion import perform
    from player_cloth import simulate
    assert spec['anatomy'] in ('male','female')
    weave_faces={'Belt':[], 'Coat':[]}
tab_length=spec.get('tab_cm',24)
bib_scale=spec.get('bib_scale',1)
assert 16<=tab_length<=31 and .79<=bib_scale<=1.16
assert all(spec.get(key,0) in (0,1,2,3,7) for key in ['coat_band','sleeve_band','tab_band'])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
S=bpy.context.scene
S.unit_settings.system='METRIC';S.unit_settings.scale_length=.01;S.render.fps=60
sides=((-1,'_L'),(1,'_R'))
with bpy.data.libraries.load(str(D/'RiggerHands.blend'),link=False) as (source,target):
    target.objects=['SK_Rigger_Hands','SK_Rigger_Cuffs','Armature']
hands,cuffs,donor=target.objects
donor.name='CameraRig'
# Carry the hand skeleton into body space without changing the artist's IK space.
A=bpy.data.armatures.new('CanalRigger')
rig=bpy.data.objects.new('Armature',A);S.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
def bone(k,h,t,p=None):
    b=A.edit_bones.new(k);b.head=h;b.tail=t
    if p:b.parent=A.edit_bones[p]
def wrist(pt,i):
    x,y,z=V(pt)-V((18*i,32,-40))
    return V((i*(28-z+.15*min(0,y)),-1-i*x,90-y))
def mapped(k,s):
    n=k[:-2]
    if n=='hand':return 'hand'+s
    if 'arm' in n or 'twist' in n:return 'lower'+s
    if n.startswith('meta_'):return n+s
    d,m=n.split('_')
    return 'digit%d_%d'%(('thumb','index','middle','ring','pinky').index(d),int(m)-1)+s
bone('root',(0,0,0),(0,0,8))
bone('pelvis',(0,0,91),(0,0,103),'root')
bone('spine',(0,0,103),(0,-1,122),'pelvis')
bone('chest',(0,-1,122),(0,0,148),'spine')
bone('neck',(0,0,148),(0,-1,157),'chest')
bone('head',(0,-1,157),(0,-2,180),'neck')
for i,s in sides:
    bone('clavicle'+s,(i*6,0,143),(i*19,1,141),'chest')
    bone('upper'+s,(i*19,1,141),(i*24,1,115),'clavicle'+s)
    bone('lower'+s,(i*24,1,115),(i*28,-1,90),'upper'+s)
    for b in donor.data.bones:
        if not b.use_deform or not b.name.endswith('.'+s[-1]) or b.name.startswith(('clavicle','upperarm','lowerarm','twist')):continue
        bone(mapped(b.name,s),wrist(b.head_local,i),wrist(b.tail_local,i),mapped(b.parent.name,s))
    bone('thigh'+s,(10*i,0,91),(11*i,-2,49),'pelvis')
    bone('shin'+s,(11*i,-2,49),(11*i,0,10),'thigh'+s)
    bone('foot'+s,(11*i,0,10),(11*i,-12,3),'shin'+s)
    bone('toe'+s,(11*i,-12,3),(11*i,-21,3),'foot'+s)
    bone('patella'+s,(11*i,-7,50),(11*i,-7,46),'thigh'+s)
    bone('flap'+s,(i*15,-8,98),(i*15,-8,80),'pelvis')
bpy.ops.object.mode_set(mode='OBJECT')
bones=rig.pose.bones
head={b.name:b.head_local.copy() for b in A.bones}
rest={b.name:b.matrix_local.to_quaternion() for b in A.bones}
def transfer(o,name):
    # The close-camera retarget uses the same source skin, nail beds and textiles.
    S.collection.objects.link(o)
    o.name=name;o.parent=rig
    for m in o.modifiers:
        if m.type=='ARMATURE':m.object=rig
    for group in list(o.vertex_groups):
        side='_'+group.name[-1]
        key=mapped(group.name,side)
        if o.vertex_groups.get(key):
            dst=o.vertex_groups[key]
            for v in o.data.vertices:
                for w in v.groups:
                    if w.group==group.index:dst.add([v.index],w.weight,'ADD');break
            o.vertex_groups.remove(group)
        else:group.name=key
    for v in o.data.vertices:v.co=wrist(v.co,-1 if v.co.x<0 else 1)
    o.data.flip_normals();o.data.update()
    for m in o.data.materials:
        if m.name=='M_FP_Skin':m.name='RiggerPalm'
        m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=tuple(m.diffuse_color)
        bs.inputs['Metallic'].default_value=.77 if m.name=='M_FP_Brass' else 0.
        bs.inputs['Roughness'].default_value=.33 if m.name=='M_FP_Brass' else .59
    return o
parts=[transfer(hands,'SK_Rigger_Gloves'),transfer(cuffs,'SK_Rigger_Sleeves')]
twill=material(R/'Art/Motion/Editions/Gait','Twill')
def physical(k):
    m=bpy.data.materials.new(k);m.use_nodes=True
    g=m.node_tree;bs=g.nodes.get('Principled BSDF')
    for tag in ('Base','MR'):
        t=g.nodes.new('ShaderNodeTexImage');t.location=(-610,210 if tag=='Base' else -120)
        t.image=bpy.data.images.load(str(D/('T_Rigger_'+k+'_'+tag+'.png')))
        if tag=='Base':g.links.new(t.outputs[0],bs.inputs[0])
        else:
            t.image.colorspace_settings.name='Non-Color'
            split=g.nodes.new('ShaderNodeSeparateColor');split.location=(-280,0)
            g.links.new(t.outputs[0],split.inputs[0])
            g.links.new(split.outputs[1],bs.inputs['Roughness']);g.links.new(split.outputs[2],bs.inputs['Metallic'])
        t.image.pack()
    return m
def external(name,vertices,faces,uv,weights):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices.tolist(),[],faces.tolist());mesh.update()
    mesh.uv_layers.new(name='Atlas').data.foreach_set('uv',np.asarray(uv[faces],'f').ravel())
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    ob=bpy.data.objects.new('SK_Rigger_'+name,mesh);S.collection.objects.link(ob)
    ob.parent=rig;ob.modifiers.new('Skin','ARMATURE').object=rig
    ob.data.materials.append(physical(name))
    for k,w in weights.items():
        group=ob.vertex_groups.new(name=k)
        for j in np.where(w>1e-6)[0]:group.add([int(j)],float(w[j]),'REPLACE')
    parts.append(ob)
    return ob
def smooth(x,a,b):
    f=np.clip((x-a)/(b-a),0,1)
    return f*f*(3-2*f)
source=np.load(D/'Boot.npz')
v=source['v'].copy()
v[:,0]=(v[:,0]+.009)*30.
v[:,1]=(v[:,1]-.228)*spec['boot_cm']
v[:,2]=(v[:,2]+.491+v[:,1]*.0004)*32.
v[:,2]=np.maximum(v[:,2],0)
Vboots=np.vstack([v*np.array([-1,1,1])+[-11,0,0],v+[11,0,0]])
faces=np.vstack([source['f'][:,::-1],source['f']+len(v)])
bw={}
for i,s in sides:
    side=(Vboots[:,0]*i>0).astype(float)
    shaft=side*smooth(Vboots[:,2],9,20)
    fore=side*smooth(-Vboots[:,1],9,16)*(1-smooth(Vboots[:,2],6,10))
    bw.update({'foot'+s:side-shaft-fore,'shin'+s:shaft,'toe'+s:fore})
boots=external('Boot',Vboots,faces,np.tile(source['uv'],(2,1)),bw)
src=np.load(D/'Hood.npz');v=src['v'].copy()
v[:,2]=(v[:,2]-v[:,2].max())*spec['hood_height']+181
v[:,:2]*=spec['hood_width']/np.ptp(v[:,0])
v[:,1]-=2.5
m=smooth(v[:,2],150,159);n=smooth(v[:,2],144,153)
external('Hood',v,src['f'],src['uv'],{'head':m,'neck':n-m,'chest':1-n})
# Separate garment cuts. Concealed panels can be removed independently in the game.
pants=Pattern();coat=Pattern();belt=Pattern();leather=Pattern();guard=Pattern();mantle=Pattern()
def needle(part,x,y,z,w,r=.25):
    part.stud(x,y,z,r,w,5)
def hide_tube(rows,w=trunk,fold=.14,steps=3):
    leather.tube(rows,w,None,fold,72,steps=steps)
def hide_trim(x,y,z,rx,ry,h,w):
    leather.trim(x,y,z,rx,ry,h,w,None)
def patch(target,fn,w,band,rev=False):
    target.panel(26,38,fn,w,band,rev)
def hem_line(target,fn,w,band,at,rev=False):
    target.panel(54,2,lambda u,v:fn(u,at+v*.012),w,band,rev)
for i,s in sides:
    leg=lambda z:limb(s,z)
    arm=lambda z:limb(s,z,True)
    def knee(z):
        k=ease(z,38,49)*ease(z,62,51)*.86
        return {**{a:b*(1-k) for a,b in leg(z).items()},'patella'+s:k}
    # Bellows above the boot, shaped to leave the ankle free.
    pants.tube([(24,i*11,0,3,3.3),(31,i*11,0,4,4.2),(33,i*11,0,5,5.1),
        (34,i*11,0,6.4,6.5),(35,i*11,0,7.9,7.8),(36.3,i*11,0,7.2,7.2),
        (38,i*11,-.2,8.2,8.4),(41,i*11,-1,7.8,8.1),(45,i*11,-2,7.1,8),
        (51,i*11,-2,7.4,8.6),(57,i*11,-1,8.2,9),(64,i*11,0,8.55,9.8),
        (71,i*10.7,0,9.6,11),(79,i*10,0,9.95,11.1),(86,i*9,0,9.8,11.7),
        (94,i*8,0,9.5,11.5),(99,i*8,0,8.1,9.6)],leg,1,.62,88,seed=i*1.91,steps=6)
    for z in [39.,60.]:
        rad=8.79 if z<42 else 9.48
        hide_trim(i*11,-1,z,rad,rad+.67,2.59,leg)
        pants.trim(i*11,-1,z+.85,rad+.16,rad+.78,.28,leg,4)
        needle(pants,i*17.75,-1-(rad+.67)*.71,z,leg,.66)
    def knee_pad(u,t):
        a=(u-.5)*2.14
        return (11*i+8.48*sin(a),-2.28-(9.31+sin(t*pi)*.54)*cos(a),
            42.8+14*t+1.5*cos(a*2.1)*(2*t-1))
    patch(leather,knee_pad,knee,None)
    for t in (.055,.904):
        hem_line(pants,lambda u,v:tuple(j-.14 if n==1 else j for n,j in enumerate(knee_pad(u,v))),knee,3,t)
        for u in (.078,.922):
            x,y,z=knee_pad(u,t)
            needle(pants,x,y-.22,z,knee,.54)
    # Individually weighted apron tabs at each hip. Alternating studs on the outer seam.
    def tab(z):
        blend=ease(z,99,84)
        return {'pelvis':1-blend,'flap'+s:blend}
    def panel(u,v):
        a=.62+u*1.47
        return i*(22.2-v*2.9)*sin(a),-(15.7-1.2*v)*cos(a),98+tab_length*(v-1)+3*sin(u*pi)*(v-1)
    if tailored:
        start=len(belt.faces)
        # Draped fold ridges flatten at the waistband, with a folded edge in cross-section.
        shape=panel
        def panel(u,v):
            x,y,z=shape(u,v)
            fold=(.46*sin(u*5*pi+.72*v)+.18*sin(11*pi*u-v))*(1-v)**1.3
            return x+i*fold,y-fold*.56,z
        patch(belt,panel,tab,None,i<0)
        weave_faces['Belt'].append((start,len(belt.faces)))
        for u in (0.,1.):
            def selvage(t,v):
                x,y,z=panel(u,v)
                return x-.28*i*t,y+.24*t,z
            belt.panel(2,38,selvage,tab,3,i<0)
        belt.panel(26,2,lambda u,t:tuple(a+b*t for a,b in zip(panel(u,0),(-i*.32,.27,.06))),tab,3,i<0)
    else:patch(belt,panel,tab,spec.get('tab_band',7),i<0)
    for t in (.061,.105):
        hem_line(belt,lambda u,v:tuple(j*1.008 if n!=2 else j for n,j in enumerate(panel(u,v))),tab,3,t,i<0)
    for z in range(78,98,5):
        x,y,h=panel(.07,(z-74)/24);needle(belt,x,y,h,tab,.49)
    # Gathered upper sleeves meet the transferred camera cuff around the elbow.
    start=len(coat.faces)
    coat.tube([(110,i*25,0,4.3,4.1),(114,i*24,0,5.5,5.4),(116,i*24,0,6.7,6.2),
        (117.6,i*24,0,5.95,6.1),(120,i*23.7,0,7.35,7.3),(124,i*23.2,.8,6.71,6.9),
        (133,i*22,1,7.1,7.8),(139,i*20,1,7.7,8.2),(144,i*19,1,7.55,8.4),
        (146,i*18,1,6.3,7.1),(148,i*17,1,3.9,4.7),(149,i*16,1,.6,1.2)],arm,None if tailored and spec['anatomy']=='male' else spec.get('sleeve_band',7),.46,72,seed=i)
    if tailored and spec['anatomy']=='male':weave_faces['Coat'].append((start,len(coat.faces)))
    guard.trim(i*22.25,1,132,7.76,8.57,4.5,arm,0)
    guard.trim(i*22.25,1,132,7.81,8.65,.46,arm,5)
    for j in range(-2,3):needle(guard,i*29.94,j*.89,132,arm,.34)
pants.tube([(82,0,0,15,10.5),(89,0,0,18.6,12.6),(95,0,0,17.25,12.3),(101,0,0,16,11)],trunk,1,.32)
start=len(coat.faces)
coat.tube([(91,0,0,17.6,12.9),(98,0,1,17.8,12.5),(109,0,0,16.4,11.9),
    (120,0,0,17.5,12.8),(131,0,0,20,13.2),(141,0,0,21,12.9),(146,0,0,19,10.6),
    (150,0,0,10,7.9),(152,0,0,7,6.1)],trunk,None if tailored and spec['anatomy']=='female' else spec.get('coat_band',2),.57,104,steps=11)
if tailored and spec['anatomy']=='female':weave_faces['Coat'].append((start,len(coat.faces)))
# Storm bib, turned edges and matching arm bindings.
def bib(u,v):
    a=u*2*pi
    r=(1-v)**.66
    return (sin(a)*(10+14.7*r),-.3-cos(a)*(10.5+5.9*r),151.8-bib_scale*(1-v)*(10.7+7.6*cos(a)**4+1.34*sin(3*a)))
mantle.panel(144,30,bib,trunk,None)
for z in (148,150.7,153):
    guard.trim(0,-.5,z,11.8,12.05,3.3,trunk,6)
    guard.trim(0,-.5,z+.88,11.93,12.19,.42,trunk,4)
guard.trim(0,0,152,9.67,10.47,5.2,trunk,0)
for row in (.036,.081):
    guard.panel(144,2,lambda x,y:tuple(j*1.011 if k!=2 else j for k,j in enumerate(bib(x,row+.025*y))),trunk,4)
for angle in (.02,.043,.068,.094,.124,.155,.345,.391,.445,.56,.61,.65,.84,.88,.91,.932,.957,.98):
    x,y,z=bib(angle,.123)
    needle(guard,x*1.011,y*1.011,z,trunk,.48)
for i,s in sides:
    def arm(z):return limb(s,z,True)
    mantle.trim(i*24,0,116.1,7.21,7.06,5.3,arm,None)
    for z in (114.1,118.1):
        guard.trim(i*24,0,z,7.32,7.21,.67,arm,4)
    mantle.tube([(138,21*i,1,7.91,8.73),(142,20*i,1,8.73,9.43),
                 (146,18*i,1,8,8.9),(148,16*i,1,6.8,7),(149,15*i,0,.2,.2)],arm,None,.09,64)
    guard.trim(i*21,1,138,8.13,8.94,.71,arm,5)
    for x in range(15,24,3):
        needle(guard,i*x,-8.14,141.1,arm,.52)
    def seam(u,t):
        x=3.2+8*t+u*.61
        return i*x,-14.45*sqrt(1-(x/21)**2),99+t*39
    guard.panel(4,48,seam,trunk,6,i<0)
# A little enamel pressure gauge clipped to the shoulder strap.
def dial(u,v):
    a=2*pi*u
    return (-9.84+(3.12+.39*cos(2*pi*v))*sin(a),-15.5+.41*sin(2*pi*v),130+(3.12+.39*cos(2*pi*v))*cos(a))
guard.panel(64,12,dial,trunk,5)
guard.stud(-9.84,-14.1,130,3.15,trunk,3)
for k in range(12):
    angle=2*pi*k/12
    guard.stud(-9.84+2.26*sin(angle),-15.62,130+2.26*cos(angle),.19,trunk,6)
for k in range(10):guard.stud(-9.84+.135*k,-15.97,130+.135*k,.185,trunk,6)
guard.stud(-9.84,-16.04,130,.42,trunk,5)

for z in range(106,142,6):
    needle(guard,0,-13.29,z,trunk,1.04)
    guard.stud(0,-13.8,z,.54,trunk,6)
# Double leather cross-belt with cut brass edging.
def sash(u,v):
    x=-14+v*29+(u-.5)*5.4
    return x,-1.6+4.9*ease(v,.68,.90)-(13.98-.92*cos(pi*v))*sqrt(max(.1,1-(x/22)**2)),99+46*v-(u-.5)*3.5
patch(guard,sash,trunk,4)
for u in (.075,.92):
    guard.panel(2,74,lambda x,y:tuple(c-.17 if j==1 else c for j,c in enumerate(sash(u+.042*x,y))),trunk,3)
for t in range(4,74,5):
    x,y,z=sash(.5,t/100)
    needle(guard,x,y-.12,z,trunk,.36)
hide_trim(0,0,97,20.68,15.47,7.55,trunk)
for z in (93.9,100.1):
    belt.trim(0,0,z,20.86,15.63,.65,trunk,6)
    for a in np.linspace(-pi,pi,70,endpoint=False):
        needle(belt,20.87*sin(a),-15.69*cos(a),z,trunk,.164)
for a in np.linspace(-pi,pi,16,endpoint=False):needle(belt,20.9*sin(a),-15.63*cos(a),97,trunk,.65)
for x in (-5,5):belt.trim(x,-15.9,97,.74,.68,7.5,trunk)
for z in (93.8,100.2):belt.trim(0,-16.1,z,5.21,1.09,.86,trunk)
# Pearwood travel case on the belt. Rolled top and two fastening tabs.
hide_tube([(84,-13,-12,4.2,2.54),(85,-13,-12,5.8,4.1),(95,-13,-12,6.3,4.5),
           (98,-13,-12,6.2,4.3),(99,-13,-12,4.1,2.6)])
belt.trim(-13,-12,95,6.65,4.82,4.9,trunk,4)
for x in [-16,-10]:
    belt.trim(x,-16.1,91,1.34,1.24,11,trunk,6);needle(belt,x,-17.4,92,trunk,.74)
hideMat=physical('Hide')
for label,p,m in [('Mantle',mantle,hideMat),('Legs',pants,twill),('Coat',coat,twill),('Trim',guard,twill),('Belt',belt,twill),('Hide',leather,hideMat)]:
    parts.append(p.make(rig,'SK_Rigger_'+label,m))
if tailored:
    dyed=physical('Ochre')
    for group,ranges in weave_faces.items():
        obj=bpy.data.objects['SK_Rigger_'+group]
        obj.data.materials.append(dyed)
        for start,end in ranges:
            for f in range(start,end):obj.data.polygons[f].material_index=1
    # The complete foundation lives on its own. Extract exposed skin for masked outfits.
    base=anatomy(rig,parts,spec,twill)
    if spec.get('masked'):
        # A masked cut keeps its filter hood on. The hood encloses the whole head, so
        # every foundation skin face above its hem is removed and the two surfaces never
        # fight. Skin at the open hem and the neck below it stays.
        hood=bpy.data.objects['SK_Rigger_Hood']
        hem=min(v.co.z for v in hood.data.vertices)+float(spec.get('masked_hem_cm',1.5))
        bm=bmesh.new();bm.from_mesh(base.data)
        covered=[f for f in bm.faces if f.material_index==1 and f.calc_center_median().z>=hem]
        culled=len(covered)
        bmesh.ops.delete(bm,geom=covered,context='FACES')
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
        bm.to_mesh(base.data);bm.free();base.data.update()
        print('MASKED foundation faces culled under the hood',culled,'hem',round(hem,2),flush=True)
    if (D/'Head.glb').is_file():
        # Replace the mannequin face, retaining the underlying shirt and all limb controls.
        # Preserve all UV islands of the retopologized head and the armature's rest space.
        bm=bmesh.new();bm.from_mesh(base.data)
        bmesh.ops.delete(bm,geom=[p for p in bm.faces if p.material_index==1 and p.calc_center_median().z>145.5],context='FACES')
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
        bm.to_mesh(base.data);bm.free();base.data.update()
        profile=np.load(D/'Head.npz')
        v=profile['v'].copy()
        man=spec['anatomy']=='male'
        v[:,2]=(v[:,2]-v[:,2].min())/np.ptp(v[:,2])*spec.get('head_height',33.1 if man else 32.25)+146.1
        v[:,0]*=spec.get('head_width',17.85 if man else 18.3)/np.ptp(v[:,0])
        v[:,1]*=(22.65 if man else 22.8)/np.ptp(v[:,1])
        v[:,1]+=-.65-(1-smooth(v[:,2],148,156))*(1.92 if man else .4)
        m=smooth(v[:,2],152,158.2);n=smooth(v[:,2],147,152)
        face=external('Head',v,profile['f'],profile['uv'],{'head':m,'neck':n-m,'chest':1.-n})
        face.name=face.data.name='SK_Rigger_Face'
        # Base is standalone. Unhooded clothing uses the separate head-only skinned mesh.
        extra=face.copy();extra.data=face.data.copy()
        S.collection.objects.link(extra);bpy.ops.object.select_all(action='DESELECT')
        extra.select_set(True);base.select_set(True);bpy.context.view_layer.objects.active=base
        bpy.ops.object.join()
        bpy.context.view_layer.objects.active=rig
    else:
        face=base.copy();face.data=base.data.copy()
        face.name=face.data.name='SK_Rigger_Face'
        S.collection.objects.link(face)
        # Masked cuts keep the hood on, so the separate head mesh is the neck
        # stub under the collar. It is taken out of the foundation so the two never overlap.
        crown=hem-6. if spec.get('masked') else 145.5
        bm=bmesh.new();bm.from_mesh(face.data)
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index!=1 or f.calc_center_median().z<crown],context='FACES')
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
        bm.to_mesh(face.data);bm.free()
        face.data.materials.pop(index=0)
        face.data.update()
        if spec.get('masked'):
            bm=bmesh.new();bm.from_mesh(base.data)
            bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==1 and f.calc_center_median().z>=crown],context='FACES')
            bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
            bm.to_mesh(base.data);bm.free();base.data.update()
        assert len(face.data.materials)==1 and face.data.materials[0].name=='VeyFace'
        parts.append(face)
    for o in (face,base):o.hide_render=True
# Hero clips share the NPC leg solver and replace its footwear constraint for a hinged forefoot.
class RiggerBoot(Boot):
    def __init__(self,i,s):
        super().__init__(i,head['foot'+s],Vboots,1)
        test=(Vboots[:,0]*i>0)&(Vboots[:,2]<7.)
        self.sole=Vboots[test]-np.array(self.ankle)
        self.pivot=np.array(head['toe'+s]-self.ankle)
        self.flex=bw['toe'+s][test,None]
    def place(self,p,stride,scale,fast,side):
        if not fast:
            pt,Qf=super().place(p,stride,1,False,side)
            pitch=spline(p,[(0,0,0),(.416,0,0),(.56,-11,0),(.69,0,0),(1,0,0)])
            # Keep the stance foot under its own hip.
            pt.x+=side*1.27
            stance=.60
        else:
            # Flight, recovery and late swing are independent of walk time.
            pitch=spline(p,[(0,0,0),(.13,0,0),(.28,-15,0),(.42,0,0),(1,0,0)])
            stance=.29
            a=spline(p,[(0,-4,52),(.085,0,0),(.145,0,0),(.29,49,240),
                        (.45,76,0),(.63,37,-310),(.83,-6,-35),(.93,-8,0),(1,-4,52)])
            Qf=turn(X,a)@self.yaw
            offset=np.interp(a,self.angle,self.shift)
            strike=np.interp(-4,self.angle,self.shift)-stride*.123
            rear=np.interp(49,self.angle,self.shift)+stride*(stance-.123)
            y=stride*(p-.123)+offset
            if p>stance:
                y=spline(p,[(stance,rear,stride-96),(.405,54,0),(.56,35,-251),(.70,-7,-283),
                            (.85,strike-6,-88),(.938,strike-10,0),(1,strike,stride-9)])
            rise=spline(p,[(0,0,0),(stance,0,0),(.46,21,0),(.66,9,-48),(.846,7,0),(1,0,0)])
            pt=V((self.x+side*(.71+1.95*sin(pi*p)**2),y,rise+np.interp(a,self.angle,self.height)))
        self.toe=turn(X,pitch)
        # The contact patch migrates along the sole. Correct height after bending the toe.
        if pitch:
            deformed=(self.sole-self.pivot)@np.array(self.toe.to_matrix()).T+self.pivot
            skin=self.sole+(deformed-self.sole)*self.flex
            pt.z+=-float((skin@np.array(Qf.to_matrix()).T)[:,2].min())-np.interp(
                a if fast else math.degrees((Qf@self.yaw.inverted()).to_euler().x),self.angle,self.height)
        return pt,Qf
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def export(k,obj=None):
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    if obj:obj.select_set(True)
    p=D/(k+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(p),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'} if obj else {'ARMATURE'},primary_bone_axis='Y',
        secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=not obj,
        bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
        bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    return digest(p)
report={'bones':[b.name for b in A.bones],'assets':{}}
A.pose_position='REST'
for o in parts:
    for v in o.data.vertices:
        assert 1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.001,(o.name,v.index)
    assert all(g.name in bones for g in o.vertex_groups),(o.name,list(o.vertex_groups.keys()))
    report['assets'][o.name]=dict(sha=export(o.name,o),vertices=len(o.data.vertices),slots=[m.name for m in o.data.materials])
A.pose_position='POSE'
def clip(key,N,pace):
    fast=key=='Sprint'
    a=bpy.data.actions.new('A_Rigger_'+('Body' if key in ('Reach','Examine') else '')+key);a.use_fake_user=True
    rig.animation_data_create();rig.animation_data.action=a
    S.frame_start=1;S.frame_end=N+1
    prev={}
    for b in bones:
        b.matrix_basis=Matrix.Identity(4);b.rotation_mode='QUATERNION'
        for field in ('rotation_quaternion','scale','location'):b.keyframe_insert(data_path=field,frame=1)
    def rot(k,q):
        if k in prev and prev[k].dot(q)<0:q.negate()
        prev[k]=q.copy()
        b=bones[k];b.rotation_quaternion=q;b.keyframe_insert(data_path='rotation_quaternion',frame=f)
    def orient(k,q):rot(k,rest[k].inverted()@q@rest[k])
    def move(k,v):
        b=bones[k]
        if fast:v.z-=3.4+2.4*cos(4*pi*t-1.61)
        b.location=rest[k].inverted()@v;b.keyframe_insert(data_path='location',frame=f)
    walk=Walk(head,rest,1,Vboots,pace,'hurry' if fast else 'walk')
    walk.boots=[RiggerBoot(i,s) for i,s in sides]
    for f in range(1,N+2):
        t=(f-1)/N;phase=2*pi*t
        if pace:walk.pose(t,rot,move)
        else:
            orient('chest',turn(X,.76*sin(phase))@turn(Z,.85*cos(phase)))
            orient('head',turn(Z,-1.46*cos(phase)))
        for j,(i,s) in enumerate(sides):
            if pace:
                orient('toe'+s,walk.boots[j].toe)
                rot('patella'+s,Q().slerp(prev['shin'+s],.48))
                ph=phase+j*pi
                orient('flap'+s,turn(X,(-13 if not fast else -21)*cos(ph-.44)-6)@turn(Y,-i*6))
            else:
                orient('lower'+s,turn(X,-10+.91*i*cos(phase)))
                orient('upper'+s,turn(X,4+.55*i*cos(phase)))
            orient('digit0_0'+s,turn(Y,i*14)@turn(X,13))
            for finger in range(1,5):
                for k in range(3):
                    orient(f'digit{finger}_{k}'+s,turn(Y,i*((29 if fast else 16)+finger*2+k*1.4)))
        if tailored:perform(key,t,orient)
    cloth=simulate(rig,key,N,parts) if tailored else None
    if pace:
        for i,mark in enumerate(['L','R']):a.pose_markers.new('plant_'+mark).frame=1+i*N//2
    # Inspect the fully weighted sole, including toe blend and ankle cuff.
    marks=[np.where((Vboots[:,0]*i>0)&(Vboots[:,2]<6.8))[0] for i,s in sides]
    v=np.empty_like(Vboots,dtype='f')
    trace=[];errors=[];flight=0
    for frame in range(0,N+1):
        S.frame_set(frame+1)
        ev=boots.evaluated_get(bpy.context.evaluated_depsgraph_get())
        ev.data.vertices.foreach_get('co',v.ravel())
        pose=np.array([list(b.head) for b in bones])
        assert np.isfinite(pose).all()
        if frame==0:first=pose
        if frame==N:assert np.max(abs(pose-first))<.01,key
        trace.append([float(v[idx,2].min()) for idx in marks])
        if min(trace[-1])>.8:flight+=1
        for j in range(2):
            if not pace or (frame/N+j*.5)%1<=(.29 if fast else .6):errors.append(abs(trace[-1][j]))
    print('SOLE',key,'max contact error cm',max(errors),'clearance',np.max(trace),'flight',flight,flush=True)
    assert max(errors)<.25,(key,max(errors))
    assert not fast or flight>0
    S.frame_set(1)
    report['assets'][a.name]=dict(sha=export(a.name),frames=N,stride_cm=pace,contact_cm=max(errors),flight_frames=flight,cloth=cloth)
for k,N in [('Stand',216),('Walk',56),('Sprint',38)]:clip(k,N,spec['stride_cm'][k])
if tailored:
    clip('Reach',46,0)
    clip('Examine',174,0)
    report.update(anatomy=spec['anatomy'],schema=2)
    (R/'Content/Models'/(edition+'Tailored.txt')).write_text('anatomy '+spec['anatomy']+(' masked' if spec.get('masked') else '')+'\n')
    for o in (face,base):o.hide_set(True)
rig.animation_data.action=bpy.data.actions['A_Rigger_Walk']
S.frame_start=1;S.frame_end=56;S.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Rigger.blend'),compress=True)
(D/'Body.json').write_text(json.dumps(report,indent=2))
(R/'Content/Models'/(edition+'Stride.txt')).write_text(''.join(str(spec['stride_cm'][k])+'\n' for k in ('Walk','Sprint')))
print('RIGGER_OK',len(bones),len(parts))
