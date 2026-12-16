"""The hour gate, the viaducts and Vey's inhabited crater.

All distances are metres from Bell Street. +Y travels towards the clock. The
hands are articulated by the exporter, in front of the dial at y=46.80/46.58.
"""
from math import sin, cos, pi, tau, atan2, hypot
from random import Random
from undercroft import at, arc
from quay import sphere

# No state shared with the street and ward generators.
SIDES=(-1,1)


def leaf_panel(g,mat,*vertices):
    # Cloth, leaves and blades are thin enough to see from either side.
    p=g.points(vertices)
    g.face(mat,*range(p,p+len(vertices)))
    g.quad(mat,*reversed(vertices))


def dial(g):
    # The axis of the dial is +Z in this assembly, towards the viewer.
    with at(g,0,48.15,17,0,True):
        # The foliated bronze bezel projects from the masonry corbel.
        g.turn('Basalt',0,0,[(6.29,-4.66),(6.45,-1.83),(6.39,-1.63),(6.61,-.88),
                             (6.62,-.47),(6.33,-.23),(6.37,.13)],64)
        g.turn('Black',0,0,[(6.2,.115),(6.22,.333)],64)
        g.turn('Cobalt',0,0,[(4.641,.339),(4.64,.396)],64)
        for r,width,z,depth,mat in (
            (6.68,.284,-.71,.97,'Bronze'),(6.52,.245,-.25,.78,'Iron'),
            (6.34,.11,.014,.65,'Brass'),(6.19,.152,.26,.39,'Gold'),
            (5.93,.04,.311,.17,'Bronze'),(5.34,.076,.333,.26,'Brass'),
            (4.18,.144,.338,.33,'Gold'),(3.92,.123,.345,.15,'Roof'),
            (3.63,.085,.401,.13,'Brass'),(2.78,.08,.41,.162,'Gold'),
            (2.66,.167,.42,.164,'Iron'),(1.28,.137,.42,.146,'Gold')):
            g.band(mat,0,0,r,z,width,depth,72)
        for i in range(60):
            a=pi/2-i*tau/60
            with at(g,yaw=a):
                key=i%5==0
                g.box('Window' if key else 'Ivory',5.628,0,.502,
                      .507 if key else .228,.14 if key else .061,.158)
                g.box('Gold' if key else 'Brass',6.47,0,.366,.219,.184,.337,pi/4)
                g.box('Jade' if i%2 else 'Roof',3.205,0,.443,.721,.238,.078,
                      .211 if i%2 else -.211)
                if key:
                    g.box('Bronze',6.57,0,.16,.732,.462,.627,pi/4)
                    g.box('Opal',6.631,0,.511,.251,.251,.103,pi/4)
        # Each Roman hour is constructed from raised strokes with small feet.
        # The letters rotate outward with their hour so XII crowns the dial.
        for i,word in enumerate(('XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI')):
            with at(g,yaw=-i*tau/12):
                for j,c in enumerate(word):
                    x=.463*(j-.5*(len(word)-1))
                    if c=='I':
                        g.box('Window',x,4.763,.51,.091,.841,.153)
                        for side in SIDES:
                            g.box('Ivory',x,4.763+side*.392,.511,.249,.061,.155)
                    else:
                        for side in SIDES:
                            g.box('Window',x+(.09*side if c=='V' else 0),4.763,.52,
                                  .081,.889,.164,-side*(.402 if c=='X' else .228))
                # An inset lancet marks each point of the wind rose.
                for side in SIDES:
                    points=[(0,1.116,.61),(side*.293,1.62,.602),(0,2.66,.603)]
                    g.quad('Bronze' if side>0 else 'Gold',*points[::side])
                g.box('Brass',0,3.234,.527,.098,.967,.124)
                sphere(g,'Window',.0,3.378,.649,.119,.637,7)
        # Dark glass hub, with the actual hands above the inner sun.
        g.turn('Jade',0,0,[(1.20,.392),(1.14,.623),(.85,.854),(.42,1.036)],36)
        g.band('Gold',0,0,.93,.782,.084,.112,32)
        g.turn('Bronze',0,0,[(.414,.989),(.32,1.76),(.238,1.836)],24)
        sphere(g,'Opal',0,0,1.828,.182,.514,12)


def watchkeeper(g,x,y,z,side):
    """Two weathered, winged cast figures raise lamps over the old spillway."""
    with at(g,x,y,z,-side*.147):
        g.box('Basalt',0,0,.205,1.77,1.43,.41,0,.087)
        g.box('Brass',0,0,.441,1.63,1.344,.124)
        # Double pleats, asymmetrical hem, collar and hood.
        g.turn('Roof',0,0,[(.719,.48),(.72,.719),(.514,1.28),(.335,2.47),
                           (.416,2.83),(.59,3.38),(.44,3.63),(.181,3.775)],12)
        for j in range(11):
            a=-pi/2+.27*(j-5)
            g.beam('Jade' if j%2 else 'Bronze',(.712*cos(a),.712*sin(a),.655),
                   (.341*cos(a),.341*sin(a),2.514),.048,5)
        g.turn('Bronze',0,0,[(.412,2.428),(.392,2.61)],12)
        g.turn('Gold',0,0,[(.554,3.508),(.354,3.693)],12)
        sphere(g,'Roof',0,.041,4.026,.455,1.315,12)
        sphere(g,'Bronze',0,-.221,3.998,.316,1.284,12)
        g.beam('Brass',(0,-.556,3.986),(0,-.604,4.119),.059,5)
        for sign in SIDES:
            g.beam('Iron',(sign*.058,-.516,4.102),(sign*.229,-.475,4.131),.039,5)
        with at(g,0,.331,4.172,0,True):
            g.band('Gold',0,0,.783,.05,.065,.12,28)
        for sign in SIDES:
            lift=sign==side
            shoulder=(sign*.481,0,3.366)
            elbow=(sign*.795,-.267,3.668 if lift else 2.72)
            palm=(sign*.967,-.456,4.232 if lift else 2.257)
            g.beam('Jade',shoulder,elbow,.212,8)
            sphere(g,'Bronze',*shoulder,.267,1,8)
            g.beam('Bronze',elbow,palm,.135,7)
            sphere(g,'Brass',*palm,.159,1.28,7)
            if lift:
                a,b,c=palm
                g.turn('Brass',a,b,[(.083,c),(.153,c+.234),(.31,c+.297)],9)
                g.turn('Sun',a,b,[(.188,c+.296),(.197,c+.532),(.051,c+.827)],8)
        # Long overlapping cast feathers form a serrated outer contour.
        for j in range(9):
            u=j/8
            t=side*(1.48+.831*u)
            v=5.735-u*3.03
            blade=[(side*.21,.277,3.32-u*.861),(t*.68,.354,v-.86),
                   (t,.47,v),(t*.59,.436,v-.238)]
            leaf_panel(g,'Roof' if j%2 else 'Jade',*blade)
            g.beam('Bronze',blade[0],blade[2],.043,5)


def lantern(g,x,y,z,r,h,metal='Roof',rich=False):
    """A closed belfry with louvres, a curved cap and a lightning finial."""
    with at(g,x,y,z):
        n=12 if rich else 8
        g.turn('Slate',0,0,[(r,-.21),(1.08*r,.044*h),(.825*r,.08*h),(.82*r,.371*h),
                             (r,.408*h),(.982*r,.438*h)],n)
        for j in range(n):
            with at(g,yaw=tau*(j+.5)/n):
                g.box('Black',0,-.793*r,.226*h,3.85*r/n,.14,.244*h)
                g.box('Window' if j%3 else 'Opal',0,-.822*r,.22*h,2.27*r/n,.08,.202*h)
                if rich:
                    g.box('Brass',.201*r,-.811*r,.222*h,.071*r,.14,.293*h)
                    g.box('Iron',0,-.877*r,.244*h,.319*r,.069,.114)
        g.turn(metal,0,0,[(1.121*r,.41*h),(1.022*r,.488*h),(.726*r,.564*h),
                           (.50*r,.663*h),(.467*r,.712*h),(.56*r,.747*h),
                           (.427*r,.807*h),(.148*r,.861*h),(.034*r,h)],n)
        for a,b in ((.405,1.124),(.73,.553)):
            g.turn('Brass',0,0,[(b*r,a*h),(b*r,(a+.022)*h)],n)
        if rich:
            for j in range(n):
                with at(g,yaw=tau*j/n):
                    for r0,t0,r1,t1 in ((1.013,.49,.728,.565),(.728,.565,.50,.663),
                                          (.50,.663,.465,.719)):
                        g.beam('Bronze',(r*r0,0,h*t0),(r*r1,0,h*t1),.038*r,5)
            sphere(g,'Gold',0,0,.923*h,.095*r,1.39,9)


def clock_tower(g):
    # Central block and recessed brass gate above the water.
    g.box('Slate',0,56,9.5,14.6,8.1,32.5)
    g.box('Basalt',0,51.77,4.52,9.11,1.16,13.41)
    g.box('Black',0,51.087,3.157,6.79,.53,10.16)
    for j in range(19):
        x=(j-9)*.345
        g.box('Bronze' if j%2 else 'Iron',x,50.772,2.15,.325,.152,10.22)
    for z in (.97,3.17,6.55):
        g.box('Brass',0,50.623,z,6.61,.249,.162)
        for j in range(11):
            sphere(g,'Gold',(j-5)*.615,50.465,z,.082,1.13,6)
    for a,b,d,m in ((3.127,3.552,.33,'Bronze'),(3.561,4.054,.277,'Slate'),
                    (4.095,4.242,.46,'Brass')):
        arc(g,m,a,b,5.47,1.212,d,50.651,25)
    for j in range(17):
        arc(g,'Lichen' if j%2 else 'Slate',3.588,4.073,5.47,1.21,.375,
            50.651,2,j*pi/17+.006,(j+1)*pi/17-.006)
    with at(g,0,50.53,5.16,0,True):
        g.turn('Cobalt',0,0,[(1.78,-.024),(1.79,.25)],36)
        g.band('Gold',0,0,1.71,.26,.103,.077,36)
        for j in range(16):
            a=tau*j/16
            g.box('Brass',.86*cos(a),.86*sin(a),.304,1.31,.063,.11,a)
            g.box('Window',1.269*cos(a),1.269*sin(a),.331,.303,.176,.129,a+.785)
        g.turn('Opal',0,0,[(.487,.287),(.441,.431),(.342,.555)],16)
    for s in SIDES:
        x=s*6.242
        g.box('Basalt',x,54.22,10.391,4.08,6.15,33.225)
        # Paired fluted piers and the receding flanks of the gatehouse.
        for j in range(17):
            z=-2.2+1.718*j
            for col in range(3):
                g.box(('Slate','Ash','Lichen','Basalt')[(j+col)%4],
                      x+1.273*(col-1),51.119,z,1.267,.34,1.687,0,.071)
        for q in SIDES:
            u=x+1.668*q
            g.box('Slate',u,51.264,11.74,.91,2.43,30.23,0,.077)
            for i in range(4):
                g.turn('Ash' if i%2 else 'Bronze',u+(i-1.5)*.191,50.031,
                       [(.116,-2.),(.113,26.38)],7)
            for z in (.21,8.51,9.04,22.87,25.68,26.34):
                g.box('Bronze' if z in (9.04,25.68) else 'Lichen',u,50.836,z,1.245,1.833,.446,0,.064)
        for j in range(7):
            u2=s*(8.15+.198*(j%2))
            g.box('Slate',u2,54.45,1.963+j*3.716,.831,6.42,3.662)
            g.box('Brass',s*8.79,54.45,3.66+j*3.716,.384,6.51,.161)
        for z in (8.65,23.15):
            g.beam('Bronze',(s*9.795,52.439,z-5.655),(s*7.643,52.439,z),.317,7)
        for z in (10.612,23.33):
            g.box('Slate',x,50.746,z,2.525,.825,2.49)
            for i in (-1,0,1):
                g.box('Black',x+.631*i,50.271,z,.512,.211,1.931)
                g.box('Window',x+.631*i,50.15,z,.256,.07,1.565)
        g.box('Iron',x,50.91,2.341,2.874,1.844,5.04)
        for z in (3.01,4.52):
            g.box('Bronze',x,50.847,z,2.946,2.0,.318,0,.064)
        watchkeeper(g,x,50.917,4.51,s)
        g.box('Slate',x,54,26.89,5.11,6.68,.744,0,.128)
        lantern(g,x,54,27.1,2.53,11.41,'Roof',True)
        for j in SIDES:
            lantern(g,x+1.86*j,51.347,26.981,.64,4.63,'Bronze')
        # Flying buttresses, splayed feet and intermediate chapels.
        for i in range(3):
            a=s*(9.29+i*2.09)
            cap=18.727-i*4.4
            g.box('Slate',a,55.7,cap/2-2.66,1.511,7.15,cap+5.32)
            g.box('Lichen',a,51.655,cap/2,1.122,1.11,cap)
            g.box('Black',a,51.01,cap*.584,.685,.24,cap*.68)
            for j in range(4):
                g.box('Window',a,50.845,cap*(.324+j*.154),.164,.173,cap*.095)
            g.box('Bronze',a,51.49,cap,1.721,2.04,.471)
            lantern(g,a,51.7,cap+.178,.82,4.57)
            g.beam('Lichen',(a,53,cap-1.25),(a-s*2.17,53,cap+3.84),.76,5)
            g.beam('Brass',(a,52.269,cap-1.25),(a-s*2.17,52.269,cap+3.84),.166,6)
    g.box('Bronze',0,54,25.634,10.16,5.46,.452)
    for j in range(11):
        x=(j-5)*.73
        g.box('Window',x,51.75,24.32,.275,.65,1.283)
        g.box('Brass',x+.312,51.79,24.32,.079,.64,1.613)
    lantern(g,0,55.47,25.78,3.86,17.248,'Jade',True)
    dial(g)

def garden(g,rng,x,y,z,w):
    """Stepped terraces carry stone troughs, side cypress and cascading vines."""
    g.box('Lichen',x,y,z,w,.94,.504,0,.083)
    g.box('Bronze',x,y,z+.16,w+.13,1.014,.091)
    for j in range(9):
        t=(j+.5)/9-.5
        a,b=x+w*t,y-rng.uniform(.22,.49)
        fall=rng.uniform(.49,1.88)+.73*sin(t*14)
        r=.066*w*rng.uniform(.62,1.32)
        g.turn(rng.choice(('Cypress','Green','Lichen')),a,b,[(.049,z-max(.51,fall)),
               (r*.54,z-.12),(r,z+.16),(.51*r,z+r+.26),(.016,z+r+.45)],6)
        if j%3==0:
            g.turn('Cypress',a,y+.148,[(.131,z+.173),(.426,z+.81),(.31,z+1.739),
                   (.037,z+rng.uniform(2.09,3.49))],6)


def slit(g,mat,x,y,z,w,h,arch=False):
    # The front face is intentionally one polygon, with occupied surfaces behind it.
    coords=[(x-w/2,y,z),(x+w/2,y,z),(x+w/2,y,z+h)]
    if arch:
        coords.extend([(x+w*.34,y,z+h+w*.321),(x,y,z+h+w*.519),(x-w*.34,y,z+h+w*.321)])
    coords.append((x-w/2,y,z+h))
    g.quad(mat,*coords)


def gable(g,w,d,rise,mat):
    # Continuous ridges and two end triangles. The slab below closes the soffit.
    for s in SIDES:
        with at(g,yaw=0 if s>0 else pi):
            g.quad(mat,(-w/2,-d/2,0),(w/2,-d/2,0),(0,-d/2,rise))
            g.quad(mat,(w/2,-d/2,0),(w/2,d/2,0),(0,d/2,rise),(0,-d/2,rise))
            g.beam('Bronze',(-w/2,-d/2,.06),(0,-d/2,rise+.03),.107,5)
            g.beam('Bronze',(w/2,-d/2,.06),(0,-d/2,rise+.03),.107,5)


def palace(g,rng,w,d,base,levels,kind,near):
    # Tower origin is the centre of its street wall. Windows face inwards.
    stone=rng.choice(('Slate','Lichen','Ash','Stone','Porphyry','Basalt','Marl'))
    dark=rng.choice(('Iron','Black','Cobalt','Slate'))
    trim=rng.choice(('Bronze','Lichen','Marble','Stone','Ash'))
    roof=rng.choice(('Roof','Jade','Cobalt','Iron','Bronze'))
    storey=rng.uniform(2.84,4.11)
    h=base+storey*levels
    g.box('Basalt',0,d/2,(base-26)/2,w+.376,d+.473,base+26)
    g.box(stone,0,d/2,(base+h)/2,w,d,h-base)
    g.box(trim,0,d/2,base,w+.75,d+.71,.472)
    bays=5 if w>10 else 4
    for face in (0,1,-1):
        span=w if face==0 else d
        count=bays if face==0 else 3
        with at(g,face*w/2,d*.5 if face else 0,0,face*pi/2):
            for i in range(levels):
                v=base+storey*i
                for j in range(count):
                    x=(j-(count-1)*.5)*span/count
                    color=rng.choices(('Window','Opal','Black','Cobalt','Iron'),
                                      (21,3,36,17,12))[0]
                    a=.46*span/count
                    t=storey*.443
                    arched=(i==levels-1 or (near and i%3==1))
                    if near:
                        slit(g,'Black',x,-.094,v+.57,a+.243,t+.205,arched)
                    slit(g,color,x,-.129,v+.655,a,t,arched)
                    if near and face==0:
                        g.box('Bronze',x,-.16,v+.61+t*.5,.072,.133,t+.131)
                        g.box(trim,x,-.17,v+.595,a+.481,.411,.152)
                if near and i%2==0:
                    g.box(trim,0,-.036,v+.16,span+.316,.323,.244)
            if near:
                for s in SIDES:
                    g.box(dark,s*(span/2-.211),-.132,(base+h)/2,.43,.467,h-base)
        if face!=0: continue
        if near:
            for j in range(1,bays):
                g.box(trim,(j/bays-.5)*span,-.054,(base+h)/2,.156,.221,h-base)
        if kind%3==0 and near:
            v=h-1.09*storey
            g.box(dark,0,-.532,v,w*.76,1.246,.377)
            g.box('Brass',0,-1.051,v+1.18,w*.74,.118,.163)
            for j in range(13):
                g.box('Iron',w*.06*(j-6),-1.063,v+.677,.112,.123,1.094)
        if near and kind%3!=1:
            garden(g,rng,-.047,-.917,base+.108,w*.84)
    g.box(dark,0,d/2,h,w+.791,d+.723,.379)
    g.box(trim,0,d/2,h+.273,w+.478,d+.486,.229)
    if kind in (0,6):
        lantern(g,0,d*.47,h+.32,w*.367,rng.uniform(7,13),roof)
    elif kind in (1,3):
        with at(g,0,d*.5,h+.31):
            gable(g,w+.48,d+.37,w*(.493 if kind==1 else .296),roof)
        if kind==1:
            g.box('Slate',-w*.25,d*.746,h+1.99,.86,.877,5.53)
            g.box(trim,-w*.25,d*.746,h+4.83,1.106,1.05,.247)
    elif kind==4:
        for j in range(3):
            g.box(stone,0,d*.5,h+.83+j*1.021,w*(.901-.16*j),d*(.94-.16*j),1.116)
        for s in SIDES:
            lantern(g,s*w*.316,d*.18,h+1.423,w*.095,5.76,'Bronze')
    else:
        u=rng.uniform(2.15,5.21)
        g.box(dark,0,d*.5,h+u*.5,w*.673,d*.69,u)
        g.box(roof,0,d*.5,h+u,w*.754,d*.759,.452)
        for j in range(4):
            slit(g,'Window' if j%2 else 'Black',w*.145*(j-1.5),d*.15,h+.771,w*.063,u*.54)
        g.turn('Bronze',w*.219,d*.358,[(.19,h+u),(.102,h+u+3.99)],6)
        g.box('Wine',w*.219+.75,d*.358,h+u+3.42,1.45,.048,.821)


def streets(g,rng):
    # The inner and outer ridgelines change height at independent intervals.
    for count,rx,ry,close in ((40,69,80,True),(61,97,109,False)):
        season=rng.uniform(0,tau)
        for j in range(count):
            a=tau*(j+.1)/count
            push=rng.uniform(-3,4)
            x=(rx+push)*cos(a)
            y=(ry+push)*sin(a)
            w=rng.uniform(.81,1.06)*tau*hypot(rx*sin(a),ry*cos(a))/count
            base=(rng.uniform(-2,7) if close else rng.uniform(8,21))+3.16*sin(7*a+season)
            levels=rng.randint(3,7) if close else rng.randint(4,8)
            with at(g,x,y,0,atan2(-x,y)):
                palace(g,rng,w,rng.uniform(6.45,10.68),base,levels,j%7,close)
                if close and j%3==0:
                    # Faceted tenements step down to water level by the pier.
                    with at(g,w*.113,-7.79,-1.16):
                        palace(g,rng,w*.63,7.61,-2.4,2,(j+1)%4,False)


def viaduct(g,rng,span,bays,spring,rich):
    s=span/bays
    v=s*.48
    lift=.681
    deck=spring+v*lift+.93
    g.box('Slate',0,0,deck,span+.891,2.591,1.08)
    g.box('Lichen',0,0,deck+.41,span+1,2.825,.31)
    for j in range(bays):
        x=(j+.5)*s-span/2
        with at(g,x):
            arc(g,'Basalt',v*.893,v*1.14,spring,lift,1.133,0,14)
            arc(g,'Lichen',v*.869,v*.954,spring,lift,1.273,0,16)
            if rich:
                for k in range(9):
                    arc(g,'Stone' if k%2 else 'Ash',v*.964,v*1.079,
                        spring,lift,1.246,0,2,(k+.043)*pi/9,(k+.957)*pi/9)
            for side in SIDES:
                for q in (-.78,-.59,.59,.78):
                    z=spring+lift*v*(1.113-q*q)**.5
                    g.box('Ash',q*v,side*.987,(z+deck)/2,.243,.334,deck-z)
            for q in range(6):
                g.box('Bronze',s*(q-3)/6,-1.214,deck+1.08,.151,.163,1.12)
            if rich and j%2==0:
                garden(g,rng,0,-1.495,deck+.64,s*.76)
    for j in range(bays+1):
        x=j*s-span/2
        g.box('Ash',x,0,(spring-15)/2,1.736,3.11,15+spring)
        g.box('Lichen',x,0,spring,2.297,3.572,.816)
        g.box('Basalt',x,0,spring+.54,1.761,2.677,1.13)
        g.box('Slate',x,-1.232,deck+1.094,.445,.516,1.39)
        g.turn('Window' if rich else 'Gold',x,-1.232,[(.211,deck+1.745),(.37,deck+2.319),(.106,deck+2.59)],8)
        if rich:
            g.box('Stone',x,-1.484,spring*.5,.54,.627,max(.01,spring))
    g.box('Brass',0,-1.213,deck+1.686,span+.239,.212,.163)


def canals(g,rng):
    # A continuous dark water plane closes every line of sight below the rails.
    g.box('Jade',0,0,-8.46,321,331,.79)
    g.box('Slate',0,0,-6.56,79.91,99.79,12.22)
    for q in range(4):
        with at(g,yaw=q*pi/2):
            half=39 if q%2==0 else 49
            offset=60.13 if q%2==0 else 51.24
            for j in range(83):
                x=rng.uniform(-half,half)
                y=rng.uniform(offset-9.21,offset-1.78)
                g.box('Roof' if j%4 else 'Cobalt',x,y,-8.064+rng.uniform(0,.018),
                      rng.uniform(.38,3.11),rng.uniform(.045,.239),.046,.026)
            if q==0:
                for s in SIDES:
                    with at(g,29.3*s,offset):
                        viaduct(g,rng,36,3,6.45,True)
            else:
                with at(g,0,offset):
                    viaduct(g,rng,half*1.83,7 if q%2==0 else 9,
                             (5,2,7,3.65)[q],True)
            for s in SIDES:
                with at(g,s*(half-.56),offset+.84):
                    g.box('Basalt',0,0,1.,4.942,5.36,21.)
                    lantern(g,0,0,11.35,2.78,rng.uniform(8.164,14.62))
            # A second aqueduct spans the higher, more distant terraces.
            with at(g,(-1 if q%2 else 1)*14,offset+36,0,.183):
                viaduct(g,rng,96,6,18.3+q*3.61,False)

def eastern_cut(x,y,z):
    # Lower the saddle where the high banks meet the bay.
    t=max(0,min(1,(x-82)/30))
    return x-.58*max(0,x-100),y,z*(1-.49*t*t*(3-2*t))


def caldera(g,rng):
    # Shared rim vertices across all strata close the slice of sky between
    # neighboring cliffs. Beds dip, lift and break independently of one another.
    n=241
    seed=[rng.uniform(-1,1) for i in range(n)]
    for row,(r,z,course) in enumerate((
          (104,-22,'Basalt'),(105,11,'Ash'),(111,32,'Shale'),(119,38,'Marl'),
          (123,40,'Ash'),(127,55,'Shale'),(134,59,'Highland'),(137,61,'Lichen'),
          (143,76,'Marl'),(149,83,'Highland'),(159,87,'Shale'),(178,65,'Highland'),
          (204,27,'Basalt'))):
        ring=[]
        for j in range(n):
            a=tau*j/n
            power=min(1.,row/7.)
            radius=r+3.1*cos(12*a)+3.8*sin(5*a)+seed[j]*3.41+rng.uniform(-1.32,1.32)
            t=a+.009*sin(row*1.08+j/11)
            y=radius*1.084*sin(t)
            x=radius*cos(t)
            rise=(11*cos(3*a)+15.61*sin(8*a)+4.63*sin(23*a)+3.8*cos(37*a)
                   +seed[j]*6.19+rng.uniform(-1.1,1.1))
            ring.append(eastern_cut(x,y,z+power*rise))
        p=g.points(ring)
        if row:
            for j in range(n):
                i=(j+1)%n
                m=rng.choice((course,course,course,'Shale','Highland'))
                g.face(m,p-n+j,p+j,p+i)
                g.face(m,p-n+j,p+i,p-n+i)
    # Spalled basalt outcrops and stepped cliffside galleries.
    for j in range(128):
        a=tau*j/128
        r=rng.uniform(110,136)
        x,y=r*cos(a),1.09*r*sin(a)
        z=45+11*cos(3*a)+16*sin(8*a)+rng.uniform(-14,19)
        x,y,z=eastern_cut(x,y,z)
        with at(g,x,y,0,atan2(-x,y)):
            w=rng.uniform(2.13,7.39)
            mat=rng.choice(('Marl','Shale','Ash','Highland'))
            g.turn(mat,0,0,[(1.35*w,6),(w,z*.76),(w*.8,z-3.637),(.45*w,z)],7)
            if j%4==1:
                g.box('Ash',0,-.63*w,z-.8,1.72*w,1.14*w,1.16)
                g.box('Slate',0,-.42*w,z+1.05,1.272*w,w,3.02)
                for k in range(4):
                    slit(g,'Window',w*(k-1.5)*.28,-.942*w,z+.23,.147*w,1.89)
                if j%8==1:
                    lantern(g,0,-w*.45,z+2.51,.426*w,9.8)
                else:
                    g.box('Bronze',0,-.42*w,z+2.69,1.54*w,1.143*w,.44)


def build(g):
    rng=Random(51374)
    clock_tower(g)
    canals(g,rng)
    streets(g,rng)
    caldera(g,rng)
