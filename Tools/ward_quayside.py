"""Additional façade work for Pilots' Row and Salt Court.

All dimensions in metres. The front elevation lies on local Y = -4.60.
These pieces join their existing street batch and require no new walls.
"""
from math import pi, tau, sin, cos, atan2, hypot
from houses import PLANS
from undercroft import at, tube
from ward_fronts import cut

SIDES=(-1,1)
# Trade, enamel, blind, contrast, metalwork and night glass.
FINISH={
    12:('SAILCLOTH','Cobalt','Roof','Ivory','Bronze','Opal'),
    13:('TICKETS','Black','Wine','Canvas','Gold','Window'),
    14:('SUPPER','Wine','Red','Ivory','Brass','Window'),
    15:('WEIGHTS','Cobalt','Jade','Bronze','Gold','Opal'),
    16:('PAYMENTS','Porphyry','Cobalt','Brass','Gold','Window'),
    17:('PETITIONS','Jade','Wine','Roof','Brass','Mist'),
}


def blade(g,i,x,words):
    """Two-sided enamel on the pier opposite the existing carved emblem."""
    legend,field,cloth,edge,trim,glass=FINISH[i]
    h=(3.34,3.29,3.18,3.73,3.49,3.72)[i-12]
    b,t,r=g.box,g.turn,g.beam
    with at(g,x,-5.709,h):
        b('Iron',0,.966,.496,.18,.16,.915)
        b('Iron',0,-.032,.786,.099,2.193,.11)
        tube(g,trim,[(0,.956,.151),(0,.717,.226),(0,.554,.469),(0,.533,.713),
                        (0,.399,.786)],.037,6)
        for s in SIDES:
            v=.51*s
            r('Iron',(0,v,.212),(0,v,.811),.024,6)
            t(trim,0,v,[(.058,.602),(.041,.651),(.044,.731)],7)
        t(trim,0,-1.021,[(.04,.697),(.095,.771),(.082,.94),(.016,1.028)],8)
        for s in SIDES:
            with at(g,0,0,0,s*pi/2,True):
                shape=[(-.904,.192),(-.802,.357),(.802,.357),(.904,.192),(.904,-.167),
                       (.797,-.315),(.237,-.315),(0,-.447),(-.237,-.315),(-.797,-.315),(-.904,-.167)]
                cut(g,trim,shape,0,.069)
                cut(g,field,[(a*.957,b*.88) for a,b in shape],.068,.027)
                for k in SIDES:
                    b(glass,k*.76,0,.102,.067,.067,.027,pi/4)
                    b(trim,0,k*.244,.106,1.377,.024,.018)
                b(trim,0,-.32,.102,.083,.083,.027,pi/4)
            words(legend,.113*s,0,.007,s*pi/2,1.336,.267)


def valance(g,i,w):
    """Segmented storm blinds. Leave the gap over the original name board."""
    _,field,cloth,edge,trim,glass=FINISH[i]
    for s in SIDES:
        c=s*(w+1.23)/2
        length=w-2.67
        drop=(.551,.463,.639,.372,.361,.443)[i-12]
        depth=(1.005,.844,1.117,.64,.772,.662)[i-12]
        count=(7,9,8,5,5,7)[i-12]
        def hem(u,v):
            return (c+length*(u-.5),-4.612-depth*v,3.332-drop*(1-cos(v*pi*.5))-.039*sin(pi*u))
        for j in range(count):
            a,b=j/count,(j+1)/count
            material=cloth if i>=15 or j%3!=1 else edge
            for k in range(5):
                v0,v1=k/5,(k+1)/5
                plate=[hem(a,v1),hem(b,v1),hem(b,v0),hem(a,v0)]
                g.quad(material,*plate)
                g.quad(field,*[(x,y,z-.017) for x,y,z in reversed(plate)])
            tube(g,trim if i>=15 else 'Wood',[hem(a,k/5) for k in range(6)],.012,4)
            x,y,z=hem(a,1)
            u,_,h=hem(b,1)
            # Cut-out hems, piping and a repeated brass stud on every flap.
            with at(g,(x+u)*.5,y,(z+h)*.5,0,True):
                half=(u-x)*.497
                d=.104 if i==14 else .067
                cut(g,material,[(-half,0),(half,0),(half,-.118),(.68*half,-.15),
                                  (0,-.15-d),(-.68*half,-.15),(-half,-.118)],-.021,.027)
                g.box(trim,0,-.097,.011,.055,.055,.025,pi/4)
        tube(g,trim,[hem(1,k/5) for k in range(6)],.017,5)
        for j in (0,1):
            u,v,z=hem(j,1)
            g.beam('Brass',(u,-4.63,2.442),(u,v,z),.027,6)
        tube(g,trim,[hem(j*.25,1) for j in range(5)],.026,6)


def oriel(g,x,y,z,paint,metal,night,w=1.88):
    """Five projecting lights with leaded transom, hipped copper hood and sill."""
    with at(g,x,y,z):
        plan=[(-w*.5,-.015),(-w*.5,-.418),(-w*.279,-.786),
              (w*.279,-.786),(w*.5,-.418),(w*.5,-.015)]
        for scale,h,tone,depth in ((1.09,.261,'Iron',.123),(1.04,.376,metal,.065),
                                   (1.075,2.089,paint,.163),(1.119,2.24,metal,.066)):
            cut(g,tone,[(u*scale,v*scale) for u,v in plan],h,depth)
        for u,v in plan:
            g.box(metal,u,v,1.246,.071,.074,1.723)
        for j,((a,b),(c,d)) in enumerate(zip(plan,plan[1:])):
            length=hypot(c-a,d-b)
            with at(g,(a+c)/2,(b+d)/2,0,atan2(d-b,c-a)):
                cols=3 if j==2 else 1
                for k in range(cols):
                    u=length*((k+.5)/cols-.5)
                    p=length/cols
                    g.box('Black' if (j+k)%3 else paint,u,.029,1.255,p-.011,.036,1.696)
                    g.box(night if (k+j)%2 else 'Jade',u,-.005,1.892,p-.045,.031,.276)
                    g.box('Brass',u,-.029,1.909,p*.501,.041,.039)
                    if k:g.box(metal,u-p/2,-.009,1.251,.043,.068,1.672)
                g.box(metal,0,-.016,1.713,length,.062,.059)
                g.box('Bronze',0,-.009,.998,length,.05,.053)
            apex=(0,-.026,2.679)
            g.quad('Roof',(1.07*a,1.07*b,2.294),(1.07*c,1.07*d,2.294),apex)
            g.beam('Brass',(1.07*a,1.07*b,2.294),apex,.022,5)
        for s in SIDES:
            g.box(paint,s*w*.287,-.295,.188,.186,.534,.184)
            g.beam(metal,(s*w*.287,-.073,.018),(s*w*.287,-.582,.291),.051,5)


def balcony(g,x,y,z,width,depth,paint,trim,formal=False):
    """Shallow inspection walks with brackets and a return railing."""
    b,r=g.box,g.beam
    with at(g,x,y,z):
        b('Iron',0,-depth/2,.077,width,depth,.128)
        b(paint,0,-depth,.081,width+.037,.139,.189)
        b(trim,0,-depth-.071,.108,width+.082,.038,.034)
        count=max(3,round(width/.471))
        for j in range(count+1):
            u=width*(j/count-.5)
            b('Iron',u,-depth,.599,.052,.05,.921)
            if j%3==0 or j==count:
                b(trim,u,-depth,.994,.104,.116,.093)
                # Mount the knees above the lettering on the centre span.
                if abs(x+u)>2.525 or z>6:
                    r('Iron',(u,-.04,-.456),(u,-depth,.02),.062,5)
                    r(trim,(u,-.241,-.341),(u,-.268,0),.034,5)
            if j==count:continue
            with at(g,u+width/count*.5,-depth,.581,0,True):
                if formal:
                    b(trim,0,0,0,.239,.239,.032,pi/4)
                    b(paint,0,0,.023,.16,.16,.032,pi/4)
                    b(trim,0,0,0,.035,.728,.047)
                else:
                    for s in SIDES:
                        b('Iron',0,.161*s,0,.385,.038,.031,s*1.078)
                        b('Iron',0,.161*s,0,.385,.038,.031,-s*1.078)
                    b(trim,0,0,.026,.118,.118,.045,pi/4)
        for h in (.244,.933,1.071):
            b(trim if h>1 else 'Iron',0,-depth,h,width+.104,.078,.063)
            for side in SIDES:b('Iron',side*width*.5,-depth*.5,h,.059,depth,.064)
        for side in SIDES:
            for f in (.34,.68):b('Iron',side*width*.5,-depth*f,.598,.054,.054,.916)

def gutters(g,i,w,n,z):
    """Twin downpipes offset around the cornice and returning into masonry."""
    for side in SIDES:
        x=side*(w-.076)
        p=[(x,-4.497,2.556),(x,-4.891,2.626),(x,-4.954,2.749),
           (x,-4.954,z-.384),(x,-4.878,z-.181),(x,-4.68,z-.061)]
        tube(g,'Bronze' if i<15 else 'Iron',p,.079,9)
        for j in range(3+int(z>9)):
            h=2.827+(z-3.448)*j/(2+int(z>9))
            g.turn('Brass',x,-4.954,[(.097,h),(.127,h+.028),(.121,h+.092),(.083,h+.111)],8)
            g.box('Iron',x,-4.776,h+.064,.078,.408,.073)
        g.turn('Bronze',x,-4.622,[(.108,z-.124),(.171,z),(.17,z+.137)],8)
        g.box('Iron',side*w,(n-4.6)/2,z+.048,.239,n+4.775,.179)
        for k in range(8):
            u=-4.321+k*(n+4.04)/7
            g.box('Brass',side*w,u,z+.025,.287,.066,.212)


def pots(g,x,y,z,num,rise):
    """Paired courses of stone, iron tie bars and capped, salt-glazed flues."""
    span=.403*num+.262
    g.box('Porphyry',x,y,z+rise/2,span,.743,rise)
    for j in range(1,int(rise/.182)):
        h=z+j*.182
        g.box('Shale',x,y,h,span+.019,.759,.026)
        for k in range(num-(j%2)):
            u=x+.403*(k-(num-1-j%2)*.5)
            g.box('Marl',u,y,h+.091,.024,.762,.165)
    for j in (-.512,-.189,.018):
        g.box('Iron' if j<-.3 else 'Stone',x,y,z+rise+j,span+.171,.917,.126,0,.019)
    for j in range(num):
        u=x+.403*(j-(num-1)/2)
        h=z+rise
        top=h+.784+.166*(j%2)
        g.turn('Marl',u,y,[(.188,h),(.158,h+.331),(.142,top-.162),(.192,top-.048),(.192,top)],10)
        g.turn('Black',u,y,[(.14,top),(.135,top+.006)],10)
        g.band('Bronze',u,y,.167,h+.225,.043,.072,9)


def night_lamp(g,x,y,z,glass,r=.179):
    with at(g,x,y,z):
        t=g.turn
        t('Iron',0,0,[(r*.519,-.303),(r*.822,-.244),(.061,.271),(.044,.485)],7)
        t(glass,0,0,[(r*.688,-.231),(r,-.114),(r,.129),(r*.694,.201)],9)
        for k in range(6):
            h=-.178+.061*k
            t('Bronze',0,0,[(r*1.019,h),(r*1.019,h+.013)],9)
        t('Brass',0,0,[(r*1.081,.194),(r*.722,.266),(.037,.31)],9)
        t('Wood',0,0,[(r*.816,-.248),(r*.81,-.2)],9)
        for k in range(3):
            g.beam('Red',(.013*(k-1),0,-.281),(.032*(k-1),0,-.412),.015,4)


def seafarers(g,i,w,h,z):
    b,r,t=g.box,g.beam,g.turn
    _,field,cloth,edge,trim,glass=FINISH[i]
    ridge=(3.58,2.89,2.2)[i-12]
    width=2*w/(i-11)
    # Painted bargeboards, a round port in each truss, carved nailheads.
    for j in range(i-11):
        u=width*(j-(i-12)/2)
        with at(g,u,-4.807,z+.052,0,True):
            rad=(.853,.544,.364)[i-12]
            v=ridge*.39
            for side in SIDES:
                for off,m,d in ((.041,'Iron',.092),(-.153,trim,.044)):
                    r(m,(side*width/2,off,.061),(0,ridge+off,.061),d,6)
                for k in range(1,6):
                    a=k/6
                    b(trim,side*width*a*.497,ridge*(1-a),.129,.093,.093,.056,pi/4)
                r('Bronze',(side*rad*.749,v*.774,.043),(side*width*.351,.085,.046),.051,5)
            t('Black',0,v,[(rad,.025),(rad,.099)],22)
            g.band(trim,0,v,rad+.04,.094,.112,.081,24)
            for k in range(4):
                b('Wood',0,v,.148,1.819*rad,.061,.081,k*pi/4)
            t(glass,0,v,[(rad*.237,.141),(rad*.237,.189)],10)
            for k in range(8):
                a=tau*k/8
                t('Brass',rad*.68*cos(a),v+rad*.68*sin(a),[(.047,.173),(.049,.211)],6)
    # A delivery hoist at Reed House, mail signal line, or supper lanterns.
    if i==12:
        pots(g,-2.717,.941,z,2,3.685)
        x=-2.457
        r('Wood',(x,-4.407,z+.826),(x,-6.338,z+.826),.108,7)
        r('Bronze',(x,-4.617,z+.083),(x,-5.682,z+.811),.071,6)
        with at(g,x,-6.121,z+.743,pi/2,True):
            t('Wood',0,0,[(.239,-.092),(.239,.092)],12)
            g.band(trim,0,0,.245,.087,.049,.044,14)
            t('Iron',0,0,[(.079,-.189),(.073,.192)],8)
        for v in (-6.319,-5.922):
            r('Canvas',(x,v,z+.722),(x,v,z-.537),.025,6)
        # Roll of newly patched sail hung from a rope strop.
        for k in range(3):
            v=-6.096+.166*(k-1)
            r('Ivory' if k!=1 else 'Canvas',(x-.64,v,z-.538),(x+.64,v,z-.538),.118,9)
        for side in SIDES:
            u=x+side*.382
            tube(g,'Wine',[(u,-6.325,z-.415),(u,-6.36,z-.637),(u,-6.121,z-.715),
                           (u,-5.874,z-.622),(u,-5.888,z-.395)],.038,6)
        # Rigged canvas on the upper wall, shaped in five curved panels.
        with at(g,2.718,-5.058,h+.361):
            r('Wood',(-.951,0,0),(-.951,0,2.582),.073,6)
            r('Wood',(-1.023,0,.203),(1.233,0,.514),.058,6)
            for j in range(5):
                def point(k,f):
                    a=k*.2
                    return (-.866+(1-f)*a*2,-.027-.279*sin(f*pi)*(1-.31*a),
                            .31+.292*a+f*(2.161-1.976*a))
                for k in range(5):
                    a,c=k*.2,(k+1)*.2
                    g.quad('Ivory' if j!=3 else 'Roof',point(j,a),point(j+1,a),
                           point(j+1,c),point(j,c))
                tube(g,'Canvas',[point(j,k*.2) for k in range(6)],.018,5)
    if i==13:
        pots(g,2.186,1.945,z,3,4.461)
        # A dispatch signal yard. Each flag is cut and bent individually.
        v=-5.653
        for side in SIDES:
            x=side*3.598
            r('Iron',(x,-4.095,z-.103),(x,v,z+.958),.059,6)
        def cable(f):return (-3.598+7.196*f,v,z+.937-.594*sin(pi*f))
        tube(g,'Brass',[cable(k/18) for k in range(19)],.019,5)
        for j in range(10):
            x,y,h0=cable((j+.5)*.1)
            with at(g,x,y,h0):
                b('Iron',0,0,0,.47,.049,.039)
                for k in range(3):
                    a,c=.233*(k-1),.233*k
                    m=('Wine','Canvas','Ivory','Jade','Cobalt')[(j+k*(j%2))%5]
                    g.quad(m,(-.227,-.093*sin(j+c),-c-.231),(.226,-.093*sin(j+c),-c-.18),
                           (.226,-.093*sin(j+a),-a-.18),(-.227,-.093*sin(j+a),-a-.231))
                b('Gold',0,-.126,-.305,.19,.045,.19,.787)
        # Capsules of the mail conduit, below the office window.
        for j in range(6):
            u=(j-2.5)*.321
            b('Bronze',u,-5.507,h+3.671,.272,.19,.397,0,.016)
            b('Black',u,-5.604,h+3.742,.206,.035,.065)
            b('Ivory',u,-5.611,h+3.612,.113,.031,.056)
    if i==14:
        pots(g,-3.22,-1.457,z,3,3.017)
        pots(g,3.22,2.169,z,2,2.47)
        r('Wood',(-3.911,-5.889,h+.164),(3.911,-5.889,h+.164),.074,7)
        for j in range(-6,7):
            u=j*.602
            night_lamp(g,u,-5.889,h-.309,('Window','Wine','Window','Ivory')[j%4],.194)
        for s in SIDES:
            with at(g,3.353*s,-5.866,h+.718,0,True):
                # Burgee with the white fork of the inn pennant.
                cut(g,'Wine',[(-.272,.363),(.272,.363),(.254,-.469),(0,-.307),(-.252,-.47)],.066,.015)
                b('Ivory',0,.019,.093,.291,.073,.028)
                b('Ivory',0,.019,.093,.073,.398,.026)

def civic(g,i,w,h,z):
    b,t,r=g.box,g.turn,g.beam
    _,field,cloth,edge,trim,glass=FINISH[i]
    # Deep lintels with dentils, bronze vertical fluting and fanlights.
    for side in SIDES:
        x=side*(w-.333)
        for j in (-1,0,1):
            u=x+.121*j
            b('Ivory',u,-4.771,(h+2.508)/2,.095,.076,h-2.508)
        x=side*(w-1.646)
        with at(g,x,-4.606,h-.706,0,True):
            for j in range(9):
                a,c=pi*j/9,pi*(j+1)/9
                cut(g,'Marble' if j%2 else 'Ivory',[(cos(k)*rho,.419*sin(k)*rho)
                     for k,rho in ((a,.738),(c,.738),(c,.957),(a,.957))],.042,.172)
            b(trim,0,.38,.22,.181,.264,.117)
    for j in range(27):
        b('Ivory',(j-13)*(w-.131)/13,-4.754,h-.227,.141,.23,.181)
    # These buildings differ by silhouette as well as by the order of stone.
    if i==15:
        for side in SIDES:
            x=side*2.976
            # Twin banks of bronze balance pans on the lower storey.
            v=-5.661
            q=h+1.663
            r(trim,(x,v,q+.503),(x,v,q-.822),.042,7)
            r(trim,(x-.841,v,q-side*.124),(x+.841,v,q+side*.124),.053,6)
            r('Bronze',(x,-4.549,q+.453),(x,v,q+.453),.061,6)
            for j in SIDES:
                u=x+.68*j
                for k in range(3):
                    a=tau*k/3
                    r(trim,(u,v,q+.113*side*j),(u+.236*cos(a),v+.236*sin(a),q-.648+.113*side*j),.014,5)
                t('Bronze',u,v,[(.087,q-.767+.113*side*j),(.266,q-.658+.113*side*j),
                                (.279,q-.621+.113*side*j)],11)
                if side==j:
                    t('Salt',u,v,[(.247,q-.621+.113*side*j),(.072,q-.442+.113*side*j)],11)
        for j in range(-5,6):
            u=j*.598
            t('Jade',u,-4.26,[(.102,z+.291),(.111,z+.916),(.057,z+1.147)],7)
            b(trim,u,-4.269,z+1.158,.175,.188,.174,pi/4)
        # Meridian dial and bronze needle between the two cupolas.
        with at(g,0,-3.882,z+1.942,0,True):
            t(field,0,0,[(.998,-.211),(.936,.19)],20)
            g.band(trim,0,0,.957,.192,.074,.056,24)
            for j in range(21):
                a=j*pi/20
                r(trim,(.819*cos(a),.819*sin(a),.196),(.59*cos(a),.59*sin(a),.196),.014,4)
            r('Brass',(0,-.339,.193),(0,.637,.761),.047,8)
    elif i==16:
        # Over the pay desks, a forged bow and a folded brass packet.
        for s in SIDES:
            for j in range(2):
                x=s*(1.648+j*2.428)
                t('Marble',x,-4.513,[(.246,h+.115),(.177,h+.336),(.149,z-.43),(.287,z-.247)],9)
                for dz in (.249,2.422):
                    t('Brass',x,-4.513,[(.253,h+dz),(.252,h+dz+.09)],9)
        with at(g,0,-4.737,z+.751,0,True):
            cut(g,'Cobalt',[(-2.964,-.653),(2.964,-.653),(1.637,.329),(0,1.042),(-1.637,.329)],-.071,.192)
            for s in SIDES:
                r(trim,(0,1.043,.123),(s*2.934,-.626,.123),.079,6)
                cut(g,'Ivory',[(0,-.413),(s*.126,.233),(s*1.088,.034),(s*.631,-.411)],.16,.053)
                cut(g,'Brass',[(0,-.408),(s*1.233,.065),(s*.671,-.419)],.215,.039)
                b('Gold',s*1.517,-.247,.149,.213,.217,.052,pi/4)
            cut(g,'Window',[(0,-.239),(0,.64),(-.417,-.047)],.26,.041)
    else:
        # A rose of folded petitions below the sanctuary bell. There is
        # no upper storey in this building, so the rose sits on the nave.
        with at(g,0,-4.742,5.079,0,True):
            t('Cobalt',0,0,[(.872,-.171),(.896,.064)],32)
            for j in range(16):
                a=tau*j/16
                with at(g,yaw=a):
                    cut(g,('Opal','Ivory','Window','Jade')[j%4],
                        [(.219,0),(.514,-.079),(.761,0),(.514,.08)],.081,.026)
                    b('Gold',.806,0,.112,.052,.065,.039)
            g.band('Brass',0,0,.91,.119,.054,.056,32)
            t('Window',0,0,[(.167,.067),(.157,.186)],16)
        for side in SIDES:
            for j in range(5):
                u=side*(1.269+j*.547)
                height=.77+.571*sin((j+1)*pi/6)
                b('Porphyry',u,-4.604,4.342+height/2,.488,.147,height+.215)
                b('Black',u,-4.709,4.366+height/2,.314,.105,height)
                for k in range(3):
                    b('Window' if (k+j)%2 else 'Jade',u,-4.789,4.374+height*(k+.5)/3,
                      .186,.043,height*.289)
                with at(g,u,-4.753,4.361+height,0,True):
                    cut(g,'Gold',[(-.224,0),(0,.276),(.224,0)],0,.046)
        for side in SIDES:
            for k in range(5):
                u=side*(2.727+.307*k)
                b('Marble',u,-4.593,z+.493,.274,.32,.983)
                t('Brass',u,-4.593,[(.153,z+.962),(.121,z+1.237),(.027,z+1.477)],8)


def dress(g,i,x,y,s,words):
    """Call once per address from city.house outside its building transform."""
    if i not in FINISH:return
    w,n,h,levels,*_=PLANS[i]
    roof=h+.24+levels*2.84
    _,field,cloth,edge,trim,glass=FINISH[i]
    with at(g,x,y,0,0 if s==1 else pi):
        # Address rotation and ward side determine which pier faces Bell Street.
        blade(g,i,(1 if i>=15 else -1)*s*(w-.309),words)
        valance(g,i,w)
        gutters(g,i,w,n,roof)
        for level in range(levels):
            z=h+.22+2.84*level
            inset=(.06,.30,.11)[i%3]+level*(.05 if i<15 else .42)
            a=w-inset
            v=-4.6+inset
            if i in (12,14,16) or (i==15 and level==1):
                oriel(g,0,v,z,field,trim,glass,2.267 if i==16 else 1.926)
            if i==13:
                for side in SIDES:
                    oriel(g,side*a*.635,v,z,field,trim,glass,1.933)
            for side in SIDES:
                # A returning bay at each side window gives the alleys depth.
                with at(g,side*a,(n-4.6)/2,z,side*pi/2):
                    u=(n+4.6-2*inset)*.3175
                    oriel(g,-side*u,0,0,field,trim,glass,1.826)
                    balcony(g,side*u,0,.041,2.276,.602,field,trim,i>=15)
            if i in (13,14,15):
                balcony(g,0,v,z,(a-.687)*2,1.413 if i==14 else 1.174,field,trim,i>=15)
            else:
                for side in SIDES:
                    balcony(g,side*.632*a,v,z,2.068,.79,field,trim,i>=15)
            # Faceted iron gutter and staggered corbels at every cornice.
            for j in range(23):
                u=(j-11)*(a-.148)/11
                g.box('Iron' if i<15 else 'Marble',u,v-.158,z+2.641,.134,.28,.189)
                g.box(trim,u,v-.235,z+2.735,.181,.161,.056)
            g.box(field,0,v-.154,z+2.793,2*a+.138,.371,.117)
        if i<15:seafarers(g,i,w,h,roof)
        else:civic(g,i,w,h,roof)
