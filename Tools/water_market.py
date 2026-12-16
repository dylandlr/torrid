"""Two open civic markets on the opposing banks of the basin.

All dimensions are in Blender metres. The caller supplies the street surface,
water and the local text mesh builder. Four independent half-turns let the
doors address the middle of the market. No navigation volume spans a stall.
"""
from contextlib import contextmanager
from math import pi, tau, sin, cos, hypot, atan2

from undercroft import at, gear, tube
from ward_fronts import cut


class Bay:
    """Origin at the middle of a 15 by 9 m pitch. The aisle is at local -Y."""

    def __init__(self,g,x,y,words,walls):
        self.g=g
        self.x=x
        self.y=y
        self.s=1 if y>0 else -1
        self.words=words
        self.walls=walls

    @contextmanager
    def solid(self,x,y,w,d,angle=0):
        # Use the actual outline of each stall, bench and upright. Loose
        # goods stacked on counters stay within the parent's footprint.
        u=self.x+self.s*x
        v=self.y+self.s*y
        self.walls.append([u-w/2,v-d/2,u+w/2,v+d/2])
        with at(self.g,x,y,0,angle):
            yield

    def pier(self,x,y,h,size=.215,mat='Iron'):
        g=self.g
        with self.solid(x,y,size+.178,size+.178):
            g.box(mat,0,0,h*.5,size,size,h)
            for z,t,border in ((.166,.32,.152),(.374,.074,.101),(h-.136,.125,.134)):
                g.box('Bronze' if t<.3 else 'Slate',0,0,z,size+border,size+border,t,0,.023)

    def sign(self,title,x,y,z,w,h=.602,paint='Cobalt',angle=0):
        with at(self.g,x,y,z,angle):
            self.g.box(paint,0,0,0,w,.113,h,0,.029)
            for s in (-1,1):
                self.g.box('Brass',0,-.049,s*(h*.5-.042),w+.043,.067,.033)
                self.g.box('Bronze',s*(w*.5-.076),-.072,0,.048,.032,h-.06)
            self.words(title,0,-.074,0,0,w-.324,h*.534)


def _ribbon(g,mat,x,width,y,z,y2,z2,t):
    # Sloping rafter panel with solid underside.
    with at(g,x,(y+y2)/2,(z+z2)/2,pi/2,True):
        g.box(mat,0,0,0,hypot(y2-y,z2-z),t,width,atan2(z2-z,y2-y))


def _cable(g,a,b,sag,mat='Iron',r=.023,n=9):
    def pos(t):
        return (a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),
                a[2]+t*(b[2]-a[2])-4*t*(1-t)*sag)
    tube(g,mat,[pos(i/n) for i in range(n+1)],r,5)
    return pos


def _lantern(g,x,y,top,r,tone):
    h=top-r*2.12
    g.beam('Iron',(x,y,top+.037),(x,y,h+r*1.096),.016,5)
    g.turn(tone,x,y,[(r*a,h+r*z) for a,z in
                     ((.477,-1.211),(.897,-.892),(1,.239),(.896,.911),(.516,1.18))],9)
    for z in (-1.199,-.614,.596,1.146):
        rad=.591 if abs(z)>1 else .97
        g.turn('Bronze' if abs(z)>1 else 'Wood',x,y,[(rad*r,h+z*r),(rad*r,h+(z+.128)*r)],9)
    g.turn('Gold',x,y,[(.031,h-1.654*r),(.06,h-1.426*r),(.036,h-1.15*r)],6)


def _worktop(g,w,d,mat='Wood',h=.91):
    g.box(mat,0,0,h-.077,w,d,.153,0,.035)
    g.box('Ash',0,0,h-.227,w-.167,d-.158,.163)
    for s in (-1,1):
        x=s*(w*.5-.132)
        for t in (-1,1):
            g.box('Wood',x,t*(d*.5-.124),.395*h,.122,.122,.788*h)
        g.box('Bronze',x,0,.184,.069,d-.111,.085)
    g.box('Wood',0,0,.133,w-.187,.093,.12)


def _box(g,x,y,z,w,d,h,mat='Wood',lid=False):
    # Slatted tray. The bottom of the cargo sits at z+.052.
    g.box('Ash',x,y,z+.028,w,d,.052)
    for s in (-1,1):
        for t in (-1,1):
            g.box('Wood',x+s*(w/2-.041),y+t*(d/2-.041),z+h*.51,.078,.078,h)
        for k in range(2):
            u=z+h*(.286+.464*k)
            g.box(mat,x,y+s*(d/2-.019),u,w,.038,.376*h)
            g.box(mat,x+s*(w/2-.021),y,u,.042,d-.059,.372*h)
    if lid:
        g.box('Wood',x,y,z+h-.022,w-.042,d-.041,.053)
        for s in (-1,1):
            g.box('Bronze',x+w*s*.309,y,z+h,.048,d,.029)


def _cask(g,x,y,z,r,top='Black'):
    g.turn('Wood',x,y,[(r*u,z+r*v) for u,v in ((.806,0),(1,1.073),(.844,2.278))],11)
    for u,v in ((.879,.123),(.975,.657),(.952,1.774),(.903,2.172)):
        g.turn('Iron',x,y,[(r*u,z+r*v),(r*u,z+r*(v+.115))],11)
    g.turn(top,x,y,[(.771*r,z+r*2.277),(.775*r,z+r*2.31)],11)


def _scales(g,x,y,z):
    with at(g,x,y,z):
        g.turn('Bronze',0,0,[(.186,0),(.187,.072),(.054,.164),(.035,1.052)],9)
        g.box('Iron',0,0,.929,1.491,.053,.072)
        with at(g,0,-.046,.956,0,True):
            g.turn('Brass',0,0,[(.176,0),(.171,.051)],12)
            g.turn('Ivory',0,0,[(.141,.052),(.141,.062)],12)
            g.box('Wine',.029,.056,.075,.019,.162,.024,-.38)
        for s in (-1,1):
            u=s*.567
            h=.306+s*.059
            for a in range(3):
                t=a*tau/3
                g.beam('Brass',(u,0,.914),(u+.181*cos(t),.181*sin(t),h),.01,5)
            g.turn('Gold',u,0,[(.062,h-.062),(.215,h)],9)


def _fish(g,length,back,big=False):
    """A swept body, split tail, two dorsal fins, pale belly and gill plates."""
    k=length
    count=12 if big else 6
    rings=[(-.303,.021,.035,.023),(-.196,.061,.084,.017),(.011,.097,.143,.031),
           (.207,.093,.126,.018),(.337,.062,.071,-.012),(.441,.012,.018,-.018)]
    for j,(x,ry,rz,zc) in enumerate(rings):
        p=g.points([(x*k,ry*k*cos(tau*t/count),k*(zc+rz*sin(tau*t/count))) for t in range(count)])
        if j:
            for a in range(count):
                b=(a+1)%count
                m=back if a<count/2 else 'Ivory' if count*.582<=a<count*.876 else 'Lichen'
                g.face(m,p-count+a,p-count+b,p+b,p+a)
        else:
            g.face(back,*reversed(range(p,p+count)))
    g.face('Porphyry',*range(p,p+count))
    with at(g,vertical=True):
        contours=(
            [(-.287,.041),(-.534,.188),(-.444,.022),(-.534,-.147),(-.251,.013)],
            [(-.173,.089),(-.132,.249),(.023,.151)],
            [(.032,.133),(.122,.214),(.224,.111)],
            [(-.123,-.029),(-.087,-.168),(.049,-.073)])
        for points in contours[:4 if big else 2]:
            cut(g,'Cobalt' if big else back,[(k*x,k*y) for x,y in points],-.009*k,.019*k)
    for s in (-1,1):
        y=s*k*.079
        g.box('Gold' if big else 'Black',k*.289,y,k*.034,.036*k,.012*k,.038*k)
        if big:
            with at(g,k*.289,y,k*.034,pi if s>0 else 0,True):
                g.turn('Brass',0,0,[(.033*k,0),(.033*k,.008*k)],12)
                g.turn('Black',0,0,[(.021*k,.008*k),(.019*k,.014*k)],10)
                g.box('Mist',.004*k,.011*k,.015*k,.007*k,.006*k,.005*k)
            with at(g,0,0,0,0,True):
                cut(g,'Roof',[(.184*k,.021*k),(.013*k,-.049*k),(.101*k,.061*k)],
                    (-.118 if s>0 else .088)*k,.03*k)
            for j in range(3):
                u=(.192+.018*j)*k
                g.beam('Brass',(u,s*k*.093,.061*k),(u-.028*k,s*k*.087,-.061*k),k*.005,5)


def _ice_tray(g,w,d,num,side=False):
    _box(g,0,0,0,w,d,.236,'Cobalt')
    g.box('Mist',0,0,.103,w-.124,d-.118,.091)
    for j in range(num):
        v=d*.676*((j+.5)/num-.5)
        with at(g,.032,v,.237,.039*(j%3-1)+(pi if (j%2 and side) else 0)):
            _fish(g,w*.782,('Roof','Jade','Slate','Porphyry')[j%4])


def _sail(b,x,y,w,d,h,tones,title,closed=False):
    """Striped pitch canopy with shaped edge and a transversely braced frame."""
    g=b.g
    for s in (-1,1):
        for t in (-1,1):
            b.pier(x+s*(w/2-.267),y+t*(d/2-.188),h+.089,.123,'Wood')
        u=x+s*(w/2-.266)
        for t in (-1,1):
            g.beam('Bronze',(u,y+t*(d/2-.151),h-.22),(u,y,h+1.046),.047,5)
        g.box('Wood',u,y,h-.192,.117,d,.124)
    g.box('Wood',x,y,h+1.025,w+.087,.181,.149)
    count=round(w/.614)
    for t in (-1,1):
        end=y+t*d*.5
        g.box('Bronze',x,end,h-.012,w+.115,.149,.127)
        for j in range(count):
            step=w/count
            u=x+(j+.5-count/2)*step
            tone=tones[j%len(tones)]
            _ribbon(g,tone,u,step-.006,y,h+1.076,end,h,.068)
            with at(g,u,end,h,0,True):
                cut(g,tone,[(-.492*step,.016),(.492*step,.016),
                            (.491*step,-.228),(.247*step,-.337),
                            (-.247*step,-.337),(-.492*step,-.228)],-.044,.049)
    v=y-d*.5
    for s in (-1,1):
        u=x+s*(w*.5-.582)
        _lantern(g,u,v-.013,h-.049,.211,'Window')
    b.sign(title,x,v-.139,h-.366,min(w*.619,4.932),.611,tones[0])
    if closed:
        with b.solid(x,y+d*.5-.186,w-.939,.233):
            g.box('Wood',0,0,.515,w-.947,.192,1.026)
            for j in range(14):
                g.box(tones[j%len(tones)],(w-.972)*((j+.5)/14-.5),0,1.862,
                      (w-.991)/14-.026,.102,1.748)
            g.box('Bronze',0,0,2.738,w-.94,.197,.087)

def _hall(b,market):
    # Three cast spans, lantern roof and an open clerestory. The aisles run
    # through both gables so the whole shed can be entered from the sides.
    g=b.g
    pier='Cypress' if market else 'Cobalt'
    roof='Roof' if market else 'Slate'
    for u in (-6.39,0,6.39):
        for s in (-1,1):
            b.pier(u,s*3.393,4.324,.267,pier)
            for t in (-1,1):
                if abs(u+t*1.203)<7.00:
                    g.beam(pier,(u,s*3.393,3.096),(u+t*1.203,s*3.393,4.175),.082,5)
            g.beam('Bronze',(u,s*3.393,3.206),(u,1.681*s,4.99),.068,5)
            g.beam('Iron',(u,s*3.576,4.169),(u,.198*s,5.793),.092,5)
            for j in range(3):
                g.box('Iron',u,(j+.5)*s,4.846-j*.23,.077,.076,1.351-j*.452)
        g.box('Iron',u,0,4.126,.128,7.439,.148)
        g.beam('Brass',(u,0,4.146),(u,0,5.94),.074,6)
    for s in (-1,1):
        for v,z in ((3.847,4.13),(1.02,5.521),(.868,6.16)):
            g.box(pier,0,s*v,z,14.175,.155,.169)
        for j in range(20):
            x=(j-9.5)*.702
            pane=('Jade' if market else 'Roof') if j%3==0 else roof
            _ribbon(g,pane,x,.701,s*3.86,4.155,s*.963,5.544,.091)
            g.beam('Bronze' if market else 'Iron',(x-.343,s*3.86,4.19),
                   (x-.343,s*.963,5.58),.037,5)
            g.box('Mist' if j%6==2 else 'Jade' if market else 'Black',
                  x,s*.866,5.801,.664,.069,.741)
            g.box('Bronze',x+.347,s*.866,5.843,.049,.121,.764)
        _ribbon(g,pier,0,14.489,1.188*s,6.174,0,6.968,.156)
        g.box('Bronze',0,3.849*s,4.076,14.173,.249,.101)
    g.box('Gold' if market else 'Bronze',0,0,6.918,14.616,.253,.194)
    for u in (-5.24,-3.859,-2.532,-1.17,1.17,2.532,3.859,5.24):
        _lantern(g,u,-3.838,4.142,.216,'Window' if market else 'Mist')
    for u in (-3.2,3.2):
        g.box('Bronze',u,0,4.143,.081,7.829,.118)
        for t in (-1,1):
            _lantern(g,u,t*1.754,4.182,.326,'Window')
    for u in (-2.206,2.206):
        g.box('Iron',u,-3.968,4.76,.114,.178,1.406)
    b.sign('The Glass Arcade' if market else 'Fish Auction',0,-4.077,5.046,6.312,1.217,pier)


def _auction(b):
    g=b.g
    _hall(b,False)
    # The raised bid board and the beam scale occupy a single service counter.
    with b.solid(0,2.284,5.888,1.346):
        _worktop(g,5.874,1.332,'Slate',1.056)
        for s in (-1,1):
            g.box('Iron',s*2.462,.51,2.254,.104,.107,2.589)
        g.box('Black',0,.497,2.562,5.314,.11,1.633)
        for s in (-1,1):
            g.box('Brass',0,.448,2.562+s*.79,5.374,.081,.064)
        for j,name in enumerate(('Bellfin','Glass eel','Roach')):
            h=3.028-.468*j
            b.words(name,-1.296,.423,h,0,1.497,.244)
            for k in range((4,7,5)[j]):
                g.box('Canvas' if j==1 else 'Ivory',.226+k*.209,.416,h,.043,.027,.176)
        _scales(g,-1.161,-.183,1.057)
        with at(g,1.481,-.074,1.058):
            _ice_tray(g,1.698,.989,3)
    for s in (-1,1):
        with b.solid(3.453*s,-.997,4.23,1.524):
            _worktop(g,4.211,1.518,'Stone')
            for j in (-1,0,1):
                with at(g,j*1.351,0,.911):
                    _ice_tray(g,1.287,1.329,4,True)
        with b.solid(s*5.264,2.417,1.842,1.109):
            _cask(g,-.431,0,0,.395,'Jade')
            _cask(g,.432,0,0,.384,'Wood')
    # A fish of the tide hangs between the pitched rafters.
    with at(g,0,-.287,3.186):
        g.box('Iron',0,0,2.438,1.84,.093,.086)
        g.beam('Bronze',(0,0,2.428),(0,.287,2.669),.058,6)
        _fish(g,3.683,'Jade',True)
        for x in (-.728,.73):
            g.beam('Iron',(x,0,.227),(x,0,2.449),.019,5)
            with at(g,x,0,.033,pi/2,True):
                g.band('Gold',0,0,.376,-.03,.041,.072,12)


def _derrick(b):
    # Headstock on twin trestles, winding drum, inspection ladder and block.
    g=b.g
    for x in (-5.192,5.192):
        for t in (-1,1):
            b.pier(x,t*1.67,6.281,.446,'Iron')
            g.beam('Cobalt',(x,t*1.67,2.821),(x,-t*1.67,5.962),.116,6)
            g.beam('Bronze',(x,t*1.67,4.178),(x*.621,t*1.67,6.031),.126,6)
        g.box('Iron',x,0,6.12,.469,4.211,.566)
        for t in (-1,1):
            g.box('Gold',x,t*1.67,3.08,.531,.53,.176)
        for k in range(7):
            g.box('Bronze',x-.297,0,3.169+k*.431,.106,3.35,.073)
    for t in (-1,1):
        g.box('Iron',0,t*1.67,6.024,13.79,.387,.483)
        for k in range(13):
            u=k-6
            g.beam('Bronze',(u-.499,t*1.67,6.294),(u+.502,t*1.67,7.183),.06,5)
            g.box('Cobalt',u-.499,t*1.67,6.772,.095,.093,.973)
        g.box('Iron',0,t*1.67,7.211,13.927,.156,.188)
    for u in (-6.558,-2.787,2.787,6.558):
        g.box('Cobalt',u,0,6.424,.176,3.747,.205)
    with at(g,0,0,6.414,0,True):
        g.turn('Iron',0,0,[(.435,-1.827),(.436,1.814)],16)
        for j in range(16):
            z=(j-7.5)*.133
            g.turn('Wood',0,0,[(.491,z-.056),(.499,z+.056)],12)
        for t in (-1,1):
            gear(g,.773,t*1.87,.136,.081,22,'Brass',.092)
            for j in range(4):
                g.box('Bronze',0,0,t*1.87+.074,1.413,.077,.089,j*pi/4)
    for t in (-1,1):
        g.beam('Iron',(.43,t*.473,6.282),(.074,t*.21,4.854),.043,6)
        for s in (-1,1):
            g.beam('Canvas',(.074,t*.21,4.854),(s*1.532,t*.632,3.331),.032,6)
        _lantern(g,6.472*t,-1.633,5.991,.348,'Sun')
    with at(g,.062,0,4.851,0,True):
        g.turn('Brass',0,0,[(.298,-.273),(.298,.273)],12)
        g.turn('Cobalt',0,0,[(.12,.249),(.109,.293)],9)
    # Suspended basket is above head height, even at its lowest point.
    with at(g,0,0,2.879):
        _box(g,0,0,0,3.22,1.403,.472)
        for k in (-1,0,1):
            with at(g,0,k*.327,.291):
                _fish(g,2.373,'Roof')
    with b.solid(-1.126,2.957,5.911,1.303):
        for j in range(5):
            u=(j-2)*1.122
            for k in range((1,2,3,2,1)[j]):
                _box(g,u,0,.618*k,1.068,1.096,.61,'Wood' if j%3 else 'Roof',True)
    with b.solid(5.068,3.201,2.729,1.381):
        _worktop(g,2.684,1.33,'Iron')
        _scales(g,-.348,0,.911)
        _box(g,.893,0,.911,.801,.892,.347,'Canvas',True)


def _nets(b):
    g=b.g
    _sail(b,-2.37,0,8.972,6.843,3.756,('Cobalt','Roof','Ivory'),'The Net Loft')
    with b.solid(-2.349,1.786,6.762,.563):
        for s in (-1,1):
            g.box('Wood',3.051*s,0,1.637,.198,.275,3.273)
        g.box('Wood',0,0,3.071,6.37,.191,.176)
        # The mesh falls in a loose curve between the two posts.
        def knot(i,j):
            t=i/17
            return (5.814*(t-.5),.091*sin(j*.653+i*.176),3.057-j*.267-.609*t*(1-t))
        for i in range(18):
            for side in (-1,1):
                a=i
                for j in range(8):
                    k=a+side
                    if 0<=k<=17:
                        g.beam('Canvas' if side<0 else 'Wood',knot(a,j),knot(k,j+1),.014,4)
                    a=k
            p=knot(i,8)
            g.turn('Bronze',p[0],p[1],[(.066,p[2]-.074),(.048,p[2]+.064)],6)
            if i%3==0:
                with at(g,p[0],p[1]-.1,p[2]+1.002):
                    _fish(g,.754,'Slate')
    with b.solid(-3.124,-1.493,4.819,1.352):
        _worktop(g,4.793,1.347)
        for j in range(5):
            x=(j-2)*.844
            for k in range(3+(j%3)):
                g.band('Canvas' if j%3 else 'Wood',x,0,.327,.912+.064*k,.114,.069,10)
            g.turn('Bronze',x,0,[(.072,.901),(.083,1.343)],7)
    for t in (-1,1):
        with b.solid(4.697,t*2.238,3.411,1.862):
            for s in (-1,1):
                with at(g,.815*s,0):
                    _cask(g,0,0,0,.712,'Jade' if s>0 else 'Black')
                    for k in range(7):
                        g.band('Canvas',0,0,.757,.5+.109*k,.061,.075,11)


def _freight(b):
    g=b.g
    # Triangular bank of entered freight, with a weighing path through it.
    for x,y,cells in ((-5.173,-2.209,3),(-5.091,2.089,2),(4.128,2.683,4)):
        with b.solid(x,y,cells*1.186,1.361):
            for k in range(cells):
                u=(k+.5-cells/2)*1.186
                for j in range(1+(k+1)%3):
                    _box(g,u,0,j*.711,1.162,1.291,.703,'Cobalt' if j==1 else 'Wood',True)
                    g.box('Ivory',u,-.659,j*.711+.377,.355,.022,.192)
                    for t in (-1,1):
                        g.box('Wine',u+.051*t,-.676,j*.711+.363,.024,.014,.14)
    # A hand winch with toothed cheeks and a hauling rope.
    with b.solid(-.951,.61,3.454,2.218):
        g.box('Slate',0,0,.11,3.431,2.164,.215,0,.038)
        with at(g,0,0,1.172,pi/2,True):
            g.turn('Wood',0,0,[(.578,-1.271),(.576,1.269)],12)
            for j in range(12):
                g.turn('Canvas',0,0,[(.652,j*.139-.884),(.654,j*.139-.754)],12)
            for t in (-1,1):
                y=t*1.008
                gear(g,.871,y,.123,.151,19,'Iron',.113)
                for k in range(4):
                    g.box('Brass',0,0,y+.074,1.624,.107,.097,pi*k/4)
                g.turn('Bronze',0,0,[(.122,y-.412),(.099,y+.42)],9)
        for t in (-1,1):
            for q in (-1,1):
                g.beam('Iron',(1.406*t,q*.793,.198),(1.406*t,0,1.182),.119,6)
    # Reed lobster pots on a raised slatted table.
    with b.solid(4.393,-1.954,4.675,1.749):
        _worktop(g,4.661,1.725)
        for j in range(3):
            with at(g,(j-1)*1.484,0,.912):
                for t in range(14):
                    a=tau*t/14
                    g.beam('Wood',(.599*cos(a),.599*sin(a),0),
                           (.363*cos(a),.363*sin(a),.911),.024,4)
                for j2 in range(7):
                    g.band('Canvas',0,0,.639-.038*j2,j2*.139,.062,.042,14)
                g.turn('Black',0,0,[(.343,.822),(.291,.846)],10)
    # Flags show the unloading order along the quay.
    for s in (-1,1):
        b.pier(-6.832,3.714*s,5.203,.147,'Wood')
    cord=_cable(g,(-6.832,-3.714,5.177),(-6.832,3.714,5.177),.501,'Iron',.031)
    for j in range(13):
        x,y,z=cord((j+.5)/13)
        with at(g,x,y,z,-pi/2,True):
            cut(g,('Canvas','Wine','Ivory','Jade')[j%4],[(-.207,0),(.207,0),
                (.171,-.26),(.038,-.512),(-.211,-.23)],0,.023)

def _fruit(g,x,y,z,r,colour,pear=False):
    if pear:
        g.turn(colour,x,y,[(.481*r,z),(.923*r,z+.686*r),
                           (.584*r,z+1.483*r),(.33*r,z+2.059*r)],7)
        g.beam('Wood',(x,y,z+1.99*r),(x+r*.201,y,z+2.425*r),r*.09,4)
    else:
        g.turn(colour,x,y,[(.491*r,z),(.994*r,z+.694*r),(.778*r,z+1.439*r)],7)


def _display(g,w,d,hue,pear=False):
    _box(g,0,0,0,w,d,.218,'Wood')
    count=int((w-.093)/.241)
    r=min(.116,(d-.104)/6.657)
    for j in range(count):
        u=(w-.193)*((j+.5)/count-.5)
        for k in range(3):
            tone='Lime' if (j+5*k)%9==3 else hue
            _fruit(g,u,(k-1)*r*2.09,.056,r,tone,pear)
        if j<count-1:
            _fruit(g,u+.123,.108,r*1.51+.041,r*.953,hue,pear)
    g.box('Ivory',0,-d*.5-.018,.163,.283,.04,.144)
    for t in (-1,1):
        g.box('Wine',t*.057,-d*.5-.044,.164,.014,.027,.071)


def _grocer(b):
    g=b.g
    _hall(b,True)
    # The fruit trays are paired so either side of the arcade can be browsed.
    for s in (-1,1):
        with b.solid(s*3.566,-1.154,4.487,1.273):
            _worktop(g,4.462,1.255,'Wood',.767)
            for j in (-1,0,1):
                with at(g,j*1.453,0,.767):
                    _display(g,1.418,1.13,('Red','Canvas','Green')[j*s+1],j*s==0)
        with b.solid(s*3.57,1.873,4.429,1.136):
            _worktop(g,4.405,1.113,'Wood',.891)
            _scales(g,-s*.934,0,.892)
            with at(g,.81*s,0,.892):
                _display(g,1.915,.927,'Canvas' if s>0 else 'Wine')
        for side in (-1,1):
            u=s*5.956
            with b.solid(u,side*3.656,.413,.43):
                g.turn('Stone',0,0,[(.121,0),(.171,.981),(.187,1.048)],9)
                g.turn('Green',0,0,[(.061,1.04),(.183,1.448),(.079,2.161)],8)
    # Pear-shaped hanging signs and leafy stems mark the two stalls.
    for x in (-4.36,4.36):
        with at(g,x,-3.547,3.158):
            _fruit(g,0,0,-.28,.377,'Canvas',True)
            with at(g,0,0,0,0,True):
                cut(g,'Green',[(.039,.526),(.186,.788),(.499,.844),(.371,.587)],-.034,.079)
            g.beam('Wood',(0,0,.536),(0,0,1.029),.039,5)


def _oven(g,w):
    # A flared smoke hood over a firebrick stove, with two boiling pots.
    g.box('Ash',0,0,.491,w,1.252,.972)
    for j in range(4):
        h=.143+.216*j
        for k in range(8):
            g.box('Porphyry',(k-3.5)*w/8,-.62,h,w/8-.014,.103,.204,0,.021)
    g.box('Iron',0,0,1.003,w+.069,1.324,.131)
    for t in (-1,1):
        u=t*.227*w
        g.box('Black',u,-.681,.474,.879,.079,.52)
        for j in range(4):
            g.box('Window',u+(j-1.5)*.146,-.726,.445,.068,.019,.132+.15*(j%2))
        g.turn('Black',u,0,[(.431,1.067),(.458,1.125)],11)
        g.turn('Bronze',u,0,[(.221,1.128),(.411,1.315),(.417,1.581)],12)
        g.turn('Wine' if t>0 else 'Canvas',u,0,[(.343,1.574),(.341,1.592)],10)
        g.beam('Wood',(u-.077,0,1.44),(u+.32,.181,1.909),.037,6)
        for s in (-1,1):
            g.box('Black',u+s*.412,0,1.531,.201,.097,.067)
    g.box('Bronze',0,0,2.837,w+.281,1.673,.217,0,.038)
    g.box('Brass',0,0,2.75,w+.335,1.702,.071)
    for j in range(6):
        g.box('Iron',0,0,2.994+.117*j,w-j*.539,1.53-j*.131,.148,0,.031)
    g.turn('Bronze',0,0,[(.335,3.652),(.287,6.039),(.432,6.259)],11)
    for z in (3.677,5.198,5.971):
        g.turn('Iron',0,0,[(.389,z),(.391,z+.122)],11)


def _meal(g,x,y,z,tone):
    g.turn('Ivory',x,y,[(.084,z),(.159,z+.097),(.157,z+.137)],9)
    g.turn(tone,x,y,[(.137,z+.136),(.134,z+.144)],8)
    for t in (-1,1):
        g.beam('Wood',(x-.181,y+t*.023,z+.148),(x+.172,y+.073+t*.026,z+.151),.009,4)


def _kitchen(b):
    g=b.g
    _sail(b,-1.641,.339,10.81,7.167,3.971,('Wine','Canvas','Wine','Ivory'),'The Third Pear',True)
    with b.solid(-2.338,2.526,4.476,1.547):
        _oven(g,4.35)
    with b.solid(-1.623,-.917,7.371,1.167):
        _worktop(g,7.326,1.044,'Wood',1.042)
        for j in range(6):
            x=(j-2.5)*1.141
            _meal(g,x,-.152,1.043,('Red','Canvas','Wine')[j%3])
            g.turn('Jade',x-.337,.109,[(.068,1.04),(.106,1.235)],8)
        for j in range(17):
            g.box('Wood',.412*(j-8),-.482,.491,.369,.075,.936)
        g.box('Brass',0,-.519,.194,7.107,.082,.046)
    for k in range(6):
        x=-1.623+(k-2.5)*1.141
        with b.solid(x,-2.177,.617,.617):
            g.turn('Iron',0,0,[(.24,0),(.264,.043),(.061,.098),(.062,.618)],8)
            g.turn('Wood',0,0,[(.288,.592),(.297,.686),(.236,.727)],10)
            g.band('Brass',0,0,.208,.218,.033,.047,9)
    # Red paper lanterns hang in front of the awning. Short curtains hang
    # above the service counter, with a gap over the cook's station.
    for s in (-1,1):
        u=-1.64+s*4.685
        g.beam('Wood',(u,-3.069,3.889),(u,-3.973,3.816),.054,5)
    line=_cable(g,(-6.325,-3.948,3.819),(3.045,-3.948,3.819),.242,'Wood')
    for j in range(12):
        x,y,z=line((j+.5)/12)
        _lantern(g,x,y,z,.213,'Red' if j%3 else 'Window')
    with b.solid(5.533,.049,2.316,1.836):
        for k in (-1,1):
            _cask(g,.533*k,0,0,.493,'Wood')
    for t in (-1,1):
        with b.solid(5.523,2.737*t,2.479,.78):
            _worktop(g,2.468,.764,'Ash',.573)
            g.box('Wine',0,0,.58,2.424,.741,.082,0,.029)


def _tea(b):
    g=b.g
    # Carriage with four spoked wheels. Its paper canopy rides with it.
    with b.solid(-3.446,-.668,5.796,2.883):
        g.box('Wood',0,0,1.082,5.201,1.982,.377,0,.048)
        g.box('Brass',0,0,1.299,5.419,2.047,.093)
        for s in (-1,1):
            g.beam('Iron',(1.863*s,-1.304,.576),(1.863*s,1.304,.576),.096,7)
            for t in (-1,1):
                g.box('Wood',2.431*s,.884*t,2.123,.114,.118,2.402)
                with at(g,1.863*s,1.172*t,.578,0,True):
                    g.band('Iron',0,0,.574,-.087,.079,.183,18)
                    g.turn('Gold',0,0,[(.148,-.127),(.148,.128)],9)
                    for j in range(6):
                        g.box('Bronze',0,0,0,1.046,.056,.072,j*pi/6)
        for t in (-1,1):
            _ribbon(g,'Roof',0,5.641,0,3.879,t*1.399,3.308,.107)
            g.box('Bronze',0,1.352*t,3.268,5.732,.131,.116)
            for j in range(12):
                u=(j-5.5)*.461
                g.box('Cypress' if j%3 else 'Jade',u,1.326*t,3.044,.44,.079,.417)
            for k in (-1,1):
                _lantern(g,k*2.316,t*1.272,3.214,.228,'Window')
        b.sign('Tea & dumplings',0,-1.432,3.461,3.807,.643,'Cypress')
        for k in range(3):
            x=1.323+k*.42
            for j in range(4):
                g.turn('Ivory',x,-.071,[(.096,1.346+j*.079),(.154,1.456+j*.079)],8)
        for k in range(3):
            x=(k-1)*.942-.84
            for j in range(2+k%2):
                g.turn('Wood',x,-.167,[(.414,1.342+j*.197),(.408,1.542+j*.197)],11)
                g.band('Canvas',x,-.167,.426,1.376+j*.197,.043,.102,11)
            h=1.342+.197*(2+k%2)
            for j in range(5):
                a=tau*j/5
                _fruit(g,x+.253*cos(a),-.167+.253*sin(a),h,.133,'Ivory')
    for u in (1.923,5.581):
        with b.solid(u,.132,2.314,1.484):
            _worktop(g,2.287,1.472,'Ash',.837)
            for s in (-1,1):
                for t in (-1,1):
                    _meal(g,.513*s,.393*t,.837,'Canvas')
        for s in (-1,1):
            with b.solid(u,.132+1.477*s,2.246,.527):
                _worktop(g,2.232,.521,'Wood',.473)
    for u in (-5.931,5.535):
        b.pier(u,3.367,4.786,.143,'Iron')
    line=_cable(g,(-5.931,3.367,4.71),(5.535,3.367,4.71),1.04)
    for j in range(14):
        x,y,z=line((j+.5)/14)
        _lantern(g,x,y,z,.253,'Mist' if j%3==1 else 'Window')


def _herbs(g,x,y,z,r,species):
    petal=('Red','Ivory','Canvas')[species%3]
    g.turn('Porphyry' if species%2 else 'Jade',x,y,
           [(.631*r,z),(r,z+r*1.621),(.96*r,z+r*1.814)],8)
    g.turn('Ash',x,y,[(.897*r,z+r*1.809),(.857*r,z+r*1.851)],8)
    for j in range(6):
        a=j*2.399+species*.43
        h=(3.439+.551*((j+species)%3))*r
        with at(g,x,y,z,a):
            length=r*(1.044+.163*(j%3))
            g.beam('Cypress',(0,0,1.82*r),(length,0,h),.013,4)
            for s in (-1,1):
                p=[(.256*r,0,2.236*r),(.748*r,.365*r*s,h*.847),
                   (1.264*r,.529*r*s,h*.874),(.811*r,.075*r*s,h*.698)]
                g.quad('Lime' if j%3 else 'Green',*p)
                g.quad('Green',*[(u,v,w-.01) for u,v,w in reversed(p)])
            if j%2 or species==1:
                g.turn(petal,length,0,[(.041,h-.046),(.091,h+.034),(.054,h+.069)],6)


def _flowers(b):
    g=b.g
    _sail(b,-2.928,-.136,8.451,7.496,3.693,('Cypress','Lichen','Canvas'),'Grafts & cuttings')
    for k in range(2):
        with b.solid(-2.973,-1.424+2.842*k,6.347,1.223):
            h=.679+.136*k
            _worktop(g,6.325,1.212,'Wood',h)
            for j in range(9):
                u=(j-4)*.681
                _herbs(g,u,0,h,.179,j+2*k)
    for t in (-1,1):
        with b.solid(4.261,2.423*t,3.97,1.458):
            _worktop(g,3.926,1.424,'Lichen')
            for j in (-1,0,1):
                with at(g,1.264*j,0,.912):
                    _display(g,1.212,1.211,('Canvas','Green','Wine')[1+j])
    # Freestanding espalier. The fruit crop spreads along three tension wires.
    for u in (2.339,6.491):
        b.pier(u,.061,3.068,.178,'Wood')
    with b.solid(4.413,.061,3.701,.921):
        _box(g,0,0,0,3.677,.911,.568,'Green')
        g.box('Ash',0,0,.493,3.514,.759,.069)
        g.beam('Wood',(0,0,.476),(.061,0,2.829),.114,7)
        for k in range(3):
            h=1.237+.691*k
            g.box('Iron',0,0,h,4.156,.031,.034)
            for t in (-1,1):
                tube(g,'Wood',[(0,0,h-.437),(.263*t,0,h-.136),
                               (.623*t,.011,h),(1.712*t,.03,h+.072)],.049,5)
                for j in range(5):
                    x=(.381+j*.292)*t
                    g.box('Green' if j%2 else 'Lime',x,.016,h+.054,.281,.128,.068,.689*t)
                    if (j+k)%3:
                        _fruit(g,x,-.094,h-.226,.114,'Canvas',True)

def _paving(b,market):
    # Flush drain stones and short inlaid runs help separate each trading
    # pitch from the main road. All paving stays below four centimetres.
    g=b.g
    for x in (-3.576,3.576):
        for k in range(8):
            u=x+(k-3.5)*.709
            g.box('Porphyry' if market else 'Slate',u,-4.118,.012,.697,.416,.023)
            g.box('Brass' if market else 'Iron',u,-4.272,.027,.679,.025,.012)
            if market:
                g.box('Marble',u,-4.076,.03,.145,.145,.009,pi/4)
                g.box('Wine',u,-4.074,.036,.074,.074,.006,pi/4)
            else:
                for j in range(4):
                    g.box('Black',u+(j-1.5)*.164,-4.07,.028,.07,.229,.008)
    for s in (-1,1):
        u=6.982*s
        for j in range(16):
            v=(j-7.5)*.473
            g.box('Stone' if market else 'Ash',u,v,.011,.397,.458,.022)
            for t in (-1,1):
                g.box('Bronze',u+t*.139,v,.026,.026,.453,.011)


def dress(g,i,words):
    """Return local, unpadded rectangles for all walk-blocking geometry."""
    walls=[]
    plans=((_auction,_derrick,_nets,_freight),(_grocer,_kitchen,_tea,_flowers))
    for j,build in enumerate(plans[i]):
        x=10 if j%2 else -10
        y=7 if j<2 else -7
        b=Bay(g,x,y,words,walls)
        with at(g,x,y,0,0 if y>0 else pi):
            _paving(b,i==1)
            build(b)
    return walls
