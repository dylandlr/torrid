"""Six elevated trade crossings, framed by the two actual buildings on the lane.
All ground detail is inlaid. The pedestrian clearance beneath the lowest chain exceeds 3 m.
"""
from math import sin,cos,tau,pi
from undercroft import at

def span(g,words,d):
    x=19.5*(1 if d%2 else -1)
    toward=-1 if (3*d+1)%4<2 else 1
    y=32-32*(d//2)+toward*6.61
    b,t,h,r=g.box,g.turn,g.band,g.beam
    names=['Splint Lane','Pollen Cut','Pin Alley',"Pip’s Passage",'Linn Lane','Notary’s Cut']
    back=['Cobalt','Green','Black','Wine','Roof','Cobalt'][d]
    gloss=['Mist','Window','Brass','Jade','Ivory','Gold'][d]
    # Letters face both directions so the name is readable on the return trip.
    with at(g,x,y):
        b(back,0,0,3.69,3.24,.158,.594,0,.038)
        for z in (3.42,3.96): b('Brass',0,0,z,3.37,.188,.054)
        for side in (-1,1):
            u=side*1.39
            r('Bronze',(u,0,3.94),(u,0,4.96),.026,7)
            b('Gold',side*1.52,0,3.69,.093,.2,.58)
            t(gloss,u,0,[(.032,3.15),(.118,3.3),(.079,3.4)],7)
        # Copper identifiers set into the paving. The six designs also differ by count.
        for j in range(d+1):
            u=(j-d*.5)*.385
            b('Bronze',u,0,.028,.243,.243,.015,pi/4)
            b(back,u,0,.04,.179,.179,.014,pi/4)
            b('Ivory',u,0,.051,.088,.088,.011,pi/4)
        for v in (-.29,.29):b('Brass',0,v,.033,2.7,.034,.016)
        if d==0:
            # The hospital's glazed bypass for attendants on night duty.
            for j in (-1,1):
                b('Marble',0,0,4.82+(j+1)*1.08,6.76,2.67,.246,0,.054)
                b('Cobalt',0,1.17*j,5.92,6.64,.11,2.21)
                for i in range(-3,4):
                    b('Window' if i%3 else 'Mist',.85*i,j*1.24,5.98,.72,.064,1.56)
                    b('Ivory',.85*i,j*1.311,6.24,.795,.064,.058)
                    b('Ivory',.85*i,j*1.302,5.98,.054,.083,1.58)
                b('Roof',0,1.29*j,7.26,6.87,.166,.303)
            for v in (-.7,.7):
                r('Ivory',(-3.5,v,4.48),(3.5,v,4.48),.149,10)
                for i in range(-3,4):r('Bronze',(i-.052,v,4.48),(i+.052,v,4.48),.204,10)
        elif d==1:
            # A trellis carrying training vines and pear-shaped lanterns.
            for v in (-.86,0,.86):b('Wood',0,v,4.92,6.87,.14,.165)
            for i in range(-6,7):
                u=i*.475
                b('Lichen',u,0,5.1,.125,2.36,.225)
                for k in range(15):
                    a=tau*k/15
                    w=u+.29*cos(a);v=1.13+.22*sin(a*3);z=5.3+.31*sin(a)+.13*cos(i*k*.8)
                    b(('Green','Cypress','Lime')[k%3],w,(-1 if i%2 else 1)*v,z,.225,.14,.19,a)
                if i%2==0:
                    r('Wood',(u,-.86,4.92),(u,-.86,4.47),.018)
                    t('Window' if i==0 else 'Canvas',u,-.86,[(.02,4.16),(.122,4.22),(.15,4.32),(.062,4.48)],8)
        elif d==2:
            # Belt drive. A large toothed flywheel and a smaller return pulley.
            for v in (-.31,.31):
                b('Iron',0,v,4.89,6.9,.19,.27)
                for j in range(-3,4):
                    r('Bronze',(j-.52,v,4.98),(j,v,5.64),.042,6)
                    r('Bronze',(j+.52,v,4.98),(j,v,5.64),.042,6)
                b('Iron',0,v,5.64,6.9,.19,.123)
            for u,a in ((-.92,1.02),(1.3,.59)):
                with at(g,u,-.65,5.37,0,True):
                    h('Brass',0,0,a,0,.14,.17,32)
                    for i in range(24):
                        k=tau*i/24
                        b('Gold',1.079*a*cos(k),1.079*a*sin(k),0,.176,.093,.18,k)
                        if i%3==0:r('Bronze',(0,0,0),(a*cos(k),a*sin(k),0),.057)
                    t('Iron',0,0,[(.22,-.38),(.22,.19),(.14,.24)],9)
            for v in (-1,1):r('Wood',(-.92,-.749,5.37+v*1.01),(1.3,-.749,5.37+v*.594),.059)
        elif d==3:
            # A drying loft. The curved hem of each hanging length follows its own slack.
            b('Wood',0,0,4.93,6.77,.18,.19)
            for j in range(-4,5):
                v=j*.456
                r('Bronze',(-3.29,v,5.27),(3.29,v,5.27),.026)
                u=-2.56 if j%2==0 else 2.56
                hue=('Jade','Cobalt','Ivory','Wine','Canvas')[j%5]
                for i in range(8):
                    z=5.21-i*.26
                    b(hue,u+.08*sin(i*1.51+j),v,z,.116,.427,.289)
                b('Gold',u+.08*sin(10.57+j),v,3.44,.129,.43,.067)
        elif d==4:
            # Inverted hull salvaged from a retired ferry, complete with frames.
            b('Wood',0,0,4.86,6.78,.216,.177)
            for j in range(-8,9):
                a=pi*j/18
                u=3.53-.98*(abs(j)/8)**3
                r('Roof' if j%3 else 'Bronze',(-u,1.12*sin(a),4.97+cos(a)),(u,1.12*sin(a),4.97+cos(a)),.119,6)
            for j in range(-2,3):
                for k in range(12):
                    a,c=k*pi/12,(k+1)*pi/12
                    r('Brass',(j*1.13,1.24*cos(a),4.96+1.13*sin(a)),(j*1.13,1.24*cos(c),4.96+1.13*sin(c)),.048)
        else:
            # Double scales above the tax counter, one pan heavier by a single fare.
            b('Iron',0,0,4.86,6.9,.17,.23)
            t('Gold',0,0,[(.3,4.91),(.12,5.39),(.077,6.91),(.03,7.3)],9)
            r('Bronze',(-1.91,0,6.36),(1.91,0,6.92),.087)
            for s in (-1,1):
                u=1.721*s;z=5.59+.25*s
                for j in range(3):
                    a=tau*j/3
                    r('Gold',(u,0,z+1.05),(u+.49*cos(a),.49*sin(a),z),.015)
                t('Brass',u,0,[(.22,z-.22),(.53,z-.046),(.52,z)],17)
                if s<0:t('Salt',u,0,[(.44,z),(.23,z+.164),(.01,z+.202)],11)
    for side in (-1,1):
        words(names[d],x,y+side*.085,3.693,0 if side<0 else pi,2.71,.258)

