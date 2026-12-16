"""Trade-specific floor inlays, overhead fittings and wall furniture for the upper storeys."""
from math import sin, cos, pi, tau
from undercroft import at
import random

def ring(g,m,x,y,z,r,w,vertical=False,N=32):
    def p(t):
        d=r*sin(t)
        return (x+r*cos(t),y if vertical else y+d,z+d if vertical else z)
    for i in range(N):
        g.beam(m,p(tau*i/N),p(tau*(i+1)/N),w,6)

def pavement(g,n,a,b,tone):
    # A study in different kinds of wear. Keep the whole walk clear.
    rng=random.Random(75204+n)
    if n in (1,4,8,13,18):
        # Drain channels in wet rooms. The regulator and bank have
        # measuring scales inlaid in opposite directions around a dial.
        metal='Brass' if n in (8,18) else 'Iron'
        for s in (-1,1):
            x=s*(1.47 if n==8 else 1.22)
            g.box(metal,x,0,.005,.115,2*b-1.48,.011)
            for i in range(34):
                g.box('Black',x,(i-16.5)*(2*b-1.65)/34,.012,.079,.027,.006)
        if n in (8,13,18):
            for r in (.56,.965,1.045):ring(g,metal,0,0,.017,r,.012)
            for i in range(48):
                p=i*tau/48
                g.box('Ivory' if i%4==0 else metal,.877*cos(p),.877*sin(p),.017,.149 if i%4==0 else .064,.03,.014,p)
            if n==8:
                g.beam('Gold',(0,0,.026),(.332,.69,.026),.029,6)
                g.beam('Gold',(0,0,.028),(-.478,.145,.028),.05,6)
            else:
                for j in range(4):
                    g.box(tone,.244*cos(j*pi/2),.244*sin(j*pi/2),.013,.235,.235,.021,pi/4)
        else:
            for j in range(-4,5):
                for k in range(-1,2):
                    if (j+k)%2:
                        g.box('Ivory',k*.518,j*.53,.006,.192,.192,.013,pi/4)
    elif n in (2,3,7,9,12,14,15):
        # Mismatched rugs and frayed edges acquired by different lodgers.
        rugs=[(-1.03,-.625,1.871,3.,.091),(1.341,.776,1.889,2.289,-.093)]
        if n in (2,7,15):rugs=[(0,-.642,2.39,2.248,-.191)]
        if n==9:rugs=[(0,.172,3.284,4.387,-.051)]
        if n==14:rugs=[]
        for j,(x,y,w,l,ang) in enumerate(rugs):
            with at(g,x,y,0,ang):
                g.box(tone if not j else 'Canvas',0,0,.009,w,l,.015)
                for s in (-1,1):
                    for k in range(25):
                        g.box('Ivory',w*.94*(k/24-.5),s*l/2,.012,.026,rng.uniform(.051,.181),.014,rng.uniform(-.085,.085))
                    for k in range(3):
                        g.box(('Canvas','Wine','Brass')[k],s*(w*.5-.045-.046*k),0,.019,.026,l-.049,.007)
                for k in range(-6,7):
                    p=l*k/15
                    g.box(('Jade','Roof','Red','Ivory','Cobalt')[(k+n)%5],0,p,.019,w-.426,.046 if k%3 else .095,.007)
                    if k%2==0:
                        for s in (-1,1):
                            g.box('Ivory',s*w*.217,p,.025,.13,.13,.007,pi/4)
        if n in (2,3,14):
            for j in range(24):
                x,y=rng.uniform(-2.52,2.52),rng.uniform(-1.73,2.13)
                g.box('Ivory' if n==14 else rng.choice(('Lichen','Green','Cypress')),x,y,.042,
                      .122 if n==14 else .045,.197 if n==14 else .099,.009,j*2.654)
                if n==14:g.box('Wine',x,y,.049,.042,.046,.008,j*2.654)
    elif n in (5,11,16):
        for i in range(2,6):ring(g,'Gold' if i%2 else tone,0,0,.021,.284*i,.022)
        for i in range(12):
            t=tau*i/12
            g.box('Brass',1.14*cos(t),1.14*sin(t),.023,.196,.196,.01,t+pi/4)
        for i in range(8):
            t=tau*i/8
            g.box('Ivory' if i%2 else 'Gold',.31*cos(t),.31*sin(t),.019,.348,.142,.018,t)
    else:
        length=2*b-2.028
        w=(1.13,.96,1.38,1.04)[n%4]
        g.box(tone,0,.168,.009,w*2,length,.017)
        for s in (-1,1):
            for x in (w-.122,w-.06):
                g.box('Ivory' if x>w-.1 else 'Brass',x*s,.168,.021,.029,length-.039,.008)
        for j in range(7):
            y=.165+(j-3)*(length-.683)/6
            for s in (-1,1):
                g.box('Ivory' if n==0 else 'Brass',s*w*.524,y,.021,.132,.132,.007,pi/4)
                g.box('Wine',s*w*.524,y,.028,.072,.072,.008,pi/4)

def south(g,n,a,b):
    # span the local y axis with ship ribs, file rails or looms
    rng=random.Random(8190+n)
    if n==9:
        for j in range(-3,4):
            x=j*.724
            if not j: continue
            g.beam('Wood',(x,-b+.235,2.34),(x,b-.235,2.34),.055,8)
            for i in range(10):
                y=-1.87+i*.456
                m=('Cobalt','Wine','Jade','Ivory','Red')[(j+2*i)%5]
                length=rng.uniform(.197,.399)
                g.box(m,x,y,2.34-length/2,.026,.411,length,0,.008)
                g.box('Canvas',x,y,2.40-length,.032,.418,.029)
                for k in range(8):
                    g.box(m,x,y-.178+.05*k,2.327-length,.017,.019,.087)
    elif n==10:
        for j in range(3):
            y=-1.64+j*1.69
            g.beam('Black',(-a+.21,y,2.29),(a-.21,y,2.29),.016,6)
            for i in range(-8,9):
                if not i and j==1:continue
                x=i*(a-.54)/8
                h=rng.uniform(.226,.338)
                g.box('Ivory' if (i+j)%4 else 'Mist',x,y,2.298-h/2,.243,.012,h)
                g.box('Bronze',x,y,2.288,.024,.042,.073)
                for k in range(4):
                    g.box('Iron',x,y-.009,2.221-.029*k,rng.uniform(.063,.191),.009,.008)
    elif n==11:
        # Colored lanterns like a constellation on either side of the school
        for j in range(14):
            x,y=(1 if j%2 else -1)*rng.uniform(.83,2.637),rng.uniform(-1.94,2.259)
            z=rng.uniform(2.079,2.247)
            g.beam('Brass',(x,y,z),(x,y,2.56),.009,6)
            g.turn(('Window','Glow','Opal','Sun')[j%4],x,y,[(.057,z-.107),(.14,z),(.057,z+.119)],7)
            for s in (-1,1):g.box('Bronze',x,y,z+s*.115,.141,.141,.031,pi/4)
    elif n==12:
        # Shallow fan canopy over Hessa's bed and a cut-paper moon chain.
        for i in range(19):
            t=i/18
            g.box('Wine' if i%4 else 'Canvas',2.08+t*(a-2.362),.718,2.224-.252*sin(t*pi),.202,1.663,.091)
        g.beam('Gold',(-2.52,.49,2.375),(.75,.49,2.375),.011,6)
        for i in range(11):
            x=-2.27+i*.281
            z=2.284-.198*sin(pi*i/10)
            g.beam('Brass',(x,.49,z),(x,.49,2.37),.006,4)
            ring(g,'Gold',x,.49,z,.087,.009,True,12)
            g.box('Ivory',x,.49,z,.076,.027,.087)
    elif n==13:
        # Twin overhead drive wheels and their belts to the stamp presses.
        for s in (-1,1):
            x=s*(a-1.053)
            for j in range(3):
                y=(j-1)*1.583
                ring(g,'Iron',x,y,2.135,.34,.041,True,24)
                ring(g,'Brass',x,y-.018,2.135,.269,.023,True,24)
                for k in range(6):
                    p=k*tau/6
                    g.beam('Bronze',(x,y,2.135),(x+.315*cos(p),y,2.135+.315*sin(p)),.033,6)
            g.beam('Brass',(x,-b+.192,2.135),(x,b-.192,2.135),.073,8)
            for j in range(4):
                g.beam('Iron',(s*.45,j*.193,2.405),(x,j*.193,2.405),.026,6)
    elif n==14:
        # Overhead letter carriers with leather slings and wax seals.
        for s in (-1,1):
            for k in (0,1):
                x=s*(1.289+1.363*k)
                for d in (-.12,.12):g.beam('Brass',(x+d,-b+.227,2.334),(x+d,b-.228,2.334),.018,6)
                for j in range(5):
                    y=-1.865+.963*j+rng.random()*.33
                    g.box('Bronze',x,y,2.336,.315,.127,.074)
                    g.box('Wood',x,y,2.16,.331,.218,.264,0,.035)
                    g.box('Canvas',x,y-.115,2.181,.255,.021,.132)
                    g.box('Red',x,y-.136,2.143,.057,.014,.067)
    elif n==15:
        for y in (-1.848,-.941,.941,1.848):
            for s in (-1,1):
                for k in range(12):
                    def p(v):
                        ang=v*pi/24
                        return (s*(a-.253)*sin(ang),y,1.64+.796*cos(ang))
                    g.beam('Wood',p(k),p(k+1),.087,8)
        for x in (-2.351,-1.818,1.814):
            g.beam('Canvas',(x,-2.121,2.243),(x,2.312,2.243),.021,7)
            for j in range(15):
                y=-2+j*.281
                g.beam('Ash',(x,y,2.232),(x+.327,y+.287,2.003),.012,5)
                g.beam('Ash',(x,y,2.003),(x+.327,y+.287,2.232),.012,5)
    elif n in (16,17):
        # Archive rail system, or a coffered courtroom canopy.
        for s in (-1,1):
            if n==16:
                for i in range(6):
                    x=s*(.757+i*.533)
                    g.box('Wood',x,0,2.307,.103,b*2-.521,.213)
                    g.box('Gold',x,0,2.192,.051,b*2-.494,.027)
                for i in range(7):
                    y=rng.uniform(-2.1,2.187)
                    x=s*(.757+(i%6)*.533)
                    g.box('Bronze',x,y,2.101,.155,.341,.197)
                    g.box('Ivory',x,y-.186,2.092,.124,.015,.101)
            else:
                x=s*(a-.319)
                for j in range(7):
                    y=(j-3)*.874
                    for mat,w,z,h in [('Marble',.252,1.293,2.091),('Brass',.328,2.29,.097),('Porphyry',.436,2.379,.098)]:
                        g.box(mat,x,y,z,w,.239,h)
                    g.box('Porphyry',s*a*.5,y,2.369,a-.26,.189,.165)
                    g.box('Gold',s*a*.5,y,2.269,a-.25,.052,.04)
        if n==17:
            for i in range(3):
                g.box('Porphyry',0,(i-1)*.664,2.316,2*a-.648,.292,.211)
    elif n==18:
        # Suspended bead frame running parallel to the vault counter.
        for i in range(6):
            y=1.683+i*.242
            g.beam('Iron',(-a+.23,y,2.149),(a-.23,y,2.149),.017,8)
            for s in (-1,1):
                for j in range(6-i if s>0 else i+1):
                    x=s*(a-.418-j*.287)
                    g.turn(('Brass','Ivory','Cobalt')[i%3],x,y,[(.065,2.036),(.128,2.156),(.065,2.261)],10)

