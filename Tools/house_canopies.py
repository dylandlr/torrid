"""Canopies, castings and cloth for the upper rooms on the north bank.

Use room-local coordinates. Lowered drapery and fittings share the footprint
of existing furniture. The middle aisle remains clear under the ceiling work.
"""
from math import cos, sin, pi, tau
from undercroft import at, gear, tube


def _arch(g, x, y, r, base, rise, width, thickness, mat, segments=16):
    # A sprung arch with a uniform vertical section over a very shallow rise.
    for j in range(segments+1):
        t = pi*j/segments
        u, z = x-r*cos(t), base+rise*sin(t)
        p = g.points([(u,y+v,z+h) for v,h in (
            (-width,0),(width,0),(width,thickness),(-width,thickness))])
        if j:
            g.strip(mat,p-4,4)
        else:
            g.face(mat,p+3,p+2,p+1,p)
    g.face(mat,p,p+1,p+2,p+3)


def _swag(g, x, y, w, sag, mat, radius=.022):
    def point(t):
        return (x+(t-.5)*w,y,2.468-sag*4*t*(1-t))
    tube(g,mat,[point(j/12) for j in range(13)],radius,5)
    return point


def _glass(g,x,y,top,r,colour):
    g.turn('Bronze',x,y,[(.014,top-.061),(.014,2.542)],6)
    g.turn(colour,x,y,[(r*u,top+r*h) for u,h in (
        (.27,-2),(.828,-1.62),(1,-1.04),(.85,-.47),(.32,0))],8)
    g.turn('Brass',x,y,[(.45*r,top-.14*r),(.35*r,top+.123*r)],7)


def _curtain(g, x, y, facing, cloth, width, length):
    # Pleats pinch into a brass tie before falling over the side of the bed.
    # Solid front and reverse so a visitor can see both sides of the cloth.
    for step in range(11):
        t = step/10
        ridge = .036*cos(step*pi)
        path = []
        for z,spread,shift in ((2.253,1,0),(1.663,.715,.056),(1.294,.28,.105),
                               (.857,.54,.052),(.53+.082*t,.715,.024)):
            h = 2.253-(2.253-z)*length
            u = x+ridge*(.41+spread*.589)+.037*sin(h*2.4)
            v = y+facing*(shift+(t-.5)*width*spread)
            path.append((u,v,h))
        for j in range(4):
            if step:
                # Separate by a few millimetres for two-sided cloth.
                for s in (-1,1):
                    ring = [last[j],path[j],path[j+1],last[j+1]]
                    if facing*s>0: ring.reverse()
                    g.quad('Ivory' if j==3 else cloth,*[(u+s*.004,v,h) for u,v,h in ring])
        last=path
    g.box('Brass',x,y+facing*.105,2.253-.959*length,.118,width*.32,.051)


def _ward(g,a,b):
    # Three transverse barrel ribs over a tiled nave, two privacy bays per side.
    r = a-2.317
    for s in (-1,1):
        x = s*r
        g.box('Ivory',x,0,2.305,.163,2*b-.446,.153,0,.018)
        g.box('Roof',x,0,2.217,.119,2*b-.414,.033)
        for j,y in enumerate((-1.352,1.069)):
            g.box('Bronze',x,y,2.254,.071,1.214,.074)
            for t in (-1,1):
                _curtain(g,x,y+t*.331,t,'Cobalt' if j==0 else 'Roof',.416,1.0)
        for y in (-b*.562,0,b*.562):
            g.box('Marble',x,y,2.306,.231,.265,.288,0,.037)
            g.box('Brass',x,y,2.165,.254,.281,.055)
            g.box('Jade',x,y-.151,2.273,.084,.031,.084,pi/4)
    for y in (-b*.562,0,b*.562,b-.48):
        _arch(g,0,y,r,2.194,.192,.113,.119,'Ivory')
        _arch(g,0,y-.10,r,2.17,.193,.036,.032,'Brass')
    # The tiled band interrupts the carpet at the foot of each pair of beds.
    for y in (-1.352,1.069):
        g.box('Ivory',0,y,.032,2*r,.756,.012)
        for j in range(12):
            x = 2*r*((j+.5)/12-.5)
            g.box('Roof' if j%3 else 'Cobalt',x,y,.041,2*r/12-.026,.626,.008)
            g.box('Marble',x,y,.049,.194,.194,.01,pi/4)
    for s in (-1,1):
        for y in (-b*.283,b*.283,b*.776):
            _glass(g,s*(r-.39),y,2.29,.118,'Mist')


def _lab(g,a,b):
    # U-shaped condensers arranged either side of the rain gauge.
    for side in (-1,1):
        x=side*(a-.87)
        y=b-.222
        tube(g,'Bronze',[(x,y,.214),(x,y,1.73),(x-side*.08,y,1.889),
                         (x-side*.21,y,1.971),(side*1.92,y,1.971),
                         (side*1.69,y,2.171),(side*1.69,y,2.393),
                         (side*1.69,y-.149,2.44),(side*1.69,-b+.18,2.44)],.087,9)
        for h in (.37,.479,1.181,1.61):
            g.turn('Brass',x,y,[(.111,h),(.111,h+.074)],9)
        g.turn('Opal',x,y,[(.098,.525),(.113,.71),(.114,1.128),(.091,1.201)],10)
        for k in range(6):
            g.box('Iron',x,y-.114,.697+k*.079,.126 if k%2 else .078,.027,.021)
        for k in range(4):
            _glass(g,side*1.69,b*(k-1.55)*.45,2.381,.151-.025*(k%3),'Opal')
    # Calibrated collecting rings and their four suspension rods.
    for r,z in ((1.086,2.249),(.789,2.133),(.565,2.049)):
        g.band('Brass',0,0,r,z,.043,.062,24)
        for j in range(4):
            t=pi*(.22+j*.5)
            g.beam('Iron',((r-.025)*cos(t),(r-.025)*sin(t),z),
                   ((r-.025)*cos(t),(r-.025)*sin(t),2.536),.015,5)
    for j in range(12):
        t=tau*j/12
        g.box('Mist',.79*cos(t),.79*sin(t),2.119,.107,.047,.036,t)
    for r in (.58,.708,.956):
        g.band('Brass',0,0,r,.033,.033,.015,24)


def _mint(g,a,b):
    for j in range(3):
        y=(j-.91)*b*.56
        for s in (-1,1):
            x=s*(.41*a)
            cord=_swag(g,x,y,a*.718,.19,'Canvas')
            g.beam('Bronze',cord(0 if s>0 else 1),(s*a*.051,y,2.538),.023,6)
            for k in range(6):
                u,v,z=cord((k+.5)/6)
                length=.212+.05*((j+k)%3)
                g.beam('Wood',(u,v,z+.015),(u,v,z-.102),.017,5)
                g.turn('Green',u,v,[(.071,z-length),(.096,z-length+.057),(.038,z-.041)],6)
                g.turn('Canvas',u,v,[(.047,z-.094),(.049,z-.071)],6)
                for d in range(4):
                    t=tau*d/4+.76*k
                    g.beam('Lime' if d%2 else 'Cypress',(u,v,z-.075),
                           (u+.135*cos(t),v+.13*sin(t),z-length-.024),.035,4)
    for s in (-1,1):
        g.box('Cypress',s*a*.768,0,2.405,.129,2*b-.412,.166)
        # A pair of standing drying fans on the wall behind the pot cupboard.
        with at(g,s*.64*a,b-.163,1.226,0,True):
            g.band('Brass',0,0,.476,.038,.045,.035,16)
            g.turn('Wood',0,0,[(.075,.023),(.096,.133)],8)
            for k in range(8):
                t=k*tau/8
                g.box('Green' if k%2 else 'Cypress',.262*cos(t),.262*sin(t),.073,.396,.089,.043,t+.25)


def _seed(g,a,b):
    # Roof of a forcing house with arched trellises and fruit-trained vines.
    for s in (-1,1):
        x=s*.493*a
        for j in range(7):
            u=x+(j-3)*.133*a
            g.box('Cypress',u,0,2.394,.036,2*b-.405,.064)
        for y in (-b*.562,-.66,b*.562,b-.465):
            _arch(g,x,y,.448*a,2.167,.211,.073,.064,'Green')
            for t in (-1,1):
                u=x+t*.448*a
                g.box('Gold',u,y,2.275,.088,.115,.279)
        for k in range(2):
            y=(-.27 if not k else .686)*b
            cord=_swag(g,x,y,a*.87,.279,'Wood',.031)
            for t in (0,1):
                u,v,z=cord(t)
                g.beam('Brass',(u,v,z-.023),(u,v,2.543),.016,5)
            for j in range(11):
                u,v,z=cord((j+.5)/11)
                for t in (-1,1):
                    p=j*2.4+t
                    g.box('Lime' if (j+t)%3 else 'Green',u+t*.061,v,z-.032*t,.181,.084,.046,p,.019)
                if (j+k)%3==1:
                    g.beam('Green',(u,v,z),(u,v,z-.095),.011,5)
                    g.turn('Canvas',u,v,[(.045,z-.168),(.074,z-.12),(.032,z-.054)],7)
    # Aquamarine clerestory above the back worktable.
    for j in range(-7,8):
        x=j*.56
        g.box('Roof',x,b-.183,2.08,.554,.042,.353)
        g.box('Jade' if j%3 else 'Opal',x,b-.214,2.085,.18,.024,.18,pi/4)

def _kitchen(g,a,b):
    # Pans hang edge on to the range, bowl out over the empty shelves.
    for side in (-1,1):
        x=side*a*.551
        for s in (-1,1):
            g.box('Bronze',x+s*.282,0,2.321,.039,2*b-.678,.057)
        for j in range(9):
            y=b*.206*(j-4)
            g.box('Iron',x,y,2.359,.734,.052,.071)
            if j%2==0:
                for s in (-1,1):
                    g.beam('Brass',(x+s*.221,y,2.346),(x+s*.221,y,2.552),.022,5)
            u=x+.153*side*(-1)**j
            with at(g,u,y,2.084,.31*(j%4),True):
                r=.106+.023*(j%3)
                g.box('Iron',0,.157,0,.049,.183,.041)
                g.turn('Bronze',0,0,[(r*.88,-.023),(r,.029),(r*.896,.035),(r*.825,.003)],9)
                g.turn('Ash',0,0,[(r*.833,.001),(r*.862,.012)],9)
    # A canopy over the preserving stove.
    with at(g,-a+.754,1.174):
        g.box('Bronze',0,0,1.936,.945,2.454,.166,0,.073)
        g.box('Brass',0,0,1.871,.962,2.472,.066)
        for j in range(4):
            g.box('Iron',0,0,2.054+j*.087,.829-j*.106,2.25-j*.338,.13,0,.047)
        for t in (-1,1):
            g.box('Window',.174,t*.613,1.852,.298,.679,.047)
    # Open crocks of pear preserves against the back wall.
    for s in (-1,1):
        for h in (1.61,2.053):
            x=s*a*.721
            g.box('Wood',x,b-.231,h,1.727,.187,.062)
            for k in (-1,0,1):
                u=x+k*.468
                g.turn('Stone' if k else 'Wine',u,b-.249,
                       [(.084,h+.031),(.141,h+.153),(.104,h+.236)],8)
                g.turn('Ivory',u,b-.249,[(.133,h+.236),(.126,h+.277)],8)


def _bells(g,a,b):
    # The pitch runs left to right. The handles are tied back to the wall.
    y=b-.202
    g.box('Iron',0,y,2.351,2*a-.446,.164,.219,0,.041)
    for s in (-1,1):
        u=s*(a*.643)
        for j in range(3):
            x=u+s*.674*(j-1)
            r=.178-.026*j
            floor=1.376+.186*j
            g.beam('Bronze',(x,y,2.36),(x,y,floor+.138),.037,6)
            g.turn('Bronze',x,y,[(r,floor),(.96*r,floor+.029),
                    (.642*r,floor+.643*r),(.562*r,floor+1.33*r),(.315*r,floor+1.555*r)],12)
            g.turn('Gold',x,y,[(r,floor+.029),(r*.895,floor+.077)],12)
            g.turn('Black',x,y,[(.039,floor-.066),(.052,floor+.056)],8)
            g.box('Brass',x,y,2.316,.115,.228,.214)
            # The spindle chain follows each bell back to the sounding beam.
            tube(g,'Brass',[(x,y,2.27),(x,y-.351,2.281),(x*.538,-b*.48,2.364),
                            (x*.288,-b*.552,2.47)],.024,5)
    for j in (-1,0,1):
        for s in (-1,1):
            p=s*a*.268
            g.box('Wood',p,b*.562*j,2.292,.184,.163,.298)
            with at(g,p,b*.562*j,2.213,0,True):
                g.band('Brass',0,0,.211,.057,.043,.066,12)
                for k in range(3):
                    g.box('Bronze',0,0,.075,.386,.043,.054,pi*k/3)
    # Amber speaking ring below the common lantern.
    g.band('Bronze',0,0,.62,2.079,.062,.192,20)
    g.band('Brass',0,0,.649,2.069,.062,.046,20)
    for k in range(6):
        t=tau*k/6
        g.beam('Bronze',(.586*cos(t),.586*sin(t),2.214),(.062*cos(t),.062*sin(t),2.39),.022,5)


def _moth(g,x,y,z,scale,yaw,colour):
    # Two pairs of faceted wings above a stitched, tapering abdomen.
    with at(g,x,y,z,yaw,True):
        for s in (-1,1):
            for j in (0,1):
                root,tip=(.059,.267) if not j else (-.066,-.253)
                length=.382 if not j else .271
                outline=[(.018,root),(.218,tip),(length,tip),
                         (length*.761,root*.321),(.083,0)]
                front=[(u*s*scale,v*scale,.028*scale) for u,v in outline]
                if s*(-1 if j else 1)>0:
                    front.reverse()
                rear=[(u,v,-w) for u,v,w in front]
                g.quad(colour,*front)
                g.quad(colour,*reversed(rear))
                for i in range(len(front)):
                    g.quad('Bronze',front[i-1],rear[i-1],rear[i],front[i])
                if not j:
                    for d in (-1,1):
                        g.box('Wine',s*.229*scale,.155*scale,d*.031*scale,
                              .113*scale,.088*scale,.015*scale,pi/4)
            g.beam('Brass',(0,.143*scale,0),(s*.091*scale,.291*scale,0),.012*scale,4)
        g.box('Gold',0,0,0,.052*scale,.397*scale,.094*scale)


def _pattern(g,a,b):
    # The pinned master and three flights from the Ninth Bell drill.
    for s in (-1,1):
        _moth(g,s*.617*a,b-.273,1.393,1.78,0,'Canvas')
    for i in range(3):
        y=(i-.683)*b*.562
        n=2+i
        for j in range(n):
            x=(j-(n-1)*.5)*1.036+(-.296 if n==4 else .206)
            h=2.218+.059*sin(1.31*j+i)
            g.beam('Brass',(x,y,2.539),(x,y,h+.091),.011,4)
            _moth(g,x,y,h,.612+.148*sin(i+j),.573*cos(j+i),('Ivory','Canvas','Gold')[i])
    for s in (-1,1):
        g.box('Bronze',s*a*.556,0,2.365,.084,2*b-.337,.089)
        for j in range(8):
            y=b*(j-3.5)*.207
            g.beam('Gold',(s*.549*a,y,2.344),(s*.891*a,y+.247,2.464),.017,5)


def _sleep(g,a,b):
    for j in range(3):
        y=(j-.963)*b*.69
        # Each line dips separately between two hooks.
        cord=_swag(g,0,y,2*a-.312,.19+.021*j,'Wood')
        for k in range(17):
            u,v,z=cord((k+.5)/17)
            h=.183+.042*sin(k+.4*j)
            hue=('Canvas','Wine','Ivory','Roof','Red','Cobalt')[(k+2*j)%6]
            with at(g,u,v,z,.1*sin(2.31*k),True):
                left=(-.153,.003,.008)
                right=(.153,.003,.008)
                tip=(.032*cos(k+j),-h,.021)
                g.quad(hue,tip,right,left)
                g.quad(hue,(left[0],left[1],0),(right[0],right[1],0),(tip[0],tip[1],.013))
                if (j+k)%4==0:
                    g.box('Gold',0,-.07,.023,.06,.06,.021,pi/4)
    for s in (-1,1):
        x=s*(a-2.303)
        g.box('Wood',x,0,2.306,.091,2*b-.604,.116)
        beds=(-1.781,.252) if s<0 else (-1.527,.355)
        for y in beds:
            _curtain(g,x,y-.286,-1,'Wine' if s>0 else 'Canvas',.471,.838)
            _glass(g,x+s*.738,y,2.417,.125,'Window')
    # The small chessboard by the beds repeats in the weave.
    for k in range(5):
        for j in range(5):
            g.box('Wine' if (k+j)%2 else 'Ivory',.407*(j-2),.414*(k-2),.035,.404,.41,.014)


def _clock(g,a,b):
    # Teeth project towards the visitor from either side of the desk.
    for s in (-1,1):
        x=s*.654*a
        y=b-.211
        for i in (-1,1):
            g.beam('Brass',(x+i*.096,y,.408),(x+i*.096,y,2.426),.012,5)
            z=.253+.16*(i+1)
            g.turn('Gold',x+i*.096,y,[(.049,z),(.071,z+.043),(.068,z+.198),(.026,z+.242)],8)
        for c,h,r,n in ((-.218,1.561,.58,21),(.669,1.254,.312,12),(.607,1.997,.299,12)):
            with at(g,x+c*s,y,h,0,True):
                gear(g,r,-.012,.064,.067,n,'Bronze' if c<0 else 'Brass',.061)
                g.turn('Gold',0,0,[(.12,-.017),(.096,.066),(.068,.106)],9)
                for j in range(4):
                    g.box('Brass',0,0,.026,r*1.879,.047,.031,j*pi/4)
        for t in (-1,1):
            g.box('Ash',x+t*.876,y,2.233,.092,.119,.297)
    # Overhead escapement and two worn brass dial rims underfoot.
    for r in (.773,1.283):
        gear(g,r,2.229,.088,.094,26,'Brass',.102)
        g.band('Bronze',0,0,r,.036,.053,.011,24)
    for k in range(12):
        t=tau*k/12
        g.box('Iron',.659*cos(t),.659*sin(t),2.281,1.212,.069,.066,t)
        g.box('Gold',1.049*cos(t),1.049*sin(t),.043,.244,.076,.013,t)


_PLANS={(0,1):_ward, (0,2):_lab, (1,1):_mint, (3,1):_seed, (5,1):_kitchen,
        (6,1):_bells, (7,1):_pattern, (7,2):_sleep, (8,1):_clock}


def _window_heads(g,a,b,build):
    # Fanlights, cornice and paired stiles. The steel and timber workshops
    # omit the middle window head to leave the overhead gear train visible.
    frame,panel,glass={
        _ward:('Ivory','Cobalt','Mist'),
        _lab:('Bronze','Jade','Opal'),
        _mint:('Cypress','Lichen','Canvas'),
        _seed:('Wood','Cypress','Lime'),
        _kitchen:('Ash','Stone','Red'),
        _bells:('Brass','Iron','Window'),
        _pattern:('Bronze','Cobalt','Gold'),
        _sleep:('Wood','Wine','Ivory'),
        _clock:('Wood','Iron','Bronze'),
    }[build]
    y=b-.173
    for s in (-1,1):
        for x in (s*a*.315,s*(a-.501)):
            g.box(panel,x,y,1.273,.328,.084,2.168)
            for k in (-1,1):
                g.box(frame,x+k*.146,y-.067,1.284,.037,.059,2.106)
            for z in (.273,2.185):
                g.box(frame,x,y-.057,z,.392,.093,.144,0,.024)
            with at(g,x,y-.058,1.827,0,True):
                g.box(glass,0,0,.026,.147,.147,.032,pi/4)
        if build in (_ward,_mint,_kitchen,_sleep):
            x=s*.635*a
            _arch(g,x,y-.05,.587,1.813,.352,.063,.072,frame,12)
            for t in (-.708,-.353,0,.353,.708):
                g.beam('Brass',(x,y-.037,1.822),
                       (x+.582*sin(t*1.59),y-.037,1.82+.35*cos(t*1.59)),.018,5)
            g.box(frame,x,y-.039,1.817,1.286,.134,.079)
            g.box(glass,x,y-.102,2.183,.112,.051,.169)
    g.box(frame,0,y-.075,2.303,2*a-.394,.086,.073)


def dress(room,level,a,b,mid,z):
    build=_PLANS.get((room.i,level))
    if build:
        with at(room.g,0,mid,z):
            _window_heads(room.g,a,b,build)
            build(room.g,a,b)
