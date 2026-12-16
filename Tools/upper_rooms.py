"""Vey's inhabited upper storeys. Mid is measured from the ground-floor lot
origin. All wall boxes and interaction targets are in the same metre frame
as the main room. Positive Y points from the lifts to the reading desks.
"""
from math import cos, pi, sin, tau
from undercroft import at

# Order is the order of first sight of each building, ground upwards. The
# pair of integers is stable even if a future revision adds another house.
FLOORS = {
    (0, 0): "Convalescent Ward",
    (0, 1): "Rain Laboratory",
    (1, 0): "Mint Drying Loft",
    (3, 0): "Seed Library",
    (5, 0): "Preserving Kitchen",
    (6, 0): "Tuning Gallery",
    (7, 0): "Pattern Room",
    (7, 1): "Apprentice Dormitory",
    (8, 0): "Regulator Room",
    (9, 0): "Weaving Loft",
    (10, 0): "Copy Room",
    (10, 1): "Lantern Classroom",
    (12, 0): "Hessa’s Room",
    (13, 0): "Token Workshop",
    (13, 1): "Dispatch Office",
    (14, 0): "Pilots’ Lodging",
    (15, 0): "Petition Archive",
    (15, 1): "Hearing Chamber",
    (16, 0): "Counting Room",
}

# Facing up the car at +Y. Carry the illuminated arrowheads and the brass
# floor counter down to the smaller call panel in the original entrance.
def _button(g, level, last):
    g.box('Bronze',0,0,0,.382,.106,.692,0,.017)
    g.box('Black',0,.059,0,.326,.035,.621,0,.016)
    for s in (-1,1):
        light='Glow' if (level<last if s==1 else level>0) else 'Iron'
        for d in (-1,1):
            g.beam(light,(d*.098,.086,s*.09),(0,.086,s*.189),.022,6)
        for x in (-.118,.118):
            g.beam('Gold',(x,.064,s*.262),(x,.085,s*.262),.015,6)
    for j in range(last+1):
        g.box('Window' if j==level else 'Bronze',.079*(j-last/2),.082,0,.054,.016,.028)


def ground_lift(room):
    """Call panel fits within ground-floor clearance at the right jamb."""
    g=room.g
    with at(g,1.345,-4.08,1.36):
        g.box('Iron',0,-.145,0,.205,.230,1.01)
        for s in (-1,1):
            g.box('Brass',0,-.037,s*.428,.299,.072,.067)
        _button(g,0,room.levels)
    return [1.345,-3.992,1.36]


def _lift(g, level, last):
    g.box('Iron',0,.208,1.222,2.07,.106,2.45)
    for s in (-1,1):
        x=s*.452
        g.box('Cobalt',x,.262,1.185,.896,.085,2.318)
        for z,h in ((.393,.616),(1.469,1.351)):
            g.box('Bronze',x,.308,z,.736,.027,h)
            g.box('Black',x,.321,z,.686,.021,h-.046)
        for j in range(-2,3):
            u=x+.106*j
            g.beam('Brass',(u-.116,.338,.86),(u+.116,.338,2.057),.018,5)
            g.beam('Bronze',(u+.116,.348,.86),(u-.116,.348,2.057),.014,5)
        g.box('Brass',s*.965,.287,1.194,.105,.186,2.41)
        g.box('Window',s*.97,.388,1.311,.028,.027,1.94)
    for z in (.044,2.326):
        g.box('Brass',0,.283,z,2.118,.242,.075)
    g.box('Wood',0,.265,2.455,2.23,.246,.181,0,.031)
    for j in range(level):
        g.box('Mist',.104*(j-(level-1)/2),.397,2.462,.052,.025,.105)
    with at(g,0,.302,1.32):
        _button(g,level,last)


def _wall(room, side, span, depth, dark, lining, i):
    """Three reveals align with exterior panes. Keep the original street
    wall plane and the mouldings that skyline() builds outside each reveal.
    """
    g=room.g
    glass=1.35 if room.d==4 else 1.
    # Only the longer pair of walls own the corners.
    end=span-(.16 if side%2 else 0.)
    with at(g,yaw=side*pi/2):
        with at(g,0,-depth):
            for z,h in ((.247,.506),(2.201,.888)):
                g.box(room.upper,0,.08,z,2*end,.16,h)
            seg=-end
            for j in (-1,0,1):
                if not j and side==0:
                    continue
                x=span*.635*j
                w=x-glass*.5-seg
                g.box(room.upper,seg+w*.5,.08,1.1285,w,.16,1.257)
                seg=x+glass*.5
                with at(g,x,0,0):
                    # Milk glass, open wooden sash, metal transom.
                    pane=('Mist','Black','Window','Black','Opal')[(side*3+j+i)%5]
                    g.box(pane,0,.046,1.128,.994*glass,.037,1.26)
                    for s in (-1,1):
                        g.box(lining,s*glass*.503,.163,1.134,.076,.126,1.315)
                    g.box(dark,0,.174,1.801,glass+.166,.137,.113)
                    g.box(lining,0,.184,.503,glass+.149,.184,.098)
                    g.box('Brass',0,.129,1.28,glass,.039,.039)
                    g.box(dark,0,.114,1.13,.041,.053,1.251)
                    if room.d in (0,5):
                        g.beam('Brass',(-glass*.48,.126,1.729),(0,.126,1.28),.018,5)
                        g.beam('Brass',(glass*.48,.126,1.729),(0,.126,1.28),.018,5)
            g.box(room.upper,(seg+end)*.5,.08,1.1285,end-seg,.16,1.257)
            for z,h,m in ((.22,.44,dark),(.432,.059,lining),(2.453,.172,dark),(2.34,.042,'Brass')):
                g.box(m,0,.181,z,2*end,.055,h)
            for s in (-1,1):
                g.box(dark,s*span*.317,.181,1.394,.108,.078,1.932)
                g.box('Brass',s*span*.317,.226,2.178,.175,.048,.081)


def _lamp(g, glass, size=1):
    # Table lantern, 35 cm tall at full size, on an enamel foot.
    for mat,prof in (('Bronze',[(.099,0),(.092,.052),(.071,.078)]),
                     (glass,[(.052,.078),(.081,.174),(.063,.254)]),
                     ('Brass',[(.091,.25),(.069,.282),(.028,.343)])):
        g.turn(mat,0,0,[(r*size,z*size) for r,z in prof],8)


def _cup(g,x,y,z,m='Roof',r=.081):
    g.turn(m,x,y,[(r*.75,z),(r,z+r*1.48),(r*.76,z+r*1.5),(r*.74,z+.3*r)],8)
    g.turn('Black',x,y,[(r*.71,z+r*.64),(r*.71,z+r*.87)],8)


def _book(g,x,y,z,w,d,mat,t=.064):
    g.box(mat,x,y,z+t*.5,w,d,t)
    g.box('Ivory',x,y-.012,z+t*.5,w*.94,d,t*.58)


def _dial(g,r,style,angle):
    g.turn('Bronze',0,0,[(r,0),(r,.16*r)],14)
    g.turn(style,0,0,[(.897*r,.154*r),(.886*r,.181*r)],14)
    for j in range(12):
        a=j*pi/6
        g.box('Brass',cos(a)*r*.779,sin(a)*r*.779,r*.198,.164*r,.053*r,.032*r,a)
    for i,t in enumerate((angle,angle*.44+.723)):
        g.box('Gold' if i else 'Red',cos(t)*r*.288,sin(t)*r*.288,r*(.218+.051*i),.762*r,.084*r,.045*r,t)


def _evidence(g,n):
    """The nineteen desk items. Each is small enough for the turquoise ring."""
    if n==0:
        g.turn('Canvas',0,0,[(.105,0),(.116,.126),(.079,.228)],8)
        g.turn('Salt',0,0,[(.067,.212),(.124,.261),(.103,.361),(.059,.385)],8)
        for s in (-1,1):
            g.beam('Salt',(s*.042,0,.349),(s*.085,0,.544),.036,6)
            g.box('Black' if s<0 else 'Wine',s*.046,-.103,.31,.029,.023,.027,pi/4)
            g.box('Canvas',s*.074,-.082,.041,.119,.172,.082,0,.016)
        g.box('Cobalt',0,0,.211,.203,.204,.039)
    elif n==1:
        g.turn('Bronze',0,0,[(.151,0),(.14,.079),(.046,.112)],10)
        g.turn('Jade',0,0,[(.095,.084),(.095,.393),(.159,.446)],10)
        for j in range(6):
            g.box('Ivory',0,-.091,.14+j*.043,.091 if j%2 else .047,.014,.013)
        g.band('Brass',0,0,.16,.436,.025,.038,10)
    elif n==2:
        for j in range(7):
            t=j*2.397
            x,y=.145*cos(t),.141*sin(t)
            g.beam('Cypress',(0,0,.052),(x,y,.369),.011,5)
            g.box('Green' if j%2 else 'Lime',x,y,.366,.124,.052,.028,t,.008)
        g.turn('Canvas',0,0,[(.053,0),(.063,.178),(.123,.207)],8)
        g.turn('Wine',0,0,[(.059,.089),(.059,.111)],7)
    elif n==3:
        g.box('Bronze',0,0,.028,.338,.274,.056,0,.01)
        for j in range(6):
            x,y=(j%3-1)*.095,(j//3-.5)*.124
            g.box('Ash',x,y,.059,.084,.105,.018)
            if j!=1:
                g.beam('Cypress',(x,y,.067),(x,y,.159+.017*j),.008,5)
                g.box('Lime',x,y,.157+.017*j,.071,.038,.023,j*.535)
    elif n==4:
        g.turn('Porphyry',0,0,[(.102,0),(.154,.123),(.153,.215),(.086,.296)],10)
        g.turn('Ivory',0,0,[(.085,.296),(.133,.305),(.125,.349)],10)
        g.turn('Red',0,0,[(.15,.236),(.143,.255)],10)
    elif n==5:
        g.box('Black',0,0,.061,.286,.235,.122,0,.022)
        for s in (-1,1):
            g.box('Brass',s*.065,0,.39,.032,.039,.309)
        g.box('Gold',0,0,.231,.164,.039,.042)
        g.box('Bronze',0,0,.164,.04,.039,.154)
    elif n==6:
        g.box('Ash',0,0,.02,.349,.257,.04,0,.011)
        for s in (-1,1):
            for t in (-1,1):
                g.box('Brass',s*.094,t*.05,.057,.116,.088,.023,s*t*pi/6,.009)
        g.box('Gold',0,0,.071,.023,.218,.031)
    elif n==7:
        g.box('Ash',0,0,.018,.323,.323,.036)
        for j in range(9):
            x,y=(j%3-1)*.095,(j//3-1)*.095
            g.box('Stone' if j%2 else 'Ivory',x,y,.042,.093,.093,.012)
            if j not in (0,4):
                g.turn('Jade' if j in (1,3,5) else 'Wine',x,y,[(.032,.049),(.032,.067)],8)
    elif n==8:
        _dial(g,.17,'Black',1.31)
        g.band('Gold',0,.179,.039,0,.011,.028,9)
    elif n==9:
        g.box('Wood',0,0,.037,.353,.123,.074,0,.032)
        g.box('Red',0,0,.073,.185,.082,.045,0,.014)
        for j in range(5):
            g.box('Canvas',.031*(j-2),0,.09,.009,.086,.024)
    elif n==10:
        g.box('Bronze',0,0,.026,.346,.271,.052)
        g.box('Black',0,0,.051,.314,.251,.016)
        for j in range(3):
            g.band('Ivory',.088*(j-1),.044,.036,.06,.008,.005,10)
        g.box('Ivory',.031,-.07,.078,.16,.023,.036,.11)
    elif n==11:
        _lamp(g,'Sun',1.55)
    elif n==12:
        g.box('Wood',0,0,.054,.37,.16,.108,0,.028)
        g.box('Ivory',.059,0,.123,.139,.121,.093)
        g.box('Roof',.06,0,.173,.169,.148,.033)
        g.box('Wood',-.106,0,.159,.018,.018,.226)
        g.box('Red',-.06,0,.244,.096,.012,.069)
    elif n==13:
        g.turn('Brass',0,0,[(.167,0),(.167,.028)],12)
        for s in (-1,1):
            g.box('Black',s*.072,0,.035,.023,.141 if s<0 else .091,.014)
        g.box('Black',0,0,.036,.168,.029,.015)
    elif n==14:
        g.box('Wood',0,0,.11,.314,.159,.223,0,.033)
        g.box('Ash',0,-.052,.149,.331,.119,.111,0,.016)
        g.box('Brass',0,-.113,.124,.064,.022,.054)
        for j in range(3):
            g.box('Ivory',0,.035*j-.017,.201,.279,.01,.123+j*.029)
    elif n==15:
        _dial(g,.176,'Ivory',.859)
    elif n==16:
        for j in range(3):
            x,y=(.061*(j-1),.034*(j-1))
            g.beam('Ivory',(-.137,y+.02*j,.044+.075*j),(.139,y-.021*j,.044+.075*j),.042,9)
            g.beam('Red',(-.026,y,.044+.075*j),(.027,y,.044+.075*j),.046,8)
        g.box('Wood',0,.026,.069,.306,.127,.137,0,.013)
    elif n==17:
        g.box('Gold',0,0,.034,.156,.117,.067,0,.012)
        g.turn('Ash',0,0,[(.052,.067),(.035,.193),(.078,.237),(.067,.288)],10)
    else:
        for d in (-1,1):
            g.box('Wood',0,d*.132,.045,.362,.027,.09)
            g.box('Wood',d*.167,0,.045,.027,.275,.09)
        for j in range(4):
            x=(j-1.5)*.075
            g.box('Brass',x,0,.046,.013,.256,.013)
            for k in range(4):
                g.box('Red' if k==0 else 'Ivory',x,.043*k-.091+.034*(j%2),.046,.046,.032,.052,0,.007)

def _table(g,w,d,m='Wood',top='Wood',height=.92):
    g.box(top,0,0,height-.055,w,d,.11,0,.024)
    g.box(m,0,0,height-.185,w-.128,d-.092,.151)
    for s in (-1,1):
        x=s*(w*.5-.13)
        for t in (-1,1):
            y=t*(d*.5-.091)
            g.box(m,x,y,height*.408,.091,.096,height*.802)
            g.box('Bronze',x,y,.093,.119,.124,.093)
        g.box(m,x,0,.252,.071,d-.114,.092)
    g.box(m,0,0,.251,w-.261,.057,.068)


def _desk(g,n,trim,ink):
    _table(g,1.955,.868,'Wood' if n%3 else 'Iron',trim, .944)
    for s in (-1,1):
        x=s*.417
        g.box('Wood',x,-.387,.761,.773,.058,.151)
        g.box('Gold',x,-.426,.767,.158,.048,.033)
    g.box(ink,0,-.011,.949,1.68,.646,.011)
    g.box('Gold',0,-.308,.958,1.622,.012,.007)
    g.band('Glow',0,.012,.247,.959,.014,.012,20)
    g.band('Brass',0,.012,.269,.957,.015,.009,20)
    with at(g,0,.012,.959,(-.13,.087,.23)[n%3]):
        _evidence(g,n)
    # Blotter with an unfilled circle in the list of dependants.
    with at(g,-.539,-.017,.956,.112):
        g.box('Ivory',0,0,.003,.36,.478,.007)
        g.box('Wine',-.023,.17,.008,.201,.033,.003)
        for k in range(6):
            w=(.21,.175,.277,.12,.194,.231)[(k+n)%6]
            g.box('Black',w*.5-.149,.113-k*.044,.008,w,.008,.002)
        g.band('Jade',.109,-.169,.031,.008,.007,.005,10)
    _book(g,.551,.026,.955,.382,.431,('Cobalt','Wine','Jade')[n%3],.079)
    if n%2:
        with at(g,.556,.045,1.034): _lamp(g,'Window')
    else:
        _cup(g,.512,.088,1.034)
        g.beam('Bronze',(.462,-.119,1.047),(.689,-.084,1.047),.014,5)
    g.box('Wood',-.889,.043,1.027,.093,.614,.16)
    g.box('Brass',-.889,-.085,1.113,.083,.214,.019)


def _rack(g,w,d,style,n):
    m=('Wood','Ash','Iron')[n%3]
    for s in (-1,1):
        g.box(m,s*(w/2-.046),0,1.038,.092,d,2.047)
    g.box('Ash',0,d/2-.039,1.052,w-.124,.067,1.937)
    for j in range(5):
        z=.129+.487*j
        g.box(m,0,0,z,w,d,.063)
        if j==4:
            g.box('Bronze',0,0,z+.052,w+.049,d+.036,.042,0,.01)
            continue
        z+=.032
        count=int(w/.405)
        gap=(w-.198)/count
        for k in range(count):
            r=k+j*4+n
            x=gap*(k+.5-count/2)
            hue=('Roof','Stone','Canvas','Wine','Cobalt','Green','Salt')[r%7]
            if style=='drawers':
                g.box(hue if r%11==0 else 'Wood',x,-.034,z+.211,gap-.016,d-.081,.416,0,.014)
                g.box('Brass',x,-d/2,z+.216,.212,.039,.087)
                g.box('Ivory',x,-d/2-.023,z+.222,.148,.012,.054)
            elif style=='books':
                for p in (-1,0,1):
                    h=.291+.057*((p+r)%3)
                    key=('Jade','Wood','Cobalt','Red','Ivory')[((r+j)*2+p)%5]
                    t=x+p*.31*gap
                    g.box(key,t,-.023,z+h/2,gap*.292,d-.133,h)
                    g.box('Gold',t,.04-d/2,z+h-.072,gap*.267,.017,.019)
            elif style=='bolts':
                g.box(hue,x,-.024,z+.126,gap-.014,d-.118,.252,0,.032)
                g.box('Ivory',x,-.037,z+.26,.058,d-.133,.025)
            elif style=='parcels':
                g.box(hue if r%3==1 else 'Ash',x,-.027,z+.139,gap-.062,d-.156,.278,0,.015)
                g.box('Ivory',x,-.033,z+.139,.046,d-.151,.289)
                g.box('Canvas',x,.036-d/2,z+.14,gap-.036,.042,.032)
            elif style=='pots':
                if r%6!=2:
                    g.turn(hue,x,-.03,[(.108,z),(.128,z+.184),(.067,z+.249)],7)
                    g.turn('Brass',x,-.03,[(.081,z+.245),(.082,z+.291)],7)


def _bed(g,w,d,cloth,n):
    rails='Iron' if n==0 else 'Wood'
    for s in (-1,1):
        x=s*(w/2-.051)
        for t in (-1,1):
            g.box(rails,x,t*(d/2-.051),.507,.081,.081,1.012,0,.013)
        for z in (.281,.494,.884):
            g.box(rails,x,0,z,.071,d-.048,.071)
        for j in (-1,0,1):
            g.box(rails,x,j*.221,.692,.031,.043,.338)
    g.box('Wood',0,0,.398,w-.085,d-.058,.145)
    g.box('Ivory',0,0,.584,w-.131,d-.078,.226,0,.063)
    g.box(cloth,.18,0,.635,w-.487,d,.217,0,.058)
    for x in (-.192,.193,.257):
        g.box('Ivory',x,0,.739,.047,d-.035,.038)
    g.box('Ivory',-.5*w+.356,0,.742,.458,d-.179,.193,-.037,.074)


def _bench(g,w,d,tone,n):
    g.box('Wood',0,.045,.402,w,d-.13,.082)
    for s in (-1,1):
        g.box('Wood',s*(w/2-.143),.047,.209,.131,d-.158,.41)
    if tone:
        g.box(tone,0,.041,.472,w-.047,d-.169,.079,0,.026)
        for x in (-.36*w,.36*w):
            g.box('Wood',x,d*.419,.686,.066,.069,.619)
        g.box('Wood',0,d*.401,.891,w,.071,.111)
        g.box(tone,0,d*.41,.721,w,.067,.116)


def _bell(g,x,z,r):
    g.turn('Bronze',x,0,[(r,z),(.94*r,z+.1*r),(.63*r,z+.667*r),(.54*r,z+1.36*r),(.27*r,z+1.61*r)],12)
    g.band('Gold',x,0,.924*r,z+.13*r,.052*r,.054*r,12)
    g.turn('Black',x,0,[(.099*r,z-.145*r),(.119*r,z+.034*r)],7)


def _a_frame(g,w,d,m,n):
    for s in (-1,1):
        x=s*(w/2-.082)
        for t in (-1,1):
            g.beam(m,(x,t*(d/2-.058),.012),(x,0,2.014),.075,6)
        g.box(m,x,0,.149,.146,d,.152)
    g.box(m,0,0,2.022,w,.167,.138)
    if n==5:
        for j in range(3):
            x=(j-1)*w*.296
            r=.24+.045*j
            g.beam('Brass',(x,0,1.014),(x,0,2.021),.048,8)
            _bell(g,x,.825,r)
    elif n==9:
        g.box(m,0,.133,.634,w-.166,.143,.193)
        g.box(m,0,-.182,.757,w-.154,.141,.174)
        for j in range(33):
            x=w*(j-16)*.024
            tone=('Ivory','Red','Wine','Roof')[(j//4)%4]
            g.beam(tone,(x,0,1.978),(x,-.174,.742),.021,4)
        g.box('Bronze',0,-.149,1.232,w-.19,.074,.063)
        for j in (-1,1):
            g.box('Wood',.172*j,0,.18,.136,d-.05,.082)
    elif n==2:
        for j in range(6):
            x=(j-2.5)*w*.144
            g.beam('Canvas',(x,0,2.03),(x,0,1.51),.012,5)
            g.turn('Cypress',x,0,[(.042,1.14),(.117,1.27),(.031,1.619)],7)
            for k in range(5):
                a=2.4*k+j
                g.beam('Green' if k%2 else 'Lime',(x,0,1.548),(x+.111*cos(a),.106*sin(a),1.13+.045*(k%3)),.039,4)
        g.box('Wood',0,0,.668,w-.163,d,.071)
    elif n==14:
        for j in range(4):
            x=(j-1.5)*w*.202
            g.box('Bronze',x,0,1.912,.037,.136,.091)
            g.band('Wood',x,0,.089,1.758,.024,.116,8)
            g.turn('Wine' if j==3 else 'Ash',x,0,[(.156,1.241),(.196,1.337),(.177,1.571),(.056,1.786)],7)
            g.box('Ivory',x,-.181,1.417,.137,.037,.144)
        g.box('Wood',0,0,.424,w-.138,d,.049)
    else:
        for j in range(4):
            x=(j-1.5)*w*.201
            z=.94+(j%3)*.212
            g.beam('Bronze',(x,0,2.02),(x,0,z+.38),.02,6)
            g.turn('Iron',x,0,[(.042,z),(.175,z+.047),(.148,z+.085)],8)
            g.turn('Window' if j%2 else 'Mist',x,0,[(.125,z+.079),(.152,z+.296),(.109,z+.361)],8)
            g.turn('Bronze',x,0,[(.132,z+.343),(.046,z+.44)],8)


def _station(g,w,d,kind,n):
    _table(g,w,d,'Iron','Slate' if kind in ('press','lab') else 'Wood')
    with at(g,0,0,.921):
        if kind=='lab':
            # Two calibrated collecting tanks and a graduated standpipe.
            for j in (-1,1):
                x=j*w*.281
                g.turn('Jade',x,0,[(.26,0),(.209,.742),(.166,.816)],10)
                for z in (.031,.561,.802):
                    g.turn('Bronze',x,0,[(.273-.079*z,z),(.269-.079*z,z+.051)],10)
                g.beam('Brass',(x,0,.84),(x,0,1.256),.056,7)
            g.box('Bronze',0,0,1.257,w*.601,.124,.126)
            g.turn('Mist',0,0,[(.076,0),(.076,1.208)],9)
            for j in range(8):
                g.box('Black',-.026,-.068,.1+j*.141,.09,.023,.016)
        elif kind=='stove':
            for x in (-.278*w,.278*w):
                g.turn('Black',x,0,[(.302,0),(.322,.067)],12)
                g.turn('Bronze',x,0,[(.164,.056),(.264,.17),(.264,.351)],10)
                g.turn('Wine',x,0,[(.215,.349),(.215,.36)],12)
                g.beam('Wood',(x,0,.231),(x+.206,.144,.61),.021,6)
            g.turn('Iron',0,0,[(.253,.963),(.216,1.024),(.105,1.114),(.105,1.702)],9)
        elif kind=='press':
            g.box('Iron',0,0,.072,.857,.527,.141)
            for x in (-.315,.315):
                g.turn('Bronze',x,0,[(.071,.14),(.071,.979)],8)
            g.box('Wood',0,0,.977,.943,.316,.162)
            g.turn('Iron',0,0,[(.195,.264),(.166,.392),(.079,.422),(.079,1.287)],9)
            g.beam('Brass',(-.391,0,1.254),(.391,0,1.254),.048,7)
            for j in range(6):
                x=.65+.073*(j%3)
                g.turn('Gold',x,-.16+.112*(j//3),[(.032,0),(.032,.045+.024*j)],7)
        elif kind=='plants':
            for j in range(5):
                x=w*.177*(j-2)
                g.turn('Stone',x,0,[(.099,0),(.147,.21),(.163,.27)],9)
                g.turn('Ash',x,0,[(.131,.267),(.131,.278)],9)
                for k in range(5):
                    a=2.395*k+j
                    g.beam('Green' if k%2 else 'Lime',(x,0,.26),(x+.14*cos(a),.14*sin(a),.436+.12*(j%3)),.04,4)
        elif kind=='lunch':
            for s in (-1,1):
                x=.268*w*s
                g.turn('Ivory',x,0,[(.155,.005),(.204,.042)],11)
                g.turn('Canvas',x,0,[(.102,.044),(.121,.115),(.069,.169)],8)
                _cup(g,x-.28,.107,0)
            g.turn('Roof',0,0,[(.108,0),(.127,.163),(.051,.341),(.061,.41)],9)
        elif kind=='study':
            for j in range(3):
                with at(g,(j-1)*w*.307,.027,0,(j-1)*.078):
                    _book(g,0,0,0,.331,.39,('Wine','Green','Roof')[j])
                    g.box('Ivory',0,-.048,.07,.297,.245,.01)
                    g.box('Black',.085,-.054,.082,.017,.167,.016)
        elif kind=='scale':
            g.turn('Iron',0,0,[(.226,0),(.119,.153),(.051,.164),(.051,1.174)],9)
            g.box('Brass',0,0,1.036,w-.221,.091,.072)
            for s in (-1,1):
                x=s*w*.332
                z=.576+s*.069
                for k in (-1,1):
                    g.beam('Brass',(x,0,1.033),(x+k*.189,0,z),.009,5)
                g.turn('Gold',x,0,[(.093,z-.089),(.234,z)],11)


def _clock(g,w,d,face,n):
    g.box('Wood',0,0,1.133,w,d,2.241,0,.037)
    for j in (-1,1):
        g.box('Bronze',w*.428*j,-d*.5,.996,.113,.119,1.964)
    g.box('Black',0,-d*.5,.779,w-.216,.062,1.309)
    g.box('Brass',0,-d*.5-.034,.977,.033,.036,1.073)
    with at(g,0,-d*.5-.057,.548,0,True):
        g.turn('Gold',0,0,[(.201,.004),(.162,.089)],13)
    with at(g,0,-d*.5-.031,1.754,0,True):
        _dial(g,min(.463,w*.421),face,1.448+n*.84)


def _board(g,w,d,tone,n):
    for s in (-1,1):
        g.box('Wood',s*w*.426,0,1.092,.068,.062,2.157)
        g.box('Ash',s*w*.426,0,.059,.117,d,.113)
    g.box('Wood',0,0,1.522,w,.107,1.24)
    g.box(tone,0,-.069,1.526,w-.114,.041,1.113)
    if n==6:
        for s in (-1,1):
            for t in (-1,1):
                g.box('Brass',s*.364,-.106,1.531+t*.217,.646,.046,.344,s*t*.083,.013)
        g.box('Gold',0,-.135,1.48,.083,.058,.873)
    elif n in (10,11):
        with at(g,0,-.097,1.491,0,True):
            for j in range(6):
                g.band('Ivory',w*(j-2.5)*.133,.193,.086,.00,.016,.006,12)
            for y in (-.11,-.252):
                g.box('Ivory',0,y,.004,w*.827,.021,.007)
    else:
        for j in range(4):
            x=w*(j-1.5)*.203
            g.box('Ivory',x,-.103,1.551,w*.146,.027,.527)
            g.box('Red',x,-.119,1.68,.138,.012,.044)
            for k in range(4):
                g.box('Ash',x,-.12,1.573-.047*k,w*.098,.009,.013)


def _layout(room,n,a,b,mid,walls):
    g=room.g
    s=(-1,1,1,-1,-1,1,-1,1,-1,1,-1,-1,1,-1,1,1,-1,1,-1)[n]
    desk_x=s*(1.038+.068*(n%4))
    desk_y=b-1.07

    def place(fn,x,y,w,d,tone,side=0):
        # Side units face the centre aisle. The others face toward the lift.
        width,depth=(d,w) if side else (w,d)
        walls.append([x-width/2,y-depth/2+mid,x+width/2,y+depth/2+mid])
        with at(g,x,y,0,-side*pi/2):
            fn(g,w,d,tone,n)

    def unit(fn,t,y,w,d,tone):
        place(fn,t*(a-.336-d/2),y,w,d,tone,t)

    def back(fn,tone,w=1.986,d=.57):
        place(fn,-s*1.274,b-.329-d/2,w,d,tone)

    def divider(t,y,tone,width=1.994):
        place(_board,t*(a-.333-width/2),y,width,.303,tone)

    def bed(t,y,tone):
        place(_bed,t*(a-1.38),y,2.06,1.088,tone)

    def seat(t,y,tone,w=1.82):
        unit(_bench,t,y,w,.572,tone)

    def shelves(t,y,tone,w=2.08):
        unit(_rack,t,y,w,.563,tone)

    def table(t,y,kind,w=2.14):
        unit(_station,t,y,w,.839,kind)

    def frame(t,y,tone,w=2.21):
        unit(_a_frame,t,y,w,.788,tone)

    if n==0:
        # Beds in two bays divided by the admission board.
        for t in (-1,1):
            bed(t,-1.352,'Roof' if t>0 else 'Jade')
            bed(t,1.069,'Ivory')
            divider(t,-.185,'Cobalt')
        back(_rack,'drawers')
    elif n==1:
        table(1,1.028,'lab',2.527)
        shelves(1,-1.659,'pots')
        table(-1,-1.114,'scale')
        unit(_clock,-1,1.244,1.298,.692,'Black')
        back(_board,'Jade')
    elif n==2:
        frame(-1,-1.473,'Wood')
        frame(-1,1.331,'Wood')
        shelves(1,1.434,'pots')
        table(1,-1.317,'plants')
        back(_rack,'pots')
    elif n==3:
        for t in (-1,1):
            shelves(t,-1.536,'drawers',2.248)
            table(t,1.411,'plants')
        back(_station,'plants',2.085,.747)
    elif n==4:
        table(-1,1.174,'stove',2.474)
        shelves(-1,-1.56,'pots')
        table(1,-.891,'lunch',2.347)
        seat(1,1.703,'Lichen')
        back(_rack,'pots')
    elif n==5:
        frame(1,.933,'Bronze',2.771)
        frame(-1,-1.432,'Iron')
        seat(1,-1.587,'Canvas')
        shelves(-1,1.582,'drawers')
        back(_a_frame,'Iron',2.196,.803)
    elif n==6:
        divider(-1,-.317,'Black')
        seat(-1,-1.762,'Canvas')
        table(-1,1.573,'study')
        table(1,-1.17,'press')
        unit(_board,1,1.687,2.361,.454,'Iron')
        back(_rack,'drawers')
    elif n==7:
        bed(-1,-1.781,'Canvas')
        bed(-1,.252,'Cobalt')
        bed(1,-1.527,'Jade')
        bed(1,.355,'Wine')
        back(_rack,'bolts',1.936,.517)
        unit(_bench,-1,1.996,1.197,.523,'Cobalt')
        unit(_bench,1,2.15,1.199,.522,'Wine')
    elif n==8:
        for j in range(3):
            unit(_clock,1,1.45*(j-1),1.239,.651,('Black','Ivory','Jade')[j])
        unit(_clock,-1,1.436,1.381,.651,'Cobalt')
        table(-1,-1.004,'study')
        back(_board,'Wine')
    elif n==9:
        frame(1,-.618,'Wood',2.46)
        shelves(1,1.988,'bolts',1.969)
        shelves(-1,-1.437,'bolts')
        frame(-1,1.577,'Ash')
        back(_rack,'bolts')
    elif n==10:
        for t in (-1,1):
            table(t,-1.508,'study')
            table(t,1.116,'study')
        back(_board,'Black',2.22,.441)
    elif n==11:
        frame(-1,-.723,'Bronze')
        unit(_board,-1,1.751,1.972,.413,'Cobalt')
        for j in (-1,0,1):
            place(_bench,2.697,1.606*j-.142,1.972,.552,'Wine')
        back(_a_frame,'Wood',2.098,.613)
    elif n==12:
        # The chair faces the window on the pilots' side.
        bed(1,.718,'Wine')
        divider(1,-.383,'Roof')
        seat(1,-1.958,'Ivory',1.474)
        table(-1,-.979,'lunch',2.233)
        shelves(-1,1.669,'books')
        back(_bench,'Canvas',1.937,.647)
    elif n==13:
        shelves(-1,-1.312,'drawers')
        table(-1,1.307,'press')
        table(1,-1.301,'scale')
        seat(1,1.573,'Jade')
        back(_rack,'drawers',1.746)
    elif n==14:
        for t in (-1,1):
            shelves(t,1.296,'parcels')
            frame(t,-1.35,'Wood')
        back(_board,'Roof')
    elif n==15:
        bed(1,-1.491,'Canvas')
        bed(-1,-1.339,'Wine')
        table(-1,1.341,'lunch')
        seat(1,1.239,'Wood')
        back(_clock,'Black',1.167,.659)
    elif n==16:
        for t in (-1,1):
            shelves(t,-1.761,'books')
            shelves(t,1.452,'parcels')
            divider(t,-.045,'Porphyry',2.356)
        back(_rack,'books',2.121)
    elif n==17:
        for t in (-1,1):
            for y in (-1.591,-.243,1.173):
                place(_bench,t*2.818,y,2.243,.613,'Porphyry')
        back(_board,'Black')
    elif n==18:
        table(-1,-1.458,'scale')
        shelves(-1,1.278,'drawers')
        table(1,.759,'press',2.648)
        unit(_clock,1,-1.811,1.126,.528,'Ivory')
        back(_rack,'drawers')

    walls.append([desk_x-.978,mid+desk_y-.434,desk_x+.978,mid+desk_y+.434])
    with at(g,desk_x,desk_y):
        _desk(g,n,('Ash','Wood','Slate','Wood','Ash','Stone')[room.d],room.fabric)
    return desk_x,desk_y-.12


def shell(room,level,a,b,mid,sill):
    """Replace one solid storey inside House.skyline, before exterior panes
    and cornices. Never append upper walls to the street collision survey.
    """
    pair=(room.i,level)
    name=FLOORS[pair]
    n=list(FLOORS).index(pair)
    g=room.g
    z=sill+.10
    walls=[[-1.052,mid-b+.145,1.052,mid-b+.403]]
    dark=room.dark
    lining=('Ivory','Wood','Bronze','Marble','Wood','Marble')[room.d]
    accent=('Roof','Cobalt','Porphyry','Cypress','Green','Wine','Roof','Canvas',
            'Cobalt','Wine','Jade','Porphyry','Cobalt','Jade','Roof','Wine','Porphyry','Red','Jade')[n]
    with at(g,0,mid,z):
        # Continuous slab under the floor, including the inset upper levels.
        g.box(room.upper,0,0,-.064,2*a,2*b,.075)
        # A staggered wood floor, or individual stone flags in wet rooms.
        wet=n in (0,1,4,5,8,13,18)
        rows,columns=(8,9) if wet else (3,21)
        for j in range(columns):
            for k in range(rows):
                x=(2*a-.31)*((j+.5)/columns-.5)
                y=(2*b-.31)*((k+.5)/rows-.5)
                m=('Lichen' if (j+3*k)%7==0 else 'Slate') if wet else ('Ash' if (j+2*k+n)%6==0 else 'Wood')
                g.box(m,x,y,-.018,(2*a-.31)/columns-.009,(2*b-.31)/rows-.008,.036)
        g.box('Ash',0,0,2.595,2*a-.306,2*b-.306,.086)
        for t in (-1,0,1):
            g.box(dark,0,b*.562*t,2.496,2*a-.291,.143,.139)
            for s in (-1,1):
                g.box(lining,s*(a-.366),b*t*.562,2.395,.382,.192,.096)
        for side in range(4):
            _wall(room,side,b if side%2 else a,a if side%2 else b,dark,lining,n)
        with at(g,0,-b):
            _lift(g,level+1,room.levels)

        import upstairs_finish
        upstairs_finish.pavement(g,n,a,b,accent)
        if n>=9:
            upstairs_finish.south(g,n,a,b)
        px,py=_layout(room,n,a,b,mid,walls)
        # The brass lamp shade fits under the beams and stays above head level.
        g.turn('Bronze',0,0,[(.283,2.239),(.218,2.301),(.088,2.338),(.081,2.449)],11)
        g.turn('Window',0,0,[(.062,2.09),(.163,2.176),(.141,2.238)],11)
        g.turn('Brass',0,0,[(.044,2.042),(.082,2.104)],9)
    if room.i<=8:
        import house_canopies
        house_canopies.dress(room,level+1,a,b,mid,z)
    warm=(1.,.742,.473)
    lights=[[0,mid,z+2.033,*warm,985,6.35],
            [px-.54,mid+py-.27,z+1.78,*room.hue,542,4.22]]
    directions=(-1,1,-1,-1,1,1,-1,1,-1,1,-1,1,1,-1,1,-1,1,-1,1)
    color=((.86,.83,1.),(.91,.72,.47),(.5,.84,.69),(.99,.72,.418),(.51,.692,.887),(.76,.55,.26))[room.d]
    lights.append([directions[n]*(a-1.41),mid-.36,z+1.986,*color,753,4.94])
    return dict(name=name,level=level+1,z=z,
                bounds=[-a+.16,mid-b+.16,a-.16,mid+b-.16],
                spawn=[0,mid-b+1.75,z+1.67],
                lift=[0,mid-b+.38,z+1.32],focus=[px,mid+py,z+1.06],
                walls=walls,lights=lights)
