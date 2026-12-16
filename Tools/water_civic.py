"""Two open waterfront sites. All geometry and footprints are local metres.

Plots share a public cross street. Arch ribs and the observatory roof sail
over it. Furniture is measured as each assembly is made, before the caller
applies the site's world transform.
"""
from contextlib import contextmanager
from math import pi, tau, cos, sin
from random import Random
from houses import cupola
from undercroft import arc, at, tube
from ward_fronts import cut

SIDES=(-1,1)


class Plot:
    def __init__(self,g,words):
        self.g=g
        self.words=words
        self.walls=[]

    @contextmanager
    def solid(self):
        """Take an XY footprint of just one wall, furnishing or pier."""
        k=len(self.g.v)
        yield
        pts=[p for p in self.g.v[k:] if p[2]<2.45]
        x,y,_=zip(*pts)
        box=[min(x),min(y),max(x),max(y)]
        assert box[2]<=-2.4 or box[0]>=2.4,box
        assert box[3]<=-2.4 or box[1]>=2.4,box
        self.walls.append([float(a) for a in box])

    def sign(self,x,y,z,text,w,h,yaw=0,field='Cobalt',trim='Brass'):
        with at(self.g,x,y,z,yaw):
            b=self.g.box
            b(trim,0,0,0,w,.166,h,0,.028)
            b(field,0,-.088,0,w-.104,.065,h-.108)
            for s in SIDES:
                b(trim,s*(w/2-.148),-.124,0,.093,.051,.093,pi/4)
                b(trim,0,-.122,s*(h*.5-.117),w-.434,.022,.022)
            self.words(text,0,-.137,.002,0,w-.568,h-.283)

    def pier(self,x,y,h,iron=False):
        g=self.g
        stone='Iron' if iron else 'Marble'
        with self.solid(),at(g,x,y):
            for z,m,w,d in ((.013,'Basalt',.998,.272),(.285,'Bronze',.886,.093),
                            (.379,stone,.786,.464),(.846,'Brass',.817,.073),
                            (h-.63,stone,.775,.44),(h-.185,'Iron',1.112,.207)):
                g.box(m,0,0,z+d*.5,w,w,d,0,.024)
            g.turn(stone,0,0,[(.352,.876),(.331,1.102),(.258,h-.676),(.383,h-.521)],12)
            for j in range(8):
                a=j*pi/4
                g.beam('Bronze' if iron else 'Ivory',(.334*cos(a),.334*sin(a),.918),
                       (.277*cos(a),.277*sin(a),h-.542),.041,5)
            for z,r in ((1.08,.368),(h-.754,.311),(h-.426,.416)):
                g.turn('Gold',0,0,[(r,z),(r+.023,z+.054),(r-.028,z+.116)],10)
            for s in SIDES:
                for t in SIDES:
                    g.box('Brass',.369*s,.369*t,h-.402,.197,.197,.184,pi/4)

    def bench(self,x,y,length,yaw=0,colour='Wood'):
        b=self.g.box
        with self.solid(),at(self.g,x,y,0,yaw):
            for j in range(4):
                b(colour,0,-.193+j*.129,.452,length,.115,.07,0,.012)
            for j in range(3):
                b(colour,0,.218,.637+j*.163,length,.077,.148,0,.014)
            for s in SIDES:
                u=s*(length*.5-.151)
                b('Iron',u,.243,.553,.102,.09,1.089)
                b('Brass',u,-.007,.7,.098,.508,.068)
                b('Iron',u,-.17,.366,.071,.084,.712)
                b('Iron',u,.009,.382,.12,.539,.08)
                b('Iron',u,.036,.057,.174,.553,.106,0,.014)
                for j in range(3):
                    b('Brass',u,.178,.638+j*.163,.059,.045,.059,pi/4)

    def pendant(self,x,y,z,length,mat='Window'):
        """A suspended opaline lantern capped by a ribbed flared hood."""
        g=self.g
        with at(g,x,y,z-length):
            g.beam('Iron',(0,0,.49),(0,0,length),.031,6)
            g.turn(mat,0,0,[(.096,-.438),(.27,-.201),(.268,.282),(.181,.383)],8)
            g.turn('Brass',0,0,[(.358,.264),(.361,.335),(.138,.478),(.071,.574)],8)
            g.turn('Bronze',0,0,[(.047,-.566),(.181,-.387),(.196,-.312)],8)
            for j in range(4):
                a=j*pi/2
                g.beam('Iron',(.173*cos(a),.173*sin(a),-.357),
                        (.312*cos(a),.312*sin(a),.298),.023,5)

    def sill(self,x,y,z,w,yaw,tint='Window'):
        """Recessed bank of lights with a radial fan above the crossbar."""
        g=self.g
        with at(g,x,y,z,yaw):
            g.box('Black',0,0,1.276,w,.136,2.552)
            for j in range(4):
                u=w*((j+.5)*.25-.5)
                for k in range(3):
                    g.box(tint if (2*j+k)%4==1 else 'Cobalt',u,-.073,.477+.793*k,w*.25-.047,.068,.693)
                g.box('Brass',u+w*.125,-.107,1.257,.033,.064,2.52)
            for j in range(3):g.box('Bronze',0,-.137,.09+j*.793,w+.04,.044,.073)
            for s in SIDES:g.box('Ivory',s*(w*.5+.077),-.053,1.246,.171,.31,2.61)
            g.box('Marble',0,-.082,.014,w+.422,.46,.137)
            arc(g,'Ivory',w*.497,w*.551,2.501,.73,.122,-.074,14)
            for j in range(10):
                a,c=pi*j/10,pi*(j+1)/10
                def ray(u):
                    return (w*.499*cos(u),-.086,2.501+.363*w*sin(u))
                g.quad('Jade' if j%2 else 'Black',(0,-.086,2.501),ray(a),ray(c))
                g.beam('Brass',(0,-.086,2.501),ray(a),.031,5)


def ribs(g,x,y,z,rise,radius,depth,field,metal):
    """Cast arch with alternating voussoirs and a dropped keystone."""
    with at(g,x,y,z):
        a=rise/radius
        arc(g,'Iron',radius-.097,radius+.24,0,a,depth,0,22)
        for k in range(15):
            lo=(k+.034)*pi/15
            hi=(k+.966)*pi/15
            arc(g,field if k%2 else metal,radius-(.168 if k==7 else .012),
                radius+(.369 if k==7 else .193),0,a,depth+.084,0,2,lo,hi)
        arc(g,metal,radius-.124,radius-.052,0,a,depth+.045,0,22)


def tiled(g,x,y,w,d,tint='Marble'):
    """Inset tiled mat with a thin, double metal border."""
    with at(g,x,y):
        g.box('Slate',0,0,.008,w,d,.016)
        u,v=w/12,d/7
        for j in range(12):
            for k in range(7):
                g.box(tint if (k+j)%3 else 'Lichen',(j-5.5)*u,(k-3)*v,.014,u-.022,v-.021,.018)
        for a in (.123,.241):
            for s in SIDES:
                g.box('Brass',s*(w*.5-a),0,.027,.041,d-2*a,.016)
                g.box('Brass',0,s*(d*.5-a),.027,w-2*a,.041,.015)


def dome(g,x,y,z,r,glass):
    """An open lattice over the drum, with a raised lantern and vane."""
    with at(g,x,y,z):
        g.turn('Basalt',0,0,[(r+.166,0),(r+.097,.221),(.864*r,.401),(.865*r,1.337)],24)
        for j in range(16):
            with at(g,yaw=j*tau/16):
                g.box(glass,0,-.856*r,.899,r*.248,.097,.746)
                g.box('Brass',0,-.934*r,.931,.049,.14,.827)
                g.box('Marble',r*.153,-.871*r,.893,.168,.197,1.029)
        g.turn('Gold',0,0,[(.88*r,1.267),(.946*r,1.397),(.964*r,1.527)],24)
        profile=[(.928*r*cos(k*pi/16),1.516+1.22*r*sin(k*pi/16)) for k in range(8)]
        g.turn('Roof',0,0,profile,32)
        for j in range(16):
            a=tau*j/16
            tube(g,'Brass',[(w*cos(a),w*sin(a),h+.025) for w,h in profile],.058,6)
        cap=1.514+1.192*r
        cupola(g,0,0,cap,.251*r,2.132,'Bronze')
        g.turn('Gold',0,0,[(.126,cap+1.861),(.041,cap+3.026)],9)
        g.box('Wine',.512,0,cap+2.683,.973,.075,.433)
        g.box('Ivory',.422,0,cap+2.683,.092,.089,.445)

def archive(p,side):
    """Three bays of public records opposite three bays of council benches."""
    g=p.g
    b,r=g.box,g.beam
    x=10*side
    tiled(g,x,7.32,14.7,8.36,'Ash' if side<0 else 'Marble')
    with p.solid():
        b('Porphyry',x,11.329,3.49,14.471,.472,6.98)
        for j in range(4):p.sill(x+(j-1.5)*3.421,11.041,1.17,2.609,0)
        for z in (.386,1.113,5.193):
            b('Marble',x,11.068,z,14.437,.272,.13)
        for j in range(18):
            b('Wood',x+(j-8.5)*.789,11.035,.711,.686,.165,.981)
    with p.solid():
        wall=side*17.027
        b('Stone',wall,7.511,3.497,.425,7.712,6.994)
        for j in (-1,1):
            p.sill(wall-.241*side,7.531+j*1.79,1.196,2.502,-side*pi/2)
            p.sill(wall+.232*side,7.531+j*1.79,1.196,2.502,side*pi/2)
    for j in range(4):
        u=x+(j-1.5)*4.57
        p.pier(u,3.526,6.106)
        b('Wood',u,7.316,5.823,.204,7.92,.391)
        r('Bronze',(u,3.493,4.517),(u,5.367,5.81),.104,7)
    p.pier(side*3.145,10.978,6.106)
    for j in range(3):
        u=x+(j-1)*4.57
        ribs(g,u,3.514,3.661,1.913,2.283,.178,'Marble','Bronze')
        p.pendant(u,6.069,6.12,1.562)
        for k in range(4):
            b('Cobalt',u+(k-1.5)*1.069,7.392,6.018,.962,7.812,.037)
        b('Wood',u,3.53,5.824,4.573,.679,.481)
        for t in range(8):
            b('Gold',u+(t-3.5)*.536,3.137,5.904,.188,.244,.246)
    for j in range(3):
        b(('Slate','Marble','Brass')[j],x,7.301,6.166+j*.209,14.657+j*.208,8.477+j*.166,.225)
    p.sign(x,2.751,6.08,'PUBLIC RECORDS' if side<0 else 'COUNCIL CHAMBER',7.971,.931)
    # A tall roof of folded copper, including the two hip ends.
    for s in SIDES:
        a=(x-7.376,7.312+s*4.36,6.722)
        c=(x+7.376,a[1],6.722)
        d=(x+5.186,7.312,8.763)
        e=(x-5.186,7.312,8.763)
        g.quad('Roof',*[a,c,d,e][::-s])
        g.quad('Jade',*[(x+s*7.376,2.952,6.722),(x+s*7.376,11.672,6.722),
                         (x+s*5.186,7.312,8.763)][::s])
        for j in range(15):
            u=j/7-1
            r('Brass',(x+u*7.372,a[1],6.741),(x+u*5.182,7.312,8.788),.048,5)
    b('Gold',x,7.312,8.771,10.504,.136,.168)
    for s in SIDES:
        cupola(g,x+s*4.29,7.321,8.419,.705,2.937,'Bronze')
    # The archive contains closed pigeonholes and brass drawer pulls.
    if side<0:
        for j in range(3):
            u=x+(j-1)*4.61
            with p.solid():
                b('Wood',u,10.412,1.376,4.21,.643,2.711)
                b('Brass',u,10.411,2.753,4.26,.71,.101)
                for k in range(6):
                    for h in range(5):
                        a=u+(k-2.5)*.658
                        z=.431+h*.463
                        b('Black' if (k+h+j)%3 else 'Cobalt',a,10.074,z,.61,.067,.407)
                        b('Ivory',a,10.024,z+.048,.229,.042,.078)
                        b('Bronze',a,9.984,z-.083,.145,.114,.062)
                p.sign(u,10.038,2.988,('LAND','WATER','TRANSIT')[j],1.981,.51)
            with p.solid():
                b('Wood',u,7.858,.578,3.7,.952,1.12)
                b('Marble',u,7.858,1.176,3.916,1.092,.114,0,.02)
                for k in range(5):
                    b('Porphyry',u+(k-2)*.692,7.364,.581,.591,.063,.719)
                    b('Brass',u+(k-2)*.692,7.315,.586,.244,.064,.212,.786)
                for k in range(6):
                    b(('Ivory','Canvas','Marble')[k%3],u+.819,7.754,1.262+k*.061,
                      .494,.537,.061,.174*sin(2.339*k))
                g.turn('Bronze',u-.89,7.84,[(.138,1.237),(.064,1.29),(.023,1.618),(.17,1.671)],9)
                g.turn('Window',u-.89,7.84,[(.149,1.644),(.129,1.794),(.038,1.847)],9)
            p.bench(u,5.219,2.23,pi)
    else:
        for j in (-1,0,1):
            p.bench(x+4.423*j,5.204,2.883,pi,'Wine')
            p.bench(x+4.423*j,6.892,2.883,pi,'Wine')
        with p.solid():
            b('Basalt',x,9.647,.506,10.813,1.213,1.012)
            b('Wood',x,9.642,1.064,11.065,1.39,.132,0,.046)
            for j in range(7):
                u=x+(j-3)*1.495
                b('Jade',u,9.01,.527,1.297,.093,.861)
                with at(g,u,8.937,.511,0,True):
                    g.band('Gold',0,0,.276,0,.043,.06,13)
                    b('Ivory',0,0,.029,.174,.174,.078,pi/4)
                b('Wine',u,10.051,1.408,.87,.113,1.256,0,.029)
                b('Brass',u,10.046,2.054,.963,.164,.096)
                b('Marble',u,9.608,1.156,.509,.409,.035,.114*j)
                b('Gold',u,9.293,1.254,.659,.187,.241)


def monument(p):
    """The rain engine, a gilded drop held up between two curling bronze fins."""
    g=p.g
    x,y=9.89,-7.016
    with p.solid(),at(g,x,y):
        for j,m in enumerate(('Basalt','Marble','Bronze','Cobalt')):
            a=5.263-.487*j
            g.box(m,0,0,.177+j*.317,a,a,.333,0,.049)
        for s in SIDES:p.sign(0,1.928*s,1.059,'THE LAST RAIN',3.336,.596,pi if s>0 else 0)
        g.turn('Jade',0,0,[(1.972,1.221),(1.617,1.509),(1.492,1.713),(.891,2.043)],19)
        g.band('Gold',0,0,1.735,1.509,.307,.087,24)
        g.turn('Brass',0,0,[(.783,1.934),(.297,2.578),(.221,3.593)],13)
        g.turn('Opal',0,0,[(.069,3.357),(.623,3.551),(.901,3.957),(.964,4.472),
                           (.767,5.037),(.444,5.587),(.025,6.683)],16)
        with at(g,0,0,4.848,0,True):
            for w,m in ((2.342,'Bronze'),(2.646,'Brass'),(2.853,'Gold')):
                g.band(m,0,0,w,-.164,.094,.328,48)
            for j in range(48):
                a=tau*j/48
                g.box('Gold',2.542*cos(a),2.542*sin(a),0,.548,.059,.196,a)
                if j%4==0:g.box('Ivory',2.913*cos(a),2.913*sin(a),0,.245,.243,.19,a+.784)
        # Each fin is a fan of metal feathers with convex folded faces.
        for side in SIDES:
            for j in range(12):
                f=j/11
                a=(side*(.242+1.43*f),-.427-.108*f,1.759)
                b=(side*(2.242+2.848*f),-1.054+.473*f,6.791-3.172*f)
                v=(side*(1.067+2.73*f),-.69,3.733-1.316*f)
                u=(v[0]+side*.356,v[1]+.206,v[2]+.177)
                c=(v[0]-.067*side,v[1]-.183,v[2]+.283)
                for j0,j1 in ((a,v),(v,b),(b,u),(u,a)):
                    g.quad('Bronze' if j%2 else 'Brass',*[j0,j1,c][::side])
                    g.quad('Roof',*[j0,j1,c][::-side])
                tube(g,'Gold',[a,c,b],.043,5)
    for s in SIDES:
        p.bench(x+s*5.992,y,3.316,s*pi/2)
        p.bench(x+s*1.566,-3.168,2.797,0)


def hall(p):
    g=p.g
    for s in SIDES:archive(p,s)
    # The cupola rises above a covered walk, with no floor across its span.
    for y in (3.531,10.927):
        ribs(g,0,y,4.414,2.23,3.148,.314,'Marble','Gold')
        g.box('Stone',0,y,6.893,6.41,.583,.654)
        p.sign(0,y+(.417 if y>5 else -.417),6.953,'CITY HALL',5.923,1.063,pi if y>5 else 0)
    for s in SIDES:
        with at(g,s*3.135,7.253,0,pi/2):
            ribs(g,0,0,4.732,1.747,3.728,.208,'Iron','Bronze')
        for y in (3.535,10.932):
            g.box('Marble',s*3.145,y,6.617,.956,.932,1.405)
    g.box('Iron',0,7.26,7.275,7.378,8.614,.273)
    g.box('Brass',0,7.26,7.417,7.661,8.747,.119)
    dome(g,0,7.26,7.441,3.497,'Window')
    p.pendant(0,7.26,7.247,2.388)
    monument(p)
    # South-west petitions cloister, open from three directions.
    tiled(g,-10,-7.284,14.424,8.265,'Slate')
    for j in range(4):
        x=-16.297+j*4.193
        for y in (-10.685,-3.686):p.pier(x,y,4.397,True)
        if j==3:continue
        u=x+2.0965
        ribs(g,u,-3.677,2.981,1.132,2.097,.141,'Bronze','Iron')
        p.pendant(u,-6.621,4.49,1.121,'Opal')
        p.bench(u,-6.77,2.991)
        with p.solid():
            g.box('Wood',u,-10.249,1.157,3.183,.414,2.314)
            g.box('Cobalt',u,-9.986,1.354,2.986,.129,1.691)
            p.sign(u,-9.87,2.43,('HEARINGS','TIDES','NOTICES')[j],3.19,.596,pi)
            for k in range(6):
                v=u+(k-2.5)*.462
                g.box('Ivory' if k%2 else 'Canvas',v,-9.906,1.448,.397,.041,1.029)
                for t in range(6):g.box('Wood',v,-9.867,1.719-.103*t,.231+.047*sin(t),.037,.029)
    for j in range(17):
        x=-16.827+j*.817
        g.box('Roof' if j%4 else 'Jade',x,-7.197,4.54,.828,8.033,.167)
        g.box('Brass',x+.408,-7.197,4.643,.061,8.062,.067)
    for y in (-11.21,-3.21):
        g.box('Wood',-10.289,y,4.394,13.872,.188,.469)
    p.sign(-10.287,-3.021,4.311,'PUBLIC NOTICES',6.375,.827,pi)

def shoal(g,body,fin,x,y,z,size,yaw=0):
    """A laterally flattened reef fish. The long axis faces local +X."""
    with at(g,x,y,z,yaw):
        k=len(g.v)
        n=8
        for j,(u,r,h,off) in enumerate(((-.596,.041,.071,.006),(-.452,.086,.116,-.021),
            (-.14,.156,.266,.035),(.127,.178,.292,.01),(.321,.139,.251,.001),
            (.486,.093,.129,-.029),(.572,.011,.034,-.034))):
            q=g.points((u,r*cos(tau*a/n),off+h*sin(tau*a/n)) for a in range(n))
            if j:g.strip(fin if j==4 else body,q-n,n)
            else:g.face(body,*reversed(range(q,q+n)))
        g.face(body,*range(q,q+n))
        with at(g,vertical=True):
            cut(g,fin,[(-.524,.034),(-.861,.294),(-.787,.016),(-.847,-.293),(-.526,-.056)],-.018,.04)
            cut(g,fin,[(-.39,.118),(-.299,.27),(-.421,.406),(.164,.318),(.226,.216)],-.016,.034)
            cut(g,fin,[(-.44,-.074),(-.351,-.291),(-.037,-.241),(.068,-.289),
                       (.09,-.181),(-.216,-.153)],-.014,.034)
        for s in SIDES:
            with at(g,.343,s*.122,.077,pi if s>0 else 0,True):
                g.turn('Ivory',0,0,[(.072,-.008),(.061,.032)],7)
                g.turn('Black',0,0,[(.043,.029),(.036,.051)],7)
            a=(.12,s*.169,-.018)
            b=(-.336,s*.315,-.182)
            c=(-.142,s*.217,.053)
            g.quad(fin,a,b,c)
            g.quad(fin,b,a,c)
        g.v[k:]=[(a*size,b*size,c*size) for a,b,c in g.v[k:]]


def reef(g,x,y,z,scale,hue):
    """Ribbon kelp and irregular split coral, held clear of the fish track."""
    with at(g,x,y,z):
        g.turn('Lichen',0,0,[(.297*scale,0),(.267*scale,.117*scale),(.146*scale,.198*scale)],7)
        for j in range(5):
            a=2.399*j
            h=scale*(.433+.213*cos(j*1.316))
            points=[]
            for k in range(5):
                t=k/4
                x0=scale*(.121+.063*sin(j+t*4.7))+.131*t
                c,d=x0*cos(a),x0*sin(a)
                p=(c,d,t*h+.052)
                points.append(p)
                if not k:continue
                u=scale*(.009+.036*sin(t*pi))
                if k==1:v=u
                f0,f1=(v*sin(a),v*cos(a),0),(u*sin(a),u*cos(a),0)
                v=u
                q=points[-2]
                leaf=[tuple(a+b*s for a,b in zip(pt,r)) for pt,r,s in
                      ((q,f0,-1),(q,f0,1),(p,f1,1),(p,f1,-1))]
                g.quad(hue,*leaf)
                g.quad(hue,*leaf[::-1])
        for j in range(3):
            x0=(j-1)*.086
            tip=.231+scale*.223+.1*cos(j)
            tube(g,'Bronze',[(x0,0,.101),(x0-.041,.092,tip-.116),(x0+.014,.038,tip)],.017,4)
            g.turn('Opal',x0+.014,.038,[(.036,tip-.053),(.069,tip),(.024,tip+.029)],5)


def gallery(p):
    """A double-sided aquarium, open between the ribs to show moving fish."""
    g=p.g
    b,t,r=g.box,g.turn,g.beam
    rng=Random(18012)
    x,y=-10,-6.8
    with p.solid(),at(g,x,y):
        for h,m,w,d,a in ((.176,'Slate',12.55,4.891,.341),(.393,'Brass',12.33,4.73,.129),
                (.631,'Cobalt',12.163,4.592,.391),(.884,'Jade',12.08,4.473,.117),
                (3.625,'Brass',12.184,4.573,.159),(3.821,'Cobalt',12.469,4.81,.276)):
            b(m,0,0,h,w,d,a,0,.043)
        b('Lichen',0,0,.961,11.796,4.319,.087)
        for j in range(14):
            u=(j-6.5)*.834
            for side in SIDES:
                b('Brass',u,side*2.319,.629,.742,.078,.262)
                b('Black',u,side*2.366,.629,.659,.053,.199)
                for a in (-.18,0,.18):b('Opal' if j%4==2 else 'Jade',u+a,side*2.401,.628,.056,.045,.067,.785)
                v=side*(1.775+.1*cos(j))
                reef(g,u+.154*side,v,.969,rng.uniform(.692,1.231),
                     ('Roof','Green','Jade','Lime','Porphyry')[j%5])
                if j%3==0:
                    for k in range(5):
                        h=1.372+k*.413
                        t('Mist',u+.061*sin(k*1.91),side*1.873,[(.033,h),(.057,h+.038),(.033,h+.081)],6)
        for side in SIDES:
            for j in range(6):
                u=(j-2.5)*2.343
                b('Iron',u,side*2.198,2.216,.076,.117,2.723)
                b('Brass',u,side*2.274,2.207,.043,.068,2.631)
            # Both banks of reef fish are outside the runtime swim box.
            for k in range(8):
                tint=('Canvas','Ivory','Porphyry','Jade','Gold','Cobalt','Wine','Black')[k]
                fin=('Red','Bronze','Canvas','Ivory')[k%4]
                shoal(g,tint,fin,(k-3.5)*1.252,side*1.637,2.352+.432*cos(k*2.431),.754+.302*sin(k),pi if side>0 else 0)
            b('Jade',side*5.994,0,2.227,.132,4.321,2.81)
            for k in range(3):
                with at(g,side*6.041,(k-1)*1.307,2.239,side*pi/2,True):
                    g.band('Bronze',0,0,.583,0,.13,.152,14)
                    t('Opal',0,0,[(.452,.052),(.427,.134)],14)
                    for j in range(3):b('Brass',0,0,.171,.935,.059,.029,j*pi/3)
            for z in (1.079,3.468):
                b('Opal',0,side*2.151,z,11.889,.038,.036)
            p.sign(0,side*2.482,4.037,'VEY AQUARIUM',6.916,1.035,pi if side>0 else 0)
        # Curved glazing and ribs above the saltwater race.
        for j in range(12):
            u=(j-5.5)*1.022
            with at(g,u,0,3.917,pi/2):
                arc(g,'Roof' if j%3 else 'Jade',2.433,2.504,0,.542,.501,0,12)
                arc(g,'Brass',2.396,2.568,0,.542,.051,-.5,13)
        b('Bronze',0,0,5.284,12.586,.186,.172)
    for s in SIDES:
        p.bench(x+3.067*s,-11.153,4.772,pi,'Roof')


def leviathan(g,x,y,z):
    """Broad flukes, throat pleats and swept pectoral fins, hung as a mobile."""
    with at(g,x,y,z):
        n=16
        profile=[(-5.71,.131,.273,.723),(-5.23,.243,.232,.641),(-4.19,.426,.374,.253),
                 (-2.916,.628,.661,.08),(-1.056,.946,.977,0),(.921,1.183,1.108,.032),
                 (2.474,1.14,1.028,.028),(3.886,.873,.706,-.062),(4.991,.493,.346,-.084),
                 (5.339,.056,.162,-.057)]
        for j,(u,d,h,v) in enumerate(profile):
            q=g.points((u,d*cos(tau*k/n),v+h*sin(tau*k/n)) for k in range(n))
            if j:
                for k in range(n):
                    a=q+k
                    c=q+(k+1)%n
                    m='Cobalt' if k<8 else 'Jade' if k in (8,15) else 'Ivory'
                    g.face(m,a-n,c-n,c,a)
            else:g.face('Cobalt',*reversed(range(q,q+n)))
        g.face('Cobalt',*range(q,q+n))
        for side in SIDES:
            # Sculpted flukes with a brass-traced trailing edge.
            for pts,m in [([(-5.584,0,.758),(-5.006,side*.711,.802),(-4.626,side*1.474,.844),
                    (-4.697,side*2.454,1.341),(-5.375,side*1.667,.769),(-6.204,side*.541,.679)],'Roof'),
                    ([(1.372,side*1.047,-.208),(.913,side*1.519,-.381),(-.183,side*2.363,-.623),
                    (-2.652,side*2.951,-1.214),(-1.337,side*1.671,-.721),(.403,side*.82,-.348)],'Cobalt')]:
                centre=tuple(sum(p[k] for p in pts)/len(pts) for k in range(3))
                for a,b in zip(pts,pts[1:]+pts[:1]):
                    g.quad(m,*[a,b,(centre[0],centre[1],centre[2]+.207)][::side])
                    g.quad('Marble',*[b,a,(centre[0],centre[1],centre[2]-.179)][::side])
                tube(g,'Gold',pts+[pts[0]],.031,5)
            with at(g,3.282,side*.967,-.107,pi if side>0 else 0,True):
                g.turn('Brass',0,0,[(.164,-.051),(.153,.097)],12)
                g.turn('Black',0,0,[(.113,.097),(.096,.146)],11)
                g.turn('Opal',.027,.034,[(.041,.143),(.036,.158)],7)
            for k in range(4):
                a=side*(k+.45)*.264
                tube(g,'Bronze',[(u,d*sin(a),v-(h+.047)*cos(a)) for u,d,h,v in profile[4:]],.025,5)
            tube(g,'Black',[(3.468,side*.947,-.206),(3.891,side*.881,-.149),
                         (4.996,side*.515,-.043),(5.364,0,-.001)],.053,6)
        with at(g,vertical=True):
            cut(g,'Roof',[(-3.891,.584),(-3.297,.817),(-3.055,1.336),(-2.44,1.013),
                          (-1.708,.734),(-2.421,.538)],-.074,.148)


def tidal_lab(p):
    """Pelagic hall with a hanging cetacean and benthic specimen tables."""
    g=p.g
    b,r=g.box,g.beam
    tiled(g,-10,7.316,14.467,8.672,'Slate')
    for s in SIDES:
        for t in SIDES:p.pier(-10+s*6.386,7.267+t*3.768,6.337,True)
        with at(g,-10+s*6.379,7.267,0,pi/2):
            ribs(g,0,0,3.972,2.221,3.769,.156,'Jade','Brass')
        y=7.267+s*3.795
        b('Iron',-10,y,6.254,13.849,.692,.523)
        p.sign(-10,y+.402*s,6.174,'DEEP WATER GALLERY',8.463,.874,pi if s>0 else 0)
        for t in SIDES:
            x=-10+t*4.377
            r('Bronze',(x,y,6.038),(x+t*1.925,y,4.117),.089,7)
    for j in range(9):
        u=-10+(j-4)*1.518
        with at(g,u,7.267,6.406,pi/2):
            arc(g,'Roof' if j%2==0 else 'Cobalt',4.146,4.243,0,.612,.758,0,16)
            arc(g,'Gold',4.094,4.307,0,.612,.068,0,16)
            g.box('Iron',0,0,.103,8.261,.106,.186)
    leviathan(g,-10,7.267,4.378)
    for u in (-3.036,1.518,3.036):
        for s in SIDES:r('Brass',(u-10,7.267+s*.283,4.38),(u-10,7.267+s*.112,6.52),.021,5)
    for j in range(3):
        x=-10+(j-1)*4.263
        with p.solid(),at(g,x,9.804):
            b('Iron',0,0,.53,2.891,1.499,1.02,0,.052)
            b('Brass',0,0,1.087,3.051,1.643,.138)
            b('Jade',0,0,1.193,2.963,1.54,.085)
            p.sign(0,-.824,.636,('KELP','MOON SHELL','LANTERNFISH')[j],2.79,.554)
            if j==0:
                for k in range(7):
                    reef(g,(k-3)*.388,.167*sin(k*3),1.239,1.251+.329*(k%2),'Lime' if k%3 else 'Jade')
            if j==1:
                for k in range(28):
                    a=k*.35
                    scale=.065+.033*k
                    u=.869*scale*cos(a)
                    z=2.159+.89*scale*sin(a)
                    with at(g,u,0,z,0,True):
                        g.turn('Ivory' if k%3 else 'Canvas',0,0,[(scale*.411,-scale*.36),
                               (scale*.441,0),(scale*.411,scale*.36)],8)
                for k in range(6):
                    tube(g,'Porphyry',[(-.719,-.111,1.92),(-.867,-.221,1.742),
                        (-1.021,-.042+.066*k,1.459),(-1.318,-.164+.091*k,1.241)],.043,5)
                b('Bronze',0,.236,1.629,.148,.177,.932)
            if j==2:
                shoal(g,'Cobalt','Canvas',0,0,2.053,1.663)
                tube(g,'Bronze',[(.263,0,2.462),(.367,0,2.868),(.954,0,2.914),
                                   (1.239,0,2.611)],.026,6)
                g.turn('Opal',1.239,0,[(.069,2.32),(.144,2.415),(.063,2.618)],10)
                b('Bronze',0,0,1.457,.112,.138,.463)

def induction(p):
    """The physical institute. The entire test bench can be walked around."""
    g=p.g
    b,r,t=g.box,g.beam,g.turn
    tiled(g,10,7.275,14.443,8.714,'Ash')
    for j in range(4):
        u=3.218+j*4.496
        for v in (3.492,10.958):
            p.pier(u,v,6.818,True)
        for v in (3.448,10.964):
            if j<3:ribs(g,u+2.248,v,4.227,1.08,2.25,.162,'Roof','Gold')
            for s in SIDES:r('Brass',(u,v,5.418),(u+s*.865,v,6.738),.079,6)
        if j==3:continue
        with at(g,u+2.248,7.235):
            # Northlight roof with a ribbed copper slope and vertical clerestory.
            for k in range(8):
                y=k*.998-3.99
                g.quad('Roof',(-2.248,y,6.829),(2.248,y,8.681),(2.248,y+.998,8.681),(-2.248,y+.998,6.829))
                g.quad('Cobalt',(-2.248,y+.998,6.791),(2.248,y+.998,8.649),(2.248,y,8.649),(-2.248,y,6.791))
                b('Jade' if k%3 else 'Opal',2.246,y+.5,7.728,.09,.965,1.879)
                r('Bronze',(-2.248,y,6.853),(2.248,y,8.724),.054,6)
                b('Brass',2.246,y,7.738,.114,.059,1.971)
            for s in SIDES:
                y=s*3.99
                g.quad('Iron',*[(-2.248,y,6.823),(2.248,y,6.823),(2.248,y,8.677)][::-s])
                for k in range(5):
                    u=-.516+.545*k
                    b('Opal',u,y+s*.056,6.951+.113*k,.374,.056,.294+.226*k)
                b('Bronze',0,y,6.681,4.498,.268,.241)
            b('Iron',0,0,6.628,.126,8.087,.202)
            p.pendant(0,-.967,6.662,1.698,'Opal')
    for side in SIDES:
        v=7.224+3.777*side
        for h,m in ((5.315,'Bronze'),(6.497,'Iron')):
            b(m,9.96,v,h,14.432,.441,.199)
        b('Cobalt',9.96,v,5.914,14.33,.32,1.027)
        p.sign(9.963,v+side*.267,5.938,'PHYSICAL INSTITUTE',9.234,1.056,pi if side>0 else 0)
        for j in range(4):
            u=9.96+(1 if j<2 else -1)*(5.349+j%2*.798)
            b('Jade',u,v,5.911,.406,.426,.406,.784)
    # Ribbon cables between coils run well above the through route.
    with p.solid(),at(g,9.976,7.96):
        b('Slate',0,0,.337,10.892,2.508,.674,0,.069)
        b('Gold',0,0,.756,10.997,2.616,.171)
        b('Iron',0,0,.947,10.921,2.552,.273)
        for j in range(12):
            u=(j-5.5)*.885
            b('Cobalt',u,-1.262,.391,.769,.087,.466)
            for k in (-1,0,1):
                b('Opal' if k==0 and j%4==0 else 'Brass',u+k*.192,-1.316,.479,.09,.06,.098)
        for s in SIDES:
            u=3.7*s
            t('Iron',u,0,[(.949,1.027),(.874,1.318),(.525,1.627),(.496,3.646)],16)
            for j in range(16):
                h=1.638+.113*j
                t('Bronze' if j%3 else 'Brass',u,0,[(.616,h),(.647,h+.031),(.628,h+.094)],13)
            for k in range(3):
                h=3.469+.172*k
                t('Ivory',u,0,[(.58,h),(.581,h+.086),(.391,h+.157)],13)
            t('Gold',u,0,[(.267,3.957),(.139,4.11),(.138,4.703)],11)
            t('Opal',u,0,[(.179,4.482),(.431,4.716),(.412,4.971),(.14,5.146)],14)
            for j in range(3):
                a=(j-1)*.33
                tube(g,('Bronze','Jade','Brass')[j],[(u,a,1.512),(u*.727,a,1.461),
                            (u*.593,a,1.887),(u*.33,a,1.817)],.081,8)
            p.sign(u,-1.382,.424,'INDUCTION' if s<0 else 'CONDENSER',2.94,.508)
        for s in SIDES:
            r('Iron',(1.276*s,.067,1.087),(0,.093,2.764),.183,7)
        with at(g,0,0,2.768,0,True):
            for w,m in ((1.697,'Bronze'),(1.5,'Gold'),(.998,'Iron')):
                g.band(m,0,0,w,-.368,.097,.859,36)
            for j in range(20):
                a=tau*j/20
                b('Jade' if j%4 else 'Opal',1.291*cos(a),1.291*sin(a),.491,.261,.142,.103,a+.37)
                if not j%2:b('Brass',.588*cos(a),.588*sin(a),.381,1.117,.139,.176,a)
            t('Cobalt',0,0,[(.548,-.647),(.465,.658)],16)
            t('Opal',0,0,[(.284,.66),(.28,.721)],16)
    # Input console built into each side of the induction stand.
    for j in range(2):
        u=8.708+j*2.518
        with p.solid(),at(g,u,6.262):
            b('Wood',0,0,.547,2.152,.634,1.071)
            b('Brass',0,0,1.127,2.232,.713,.123)
            b('Black',0,.187,1.373,2.11,.166,.568)
            for k in range(4):
                x=(k-1.5)*.492
                t('Red' if k%2 else 'Bronze',x,-.147,[(.092,1.186),(.089,1.268)],9)
                with at(g,x,.091,1.41,0,True):
                    t('Ivory',0,0,[(.166,-.02),(.156,.018)],12)
                    a=.89*j+1.016*k
                    b('Black',.058*cos(a),.058*sin(a),.023,.151,.018,.029,a)
                    g.band('Gold',0,0,.188,.003,.033,.049,14)


def telescope(p):
    """A brass transit instrument, polar cradle and circular dividing engine."""
    g=p.g
    b,r,t=g.box,g.beam,g.turn
    x,y=10.136,-6.911
    with p.solid(),at(g,x,y):
        for a,m,d in ((.198,'Slate',5.442),(.479,'Marble',5.174),(.717,'Bronze',5.291)):
            b(m,0,0,a,d,d,.331,0,.057)
        p.sign(0,2.759,.581,'THE TRANSIT',3.79,.673,pi)
        p.sign(0,-2.759,.581,'THE TRANSIT',3.79,.673)
        t('Cobalt',0,0,[(2.46,.856),(2.417,1.183),(1.773,1.386)],28)
        g.band('Gold',0,0,2.391,1.176,.178,.092,32)
        for j in range(48):
            a=tau*j/48
            b('Ivory',2.21*cos(a),2.21*sin(a),1.29,.238 if j%4 else .431,.044,.034,a)
        for s in SIDES:
            v=1.533*s
            b('Iron',0,v,2.989,.867,.413,3.482)
            for j in SIDES:
                r('Brass',(1.289*j,v,1.34),(.323*j,v,4.433),.164,8)
            with at(g,0,v,4.729,pi if s>0 else 0,True):
                t('Bronze',0,0,[(.818,-.584),(.872,.325)],18)
                t('Jade',0,0,[(.718,.294),(.713,.358)],16)
                g.band('Gold',0,0,.638,.362,.113,.063,21)
                b('Ivory',0,0,.397,.784,.104,.123,.661)
                t('Gold',0,0,[(.234,.391),(.166,.617)],12)
        # The objective is a recessed turquoise lens with a long baffled hood.
        first=len(g.v)
        t('Roof',0,0,[(.234,-3.62),(.46,-2.814),(.48,-1.761),(.857,-.421),(.843,1.582),
                    (1.096,3.406),(1.132,4.322)],24)
        for z,radius in ((-3.52,.341),(-2.71,.537),(-1.73,.57),(-.42,.951),(.814,.946),
                         (1.62,.973),(2.46,1.062),(3.418,1.221),(4.251,1.264)):
            t('Brass',0,0,[(radius,z),(radius,z+.149)],24)
        t('Cobalt',0,0,[(1.129,4.396),(1.128,4.496)],24)
        t('Opal',0,0,[(.937,4.484),(.794,4.568),(.331,4.636)],20)
        for j in range(12):
            a=j*tau/12
            r('Bronze',(.883*cos(a),.883*sin(a),.418),(1.118*cos(a),1.118*sin(a),3.526),.041,6)
        # Rotate about Y, preserving the optical axis in the plane of the street.
        a=1.024
        g.v[first:]=[(u*cos(a)+z*sin(a),v,4.729-u*sin(a)+z*cos(a)) for u,v,z in g.v[first:]]
    for s in SIDES:
        p.bench(x+s*5.344,y,4.169,s*pi/2,'Roof')
        with p.solid():
            u=x+s*5.336
            v=-3.397
            t('Iron',u,v,[(.447,.021),(.309,.648),(.264,1.108)],10)
            t('Brass',u,v,[(.39,1.077),(.488,1.184)],10)
            t('Cobalt',u,v,[(.441,1.174),(.438,1.193)],12)
            g.band('Opal',u,v,.371,1.193,.04,.047,14)
            for j in range(6):
                a=j*pi/3
                b('Gold',u+.238*cos(a),v+.238*sin(a),1.223,.214,.038,.044,a)


def tide_clock(p):
    """A suspended lunar model over the walk between the two exhibition halls."""
    g=p.g
    b,r,t=g.box,g.beam,g.turn
    for y in (3.532,10.937):
        b('Bronze',-.163,y,6.133,7.131,.271,.303)
        b('Brass',-.163,y,6.471,7.076,.213,.119)
        for j in range(10):
            x=-3.563+j*.687
            r('Iron',(x,y,6.19),(x+.348,y,6.478),.049,5)
            r('Iron',(x+.348,y,6.478),(x+.687,y,6.19),.049,5)
        for s in SIDES:
            x=-.166+s*3.4
            r('Iron',(x,y,4.293),(x-s*1.697,y,6.121),.113,7)
            tube(g,'Brass',[(x-s*.056,y,4.557),(x-s*.133,y,5.284),
                        (x-s*.418,y,5.849),(x-s*.774,y,5.979)],.061,6)
    for side in SIDES:
        b('Iron',side*.418,7.243,6.348,.156,7.583,.29)
        r('Bronze',(side*.418,7.243,6.365),(0,7.243,5.953),.051,6)
    with at(g,0,7.243,4.437):
        t('Jade',0,0,[(.219,-.798),(.493,-.653),(.72,-.354),(.817,0),
                       (.72,.354),(.493,.653),(.219,.798)],20)
        for j in range(12):
            a=tau*j/12
            tube(g,'Gold',[(.828*cos(k*pi/12)*cos(a),.828*cos(k*pi/12)*sin(a),
                         .828*sin(k*pi/12)) for k in range(-6,7)],.021,4)
        for j in range(-2,3):
            g.band('Brass',0,0,.852*cos(j*.396),.852*sin(j*.396),.051,.043,19)
        r('Bronze',(0,0,-1.384),(0,0,1.886),.073,8)
        for k,angle in enumerate((0,.907,1.713)):
            rad=1.149+.191*k
            with at(g,yaw=angle,vertical=True):
                g.band(('Bronze','Opal','Gold')[k],0,0,rad,-.033,.066,.071,32)
                a=1.771*k+.389
                u,v=cos(a)*rad,sin(a)*rad
                t(('Window','Ivory','Porphyry')[k],u,v,[(.059,-.153),(.168,-.052),
                                              (.189,.03),(.147,.132),(.038,.171)],10)


def dress(g,i,words):
    """Return the local blocking boxes of the civic or scientific waterfront."""
    if i not in (2,3):return []
    p=Plot(g,words)
    if i==2:
        hall(p)
    else:
        gallery(p)
        tidal_lab(p)
        induction(p)
        telescope(p)
        tide_clock(p)
    return p.walls
