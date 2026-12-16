"""Occupational headwear for the residents in route order.

Attached directly to the head mesh. Dimensions are centimetres relative to
its neck pivot. +Y is the face, +X the resident's left.
"""
from math import cos, sin, tau, pi


def fit(env, hair, root, strand):
    g, person, coat, accent = (env[k] for k in ("g", "person", "coat", "trimcol"))
    loft, oval, rod, stroke, cube = (env[k] for k in ("loft", "oval", "rod", "stroke", "cube"))
    sides = (-1, 1)

    def shell(mat, rows, n=28, tilt=0, wave=0, pleat=0, folds=9):
        """Cloth shaped over an oval block, with intermittent gathering."""
        for j, (z,w,d,*off) in enumerate(rows):
            dx=off[0] if off else 0
            dy=off[1] if len(off)>1 else -1.09
            ring=[]
            for k in range(n):
                a=tau*k/n
                r=1+pleat*sin(folds*a+.062*z)
                x=dx+w*cos(a)*r
                y=dy+d*sin(a)*r
                h=z + tilt*x + wave*cos(2*a)*w*.094
                ring.append((.01*x,.01*y,.01*h))
            q=g.points(ring)
            if j: g.strip(mat,q-n,n)
            else: g.face(mat,*reversed(range(q,q+n)))
        g.face(mat,*range(q,q+n))

    def pipe(mat,path,r=.18,n=5):
        stroke(mat,path,[r]*len(path),n)

    def rim(mat,z,w,d,r=.153,tilt=0,wave=0,dy=-1.09,dx=0):
        path=[]
        for k in range(29):
            a=tau*k/28
            x=dx+w*cos(a)
            path.append((x,dy+d*sin(a),z+tilt*x+wave*cos(2*a)*w*.094))
        pipe(mat,path,r)

    def circlet(mat,z,h=1.47,w=9.72,d=11.44,tilt=0):
        shell(mat,[(z,w,d),(z+h,w+.046,d+.051)],tilt=tilt)

    def pin(x,y,z,mat="Gold",r=.53):
        oval(mat,x,y,z,r,r*.54,r,9,5)

    def pinwheel(x,y,z,mat,r=1.45):
        for j in range(8):
            t=j*tau/8
            oval(mat,x+.73*r*cos(t),y,z+.73*r*sin(t),r*.43,.37,r*.43,7,4)
        pin(x,y+.307,z,"Gold",.58*r)

    def swept_bun(x,y,z,scale=1):
        oval(root,x,y,z,4.48*scale,4.481*scale,4.96*scale,14,7)
        for j in range(9):
            def knot(t):
                a=tau*j/9+t*.63
                return (x+3.65*scale*cos(t)*cos(a),y+3.65*scale*cos(t)*sin(a),
                        z+4.19*scale*sin(t))
            stroke(strand if j%4==1 else hair,[knot(t*.456) for t in range(-3,4)],
                   [scale*r for r in (.451,1.16,1.394,1.493,1.51,1.17,.391)],6)

    def feather(x,y,z,reach,rise,mat):
        # Cut barbs leave narrow breaks in the edge of the plume.
        def pt(t,s):
            w=sin(pi*t)**.63
            return (x+reach*t+.801*sin(pi*t)+s*1.684*w,
                    y-3.627*t*t+.187*abs(s),
                    z+rise*(1-(1-t)**1.7)-s*.834*w)
        spine=[pt(t/12,0) for t in range(13)]
        stroke("Gold",spine,[.035+.092*(1-t/12) for t in range(13)],4)
        for s in sides:
            for j in range(11):
                u=j/12
                v=(j+1)/12
                pts=(spine[j],pt(u+.038,s),pt(v+.053,s),spine[j+1])
                q=[tuple(x*.01 for x in p) for p in pts]
                g.quad(mat,*q)
                g.quad(mat,*reversed(q))

    def visor(mat,z,depth):
        # Arched cut peak. Keep the downturned edge well above the brows.
        path=[]
        for j in range(2):
            rows=[]
            for t in range(17):
                a=t*pi/16
                x=8.82*cos(a)
                y=1.037+depth*sin(a)
                h=z+.28*j-1.01*sin(a)
                if j:path.append((x,y,h))
                rows.append(((x,1.02,z+.28*j+.31),(x,y,h)))
            p=g.points([(x*.01,y*.01,h*.01) for pair in rows for x,y,h in pair])
            for k in range(16):
                i=p+2*k
                f=[i,i+1,i+3,i+2]
                g.face(mat,*(f if j else f[::-1]))
                if j:g.face(mat,i-33,i-31,i+3,i+1)
        pipe("Brass",path,.149)

    def tails(x,y,z,mat,length=11):
        for s in sides:
            stroke(mat,[(x,y,z),(x+s*.91,y-.92,z-2),(x+s*1.67,y-1.97,z-length*.55),
                        (x+s*1.412,y-1.19,z-length),(x+s*2.36,y-.71,z-length-1.611)],
                   [1.27,1.31,1.147,.936,.313],6)
        oval(mat,x,y,z,2.221,1.71,1.667)

    def wrap(mat,trim,tilt):
        shell(mat,[(17.876,8.87,10.49),(19.526,9.685,11.32),(22.423,9.369,11.13),
                  (25.636,7.65,9.158,1,-1.69),(26.23,3.8,4.57,.85,-1.893)],36,tilt,.24,.033)
        for j,sign in enumerate((1,-1,1)):
            t=sign*tilt*1.39
            z=17.618+1.89*j
            # Stacked folds slide under each other around the knot.
            w=9.966+.221*j
            d=11.652+.221*j
            shell(trim if j==1 else mat,[(z,w-.283,d-.226),(z+.623,w,d),
                  (z+2.61,w-.122,d-.128)],tilt=t,wave=.263)
            rim(trim if j!=1 else mat,z+.555,w+.033,d+.027,.112,t,.263)

    if person==0:      # Tovan. Bell office shako, gilt chain and bell crest.
        shell(coat,[(18.2,9.479,11.02),(20,9.416,11.016),(26.6,9.782,11.418),
                    (28.768,10.161,11.631),(29.089,9.456,10.913)],wave=.56)
        visor("Soot",18.925,12.53)
        circlet("Soot",18.263,1.825,9.69,11.46)
        rim("Gold",28.38,10.09,11.63,.199,wave=.56)
        pipe("Gold",[(9.918*sin(t*.145),11.8*cos(t*.145)-1,19.08+.056*t*t)
                     for t in range(-8,9)],.174)
        loft("Gold",[(21.15,1.61,.514),(21.747,1.164,.485),(23.28,.935,.453),
             (23.94,.417,.381)],y=10.36,n=12)
        pin(0,10.72,20.964,r=.335)
        pin(0,10.34,24.185,r=.337)
    elif person==1:    # Della. Split-wing linen cap for the charity ward.
        swept_bun(0,-9.875,17.582,.88)
        shell("Linen",[(17.69,9.027,10.421),(20.161,9.104,10.613),
                        (23.235,8.45,9.173),(25.619,6.11,6.43,.0,-3.1)],wave=.633)
        for s in sides:
            stroke("Linen",[(s*4.62,7.25,19.61),(s*8.119,4.717,20.952),
                         (s*10.771,2.869,23.22),(s*12.56,1.36,25.078)],
                   [1.188,1.89,1.519,.103],5)
        rim(coat,18.17,9.185,10.602,.209,wave=.633)
        cube("Tulip",0,9.624,20.297,2.731,.229,.951)
        cube("Tulip",0,9.649,20.297,.917,.238,2.871)
    elif person==2:    # Ossa. Twisted wash-day turban with a doubled knot.
        wrap("Sand",coat,.186)
        for s in sides:
            stroke("Sand",[(0,9.915,21.785),(2.368*s,10.152,23.797),
                   (4.97*s,8.41,25.428),(6.856*s,7.476,25.825)],
                   [1.07,1.744,1.738,.072])
        oval(coat,0,10.774,22.279,1.721,1.14,1.923)
    elif person==3:    # Bero. Pinched homburg and flip-up magnifier.
        shell("Soot",[(18.041,11.891,13.718),(18.493,11.978,13.93),
              (18.878,9.393,11.142),(25.633,8.357,9.891),
              (27.317,6.306,8.647),(26.323,4.974,6.345)],wave=1.063)
        circlet(coat,18.623,2.681,9.531,11.256)
        rim("Brass",18.424,11.938,13.91,.135,wave=1.063)
        rod("Brass",(-4.618,9.571,19.22),(-4.61,10.94,16.94),.208)
        oval("Brass",-4.61,11.2,16.563,1.503,.641,1.508)
        oval("Cobalt",-4.61,11.782,16.563,1.164,.297,1.155)
        pin(-4.997,12.053,17.007,"Ivory",.173)
    elif person==4:    # Kelm. Leather work hood, goggles pushed onto the brow.
        shell("Bag",[(16.682,8.971,10.294),(20.438,9.305,11.129),
              (23.29,8.784,10.257),(25.28,6.606,7.98),(25.765,3.719,3.873)])
        circlet("Strap",17.857,2.311)
        for s in sides:
            x=s*3.665
            oval("Soot",x,9.853,19.401,3.578,1.961,3.107,14,7)
            oval("Bronze",x,11.37,19.401,3.303,1.161,2.928,14,6)
            oval("Brass",x,12.147,19.401,2.77,.719,2.514,14,6)
            oval("Sea",x,12.71,19.401,2.301,.591,2.103,14,6)
            pin(x-.74,13.164,20.139,"Rain",.472)
            oval("Bag",s*8.533,.641,13.427,.989,2.692,4.348)
        rod("Brass",(-1.5,11.023,19.547),(1.5,11.023,19.547),.416)
    elif person==5:    # Anet. Scholar's tilted velvet tam with a silk tassel.
        shell("Plum",[(18.44,8.994,10.717),(20.85,12.874,12.973,-1.663),
               (23.217,12.138,12.565,-2.183),(26.564,7.93,8.735,-1.698)],
               36,.181,.275,.042)
        circlet("Silk",17.777,2.271,tilt=.166)
        pin(-1.97,-.96,26.785,r=.786)
        pipe("Gold",[(-2,0,26.86),(-7,4,24.962),(-13.57,4.19,20.847),
                 (-14.66,4.431,17.416),(-14.39,4.611,14.862)],.139)
        loft("Ochre",[(10.37,1.292,.833),(14.482,.493,.55)],-14.4,4.61,10,.107)
        pin(-14.417,4.647,14.875,r=.711)
    elif person==6:    # Ludo. Wide straw boater with a waterside sash.
        shell("Sand",[(18.043,14.43,15.469),(18.757,14.463,15.49),
               (18.981,9.483,11.425),(25.457,9.352,11.12),(25.967,8.629,10.86)],tilt=-.061)
        for z in (19.125,21.741,23.023,24.115):
            rim("Ochre",z,9.527,11.361,.104,-.061)
        circlet(accent,18.863,2.974,tilt=-.061)
        tails(8.716,-5.084,20.61,accent,11.31)
    elif person==7:    # Viri. Two colours of hand-dyed cloth over tied hair.
        wrap("Pine","Rust",-.191)
        swept_bun(-5.91,-7.718,23.071,.921)
        tails(-9.073,.33,20.613,"Rust",12.526)
        pinwheel(-8.579,3.61,21.458,"Pine",2.077)

    elif person==8:    # Bessa. Broad pinned coils and two contrasting bobbins.
        swept_bun(-7.41,-4.829,17.514,.786)
        swept_bun(7.41,-4.829,17.514,.786)
        circlet("Silk",18.14,1.741)
        rim("Ochre",18.848,9.845,11.428,.185)
        for s in sides:
            rod("Gold",(s*6.64,-4,15.178),(s*10.319,-3.321,23.868),.163)
            loft("Tulip" if s<0 else "Ochre",[(21.922,1.351,1.21),(22.318,1.37,1.26),
                 (22.456,.913,.839),(24.588,.922,.843),(24.719,1.345,1.28),
                 (25.117,1.34,1.212)],s*10.065,-3.222,10)
            pin(s*10.065,-3.23,25.213,r=.397)
    elif person==9:    # Yan. A dark work visor and folded magnification lens.
        circlet("Bag",17.74,2.521,tilt=.056)
        visor("Pine",18.113,14.361)
        rim("Gold",19.881,9.815,11.53,.106,.056)
        for s in sides:
            pin(s*8.999,3.597,18.963,"Brass",.61)
        rod("Brass",(-6.917,7.064,19.82),(-5.638,8.326,23.721),.233)
        oval("Brass",-5.687,8.549,23.636,2.13,.726,2.191,16,6)
        oval("Sea",-5.687,9.092,23.636,1.743,.548,1.756,14,6)
        pin(-6.096,9.571,24.31,"Rain",.446)
    elif person==10:   # Rem. Soft, ribbed, front-heavy porter cap.
        visor("Bag",18.618,12.096)
        shell("Mistgrey",[(17.37,8.872,10.441),(18.327,9.357,11.44),
              (19.17,10.214,12.258,0,1.492),(21.223,10.786,12.291,.12,1.71),
              (24.445,8.548,10.11,.188,.21),(25.703,3.541,4.385)],
              40,.084,-.189,.041,8)
        pin(.11,-1.08,25.934,"Silk",.683)
        for k in range(8):
            a=k*pi*.25
            pts=[(w*cos(a),y+d*sin(a),z+.083*w*cos(a)) for w,d,z,y in
                 [(10.211,12.42,19.22,1.55),(10.875,12.438,21.334,1.728),
                  (8.773,10.333,24.57,.243),(3.75,4.521,25.79,-1.061),(.14,.11,25.966,-1.11)]]
            pipe("Silk",pts,.106)
    elif person==11:   # Tess. A gathered bonnet and a linen veil down the neck.
        shell("Linen",[(17.953,8.928,10.677),(20.322,10.791,11.799),
              (23.684,10.191,11.698,0,-1.946),(26.218,7.765,9.894,0,-2.522),
              (27.371,3.485,5.338,0,-3.742)],40,0,.371,.061,10)
        for j in range(17):
            a=(j-8)*.153
            oval("Linen",9.463*sin(a),11.271*cos(a)-.931,18.25-1.549*abs(sin(a)),
                 1.322,.856,1.107+.11*cos(8*a),7,4)
        rim("Rain",18.739,9.921,11.439,.282,wave=-.886)
        for s in sides:
            stroke("Linen",[(s*6.633,-6.43,20.638),(s*8.279,-6.753,15.987),
                  (s*8.969,-6.413,10.613),(s*9.096,-5.361,6.573),
                  (s*9.944,-4.864,2.883)], [2.13,2.184,2.397,2.647,2.7],7)
            tails(s*8.427,-.314,16.037,"Rain",8.011)
    elif person==12:   # Aren. Ventilated lamp service helmet with a raised comb.
        shell("Iron",[(17.77,11.426,13.482),(18.428,11.669,13.826),
              (18.994,9.586,11.132),(22.57,9.258,10.898),
              (25.368,7.368,8.873),(27.21,4.236,4.832),(27.614,1.713,1.823)],
              32,0,.919)
        rim("Brass",18.021,11.633,13.708,.18,wave=.919)
        circlet("Sand",18.956,1.279)
        path=[(0,10.615,20.238),(0,9.733,24.972),(0,6.442,28.113),
              (0,1.155,29.665),(0,-5.661,29.757),(0,-10.913,28.442),(0,-13.503,25.632)]
        stroke("Bronze",path,[.473,.72,1.048,1.547,1.738,1.274,.266])
        pipe("Gold",[(x,y,z+q) for (x,y,z),q in zip(path,[.33,.63,.99,1.47,1.69,1.22,.24])],.193)
        for s in sides:
            for j in range(3):
                pin(s*(3.657+j*1.61),9.193-j*1.244,21.527,"Brass",.471)
        oval("Gold",0,10.691,21.273,1.547,.737,1.673)
        oval("Sea",0,11.326,21.273,1.037,.414,1.25)
        pin(0,11.723,21.277,"Ivory",.588)
    elif person==13:   # Leni. Crested, asymmetric coach cap and curling plume.
        visor("Soot",18.449,12.562)
        shell(coat,[(17.643,9.322,10.784),(19.787,9.593,11.226),
               (23.971,11.436,12.333,-.389,.113),(25.896,11.463,12.825,-.467,.144),
               (26.281,10.615,12.082,-.532,.122)],tilt=-.093,wave=-.849)
        circlet("Soot",17.834,2.817)
        rim("Gold",18.17,9.811,11.519,.172)
        rim("Gold",25.913,11.513,12.911,.174,-.093,-.849,.144,-.467)
        pinwheel(-6.634,9.048,21.168,"Tulip",1.793)
        feather(-6.553,8.437,21.14,-6.99,12.377,"Tulip")
        feather(-6.553,8.137,21.21,-2.611,10.941,"Ochre")
        for s in sides:
            pipe("Brass",[(0,10.843,19.495),(s*3.121,10.416,19.416),
                              (s*6.083,8.477,19.731),(s*8.421,5.881,20.172)],.172)
    elif person==14:   # Marit. Crossed pins and pleated rosette over a high bun.
        swept_bun(.647,-7.436,23.856,1.121)
        for s in sides:
            rod("Gold",(-s*5.092,-5.19,18.771),(s*6.357,-5.246,29.397),.152)
            pin(s*6.357,-5.241,29.397,"Ivory" if s<0 else "Tulip",.743)
        circlet("Pine",17.192,1.337,9.151,10.651,tilt=-.127)
        rim("Ochre",17.389,9.281,10.716,.121,-.127)
        pinwheel(-7.186,6.579,19.322,"Rust",2.046)
        pinwheel(-8.725,3.646,16.995,"Linen",1.156)
    elif person==15:   # Osric. A tall silk topper fastened with a seal.
        shell("Silk",[(17.974,12.675,14.019),(18.666,12.624,14.316),
               (18.936,9.848,11.442),(24.584,9.356,10.991),
               (30.321,9.604,11.232),(34.694,10.578,11.913),
               (35.178,10.473,11.878),(35.56,9.891,11.342)],tilt=.021,wave=.773)
        shell(coat,[(18.583,10.046,11.656),(20.861,9.978,11.639),
              (22.291,9.811,11.487)],tilt=.021,wave=.722)
        rim("Soot",18.484,12.685,14.336,.199,.021,.773)
        rim("Brass",34.88,10.566,11.966,.117,.021,.773)
        pinwheel(6.63,7.823,20.329,"Tulip",1.479)
        feather(6.713,7.494,20.77,4.257,9.771,"Sand")

    elif person==16:   # Nessa. A pleated linen cap and short dark veil.
        swept_bun(0,-9.17,18.341,.818)
        shell("Delft",[(16.95,9.21,10.76),(19.51,9.72,11.173),
              (22.96,9.08,10.67),(25.61,6.92,8.32),(26.441,3.46,4.158)],
               n=32,tilt=.067,pleat=.031)
        circlet("Linen",17.21,2.09,9.735,11.357,.081)
        rim("Brass",19.369,9.861,11.493,.137,.081)
        for s in sides:
            stroke("Sea",[(s*4,-7.14,21.67),(s*7.3,-5.216,17.214),
                   (s*8.53,-4.453,10.32),(s*8.93,-3.34,5.155),(s*9.1,-2.43,3.21)],
                   [2.14,2.59,1.66,1.341,.47],7)
            for k in range(4):
                x=s*(1.16+k*1.82)
                y=10.212-.083*x*x
                rod("Rain",(x,y,19.692+.081*x),(x*.821,y-.543,22.69+.057*x),.352,6)
        pin(0,10.357,18.453,"Gold",.937)
        pin(0,10.876,18.462,"Jade",.657)
    elif person==17:   # Pavi. An orchard hat woven in stepped coils, turned up at one edge.
        shell("Sand",[(18.011,15.638,15.837),(18.537,15.641,15.836),
              (18.796,9.574,11.392),(22.97,9.191,10.442),(25.671,6.331,8.886),
              (26.221,4.761,6.241)],32,.119,.786,.012,14)
        for k in range(4):
            rim("Pollen",18.41,15.674-k*1.388,15.91-k*1.04,.087,.119,.786)
        circlet("Tea",18.821,1.776,9.736,11.449,.119)
        rim("Pollen",21.647,9.486,11.124,.14,.119)
        rim("Pollen",23.526,8.884,10.252,.136,.119)
        for j in range(3):
            x=-7.326-j*.816
            path=[(x,6.811,17.838),(x-.479,6.217,20.719),(x-.458+j*.314,5.232,23.851+j*.721)]
            pipe("Tea",path,.192)
            for k in range(4):
                oval("Ochre",x+(-1)**k*.387,6.097-.266*k,20.781+.861*k+.671*j,
                      .461,.396,.842,7,4)
    elif person==18:   # Corin. Close-fitting leather hood and copper ear cups.
        shell("Bag",[(16.691,9.22,10.838),(20.158,9.344,11.166),
              (23.621,8.691,10.043),(25.63,6.616,7.628),(26.092,3.661,4.226)],n=24)
        circlet("Foundry",16.807,2.21)
        rim("Brass",18.922,9.827,11.511,.167)
        for s in sides:
            path=[(s*8.779,.639,11.041),(s*9.336,.116,17.441),(s*9.664,-.914,21.647),
                 (s*7.614,-1.06,25.442),(s*4.44,-1.177,26.531),(0,-1.231,26.747)]
            pipe("Soot",path,.574,7)
            oval("Boot",s*8.361,.158,10.883,1.812,3.518,3.731,12,7)
            oval("Bronze",s*9.563,.158,10.883,1.753,3.22,3.345,12,7)
            oval("Brass",s*10.842,.158,10.883,.864,2.292,2.577,12,6)
            pin(s*8.617,4.134,17.86,"Gold",.572)
        for j in range(5):
            x=(j-2)*1.201
            cube("Ochre",x,10.327-.068*x*x,17.84,.38,.223,1.92-.54*abs(j-2))
    elif person==19:   # Elva. Tied Madder cloth with a fan of stamped pleats.
        wrap("Madder","Inkblue",.152)
        for j in range(7):
            x=1.42*j-3.629
            stroke("Madder" if j%2 else "Plum",[(.45*x,-4.75,21.91),(.716*x,-5.64,25.48),
                   (x,-5.21,28.741-abs(x)*.315),(x*1.31,-4.74,30.079-abs(x)*.454)],
                   [1.251,1.061,1.294,.411],6)
        pinwheel(7.989,5.683,20.163,"Linen",1.782)
        tails(8.456,-2.321,20.166,"Madder",11.87)
        for j in range(6):
            a=j*.295-1.071
            pin(10.316*sin(a),11.937*cos(a)-1.051,18.719+2.041*sin(a),"Linen",.37)
    elif person==20:   # Rusk. Rolled seaman's cap with a rope-bound tassel.
        shell("Stormcloth",[(17.336,9.184,10.718),(20.276,9.621,11.543),
               (24.446,9.231,10.951),(27.466,6.775,8.512,1.174,-1.68),
               (28.252,4.364,5.729,3.216,-1.783),(27.493,2.19,3.834,5.782,-2.831)],
               n=36,tilt=-.067,pleat=.029,folds=12)
        for j in range(3):
            rim("Rust" if j==1 else "Inkblue",17.26+j*.954,9.491,11.322,.641,-.067)
        for j in range(5):
            stroke("Ochre" if j==3 else "Sand",[(6.32,-2,26.31),(8.621,-2.44,24.729),
                   (10.19+.28*(j-2),-2.619+.461*(j-2),22.14),(10.69+.42*(j-2),-2.745,19.612)],
                   [.14,.292,.362,.217],5)
        pin(-6.14,7.714,18.569,"Brass",.882)
    elif person==21:   # Sela. Blue enamel crest of the assayers' guild.
        swept_bun(0,-8.229,23.447,1.183)
        circlet("Inkblue",17.183,1.636,9.674,11.298,-.084)
        rim("Gold",18.726,9.812,11.443,.167,-.084)
        for k in range(-5,6):
            a=k*.189
            u=sin(a)
            v=cos(a)
            rod("Brass",(2.36*u,-2.416,20.51),(11.128*u,-2.649,21.038+10.161*v),.178,6)
            oval("Inkblue",10.416*u,-2.587,20.995+9.528*v,.961,.612,1.416,7,5)
            pin(11.216*u,-2.634,21.191+10.731*v,"Jade" if k%2 else "PearlGrey",.533)
        for s in sides:
            rod("Gold",(s*1.91,9.924,18.16),(0,10.801,16.519),.164)
        oval("Jade",0,10.91,16.667,.621,.431,.811,8,5)
