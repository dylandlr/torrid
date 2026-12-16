"""A wrist-carried object for each of Vey's sixteen speaking street roles.

Author in Blender centimetres. +X points away from the body, +Y ahead.
The origin is the right wrist. Grip and anchors use the same local pose as
Pil*RW and Pil*RD. The hinged carrying handles are modelled at full extension.
"""
from math import pi, tau, cos, sin


class Trade:
    def __init__(self, rig):
        self.i=rig['person']
        self.g=rig['g']
        for k in ('loft','cube','stroke','trim','rod'):
            setattr(self,k,rig[k])

    def oval(self,m,x,y,z,w,d,h,n=10,k=6):
        # One vertex at each pole keeps tiny beads and large convex lenses
        # watertight without near-zero-area caps.
        p=self.g.points([(.01*x,.01*y,.01*(z-h)),(.01*x,.01*y,.01*(z+h))])
        for j in range(1,k):
            b=pi*j/k
            row=self.g.points((.01*(x+w*sin(b)*cos(a)),.01*(y+d*sin(b)*sin(a)),
                               .01*(z-h*cos(b))) for a in (tau*t/n for t in range(n)))
            if j>1:
                self.g.strip(m,row-n,n)
        for i in range(n):
            u=(i+1)%n
            self.g.face(m,p,p+2+u,p+2+i)
            self.g.face(m,p+1,row+i,row+u)

    def bead(self,m,x,y,z,r):
        self.oval(m,x,y,z,r,r,r,8,4)

    def cord(self,m,path,r=.31,n=7):
        self.stroke(m,path,[r]*len(path),n)

    def ring(self,m,x,y,z,r,t=.16,n=18):
        # A closed torus in the YZ plane, normal toward the outside of the hand.
        p=self.g.points(((x+t*sin(b))*.01,(y+(r+t*cos(b))*cos(a))*.01,
                         (z+(r+t*cos(b))*sin(a))*.01)
                        for a in (tau*k/n for k in range(n))
                        for b in (tau*k/6 for k in range(6)))
        for j in range(n):
            i=p+j*6; h=p+(j+1)%n*6
            for k in range(6):
                u=(k+1)%6
                self.g.face(m,i+k,h+k,h+u,i+u)

    def line(self,m,x,path,r=.18):
        self.trim(m,[(x,y,z) for y,z in path],r,6)

    def stud(self,m,x,y,z,r):
        self.oval(m,x,y,z,.41*r,r,r,10,4)

    def handle(self,h,d,m='Boot',k='Brass',x=-1.1):
        # Cupping 35 degrees. Clearance is tightest against the thumb pad
        # and the curled little finger. Leave room below the fingertips.
        self.stroke(m,[(-3.4,v,-7.6) for v in (-6.1,-5.47,-4.4,0,4.4,5.47,6.1)],
                    [.84,1.,1.108,1.12,1.108,1.,.84],12)
        for s in (-1,1):
            self.rod(k,(-3.4,s*5.23,-7.6),(-3.4,s*5.79,-7.6),1.098,12)
            self.rod(m,(-3.4,s*5.83,-7.6),(-3.4,s*6.17,-7.6),.842,10)
            self.cord(k,[(-3.4,s*5.95,-7.6),(-3.4,s*6.26,-8.12),
                        (-2.72,s*(5.7+.13*d),-10.32),(x,s*d,h)],.369,8)
            self.bead('Gold',x,s*d,h,.66)

    def ticket(self,x,y,z,c='Wine',seal=True):
        self.cube('Ivory',x,y,z,.102,3.89,5.15)
        for j in range(3):
            w=1.73+.84*cos(j*1.867)
            self.cube('Ash',x+.093,y-1.43+.5*w,z+1.53-j*.61,.098,w,.162)
        if seal:
            self.stud(c,x+.19,y+.67,z-1.12,.767)
            self.ring('Gold',x+.471,y+.67,z-1.12,.39,.067,10)

    def wraps(self,x,y,z,r,depth,m):
        self.loft('Wood',[(z-depth/2-.21,r-.04,r-.04),(z+depth/2+.21,r-.04,r-.04)],x,y,12)
        self.loft(m,[(z-depth/2,r+.52,r+.52),(z-.28*depth,r+.16,r+.16),
                     (z+.34*depth,r+.19,r+.19),(z+depth/2,r+.53,r+.53)],x,y,14)
        for s in (-1,1):
            f=z+s*depth/2
            self.loft('Brass',[(f-.299,r+.69,r+.69),(f+.299,r+.69,r+.69)],x,y,14)
        for j in (-1,0,1):
            f=z+j*depth*.18
            self.loft(m,[(f,r+.477,r+.477),(f+.11,r+.48,r+.48)],x,y,12)

    def bell(self):
        # Tovan distinguishes the sale bell from the hospital bell by ear.
        self.handle(-15,4.71,'Boot','Brass')
        self.cube('Wood',-1.1,.0,-15.46,2.34,17.22,1.44)
        for s in (-1,1):
            y=4.74*s
            h=-22.4-.86*s
            r=3.66+.441*s
            self.loft('Brass' if s<0 else 'Bronze',[(h,r,r),(h+.46,r,r),
                (h+1.07,r*.81,r*.81),(h+3.4,r*.696,r*.696),
                (-17.36,2.21,2.21),(-16.7,1.24,1.24),(-15.6,.4,.4)],-1.1,y,18)
            self.loft('Gold',[(h+.327,r+.078,r+.078),(h+.76,r-.123,r-.123)],-1.1,y,18)
            self.bead('Iron',-1.1,y,h-.187,.962)
            self.stud('Jade' if s<0 else 'Wine',1.42,y,h+2.48,.787)
            self.cube('Brass',-1.1,s*7.63,-15.46,2.43,.82,1.51)
        self.stud('Gold',.13,0,-15.48,.659)

    def parcel(self):
        # Della's flat parcel. A cut-paper sunset peeks through the wrapper.
        self.handle(-15.8,7.91,'Strap','Sand')
        self.cube('Sand',-1.1,0,-26.26,3.48,28.63,21.08)
        self.cube('Ivory',.52,0,-26.26,.37,27.86,20.36)
        self.cube('Rust',.772,-5.03,-26.26,.201,15.87,16.98)
        self.stud('Gold',1.047,-4.771,-24.746,3.12)
        for j in range(9):
            h=3.32+1.56*sin(j*3.9)
            y=-12.01+1.67*j
            self.cube('Sea',1.273,y,-34.48+h*.5,.192,1.7,h)
            if j%3==0:
                self.cube('Soot',1.29,y+.18,-33.8+h,.28,.591,3.47)
        for s in (-1,1):
            self.cube('Boot',-1.1,s*7.91,-26.26,4.127,.613,21.41)
            self.cube('Sand',-1.1,s*13.765,-26.26,4.,1.01,20.57)
        self.cube('Boot',-1.1,0,-28.09,4.22,28.998,.528)
        self.ticket(1.07,7.91,-24.89,'Jade')
        self.cube('Strap',-1.1,0,-36.66,4.068,28.642,.928)

    def laundry(self):
        self.handle(-17.8,11.16,'Strap','Bag')
        self.loft('Bag',[(-31.7,5.82,8.7),(-30.4,6.23,9.81),(-18.44,7.42,11.84),
                         (-17.69,7.34,11.84)],-1.1,n=22)
        for j in range(7):
            z=-30.48+j*1.923
            w,d=6.43+j*.194,10.1+j*.326
            self.loft('Sand' if j%2 else 'Strap',[(z,w,d),(z+.598,w+.039,d+.07)],-1.1,n=22)
        for j in range(18):
            a=j*tau/18
            self.cord('Boot',[(-1.1+6.1*cos(a),9.19*sin(a),-31.1),
                 (-1.1+7.63*cos(a),12.01*sin(a),-17.6)],.21)
        for j,m in enumerate(('Linen','Rain','Linen')):
            self.cube(m,-.54+.39*j,.34*j,-17.65+j*1.43,10.9-j*.7,18.31-1.12*j,1.49)
        # A folded corner of Hessa's blue cloth hangs outside the basket.
        self.loft('Sea',[(-26.,.245,3.58,6.29,.24),(-23.,.472,3.62,6.69,.21),
                        (-17.88,.577,3.59,6.53,.18),(-14.01,.82,3.46,4.26,.12)],n=15,fold=.062)
        for k in range(5):
            self.stud('Rain',7.137,1.13*cos(k*tau/5),-21.62+1.13*sin(k*tau/5),.766)
        self.stud('Coffee',7.32,0,-21.62,.705)

    def chronometer(self):
        self.handle(-15.92,3.67,'Boot','Gold')
        self.rod('Boot',(-3.96,0,-23.64),(.86,0,-23.64),8.42,32)
        self.rod('Ivory',(.802,0,-23.64),(1.14,0,-23.64),7.82,32)
        for x,r,m,s in ((-3.96,8.42,'Boot',-1),(1.14,7.82,'Ivory',1)):
            self.g.quad(m,*[(.01*x,.01*r*cos(a),.01*(-23.64+r*sin(a)))
                       for a in (s*j*tau/32 for j in range(32))])
        self.ring('Brass',.73,0,-23.64,8.11,.562,32)
        self.ring('Gold',1.17,0,-23.64,6.948,.139,28)
        for j in range(24):
            a=j*tau/24
            self.line('Cobalt',1.244,[(r*cos(a),-23.64+r*sin(a)) for r in
                  (6.39,5.219 if j%2==0 else 5.866)],.158 if j%2==0 else .086)
        for j,(a,r) in enumerate(((1.176,5.32),(2.89,3.61),(-1.234,6.52))):
            self.line('Red' if j==2 else 'Iron',1.32+j*.174,
                      [(-.94*cos(a),-23.64-.94*sin(a)),(r*cos(a),-23.64+r*sin(a))],.113 if j==2 else .262)
        self.stud('Gold',1.83,0,-23.64,.572)
        self.loft('Gold',[(-15.69,1.,1.),(-14.73,1.76,1.76),(-13.73,1.48,1.48)],-1.11,n=10)

    def pot(self):
        self.handle(-19.72,9.2,'Strap','Iron')
        self.loft('Bronze',[(-33.6,6.,7.27),(-32.94,7.68,8.51),(-31.74,8.14,9.18),
            (-19.81,8.82,9.61),(-19.24,8.94,9.71)],-1.1,n=24)
        for z,w,d in ((-31.72,8.31,9.34),(-23.86,8.89,9.66),(-20.28,9.122,9.88)):
            self.loft('Brass',[(z,w,d),(z+.491,w+.04,d+.04)],-1.1,n=24)
        self.loft('Bronze',[(-19.21,9.028,9.797),(-18.72,8.7,9.63),
               (-17.8,6.36,7.42),(-17.33,2.2,2.2)],-1.1,n=22)
        self.loft('Boot',[(-17.43,1.21,1.21),(-16.47,1.33,1.33),(-16.08,1.,1.)],-1.1,n=14)
        for s in (-1,1):
            self.bead('Iron',-1.1,9.63*s,-20.18,1.46)
        self.line('Strap',7.67,[(0,-31.86),(0,-19.321)],.291)
        for j in range(5):
            self.stud('Gold',7.231+.141*j,0,-31.22+j*2.215,.464)
        self.ticket(7.89,-2.061,-23.24,'Green')

    def slate(self):
        self.handle(-16.05,6.96,'Wood','Brass')
        self.cube('Wood',-1.1,0,-24.85,2.024,24.86,18.02)
        self.cube('Cobalt',-.089,0,-24.85,.237,22.36,15.49)
        for s in (-1,1):
            self.cube('Strap',.078,s*11.71,-24.85,.653,1.17,17.91)
            self.cube('Strap',.051,0,-24.85+8.234*s,.561,22.81,1.017)
            self.stud('Brass',.506,s*11.59,-17.27,.369)
            self.stud('Brass',.506,s*11.59,-32.22,.369)
        # Anet's classroom and the practice sheets use the same initial.
        for j in range(3):
            y=(j-1)*6.29
            self.line('Ivory',.167,[(y-1.9,-25.701),(y-1.82,-19.42),(y+.74,-19.76),
                   (y+1.28,-21.29),(y+.36,-22.04),(y-1.78,-22.27)],.19)
        for j in range(6):
            self.ring('Rain',.143,(j-2.5)*3.416,-28.3,1.017,.149,12)
            self.cube('Linen' if j%3 else 'Ochre',.413,(j-2.5)*3.442,-31.691,.73,2.93,.667)
        self.cube('Boot',.429,0,-32.49,1.63,22.832,.91)

    def ledger(self):
        self.handle(-16.11,5.461,'Bag','Boot')
        self.cube('Boot',-1.1,-.36,-26.57,4.715,15.922,21.77)
        self.cube('Ivory',-.934,.127,-26.57,4.29,15.681,20.93)
        self.cube('Sea',1.27,0,-26.57,.56,16.792,21.746)
        self.cube('Bag',-1.12,-7.518,-26.57,5.39,2.532,21.817)
        for j in range(4):
            self.cube('Gold',-1.12,-7.508,-34.62+j*5.316,5.517,2.691,.322)
        for s in (-1,1):
            self.cube('Gold',1.58,6.18*s,-26.57,.136,.207,18.29)
            self.cube('Gold',1.58,0,-26.57+9.09*s,.136,12.31,.207)
        self.cube('Strap',-1.1,6.906,-26.18,5.93,3.89,2.491)
        self.stud('Gold',2.08,5.89,-26.181,.761)
        self.line('Gold',1.69,[(-4.87,-25.56),(-3.62,-27.91),(3.29,-27.91),(4.55,-25.56)],.37)
        self.line('Ivory',1.69,[(-.96,-26.03),(-.96,-20.77),(2.11,-25.18),(-.96,-25.16)],.251)
        for j in range(3):
            self.line('Jade',1.69,[(k-4,-30.56-1.203*j+.189*sin(k*2.42)) for k in range(9)],.19)
        for j in range(3):
            self.cube(('Ochre','Tulip','Linen')[j],-.212+.75*j,2.71+j*1.48,-16.731,.218,1.364,5.194)

    def shuttle(self):
        self.handle(-16.83,10.16,'Strap','Wood')
        for s in (-1,1):
            # Closed ends taper to the tips of a boat shuttle.
            self.stroke('Wood',[(-1.1,y,-18.86+s*z) for y,z in
                  [(-15.1,0),(-12.4,1.22),(-8.89,2.71),(0,3.06),(8.89,2.71),(12.4,1.22),(15.1,0)]],
                  [.36,1.33,1.19,1.27,1.19,1.33,.36],10)
        self.rod('Brass',(-1.1,-13.01,-18.86),(-1.1,13.01,-18.86),.531,8)
        for j in range(23):
            y=(j-11)*.706
            r=1.592+.19*sin(j*.821)
            self.rod(('Sea','Blue','Pine','Blue')[j%4],(-1.1,y-.387,-18.86),(-1.1,y+.387,-18.86),r,12)
        for j in range(4):
            y=(j-1.5)*3.527
            h=4.933+2.331*cos(j*1.828)
            self.cube(('Blue','Pine','Linen','Sea')[j],-.492,y,-21.98-h*.5,.56,3.341,h)
            self.ring('Rain',-.162,y,-22.782-h*.492,.813,.196,12)
            self.stud('Gold',.083,y,-21.67,.419)

    def spools(self):
        self.handle(-15.818,6.21,'Sand','Bag')
        for j in range(3):
            self.cube('Wood',-1.1,0,-15.82-j*6.396,6.39,21.415,.716)
        for s in (-1,1):
            self.cube('Bag',-1.1,10.157*s,-22.219,6.161,1.119,13.413)
            for j in range(3):
                self.stud('Gold',2.176,10.189*s,-15.819-j*6.394,.446)
        for j,m in enumerate(('Tulip','Ochre','Linen','Pine','Rain','Plum')):
            y=(j%3-1)*6.194
            z=-18.991-6.396*(j//3)
            self.wraps(-1.1,y,z,2.18,5.068,m)
            self.cord(m,[(.862,y,z+.244),(1.626,y+.471,z),
                      (1.842,y-.382,z-1.33),(1.674,y+.276,z-2.68)],.106,5)

    def lens(self):
        # A burnisher's lens with a single oblique reflection and polishing rag.
        self.handle(-16.239,4.337,'Boot','Brass')
        self.cube('Brass',-1.1,0,-16.317,1.715,9.52,1.101)
        self.oval('Jade',-1.1,0,-24.449,1.611,8.29,8.29,30,12)
        self.ring('Boot',-1.1,0,-24.449,8.327,.911,32)
        for s in (-1,1):
            self.ring('Brass',-1.1+.78*s,0,-24.449,8.07,.461,30)
        self.line('Rain',.186,[(-5.,-23.93),(-2.513,-20.1)],.214)
        self.line('Rain',.351,[(-3.44,-24.74),(-.81,-20.723)],.098)
        self.loft('Linen',[(-36.762,.392,2.69,.483,8.06),(-31.342,.863,2.97,.31,7.612),
             (-26.393,.616,1.676,-.419,7.928),(-23.687,.508,.846,-.641,8.43)],n=14,fold=.181)
        self.bead('Gold',-.483,8.26,-24.9,.968)

    def stretcher(self):
        # Rem has packed a folded sling around the cot's jointed rails.
        self.handle(-16.173,7.371,'Wood','Iron')
        self.cube('Rain',-1.1,0,-21.59,8.263,23.195,10.418)
        for j in range(5):
            self.cube('Linen' if j%2 else 'Sand',-1.1,0,-25.94+2.031*j,
                      9.3+.53*sin(2*j),24.911+.381*cos(j),2.071)
        for s in (-1,1):
            self.cube('Boot',-1.1,7.37*s,-21.692,10.516,1.873,11.318)
            self.cube('Brass',4.18,7.37*s,-21.922,.643,2.467,2.563)
            self.cube('Bag',4.494,7.37*s,-21.922,.21,1.466,1.446)
            self.cube('Iron',-1.1,0,-21.59+5.64*s,6.67,27.49,1.17)
            for j in (-1,1):
                self.bead('Brass',1.68,13.684*j,-21.59+5.64*s,1.283)
        self.cube('Ivory',4.031,0,-21.89,1.021,7.81,7.549)
        for w,h in ((1.623,5.504),(5.504,1.623)):
            self.cube('Jade',4.601,0,-21.89,.213,w,h)

    def medical(self):
        # Brass-hinged midwife's bag with a pair of birth slips.
        self.handle(-15.479,6.254,'Boot','Brass')
        self.loft('Bag',[(-31.904,5.981,10.99),(-31.084,7.136,12.26),
                (-26.764,7.409,12.511),(-20.171,5.719,11.979),
                (-17.828,2.29,10.764),(-16.025,1.845,10.203)],-1.1,n=20,fold=.037)
        self.cube('Brass',-1.1,0,-16.149,3.142,21.011,1.272)
        for s in (-1,1):
            self.bead('Gold',-1.1,1.41*s,-15.329,.923)
            self.cord('Boot',[(.646,s*8.74,-16.121),(2.884,s*8.837,-21.191),
                     (4.552,s*8.396,-28.751),(3.672,s*8.31,-31.61)],.424)
            self.ticket(6.377,2.13*s,-26.919,'Jade' if s<0 else 'Wine')
            self.cord('Sand',[(.506,s*1.58,-16.321),(4.951,s*2.105,-21.21),
                 (6.447,s*2.211,-24.677)],.147)
        self.loft('Boot',[(-32.391,6.28,11.413),(-31.63,6.735,11.727)],-1.1,n=18)

    def lantern(self):
        self.handle(-16.902,4.817,'Boot','Iron')
        self.loft('Iron',[(-36.461,6.72,6.72),(-34.442,7.792,7.792),
              (-33.412,7.67,7.67),(-32.894,5.551,5.551)],-1.1,n=12)
        self.loft('Window',[(-33.307,4.833,4.833),(-31.958,5.624,5.624),
            (-21.203,5.624,5.624),(-19.436,4.292,4.292)],-1.1,n=12)
        self.loft('Bronze',[(-20.151,7.766,7.766),(-19.142,7.338,7.338),
            (-17.979,5.596,5.596),(-16.783,5.121,5.121),(-16.512,3.515,3.515)],-1.1,n=12)
        for j in range(8):
            a=j*pi/4
            x,y=-1.1+6.418*cos(a),6.418*sin(a)
            self.rod('Iron',(x,y,-34.496),(x,y,-19.247),.471,7)
            self.bead('Gold',x,y,-26.612,.626)
            self.cord('Brass',[(x,y,-32.947),
                    (-1.1+6.712*cos(a+.399),6.712*sin(a+.399),-26.567),
                    (-1.1+6.419*cos(a+.785),6.419*sin(a+.785),-19.951)],.187)
        for z,r in ((-35.891,7.37),(-33.346,7.794),(-26.906,6.791),(-20.38,7.876),(-19.03,7.59)):
            self.loft('Gold',[(z,r,r),(z+.451,r,r)],-1.1,n=16)

    def mail(self):
        self.handle(-15.877,6.637,'Strap','Boot')
        self.cube('Boot',-1.1,0,-25.64,9.836,22.319,15.892)
        for j,m in enumerate(('Linen','Ivory','Sand','Rain')):
            self.cube(m,-4.22+j*1.821,-.466+.811*cos(j),-20.041-.731*sin(j),1.526,
                      19.673+.789*sin(j),10.411)
        self.cube('Blue',-1.1,0,-26.96,10.282,22.892,13.111)
        for s in (-1,1):
            self.cube('Bag',-1.1,s*6.657,-25.079,10.747,1.733,17.62)
            self.cube('Gold',4.434,s*6.651,-24.93,.37,2.726,2.814)
            self.cube('Boot',4.658,s*6.651,-24.93,.15,1.646,1.825)
            self.cube('Strap',-1.1,0,-26.943+s*5.906,10.532,23.172,.896)
            self.cord('Boot',[(-1.08,s*6.637,-15.886),(1.034,s*6.64,-16.238),
                  (4.097,s*6.637,-20.717)],.644)
        self.cube('Ivory',4.217,0,-26.233,.32,8.924,6.498)
        self.line('Sand',4.603,[(-4.147,-23.187),(.041,-26.664),(4.147,-23.187)],.233)
        self.stud('Wine',4.617,0,-26.691,1.139)
        self.ring('Gold',5.083,0,-26.691,.672,.118)

    def sampler(self):
        self.handle(-15.27,7.31,'Wood','Strap')
        self.cube('Wood',-1.1,0,-15.457,1.765,20.721,1.861)
        self.loft('Pine',[(-38.07,.664,8.486,-.541,.668),(-33.921,.381,8.081,-.381,.462),
             (-27.186,.691,8.116,-.518,.336),(-21.753,.493,8.342,-.492,.291),
             (-15.161,.742,8.426,-.529,.063)],n=22,fold=.057)
        # The eight-sailed windmill stitched inside a repaired sleeve.
        self.cube('Rain',.102,0,-25.003,.858,12.581,13.364)
        self.line('Linen',.719,[(-3.,-31.282),(-1.891,-24.741),(1.756,-24.741),(3.092,-31.282)],.236)
        for j in range(8):
            def sail(r,d):
                a=tau*j/8
                return (r*cos(a)-d*sin(a),-24.027+r*sin(a)+d*cos(a))
            self.line('Ivory',.823,[sail(.06,0),sail(5.,0),sail(4.772,.941),sail(2.016,0)],.203)
        self.stud('Gold',.962,0,-24.024,.798)
        for j in range(13):
            y=(j-6)*1.147
            self.cord('Linen' if j%2 else 'Ochre',[(-.361,y,-37.814),(.034,y+.2,-39.181),
                      (.549,y+.279,-40.68+.38*sin(j))],.241,6)
        for j in range(3):
            self.line('Sand',.013,[(y,-33.4-1.127*j+.321*cos(y*1.381)) for y in range(-6,7)],.25)

    def abacus(self):
        self.handle(-16.352,6.314,'Boot','Gold')
        for s in (-1,1):
            self.cube('Wood',-1.1,s*9.701,-26.2,3.172,1.368,21.764)
            self.cube('Wood',-1.1,0,-26.2+s*9.937,3.173,20.632,1.919)
            for j in (-1,1):
                self.stud('Gold',.586,9.735*s,-26.2+j*9.937,.706)
        for j in range(6):
            z=-18.857-j*2.931
            self.rod('Brass',(-1.1,-9.237,z),(-1.1,9.237,z),.207,8)
            for k in range(8):
                y=-8.02+k*1.559+(5.148 if k>j else 0)
                self.oval('Ivory' if k!=j else 'Jade',-1.1,y,z,1.256,.696,1.256,9,5)
        self.ticket(.487,6.251,-32.797,'Jade')

    def dispensary(self):
        # Eleven blue vials in a twelve-place rack. One empty socket is left
        # conspicuously open in the upper row for Nessa's disputed bottle.
        self.handle(-16.95,13.17,"Strap","Brass")
        for side in (-1,1):
            self.cube("Wood",-1.1,side*13.17,-24.64,9.56,1.136,16.323)
            for z in (-17,-22.157,-31.715):
                self.cube("Brass",-1.1,side*13.17,z,9.841,1.27,.731)
            self.stud("Gold",3.648,side*13.17,-24.84,.615)
        self.cube("Boot",-1.1,0,-32.244,9.482,27.45,1.481)
        self.cube("Wood",-3.28,0,-25.206,4.686,26.51,1.074)
        self.cube("Strap",-5.418,0,-25.756,1.022,26.38,13.123)
        for row in range(2):
            x=1.115-4.416*row
            bottom=-31.56+6.874*row
            self.cube("Brass",x+1.983,0,bottom+1.427,.367,26.96,1.282)
            self.cube("Brass",x+1.998,0,bottom+4.187,.296,26.91,.381)
            for j in range(6):
                y=(j-2.5)*4.151
                self.loft("Glove",[(bottom,1.829,1.829),(bottom+1.63,1.851,1.851)],x,y,9)
                if row==1 and j==5:
                    self.loft("Brass",[(bottom+1.59,1.919,1.919),(bottom+1.91,1.936,1.936)],x,y,9)
                    self.loft("Char",[(bottom+1.913,1.598,1.598),(bottom+1.941,1.598,1.598)],x,y,9)
                    continue
                self.loft("Delft",[(bottom+1.31,1.422,1.448),(bottom+1.842,1.618,1.618),
                        (bottom+5.98,1.604,1.604),(bottom+6.71,.83,.83),
                        (bottom+7.517,.837,.837)],x,y,10)
                self.loft("Rain",[(bottom+5.91,1.661,1.661),(bottom+6.21,1.574,1.574)],x,y,10)
                self.loft("Sand",[(bottom+7.429,.717,.717),(bottom+8.01,.831,.831)],x,y,8)
                self.cube("Linen",x+1.546,y,bottom+3.036,.17,1.774,1.603)
                self.stud("Cobalt",x+1.681,y,bottom+3.027,.409)

    def harvest(self):
        # Pears and a notched wooden varietal marker in a willow pannier.
        self.handle(-18.52,12.18,"Bag","Wood")
        self.loft("Wood",[(-32.16,5.62,8.71),(-30.22,6.118,9.772),
                  (-18.568,7.11,12.21),(-18.109,7.145,12.536)],-1.1,n=18)
        for i in range(7):
            r=6.22+i*.201
            d=9.941+i*.432
            z=-30.61+i*1.974
            self.loft("Sand" if i%2 else "Ochre",[(z,r,d),(z+.665,r+.2,d+.179),
                       (z+1.123,r+.09,d+.071)],-1.1,n=18)
        for j in range(16):
            a=tau*j/16
            self.rod("Strap",(-1.1+6.21*cos(a),9.984*sin(a),-31.76),
                     (-1.1+7.483*cos(a),12.812*sin(a),-17.752),.268,5)
        for j in range(7):
            x=-1.1+(2.98 if j%2 else -2.36)
            y=(j-3)*2.987
            z=-18.157+.489*sin(j*4.1)
            m=("Green","Lime","Canvas","Ochre")[j%4]
            self.loft(m,[(z-1.61,1.892,1.892),(z+.51,2.739,2.736),
                       (z+1.537,2.376,2.372),(z+3.421,1.317,1.311),
                       (z+4.12,.692,.71)],x,y,10)
            self.rod("Wood",(x,y,z+3.93),(x+.871,y+.127,z+5.07),.17,5)
            self.stroke("Tea",[(x+.69,y,z+4.747),(x+1.641,y+.41,z+4.981),
                       (x+2.728,y+1.23,z+4.66)],[.113,.673,.071],5)
        self.cube("Linen",6.23,0,-24.375,.587,7.866,4.713)
        self.line("Wood",6.562,[(-2.84,-26.28),(-2.84,-22.79),(-.936,-22.79),
                  (-.536,-23.64),(-.922,-24.42),(-2.74,-24.42)],.186)
        self.stud("Green",6.672,1.674,-24.016,.974)

    def tuning(self):
        # Three graduated bronze forks with individual clamping screws and
        # holders. Their unequal prongs are clear of the carrying handle.
        self.handle(-16.696,9.64,"Boot","Brass")
        self.cube("Foundry",-1.1,0,-17.03,5.328,24.577,3.817)
        for s in (-1,1):
            self.cube("Brass",-1.1,0,-17.031+s*1.558,5.676,24.827,.421)
            self.stud("Gold",1.687,11.128*s,-17.03,.512)
        for j in range(3):
            u=(j-1)*7.214
            m=("Bronze","Brass","Gold")[j]
            self.loft("Boot",[(-22.267,.793,.793),(-19.467,.938,.938),
                          (-18.137,.771,.771)],-1.1,u,10)
            self.loft(m,[(-22.713,.618,.618),(-21.272,1.332,1.332),
                         (-20.579,1.233,1.233)],-1.1,u,10)
            self.cord(m,[(-1.1,u+s,-22.117-.578*abs(s)) for s in (-2,-.759,0,.759,2)],.684)
            for s in (-1,1):
                h=-40.66+j*4.467
                self.cube(m,-1.1,u+s*2.018,(h-23.013)*.5,1.421,1.248,-23.013-h)
                self.cube("Soot",-1.1,u+s*2.018,h+2.612,1.779,1.431,1.74)
                self.stud("Gold",-.139,u+s*2.018,h+2.612,.468)
            self.stud("Gold",1.658,u,-17.051,1.103)
            self.stud("Cobalt",2.13,u,-17.051,.588)

    def print_block(self):
        # Mirror-cut VEY type. The word reads in the reflected ink impression.
        self.handle(-15.61,10.791,"Inkblue","Bronze")
        self.cube("Wood",-1.1,0,-25.413,4.497,26.578,20.29)
        self.cube("Madder",1.152,0,-25.413,.729,24.716,18.817)
        for s in (-1,1):
            self.cube("Brass",1.662,12.446*s,-25.523,.523,.791,19.637)
            self.cube("Pine",1.728,0,-25.44+9.393*s,.657,25.277,.784)
        for j in (-1,0,1):
            self.cube("Inkblue",1.649,7.54*j,-25.527,.611,6.914,11.05)
            for s in (-1,1):
                self.stud("Brass",1.928,j*7.54,-25.394+s*7.496,1.328)
                self.stud("Linen",2.472,j*7.54,-25.394+s*7.496,.761)
        letters=[[(9.89,-21.581),(7.54,-29.441),(5.19,-21.581)],
                 [(-2.29,-21.538),(2.272,-21.538),(2.272,-29.472),(-2.29,-29.472)],
                 [(2.272,-25.476),(-1.383,-25.476)],
                 [(-5.211,-21.58),(-7.54,-25.23),(-9.869,-21.58)],
                 [(-7.54,-25.23),(-7.54,-29.436)]]
        for path in letters:
            self.line("Linen",2.157,path,.503)
        self.cube("Boot",-3.174,0,-25.306,1.221,7.71,6.35)
        self.cord("Strap",[(-3.21,s,-25.313) for s in (-3.473,0,3.473)],1.059)

    def fishing_net(self):
        # Mending frame. The sealed letter is caught between two rows of cord.
        self.handle(-15.83,10.951,"Sand","Brass")
        for s in (-1,1):
            self.rod("Wood",(-1.1,-12.784,-26.637+10.733*s),
                     (-1.1,12.784,-26.637+10.733*s),.792,8)
            self.rod("Wood",(-1.1,s*11.721,-37.793),(-1.1,s*11.721,-15.276),.708,8)
            for t in (-1,1):
                self.oval("Strap",-1.1,s*11.721,-26.63+t*10.731,1.209,1.52,1.214)
        for j in range(7):
            y=(j-3)*3.848
            z=-26.64+(j-3)*3.524
            self.cord("Sand",[(-1.143+.191*sin(k+j),y,zv)
                       for k,zv in enumerate((-37.481,-31.63,-26.413,-21.631,-15.811))],.172,5)
            self.cord("Ochre",[(-.963-.198*sin(k+j),yv,z)
                       for k,yv in enumerate((-11.711,-5.364,0,5.376,11.711))],.183,5)
            self.oval("Pollen" if j%2 else "Canvas",-1.341,y,-38.94,1.328,1.412,1.824,8,4)
        self.cube("Linen",-.681,1.528,-25.941,.438,13.857,8.351)
        self.line("Sand",-.339,[(-5.368,-21.942),(1.52,-25.966),(8.331,-21.942)],.17)
        self.stud("Wine",-.271,1.538,-25.961,1.314)
        self.line("Sand",.169,[(-7.739,-22.898),(-3.69,-24.653),
                             (-3.48,-28.461),(-7.62,-30.191)],.183)
        self.line("Ochre",.169,[(11.56,-25.637),(6.832,-26.643),
                               (6.726,-29.856),(3.84,-33.43)],.181)

    def salt_balance(self):
        # The beam favours the low pan. The public measure is a white bead,
        # while the heavier pan carries an irregular mound of salt crystals.
        self.handle(-15.67,3.012,"Boot","Gold")
        self.cube("Inkblue",-1.1,0,-15.946,3.614,7.624,3.412)
        self.loft("Gold",[(-21.41,.436,.436),(-19.721,.733,.733),(-17.143,.848,.848)],
                  -1.1,0,10)
        self.rod("Brass",(-1.1,-12.041,-22.471),(-1.1,12.041,-20.121),.707,9)
        self.stud("Gold",-.473,0,-21.311,2.819)
        self.stud("Inkblue",.611,0,-21.296,2.111)
        self.line("Ivory",1.53,[(-1.021,-20.078),(.21,-21.616)],.177)
        for side in (-1,1):
            y,z=11.14*side,-21.291+1.081*side
            self.bead("Gold",-1.1,y,z,1.066)
            for j in range(3):
                a=j*tau/3+.49
                self.rod("Brass",(-1.1,y,z),(-1.1+4.83*cos(a),y+4.83*sin(a),z-11.583),.159,5)
            self.loft("Bronze",[(z-13.36,1.71,1.71),(z-12.19,4.578,4.578),
                       (z-11.48,4.987,4.987)],-1.1,y,14)
            self.loft("Gold",[(z-11.61,5.119,5.119),(z-11.151,5.119,5.119)],-1.1,y,14)
            if side>0:
                self.bead("PearlGrey",-1.1,y,z-10.581,2.337)
            else:
                for j in range(12):
                    a=j*2.4
                    r=3.106*(j/12)**.5
                    self.cube("Ivory" if j%2 else "Linen",-1.1+r*cos(a),y+r*sin(a),
                              z-9.157-.612*r,1.838,1.571,1.624)

    def equip(self):
        (self.bell,self.parcel,self.laundry,self.chronometer,self.pot,self.slate,
         self.ledger,self.shuttle,self.spools,self.lens,self.stretcher,self.medical,
         self.lantern,self.mail,self.sampler,self.abacus,self.dispensary,self.harvest,
         self.tuning,self.print_block,self.fishing_net,self.salt_balance)[self.i]()

    def insignia(self,front):
        # Place each pin on the tangent of this coat, above the pocket.
        x=9.28 if self.i in (2,5,7,12,14) else -9.28
        z=32.86 if self.i in (1,3,5,6,10,11,13) else 34.07
        y=front(x,z)+.42
        slope=front(x-.5,z)-front(x+.5,z)
        scale=(1.+slope*slope)**-.5
        start=len(self.g.v)
        if self.i in (1,10,11,16):
            self.stud('Brass',-.16,0,0,3.094)
            self.stud('Linen',.13,0,0,2.861)
            for w,h in ((1.042,3.81),(3.81,1.042)):
                self.cube('Jade',1.263,0,0,.441,w,h)
        elif self.i in (3,9,15,18,21):
            self.stud('Gold',-.12,0,0,2.87)
            self.ring('Brass',.878,0,0,2.292,.292)
            self.stud('Sea' if self.i==3 else 'Jade',.559,0,0,2.12)
            self.ring('Gold',1.311,0,0,1.352,.119)
            for j in range(5):
                self.bead('Gold',.982,j*.937-2.296,-2.49-.796*sin(j*.613),.263)
        elif self.i in (5,6,13):
            # Pen-case and two contrasting lacquered pens.
            self.cube('Bag',-.146,0,-.812,1.59,4.81,6.341)
            self.cube('Boot',.723,0,1.45,.263,4.899,.761)
            for k,m in enumerate(('Ochre','Jade')):
                u=k*1.61-.861
                self.cord(m,[(.361,u,1.882),(.367,u,4.298+.588*k)],.346)
                self.bead('Gold',.367,u,4.298+.588*k,.384)
            self.stud('Brass',.781,0,-2.683,.539)
        elif self.i in (2,7,8,14,17,19):
            for j in range(6):
                a=tau*j/6
                self.stud('Linen' if j%2 else 'Rain',.125,1.514*cos(a),1.514*sin(a),1.039)
            self.stud('Brass',.455,0,0,1.321)
            self.stud('Wine' if self.i==8 else 'Coffee',.981,0,0,.622)
        else:
            self.stud('Bronze',-.077,0,0,2.927)
            self.stud('Boot',.39,0,0,2.261)
            for j in range(3):
                a=j*pi/3
                self.line('Gold',1.354,[(r*cos(a),r*sin(a)) for r in (-1.91,1.91)],.149)
            self.stud('Jade',1.369,0,0,.824)
        self.g.v[start:]=[(.01*x+scale*(a*slope-b),.01*y+scale*(a+b*slope),.01*z+c)
                          for a,b,c in self.g.v[start:]]
