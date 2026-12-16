"""High bank, water stairs and the steam road. Distances are in metres."""
from math import sin,cos,tau,pi
from random import Random
from undercroft import at,arc
from horizon import slit

# Use the project's existing PBR libraries and give the road and its fittings
# separate material scales. Names become the Blender project's material slots.
def ink(c):
    for name,tone,rough,metallic,glow,style,span in (
        ('Bitumen','484649',.57,.035,0,6,3.46),
        ('Pitch','303035',.39,.04,0,6,2.81),
        ('Char','33343b',.68,.01,0,0,2.3),
        ('Rind','626063',.59,.03,0,6,2.51),
        ('Limewash','cfbc92',.66,.02,0,0,1.52),
        ('Ochre','c58a39',.58,.05,0,0,1.24),
        ('Quarry','665f56',.55,.05,0,7,2.03),
        ('Dusk','4d5354',.47,.09,0,7,1.93),
        ('Silt','65615a',.68,.01,0,0,1.72),
        ('Shore','484948',.51,.06,0,0,1.51),
        ('Wet','353b3a',.165,.09,0,6,2.12),
        ('Drain','242d30',.31,.67,0,1,1.76),
        ('Enamel','112a35',.26,.57,0,2,2.05),
        ('Deep','112e35',.17,.38,0,2,6.37),
        ('SeaGlass','22515a',.18,.5,0,2,7.43),
        ('Smoke','526472',.56,.1,0,0,5.14),
        ('Frost','78bcc9',.34,.38,.69,2,3.46),
        ('Tungsten','efad62',.47,.23,.92,2,1.94),
        ('Quench','806651',.6,.09,0,6,1.86),
        ('Berry','953628',.42,.04,0,0,1.84)):
        if name in c.paints:continue
        c.paints[name]=(tone,rough,metallic,glow,style,span)
        m=c.bpy.data.materials.new(name)
        m.diffuse_color=tuple((u/255)**2.2 for u in bytes.fromhex(tone))+(1.,)
        m.roughness=rough;m.metallic=metallic
        m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF')
        for key,value in [('Base Color',m.diffuse_color),('Roughness',rough),('Metallic',metallic),
                          ('Emission Color',m.diffuse_color),('Emission Strength',glow)]:
            p.inputs[key].default_value=value

def rect(g,mat,x,y,w,d,z):
    w*=.5;d*=.5
    g.quad(mat,(x-w,y-d,z),(x+w,y-d,z),(x+w,y+d,z),(x-w,y+d,z))

def cover(g,x,y,z,r,kind):
    g.turn('Drain',x,y,[(r,z),(r,z+.007)],16)
    g.band('Bronze' if kind else 'Iron',x,y,r-.014,z+.007,.036,.008,16)
    for k in range(-3,4):
        g.box('Iron',x+k*r*.203,y,z+.014,r*.094,r*(1.38-.058*k*k),.009)
    for k in range(6):
        t=k*tau/6
        rect(g,'Brass',x+.86*r*cos(t),y+.86*r*sin(t),.032,.032,z+.019)

def lettering(c,text,x,y,w,h,z=.015,yaw=0):
    # A paint stencil lies on the road rather than facing traffic vertically.
    g=c.g
    p=len(g.v)
    c.words(text,0,0,0,0,w,h)
    for i in range(p,len(g.v)):
        a,b,t=g.v[i]
        g.v[i]=(x+a*cos(yaw)-t*sin(yaw),y+a*sin(yaw)+t*cos(yaw),z-b)

def forecourt(c,n):
    """Setts are open-backed. The continuous bed supports the narrow gaps."""
    g=c.g
    rng=Random(518+n)
    g.box('Drain',0,0,-.027,42,28,.034)
    # Broken joint coursing with flush repairs and stone drain channels.
    palette=(('Dusk','Shore','Shore','Dusk'),('Silt','Quarry','Quarry','Quench'),
             ('Quarry','Quarry','Silt','Dusk'),('Shore','Dusk','Dusk','Quarry'),
             ('Quench','Shore','Quarry','Quench'),('Dusk','Shore','Wet','Shore'))[n]
    for j in range(46):
        y=(j-22.5)*28/46
        x=-21.
        while x<20.999:
            step=rng.choice((.851,1.07,1.247,1.421)) if x>-20.9 else (.55 if j%2 else 1.1)
            if x+step>20.5:step=21-x
            centre=x+step*.5
            mat=rng.choice(palette)
            if abs(y)<2.02 or abs(centre)<2.07:mat=rng.choice(('Pitch','Bitumen','Bitumen','Char'))
            if abs(centre)>20.3 or abs(y)>13.35:mat='Wet'
            z=rng.uniform(-.002,.0005)
            rect(g,mat,centre,y,step-.013,28/46-.009,z)
            if rng.random()<.105:
                size=rng.uniform(.015,.057)
                g.quad('Drain',(x+.006,y-.3,z+.001),(x+size,y-.3,z+.001),(x+.006,y-.3+size,z+.001))
            x+=step
    for s in (-1,1):
        for y in (-8.842,7.883):
            cover(g,s*1.527,y,.001,.263,False)
        for x in (-13.7,13.7):
            cover(g,x,s*1.316,.001,.335,True)
        for i in range(27):
            x=(i-13)*1.51
            if abs(x)<2.61:continue
            rect(g,'Shore',x,s*2.184,1.494,.251,.008)
            if i%3==1:
                rect(g,'Black',x,s*2.189,.69,.216,.011)
                for j in range(8):
                    rect(g,'Iron',x+.083*(j-3.5),s*2.189,.023,.232,.016)
        for k in range(11):
            v=(k-5)*.33
            rect(g,'Limewash' if k%5 else 'Ochre',v,3.862*s,.152,1.022,.009)
        for j in range(13):
            for t in (-1,1):
                x=s*rng.uniform(2.53,19.53);y=t*rng.uniform(2.28,3.076)
                for k in range(rng.randint(2,6)):
                    a=rng.uniform(0,tau);w=rng.uniform(.016,.071)
                    u=x+.167*cos(a);v=y+.134*sin(a)
                    g.quad(rng.choice(('Char','Ash','Quarry','Quench')),
                           (u-w,v,.005),(u+w,v-.64*w,.006),(u+w*.52,v+w*.71,.007))
    # District delivery arrows, worn at the edges.
    for t in (-1,1):
        with at(g,t*6.812,0,0,pi/2 if t<0 else -pi/2):
            rect(g,'Limewash',0,-.297,.127,.81,.006)
            g.quad('Limewash',(-.326,0,.006),(.326,0,.006),(0,.484,.006))

def zebra(g,x,y,w,rng):
    # Laundered stone crossing strips with spalled edges. Flat, no wheel bumps.
    for j in range(11):
        u=x+(j-5)*w/11
        sz=w/11*.557
        a=y-rng.uniform(.721,.809);b=y+rng.uniform(.716,.793)
        form='Ochre' if j in (0,10) else 'Limewash'
        g.quad(form,(u-sz*.5,a,.012),(u+sz*.5,a+.032,.012),
               (u+sz*.5,b,.012),(u-sz*.5,b-.023,.012))
        for i in range(6):
            v=rng.uniform(a,b);t=u+sz*rng.uniform(-.56,.56);s=rng.uniform(.017,.111)
            g.quad('Bitumen',(t-s,v,.016),(t+s,v-.027,.016),(t+s*.34,v+.034,.016))
    for s in (-1,1):
        rect(g,'Limewash',x,y+s*1.27,w-.22,.116,.012)

def curb(c):
    g=c.g;rng=Random(5603)
    for s in (-1,1):
        # Quayside steam road. Each carriageway has pull-ins beside the gates.
        for k in range(90):
            v=(k-44.5)*1.203
            if min(abs(v-y) for y in (-34,0,34))<2.88:continue
            g.box('Silt' if k%3 else 'Quarry',s*52.94,v,.045,.237,1.192,.09,0,.018)
            if k%7==0:
                rect(g,'Char',s*52.468,v,.47,.917,.006)
                for j in range(8):rect(g,'Iron',s*52.468,v+.103*(j-3.5),.41,.041,.011)
        for center in (-34,0,34):
            for side in (-1,1):
                zebra(g,s*49.211,center+side*3.98,6.238,rng)
                cover(g,s*51.392,center+side*8.77,.001,.356,True)
                lettering(c,str(30),s*49.25,center+side*6.854,1.54,.948,.014,pi if side>0 else 0)
        for k in range(43):
            v=(k-21)*2.431
            if min(abs(abs(v-y)-4) for y in (-34,0,34))<1.45:continue
            for q in (46.113,52.437):
                rect(g,'Ochre' if q>50 else 'Limewash',q*s,v,.065,2.371,.009)
        for n in range(3):
            y=(1-n)*34
            if not s>0:
                with at(g,0,y,0,pi/2):
                    for t in (-1,1):
                        zebra(g,0,t*7.48,3.5,rng)
    # Inlaid seam around each cast iron tram crossing, beyond the driver camera.
    for s in (-1,1):
        for x in range(-44,46,2):
            for v in (48.437,54.35):
                rect(g,'Limewash',x,s*v,1.919,.073,.007)

def canal(g):
    # Ashlar retaining courses and painted draft marks. Geometry is behind
    # the launch limit on both banks, including all raised copper fittings.
    rng=Random(748)
    for s in (-1,1):
        for centre in (-34,0,34):
            with at(g,s*5,centre,0,-s*pi/2):
                for row in range(6):
                    z=-.343-row*.543
                    for i in range(17):
                        a=-14+i*1.75-.875*(row%2)
                        a,b=max(a,-14.),min(a+1.74,14.)
                        if b-a<.15:continue
                        m=rng.choice(('Wet','Drain','Shore')) if row>=4 else rng.choice(('Dusk','Quarry','Silt'))
                        slit(g,m,(a+b)*.5,-.019,z-.266,b-a,.53)
                for v in (-1.07,-2.611,-3.125):
                    g.box('Drain',0,-.037,v,28,.044,.071)
                for u in (-11.74,10.945):
                    g.box('Iron',u,-.054,-1.738,.493,.037,3.14)
                    for i in range(14):
                        g.box('Ochre' if i%5==0 else 'Limewash',u+.038,-.079,-.33-i*.21,
                              .301 if i%5==0 else .143,.014,.049)
                for u in (-9,-6,6,9):
                    g.box('Wood',u,-.058,-1.711,.292,.057,3.183)
                    for t in (-.41,-2.33):
                        g.box('Bronze',u,-.081,t,.331,.016,.129)
                for t in (-1,1):
                    for j in range(8):
                        v=t*(3.1+j*1.404)
                        g.box('Quarry' if j%2 else 'Dusk',v,.021,-.076,1.389,.177,.12)
        for y in (-17,17):
            with at(g,s*26,y):
                for k in (-1,1):
                    with at(g,0,k*3,0,pi if k<0 else 0):
                        for row in range(5):
                            for j in range(20):
                                slit(g,'Dusk' if (row+j)%3 else 'Shore',(j-9.5)*2.094,-.022,
                                     -3.304+.65*row,2.077,.635)
                        for x in range(-19,20,4):
                            g.box('Drain',x,-.041,-1.699,.311,.051,3.22)
    # Water level ripples are elongated broken strokes in the lee of the sea wall.
    for i in range(572):
        u=rng.uniform(3.486,4.93)*rng.choice((-1,1))
        y=rng.uniform(-47,47)
        rect(g,rng.choice(('Enamel','Deep','SeaGlass','SeaGlass','Roof')),
             u,y,rng.uniform(.012,.096),rng.uniform(.152,1.082),-3.287+rng.uniform(.021,.031))

def shaft(g,rng,kind,h,w):
    # Deep shop-house shafts, with setback upper storeys and a service core.
    skin=('Shore','Smoke','Lichen','Cobalt','Silt','Slate')[kind%6]
    glaze=('Enamel','Deep','SeaGlass','Cobalt')[kind%4]
    rib=('Bronze','Iron','Shore','Dusk')[kind%4]
    for u,v,cut in ((-.183,.183,-.048),(.243,-.083,-.141)):
        g.box(skin,u*w,v*w,h*(.5+cut)-2,.712*w,.784*w,h*(1+2*cut)+4)
    g.box(skin,0,0,h*.5-2,.72*w,.69*w,h+4)
    # Four fronts, separately fenestrated. Silhouettes remain legible down to the water.
    for q in range(4):
        with at(g,yaw=q*pi/2):
            edge=(-.475,-.534,-.584,-.548)[q]*w
            g.box(rib,0,edge,h*.392,.641*w,.17*w,h*.784)
            for s in (-1,1):
                x=s*w*.304
                g.box(rib,x,edge-w*.113,h*.423,w*.067,w*.101,h*.846)
                g.box('Brass' if kind%2 else 'Smoke',x,edge-w*.166,h*.446,.173,.173,h*.772)
            slit(g,glaze,0,edge-w*.093,0,w*.562,h*.776)
            for k in range(1,int(h*.76/3.55)):
                z=k*3.55
                slit(g,'Smoke' if k%4==0 else rib,0,edge-w*.105,z,w*.536,.282)
                for j in range(5):
                    if rng.random()<.51:continue
                    m=rng.choices(('Frost','Tungsten','Slate','Quarry','Black'),(1,2,5,3,5))[0]
                    slit(g,m,(j-2)*w*.101,edge-w*.107,z+.815,w*.082,1.48)
            g.box('Frost' if kind%2==1 else 'Tungsten',0,edge-w*.099,h*.769,.571*w,.17,.269)
            g.box(rib,0,-w*.367,h*.846,.711*w,.63,h*.217)
            for j in range(5):
                g.box(glaze,(j-2)*w*.132,-w*.401,h*.86,.076*w,.183,h*.177)
    for v in (.53,.766,.953):
        w0=w*(1.19 if v<.8 else .782)
        g.box('Iron',0,0,h*v,w0,w0,.587)
        g.box('Bronze',0,0,h*v+.363,w0+.31,w0+.31,.221)
    if kind%3==0:
        g.turn('Bronze',0,0,[(w*.293,h),(w*.198,h+4.13),(w*.117,h+5.41),(.21,h+11.75)],12)
        g.band('Window',0,0,w*.217,h+3.854,.064,.271,12)
    elif kind%3==1:
        for s in (-1,1):
            g.box('Iron',w*.21*s,0,h+.917,w*.193,w*.62,4.421)
            g.box('Frost',w*.21*s,0,h+3.392,w*.153,w*.562,.35)
        g.beam('Brass',(-w*.21,0,h+2.013),(w*.21,0,h+2.013),.183,6)
    else:
        for j in range(3):
            u=.216*w*(j-1)
            g.turn('Drain',u,0,[(1.18,h),(1.03,h+6+j*1.61)],9)
            g.band('Gold',u,0,1.143,h+5+j*1.61,.142,.393,9)
    g.beam('Iron',(0,0,h),(0,0,h+16),.144,6)
    g.turn('Sun',0,0,[(.206,h+16),(.236,h+16.37)],7)

def crown(g):
    # The needle above the condensers is a navigational landmark.
    for z,w in ((66,6.51),(75,5.041),(89,3.727)):
        g.turn('Cobalt',0,0,[(w,0),(w,z-7),(w*.862,z-4),(w*.846,z)],10)
        g.band('Bronze',0,0,w+.68,z-6,.72,.55,16)
        g.band('Tungsten',0,0,w+.23,z-5.39,.381,.27,16)
    g.turn('Brass',0,0,[(2.251,89),(1.268,98),(.116,111)],12)
    for k in range(10):
        with at(g,yaw=k*tau/10):
            g.beam('Dusk',(5.1,0,45),(10.72,0,69),.51,7)
            g.beam('Iron',(10.72,0,69),(4.02,0,85),.31,7)
            g.beam('Gold',(5.67,0,72),(2.04,0,93),.231,7)
            g.box('Frost',10.72,0,69.37,.684,.84,2.01)
            g.box('Shore',6.17,0,25.18,3.91,3.72,55.57)
            g.box('Bronze',8.172,0,26.87,.167,.403,52.46)
    for z,r in ((62,9.811),(67,11.42),(70.53,11.58),(78.36,8.14)):
        g.band('Bronze',0,0,r,z,1.647,.94,40)
        g.band('Frost',0,0,r-.076,z+.941,.724,.283,40)
    g.turn('Window',0,0,[(.42,110.92),(.155,112.21)],9)

def skyline(g,ward=False):
    # The crater lies west of the harbour, so its taller buildings are on
    # the upper rim. Neither set of distant towers closes the axes of travel.
    rng=Random(431 if ward else 5208)
    for q in range(4):
        with at(g,yaw=q*pi/2):
            count=3 if ward else 5
            for k in range(count):
                u=(k-(count-1)*.5)*(41 if ward else 32)+rng.uniform(-7,8)
                v=(142+3*q if ward else 109)+rng.uniform(1,8)
                if ward and q==3:continue
                if not ward and q==1:v=109+3.1*(k%3)
                h=rng.uniform(79,121) if ward else rng.uniform(51,98)
                if q==0 and k==count-2:
                    with at(g,u,v,27 if ward else 0):crown(g)
                else:
                    with at(g,u,v,0):shaft(g,rng,k+q,h,rng.uniform(10.3,16.18))
            if not ward and q in (0,2,3):
                for j in (-1,1):
                    with at(g,j*52,159,0):shaft(g,rng,q,126+6*q,22)
                with at(g,0,159,0):
                    for z in (79.+q*4,83.+q*4):
                        g.box('Dusk',0,0,z,104,6.03,.612)
                    g.box('SeaGlass',0,0,81+q*4,104,5.7,3.96)
                    for k in range(-12,13):
                        g.box('Bronze',k*4,0,81+q*4,.441,6.081,4.92)

def platforms(c):
    g=c.g
    for s in (-1,1):
        for k in range(3):
            y=(1-k)*34
            # High-sided signal kiosks are outside the driving and walking envelopes.
            with at(g,s*56.51,y,0,-s*pi/2):
                g.box('Dusk',0,0,2.51,5.58,1.21,5.358)
                g.box('Enamel',0,-.66,2.72,5.032,.232,3.667)
                for t in (-1,1):
                    g.box('Bronze',2.515*t,-.807,3.081,.216,.304,5.816)
                    g.box('Frost',t*2.53,-.983,3.57,.085,.056,4.051)
                    for j in range(4):
                        g.box('Tungsten',t*(.73+.411*j),-.832,1.71,.276,.131,.5)
                g.box('Black',0,-.583,5.27,6.027,2.293,.287)
                g.box('Gold',0,-1.737,5.317,6.18,.12,.177)
                c.words(('NORTH PIER','MIDWAY','LOW GATE')[k],0,-.812,3.355,0,4.251,.593)
                c.words('O'+str(2*k+(1 if s<0 else 2)),0,-.82,2.285,0,1.197,.59)
                g.turn('Bronze',0,0,[(.814,5.416),(.752,6.63),(.113,7.927)],10)
                g.turn('Window',0,0,[(.255,7.918),(.238,8.544)],8)
    # An occupied transit arcade closes the view beneath the outlying viaducts.
    for q in range(4):
        with at(g,yaw=q*pi/2):
            y=64.921 if q%2==0 else 62.571
            g.box('Shore',0,y,1.92,119.,4.01,11.372)
            for i in range(-4,5):
                x=12.7*i
                with at(g,x,y-2.097):
                    slit(g,'Black',0,-.036,.003,10.86,4.11,True)
                    for j in range(-4,5):
                        slit(g,('Enamel','Deep','Frost','SeaGlass','Tungsten','Deep')[(q+3*i+j)%6],
                             j*1.05,-.131,.88,.934,2.794)
                    g.box('Bronze',0,-.139,4.192,10.64,.38,.318)
                    for k in range(-1,2):
                        slit(g,'Window',k*1.711,-.214,4.9,1.583,.508)
