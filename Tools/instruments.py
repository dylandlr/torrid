"""Torrid • the observatory's seven working instruments, dimensions in metres."""
from math import sin, cos, pi, tau, radians
from random import Random

import bpy
from mathutils import Matrix, Vector


def v(x=0, y=0, z=0):
    return Vector((x,y,z))


O, X, Y, Z = v(), v(1), v(y=1), v(z=1)


def radial(a):
    return X*cos(a)+Y*sin(a)


def dial(a):
    return X*sin(a)+Z*cos(a)


def axes(normal):
    x = X if abs(normal.x)<.9 else Y
    y = normal.cross(x).normalized()
    return y.cross(normal), y


class Casting:
    """Batch independent carved, lathed and swept parts into one rigid mesh."""
    def __init__(self, group):
        self.group = group
        self.verts, self.faces, self.tags, self.mats = [],[],[],[]
        self.frame(0,0)

    def frame(self, x, y, yaw=0):
        self.place = v(x,y)
        self.rot = Matrix.Rotation(radians(yaw),3,'Z')

    def points(self, seq):
        a = len(self.verts)
        self.verts.extend(self.place+self.rot@p for p in seq)
        return a

    def face(self,m,indices,smooth=False):
        if m not in self.mats:
            self.mats.append(m)
        self.faces.append(tuple(indices))
        self.tags.append((self.mats.index(m),smooth))

    def join(self,m,a,b,n,smooth=True):
        for i in range(n):
            j=(i+1)%n
            self.face(m,(a+i,a+j,b+j,b+i),smooth)

    def caps(self,m,a,b,n):
        self.face(m,reversed(range(a,a+n)))
        self.face(m,range(b,b+n))

    def turn(self,m,p,profile,n=24,axis=Z,closed=False,smooth=True):
        # Profile pairs specify distance along the axis, then radius.
        x,y=axes(axis)
        rays=[x*cos(i*tau/n)+y*sin(i*tau/n) for i in range(n)]
        a=len(self.verts)
        for h,r in profile:
            b=self.points(p+axis*h+d*r for d in rays)
            if b!=a:
                self.join(m,b-n,b,n,smooth)
        if closed:
            self.join(m,b,a,n,smooth)
        else:
            self.caps(m,a,b,n)

    def ring(self,m,p,r,w,axis=Z,n=24,sides=6):
        self.turn(m,p,[(w*sin(i*tau/sides),r+w*cos(i*tau/sides))
                       for i in range(sides)],n,axis,True)

    def rod(self,m,p,q,r,n=12,end=None):
        d=q-p
        self.turn(m,p,[(0,r),(d.length,r if end is None else end)],n,d.normalized())

    def jewel(self,m,p,r,axis=Z,n=12):
        self.turn(m,p,[(-r*.94,r*.35),(-r*.65,r*.80),(0,r),(.65*r,r*.80),(.94*r,r*.35)],n,axis)

    def box(self,m,p,w,d,h,bevel=0,basis=(X,Y,Z)):
        x,y,z=basis
        a,b=w*.5,d*.5
        outline=[(-a,-b),(a,-b),(a,b),(-a,b)]
        if bevel:
            k=bevel
            outline=[(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),
                     (a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)]
        n=len(outline)
        i=self.points(p+x*u+y*t+z*s for s in (-h/2,h/2) for u,t in outline)
        self.join(m,i,i+n,n,False)
        self.caps(m,i,i+n,n)

    def pipe(self,m,path,gauge,n=9,rib=0):
        a=len(self.verts)
        for i,p in enumerate(path):
            d=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
            if i==0:
                x,y=axes(d)
            else:
                y=d.cross(x).normalized()
                x=y.cross(d)
            r=gauge*(1+rib*(i%2))
            b=self.points(p+(x*cos(j*tau/n)+y*sin(j*tau/n))*r for j in range(n))
            if i:
                self.join(m,b-n,b,n)
        self.caps(m,a,b,n)

    def finish(self,pivot=O):
        mesh=bpy.data.meshes.new('Works_'+self.group)
        mesh.from_pydata(self.verts,[],self.faces)
        for name in self.mats:
            mesh.materials.append(bpy.data.materials.get(name))
        for f,(mat,smooth) in zip(mesh.polygons,self.tags):
            f.material_index=mat
            f.use_smooth=smooth
        mesh.update()
        ob=bpy.data.objects.new(mesh.name,mesh)
        ob['group']=self.group
        ob.location=pivot
        bpy.context.collection.objects.link(ob)
        return ob


def gauge(c,p,r,hand):
    # Two-height ticks, illuminated warning sector, needle and pivot.
    c.turn('Iron',p,[(-.11,r*.78),(-.09,r),(-.02,r),(0,r*.91)],32,-Y)
    c.ring('Gold',p,r*.944,r*.067,-Y,36)
    c.rod('Ivory',p,p-Y*.004,r*.90,36)
    for j in range(31):
        a=(j/30-.5)*pi*1.50
        length=r*(.185 if j%5==0 else .089)
        center=p+dial(a)*(.822*r-length/2)-Y*.0044
        c.box('Black' if j<25 else 'Red',center,length,.002,r*(.039 if j%5 else .064),
              basis=(dial(a),-Y,dial(a+pi/2)))
    c.rod('Red',p-Y*.010-dial(hand)*(.17*r),p-Y*.010+dial(hand)*(.75*r),r*.052,8,r*.014)
    c.rod('Gold',p-Y*.008,p-Y*.018,r*.11)
    c.box('Bronze',p-Z*(.39*r)-Y*.006,.65*r,.005,.15*r)
    c.box('Glow',p-Z*(.39*r)-Y*.009,.47*r,.003,.045*r)


def foot(c,p=O):
    c.turn('Black',p,[(0,.341),(.019,.365),(.056,.365),(.078,.327),(.149,.26)],32)
    c.turn('Bronze',p,[(.103,.30),(.118,.32),(.149,.32),(.161,.274),
                       (.185,.268),(.237,.188),(.258,.188)],24)
    c.ring('Gold',p+.07*Z,.346,.011)
    c.ring('Gold',p+.159*Z,.284,.011)
    c.ring('Iron',p+.234*Z,.196,.018)
    for i in range(10):
        d=radial(i*tau/10)
        c.rod('Gold',p+d*.255+.18*Z,p+d*.198+.235*Z,.012,6,.008)
        c.rod('Bronze',p+d*.329+.060*Z,p+d*.329+.09*Z,.018,6)


def receiver(c,pos,material,lamp,petals,hand):
    c.frame(*pos)
    foot(c)
    c.turn(material,O,[(.215,.172),(.278,.175),(.291,.15),(.72,.123),(.76,.15),
                       (.792,.15),(.924,.174),(1.105,.163),(1.19,.101)],24)
    for h,r in [(.28,.171),(.343,.154),(.7,.133),(.781,.15),(.918,.171),(1.107,.158)]:
        c.ring('Gold',Z*h,r,.012)
    for i in range(12):
        d=radial(tau*i/12)
        c.rod('Bronze',d*.148+Z*.34,d*.128+Z*.695,.009,6)
        c.rod('Gold',d*.149+Z*.38,d*.135+Z*.445,.014,6,.003)
    c.turn('Iron',O,[(1.094,.148),(1.16,.125),(1.205,.088),(1.254,.088)],24)
    c.ring(lamp,Z*1.207,.089,.011)
    gauge(c,v(0,-.222,.966),.149,hand)
    # Corrugated riser bends into the narrow, recessed throat.
    t=v(0,.086,1.438)
    forward=v(0,-cos(.211),sin(.211))
    path=[v(z=1.2),v(z=1.242)]
    for i in range(33):
        u=i/32
        path.append(v(0,.165*sin(u*pi*.61)**2,1.261+.172*sin(u*pi*.5)))
    c.pipe('Bronze',path+[t-forward*.042,t],.068,16,.104)
    c.rod('Gold',t-forward*.052,t+forward*.058,.079,24)
    # Cast bell with fluted scallops, contrasting inside and outside, rolled rim.
    x,y=axes(forward)
    n=petals*5
    profile=[(0,.068),(.117,.082),(.219,.118),(.289,.164),(.346,.222),
             (.389,.287),(.405,.305),(.417,.303),(.414,.287),(.365,.215),
             (.308,.154),(.23,.105),(.122,.071),(.024,.056)]
    def petal(a,h,r):
        wave=cos(petals*a)*(r/.30)**2
        return t+forward*(h+.018*wave)+(x*cos(a)+y*sin(a))*(r+.008*wave)
    start=len(c.verts)
    for k,(h,r) in enumerate(profile):
        b=c.points(petal(tau*i/n,h,r) for i in range(n))
        if k:
            finish=material if k<6 else 'Gold' if k<9 else 'Bronze'
            c.join(finish,b-n,b,n)
    c.join('Gold',b,start,n)
    for i in range(petals):
        a=i*tau/petals
        c.pipe('Gold',[petal(a,h,r) for h,r in profile[:7]],.006,5)
        c.pipe('Gold',[petal(a,h,r) for h,r in profile[7:]],.004,5)
        c.jewel('Gold',petal(a,.412,.303),.012,n=7)
    for j in [5,8]:
        c.pipe('Gold',[petal(i*tau/n,*profile[j]) for i in range(n+1)],.008,6)
    c.rod('Black',t,t+forward*.077,.065,24)
    c.ring(lamp,t+forward*.079,.047,.007,forward)
    c.jewel(lamp,t+forward*.079,.019,forward)
    for sign in (-1,1):
        # Independent side chambers and coiled supply tubes.
        p=v(.204*sign,.016,.688)
        c.rod('Bronze',p-Z*.075,p+Z*.465,.043,16)
        c.rod(material,p,p+Z*.412,.054,16)
        for u in (0,.031,.363,.408):
            c.ring('Gold',p+Z*u,.054,.006,n=12,sides=5)
        c.rod(lamp,p+Z*.414,p+Z*.469,.036)
        c.jewel('Gold',p+Z*.476,.044)
        c.pipe('Bronze',[v(sign*(.14+.064*sin(i*pi/28)),.016,.425+.20*i/14)
                         for i in range(15)],.023,8,.19)
        c.pipe('Gold',[v(sign*(.209+.048*sin(i*pi/22)-.152*(i/22)**3),
                         .022+.04*i/22,1.149+.261*sin(i*pi/44)) for i in range(23)],.015,8)
        c.rod('Iron',v(0,0,.822),p+.134*Z,.024,10)


def ledger(c):
    c.frame(-6,4,31)
    for sx in (-1,1):
        for sy in (-1,1):
            p=v(.475*sx,.248*sy,0)
            c.turn('Wood',p,[(0,.065),(.045,.075),(.081,.06),(.12,.047),(.21,.061),
                             (.25,.056),(.733,.033),(.80,.052),(.844,.046),(1.05,.065)],16)
            for h,r in [(.057,.071),(.234,.063),(.783,.055),(.86,.053)]:
                c.ring('Gold',p+Z*h,r,.009,n=16)
            c.rod('Bronze',p+Z*.826,p+Z*1.014-X*.202*sx,.019,10)
            c.rod('Bronze',p+Z*.826,p+Z*1.014-Y*.203*sy,.019,10)
            c.box('Wood',v(.472*sx,0,.193),.046,.495,.046)
    c.box('Wood',Z*.194,.954,.062,.062)
    c.box('Wood',Z*.993,1.117,.67,.135,.046)
    c.box('Gold',Z*.944,1.126,.68,.013,.048)
    c.box('Bronze',Z*1.067,1.18,.725,.033,.054)
    for sign in (-1,1):
        c.box('Black',v(.26*sign,-.339,1.001),.437,.012,.076)
        c.box('Jade',v(.26*sign,-.347,1.001),.416,.012,.056)
        c.jewel('Gold',v(.26*sign,-.371,1.001),.026)
    # A sloping lectern, padded cover, individually curved leaves.
    up=Z*cos(.352)-Y*sin(.352)
    back=Z*sin(.352)+Y*cos(.352)
    basis=(X,back,up)
    center=Z*1.199
    def local(x,y,z):
        return center+X*x+back*y+up*z
    c.box('Wood',center,.84,.662,.052,.038,basis)
    c.box('Gold',local(0,0,.031),.833,.659,.011,.036,basis)
    c.box('Black',local(0,0,.047),.826,.649,.026,.037,basis)
    c.box('Red',local(0,0,.072),.766,.58,.038,.016,basis)
    c.box('Bronze',local(0,-.304,.073),.838,.026,.071,.008,basis)
    c.rod('Gold',local(0,-.298,.09),local(0,.295,.09),.024)
    for s in (-1,1):
        height=.13+.083*s
        c.box('Bronze',v(0,.226*s,1.074+height/2),.696,.052,height)
        for j in (-1,1):
            c.box('Gold',local(.345*s,.259*j,.093),.078,.068,.005,.008,basis)
    def leaf(x,y,dz=0):
        u=abs(x)/.363
        return local(x,y,.133+.068*sin(pi*u**.71)*(1-.37*u)+.008*u+dz)
    rng=Random(202)
    for s in (-1,1):
        # Stacked signatures reveal a line of gilt at each cut edge.
        for off,m in [(-.042,'Gold'),(-.037,'Ivory'),(-.023,'Gold'),(-.021,'Ivory'),
                      (-.015,'Gold'),(-.013,'Ivory'),(-.008,'Gold'),(-.006,'Ivory')]:
            start=len(c.verts)
            for j in range(19):
                x=(.002+.358*j/18)*s
                # Each section runs around (depth,normal) with +X winding.
                b=c.points((local(x,y*s,.084) if off==-.042 and z<0 else leaf(x,y*s,off+z)) for y,z in
                           [(-.269,-.015),(.269,-.015),(.269,.006),(-.269,.006)])
                if j:
                    c.join(m,b-4,b,4,False)
            c.caps(m,start,b,4)
        def stroke(x0,x1,y,weight,m):
            n=max(2,round(abs(x1-x0)*53))
            b=c.points(leaf(s*(x0+(x1-x0)*i/n),y+s*h,.008) for i in range(n+1)
                       for h in (-weight/2,weight/2))
            for i in range(b,b+2*n,2):
                c.face(m,(i,i+2,i+3,i+1))
        for y in (-.24,-.234,.234,.24):
            stroke(.026,.336,y,.0026,'Gold')
        for x in (.028,.336,.224,.277):
            c.rod('Red',leaf(x*s,-.24,.009),leaf(x*s,.24,.009),.00096,5)
        stroke(.090,.249,.2,.013,'Red')
        for i in range(16):
            y=.166-i*.0241
            if i%4==0:
                stroke(.028,.336,y+.012,.0019,'Gold')
            for x0,x1 in [(.042,.099),(.106,.16),(.164,.211),(.24,.265),(.288,.32)]:
                if rng.random()<.12:
                    continue
                stroke(x0,x0+(x1-x0)*rng.uniform(.4,1),y,rng.uniform(.002,.005),'Black')
        if s>0:
            seal=leaf(.258,-.169,.017)
            c.turn('Red',seal,[(-.012,.043),(0,.051),(.008,.041)],21,up)
            c.ring('Gold',seal+up*.008,.027,.003,up,20)
            c.jewel('Gold',seal+up*.009,.011,up)
    # Silk page marker drops over the lip.
    path=[local(-.013,.247,.160),local(-.013,-.022,.16),local(-.027,-.271,.167),
          local(-.039,-.337,.125),local(-.04,-.39,.038),local(-.041,-.42,-.068)]
    c.pipe('Red',path,.011,7)
    c.jewel('Gold',path[-1],.016)
    # A split quill, cut with a few missing barbs, in a blue enamel well.
    p=v(.50,-.125,1.084)
    c.turn('Jade',p,[(0,.063),(.022,.069),(.079,.064),(.105,.037),(.147,.041)],18)
    c.ring('Gold',p+.14*Z,.043,.008,n=18)
    c.rod('Black',p+.14*Z,p+.15*Z,.034)
    q=p+Z*.126
    spine=v(.136,.048,.476)
    c.rod('Gold',q,q+spine,.006,8,.002)
    for side in (-1,1):
        for i in range(31):
            t=i/31
            width=.043*sin(pi*(.01+.98*t))**.45*(.43 if rng.random()<.093 else 1)
            a=q+spine*(.335+.59*t)
            b=a+v(side*width,-.006,.052*(1-t)**.39)
            c.rod('Ivory',a,b,.006,5,.004)
    # Dripped candle and cast foot on the opposite corner.
    p=v(-.497,.17,1.084)
    c.turn('Bronze',p,[(0,.082),(.019,.084),(.041,.042),(.11,.027),(.152,.067),(.167,.069)])
    c.ring('Gold',p+Z*.165,.069,.007)
    c.rod('Ivory',p+.155*Z,p+.337*Z,.042,20)
    for i in range(9):
        d=radial(tau*i/9)
        c.rod('Ivory',p+.041*d+rng.uniform(.21,.32)*Z,p+.04*d+.338*Z,.006,6,.009)
    c.turn('Window',p,[(.337,.004),(.36,.016),(.381,.011),(.412,.001)],10)


def bell(c):
    c.frame(0,7)
    for side in (-1,1):
        p=X*(side*.477)+Y*.066
        c.turn('Black',p,[(0,.184),(.054,.184),(.112,.143),(.176,.1)],12)
        c.turn('Bronze',p,[(.127,.12),(.26,.088),(.39,.064),(1.56,.053),(1.66,.067),
                           (1.74,.064),(1.82,.084),(1.959,.074),(2.02,.018)],16)
        c.rod('Jade',p+.371*Z,p+1.56*Z,.068,12,.059)
        for j in range(6):
            d=radial(j*tau/6)
            c.rod('Gold',p+.382*Z+.066*d,p+1.559*Z+.058*d,.005,6)
        for h,r in [(.134,.123),(.283,.09),(.375,.071),(1.56,.068),(1.731,.07),(1.949,.081)]:
            c.ring('Gold',p+Z*h,r,.012,n=16)
        c.jewel('Gold',p+Z*2.026,.048)
        c.pipe('Gold',[p+Z*(1.438+.448*sin(i*pi/36))-X*side*.33*(1-cos(i*pi/36))
                       for i in range(19)],.019,8)
        # Gold scrolls brace the frame from the sides.
        for sign in (-1,1):
            c.pipe('Bronze',[p+Z*(.18+.49*(1-i/14)**2)+Y*(sign*.292*i/14)
                             for i in range(15)],.026,8)
            c.rod('Bronze',p+Y*(sign*.292),p+Y*(sign*.292)+Z*.196,.049,10,.034)
            c.rod('Iron',p+.081*Z,p+Y*(sign*.292)+.081*Z,.027,8)
    c.box('Wood',v(0,.066,1.868),1.184,.142,.143,.023)
    c.box('Gold',v(0,.066,1.94),1.21,.167,.024,.025)
    for i in range(-2,3):
        c.box('Bronze',v(.235*i,.066,1.868),.056,.155,.158,.021)
        c.jewel('Gold',v(.235*i,-.014,1.868),.019)
    p=v(0,.066,1.207)
    c.rod('Iron',p+Z*.53,p+Z*.62,.054,20)
    c.ring('Bronze',p+.565*Z,.082,.029,-Y,28,8)
    c.turn('Bronze',p,[(0,.335),(.042,.345),(.082,.313),(.119,.274),(.183,.239),
                       (.284,.214),(.426,.202),(.472,.19),(.504,.138),(.524,.053),
                       (.528,.015),(.463,.015),(.462,.124),(.424,.171),(.308,.177),
                       (.179,.204),(.085,.263),(0,.30)],56,Z,True)
    for h,r,w in [(.021,.336,.016),(.087,.304,.009),(.152,.254,.007),
                  (.181,.24,.007),(.372,.209,.006),(.408,.202,.012),(.478,.181,.009)]:
        c.ring('Gold',p+h*Z,r,w,n=40)
    for i in range(12):
        d=radial(tau*i/12)
        c.rod('Gold',p+.224*d+.243*Z,p+.212*d+.31*Z,.005,7,.024)
        c.rod('Gold',p+.212*d+.31*Z,p+.21*d+.356*Z,.024,7,.005)
        c.jewel('Jade',p+.222*d+.303*Z,.019,n=8)
    c.rod('Iron',p-Z*.014,p+Z*.51,.022)
    c.jewel('Gold',p-.023*Z,.064,n=18)
    for j in range(3):
        c.pipe('Ivory',[p+radial(i*.51+j*tau/3)*.009-v(0,.096*sin(i*.016),.059+i*.006)
                        for i in range(95)],.01,6)
    q=p-v(0,.096,.62)
    for i in range(4):
        c.ring('Ivory',q-Z*(.015*i),.027,.011,n=18)
    c.turn('Red',q,[(-.189,.056),(-.095,.038),(-.064,.018),(-.036,.023)],16)
    c.ring('Gold',q-Z*.072,.025,.009,n=16)


def telescope(c):
    c.frame(6,4,46)
    # Splayed extending legs, ferrules, tension triangle and plumb weight.
    for i in range(3):
        d=radial(tau*i/3+pi/2)
        a=d*.549+.037*Z
        b=d*.115+1.065*Z
        c.rod('Black',d*.549,a+Z*.043,.068,16,.054)
        c.rod('Wood',a,b,.032,12,.062)
        c.rod('Gold',a+d*.031,b+d*.059,.007,6)
        n=(b-a).normalized()
        for j in [.062,.39,.438,.885,.94]:
            p=a.lerp(b,j)
            r=.04+j*.032
            c.rod('Bronze',p-.019*n,p+.019*n,r)
            c.ring('Gold',p+.018*n,r,.006,n,16)
        c.rod('Bronze',a.lerp(b,.416),Z*.562,.016)
        c.jewel('Gold',a.lerp(b,.416),.064)
    c.rod('Iron',Z*.395,Z*1.088,.022)
    c.turn('Bronze',O,[(.241,.014),(.362,.078),(.394,.081),(.485,.029)],18)
    c.ring('Gold',Z*.393,.081,.011,n=18)
    c.turn('Bronze',O,[(.944,.061),(1.007,.193),(1.059,.207),(1.097,.189),
                       (1.14,.129),(1.175,.127),(1.192,.192),(1.231,.19)],36)
    for h,r in [(1.03,.202),(1.082,.197),(1.155,.131),(1.205,.193)]:
        c.ring('Gold',h*Z,r,.009,n=36)
    for i in range(64):
        d=radial(tau*i/64)
        c.rod('Ivory',d*.193+1.194*Z,d*.193+Z*(1.228 if i%4==0 else 1.214),.0025,5)
    center=Z*1.476
    aim=Y*cos(.235)+Z*sin(.235)
    up=Z*cos(.235)-Y*sin(.235)
    c.rod('Iron',center-.213*X,center+.213*X,.044,20)
    for s in (-1,1):
        p=center+.204*s*X
        c.pipe('Bronze',[v((.125+.079*sin(i*pi/24))*s,0,1.23+.245*i/12)
                         for i in range(13)],.048,12)
        c.ring('Gold',p,.103,.018,X,32,7)
        c.rod('Iron',p-.04*X,p+.04*X,.083,24)
        c.ring('Jade',p+X*s*.039,.059,.016,X)
        c.jewel('Gold',p+X*s*.055,.04)
    # The viewing end is down toward the visitor. A broad, shaded objective
    # looks past the roofline. Both dark irises have a luminous secondary ring.
    c.turn('Bronze',center,[(-.627,.041),(-.558,.041),(-.531,.052),(-.511,.071),
                            (-.348,.071),(-.333,.101),(-.218,.101),(-.177,.127),
                            (.25,.154),(.281,.176),(.558,.176),(.595,.183)],36,aim)
    c.rod('Jade',center-.161*aim,center+.253*aim,.132,36,.161)
    c.rod('Black',center+.289*aim,center+.485*aim,.181,36)
    for t,r in [(-.62,.046),(-.55,.042),(-.509,.073),(-.345,.093),(-.32,.102),
                (-.212,.108),(-.157,.135),(.15,.155),(.242,.162),(.292,.184),
                (.488,.181),(.522,.178),(.591,.183)]:
        c.ring('Gold',center+t*aim,r,.009,aim,36)
    for i in range(12):
        c.ring('Iron',center+(-.49+.011*i)*aim,.071,.0043,aim,20,5)
    for t,r,s in [(-.63,.044,-1),(.603,.165,1)]:
        p=center+t*aim
        c.rod('Black',p-.011*aim,p+.011*aim,r,36)
        c.ring('Glow',p+.012*aim*s,r*.69,r*.044,aim,32)
        c.rod('Jade',p+.01*s*aim,p+.014*s*aim,r*.61,32)
        c.rod('Glow',p+.014*s*aim,p+.015*s*aim,r*.2,20)
    for j in range(12):
        d=X*cos(tau*j/12)+up*sin(tau*j/12)
        c.rod('Gold',center-.16*aim+.131*d,center+.244*aim+.16*d,.004,6)
    p=center+.229*up
    for t in [-.102,.178]:
        c.rod('Bronze',center+.124*up+t*aim,p+t*aim,.023)
    c.rod('Bronze',p-.231*aim,p+.268*aim,.028,18,.041)
    c.ring('Gold',p-.231*aim,.029,.007,aim,n=18)
    c.ring('Gold',p+.268*aim,.041,.008,aim,n=18)


def pump(c):
    c.frame(8,0)
    p=Y*.318
    foot(c,p)
    c.turn('Iron',p,[(.22,.19),(.297,.233),(.379,.216),(.581,.218),(.671,.25),
                     (1.327,.25),(1.425,.264),(1.54,.187),(1.619,.109),(1.71,.104)],32)
    c.rod('Jade',p+.341*Z,p+.62*Z,.226,32)
    c.rod('Bronze',p+.769*Z,p+1.381*Z,.255,32)
    for h,r in [(.307,.235),(.384,.228),(.563,.226),(.64,.25),(.696,.25),(.782,.256),
                (1.355,.261),(1.431,.269),(1.521,.21),(1.66,.108)]:
        c.ring('Gold',p+h*Z,r,.016,n=32)
    for i in range(16):
        d=radial(tau*i/16)
        c.rod('Iron',p+.252*d+.701*Z,p+.252*d+1.361*Z,.021,8)
        c.rod('Gold',p+.252*d+.784*Z,p+.252*d+1.321*Z,.025,8,.023)
        c.rod('Bronze',p+.226*d+.384*Z,p+.226*d+.562*Z,.013,8)
    # Twin pressure cylinders, sight glasses and a weighted takeoff pipe.
    for s in (-1,1):
        q=p+X*s*.437
        c.turn('Bronze',q,[(0,.154),(.065,.154),(.096,.105),(.294,.077),(.338,.108),
                           (.422,.105),(.429,.071),(1.197,.071),(1.228,.101),
                           (1.343,.101),(1.405,.054)],20)
        c.rod('Jade',q+.429*Z,q+Z*1.212,.084,20)
        c.rod('Glow',q-.085*Y+.485*Z,q-.085*Y+Z*(1.088 if s<0 else .853),.016)
        for i in range(14):
            z=.51+.049*i
            c.box('Gold',q+v(.034,-.084,z),.051 if i%3==0 else .029,.011,.005)
        for h,r in [(.06,.15),(.345,.112),(.426,.105),(.679,.087),(.991,.087),
                    (1.22,.102),(1.32,.104)]:
            c.ring('Gold',q+Z*h,r,.011,n=18)
        c.rod('Iron',p+.328*Z,q+.328*Z,.046)
        c.rod('Bronze',p+1.256*Z,q+1.256*Z,.057)
        c.pipe('Bronze',[q+Z*(1.38+.268*sin(i*pi/56))-X*(s*.373*(1-cos(i*pi/56)))
                         for i in range(29)],.045,12,.06)
        c.pipe('Black',[q+Z*(.201+.48*i/28)+X*s*.162*sin(pi*i/28)+Y*.025*sin(pi*i/14)
                        for i in range(29)],.031,10,.21)
    gauge(c,v(0,.085,1.732),.144,-.75)
    c.rod('Bronze',v(0,.19,1.732),v(0,.31,1.697),.056)
    c.rod('Iron',v(0,-.061,1.24),v(0,.16,1.24),.074,20)
    c.ring('Gold',v(0,.034,1.24),.122,.016,-Y)


def bypass():
    c=Casting('Wheel')
    c.ring('Red',O,.332,.033,-Y,72,10)
    c.ring('Gold',-Y*.031,.333,.005,-Y,72)
    c.ring('Red',O,.242,.014,-Y,48)
    for j in range(8):
        a=j*tau/8
        d=dial(a)
        c.pipe('Red',[dial(a+.138*sin(i*pi/14))*(.051+i*.0204) for i in range(15)],.019,10)
        c.rod('Red',d*.276,d*.332,.021,12,.032)
        c.jewel('Gold',d*.33-.031*Y,.012,-Y,8)
    c.turn('Red',O,[(-.045,.081),(-.022,.089),(.033,.089),(.057,.068)],28,-Y)
    c.ring('Gold',-Y*.055,.068,.01,-Y,28)
    c.rod('Bronze',-Y*.04,-Y*.08,.044,6)
    c.rod('Gold',-Y*.074,-Y*.085,.023,6)
    q=dial(tau/8)*.332
    c.rod('Bronze',q,q-Y*.146,.014)
    c.turn('Black',q,[(.053,.022),(.066,.029),(.137,.031),(.151,.022)],16,-Y)
    c.ring('Gold',q-.132*Y,.031,.005,-Y,n=16)
    return c.finish(v(8,0,1.24))


def build():
    c=Casting('Stations')
    receiver(c,(-3,-8,31),'Red','Sun',12,.68)
    receiver(c,(-8,-3,60),'Jade','Glow',8,-.47)
    receiver(c,(8,-6,-53),'Ivory','Window',10,1.38)
    ledger(c)
    bell(c)
    telescope(c)
    pump(c)
    return c.finish(),bypass()

