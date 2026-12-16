"""The dry Quay of Vey.

All coordinates are Blender metres relative to the district's southern reach.
The walk surface is encoded separately from the illustrated canal bottom and
uses the exact same two ramp endpoints as the geometry.
"""
from math import cos, pi, sin, tau, sqrt, atan2, hypot
from random import Random
from undercroft import at, tube, arc, stud, lamp, flanged

ORIGIN=(0.,-350.,0.)
LOW=5.
HIGH=15.
RISE=3.8
BANK=5.
WALK=5.61
OUTER=10.18


def walkways():
    """Clear player-center rectangles, including the full approach to each ramp."""
    result=[
        (-OUTER,-26.87,OUTER,-19.61,0.,0.),
        (-6.34,-1.87,6.34,1.87,0.,0.),
        (-6.34,20.13,6.34,23.87,RISE,RISE),
        (-17.38,-8.42,-9.44,-5.55,0.,0.),
    ]
    for s in (-1,1):
        a,b=sorted((s*WALK,s*OUTER))
        result.extend([(a,-20.74,b,LOW,0.,0.),
                       (a,LOW,b,HIGH,0.,RISE),
                       (a,HIGH,b,29.17,RISE,RISE)])
    return result


def blocks():
    """Free-standing props. The painted curbs already lie outside the walkways."""
    return [(-3.,-26.,.66),(-9.,-18.,1.218),(11.,-10.,.96),(-11.,-3.,.96),
            (10.,20.,1.17),(-10.,26.,1.17),(0.,23.,.88),(-15.,-7.,1.01)]


def lights():
    return [
        (-3.61,-26.71,2.54,'gold',390,4.17),
        (-12.11,-6.95,2.56,'teal',620,5.17),
        (-15.32,-7.51,2.34,'gold',560,4.7),
        (-10.6,-3.39,2.14,'gold',320,3.83),
        (10.63,-10.57,2.33,'gold',470,4.69),
        (10.24,19.62,6.21,'teal',640,4.72),
        (-10.26,25.53,6.05,'gold',450,4.26),
        (0.,23.31,5.23,'gold',180,3.6),
        (0.,25.27,11.58,'teal',3200,13.37),
        (-8.62,23.7,13.84,'gold',1800,9.4),
        (8.97,26.46,13.84,'gold',1800,9.4),
    ]


def level(y):
    return RISE*max(0.,min(1.,(y-LOW)/(HIGH-LOW)))


def cable(g,mat,a,b,sag,r=.018,n=12):
    tube(g,mat,[(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n,
                 a[2]+(b[2]-a[2])*i/n-sag*sin(pi*i/n)) for i in range(n+1)],r,4)


def sphere(g,m,x,y,z,r,k=1.,n=8):
    g.turn(m,x,y,[(r*cos(a),z+k*r*sin(a)) for a in (-1.179,-.487,.487,1.179)],n)


def paving(g,rng,x0,y0,x1,y1,z):
    w=x1-x0
    d=y1-y0
    g.box('Slate',(x0+x1)/2,(y0+y1)/2,z-.487,w,d,.882)
    nx=round(w/1.164)
    ny=round(d/1.164)
    for i in range(nx):
        for j in range(ny):
            x=x0+w*(i+.5)/nx
            y=y0+d*(j+.5)/ny
            m=rng.choice(('Marble','Stone','Marble','Marble','Marble','Lichen','Marble','Marble'))
            g.box(m,x,y,z-.051,w/nx-.01,d/ny-.011,.102,0,.009)


def frieze(g,x,y,z,angle,d,detail=True):
    with at(g,x,y,z,angle):
        for offset,mat,w in [(-.18,'Brass',.044),(0,'Cobalt',.244),(.18,'Brass',.044)]:
            g.box(mat,0,offset,.005,d,w,.012)
        if detail:
            n=round(d/.685)
            for j in range(n):
                g.box('Gold' if j%3 else 'Roof',d*((j+.5)/n-.5),0,.016,.109,.109,.009,pi/4)


def rail(g,x0,y0,x1,y1,z0,z1=None):
    z1=z0 if z1 is None else z1
    d=hypot(x1-x0,y1-y0)
    angle=atan2(y1-y0,x1-x0)
    with at(g,x0,y0,z0,angle):
        for m,h,w,t in [('Slate',.096,.358,.192),('Brass',.24,.317,.064),
                       ('Marble',.904,.363,.143),('Gold',.988,.348,.033)]:
            start=g.points((u,v,h+k+z) for u,z in [(0,0),(d,z1-z0)] for v,k in
                           [(-w/2,-t/2),(w/2,-t/2),(w/2,t/2),(-w/2,t/2)])
            g.strip(m,start,4)
        count=max(1,round(d/2.73))
        for i in range(4*count+1):
            f=i/(4*count)
            z=(z1-z0)*f
            x=f*d
            if not i%4:
                g.box('Marble',x,0,z+.591,.376,.384,.949,0,.051)
                g.box('Brass',x,0,z+1.048,.391,.403,.071,0,.027)
                g.box('Stone',x,0,z+.337,.416,.413,.116,0,.019)
            else:
                g.turn('Stone',x,0,[(.104,z+.27),(.133,z+.396),(.055,z+.659),(.076,z+.854)],6)


def crossing(g,y,z):
    with at(g,0,y,z):
        paving(g,Random(138+round(y)),-5,-2.5,5,2.5,0)
        for sign in (-1,1):
            frieze(g,0,sign*1.768,0,0,9.96)
            rail(g,-5,sign*2.373,5,sign*2.373,0)
            for x in (-4.96,4.96):
                lamp(g,x,sign*2.366,1.632,False,.824,1.06)
        # A high-seated bridge at the airship and a low stone arch below.
        arc(g,'Lichen',4.33,5.18,-4.87,.881,2.43,n=24)
        for s in (-1,1):
            g.box('Slate',4.681*s,0,-3.01-z*.5,.741,4.86,5.54+z)
            g.box('Brass',0,s*2.43,-.379,10.11,.203,.118)
            arc(g,'Brass',4.402,4.517,-4.87,.881,.056,2.451*s,24)
            for j in range(21):
                arc(g,'Marble' if j%2==0 else 'Stone',4.508,5.214,-4.87,.881,.071,
                    2.483*s,2,start=pi*(j+.019)/21,end=pi*(j+.981)/21)
            with at(g,0,2.591*s,-.893,0 if s<0 else pi,True):
                g.turn('Brass',0,0,[(.524,-.163),(.591,.084),(.512,.198)],20)
                g.turn('Jade',0,0,[(.44,.172),(.39,.284)],16)
                g.band('Gold',0,0,.277,.28,.071,.054,16)
                g.turn('Opal',0,0,[(.112,.241),(.077,.361)],12)


def ramp(g,s):
    x0,x1=sorted((s*5,s*14))
    # A sloped path, inlaid with wide riser stripes. The inclined surface,
    # rather than the parallel stairs along the curb, defines the walk mesh.
    for j in range(20):
        a=5+j*.5
        b=a+.5
        for x in range(int(x0),int(x1)):
            u=x+.006
            v=x+.994
            m='Marble' if j%5 else 'Stone'
            g.quad(m,(u,a+.004,level(a)),(v,a+.004,level(a)),(v,b-.004,level(b)),(u,b-.004,level(b)))
        g.box('Stone',s*12.31,a+.249,level(b)-.236,2.812,.502,.466,0,.043)
    g.quad('Basalt',(x0,5,-.029),(x1,5,-.029),(x1,15,RISE-.029),(x0,15,RISE-.029))
    for x in (6.164,9.674):
        for u,v,m in [(-.194,-.134,'Gold'),(-.098,.098,'Jade'),(.134,.194,'Gold')]:
            g.quad(m,(x*s+u,5,.016),(x*s+v,5,.016),(x*s+v,15,RISE+.016),(x*s+u,15,RISE+.016))
    for x in (5.132,10.889):
        rail(g,s*x,5,s*x,15,0,RISE)
    for t in (-1,1):
        x=(9.5+t*4.5)*s
        g.quad('Slate',(x,5,-5.94),(x,15,-5.94),(x,15,RISE),(x,5,0))
        g.beam('Brass',(x,5,-.197),(x,15,RISE-.197),.113,7)


def canal(g,rng):
    paving(g,rng,-14,-29,14,-19,0.)
    paving(g,rng,-18.34,-9,-14,-5,0.)
    for s in (-1,1):
        a,b=sorted((5*s,14*s))
        for y0,y1,z in [(-19,5,0.),(15,30,RISE)]:
            h=y1-y0
            paving(g,rng,a,y0,b,y1,z)
            g.box('Slate',s*9.573,(y0+y1)/2,(z-6.68)*.5,8.989,h,5.97+z)
            g.box('Brass',s*5.013,(y0+y1)/2,z-.33,.171,h,.136)
            g.box('Stone',s*5.022,(y0+y1)/2,z-.745,.217,h,.301)
            for x in (6.164,9.674):
                frieze(g,s*x,(y0+y1)/2,z,pi/2,h-.061)
        ramp(g,s)
        # Salt-encrusted retaining walls with blocked drainage tunnels.
        for j in range(13):
            y=-17.16+3.714*j
            z=level(y)
            g.box('Stone',4.809*s,y,(z-5.976)/2,.493,.579,5.914+z,0,.061)
            g.box('Marble',4.724*s,y,z-.564,.776,.822,.381,0,.082)
            if j%3!=1:
                continue
            with at(g,4.896*s,y+1.842,-5.61,-s*pi/2):
                arc(g,'Lichen',.892,1.224,1.98,1.127,.206,n=12)
                g.box('Black',0,-.033,1.03,1.887,.176,2.309)
                for i in (-1,1):
                    g.box('Lichen',i*1.04,0,.97,.338,.398,2.024)
                for i in range(-3,4):
                    g.beam('Bronze',(i*.232,-.154,.098),(i*.232,-.154,2.032),.038,5)
        for lo,hi,z in [(-19,-2.5,0), (2.5,5,0), (15,19.5,RISE),(24.5,30,RISE)]:
            rail(g,5.132*s,lo,5.132*s,hi,z)
        rail(g,s*5.024,29.847,s*13.56,29.847,RISE)
        frieze(g,s*6.354,-22.318,0,0,8.478)
        frieze(g,s*6.354,-24.41,0,0,8.478)
    rail(g,-5.046,-19.166,5.046,-19.166,0)
    g.box('Slate',0,-20.11,-3.11,28.15,2.349,5.98)
    g.box('Marble',0,-19.01,-.403,10.32,.453,.483)
    for s in (-1,1):
        lamp(g,s*4.996,-19.166,1.747,False,.945,1.044)
    crossing(g,0,0)
    crossing(g,22,RISE)
    g.box('Marl',0,0,-6.37,180,190,.64)
    # Islands of cracked salt and broken patches of dry reed beds.
    for j in range(73):
        for i in range(13):
            x=(i-6)*.791+(.391 if j%2 else 0.)
            y=-18.98+.683*j
            z=-5.871+.057*sin(y*.842+x)+.131*sin(2.11*x+y*.365)
            r=rng.uniform(.398,.513)
            k=g.points([(x+r*cos(a*tau/6+pi/6),y+r*sin(a*tau/6+pi/6),z+rng.uniform(-.063,.063)) for a in range(6)])
            g.face(rng.choice(('Salt','Salt','Salt','Marble','Marl')), *range(k,k+6))
    for k in range(169):
        x=rng.uniform(-4.69,4.69)
        y=rng.uniform(-18.98,29.785)
        r=rng.uniform(.063,.409)
        g.turn(rng.choice(('Salt','Lichen','Shale')),x,y,[(r,-6.022),(.4*r,-5.722+r*.623)],5)


def jetty(g,s,y,z):
    with at(g,s*3.348,y,z):
        for j in range(26):
            g.box('Wood' if j%5 else 'Ash',0,(j-12.5)*.27,.0,3.24,.258,.13,0,.015)
        for dx in (-1.382,1.382):
            g.box('Wood',dx,0,-.137,.221,7.474,.274,0,.027)
            for j in range(4):
                u=(j-1.5)*2.191
                g.turn('Wood',dx,u,[(.163,-6.),(.141,.616),(.107,.68)],8)
                for h in (.32,.43):
                    g.band('Bronze',dx,u,.156,h,.047,.08,8)
                if j<3:
                    cable(g,'Canvas',(dx,u,.49),(dx,u+2.191,.49),.315,.031,7)
        for i in range(6):
            x=(i%3-1)*.717
            u=(i//3-.5)*.721-.541
            g.box('Wood',x,u,.414,.69,.669,.711,0,.034)
            g.box('Bronze',x,u,.668,.716,.688,.068)
        for k in range(3):
            g.turn('Wood',.719*s,1.593+k*.587,[(.238,.071),(.272,.346),(.231,.798)],10)
            for h in (.261,.659):
                g.band('Bronze',.719*s,1.593+k*.587,.268,h,.029,.061,10)


def skiff(g,x,y,z,yaw):
    with at(g,x,y,z,yaw):
        for i in range(23):
            t=i/22
            v=6.9*(t-.5)
            r=.028+.864*sin(pi*t)**.652
            h=.452*(2*t-1)**4
            for j in range(11):
                a=(j/10-.5)*pi
                p=g.points([(r*sin(a),v,h-.921*cos(a))])
                if i and j:
                    g.face('Roof' if j in (2,9) else 'Wood',p-12,p-1,p,p-11)
        for i in range(22):
            a=i/22
            b=(i+1)/22
            for s in (-1,1):
                def edge(t):
                    return (s*(.028+.864*sin(pi*t)**.652),6.9*(t-.5),.452*(2*t-1)**4)
                g.beam('Bronze',edge(a),edge(b),.048,5)
            if i%3==1 and abs(a-.5)<.423:
                g.box('Red' if i%2 else 'Ash',0,(a-.5)*6.9,-.056,1.69*sin(pi*a)**.652,.252,.105)


def window(g,x,z,w,h,lit,shutters=False,arched=True):
    a=w*.5
    top=z+h
    vertices=[(x-a,-.063,z),(x+a,-.063,z)]
    if arched:
        vertices.extend((x+a*cos(pi*k/8),-.063,top+a*sin(pi*k/8)) for k in range(9))
        start=g.points(vertices)
        g.face('Window' if lit else 'Black',*range(start,start+len(vertices)))
        for j in range(9):
            angle=j*pi/8
            b=g.points([(x+r*cos(angle),-.087,top+r*sin(angle)) for r in (a,a+.122)])
            if j:
                g.face('Marble',b-2,b-1,b+1,b)
    else:
        g.box('Window' if lit else 'Black',x,-.055,z+h*.5,w,.071,h)
        g.box('Stone',x,-.086,z+h,w+.212,.149,.122)
    for s in (-1,1):
        g.box('Marble',x+s*(a+.044),-.094,z+h*.5,.098,.167,h)
        if shutters:
            g.box('Roof',x+s*(a+.301),-.162,z+h*.493,.39,.139,h*.983,-.082*s)
            for k in (-1,1):
                g.box('Cobalt',x+s*(a+.309),-.236,z+h*(.5+.32*k),.407,.059,.071)
    g.box('Bronze',x,-.107,z+h*.5,.052,.066,h)
    g.box('Bronze',x,-.108,z+h*.693,w,.071,.058)
    g.box('Marble',x,-.132,z-.051,w+.39,.342,.149)


def loggia(g,w,z,rich):
    g.box('Marble',0,-.631,z,w,1.332,.203,0,.044)
    g.box('Stone',0,-.59,z-.16,w-.23,1.218,.221)
    g.box('Iron',0,-1.173,z+.978,w,.081,.081)
    g.box('Gold',0,-1.173,z+1.038,w,.091,.048)
    for k in (-1,1):
        g.box('Marble',k*(w/2-.12),-1.138,z+.511,.227,.316,1.129)
        g.box('Bronze',k*(w/2-.12),-.571,z+1.009,.092,1.122,.112)
    for i in range(17):
        x=(i-8)*w/18
        if rich:
            g.turn('Bronze',x,-1.164,[(.048,z+.103),(.066,z+.387),(.034,z+.931)],5)
        else:
            g.beam('Iron',(x,-1.164,z+.093),(x,-1.163,z+.983),.031,4)
        if i%4==0:
            g.box('Stone',x,-.598,z-.288,.28,.927,.336,0,.049)
            g.beam('Marble',(x,-.13,z-.982),(x,-1.041,z-.116),.124,6)


def facade(g,rng,w,z,storeys,style,opening=False,balcony=True):
    wall=('Stone','Marble','Porphyry','Marl','Stone','Shale')[style%6]
    trim='Stone' if wall=='Marble' else 'Marble'
    roof=z+4.52+storeys*3.24
    if opening:
        g.box(wall,0,4.477,roof*.5+1.8,w,8.918,roof-3.6)
        for s in (-1,1):
            g.box(wall,s*(w+4)/4,4.5,.83,(w-4)*.5,8.972,5.781)
            g.box('Stone',s*2.188,-.187,1.584,.401,.787,3.168)
        arc(g,'Stone',1.99,2.441,2.351,.78,.454,n=16)
        arc(g,'Gold',1.942,2.038,2.351,.78,.482,n=16)
        g.box('Slate',0,4.51,1.46,w,.561,4.42)
    else:
        g.box(wall,0,4.47,(roof-1.)*.5,w,8.934,roof+1.)
        g.box('Stone',0,-.108,z+.286,w,.311,.571)
        g.box('Bronze',0,-.177,z+.571,w,.122,.136)
        g.box('Wood',0,-.106,z+1.39,1.959,.228,2.779)
        for j in (-1,1):
            g.box('Marble',j*1.057,-.176,z+1.421,.176,.354,2.841)
            window(g,j*w*.326,z+1.071,1.176,1.589,False)
        g.box('Stone',0,-.146,z+2.748,2.49,.513,.213)
    for i in range(storeys):
        base=z+4.517+i*3.24
        g.box(trim,0,-.048,base,w+.048,.243,.117)
        if balcony and i==0:
            loggia(g,w*.816,base+.163,style%3==0)
        for j in (-1,0,1):
            window(g,j*w*.293,base+.481,1.01,1.594,rng.random()<.186,
                   shutters=(i==0 and style%2==0),arched=(style+i)%3!=1)
    g.box(trim,0,3.879,roof,w+.593,9.581,.337,0,.077)
    # A raised hipped ridge. The end tiles are separate so the roof reads from above.
    a=(w+.661)*.5
    p=g.points([(x,y,h) for x,y,h in [(-a,-1.011,roof+.216),(a,-1.011,roof+.216),
                                         (a,8.969,roof+.216),(-a,8.969,roof+.216),
                                         (-a*.591,4.,roof+2.669),(a*.591,4.,roof+2.669)]])
    m='Roof' if style%4==0 else 'Porphyry'
    g.face(m,p,p+1,p+5,p+4)
    g.face(m,p+1,p+2,p+5)
    g.face(m,p+2,p+3,p+4,p+5)
    g.face(m,p+3,p,p+4)
    g.beam('Bronze',(-a*.591,4.,roof+2.669),(a*.591,4.,roof+2.669),.134,5)
    for side in (-1,1):
        g.beam(m,(side*a,-1.011,roof+.216),(side*a*.591,4.,roof+2.669),.123,6)
    for i in range(17):
        dx=(i-8)*a/8
        g.beam(m,(dx,-1.012,roof+.206),(dx*.591,4.,roof+2.669),.066,5)
    for j in range(17):
        x=(j-8)*w/17
        g.box('Stone',x,-.253,roof-.249,.151,.374,.187)
    for j in (-1,1):
        x=j*rng.uniform(1.37,2.87)
        h=roof+rng.uniform(2.798,4.071)
        g.box(wall,x,2.442,(h+roof)/2,.644,.659,h-roof)
        g.box('Marble',x,2.442,h,.844,.858,.318)
        g.turn('Bronze',x,2.442,[(.173,h),(.272,h+.394),(.046,h+.544)],7)


def belfry(g,x,y,base,s):
    # Freestanding tiered campanili with an open bell chamber.
    with at(g,x,y,base):
        def tier(m,r,t,h):
            g.box(m,0,0,(t+h)*s/2,2*s*r,2*s*r,s*(h-t))
        tier('Stone',1.091,-18,5.12)
        for z in (-.44,1.19,4.2,5.11,7.08,7.614):
            tier('Marble',1.269,z,z+.154)
        for i in (-1,1):
            for j in (-1,1):
                g.turn('Marble',i*s*.927,j*s*.927,[(.148*s,5.17*s),(.118*s,6.948*s),(.192*s,7.13*s)],8)
                g.box('Lichen',i*.974*s,j*.974*s,2*s,.177*s,.177*s,4.19*s)
                g.box('Gold',i*1.077*s,j*1.077*s,7.846*s,.116*s,.116*s,.992*s)
        g.turn('Bronze',0,0,[(.633*s,5.658*s),(.71*s,5.739*s),(.427*s,6.431*s),(.281*s,6.87*s),(.11*s,7.227*s)],12)
        tier('Roof',1.177,7.147,7.631)
        g.turn('Roof',0,0,[(1.689*s,7.71*s),(.95*s,8.881*s),(.16*s,11.1*s)],4)
        g.turn('Gold',0,0,[(.149*s,10.24*s),(.146*s,11.28*s),(.032*s,12.15*s)],8)
        sphere(g,'Gold',0,0,11.09*s,.237*s)
        for j in range(4):
            with at(g,0,0,0,j*pi/2):
                with at(g,0,-1.111*s,3.047*s,0,True):
                    g.turn('Brass',0,0,[(.763*s,0),(.743*s,.169*s)],20)
                    g.turn('Cobalt',0,0,[(.69*s,.155*s),(.681*s,.211*s)],20)
                    g.turn('Ivory',0,0,[(.609*s,.205*s),(.592*s,.227*s)],20)
                    for k in range(12):
                        a=tau*k/12
                        g.box('Bronze',.51*s*cos(a),.501*s*sin(a),.241*s,.098*s,.044*s,.029*s,a)
                    for a in (.49,2.127):
                        g.box('Iron',.196*s*cos(a),.196*s*sin(a),.279*s,.453*s,.041*s,.027*s,a)
                with at(g,0,-.917*s):
                    arc(g,'Stone',.79*s,.96*s,6.302*s,1.0,.136*s,n=9)


def basilica(g,x,y,z,r):
    def body(mat,profile):
        g.turn(mat,x,y,[(r*u,z+r*v) for u,v in profile],24)
    body('Marble',[(1.09,-3.5),(1.17,0),(1.153,.122),(.946,.179),(.945,.659),(1.094,.762)])
    body('Brass',[(1.084,.743),(1.093,.816)])
    body('Roof',[(1.,.797)]+[(cos(j*.168),.797+1.087*sin(j*.168)) for j in range(1,10)])
    body('Gold',[(.24,1.831),(.286,1.94),(.161,1.976)])
    body('Stone',[(.184,1.919),(.191,2.158),(.249,2.277)])
    body('Roof',[(.269,2.244),(.143,2.4),(.011,2.642)])
    body('Gold',[(.031,2.531),(.009,2.846)])
    for j in range(16):
        a=tau*j/16
        dx,dy=cos(a),sin(a)
        g.turn('Stone',x+r*dx,y+r*dy,[(.052*r,z+.112*r),(.049*r,z+.747*r)],6)
        g.turn('Iron',x+.934*r*cos(a+.19),y+.934*r*sin(a+.19),
               [(.067*r,z+.232*r),(.073*r,z+.513*r),(.02*r,z+.61*r)],7)
        tube(g,'Brass',[(x+dx*r*cos(k*.188),y+dy*r*cos(k*.188),z+r*(.798+1.098*sin(k*.188))) for k in range(9)],.038*r,4)


def city(g,rng):
    for s in (-1,1):
        for i in range(7):
            y=-23+i*8
            z=level(y)
            levels=[2,3,2,3,2,3,2][i]+int(s>0 and i in (2,3))
            with at(g,s*14.297,y,0,-s*pi/2):
                facade(g,rng,8.0,z,levels,i+int(s>0),i==2 and s<0,not (i==4 and s>0))
    for i in (-1,0,1):
        with at(g,9.031*i,-29.079,0,pi):
            facade(g,rng,9.141,0,3 if i==0 else 2,i+3)
    # A trefoil gate beyond the north end sets the ship against open sky.
    for i in (-1,1):
        with at(g,i*9.171,41.1,0):
            facade(g,rng,8.389,-.6,2,4,False,False)
        g.box('Stone',i*5.338,41.31,-1.2,2.447,3.3,13.6)
    with at(g,0,41.49):
        arc(g,'Marble',4.29,5.684,5.381,1.28,1.671,n=24)
        arc(g,'Brass',4.444,4.713,5.381,1.28,1.73,n=24)
    for i,j in [(-1,-1),(1,-1),(-1,1),(1,1)]:
        belfry(g,i*19.144,j*17.112,10.39 if j>0 else 7.531,1.364 if j>0 else 1.539)
    basilica(g,-24.341,6.169,12.78,6.127)
    basilica(g,24.743,-9.833,10.986,6.933)
    basilica(g,6.,65.,4.,10.38)
    for j in range(47):
        t=tau*j/47
        d=rng.uniform(43.,67.)
        x=1.248*d*cos(t)
        y=d*sin(t)
        h=rng.uniform(8.6,22.71)
        w=rng.uniform(6.22,13.277)
        with at(g,x,y,0,t-pi/2):
            g.box(rng.choice(('Marl','Marble','Stone')),0,0,(h-7)/2,w,w,h+7)
            g.box('Marble',0,0,h,w+.702,w+.792,.327)
            g.turn('Roof' if j%2 else 'Porphyry',0,0,[(w*.682,h+.093),(w*.239,h+4.2)],5)
            for k in (-1,0,1):
                g.box('Slate',w*.263*k,-w/2-.031,h-2.491,1.091,.191,2.267)
            if j%9==0:
                belfry(g,0,0,h,1.26)


def envelope(g):
    def surface(t,a,offset=0):
        # Each fabric gore bellies out between its load tapes.
        r=6.424*(max(.003,cos(t))**.792)*(1-.157*sin(t))
        r+=.107*sin(9*a)**2+.091*cos(18*t)+offset
        return (23.5*sin(t),r*cos(a),1.03*r*sin(a))
    for i in range(49):
        t=(i/48-.5)*pi
        for k in range(73):
            a=tau*k/72
            p=g.points([surface(t,a)])
            if i and k:
                m='Salt' if (k-1)//4%3 else 'Ivory'
                if i<13 or i>36:
                    m='Wine' if (k-1)//4%2 else 'Red'
                if i in (14,16,33,35):
                    m='Canvas'
                if i in (1,2,3,12,13,36,37,46,47,48):
                    m='Brass'
                if 30<=k<=41 and 16<i<33:
                    m='Jade' if 31<k<40 else 'Cobalt'
                if (i+k)%2==0 and 30<=k<=41 and i in (17,32):
                    m='Gold'
                g.face(m,p-74,p-73,p,p-1)
    for k in range(18):
        a=tau*k/18
        tube(g,'Brass' if k%3 else 'Gold',[surface((i/40-.5)*pi,a,.087) for i in range(41)],.075,5)
    for i in (4,8,12,14,18,24,30,34,36,41,45):
        t=(i/48-.5)*pi
        tube(g,'Gold' if i in (12,24,36) else 'Bronze',[surface(t,j*tau/54,.136) for j in range(55)],.097,6)
        if i in (14,18,24,30,34):
            for d in (-1,1):
                p=surface(t,1.5*pi+d*.728,.15)
                q=(p[0]*.674,2.302*d,-9.49)
                g.beam('Brass',p,q,.081,6)
                g.beam('Ash',surface(t,1.5*pi+d*1.219,.06),q,.038,5)
    for s in (-1,1):
        with at(g,s*23.16,0,0,s*pi/2,True):
            g.turn('Bronze',0,0,[(1.449,-.46),(1.163,.038),(.639,.58),(.276,.79)],24)
            g.band('Gold',0,0,.683,.432,.169,.23,24)
            g.turn('Opal',0,0,[(.336,.706),(.191,1.009)],16)
    # Pierced rudders and elevators on the stern. No silhouette is planar.
    for i in range(4):
        for j in range(11):
            t=j/10
            x=14.837+t*8.524
            for k in range(7):
                u=k/6
                r=(1-u)*(4.4-4.017*t)+u*(5.486+4.269*sin(pi*t*.646))
                a=i*pi/2+.087+.103*sin(pi*u)*sin(t*pi)
                p=g.points([(x+2.1*u*t,r*cos(a),r*sin(a))])
                if j and k:
                    g.face('Gold' if k in (1,6) or j in (1,10) else 'Wine' if j%4 else 'Cobalt',
                           p-8,p-1,p,p-7)
        a=i*pi/2+.087
        g.beam('Brass',(14.409,4.237*cos(a),4.237*sin(a)),
               (25.249,9.412*cos(a),9.412*sin(a)),.112,7)


def seal(g):
    # Hawk's wings curl around the guild seal on the front of the envelope.
    with at(g,-1.3,-6.741,.116,0,True):
        g.turn('Cobalt',0,0,[(3.249,-.782),(3.387,-.166),(3.193,.176)],48)
        g.band('Gold',0,0,3.307,.023,.135,.207,48)
        g.band('Brass',0,0,2.946,.173,.099,.137,48)
        g.band('Ivory',0,0,2.036,.178,.041,.079,48)
        g.turn('Gold',0,0,[(1.172,.182),(1.111,.329),(.903,.522),(.441,.676)],24)
        g.turn('Jade',0,0,[(.458,.676),(.529,.744),(.401,.815)],16)
        g.turn('Window',0,0,[(.218,.815),(.276,.929),(.08,1.013)],12)
        for k in range(24):
            a=tau*k/24
            with at(g,0,0,0,a):
                p=g.points([(1.147,0,.202),(1.946,-.18,.202),
                            (2.717 if k%2==0 else 2.19,0,.212),(1.946,.18,.202),(1.736,0,.486)])
                for j in range(4):
                    g.face('Gold' if j%2 else 'Canvas',p+j,p+(j+1)%4,p+4)
                stud(g,3.084,0,.201,.078)
    for side in (-1,1):
        for j in range(5):
            length=8.021-1.024*j
            start=j*.761
            for k in range(14):
                t=k/13
                x0=side*(2.19+t*length)
                x=x0-1.3
                y=-6.901+.00521*x*x
                z=1.731-start+2.876*t*t
                w=.067+.256*sin(t*pi)
                p=g.points([(x,y,z-w),(x,y-.249,z),(x,y,z+w)])
                if k:
                    g.strip('Gold' if j%2==0 else 'Brass',p-3,3,False)


def gondola(g):
    for i in range(33):
        t=i/32
        x=-14.17*cos(pi*t)
        r=.129+2.438*sin(pi*t)**.566
        z=-10.106+.721*cos(pi*t)**8
        for j in range(17):
            a=pi*(j/16-.5)
            p=g.points([(x,r*sin(a),z-2.093*cos(a))])
            if i and j:
                m='Gold' if j in (1,16,5,12) else ('Cobalt' if 4<j<13 else 'Bronze')
                g.face(m,p-18,p-17,p,p-1)
    for side in (-1,1):
        for j in range(18):
            x=1.147*(j-8.5)
            yy=(.121+2.437*max(.05,1-(x/14.17)**2)**.283)*side
            g.box('Window' if j%4!=0 else 'Cobalt',x,yy,-9.369,1.164,.097,1.597)
            g.box('Brass',x-.557,yy+side*.106,-9.346,.137,.171,1.792)
            g.box('Iron',x,yy+side*.108,-9.085,1.124,.101,.093)
        for z,m,r in [(-8.506,'Gold',.12),(-10.127,'Gold',.117),(-10.449,'Bronze',.152)]:
            tube(g,m,[(14.17*cos(j*pi/32),side*(.12+2.471*sin(pi*j/32)**.57),z+.694*cos(pi*j/32)**8) for j in range(33)],r,6)
    for x in (-12.044,12.044):
        g.turn('Roof',x,0,[(1.035,-11.921),(1.769,-10.189),(1.593,-8.632),(.443,-7.77)],12)
        g.band('Gold',x,0,1.773,-10.314,.166,.206,12)
        g.band('Brass',x,0,1.614,-8.709,.259,.269,12)
        g.turn('Opal',x,0,[(.47,-12.31),(.761,-12.13),(.651,-11.856)],10)
        g.beam('Brass',(x,0,-8.5),(x,0,-4.683),.16,10)
    g.box('Cobalt',0,0,-8.394,21.183,4.748,.379,0,.131)
    g.box('Brass',0,0,-10.213,21.116,4.664,.292)
    for k in range(9):
        x=(k-4)*2.114
        g.turn('Gold',x,0,[(.321,-7.782),(.281,-5.52)],9)
        g.turn('Brass',x,0,[(.426,-8.393),(.423,-7.664)],9)
    # Lateral impellers in gilded guards.
    for d in (-1,1):
        for sx in (-1,1):
            x=sx*8.62
            with at(g,x,-3.103*d,-10.793,0 if d>0 else pi,True):
                g.band('Brass',0,0,1.832,-.426,.169,.634,28)
                g.band('Gold',0,0,1.81,.203,.105,.137,28)
                g.turn('Bronze',0,0,[(.416,-1.49),(.452,.202),(.228,.529)],12)
                g.turn('Opal',0,0,[(.228,.522),(.121,.693)],10)
                for k in range(8):
                    a=tau*k/8
                    with at(g,0,0,0,a):
                        p=g.points([(.37,0,.11),(1.247,-.076,-.247),(1.586,.117,-.044),
                                    (1.489,.569,.057),(.541,.177,.049)])
                        g.face('Roof',p,p+1,p+2,p+3,p+4)
                        if k%2==0:
                            g.beam('Gold',(0,0,.3),(1.79,0,.266),.049,6)
    for x in (-5.281,0,5.281):
        g.turn('Bronze',x,0,[(.423,-13.23),(.583,-12.991),(.501,-12.077)],12)
        g.turn('Window',x,0,[(.228,-13.48),(.332,-13.24)],10)


def flagship(g):
    yaw=.214
    with at(g,-1.6,36.4,22.96,yaw):
        envelope(g)
        seal(g)
        gondola(g)
    def ship_p(x,y,z):
        return (-1.6+x*cos(yaw)-y*sin(yaw),36.4+x*sin(yaw)+y*cos(yaw),22.96+z)
    for s in (-1,1):
        # Moorings do not pass above the exposed Heron patrol on the east.
        x,y=s*6.758,29.616
        g.turn('Iron',x,y,[(.349,3.681),(.374,4.133),(.191,6.617),(.311,7.164)],12)
        g.band('Gold',x,y,.316,6.852,.167,.373,12)
        for k in range(3):
            cable(g,'Bronze',(x,y,6.917+k*.137),ship_p(s*(11.47+k*.47),-1.346,-10+k*.459),.517,.072,16)
        cable(g,'Canvas',ship_p(s*19.7,-1.13,-2.77),(s*13.7,29.19,4.39),.54,.084,24)
        g.turn('Stone',s*15.68,31.851,[(1.361,-6.21),(1.201,3.31),(.828,3.876),(.738,8.114),(.98,8.347)],8)
        g.turn('Bronze',s*15.68,31.851,[(.943,8.29),(.637,8.735),(.556,9.837),(.133,10.251)],8)
        g.band('Gold',s*15.68,31.851,.713,9.632,.216,.117,8)
        g.turn('Bronze',s*13.7,29.19,[(.108,3.78),(.107,4.544),(.19,4.649)],8)
        for a in (1.227,1.716):
            z=7.856+a
            cable(g,'Ash',ship_p(s*15.71,-3.91,-3.942),(s*15.68,31.851,z),.21,.041,20)
    # A web of bracing beneath the gondola, with suspended freight bags.
    for k in range(5):
        x=-5.142+k*2.546
        a,b,c=ship_p(x,0,-12.027)
        with at(g,a,b,c,yaw):
            g.turn('Canvas' if k%2 else 'Wine',0,0,[(.369,-1.502),(.633,-1.011),(.604,-.491),(.173,-.232)],8)
            for s in (-1,1):
                g.beam('Brass',(s*.736,0,.326),(s*.411,0,-1.343),.062,5)
            g.band('Brass',0,0,.626,-.791,.058,.129,10)


def crate(g,x,y,z,w=1.,h=.64):
    g.box('Wood',x,y,z+h*.5,w,.722,h-.024,0,.021)
    for j in (-1,1):
        g.box('Ash',x+j*(w*.5-.058),y,z+h*.5,.084,.792,h+.018)
        g.box('Bronze',x,y-.018,z+h*(.5+.367*j),w+.043,.761,.047)
    g.box('Brass',x,y-.398,z+h*.719,.113,.041,.13)


def barrel(g,x,y,z,r=.332):
    g.turn('Wood',x,y,[(.8*r,z),(r,z+.82*r),(1.033*r,z+1.81*r),(.838*r,z+2.63*r)],10)
    for t,d in ((.231,.901),(.884,1.049),(1.972,1.046),(2.514,.912)):
        g.turn('Bronze',x,y,[(d*r,z+t*r),(d*r,z+(t+.108)*r)],10)
    g.turn('Gold',x+r*.371,y,[(r*.141,z+2.617*r),(r*.141,z+2.691*r)],7)


def urn(g,x,y,z,m,r=.19,ornate=False):
    g.turn(m,x,y,[(.682*r,z),(r,z+.401*r),(1.019*r,z+1.082*r),
                  (.578*r,z+1.537*r),(.468*r,z+1.859*r),(.609*r,z+1.917*r)],10)
    g.turn('Black',x,y,[(.417*r,z+1.911*r),(.441*r,z+1.932*r)],8)
    if ornate:
        g.turn('Gold',x,y,[(r*.987,z+1.114*r),(.893*r,z+1.263*r)],10)
        for s in (-1,1):
            tube(g,'Brass',[(x+s*r*(.611+.721*sin(pi*i/6)),y,z+r*(1.682-.829*i/6)) for i in range(7)],r*.087,4)


def canopy(g,width,base,colors,phase):
    # A sailcloth canopy, its low point drawn down to timber uprights.
    a,b=colors
    nx=22
    ny=9
    def cloth(u,v):
        return (width*(u-.5),1.327-3.87*v,
                base+.867*(1-v)-.322*sin(pi*v)-.169*sin(pi*u)+.078*sin((u*11+.051*v)*pi))
    for i in range(nx+1):
        for j in range(ny+1):
            p=g.points([cloth(i/nx,j/ny)])
            if i and j:
                mat='Gold' if j==1 else (a if (i-1)%4<2 else b)
                g.face(mat,p-11,p-10,p,p-1)
    for j in range(11):
        t=j/11
        offset=.034*sin(t*17+phase)
        x,y,z=cloth(t,1.)
        p=g.points([(x+width*u/11,y+.048*h,z+h+offset)
                    for u,h in [(0,0),(1,0),(1,-.214),(.85,-.31),(.5,-.382),(.15,-.31),(0,-.214)]])
        g.face(b if j%2 else a,*range(p,p+7))
        g.beam('Brass',(x+.5*width/11,y-.013,z-.331),(x+.5*width/11,y-.013,z-.497),.014,4)
    for s in (-1,1):
        x=s*width*.46
        g.beam('Wood',(x,-1.337,.011),(x,-1.337,base+.491),.058,7)
        g.beam('Brass',(x,1.41,base+.904),(x,-2.697,base),.047,6)
        g.beam('Bronze',(x,-1.337,base-.916),(x,-2.503,base-.058),.036,5)
        for z in (.218,1.289,base-.461):
            g.turn('Bronze',x,-1.337,[(.072,z),(.072,z+.135)],7)
        g.beam('Wood',(x,1.21,.011),(x,1.21,base+.863),.066,7)
    g.beam('Brass',(-width*.5,-2.552,base-.053),(width*.5,-2.552,base-.053),.046,6)
    g.beam('Wood',(-width*.5,1.221,base+.779),(width*.5,1.221,base+.779),.061,6)


def cloth_roll(g,x,y,z,w,r,m):
    with at(g,x,y,z,pi/2,True):
        g.turn(m,0,0,[(r,-w/2),(r,w/2)],10)
        for s in (-1,1):
            g.turn('Brass',0,0,[(r+.006,s*w*.354),(r+.006,s*w*.354+.042)],10)
            g.turn('Wood',0,0,[(r*.463,s*w*.5-.024),(r*.463,s*w*.5+.039)],8)


def produce(g,rng,x,y,z,m):
    g.turn('Canvas',x,y,[(.267,z),(.341,z+.204),(.336,z+.22)],10)
    for h in (.089,.171):
        g.turn('Wood',x,y,[(.301+h*.311,z+h),(.301+h*.311,z+h+.021)],10)
    for i in range(12):
        a=tau*i/8
        d=.233 if i<8 else .104
        r=rng.uniform(.058,.093)
        h=z+.239+rng.uniform(-.016,.027)+(.081 if i>=8 else 0.)
        g.turn(m,x+d*cos(a),y+d*sin(a),[(.57*r,h-r*.781),(r,h),(.65*r,h+r*.831)],6)
    g.turn('Green',x,y,[(.014,z+.323),(.048,z+.388)],5)


def store(g,rng,s,y,width,kind,tint):
    with at(g,s*12.299,y,level(y),-s*pi/2):
        colors=[('Red','Ivory'),('Cobalt','Canvas'),('Roof','Salt'),('Wine','Red'),
                ('Jade','Roof'),('Canvas','Ivory'),('Porphyry','Marble')][tint%7]
        base=rng.uniform(2.854,3.237)
        canopy(g,width,base,colors,y)
        h=.917
        if kind not in ('winch','desk','box'):
            g.box('Ash',0,-.771,h*.449,width*.823,.919,h*.894,0,.033)
            g.box('Wood',0,-.826,h-.074,width*.878,1.067,.146,0,.028)
            for k in (-1,1):
                g.box('Brass',0,-1.287,h*.471+k*.279,width*.853,.113,.064)
                g.box('Brass',k*width*.333,-1.309,.458,.081,.106,.764)
            g.box(colors[0],-.063,-1.369,.638,width*.488,.04,.513)
            g.box('Canvas',-.063,-1.389,.481,width*.488,.034,.044)
        else:
            crate(g,-width*.251,.643,.009,1.213,.746)
            crate(g,-width*.229,.598,.776,.973,.522)
            barrel(g,.73,.632,.008)
        if kind in ('fruit','spices'):
            for j in (-1,0,1):
                m=(('Red','Canvas','Lime') if kind=='fruit' else ('Wine','Canvas','Salt'))[j+1]
                produce(g,rng,j*.961,-.844,h,m)
            for j in (-1,1):
                g.box('Wood',j*.874,.419,.743,1.06,.92,1.486,0,.016)
                produce(g,rng,j*.874,.413,1.487,'Canvas' if j>0 else 'Red')
        if kind in ('cloth','dyer'):
            for i in range(5):
                cloth_roll(g,-.741,.472,1.29+i*.163,1.184,.079,('Canvas','Red','Roof','Jade','Ivory')[i])
            for dx in (-1,1):
                g.box('Wood',dx*.921,.571,.641,1.17,.816,1.282)
            for j in range(3):
                cloth_roll(g,.838,-1.108+.261*j,h+.113,.839,.108,('Red','Ivory','Roof')[j])
            urn(g,.768,.611,1.283,'Cobalt',.228,True)
            for i in range(4):
                x=-1.181+i*.711
                g.box(('Porphyry','Red','Roof','Cobalt')[i],x,1.016,2.283,.648,.063,1.659)
                g.box('Gold',x,.978,1.66,.642,.021,.073)
        if kind=='pottery':
            for i in range(8):
                x=(i%4-1.5)*.681
                y=.435*(i//4)-1.14
                urn(g,x,y,h,rng.choice(('Canvas','Cobalt','Roof','Marble')),rng.uniform(.14,.238),i%4==1)
        if kind in ('barrel','pottery','box','desk'):
            for i in range(3):
                barrel(g,-.93+i*.731,1.29,.008,.271+.043*(i%2))
        if kind=='barrel':
            for i in (-1,0,1):
                urn(g,i*.711,-.768,.923,'Jade' if i else 'Red',.281,True)
        if y%3==0:
            lamp(g,width*.422,-1.206,2.136,False,.648,None,base)


def market(g,rng):
    for s in (-1,1):
        west=[(-24.54,4.21,'cloth',4),(-20.086,4.427,'fruit',0),(-15.62,4.211,'spices',2),
              (-11.436,4.116,'pottery',5),(-2.79,4.136,'winch',0),(1.73,4.5,'cloth',3),
              (17.191,4.327,'pottery',0),(21.8,4.525,'barrel',1),(26.079,3.954,'desk',3)]
        east=[(-24.663,4.112,'spices',1),(-20.39,4.267,'pottery',3),(-15.42,5.417,'barrel',2),
              (-10,5.23,'dyer',5),(-4.735,5.112,'cloth',0),(.351,4.79,'fruit',4),
              (16.514,2.875,'fruit',0),(20.887,3.887,'box',4),(25.254,4.388,'spices',3)]
        for y,w,kind,tint in (west if s<0 else east):
            if kind=='box':
                # Open marble pad below the clockwork heron's flight line.
                with at(g,12.687,y,RISE,-pi/2):
                    crate(g,0,-.666,0,1.289,.744)
                    crate(g,.168,-.552,.751,1.137,.623)
                    for i in (-1,1):
                        barrel(g,i*.997,-.122,0)
            else:
                store(g,rng,s,y,w,kind,tint)
        for y in (6.332,9.247,12.733):
            x=11.537*s
            z=level(y)
            for j in (-1,0,1):
                crate(g,x+s*(j+1)*.822,y,z+.13,.787,.738)
            crate(g,x+s*.769,y,z+.874,.831,.657)


def coin(g,x,y,z,r=.061):
    g.turn('Bronze',x,y,[(r,z),(r,z+.009)],16)
    g.band('Gold',x,y,r,z+.009,r*.151,.007,16)
    g.turn('Gold',x,y,[(r*.411,z+.009),(r*.381,z+.017)],6)


def note(g,x,y,z,a=0):
    with at(g,x,y,z,a):
        g.box('Ivory',0,0,0,.268,.341,.008)
        for i in range(7):
            g.box('Ash',-.016,.103-.024*i,.005,.171+.061*sin(i*1.71),.005,.002)
        g.turn('Red',.065,-.087,[(.036,.004),(.039,.012),(.027,.018)],10)


def table(g):
    g.box('Wood',0,0,.819,1.462,.891,.124,0,.027)
    g.box('Brass',0,0,.772,1.491,.929,.041,0,.012)
    for i in (-1,1):
        for j in (-1,1):
            g.turn('Wood',i*.613,j*.354,[(.074,0),(.086,.114),(.041,.572),(.097,.741),(.098,.79)],8)
            g.turn('Brass',i*.613,j*.354,[(.071,.028),(.081,.117)],8)
        g.beam('Wood',(i*.619,.374,.221),(i*.619,-.374,.221),.044,6)
    g.beam('Bronze',(.607,0,.226),(-.607,0,.226),.051,6)
    g.box('Wine',0,0,.884,.832,.909,.014)
    for i in (-1,1):
        g.box('Gold',i*.367,0,.894,.019,.91,.006)


def handcart(g,rng):
    with at(g,-9,-18,0,pi/2):
        for x in (-.689,.689):
            with at(g,x,0,.427,pi/2 if x>0 else -pi/2,True):
                g.band('Wood',0,0,.419,-.056,.066,.115,24)
                g.band('Bronze',0,0,.426,-.053,.011,.102,24)
                g.turn('Brass',0,0,[(.116,-.136),(.086,.172),(.056,.213)],10)
                for k in range(5):
                    g.box('Wood',0,0,0,.771,.042,.036,k*pi/5)
        g.beam('Iron',(-.817,0,.422),(.817,0,.422),.086,8)
        g.box('Wood',0,0,.589,1.217,1.424,.236,0,.039)
        for s in (-1,1):
            g.box('Wood',s*.459,0,.446,.084,1.762,.081,0,.017)
            g.box('Brass',s*.46,-.873,.452,.109,.15,.094,0,.019)
            for h in (.721,.839):
                g.box('Wood',.581*s,0,h,.052,1.438,.103)
                g.box('Canvas',0,.677*s,h,1.181,.052,.103)
            for t in (-1,1):
                g.box('Brass',s*.554,t*.679,.764,.067,.076,.332)
        for i in range(8):
            for j in range(7):
                x=.148*(j-3)+rng.uniform(-.013,.013)
                y=.157*(i-3.5)
                h=rng.uniform(.828,.916)
                r=rng.uniform(.078,.094)
                fruit='Canvas' if (i+j)%6 else 'Porphyry'
                sphere(g,fruit,x,y,h,r,1.024,7)
                if (j+i*3)%4==0:
                    g.quad('Green',(x,y,h+r),(x+.042,y-.045,h+r+.014),(x+.131,y-.022,h+r+.049),(x+.053,y+.019,h+r+.039))
        g.box('Wood',0,-.364,.973,.652,.53,.061,-.076,.017)
        note(g,-.02,-.352,1.015,.174)
        coin(g,.207,-.434,1.007,.077)
        sphere(g,'Canvas',-.117,-.245,1.117,.112,1.031,14)
        g.beam('Green',(-.117,-.245,1.213),(-.14,-.272,1.251),.012,5)
        g.quad('Green',(-.14,-.272,1.238),(-.207,-.296,1.271),(-.313,-.259,1.254),(-.214,-.207,1.242))


def dyer(g):
    with at(g,11.183,-10,0,-pi/2):
        # A length of washed indigo hangs over the front of the dyer's counter.
        for j in range(21):
            t=j/20
            for i in range(16):
                u=i/15
                x=-.666+u*.947
                y=.654-min(1.,t*1.81)*.987
                h=.952-.863*max(0.,t-.552)*1.39
                fold=.024*sin(21*u+t*4)
                p=g.points([(x,y+min(1.,t*1.8)*fold,h+fold)])
                if i and j:
                    m='Ivory' if i in (2,14) or j in (4,18) else 'Roof' if i%3 else 'Cobalt'
                    g.face(m,p-17,p-16,p,p-1)
        g.turn('Bronze',-.551,.301,[(.103,.958),(.131,1.086),(.14,1.138)],16)
        g.turn('Cobalt',-.551,.301,[(.127,1.119),(.126,1.141)],16)
        with at(g,-.098,.073,1.014,.473):
            for s in (-1,1):
                g.band('Gold',s*.063,-.129,.056,0,.011,.019,16)
                g.beam('Brass',(s*.041,-.081,.011),(0,0,.011),.017,7)
                g.quad('Brass',(0,0,.01),(-s*.041,.009,.011),(-s*.019,.234,.012),(0,.212,.02))
            stud(g,0,0,.021,.021)
        coin(g,-.392,-.086,1.008)


def winch(g):
    with at(g,-11,-3,0,pi/2):
        g.box('Iron',0,0,.091,1.296,.917,.173,0,.028)
        for s in (-1,1):
            x=s*.491
            g.box('Roof',x,0,.607,.147,.613,1.109,0,.061)
            for j in (-1,1):
                g.beam('Brass',(x,j*.374,.153),(x,0,.996),.057)
            with at(g,x,0,1.041,s*pi/2,True):
                g.turn('Bronze',0,0,[(.437,-.143),(.473,-.091),(.469,.024),(.414,.083)],24)
                g.band('Gold',0,0,.336,.086,.046,.041,24)
                for i in range(20):
                    a=tau*i/20
                    g.box('Brass',.472*cos(a),.472*sin(a),.011,.094,.058,.077,a,.009)
                g.turn('Cobalt',0,0,[(.243,.061),(.221,.14),(.113,.174)],18)
                stud(g,0,0,.175,.077)
        with at(g,0,0,1.041,pi/2,True):
            for j in range(11):
                z=-.401+j*.071
                g.turn('Canvas' if j%2 else 'Red',0,0,[(.341,z),(.341,z+.071)],16)
            for j in range(5):
                g.band('Ivory',0,0,.371,.041*j-.142,.041,.028,20)
        tube(g,'Ivory',[(.018,-.35,1.016),(.057,-.36,.621),(.229,-.288,.31),(.411,-.244,.153)],.026,6)
        g.beam('Gold',(.687,0,1.041),(.687,-.331,.886),.044,7)
        g.beam('Wood',(.641,-.331,.886),(.926,-.331,.886),.057,9)
        g.beam('Brass',(.921,-.331,.886),(.946,-.331,.886),.071,9)


def casket(g):
    with at(g,10.,20.,RISE,-pi/2):
        table(g)
        g.box('Cobalt',0,0,1.021,.968,.581,.249,0,.034)
        g.box('Bronze',0,0,1.149,1.038,.626,.082,0,.017)
        # Lacquered barrel lid, bright sealing wax and a locking hasp.
        for j in range(17):
            a=pi*j/16
            p=g.points([(x,.296*cos(a),1.177+.192*sin(a)) for x in (-.493,.493)])
            if j:
                g.face('Wine' if j%4 else 'Red',p-2,p,p+1,p-1)
        for s in (-1,1):
            g.box('Gold',.377*s,0,1.047,.047,.611,.294,0,.013)
            g.box('Bronze',.483*s,0,1.209,.044,.547,.243,0,.021)
            for x in (.371,.486):
                tube(g,'Gold',[(s*x,.307*cos(pi*j/14),1.175+.198*sin(pi*j/14)) for j in range(15)],.023,5)
        g.box('Brass',0,-.316,1.094,.14,.047,.292,0,.013)
        g.box('Red',0,-.348,.966,.083,.016,.257)
        with at(g,0,-.352,1.092,0,True):
            g.turn('Red',0,0,[(.092,0),(.112,.017),(.107,.034),(.088,.041)],13)
            g.band('Gold',0,0,.078,.041,.008,.008,16)
            for j in range(5):
                g.box('Gold',0,0,.049,.093,.009,.011,j*pi/5)


def registry(g,seal):
    with at(g,-10 if seal else -15,26 if seal else -7,RISE if seal else 0,pi/2):
        table(g)
        if seal:
            g.box('Bronze',-.319,.289,1.103,.583,.311,.456,0,.064)
            g.box('Cobalt',-.319,.11,1.215,.503,.056,.137)
            g.box('Gold',-.319,.063,1.144,.534,.156,.028)
            for j in range(9):
                t=j/8
                p=g.points([(x,.107-t*.485,1.216-.262*t*t) for x in (-.509,-.139)])
                if j:
                    g.face('Ivory',p-2,p-1,p+1,p)
            for j in range(6):
                g.box('Ash',-.321,.062-.051*j,1.226-.262*((.045+.051*j)/.485)**2,.262,.009,.007)
            g.turn('Bronze',.226,.088,[(.143,.899),(.163,.998),(.117,1.03),(.042,1.16)],18)
            g.turn('Wine',.226,.088,[(.051,1.087),(.084,1.226),(.061,1.259)],12)
            g.turn('Gold',.226,.088,[(.083,1.253),(.091,1.281),(.039,1.298)],12)
            note(g,.321,-.231,.912,-.349)
        else:
            for j in (-1,1):
                g.box('Cobalt',.209*j,0,.931,.428,.635,.066,0,.017)
                g.box('Salt',.207*j,0,.978,.396,.579,.062,0,.013)
                g.box('Ivory',.204*j,0,1.013,.403,.567,.009)
                for i in range(12):
                    y=.202-i*.038
                    g.box('Ash',.208*j,y,1.021,.219+.071*sin(i+j*1.478),.007,.003)
                g.box('Wine',.314*j,0,1.02,.006,.453,.002)
            g.box('Gold',0,0,1.022,.024,.571,.026)
            g.turn('Cobalt',.562,.162,[(.094,.883),(.078,1.014),(.048,1.043),(.056,1.057)],10)
            g.beam('Gold',(.562,.162,1.042),(.68,.288,1.441),.008,6)
            for k in range(12):
                a=k/12
                x=.601+.081*a
                g.beam('Ivory',(x,.201+.082*a,1.173+.267*a),(x+.038*sin(a*pi),.194+.069*a,1.224+.271*a),.012,4)
            coin(g,-.551,-.13,.887)


def votive(g):
    with at(g,0,23,RISE):
        g.turn('Marble',0,0,[(.656,.018),(.697,.089),(.562,.169),(.394,.197),(.278,.596),
                            (.316,.694),(.637,.796),(.657,.871),(.612,.916)],24)
        for r,h in [(.659,.109),(.426,.199),(.359,.649),(.658,.873)]:
            g.band('Gold',0,0,r,h,.054,.039,24)
        g.turn('Jade',0,0,[(.537,.916),(.536,.931)],28)
        for j in range(5):
            a=j*tau/5
            with at(g,.347*cos(a),.347*sin(a),.933,a+pi/2):
                m='Ivory' if j%2 else 'Salt'
                for s in (-1,1):
                    g.quad(m,(-.089,0,.001),(.089,0,.001),(.151,s*.071,.091),(-.151,s*.071,.091))
                    g.quad(m,(-.074,s*.044,.031),(.074,s*.044,.031),(0,0,.197))
                    g.quad('Canvas',(.151*s,.071,.091),(.151*s,-.071,.091),(.089*s,0,.001))
        coin(g,0,0,.937,.109)
        for s in (-1,1):
            g.turn('Brass',s*.528,.229,[(.053,.871),(.048,1.396),(.078,1.403)],8)
            g.turn('Sun',s*.528,.229,[(.041,1.409),(.03,1.472),(.006,1.528)],7)


def vestibule(g):
    # Brass farepost facing the commercial landing.
    with at(g,-3,-26,0,pi):
        g.turn('Brass',0,0,[(.39,0),(.41,.107),(.291,.186),(.23,.823),(.357,.912),(.36,1.044)],16)
        g.turn('Cobalt',0,0,[(.279,.196),(.271,.844)],16)
        for j in range(10):
            a=tau*j/10
            g.box('Gold',.259*cos(a),.259*sin(a),.525,.077,.064,.56,a,.021)
        with at(g,0,0,1.295,0,True):
            g.turn('Bronze',0,0,[(.352,-.19),(.383,.106),(.367,.15)],24)
            g.turn('Cobalt',0,0,[(.307,.132),(.309,.186)],20)
            g.band('Gold',0,0,.322,.162,.029,.044,24)
            g.turn('Opal',0,0,[(.146,.178),(.119,.221),(.05,.272)],12)
            for s in (-1,1):
                for i in range(3):
                    g.box('Gold',.161*s,.065*i-.063,.22,.164-.032*i,.038,.032,.325*s)
        for s in (-1,1):
            x=1.728*s
            g.turn('Bronze',x,1.647,[(.271,0),(.272,.237),(.097,.419),(.105,3.116),(.171,3.253)],10)
            g.turn('Gold',x,1.647,[(.197,3.207),(.041,3.624)],12)
        g.box('Roof',0,1.791,3.319,3.893,1.03,.236,0,.081)
        g.beam('Brass',(-1.76,1.568,2.941),(1.76,1.568,2.941),.052)
        lamp(g,.648,1.387,2.281,False,.719,None,2.993)
    # The tally room is half hidden behind the western stalls.
    with at(g,-17.984,-7.,0,pi/2):
        for h in (.439,1.076,1.735,2.398,3.067):
            g.box('Wood',0,0,h,3.949,.469,.099,0,.027)
        for j in range(4):
            for i in range(19):
                x=(i-9)*.194
                h=.481+.661*j
                s=.33+.16*(.5+.5*sin(2.76*i+3.1*j))
                g.box(('Roof','Wood','Ash','Wine','Canvas')[(i+j*5)%5],x,0,h+.5*s,.177,.376,s)
                g.box('Salt',x,-.194,h+.54*s,.121,.013,.083)
        for x in (-1.82,0,1.82):
            g.box('Brass',x,-.198,1.664,.089,.164,3.19)
    lamp(g,-15.343,-7.513,2.414,False,.794,None,3.621)


def stations(g,rng):
    vestibule(g)
    handcart(g,rng)
    dyer(g)
    winch(g)
    casket(g)
    registry(g,True)
    registry(g,False)
    votive(g)


def coach(g):
    """A glazed basket with a visible gas cell, open toward the Exchange."""
    with at(g,8,-12,0,-pi/2):
        g.turn('Bronze',0,0,[(1.451,.018),(1.569,.107),(1.536,.173),(1.353,.289),(1.331,.327)],44)
        g.turn('Cobalt',0,0,[(1.244,.298),(1.227,.368)],40)
        for radius,z,w,h,m in [(1.538,.122,.022,.047,'Gold'),(1.31,.32,.091,.062,'Brass'),
                               (1.141,.364,.048,.019,'Gold'),(.941,.369,.038,.018,'Jade')]:
            g.band(m,0,0,radius,z,w,h,48)
        for j in range(32):
            a=tau*j/32
            r=.726 if j%2 else .794
            g.box('Gold',r*cos(a),r*sin(a),.376,.311 if j%2 else .491,.041,.012,a)
        g.turn('Jade',0,0,[(.467,.369),(.436,.382)],24)
        g.band('Gold',0,0,.421,.383,.052,.008,24)
        for x in (-.929,.929):
            for y in (-.63,.63):
                g.turn('Roof',x,y,[(.168,.319),(.174,.519),(.078,.716),(.059,2.581),(.123,2.783),(.119,3.069)],12)
                for z,r in [(.479,.181),(.607,.152),(.768,.11),(1.372,.097),(2.52,.101),(2.674,.13),(2.823,.142)]:
                    g.band('Gold',x,y,r,z,.047,.049,12)
                for j in range(5):
                    a=tau*j/5
                    g.beam('Brass',(x+.069*cos(a),y+.069*sin(a),.891),
                           (x+.069*cos(a),y+.069*sin(a),2.476),.012,5)
            g.box('Velvet',x,.052,.716,.191,1.138,.671,0,.063)
            g.box('Brass',x,.047,1.066,.237,1.171,.108,0,.027)
            for j in range(6):
                g.beam('Gold',(x,.328-j*.129,1.102),(x,.417-j*.118,1.441),.017,5)
            g.beam('Bronze',(x,-.526,1.46),(x,.573,1.46),.052)
            lamp(g,x,-.913,1.551,False,.678,.342)
            g.beam('Gold',(x,-.587,1.308),(x,-.913,1.278),.038)
        # Upholstery and back panel beneath the ticket arch.
        g.box('Wood',0,.453,.593,1.883,.594,.472,0,.063)
        g.box('Wine',0,.394,.811,1.727,.551,.197,0,.057)
        g.box('Bronze',0,.771,1.29,1.775,.151,1.34,0,.047)
        g.box('Velvet',0,.652,1.394,1.61,.189,1.014,0,.063)
        for i in range(7):
            for j in range(3):
                x=(i-3)*.213
                z=1.07+j*.297
                g.box('Wine',x,.567,z,.211,.125,.294,0,.044)
                with at(g,x,.498,z,0,True):
                    stud(g,0,0,0,.019)
        for i in (-1,1):
            g.box('Brass',i*.794,.536,1.374,.048,.123,.983)
        for y in (-.622,.624):
            with at(g,0,y):
                arc(g,'Bronze',.832,.947,2.429,.722,.073,n=18)
                arc(g,'Gold',.796,.837,2.429,.724,.08,n=18)
        for i in (-1,1):
            with at(g,.926*i,0,0,pi/2):
                arc(g,'Brass',.611,.698,2.49,.748,.059,n=13)
        # Inverted copper dome and the matching wing badge on the station.
        g.turn('Jade',0,0,[(1.211,2.931),(1.394,3.036),(1.402,3.167),(.819,3.384),(.241,3.503)],28)
        g.band('Gold',0,0,1.409,3.136,.147,.061,32)
        for i in range(12):
            a=tau*i/12
            g.beam('Brass',(1.376*cos(a),1.376*sin(a),3.137),(.204*cos(a),.204*sin(a),3.506),.028,6)
        with at(g,0,-1.314,3.129,0,True):
            g.turn('Gold',0,0,[(.293,-.191),(.362,-.046),(.281,.091)],20)
            g.turn('Cobalt',0,0,[(.239,.092),(.223,.11)],16)
            g.turn('Glow',0,0,[(.133,.109),(.101,.165),(.061,.179)],12)
            for s in (-1,1):
                for j in range(4):
                    a=.421+j*.092
                    x=.194+.1*j
                    g.box('Gold',s*x,.048*j,-.164,.257+j*.084,.066,.089,s*a,.017)
        lamp(g,0,.122,2.452,True,.714,None,2.986)
        for a in (0,pi*.5,pi,pi*1.5):
            g.beam('Bronze',(1.293*cos(a),1.293*sin(a),3.157),
                   (.491*cos(a),.491*sin(a),4.427),.042,6)
        g.turn('Gold',0,0,[(.309,3.638),(.487,3.761),(.414,4.231),(.541,4.391)],18)
        # Pleated silk cell. Vertical ribs carry the lift into the passenger cage.
        def gore(u,v):
            a=tau*u
            t=(v-.5)*2.747
            r=.101+1.294*cos(t)*(.91+.171*sin(t))+.058*sin(12*pi*u)**2
            return (r*cos(a),r*sin(a),4.139+4.385*v)
        for j in range(24):
            for i in range(49):
                p=g.points([gore(i/48,j/23)])
                if i and j:
                    m='Wine' if (i-1)//4%2 else 'Red'
                    if j in (3,5,18,21):
                        m='Canvas'
                    if j in (1,2,22,23):
                        m='Brass'
                    if j in (11,12,13):
                        m='Ivory'
                    g.face(m,p-50,p-49,p,p-1)
        for i in range(12):
            tube(g,'Gold',[gore(i/12,j/21) for j in range(22)],.021,5)
        g.turn('Brass',0,0,[(.419,8.447),(.396,8.579),(.131,8.731),(.061,9.021)],16)
    g.finish('Coach')


def leaf(g,rng,x,y,z,a,len_,rise):
    """Broad, creased foliage with an irregular crown."""
    ux,uy=cos(a)*len_,sin(a)*len_
    pitch=.31*sin(a*17)
    p=g.points([(x,y,z),
                (x+.41*ux-.247*uy,y+.41*uy+.247*ux,z+rise*.63+len_*(.21+pitch)),
                (x+.53*ux,y+.53*uy,z+rise*.56+len_*.292),
                (x+.45*ux+.214*uy,y+.45*uy-.214*ux,z+rise*.63+len_*(.22-pitch)),
                (x+ux,y+uy,z+rise)])
    m=rng.choice(('Cypress','Green','Lime','Green','Green'))
    g.face(m,p,p+2,p+1)
    g.face(m,p,p+3,p+2)
    g.face(m,p+1,p+2,p+4)
    g.face(m,p+2,p+3,p+4)


def rose(g,rng,x,y,z,r):
    """Five curled petals shelter a central button."""
    with at(g,x,y,z,rng.uniform(-.86,.86),True):
        a=rng.random()*tau
        m=rng.choice(('Red','Wine','Red','Red','Ivory','Red'))
        for i in range(5):
            a+=tau/5
            c,d=r*cos(a),r*sin(a)
            g.quad(m,(.19*c,.19*d,0),(.57*c+.41*d,.57*d-.41*c,.04*r),
                     (.95*c+.21*d,.95*d-.21*c,.47*r),(.91*c-.262*d,.91*d+.262*c,.419*r),
                     (.56*c-.405*d,.56*d+.405*c,.178*r))
        g.turn('Canvas' if m=='Ivory' else 'Gold',0,0,[(.327*r,-.19*r),(.218*r,.354*r)],5)


def creeper(g,rng,path,ln,blossoms=.33):
    tube(g,'Cypress',path,ln*.056,4)
    for i,(x,y,z) in enumerate(path):
        a=i*2.4
        for j in range(2+i%2):
            d=ln*rng.uniform(.467,1.12)
            leaf(g,rng,x,y,z,a+j*2.09,d,rng.uniform(-.759,.963)*d)
        if rng.random()<blossoms:
            rose(g,rng,x+.304*ln*sin(a),y-.587*ln,z+.232*ln,ln*rng.uniform(.212,.41))


def garden(g,rng,x,y,z,yaw,width,fall,amount=6):
    with at(g,x,y,z,yaw):
        g.box('Porphyry',0,0,.109,width,.333,.223,0,.029)
        g.box('Gold',0,-.022,.178,width+.024,.348,.039)
        g.box('Cypress',0,0,.217,width-.037,.278,.14,0,.066)
        path=[((i/14-.5)*width,-.063,.289+.091*sin(i*2.43)) for i in range(15)]
        creeper(g,rng,path,.226,.581)
        for j in range(amount):
            dx=width*((j+.5)/amount-.5)
            length=fall*rng.uniform(.38,1.15)
            count=round(3+length*2.71)
            phi=rng.random()*tau
            path=[]
            for k in range(count):
                t=k/(count-1)
                path.append((dx+.108*sin(t*9.4+phi),-.159-.066*sin(t*4.7+phi),.302-length*t))
            creeper(g,rng,path,.211,.42)


def rose_bower(g,rng,x,y,z,yaw,height):
    """A marble pot spilling into a slender spiral of dog roses."""
    with at(g,x,y,z,yaw):
        g.turn('Stone',0,0,[(.237,.021),(.291,.089),(.224,.187),(.391,.52),(.341,.732)],12)
        g.band('Gold',0,0,.368,.602,.071,.057,12)
        g.turn('Cypress',0,0,[(.292,.628),(.296,.738)],9)
        g.turn('Brass',0,0,[(.038,.463),(.033,height)],6)
        for i in range(3):
            h=height-rng.uniform(-.17,.74)
            path=[]
            for k in range(18):
                u=k/17
                phi=i*1.71+u*6.18
                r=.121+.093*cos(8*u+1.867*i)
                path.append((r*cos(phi),r*sin(phi),.634+u*(h-.634)))
            creeper(g,rng,path,.219,.37)
        g.turn('Gold',0,0,[(.067,height-.291),(.102,height-.11),(.022,height+.117)],8)


def gardens(g,rng):
    for s in (-1,1):
        # Flowers above the shop fronts spill over the iron railings.
        for i,y in enumerate((-23,-15,-7,1,9,17,25)):
            if i==4 and s>0:
                continue
            z=level(y)+5.726
            for j in (-1,1):
                if rng.random()>.26:
                    garden(g,rng,s*13.013,y+j*1.718,z,-s*pi/2,2.117,
                           rng.uniform(1.278,2.73),5)
        # Fragrant, low gardens along the stone edges.
        for y in (-14.113,-7.237,17.09,27.263):
            garden(g,rng,5.063*s,y,level(y)+1.014,s*pi/2,1.843,.928,5)
        for y in (-17.008,-4.236,3.59,26.611):
            rose_bower(g,rng,4.698*s,y,level(y)+.906,s*pi/2,rng.uniform(1.944,2.644))
            g.box('Marble',4.821*s,y,level(y)+.893,.873,.856,.18,0,.056)
            g.beam('Bronze',(4.523*s,y,level(y)+.841),(5.087*s,y,level(y)+.154),.079)
        for y in (-2.422,2.422,19.578,24.422):
            garden(g,rng,2.57*s,y,level(y)+1.022,pi if y in (-2.422,19.578) else 0,1.809,.769,4)
        garden(g,rng,s*3.424,-19.163,1.018,0,2.131,1.24,6)
        rose_bower(g,rng,s*11.872,4.358,0,-s*pi/2,3.779)
        rose_bower(g,rng,s*11.146,28.348,RISE,-s*pi/2,3.32)
    # Vines curl around the ledger room arch.
    for s in (-1,1):
        rose_bower(g,rng,-13.583,-7+2.271*s,.016,pi/2,3.856)


def bunting(g,rng,a,b,sag,linen=False):
    """Clothes pinned to braided washing lines and the little triangular
    flags hung at the end of the salt season, all leaning in the same wind.
    """
    length=hypot(a[0]-b[0],a[1]-b[1])
    phi=atan2(b[1]-a[1],b[0]-a[0])
    with at(g,*a,phi):
        def line(x):
            return (b[2]-a[2])*(x/length)-sag*sin(x*pi/length)
        tube(g,'Wood',[(length*j/18,0,line(length*j/18)) for j in range(19)],.018,4)
        count=round(length/(1.066 if linen else .742))
        pitch=length/count
        for j in range(count):
            if linen and (not j or j==count-1 or rng.random()<.118):
                continue
            x=(j+.5)*pitch
            width=pitch*rng.uniform(.708,.957)
            if linen:
                kind=rng.choice(('apron','apron','towel','towel','shirt'))
                m=rng.choice(('Ivory','Ivory','Marble','Salt','Canvas','Roof','Porphyry','Ivory','Jade'))
                trim=rng.choice(('Red','Roof','Canvas','Wine'))
                height=width*(rng.uniform(.934,1.857) if kind!='shirt' else .93)
                nu,nv=6,6
                for side in (-1,1):
                    u=x+.39*width*side
                    g.box('Wood',u,0,line(u)+.019,.038,.066,.131)
            else:
                kind='flag'
                m=('Red','Canvas','Gold','Jade','Ivory','Roof','Wine')[j%7]
                trim='Canvas' if j%4!=1 else 'Ivory'
                height=width*rng.uniform(.927,1.579)
                nu,nv=4,4
            seed=rng.uniform(0,tau)
            for k in range(nv+1):
                v=k/nv
                for i in range(nu+1):
                    u=i/nu-.5
                    size=1.
                    if kind=='flag':
                        size=1.-.965*v
                    elif kind=='shirt':
                        size=(1. if k==1 else .93 if k==2 else .63)
                    elif kind=='apron':
                        size=.921+.13*sin(v*2.984)
                    tx=x+width*u*size
                    wave=sin(10.961*u+2.428*v+seed)
                    ty=(.034+.077*v)*wave*v-.105*v*v
                    tz=line(tx)-height*v+.061*v*wave+.011
                    tx+=v*v*.13*cos(phi)
                    ty-=v*v*.13*sin(phi)
                    p=g.points([(tx,ty,tz)])
                    if i and k:
                        shade=trim if (kind in ('apron','towel') and k==nv-1) or (kind=='flag' and k==1) else m
                        g.face(shade,p-(nu+2),p-1,p,p-(nu+1))


def standard(g,x,y,z,s,height):
    g.turn('Bronze',x,y,[(.141,z+.677),(.139,z+1.22),(.09,z+1.319),
                         (.063,z+height-.097),(.157,z+height+.022),(.111,z+height+.221)],9)
    g.turn('Gold',x,y,[(.083,z+height+.127),(.194,z+height+.284),(.036,z+height+.667)],8)
    for h,r in ((1.312,.101),(height-.709,.094),(height-.106,.154)):
        g.band('Gold',x,y,r,z+h,.041,.1,8)
    # Split swallowtail banner on a brass crossarm.
    with at(g,x,y,z+height-.81):
        g.beam('Gold',(-s*1.083,0,0),(s*.236,0,0),.037,8)
        for k in range(12):
            v=k/11
            for j in range(11):
                u=j/10
                dx=-(.139+u*.871)*s
                dy=.075*sin(u*10-v*3.176)+.176*v*v
                dz=-v*1.772+(.334-.701*abs(.5-u))*v**4
                p=g.points([(dx,dy,dz)])
                if j and k:
                    m='Wine' if k in (1,11) else 'Red'
                    if j in (1,10) or k in (2,10) or 2.173<=abs(j-5.5)+abs(k-6)<=3.023:
                        m='Canvas'
                    if j in (5,6) and k==6:
                        m='Ivory'
                    g.face(m,p-12,p-11,p,p-1)
        for j in range(5):
            dx=-(.165+.205*j)*s
            g.box('Gold',dx,0,-.063,.054,.112,.196,0,.016)
        lamp(g,.02*s,-.251,-1.053,False,.731,None,-.064)
        g.beam('Gold',(0,0,-.067),(0,-.295,-.067),.041,6)


def festival(g,rng):
    for s in (-1,1):
        anchors=[]
        for j,(y,h) in enumerate(((-16.14,7.084),(-5.786,5.743),(4.837,5.628),
                                  (15.726,5.421),(27.624,5.8))):
            z=level(y)
            x=5.052*s
            standard(g,x,y,z,s,h)
            apex=(x,y,z+h)
            anchors.append(apex)
            bunting(g,rng,apex,(13.146*s,y+(-1.68 if j%2 else 1.837),z+5.68),.622,j in (0,1,2,4))
            if j in (2,4):
                bunting(g,rng,apex,(14.296*s,y-2.887,z+8.352),.947)
        for i in (0,1,2,3):
            bunting(g,rng,anchors[i],anchors[i+1],1.027)
        for i in (0,1,3):
            a=anchors[i]
            lamp(g,a[0],a[1],level(a[1])+1.992,False,.839,1.12)
    # Corner festoons creep into the top edge of the establishing view.
    bunting(g,rng,(-5.052,-16.14,7.084),(5.052,-16.14,7.084),.578)
    bunting(g,rng,(-13.128,-27.71,6.801),(13.147,-27.822,6.799),1.47)


def guild_sign(g,s,y,z,icon,shade):
    """Painted trade signs with a rim of gilding, readable from either end of the street."""
    with at(g,s*9.122,y,z+2.736):
        if icon=='book':
            offset=3.833
            g.turn('Stone',s*offset,0,[(.147,-2.752),(.124,-2.623),(.096,.642)],8)
        else:
            offset=1.841
            g.turn('Wood',s*offset,0,[(.063,-2.747),(.071,.622)],7)
        g.beam('Brass',(-s*.614,0,.621),(offset*s,0,.621),.051,6)
        g.beam('Brass',(s*.547,0,.621),(offset*s,0,-.42),.032,5)
        for j in (-1,1):
            g.beam('Iron',(j*.235,0,.643),(j*.235,0,.134),.022,5)
            g.turn('Gold',j*.235,0,[(.061,.587),(.081,.698),(.019,.757)],7)
        with at(g,0,0,0,0,True):
            g.turn('Wood',0,0,[(.394,-.064),(.471,-.032),(.482,.028),(.398,.064)],16)
        for j in (-1,1):
            with at(g,0,j*.047,0,0 if j<0 else pi,True):
                g.turn(shade,0,0,[(.423,.01),(.418,.023)],16)
                g.band('Gold',0,0,.425,.016,.018,.021,16)
                if icon=='book':
                    for k in (-1,1):
                        g.box('Gold',k*.147,0,.031,.236,.28,.015,.196*k)
                        for i in range(3):
                            g.box(shade,.144*k,(i-1)*.059,.041,.171,.013,.01,.196*k)
                    g.box('Gold',0,-.081,.031,.019,.294,.022)
                elif icon=='gear':
                    for i in range(10):
                        a=tau*i/10
                        g.box('Gold',.231*cos(a),.231*sin(a),.034,.119,.069,.013,a)
                    g.band('Gold',0,0,.232,.031,.051,.017,12)
                    g.turn('Gold',0,0,[(.063,.031),(.056,.052)],8)
                    for i in range(2):
                        g.box('Gold',0,0,.036,.369,.037,.01,i*pi/2)
                elif icon=='dye':
                    for k in (-1,1):
                        g.band('Gold',k*.136,-.172,.089,.021,.025,.029,12)
                        g.beam('Gold',(k*.093,-.122,.037),(-k*.214,.261,.037),.022,6)
                    g.turn('Ivory',0,0,[(.039,.051),(.034,.068)],6)
                elif icon=='seal':
                    for i in range(5):
                        a=tau*i/5
                        g.box('Gold',.142*cos(a),.142*sin(a)+.014,.037,.204,.083,.012,a)
                    g.band('Gold',0,0,.276,.021,.032,.019,14)
                    g.turn('Gold',0,0,[(.082,.032),(.063,.059)],8)


def trading_day(g,rng):
    guild_sign(g,-1,-4.693,0,'gear','Cobalt')
    guild_sign(g,1,-12.42,0,'dye','Roof')
    guild_sign(g,-1,-8.779,0,'book','Wine')
    guild_sign(g,-1,24.237,RISE,'seal','Wine')
    for s in (-1,1):
        # Loose petals accumulate in the joints in the paving, particularly
        # in the lee of the low railings. Each has a folded tip.
        for y in (-17.04,-14.113,-7.237,-4.236,3.59,17.09,26.611,27.263):
            for j in range(71):
                x=s*(5.308+min(3.75,rng.expovariate(1.86)))
                v=y+rng.uniform(-1.23,1.233)
                h=level(v)+.022
                a=tau*rng.random()
                r=rng.uniform(.017,.073)
                dx,dy=r*cos(a),r*sin(a)
                g.quad(rng.choice(('Wine','Red','Lime','Porphyry','Canvas','Red')),
                       (x-dx,y-dy,h), (x+dy*.57,y-dx*.57,h+.001),
                       (x+dx,y+dy,h+r*.282),(x-dy*.57,y+dx*.57,h+.003))
        # The ledger is approached under two pinboards full of old port notices.
        with at(g,-12.962,-7+1.223*s,4.092,pi/2,True):
            g.box('Wood',0,0,-.099,2.356,.772,.203,0,.028)
            for j in (-1,1):
                g.box('Brass',0,j*.356,.006,2.37,.071,.061)
                g.box('Bronze',j*.901,.41,-.083,.119,.444,.111)
            for j in range(7):
                u=.309*(j-3)+rng.uniform(-.048,.048)
                z=j*.008+.008
                with at(g,u,rng.uniform(-.08,.08),z,rng.uniform(-.32,.32)):
                    g.box('Ivory' if j%2 else 'Salt',0,0,0,.249,.372,.005)
                    g.turn('Bronze',0,.139,[(.024,.003),(.018,.014)],6)
                    for k in range(5):
                        g.box('Ash',0,.091-k*.036,.004,.179-.023*(k%3),.008,.002)
                    g.turn('Red',.066,-.11,[(.034,.003),(.03,.012)],7)


def build(g):
    rng=Random(417)
    canal(g,rng)
    jetty(g,-1,-9.5,-2.61)
    jetty(g,1,11.73,-2.42)
    skiff(g,.921,-10.1,-5.029,.144)
    skiff(g,-.847,10.1,-5.099,-.181)
    city(g,rng)
    flagship(g)
    market(g,rng)
    stations(g,rng)
    gardens(g,rng)
    festival(g,rng)
    trading_day(g,rng)
    g.finish('Quay',ORIGIN)
    coach(g)
