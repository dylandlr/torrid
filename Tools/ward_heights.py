"""High Ward and Low Gardens. All details ride the existing parcel meshes.

dress is called in world metres after the name lettering. Use the actual
setback of each upper wall, including the hospital's second landing.
"""
from math import pi, tau, sin, cos, atan2, hypot

from houses import PLANS
from undercroft import at, tube, arc
from ward_fronts import cut


# Brick faces, limestone, painted iron and enamel. Light and dark header
# courses are particular to the building, including the two one-storey shops.
MATERIALS = (
    ('Marble','Ivory','Cobalt','Mist'),
    ('Porphyry','Stone','Cypress','Opal'),
    ('Slate','Lichen','Black','Window'),
    ('Wood','Stone','Green','Window'),
    ('Lichen','Ash','Cypress','Mist'),
    ('Porphyry','Marble','Wine','Window'),
)


def _slope(g,m,x0,y0,z0,width,y1,z1,thick):
    # A planked roof or awning with a visible underside and a stitched hem.
    with at(g,x0,y0,z0,pi/2,True):
        length=hypot(y1-y0,z1-z0)
        g.box(m,(y1-y0)*.5,(z1-z0)*.5,0,length,thick,width,atan2(z1-z0,y1-y0))


def _masonry(g,i,left,right,y,bottom,top,rows):
    brick,stone,paint,_=MATERIALS[i]
    palette=(brick,brick,brick,brick,stone,brick,'Ash' if i in (1,2,4) else brick)
    unit=.628 if i in (0,2) else .467
    h=(top-bottom)/rows
    for j in range(rows):
        for k in range(int((right-left)/unit)+2):
            u=left+unit*(k-.5*(j%2))
            p,q=max(left,u),min(right,u+unit)
            if q-p<.063:
                continue
            mat=palette[(k*31+j*47+int(abs(left)*109))%7]
            g.box(mat,(p+q)/2,y-.028,bottom+h*(j+.5),
                  q-p-.012,.095,h-.013,0,.015 if (j+k)%5==0 else 0)


def _course(g,i,w,y,z,cap):
    brick,stone,paint,_=MATERIALS[i]
    # Three projections and paired console blocks under the roof.
    for h,d,t,m in ((-.221,.228,.093,paint),(-.105,.374,.131,stone),
                      (.014,.483,.088,'Bronze' if cap else brick)):
        g.box(m,0,y-d*.47,z+h,2*w+d,d,t,0,.019)
    count=round(w*2.59)
    for j in range(count):
        u=w*2*((j+.5)/count-.5)
        g.box(stone,u,y-.142,z-.247,.218,.354,.233,0,.032)
        if cap:
            g.box(paint,u,y-.157,z-.334,.147,.192,.177,0,.013)
            g.box('Gold' if j%3==0 else brick,u,y-.337,z-.225,.116,.044,.096)


def _oriel(g,i,x,y,z,depth):
    # Chamfered bays flanking the original glazed light. Leave the face
    # open behind the thin iron sash so both the glass and arch still read.
    brick,stone,paint,light=MATERIALS[i]
    with at(g,x,y,z):
        outline=[(-.933,.021),(-.933,-.155),(-.659,-depth),
                 (.659,-depth),(.933,-.155),(.933,.021)]
        for h,m,t in ((.247,paint,.128),(.373,stone,.062),(2.114,paint,.123),(2.232,stone,.106)):
            cut(g,m,outline,h,t)
        for s in (-1,1):
            for u,v in ((.906,-.146),(.62,-depth+.032)):
                g.box(paint,u*s,v,1.276,.095,.081,1.764)
                g.box('Brass',u*s,v,1.829,.114,.114,.078)
            with at(g,s*.795,-(depth+.154)/2,0,s*atan2(depth-.154,.274)):
                length=hypot(depth-.154,.274)
                # Narrow leaded side lights with an enamel transom.
                for z0,h,mat in ((1.024,1.164,'Black'),(1.861,.436,light)):
                    g.box(mat,0,0,z0,length,.039,h)
                for t in (.701,1.263,1.619,2.073):
                    g.box(paint,0,0,t,length,.078,.059)
                g.box('Brass',0,0,1.222,.024,.064,1.617)
            # Projecting bracket, terminating on the masonry below the sill.
            g.beam(stone,(s*.612,-.112,-.034),(s*.612,-depth+.12,.29),.097,5)
        g.box('Bronze',0,-depth+.019,1.647,1.235,.076,.056)
        for j in (-1,0,1):
            g.box('Brass',.324*j,-depth+.011,1.863,.041,.079,.484)
        for j in range(7):
            g.box(brick,(j-3)*.175,-depth+.053,2.166,.124,.168,.133)
        if i==0:
            arc(g,stone,.553,.657,1.674,.583,.061,-depth+.059,14)


def _landing(g,x,y,z,width,reach,iron,ladder=False):
    # Open iron grilles expose the corbels when seen from the pavement.
    with at(g,x,y,z):
        for j in range(7):
            g.box(iron,0,-reach*(j+.5)/7,.039,width,reach*.092,.067)
        for h,m in ((.03,iron),(.27,'Iron'),(.971,iron),(1.043,'Brass')):
            g.box(m,0,-reach,h,width+.104,.087,.072 if h else .095)
        count=round(width/.192)
        for j in range(count+1):
            u=width*(j/count-.5)
            g.box(iron,u,-reach,.531,.034,.038,.929)
            if j%4==0:
                g.box('Bronze',u,-reach,.695,.067,.07,.119)
        for s in (-1,1):
            x=s*width*.5
            for h in (.03,.277,1.045):
                g.box(iron,x,-reach*.5,h,.071,reach,.069)
            for j in range(5):
                g.box(iron,x,-reach*(j+.5)/5,.558,.042,.046,.979)
        for j in range(4):
            u=(j-1.5)*width*.29
            g.box('Iron',u,-reach*.5,-.031,.082,reach+.08,.097)
            g.beam(iron,(u,.013,-.687),(u,-reach+.06,-.035),.043,5)
        if ladder:
            # A narrow flight across the outer edge of the escape.
            for s in (-1,1):
                v=-reach-.358+s*.289
                for h in (-.053,.779):
                    g.beam('Iron',(-1.698,v,h),(1.698,v,h+2.84),.044,5)
                for j in range(7):
                    u=j/6
                    g.box('Iron',3.396*u-1.698,v,u*2.84+.369,.039,.043,.889)
            for j in range(14):
                u=(j+.5)/14
                g.box(iron,3.396*u-1.698,-reach-.358,2.84*u,.256,.641,.058)


def _wash(g,x,y,z,width,palette):
    # Clips follow the sag of the rope. Rinsed fabric curls away at the hem.
    with at(g,x,y,z):
        def knot(t):
            return (width*(t-.5),-.864,1.837-.717*t*(1-t))
        for s in (-1,1):
            g.beam('Iron',(s*width*.5,.026,2.035),(s*width*.5,-.919,1.843),.03,6)
        tube(g,'Canvas',[knot(j/12) for j in range(13)],.019,5)
        pieces=int(width/.691)
        for k in range(pieces):
            h=(.68,.492,.888,.51)[k%4]
            for j in range(9):
                t=(k+.113+.774*j/8)/pieces
                u,v,w=knot(t)
                if j in (1,7):
                    g.box('Wood',u,v,w,.043,.077,.127)
                path=[]
                for p in (0,.41,.917,1):
                    ripple=p*(.063*sin(j*2.1+k)+.043*sin(p*3.26+k))
                    path.append((u,v+ripple,w-p*h+.025*p*cos(j)))
                if j:
                    for a0 in range(3):
                        hue=palette[k%len(palette)] if a0<2 else 'Ivory'
                        points=[last[a0+1],path[a0+1],path[a0],last[a0]]
                        g.quad(hue,*points)
                        g.quad(hue,*[(a,b+.01,c) for a,b,c in reversed(points)])
                last=path


def _planter(g,x,y,z,width,fruit):
    # Enamel flowerbox and branching sprays. Blade tips turn towards the sun.
    with at(g,x,y,z):
        g.box('Wood',0,0,.131,width,.361,.244,0,.024)
        g.box('Bronze',0,0,.243,width+.063,.396,.065)
        g.box('Ash',0,0,.279,width-.036,.339,.027)
        for side in (-1,1):
            u=side*.334*width
            g.box('Iron',u,0,.125,.058,.391,.291)
            g.beam('Iron',(u,.258,-.236),(u,-.102,.033),.036,4)
        count=max(3,int(width/.28))
        for j in range(count):
            x=width*.87*((j+.5)/count-.5)
            for k in range(6):
                a=tau*k/6+j*2.4
                length=.21+.066*((k+j)%3)
                height=.34+.139*((2*j+k)%3)
                with at(g,x,0,.269,a):
                    tip=height-.27
                    u=.467*length
                    p=[(0.,0.,0.),(u,-.071,tip*.624),(length,0,tip),(u,.067,tip*.596)]
                    m=('Green','Cypress','Lime')[(j+k)%3]
                    g.quad(m,*p)
                    g.quad(m,*[(a,b,c-.006) for a,b,c in reversed(p)])
            if fruit and j%2==0:
                g.turn(fruit,x,-.017,[(.031,.367),(.074,.419),(.053,.476)],7)

def _trade_lamp(g,i,sign_side,w):
    # The opposite corner carries an oversized, three-dimensional shop lamp.
    # Keep the enamel blade on the original pier in clear view.
    masonry,stone,paint,glass=MATERIALS[i]
    with at(g,sign_side*(w-.39),-4.6,0):
        g.box(paint,0,-.136,3.765,.225,.309,.731,0,.027)
        g.beam('Bronze',(0,0,4.046),(0,-1.976,4.046),.059,7)
        tube(g,'Brass',[(0,-.141,3.57),(0,-.591,3.61),
                         (0,-.827,3.846),(0,-1.224,4.06)],.04,6)
        g.beam('Iron',(0,-1.633,4.069),(0,-1.633,3.583),.05,6)
        for z in (3.682,3.842):
            g.turn('Gold',0,-1.633,[(.094,z),(.091,z+.048)],9)
        with at(g,0,-1.633,3.082):
            if i==0:  # Emerald cross visible down the approach.
                for s in (-1,1):
                    with at(g,0,0,0,s*pi*.5,True):
                        g.turn('Cobalt',0,0,[(.597,0),(.597,.129)],20)
                        g.band('Gold',0,0,.556,.126,.041,.045,20)
                        g.box('Mist',0,0,.181,.797,.234,.089)
                        g.box('Opal',0,0,.185,.232,.797,.096)
                for t in (.311,.446):
                    g.band('Brass',0,0,.178,t,.044,.063,9)
            elif i==1:  # Turquoise carboy.
                g.turn('Opal',0,0,[(.288,-.539),(.416,-.41),(.443,.129),
                                    (.337,.251),(.155,.308),(.155,.508)],13)
                for h,r in ((-.531,.373),(-.348,.447),(.193,.417),(.369,.207),(.506,.215)):
                    g.turn('Bronze',0,0,[(r,h),(r,h+.077)],13)
                g.turn('Brass',0,0,[(.227,.533),(.121,.623)],13)
            elif i==2:  # Storm lantern, handle and faceted flame.
                g.turn('Black',0,0,[(.138,-.615),(.477,-.465),(.469,-.389)],8)
                g.turn('Window',0,0,[(.097,-.395),(.216,-.131),(.069,.169),(.021,.25)],8)
                g.turn('Iron',0,0,[(.468,.258),(.471,.311),(.065,.593)],8)
                for j in range(8):
                    a=tau*j/8
                    u,v=.396*cos(a),.396*sin(a)
                    g.beam('Brass',(u,v,-.409),(u,v,.29),.022,5)
                for h in (-.432,.251):
                    g.band('Gold',0,0,.461,h,.072,.051,8)
            elif i==3:  # Open pod with luminous seeds.
                for s in (-1,1):
                    with at(g,0,0,0,pi/2,True):
                        cut(g,'Cypress',[(s*u,h) for u,h in (
                            (0,.586),(.322,.396),(.491,-.029),(.314,-.399),
                            (0,-.61),(.171,-.197),(.247,.093))],-.162,.339)
                g.beam('Brass',(0,0,.573),(0,0,-.57),.021,5)
                for j in range(3):
                    z=.274*(j-1)
                    g.turn('Window',0,0,[(.071,z-.136),(.147,z),(.092,z+.127)],8)
            elif i==4:  # A gilded pear with a living green leaf.
                g.turn('Canvas',0,0,[(.169,-.492),(.399,-.33),(.447,-.113),
                                      (.385,.047),(.232,.209),(.089,.459)],13)
                g.turn('Gold',0,0,[(.459,-.137),(.458,-.074)],13)
                g.beam('Wood',(0,0,.343),(0,0,.586),.064,6)
                with at(g,0,0,0,pi*.5,True):
                    cut(g,'Green',[(0,.383),(.218,.616),(.503,.615),
                                   (.302,.349),(.109,.32)],-.073,.142)
            else:  # Soup bowl suspended on three chains.
                g.turn('Porphyry',0,0,[(.145,-.482),(.387,-.321),(.499,-.088)],14)
                g.turn('Brass',0,0,[(.516,-.144),(.525,-.063)],14)
                g.turn('Window',0,0,[(.433,-.085),(.381,-.021)],14)
                for j in (-1,0,1):
                    a=tau*j/3
                    g.beam('Iron',(.491*cos(a),.491*sin(a),-.106),(0,0,.559),.021,5)
                    tube(g,'Mist',[(.042*sin(k),j*.162+.059*cos(k),.078*k) for k in range(6)],.026,5)


def _awning(g,i,w):
    # Awnings cantilever over both shop windows. The centre of the arch and
    # the existing raised name remain uncovered. Short texts are cut by city.
    palette=(('Cobalt','Roof'),('Cypress','Green'),('Black','Slate'),
             ('Green','Canvas'),('Roof','Cypress'),('Wine','Ivory'))[i]
    header=(3.238,3.252,3.284,3.279,3.311,3.261)[i]
    reach=(1.428,1.049,.977,1.481,1.36,1.527)[i]
    front=-4.627-reach
    width=w-2.731
    x=(w+1.23)*.5
    for side in (-1,1):
        with at(g,x*side):
            for s in (-1,1):
                u=(width*.5-.044)*s
                g.beam('Bronze',(u,-4.554,2.495),(u,front+.06,2.928),.039,6)
                g.beam('Gold',(u,-4.611,header),(u,front,2.946),.036,6)
            count=(5,6,7,7,6,9)[i]
            for j in range(count):
                step=width/count
                u=(j+.5)*step-width*.5
                mat=palette[j%2]
                _slope(g,mat,u,-4.612,header,step-.009,front,2.935,.064)
                if i in (0,4):
                    g.box('Brass',u,front+.01,2.748,.039,.071,.289)
                elif i==5:
                    with at(g,u,front,2.883,0,True):
                        cut(g,mat,[(-step*.495,.043),(.495*step,.043),
                                   (.466*step,-.214),(0,-.294),(-.466*step,-.214)],0,.047)
            g.box('Brass',0,front,2.935,width+.139,.083,.069)
            if i!=5:
                g.box(palette[0],0,front-.025,2.741,width+.079,.056,.321)
                g.box('Gold',0,front-.042,2.582,width+.096,.083,.031)
            else:
                g.box('Wine',0,front-.093,2.848,width-.131,.042,.212)
    return x,front-.127,2.848 if i==5 else 2.749,width-.143


def _tank(g,x,y,z,r,oak):
    # Coopered water tower, with banding and a goose-neck connection.
    with at(g,x,y,z):
        for s in (-1,1):
            u=r*.627*s
            for t in (-1,1):
                v=r*.627*t
                g.box('Iron',u,v,.891,.135,.139,1.883)
                g.beam('Iron',(u,v,.059),(-u,v,1.733),.061,5)
                g.beam('Iron',(u,v,.079),(u,-v,1.751),.048,5)
        g.box('Iron',0,0,1.797,r*2.26,r*2.26,.166)
        g.turn('Ash',0,0,[(r*.961,1.864),(.975*r,4.273)],24)
        for k in range(27):
            with at(g,yaw=tau*k/27):
                g.box(oak if k%5 else 'Ash',0,-r,3.091,r*.227,.073,2.423)
        for h in (1.913,2.149,2.449,2.991,3.52,4.042,4.203):
            g.band('Iron',0,0,r+.077,h,.088,.065,27)
        g.turn('Roof',0,0,[(r*1.15,4.263),(r*1.15,4.36),(.187,5.241),(.087,5.477)],22)
        g.band('Bronze',0,0,r*1.174,4.281,.132,.096,22)
        tube(g,'Bronze',[(.19,0,.041),(.19,0,.467),(.227,-r,.522),
                          (.351,-r-.169,.684),(.351,-r-.172,2.24),(.358,-r+.008,2.38)],.085,8)
        for t in (-1,1):
            g.box('Iron',-.349+.227*t,-r-.207,2.287,.045,.049,4.469)
        for j in range(15):
            g.box('Iron',-.349,-r-.207,.174+j*.297,.532,.038,.049)


def _gables(g,i,w,mid,depth,z):
    # Projecting glazed roof ribs follow the pitch of each existing sawtooth.
    count=(2,3,1)[i-3]
    rise=1.58 if i!=5 else 2.32
    r=w/count
    for j in range(count):
        x=(2*j+1-count)*r
        with at(g,x,mid,z+.07):
            for s in (-1,1):
                for t in (-1,1):
                    y=t*(depth+.257)
                    g.beam('Bronze',(0,y,rise+.144),(s*r,y,.061),.107,6)
                    g.beam('Brass',(0,y,rise-.135),(s*r*.91,y,.011),.049,6)
                    for k in range(1,5):
                        u=r*s*k*.172
                        g.box('Wood',u,y,(1-k*.172)*rise*.431,.068,.089,
                              rise*(1-k*.172)*.879)
                for k in range(8):
                    v=depth*((k+.5)*.25-1)
                    g.beam('Cypress',(s*r,v,.062),(0,v,rise+.104),.052,5)
            g.box('Bronze',0,0,rise+.051,.293,depth*2+.681,.147,0,.029)
            if i==4:
                # A long glazed vent with alternating partly open slats.
                g.box('Jade',0,0,rise+.287,.671,depth*1.817,.513)
                for k in range(14):
                    v=depth*((k+.5)/14-.5)*1.817
                    g.box('Iron',0,v,rise+.362,.739,.061,.609)
                    for s in (-1,1):
                        g.box('Mist' if (k+j)%5==0 else 'Roof',s*.354,v+.073,rise+.33,
                              .028,.106,.331,.22*s)
                g.box('Cypress',0,0,rise+.667,.926,depth*1.856,.106,0,.031)
            if i==5:
                for u in (-2.77,-1.623):
                    h=rise*(1-abs(u)/r)
                    g.turn('Porphyry',u,0,[(.348,h-.292),(.274,h+2.393)],9)
                    g.turn('Black',u,0,[(.292,h+2.398),(.289,h+2.519)],9)
                    for t in (.341,1.866,2.275):
                        g.turn('Stone',u,0,[(.364,h+t),(.369,h+t+.13)],9)

def _mourning(g,w,mid,z):
    # A bowed memorial rail around the roof catch. The breaks frame the urn.
    for t in (-1,1):
        with at(g,0,mid,z,0 if t<0 else pi):
            y=-(mid+4.6)+.176
            for s in (-1,1):
                for k in range(12):
                    x=(1.096+(w-1.923)*k/11)*s
                    top=.973+.732*(1-k/11)**2
                    g.box('Iron',x,y,.5*top,.044,.052,top)
                    g.turn('Gold' if k%3==0 else 'Iron',x,y,
                           [(.069,top-.092),(.089,top),(.012,top+.159)],6)
                    if k:
                        g.beam('Iron',last,(x,y,top-.158),.036,5)
                    last=(x,y,top-.158)
                g.box('Black',s*(w+.287)*.5,y,.23,w-1.645,.079,.131)
            g.turn('Slate',0,y,[(.495,.046),(.511,.26),(.297,.407),(.636,.959),(.561,1.243)],16)
            g.band('Gold',0,y,.659,.986,.116,.106,16)
            g.turn('Window',0,y,[(.267,1.242),(.373,1.577),(.196,1.983),(.021,2.184)],9)


def _upper(g,i,w,depth,mid,h,level):
    inset=(.06,.30,.11)[i%3]+level*.42
    a,b=w-inset,depth-inset
    z=h+.22+level*2.84
    painted=MATERIALS[i][2]
    for face in range(4):
        front=face==0
        rear=face==2
        width=b if face%2 else a
        bound=a if face%2 else b
        with at(g,0,mid,z,face*pi/2):
            y=-bound
            _course(g,i,width,y,2.788,level==PLANS[i][3]-1)
            if i in (1,5) and rear:
                # Clear the central connection to the new canal bridges.
                continue
            for side in (-1,1):
                u=width*.635
                limits=((.827,u-.976),(u+.977,width-.134))
                for start,end in limits:
                    if end-start>.164:
                        p,q=sorted((side*start,side*end))
                        _masonry(g,i,p,q,y,.124,2.436,10 if front else 8)
                g.box(painted,side*(width-.211),y-.079,1.337,.163,.219,2.504,0,.027)
            if front:
                positions={0:(-1,1),1:(0,),3:(-1,),5:(1,)}[i]
                for n in positions:
                    _oriel(g,i,n*.635*width,y,0,.899 if i==0 else .745)
                if i==0:
                    _landing(g,0,y,.247,3.981,1.084,'Cobalt')
                    if not level:
                        _wash(g,0,y,0,3.55,('Mist','Roof','Ivory','Cobalt'))
                elif i==1:
                    for s in (-1,1):
                        _planter(g,s*.635*width,y-.249,.281,1.423,'Ivory')
                elif i==3:
                    _landing(g,1.495,y,.244,4.847,1.03,'Cypress')
                    for x in (.149,2.957):
                        _planter(g,x,y-1.102,.256,1.518,'Canvas')
                    _wash(g,1.531,y,.261,3.396,('Canvas','Green','Ivory'))
                else:
                    _landing(g,-1.743,y,.257,4.731,.879,'Iron')
                    _wash(g,-1.713,y,.183,3.942,('Wine','Red','Ivory'))
            elif face==1:
                _landing(g,0,y,.264,5.421,1.051,'Iron',i==0 and not level)
                if i in (1,5):
                    _wash(g,0,y,.243,4.216,('Marble','Canvas','Wood','Ivory'))
            elif face==3:
                for t in (-1,1):
                    _oriel(g,i,t*width*.635,y,0,.652)
            elif rear:
                _landing(g,0,y,.168,4.327,.802,'Iron')
                _wash(g,0,y,.236,4.25,('Roof','Red','Ivory'))
            for side in (-1,1):
                x=width*side*.313
                g.turn('Iron',x,y-.149,[(.072,-.134),(.079,2.691)],8)
                for t in (.268,1.726,2.434):
                    g.turn('Brass',x,y-.149,[(.094,t),(.107,t+.075)],8)


def _shop(g,i,w,n,h,levels,side):
    mid=(n-4.6)*.5
    depth=(n+4.6)*.5
    top=h+.24+2.84*levels
    brick,stone,paint,light=MATERIALS[i]
    # Deep shop returns carry blind brickwork and differently spaced piers.
    for face in range(4):
        with at(g,0,mid,0,face*pi/2):
            span,bound=(depth,w) if face%2 else (w,depth)
            if face:
                _course(g,i,span,-bound,h+.038,not levels)
                panels=4 if i in (1,3,5) else 3
                for k in range(panels):
                    dx=(k+.5)*2*span/panels-span
                    step=2*span/panels
                    _masonry(g,i,dx-step*.5+.117,dx+step*.5-.117,
                             -bound,2.432,h-.288,6 if levels else 8)
                for k in range(panels+1):
                    u=(2*k/panels-1)*(span-.168)
                    g.box(paint,u,-bound-.134,(2.401+h)*.5,.204,.279,h-2.4,0,.023)
                    g.box(stone,u,-bound-.153,h-.344,.369,.367,.241,0,.038)
            elif h>4.58:
                _course(g,i,span,-bound,h+.139,False)
    for level in range(levels):
        _upper(g,i,w,depth,mid,h,level)
    if i==1:
        _tank(g,1.461,-1.793,top,1.117,'Wood')
    elif i==2:
        _mourning(g,w,mid,top)
    elif i>=3:
        _gables(g,i,w,mid,depth,top)
    _trade_lamp(g,i,side,w)
    return _awning(g,i,w)


def dress(g,i,x,y,s,words):
    """Outside city.house's local transform. Keep StreetMove and doors intact."""
    if i<0 or i>=6:
        return
    w,n,h,levels=PLANS[i][:4]
    yaw=pi if s<0 else 0
    corner=-s if i<3 else s
    with at(g,x,y,0,yaw):
        offset,v,z,width=_shop(g,i,w,n,h,levels,corner)
    signs=(('Ward','Intake'),('Herbs','All night'),('Wakes','Stone'),
           ('By weight','By hand'),('Cuttings','Grafts'),('Supper','Pears'))
    for u,legend in zip((-offset,offset),signs[i]):
        words(legend,x+s*u,y+s*v,z,yaw,width,.158 if i==5 else .188)
