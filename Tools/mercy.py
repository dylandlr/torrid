"""Little Mercy, a navigable lateen-rigged Vey passenger boat.

Coordinates are local to the deck in metres. The helmsman faces down -X.
"""
from math import cos, sin, pi, tau, sqrt
from random import Random
from mathutils import Vector


def width(x):
    return .075 + 3.925 * max(0., 1-(abs(x)/11)**3.6)**.54


def line(g, mat, a, b, radius, sag=.0, steps=12):
    last=Vector(a)
    for k in range(1,steps+1):
        t=k/steps
        p=Vector(a).lerp(Vector(b),t)
        p.z-=4*t*(1-t)*sag
        g.beam(mat,last,p,radius,5)
        last=p


def hull(g):
    # Cross sections run from port to starboard around the submerged keel.
    for i in range(65):
        x=-11*cos(pi*i/64)
        w=width(x)
        sheer=1.34*(x/11)**10
        row=len(g.v)
        for j in range(33):
            a=(j/32-.5)*pi
            z=sheer-(3+sheer*.1)*cos(a)
            bow=(x/11)**7
            xx=x-2.12*bow*cos(a)**1.66
            p=g.points([(xx,w*sin(a),z)])
            if i and j:
                mat=('Gold' if j in (1,6,27,32) else
                     'Cobalt' if j<6 or j>27 else
                     'Iron' if j in (8,25) else 'Wood')
                g.face(mat,last+j-1,last+j,p,p-1)
        last=row
        if i in (0,64):
            for j in range(15):
                g.face('Bronze',row+j,row+j+1,row+31-j,row+32-j)
            g.face('Bronze',row+15,row+16,row+17)
        if i:
            for sign in (-1,1):
                for z0,mat,r in [(.03,'Gold',.075),(-.39,'Bronze',.062),(-1.05,'Gold',.051)]:
                    f=sqrt(1-(z0/3)**2)
                    trim=2.12*(abs(z0)/3)**1.66
                    g.beam(mat,(lx-trim*(lx/11)**7,sign*lw*f,lz+z0),
                           (x-trim*bow,sign*w*f,sheer+z0),r,6)
                # Sheer strakes overlap the planking and close the bow.
                g.quad('Cobalt',(lx,sign*lw,-.14),(x,sign*w,-.14),(x,sign*w,sheer),(lx,sign*lw,lz))
            g.quad('Ash',(lx,-lw,-.063),(x,-w,-.063),(x,w,-.063),(lx,lw,-.063))
        lx,lw,lz=x,w,sheer
    for sign in (-1,1):
        for j in range(-8,9):
            x=float(j)
            y=sign*(width(x)-.103)
            for r,t,mat in [(.23,.03,'Bronze'),(.205,.065,'Gold'),(.169,.079,'Black'),(.13,.087,'Window')]:
                g.beam(mat,(x,y-sign*.18,-.704),(x,y+sign*t,-.704),r,12)
                start=g.points((x+r*cos(k*tau/12),y+sign*t,-.704+r*sin(k*tau/12)) for k in range(12))
                g.face(mat,*(range(start,start+12) if sign<0 else reversed(range(start,start+12))))
        # Curled metal ferri at both ends; the high comb marks the bow.
        for j in range(27):
            a=pi*j/26
            x=sign*(10.47+.4*sin(1.5*a))
            z=-1.53+4.15*j/26
            q=g.points([(x+u,v,z) for u,v in ((-.13,-.102),(.13,-.102),(.13,.102),(-.13,.102))])
            if j:
                g.strip('Bronze' if j<13 else 'Gold',q-4,4)
        for j in range(5):
            g.beam('Gold',(sign*10.2,0,1.59+.172*j),(sign*(9.91-.06*j),0,1.63+.175*j),.057,6)
        for j in range(18):
            x=sign*(9.15+j*.1)
            z=1.39+sin(pi*j/17)*1.11
            if j:
                g.beam('Gold',p0,(x,0,z),.057,8)
            p0=(x,0,z)
        g.beam('Wood',(sign*9.14,0,0),(sign*9.14,0,1.43),.11)
        g.turn('Gold',sign*9.14,0,[(.16,1.26),(.19,1.37),(.12,1.53),(.026,1.67)],12)


def planks(g,rng):
    # Vary the plank breaks. Every board is clipped to the curved gunwale.
    for i in range(39):
        y=(i-19)*.2
        h=.097
        length=10.99*(1-max(0.,(abs(y)+h-.075)/3.925)**(1/.54))**(1/3.6)
        start=-length
        while start<length-.01:
            end=min(length,start+rng.uniform(2.7,4.9))
            if length-end<.8:
                end=length
            mat=rng.choice(('Wood','Wood','Wood','Ash','Wood','Wood'))
            g.box(mat,(start+end)/2,y,-.043,end-start-.005,.195,.086,0,.005)
            if abs(y)<3:
                for x in (start+.055,end-.055):
                    g.turn('Bronze',x,y,[(.015,-.004),(.015,.002)],5)
            start=end
    for sign in (-1,1):
        for dy,w,mat in [(2.49,.038,'Gold'),(2.61,.17,'Jade'),(2.74,.041,'Bronze')]:
            g.box(mat,0,sign*dy,.004,16.9,w,.008)
        for j in range(-22,23):
            g.box('Gold',j*.37,sign*2.61,.01,.089,.089,.009,pi/4)
    # Mariner's rose inlaid in the central planks.
    for radius,mat,gauge in [(1.41,'Gold',.023),(1.31,'Jade',.08),(1.23,'Bronze',.03),(.39,'Gold',.05)]:
        g.band(mat,.4,0,radius,.001,gauge,.007,64)
    for i in range(16):
        a=tau*i/16
        def point(t,r):
            return (.4+cos(t)*r,sin(t)*r,.009)
        tip=point(a,1.18 if i%2==0 else .76)
        for side,mat in [(-1,'Gold'),(1,'Cobalt')]:
            g.quad(mat,point(a,.05),point(a+.19*side,.37),tip)


def spirit(g,x,y,z,phase):
    # A lamp for each name left on the passenger manifest.
    g.turn('Bronze',x,y,[(.083,z-.078),(.12,z),(.091,z+.043),(.13,z+.118)],10)
    g.turn('Gold',x,y,[(.145,z+.102),(.151,z+.133),(.135,z+.146)],10)
    for k in range(5):
        a=k*tau/5
        g.beam('Gold',(x+.12*cos(a),y+.12*sin(a),z+.12),
               (x+.093*cos(a),y+.093*sin(a),z+.48),.009,4)
    g.turn('Gold',x,y,[(.139,z+.465),(.125,z+.508),(.048,z+.54),(.012,z+.611)],10)
    for j,(r,h) in enumerate([(.019,0),(.081,.064),(.072,.122),(.033,.219),(.004,.301)]):
        dx=.069*(h/.301)**2
        dy=.03*sin(phase+h*18)
        p=g.points((x+dx+r*cos(i*tau/9),y+dy+r*sin(i*tau/9),z+.14+h) for i in range(9))
        if j:
            g.strip('Glow',p-9,9)
    for j in range(3):
        h=.65+j*.13+.064*sin(phase)
        dx=.04+j*.037
        dy=.071*sin(j+phase)
        g.beam('Glow',(x+dx,y+dy,z+h),(x+dx+.014,y+dy,z+h+.03),.009,4)


def rails(g,rng):
    for sign in (-1,1):
        for k in range(53):
            x=-11*cos(k*pi/52)
            y=sign*width(x)
            z=1.34*(x/11)**10
            g.turn('Bronze',x,y,[(.051,z-.02),(.071,z+.17),(.036,z+.29),(.05,z+.76)],7)
            if k:
                for h,r,mat in [(.16,.078,'Cobalt'),(.52,.028,'Gold'),(.78,.067,'Wood'),(.84,.028,'Gold')]:
                    g.beam(mat,(lx,ly,lz+h),(x,y,z+h),r,6)
            lx,ly,lz=x,y,z
        for j in range(21):
            x=(j-10)*.866
            spirit(g,x,sign*width(x),.875+1.34*(x/11)**10,rng.random()*tau)
        # Passenger benches under striped canvas canopies. Leave the center aisle open.
        for x in (-5.32,-1.81,1.81,5.32):
            for y in (2.99,3.213,3.436):
                g.box('Wood',x,y*sign,.45,3.44,.207,.11,0,.016)
            for dx in (-1.3,1.3):
                g.box('Iron',x+dx,3.19*sign,.23,.11,.57,.46,0,.019)
            for z in (.63,.88):
                g.box('Jade',x,3.586*sign,z,3.44,.091,.218,0,.022)
        for x in (-7,-3.5,0,3.5,7):
            g.turn('Bronze',x,3.29*sign,[(.073,0),(.044,.61),(.044,2.35),(.077,2.47),(.051,2.65)],8)
            for y in (2.71,3.97):
                g.beam('Gold',(x,3.29*sign,2.47),(x,sign*y,2.23),.041,6)
        for i in range(57):
            x=-7.06+14.12*i/56
            z=.093*sin(i*pi/14)
            row=len(g.v)
            for j in range(11):
                t=j/10
                p=g.points([(x,sign*(2.69+1.31*t),2.25+.285*sin(pi*t)-z*z*10)])
                if i and j:
                    g.face('Gold' if j in (1,10) else 'Red' if i%4 else 'Wine',last+j-1,p-1,p,last+j)
            last=row
            if i:
                for y in (2.69,4):
                    h=2.234-.09*sin(i*pi/14)**2
                    g.quad('Wine' if i%2 else 'Red',(x-.26,sign*y,h),(x,sign*y,h),
                           (x-.03,sign*y,h-.164),(x-.128,sign*y,h-.238),(x-.23,sign*y,h-.164))
    spirit(g,9.14,0,1.64,.6)


def canvas(g,x,top,scale):
    # A curved lateen yard. Sails are modelled as a filled cloth surface,
    # including the bolt ropes, panel seams, a sun device and stitched edges.
    def point(u,v):
        q=.85*u*v*sin(3*pi*v)+.087*sin(v*pi*9+u)*u
        h=sin(pi*u)*sin(pi*v)
        return (x+scale*(-2.21+5.68*v+u*(.83-1.2*v)),
                .246+scale*(1.16*h+.09*q+.053*sin(v*21)*sin(pi*u)),
                top-.415-scale*(4.28*v+u*(5.63-4.61*v))-.26*sin(pi*v)*u)
    g.beam('Wood',point(0,-.04),point(0,1.05),.075,10)
    for i in range(23):
        u=i/22
        row=len(g.v)
        for j in range(37):
            v=j/36
            p=g.points([point(u,v)])
            if i and j:
                dx=(v-.392)*1.25
                dz=(u-.48)*(.88-.68*v)+dx*.34
                r=sqrt(dx*dx+dz*dz)
                mat='Ivory' if j%7 else 'Salt'
                if i in (1,2,21,22) or j in (1,2,35,36):
                    mat='Wine'
                elif i in (3,20) or j in (3,34):
                    mat='Canvas'
                elif r<.112 or .16<r<.184:
                    mat='Red'
                elif .12<r<.234 and (abs(dx)<.024 or abs(dz)<.021 or abs(abs(dx)-abs(dz))<.023):
                    mat='Canvas'
                g.face(mat,last+j-1,last+j,p,p-1)
        last=row
        if i:
            for v in (0,1):
                g.beam('Gold',point((i-1)/22,v),point(u,v),.019,5)
    for i in range(15):
        a,b=i/15,(i+1)/15
        g.beam('Wood',point(1,a),point(1,b),.036,5)
        g.beam('Bronze',point(0,a),point(.06,a),.026,5)
    for s in (-1,1):
        line(g,'Ash',point(0,1.03),(x+3.12,3.92*s,1.49),.022,.091)


def rig(g):
    for x,top,s in [(-3.,9.92,1.),(3.8,8.35,.885)]:
        g.turn('Wood',x,0,[(.226,-.21),(.216,.74),(.144,top-.95),(.084,top)],18)
        g.turn('Cobalt',x,0,[(.41,.01),(.41,.126),(.31,.216),(.31,.46),(.23,.57)],24)
        for h,r in [(.14,.387),(.419,.336),(.64,.239),(.98,.24),(1.25,.239),
                    (2.5,.234),(top-1.91,.183),(top-.44,.144)]:
            g.band('Gold',x,0,r,h,.063,.062,20)
        for i in range(8):
            a=tau*i/8
            g.turn('Gold',x+.351*cos(a),.351*sin(a),[(.035,.12),(.035,.173)],6)
        for i in range(12):
            z=1.38+.029*i
            g.band('Ivory',x,0,.228,z,.028,.022,14)
        g.turn('Gold',x,0,[(.114,top-.17),(.128,top-.09),(.04,top)],12)
        canvas(g,x,top,s)
        for side in (-1,1):
            sign_y=3.87*side
            for j in (-1,0,1):
                line(g,'Ash',(x,0,top-.8),(x+j*1.65,sign_y,.14),.018,.083)
                g.turn('Bronze',x+j*1.65,sign_y,[(.068,-.015),(.077,.13),(.036,.215)],8)
            for j in range(14):
                u=.22+.051*j
                y=sign_y*u
                z=(top-.8)*(1-u)+.14*u-.332*u*(1-u)
                g.beam('Bronze',(x-1.65*u,y,z),(x+1.65*u,y,z),.013,5)
        for j in range(20):
            u=j/19
            h=top-.27-.17*sin(u*pi)
            p=g.points([(x+u*2.19,.17*sin(u*9),h-v*.48*(1-u*.71)) for v in (0,.39,.61,1)])
            if j:
                for i in range(3):
                    g.face('Gold' if i==1 else 'Wine',p-4+i,p+i,p+i+1,p-3+i)
    for a,b in [((-10.45,0,1.95),(-3,0,9.5)), ((-3,0,9.5),(3.8,0,8.09)), ((3.8,0,8.09),(10.36,0,1.98))]:
        line(g,'Bronze',a,b,.029,.28,20)
    # Sister bell of the Exchange.
    g.beam('Gold',(-3,0,2.59),(-3,.74,2.59),.045)
    g.turn('Gold',-3,.58,[(.203,2.083),(.228,2.13),(.144,2.23),(.119,2.455),(.042,2.49),(.042,2.59)],16)
    g.beam('Ivory',(-3,.58,2.1),(-3,.56,1.58),.018)
    g.turn('Red',-3,.57,[(.057,1.45),(.029,1.59),(.047,1.64),(.014,1.67)],10)


def helm(g):
    # The brass wheel faces down the center aisle over a walnut shaft.
    g.turn('Bronze',7,0,[(.47,.003),(.51,.085),(.38,.16),(.26,.19),(.2,.44),(.165,.87)],24)
    g.turn('Jade',7,0,[(.239,.28),(.242,.34),(.176,.72),(.245,.82),(.207,1.07),(.089,1.24)],20)
    for z,r in [(.101,.46),(.23,.273),(.32,.253),(.78,.25),(.887,.241),(1.052,.223)]:
        g.band('Gold',7,0,r,z,.056,.046,24)
    for j in range(12):
        a=j*tau/12
        g.turn('Iron',7+.406*cos(a),.406*sin(a),[(.029,.08),(.029,.138)],6)
    def rim(mat,profile,steps):
        for i,(x,r) in enumerate(profile):
            start=g.points((7+x,r*cos(k*tau/steps),1.023+r*sin(k*tau/steps)) for k in range(steps))
            if i:
                g.strip(mat,start-steps,steps)
            else:
                g.face(mat,*reversed(range(start,start+steps)))
        g.face(mat,*range(start,start+steps))
    rim('Gold',[(-.571,.035),(-.553,.084),(-.478,.123),(-.299,.127),(-.232,.166),(.289,.131),(.332,.069)],24)
    rim('Glow',[(-.579,.025),(-.565,.041)],14)
    rim('Cobalt',[(-.519,.103),(-.499,.128),(-.464,.133)],20)
    def ring(mat,x,r,w,t,n=52):
        for i,(dx,dr) in enumerate([(-t,-w),(-t,w),(t,w),(t,-w),(-t,-w)]):
            start=g.points((7+x+dx,(r+dr)*cos(j*tau/n),1.023+(r+dr)*sin(j*tau/n)) for j in range(n))
            if i:
                g.strip(mat,start-n,n)
    ring('Wood',-.371,.421,.046,.044)
    for r in [.374,.468]:
        ring('Gold',-.371,r,.009,.052)
    for j in range(8):
        a=j*tau/8
        def edge(t,u=-.371):
            return (7+u,t*cos(a),1.023+t*sin(a))
        for k,(r,t) in enumerate([(.036,.111),(.044,.201),(.029,.236),(.021,.284),(.043,.342),(.032,.366),(.039,.486),(.024,.509),(.036,.586),(.039,.625),(.018,.663)]):
            p=g.points((6.629+r*cos(b*tau/10),t*cos(a)+r*sin(b*tau/10)*sin(a),
                        1.023+t*sin(a)-r*sin(b*tau/10)*cos(a)) for b in range(10))
            if k:
                g.strip('Gold' if k<8 or k==10 else 'Wood',p-10,10)
        g.face('Gold',*range(p,p+10))
        g.beam('Gold',edge(.42,-.444),edge(.42,-.385),.021,8)
    # Sweeping tiller handle and mounting brackets continue to the aft post.
    g.beam('Wood',(7.17,0,.64),(8.51,0,.95),.078,10)
    g.beam('Gold',(8.36,0,.916),(8.64,0,.981),.095,12)
    g.turn('Wood',8.61,0,[(.123,.01),(.126,1.01),(.079,1.12)],12)
    g.band('Gold',8.61,0,.153,.895,.048,.147,12)


def crate(g,x,y,w,d,h):
    g.box('Ash',x,y,h*.5,w-.058,d-.058,h-.038,0,.02)
    for j in range(5):
        a=x+w*((j+.5)/5-.5)
        g.box('Wood',a,y,h-.025,w*.197,d-.014,.056,0,.006)
        for s in (-1,1):
            g.box('Wood',a,y+s*d*.484,h*.5,w*.197,.046,h-.028,0,.01)
    for s in (-1,1):
        xx=x+s*(w*.5-.061)
        for z in (.074,h-.071):
            g.box('Bronze',xx,y,z,.146,d+.08,.085,0,.011)
        g.box('Iron',xx,y,h*.5,.094,d+.065,h+.027,0,.013)
        for side in (-1,1):
            yy=y+side*(d/2-.051)
            g.turn('Gold',xx,yy,[(.024,h+.006),(.024,h+.023)],6)
            g.box('Gold',xx,y+side*(d/2+.034),h*.5,.031,.018,h*.75)
    g.box('Gold',x,y-d/2-.037,h-.121,.147,.039,.15,0,.011)
    g.box('Black',x,y-d/2-.065,h-.142,.039,.019,.061)


def lunch(g):
    x,y=-5.,-2.2
    crate(g,x,y,.93,.72,.541)
    g.turn('Cobalt',x,y,[(.157,.566),(.174,.589),(.187,.72),(.191,.901),(.15,.947)],28)
    for h,r,w in [(.565,.177,.036),(.677,.194,.023),(.822,.197,.019),(.898,.203,.035)]:
        g.band('Gold',x,y,r,h,.023,w,24)
    g.turn('Red',x,y,[(.199,.93),(.211,.951),(.19,.972),(.135,.994),(.038,1.003)],24)
    g.turn('Gold',x,y,[(.036,1.),(.033,1.016),(.046,1.032),(.031,1.052)],16)
    for i in range(16):
        a=tau*i/16
        g.box('Ivory',x+.185*cos(a),y+.185*sin(a),.761,.012,.041,.065,a,.004)
        if i%2==0:
            g.box('Red',x+.19*cos(a),y+.19*sin(a),.767,.008,.022,.034,a)
    for s in (-1,1):
        g.beam('Gold',(x+s*.176,y,.864),(x+s*.247,y,.864),.035,12)
    for i in range(25):
        a=pi*i/24
        pt=(x+.226*cos(a),y+.039*sin(a),.865+.368*sin(a))
        if i:
            g.beam('Wood' if abs(i-12)<=3 else 'Gold',old,pt,.021 if abs(i-12)<=3 else .012,8)
        old=pt
    # A lunch napkin protrudes from beneath the lid.
    for i in range(15):
        u=i/14
        for j in range(11):
            v=j/10-.5
            index=g.points([(x-.025+.21*v-.028*u,y+.188+.066*sin(u*2.3)+.021*sin(v*11),
                             .949-u*(.19-.059*abs(v))+.008*sin(v*8))])
            if i and j:
                g.face('Red' if j in (2,9) or i in (10,12) else 'Ivory',index-12,index-11,index,index-1)
    # A single bundled eating utensil rests beside the pail.
    g.beam('Ivory',(-5.296,-2.35,.579),(-5.33,-2.044,.58),.015,8)
    g.turn('Gold',-5.33,-2.043,[(.038,.571),(.048,.586),(.041,.599)],12)


def coat(g):
    x,y=2.,2.2
    crate(g,x,y,1.24,.77,.854)
    # Flattened rounded cross-sections leave the roll, seams and cuffs visible
    # even when viewed from directly overhead.
    def sleeve(ax,ay,bx,by,r,z,phase,main=False):
        length=sqrt((bx-ax)**2+(by-ay)**2)
        tx,ty=(ay-by)/length,(bx-ax)/length
        for i in range(23):
            t=i/22
            taper=.81+.19*sin(t*pi) if main else 1.14-.29*t
            seam=.008*sin(t*pi*14+phase)
            fold=.016*cos(t*pi*5)+.009*sin(t*19)
            for j in range(19):
                a=tau*j/18
                d=r*cos(a)*taper+seam
                h=r*(.28 if main else .531)*sin(a)
                p=g.points([(ax+t*(bx-ax)+tx*d, ay+t*(by-ay)+ty*d,
                             z+h+fold+.015*cos(a*7+phase+t*12))])
                if i and j:
                    mat='Cobalt' if main else 'Roof'
                    if (main and j in (2,9)) or (not main and i>17):
                        mat='Jade'
                    if i in (18,21) and not main:
                        mat='Gold'
                    g.face(mat,p-20,p-19,p,p-1)
            if i==0:
                g.face('Cobalt',*reversed(range(p-18,p)))
        g.face('Cobalt',*range(p-18,p))
    sleeve(1.52,2.2,2.48,2.2,.313,.966,.21,True)
    sleeve(1.61,2.018,2.216,2.365,.104,1.067,3.)
    sleeve(1.64,2.382,2.246,2.021,.103,1.117,.18)
    for j in range(4):
        g.turn('Gold',2.244+.058*j,2.205,[(.022,1.014),(.021,1.059)],9)
    for s in (-1,1):
        g.quad('Jade',(1.502,2.2+s*.22,1.018),(1.754,2.2+s*.157,1.147),
               (1.744,2.2+s*.027,1.122),(1.566,2.2+s*.013,1.082))
    # Droplets catch the same blue light as the passenger lamps.
    for j in range(17):
        a=j*.132+.19
        g.turn('Jade',2.067+.411*cos(j*8)*sin(a),2.214+.328*sin(2*j),
               [(.014,.862),(.009,.881),(.002,.885)],7)


def freight(g,rng):
    for x,y in [(-7.7,3.02),(8.71,-2.19),(8.71,2.19),(-7.63,-3.074),(7.617,3.055)]:
        height=rng.uniform(.74,1.23)
        g.turn('Wood',x,y,[(.297,.014),(.332,.061),(.369,.38*height),(.357,.71*height),
                           (.315,.97*height),(.31,height)],18)
        for h,r in [(.091,.344),(.247,.363),(.722,.369),(.943,.336)]:
            g.band('Iron',x,y,r,h*height,.034,.059,18)
        g.band('Bronze',x,y,.308,height,.049,.031,18)
        for j in range(12):
            a=tau*j/12
            g.beam('Ash',(x+.293*cos(a),y+.293*sin(a),height+.002),
                  (x+.298*cos(a),y+.298*sin(a),height+.041),.013,5)
        g.turn('Gold',x+.163,y+.083,[(.046,height-.01),(.044,height+.019)],10)
    for x,y in [(8.89,1.22),(8.89,-1.25),(-9.089,-.75),(-9.089,.284)]:
        crate(g,x,y,.879,.763,rng.uniform(.72,1.02))
    # Rope coils and mooring posts outside the walkable rectangle.
    for x,y in ((-8.79,-1.712),(7.17,-2.965),(-8.851,1.431)):
        for j in range(6):
            t=j/5
            g.band('Canvas' if j%2 else 'Ivory',x+.036*sin(j),y+.013*cos(j),.244+t*.041,.031+j*.043,.044,.039,24)
        g.turn('Bronze',x,y,[(.138,0),(.127,.051),(.087,.087),(.085,.456),(.142,.469),(.135,.532)],12)


def build(g):
    rng=Random(16384)
    hull(g)
    planks(g,rng)
    rails(g,rng)
    rig(g)
    helm(g)
    lunch(g)
    coat(g)
    freight(g,rng)
    # Beads of arrested rain drift outside the passenger galleries.
    for side in (-1,1):
        for j in range(102):
            x=rng.uniform(-10.6,10.6)
            y=side*rng.uniform(3.32,4.1)
            z=rng.uniform(-2.3,9.72)
            if -.62<z<2.82:
                continue
            g.beam('Glow',(x,y,z),(x+.022,y,z+rng.uniform(.045,.164)),.008,4)
    g.finish('Mercy',(11,39,6))
