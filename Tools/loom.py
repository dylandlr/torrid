"""Sef's working clothes. Each pattern produces its own skinned, removable UE asset."""
import bpy, bmesh, math, hashlib,json
from math import sin,cos,pi,sqrt
from mathutils import Vector
import numpy as np
tau=2*pi

def material(folder,key):
    m=bpy.data.materials.new(key);m.use_nodes=True
    g=m.node_tree;bs=g.nodes.get('Principled BSDF')
    def tex(s,y):
        t=g.nodes.new('ShaderNodeTexImage');t.location=(-620,y)
        t.image=bpy.data.images.load(str(folder/('T_Loom_'+key+'_'+s+'.png')))
        if s!='Base':t.image.colorspace_settings.name='Non-Color'
        t.image.pack()
        return t.outputs[0]
    g.links.new(tex('Base',420),bs.inputs['Base Color'])
    split=g.nodes.new('ShaderNodeSeparateColor');split.location=(-280,10)
    g.links.new(tex('MR',0),split.inputs[0])
    g.links.new(split.outputs[1],bs.inputs['Roughness']);g.links.new(split.outputs[2],bs.inputs['Metallic'])
    bump=g.nodes.new('ShaderNodeNormalMap');bump.location=(-280,-360)
    g.links.new(tex('Normal',-400),bump.inputs[1]);g.links.new(bump.outputs[0],bs.inputs['Normal'])
    return m

def ease(z,a,b):
    u=min(1,max(0,(z-a)/(b-a)))
    return u*u*(3-2*u)
def trunk(z):
    p=ease(z,92,113);c=ease(z,114,132)
    return {'pelvis':1-p,'spine':p-c,'chest':c}
def limb(s,z,arm=False):
    if arm:
        e=ease(z,106,121);c=ease(z,134,148)
        return {'lower'+s:1-e,'upper'+s:e-c,'clavicle'+s:c}
    k=ease(z,40,59);p=ease(z,75,97)
    return {'shin'+s:1-k,'thigh'+s:k-p,'pelvis':p}
def hem(z):
    u=min(4,max(0,(135-z)/10))
    i=min(3,int(u));f=u-i
    return {'silk%d'%i:1-f,'silk%d'%(i+1):f}

class Pattern:
    def __init__(self):
        self.v=[];self.w=[];self.faces=[];self.uv=[]
    def panel(self,n,m,fn,w,band,reverse=False,us=1,v0=0,vs=1):
        base=len(self.v)
        def uv(i,j):
            u=i/n;v=j/m
            return (.006+u*us*.988,v0+v*vs) if band is None else (.006+u*.988,1.-(band+.05+.90*v)/8)
        for j in range(m+1):
            for i in range(n+1):
                pt=fn(i/n,j/m)
                self.v.append(pt);self.w.append(w(pt[2]))
                if i*j==0:continue
                k=base+j*(n+1)+i
                f=[k-n-2,k-n-1,k,k-1]
                t=[uv(i-1,j-1),uv(i,j-1),uv(i,j),uv(i-1,j)]
                self.faces.append(f[::-1] if reverse else f)
                self.uv.extend(t[::-1] if reverse else t)
    def tube(self,rows,w,band,fold=0,n=64,arc=lambda z:0,seed=0,steps=4):
        # Each row is height, centre across, centre fore/aft, width and depth radii.
        def cut(u,t):
            q=t*(len(rows)-1);i=min(len(rows)-2,int(q));f=q-i
            z,c,y,width,depth=[a+(b-a)*f for a,b in zip(rows[i],rows[i+1])]
            a=arc(z)+u*(tau-2*arc(z))
            d=fold*(.68*cos(9*a+seed+.10*z+1.45*sin(3*a+.09*z))+.23*sin(16*a+seed-.15*z)+.44*sin(.81*z+4.7*cos(2*a+.028*z)+seed)*sin(3*a+.12*z)+.11*sin(z*1.53+3*sin(4*a)))
            return c+(width+d)*sin(a),y-(depth+d)*cos(a),z+.4*fold*sin(3*a+z*.23)
        self.panel(n,(len(rows)-1)*steps,cut,w,band)
    def trim(self,c,y,z,rx,ry,h,w,band=5):
        self.tube([(z+h*t,c,y,rx+d,ry+d) for t,d in [(-.5,-.45),(-.34,0),(.34,0),(.5,-.45)]],w,band,steps=1)
    def stud(self,x,y,z,size,w,band=5):
        self.panel(16,10,lambda u,v:(x+size*sin(pi*v)*sin(tau*u),y-size*.55*sin(pi*v)*cos(tau*u),z-size*cos(pi*v)),w,band)
    def make(self,rig,key,mat):
        data=bpy.data.meshes.new(key)
        data.from_pydata(self.v,[],self.faces);data.update()
        data.uv_layers.new(name='Atlas').data.foreach_set('uv',np.asarray(self.uv,'f').ravel())
        data.polygons.foreach_set('use_smooth',np.ones(len(self.faces),bool))
        o=bpy.data.objects.new(key,data);bpy.context.scene.collection.objects.link(o)
        data.materials.append(mat)
        o.parent=rig;o.modifiers.new('Skin','ARMATURE').object=rig
        for name in sorted(set().union(*self.w)):
            assert name in rig.data.bones
            g=o.vertex_groups.new(name=name)
            for j,wt in enumerate(self.w):
                if wt.get(name,0)>1e-6:g.add([j],wt[name],'REPLACE')
        return o

def source_piece(obj,key,keep):
    part=obj.copy();part.data=obj.data.copy();part.name=key
    bpy.context.scene.collection.objects.link(part)
    bm=bmesh.new();bm.from_mesh(part.data)
    drop=[v for v in bm.verts if not keep(v.index,*v.co)]
    bmesh.ops.delete(bm,geom=drop,context='VERTS')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bm.to_mesh(part.data);bm.free();part.data.update()
    return part

def assemble(rig,actor,path,binding):
    if actor!='Sef':raise ValueError('Draft a body-specific pattern before enabling this outfit for '+actor)
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH' and o.find_armature()==rig)
    info=np.load(binding);first=int(info['first']);top=len(info['a'])
    twill=material(path,'Twill');silk=material(path,'Cicada')
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    parent=rig.data.edit_bones['chest']
    for j in range(5):
        bone=rig.data.edit_bones.new('silk%d'%j)
        bone.head=(8,-20,140-10*j);bone.tail=(8,-20,130-10*j);bone.parent=parent;parent=bone
    bpy.ops.object.mode_set(mode='OBJECT')
    # The rest of the scan is discarded. Preserve the fitted face drivers and fingers.
    base=source_piece(obj,'Sef_Base',lambda i,x,y,z:i>=first or z>162.3 or (z>=156 and abs(x)<7.8 and y<5.1) or
        (z>=159.5 and abs(x)<8.3 and y<11.6) or (91.7<z<96 and abs(x)>25.3 and y>-5.5 and y<6.7))
    boots=source_piece(obj,'Sef_Boots',lambda i,x,y,z:i<first and z<37.7)
    bpy.data.objects.remove(obj,do_unlink=True)
    # Long, covered foundation layer, worn independently of the outer garments.
    body=Pattern();breeches=Pattern();jacket=Pattern();belt=Pattern();wrap=Pattern()
    body.tube([(84,0,1,12,8),(85,0,1,15,10),(101,0,0,14,9),(121,0,0,16,11),
               (135,0,0,19,11.5),(142,0,0,18,9),(149,0,1,7.5,7),(156,0,1.7,6.4,6)],trunk,3,.33)
    body.tube([(147,0,1,9,8),(154,0,1.6,8.55,8.1),(158,0,2,8,7.7),(161,0,3,7.35,7.9),(163,0,4,6,6)],lambda z:{'neck':.65,'head':.35},0,.16)
    body.trim(0,1.4,152,8.95,8.45,4.4,trunk,6)
    for side,s in [(-1,'_L'),(1,'_R')]:
        def leg(z):return limb(s,z)
        def arm(z):return limb(s,z,True)
        b=-2.6 if side<0 else 1.7
        body.tube([(10,15*side-1.55,5,1.8,1.8),(25,15*side-1.55,5,2.9,2.9),(37,15*side-1.55,4,3.65,4),(50,13*side,-2,5,5),
                   (75,10*side,0,7,7),(86,8*side,0,7,7),(92,8*side,0,6,5)],leg,0)
        body.tube([(92,29.5*side,0,3.22,3.41),(101,28*side,0,3.85,4.3),(114,26*side,1,5.1,5.15),
                   (122,25*side,1,5.8,5.7),(134,22*side,1,5.85,6.5),(141,19*side,1,6.6,6.8),
                   (144,17*side,1,6.3,6.2),(146,16*side,0,4.8,5),(147,15*side,0,2.5,3),(147.6,14*side,0,.2,.2)],arm,3,.39)
        body.trim(29*side,0,96,4.13,4.44,4,arm,0)
        # Shaped oilskin bracers with top and bottom welts.
        jacket.tube([(93,29.6*side,0,3.9,4.6),(96,29.5*side,0,4.5,5.4),
                     (101,28.8*side,1,4.76,5.4),(107,27.5*side,1,5.7,6)],arm,6,.21)
        for z in (96.,97.,102.):jacket.trim((29.5-(z-96)*.15)*side,.5,z,4.98,5.86,.81,arm,4)
        jacket.stud(29*side,-5.28,99,.78,arm)
        # Boot tops catch the gathered cuffs. Above them each leg has its own gusset.
        cx=side*15+b
        breeches.tube([(32,cx,3,4.45,5),(37,cx,2,6.8,7.4),(39,cx,2,7.3,8.2),
            (40,cx,2,8.9,9.6),(42,cx,2,9.35,10.1),(44,cx,1,8.45,9.3),
            (47,14*side+b,0,9.15,10.4),(51,13*side+b,-2,8.6,10),
            (56,13*side+b,-1.5,9,10.2),(67,12*side+b*.6,0,10,11.2),
            (79,10*side+b*.3,0,10.6,12.6),(90,9*side,0,9.4,11.3),(98,8*side,0,8.5,10.5)],leg,1,.78,80,seed=side*3.8)
        breeches.trim(cx,2,37,7.7,8.5,3.8,leg,6)
        breeches.trim(cx,2,38.5,7.8,8.6,.64,leg)
        breeches.stud(cx+side*4.3,-5.35,37,.88,leg)
        jacket.tube([(104,28*side,0,5.9,6.3),(109,27*side,0,6.7,7.1),(111,26*side,1,7.9,8.5),
            (114,26*side,1,8.35,8),(116,26*side,1,6.9,7.5),(118,25*side,1,7.9,8.3),
            (121,25*side,1,7,7.3),(125,24*side,1,7.6,8.1),(132,23*side,1,7,8.2),
            (139,21*side,1,7.9,9),(143,20*side,1,7.9,8.75),(146,19*side,1,6.4,7.5),
            (148,17*side,1,4.3,6),(149,16*side,1,.5,1.)],arm,2,.62,64,seed=side)
        jacket.trim(side*28,0,106,6.8,7.1,5.8,arm,3)
        for z in (105,107.7):jacket.trim(28*side,0,z,6.94,7.28,.44,arm,4)
        jacket.trim(23.6*side,1,128,8.11,8.92,4.6,arm,6)
        for z in (126.4,129.6):jacket.trim(23.6*side,1,z,8.24,9.08,.47,arm,4)
        for y in (-1.3,1.3,3.9):jacket.stud(31.61*side,y,128,.52,arm)
        jacket.stud(side*28,-7.32,106,1.,arm)
    breeches.tube([(81,0,1,15,10),(87,0,0,18.2,12),(96,0,0,18,12),(99,0,0,17,11)],trunk,1,.36)
    # Open storm jacket and broad turned lapels.
    rows=[(85,0,1,22,15),(94,0,0,20,14),(104,0,0,18.6,13.9),(118,0,0,19,14.5),
          (133,0,0,21.2,15),(141,0,0,22.4,14.5),(146,0,0,20,12),(151,0,1,10,8)]
    def opening(z):return .16+.28*ease(z,111,144)+.23*ease(z,99,85)
    jacket.tube(rows,trunk,2,.72,112,opening,steps=12)
    for i in [-1,1]:
        def lapel(u,v):
            z=86+v*62
            a=opening(z)+u*(.15+.21*ease(z,112,140))
            rx=np.interp(z,[r[0] for r in rows],[r[3] for r in rows])
            ry=np.interp(z,[r[0] for r in rows],[r[4] for r in rows])
            return i*(rx+.9)*sin(a),(1-ease(z,85,94))-(ry+.95+sin(u*pi)*.56)*cos(a),z
        jacket.panel(14,68,lapel,trunk,0,i<0)
        for z in (93,109,117,125,133,141):
            x,y,_=lapel(.54,(z-86)/62)
            jacket.stud(x,y-.48,z,1.15,trunk)
            jacket.stud(x,y-1.06,z,.39,trunk,6)
    for z in (109,115,121,127):
        body.stud(0,-10.98,z,.71,trunk,4)
    # Lapped canvas shoulder cape and double needle back seam.
    def yoke(u,v):
        a=1.15+u*(tau-2.3)
        z=132+v*14-4*cos(a*2)*(1-v)
        return ((22.9+.65*sin(9*a))*sin(a),.8-(15.65+.6*sin(7*a))*cos(a),z)
    jacket.panel(84,15,yoke,trunk,0)
    for j in range(3):
        jacket.panel(84,2,lambda u,v:tuple(c*1.007 if i!=2 else c for i,c in enumerate(yoke(u,.034*v+.055*j))),trunk,4 if j==0 else 6)
    for z in (93,106,112,118,124):
        jacket.stud(0,14.68,z,.57,trunk,4)
    belt.trim(0,0,99,20.8,16.3,7.7,trunk,4)
    for z in (95.65,102.4):belt.trim(0,0,z,21,16.51,.53,trunk,6)
    for z in (86.,87.6):
        jacket.tube([(z,0,1,22.64,15.79),(z+.76,0,1,22.67,15.8)],trunk,4,.15,96,opening,steps=2)
    for j in range(14):
        a=tau*j/14
        belt.stud(20.9*sin(a),-16.45*cos(a),99,.71,trunk)
    for x in (-5,5):belt.trim(x,-16.6,99,.72,.84,8.5,trunk)
    for z in (95.15,102.85):belt.trim(0,-16.7,z,5.45,1.2,.99,trunk)
    belt.trim(-14,-12.5,91,6.45,4.6,14,trunk,4)
    belt.trim(-14,-12.5,96,6.75,4.89,5.8,trunk,4)
    for j in range(3):belt.trim(-14,-12.5,85.2+j*.88,6.67,4.83,.53,trunk,6)
    for i in (-1,1):belt.trim(-14+i*4,-16.3,91,1,1.17,12.3,trunk,6)
    belt.stud(-14,-17.3,94,1.22,trunk)
    # Bias cut silk around the neck. Each winding is a closed corrugated tube.
    for j in range(3):
        def scarf(u,v):
            t=tau*u;a=tau*v
            sag=(.5+.5*cos(t-.2))**2
            r=3.91*cos(a)+.62*cos(4*t+2*a)+.37*sin(7*t-3*a)
            return ((16.5-j*2.22+r)*sin(t),(1.-(16.9-j*2.15+r)*cos(t)),
                    148.6+j*3.79+4.25*sin(a)-sag*(12.1-2.5*j)+2.3*sin(2*t+j*.96)+.42*sin(8*t+a))
        wrap.panel(132,30,scarf,lambda z:{'chest':1},None,False,1,.04,.32)
    wrap.tube([(129,8,-17,2.5,2),(132,8,-17,5.4,4.75),(137,8,-16.5,6.1,5),(141,7,-16,4.4,4),(144,7,-15,3.5,2.6)],lambda z:{'chest':1},None,.45,48)
    def fall(u,v):
        z=87+57*v+1.4*sin(6*u)*((1-v)**4)
        return (8+1.7*sin(pi*v)+(u-.5)*(13-4*v),-18.8-1.24*sin(17*u+v*2)-.89*sin(tau*v+u)+6.6*ease(v,.84,1),z)
    wrap.panel(44,90,fall,hem,None,False,.24,.04,.89)
    # Turned underside and hem threads.
    def back(u,v):
        x,y,z=fall(u,v)
        return x,y+.35,z
    wrap.panel(44,90,back,hem,None,True,.24,.04,.89)
    for j in range(21):
        x,y,z=fall((j+.5)/21,0)
        wrap.tube([(z-3.5+sin(j),x+.42*sin(j),y,.092,.1),(z+.54,x,y,.19,.18)],hem,None,.024,8,steps=2)
    foundation=body.make(rig,'Foundation',twill)
    bpy.ops.object.select_all(action='DESELECT')
    foundation.select_set(True);base.select_set(True);bpy.context.view_layer.objects.active=base
    bpy.ops.object.join()
    parts={'Body':base,'Boots':boots,'Breeches':breeches.make(rig,'Sef_Breeches',twill),
           'Jacket':jacket.make(rig,'Sef_Jacket',twill),'Belt':belt.make(rig,'Sef_Belt',twill),
           'Silk':wrap.make(rig,'Sef_Silk',silk)}
    bpy.context.view_layer.objects.active=rig
    rig.data.pose_position='REST'
    manifest={}
    for kind,o in parts.items():
        bpy.ops.object.select_all(action='DESELECT');o.select_set(True);rig.select_set(True)
        for v in o.data.vertices:
            assert 1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.001,(o.name,v.index)
        key='SK_EX_'+actor+('' if kind=='Body' else '_'+kind)
        file=path/(key+'.fbx')
        bpy.ops.export_scene.fbx(filepath=str(file),check_existing=False,use_selection=True,apply_unit_scale=True,
            apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',object_types={'ARMATURE','MESH'},
            primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
            use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,embed_textures=False,path_mode='STRIP',bake_anim=False)
        manifest[kind]=dict(key=key,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),vertices=len(o.data.vertices),
            slots=[m.name for m in o.data.materials])
    (path/(actor+'_Outfit.json')).write_text(json.dumps(manifest,indent=2))
    rig.data.pose_position='POSE'
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True)
    print('LOOM',actor,manifest,flush=True)
    return boots

