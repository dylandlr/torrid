"""Working waterfront stages. Engine coordinates and traffic belong to the caller.

Each pavilion is laid out with its entrance down -Y. Put the two river-side
pavilions on the open bank, then rotate and translate their walk rectangles
along with the buildings. All moving lanes meet in a clear, level cross.
"""
from math import pi, tau, cos, sin
from undercroft import at, arc, gear, tube
from ward_fronts import cut

SIDES=(-1,1)


def path(g,m,points,r=.018,n=6):
    tube(g,m,points,r,n)


def strip(g,m,x,y,z,w,h,thick=.042):
    g.box(m,x,y,z,w,thick,h)


def neon(g,points,m='Red',r=.089,core='Sun'):
    """Painted glass back with a narrow luminous filament facing the street."""
    path(g,m,points,r,8)
    path(g,core,[(x,y-r+.002,z) for x,y,z in points],r*.173,5)


def lens(g,x,y,z,r,light='Window'):
    g.turn(light,x,y,[(.40*r,z-r),(.92*r,z-r*.45),(r,z+.12*r),(.79*r,z+.72*r),(.21*r,z+r)],8)


def fluted(g,x,y,height,red):
    # Cross-grooved casting with horizontal coloured slip rings.
    m='Wine' if red else 'Iron'
    trim='Brass' if red else 'Bronze'
    g.turn(m,x,y,[(.32,0),(.326,.26),(.213,.416),(.19,height-.46),(.31,height-.22),(.31,height)],12)
    for j in range(8):
        t=j*pi/4
        a,b=x+.188*cos(t),y+.188*sin(t)
        g.beam(trim,(a,b,.375),(a,b,height-.391),.024,5)
    for z in (.09,.356,height-.42,height-.21):
        g.turn(trim,x,y,[(.287,z),(.286,z+.076)],12)
    for d in SIDES:
        strip(g,'Red' if red else 'Roof',x,y+d*.21,1.902,.135,1.99)
        strip(g,'Window' if red else 'Opal',x,y+d*.236,1.902,.026,1.78,.018)


class House:
    """Collision helpers operate in the same local frame as the mesh."""
    def __init__(self,g,words,obstacles,west,north):
        self.g=g
        self.words=words
        self.obstacles=obstacles
        self.x=-10 if west else 10
        self.s=1 if north else -1
        self.y=2.48*self.s
        self.inward=(1 if west else -1)*self.s

    def block(self,x,y,w,d):
        a,b=self.x+x*self.s,self.y+y*self.s
        self.obstacles.append([round(a-w/2,4),round(b-d/2,4),
                               round(a+w/2,4),round(b+d/2,4)])

    def solid(self,m,x,y,w,d,h,b=.012):
        self.block(x,y,w,d)
        self.g.box(m,x,y,h/2,w,d,h,0,b)

    def post(self,x,y,h,bright):
        self.block(x,y,.674,.674)
        fluted(self.g,x,y,h,bright)

    def stool(self,x,y,c='Wine'):
        self.block(x,y,.542,.542)
        g=self.g
        g.turn('Iron',x,y,[(.251,.009),(.228,.073),(.062,.134),(.057,.623),(.162,.659)],10)
        g.band('Brass',x,y,.19,.245,.034,.036,10)
        for j in range(3):
            t=tau*j/3
            g.beam('Brass',(x,y,.266),(x+.182*cos(t),y+.182*sin(t),.266),.015,5)
        g.turn(c,x,y,[(.217,.624),(.251,.68),(.249,.735),(.219,.766)],14)
        g.turn('Gold',x,y,[(.253,.655),(.251,.677)],14)


def paper_lamp(g,x,y,top,height=.79,red=True):
    with at(g,x,y,top):
        g.turn('Black',0,0,[(.028,-.191),(.027,0)],7)
        with at(g,0,0,-height):
            g.turn('Red' if red else 'Window',0,0,[(.107,.011),(.19,.069),(.226,.151),(.227,.442),(.199,.555),(.099,.609)],9)
            for h,r in ((.06,.19),(.162,.229),(.451,.228),(.562,.192)):
                g.turn('Wine',0,0,[(r+.005,h), (r+.006,h+.021)],9)
            for h in (0,.591):
                g.turn('Black',0,0,[(.107,h),(.111,h+.056)],8)
            for k in range(3):
                g.turn('Window' if red else 'Wine',0,0,[(.23,.209+.073*k),(.23,.228+.073*k)],9)


def marquee(r,name,sub,w,z,colour='Velvet'):
    g=r.g
    # Plan-view curves at each end of the marquee, with underside lamps.
    with at(g,0,-.284,z):
        g.box('Black',0,.329,.023,w,.86,1.224,0,.073)
        g.box(colour,0,-.098,.14,w-.251,.092,.722)
        strip(g,'Wine',0,-.105,-.329,w-.31,.269,.132)
        for s in SIDES:
            g.turn('Wine',w*s*.496,.284,[(.396,-.56),(.396,.56)],14)
            for d in SIDES:
                g.turn('Gold',w*s*.496,.284,[(.438,d*.568-.062),(.442,d*.568+.02)],14)
                g.box('Gold',0,-.123,d*.556,w,.134,.086)
                g.box('Red',0,-.125,d*.614,w+.32,.122,.052)
            for j in range(7):
                a=pi*j/6
                x=w*s*.496+.394*s*sin(a)
                y=.284-.397*cos(a)
                g.beam('Red',(x,y,-.47),(x,y,.46),.048,7)
        for j in range(26):
            x=w*((j+.5)/26-.5)
            g.turn('Window' if j%3 else 'Sun',x,-.021,[(.052,-.641),(.067,-.577)],7)
        strip(g,'Window',0,-.161,-.18,w-.26,.022,.037)
        r.words(name,0,-.172,.161,0,w-.823,.504)
        r.words(sub,0,-.189,-.361,0,w-.921,.205)


def stage_house(r,cinema):
    """Two marquees with different architecture, audience and performers."""
    g=r.g
    h=5.52 if cinema else 6.17
    dark='Cobalt' if cinema else 'Wine'
    r.solid('Black',0,8.829,14.25,.412,h)
    r.block(0,8.46,12.49,.822)
    for s in SIDES:
        r.block(6.757*s,4.456,.138,8.383)
        r.solid(dark,6.99*s,4.704,.359,8.555,h)
        for y in (.471,4.181,8.292):
            r.post(s*6.56,y,h,True)
        for j in range(5):
            # Satin-covered wall panels under a row of stained-glass lights.
            y=1.135+j*1.523
            g.box('Red' if j==2 else 'Velvet',s*6.788,y,2.199,.058,1.317,3.78)
            g.box('Brass',s*6.748,y,2.411,.041,.076,3.72)
            g.box('Window',s*6.713,y,3.287,.081,.29,.701)
        x=4.873*s
        r.solid('Wood',x,.537,2.891,.538,3.512)
        r.block(x,.43,2.893,.80)
        strip(g,'Brass',x,.249,1.868,2.647,2.795)
        strip(g,dark,x,.216,1.868,2.556,2.707)
        # One-sheet lithographs. Theatre masks over a stylised sunburst.
        with at(g,x,.19,1.962,0,True):
            for k in range(19):
                a=k*pi/19
                g.box('Wine' if cinema else 'Red',0,0,.004,2.309,.041,.016,a)
            g.turn('Black',0,0,[(.867,.022),(.853,.04)],24)
            for t in SIDES:
                with at(g,.33*t,.082*t,.053,-t*.21):
                    cut(g,'Ivory' if t==s else 'Bronze',
                        [(-.324,.386),(-.04,.331),(.312,.398),(.29,-.057),(.058,-.377),
                         (-.069,-.381),(-.272,-.152)],0,.037)
                    for k in SIDES:
                        g.box('Black',k*.146,.16,.047,.15,.059,.021,k*t*.31)
                    path(g,'Wine',[(-.151,-.112,.044),(0,-.112+.068*t,.044),(.151,-.112,.044)],.031,6)
        r.words(('LATE SHOW' if cinema else 'LIVE MUSIC') if s==1 else 'MIDNIGHT',
                x,.143,.808,0,2.04,.197)
    g.box('Black',0,4.58,h,14.592,9.164,.315)
    g.box('Red',0,.619,3.906,14.342,.75,1.149)
    for y in (.157,3.437,6.83):
        arc(g,'Wood',6.42,6.581,3.38,(h-3.59)/6.58,.118,y,20)
        arc(g,'Gold',6.419,6.444,3.38,(h-3.59)/6.58,.066,y-.13,20)
    for j in range(30):
        x=(j-14.5)*.447
        g.box('Wine',x,.212,h-.57,.421,.31,1.023)
        if j%2==0:strip(g,'Gold',x,.048,h-.59,.048,1.056)
    if cinema:
        marquee(r,'BLACK IRIS','THE LAST MATINEE',8.841,3.847,'Cobalt')
        # Open iris over the name, with visible shutter leaves.
        with at(g,0,-.103,5.883,0,True):
            g.turn('Black',0,0,[(1.372,-.116),(1.372,.142)],36)
            for j in range(11):
                with at(g,0,0,.145,j*tau/11):
                    cut(g,'Roof' if j%2 else 'Jade',[(.52,.04),(.795,-.849),
                        (1.185,-.11),(.647,.319)],.014,.027)
            for a,b,m in ((.411,.048,'Opal'),(1.26,.067,'Brass'),(1.351,.027,'Window')):
                g.band(m,0,0,a,.19,b,.049,36)
        # Silent-film screen with an original illustrated moonlit waterfront.
        strip(g,'Brass',0,8.607,2.829,9.782,4.658,.138)
        strip(g,'Cobalt',0,8.5,2.829,9.535,4.416,.11)
        with at(g,-1.04,8.384,3.163,0,True):
            g.turn('Mist',0,0,[(1.484,-.041),(1.484,.01)],36)
        for j in range(23):
            x=(j-11)*.409
            z=.677+1.139*(.5+.5*sin(j*2.035))+.322*cos(j*.57)
            strip(g,'Black',x,8.31,1.198+z/2,.446,z)
            if j%3==0:
                strip(g,'Black',x,8.308,1.379+z,.084,.493)
            for i in range(3):
                strip(g,'Window',x,8.266,1.234+z*(i+.5)/3,.066,.057)
            strip(g,'Opal',x,8.261,.954+.145*sin(j*.963),.272,.037)
        for s in SIDES:
            for row in range(2):
                y=2.812+row*2.045
                r.block(s*3.082,y,3.706,1.015)
                for k in range(4):
                    x=s*(1.729+.904*k)
                    g.box('Wood',x,y,.217,.637,.572,.424)
                    g.box('Wine',x,y,.509,.863,.799,.221,0,.077)
                    g.box('Velvet',x,y-.348,.941,.826,.233,1.142,0,.082)
                    strip(g,'Brass',x,y-.472,1.379,.518,.047)
                    for t in SIDES:
                        g.box('Wood',x+t*.405,y,.659,.082,.666,.311)
    else:
        marquee(r,'RUBY WAKE','CABARET   /   SECOND BELL',9.56,3.833)
        # Red peacock tail above the roofline. Each feather encloses a lamp.
        with at(g,0,.089,4.436,0,True):
            for j in range(17):
                a=(j-8)*.167
                h=2.546+.958*cos(a)
                with at(g,0,0,(j%2)*.05,-a):
                    cut(g,'Red' if j%2 else 'Velvet',[(0,0),(.231,h-.48),(.125,h-.158),
                         (0,h),(-.125,h-.158),(-.231,h-.48)],.014,.087)
                    g.box('Brass',0,h*.503,.12,.052,h*.917,.037)
                    g.turn('Gold',0,h-.439,[(.139,.127),(.148,.168)],10)
                    g.turn('Window',0,h-.439,[(.087,.17),(.087,.185)],10)
            g.turn('Black',0,.199,[(.693,.111),(.693,.291)],24)
            g.band('Sun',0,.199,.589,.294,.041,.029,24)
        strip(g,'Velvet',0,8.522,2.973,12.336,5.868,.151)
        for j in range(27):
            x=(j-13)*.43
            g.turn('Wine' if j%2 else 'Red',x,8.316,[(.237,.129),(.201,5.788)],9)
        for j in range(3):
            points=[(-5.856+3.904*(j+k/15),7.984,5.47-.846*sin(pi*k/15)) for k in range(16)]
            path(g,'Gold',points,.046)
            for x,y,z in points[1:-1:2]:lens(g,x,y,z-.116,.082)
        # Ground-level stage. A stand microphone, upright piano and bench.
        g.box('Wood',0,6.67,.022,11.847,3.677,.041)
        for j in range(18):
            g.box('Window',(j-8.5)*.604,4.94,.058,.24,.08,.054)
        r.block(-.52,6.044,.51,.51)
        g.turn('Black',-.52,6.044,[(.249,.041),(.171,.123),(.026,.178),(.027,1.413)],10)
        g.turn('Brass',-.52,6.044,[(.077,1.39),(.104,1.427),(.1,1.621),(.062,1.668)],10)
        for k in range(4):strip(g,'Black',-.52,5.945,1.46+.04*k,.128,.017)
        r.solid('Black',2.971,7.395,2.568,.612,1.484,.048)
        r.solid('Wood',2.971,6.919,2.568,.39,.814)
        for j in range(35):
            x=1.813+.068*j
            g.box('Ivory',x,6.924,.851,.061,.337,.061)
            if j%7 not in (2,6):g.box('Black',x+.032,6.989,.902,.04,.222,.057)
        strip(g,'Gold',2.971,7.075,1.328,2.512,.042)
        r.stool(2.93,6.119)
        for s in SIDES:
            for j in range(2):
                x=s*(2.339+2.309*j)
                y=2.943+.17*j
                r.block(x,y,1.17,1.17)
                g.turn('Brass',x,y,[(.332,.006),(.112,.156),(.097,.711),(.351,.812)],12)
                g.turn('Wood',x,y,[(.567,.798),(.579,.868)],16)
                g.turn('Red',x,y,[(.058,.867),(.026,1.028),(.139,1.039),(.071,1.183)],10)
                g.turn('Window',x,y,[(.13,1.037),(.121,1.064)],10)
                r.stool(x,y-.813)




def bottles(g,x,y,z,n):
    for j in range(n):
        m=('Green','Wine','Jade','Roof','Bronze','Cobalt','Wood')[j%7]
        a=x+(j-(n-1)/2)*.208
        b=z+.23+.058*sin(j*4.17)
        g.turn(m,a,y,[(.069,z),(.073,b),(.041,b+.033),(.033,b+.121)],6)
        g.turn('Ivory',a,y,[(.076,z+.042),(.076,z+.146)],6)
        g.turn('Gold',a,y,[(.039,b+.11),(.039,b+.147)],6)


def canteen(r,gin):
    g=r.g
    # Open bank on the correct side of the canal. Inner return carries
    # the illustrated price board and the brass service shutter.
    side=r.inward
    paint='Cobalt' if gin else 'Wine'
    trim='Gold' if gin else 'Wood'
    top=4.813 if gin else 4.131
    r.solid('Wood',0,8.811,14.246,.302,top)
    r.solid(paint,side*6.968,6.195,.307,5.124,top)
    for s in SIDES:
        for y in (.486,4.082,8.232):
            r.post(s*6.443,y,top,True)
    # Cantilevered eaves and bent glass with warm pin lights.
    g.box(paint,0,4.436,top,14.719,9.216,.209,0,.039)
    for k in range(20):
        x=(k-9.5)*.726
        if not gin:
            g.box('Wine' if k%4 else 'Wood',x,4.436,top+.145,.707,9.215,.11)
        g.box(trim,x,4.43,top-.161,.069,9.21,.197)
        g.box('Window',x,.86,top-.272,.054,.731,.049)
    for s in SIDES:
        g.box('Black',s*7.234,4.438,top-.194,.174,9.236,.426)
        g.box('Red',s*7.321,4.438,top-.22,.051,9.217,.17)
        g.box('Window',s*7.346,4.438,top-.219,.031,9.217,.027)
        for j in range(5):
            if gin:
                x=s*(3.548+.623*j)
                g.box('Iron',x,.303,3.621,.062,.056,2.137)
                g.box('Brass',x,.303,2.98+.104*j,.093,.097,.83)
            else:
                paper_lamp(g,s*6.455,1.324+j*1.393,top-.119)
    if gin:
        # Jazz bar. Glass stem bends right into a vinyl record and needle.
        marquee(r,'NEEDLE & TIDE','JAZZ   /   SMALL BATCH GIN',7.241,3.792,'Black')
        with at(g,0,-.086,5.892,0,True):
            g.turn('Black',0,0,[(1.468,-.162),(1.468,.116)],36)
            g.turn('Red',0,0,[(.61,.116),(.61,.158)],28)
            for j in range(5):
                g.band('Brass' if j!=4 else 'Opal',0,0,.781+j*.159,.128,.021,.041,34)
            g.turn('Ivory',0,0,[(.125,.159),(.118,.211)],12)
        neon(g,[(-.64,-.624,4.723),(.641,-.624,4.723)],r=.075)
        neon(g,[(0,-.624,4.723),(0,-.624,5.772),(-1.33,-.624,6.726),
                (1.33,-.624,6.726),(0,-.624,5.772)],r=.084)
        neon(g,[(.436,-.759,6.337),(1.54,-.759,7.289)],'Brass',.032,'Mist')
        lens(g,1.183,-.76,6.982,.172,'Red')
        for x in (-1.,1.):
            g.beam('Iron',(x,-.183,6.687),(x,-.647,6.687),.049)
    else:
        marquee(r,'RED LANTERN','HOT NOODLES   /   COLD BEER',9.49,3.522)
        g.box('Black',0,.512,5.091,10.511,.174,1.929)
        # Canal carp sign modelled with red tubing, fins and scales.
        for s in SIDES:
            neon(g,[(-3.96,.296,5.59),(-2.51,.296,5.109),(-1.74,.296,5.104+.348*s),
                    (.02,.296,5.104+.732*s),(1.97,.296,5.104+.669*s),
                    (3.197,.296,5.104+.26*s),(3.595,.296,5.093)],r=.081)
        neon(g,[(-2.418,.116,5.123),(-3.96,.116,4.59),(-3.57,.116,5.09),(-3.96,.116,5.59)],r=.077)
        for j in range(6):
            x=-1.21+j*.483
            neon(g,[(x,.139,4.802),(x-.171,.139,5.11),(x,.139,5.414)],'Brass',.03,'Window')
        lens(g,2.286,.189,5.28,.176,'Window')
        for j in range(13):paper_lamp(g,(j-6)*.938,.645,3.489,.791,j%3!=0)
    # Bar proper and a continuous brass footrest within its rectangle.
    r.block(0,5.266,9.736,1.171)
    g.box(paint,0,5.29,.552,9.441,.856,1.104)
    g.box('Wood',0,5.266,1.121,9.69,1.069,.14,0,.046)
    for j in range(15):
        x=(j-7)*.619
        strip(g,trim,x,4.838,.611,.49,.722)
        strip(g,paint,x,4.791,.611,.416,.607)
        if not gin: strip(g,'Red',x,4.759,.59,.066,.552)
    for z in (.205,1.043):
        g.beam('Brass',(-4.76,4.734,z),(4.76,4.734,z),.039,8)
    for x in (-4.124,-2.74,-1.183,1.183,2.74,4.124):
        r.stool(x,3.828,paint)
        g.turn('Ivory',x,5.132,[(.079,1.195),(.089,1.364)] if gin else [(.112,1.195),(.189,1.298),(.176,1.325)],10)
        if not gin:
            g.turn('Stone',x,5.132,[(.152,1.318),(.152,1.336)],12)
            for j in SIDES:
                g.beam('Wood',(x,5.121,1.328),(x+j*.081,5.256,1.56),.012,5)
    r.solid('Wood',0,8.109,10.616,1.049,1.019)
    r.block(0,8.15,10.641,1.298)
    for s in SIDES:
        x=s*3.273
        for z in (1.058,1.71,2.362):
            g.box('Black',x,8.124,z,3.787,.734,.079)
            bottles(g,x,8.107,z+.041,8)
            strip(g,'Window',x,7.742,z,3.623,.041)
        for j in SIDES:
            strip(g,trim,x+1.946*j,8.143,1.938,.136,2.424,.636)
    strip(g,'Cobalt',0,8.253,2.129,2.474,1.804,.234)
    for j,w in enumerate(('SLOE','GIN','SODA') if gin else ('BROTH','BEER','TEA')):
        r.words(w,0,8.105,2.612-j*.473,0,1.981,.235)
    for j in range(4):
        strip(g,'Brass',0,8.107,2.839-j*.482,2.354,.02)
    if gin:
        r.solid('Velvet',-side*5.934,2.347,1.039,1.741,.836)
        r.solid('Wine',-side*6.265,2.347,.359,1.741,1.238)
    else:
        for h in (1.16,1.55):
            for x in (-.634,.574):
                g.turn('Iron',x,8.125,[(.369,h-.129),(.362,h+.137),(.401,h+.161),(.098,h+.235)],14)
        g.box('Iron',0,8.017,3.26,2.416,.949,.394,0,.055)
        for j in range(15):
            strip(g,'Black',(j-7)*.144,7.524,3.273,.078,.222)


def passing_lights(g):
    for x in (-14.6,-10,-5.65,5.65,10,14.6):
        # Each strand is tied to a front beam above the two sidewalks.
        z=4.863 if x<0 else 4.169
        line=[]
        for j in range(15):
            t=j/14
            line.append((x,2.941-5.882*t,z-.683*sin(pi*t)))
        path(g,'Black',line,.028)
        for j in (4,7,10):
            px,y,h=line[j]
            paper_lamp(g,px,y,h,.763,j!=7)


def badge(g,crow,x,y,z,r=1):
    """Stencilled dock crew emblems, raised in relief on headquarters walls."""
    start=len(g.v)
    with at(g,0,0,0,0,True):
        g.turn('Black',0,0,[(1.019,-.053),(1.019,.025)],12)
        g.band('Gold' if crow else 'Roof',0,0,1.013,.026,.079,.042,12)
        if crow:
            for j in range(4):
                cut(g,'Bronze',[(-.336,.351-.183*j),(-.779,.376-.227*j),
                     (-.32,.147-.217*j),(.066,.029-.153*j)],.03,.032)
            cut(g,'Gold',[(-.376,-.637),(-.134,-.143),(-.361,.133),(-.236,.491),
                 (.107,.659),(.451,.421),(.817,.227),(.327,.159),(.259,-.193),(.446,-.472)],.068,.037)
            cut(g,'Black',[(.012,.427),(.297,.389),(.167,.282)],.106,.031)
            g.turn('Sun',.161,.368,[(.034,.137),(.04,.161)],8)
        else:
            for s in SIDES:
                cut(g,'Roof',[(0,.339),(.296*s,.323),(.598*s,.744),(.691*s,.035),
                   (.381*s,-.169),(.202*s,-.57),(0,-.711)],.05,.037)
                cut(g,'Mist',[(s*.063,.039),(s*.452,.228),(s*.283,.032)],.088,.022)
                cut(g,'Cobalt',[(s*.281,-.219),(s*.609,-.036),(s*.441,-.488)],.088,.022)
            cut(g,'Black',[(-.156,-.327),(.156,-.327),(0,-.518)],.097,.018)
    g.v[start:]=[(x+r*u,y+r*v,z+r*w) for u,v,w in g.v[start:]]


def tag(g,crow,x,y,z):
    # Hand-painted angular wing or triple claw, with overspray and runs.
    lines=([(-1,.42),(.268,.16),(-.749,.023),(.463,-.166),(-.311,-.41),(.92,-.394)],
           [(-.71,.519),(-.131,-.451),(-.17,.303),(.453,-.417),(.34,.32),(.92,-.274)])
    m='Canvas' if crow else 'Opal'
    points=lines[0 if crow else 1]
    path(g,m,[(x+a,y,z+b) for a,b in points],.049,5)
    for i,(a,b) in enumerate(points[1::2]):
        strip(g,m,x+a,y,z+b-.088,.027,.172+.095*i,.026)
    for j in range(11):
        strip(g,m,x+.94*sin(j*5.16),y,z+.476*cos(j*1.95),.026,.035,.018)


def boxcar(r,x,y,w,crow,stack=1):
    g=r.g
    m='Porphyry' if crow else 'Cobalt'
    r.block(x,y,w+.17,2.422)
    for level in range(stack):
        with at(g,x,y,2.172*level):
            g.box(m,0,0,1.09,w,2.054,2.099,0,.023)
            for s in SIDES:
                for k in range(14):
                    g.box('Bronze' if crow else 'Iron',w*(k-6.5)/14,1.035*s,1.114,.077,.086,1.887)
                for d in SIDES:
                    g.box('Iron',d*(w/2-.038),s,1.075,.16,.16,2.142)
                    for z in (.104,2.091):
                        g.box('Gold' if crow else 'Roof',d*(w/2-.044),s,z,.175,.193,.173)
                for z in (.152,2.037):
                    g.box('Black',0,1.034*s,z,w,.137,.161)
                for d in SIDES:
                    g.box('Iron',s*(w/2+.007),.463*d,1.082,.024,.866,1.848)
                    g.box('Brass',s*(w/2+.034),.246*d,1.078,.043,.047,1.794)
            if level==0:
                tag(g,crow,.216,-1.133,1.212)
            else:
                r.words('QUAY  12' if crow else 'DRY DOCK',0,-1.101,1.063,0,w*.76,.48)


def truss(g,a,b,z,h,light):
    # Riveted parallel girders with a Warren lattice between the two flanges.
    for d in SIDES:
        g.box('Iron',(a+b)/2,0,z+d*h/2,b-a+.16,.364,.127)
        g.box('Brass',(a+b)/2,-.181,z+d*h/2,b-a+.114,.063,.057)
    steps=max(5,int((b-a)/.802))
    for k in range(steps):
        x=a+(b-a)*k/steps
        t=(-1)**k*h*.5
        g.beam('Bronze',(x,0,z+t),(x+(b-a)/steps,0,z-t),.071,5)
        if k%4==1:
            g.box(light,x,0,z-h/2-.089,.568,.141,.054)


def turbine(g,x,y,z,crow):
    """A concentric cargo-drive stator with individual copper windings."""
    with at(g,x,y,z,0,True):
        g.turn('Black',0,0,[(1.413,-.301),(1.51,.096)],24)
        gear(g,1.472,.131,.152,.191,21,'Iron',.134)
        g.band('Brass',0,0,1.204,.134,.106,.204,24)
        g.band('Window' if crow else 'Opal',0,0,1.27,.136,.036,.174,32)
        for j in range(16):
            a=j*tau/16
            with at(g,0,0,.186,a):
                cut(g,'Bronze' if j%2 else 'Roof',[(.275,-.076),(.988,-.305),
                     (1.064,-.153),(.582,.07),(.26,.096)],0,.114)
                g.box('Gold',1.404,0,.121,.129,.127,.132,.78)
        g.turn('Iron',0,0,[(.374,.171),(.389,.378),(.273,.47)],16)
        g.turn('Window' if crow else 'Glow',0,0,[(.195,.464),(.182,.49)],12)
        g.turn('Black',0,0,[(.146,.485),(.132,.532)],12)


def yard(r,crow):
    g=r.g
    paint='Bronze' if crow else 'Roof'
    light='Window' if crow else 'Opal'
    h=7.85 if crow else 5.29
    for s in SIDES:
        for y in (.512,7.963):
            x=s*6.334
            r.block(x,y,1.261,1.304)
            g.box('Basalt',x,y,.304,1.157,1.213,.589,0,.082)
            for t in SIDES:
                g.box('Iron',x+.304*t,y,h*.49,.234,.494,h*.98)
            for k in range(7):
                t=.756+(h-.853)*k/7
                g.beam(paint,(x-.311*(-1)**k,y,t),(x+.311*(-1)**k,y,t+(h-.853)/7),.076,5)
            for k in range(6):
                g.box('Canvas' if k%2==0 else 'Black',x+(k-2.5)*.172,y-.616,.311,.168,.036,.207)
        with at(g,s*6.334,4.227,0,pi/2):
            truss(g,-3.83,3.83,h-.434,.883,light)
    for y in (.49,7.944):
        with at(g,0,y):
            truss(g,-6.879,6.879,h-.437,.852,light)
    boxcar(r,-3.561 if crow else 3.561,7.629,4.062,crow,2 if crow else 1)
    if crow:
        boxcar(r,-4.712,3.837,3.155,crow)
        # Travelling rail hoist. Load and gantry stay above the entire walkable bay.
        for s in SIDES:
            x=1.644+s*.847
            g.box('Iron',x,4.231,h+.139,.216,8.162,.252)
            for y in (.51,7.947):
                with at(g,x,y,h+.225,0,True):
                    g.turn('Bronze',0,0,[(.368,-.143),(.371,.139)],14)
                    g.turn('Iron',0,0,[(.21,.14),(.184,.201)],12)
            for y in (3.685,4.849):
                g.beam('Black',(x,y,h),(x,y,4.571),.044,6)
        g.box('Porphyry',1.644,4.267,h,2.399,2.143,1.102,0,.091)
        g.box('Black',1.644,4.267,4.634,2.232,1.659,.261)
        g.box('Wood',1.644,4.267,3.805,2.044,1.516,1.422)
        for j in range(9):
            g.box(paint,1.644+(j-4)*.234,3.479,3.845,.047,.09,1.416)
        for s in SIDES:
            g.box('Iron',1.644+.823*s,4.267,3.881,.161,1.687,1.726)
        g.box(light,1.644,4.263,3.063,1.428,.71,.056)
        badge(g,True,1.644,3.413,3.839,.579)
        r.block(3.234,7.693,3.692,1.721)
        g.box('Iron',3.234,7.693,.558,3.538,1.518,1.112)
        turbine(g,3.234,7.633,1.889,True)
    else:
        # Service pit. A rimmed drive in its fork, a coolant bank and hoist.
        r.block(-2.891,6.604,4.713,2.758)
        g.box('Iron',-2.891,6.609,.337,4.462,2.496,.643,0,.07)
        for s in SIDES:
            g.box('Slate',-2.891+1.663*s,6.608,1.621,.328,.833,2.639)
            g.turn('Bronze',-2.891+1.816*s,6.207,[(.245,.65),(.228,2.163)],10)
        turbine(g,-2.891,6.37,2.202,False)
        for j in range(4):
            x=2.232+.827*j
            r.block(x,4.666,.811,.882)
            g.turn('Iron',x,4.666,[(.389,0),(.374,1.819),(.251,2.129),(.077,2.21)],12)
            for h0 in (.35,.588,1.231,1.465):
                g.turn(paint,x,4.666,[(.402,h0),(.402,h0+.082)],10)
            strip(g,'Opal',x,4.282,.93,.126,.382)
            path(g,'Bronze',[(x,4.666,2.192),(x,4.666,2.552),(x,5.653,3.193),(x,7.745,3.193)],.078)
        g.box('Iron',3.49,7.771,3.189,3.413,.265,.389)
        for s in SIDES:
            g.box('Bronze',3.49+1.41*s,7.772,2.581,.119,.194,1.17)
    x=3.861 if crow else -3.861
    strip(g,'Black',x,.139,h-.451,3.953,.974,.14)
    r.words('NORTH  /  12' if crow else 'SERVICE  /  09',x,.023,h-.455,0,3.542,.459)


def masthead(g,crow,h):
    """Crew ensigns fabricated from salvaged flywheels and brake fins."""
    light='Window' if crow else 'Opal'
    coat='Gold' if crow else 'Roof'
    with at(g,0,.689,h+.136):
        g.box('Iron',0,0,.126,4.483,1.316,.371,0,.049)
        for s in SIDES:
            g.beam('Bronze',(s*1.648,0,.202),(s*.55,0,1.503),.131,8)
            g.box('Black',s*1.527,0,.357,.813,.819,.295,0,.072)
        with at(g,0,-.017,1.606,0,True):
            gear(g,1.51,-.22,.37,.247,18,'Bronze' if crow else 'Iron',.206)
            g.band(light,0,0,1.378,.171,.071,.015,36)
            for s in SIDES:
                for j in range(6):
                    t=.163*j
                    x=s*(1.061+.092*j)
                    with at(g,x,.279*j-.879,-.408):
                        if crow:
                            # Staggered swept crown pinions.
                            d=2.413+t
                            cut(g,'Brass' if j%2 else 'Gold',[(0,0),(s*d,.398),
                                (s*(d+.52),.967+t*.38),(.649*s,.279)],0,.14)
                            path(g,light,[(s*.618,.169,.149),(s*d,.501,.149),
                                       (s*(d+.216),.711,.149)],.021,5)
                        else:
                            # Slotted exhaust pipes fan out from the valve gear.
                            v=2.36-.209*j
                            g.box('Roof',s*v*.5,0,0,v,.233,.24)
                            g.box('Black',s*v,0,.016,.388,.269,.314)
                            g.box('Opal',s*v,0,.176,.281,.066,.029)
                        g.turn('Iron',.481*s,.024,[(.103,.151),(.099,.223)],8)
        badge(g,crow,0,-.319,1.606,1.246)
        for s in SIDES:
            for k in range(2):
                path(g,'Iron',[(s*1.32,.156,1.081+.278*k),(s*2.663,.193,.8+.25*k),
                    (s*3.837,.246,.596+.26*k),(s*4.272,.391,.354),(s*4.272,.546,-.093)],.079)


def headquarters(r,crow):
    g=r.g
    wall='Porphyry' if crow else 'Cobalt'
    trim='Bronze' if crow else 'Roof'
    light='Window' if crow else 'Opal'
    h=5.647 if crow else 4.641
    masthead(g,crow,h)
    # Union hall and the Hounds' workshop, joined to the front with a deep
    # weather hood. Door leaves open fully onto the inside of the walls.
    r.solid(wall,0,8.776,14.307,.279,h)
    for s in SIDES:
        r.solid('Slate',s*6.95,4.549,.386,8.733,h)
        r.solid(wall,s*4.869,.489,4.216,.461,h)
        r.block(s*4.88,.487,4.661,1.228)
        r.post(s*2.646,.383,3.738,False)
        for y in (3.061,5.781,8.13):
            r.post(s*6.521,y,h,False)
        strip(g,'Iron',s*4.866,.236,1.641,3.619,2.736,.133)
        for j in range(14):
            z=.538+.177*j
            strip(g,'Slate',s*4.863,.144,z,3.392,.163,.095)
            strip(g,'Black',s*4.863,.091,z-.058,3.379,.029)
        if s==1:
            badge(g,crow,s*4.821,.073,1.768,1.106)
        else:
            tag(g,crow,s*4.895,.033,1.872)
            r.words('CROWS' if crow else 'HOUNDS',s*4.859,.009,.923,0,2.479,.347)
        strip(g,'Black',s*4.904,.183,3.776,3.86,.79,.215)
        for j in range(7):
            strip(g,light,s*4.904+(j-3)*.514,.048,3.794,.455,.455)
        # Service worktops and dispatch panels inside.
        x=s*5.667
        r.block(x,4.61,1.304,3.716)
        g.box('Iron',x,4.61,.522,1.092,3.636,1.01)
        g.box(trim,x,4.61,1.022,1.253,3.654,.148,0,.025)
        for j in range(4):
            y=3.273+.873*j
            g.box('Black',x+.29*s,y,1.512,.287,.82,.81)
            g.box(light,x+.14*s,y,1.462,.032,.657,.526)
            for k in range(4):
                g.box('Cobalt',x+.12*s,y+.049*k,1.313+.081*k,.019,.47-.077*k,.034)
            for k in range(5):
                g.box('Brass',x-.292*s,y+(k-2)*.119,1.126,.091,.074,.08)
    g.box('Black',0,4.37,h,14.389,9.218,.228,0,.035)
    g.box('Iron',0,.494,(h+3.013)/2,14.361,.631,h-3.013)
    for j in range(5):
        g.box('Iron',0,1.224+j*1.721,h-.186,13.999,.167,.271)
        g.box(light,0,1.22+j*1.721,h-.338,3.449,.116,.059)
    strip(g,'Black',0,-.214,3.758,5.539,1.307,.847)
    for j in SIDES:
        strip(g,trim,0,-.669,3.76+.592*j,5.658,.107,.12)
        strip(g,light,0,-.741,3.763+.512*j,5.476,.031,.028)
    r.words('GILT CROWS' if crow else 'TIDE HOUNDS',0,-.687,3.85,0,5.049,.534)
    r.words('FREIGHT UNION' if crow else 'NIGHT CREW',0,-.699,3.391,0,4.168,.212)
    for j in range(4):
        strip(g,trim,0,8.564,1.521+.646*j,12.834,.116,.135)
    r.block(0,8.379,13.014,.537)
    badge(g,crow,0,8.429,2.941,1.648)
    # Suspended forked array wired to the dispatch table below.
    x=-3.209 if crow else 3.209
    g.box('Basalt',x,4.746,h+.263,2.74,2.316,.471,0,.029)
    for j in range(3):
        u=x+(j-1)*.803
        z=h+1.725+.978*(j==1)
        g.turn('Iron',u,4.665,[(.294,h+.291),(.317,h+.951),(.074,h+1.234),(.065,z)],10)
        for k in range(6):
            g.turn(trim,u,4.665,[(.352,h+.541+.092*k),(.352,h+.58+.092*k)],10)
        lens(g,u,4.665,z,.131,light)
    with at(g,x,3.947,h+2.451,.378,True):
        g.band(trim,0,0,1.282,-.082,.095,.17,24)
        for j in range(7):
            g.box('Iron',0,0,0,2.471,.047,.071,pi*j/7)
        g.turn('Black',0,0,[(.39,-.19),(.251,.123)],12)
        g.turn(light,0,0,[(.177,.124),(.139,.176)],10)
        g.box('Iron',0,-1.23,-.19,.193,1.756,.22)
    # Signal table with a raised map of three docks and the island channel.
    r.block(0,5.146,3.362,2.421)
    g.box('Iron',0,5.146,.531,2.453,1.573,1.044)
    g.box(trim,0,5.146,1.022,3.326,2.366,.181,0,.065)
    g.box('Black',0,5.146,1.116,3.091,2.217,.064)
    for j in range(9):
        g.box('Roof',0,5.146+.229*(j-4),1.158,2.878,.014,.021)
    for k in range(13):
        g.box('Roof',.22*(k-6),5.146,1.158,.013,1.936,.021)
    for s in SIDES:
        for j in range(3):
            for t in range(3):
                x=s*(.349+.391*t)
                y=4.49+.661*j
                a=.19+.091*sin(j*2+t+2*s)
                g.box('Cobalt',x,y,1.16+a/2,.303,.437,a)
                g.box(light,x,y,1.183+a,.264,.408,.039)
        r.stool(s*2.438,5.146,'Cobalt' if crow else 'Wine')
    for j in range(3):
        g.turn('Brass',0,4.618+.516*j,[(.078,1.148),(.076,1.629+.107*j)],8)
    for z in (2.82,3.061):
        g.band('Iron',0,5.146,1.656,z,.109,.117,24)
        g.band(light,0,5.146,1.658,z+.036,.022,.031,24)
    for k in range(6):
        x=1.602*cos(k*pi/3)
        y=5.146+1.602*sin(k*pi/3)
        g.beam('Black',(x,y,2.861),(x,y,h),.033,6)


def gantry(g,words):
    # Elevated freight crossover. Both sides attach at the real gantry heads,
    # without adding a post to the drivable right of way.
    for x in (-16.334,-3.666):
        with at(g,x,0,0,pi/2):
            truss(g,-3.024,3.024,4.523,.886,'Window')
        for j in range(3):
            pts=[]
            for k in range(11):
                f=k/10
                pts.append((x-.12+j*.12,2.92-5.84*f,4.111-(.38+j*.137)*sin(pi*f)))
            path(g,'Black',pts,.03,5)
    with at(g,-3.667,0,4.567,pi/2):
        strip(g,'Black',0,-.254,0,4.729,1.055,.201)
        words('FREIGHT',0,-.373,.103,0,4.315,.508)
        strip(g,'Window',0,-.372,-.299,4.45,.039,.021)
    for x in (3.051,16.949):
        for j in range(3):
            path(g,'Iron',[(x+j*.083,2.931-.586*k,4.176-.26*j-.512*sin(pi*k/10))
                           for k in range(11)],.021,5)


def dress(g,i,words):
    """Append one district without baking, creating lights or changing metadata."""
    walls=[]
    if i not in (4,5): return walls
    for north in (True,False):
        for west in (True,False):
            room=House(g,words,walls,west,north)
            with at(g,room.x,room.y,0,0 if north else pi):
                if i==4:
                    if west: stage_house(room,not north)
                    else: canteen(room,north)
                else:
                    if west: yard(room,north)
                    else: headquarters(room,north)
    if i==4:passing_lights(g)
    else:gantry(g,words)
    return walls

