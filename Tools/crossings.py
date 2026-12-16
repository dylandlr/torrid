"""Six approaches along Bell Street. Timber trestle, assay house, bell cage,
dye rack, winter garden and a pointed stone arch. All geometry in metres.
"""
from math import pi, tau, sin, cos
from undercroft import at

def spans(c):
    g,box,turn,band,beam=c.g,c.box,c.turn,c.band,c.beam
    def ribbon(m,points,r,n=8):
        for a,b in zip(points,points[1:]): beam(m,a,b,r,n)
    def ring(m,x,y,z,r,w=.065,count=30):
        with at(g,x,y,z,0,True):
            band(m,0,0,r,-w/2,w,w,count)
    def board(y,z,label,wood):
        for s in [-1,1]:
            x=s*3.86
            box(wood,x,y,z,2.64,.137,.57,0,.035)
            for k in [-1,1]:
                box('Brass',x,y,z+.264*k,2.64,.168,.044)
                box('Gold',x+1.281*k,y,z,.054,.169,.553)
                beam('Iron',(x+k*1.03,y,z+.28),(x+k*1.03,y,6.52),.028)
            c.words(label,x,y-.081,z,0,2.33,.284)
            c.words(label,x,y+.081,z,pi,2.33,.284)
    for i,y in enumerate(range(-40,41,16)):
        column=['Wood','Marble','Iron','Porphyry','Roof','Ivory'][i]
        base=['Iron','Bronze','Basalt','Stone','Cypress','Marble'][i]
        accent=['Roof','Jade','Brass','Wine','Green','Cobalt'][i]
        for s in [-1,1]:
            x=5*s
            for t in [-1,1]:
                v=y+1.65*t
                c.wall(x,v,1,1)
                turn(base,x,v,[(.55,.013),(.55,.21),(.466,.31),(.473,.8),(.51,.85),(.43,.96)],8)
                if i in (0,2,4):
                    for p in [-1,1]:
                        box(column,x+p*.196,v,3.576,.314,.476,5.645,0,.032)
                    for z in [1.2,1.44,4.3,5.77,6.1]:
                        box('Brass',x,v,z,.792,.556,.104,0,.012)
                else:
                    turn(column,x,v,[(.384,.88),(.428,1.01),(.352,1.34),(.311,5.81),(.416,5.92),(.5,6.29)],14)
                    for k in range(8):
                        angle=tau*k/8
                        beam(accent,(x+.348*cos(angle),v+.348*sin(angle),1.25),
                             (x+.308*cos(angle),v+.308*sin(angle),5.91),.034,6)
                for z in [1.,5.98,6.26]:band('Gold',x,v,.475,z,.114,.072,14)
                box(base,x,v,6.49,1.062,.953,.352,0,.061)
                if i in (1,3,5):
                    turn('Brass',x,v,[(.38,6.61),(.27,6.91),(.196,7.15),(.056,7.72)],9)
                    c.ball('Window',x,v,7.36,.182)
                else:
                    for k in [-1,1]:
                        beam(base,(x,v,4.92),(x-s*1.37,v+k*.06,6.53),.101,6)
            box(column,x,y,6.36,.48,3.51,.49)
            # Recessed side panels alternate between watch emblems and sail cloth.
            if i%2:
                for p in range(6):
                    q=-1.236+p*.482
                    height=2.15+.31*sin(pi*p/5)
                    box(accent,x,y+q,6.22-height/2,.103,.48,height)
                    box('Gold',x,y+q,6.4-height,.14,.465,.058)
            else:
                for p in [-1,1]:
                    beam(column,(x,y+1.58*p,6.16),(x,y,4.8),.085)
                c.ball('Window',x,y,4.76,.194)
        board(y-1.7,4.95,['Ferry Steps','Fare Street','Bell Foundry','Roll School','Low Gardens','High Ward'][i],['Cobalt','Wine','Black','Velvet','Jade','Cobalt'][i])
        for t in [-1,1]:
            v=y+1.65*t
            if i==0:
                # Upturned bow with suspended line and teak trestle.
                box('Wood',0,v,6.55,11.22,.39,.365)
                for k in range(-7,8):
                    u=k*.745
                    z=7.19+.041*u*u
                    beam('Roof',(u,v,6.54),(u,v,z),.078)
                    if k>-7:
                        beam('Gold',(u-.745,v,7.19+.041*(u-.745)**2),(u,v,z),.098)
                for s in [-1,1]:
                    beam('Wood',(s*4.46,v,6.74),(s*5.79,v,8.97),.205)
                    c.ball('Window',5.79*s,v,9.03,.26)
                    ribbon('Iron',[(s*5.83*a/14,v,7.47+1.66*(a/14)**2) for a in range(15)],.032)
            elif i==1:
                # Assay scales with a shallow stone pediment.
                box('Marble',0,v,6.55,10.76,.49,.63,0,.09)
                for s in [-1,1]:
                    beam('Ivory',(s*5.27,v,6.96),(0,v,9.84),.274,8)
                    for k in range(1,8):
                        x=.59*k*s
                        box('Jade',x,v,7.17,.53,.306,.58)
                        beam('Bronze',(x,v,7.21),(x,v,9.78-.54*abs(x)),.064,6)
                    for p in [-1,1]:
                        beam('Gold',(1.58*s,v,8.64),(1.58*s+p*.51,v,7.87),.029)
                    turn('Gold',s*1.58,v,[(.074,7.66),(.51,7.85),(.521,7.9)],14)
                beam('Gold',(-2,v,8.64),(2,v,8.64),.054)
                beam('Gold',(0,v,7.27),(0,v,9.2),.13)
            elif i==2:
                for z in [7.21,8.51,9.04]:
                    box('Iron',0,v,z,10.68,.32,.284)
                for s in [-1,1]:
                    for k in range(4):
                        x=(1.8+.912*k)*s
                        beam('Bronze',(x,v,6.54+(k%2)*1.99),(x+s*.912,v,8.53-(k%2)*1.99),.136,7)
                    for k in range(3):
                        ring('Brass',s*(2.39+k*.98),v,7.91,.418,.118,16)
                    beam('Iron',(s*5,v,6.29),(s*5,v,10.85),.245)
                    beam('Roof',(s*5.3,v,9.61),(0,v,11.28),.214)
                ring('Gold',0,v,9.97,1.,.164)
            elif i==3:
                for level in range(3):
                    curve=[(k*.438,v,8.78+.75*level+.016*k*k) for k in range(-12,13)]
                    ribbon('Wood',curve,.111)
                for s in [-1,1]:
                    beam('Porphyry',(s*4.99,v,6.3),(s*5.27,v,12.77),.184)
                    for k in range(4):
                        x=(2.86+k*.57)*s
                        h=3.43+.48*cos(k*.93)
                        z=8.78+.084*x*x
                        for m in range(8):
                            u=(m-3.5)*.062
                            box(['Roof','Velvet','Canvas','Wine'][k],x+u,v+.06*sin(18*u),z-h/2,.065,.082,h)
                            box('Brass',x+u,v+.06*sin(18*u),z-h+.148,.066,.106,.06)
            elif i==4:
                for offset in [0,.34,.68]:
                    ribbon('Roof' if offset else 'Gold',[(5*cos(pi*n/26),v,6.59+(4.3+offset)*sin(pi*n/26)) for n in range(27)],.105)
                for k in range(1,13):
                    a=pi*k/13
                    ring('Brass',4.37*cos(a),v,6.57+3.64*sin(a),.42,.049,14)
                    c.ball('Lime' if k%2 else 'Window',4.37*cos(a),v,6.57+3.64*sin(a),.123,7)
            else:
                for s in [-1,1]:
                    for k in range(14):
                        def pos(t):return (s*5*(1-t**1.79),v,6.44+6.94*t)
                        beam('Marble' if k%2 else 'Ivory',pos(k/14),pos((k+1)/14),.384,8)
                    for k in range(3):
                        x=s*(4.01-k*.71)
                        beam('Brass',(x,v,6.62),(x,v,9.25+k*.91),.073)
                ring('Jade',0,v,10.28,1.42,.176)
                for k in range(6):
                    a=k*pi/3
                    ring('Gold',.78*cos(a),v,10.28+.78*sin(a),.51,.086,16)
                c.ball('Window',0,v,10.28,.38)
        if i in (0,3,4):
            for k in range(-6,7):
                x=k*.76
                z=[7.32+.041*x*x,0,0,8.9+.084*x*x,6.64+4.61*max(0,1-(x/5)**2)**.5,0][i]
                beam('Bronze',(x,y-1.75,z),(x,y+1.75,z),.076)
        if i==2:
            box('Iron',0,y,8.79,.46,3.61,.43)
            for s in [-1,1]:
                box('Iron',s*1.16,y,8.45,.19,.54,.95)

def moving(c):
    # Suspended at the axle. The clapper and the shell have separate periods.
    c.turn('Bronze',0,0,[(1.14,-2.16),(1.19,-2.01),(.921,-1.72),(.77,-1.43),(.62,-.62),(.506,-.47),(.16,-.36),(.14,-.11)],32)
    for r,z in [(1.23,-2.12),(.891,-1.66),(.67,-.84),(.649,-.72)]:
        c.band('Gold',0,0,r,z,.082,.074,32)
    c.box('Wood',0,0,0,2.45,.371,.328)
    c.g.finish('WdsBell',(0,342,8.18))
    c.beam('Iron',(0,0,-.23),(0,0,-2.25),.094)
    c.ball('Brass',0,0,-2.46,.264,14)
    c.g.finish('WdsToll',(0,342,8.18))
    # Small slatted wheels on the winter-garden arch catch the prevailing wind.
    for side in (-1,1):
        with at(c.g,0,0,0,0,True):
            c.band('Brass',0,0,.92,-.03,.058,.061,26)
            for k in range(9):
                a=k*tau/9
                c.box('Roof' if k%3 else 'Ivory',.527*cos(a),.527*sin(a),0,.706,.168,.068,a+.325)
            c.turn('Gold',0,0,[(.19,-.15),(.243,.11),(.111,.32)],14)
        c.g.finish('WdsMill'+str(int(side>0)),(side*5,372.09,6.62))

