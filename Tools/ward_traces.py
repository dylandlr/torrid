"""Small ground-floor still lifes. Call add(room) after possessions.add(room).

Coordinates use the furniture's local frame, in metres. These details sit on
existing surfaces. They add no colliders, lights, sections or interaction points.
"""
from math import cos, sin, pi, tau

from undercroft import at
from quay import sphere


def sill(room, side):
    # Clear strip between iron bars and the bevel of the interior return.
    # All window pieces face back into the room and stay within +/- 91 mm.
    return at(room.g, side*(room.w+1.23)*.5, -4.33, 1.235, pi)


def disc(g, mat, x, y, z, radius, height, sides=10):
    g.turn(mat, x, y, [(radius,z),(radius,z+height)], sides)


def length(g, mat, points, radius=.006):
    for a,b in zip(points,points[1:]):
        g.beam(mat,a,b,radius,6)


def fruit(g,x,y,z,mat='Lime',pear=False):
    neck=.129 if pear else .085
    g.turn(mat,x,y,[(.024,z),(.048,z+.017),(.054,z+.046),
                    (.046,z+.071),(.022 if pear else .032,z+neck)],10)
    g.beam('Wood',(x,y,z+neck),(x+.009,y,z+neck+.031),.004,5)
    g.box('Green',x+.026,y,z+neck+.019,.048,.021,.005,.27)


def spool(g,x,y,z,mat):
    disc(g,'Wood',x,y,z,.056,.015)
    disc(g,mat,x,y,z+.015,.045,.119)
    for j in range(5):
        g.band('Salt',x,y,.047,z+.022+j*.023,.004,.003,9)
    disc(g,'Wood',x,y,z+.134,.056,.014)
    disc(g,'Black',x,y,z+.148,.016,.002)


def high(room):
    g=room.g
    if room.k==0:
        # A mended rabbit against the coverlet of the first right-hand cot.
        # Blanket top .734 + .129/2. The other bed has the paper boat.
        with at(g,room.w-1.54,-2.46,.7985,-.57):
            g.turn('Canvas',0,0,[(.075,0),(.117,.079),(.107,.175),(.063,.229)],12)
            sphere(g,'Marble',0,-.072,.118,.071,1.22,9)
            sphere(g,'Canvas',0,-.012,.288,.109,.95,12)
            sphere(g,'Salt',0,-.092,.255,.052,.67)
            sphere(g,'Wine',0,-.136,.278,.015,.86)
            for s in (-1,1):
                sphere(g,'Canvas',s*.072,-.115,.055*.85*sin(1.179),.055,.85)
                g.beam('Canvas',(s*.077,0,.189),(s*.129,-.06,.104),.041)
                sphere(g,'Marble',s*.129,-.06,.104,.043)
                g.beam('Canvas',(s*.041,0,.338),(s*.086,0,.525),.031)
                sphere(g,'Canvas',s*.086,0,.525,.032)
                g.beam('Wine',(s*.043,-.03,.363),(s*.081,-.03,.506),.012)
            sphere(g,'Black',.041,-.107,.309,.015)
            for s in (-1,1):
                g.beam('Ash',(-.054,-.111,.309-s*.013),(-.028,-.111,.309+s*.013),.004)
            g.band('Roof',0,0,.094,.202,.024,.026,12)
            g.box('Roof',.058,-.102,.157,.04,.014,.136,.15)
        return
    if room.k==1:
        # An apothecary's press. Mint leaves drying between different
        # thicknesses of paper, plus yesterday's narrow corked tinctures.
        with sill(room,-1):
            for j in range(2):
                g.box('Wood',-.18,0,.026+j*.165,.55,.171,.052,0,.007)
            for j in range(5):
                g.box('Ivory' if j%2 else 'Marble',-.18,0,.064+j*.022,.368,.142,.021)
                for k in range(3):
                    g.box('Green' if k%2 else 'Lime',-.304+.123*k,-.073,.073+j*.022,
                          .065,.031,.005,.09*sin(j+k))
            for x in (-.407,.047):
                disc(g,'Brass',x,0,.052,.015,.254,8)
                for j in range(5):
                    disc(g,'Bronze',x,0,.22+.014*j,.021,.006,8)
                g.box('Wood',x,0,.298,.117,.031,.022,.27)
            for j,m in enumerate(('Jade','Green','Cobalt')):
                x=.207+.117*j
                h=.148+.027*j
                g.turn(m,x,0,[(.047,0),(.044,h),(.023,h+.032),(.023,h+.067)],9)
                disc(g,'Ivory',x,0,.045,.047,.055)
                disc(g,'Wood',x,0,h+.067,.019,.023,7)
        return
    # The undertaker keeps a pair of miniature silhouettes. One still has
    # its mourning ribbon. Each portrait has a little brass easel.
    with sill(room,1):
        for s in (-1,1):
            x=s*.19
            g.box('Wood',x,0,.021,.25,.151,.042,0,.008)
            g.box('Brass',x,0,.089,.059,.049,.094)
            with at(g,x,0,.257,0,True):
                disc(g,'Wood',0,0,-.021,.157,.042,20)
                disc(g,'Ivory',0,0,.021,.146,.007,20)
                g.band('Brass',0,0,.15,.023,.013,.02,20)
                disc(g,'Black',s*.008,.028,.028,.067,.011,12)
                g.box('Black',s*.017,-.028,.036,.059,.075,.013)
                g.box('Black',-s*.053,.02,.033,.039,.022,.012,.42*s)
                sphere(g,'Black',s*.005,-.084,.033,.079,.12,9)
                if s==1:
                    for sign in (-1,1):
                        g.box('Wine',sign*.026,-.147,.052,.042,.14,.011,.29*sign)
                    sphere(g,'Velvet',0,-.092,.062,.032,.49)
                else:
                    disc(g,'Black',-.053,.069,.028,.035,.013,9)


def gardens(room):
    g=room.g
    if room.k==0:
        # The seed loan includes a germination test. Ten plugs, one bare.
        with sill(room,1):
            g.box('Wood',0,0,.058,1.079,.176,.116,0,.009)
            g.box('Ash',0,0,.117,1.03,.153,.012)
            for j in range(10):
                x=.102*(j-4.5)
                disc(g,'Black',x,0,.123,.043,.012,7)
                if j==4:
                    sphere(g,'Ivory',x,0,.141,.021,.45,7)
                    continue
                h=.204+.069*cos(j*2.4)
                g.beam('Green',(x,0,.134),(x,0,h),.006,5)
                for s in (-1,1):
                    leaf=(x+.038*s,.017*s,h+.027)
                    g.beam('Lime' if j%3 else 'Green',(x,0,h),leaf,.013,6)
                    sphere(g,'Lime',*leaf,.016,.68,6)
                g.box('Marble',x,-.089,.066,.062,.007,.044)
                g.box('Cobalt' if j%3 else 'Wine',x,-.095,.066,.029,.005,.012)
        return
    if room.k==1:
        # Graft binding, trimmings and yesterday's fruit, on the level
        # .89 m soil surface. Leave the roots and the hanging slips clear.
        with at(g,0,room.n-1.42,.89):
            spool(g,-.38,-.557,0,'Wine')
            length(g,'Wine',[(-.38,-.6,.042),(-.29,-.676,.008),(-.14,-.622,.006),(-.061,-.69,.006)])
            for j in range(4):
                x=.09*j-.11
                g.beam('Wood',(x,-.56,.013),(x+.069,-.75,.013),.013,6)
                g.beam('Green',(x+.04,-.68,.013),(x+.064,-.643,.039),.009,5)
            for j in range(3):
                fruit(g,.32+.12*j,-.574+.04*j,0,'Red' if j else 'Canvas')
        return
    # The last six little pies are cooling on the stone sill. Two kinds
    # of fruit are distinguished by the slits in the crust.
    with sill(room,1):
        g.box('Iron',0,0,.01,1.09,.18,.02,0,.005)
        for j in range(6):
            x=.174*(j-2.5)
            g.turn('Canvas',x,0,[(.05,.02),(.076,.076),(.079,.094),(.051,.107)],10)
            g.band('Salt',x,0,.08,.085,.012,.018,12)
            for k in range(2+j%2):
                g.box('Wine' if j%2 else 'Green',x+.023*(k-.5-.5*(j%2)),0,.108,.009,.05,.004,-.38)


def brassworks(room):
    g=room.g
    if room.k==0:
        # Tovan's tuned forks, paired on oak resonance boxes. Fit between
        # the bell frame and the proof moulds on the .381 m dais.
        for s in (-1,1):
            with at(g,s*1.295,room.n-1.89,.381):
                g.box('Wood',0,0,.074,.37,.43,.148,0,.013)
                g.box('Black',0,-.216,.069,.278,.006,.091)
                for j in (-1,1):
                    x=j*.085
                    h=.473+.059*s+.045*j
                    disc(g,'Brass',x,0,.148,.029,.128)
                    g.box('Iron',x,0,.284,.104,.033,.038)
                    for a in (-1,1):
                        g.box('Iron',x+a*.04,0,(h+.284)/2,.024,.031,h-.284)
                        g.box('Gold',x+a*.04,0,h-.049,.027,.033,.015)
        return
    if room.k==1:
        # A game of nine on a crate lid. One apprentice is a move from
        # winning, two pieces left in the shallow tray at the side.
        with at(g,2.64,-2.94,1.288,-.03):
            g.box('Wood',0,0,.019,.608,.531,.038,0,.009)
            for j in range(3):
                for k in range(3):
                    x,y=.154*j-.213,.154*(k-1)
                    g.box('Marble' if (k+j)%2 else 'Ash',x,y,.042,.148,.148,.011)
                    if (j,k)==(1,2): continue
                    mat='Red' if (j,k) in ((0,0),(0,2),(1,1),(2,1)) else 'Jade'
                    disc(g,mat,x,y,.048,.049,.026)
                    g.band('Gold',x,y,.037,.074,.008,.004,10)
            for s in (-1,1):
                disc(g,'Jade' if s==1 else 'Red',.234,s*.093,.038,.049,.037)
        return
    # Bero's test for the missing minute. The shadow vane sits between
    # six brass hour studs and a stub of smoky candle on a spill plate.
    with sill(room,-1):
        g.box('Slate',-.118,0,.023,.646,.169,.046,0,.011)
        for j in range(6):
            x=-.118+(j-2.5)*.099
            g.box('Gold',x,.033,.05,.012,.056,.008,.12*(j-2.5))
            disc(g,'Brass',x,-.049,.046,.017,.009,7)
        for s in (-1,1):
            g.quad('Bronze',(-.171,.009*s,.046),(.051,.009*s,.046),(-.171,.009*s,.267))
        g.box('Brass',-.168,0,.156,.018,.02,.22)
        for x,h in ((.333,.19),(.524,.094)):
            disc(g,'Brass',x,0,0,.079,.016)
            disc(g,'Ivory',x,0,.016,.044,h)
            disc(g,'Black',x,0,.016+h,.005,.023,6)
            for j in range(3):
                sphere(g,'Ivory',x+.029*cos(j*1.2),-.034,.015,.022,.52)


def cloth(room):
    g=room.g
    if room.k==0:
        # Small colour tests float on the still side of each stirring pole.
        for j in range(4):
            with at(g,-room.w+1.42,1.89*j-2.81,1.139,.21*j):
                g.box('Canvas',-.373,.084,.008,.295,.371,.016,.117)
                for k in range(5):
                    g.box(('Wine','Jade','Roof','Red')[j],-.372,.084+.066*(k-2),.018,.238,.044,.009,.117)
                for s in (-1,1):
                    g.box('Ivory',-.373+s*.084,.082,.026,.014,.298,.009)
                # A stick and two loops of floating, dyed yarn.
                g.beam('Wood',(-.173,.408,.023),(.312,.333,.023),.022)
                for k in range(2):
                    g.band('Ivory',.11*k-.071,.529,.046,0,.011,.013,13)
        return
    if room.k==1:
        # Three pupils. One leaves an apple, one a half-eaten core,
        # the third has already sharpened every crayon in the tin.
        for j in range(3):
            with at(g,(j-1)*1.88-.603,2.564,.9675):
                if j==0:
                    fruit(g,0,0,0,'Red')
                    fruit(g,.014,.145,0,'Lime')
                elif j==1:
                    g.turn('Ivory',0,0,[(.029,0),(.039,.016),(.016,.038),(.018,.067),(.033,.09)],9)
                    disc(g,'Wine',0,0,.09,.034,.009)
                    disc(g,'Wood',0,0,.099,.004,.028,6)
                else:
                    for k in range(7):
                        g.box(('Green','Wine','Roof')[k%3],.018*cos(k*2),.042*k-.13,.005,
                              .099,.016,.01,.034*sin(k))
                        g.box('Canvas',.018*cos(k*2)+.054,.042*k-.13,.005,.01,.012,.01)
        return
    # Ossa's sorting system. The board rests across two adjacent wash
    # bars. A palm and five fingertips mark each of the dried silt cakes.
    with at(g,room.w-1.59,-1.84+.885*.5,.92):
        g.box('Wood',0,0,.021,.707,1.044,.042,0,.012)
        for s in (-1,1):
            x=.158*s
            g.box('Lichen',x,.084,.08,.269,.392,.076,0,.017)
            sphere(g,'Ash',x,.064,.119,.068,.083,11)
            for j in range(5):
                g.box('Ash',x+s*.037*(j-2),.157+.043*sin(j*.919),.12,
                      .022,.079 if j else .043,.005,.09*s*(2-j))
            g.box('Ivory',x,-.318,.073,.181,.128,.062,0,.015)
            g.box('Roof',x,-.318,.109,.029,.126,.011)


def pilots(room):
    g=room.g
    if room.k==0:
        # Unfinished sail. A tension weight and a knotted run of rigging
        # thread sit on the wide feet of Hessa's old loom.
        for s in (-1,1):
            with at(g,s*1.79,room.n-1.18,.327):
                spool(g,-.056,-.346,0,'Wine' if s<0 else 'Roof')
                for j in range(3):
                    g.band('Canvas',.04,-.493,.072,.018*j,.021,.018,13)
                length(g,'Canvas',[(.044,-.425,.042),(-.11,-.49,.012),(-.114,-.316,.006),(-.112,-.338,.047)])
                disc(g,'Bronze',.078,-.32,0,.065,.052)
                sphere(g,'Brass',.078,-.32,.073,.041)
        return
    if room.k==1:
        # Return tokens are sorted by feel. The relief on each new ticket
        # has one short leg, tiny enough to fit in the palm of a hand.
        with sill(room,1):
            g.box('Ash',0,0,.034,1.053,.17,.068,0,.009)
            for j in range(6):
                x=.163*(j-2.5)
                h=.037+.017*(j%4)
                disc(g,'Bronze',x,0,.068,.069,h)
                disc(g,'Gold',x,0,.068+h,.067,.006)
                g.box('Ash',x,0,.079+h,.075,.029,.01)
                for s in (-1,1):
                    g.box('Ash',x+.023*s,.022,.079+h,.012,.038,.01)
                g.box('Ash',x-.032,-.023,.079+h,.021,.044,.01,-.15)
                g.box('Ash',x+.016,-.02,.079+h,.012,.03,.01)
        return
    # Ferrymen's dice. A stack of coins pushed towards the empty seat,
    # while the two other supper tables have different throws.
    for j in range(3):
        with at(g,-room.w+1.47,-2.69+2.154*j,.916):
            for k in range(2):
                with at(g,-.34+k*.124,-.266-.087*k,0,.21+j+k*.53):
                    g.box('Ivory',0,0,.041,.082,.082,.082,0,.008)
                    value=1+j*2+k
                    for a in range(value):
                        x,y=[[(0,0)],[(-1,-1),(1,1)],[(-1,-1),(0,0),(1,1)],
                             [(-1,-1),(-1,1),(1,-1),(1,1)],
                             [(-1,-1),(-1,1),(1,-1),(1,1),(0,0)],
                             [(-1,-1),(-1,0),(-1,1),(1,-1),(1,0),(1,1)]][value-1][a]
                        disc(g,'Black',.023*x,.023*y,.082,.007,.003,7)
                    g.box('Black',0,-.041,.041,.014,.003,.014)
            for k in range(3):
                for level in range(1+(k+j)%4):
                    disc(g,'Bronze' if j%2 else 'Gold',.254+k*.104,-.334+.01*sin(k),
                         level*.011,.042,.011,10)


def civic(room):
    g=room.g
    if room.k==0:
        # Three different seals for the petitions awaiting judgment.
        for j in range(3):
            with at(g,(j-1)*1.57+.603,room.n-1.23-.337,.9675):
                g.box('Wood',0,0,.038,.393,.265,.076,0,.007)
                g.box(('Wine','Cobalt','Green')[j],-.081,0,.08,.154,.16,.013)
                disc(g,'Brass',.092,0,.076,.058,.032,5+j)
                g.turn('Ash',.092,0,[(.033,.108),(.021,.158),(.044,.209),(.032,.231)],9)
                disc(g,'Gold',.092,0,.231,.023,.007,6)
        return
    if room.k==1:
        # Osric remembers the pear Hessa bought after the deductions
        # balanced. This one is unwrapped at the back of the slate top.
        with at(g,room.dx+1.128,room.dy+.261,1.09):
            g.box('Ivory',0,0,.005,.628,.186,.01,-.033)
            for j in range(3):
                fruit(g,.146*(j-1),.011*cos(j),.01,'Lime' if j!=1 else 'Canvas',True)
            g.band('Wine',.241,0,.047,.01,.011,.013,12)
        return
    # A pair of paper flowers folded between petitions. Keep the velvet
    # books and the notes on alternate pews unobstructed.
    for s in (-1,1):
        for j in (0,2):
            with at(g,s*(room.w-1.733)-.419,j*1.54-2.91+.054,.542,.063*s):
                g.box('Roof',0,0,.009,.639,.274,.018,0,.005)
                for k in (-1,1):
                    g.beam('Green',(-.254,.012*k,.029),(.12,.069*k,.031),.009)
                    x=.166+.032*k
                    y=.067*k
                    for p in range(6):
                        angle=tau*p/6
                        sphere(g,'Ivory' if s*k>0 else 'Wine',x+.039*cos(angle),
                               y+.039*sin(angle),.036,.027,.69,6)
                    sphere(g,'Gold',x,y,.039,.027,.83)
                g.box('Canvas',-.127,0,.049,.038,.156,.017,.12)


def add(room):
    (high,gardens,brassworks,cloth,pilots,civic)[room.d](room)
