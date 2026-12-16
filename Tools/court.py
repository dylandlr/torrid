"""Author Vey's Exchange in Blender and export batched geometry for Unreal."""
import json, sys, random, struct, zlib, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'.deps'), str(ROOT/'Tools')]
import bpy, numpy as np
from mathutils import Vector, Matrix
from math import sin,cos,tau,pi,sqrt
import orrery, vey, instruments

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1348)
rand=random.uniform
choose=random.choice
# sRGB, roughness, metallic, emission, shader, metres per UV repeat
paints={
 'Shale':('795b55',.92,0,0,0,13),'Marl':('b5785e',.92,0,0,0,16),'Highland':('746978',.96,0,0,0,21),'Cypress':('233f33',.89,0,0,0,2), 'Slate':('414950',.35,.03,0,0,2.6), 'Lichen':('596153',.52,.02,0,0,1.8), 'Opal':('44c8cc',.27,.24,1.52,2,1.6), 'Brass':('aa814b',.32,.71,0,1,1.35), 'Basalt':('26323b',.35,.05,0,0,2.3), 'Mist':('c6dfee',.39,.12,1.13,2,2.1),
 'Gold':('e9ad55',.29,.82,0,1,1.4),'Bronze':('9f5735',.42,.72,0,1,1.8),
 'Iron':('38414b',.34,.75,0,1,2),'Ivory':('f7dfae',.4,.1,0,2,2.3),
 'Jade':('147373',.24,.42,0,2,1.1),'Glow':('59f3ec',.26,.05,5,3,1),
 'Sun':('ff9940',.3,.1,8,3,1),'Black':('15202a',.26,.42,0,2,2),
 'Stone':('c78359',.75,.02,0,0,3.6),'Marble':('d9b993',.49,.04,0,2,2),
 'Roof':('387574',.63,.36,0,1,2),'Red':('ae2820',.76,0,0,0,2),
 'Window':('ffbf6d',.3,.05,2.2,1,1),'Wood':('6f3320',.53,.04,0,0,1.8),
 'Ash':('524342',.62,0,0,0,3),'Cobalt':('1c3543',.33,.14,0,2,2.5),
 'Porphyry':('9b4a3e',.36,.13,0,2,2),'Canvas':('d68539',.76,0,0,0,1.8),
 'Green':('526a37',.52,.01,0,0,1.5),'Lime':('879444',.53,.01,0,0,2),
 'Salt':('f6ba85',.95,.0,0,0,10),'Wine':('701528',.6,.03,0,0,3),
 'Eclipse':('100f1f',.99,0,0,0,10)
}
for style,names,repeat in [
 (4,['Wood'],2.7),(5,['Wine','Red','Canvas'],1.86),(6,['Highland','Shale','Marl','Salt'],8.8),
 (7,['Lichen','Slate','Basalt','Ash'],2.13),(8,['Eclipse'],1.5)]:
    for n in names: paints[n]=paints[n][:4]+(style,repeat)
paints['Velvet']=('601727',.79,.01,0,8,1.5)
for name,(c,r,m,e,_,_) in paints.items():
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=tuple((v/255.)**2.2 for v in bytes.fromhex(c))+(1.,)
    mat.roughness=r
    mat.metallic=m
    mat.use_nodes=True
    node=mat.node_tree.nodes.get('Principled BSDF')
    for key,val in {'Base Color':mat.diffuse_color,'Roughness':r,'Metallic':m,'Emission Color':mat.diffuse_color,'Emission Strength':e}.items():
        node.inputs[key].default_value=val

class Batch:
    def __init__(self):
        self.v=[]; self.f=[]; self.m=[]
    def points(self,points):
        start=len(self.v)
        self.v.extend(points)
        return start
    def face(self,mat,*vs):
        self.f.append(vs)
        self.m.append(list(paints).index(mat))
    def quad(self,mat,*p):
        i=self.points(p)
        self.face(mat,*range(i,i+len(p)))
    def strip(self,mat,start,n,ring=True):
        for a in range(n if ring else n-1):
            b=start+(a+1)%n
            self.face(mat,start+a,b,b+n,start+a+n)
    def box(self,mat,x,y,z,w,d,h,ang=0,bevel=0):
        co,si=cos(ang),sin(ang)
        p=self.points((x+co*a-si*b,y+si*a+co*b,z+t) for t,offset in
            ([(-h/2,0),(h/2-bevel,0),(h/2,bevel)] if bevel else [(-h/2,0),(h/2,0)])
            for a,b in [(-w/2+offset,-d/2+offset),(w/2-offset,-d/2+offset),(w/2-offset,d/2-offset),(-w/2+offset,d/2-offset)])
        self.face(mat,p+3,p+2,p+1,p)
        self.strip(mat,p,4)
        if bevel:
            p+=4
            self.strip(mat,p,4)
        self.face(mat,p+4,p+5,p+6,p+7)
    def turn(self,mat,x,y,profile,n=32,closed=False):
        for j,(r,z) in enumerate(profile):
            i=self.points((x+r*cos(a*tau/n),y+r*sin(a*tau/n),z) for a in range(n))
            if j: self.strip(mat,i-n,n)
            elif not closed: self.face(mat,*reversed(range(i,i+n)))
        if not closed: self.face(mat,*range(i,i+n))
    def band(self,mat,x,y,r,z,w,h,n=96):
        self.turn(mat,x,y,[(r-w,z),(r,z),(r,z+h),(r-w,z+h),(r-w,z)],n,True)
    def beam(self,mat,a,b,r,n=8):
        a,b=Vector(a),Vector(b)
        axis=(b-a).normalized()
        u=axis.orthogonal().normalized()*r
        v=axis.cross(u)
        start=self.points([p+u*cos(i*tau/n)+v*sin(i*tau/n) for p in [a,b] for i in range(n)])
        self.strip(mat,start,n)
    def finish(self,name,location=(0,0,0)):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        for key in paints: mesh.materials.append(bpy.data.materials[key])
        mesh.polygons.foreach_set('material_index',np.asarray(self.m,dtype='i'))
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        obj['group']=name
        obj.location=location
        bpy.context.collection.objects.link(obj)
        self.__init__()

g=Batch()
box,turn,quad,band,beam=g.box,g.turn,g.quad,g.band,g.beam

def floor():
    box('Ash',0,-3,-1,24.6,26.6,1.92)
    box('Salt',0,-3,-28.6,48,48,1)
    for x in range(-12,12):
        for y in range(-16,10):
            border=min(x+12,11-x,y+16,9-y)
            mat='Black' if border==0 else ('Cobalt' if border==1 or (abs(x+.5)<=2 and y<0) else choose(['Marble','Marble','Ivory','Marble','Marble']))
            box(mat,x+.5,y+.5,-.061,.996,.996,.12,0,.014)
            if (x+y)%2==0:box('Gold',x,y,.001,.087,.087,.005,pi/4)
    # Inlaid avenue with woven key pattern
    for x in [-1,1]:
        for dx,w,mat in [(1.58,.048,'Gold'),(1.68,.03,'Gold'),(1.835,.16,'Jade'),(1.96,.06,'Gold'),(2.04,.035,'Black'),(9.98,.065,'Bronze')]:
            box(mat,x*dx,-9,.006,w,14,.009)
        for i in range(52):
            box('Gold',x*1.835,-15.9+i*.25,.014,.094,.094,.008,pi/4)
    # astronomical floor chart
    for i in range(64):
        a=i*tau/64
        b=a+tau/64
        v=lambda r,t,h:(cos(t)*r,sin(t)*r,h)
        for r0,r1,mat in [(0.1,2.68,'Black'),(2.68,3.1,'Jade'),(3.1,4.15,'Cobalt'),(4.15,4.33,'Porphyry'),(4.33,4.68,'Black')]:
            quad(mat,v(r0,a,.023),v(r1,a,.023),v(r1,b,.023),v(r0,b,.023))
        mid=(a+b)/2
        r=4.1 if i%2==0 else 3.68
        quad('Gold',v(3.12,a,.026),v(r,mid,.026),v(3.12,mid,.026))
        quad('Bronze',v(3.12,mid,.026),v(r,mid,.026),v(3.12,b,.026))
        for j in range(4):
            t= a+j*tau/256
            w=.2 if j==0 else .073
            box('Gold',cos(t)*(4.61-w/2),sin(t)*(4.61-w/2),.03,w,.022,.011,t)
    for r in [1.46,2.65,2.76,3.05,3.14,4.15,4.34,4.68]:
        band('Gold',0,0,r,.025,.042,.018,128)
    for r,z,base in [(2.09,.05,'Black'),(1.9,.15,'Bronze'),(1.77,.26,'Cobalt'),(1.65,.45,'Gold'),(1.58,.53,'Iron'),(1.43,.61,'Glow')]:
        turn(base,0,0,[(r,.012),(r,z),(r-.038,z+.035)],96)
    for a in range(64):
        t=tau*a/64
        box('Gold',cos(t)*1.5,sin(t)*1.5,.54,.38,.06,.14,t)
    g.finish('Pavement')

def lamp(x,y,z,size=1):
    for mat,prof in [('Bronze',[(.24,0),(.24,.05),(.13,.09),(.16,.19),(.2,.21)]),
                     ('Sun',[(.132,.21),(.145,.46),(.111,.58)]),
                     ('Gold',[(.18,.57),(.19,.62),(.08,.66),(.057,.74),(.01,.8)])]:
        turn(mat,x,y,[(size*r,z+size*h) for r,h in prof],12)
    for k in range(6):
        t=k*tau/6
        a,b=x+.141*size*cos(t),y+.141*size*sin(t)
        beam('Iron',(a,b,z+.21*size),(a,b,z+.62*size),.016*size,5)

def pillar(x,y,i):
    for mat,rad,z,h in [('Ash',.77,.22,.42),('Marble',.67,.48,.14),('Black',.59,.8,.61),('Bronze',.64,1.13,.1),('Marble',.64,6.3,.25),('Gold',.7,6.47,.09),('Stone',.835,6.68,.33)]:
        box(mat,x,y,z,rad*2,rad*2,h,0,.03)
    turn('Stone',x,y,[(.59,1.17),(.58,1.31),(.46,1.5),(.43,2),(.4,5.65),(.48,6),(.57,6.26)],24)
    for z,r,mat in [(1.19,.6,'Gold'),(1.42,.535,'Black'),(1.58,.49,'Bronze'),(1.68,.488,'Gold'),(5.66,.455,'Gold'),(5.83,.47,'Bronze'),(6.12,.56,'Black')]:
        turn(mat,x,y,[(r-.044,z-.05),(r,z),(r,z+.055),(r-.044,z+.085)],24)
    for j in range(12):
        t=tau*j/12
        p,q=cos(t),sin(t)
        beam('Marble',(x+p*.42,y+q*.42,1.72),(x+p*.39,y+q*.39,5.67),.056,6)
        box('Gold',x+p*.488,y+q*.488,6,.16,.16,.32,t)
    if i%2==0:
        turn('Roof',x,y,[(.6,6.8),(.59,7.11),(.4,7.27),(.21,7.36),(.16,8),(.025,9)],16)
        band('Gold',x,y,.29,7.32,.13,.18,16)
    lamp(x,y,6.86,.9)
def arcade(x,y,theta,length,index):
    c,s=cos(theta),sin(theta)
    def pt(d,w,z):
        return (x+c*d-s*w,y+s*d+c*w,z)
    r=length*.5
    box('Ash',*pt(r,0,.15),length,.46,.3,theta,.055)
    box('Roof',*pt(r,0,.94),length,.26,.15,theta,.025)
    box('Gold',*pt(r,0,1.025),length,.29,.032,theta)
    for i in range(1,20):
        a,b,_=pt(length*i/20,0,0)
        if i%5==0:
            box('Marble',a,b,.64,.3,.3,.79,theta,.025)
            if i==10: lamp(a,b,1.04,.79)
        else:
            turn('Bronze',a,b,[(.087,.3),(.078,.4),(.038,.58),(.077,.74),(.05,.88)],8)
    # At eye level the skyline is framed by high lobed masonry arches.
    def arch(u,v,d,z,mat,n):
        for j in range(n+1):
            t=pi*j/n
            p=g.points([pt(r+cos(t)*R,w,z+sin(t)*R*1.15) for R,w in [(u,-d),(u,d),(v,d),(v,-d)]])
            if j: g.strip(mat if mat!='Marble' or j%2 else 'Stone',p-4,4)
    arch(r-.16,r+.33,.32,4.08,'Marble',21)
    arch(r-.205,r-.148,.365,4.08,'Gold',28)
    arch(r+.34,r+.42,.23,4.08,'Bronze',28)
    for offset in (0,length):
        box('Marble',*pt(offset,0,4.04),1.21,1.14,.29,theta,.05)
    beam('Bronze',pt(r,0,4.24+r),pt(r,0,5.86),.021)
    lamp(*pt(r,0,5.16),.95)
    # Sloping festoons and suspended ribbons
    def chain(t):
        return pt(length*t,-.48,5.98-sin(t*pi)*1.92)
    for j in range(27):
        t=j/27
        beam('Gold',chain(t),chain(t+1/27),.021,5)
        if j%3==1:
            a,b,h=chain(t)
            end=rand(.21,.56)
            quad(choose(['Red','Wine','Canvas']),(a,b,h),chain(t+2/27),pt(length*t+.29,-.51,h-end),pt(length*t+.12,-.54,h-end-.14))
def garden(x,y,s):
    # Box tree, ceramic planter, sword ferns and jasmine spilling over the rim
    turn('Jade',x,y,[(.28,0),(.39,.09),(.29,.19),(.56,.67),(.51,.8),(.55,.84),(.55,.94)],24)
    for r,z in [(.39,.09),(.55,.66),(.56,.85)]:
        band('Gold',x,y,r,z,.038,.041,24)
    for k in range(72):
        t=rand(0,tau); a=rand(.15,.52); h=rand(.3,1.35)*s
        dx,dy=cos(t),sin(t)
        leaf=choose(['Green','Green','Lime','Roof'])
        width=rand(.035,.105)
        for j in range(6):
            u=j/5
            r=a*(.22+u*.87)+u*u*.39
            z=.92+h*(1.6*u-u*u*rand_curve)
            w=max(.005,width*sin(pi*u))
            i=g.points([(x+dx*r-dy*w*v,y+dy*r+dx*w*v,z-w*.55*abs(v)) for v in [-1,0,1]])
            if j: g.strip(leaf,i-3,3,False)
    for k in range(6):
        t=rand(0,tau); p=Vector((x+.43*cos(t),y+.43*sin(t),1.02))
        for j in range(8):
            q=p+Vector((rand(-.03,.03)+.035*cos(t),rand(-.03,.03)+.035*sin(t),-.075))
            beam('Green',p,q,.009,4)
            a=Vector((rand(-.09,.09),rand(-.09,.09),-.026))
            b=Vector((a.y*.59,-a.x*.59,-.014))
            quad(choose(['Green','Lime','Ivory']),p,p+a+b,q+a*2,p+a-b)
            p=q

def decorations():
    global rand_curve
    corners=[(-12,-16),(12,-16),(12,10),(-12,10),(-12,-16)]
    for (x0,y0),(x1,y1) in zip(corners,corners[1:]):
        dx,dy=(x1-x0)/4,(y1-y0)/4
        for i in range(4):
            x,y=x0+i*dx,y0+i*dy
            pillar(x,y,i)
            arcade(x,y,math.atan2(dy,dx),math.hypot(dx,dy),i)
    g.finish('Arcade')
    for x in [-1,1]:
        for y in [-13,-6,1,7]:
            rand_curve=rand(.86,1.34)
            garden(x*10.36,y,rand(.75,1.4))
        # hanging slitted silk banners twisting in warm air
        for y in [-9.5,-3,3.5]:
            beam('Gold',(x*12,y,6.6),(x*9.28,y,6.6),.048)
            for j in range(29):
                u=j/28
                for i in range(25):
                    v=i/24
                    a=9.46+v*1.68-.7*u*u
                    b=y+.125*sin(4*pi*v+u*6)+.57*u*u+.1*sin(13*u+v)
                    h=6.58-u*(4.1-abs(v-.5)*1.35+sin(v*pi*9)*.06)
                    p=g.points([(a*x,b,h)])
                    if j and i:
                        g.face('Gold' if i in (2,23) or j in (3,26) else ('Canvas' if y==-3 else 'Red'),p-26,p-25,p,p-1)
        for y in [-11.75,-4.75]:
            a=3.47*x
            turn('Cobalt',a,y,[(.38,0),(.38,.12),(.26,.19),(.18,.73),(.28,.86),(.28,.98)],12)
            lamp(a,y,.98,1.25)
            band('Gold',a,y,.3,.91,.05,.06,12)
        for i in range(20):
            y=rand(-14,8)
            x0=x*rand(9.15,11.1)
            for j in range(8):
                box(choose(['Bronze','Red','Canvas','Wood','Lime']),x0+rand(-.42,.42),y+rand(-.56,.56),.018,.04,rand(.05,.15),.009,rand(0,tau))
    g.finish('Gallery')
    import mercy
    mercy.build(g)

def lift():
    x,y=-8,-11
    # Lift cage with counterweights and a gilded folding grille along the rear.
    for r,h,m in [(1.65,.035,'Iron'),(1.5,.066,'Brass'),(1.44,.085,'Wood')]:
        turn(m,x,y,[(r,.003),(r,h)],64)
    for r,h in [(1.51,.062),(1.32,.091),(1.11,.091),(.64,.091),(1.56,3.2),(1.57,3.38)]:
        band('Gold',x,y,r,h,.042,.018 if h<1 else .074)
    for k in range(60):
        t=tau*k/60
        box('Jade',x+cos(t)*1.22,y+sin(t)*1.22,.098,.119,.051,.012,t)
        if k%5==0: box('Gold',x+cos(t)*.83,y+sin(t)*.83,.1,.32,.061,.014,t)
    for j in range(7):
        t=pi*.5+pi*j/6
        a,b=x+1.41*cos(t),y+1.41*sin(t)
        for name,r,z,h in [('Iron',.085,.06,3.22),('Gold',.129,.14,.16),('Gold',.14,2.84,.2),('Bronze',.062,3.38,4.26)]:
            turn(name,a,b,[(r,z),(r,z+h)],14)
        if j<6:
            u=t+pi/6
            c,d=x+1.41*cos(u),y+1.41*sin(u)
            for i in range(4):
                for m,n in [(0,1),(1,0)]:
                    beam('Brass',((a,c)[m],(b,d)[m],.27+i*.665),((a,c)[n],(b,d)[n],.935+i*.665),.021)
        else: lamp(a,b,3.3)
    turn('Roof',x,y,[(1.54,3.03),(1.64,3.14),(1.56,3.39),(.58,3.82),(.42,4)],40)
    for i in range(12):
        t=tau*i/12
        beam('Gold',(x+1.59*cos(t),y+1.59*sin(t),3.35),(x+.38*cos(t),y+.38*sin(t),3.94),.03)
    turn('Sun',x,y,[(.09,2.69),(.26,2.83),(.21,3.05)])
    for j in [-1,1]:
        turn('Cobalt',x+.43,y+j*1.32,[(.29,.04),(.26,.17),(.139,1.15),(.23,1.21)],16)
        lamp(x+.43,y+j*1.32,1.22,.9)
    # Acoustic projections. Brass diaphragms make each echo's footing explicit.
    for a,b in [(-4.11,-7.73),(-7.77,-2.01),(7.30,-5.10)]:
        for r,z,m in [(.61,.03,'Bronze'),(.57,.06,'Gold'),(.53,.074,'Opal'),(.5,.088,'Black'),(.485,.10,'Brass')]:
            turn(m,a,b,[(r,.001),(r,z)],56)
        for i in range(9):band('Iron',a,b,.13+.038*i,.10,.015,.004,48)
    g.finish('Cage')

def _street_finish(out,group,style):
    # UE's procedural mesh buffers store UVs as half floats. Keep the repeated
    # Court textures in phase by moving all three corners by the same whole
    # tiles. Using the bounds gives both halves of a rectangular face the same
    # origin. Never take individual corners modulo one across a tile boundary.
    uv=out[:,:,9:11]
    uv-=np.rint((uv.min(1)+uv.max(1))*.5)[:,None,:]

    # Rain darkens exposed paving and the foot of the quay. These static
    # batches share the city pivot. Sample the same smooth field at coincident
    # vertices, even where separate stones, bevels or material batches meet.
    if style not in (0,6,7) or not group.startswith(('WdsPaving','WdsKerbs','WdsIsle','WdsCanals')):
        return
    x,y,z=(out[:,:,k]*.01 for k in range(3))
    damp=.5+.27*np.sin(.92*x+.41*y)+.23*np.sin(1.51*y-.63*x)
    damp*=np.clip(1.-np.abs(z)/.43,0.,1.)*(out[:,:,13]==0)
    out[:,:,11]-=.08*damp
    out[:,:,14:17]*=1.-damp[:,:,None]*np.array([.17,.14,.1],np.float32)

def export(filename="Vey.tide"):
    bpy.context.view_layer.update()
    dest=ROOT/'Content'/'Models'
    dest.mkdir(parents=True,exist_ok=True)
    meta=[]
    for obj in list(bpy.context.scene.objects):
        if obj.type!='MESH': continue
        group=obj['group']
        mesh=obj.data
        mesh.calc_loop_triangles()
        tri=mesh.loop_triangles
        count=len(tri)
        print(group,count,flush=True)
        p=np.zeros((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',p.ravel())
        ind=np.zeros((count,3),np.int32)
        tri.foreach_get('vertices',ind.ravel())
        mi=np.zeros(count,np.int32)
        tri.foreach_get('material_index',mi)
        centers=np.array(obj.location,dtype=np.float32)
        verts=p[ind] @ np.array(obj.matrix_world.to_3x3(),dtype=np.float32).T
        d=np.cross(verts[:,1]-verts[:,0],verts[:,2]-verts[:,0])
        normals=d/np.maximum(1e-12,np.linalg.norm(d,axis=1)[:,None])
        # Average adjacent face normals only at shallow angles. Hard cut edges,
        # mouldings and bevels keep their planes while turned profiles read round.
        shared=np.zeros_like(p)
        for j in range(3):
            np.add.at(shared,ind[:,j],normals)
        shared/=np.maximum(1e-12,np.linalg.norm(shared,axis=1)[:,None])
        mids=np.argmax(np.abs(normals),axis=1)
        params=[paints[m.name] for m in mesh.materials]
        for style in range(9):
            ids=np.flatnonzero((np.array([v[4] for v in params])[mi]==style)&(np.linalg.norm(normals,axis=1)>.95))
            if not ids.size: continue
            pos=verts[ids]
            mat=mi[ids]
            norm=normals[ids]
            axis=mids[ids]
            smooth=shared[ind[ids]]
            corner=np.where((np.sum(smooth*norm[:,None,:],axis=2)>.925)[:,:,None],smooth,norm[:,None,:])
            # tangent direction and box projection perpendicular to largest normal
            tx=(axis==0).astype(int)
            ty=np.where(axis==2,1,2)
            tan=np.eye(3)[tx][:,None,:]
            tan=tan-np.sum(tan*corner,axis=2)[:,:,None]*corner
            tan/=np.maximum(1e-9,np.linalg.norm(tan,axis=2)[:,:,None])
            uv=pos[np.arange(len(ids))[:,None,None],np.arange(3)[None,:,None],np.stack((tx,ty),-1)[:,None,:]]
            uv[:,:,1]*=-1
            uv/=np.array([v[5] for v in params])[mat,None,None]
            out=np.zeros((len(ids),3,18),'<f4')
            out[:,:,:3]=pos[:,:,[1,0,2]]*100
            out[:,:,3:6]=corner[:,:,[1,0,2]]
            out[:,:,6:9]=tan[:,:,[1,0,2]]
            out[:,:,9:11]=uv
            out[:,:,11:14]=np.array([v[1:4] for v in params])[mat,None,:]
            out[:,:,14:17]=np.array([[(t/255)**2.2 for t in bytes.fromhex(v[0])] for v in params])[mat,None,:]
            out[:,:,17]=1
            if filename=='Streets.tide':
                _street_finish(out,group,style)
            assert np.isfinite(out).all()
            raw=out.tobytes()
            meta.append((group,style,centers[[1,0,2]]*100,len(raw),zlib.compress(raw,4)))
    with (dest/filename).open('wb') as f:
        f.write(struct.pack('<4si',b'VEY1',len(meta)))
        for group,style,loc,n,b in meta:
            f.write(struct.pack('<16si3fii',group.encode(),style,*loc,n,len(b)))
            f.write(b)
    print('Total triangles',sum(m[3] for m in meta)//216,flush=True)

if __name__=='__main__':
    bpy.context.preferences.filepaths.save_version=0
    floor()
    decorations()
    lift()
    orrery.build()
    vey.build()
    instruments.build()
    import undercroft, quay
    undercroft.build(g)
    quay.build(g)
    # The second vessel is free to circle Vey, detached from the moorings.
    with quay.at(g,0,128,51,0):
        quay.envelope(g)
        quay.seal(g)
        quay.gondola(g)
    g.finish('Courier',(0,128,51))
    (ROOT/'Content'/'Models'/'Market.json').write_text(json.dumps({
        'walkways':quay.walkways(),'blocks':quay.blocks(),'lights':quay.lights()
    }))
    (ROOT/'Content'/'Models'/'Practical.json').write_text(json.dumps({'lights':undercroft.lights()}))
    export()
    bpy.ops.object.camera_add(location=(0,-13,1.68),rotation=(math.radians(102),0,0))
    camera=bpy.context.object
    camera.data.lens=24
    bpy.context.scene.camera=camera
    bpy.ops.object.light_add(type='SUN',rotation=(math.radians(60),math.radians(-20),math.radians(-15)))
    bpy.context.object.data.energy=3.5
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Art'/'Vey.blend'),compress=True)
