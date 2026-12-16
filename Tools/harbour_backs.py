"""Cab-level façades for the Six Islands. Local -Y faces the viewer.
All foot-level relief sits within the wall skin and its shallow plinth.
"""
from math import pi, cos, sin, tau
from undercroft import at, arc

SIDES = (-1,1)


def gutter(g,w,h,metal='Bronze'):
    """An exposed rain leader with cast collars, a hopper and an eaves trough."""
    b=g.box
    b('Iron',0,-.068,h-.182,w,.173,.174)
    b(metal,0,-.153,h-.122,w+.023,.056,.056)
    for s in SIDES:
        x=s*(w/2-.279)
        g.beam(metal,(x,-.043,.134),(x,-.043,h-.28),.058,7)
        g.turn('Iron',x,-.06,[(.058,h-.484),(.136,h-.331),(.142,h-.205)],8)
        for z in (.201,.732,h*.53,h-.483):
            g.turn('Brass',x,-.043,[(.073,z),(.073,z+.046)],7)


def masonry(g,w,h,trim):
    """Salt line, staggered ashlar courses and long-settled corner repairs."""
    b=g.box
    b('Basalt',0,-.023,.359,w,.055,.692)
    b(trim,0,-.031,.728,w,.103,.108)
    n=round(w/.92)
    for j in range(2):
        for k in range(n-j):
            m=('Slate','Ash','Basalt','Slate','Slate')[(3*k+j)%5]
            b(m,(k-(n-j-1)*.5)*w/n,-.051,.212+j*.31,w/n-.022,.023,.291)
    for s in SIDES:
        for j in range(int((h-1.15)/.395)):
            a=.655 if j%2 else .432
            b(trim,s*(w-a)/2,-.015,.99+j*.395,a,.05,.377)


def fanlight(g,x,z,r,h,light,stone,round_top=True):
    """Lead glazing in deep shadow with a fan of radial bars above the transom."""
    with at(g,x,0,z):
        b=g.box
        b('Black',0,-.016,h*.5,r*2+.112,.052,h+.073)
        b(light,0,-.047,h*.5,r*2-.091,.024,h-.026)
        b(stone,0,-.054,-.064,2*r+.407,.156,.153)
        b('Brass',0,-.096,-.019,2*r+.339,.097,.027)
        for s in SIDES:
            b(stone,s*(r+.053),-.041,h/2,.131,.093,h+.037)
            b('Iron',s*r/3,-.073,h/2,.046,.046,h)
        b('Iron',0,-.072,h*.55,2*r,.048,.05)
        b('Iron',0,-.061,h,2*r+.072,.087,.09)
        if not round_top:
            b(stone,0,-.061,h+.091,2*r+.298,.132,.128)
            for s in SIDES:
                b('Black',s*.56*r,-.065,h-.228,r*.81,.017,.352)
                for j in range(3):
                    b('Iron',s*.56*r,-.091,h-.113-j*.111,r*.87,.071,.044)
            return
        arc(g,stone,r-.021,r+.116,h,.781,.068,-.059,12)
        for j in range(12):
            def pt(t):
                a=t*pi/12
                return (r*cos(a),-.049,h+.781*r*sin(a))
            g.quad(light,(0,-.049,h),pt(j),pt(j+1))
            if j in (3,6,9):
                v,_,u=pt(j)
                g.beam('Iron',(0,-.073,h),(v,-.073,u),.025,5)
        b('Brass',0,-.093,h+.807*r,.148,.131,.214)


def stack(g,x,y,roof,paint,count=2):
    """Stepped pair of smoke cowls on the same flashing."""
    b=g.box
    b('Iron',x,y,roof+.112,count*.82+.322,1.056,.249)
    b(paint,x,y,roof+.342,count*.82+.126,.782,.289)
    for j in range(count):
        u=x+(j-.5*(count-1))*.82
        h=roof+1.37+.53*(j%2)
        g.turn('Basalt',u,y,[(.311,roof+.445),(.287,roof+.636),
                             (.188,roof+.753),(.188,h)],10)
        for z in (h-.263,h-.095,h+.106):
            g.turn('Brass',u,y,[(.23,z),(.23,z+.06)],10)
        g.turn(paint,u,y,[(.104,h),(.106,h+.181),(.349,h+.189),
                          (.351,h+.262),(.062,h+.431)],12)


def placard(c,title,x,h,w,base,accent):
    g=c.g
    g.box(base,x,-.042,h,w,.079,1.086)
    for s in SIDES:
        g.box(accent,x,-.091,h+s*.483,w-.131,.033,.044)
        g.box(accent,x+s*(w*.5-.147),-.087,h,.056,.025,.931)
    c.words(title,x,-.095,h,0,w-.573,.678)


def seal(g,x,z,r,tint,iris):
    """A local printer's mark. Overlapping shutter leaves or a rising sun."""
    with at(g,x,-.038,z,0,True):
        g.turn('Black',0,0,[(r,-.035),(r,.008)],24)
        g.band('Brass',0,0,r,.01,.068,.019,24)
        for j in range(12):
            a=tau*j/12
            def v(t,angle):
                return (r*t*cos(angle+a),r*t*sin(angle+a),.035)
            g.quad(tint if j%2 else 'Gold',v(.29,.22),v(.89,0),v(.89,.42),
                   v(.39,.72) if iris else v(.29,.64))
        g.turn('Opal' if iris else 'Window',0,0,[(r*.202,.014),(r*.202,.046)],16)


def civic(c):
    g=c.g
    for s in SIDES:
        trim='Marble'
        with at(g,s*10,11.565,0,pi):
            masonry(g,14.464,6.1,trim)
            gutter(g,14.401,6.169,'Roof')
            # Four stained lancets flank the gilded city seal.
            for u in (-5.237,-2.738,2.738,5.237):
                fanlight(g,u,1.562,.853,2.852,'Cobalt' if u*s<0 else 'Jade',trim)
            seal(g,0,4.119,1.131,'Roof',False)
            placard(c,'ROLLS' if s<0 else 'COUNCIL',0,2.039,3.351,'Cobalt','Gold')
            for j in range(19):
                g.box('Marble',(j-9)*.713,-.102,5.712,.263,.223,.292)
            g.box('Marble',0,-.069,5.899,14.418,.226,.166)
        with at(g,s*17.2395,7.501,0,s*pi/2):
            # The original gallery fanlights rise to 4.71 m. The oculi
            # sit above their crowns in a shared band of inlaid basalt.
            g.box('Basalt',0,-.024,5.296,7.712,.071,.926)
            for u in (-1.79,1.79):
                with at(g,u,-.054):
                    seal(g,0,5.297,.431,'Jade',True)
            g.box('Marble',0,-.051,4.779,7.712,.129,.104)
            for u in (-3.526,0,3.526):
                g.box('Marble',u,-.028,2.653,.327,.126,4.152)
                for a in (-.088,.088):
                    g.box('Bronze',u+a,-.096,2.624,.048,.058,3.827)
            for j in range(11):
                g.box('Brass',(j-5)*.671,-.093,5.928,.173,.176,.214)
    # Leave the cloister open down to the flagstones. Short scuppers
    # discharge through its rear eave, above the existing four piers.
    g.box('Roof',-10.287,-11.342,4.497,13.808,.146,.169)
    for j in range(4):
        x=-16.297+4.193*j
        g.beam('Bronze',(x,-11.251,4.469),(x,-11.703,4.339),.108,8)
        g.box('Gold',x,-11.377,4.449,.281,.105,.277)


def waterfront(c,market):
    g=c.g
    paint='Cypress' if market else 'Cobalt'
    with at(g,-10,10.926,0,pi):
        # Suspended from the two existing rear bays. Keep the aisles open.
        for s in SIDES:
            x=3.196*s
            for t in SIDES:
                g.box('Iron',x+t*1.913,.017,3.66,.052,.082,.99)
            title=('ORCHARDS','BY THE POUND') if market else ('ICE HOUSE','FIRST CATCH')
            placard(c,title[s>0],x,3.321,4.382,paint,'Brass')
    for s in SIDES:
        with at(g,-10+7.028*s,7,0,s*pi/2):
            # Gable wheel and radiating ironwork on the open hall.
            g.box('Iron',0,0,4.169,7.631,.136,.191)
            for j in (-3,-2,-1,1,2,3):
                g.beam('Brass',(j,0,4.214),(0,0,5.379),.052,6)
            seal(g,0,4.869,.658,'Green' if market else 'Roof',False)
    if market:
        with at(g,8.359,10.737,0,pi):
            placard(c,'THE THIRD PEAR',0,1.876,6.881,'Wine','Canvas')
            for s in SIDES:seal(g,s*4.061,1.924,.503,'Green',False)


def institute(c):
    g=c.g
    # Filigree across the two open end lunettes of the whale gallery.
    for s in SIDES:
        with at(g,-10+s*6.768,7.267,0,s*pi/2):
            g.box('Brass',0,0,6.419,8.407,.181,.134)
            for j in range(-7,8):
                u=j*.498
                h=2.531*(1-(u/4.183)**2)**.5
                g.box('Iron',u,0,6.418+h*.5,.057,.089,h)
            arc(g,'Bronze',4.056,4.197,6.406,.612,.089,0,20)
            seal(g,0,7.296,.831,'Jade',True)
    # Corroded rain channels beneath the three sawtooth roof valleys.
    for j in range(3):
        x=3.218+j*4.496
        g.box('Roof',x,7.235,6.824,.276,8.611,.239)
        for s in SIDES:
            g.box('Bronze',x,7.235+s*4.263,6.821,.316,.178,.289)


def nights(c,s,freight):
    """Rear advertisement walls and side returns, in water_nights.House space."""
    g=c.g
    north=s>0
    for west in (True,False):
        if freight and west:continue  # Open gantry yards.
        if freight:
            h=5.647 if north else 4.641
            rear,side,mid=8.9155,7.143,4.549
            field,accent=('Porphyry','Gold') if north else ('Cobalt','Roof')
            label='GILT CROWS' if north else 'TIDE HOUNDS'
        elif west:
            h=6.17 if north else 5.52
            rear,side,mid=9.035,7.1695,4.704
            field,accent=('Wine','Gold') if north else ('Cobalt','Jade')
            label='RUBY WAKE' if north else 'BLACK IRIS'
        else:
            h=4.813 if north else 4.131
            rear,side,mid=8.962,7.1215,6.195
            field,accent=('Cobalt','Brass') if north else ('Wine','Canvas')
            label='TIDE DRY GIN' if north else 'LATE SUPPER'
        trim='Iron' if freight else 'Bronze'
        light='Window' if north else 'Jade'
        with at(g,-10 if west else 10,s*2.48,0,0 if north else pi):
            with at(g,0,rear,0,pi):
                masonry(g,14.231,h,trim)
                gutter(g,14.153,h,accent)
                for t in SIDES:
                    for j in range(2):
                        fanlight(g,t*(3.668+j*1.788),1.217,.646,h-2.726,
                                 light if j else 'Cobalt',trim,west)
                placard(c,label,0,1.679,5.061,field,accent)
                radius=(h-2.754)*.428
                if freight:
                    from water_nights import badge
                    badge(g,north,0,-.024,2.317+radius,radius)
                else:
                    seal(g,0,2.317+radius,radius,accent,not north)
                for k in range(23):
                    g.box(trim,(k-11)*.617,-.021,h+.247,.421,.291,.302)
                g.box(accent,0,-.017,h+.421,14.205,.323,.084)
            for t in SIDES:
                if not west and not freight and t!=-s:continue
                short=not west and not freight
                w=5.103 if short else 8.501
                with at(g,side*t,mid,0,t*pi/2):
                    masonry(g,w,h,trim)
                    for j in range(2 if short else 3):
                        u=(j-.5 if short else j-1)*2.364
                        fanlight(g,u,1.336,.799,h-2.825,
                                 'Cobalt' if j%2 else light,trim,west)
                    g.box(accent,0,-.056,h-.463,w,.163,.092)
                    g.box('Basalt',0,-.044,1.074,w,.108,.098)
            stack(g,3.79 if north else -3.79,6.998,h+.106,field,3 if freight else 2)


def build(c,i):
    if i in (0,1):waterfront(c,i==1)
    elif i==2:civic(c)
    elif i==3:institute(c)
    elif i in (4,5):
        for s in SIDES:nights(c,s,i==5)

