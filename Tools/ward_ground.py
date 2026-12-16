"""Heel-safe castings and edge stones for the two streets of each quarter.

Call dress(g, d) before closing the WdsQuarter batch, after ward_lanes.span.
Coordinates in metres. No ground decal, collision, navigation or random state
is taken from the city. All castings use existing material slots.
"""
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

from undercroft import at

# Local aggregate, second course, cast lip, enamel, highlights.
PALETTES = (
    ("Marble", "Slate", "Brass", "Cobalt", "Ivory"),
    ("Lichen", "Cypress", "Bronze", "Green", "Lime"),
    ("Slate", "Ash", "Brass", "Black", "Gold"),
    ("Porphyry", "Slate", "Bronze", "Jade", "Marble"),
    ("Ash", "Shale", "Bronze", "Cobalt", "Roof"),
    ("Stone", "Marble", "Brass", "Porphyry", "Ivory"),
)
SIDES = (-1, 1)


def dress(g, d):
    stone, dark, lip, enamel, bright = PALETTES[d]
    rng = Random(31781 + 191*d)
    pick, roll = rng.choice, rng.uniform

    def face(m,z,*xy):
        # Clockwise relief patterns also need an upward normal in the engine.
        signed = sum(a*e-b*c for (a,b),(c,e) in zip(xy,xy[1:]+xy[:1]))
        if signed < 0:
            xy = xy[::-1]
        g.quad(m,*[(x,y,z) for x,y in xy])

    def disc(m,x,y,z,r,n=12):
        face(m,z,*[(x+r*cos(t),y+r*sin(t)) for t in (j*tau/n for j in range(n))])

    def tab(m,x,y,z,w,h,a=0):
        c,s=cos(a),sin(a)
        face(m,z,*[(x+c*u-s*v,y+s*u+c*v) for u,v in
                   ((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2))])

    def line(m,z,w,path):
        for k,((x,y),(u,v)) in enumerate(zip(path,path[1:])):
            tab(m,(x+u)*.5,(y+v)*.5,z+.00023*(k%2),hypot(u-x,v-y)+w*.38,w,atan2(v-y,u-x))

    def arc(m,x,y,z,r,w,start=0,end=tau,n=24):
        p=g.points((x+rr*cos(a),y+rr*sin(a),z)
                   for a in (start+(end-start)*j/n for j in range(n+1))
                   for rr in (r-w,r))
        for i in range(p,p+2*n,2):
            g.face(m,i,i+1,i+3,i+2)

    def catchment():
        # Twelve individual voussoirs. The outer surface is pitched inward
        # and the grating sits below the outer bevel to catch runoff.
        for j in range(12):
            a=(j+.026)*tau/12
            b=(j+.974)*tau/12
            h=roll(.032,.038)
            radius=roll(.629,.654)
            m=pick((stone,stone,dark,"Slate"))
            points=[(r*cos(t),r*sin(t),z) for r,z in
                    ((radius,.003),(radius,h-.007),(radius-.019,h),(.515,.028),(.512,.011))
                    for t in (a,b)]
            q=g.points(points)
            for k in range(4):
                i=q+2*k
                g.face("Slate" if k==1 else m,i,i+1,i+3,i+2)
            g.face(m,q,q+2,q+4,q+6,q+8)
            g.face(m,q+9,q+7,q+5,q+3,q+1)
            if j%3==1:
                t=(a+b)*.5
                tab(lip,.571*cos(t),.571*sin(t),.037,.072,.017,t)
        g.turn("Iron",0,0,[(.51,.002),(.508,.025),(.49,.032)],36)
        arc(lip,0,0,.0338,.487,.016,n=36)
        arc("Black",0,0,.034,.469,.108,n=36)
        # Curved vent slots, divided by fasteners at quarter turns.
        for j in range(24):
            a=tau*j/24
            c,s=cos(a),sin(a)
            if j%6:
                tab("Iron",.416*c,.416*s,.036,.126,.035,a+.271)
                tab(lip,.414*c,.414*s,.037,.101,.009,a+.271)
            else:
                disc("Iron",.416*c,.416*s,.036,.059,8)
                disc(lip,.416*c,.416*s,.038,.042,6)
                tab("Black",.416*c,.416*s,.039,.048,.011,a+.62)
        disc(enamel,0,0,.035,.349,36)
        arc(lip,0,0,.037,.362,.024,n=36)

        # The grate's central web depicts the trade above it. Broken lines,
        # recessed fields and contrasting rims still read under grazing light.
        if d==0:  # Attendants' pair of laurel branches and porcelain cross.
            tab("Ivory",0,0,.038,.273,.091)
            tab("Ivory",0,0,.0387,.091,.291)
            for side in SIDES:
                path=[]
                for k in range(9):
                    t=-1.391+k*.274
                    x,y=side*.221*cos(t),.25*sin(t)
                    path.append((x,y))
                    if k%2==1:
                        tab(lip,x+side*.024,y+.029,.04,.081,.029,side*.869)
                        tab(lip,x-side*.022,y+.027,.04,.061,.024,-side*.989)
                line(lip,.039,.014,path)
            disc(lip,0,.246,.04,.032,10)
        elif d==1:  # A pear cut open on the stem, with a pair of seeds.
            fruit=[(0,.19),(-.071,.167),(-.106,.086),(-.159,.013),(-.189,-.077),
                   (-.163,-.171),(-.081,-.231),(0,-.217),(.093,-.223),(.181,-.159),
                   (.198,-.054),(.156,.032),(.097,.097),(.072,.165)]
            face(bright,.038,*fruit)
            line("Cypress",.039,.021,[(0,.153),(.029,.221),(.079,.261)])
            face("Ivory",.04,(.036,.211),(-.079,.264),(-.17,.247),(-.086,.209))
            for s in SIDES:
                tab("Cypress",s*.041,-.058,.04,.079,.036,s*1.126)
            arc("Ivory",.023,-.065,.039,.136,.013,-1.307,.266,7)
        elif d==2:  # A governor wheel around a square-hubbed axle.
            arc(lip,0,0,.038,.23,.051,n=24)
            for k in range(12):
                a=k*tau/12
                tab(lip,.254*cos(a),.254*sin(a),.039,.077,.068,a)
                if k%2==0:
                    tab("Bronze",.133*cos(a),.133*sin(a),.04,.155,.041,a+.132)
            disc("Gold",0,0,.041,.091,12)
            tab("Iron",0,0,.042,.092,.092,.261)
        elif d==3:  # Shuttle among interlacing warp and weft.
            for j in range(-3,4):
                x=.064*j
                h=.544-.031*abs(j)
                tab("Black",x,0,.038,.043,h)
                for k in range(-3,4):
                    if k*k+j*j>16:continue
                    tab(lip if (j+k)%2 else "Ivory",x,.064*k,.039,
                        .04 if (j+k)%2 else .064,.064 if (j+k)%2 else .038)
            with at(g,0,0,0,.554):
                face("Wine",.041,(-.313,0),(-.143,-.068),(.166,-.068),
                     (.313,0),(.133,.068),(-.154,.068))
                tab("Gold",0,0,.042,.295,.029)
        elif d==4:  # A sail above the three flood levels of the old quay.
            face("Ivory",.039,(-.017,.255),(-.206,-.021),(-.02,.011))
            face("Roof",.039,(.018,.198),(.164,.035),(.018,.011))
            tab(lip,0,.109,.04,.016,.313)
            face(lip,.041,(-.263,-.047),(.245,-.047),(.147,-.117),(-.181,-.117))
            for j in range(3):
                n=5-j
                line(bright,.039,.017,[(i*.046,-.153-.044*j+.016*sin(i*1.4+j))
                                        for i in range(-n,n+1)])
        else:  # A plumb bob and pans of the public scales.
            tab("Gold",0,-.021,.039,.021,.455)
            tab(lip,0,-.247,.039,.161,.027)
            tab("Ivory",0,.104,.04,.518,.027,.123)
            disc("Gold",0,.201,.04,.05)
            for s in SIDES:
                u=s*.172
                v=s*.022
                line("Ivory",.039,.012,[(u-.084,v-.091),(u,v+.102),(u+.084,v-.091)])
                face("Gold",.04,(u-.096,v-.091),(u-.044,v-.146),
                     (u+.039,v-.146),(u+.096,v-.091))

    def chipped_sill(y0,y1):
        # Preserve the slight difference in texture between the rough face
        # and the rounded, polished edge of a rain-darkened slab.
        y0+=.007
        y1-=.008
        h=roll(.029,.051)
        w=roll(.138,.161)
        scab=roll(.024,.083)
        corner=roll(.012,.067)
        dent=roll(.29,.65)
        ym=y0+(y1-y0)*dent
        edge=[(-w+corner,y0),(w-.027,y0),(w,y0+.029),(w,ym-.07),
              (w-scab,ym),(w,ym+.047),(w,y1-.04),(w-.04,y1),
              (-w+.056,y1),(-w,y1-.047),(-w,y0+corner)]
        m=pick((stone,dark,dark,"Slate"))
        q=g.points([(x,y,.003) for x,y in edge]+
                   [(.901*x,y*.957+(y0+y1)*.0215,h-.036*x) for x,y in edge])
        n=len(edge)
        g.strip(m,q,n)
        g.face(m,*range(q+n,q+2*n))
        # Uneven lip of wet stone follows a short section of the edge.
        y=roll(y0+.09,ym-.012)
        face("Iron",h+.008,(-w*.876,y0+.042),(-w*.436,y0+.061),
             (-w*.791,y),(-w*.862,y1-.132))
        if scab>.052:
            face("Slate",h+.002,(w*.226,ym-.029),(w*.562,ym-.061),
                 ((w-scab)*.799,ym),(.313*w,ym+.041))
        # Split lines in the face of the stone stay on the bevel. Individual
        # flecks of rain caught in the outer lip run towards the chip.
        if corner>.032:
            u=ym+.029
            a=(w-scab)*.772
            line("Basalt",h+.007,.006,[(a,ym),(.032,u),(-.023,u-.021),(-.043,u+.039)])
        if w>.143:
            p=g.points([(w*a,y0+b*(y1-y0),h+.0007) for a,b in
                        ((.357,.121),(.801,.141),(.711,.215),(.551,.267),
                         (.318,.207),(.246,.164))])
            g.face("Cobalt",*range(p,p+6))
            tab("Roof",w*.524,y0+.177*(y1-y0),h+.002,.019,.008,-.232)
        # An occasional bronze cramp bridges a loose end.
        if rng.random()<.205:
            tab(lip,-.022,y1-.109,h+.004,.146,.018)
            for s in SIDES:
                disc("Black",-.022+.057*s,y1-.109,h+.006,.015,6)

    def scupper(y):
        # Inset inspection slots follow the town conduits down the two
        # long walks. Cast ribs sit 4 cm above the original street datum.
        g.box("Iron",0,y,.016,.338,.796,.032,0,.009)
        tab("Black",0,y,.033,.277,.717)
        for k in range(8):
            v=y+(k-3.5)*.087
            skew=.021 if d%2 else -.017
            q=g.points((x,v+dy+t,z) for dy,z in
                       ((-.025,.033),(-.018,.043),(.014,.043),(.021,.033))
                       for x,t in ((-.138,-skew),(.138,skew)))
            g.face("Iron",q,q+1,q+3,q+2)
            g.face("Iron",q+2,q+3,q+5,q+4)
            g.face(lip,q+4,q+5,q+7,q+6)
            face(lip,.044,(-.133,v+.006-skew),(.133,v+.006+skew),
                 (.133,v+.012+skew),(-.133,v+.012-skew))
        for s in SIDES:
            tab(lip,s*.148,y,.035,.011,.734)
            for n in SIDES:
                disc("Brass",s*.113,y+n*.369,.035,.017,6)
        # Water-polished lower rim and two verdigris flanges.
        for n in SIDES:
            v=y+n*.261
            face("Roof",.034,(-.155,v-.031),(-.116,v-.028),(-.116,v+.029),(-.154,v+.032))

    def edge_course():
        # Three short runs follow the existing margins at the bases of the
        # houses. Gaps line up with the inspection covers, not with a door.
        for k,(lo,hi) in enumerate(((4.937,7.246),(8.065,10.923),(11.741,12.872))):
            n=(4,5,2)[k]
            bounds=[lo]+[lo+(hi-lo)*j/n+roll(-.119,.119) for j in range(1,n)]+[hi]
            for a,b in zip(bounds,bounds[1:]):
                chipped_sill(a,b)
        scupper(7.655)
        scupper(11.332)

    def tucked_vial(x,y,a):
        # A stoppered vial lying at the edge of the hospital's yard.
        with at(g,x,y,.047,a):
            g.beam("Jade",(-.123,0,0),(.068,0,0),.041,9)
            g.beam("Cobalt",(-.038,0,0),(.023,0,0),.043,9)
            g.beam("Jade",(.068,0,0),(.106,0,0),.024,8)
            g.beam("Bronze",(.103,0,0),(.132,0,0),.029,8)
            # Caps on both ends are important at eye level.
            for xx,r,m,side in ((-.123,.041,"Jade",-1),(.132,.029,"Bronze",1)):
                g.quad(m,*[(xx,r*cos(t),r*sin(t)) for t in (side*j*tau/9 for j in range(9))])

    def wood_chip(x,y,a,mat):
        c,s=cos(a),sin(a)
        r=roll(.059,.116)
        q=g.points((x+r*(u*c-v*s),y+r*(u*s+v*c),.014+r*z) for u,v,z in
                   ((-1,0,.051),(-.24,-.269,.146),(.663,-.164,.071),
                    (1,0,.144),(.583,.238,.282),(-.244,.316,.124),(.101,.027,.345)))
        for k in range(6):
            g.face(mat,q+k,q+(k+1)%6,q+6)

    def sundries(outer):
        # One small cluster per side of each district. They occupy the dead
        # corners beside the pilasters, off the straight approach routes.
        if d==0:
            if not outer:
                tucked_vial(-.138,.069,-.63)
                tucked_vial(.131,-.037,2.114)
                g.band("Brass",-.056,-.117,.031,.013,.011,.014,9)
                for j in range(3):
                    disc("Ivory",roll(-.254,-.136),roll(-.198,-.119),.016+j*.001,.022,7)
            else:
                # A chipped blue-enamel medicine tray.
                g.box("Cobalt",0,0,.028,.413,.324,.031,0,.013)
                tab("Ivory",0,0,.045,.369,.275)
                for k in range(2):
                    tab("Marble",.014*k,.013,.047+k*.004,.301,.174,k*.233-.23)
                g.beam("Iron",(-.152,-.053,.061),(.127,.069,.061),.012,6)
                disc("Brass",.135,.071,.068,.037,9)
        elif d==1:
            if not outer:
                # Pear cores, pips, cut ends and a spiral twist of peel.
                for x,y,a in ((-.143,-.113,.738),(.017,.038,2.713)):
                    with at(g,x,y,0,a):
                        g.turn("Green",0,0,[(.041,.012),(.083,.031),(.077,.067)],10)
                        disc("Ivory",0,0,.069,.067,12)
                        for s in SIDES:
                            tab("Wood",s*.017,0,.071,.013,.024,.414*s)
                arc("Lime",.167,-.097,.014,.105,.014,.17,5.43,18)
                for j in range(5):
                    wood_chip(roll(-.235,.173),roll(.147,.236),roll(0,pi),pick(("Lime","Green")))
            else:
                # Short stakes, the remains of a seedling marker and twine.
                for k in range(4):
                    g.box("Wood",-.019+k*.017,-.094+.062*k,.031,.422,.035,.034,.122)
                for i in range(3):
                    arc("Canvas",.113,.113,.026+i*.002,.133-.022*i,.014,.436,5.721,14)
                tab("Marble",-.136,-.139,.051,.191,.122,-.28)
                for k in range(3):
                    tab("Cypress",-.133,-.161+.023*k,.053,.112,.007,-.28)
        elif d==2:
            if not outer:
                # A few spent brass curls from the workshop floor.
                for x,y,a,r in ((-.119,.094,.32,.11),(.126,-.113,.615,.078),(.091,.118,1.212,.063)):
                    with at(g,x,y,0,a):
                        n=25
                        q=g.points(((r*(1.-.629*u)+dr)*cos(u*3.59*pi),
                                    (r*(1.-.629*u)+dr)*sin(u*3.59*pi),
                                    .019+.034*u+.011*sin(8*u)) for u in
                                   (j/n for j in range(n+1)) for dr in (-.009,.009))
                        for k in range(n):
                            j=q+k*2
                            g.face("Brass",j,j+1,j+3,j+2)
            else:
                # Cast bearing washers, setting tongs and a loose rivet.
                for x,y,r in ((-.18,.078,.081),(-.029,.053,.047),(.122,.021,.063)):
                    g.band("Bronze",x,y,r,.013,r*.391,.025,11)
                for side in SIDES:
                    g.beam("Iron",(-.194,-.124+side*.061,.024),(.196,-.145-side*.032,.035),
                           .013,6)
                g.turn("Gold",.063,-.139,[(.016,.013),(.016,.062),(.029,.063),(.03,.072)],7)
        elif d==3:
            # Wet offcuts held down by a carved shuttle or a handful of pins.
            for k,mat in enumerate(("Wine","Jade","Cobalt")):
                with at(g,.027*k,-.101+.089*k,.014+k*.005,k*.142-.282):
                    face(mat,0,(-.236,-.047),(.168,-.047),(.223,-.024),(.184,.032),(-.234,.053))
                    tab("Ivory",-.054,-.026,.001,.336,.007)
                    for j in range(6):
                        tab(mat,-.249,-.041+.016*j,.002,.063,.008,roll(-.37,.37))
            if not outer:
                with at(g,-.04,0,.04,.76):
                    face("Wood",0,(-.169,0),(-.085,-.043),(.095,-.043),(.179,0),(.098,.047),(-.086,.043))
                    tab("Canvas",0,0,.002,.134,.041)
            else:
                for x,y in ((-.131,.045),(.021,-.08),(.125,.102)):
                    g.beam("Iron",(x-.053,y-.031,.035),(x+.061,y+.037,.035),.006,5)
                    disc("Gold",x+.061,y+.037,.041,.012,7)
        elif d==4:
            if not outer:
                # A mended, cork-weighted corner of a fishing net.
                with at(g,0,0,0,.438):
                    for k in range(-3,4):
                        tab("Wood",0,.063*k,.019,.469,.011)
                        tab("Canvas",.072*k,0,.021,.011,.387)
                    for k in (-1,0,1):
                        g.turn("Stone",k*.194,-.194,[(.031,.013),(.039,.042),(.028,.063)],7)
                        tab("Ash",k*.194,-.194,.064,.029,.013)
            else:
                for j in range(13):
                    wood_chip(roll(-.244,.213),roll(-.148,.143),roll(-.411,.412),
                              pick(("Wood","Stone","Canvas","Ash")))
                with at(g,0,-.054,0,.178):
                    g.box("Wood",0,0,.047,.416,.053,.037)
                    for x in (-.176,.121):
                        disc("Brass",x,0,.067,.016,6)
        else:
            # Broken assayer's seal, scale weights or stray halite crystals.
            if outer:
                for j in range(22):
                    x,y=roll(-.218,.218),roll(-.153,.154)
                    r=roll(.014,.059)
                    g.box(pick(("Salt","Ivory","Marble")),x,y,.012+.32*r,r,r*.787,r*.64,roll(0,pi))
                g.band("Bronze",.159,.167,.058,.011,.027,.029,9)
            else:
                for x,y,r in ((-.179,-.078,.081),(-.029,.116,.063),(.171,.047,.054)):
                    g.turn("Bronze",x,y,[(r,.011),(r,.029),(r*.669,.051),(r*.388,.065)],9)
                    disc("Gold",x,y,.068,r*.34,7)
                for j in range(3):
                    u=.041+.047*j
                    disc("Wine",u,-.132,.013+j*.003,.052,9)
                    disc("Porphyry",u-.007,-.132,.015+j*.003,.032,9)

    sx=1 if d%2 else -1
    avenue=32-32*(d//2)
    for side in SIDES:
        with at(g,sx*19.5,avenue+side*3.413,0,0 if side>0 else pi):
            catchment()
        for outer,x in enumerate((6.191,33.711)):
            with at(g,sx*x,avenue,0,0 if side>0 else pi):
                edge_course()
        # Stagger inner and outer deposits diagonally across the district.
        outer=side==sx
        x=33.665 if outer else 5.998
        with at(g,x*sx,avenue+side*4.047,0,.11*side):
            sundries(outer)

