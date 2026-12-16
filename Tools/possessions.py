"""Objects left by the people in the ward records.

Work entirely on existing wall faces, tables, display racks and bed frames.
All coordinates in metres. The address index matches Content/Story/wards.
"""
from math import cos, sin, pi, tau
from undercroft import at, tube
from quay import sphere


def peg(g,x,z):
    tube(g,'Brass',[(x,0,z),(x,-.089,z-.045),(x,-.119,z-.008)],.014,6)
    sphere(g,'Gold',x,-.119,z,.019)


def rail(g,z,count):
    g.box('Wood',0,-.016,z,1.52,.05,.127,0,.011)
    for s in (-1,1):
        g.box('Bronze',s*.714,-.046,z,.045,.019,.14)
    for j in range(count):
        peg(g,1.16*(j/(count-1)-.5),z)


def ledge(g,z):
    g.box('Wood',0,-.109,z-.032,1.53,.221,.064,0,.012)
    g.box('Brass',0,-.218,z-.02,1.51,.011,.018)
    for s in (-1,1):
        g.beam('Bronze',(s*.588,-.014,z-.224),(s*.588,-.182,z-.047),.022,5)


def memo(g,x,y,z,a=0,seal='Wine'):
    """A posted receipt with a loose lower edge and distinct wax seals."""
    with at(g,x,y,z,0,True):
        g.box('Ivory',0,0,0,.221,.312,.009,a)
        with at(g,yaw=a):
            for j in range(5):
                w=.126+.049*sin(j*1.45)
                g.box('Ash',-.082+w*.5,.095-.028*j,.006,w,.007,.005)
            g.turn(seal,.052,-.092,[(.034,.005),(.029,.02)],9)
            g.band('Gold',.052,-.092,.019,.019,.006,.003,8)
            g.turn('Brass',0,.14,[(.012,-.048),(.014,.021)],7)


def bottles(g,z,count,tints):
    for j in range(count):
        x=1.24*(j/(count-1)-.5)
        h=.202+.059*cos(4.1*j+z)
        g.turn(tints[j%len(tints)],x,-.112,[(.063,z),(.074,z+.023),(.074,z+h),
               (.035,z+h+.036),(.035,z+h+.078),(.045,z+h+.083),(.045,z+h+.101)],9)
        g.turn('Wood',x,-.112,[(.031,z+h+.101),(.033,z+h+.133)],7)
        g.turn('Ivory',x,-.112,[(.076,z+.056),(.076,z+.128)],9)
        g.box('Cobalt',x,-.19,z+.091,.053,.011,.018)


def shirt(g,x,y,z,r,mat):
    """Suspended by two pins, with gathered sleeves and a flowered pocket."""
    with at(g,x,y,z):
        for s in (-1,1):
            g.box('Wood',s*.176*r,0,.01,.033,.078,.136,.02*s)
            g.beam(mat,(s*.177*r,0,-.066*r),(s*.36*r,0,-.326*r),.093*r,7)
            g.beam('Marble',(s*.341*r,0,-.303*r),(s*.373*r,0,-.352*r),.096*r,7)
            g.beam('Marble',(s*.122*r,-.062*r,-.018*r),(0,-.077*r,-.143*r),.023*r,5)
        p=g.points([(w*r*cos(k*pi/6),.073*r*sin(k*pi/6),-h*r)
                    for w,h in ((.237,.621),(.205,.316),(.245,.061),(.164,.004)) for k in range(12)])
        for row in range(3):
            g.strip(mat,p+row*12,12)
        g.face(mat,*range(p+36,p+48))
        g.box('Cobalt',.093*r,-.073*r,-.251*r,.14*r,.02,.147*r)
        for k in range(5):
            a=k*tau/5
            sphere(g,'Ivory',r*(.093+.032*cos(a)),-.087*r,r*(-.25+.032*sin(a)),.019*r,1,5)
        sphere(g,'Wood',.093*r,-.087*r,-.25*r,.022*r,1,6)


def boat(g,x,y,z,angle=0):
    with at(g,x,y,z,angle):
        for s in (-1,1):
            g.quad('Ivory' if s==1 else 'Marble',(-.147,s*.045,0),(.147,s*.045,0),
                   (.239,s*.095,.107),(-.239,s*.095,.107))
            g.quad('Salt',(s*.147,-.045,0),(s*.147,.045,0),(s*.239,.095,.107),(s*.239,-.095,.107))
            g.quad('Ivory',(0,-.079,.068),(0,.079,.068),(s*.017,0,.226))
            g.beam('Cobalt',(-.234,s*.095,.105),(.234,s*.095,.105),.007,5)


def sunset(g):
    # Della's paper collage with movable chimneys and a sweet-wrapper sun.
    g.box('Ivory',0,-.016,.0,1.46,.041,.938)
    g.box('Porphyry',0,-.043,.018,1.38,.022,.821)
    with at(g,.212,-.056,.113,0,True):
        g.turn('Gold',0,0,[(.211,0),(.21,.022)],23)
        for k in range(11):
            a=tau*k/11
            g.box('Canvas',.261*cos(a),.261*sin(a),.01,.072,.016,.012,a)
    for k in range(10):
        h=.106+.153*(.5+.5*cos(k*1.87))
        x=(k-4.5)*.135
        g.box('Cobalt',x,-.086,-.372+h/2,.136,.018,h)
        g.box('Roof',x,-.089,-.373+h,.098,.019,.098,0)
        if k%3==0:
            g.box('Black',x+.03,-.099,-.34+h,.041,.024,.228)
        for s in (-1,1):
            g.box('Canvas',x+s*.03,-.105,-.329+h,.024,.013,.038)
    for s in (-1,1):
        sphere(g,'Brass',s*.668,-.044,.423,.029)


def hand_tools(g,dyer=False):
    rail(g,.447,5)
    for j in range(5):
        x=(j-2)*.29
        z=-.15+.107*sin(j*1.41)
        g.beam('Wood',(x,-.083,.447),(x,-.083,z),.029,7)
        g.beam('Brass',(x,-.083,z+.088),(x,-.083,z+.143),.034,7)
        if dyer:
            g.turn(('Wine','Roof','Green')[j%3],x,-.083,[(.069,z-.092),(.056,z+.086)],8)
            for h in (-.117,.084):
                g.turn('Bronze',x,-.083,[(.078,z+h),(.078,z+h+.028)],8)
        elif j%2:
            for s in (-1,1):
                g.box('Iron',x+s*.049,-.083,z-.114,.029,.047,.244)
            g.box('Iron',x,-.083,z,.142,.062,.052)
        else:
            g.box('Bronze' if j else 'Iron',x,-.083,z,.218,.121,.128,0,.014)


def supper(g,x,y,z):
    g.turn('Ivory',x,y,[(.083,z),(.158,z+.093),(.148,z+.111),(.096,z+.051)],12)
    g.turn('Porphyry',x,y,[(.114,z+.067),(.131,z+.089)],12)
    for j in range(6):
        sphere(g,('Canvas','Green','Salt')[j%3],x+.074*cos(j),y+.078*sin(j),z+.09,.029,.42,6)
    g.beam('Bronze',(x+.096,y+.023,z+.088),(x+.273,y+.12,z+.203),.013,6)
    sphere(g,'Bronze',x+.082,y+.02,z+.096,.041,.35)

def flower(g,x,y,z,r,mat):
    for k in range(7):
        a=k*tau/7
        sphere(g,mat,x+.69*r*cos(a),y+.69*r*sin(a),z,.416*r,.42,5)
    sphere(g,'Gold',x,y,z+.015,.397*r,.52,6)


def blue(g,x,y,z,r):
    with at(g,x,y,z,0,True):
        g.band('Jade',0,0,r,0,.011,.006,14)


def ward(room):
    g,i=room.g,room.i
    if i==0:
        with at(g,0,0,.381):
            sunset(g)
        return
    if i==1:
        for h,count in ((-.45,7),(.01,6)):
            ledge(g,h)
            bottles(g,h,count,('Cobalt','Jade','Bronze','Green'))
        rail(g,.868,6)
        for j in range(6):
            x=(j-2.5)*.232
            g.beam('Wood',(x,-.088,.866),(x,-.083,.713),.01,5)
            g.turn('Ivory',x,-.083,[(.014,.419),(.081,.568),(.067,.671),(.023,.718),(.07,.775)],7)
            g.turn('Roof',x,-.083,[(.034,.697),(.033,.727)],7)
            for k in range(4):
                a=tau*k/4
                g.beam('Green' if k%2 else 'Lime',(x,-.081,.52),
                       (x+.074*cos(a),-.079+.063*sin(a),.407+.04*cos(k)),.019,5)
        return
    # The adult's chalkboard has been used for a lesson. One of four
    # named passengers has reached the bank, and so their box is empty.
    g.box('Wood',0,-.031,.047,1.49,.079,1.05,0,.016)
    g.box('Slate',0,-.076,.047,1.392,.025,.949)
    for k in range(4):
        z=.397-.21*k
        for sign in (-1,1):
            g.box('Marble',-.494+sign*.081,-.095,z,.008,.009,.163)
            g.box('Marble',-.494,-.095,z+sign*.081,.164,.009,.008)
        if k==2:
            blue(g,-.494,-.103,z,.053)
            memo(g,.391,-.097,z+.035,-.134)
        else:
            for j in range(2):
                g.box('Ivory',-.067+j*.19,-.095,z,.142,.012,.015)
            for sign in (-1,1):
                g.beam('Ivory',(-.546,-.096,z-.055*sign),(-.437,-.096,z+.05*sign),.009,5)
    ledge(g,-.463)
    for j in range(4):
        g.box('Ivory' if j else 'Jade',-.434+j*.165,-.171,-.45,.115,.022,.026,.297*sin(j*3))
    g.box('Wood',.394,-.112,-.421,.224,.104,.084)
    g.box('Ash',.394,-.112,-.442,.234,.113,.047)


def garden(room):
    g,i=room.g,room.i
    if i==3:
        # Eleven named specimens, and a twelfth empty space for the boy.
        for row in range(3):
            z=.349-row*.352
            ledge(g,z-.113)
            for j in range(4):
                x=(j-1.5)*.367
                g.box('Ash',x,-.092,z,.343,.177,.228)
                g.box('Wood',x,-.182,z,.32,.013,.21)
                if j+row*4==11:
                    continue
                g.box('Marble',x,-.194,z-.052,.217,.013,.06)
                g.box('Ash',x,-.204,z-.054,.094+.051*sin(x+row*3),.007,.011)
                with at(g,x,-.201,z+.044,0,True):
                    for p in range(3):
                        sphere(g,('Wine','Cypress','Canvas','Ivory','Bronze','Black')[(j+row*2)%6],
                               (p-1)*.082,.013*sin(p+j),0,.035,.67,7)
        for k in (-1,0,1):
            memo(g,k*.283,-.029,.746,.178*cos(k+1),'Green')
        return
    if i==4:
        # An improvised map between the landing and three tree nurseries.
        g.box('Wood',0,-.033,0,1.51,.079,1.152,0,.019)
        g.box('Marble',0,-.082,0,1.394,.031,1.051)
        for s in (-1,1):
            tube(g,'Roof',[(-.646,-.119,-.23+s*.047),(-.387,-.119,-.19+s*.047),
                 (.057,-.119,-.305+s*.047),(.61,-.119,-.102+s*.047)],.028,6)
        for j in range(3):
            x=(j-1)*.438
            g.box('Wood',x,-.123,.209,.233,.036,.155)
            for s in (-1,1):
                g.beam('Porphyry',(x+.143*s,-.14,.272),(x,-.14,.366),.024,6)
            g.beam('Wine',(-.27,-.139,-.239),(x,-.136,.135),.011,5)
            sphere(g,'Gold',x,-.16,.136,.025)
        sphere(g,'Red',-.27,-.148,-.239,.042)
        blue(g,-.27,-.153,-.239,.074)
        for j in range(3):
            memo(g,(j-1)*.362,-.023,.783,-.129*sin(j))
        return
    # A row of place settings. A bowl of stew waits under the warm light.
    rail(g,.649,5)
    for j in range(5):
        x=(j-2)*.29
        z=.068+.109*sin(j*3.7)
        g.beam('Bronze',(x,-.079,.642),(x,-.083,z),.019,6)
        with at(g,x,-.089,z,0,True):
            r=.13 if j%2 else .084
            g.turn('Bronze' if j%2 else 'Wood',0,0,[(.76*r,-.044),(r,.017),(.93*r,.029),(.69*r,-.024)],13)
            if j%2:
                g.band('Gold',0,0,r,.022,.012,.008,13)
    ledge(g,-.338)
    for j in range(5):
        x=(j-2)*.28
        g.turn('Ivory' if j%2 else 'Jade',x,-.11,[(.064,-.338),(.095,-.175),(.084,-.164),(.073,-.258)],9)
        with at(g,x+.08,-.108,-.246,0,True):
            g.band('Bronze',0,0,.05,0,.014,.017,11)


def clockwork(room):
    g,i=room.g,room.i
    if i==6:
        hand_tools(g)
        # Test chimes in descending order of pitch, each with its own ringer.
        g.box('Wood',0,-.058,.983,1.492,.137,.094)
        for j in range(6):
            x=(j-2.5)*.237
            z=.736-.025*j
            g.beam('Bronze',(x,-.11,.969),(x,-.11,z),.015,6)
            r=.058+j*.011
            g.turn('Brass',x,-.11,[(r,z),(r*.88,z+.041),(.041,z+.113),(.016,z+.157)],11)
            sphere(g,'Iron',x,-.11,z-.017,.031)
        return
    if i==7:
        # Nine moths in three flights, one copper seal earned.
        g.box('Cobalt',0,-.025,.046,1.48,.071,1.22,0,.014)
        for row,count in enumerate((2,3,4)):
            for j in range(count):
                x,z=(j-(count-1)*.5)*(.457 if count<4 else .352),.412-row*.36
                with at(g,x,-.104,z,0,True):
                    for s in (-1,1):
                        g.box('Brass' if row else 'Bronze',s*.082,.014,0,.129,.164,.038,-s*.53,.015)
                        g.beam('Gold',(0,.081,0),(.061*s,.135,0),.008,4)
                        g.box('Gold',s*.069,-.067,.012,.089,.073,.032,s*.22,.008)
                        g.band('Roof',s*.096,.042,.032,.027,.015,.009,8)
                    g.box('Iron',0,.018,.009,.047,.225,.073,0,.018)
        memo(g,-.371,-.13,.864,.094,'Bronze')
        memo(g,-.079,-.139,.829,-.11,'Bronze')
        with at(g,.351,-.067,.845,0,True):
            g.turn('Bronze',0,0,[(.17,-.07),(.162,.029),(.123,.075)],12)
            g.band('Gold',0,0,.126,.075,.015,.013,14)
        return
    # The inspector's paired counters stop one fare apart.
    for row in range(2):
        z=.283-row*.498
        g.box('Wood',0,-.034,z,1.45,.079,.389,0,.021)
        g.box('Black',0,-.072,z,1.372,.026,.315)
        g.beam('Brass',(-.716,-.116,z),(.716,-.116,z),.019,6)
        for j in range(8):
            x=-.528+j*.13 if j<8-row else .537
            with at(g,x,-.116,z,pi/2,True):
                g.turn('Jade' if not row else 'Brass',0,0,[(.078,-.051),(.1,-.03),(.1,.03),(.078,.051)],10)
    for j in (-1,0,1):
        memo(g,j*.307,-.018,.771,.135*sin(j+1),'Cobalt')

def cloth(room):
    g,i=room.g,room.i
    if i==9:
        # Pairs of practice cuffs, the outer face of each deliberately blank.
        hand_tools(g,True)
        for j in range(3):
            x=(j-1)*.456
            g.box('Canvas',x,-.03,.802,.372,.062,.362,0,.013)
            g.box('Ivory',x,-.069,.807,.325,.025,.283)
            blue(g,x-.075,-.086,.813,.053)
            for k in range(8):
                g.box('Wine',x+.007,-.083,.703+.027*k,.021,.007,.015)
            sphere(g,'Bronze',x,-.093,.923,.018)
        return
    if i==10:
        # Six examples of a pupil practicing the same initial.
        rail(g,.812,6)
        for j in range(6):
            x=(j-2.5)*.232
            h=.536+.084*sin(4*j)
            g.beam('Canvas',(x,-.082,.81),(x,-.08,h+.122),.009,5)
            g.box('Ivory',x,-.081,h,.21,.012,.242)
            g.beam('Cobalt',(x-.045,-.096,h-.066),(x-.039+.017*sin(2*j),-.096,h+.075),.01,5)
            for k in range(2):
                g.beam('Cobalt',(x-.035,-.096,h+.073-.066*k),(x+.046+.011*cos(j),-.096,h+.052-.039*k),.008,5)
            g.beam('Cobalt',(x+.046+.011*cos(j),-.096,h+.052),(x+.046+.011*cos(j),-.096,h+.013),.009,5)
        ledge(g,-.414)
        for k in range(16):
            x=(k-7.5)*.082
            h=.417+.155*cos(k*1.619)
            g.box(('Roof','Black','Wine','Wood')[k%4],x,-.095,-.414+h/2,.078,.176,h)
            for z in (-.383,-.282):
                g.box('Brass',x,-.189,z,.077,.015,.012)
        return
    # The first two shirts from Hessa's bill. The ten others dry on the
    # existing line, each visibly larger than the last.
    g.beam('Wood',(-.723,-.086,.663),(.723,-.086,.663),.033,7)
    for s in (-1,1):
        g.beam('Brass',(.681*s,0,.663),(.681*s,-.094,.663),.031,6)
        shirt(g,.357*s,-.089,.663,.62+.047*s,'Ivory' if s<0 else 'Marble')
    ledge(g,-.379)
    for j in range(3):
        x=(j-1)*.498
        for k in range(j+2):
            g.box('Ivory' if k%2 else 'Roof',x,-.123,-.34+k*.076,.427,.196,.075,0,.022)


def horse(g,x,y,z):
    with at(g,x,y,z):
        g.box('Brass',0,-.058,0,.314,.071,.125,0,.02)
        g.beam('Gold',(.091,-.057,.012),(.126,-.057,.167),.053,6)
        g.box('Gold',.156,-.059,.148,.149,.074,.074,0,.012)
        g.beam('Brass',(-.142,-.057,.039),(-.201,-.057,-.073),.02,6)
        for u in (-.116,-.051,.117):
            g.beam('Bronze',(u,-.056,-.031),(u+.031,-.057,-.181),.019,5)
            g.box('Gold',u+.041,-.056,-.185,.06,.045,.036)


def pilots(room):
    g,i=room.g,room.i
    if i==12:
        # A child's height marks on the landing post with a tiny roof over
        # the lowest zero. Two stitched ferry samplers hang beside it.
        g.box('Wood',-.527,-.032,.255,.267,.061,1.391)
        for j in range(8):
            z=-.346+j*.159
            g.box('Ivory',-.497,-.073,z,.163,.021,.012)
            blue(g,-.542,-.069,z+.056,.036)
        for s in (-1,1):
            g.beam('Ivory',(-.542,-.085,-.213),(-.542+s*.071,-.085,-.257),.009,5)
        for j in range(2):
            z=.051+j*.59
            g.box('Roof' if j else 'Cobalt',.192,-.027,z,.938,.057,.48)
            for k in range(5):
                g.box('Brass',.192,-.058,z-.183+.033*k,.867,.017,.008)
            for s in (-1,1):
                g.quad('Ivory',(.163,-.073,z+.01),(.163+s*.119,-.073,z+.01),(.163,-.073,z+.19))
            g.quad('Canvas',(-.066,-.074,z+.008),(.364,-.074,z+.008),(.288,-.074,z-.071),(-.016,-.074,z-.071))
        return
    if i==13:
        g.box('Cobalt',0,-.029,.18,1.506,.059,1.16)
        for k in range(6):
            x=(k%3-1)*.458
            z=.467-(k//3)*.52
            peg(g,x,z+.159)
            horse(g,x,-.012,z)
            g.box('Ivory',x,-.068,z-.236,.174,.026,.041)
        return
    # Each engraved boat hook has a separate fare tag.
    rail(g,.789,4)
    for j in range(4):
        x=(j-1.5)*1.16/3
        g.beam('Wood',(x,-.079,.786),(x,-.079,-.327+.012*j),.028,7)
        tube(g,'Brass',[(x,-.079,-.232),(x,-.079,-.391),(x+.064,-.079,-.457),
              (x+.13,-.079,-.39),(x+.13,-.079,-.31)],.021,6)
        g.box('Ivory',x,-.081,.27,.147,.082,.241)
        blue(g,x,-.125,.262,.052)


def civic(room):
    g,i=room.g,room.i
    if i==15:
        # A second tally for the children who could not give a name.
        g.box('Black',0,-.019,.214,1.469,.054,1.141)
        for j in range(6):
            x=(j-2.5)*.232
            g.beam('Gold',(x,-.128,-.316),(x,-.128,.732),.016,7)
            for k in range(6):
                z=-.258+.073*k+(.543 if k>(j*7%5) else 0)
                g.turn('Brass' if j%2 else 'Jade',x,-.128,[(.052,z-.033),(.079,z),(.052,z+.031)],8)
        for z in (-.331,.749):
            g.box('Wood',0,-.098,z,1.512,.196,.064)
        return
    if i==16:
        # The next batch of empty pay packets ready to go to Hessa.
        for row in range(3):
            z=.749-row*.45
            ledge(g,z-.213)
            for j in range(3):
                x=(j-1)*.478
                g.box('Wood',x,-.057,z,.461,.107,.389)
                g.box('Ivory',x,-.13,z,.387,.037,.216)
                g.quad('Marble',(x-.19,-.151,z+.106),(x+.19,-.151,z+.106),(x,-.173,z-.029))
                with at(g,x,-.175,z-.028,0,True):
                    g.turn('Wine' if j else 'Jade',0,0,[(.036,0),(.03,.015)],9)
                g.box('Bronze',x,-.166,z-.117,.478,.042,.033)
        return
    # Prayers go up in pairs. A burned-down candle under the oldest pair.
    for row in range(2):
        z=.868-row*.552
        rail(g,z,6)
        for j in range(6):
            x=(j-2.5)*.232
            h=z-.274+.046*cos(3.2*j+row)
            g.beam('Gold',(x,-.086,z),(x,-.084,h+.144),.006,5)
            memo(g,x,-.084,h,.023*sin(j),('Jade','Bronze','Wine')[j%3])
    ledge(g,-.456)
    for j in range(5):
        x=(j-2)*.282
        h=-.397+.081*(1+cos(1.37*j))
        g.turn('Bronze',x,-.108,[(.08,-.456),(.08,-.434),(.047,-.428)],9)
        g.turn('Ivory',x,-.108,[(.038,-.429),(.037,h)],9)
        if j!=2:
            g.turn('Sun',x,-.108,[(.016,h),(.023,h+.023),(.002,h+.081)],7)

def furnish(room):
    """Secondary details within the furniture footprints, facing the entrance."""
    g,i,w,n=room.g,room.i,room.w,room.n
    if i==0:
        with at(g,w-.28,-2.968,2.211,-pi/2):
            sunset(g)
        with at(g,-w+1.61,-2.46):
            g.box('Wood',.09,-.008,.821,.572,.472,.047,-.146,.009)
            boat(g,.075,-.046,.844,-.27)
            g.box('Ivory',-.09,.121,.851,.175,.076,.016,-.21)
        for s in (-1,1):
            for j in range(3):
                x,y=s*(w-2.679),(-2.46,.02,2.41)[j]
                with at(g,x,y,0,-s*pi/2):
                    memo(g,0,-.065,.926,.063*sin(j),'Jade')
                    g.beam('Bronze',(0,0,1.083),(0,-.069,1.067),.013,6)
    elif i==1:
        for s in (-1,1):
            x=s*2.042
            g.turn('Ivory',x,n-1.15,[(.109,.968),(.179,1.082),(.169,1.101),(.133,1.034)],11)
            for j in range(9):
                a=tau*j/9
                sphere(g,('Green','Ivory','Jade')[j%3],x+.087*cos(a),n-1.15+.088*sin(a),1.075,.036,.617,6)
        for j in range(4):
            memo(g,(j-1.5)*.894,n-1.474,1.289,.028*cos(j),'Cobalt')
    elif i==2:
        for x,y in ((0,n-1.37),(w-1.4,.12)):
            g.box('Velvet',x,y,1.431,1.911,.191,.021,.083)
            for j in range(5):
                a=tau*j/5
                flower(g,x+.234*cos(a),y+.163*sin(a),1.464,.079,'Ivory' if j else 'Wine')
    elif i==3:
        for s in (-1,1):
            for j in range(3):
                x=s*(2.13+j*.72)
                z=.321*2.63
                g.turn('Wood',x,-3.54,[(.174,z),(.196,z+.067)],10)
                for k in range(12):
                    a=2.397*k
                    r=.035*(k+1)**.5
                    sphere(g,('Wine','Green','Ivory','Canvas','Cypress','Bronze')[j+3*(s>0)],
                           x+r*cos(a),-3.54+r*sin(a),z+.082,.036,.72,6)
    elif i==4:
        for j in range(5):
            a=2.4*j
            # Tie to the first branch section over the planter itself.
            t=.831
            x,y=t*.74*1.47*cos(a),n-1.42+t*.55*sin(a)
            z=(1.-t)*(1.21+.11*j)+t*(2.18+.14*j-.327)
            for s in (-1,1):
                u=x+s*.122
                g.beam('Brass',(x,y,z),(u,y-.05,z-.158),.009,5)
                memo(g,u,y-.05,z-.293,.07*s,'Green' if s>0 else 'Wine')
        for j in range(4):
            g.turn('Canvas',0,n-1.42,[(.297-j*.026,1.074+.204*j),(.284-j*.026,1.144+.204*j)],10)
    elif i==5:
        for k in range(5):
            supper(g,-w+1.425,-1.613+.67*k,1.005)
        g.box('Wood',-w+1.424,1.733,1.019,.287,.592,.028)
        g.turn('Ivory',-w+1.424,1.567,[(.082,1.033),(.106,1.216),(.093,1.216),(.073,1.093)],10)
        sphere(g,'Canvas',-w+1.424,1.877,1.097,.124,.57,10)
    elif i==6:
        for s in (-1,1):
            x=s*1.73
            for j in range(9):
                g.box('Gold',x-.041,n-1.909,.583+j*.26,.211 if j%3==0 else .127,.019,.022)
            memo(g,x,n-1.914,2.943,.043*s,'Black')
        # Proof bell moulds partly filled with cooling metal.
        for j in range(5):
            x=(j-2)*.403
            g.turn('Ash',x,n-2.204,[(.178,.381),(.186,.472),(.116,.511)],9)
            g.turn('Bronze',x,n-2.204,[(.091,.51),(.058,.593),(.029,.618)],10)
    elif i==7:
        for s in (-1,1):
            with at(g,s*2.64,-3.316,.308,0,True):
                g.box('Ivory',0,0,0,.426,.347,.012,-.118*s)
                sphere(g,'Cobalt',-.04,-.047,.01,.064,.24,8)
                sphere(g,'Cobalt',.014,.033,.01,.086,.197,8)
                for j in range(5):
                    sphere(g,'Cobalt',-.069+j*.042,.108+.019*sin(j),.01,.019,.57,5)
        for j in range(3):
            x=(j-1)*.326
            g.turn('Bronze',x,n-1.23,[(.127,.968),(.134,1.021),(.115,1.047)],12)
            g.band('Gold',x,n-1.23,.113,1.043,.018,.013,10)
    elif i==8:
        for j in range(3):
            x=(j-1)*1.84
            z=1.763+j*.146
            memo(g,x-.378,n-1.445,z,.094*sin(j),'Cobalt')
            for k in range(2+j):
                g.box('Gold',x-.431+k*.047,n-1.465,z+.026,.023,.013,.092)
    elif i==9:
        # Stitch samples pinned to the dark bolts, threads below each patch.
        for j in range(8):
            x=(j-3.5)*.69
            z=1.572+.227*sin(j*1.81)
            g.box('Ivory',x,n-.612,z,.382,.028,.436)
            blue(g,x,n-.633,z,.109)
            for s in (-1,1):
                sphere(g,'Brass',x+s*.138,n-.645,z+.161,.022,1,6)
                tube(g,'Wine',[(x+s*.121,n-.635,z-.163),(x+s*.139,n-.637,z-.301),
                     (x+s*.095,n-.647,z-.384)],.008,5)
    elif i==10:
        for j in range(3):
            x=(j-1)*1.88
            g.turn('Wood',x+.568,2.789,[(.087,.968),(.087,1.173),(.071,1.178),(.067,1.023)],9)
            for k in range(5):
                a=k*tau/5
                g.beam(('Canvas','Red','Jade')[k%3],(x+.568,2.789,1.026),
                       (x+.568+.086*cos(a),2.789+.087*sin(a),1.393+.064*sin(2*k)),.014,6)
    elif i==11:
        for j in range(10):
            x=(j%5-2)*1.066
            y=(.144 if j<5 else 2.28)-.107
            g.beam('Bronze',(x,y+.109,3.51),(x,y,3.329),.014,5)
            g.beam('Wood',(x-.29,y,3.329),(x+.29,y,3.329),.017,6)
            shirt(g,x,y,3.329,.714+j*.055,'Roof' if j%2 else 'Wine')
    elif i==12:
        # A small, fitted shuttle on a low rail, with two reed bobbins.
        for j in range(3):
            x=(j-1)*.681
            g.beam('Brass',(x,n-1.186,1.407),(x,n-1.371,1.385),.033,6)
            g.box('Wood',x,n-1.382,1.411,.543,.096,.125,0,.036)
            g.box('Velvet' if j==1 else 'Roof',x,n-1.427,1.416,.327,.026,.076,0,.012)
            for k in range(7):
                g.box('Ivory',x+.033*(k-3),n-1.449,1.413,.017,.011,.069)
    elif i==13:
        for j in range(6):
            x=(j-2.5)*.72
            g.box('Marble',x,n-1.518,1.162,.136,.017,.102)
            for k in range(4):
                g.box('Cobalt',x+.021*(k-1.5),n-1.534,1.162,.011,.017,.062)
            for s in (-1,1):
                sphere(g,'Brass',x+s*.198,n-1.475,1.106,.023,1,6)
    elif i==14:
        x=-w+1.47
        for j in range(3):
            y=j*2.154-2.69
            supper(g,x,y,.952)
            for s in (-1,1):
                sphere(g,'Canvas',x+.019*s,y+.406*s,.982,.127,.55,10)
        # A small chair faces out, tucked under the edge of the street table.
        y=-2.69+.794
        for s in (-1,1):
            for t in (-1,1):
                g.box('Wood',x+.187*s,y+.12*t,.269,.056,.059,.492)
            g.box('Wood',x+.187*s,y+.119,.677,.059,.058,.695)
        g.box('Wood',x,y,.496,.471,.334,.061)
        g.box('Wine',x,y,.559,.453,.292,.073,0,.026)
        g.box('Wood',x,y+.119,.944,.422,.062,.154)
        boat(g,0,n-1.18,1.461)
    elif i==15:
        for x in (-1.57,0.,1.57):
            for k in range(4):
                u=x-.498+.071*cos(k*1.54)
                v=n-1.23+.072*sin(k*1.54)
                g.turn('Gold',u,v,[(.044,1.366),(.044,1.412+.006*k)],8)
            for j in range(3):
                g.box('Ivory',x,n-1.641,.975+j*.013,.477,.212,.012,.041*j)
            g.box('Red',x,n-1.633,1.012,.049,.219,.013,.086)
    elif i==16:
        for s in (-1,1):
            for j in range(3):
                memo(g,s*1.916,n-1.753,1.336+.384*j,.012*sin(j),'Jade' if j==2 else 'Wine')
            with at(g,s*3.14,-4.317,1.235):
                boat(g,0,0,0,.024*s)
    else:
        for s in (-1,1):
            for j in range(4):
                x=s*(w-1.733)+.592
                y=j*1.54-2.91
                g.box('Velvet',x,y,.556,.46,.32,.026,.134*s)
                g.box('Marble',x,y,.598,.439,.303,.06,.134*s)
                g.box('Velvet',x,y,.637,.46,.32,.021,.134*s)
                g.box('Gold',x,y,.652,.071,.071,.009,pi/4)


def add(room):
    """Face the open entrance bay opposite each room's privacy screen."""
    side=-room.screen if room.screen else (-1 if room.i in (0,6,13) else 1)
    if room.i in (9,14):
        side=1
    with at(room.g,side*(room.w-.28),-2.968,1.83,-side*pi/2):
        (ward,garden,clockwork,cloth,pilots,civic)[room.d](room)
    furnish(room)
