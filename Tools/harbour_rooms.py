"""The private rooms of the Six Islands.

Index = 4 * district + NW/NE/SW/SE.  Keep this order: the case system stores
proof numbers, and the player's floor key must survive future additions.
Coordinates in the room and the thresholds are in the survey's metre frame.
"""
from math import sin,cos,pi,tau
from contextlib import contextmanager
from undercroft import at,arc,gear

PLACES=[
('Fish Auction','Double weight',
 'The brass pound has a lead core and a second stamp. At low water the buyers turn it over. The fishers have started weighing their own catch against a jug of fresh water.'),
('Derrick House','Salvage ticket',
 'Recovery of one fishing boat, hull and nets, for Iven. Paid in full. On the back, in small letters, Dita has written that she spent her last copper on the fee.'),
('The Net Loft','Crew list',
 'The ledger for the old singing boat lists Rue and Iven under chorus. Both earned a full wage in herrings. Below his name, someone has drawn a little fish with its mouth open.'),
('Freight Store','Waxed manifest',
 'One dry cargo of bedding, bound for the night dormitory. The clerk struck out the address when the water came in. The bales are still here.'),
('Glass Arcade','Stall leases',
 'A porter may stretch canvas between two stalls at any hour, provided the roof is shared. The line has been folded over so often the ink is nearly gone.'),
('The Third Pear','Supper ledger',
 'A line of little pear stamps means a meal already paid for. There are five beside the name of the man who turns the induction wheel. He only eats here on Sundays.'),
('Tea & Dumplings','Night rota',
 'Dita covered three shifts for the woman who steers the tea cart. The woman came back the next night with two blankets and a folding stool.'),
('Grafts & Cuttings','Seed packet',
 'The salt line reached the market steps. Save the stock from the top shelf. We can grow roots above the old waterline if the council lets us keep the roof.'),
('Public Records','Flood register',
 'The lists count every household by its last dry address. People who slept on boats appear under cargo lost. The clerk has started a second book.'),
('Council Chamber','Sealed minutes',
 'First use of the freight crane. The day crew and the night crew have exactly the same number of votes. A thumbprint marks an empty box for the casting vote.'),
('Public Notices','Torn notice',
 'One half offers paid work clearing the old tracks. The other half is missing. A pencilled arrow points to a place to sleep in the covered arcade.'),
('Old Tram Depot','Master key',
 'On a brass tag, the porter left instructions for the next shift. The big key opens both the workshop and the sleeping rooms. Pass it on in person.'),
('Deep Water Gallery','Survey plate',
 'The old sounding line passes through the roof of a submerged house. The surveyor marked the chimney with a red dot to keep the boats clear of it.'),
('Physical Institute','Coil diagram',
 'Two banks of windings supply the tanks. On the margin Sol has calculated how much heat could reach the tram depot before the pipes get cold.'),
('Vey Aquarium','Pump log',
 'The night keeper marked each hour with a graphite stroke. One longer line records the minute the fish turned together to face the warm inlet.'),
('Transit Observatory','Star chart',
 'The pilots have named a gap in the stars after the missing tower. A grease mark at the edge records the last night its clock could be seen from the water.'),
('Ruby Wake','Song book',
 'Two sets of lyrics share a staff. The words above it count the lost boats. The words below call out the names of the people who came home.'),
('Needle & Tide','Test pressing',
 'A wax disc made beside the open window. In the space between the last two bars, the players have made room for the whistle of a passing launch.'),
('Black Iris','Lost reel',
 'The last frames show a pay sheet for the orchestra. Each musician is entered under a stage name. Someone held the page still for the camera.'),
('Red Lantern','Dinner tally',
 'One bowl left beside the stove for every late player at the cinema. A bowl comes off the tally each time the piano falls quiet.'),
('Quay Twelve','Crane docket',
 'A berth number, a load and a time. Two dispatchers booked the same hook at dawn. The rest of the page is a neat drawing of the queue that followed.'),
('Gilt Crows','Union charter',
 'The right to stop the winch belongs to the smallest hand on the floor. The older names have been polished away under a hundred greasy thumbs.'),
('Dry Dock','Service book',
 'One spare coil remains. It fits the day circuit or the night circuit, never both at once. Brack crossed out the old invoice. The revised quantity reads two. One is still in its box.'),
('Tide Hounds','Night ledger',
 'The last line lists an hour owed to the day crew. No money changed hands. Somebody has left a place for a second signature beside the first.')
]

# Half extents, ceiling, panelling, painted joinery, trim, floor, inlay.
SPECS=[
 (4.9,4.7,4.6,'Slate','Roof','Bronze','Ash','Opal'),
 (4.1,4.9,4.3,'Ash','Iron','Canvas','Wood','Window'),
 (4.35,4.55,3.56,'Wood','Cobalt','Brass','Ash','Opal'),
 (5.3,4.8,4.5,'Cobalt','Wood','Iron','Slate','Window'),
 (5.2,4.62,4.8,'Cypress','Roof','Gold','Marble','Opal'),
 (4.42,5.15,3.73,'Stone','Wine','Bronze','Ash','Window'),
 (4.05,4.49,3.27,'Lichen','Wood','Gold','Wood','Window'),
 (4.6,4.98,4.17,'Cypress','Jade','Bronze','Stone','Opal'),
 (4.56,5.22,4.64,'Porphyry','Cobalt','Brass','Ash','Window'),
 (5.62,5.,4.92,'Marble','Wine','Gold','Slate','Window'),
 (4.15,4.76,3.96,'Lichen','Wood','Brass','Ash','Opal'),
 (5.36,5.47,4.31,'Slate','Roof','Bronze','Slate','Window'),
 (5.16,5.12,4.74,'Cobalt','Jade','Gold','Slate','Opal'),
 (5.27,4.84,4.75,'Ash','Iron','Bronze','Slate','Opal'),
 (4.78,4.58,3.93,'Jade','Cobalt','Brass','Basalt','Opal'),
 (4.54,5.26,4.87,'Cobalt','Roof','Gold','Ash','Mist'),
 (4.37,4.96,3.82,'Velvet','Wine','Gold','Wood','Window'),
 (4.29,4.64,3.59,'Ash','Cobalt','Gold','Wood','Window'),
 (4.06,5.27,3.94,'Wine','Black','Brass','Slate','Mist'),
 (4.59,4.73,3.62,'Stone','Wine','Bronze','Wood','Window'),
 (4.33,5.31,4.15,'Ash','Porphyry','Bronze','Slate','Window'),
 (5.1,4.88,4.51,'Wood','Black','Gold','Ash','Window'),
 (5.5,5.17,4.62,'Slate','Cobalt','Bronze','Wood','Opal'),
 (4.95,5.03,4.27,'Basalt','Roof','Brass','Slate','Opal')
]
SIDES=(-1,1)
def lamp(g,x,y,z,tone='Window',r=.14):
    g.turn('Black',x,y,[(.7*r,z),(.87*r,z+.32*r)],9)
    g.turn(tone,x,y,[(.65*r,z+.32*r),(r,z+1.23*r),(.6*r,z+2.12*r)],9)
    g.turn('Brass',x,y,[(1.09*r,z+2.08*r),(.46*r,z+2.51*r)],9)

def ring(g,x,y,z,r,m='Brass',arms=6):
    with at(g,x,y,z,0,True):
        g.band(m,0,0,r,-.05,.065,.105,18)
        g.turn(m,0,0,[(.15*r,-.07),(.18*r,.07)],10)
        for j in range(arms):
            a=tau*j/arms
            g.beam(m,(0,0,0),(.958*r*cos(a),.958*r*sin(a),0),.034,6)

def threshold(c,n):
    # Separate from the room mesh. The brass call point faces the central road.
    x=(214 if n//4%2==0 else 266)+(-10 if n%2==0 else 10)
    s=1 if n%4<2 else -1
    y=34-34*(n//8)
    post=y+2.56*s
    g=c.g
    with at(g,x,post,0,0 if s==1 else pi):
        g.box('Bronze',0,0,.09,.68,.30,.18,0,.034)
        g.box('Iron',0,0,.813,.354,.211,1.311)
        for d in SIDES:
            g.box('Brass',.168*d,-.034,.762,.039,.174,1.274)
        g.box('Cobalt',0,0,1.397,.816,.216,.688,0,.023)
        g.box('Brass',0,-.115,1.397,.773,.026,.634)
        g.box('Black',0,-.137,1.397,.725,.03,.589)
        c.words('%02d'%(n+1),0,-.159,1.50,0,.593,.234)
        for d in SIDES:
            g.beam('Glow',(.142*d,-.171,1.175),(0,-.171,1.272),.019,6)
        g.box('Brass',0,0,1.758,.832,.247,.045)
        g.box('Opal',0,0,1.805,.657,.147,.063)
        for j in range(3):
            g.box('Brass',0,-.292-.075*j,.019,.82-j*.17,.031,.02)
    c.city['passages'][-1]['walls'].append([x-.419,post-.20,x+.419,post+.20])
    return [x,post-.18*s,1.36],[x,y+1.20*s,1.67]

def shelf(g,m='Wood',height=2.2):
    for x in (-1.36,1.36):
        g.box(m,x,.20,height/2,.09,.77,height)
    g.box('Ash',0,.546,height/2,2.65,.051,height)
    for j in range(5):
        g.box(m,0,.20,.07+j*height*.234,2.72,.774,.061)
        g.box('Brass',0,-.191,.08+j*height*.234,2.713,.025,.032)

def bottles(g,m):
    shelf(g,m)
    for j in range(4):
        for k in range(7):
            x=(k-3)*.355
            z=.101+.5148*j
            top=z+.196+.061*sin(j*2.3+k)
            mat=('Cypress','Jade','Wine','Cobalt','Bronze')[(j+k*3)%5]
            g.turn(mat,x,.168,[(.094,z),(.105,top),(.047,top+.046),(.04,top+.132)],7)
            g.turn('Canvas' if j%2 else 'Ivory',x,.168,[(.108,z+.044),(.108,z+.122)],7)
            g.turn('Gold',x,.168,[(.053,top+.117),(.054,top+.147)],7)

def cabinet(g,m,locks=False):
    g.box(m,0,.156,1.23,2.778,.88,2.457,0,.033)
    for i in range(5 if locks else 4):
        x=(i-2)*.533 if locks else (i-1.5)*.664
        for j in range(1 if locks else 5):
            z=1.23 if locks else .32+.454*j
            g.box('Black',x,-.292,z,.52 if locks else .643,.041,2.219 if locks else .423)
            g.box(m,x,-.319,z,.482 if locks else .597,.039,2.172 if locks else .383)
            g.box('Brass',x,-.364,z-.057,.177,.074,.048)
            g.box('Ivory',x,-.347,z+.073,.221,.017,.081)
            if locks:
                for h in range(4):g.box('Black',x,-.35,1.941+.068*h,.291,.025,.039)
    g.box('Wood',0,.123,2.468,2.87,.997,.138,0,.031)

def table(g,w=2.76,d=1.28,h=.98,paint='Wood'):
    g.box(paint,0,0,h-.063,w,d,.126,0,.028)
    g.box('Bronze',0,0,h-.121,w+.004,d+.009,.033)
    for x in SIDES:
        for y in SIDES:
            g.box('Black',x*(w*.5-.155),y*(d*.5-.156),h*.5,.138,.134,h-.035)
            g.box('Brass',x*(w*.5-.155),y*(d*.5-.156),.082,.175,.164,.146)
        g.box(paint,x*(w*.5-.155),0,.293,.087,d-.256,.109)

def stove(g):
    g.box('Black',0,0,.472,2.79,1.24,.934,0,.035)
    g.box('Iron',0,0,1,2.831,1.292,.139,0,.021)
    for k in range(3):
        x=k*.881-.881
        g.box('Brass',x,-.627,.511,.779,.058,.664)
        g.box('Ash',x,-.663,.496,.703,.037,.575)
        for i in range(5):
            g.box('Window',x-.228+.114*i,-.688,.376,.043,.02,.193)
        g.box('Gold',x,-.742,.67,.541,.097,.062)
        g.turn('Iron',x,0,[(.297,1.07),(.332,1.441),(.354,1.472)],12)
        g.turn('Bronze',x,0,[(.355,1.472),(.343,1.526),(.11,1.596)],12)
        g.turn('Wood',x,0,[(.062,1.578),(.074,1.638)],9)
    g.box('Iron',0,0,2.482,2.91,1.415,.238,0,.075)
    g.box('Bronze',0,0,2.409,2.936,1.431,.061)
    g.turn('Black',0,0,[(.483,2.592),(.229,2.884),(.229,3.541)],10)

def cot(g,cloth,bunk=False):
    for x in SIDES:
        for y in SIDES:
            g.box('Wood',1.123*x,y*.523,1.031 if bunk else .467,.089,.088,2.062 if bunk else .934)
    for z in ([.379,1.562] if bunk else [.474]):
        g.box('Wood',0,0,z,2.343,1.067,.176)
        g.box('Ivory',0,0,z+.174,2.203,1.021,.212,0,.073)
        g.box(cloth,.339,0,z+.28,1.49,1.062,.113,0,.033)
        g.box('Marble',-.793,0,z+.307,.453,.932,.194,0,.064)
        for x in (-.313,-.247,.863):
            g.box('Canvas',x,0,z+.342,.039,1.032,.01)
        for s in SIDES:
            for i in range(6):
                g.box('Wood',s*1.123,(i-2.5)*.148,z+.256,.048,.057,.416)
            g.box('Brass',s*1.123,0,z+.469,.097,1.145,.086)
    if bunk:
        for x in (-.892,-.471):g.box('Bronze',x,-.619,.913,.051,.08,1.804)
        for j in range(6):g.box('Wood',-.681,-.644,.215+j*.29,.422,.087,.049)

def parcels(g,shade,rows=2):
    for row in range(rows):
        for i in range(3-row%2):
            x=(i-1+row%2*.5)*.92
            z=.383+.772*row
            g.box(shade,x,0,z,.906,1.104,.759,0,.04)
            for d in SIDES:
                g.box('Iron',x+d*.303,0,z,.082,1.116,.776)
                g.box('Brass',x,-.568,z+d*.274,.796,.039,.05)
            g.box('Ivory',x,-.568,z,.327,.038,.218)
            for j in range(4):g.box('Wood',x+(j-1.5)*.049,-.591,z,.022,.016,.136)

def plants(g,fruit):
    table(g,h=.794,paint='Cypress')
    if fruit:
        for a in (-1,0,1):
            x=a*.892
            g.box('Wood',x,0,.899,.852,1.142,.201)
            for k in range(12):
                u=x+(k%3-1)*.255
                v=(k//3-1.5)*.254
                g.turn(('Canvas','Lime','Red')[a+1],u,v,[(.083,.997),(.123,1.086),(.087,1.176),(.012,1.207)],6)
                g.box('Cypress',u,v,1.219,.022,.019,.061)
    else:
        for i in range(5):
            x=(i-2)*.546
            g.turn('Stone',x,.014,[(.151,.796),(.246,1.183),(.257,1.24)],10)
            g.turn('Ash',x,.014,[(.235,1.233),(.232,1.247)],10)
            for j in range(9):
                a=tau*j/9
                h=.295+.433*(.5+.5*sin(1.834*j+i))
                t=g.points([(x,.01,1.246),(x+.143*cos(a)-.096*sin(a),.143*sin(a)+.096*cos(a),1.246+h*.51),
                            (x+.32*cos(a),.32*sin(a),1.246+h),(x+.143*cos(a)+.096*sin(a),.143*sin(a)-.096*cos(a),1.246+h*.51)])
                for face in [(0,1,2),(0,2,3)]:
                    for order in (face,face[::-1]):g.face('Green' if j%2 else 'Lime',*(t+k for k in order))
def sail(g):
    for s in SIDES:
        g.box('Wood',s*1.362,.002,1.458,.143,.163,2.916)
        g.box('Brass',s*1.362,.002,2.705,.176,.187,.106)
    for z in (.434,2.572):g.beam('Wood',(-1.36,0,z),(1.36,0,z),.041,6)
    def tie(i,j):
        return (.214*(i-6),.125*sin(j*.54),2.577-.201*j-.19*sin(i*pi/12))
    for i in range(13):
        for j in range(9):
            for s in SIDES:
                if 0<=i+s<13:g.beam('Canvas',tie(i,j),tie(i+s,j+1),.012,4)
    for i in range(6):
        x,y,z=tie(i*2+1,9)
        g.turn('Ivory',x,y,[(.058,z-.073),(.094,z),(.045,z+.091)],7)

def console(g,kind):
    """Reels, winders and the two sides of the institute switchboard."""
    table(g,h=.887,paint='Iron')
    if kind=='film':
        g.box('Black',0,0,1.389,1.452,.804,1.014,0,.038)
        for x in (-.637,.637):
            ring(g,x,-.064,2.383,.628,'Brass',5)
            ring(g,x,.169,2.383,.628,'Bronze',5)
            g.turn('Iron',x,0,[(.071,1.827),(.073,2.446)],8)
        g.box('Cobalt',0,-.412,1.394,1.224,.077,.814)
        with at(g,.701,0,1.407,pi/2,True):
            g.turn('Bronze',0,0,[(.245,0),(.194,.394),(.241,.558)],12)
            g.turn('Opal',0,0,[(.211,.558),(.202,.585)],12)
        for k in range(3):
            with at(g,(k-1)*.374,-.491,1.374,0,True):
                g.turn('Gold',0,0,[(.113,-.161),(.122,.027)],10)
    elif kind=='press':
        g.box('Cobalt',0,.356,1.257,2.548,.517,.769)
        for x in SIDES:
            g.box('Iron',x*.943,.103,1.716,.182,.372,1.711)
        g.box('Iron',0,.103,2.579,2.451,.491,.186)
        g.turn('Brass',0,0,[(.151,1.307),(.156,2.906)],10)
        for i in range(5):
            g.turn('Bronze',0,0,[(.199,1.792+.133*i),(.192,1.848+.133*i)],10)
        g.box('Ivory',0,-.065,.989,1.223,.994,.196)
        g.box('Iron',0,0,1.453,1.422,.892,.286,0,.057)
        ring(g,-.82,-.388,2.339,.483)
    elif kind=='drum':
        for x in SIDES:
            g.box('Iron',1.068*x,0,1.348,.159,1.138,.952,0,.077)
            with at(g,x*.864,0,1.532,pi/2,True):gear(g,.533,0,.116,.151,13,'Brass',.076)
        with at(g,0,0,1.527,pi/2,True):
            g.turn('Wood',0,0,[(.346,-1.226),(.349,1.222)],14)
            for i in range(19):
                z=i*.086-.798
                g.turn('Canvas',0,0,[(.421,z),(.447,z+.039),(.42,z+.083)],10)
    else:
        for x in (-.866,0,.866):
            for z in (.891,2.149):
                g.turn('Iron',x,.156,[(.328,z),(.331,z+.193)],10)
            g.turn('Jade',x,.156,[(.186,1.04),(.183,2.174)],9)
            for j in range(8):
                g.turn('Gold' if kind=='coil' else 'Bronze',x,.156,[(.28,1.084+.139*j),(.279,1.167+.139*j)],10)
            if kind=='pump':
                ring(g,x,-.364,1.619,.364,'Red')
                g.beam('Iron',(x,.14,1.615),(x,-.374,1.615),.098)
            else:
                g.turn('Glow',x,.156,[(.063,2.338),(.083,2.674)],8)
                g.turn('Brass',x,.156,[(.091,2.672),(.131,2.833)],8)
        if kind=='pump':
            for x in (-.866,.866):g.beam('Bronze',(x,.156,2.289),(x,.156,2.728),.172,8)
            g.beam('Bronze',(-1.267,.156,2.672),(1.267,.156,2.672),.172,8)

def chairs(g,m):
    for x in (-.987,0,.987):
        g.box('Wood',x,0,.274,.691,.674,.537)
        g.box(m,x,-.036,.56,.921,.884,.178,0,.056)
        g.box(m,x,.331,1.046,.941,.205,1.15,0,.072)
        g.box('Brass',x,.225,1.349,.599,.043,.067)
        for d in SIDES:
            g.box('Wood',x+d*.436,0,.641,.085,.772,.516)
            g.box('Brass',x+d*.436,-.034,.893,.098,.783,.051)

def aquarium(g,body='Roof'):
    from water_civic import shoal,reef
    g.box('Cobalt',0,0,.293,2.93,1.231,.583)
    g.box('Jade',0,.518,1.437,2.896,.123,1.834)
    for h in (.592,2.376):
        g.box('Brass',0,0,h,2.973,1.288,.14)
        g.box('Opal',0,-.643,h,2.683,.023,.031)
    for s in SIDES:
        g.box('Bronze',1.382*s,-.546,1.524,.086,.103,1.791)
        reef(g,.997*s,-.008,.661,.531,'Lime')
    for j in range(3):
        shoal(g,body if j!=1 else 'Canvas','Ivory',.708*(j-1),-.239,1.551+.38*cos(3.81*j),.456+.095*j,pi if j==1 else 0)

def bunkcar(g):
    # A decommissioned tram. Curved shoulder, wood slats and apron.
    g.box('Black',0,.064,.262,2.867,1.137,.475)
    g.box('Porphyry',0,.049,.611,2.95,1.233,.442,0,.035)
    for x in (-1.05,1.05):ring(g,x,-.452,.299,.296,'Iron')
    for k in range(5):
        g.box('Wood',0,-.298+.132*k,.872,2.807,.117,.13)
        g.box('Wood',0,.156,.951+.132*k,2.807,.108,.117)
    for x in (-1.363,0,1.363):
        g.box('Brass',x,.411,1.58,.077,.132,2.168)
    for x in (-.687,.687):
        g.box('Roof',x,.519,1.93,1.332,.192,1.239)
        g.box('Window',x,.405,1.978,1.139,.058,.814)
        for z in (1.511,2.133):g.box('Brass',x,.364,z,1.261,.04,.056)
    for j in range(5):
        g.box('Cobalt',0,.46-.234*j,2.634-.029*(j-1)**2,2.996,.252,.143)
    for s in SIDES:g.beam('Gold',(s*1.352,-.492,.712),(s*1.352,-.492,2.29),.041)
    g.box('Opal',0,-.584,2.36,1.864,.052,.084)

def phonograph(g):
    table(g)
    g.box('Black',.156,0,1.132,2.051,.943,.319)
    g.turn('Bronze',.429,-.046,[(.43,1.293),(.432,1.387)],18)
    for i in range(6):g.band('Black',.429,-.046,.435-i*.048,1.389,.04,.031,26)
    g.turn('Red',.429,-.046,[(.142,1.39),(.141,1.422)],10)
    g.turn('Brass',-.558,.156,[(.123,1.281),(.161,1.417),(.082,2.246)],10)
    g.beam('Brass',(-.558,.148,2.197),(.075,.154,2.19),.092)
    with at(g,.063,.149,2.19,pi/2,True):
        g.turn('Gold',0,0,[(.087,0),(.145,.29),(.418,.762),(.64,.991),(.586,.994),(.396,.743),(.114,.276),(.062,0)],18,True)
        g.turn('Black',0,0,[(.092,-.041),(.087,.086)],10)
        g.band('Brass',0,0,.646,.971,.056,.038,18)
    g.beam('Brass',(-.329,-.357,1.517),(.35,-.19,1.459),.031,6)

def scale(g):
    table(g,paint='Slate')
    g.turn('Gold',0,0,[(.31,.976),(.25,1.184),(.069,1.241),(.065,2.353),(.11,2.423)],10)
    g.beam('Brass',(-1.114,0,2.046),(1.114,0,2.321),.062,8)
    for x in (-.96,.96):
        z=1.328+x*.124
        g.turn('Bronze',x,0,[(.037,z),(.366,z+.076),(.375,z+.11)],14)
        for i in range(3):
            a=i*tau/3
            g.beam('Gold',(x+.364*sin(a),.364*cos(a),z+.108),(x,0,z+.846),.015,5)

def orbit(g):
    table(g,paint='Cobalt')
    for i,(a,b) in enumerate(((.635,0),(.471,.91),(.297,1.99))):
        with at(g,0,0,1.899,b,True):g.band('Bronze' if i else 'Gold',0,0,a,-.032,.041,.075,32)
    g.turn('Brass',0,0,[(.403,.98),(.155,1.147),(.062,1.247),(.062,2.683)],10)
    g.turn('Glow',0,0,[(.036,1.727),(.16,1.859),(.16,1.966),(.043,2.074)],10)
    for j in range(2):
        x=(-1)**j*.596
        g.turn('Opal',x,-.002,[(.059,1.781),(.133,1.879),(.079,2.021)],8)

def vanity(g):
    table(g)
    g.box('Wine',0,.475,1.893,2.67,.21,1.838)
    for j in range(3):
        x=(j-1)*.871
        g.box('Brass',x,.333,1.898,.828,.084,1.616)
        g.box('Roof',x,.283,1.898,.734,.044,1.503)
        for i in range(4):g.box('Opal',x+.093*i-.139,.256,1.869+.109*i,.055,.015,.936)
        for z in (1.139,2.652):
            for d in SIDES:lamp(g,x+d*.218,.21,z-.055,'Window',.052)
        g.turn('Velvet',x,-.091,[(.109,.981),(.111,1.061),(.058,1.116)],8)
        g.turn('Gold',x,-.091,[(.059,1.116),(.044,1.164)],8)

def plates(g,tea=False):
    h=.631 if tea else .994
    table(g,h=h,paint='Wood')
    for x in (-.932,0,.932):
        if tea:
            for j in range(3):
                g.turn('Canvas',x,0,[(.324,h+j*.181),(.324,h+(j+1)*.181)],12)
                g.turn('Wood',x,0,[(.337,h+j*.181),(.337,h+.032+j*.181)],12)
            g.turn('Wood',x,0,[(.319,h+.543),(.078,h+.624)],12)
        else:
            g.box('Wine',x,0,h+.031,.733,.996,.058)
            g.turn('Ivory',x,.084,[(.101,h+.061),(.269,h+.234),(.268,h+.257)],14)
            g.turn('Stone',x,.084,[(.245,h+.259),(.242,h+.267)],14)
            for d in SIDES:
                g.beam('Brass',(x,-.303+d*.043,h+.086),(x+.32*d,-.308+d*.049,h+.092),.016,6)

def game(g):
    table(g,paint='Black')
    g.box('Cypress',0,0,.991,2.616,1.184,.023)
    for j in range(6):
        x=.737*cos(j*tau/6)
        y=.35*sin(j*tau/6)
        g.box('Ivory',x,y,1.011,.154,.234,.014,j*tau/6)
        g.box('Wine',x,y,1.024,.058,.052,.017,pi/4)
        for k in range(1+j%3):
            g.turn('Gold' if j%2 else 'Red',x+.239,y,[(.077,1.004+.038*k),(.08,1.041+.038*k)],9)

def dryboat(g):
    for x in (-.841,.841):
        g.box('Wood',x,0,.298,.239,1.349,.585)
        for s in SIDES:g.box('Iron',x,s*.615,.617,.236,.094,.376)
    for j in range(12):
        t0=j/6-1
        t1=(j+1)/6-1
        def knot(t,k,s):
            return (1.423*t,s*(.068+.121*k)*(1-.866*t*t),.521+.149*k+.199*t*t)
        for s in SIDES:
            for k in range(4):
                v=[knot(t0,k,s),knot(t1,k,s),knot(t1,k+1,s),knot(t0,k+1,s)]
                m='Roof' if k==3 else 'Wood'
                g.quad(m,*v);g.quad(m,*v[::-1])
                if k==3:g.beam('Brass',v[-1],v[-2],.031,5)
            g.beam('Bronze',knot(t0,0,s),knot(t0,4,s),.026,6)
    for k in (-1,0,1):
        g.box('Ash',k*.633,1.e-3,.957+.043*k*k,.217,.903-.117*k*k,.07)

# Each plan reads left and right as seen from the street lift. Characters
# share objects across stories; the set dressing follows their accounts.
PLANS=[
 (('scale','crates'),('ice','locker')),
 (('winch','chart'),('cabinet','bed')),
 (('net','bed'),('bed','net')),
 (('crates','parcel'),('winch','crates')),
 (('fruit','plant'),('fruit','scale')),
 (('supper','stove'),('bottle','fruit')),
 (('tea','cot'),('supper','tea')),
 (('plant','plant'),('cabinet','fruit')),
 (('cabinet','shelves'),('shelves','cabinet')),
 (('row','row'),('row','row')),
 (('parcel','press'),('cabinet','chart')),
 (('tram','tram'),('bed','locker')),
 (('ice','chart'),('display','orbit')),
 (('coil','pump'),('orbit','coil')),
 (('pump','display'),('ice','pump')),
 (('orbit','chart'),('shelves','bed')),
 (('mirror','locker'),('cot','mirror')),
 (('booth','horn'),('bottle','bottle')),
 (('row','film'),('shelves','film')),
 (('supper','stove'),('tea','supper')),
 (('chart','crates'),('locker','scale')),
 (('game','booth'),('bottle','game')),
 (('boat','winch'),('coil','locker')),
 (('locker','bed'),('game','locker'))
]

def scene(g,key,trim):
    if key=='scale':scale(g)
    elif key=='crates':parcels(g,'Wood',3)
    elif key=='parcel':parcels(g,'Cobalt',2)
    elif key=='net':sail(g)
    elif key in ('bed','cot'):cot(g,trim,key=='bed')
    elif key=='winch':console(g,'drum')
    elif key=='tram':bunkcar(g)
    elif key in ('film','pump','coil','press'):console(g,key)
    elif key in ('row','booth'):chairs(g,'Velvet' if key=='row' else trim)
    elif key in ('ice','display'):aquarium(g,'Cobalt' if key=='ice' else 'Red')
    elif key in ('cabinet','locker'):cabinet(g,trim,key=='locker')
    elif key in ('fruit','plant'):plants(g,key=='fruit')
    elif key=='stove':stove(g)
    elif key=='bottle':bottles(g,trim)
    elif key=='orbit':orbit(g)
    elif key=='horn':phonograph(g)
    elif key in ('supper','tea'):plates(g,key=='tea')
    elif key=='mirror':vanity(g)
    elif key=='boat':dryboat(g)
    elif key=='game':game(g)
    elif key=='chart':
        g.box('Wood',0,.314,1.345,2.844,.291,2.691)
        g.box('Ivory',0,.128,1.65,2.638,.1,1.821)
        for i in range(6):
            x=(-.623,.623)[i%2];y=2.224-.576*(i//2)
            g.box('Roof',x,.071,y,1.089,.045,.413)
            g.box('Wine',x+.313*cos(i),.037,y,.081,.039,.095)
        for i in range(5):g.box('Brass',-.89+i*.459,.061,.463,.331,.072,.176)
        for x in SIDES:lamp(g,1.263*x,.36,2.687)
    elif key=='shelves':
        shelf(g)
        for i in range(4):
            for j in range(10):
                x=(j-4.5)*.249
                m=('Wine','Wood','Cobalt','Bronze','Cypress')[(i*3+j)%5]
                g.box(m,x,.108,.283+.5148*i,.229,.434,.343+.045*sin(i+2*j))
                g.box('Gold',x,-.117,.342+.5148*i,.112,.024,.035)
    else:raise ValueError(key)


def desk(g,n,trim):
    # Personal property laid on the street side of the reading light.
    table(g,2.066,.972,1.046,trim)
    g.box('Black',0,-.186,1.069,.922,.564,.044,0,.015)
    g.box('Brass',0,-.187,1.096,.884,.516,.021)
    g.box('Cobalt',0,-.184,1.111,.851,.484,.018)
    g.box('Glow',0,-.486,.967,.435,.029,.036)
    lamp(g,-.814,.087,1.057,'Window',.174)
    if n==0:
        for d in SIDES:
            g.turn('Iron',.173*d,-.18,[(.112,1.121),(.107,1.331),(.061,1.376)],9)
            g.turn('Gold',.173*d,-.18,[(.037,1.367),(.08,1.4)],8)
    elif n==11:
        g.band('Gold',-.17,-.18,.11,1.122,.036,.035,14)
        g.box('Gold',.082,-.18,1.136,.332,.037,.031)
        for x in (.159,.213):g.box('Gold',x,-.222,1.135,.037,.093,.035)
    elif n in (17,18):
        for j in range(2):
            z=1.125+.072*j
            g.turn('Black' if n==17 else 'Bronze',0,-.196,[(.221,z),(.221,z+.013)],18)
        g.turn('Velvet',0,-.196,[(.191,1.138),(.193,1.194)],14)
        g.turn('Ivory',0,-.196,[(.064,1.199),(.06,1.224)],10)
        if n==18:
            for i in range(5):
                a=tau*i/5
                g.turn('Black',.14*cos(a),-.196+.14*sin(a),[(.051,1.201),(.051,1.215)],7)
    else:
        g.box('Wine',0,-.177,1.146,.716,.391,.051)
        for s in SIDES:
            g.box('Ivory',.169*s,-.179,1.185,.324,.352,.049)
            for i in range(6):
                g.box('Ash',.168*s,-.292+i*.044,1.212,.183+.062*cos(n+i),.011,.005)
        g.turn('Red',.254,-.283,[(.056,1.217),(.056,1.233)],7)
    g.turn('Gold',.717,-.057,[(.113,1.048),(.087,1.207),(.054,1.238)],8)
    g.beam('Ivory',(.716,-.057,1.235),(.914,-.029,1.551),.018,5)

def trade_details(g,n,w,d,H,paint,trim,light):
    # High-level fittings and shallow rear-wall joins leave the working aisles clear.
    def globe(x,y,z,colour,r):
        g.beam('Black',(x,y,H),(x,y,z+r),.024,6)
        g.turn(colour,x,y,[(.4*r,z-r),(.93*r,z-r*.65),(r,z+.48*r),(.76*r,z+r)],12)
        for h in (-.98,.79):
            g.turn('Brass',x,y,[(.85*r,z+h*r),(.85*r,z+h*r+.052)],10)
    if n<4 or n in (11,20,22):
        # Chain hoists off a riveted travelling rail, steel knee braces.
        for s in SIDES:
            u=s*(1.83+.196*(n%3))
            for m,z,t,b in [('Iron',.258,.142,.321),('Black',.406,.184,.124),('Bronze',.516,.068,.272)]:
                g.box(m,u,0,H-z,b,2*d,t)
            for j in range(3):
                y=(j-1)*d*.616
                g.beam('Bronze',(s*(w-.141),y,H-1.514),(u,y,H-.244),.118,6)
                for k in range(5):
                    g.box('Brass',u+.134*s,y+.115*(k-2),H-.488,.026,.044,.043)
            v=d*(.3 if s==1 else -.244)
            ring(g,u,v,H-.637,.198,'Brass',5)
            g.beam('Iron',(u,v,H-.698),(u,v,H-1.31),.032,6)
            globe(u,v,H-1.304,'Window' if n in (0,11,20) else 'Opal',.176)
        if n==11:
            for s in SIDES:
                g.box('Iron',s*.824,0,.021,.13,2*d,.033)
                for j in range(-7,8):
                    g.box('Bronze',s*.824,j*.607,.04,.217,.101,.018)
    elif n<8 or n==19:
        # Short bolts of striped awning canvas, each shop has a different weave.
        cloth=['Jade','Red','Canvas','Lichen'][n%4] if n!=19 else 'Velvet'
        for s in SIDES:
            for i in range(15):
                m='Ivory' if (i+n)%3==1 else cloth
                y=2*d/15*(i-7)
                u=s*(w-1.247)
                g.box(m,u,y,H-.637,2.494,2*d/15-.012,.072)
                g.box(m,u-1.219*s,y,H-.809,.065,2*d/15-.011,.341+.038*cos(i))
            for j in range(4):
                globe(s*(w-2.413),d*(.674-.434*j),max(H-1.199,2.47),'Window' if n!=7 else 'Opal',.143)
    elif n in (8,9,10):
        # Paired fluted pilasters along the council benches.
        for s in SIDES:
            u=s*(w*.659)
            for sign in SIDES:
                k=u+.935*sign
                g.box('Marble',k,d-.118,H/2,.239,.172,H-.279)
                for t in (-1,0,1):
                    g.box('Gold',k+.073*t,d-.211,H/2,.017,.022,H-.346)
                for z in (.527,H-.611):
                    g.box('Brass',k,d-.142,z,.382,.193,.174)
            for i in range(3):
                globe(s*(1.715+i*.471),.442*d,H-1.426+.194*i,'Window',.198)
            if n==9:
                for j in range(12):
                    g.box('Gold',s*1.578,d-.111,1.465+.218*j,.482,.052,.052)
    elif n<16:
        # Lit outline ribs around the suspended aquarium galleries.
        from water_civic import shoal
        for j in range(4):
            y=(j-1.5)*d*.453
            for k in range(14):
                def pt(i):
                    a=pi*i/14
                    return ((w-.243)*cos(a),y,H-1.789+1.486*sin(a))
                g.beam('Brass' if n!=13 else 'Iron',pt(k),pt(k+1),.109,7)
                g.beam('Mist' if n==15 else 'Opal',tuple(v-.094*(i==1) for i,v in enumerate(pt(k))),
                       tuple(v-.094*(i==1) for i,v in enumerate(pt(k+1))),.023,5)
        if n in (12,14):
            for j in range(9):
                u=(-1 if j%2 else 1)*(2.221+.217*(j%4))
                v=(j-4)*.713
                height=H-1.063+.267*cos(j*2)
                g.beam('Brass',(u,v,H),(u,v,height),.011,5)
                shoal(g,('Gold','Roof','Mist')[j%3],'Ivory',u,v,height,.513+.064*(j%3),(-1 if j%2 else 1)*.574)
    else:
        # Stage drapery and coloured footlights. The two crews use their colours.
        cloth='Cobalt' if n==17 else 'Black' if n==21 else 'Roof' if n==23 else 'Velvet'
        for s in SIDES:
            for j in range(13):
                u=s*(1.742+j*.111)
                g.box(cloth,u,d-.091,.5*H,.129,.128+.052*cos(j*2.191),H-.429)
                g.box('Gold',u,d-.196,1.21+.127*cos(j*.34),.134,.041,.087)
            for j in range(7):
                y=(j-3)*d*.28
                if n in (21,23):
                    g.box(cloth,s*1.956,y,H-.755,.727,.054,1.097)
                    g.box('Gold' if n==21 else 'Opal',s*1.956,y-.045,H-1.178,.738,.035,.084)
                else:
                    globe(s*(1.746+.198*cos(j)),y,H-.82+.194*cos(j*.925),
                          'Opal' if n==17 else 'Window' if n==16 else 'Mist',.135)
    for s in SIDES:
        x=s*(1.269 if n//4 in (1,4) else 1.563)
        y=-d*.466
        z=min(H-.764,3.174)
        g.beam('Bronze',(x,y,H-.011),(x,y,z+.325),.043)
        lamp(g,x,y,z-.177,light,.219)
        g.band(trim,x,y,.335,z+.079,.052,.068,14)

def joinery(c,n,w,d,H,wall,paint,trim,floor,light):
    g=c.g
    g.box('Black',0,0,-.133,2*w+.31,2*d+.31,.204)
    g.box(wall,0,0,H+.091,2*w+.28,2*d+.328,.185)
    if n in (0,4,5,7,9,12,14,19):
        for i in range(11):
            for j in range(9):
                g.box(floor if (i+j)%2 else ('Ash' if n%2 else paint),
                      (i-5)*2*w/11,(j-4)*2*d/9,-.023,2*w/11-.009,2*d/9-.01,.052)
    else:
        for i in range(25):g.box(floor,(i-12)*2*w/25,0,-.023,2*w/25-.009,2*d,.052)
    for s in SIDES:
        g.box(wall,s*(w+.066),0,H/2,.132,2*d,H)
        g.box(wall,0,s*(d+.078),H/2,2*w+.28,.156,H)
        for h,k,m in ((.29,.584,paint),(.586,.055,trim),(H-.201,.407,paint),(H-.429,.052,trim)):
            g.box(m,s*(w-.053),0,h,.118,2*d,k)
            g.box(m,0,s*(d-.05),h,2*w,.11,k)
        for j in range(5):
            y=(j-2)*(d-.096)*.5
            g.box(paint,s*(w-.074),y,H*.5,.189,.212,H)
            g.box(trim,s*(w-.172),y,H*.5,.022,.049,H-.379)
        # High windows above the work benches, clear of all props.
        for j in (-1,1):
            y=j*d*.517
            g.box('Black',s*(w-.024),y,H-.966,.099,2.683,.953)
            for k in range(5):
                g.box(light if (n+k)%4 else 'Roof',s*(w-.083),y+.509*(k-2),H-.949,.059,.471,.752)
        for j in (-1,1):
            if j==1 and n in (16,17,18,21,23):continue
            x=s*w*.659
            g.box(paint,x,j*(d-.051),H/2,1.785,.138,H-.363)
            g.box(trim,x,j*(d-.137),2.005,1.569,.053,2.008)
            g.box('Black',x,j*(d-.179),2.006,1.362,.061,1.872)
            for k in range(3):
                g.box(light if (n+k)%5 else 'Cobalt',x+(k-1)*.442,j*(d-.219),2.086,.365,.051,1.466)
        g.box(trim,s*1.124,0,.022,.046,2*d-.227,.029)
        g.box(paint,s*1.234,0,.014,.141,2*d-.225,.024)
        for j in range(12):
            g.box(trim,1.247*s,(j-5.5)*.152*d,.029,.083,.083,.012,pi/4)
    for j in (-1,0,1):
        y=j*d*.616
        g.box(paint,0,y,H-.123,2*w,.206,.245)
        g.box(trim,0,y,H-.256,2*w,.074,.044)
        if H>4.3:
            arc(g,trim,w-.325,w-.215,H-1.279,.898/(w-.215),.053,y,16)
    trade_details(g,n,w,d,H,paint,trim,light)
    # In-room door, brass arrow and street plate on the reverse wall.
    g.box('Black',0,-d+.038,1.328,2.167,.126,2.665)
    for s in SIDES:
        g.box(paint,.471*s,-d+.104,1.301,.922,.076,2.458)
        for h in (.633,1.873):
            g.box(trim,.471*s,-d+.158,h,.768,.061,1.021)
            g.box(wall,.471*s,-d+.199,h,.689,.039,.928)
        g.box('Glow',s*.091,-d+.174,1.32,.048,.066,.428)
    c.words('Exit',0,-d+.173,2.539,pi,1.8,.178)
    g.box('Black',0,d-.051,H-.854,3.209,.12,.597)
    for s in SIDES:g.box(trim,0,d-.117,H-.851+s*.296,3.232,.059,.044)
    c.words(PLACES[n][0],0,d-.135,H-.85,0,2.997,.327)
    if n in (21,23):
        from water_nights import badge
        with at(g,0,d-.063,2.25):badge(g,n==21,0,0,0,.85)
    elif n==15:
        for j in range(23):
            x=1.246*sin(j*5.615)
            z=2.467+.636*cos(j*.454)
            g.box('Mist',x,d-.084,z,.046,.026,.046,pi/4)
    elif n in (0,3,5,7,9,13,16,19):
        ring(g,0,d-.12,2.146,.545,trim)
    else:
        pin=min(1.943,H-1.866)
        g.box(paint,0,d-.048,pin,1.973,.104,1.339)
        for j in range(9):
            g.box('Ivory' if j!=n%9 else 'Red',.579*cos(j*1.81),d-.114-.008*j,
                  pin+.002+.351*sin(j*2.461),.355,.014,.44,.079*sin(j))

def interior(c,n,door,outside):
    g=c.g
    x=400.+(n%6)*14
    y=-21.+(n//6)*14
    w,d,H,wall,paint,trim,floor,light=SPECS[n]
    name,title,desc=PLACES[n]
    walls=[]
    desk_y=d-(1.217 if n%3 else 2.194)
    def block(u,v,a,b):
        walls.append([x+u-.5*a,y+v-.5*b,x+u+.5*a,y+v+.5*b])
    with at(g,x,y):
        joinery(c,n,*SPECS[n])
        # Bays with screens and open return aisles. In larger buildings the
        # benches are set off the wall so the player can get behind them.
        for s,items in zip(SIDES,PLANS[n]):
            for j,key in enumerate(items):
                width={'bed':2.47,'cot':2.41,'net':2.91}.get(key,3.04)
                depth={'locker':1.22,'cabinet':1.22,'net':.49,'row':1.07,
                       'booth':1.07,'shelves':1.22,'bottle':1.22,'chart':1.09}.get(key,1.54)
                u=s*(w-.227-depth*.5)
                v=(2*j-1)*d*(.451+.068*((n+j+(s+1)//2)%3))
                if n in (0,3,4,9,11,12,13,21,22,23) and ((s>0)==bool(j)):
                    u-=s*.931
                with at(g,u,v,0,-s*pi/2):scene(g,key,paint)
                block(u,v,depth,width)
            if (n+s)%4<2 or n in (0,9,11,16,23):
                span=w-(1.39+.502*((n+s)%3))
                u=s*(w-span*.5)
                block(u,0,span,.237)
                if n in (2,6,10,11,16,17,23):
                    for j in range(12):
                        g.box('Velvet' if n in (16,17) else 'Roof',s*(w-span*(j+.5)/12),
                              .026*(-1)**j,1.646,span/12+.017,.076,2.414)
                    g.beam(trim,(s*w,.001,2.916),(s*(w-span),0,2.916),.053,7)
                else:
                    g.box(paint,u,0,.772,span,.206,1.544)
                    g.box(trim,u,0,1.571,span,.217,.062)
                    for j in range(9):
                        g.box('Bronze',s*(w-span*(j+.5)/9),0,(H+1.54)*.5,.047,.063,H-1.55)
        with at(g,0,desk_y):desk(g,n,paint)
        block(0,desk_y,2.071,.991)
    c.finish('Parlour'+str(n))
    # Interior lights are enabled only while this room is active.
    warm=(1.,.648,.393)
    cool=(.412,.781,1.)
    lights=[[x,y+dy,min(H-.596,3.096),*rgb,p,7.75] for dy,rgb,p in
            ((-d*.504,warm if light=='Window' else cool,1485),
             (d*.286,cool if n in (1,12,13,14,15,23) else warm,1775))]
    lights.append([x-.813,y+desk_y,1.566,*warm,347,3.25])
    return dict(home=99,other=n//4,level=5,id='loft99_'+str(n+2),name=name,title=title,
                desc=desc,shop=n,resident=-1,sign=1,z=0.,walls=walls,lights=lights,
                bounds=[x-w+.139,y-d+.178,x+w-.139,y+d-.192],
                spawn=[x,y-d+1.482,1.67],lift=[x,y-d+.241,1.36],
                focus=[x,y+desk_y-.186,1.232],door=door,**{'return':outside})

def build(c):
    pairs=[threshold(c,n) for n in range(len(PLACES))]
    c.finish('Signs')
    c.city['harbour']=[interior(c,n,*points) for n,points in enumerate(pairs)]
