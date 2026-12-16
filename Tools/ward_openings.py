"""Street-level openings. Dimensions in local metres, facing down -Y.
Retain clear headroom through the central aisle. The glazing bars sit outside
the ledge so the objects on the inside of a window are still visible.
"""
from math import pi,sin
from undercroft import arc,at


def portal(room):
    g,i=room.g,room.i
    if room.k==0:
        arc(g,room.trim,1.16,1.39,2.48,.76,.207,-4.46,19)
        arc(g,'Brass',1.136,1.169,2.48,.76,.228,-4.46,19)
        return
    for side in (-1,1):
        g.box(room.dark,side*1.36,-4.48,2.831,.284,.327,.57)
        g.box(room.trim,side*1.36,-4.668,2.82,.148,.051,.464)
    if room.k==1:
        # Mortised lintel, brackets and a roof that stands clear of the sign.
        roof=['Jade','Cypress','Bronze','Roof','Porphyry','Cobalt'][room.d]
        g.box(room.dark,0,-4.537,3.234,3.82,.502,.29,0,.026)
        g.box(room.trim,0,-4.562,3.086,3.32,.498,.081)
        g.box('Brass',0,-4.781,3.058,3.31,.036,.042)
        for side in (-1,1):
            x=side*1.536
            g.beam(room.dark,(x,-4.52,2.475),(x,-5.56,3.015),.112,4)
            g.beam('Brass',(x,-4.55,2.67),(x,-5.324,3.084),.038,6)
            g.box(room.trim,x,-5.063,3.039,.194,1.167,.142)
            g.box('Gold',x,-5.614,3.022,.201,.117,.126)
        # Sheet metal and parallel standing seams.
        depth=[1.03,.97,.78,1.09,1.29,.86][room.d]
        for j in range(11):
            x=(j-5)*.339
            for z,surface in ((3.359,roof),(3.312,room.dark)):
                points=[(x-.17,-4.743,z),(x-.17,-4.743-depth,z-.216),
                        (x+.17,-4.743-depth,z-.216),(x+.17,-4.743,z)]
                g.quad(surface,*(points if surface==roof else points[::-1]))
            g.beam('Brass',(x+.169,-4.743,3.371),(x+.169,-4.743-depth,3.16),.016,5)
        g.box(roof,0,-4.743-depth,3.091,3.767,.114,.158,0,.019)
        g.box('Brass',0,-4.816-depth,3.027,3.79,.058,.043)
        if i in (1,7,13):
            for s in (-1,1):
                x=s*1.55
                g.turn('Bronze',x,-5.69,[(.074,2.811),(.064,3.05)],7)
                g.turn('Window',x,-5.69,[(.035,2.54),(.103,2.648),(.09,2.807)],8)
                g.turn('Iron',x,-5.69,[(.041,2.508),(.089,2.58)],8)
        return
    # Two broad gable stones frame the doorway. The eaves finish above the columns.
    accent=['Cobalt','Wood','Brass','Jade','Bronze','Porphyry'][room.d]
    from ward_fronts import cut
    with at(g,0,-4.318,0,0,True):
        cut(g,room.dark,[(-1.63,2.52),(0,3.17),(1.63,2.52),(1.63,3.384),(-1.63,3.384)],0,.366)
    for s in (-1,1):
        for z,rad,m in ((2.553,.147,room.trim),(2.628,.084,accent),(2.742,.038,'Gold')):
            g.beam(m,(s*1.724,-4.758,z),(0,-4.758,z+.628),rad,5)
        for j in range(4):
            x=s*(1.035+.143*j)
            g.box(accent,x,-4.721,3.172,.113,.088,.326,0,.011)
    g.box('Brass',0,-4.766,3.362,3.798,.098,.084)
    with at(g,0,-4.829,3.189,0,True):
        g.box(accent,0,0,.035,.242,.242,.105,pi/4,.012)
        g.box('Gold',0,0,.096,.094,.094,.026,pi/4)


def opening(room,u,width,s):
    g,i=room.g,room.i
    a=width/2
    material=['Ivory','Cypress','Iron','Roof','Wood','Porphyry'][room.d]
    y=-4.524
    def rail(p,q,r=.035,m=None):
        g.beam(m or material,(u+p[0],y,p[1]),(u+q[0],y,q[1]),r,6)
    def h(z,m=None,r=.037): rail((-a,z),(a,z),r,m)
    def stile(x,m=None,r=.048,top=3.101,low=1.226): rail((x,low),(x,top),r,m)
    def ring(x,z,r,m,t=.052):
        with at(g,u+x,y-.026,z,0,True):
            g.band(m,0,0,r,0,t,.12,24)
    def ribs(n,top=3.10,m=None):
        for j in range(1,n):
            stile(width*(j/n-.5),m,.028,top)
    if i==0: # Separate opening lights for the convalescent gallery.
        for x in (-a/3,a/3):stile(x,r=.075,top=2.65)
        h(2.012,'Jade',.055);h(2.625,'Brass')
    elif i==1: # Vented pharmacy sash.
        for j in range(4):
            g.box('Jade',u,y,2.42+.16*j,width,.125,.109)
        for x in (-a*.65,a*.65): stile(x,'Brass',.04)
        h(2.316,'Ivory',.087)
    elif i==2: # Folded dark shutters with a pair of memorial leaves.
        for d in (-1,1):
            x=u+d*a*.757
            g.box('Cobalt',x,y,2.156,a*.47,.126,1.906,0,.02)
            for z in (1.464,2.775):
                g.box('Brass',x,y-.075,z,a*.44,.039,.038)
        ring(0,2.592,.395,'Ivory')
        rail((0,1.26),(0,2.21),.033,'Bronze')
    elif i==3: # Seed sales through a broad counter under the trellis.
        for d in (-1,1):
            rail((d*a,1.904),(d*.46,2.712),.043)
            rail((d*a*.61,2.124),(0,2.696),.023,'Brass')
        h(2.709)
    elif i==4: # The conservatory.
        ribs(4,m='Cypress');h(2.129);h(2.648)
        for j in (-1,1):rail((j*a,1.241),(0,2.651),.028,'Brass')
    elif i==5:
        for z in (2.212,2.697):h(z,'Wood',.058)
        for j in (-1,0,1):
            ring(j*a*.623,2.454,.216,'Bronze')
    elif i==6: # The heavy flywheel and its split rails.
        ring(0,2.18,.821,'Bronze',.114);ring(0,2.18,.631,'Iron')
        for d in (-1,1):
            rail((d*a,1.246),(d*.56,1.599),.082)
            rail((d*a,3.082),(d*.56,2.758),.082)
            g.beam('Brass',(u+d*.78,y,2.18),(u+d*a,y,2.18),.094,7)
    elif i==7:
        for j in (-1,1):
            x=j*a*.5
            for d in (-1,1):rail((x+d*a*.5,1.227),(x-d*a*.5,3.128),.041,'Bronze')
        stile(0);h(2.185)
    elif i==8:
        # The hour chimes descend in order from one side to the other.
        for j in range(9):
            x=width*(j/10-.4)
            z=1.834+.689*(j if s<0 else 8-j)/8
            g.turn('Brass',u+x,y,[(.044,z),(.044,3.125)],7)
            g.turn('Bronze',u+x,y,[(.064,z-.076),(.074,z+.003)],8)
        h(2.967,'Iron',.063)
    elif i==9:
        for j,m in enumerate(('Roof','Jade','Wine','Canvas','Red')):
            x=u+width*(j*.2-.4)
            drop=(.623,.915,.704,1.17,.801)[j]
            g.box(m,x,y,2.99-drop/2,width*.187,.031,drop)
            g.box('Ivory',x,y-.021,3.042-drop,width*.187,.022,.044)
        h(2.992,'Wood',.068)
    elif i==10:
        for j in range(3):
            x=(j-1)*width/3
            for d in (-1,1):
                rail((x+d*width/6,2.057),(x,2.72),.036)
                rail((x+d*width/6,2.057),(x,1.249),.036)
        h(2.057,'Brass')
    elif i==11:
        for z in (1.746,2.371,2.759): h(z,'Ivory',.047)
        for x in (-.62,.62):stile(a*x,'Roof',.046)
    elif i==12:
        for j in range(-6,7):
            x=width*(j/14)
            rail((x,1.223),(x+.043*sin(j*2.18),3.107),.022,'Wood')
        h(1.57,'Brass');h(2.425,'Brass')
    elif i==13:
        for d in (-1,1):
            stile(a*.57*d,'Wood',.074)
            ribs_start=d*.674*a
            for t in range(3):stile(ribs_start+.12*d*a*t,'Brass',.021)
        h(2.283,'Wood',.071)
        ring(0,2.623,.303,'Brass')
    elif i==14:
        for j in (-1,1):
            ring(j*.57,2.115,.519,'Wood',.105)
            ring(j*.57,2.115,.433,'Brass',.023)
        h(1.566,'Wood',.074);h(2.68,'Wood',.064)
    elif i==15:
        ribs(8,2.609,'Bronze');h(2.613,'Brass',.07)
        h(1.631,'Porphyry',.079)
    elif i==16:
        for d in (-1,1):
            for j in range(5):
                x=(j-2)*.384
                rail((x+.365*d,1.24),(x-.365*d,3.089),.037,'Iron')
        h(2.178,'Brass',.079)
    else:
        # The chapel's pointed twin lights.
        for j in (-1,1):
            x=j*a*.5
            for d in (-1,1):
                stile(x+d*a*.47,'Porphyry',.064,2.369)
                rail((x+d*a*.47,2.369),(x,3.058),.07,'Porphyry')
            ring(x,2.335,.277,'Brass')
            rail((x,1.24),(x,2.054),.028,'Brass')

