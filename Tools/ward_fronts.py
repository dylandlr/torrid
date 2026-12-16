"""Trade emblems and carved entrances for the eighteen houses of Vey.

Call add(g, index) inside city.house's existing local transform. The building
looks down -Y. Emblems face both directions along the street. All relief is
part of the existing district mesh; no font, lights or collision are added.
"""
from math import cos, pi, sin, tau
from houses import PLANS
from undercroft import at, tube

# Ward stone or timber, moulding, recessed jamb surface, threshold metal.
FRAMES = (
    ('Ivory','Marble','Cobalt','Brass'),
    ('Wood','Brass','Cypress','Bronze'),
    ('Iron','Bronze','Black','Gold'),
    ('Roof','Marble','Wine','Brass'),
    ('Wood','Iron','Cobalt','Gold'),
    ('Marble','Brass','Porphyry','Gold'),
)
GROUND=('Cobalt','Jade','Black', 'Cypress','Roof','Wine', 'Black','Cobalt','Bronze',
        'Wine','Cobalt','Roof', 'Roof','Black','Wine', 'Porphyry','Cobalt','Jade')
SIDES=(-1,1)


def cut(g,mat,outline,z,thick):
    """Extrude one sawn silhouette, allowing concave profiles."""
    if sum(a*d-b*c for (a,b),(c,d) in zip(outline,outline[1:]+outline[:1]))<0:
        outline=list(reversed(outline))
    p=g.points((x,y,h) for h in (z,z+thick) for x,y in outline)
    n=len(outline)
    g.face(mat,*reversed(range(p,p+n)))
    g.strip(mat,p,n)
    g.face(mat,*range(p+n,p+2*n))


def lozenge(g,mat,x,y,z,w,h,a=0,n=10):
    cut(g,mat,[(x+w*cos(t)*cos(a)-h*sin(t)*sin(a),y+w*cos(t)*sin(a)+h*sin(t)*cos(a))
               for t in (tau*j/n for j in range(n))],z,.027)


def intaglio(g,i):
    """Each trade has a different raised device. Units are metres."""
    def disc(m,x,y,r,z=.014,n=12):
        g.turn(m,x,y,[(r,z),(r,z+.026)],n)

    def bar(m,x,y,w,h,a=0,z=.024):
        g.box(m,x,y,z,w,h,.035,a)

    def plate(m,p,z=.007):
        cut(g,m,p,z,.038)

    def edge(m,path,r=.017,z=.034):
        tube(g,m,[(x,y,z) for x,y in path],r,5)

    if i==0:
        # The white roof above an enamel ward cross.
        plate('Ivory',[(-.387,.115),(0,.372),(.387,.115),(.339,.045),
                       (0,.274),(-.339,.045)])
        bar('Gold',0,-.092,.136,.512)
        bar('Gold',0,-.09,.49,.137,z=.03)
        disc('Jade',0,-.091,.057,.049)
    elif i==1:
        # The pestle and the small mint sprig over a footed mortar.
        bar('Gold',.168,.149,.399,.092,.862)
        lozenge(g,'Ivory',-.189,.139,.012,.144,.059,-.66)
        lozenge(g,'Lime',-.081,.215,.008,.116,.049,-1.076)
        plate('Ivory',[(-.344,.034),(.344,.034),(.291,-.131),(.083,-.228),
              (.208,-.276),(.208,-.326),(-.208,-.326),(-.208,-.276),
              (-.083,-.228),(-.291,-.131)],.038)
        bar('Bronze',0,-.027,.669,.044,z=.084)
    elif i==2:
        # Memorial urn with a single steady flame.
        plate('Marble',[(-.213,-.341),(.213,-.341),(.196,-.262),(.094,-.231),
           (.257,-.06),(.25,.036),(.091,.073),(.187,.151),(-.187,.151),
           (-.091,.073),(-.25,.036),(-.257,-.06),(-.094,-.231),(-.196,-.262)])
        bar('Brass',0,-.018,.524,.046,z=.056)
        plate('Window',[(-.079,.198),(-.101,.273),(-.042,.342),(.009,.432),
                      (.08,.304),(.061,.213),(0,.177)])
        disc('Wine',0,-.03,.056,.079)
    elif i==3:
        # Split pod, the beans still sitting in the seam.
        plate('Ivory',[(-.348,-.204),(-.234,.048),(-.064,.177),(.14,.198),
                        (.385,.175),(.291,.061),(.177,-.107),(-.014,-.202)])
        for k in range(4):
            lozenge(g,'Wood',-.214+.146*k,-.096+.067*k,.057,.067,.086,.348,8)
        edge('Gold',[(-.31,-.194),(-.106,-.261),(.12,-.243),(.279,-.127),(.374,.132)],.021)
    elif i==4:
        # Pear tree branch tied to a second rootstock.
        edge('Gold',[(-.073,-.36),(-.095,-.089),(-.168,.037),(-.126,.273)],.042)
        edge('Gold',[(-.087,-.111),(.069,.204),(.257,.32)],.039)
        for j in range(3):
            bar('Ivory',-.073,-.076+j*.058,.172,.036,.126,z=.088)
        lozenge(g,'Lime',-.258,.175,.012,.129,.073,-.632)
        lozenge(g,'Ivory',.055,.292,.021,.135,.066,.486)
        plate('Window',[(.151,.104),(.224,.226),(.267,.091),(.36,-.048),
                        (.357,-.155),(.29,-.226),(.158,-.211),(.089,-.118)])
    elif i==5:
        plate('Ivory',[(-.376,.014),(.376,.014),(.263,-.158),
                       (.111,-.248),(-.111,-.248),(-.263,-.158)])
        bar('Brass',0,-.266,.33,.063)
        bar('Bronze',0,-.048,.694,.036,z=.056)
        for j in range(3):
            x=(j-1)*.166
            edge('Window',[(x,.071),(x-.033,.119),(x+.019,.236),(x,.309-.051*(j%2))],.023)
    elif i==6:
        # The founder's bell with a visible crack and moving-weight silhouette.
        plate('Gold',[(-.329,-.192),(-.23,-.072),(-.187,.19),(-.076,.296),
                        (.076,.296),(.187,.19),(.23,-.072),(.329,-.192)])
        bar('Ivory',0,-.219,.664,.062)
        disc('Bronze',0,-.292,.071)
        disc('Brass',0,.33,.058)
        edge('Black',[(.086,-.185),(.041,-.071),(.101,-.012),(.041,.126)],.019,.052)
    elif i==7:
        for s in SIDES:
            plate('Gold',[(0,.069),(.216*s,.288),(.366*s,.214),(.35*s,.051),(.149*s,-.102),(0,-.036)])
            plate('Ivory',[(0,-.037),(.172*s,-.07),(.283*s,-.194),(.141*s,-.283),(.042*s,-.201)])
            disc('Cobalt',.227*s,.119,.076,.051)
            disc('Jade',.227*s,.119,.044,.076)
            edge('Brass',[(.025*s,.136),(.079*s,.279),(.15*s,.346)],.015)
        lozenge(g,'Bronze',0,-.017,.051,.048,.241)
    elif i==8:
        disc('Ivory',0,0,.343,0,24)
        for j in range(12):
            a=j*pi/6
            bar('Black',.284*cos(a),.284*sin(a),.09 if j%3==0 else .059,.029,a,.045)
        edge('Black',[(-.162,.097),(0,0),(.126,.239)],.026,.062)
        disc('Brass',0,0,.049,.085)
    elif i==9:
        # Wound shuttle over three swatches of dyed linen.
        plate('Gold',[(-.399,.094),(-.239,.238),(.251,.238),(.399,.094),(.249,-.036),(-.239,-.036)])
        bar('Wood',0,.104,.517,.149,z=.058)
        for j in range(5):
            bar('Ivory',.062*(j-2),.099,.042,.15,.132,z=.098)
        for j,m in enumerate(('Jade','Ivory','Cobalt')):
            x=(j-1)*.159
            plate(m,[(x-.071,-.031),(x+.071,-.031),(x+.071,-.2-.039*j),
                     (x,-.249-.039*j),(x-.071,-.204-.039*j)],.051)
    elif i==10:
        # Exercise book and the tip of Odo's pencil.
        for s in SIDES:
            plate('Ivory',[(0,.064),(.179*s,.144),(.344*s,.179),
                 (.344*s,-.226),(.191*s,-.231),(0,-.297)])
            for j in range(3):
                bar('Wood',.172*s,-.026-.071*j,.231,.019,s*.22,.055)
        bar('Gold',.078,.204,.456,.05,.671,.08)
        bar('Bronze',-.118,.05,.083,.061,.671,.081)
    elif i==11:
        # A little shirt and the brown-eyed flower from Hessa's dress.
        plate('Ivory',[(-.112,.301),(0,.212),(.112,.301),(.284,.217),
              (.399,.037),(.255,-.07),(.185,.005),(.224,-.291),
              (-.224,-.291),(-.185,.005),(-.255,-.07),(-.399,.037),(-.284,.217)])
        bar('Cobalt',.057,-.042,.203,.197,z=.057)
        for j in range(5):
            a=tau*j/5
            disc('Ivory',.057+.047*cos(a),-.042+.047*sin(a),.029,.076,7)
        disc('Wood',.057,-.042,.033,.093,7)
    elif i==12:
        # Reeds on the bank bend toward the ferry.
        for j in range(3):
            x=(j-1)*.169
            z=.116+.113*(j%2)
            dx=.076*(j-1)
            edge('Ivory',[(x*.67,-.21),(x,0),(x+dx,z)],.016)
            lozenge(g,'Gold',x+dx,z,.02,.053,.131,-dx*4.56)
        for j in range(2):
            edge('Marble',[(k*.102,-.201-j*.071+.034*sin(1.73*k)) for k in range(-3,4)],.017)
    elif i==13:
        # The brass fare horse has exactly three legs.
        plate('Gold',[(-.242,.112),(.037,.098),(.127,.296),(.121,.381),
             (.283,.287),(.366,.153),(.317,.111),(.204,.134),(.187,-.038),
             (.081,-.108),(-.172,-.112),(-.283,-.034)])
        edge('Bronze',[(-.207,.082),(-.326,.049),(-.342,-.097),(-.297,-.139)],.028)
        for j,x in enumerate((-.204,-.079,.126)):
            edge('Gold',[(x,-.04),(x+.027*(-1)**j,-.208),(x+.056,-.294)],.034)
            bar('Ivory',x+.064,-.304,.098,.04,z=.054)
        disc('Black',.219,.227,.024,.053,7)
    elif i==14:
        # Pewter tankard, hoops and the rising foam.
        plate('Ivory',[(-.236,.193),(.127,.193),(.157,-.293),(-.266,-.293)])
        for j in range(4):
            x=-.201+j*.091
            bar('Wood',x,-.031,.061,.381,z=.047)
        for z in (-.246,.114):
            bar('Gold',-.055,z,.452,.057,z=.078)
        edge('Gold',[(.109,.107),(.286,.136),(.346,.051),(.33,-.08),(.123,-.208)],.031)
        for j in range(5):
            disc('Ivory',-.223+j*.079,.199+.037*sin(2*j),.084,.033,8)
    elif i==15:
        # The civic balance. One pan of salt, the other of copper.
        bar('Gold',0,0,.057,.631)
        bar('Gold',0,.14,.737,.053)
        bar('Brass',0,-.293,.332,.051)
        disc('Ivory',0,.263,.073,.049)
        for s in SIDES:
            x=.242*s
            edge('Ivory',[(x-.127,-.093),(x,.151),(x+.127,-.093)],.012)
            plate('Salt' if s>0 else 'Bronze',[(x-.14,-.074),(x+.14,-.074),(x+.079,-.195),(x-.079,-.195)])
    elif i==16:
        # Sealed relief packet and the crease for folding it into a boat.
        plate('Ivory',[(-.345,-.216),(.345,-.216),(.345,.213),(-.345,.213)])
        plate('Marble',[(-.331,.207),(.331,.207),(0,-.046)],.047)
        for s in SIDES:
            edge('Bronze',[(s*.321,-.199),(0,.021),(s*.324,.196)],.015,.063)
        disc('Wine',0,-.009,.091,.092)
        disc('Gold',0,-.009,.046,.121)
    else:
        # Six rays surround the chapel's petition candle.
        bar('Ivory',0,-.122,.154,.331)
        bar('Gold',0,-.306,.378,.056)
        plate('Window',[(0,.33),(.086,.183),(.066,.097),(0,.062),(-.081,.114),(-.061,.227)])
        for s in SIDES:
            for j in range(3):
                a=j*.58-.39
                bar('Gold',s*.266*cos(a),.086+.266*sin(a),.151,.033,s*a)


def sign(g,i,d,x):
    # Project into the street, clear of the awning and facing both directions.
    # The bracket is anchored to the outside pier, never to the name plaque.
    y,z=-5.872,2.962
    with at(g,x,0,0):
        g.box('Iron',0,-4.749,3.632,.181,.217,.756,0,.018)
        for a in (3.32,3.92):
            g.beam('Gold',(-.134,-4.794,a),(.134,-4.794,a),.053,7)
        g.beam('Iron',(0,-4.708,3.864),(0,-6.643,3.864),.058,8)
        tube(g,'Bronze',[(0,-4.724,3.354),(0,-4.969,3.39),
                         (0,-5.217,3.629),(0,-5.384,3.861)],.044,7)
        for s in SIDES:
            v=y+.244*s
            g.beam('Bronze',(0,v,3.861),(0,v,3.283),.022,6)
            for h in (3.678,3.808):
                g.turn('Gold',0,v,[(.048,h),(.049,h+.055)],7)
        with at(g,0,-6.657,3.864,pi/2,True):
            g.turn('Brass',0,0,[(.077,-.057),(.092,0),(.077,.057)],9)
        # Six regional profiles are cut in solid relief, with a different
        # paint field and a different trade carved on every pair of faces.
        n=(24,16,8,12,6,16)[d]
        def border(radius):
            shape=[]
            for k in range(n):
                a=(k+.5)*tau/n
                r=radius*(1-.066*(k%2) if d in (1,3) else 1)
                u,v=r*cos(a),r*sin(a)
                if d==5:
                    u*=.883+.257*v
                    v*=1.066
                if d==4:u*=1.077
                shape.append((u,v))
            return shape
        with at(g,0,y,z,pi/2,True):
            cut(g,'Wood',border(.585),-.061,.122)
        for s in SIDES:
            with at(g,.059*s,y,z,s*pi/2,True):
                cut(g,'Brass',border(.579),0,.026)
                cut(g,GROUND[i],border(.537),.025,.029)
                for j in range(n if n<12 else 8):
                    a=(j+.5)*tau/(n if n<12 else 8)
                    r=.441 if d in (3,5) else .464
                    g.turn('Gold',r*cos(a),r*sin(a),[(.017,.053),(.019,.07)],6)
                with at(g,0,0,.053):
                    intaglio(g,i)

def arch(g,d,k,stone,trim,field,metal):
    # Every stone is an annular segment following the installed arch.
    # At the crown the outer profile flattens below the bottom of the lettering.
    count=(15,13,19,15,13,17)[d]+2*k
    def rail(a,t):
        return (cos(a)*(1.166+t*(.44+.041*k)),2.48+sin(a)*(.881+t*.046))
    for i in range(count):
        a,b=pi*(i+.029)/count,pi*(i+.971)/count
        key=i==count//2
        m=metal if key else (stone if i%2 else field if d in (0,3,5) else trim)
        tip=.136 if key else .094 if i%2 else .109
        with at(g,0,-4.643,0,0,True):
            cut(g,m,[rail(t,u) for t,u in ((a,0),(b,0),(b,1),(a,1))],0,tip)
            if (d==2 or i%4==0) and abs(i-count//2)>1:
                x,v=rail((a+b)*.5,.68)
                g.turn('Gold',x,v,[(.029,tip-.006),(.024,tip+.019)],6)
    # A braided inner line follows the curve. Three alternative keystones
    # distinguish neighbouring premises of the same ward.
    tube(g,metal,[(x,-4.757,z) for x,z in
                   (rail(pi*j/27,.068) for j in range(28))],.016,5)
    with at(g,0,-4.782,3.301,0,True):
        if k==0:
            cut(g,trim,[(-.109,.079),(.109,.079),(.057,-.083),(-.057,-.083)],-.049,.101)
            g.turn('Gold',0,.004,[(.047,.052),(.043,.083)],8)
        elif k==1:
            for s in SIDES:
                g.box(metal,.09*s,0,.001,.104,.104,.084,pi/4)
            g.box('Ivory',0,0,.022,.121,.12,.084,pi/4)
        else:
            g.turn(metal,0,0,[(.102,-.049),(.097,.026),(.069,.047)],10)
            g.turn(field,0,0,[(.046,.047),(.045,.069)],10)


def jamb(g,d,k,stone,trim,field,metal):
    # Carved bases support a narrow pilaster to either side of the
    # existing columns. The first and last stones lap the arch springer.
    g.box(field,0,-.018,1.436,.339,.099,1.871,0,.016)
    for z,w,h,tone in ((.228,.429,.393,stone),(.453,.399,.068,metal),
                         (.523,.367,.067,trim),(2.339,.387,.081,metal),(2.441,.44,.123,stone)):
        g.box(tone,0,-.033,z,w,.187,h,0,.013)
    if d==0:
        # Glazed paired ribs under a white enamel capital.
        for s in SIDES:
            g.turn('Ivory',s*.101,-.081,[(.054,.509),(.044,2.314)],8)
        for j in range(3+k):
            z=.878+j*1.103/(2+k)
            with at(g,0,-.085,z,0,True):
                g.box('Jade',0,0,.001,.118,.116,.067,pi/4)
                g.box('Gold',0,0,.039,.056,.055,.041,pi/4)
    elif d==1:
        # Saplings trained around a straight stake and tied beneath a bud.
        g.turn('Wood',0,-.083,[(.048,.502),(.031,2.319)],7)
        vine=[]
        for j in range(8):
            z=.602+j*.23
            x=(-1)**j
            vine.append((x*.039,-.119,z))
            with at(g,x*.089,-.105,z+.028,0,True):
                cut(g,('Lime','Green','Canvas')[(k+j)%3],
                    [(-.079*x,-.066),(-.061*x,.031),(.057*x,.105),(.042*x,.014)],0,.033)
        tube(g,'Brass',vine,.016,5)
        with at(g,0,-.113,2.216,0,True):
            g.turn(('Canvas','Ivory','Red')[k],0,0,[(.06,0),(.065,.037),(.03,.056)],7)
    elif d==2:
        # Bronze steam riser with collars and a handled service valve.
        g.turn('Bronze',0,-.071,[(.083,.529),(.083,2.336)],10)
        for z in (.617,1.031,1.863,2.21):
            g.turn('Brass',0,-.071,[(.106,z),(.106,z+.055)],8)
        with at(g,0,-.137,1.391,0,True):
            g.band('Iron',0,0,.151,.024,.038,.053,12)
            for j in range(3+k):
                g.box('Gold',0,0,.041,.264,.021,.029,j*pi/(3+k))
            g.turn('Bronze',0,0,[(.079,-.021),(.039,.081)],6)
    elif d==3:
        # Alternating strips buckle toward and away from the crossing thread.
        for s in SIDES:
            g.box('Marble',s*.144,-.068,1.434,.021,.033,1.773)
        for j in range(7):
            z=.588+j*.239
            for s in SIDES:
                m=('Jade','Ivory','Canvas')[(k+j+int(s>0))%3]
                g.beam(m,(-.101*s,-.106,z),(.101*s,-.106,z+.237),.029,5)
            g.box('Gold',0,-.138,z+.118,.066,.037,.065)
    elif d==4:
        # Sailcloth bindings over the painted hull rib.
        g.turn('Wood',0,-.076,[(.099,.507),(.078,2.315)],9)
        for j in range(2+k):
            z=.72+1.35*j/(1+k)
            for i in range(4):
                h=z+.038*i
                g.beam('Ivory' if i%3 else 'Canvas',(-.113,-.112,h-.039),(.116,-.112,h+.037),.023,6)
        for s in SIDES:
            g.beam('Bronze',(s*.136,-.087,.537),(s*.122,-.087,2.339),.019,5)
    else:
        # Deep flutes, gilded astragal and a pair of volutes.
        for j in range(4):
            x=(j-1.5)*.078
            g.turn('Marble',x,-.088,[(.039,.534),(.041,1.09),(.032,2.181)],7)
        g.box('Ivory',0,-.094,2.241,.347,.115,.118)
        g.box('Brass',0,-.109,2.18,.357,.125,.039)
        for s in SIDES:
            with at(g,s*.112,-.147,2.263,0,True):
                g.turn('Bronze',0,0,[(.076,0),(.067,.037)],8)
                g.turn('Gold',0,0,[(.034,.037),(.029,.062)],8)


def threshold(g,d,k,stone,trim,field,metal):
    # All tiles lie within 31 mm of the street. They terminate before the
    # original threshold studs and the centre of the approach marker.
    g.box(field,0,0,.007,2.167,.426,.024,0,.006)
    for s in SIDES:
        g.box(metal,0,s*.181,.021,2.102,.018,.006)
    for j in range(2*k+1):
        x=(j-k)*.244
        g.box(metal,x,0,.021,.146,.146,.007,pi/4)
        g.box('Ivory',x,0,.026,.084,.084,.007,pi/4)
    for s in SIDES:
        if d in (0,5):
            for j in range(3):
                g.box(stone,s*(.716+.126*j),0,.022,.082,.266,.009)
        elif d in (1,4):
            for j in range(3):
                g.box(trim,s*(.741+.092*j),0,.021,.058,.292,.007,-s*.407)
        else:
            for j in SIDES:
                g.box(trim,s*.819,j*.081,.021,.371,.047,.007)
            g.box('Gold',s*.804,0,.022,.081,.177,.009)



def emboss(g,i,d,approach,field,metal):
    """The hanging board is edge-on at the threshold. Echo its device in the
    opposite spandrel, paired with the numbered district's enamel rosette.
    Both bosses sit below the lettering and between the window and the arch.
    """
    for s in SIDES:
        with at(g,s*1.642,-4.633,3.081,0,True):
            g.turn(field,0,0,[(.269,-.078),(.269,.053),(.238,.079)],16)
            g.turn(metal,0,0,[(.249,.078),(.238,.112)],16)
            g.turn(GROUND[i],0,0,[(.218,.109),(.215,.131)],16)
            if s==-approach:
                first=len(g.v)
                intaglio(g,i)
                g.v[first:]=[(.46*x,.46*y,.46*z+.132) for x,y,z in g.v[first:]]
            else:
                n=4+d
                for j in range(n):
                    a=tau*j/n
                    lozenge(g,'Ivory',.122*cos(a),.122*sin(a),.132,.073,.036,a,7)
                g.turn(metal,0,0,[(.064,.13),(.054,.179)],9)
    # A pair of copper straps fixes each end of the fascia. The type spans
    # at most 4.46 metres; these raised ends begin beyond that boundary.
    for s in SIDES:
        g.box(metal,2.376*s,-4.87,3.763,.069,.034,.633)
        for z in (3.564,3.977):
            with at(g,2.374*s,-4.899,z,0,True):
                g.turn('Gold',0,0,[(.053,-.026),(.039,.012)],7)


def aprons(g,d,w,metal,field):
    """Small-scale details beneath the windows, below the seven existing tiles."""
    span=w-2.63
    for s in SIDES:
        with at(g,s*(w+1.23)/2,-4.656,.143,0,True):
            g.box(field,0,0,0,span-.156,.145,.123)
            g.box(metal,0,.064,.067,span-.118,.019,.04)
            if d in (0,5):
                for j in range(9):
                    x=(j-4)*(span-.349)/8
                    g.box('Marble',x,-.004,.064,.061,.061,.027,pi/4)
            elif d in (1,4):
                for j in range(6):
                    x=(j-2.5)*(span-.296)/6
                    g.box('Brass',x,.002,.067,.116,.034,.025,.733 if j%2 else -.733)
            else:
                for j in range(5):
                    x=(j-2)*(span-.326)/5
                    g.turn(metal,x,0,[(.039,.052),(.039,.084)],6)


def add(g,index):
    """Append the street-facing details of one shop in local coordinates."""
    d,k=divmod(index,3)
    w=PLANS[index][0]
    stone,trim,field,metal=FRAMES[d]
    # city.build skips the open court when numbering the lots. On the
    # southern row the exporter rotates this local frame by half a turn.
    courtyard=(3*d+1)%4
    lot=k+int(k>=courtyard)
    approach=(1-2*(d%2))*(1 if lot<2 else -1)
    sign(g,index,d,approach*(w-.309))
    if k==0: arch(g,d,k,stone,trim,field,metal)
    emboss(g,index,d,approach,field,metal)
    aprons(g,d,w,metal,field)
    for s in SIDES:
        with at(g,s*1.685,-4.594):
            jamb(g,d,k,stone,trim,field,metal)
    with at(g,0,-4.946):
        threshold(g,d,k,stone,trim,field,metal)
