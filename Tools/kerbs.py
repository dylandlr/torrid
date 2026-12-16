"""Small-scale trade and drainage details for Vey's stone streets.

The city exporter owns world transforms and collision. This single detached
mesh is confined to the street grid and uses the existing material slots.
"""
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

# Cut stone, dark aggregate, enamel, narrow metal edging, weeds.
PALETTE=(
    ('Marble','Slate','Cobalt','Brass','Cypress'),
    ('Lichen','Ash','Green','Bronze','Lime'),
    ('Slate','Basalt','Iron','Brass','Cypress'),
    ('Porphyry','Slate','Jade','Bronze','Green'),
    ('Ash','Shale','Roof','Iron','Lichen'),
    ('Stone','Marl','Ivory','Gold','Green'),
)
SIDES=(-1,1)


def dress(city):
    g=city.g
    if g.v:
        raise ValueError("Finish the prior street batch before dressing it")
    rng=Random(0xB311)
    R=rng.uniform
    pick=rng.choice

    def tile(m,x,y,z,w,h,a=0):
        """A thin stain or flush inlay, oriented toward the sky."""
        c,s=cos(a),sin(a)
        g.quad(m,*[(x+u*c-v*s,y+u*s+v*c,z)
                   for u,v in ((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2))])

    def trace(m,path,z,w):
        for (x,y),(u,v) in zip(path,path[1:]):
            tile(m,(x+u)*.5,(y+v)*.5,z,hypot(u-x,v-y)+w*.59,w,atan2(v-y,u-x))

    def spill(m,x,y,z,w,h,n=9):
        p=g.points([(x,y,z)]+[(x+w*R(.58,1.17)*cos(a),y+h*R(.61,1.15)*sin(a),z)
                            for a in (j*tau/n for j in range(n))])
        for j in range(n):
            g.face(m,p,p+1+j,p+1+(j+1)%n)

    def chip(m,x,y,r,z=.013):
        a=R(0,tau)
        q=g.points([(x+r*cos(t),y+r*.742*sin(t),z) for t in
                    (a,a+1.376,a+3.127,a+4.703)]+[(x+.19*r,y-.17*r,z+R(.34,.85)*r)])
        for j in range(4):
            g.face(m,q+j,q+(j+1)%4,q+4)

    def bunch(x,y,scale=1):
        # Clusters of sedge sprout from cracks, with paired tapered blades.
        spill(dark,x,y,.015,.155*scale,.112*scale,7)
        for j in range(rng.randrange(4,8)):
            a=R(0,tau)
            c,s=cos(a),sin(a)
            h=R(.067,.231)*scale
            r=R(.031,.142)*scale
            u=x+c*.028
            v=y+s*.028
            blade=[(u-s*.018,v+c*.018,.008),(u+s*.018,v-c*.018,.008),
                   (u+c*r*.314+s*.014,v+s*r*.314-c*.014,h*.719),
                   (u+c*r*.314-s*.014,v+s*r*.314+c*.014,h*.719),
                   (u+c*r,v+s*r,h)]
            # Distinct front/back vertices preserve opposing normals for
            # single-sided materials and prevent Blender's mesh validation
            # from discarding the reverse faces as duplicates.
            p=g.points(blade+blade)
            m=pick((weed,'Cypress','Green','Lime'))
            for f in ((0,1,2,3),(3,2,4)):
                g.face(m,*(p+i for i in f))
                g.face(m,*(p+5+i for i in reversed(f)))

    def leaf(x,y,m,r):
        a=R(0,tau)
        c,s=cos(a),sin(a)
        p=g.points([(x+r*(c*u-s*v),y+r*(s*u+c*v),.016+r*z) for u,v,z in
                    ((-.96,0,0),(-.21,-.377,.169),(.211,-.346,.158),
                     (1,0,.287),(.211,.413,.206),(-.32,.32,.136),(0,0,.037))])
        for i in range(6):
            g.face(m if i<3 else pick((m,weed)),p+6,p+i,p+(i+1)%6)

    def kerb(x,y,start,end,angle):
        """Irregular joints and chipped leading edges, set into a low course."""
        c,s=cos(angle),sin(angle)
        u=start
        while u<end-.01:
            v=min(u+R(.592,1.135),end)
            if end-v<.32:v=end
            h=R(.043,.066)
            a=u+.008
            b=v-.008
            # Cut a single corner from each slab, rather than overlaying cracks.
            t=R(.026,.104)
            corners=[(a,-.132),(b-t,-.132),(b,-.132+t),(b,.119),(a,.119)]
            top=[(x+i*c-j*s,y+i*s+j*c,h) for i,j in corners]
            p=g.points([(i,j,.0) for i,j,z in top]+top)
            m=pick((bed,bed,dark,'Slate' if d!=5 else 'Marble'))
            g.strip(m,p,5)
            g.face(m,*range(p+5,p+10))
            if rng.random()<.44:
                z=(u+v)/2
                tile(trim,x+z*c,y+z*s,h+.002,.066,.171,angle+.071)
            u=v

    def grate(x,y,a):
        # Slotted storm inlets. Ends taper into a brass-framed catch basin.
        g.box('Iron',x,y,.019,1.063,.442,.037,a)
        tile('Black',x,y,.039,.964,.366,a)
        c,s=cos(a),sin(a)
        for k in range(-5,6):
            u=k*.086
            m='Iron' if k%3 else trim
            # The slats run into the iron lip at either end.
            p=g.points([(x+(u+i)*c-j*s,y+(u+i)*s+j*c,z)
                        for i,z in ((-.017,.038),(-.014,.054),(.014,.054),(.017,.038))
                        for j in (-.182,.182)])
            for j in (0,2,4):
                g.face(m,p+j,p+j+2,p+j+3,p+j+1)
        for sign in SIDES:
            tile(trim,x-sign*.189*s,y+sign*.189*c,.043,1.034,.024,a)
            for n in SIDES:
                tile('Brass',x+.496*n*c-.165*sign*s,y+.496*n*s+.165*sign*c,
                     .045,.042,.042,a+pi/4)

    def access(x,y):
        """A cast, riveted water-company inspection plate with a radial key."""
        g.turn('Iron',x,y,[(.793,.005),(.781,.034),(.743,.051)],24)
        for r,m in ((.705,trim),(.547,'Black'),(.269,trim)):
            g.band(m,x,y,r,.048,.031,.008,24)
        for k in range(12):
            a=tau*k/12
            c,s=cos(a),sin(a)
            tile('Black',x+.392*c,y+.392*s,.054,.181,.067,a+.17)
            tile('Bronze',x+.392*c,y+.392*s,.056,.14,.016,a+.17)
            tile(trim,x+.621*c,y+.621*s,.056,.068,.068,a+.785)
        for i in (-1,0,1):
            tile(trim,x+.095*i,y,.055,.043,.311-.115*abs(i))

    def boots(x,y,a,m,count):
        # Heel, welt and forefoot form a disappearing trail of prints.
        for i in range(count):
            side=(-1)**i
            c,s=cos(a),sin(a)
            x+=.426*c-side*.177*s
            y+=.426*s+side*.177*c
            ang=a+.103*side+R(-.07,.07)
            size=1-.052*i
            for f,length,span in ((.048,.144,.112),(-.087,.069,.087)):
                tile(m,x+f*c,y+f*s,.017,.971*length*size,span*size,ang)
            for f in (-.002,.058):
                tile(dark,x+f*c,y+f*s,.019,.014,.096*size,ang)
            a+=R(-.109,.109)

    def ledger(x,y,count,sealed):
        for i in range(count):
            x+=R(-.231,.231)
            y+=R(-.088,.088)
            a=R(-.58,.58)
            c,s=cos(a),sin(a)
            z=.016+.006*i
            tile('Marble' if i%2 else 'Ivory',x,y,z,.234,.333,a)
            for j in range(5):
                v=.121-.036*j
                tile('Ash',x-v*s,y+v*c,z+.001,R(.076,.181),.007,a)
            if sealed:
                g.turn('Wine',x+.09*s,y-.09*c,[(.039,z),(.033,z+.01)],7)
                tile('Gold',x+.09*s,y-.09*c,z+.012,.011,.048,a)

    def coil(x,y,mat):
        # A continuous weighted coil ending in a loose mooring line.
        for k in range(55):
            a=k*tau/16
            r=.143+.00326*k
            u=x+r*cos(a)
            v=y+r*sin(a)
            if k:g.beam(mat,last,(u,v,.043),.023,5)
            last=(u,v,.043)
        for u,v in ((-.466,-.122),(-.823,-.176),(-1.161,.064),(-1.349,.077)):
            end=(x+u,y+v,.038)
            g.beam(mat,last,end,.024,5)
            last=end

    def shop(x,y,j):
        # Material traces lie to one side of the doorway, at least 1.5 m
        # clear of the centreline even when a box or packet has spilled.
        if d==0:
            if j==0:
                # Loose bandages, a shallow enamel bowl and folded compresses.
                for k in range(3):
                    g.box('Ivory',x,y,.031+k*.028,.398,.232,.031,.061*k,.007)
                g.band('Cobalt',x+.531,y,.181,.016,.021,.088,16)
                g.turn('Marble',x+.531,y,[(.164,.014),(.163,.042)],16)
                for k in range(2):
                    g.band('Ivory',x-.375-k*.218,y,.101,.011,.068,.086,12)
                trace('Marble',[(x-.41,y),(x-.656,y-.211),(x-1.086,y-.165)],.017,.072)
            elif j==1:
                for k in range(4):
                    u=x+.213*k
                    g.turn(pick(('Jade','Cobalt','Roof')),u,y,
                           [(.065,.017),(.069,.131),(.038,.169),(.038,.21)],9)
                    g.band('Marble',u,y,.07,.062,.007,.052,9)
                    g.turn('Bronze',u,y,[(.037,.209),(.035,.227)],8)
                ledger(x-.398,y,2,False)
            else:
                # Wilted funeral posies.
                for i in range(11):
                    a=R(-.63,.63)
                    u=x+R(.336,.594)*cos(a)
                    v=y+.52*sin(a)
                    trace('Green',[(x-.477,y),(x,y),(u,v)],.018+i*.0006,.017)
                    for k in range(5):
                        chip(pick(('Ivory','Wine','Red')),u+.057*cos(tau*k/5),v+.057*sin(tau*k/5),.046,.021)
        elif d==1:
            # Different spills outside the seed exchange and the kitchen.
            if j==0:
                ledger(x-.41,y,2,False)
                for k in range(61):
                    chip(pick(('Stone','Lime','Salt','Wood')),x+R(-.22,.798),y+R(-.218,.219),R(.014,.03))
            else:
                for k in range(7):
                    u=x+R(-.527,.729)
                    v=y+R(-.184,.229)
                    r=R(.057,.089)
                    g.turn(pick(('Canvas','Lime','Green','Red')),u,v,
                           [(.044,.014),(r,.073),(.82*r,.109),(.431*r,.148)],7)
                    g.beam('Wood',(u,v,.139),(u+.034,v,.187),.009,4)
                for k in range(14):
                    leaf(x+R(-.986,.837),y+R(-.218,.211),pick(('Green','Lime')),R(.084,.147))
        elif d==2:
            spill('Basalt',x,y,.014,.834,.314,14)
            # Discarded castings, toothed blanks and shavings.
            for i in range(3):
                u=x-.521+i*.463
                r=(.213,.154,.183)[i]
                g.band(trim,u,y,r,.019,.061,.046,14)
                for k in range(10):
                    a=tau*k/10
                    g.box('Bronze',u+r*cos(a),y+r*sin(a),.042,.092,.043,.037,a)
                for k in range(3):
                    a=tau*k/3
                    g.box('Iron',u+r*.46*cos(a),y+r*.46*sin(a),.042,r,.028,.037,a)
            for i in range(16):
                chip(pick(('Iron','Bronze','Brass')),x+R(-.967,.923),y+R(-.311,.312),R(.015,.036))
        elif d==3:
            # Woven swatches and a ragged trail of indigo or carmine.
            color=('Cobalt','Wine','Jade')[j]
            for k in range(9):
                spill(color,x+R(-.846,.868),y+R(-.268,.274),.014+.001*k,R(.052,.231),R(.051,.159))
            for t in range(3):
                u=x-.487+.419*t
                m=('Wine','Canvas','Roof')[t]
                g.box(m,u,y,.043,.273,.341,.058,.0,.014)
                for side in SIDES:
                    tile('Gold',u+side*.092,y,.074,.016,.311)
                    for k in range(-4,5):
                        g.beam(m,(u+.023*k,y+side*.144,.061),
                               (u+.023*k+.021,y+side*.221,.023),.007,4)
        elif d==4:
            if j!=2:
                coil(x+.344,y,'Canvas' if j==0 else 'Wood')
                for k in range(6):
                    g.box('Wood',x+R(.808,1.31),y+R(-.258,.213),.044,.316,.052,.059,R(-.3,.43))
            else:
                for k in range(3):
                    u=x+k*.361
                    g.band('Wood',u,y,.128,.018,.021,.134,10)
                    g.band('Iron',u,y,.135,.087,.019,.024,10)
                    g.turn('Ash',u,y,[(.123,.013),(.123,.045)],10)
                spill('Wine',x-.367,y,.018,.471,.186)
        else:
            if j<2:
                ledger(x+.391,y,3,True)
                for k in range(28):
                    chip(pick(('Ivory','Salt','Marble')),x+R(-.834,-.124),y+R(-.203,.252),R(.022,.08))
            else:
                # Stubs of votives and a ring of spilled wax.
                for k in range(9):
                    u=x+R(-.748,.807)
                    v=y+R(-.224,.23)
                    h=R(.061,.197)
                    spill('Marble',u,v,.014+k*.001,.157,.124)
                    g.turn('Ivory',u,v,[(.051,.018),(.047,h)],8)
                    g.beam('Black',(u,v,h),(u+.006,v,h+.024),.007,4)

    def fissure(x,y,angle,scale=1):
        # Thin filled fissures, often branching across a loose sett.
        path=[(x,y)]
        for k in range(7):
            a=angle+R(-.93,.93)
            r=R(.057,.224)*scale
            x+=r*cos(a)
            y+=r*sin(a)
            path.append((x,y))
            if k==3:
                trace('Basalt',[(x,y),(x+.074,y-.129),(x+.183,y-.238)],.012,.012)
        trace('Basalt',path,.012,.018*scale)

    def cart(path):
        # Worn wheel grooves, interrupted at the expansion joints.
        for side in SIDES:
            for k,((x,y),(u,v)) in enumerate(zip(path,path[1:])):
                a=atan2(v-y,u-x)
                r=.664*side
                if rng.random()<.174:continue
                h=hypot(u-x,v-y)*R(.69,.999)
                x=(x+u)*.5-r*sin(a)
                y=(y+v)*.5+r*cos(a)
                tile('Ash',x,y,.013,h,R(.071,.111),a)
                if k%4:
                    tile('Basalt',x,y,.014,h*.89,.032,a)
                for i in range(rng.randrange(4)):
                    t=R(-.41,.41)*h
                    tile('Slate',x+t*cos(a),y+t*sin(a),.016,.024,.074,a+.18)

    def patch(x,y):
        # Small rectangular repairs faced in mismatched brick, with a
        # staggered bond and chipped edges.
        tile('Ash',x,y,.011,1.461,.781)
        for j in range(4):
            n=4 if j%2 else 3
            for k in range(n):
                a,b=k/n,(k+1)/n
                h=R(.021,.035)
                g.box(pick((bed,dark,'Shale','Marl')),x+(a+b-1)*.717,y+.187*(j-1.5),
                       .5*h,(b-a)*1.434-.014,.177,h,0,.006)
        for k in range(8):
            chip(pick(('Slate',dark,'Marl')),x+R(-.761,.792),y+pick(SIDES)*R(.381,.512),R(.012,.044))

    for d,(bed,dark,enamel,trim,weed) in enumerate(PALETTE):
        sx=1 if d%2 else -1
        y0=32-32*(d//2)
        # Main east/west walk. Drop the kerb in front of all 24 lots,
        # including the six open courts, and leave the brass road rules clear.
        for sy in SIDES:
            y=y0+sy*2.783
            for lo,hi in ((6.23,8.035),(9.18,10.611),(13.389,15.071),(16.213,17.994),
                          (21.02,22.961),(24.111,25.611),(28.389,30.142),(31.292,32.619)):
                if sx==1:kerb(0,y,lo,hi,0)
                else:kerb(0,y,-hi,-lo,0)
            for u in (8.608,15.647,23.534,30.726):
                grate(sx*u,y,0)
            # Trade-specific flush mosaic markers break up the long borders.
            for u in (9.71,14.29,24.71,29.29):
                for k in (-1,0,1):
                    x=sx*(u+k*.232)
                    tile(enamel,x,y0+sy*2.317,.013,.143,.143,pi/4)
                    if not k:tile(trim,x,y0+sy*2.317,.016,.068,.068,pi/4)
            for i in range(5):
                x=sx*R(6.414,32.343)
                fissure(x,y0+sy*R(1.497,2.292),R(-.341,.341))
            for u in (6.583,10.074,14.136,16.821,21.836,25.093,29.47,32.211):
                x=sx*u
                v=y0+sy*3.472
                for j in range(2 if d in (1,4) else 1):
                    bunch(x+R(-.179,.179),v+R(-.113,.11),R(.477,.931))
            for x in (12,27):
                v=y0+sy*2.986
                for j in range(12):
                    edge=(-1)**j*R(1.371,2.054)
                    if d in (0,1,4):
                        leaf(sx*x+edge,v+R(-.468,.36),
                             pick((weed,'Green','Canvas','Wine','Lime')),R(.041,.129))
                    else:
                        chip(pick((bed,dark,trim,'Slate')),sx*x+edge,
                             v+R(-.468,.36),R(.023,.061))
            # Side streets and the promenade have different depths of growth.
            for u in (5.881,18.423,20.614,33.163,37.439):
                for j in range(5):
                    x=sx*(u+R(-.116,.116))
                    v=y0+sy*R(4.91,13.37)
                    bunch(x,v,R(.56,1.0))
                    if d in (0,1,3):
                        for k in range(3):
                            leaf(x+R(-.267,.23),v+R(-.636,.612),
                                 pick((weed,'Green','Lime','Canvas')),R(.066,.139))
            for u in (18.414,20.61):
                x=sx*u
                lo,hi=sorted((y0+sy*4.081,y0+sy*13.653))
                kerb(x,0,lo,hi,pi/2)
                for k in range(2):
                    v=lo+R(.25,hi-lo-.25)
                    spill('Slate',x+sx*.341,v,.012,.162,.717,14)
                    spill('Cobalt',x+sx*.371,v,.013,.127,.539,12)
            access(sx*19.5,y0+sy*9.214)
            # Re-set broken pavers in the rear service passage.
            for u in (8.423,14.382,22.513,30.611,34.983):
                x=sx*(u+R(-.739,.741))
                v=y0+sy*R(14.513,15.418)
                if rng.random()<.641:patch(x,v)
                else:fissure(x,v,R(-.37,.37))
            # Occasional weeds between the towpath conduits.
            for k in range(5):
                bunch(sx*38.215,y0+sy*R(1.31,15.611),R(.762,1))
        # The exporter has already generated all homes at this point.
        for j,home in enumerate(city.city['homes'][3*d:3*d+3]):
            x,y=home['center']
            sy=1 if home['door'][1]>y0 else -1
            shop(x+sx*(1 if j!=1 else -1)*3.164,y0+sy*3.284,j)

        v=y0+R(-.119,.119)
        cart([(sx*(5.87+.811*k),v+.246*sin(k*.279+d)) for k in range(34)])
        for k in (0,1):
            boots(sx*(9.841+14.212*k),y0+(-1)**k*1.3,
                  R(-.17,.17)+(pi if sx<0 else 0),
                  ('Ash','Lichen','Basalt','Cobalt','Shale','Marl')[d],rng.randrange(5,11))
        for k in range(3):
            x=sx*R(7.374,31.488)
            v=y0+pick(SIDES)*R(1.735,1.918)
            for j in range(14):
                chip(pick((dark,bed,'Ash')),x+R(-.531,.537),v+R(-.15,.16),R(.014,.047))
        # Oblique turns and approach marks on Bell Street itself. Leave the
        # clock markings and central rails untouched.
        for sy in SIDES:
            track=[]
            for k in range(13):
                a=k*(pi/2)/12
                track.append((sx*(5.972-3.18*sin(a)),y0+sy*(5.918-3.584*cos(a))))
            cart(track)
            for j in range(6):
                x=sx*R(1.935,3.453)
                v=y0+sy*R(5.388,14.53)
                fissure(x,v,pi/2,.74)
                for k in range(3):
                    leaf(x+R(-.412,.336),v+R(-.562,.537),
                         pick(('Green','Wine','Canvas','Lime')),R(.044,.129))
                if j%2==0:
                    bunch(sx*R(4.938,5.217),v,.614)
    # Bell Street's twin rails are set on dark fishplates. Uneven polished
    # flanges and grease streaks fade towards the three crossing medallions.
    for y0 in (-32,0,32):
        for sy in SIDES:
            for sx in SIDES:
                x=sx*1.32
                for j in range(5):
                    y=y0+sy*(3.36+2.78*j)
                    g.box('Iron',x,y,.013,.462,.306,.021,0,.004)
                    for u in SIDES:
                        for v in SIDES:
                            tile('Black',x+.163*u,y+.084*v,.025,.071,.071,pi/4)
                            tile('Bronze',x+.163*u,y+.084*v,.027,.043,.043,pi/4)
                for k in range(12):
                    y=y0+sy*(3.15+1.058*k)
                    tile('Basalt',x-.131*sx,y,.013,R(.061,.124),R(.423,1.061),R(-.042,.042))
                    tile('Brass',x-.019*sx,y,.031,.019,R(.372,1.02))
                    if k%3==1:
                        u=x-.29*sx
                        spill('Ash',u,y,.014,.143,R(.227,.511))
                        for j in range(7):
                            chip(pick(('Basalt','Shale','Bronze')),u+R(-.16,.16),y+R(-.33,.33),R(.013,.031))
            for j in range(4):
                x=R(-.713,.732)
                y=y0+sy*R(3.551,14.731)
                fissure(x,y,R(-pi,pi),.61)
            if y0!=0:boots(R(-.32,.32),y0+sy*3.228,sy*pi/2,'Basalt',10)
    city.finish('Kerbs')

