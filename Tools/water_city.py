"""New waterside district atlas in Blender coordinates. A meter is a Blender unit."""
from math import pi,tau,sin,cos
from undercroft import at
import random
from water_story import sites,bridges

CX=240
def walks(c):
    g=c.g
    floors=c.city['passages']=[]
    for k,((south,north,title),x,y,z) in enumerate(zip(bridges,(-12,27,-12),(16,16,-16),(7.68,6.92,6.95))):
        metal=('Iron','Roof','Brass')[k]
        trim=('Bronze','Wood','Iron')[k]
        with at(g,x,y,z):
            # A hanging service crossing joins two private rear lift doors.
            g.box(trim,0,0,-.237,3.09,7.29,.264,0,.05)
            for j in range(29):
                g.box('Ash' if j%3 else 'Wood',0,(j-14)*.234,-.05,3.074,.225,.10)
            for s in (-1,1):
                g.box(metal,1.52*s,0,-.254,.269,7.61,.762)
                g.box('Gold',1.52*s,0,-.266,.304,7.68,.083)
                for j in range(9):
                    v=(j-4)*.675
                    g.box(metal,s*1.485,v,.547,.072,.114,1.31)
                    if j<8:
                        for d in (-1,1):
                            g.beam(metal,(s*1.49,v,.51+d*.374),(s*1.49,v+.675,.51-d*.374),.022,5)
                    g.box('Brass',s*1.481,v,1.195,.132,.156,.117)
                for top in (.104,1.045,1.164):
                    g.box(trim,s*1.498,0,top,.104,5.661,.075)
                for f in (-1,1):
                    g.beam(metal,(s*1.481,f*3.9,-2.269),(s*1.481,f*.147,-.435),.092,7)
                    g.beam('Brass',(s*1.481,f*3.312,3.097),(s*1.481,0,1.118),.043,8)
                with at(g,0,2.81*s,0,0 if s==1 else pi):
                    g.box('Slate',0,.932,-.608,2.363,1.674,6.36)
                    g.box(metal,0,.204,1.412,3.193,.402,2.958)
                    g.box(trim,0,0,1.231,1.872,.129,2.47)
                    for d in (-1,1):
                        g.box('Wood',d*.434,-.065,1.153,.839,.045,2.257)
                        g.box('Black',d*.434,-.1,1.615,.641,.051,.864)
                        for j in range(6):g.box('Gold',d*.434+(j-2.5)*.095,-.132,1.615,.018,.027,.836)
                        g.box('Brass',d*.93,-.097,1.135,.088,.131,2.38)
                    g.box('Roof',0,-.06,2.615,2.719,.245,.354)
                    g.box('Window',0,-.12,1.289,.157,.145,.289)
                    g.box(metal,0,.12,2.968,3.482,1.809,.134,0,.044)
                    g.box('Brass',0,-.613,2.947,3.511,.116,.131)
                    for d in (-1,1):
                        g.box('Glow',d*1.229,-.128,1.889,.238,.232,.437)
                        g.box('Bronze',d*1.229,-.128,2.162,.359,.369,.132)
                    # External lift shafts stop just over the rear service lane.
                    for j in range(3):
                        g.box(metal,0,.721,-1.237-j*1.47,2.661,1.549,.201)
            for s in (-1,1):
                n=north if s>0 else south
                c.words(c.city['homes'][n]['name'],0,s*2.61,2.615,0 if s>0 else pi,2.521,.213)
        for s,n,end in ((1,south,north),(-1,north,south)):
            floors.append(dict(name=title,id='loft%02d_3'%n,home=n,other=end,level=3,sign=s,
                title='',resident=-1,z=z,spawn=[x,y-1.64*s,z+1.67],lift=[x,y-2.663*s,z+1.29],focus=[x,y+2.663*s,z+1.29],
                bounds=[x-1.423,y-2.633,x+1.423,y+2.633],lights=[[x,y,z+1.974,1.,.687,.38,599,5.1]],walls=[]))
    c.finish('Passages')

def motor(g,n):
    # Steam taxi. Nose points up the canal road (+Y).
    paint=('Wine','Roof','Cypress','Porphyry')[n%4]
    g.box('Iron',0,0,.482,1.672,3.948,.283,0,.073)
    g.box(paint,0,-.199,.843,1.826,3.649,.653,0,.176)
    for s in (-1,1):
        g.box('Brass',0,s*2.16,.421,2.16,.167,.159,0,.041)
        g.box('Iron',s*.885,-.366,1.562,.086,2.39,.892)
        g.box('Black',s*.937,-.369,1.648,.035,2.316,.648)
        for i in range(3):g.box('Bronze',s*.965,-1.507+i*1.146,1.643,.082,.071,.828)
        for y in (-.863,.232):g.box('Brass',s*.991,y,1.083,.061,.233,.058)
        g.box('Brass',s*.936,-.135,1.231,.037,3.01,.044)
        for y in (-1.28,1.212):
            for j in range(24):
                def point(t,d,r):return (s*d,y+r*sin(t*tau/24),.456+r*cos(t*tau/24))
                g.beam('Black',point(j,1,.369),point(j+1,1,.369),.091,7)
                g.beam('Brass',point(j,1.087,.288),point(j+1,1.087,.288),.021,5)
                if j%2==0:g.beam('Iron',point(j,1.07,0),point(j,1.077,.286),.024,5)
            g.beam('Gold',(s*.934,y,.456),(s*1.161,y,.456),.102,9)
            g.box(paint,s*.955,y,.964,.497,1.074,.122,0,.049)
        g.beam('Gold',(s*.609,1.91,.846),(s*.609,2.063,.846),.161,10)
        g.beam('Glow',(s*.609,2.055,.846),(s*.609,2.12,.846),.125,10)
    g.box('Black',0,.824,1.649,1.753,.13,.759)
    g.box('Brass',0,.906,1.687,.043,.065,.711)
    g.box('Iron',0,-.363,2.11,2.006,2.811,.19,0,.084)
    g.box('Gold',0,-.363,2.183,2.037,2.859,.029)
    g.box(paint,0,-.363,2.227,1.911,2.753,.124,0,.052)
    g.box(paint,0,1.419,.915,1.272,1.281,.761,0,.139)
    g.box('Black',0,2.086,.953,.898,.043,.576)
    for j in range(10):g.box('Brass',(j-4.5)*.087,2.127,.959,.032,.034,.567)
    g.turn('Bronze',.473,1.32,[(.151,1.247),(.113,1.42),(.092,1.82),(.142,1.931),(.168,1.994)],12)
    g.turn('Black',.473,1.32,[(.118,1.992),(.095,2.002)],12)
    g.box('Window',0,.129,2.383,.628,.183,.205,0,.038)
    for j in range(4):
        g.box('Iron',0,-1.725,.934+j*.193,1.778,.239,.067)


def cab_details(c,n):
    # Boiler service hatch, roof rails, enamel destination plate and luggage.
    g=c.g
    for s in (-1,1):
        for y in (-1.496,-.773,-.096):
            g.beam('Bronze',(s*.791,y,2.256),(s*.791,y,2.409),.028,7)
        g.beam('Gold',(s*.791,-1.548,2.407),(s*.791,-.047,2.407),.035,8)
        g.beam('Brass',(s*.821,-1.548,2.06),(s*.821,-1.548,1.012),.051,8)
        g.box('Bronze',s*.731,-2.055,.842,.319,.264,.323,0,.052)
        with at(g,s*.731,-2.164,.851,0,True):
            g.turn('Red',0,0,[(.109,.022),(.106,.077),(.073,.089)],12)
            g.band('Gold',0,0,.131,.027,.023,.033,12)
            g.turn('Window',0,0,[(.071,.091),(.064,.094)],12)
        for j in range(4):
            g.box('Brass',s*.447,-2.051,.687+.103*j,.171,.061,.022)
        g.box('Gold',s*.352,-1.582,1.773,.035,.061,.497)
        g.box('Brass',s*.634,-1.618,1.56,.419,.045,.038)
    for i in range(6):
        g.box('Wood',0,-1.41+.201*i,2.309,1.55,.134,.048)
    for j in range(2):
        u=(-.328,.337)[j]
        y=(-.794,-1.182)[j]
        b=.413+.089*((n+j)%3)
        g.box(('Wood','Cypress','Cobalt','Wine')[(n+j)%4],u,y,2.418,b,.596,.202,0,.045)
        for x in (-.29,.29):
            g.box('Black',u+x*b,y,2.42,.053,.609,.209)
            g.box('Gold',u+x*b,y-.311,2.41,.062,.018,.068)
    g.box('Cobalt',0,-1.529,1.776,1.662,.069,.467)
    g.box('Brass',0,-1.571,1.961,1.659,.029,.028)
    g.box('Black',0,-2.067,.862,.678,.094,.328,0,.027)
    for k in (-1,1):g.box('Gold',0,-2.115,.866+k*.137,.626,.021,.023)
    c.words('V '+str(301+n),0,-2.13,.868,0,.523,.138)
    g.box('Black',0,-.016,2.379,.711,.087,.223,0,.028)
    c.words(('Wharf','Market','Hall','Tanks','Quay','Cut')[n],0,-.063,2.382,0,.605,.124)

def ship_details(c,n):
    g=c.g
    # The numbered transom, split saloon windows and hooped stack are all
    # visible in the chase view. Keep the bridge air draft unchanged.
    for y in (-1.823,-1.118,-.415,.287,.994):
        g.box('Bronze',0,y,1.814,2.374,.042,.044)
    for j in range(5):
        g.box('Wood',0,-2.514-.308*j,.397,1.461-j*.223,.293,.08)
    for s in (-1,1):
        g.box('Gold',s*1.183,-.477,1.819,.055,3.613,.065)
        for z in (.967,1.534):
            g.box('Brass',0,s*1.74-.53,z,2.091,.052,.059)
        for j in range(-2,3):
            g.box('Wood',j*.464,s*1.74-.53,1.263,.063,.063,.564)
        for j in range(5):
            y=-1.876+.699*j
            g.box('Gold',s*1.12,y,1.284,.036,.049,.544)
        g.turn('Bronze',s*.822,-1.689,[(.184,1.793),(.116,1.951),(.109,2.094),(.181,2.151)],12)
        with at(g,s*.822,-1.689,2.137,0,True):
            g.turn('Gold',0,0,[(.147,-.069),(.114,.058),(.175,.179)],12)
            g.turn('Black',0,0,[(.142,.177),(.143,.188)],12)
        # Low stern rail bends inboard with the narrowing deck.
        posts=[(s*x,y,1.187) for x,y in ((.928,-2.28),(.639,-3.12),(.241,-3.925))]
        for x,y,z in posts:
            g.beam('Bronze',(x,y,.423),(x,y,z),.042,7)
            g.turn('Window',x,y,[(.062,z),(.071,z+.083),(.032,z+.128)],8)
        for a,b in zip(posts,posts[1:]):g.beam('Brass',a,b,.043,7)
    g.turn('Black',0,-1.256,[(.194,2.489),(.18,2.495)],14)
    for j in range(3):
        g.band('Gold',0,-1.256,.243-.015*j,1.96+j*.155,.043,.047,14)
    # Hemp line on the deck and lifesaving ring strapped to the aft roof.
    for j in range(3):
        g.band('Canvas',0,-2.841,.34-.036*j,.447+.035*j,.034,.04,18)
    for j in range(32):
        def knot(i):
            return (.653+.355*cos(i*tau/32),.383+.355*sin(i*tau/32),1.918)
        g.beam('Ivory' if j%8<2 else 'Red',knot(j),knot(j+1),.086,7)
    g.box('Cobalt',0,-2.286,1.269,1.219,.083,.342)
    for s in (-1,1):g.box('Brass',0,-2.325,1.267+s*.18,1.254,.048,.028)
    c.words(('TERN','WREN','SWIFT')[n],0,-2.342,1.269,0,1.032,.201)

def skiff(g,n):
    m=('Wine','Jade','Cobalt')[n%3]
    for j in range(17):
        v=(j-8)/8
        w=2.72*(1-.874*abs(v)**2.42)
        g.box('Wood',0,v*3.987,.146,w,.536,.481)
        for s in (-1,1):
            g.box(m,s*w*.483,v*3.987,.445,.156,.531,.723+.398*abs(v))
            g.box('Gold',s*w*.483,v*3.987,.83+.196*abs(v),.174,.531,.063)
    g.box(m,0,-.527,.994,2.182,3.327,1.175,0,.083)
    for s in (-1,1):
        for j in range(4):g.box('Window',s*1.097,-1.73+j*.735,1.269,.059,.573,.478)
        g.box('Mist',0,-.53+s*1.696,1.264,1.904,.049,.432)
    g.box('Iron',0,-.47,1.69,2.494,3.776,.224,0,.047)
    g.turn('Bronze',0,-1.256,[(.319,1.781),(.241,1.81),(.185,2.44),(.222,2.488)],11)
    g.turn('Window',0,.439,[(.159,1.82),(.207,2.125),(.114,2.245)],8)
    for i in range(3):g.box('Canvas',.39*(i-1),1.664,.714,.349,.721,.42)

def fish(g,k):
    m=('Gold','Red','Window','Jade')[k%4]
    for j in range(8):
        t=j/7
        g.box(m,0,.63*t-.277,.012*sin(t*pi),.053+.12*sin(pi*t),.101,.045+.203*sin(pi*t),0,.019)
    for s in (-1,1):
        g.beam('Wine',(0,-.28,0),(0,-.452,s*.149),.059,7)
        g.box('Black',s*.068,.213,.057,.035,.041,.038)
    g.beam('Ivory',(0,-.157,.079),(0,-.19,.17),.041,5)

def district(c):
    import water_market,water_civic,water_nights,horizon
    import quayside,skyrail,harbour_backs
    g=c.g
    rng=random.Random(876)
    walls=[];lights=[]
    def block(l,b,r,t):
        walls.append([CX+l,b,CX+r,t])
    def rail(x,y,w,d):
        height=1.099
        for z,r,m in ((.198,.18,'Basalt'),(.56,.037,'Bronze'),(height,.077,'Brass')):
            g.box(m,x,y,z,w+r,d+r,r)
        count=max(1,round((w+d)/1.618))
        for j in range(count+1):
            f=j/count-.5
            g.box('Iron',x+w*f,y+d*f,.546,.081,.093,1.16)
            if j%3==0:g.box('Window',x+w*f,y+d*f,1.208,.117,.119,.099)
    water=-3.297
    with at(g,CX,0):
        g.box('SeaGlass',0,0,water-.19,222,222,.37)
        for j in range(1256):
            x=rng.uniform(-5.3,5.3)
            y=rng.uniform(-62,62)
            if j%4==0:x,y=rng.uniform(-48,48),rng.choice((-17,17))+rng.uniform(-3,3)
            g.box(rng.choice(('Deep','SeaGlass','Roof','Enamel','Deep','SeaGlass')),x,y,water+rng.uniform(.001,.019),rng.uniform(.04,1.154),rng.uniform(.021,.089),.009,.04)
        for y0,y1 in ((-49,-36.45),(-31.55,-2.45),(2.45,31.55),(36.45,49)):
            block(-5,y0,5,y1)
            for s in (-1,1):rail(s*5.04,(y0+y1)/2,0,y1-y0)
        for s in (-1,1):
            # The steam lanes are set behind a crash curb on either edge.
            for y in (-17,17):
                for left,right in ((5,23.55),(28.45,45.5)):
                    block(*((left,y-3,right,y+3) if s>0 else (-right,y-3,-left,y+3)))
                    for d in (-1,1):rail(s*(left+right)/2,y+3.04*d,right-left,0)
                g.box('Slate',26*s,y,-.274,5.15,6.14,.51)
                for d in (-1,1):
                    rail(26*s+d*2.46,y,0,6.1)
                    g.box('Brass',26*s+d*2.46,y,-.314,.135,6.21,.088)
                for j in range(26):g.box('Ash',26*s,y+.231*(j-12.5),-.022,4.855,.219,.055)
            # Gates through the crash curbs line up with the six quays.
            for top,bottom in ((-36.48,-48),(-2.48,-31.52),(31.52,2.48),(48,36.48)):
                rail(45.34*s,(top+bottom)*.5,0,top-bottom)
            for y in (-47.76,47.76):
                rail(14.25*s,y,18.42,0)
                rail(36.91*s,y,16.86,0)
            g.box('Bitumen',s*49.13,0,-.516,7.71,111.,1.)
            g.box('Dusk',s*54.60,0,-.54,3.24,95.8,1.)
            # Bridges at the head and mouth of the canal complete a drivable ring.
            g.box('Bitumen',0,s*51.71,-.516,90.58,7.52,1.)
            rail(0,s*55.35,105.72,0)
            for k in range(-28,29):
                g.box('Brass',k*1.56,51.71*s,.002,.75,.085,.012)
                g.box('Bronze',49.85*s,k*1.68,.002,.12,1.11,.014)
            for x in (-42,-26,-10,10,26,42):
                g.box('Iron',x,55.26*s,1.21,.25,.25,2.65)
                g.box('Glow',x,55.26*s,2.73,.251,.251,.48)
                g.box('Brass',x,55.26*s,3.03,.38,.38,.12)
            for y in (-34,0,34):
                g.box('Ash',54.55*s,y,-.028,3.18,6.12,.043)
                for t in (-1,1):
                    g.box('Gold',54.55*s,y+2.86*t,.006,3.1,.11,.016)
            for v in (46.973,48.347):g.box('Brass',s*v,0,.013,.07,139,.022)
            for y in (-58,58):
                g.box('Basalt',s*47.66,y,2.186,6.34,3.678,5.)
                g.box('Black',s*47.66,y-(2 if y>0 else -2),1.997,4.86,.36,4.121)
                g.box('Brass',s*47.66,y,4.598,6.457,4.313,.268)
        for j in range(3):
            y=(j-1)*34
            g.box('Bronze',0,y,-.247,10.102,5.07,.411)
            for p in range(44):
                g.box('Wood',.227*(p-21.5),y,-.016,.216,4.959,.038)
            for s in (-1,1):
                rail(0,y+2.46*s,10.046,0)
                for t in (-1,1):
                    g.box('Iron',4.817*t,y+s*2.478,1.899,.182,.209,3.949)
                    g.box('Brass',4.817*t,y+s*2.478,3.831,.402,.426,.152)
                    g.box('Glow',4.817*t,y+s*2.478,4.287,.345,.344,.846)
                    g.beam('Bronze',(t*4.817,y+s*2.478,3.678),(0,y+s*2.478,1.141),.059,8)
            g.box('Window',0,y,-.315,10.16,5.12,.081)
            lights.append([CX,y,3.89,1.,.703,.473,2100,9.])
        # Water towers, apartments and overhead railways on the far banks.
        for q in range(4):
            with at(g,yaw=q*pi/2):
                for j in range(-5,6):
                    yy=68+rng.uniform(0,6)
                    with at(g,j*12.414,yy,0):
                        horizon.palace(g,rng,12.417,rng.uniform(8,11),-3.491,rng.randint(5,10),(q+j)%7,True)
                with at(g,0,59.8 if q%2 else 63.1):
                    horizon.viaduct(g,rng,127,10,6.94,False)
                for j in range(6):
                    with at(g,j*21-51,93,0):
                        horizon.palace(g,rng,23.,14.,-3.687,rng.randint(9,15),j,False)
        quayside.canal(g)
        quayside.curb(c)
        quayside.platforms(c)
        quayside.skyline(g)
        skyrail.build(c)
    c.finish('Canals')
    for i,label in enumerate(sites):
        x=(1 if i%2 else -1)*26
        y=34-34*(i//2)
        with at(g,CX+x,y):
            g.box('Basalt',0,0,-2.155,42,28,4.231)
            # The edge is paved in wet blocks. Tar and iron run to the warehouses.
            # Preserve the sequence used by the existing district generators.
            for _ in range(35*23):rng.randrange(6)
            quayside.forecourt(c,i)
            for t in (-1,1):
                g.box('Brass',0,1.956*t,.004,41.93,.068,.012)
                g.box('Iron',1.967*t,0,.003,.065,27.952,.009)
                for j in range(-5,6):g.box('Brass',2.053*t,j*2.3,.007,.186,.124,.009)
            for v in (-11.8,11.8):
                for d in (-1,1):
                    g.box('Iron',d*3.303,v,2.111,.21,.21,4.35)
                    g.box('Brass',d*3.303,v,3.684,.421,.391,.084)
                    g.box('Window',d*3.303,v,4.07,.346,.37,.683)
                    block(x+d*3.303-.137,y+v-.13,x+d*3.303+.137,y+v+.13)
                g.box('Roof',0,v,4.418,7.06,.407,.99)
                g.box('Brass',0,v,4.953,7.248,.513,.096)
                for d in (-1,1):c.words(label,0,v+.213*d,4.419,0 if d<0 else pi,6.18,.574)
            tone=[(.429,.86,1),(.99,.54,.189),(1,.765,.497),(.22,.791,.983),(1,.059,.103),(.93,.415,.151)][i]
            for dx in (-11.,0.,11.):
                for dy in (-6.4,6.4):
                    lights.append([CX+x+dx,y+dy,3.87,*tone,2403 if i==4 else 1840,10.49])
            for l,b,r,t in (water_market,water_civic,water_nights)[i//2].dress(g,i,c.words):
                assert l<r and b<t,(i,l,b,r,t)
                block(x+l,y+b,x+r,y+t)
            harbour_backs.build(c,i)
        c.finish('Isle'+str(i))
    # Transit objects have independent pivots for the game clock.
    for n in range(6):
        motor(g,n)
        cab_details(c,n)
        g.finish('WdsCab'+str(n),(0,0,0))
    for n in range(3):
        skiff(g,n)
        ship_details(c,n)
        g.finish('WdsBoat'+str(n),(0,0,0))
    for n in range(12):
        fish(g,n)
        g.finish('WdsFish'+str(n),(0,0,0))
    c.city['passages'].append(dict(home=99,id='loft99_1',name='Island ferry',other=-1,level=4,sign=1,
        z=0.,title='',resident=-1,bounds=[CX-45.22,-47.66,CX+45.22,47.66],spawn=[CX-7.65,34.,1.67],
        lift=[CX-7.88,34.,1.38],focus=[CX+7.34,34.,1.31],lights=lights,walls=walls))
