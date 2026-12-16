"""Workshop rows along Shuttle Row. All coordinates relative to a local south front.
The blade letters are added last in the world frame used by city.words.
"""
from math import pi, tau, sin, cos
from houses import PLANS
from undercroft import at, tube

# Word, lacquer, seam, diffused light, blade height above pavement.
TRADES = (
    ('CAST','Wine','Bronze','Window',3.04),
    ('GUILD','Cobalt','Brass','Opal',3.35),
    ('HOURS','Black','Gold','Window',3.04),
    ('INDIGO','Cobalt','Roof','Opal',3.18),
    ('ROLL','Jade','Brass','Window',3.51),
    ('WASH','Wine','Roof','Opal',2.89),
)
SIDES=(-1,1)


def blade(g,x,word,paint,metal,light,z):
    # Edge-on to incoming visitors, double-sided for the long street view.
    h=.426*len(word)+.51
    for top in (z+.14,z+h-.14):
        g.box('Iron',x,-4.74,top,.24,.32,.35,0,.012)
        g.box(metal,x,-5.32,top,.082,1.22,.097)
        for s in SIDES:
            g.beam('Black',(x+s*.08,-4.7,top+.22),(x,-5.27,top),.027,6)
    with at(g,x,-5.73,z):
        g.box('Iron',0,0,h/2,.184,.80,h,0,.031)
        for side in SIDES:
            g.box(light,0,side*.406,h/2,.092,.021,h-.22)
            for d in SIDES:
                g.box(metal,d*.094,side*.38,h/2,.039,.065,h-.03)
            with at(g,side*.089,0,h/2,side*pi/2,True):
                g.box(light,0,0,.007,.71,h-.156,.023)
                g.box(paint,0,0,.021,.648,h-.226,.024)
                for k in SIDES:
                    for j in range(3):
                        g.box('Gold',(j-1)*.117,(h/2-.168)*k,.043,.065,.065,.022,pi/4)
        for top in (0,h):
            g.box(metal,0,0,top,.245,.905,.088,0,.015)
            for j in SIDES:
                g.turn('Gold',0,j*.34,[(.037,top-.083),(.034,top+.082)],7)


def display(g,i,span,s,paint,metal,light):
    """Merchandise on the original sill within its collision footprint."""
    with at(g,0,-4.406,1.237):
        g.box('Wood',0,0,.032,span-.14,.182,.062,0,.012)
        g.box(metal,0,-.092,.037,span-.16,.01,.022)
        if i==6:
            # Small cast test bells in six pitches per side.
            for k in range(6):
                x=(k-2.5)*(span-.36)/6
                h=.268+.040*(5-k if s>0 else k)
                with at(g,x,0,0):
                    # Flat-sided brass forms with a turned foot and crown.
                    g.turn('Bronze',0,0,[(.089,.067),(.091,.103),(.065,.14),(.048,h-.029),(.012,h)],10)
                    g.turn('Gold',0,0,[(.089,.105),(.083,.121)],10)
                    with at(g,0,0,h+.019,0,True):
                        g.band('Brass',0,0,.036,-.018,.014,.036,10)
        elif i==8:
            for k in range(3):
                x=(k-1)*.486
                with at(g,x,-.031,.317+(.088 if k==1 else 0),0,True):
                    g.box('Wood',0,-.112,0,.359,.298,.106,0,.017)
                    g.turn(metal,0,0,[(.174,-.052),(.193,.043)],18)
                    g.turn('Ivory',0,0,[(.158,.044),(.158,.051)],18)
                    for j in range(12):
                        t=tau*j/12
                        g.box('Black',.127*cos(t),.127*sin(t),.056,.03,.012,.011,t)
                    for t,r in ((.6+k*1.2,.044),(.42*s,.065)):
                        g.box('Black',r*cos(t),r*sin(t),.061,2*r,.015,.013,t)
        elif i==9:
            for k in range(8):
                m=('Velvet','Wine','Red','Canvas','Ivory','Jade','Roof','Cobalt')[k]
                x=(k-3.5)*(span-.32)/8
                h=.40+.065*cos(k*pi/2)
                g.turn(m,x,0,[(.049,.065),(.085,.099),(.09,h-.109),(.047,h-.056),(.052,h-.019)],10)
                g.turn('Brass',x,0,[(.053,h-.023),(.053,h)],8)
                g.turn('Wood',x,0,[(.031,h),(.032,h+.041)],8)
        elif i in (7,10):
            for j in range(13):
                x=(j-6)*(span-.34)/13
                h=.258+.14*abs(sin(2.1*j))
                m=('Wine','Wood','Cobalt','Green')[(j+i)%4]
                g.box(m,x,0,.069+h/2,(span-.46)/13,.144,h)
                for a in (.107,h+.025):
                    g.box('Brass',x,-.076,a,(span-.49)/13,.012,.025)
        else:
            for j in (-1,0,1):
                for t in range(3+(j==0)):
                    x=j*.592+.023*sin(j+t)
                    g.box(('Ivory','Wine','Jade','Marble')[(j+t)%4],x,0,.11+.098*t,.527,.184,.096,0,.028)
                    g.box('Ivory',x,-.093,.094+.098*t,.466,.013,.018)


def small_lamp(g,light,metal,cloth):
    # Hand-folded shade enclosing a fluted paper lantern.
    g.turn('Iron',0,0,[(.034,.40),(.034,.56)],8)
    g.turn(metal,0,0,[(.208,.37),(.129,.409),(.067,.454)],14)
    if cloth:
        g.turn(light,0,0,[(.068,.01),(.137,.079),(.151,.182),(.134,.302),(.081,.367)],12)
        for k in range(6):
            r=.136+.017*sin(pi*k/5)
            g.turn('Wood',0,0,[(r,.073+.044*k),(r,.082+.044*k)],12)
    else:
        g.turn(light,0,0,[(.066,.031),(.098,.112),(.101,.374)],10)
        for j in range(6):
            x,y=.115*cos(j*pi/3),.115*sin(j*pi/3)
            g.beam('Iron',(.73*x,.73*y,.022),(x,y,.39),.009,5)
    g.turn('Black',0,0,[(.054,0),(.097,.026),(.098,.05)],10)


def window(g,i,u,span,s,paint,metal,light):
    with at(g,u,0,0):
        display(g,i,span,s,paint,metal,light)
        a=span/2-.025
        # Raised slats beneath the existing scalloped canvas on the dye side.
        n=(3,7,4,4,5,3)[i-6]+(s==1)
        for j in range(n):
            z=3.09-.071*j
            g.box('Iron' if i<9 else 'Wood',0,-4.704,z,2*a,.063,.069)
            g.box(metal,0,-4.739,z-.022,2*a,.016,.014)
        g.box(paint,0,-4.72,z-.073,2*a,.09,.078)
        for side in SIDES:
            g.box(metal,side*a,-4.722,(3.1+z)*.5,.075,.104,3.3-z)
        if i<9:
            # Convex standing seam cowl with a separate reflective soffit.
            for k in range(6):
                t=k/6; v=t+1/6
                def point(d,x):
                    return x,-4.647-.99*d,3.263-.312*d*d
                for x in (-a,a):
                    g.beam(metal,point(t,x),point(v,x),.031,6)
                p=(point(t,-a),point(v,-a),point(v,a),point(t,a))
                g.quad(paint,*p)
                g.quad('Black',*((x,y,z-.028) for x,y,z in reversed(p)))
                for j in range(1,6):
                    x=a*(j/3-1)
                    g.beam('Bronze',point(t,x),point(v,x),.015,5)
            g.box('Iron',0,-5.64,2.917,2*a+.092,.103,.143)
            g.box(metal,0,-5.69,2.9,2*a+.055,.032,.051)
            for side in SIDES:
                g.beam('Iron',(side*a,-4.661,2.557),(side*a,-5.639,2.931),.042,7)
        d=-5.501 if i<9 else -4.974
        g.box('Black',0,d,2.973,span-.168,.105,.054)
        g.box(light,0,d,2.939,span-.231,.086,.033)
        if s>0 or i in (6,9):
            with at(g,s*(a-.283),d,2.433):
                small_lamp(g,'Window',metal,i>=9)


def condenser(g,paint,metal):
    # Radiator, segmented fan, motor and a perforated protective grill.
    g.box('Iron',0,0,.431,1.201,.496,.843,0,.027)
    g.box('Marble',0,-.251,.429,1.187,.055,.792)
    for j in range(12):
        g.box('Black',.391,-.293,.174+.045*j,.236,.033,.019)
    g.box(paint,.375,-.291,.72,.245,.032,.092)
    g.box('Window',.451,-.314,.72,.048,.015,.024)
    with at(g,-.157,-.294,.426,0,True):
        g.turn('Black',0,0,[(.36,-.024),(.36,.004)],24)
        for j in range(6):
            a=tau*j/6
            g.box('Iron',.183*cos(a),.183*sin(a),.018,.254,.113,.026,a+.41)
        for j in range(5):
            g.band('Brass' if j==4 else 'Slate',0,0,.106+j*.062,.037,.012,.016,20)
        for j in range(4):
            g.box('Slate',0,0,.051,.702,.013,.016,j*pi/4)
        g.turn(metal,0,0,[(.08,.015),(.094,.061),(.065,.082)],12)
    for j in (-1,1):
        g.box('Iron',.46*j,.069,-.027,.083,.748,.073)
        tube(g,'Bronze',[(.59*j,.03,.2),(.68*j,.03,.24),(.68*j,.04,.55),(.68*j,.42,.66)],.031,7)

def gallery(g,w,side,y,z,paint,metal,light,cloth,level):
    """A curved maintenance gallery under the occupied room's real windows."""
    with at(g,0,y,z):
        center=-side*w*.317
        half=w*.329+1.01
        def rail(f):
            return center+half*f,-.82-.41*(1-f*f)
        n=18
        rim=[rail(-1.+2*j/n) for j in range(n+1)]
        for j in range(n):
            (x,a),(u,b)=rim[j:j+2]
            g.quad('Slate',(x,a,.06),(u,b,.06),(u,.017,.06),(x,.017,.06))
            g.quad('Black',(x,.017,-.071),(u,.017,-.071),(u,b,-.071),(x,a,-.071))
            g.quad(paint,(x,a,-.071),(u,b,-.071),(u,b,.064),(x,a,.064))
            g.beam('Iron',(x,a,-.075),(x,0,-.075),.034 if j%3==0 else .014,5)
        for h,m,r in ((.056,metal,.024),(.212,'Iron',.026),(.824,metal,.019),(1.011,'Iron',.044)):
            tube(g,m,[(rim[0][0],0,h)]+[(x,y,h) for x,y in rim]+[(rim[-1][0],0,h)],r,6)
        for j,(x,a) in enumerate(rim):
            g.box('Iron',x,a,.538,.058 if j%3==0 else .026,.046,.974)
            if j%3==0:
                g.box(metal,x,a,.172,.088,.079,.139)
                g.beam('Iron',(x,-.045,-.366),(x,a*.74,-.067),.051,5)
            if j%6==3:
                g.box(light,x,a-.017,-.027,.376,.023,.036)
        for x,a in (rim[0],rim[-1]):
            g.box('Iron',x,a*.5,0,.073,-a,.116)
            for j in (1,2):
                g.box('Iron',x,a*j/3,.533,.031,.035,.946)
        # Shaped eaves on the textile side. On the smiths' side a sheet
        # canopy with three heavy cantilevers and exposed lighting beneath.
        for k in range(14):
            dx=half*(2*k/14-1)+center
            end=dx+half/7
            depth=1.05+.23*sin((k+.5)*pi/14)
            g.box(paint if not cloth or k%4 else 'Wood',(dx+end)/2,-depth/2,2.271,half/7+.003,depth,.094)
            g.box(metal,(dx+end)/2,-depth,2.273,half/7+.013,.043,.132)
        for f in (-.89,0,.89):
            x,a=rail(f)
            g.beam('Iron',(x,-.049,2.683),(x,a,2.26),.033,6)
            g.box('Iron',x,-.45,2.183,.127,.903,.095)
        g.box(light,center,-.849,2.21,half*1.85,.052,.034)
        if cloth:
            # Weighted linen over the rail. Pleats follow the steel arc.
            for k,m in enumerate(('Ivory','Roof','Wine','Canvas')):
                start=-.82+.246*k+.31*level
                for j in range(6):
                    def point(v,h):
                        x,a=rail(start+v*.029)
                        return (x,a-.055-.026*cos(v*pi),h)
                    top=1.055
                    foot=.30+.057*k
                    p=(point(j,foot),point(j+1,foot),point(j+1,top),point(j,top))
                    g.quad(m,*p)
                    g.quad(m,*reversed(p))
                    g.beam('Gold',point(j,foot+.062),point(j+1,foot+.062),.012,5)
                    g.beam(m,point(j,top),point(j+1,top),.036,6)
        else:
            for j in range(2):
                with at(g,center+side*(.362+.72*j),-.542,.062):
                    drum(g,.301,.828 if not j else .743,paint,metal)


def drum(g,r,h,paint,metal):
    g.turn(paint,0,0,[(.91*r,0),(r,.041),(r,h-.031),(.94*r,h)],16)
    for z in (.046,h*.328,h*.725,h-.031):
        g.turn(metal,0,0,[(r+.023,z-.019),(r+.023,z+.019)],16)
    g.turn('Brass',r*.43,0,[(.052,h),(.052,h+.042)],8)
    g.turn('Black',r*.43,0,[(.041,h+.041),(.041,h+.045)],8)
    g.box('Ivory',0,-r-.003,h*.54,.24,.023,.141)
    g.box(paint,0,-r-.019,h*.54,.058,.013,.061,pi/4)


def ducts(g,w,side,roof,paint,metal,cloth):
    """Curved risers and a hooded vent on an existing roof, clear of its centre."""
    x=side*(w-1.24)
    with at(g,x,-2.81,roof+.1):
        g.box('Iron',0,0,.074,1.251,1.16,.21,0,.029)
        for j in range(2):
            u=(j-.5)*.586
            h=1.904+j*1.161-(.64 if cloth else 0)
            g.turn(metal,u,0,[(.239,.174),(.217,.389),(.17,.438),(.17,h)],12)
            for z in (.456,h*.65,h-.122):
                g.turn('Iron',u,0,[(.206,z),(.206,z+.086)],12)
            for a in range(4):
                v=pi*a/2
                g.box('Black',u+.161*cos(v),.161*sin(v),h+.084,.026,.028,.224)
            g.turn(paint,u,0,[(.314,h+.181),(.316,h+.209),(.078,h+.326)],14)
            if j and not cloth:
                tube(g,'Bronze',[(u,-.07,h*.79),(u,-.34,h*.79),(u,-.444,h*.69),
                     (u,-.444,.683),(.07,-.44,.516),(-.294,-.259,.516),(-.294,-.06,.516)],.066,8)


def cable_run(g,w,side,z,paint,metal):
    # Conductors between bolted porcelain eyes, with a fused junction box.
    x=side*(w-.48)
    for d in SIDES:
        u=x*d
        g.box('Black',u,-4.929,z,.126,.119,1.021)
        for k in SIDES:
            g.box('Iron',u,-4.625,z+.371*k,.129,.702,.089)
        for j in range(3):
            g.turn('Ivory',u,-4.949,[(.065,z+j*.16),(.075,z+.04+j*.16),(.052,z+.115+j*.16)],8)
    for j in range(3):
        line=[]
        for k in range(17):
            f=k/16
            line.append((x*(2*f-1),-4.953-.127*sin(f*pi),z+.052+j*.16-(.28+.102*j)*sin(f*pi)))
        tube(g,'Black',line,.017 if j else .025,5)
    g.box(paint,x,-4.784,z-.408,.321,.362,.48,0,.03)
    for j in range(3):
        g.box('Brass',x,-4.974,z-.368-j*.079,.22,.022,.019)


def dress(g,i,x,y,s,words):
    """Call immediately after city.words for the house, outside its transform."""
    if not 6<=i<12:
        return
    w,n,h,levels=PLANS[i][:4]
    word,paint,metal,light,bottom=TRADES[i-6]
    # Opposite the existing swinging insignia, taking the empty court into account.
    side=(-1,-1,1,1,1,-1)[i-6]
    yaw=pi if s<0 else 0
    bx=side*(w-.319)
    with at(g,x,y,0,yaw):
        blade(g,bx,word,paint,metal,light,bottom)
        for d in SIDES:
            window(g,i,d*(w+1.23)/2,w-2.63,d,paint,metal,light)
        for level in range(levels):
            z=h+.289+level*2.84
            inset=(.06,.30,.11)[i%3]+.42*level
            gallery(g,w-inset,side,-4.60+inset,z,paint,metal,light,i>=9,level)
            # Window coolers under the third light, leaving its upper panes exposed.
            with at(g,side*.635*(w-inset),-4.996+inset,z+.154):
                condenser(g,paint,metal)
        roof=h+.24+levels*2.84
        ducts(g,w,-side,roof,paint,metal,i>=9)
        cable_run(g,w,side,h+.492,paint,metal)
        if not levels:
            # The public wash has no upper tenancy. Keep its drying terrace,
            # mounting the condenser and rinse drums on the parapet instead.
            with at(g,-side*2.99,-4.866,roof+.054):
                condenser(g,paint,metal)
            for k in range(3):
                with at(g,side*(2.65+.64*k),-3.112,roof+.094):
                    drum(g,.28,1.14-.081*k,('Cobalt','Roof','Wine')[k],metal)
    for d in SIDES:
        for j,c in enumerate(reversed(word)):
            words(c,x+s*(bx+d*.133),y-s*5.73,bottom+.468+.426*j,
                  yaw+d*pi/2,.401,.324)

