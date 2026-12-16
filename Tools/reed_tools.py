"""Original Torrid workshop props. Blender 5.3 background build, local assets only.
blender --background --factory-startup --python-exit-code 4 --python Tools/reed_tools.py
World units are metres. +Z up, facade on -Y. Reopen Tools.blend for the paired display.
"""
import bpy, bmesh, math, json
from math import pi, sin, cos, atan2
from mathutils import Vector as V, Quaternion as Q
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parents[1]
out=root/'Art'/'Reeds'
log=root/'Saved'/'ReedTools'
for p in (out,log):
    p.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
S=bpy.context.scene
S.unit_settings.system='METRIC'
S.unit_settings.scale_length=1.
S.unit_settings.length_unit='METERS'
Z,X,Y=V((0,0,1)),V((1,0,0)),V((0,1,0))
F=-Y
T=2*pi
font=bpy.data.fonts.load(str(root/'Content'/'Story'/'cinzel.ttf'))
names='Sand Ivory Ochre Teal Oxide Soot Brass Copper Steel Walnut Linen BlueGlass WarmGlass Glow Jade Red'.split()
palette='b58c5c e8dbbb c28535 194345 447062 242323 c69444 af5d36 64696a 6b3823 c8b992 1d5965 c77923 ffd987 407455 872f26'.split()
materials={}
for name,color in zip(names,palette):
    m=bpy.data.materials.new(name)
    rgb=tuple((k/255.)**2.2 for k in bytes.fromhex(color))
    m.diffuse_color=(*rgb,1.)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1.)
    bs.inputs['Metallic'].default_value=.79 if name in ('Brass','Copper','Steel') else .14
    bs.inputs['Roughness'].default_value=.21 if name in ('BlueGlass','WarmGlass','Jade') else .6 if name=='Walnut' else .34
    if name=='Glow':
        bs.inputs['Emission Color'].default_value=(*rgb,1.)
        bs.inputs['Emission Strength'].default_value=2.
    materials[name]=m

Br,Cu,Iv,St,Te,Gl,Bl,Wa,Ox,So,Re='Brass Copper Ivory Steel Teal Glow BlueGlass Walnut Oxide Soot Red'.split()
def reset():
    global vertices,faces,surfaces
    vertices=[];faces=[];surfaces=[]

def points(ps):
    i=len(vertices)
    vertices.extend(ps)
    return list(range(i,len(vertices)))
def face(indices,mat):
    faces.append(tuple(indices))
    surfaces.append(mat)
def join(a,b,mat):
    for i in range(len(a)):
        j=(i+1)%len(a)
        face((a[i],a[j],b[j],b[i]),mat)
def axes(axis):
    w=V(axis).normalized()
    u=X if abs(w.x)<.89 else Y
    u=(u-u.dot(w)*w).normalized()
    return u,w.cross(u),w
def lathe(c,profile,m,axis=Z,n=32,open_ring=False):
    c=V(c);u,v,w=axes(axis)
    spoke=[u*cos(T*i/n)+v*sin(T*i/n) for i in range(n)]
    rings=[]
    for a in profile:
        h,r=a[:2]
        row=points([c+w*h+d*r for d in spoke])
        if rings:
            join(rings[-1],row,a[2] if len(a)>2 else m)
        rings.append(row)
    if open_ring:
        join(rings[-1],rings[0],m)
    else:
        face(rings[0][::-1],m)
        face(rings[-1],m)

def drum(c,r,d,m,axis=Z,n=32,b=.001):
    b=min(b,d*.23,r*.23)
    h=d*.5
    lathe(c,[(-h,r-b),(-h+b,r),(h-b,r),(h,r-b)],m,axis,n)
def rim(c,r,w,d,m,axis=Z,n=40,b=.001):
    h=d*.5;b=min(b,w*.26,h*.44)
    lathe(c,[(-h,r-b),(-h+b,r),(h-b,r),(h,r-b),(h,r-w+b),(h-b,r-w),(-h+b,r-w),(-h,r-w+b)],m,axis,n,True)
def box(c,size,m,b=.003,q=None):
    q=q or Q()
    c=V(c)
    a,d,h=(v*.5 for v in size)
    b=min(b,.46*a,.46*d,.42*h)
    old=None
    for z,cut in ((-h,.72*b),(-h+b,0),(h-b,0),(h,.72*b)):
        w=a-cut;j=d-cut;k=b-.4*cut
        row=points([c+q@V((x,y,z)) for x,y in ((-w+k,-j),(w-k,-j),(w,-j+k),(w,j-k),(w-k,j),(-w+k,j),(-w,j-k),(-w,-j+k))])
        if old is None:face(row[::-1],m)
        else:join(old,row,m)
        old=row
    face(row,m)
def bar(a,b,w,d,m):
    a=V(a);b=V(b);vec=b-a
    rot=Q(Y,atan2(vec.x,vec.z)) if abs(vec.y)<1e-8 else Z.rotation_difference(vec.normalized())
    box((a+b)/2,(w,d,vec.length),m,.1*min(w,d),rot)
def rod(a,b,r,m,n=12):
    a=V(a);b=V(b)
    drum((a+b)/2,r,(b-a).length,m,b-a,n,.18*r)
def hose(knots,r,m,n=12,bend=.24):
    k=list(map(V,knots))
    route=[k[0]]
    for a,b,c in zip(k,k[1:],k[2:]):
        t=min((b-a).length,(b-c).length)*bend
        l=b+(a-b).normalized()*t
        h=b+(c-b).normalized()*t
        for i in range(6):
            x=i/5
            route.append(l*(1-x)**2+2*(1-x)*x*b+h*x*x)
    route.append(k[-1])
    prev=None
    for i,p in enumerate(route):
        w=(route[min(i+1,len(route)-1)]-route[max(i-1,0)]).normalized()
        if i==0:u=axes(w)[0]
        u=(u-u.dot(w)*w).normalized()
        v=w.cross(u)
        row=points([p+r*(u*cos(T*j/n)+v*sin(T*j/n)) for j in range(n)])
        if prev is None:face(row[::-1],m)
        else:join(prev,row,m)
        prev=row
    face(row,m)
def plate(c,coords,d,m):
    c=V(c)
    a=points([c+V((x,d*.5,z)) for x,z in coords])
    b=points([c+V((x,-d*.5,z)) for x,z in coords])
    area=sum(x1*z2-x2*z1 for (x1,z1),(x2,z2) in zip(coords,coords[1:]+coords[:1]))
    if area<0:a.reverse();b.reverse()
    face(a[::-1],m);join(a,b,m);face(b,m)
def text(c,body,w,h,depth,m):
    cv=bpy.data.curves.new('Stamp','FONT')
    cv.font=font
    cv.body=body;cv.align_x='CENTER';cv.align_y='CENTER'
    cv.resolution_u=4
    cv.extrude=.062
    ob=bpy.data.objects.new('Stamp',cv);S.collection.objects.link(ob)
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=e.to_mesh()
    ps=np.array([v.co[:] for v in mesh.vertices])
    ps-=.5*(ps.max(axis=0)+ps.min(axis=0))
    ps*=np.array([w,h,depth])/np.maximum(np.ptp(ps,axis=0),1e-9)
    idx=points([V(c)+V((x,-z,y)) for x,y,z in ps])
    for p in mesh.polygons:
        face([idx[i] for i in p.vertices],m)
    e.to_mesh_clear();bpy.data.objects.remove(ob,do_unlink=True)
def stud(c,r=.008,m=Br):
    c=V(c)
    drum(c,r,r*.62,m,F,10,r*.11)
    box(c+F*r*.309,(1.28*r,.075*r,.14*r),So,.025*r,Q(Y,(c.x+c.z)*34.))
def pear(c,scale,m=Iv):
    c=V(c);k=scale
    # Split pear logotype, a forked sapling enclosed by a pear outline.
    for s in (-1,1):
        curve=[(0,-.91),(.32,-.86),(.58,-.66),(.69,-.29),(.61,.07),(.37,.34),(.22,.66),(0,.68)]
        hose([c+V((x*s*k,0,z*k)) for x,z in curve],.046*k,m,8,.42)
        hose([c+V((x*s*k,0,z*k)) for x,z in [(0,-.41),(.29,-.13),(.29,.21)]],.054*k,m,8,.32)
    rod(c-Z*k*.73,c+Z*k*.22,k*.049,m)
    rod(c+Z*k*.64,c+V((.095*k,0,.93*k)),k*.045,m)
    plate(c,[(x*k,z*k) for x,z in [(.033,.799),(-.14,1.025),(-.46,1.018),(-.32,.826),(-.12,.765)]],k*.068,m)
def knurl(c,r,length,num,axis,m,width):
    c=V(c)
    u,v,w=axes(axis)
    for j in range(num):
        a=T*j/num
        p=c+r*(cos(a)*u+sin(a)*v)
        rod(p-w*length*.5,p+w*length*.5,width,m,6)
def dial(c,r,m=Br,hot=.78,angle=.43):
    c=V(c)
    drum(c,r,.28*r,So,F,64,.038*r)
    rim(c+F*.128*r,r*.983,r*.11,r*.14,m,F,64,.025*r)
    drum(c+F*.149*r,r*.87,.052*r,Iv,F,56,.008*r)
    rim(c+F*.17*r,r*.851,.028*r,.039*r,Te,F,60,.004*r)
    center=c+F*.179*r
    for i in range(41):
        t=i/40
        a=(t-.5)*4.64
        ray=X*sin(a)+Z*cos(a)
        strong=i%5==0
        bar(center+ray*(r*(.59 if strong else .695)),center+ray*.79*r,r*(.03 if strong else .016),r*.012,Re if t>=hot else So)
    text(center-Z*.37*r,'VEY',r*.605,r*.172,.012*r,So)
    ray=X*sin((angle-.5)*4.64)+Z*cos((angle-.5)*4.64)
    bar(center+F*.029*r-ray*r*.21,center+F*.029*r+ray*r*.713,.039*r,.018*r,Re)
    drum(center+F*.061*r,.113*r,.093*r,Br,F,18,.009*r)
    drum(center+F*.116*r,.044*r,.043*r,So,F,10)

def scale():
    # Counterweighted twin balance on a fluted old Exchange writing desk.
    for s in (-1,1):
        for a in (-1,1):
            base=(s*.582,a*.235,0)
            lathe(base,[(0,.072),(.021,.072),(.041,.057),(.068,.061,Wa),(.112,.047,Wa),(.138,.048,Br)],Br,n=20)
        box((s*.582,0,.128),(.154,.576,.064),Te,.013)
        for a in (-1,1):
            origin=V((s*.582,a*.234,0))
            lathe(origin,[(.15,.055),(.176,.061),(.193,.053),(.213,.042),(.532,.048,Iv),(.548,.063),(.571,.063),(.578,.054)],Br,n=24)
            for i in range(10):
                ang=T*i/10
                d=V((cos(ang),sin(ang),0))
                rod(origin+d*.042+Z*.222,origin+d*.047+Z*.524,.0031,Ox,6)
        box((s*.582,0,.579),(.155,.59,.053),Wa,.007)
        for a in (-1,1):
            bar((s*.582,a*.13,.49),(s*.426,a*.13,.57),.036,.041,Br)
    for pos,dims,mat in [
        ((0,0,.212),(1.142,.338,.057),Wa),((0,0,.247),(1.125,.355,.018),Br),
        ((0,0,.604),(1.338,.613,.051),Br),((0,0,.703),(1.327,.61,.165),Te),
        ((0,0,.782),(1.392,.664,.041),Br),((0,0,.816),(1.45,.702,.028),Wa)]:
        box(pos,dims,mat,.011)
    for s in (-1,1):
        x=s*.46
        box((x,-.306,.702),(.357,.029,.124),Wa,.009)
        for z in (.655,.749):
            box((x,-.322,z),(.329,.003,.005),Br)
        for side in (-1,1):
            stud((x+side*.119,-.325,.7))
            rod((x+side*.056,-.324,.704),(x+side*.056,-.346,.704),.007,Br)
        rod((x-.063,-.346,.704),(x+.063,-.346,.704),.009,Br)
    box((0,-.311,.701),(.522,.029,.146),Br,.011)
    box((0,-.328,.701),(.493,.01,.121),Te,.006)
    text((0,-.336,.713),'ORR & FINCH',.411,.047,.007,Iv)
    text((0,-.336,.668),'WATER  WEIGHERS',.257,.016,.006,Br)
    for s in (-1,1):stud((s*.234,-.336,.701),.01)
    # Upright presentation notch. The top at 905 mm is the token pivot.
    drum((0,-.222,.848),.104,.036,Te,Z,32,.005)
    drum((0,-.222,.873),.092,.016,Br)
    box((0,-.222,.893),(.154,.067,.024),Wa,.005)
    for a in (-1,1):
        box((0,-.222+a*.021,.908),(.117,.006,.011),Br,.001)
    p=V((0,.079,0))
    lathe(p,[(.83,.172),(.846,.172),(.858,.152),(.872,.148,Te),(.901,.099,Te),(.93,.079),(.964,.048),(.987,.056),(1.003,.056),(1.338,.047,Iv),(1.365,.06),(1.394,.063,Te),(1.443,.061)],Br,n=40)
    for i in range(16):
        a=T*i/16
        v=X*cos(a)+Y*sin(a)
        rod(p+v*.055+Z*1.012,p+v*.047+Z*1.329,.0036,Br,8)
    for s in (-1,1):
        # Openwork cast truss over a real air gap.
        bar((0,.076,1.405),(s*.439,.076,1.425+s*.009),.025,.043,Te)
        bar((0,.076,1.469),(s*.439,.076,1.425+s*.009),.016,.03,Br)
        for k in range(4):
            u=.097+.076*k
            bar((u*s,.076,1.405+u*(.02+s*.009)/.439),(s*(u+.051),.076,1.469+(.051+u)*(-.044+s*.009)/.439),.009,.019,Br)
        drum((s*.439,.076,1.425+s*.009),.032,.079,Br,Y,22,.003)
        stud((s*.439,.035,1.425+s*.009),.013,Te)
        pan=V((s*.439,.076,1.008+s*.009))
        # Fine rolled rims and three independent suspension points.
        lathe(pan,[(0,.048),(.009,.077),(.023,.128),(.052,.174),(.066,.181),(.073,.18),(.073,.171),(.062,.167),(.037,.123,Iv),(.023,.071,Iv)],Br,n=56)
        for i in range(3):
            a=T*i/3+.37
            tip=pan+.178*(X*cos(a)+Y*sin(a))+Z*.068
            apex=pan+Z*.401
            rod(tip,apex,.0026,Br,8)
            for j in range(1,7):
                c=tip.lerp(apex,j/7.)
                drum(c,.0041,.0065,Cu,apex-tip,8)
            drum(tip,.009,.016,Br,Z,10)
        if s>0:
            drum(pan+Z*.044,.128,.004,Bl,Z,48)
            rim(pan+Z*.046,.118,.003,.003,'Jade',Z,56)
        else:
            for k in range(3):
                a=T*k/3
                c=pan+V((cos(a)*.058,sin(a)*.058,.021))
                h=.047+k*.02
                lathe(c,[(0,.041),(.01,.041),(h,.029,So),(h+.008,.026),(h+.011,.01),(h+.028,.011)],Br,n=16)
    drum((0,.03,1.437),.046,.057,Br,F,24)
    dial((0,-.007,1.437),.124,Br,.785,.53)
    for s in (-1,1):
        hose([(s*.03,.08,1.329),(s*.118,.08,1.353),(s*.151,.08,1.413)],.008,Br)
    for k in range(6):
        r=.027+.006*k
        q=V((.358+.113*(k%3),-.149-.122*(k//3),.83))
        lathe(q,[(0,r),(.005,r),(.012,r*.92),(.017+.009*k,r*.74,So),(.023+.009*k,r*.66),(.027+.009*k,.008),(.04+.009*k,.009)],Br,n=16)
    box((-.407,-.212,.844),(.366,.169,.028),Te,.006)
    box((-.407,-.212,.86),(.342,.145,.006),'Linen')
    for i in range(6):
        box((-.43,-.264+i*.021,.864),(.263 if i<4 else .187,.0018,.0015),Ox,.0002)
    rod((-.519,-.228,.869),(-.311,-.155,.869),.005,Cu,10)

def token():
    c=V((0,0,.06))
    drum(c,.0592,.011,Br,F,96,.0014)
    knurl(c,.0591,.0078,76,F,Cu,.0009)
    for s in (-1,1):
        rim(c+F*.0056*s,.0571,.0056,.0037,Br,F,72,.00046)
        drum(c+F*.0061*s,.0518,.0026,Te,F,72,.00042)
        rim(c+F*.00736*s,.0488,.0018,.001,Br,F,80,.00021)
        for k in range(16):
            a=T*k/16
            q=c+F*.00775*s+(X*sin(a)+Z*cos(a))*.0442
            drum(q,.00116,.00104,Br,F,8,.00014)
    pear(c+F*.0081,.033,Br)
    for s in (-1,1):
        drum(c+X*.032*s+F*.00835,.004,.002,Iv,F,6,.00036)
        drum(c+X*.032*s+F*.0093,.00235,.00094,'Jade',F,12,.00016)
    rim(c-F*.008,.038,.003,.002,Br,F,58,.00055)
    for j in range(3):
        a=T*j/3
        q=c-F*.0083+(X*sin(a)+Z*cos(a))*.015
        rim(q,.012,.002,.0023,Iv,F,24,.00021)
    text(c-Z*.0356+F*.008,'XVIII',.021,.0043,.0011,Iv)

def bench():
    # Riveted test frame. Open truss, insulated header and nine spring columns.
    for s in (-1,1):
        x=.606*s
        for j in (-1,1):
            box((x,j*.243,.034),(.174,.147,.068),So,.014)
            box((x,j*.243,.086),(.124,.114,.041),Cu,.008)
            box((x,j*.243,.395),(.093,.096,.597),Te,.009)
            for z in (.154,.626):
                box((x,j*.243,z),(.116,.123,.064),St,.007)
                stud((x,j*.243-.064,z),.013,Br)
        bar((x,-.223,.189),(x,.222,.63),.061,.036,Ox)
        bar((x,.223,.189),(x,-.222,.63),.03,.036,Cu)
        bar((x,-.192,.429),(s*.348,-.192,.67),.047,.05,St)
    box((0,.13,.195),(1.19,.263,.06),So,.009)
    # The pressure reservoir with collar hoops and a copper return to the tabletop.
    drum((0,.112,.403),.145,1.02,Ox,X,36,.028)
    for i in (-1,1):
        for d in (.23,.469):
            drum((i*d,.112,.403),.152,.035,Br if d>.3 else St,X,36,.003)
        drum((i*.51,.112,.403),.112,.044,Cu,X,28,.013)
    hose([(-.53,.112,.403),(-.558,.112,.403),(-.558,-.051,.403),(-.558,-.051,.713)],.024,Cu)
    for s in (-1,1):
        box((s*.586,0,.121),(.065,.51,.047),St,.007)
        box((s*.239,.112,.235),(.105,.212,.068),Te,.006)
    for k in range(5):
        y=-.219+k*.094
        rod((-.594,y,.123),(.594,y,.123),.013,St)
    box((0,0,.728),(1.414,.656,.126),Te,.016)
    box((0,0,.808),(1.494,.702,.047),St,.01)
    box((0,0,.837),(1.477,.684,.011),Wa,.003)
    box((0,-.33,.731),(.614,.023,.092),Cu,.005)
    box((0,-.342,.731),(.594,.008,.078),So,.003)
    text((0,-.348,.732),'NINE   REEDS',.445,.055,.006,Iv)
    for s in (-1,1):
        for k in range(5):
            stud((s*(.273+.097*k),-.348 if k==0 else -.332,.73),.011,Br)
    # Pressure yoke, gauge, pump and line bleeds.
    for x in (-.601,.052,.615):
        box((x,.237,1.117),(.06,.073,.566),So,.009)
        box((x,.234,.885),(.1,.104,.081),Cu,.006)
    box((.331,.223,1.39),(.664,.083,.069),Te,.012)
    box((.331,.216,1.436),(.687,.091,.028),Br,.007)
    box((.326,.211,.944),(.613,.114,.067),Ox,.01)
    box((.331,.155,1.39),(.557,.095,.056),Ox,.006)
    box((.331,.148,.949),(.557,.103,.051),Te,.007)
    for i in range(9):
        x=.101+.057*i
        h=.233+.013*i
        drum((x,.138,1.165),.017,.399,Iv,Z,18)
        drum((x,.125,1.165),.013,.366,St,Z,12)
        drum((x,.111,.973+h*.5),.012,h,Bl if i<7 else 'WarmGlass',Z,12)
        for z in (.979,1.351):
            drum((x,.138,z),.024,.045,Br,Z,12,.004)
        drum((x,.107,.969+h),.014,.019,Re,Z,10)
        for j in range(5):
            box((x,.107,1.033+j*.056),(.021,.024,.004),Br,.00045)
    drum((-.281,.168,1.213),.236,.134,Te,F,48,.014)
    drum((-.281,.081,1.213),.135,.084,Br,F,36,.01)
    dial((-.281,.032,1.213),.216,Cu,.734,.611)
    for x in (-.49,-.072):
        bar((x,.199,.843),(x,.199,1.241),.045,.046,St)
    hose([(-.599,.21,.929),(-.599,.21,1.478),(.62,.21,1.478),(.62,.21,.974)],.019,Cu,16,.19)
    for x in (-.398,-.068,.255,.479):
        drum((x,.21,1.478),.024,.039,Br,X,12)
    # Calibrated outlet nozzle high enough for the phial to lift out.
    c=V((.345,-.17,0))
    lathe(c,[(.8425,.102),(.854,.102),(.86,.096,Br),(.874,.088),(.885,.08,St),(.895,.075,Br)],So,n=40)
    rim(c+Z*.896,.069,.014,.009,Te,Z,40)
    for i in range(8):
        a=T*i/8
        drum(c+Z*.895+.064*(X*cos(a)+Y*sin(a)),.004,.009,Br,Z,8)
    hose([(.615,.24,1.323),(.615,-.17,1.323),(.345,-.17,1.323),(.345,-.17,1.236)],.018,Cu,16)
    lathe(c,[(1.215,.019),(1.223,.026),(1.245,.027),(1.248,.039),(1.287,.039,Te),(1.295,.021)],Br,n=24)
    for i in range(3):
        drum(c+Z*(1.254+.011*i),.041,.004,Br,Z,20)
    # Manifold pipes, isolated test valve, six-spoke wheel and vernier.
    box((-.033,.215,1.002),(.215,.063,.152),St,.01)
    for i in range(3):
        x=-.098+.062*i
        y=-.21+.033*i
        hose([(x,y,.852),(x,y,.958+i*.036),(x,.198,.958+i*.036)],.012,Cu,12)
        drum((x,y,.869),.021,.049,Br,Z,8)
        drum((x,.187,.958+i*.036),.02,.042,Br,Y,8)
    box((-.424,-.16,.916),(.41,.237,.144),Te,.025)
    for i in range(8):
        box((-.53+.032*i,-.281,.916),(.014,.008,.087),So,.002)
    center=V((-.424,-.167,1.069))
    drum(center-Z*.049,.044,.109,Br,Z,18)
    rim(center,.17,.021,.028,Re,Z,54,.005)
    drum(center,.047,.048,Cu,Z,12)
    for i in range(6):
        a=T*i/6
        rod(center,center+.156*(X*cos(a)+Y*sin(a)),.008,Re)
    drum(center+Z*.03,.026,.021,Br,Z,6)
    drum(center+X*.156+Z*.04,.013,.081,So,Z,16)
    dial((.604,-.206,.99),.103,Br,.83,.32)
    rod((.604,-.179,.843),(.604,-.179,.977),.024,St)

def phial():
    lathe((0,0,0),[(0,.033),(.003,.038),(.012,.038),(.016,.035),(.026,.034,Te),
        (.029,.03),(.032,.029),(.037,.028),(.042,.031,So),(.139,.031,So),(.149,.029,Bl),
        (.153,.026),(.158,.031,Cu),(.167,.031),(.173,.025),(.179,.022,Iv),(.192,.017,Iv),
        (.199,.017,Br),(.203,.022),(.214,.022,Te),(.217,.019),(.22,.014),(.23,.012,Iv)],Br,n=52)
    knurl((0,0,.009),.038,.009,43,Z,Cu,.00077)
    knurl((0,0,.209),.0219,.009,25,Z,Br,.00079)
    for k in range(6):
        a=T*k/6
        v=X*cos(a)+Y*sin(a)
        rod(v*.032+Z*.023,v*.032+Z*.156,.00227,Br,10)
        for z in (.031,.151):
            drum(v*.032+Z*z,.0035,.007,Cu,Z,8)
    for z in (.046,.14):
        rim((0,0,z),.035,.005,.006,Br,Z,48,.0008)
    box((0,-.031,.093),(.023,.006,.076),Iv,.002)
    box((-.005,-.0344,.093),(.004,.0018,.061),Bl,.00072)
    for i in range(9):
        box((.004,-.0346,.066+i*.0065),(.004 if i%2 else .009,.001,.00131),Re if i>6 else Te,.00014)
    box((0,-.031,.134),(.019,.005,.011),Te,.00075)
    text((0,-.03365,.134),'IX',.013,.006,.001,Br)
    for z in (.178,.189):
        drum((0,0,z),.021 if z<.18 else .0187,.002,Te,Z,36)
    drum((0,0,.2295),.009,.001,Re,Z,24,.0002)

def geometry(mesh):
    co=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get('co',co)
    vi=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get('vertex_index',vi)
    return co.reshape((-1,3)).astype(float),vi.reshape((-1,3))

def create(name,build):
    reset()
    build()
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    slots=list(dict.fromkeys(surfaces))
    for m in slots:mesh.materials.append(materials[m])
    mesh.polygons.foreach_set('material_index',np.array([slots.index(k) for k in surfaces],dtype=np.int32))
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=bm.faces[:])
    bmesh.ops.dissolve_degenerate(bm,dist=1e-6,edges=bm.edges[:])
    bmesh.ops.triangulate(bm,faces=bm.faces[:])
    tiny=[f for f in bm.faces if f.calc_area()<1.e-10]
    if tiny:bmesh.ops.delete(bm,geom=tiny,context='FACES')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    co,tri=geometry(mesh)
    lo=co.min(axis=0);hi=co.max(axis=0)
    centre=(lo+hi)/2;centre[2]=lo[2]
    mesh.vertices.foreach_set('co',(co-centre).astype(np.float32).ravel())
    # Metric face projection. Shared tiled materials intentionally repeat and overlap.
    xyz=co[tri]
    n=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    n/=np.linalg.norm(n,axis=1)[:,None]
    u=np.zeros_like(n);u[:,0]=1.
    u[np.abs(n[:,0])>.88]=[0,1,0]
    u-=np.sum(u*n,axis=1)[:,None]*n
    u/=np.linalg.norm(u,axis=1)[:,None]
    v=np.cross(n,u)
    uv=np.stack([np.einsum('ijk,ik->ij',xyz,k) for k in (u,v)],axis=-1)
    mesh.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.astype(np.float32).ravel())
    mesh.update()
    mesh.calc_tangents()
    ob=bpy.data.objects.new(name,mesh)
    S.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    bpy.context.view_layer.update()
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,object_types={'MESH'},global_scale=1.,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',use_triangles=True,use_tspace=True,bake_anim=False,use_custom_props=False,mesh_smooth_type='FACE',path_mode='STRIP',add_leaf_bones=False)
    print(name,'bounds',lo,hi,'offset',centre,'tris',len(mesh.polygons),flush=True)
    report[name]=dict(size=list(ob.dimensions),centre=centre.tolist(),vertices=len(mesh.vertices),triangles=len(mesh.polygons),slots=slots)
    return ob,V(centre)

report={}
for station,collectible,pos,seat in [(scale,token,(-.89,0,0),(0,-.222,.905)),(bench,phial,(.89,0,0),(.345,-.17,.895))]:
    desk,off=create('SM_'+station.__name__.title(),station)
    desk.location=pos
    item,delta=create('SM_'+collectible.__name__.title(),collectible)
    item.location=V(pos)+V(seat)-off
    report[desk.name]['itemSeat']=list(item.location-desk.location)

S.world=bpy.data.worlds.new('Foundry')
S.world.color=(.043,.048,.055)
for loc,power,size,color in [((-2,-2.4,3.65),340,2.65,(1,.87,.71)),((2,-2,2.5),230,2.1,(.73,.86,1)),((.3,1.7,3.3),420,2.31,(1,.76,.54))]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    l=bpy.context.object
    l.data.energy=power;l.data.shape='DISK';l.data.size=size;l.data.color=color
    l.rotation_euler=(V((0,0,.85))-V(loc)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,-5.75,2.41))
cam=bpy.context.object
cam.data.lens=60
cam.rotation_euler=(V((0,0,.781))-cam.location).to_track_quat('-Z','Y').to_euler()
S.camera=cam
S.render.engine='CYCLES'
S.cycles.samples=6;S.cycles.use_denoising=True
S.render.resolution_x=1920;S.render.resolution_y=1080;S.render.resolution_percentage=100
S.render.image_settings.file_format='JPEG';S.render.image_settings.quality=95
S.render.filepath='//../../Saved/ReedTools/Pair.jpg'
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Tools.blend'))
bpy.ops.render.render(write_still=True)
for name in ('SM_Token','SM_Phial'):
    target=bpy.data.objects[name]
    center=target.location+Z*target.dimensions.z*.5
    size=target.dimensions.z
    cam.location=center+V((.58,-3.37,.53))*size
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.clip_start=.005
    S.render.resolution_x=960;S.render.resolution_y=960
    S.render.filepath=str(log/(name+'.jpg'))
    bpy.ops.render.render(write_still=True)
for name,info in report.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(out/(name+'.fbx')),use_image_search=False,use_anim=False,global_scale=1.)
    ob,=bpy.context.scene.objects
    mesh=ob.data
    co,t=geometry(mesh)
    xyz=co[t]
    uv=np.empty(len(mesh.loops)*2,np.float32)
    mesh.uv_layers[0].data.foreach_get('uv',uv)
    uv=uv.reshape((-1,3,2)).astype(float)
    sides=lambda p:np.linalg.norm(np.roll(p,1,axis=1)-p,axis=2)
    err=np.abs(sides(xyz)-sides(uv)).max()
    info['maxUvError']=float(err)
    info['importedSize']=list(ob.dimensions)
    print(name,info,flush=True)
    assert np.allclose(info['size'],ob.dimensions,atol=.00001)
    assert len(mesh.polygons)==info['triangles']
    assert err<1.e-5 and np.all(np.linalg.det(uv[:,1:]-uv[:,:1])>0)
    assert np.allclose(ob.location,0) and np.allclose(ob.scale,1)
    assert abs(co[:,2].min())<1.e-5 and np.allclose(co[:,:2].max(axis=0)+co[:,:2].min(axis=0),0,atol=1.e-5)
    assert {m.name for m in mesh.materials}==set(info['slots'])
    assert np.all(np.array(ob.dimensions)<[1.54,.75,1.6])
(log/'Validation.json').write_text(json.dumps(report,indent=2))
