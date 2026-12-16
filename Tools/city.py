"""Vey's six inhabited wards. Blender +Y faces up Bell Street."""
from court import *
from undercroft import at
from contextlib import contextmanager
import houses
bpy.context.preferences.filepaths.save_version=0
names=[
 [
  "High Ward",
  "Charity Hospital",
  "Night Dispensary",
  "Undertaker’s House"
 ],
 [
  "Low Gardens",
  "Seed Exchange",
  "Grafting House",
  "Orchard Kitchen"
 ],
 [
  "Brassworks",
  "Bell Foundry",
  "Apprentice Hall",
  "Clock Inspector’s House"
 ],
 [
  "Dyers’ Close",
  "Iri’s Dyeworks",
  "Roll School",
  "Launderers’ Court"
 ],
 [
  "Pilots’ Row",
  "Reed House",
  "Fare Office",
  "Ferrymen’s Inn"
 ],
 [
  "Salt Court",
  "Salt Registry",
  "Relief Bank",
  "Petition Chapel"
 ]
]
PIVOT=(0,350,0)
rng=random.Random(4169)
R=rng.uniform
parts=[]
city=dict(bounds=[-38.9,-49,38.9,49],homes=[],upper=[],landings=[],walls=[],lights=[],districts=[q[0] for q in names])
def wall(x,y,w,h):
    city['walls'].append([x-w/2,y-h/2,x+w/2,y+h/2])
def lamp(x,y,h,p=510,r=4.6,c=(1,.44,.15)):
    city['lights'].append([x,y,h,*c,p,r])
def finish(name):
    g.finish('Wds'+name,PIVOT)
def ball(m,x,y,z,r,n=9):
    turn(m,x,y,[(max(.001,r*sin(i*pi/6)),z-r*cos(i*pi/6)) for i in range(7)],n)
def words(name,x,y,z,yaw,w=4.46,h=.42):
    # Real cut lettering follows the face of each lintel.
    data=bpy.data.curves.new('Type','FONT')
    data.body=name.upper().replace('’',"'")
    data.align_x='CENTER';data.align_y='CENTER'
    data.font=font;data.resolution_u=3
    obj=bpy.data.objects.new('Sign',data);bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.update()
    k=min(w/obj.dimensions.x,h/obj.dimensions.y)
    mesh=obj.to_mesh()
    mesh.calc_loop_triangles()
    with at(g,x,y,z,yaw,True):
        for face in mesh.loop_triangles:
            g.quad('Mist',*[tuple(mesh.vertices[i].co*k) for i in face.vertices])
    obj.to_mesh_clear();bpy.data.objects.remove(obj,do_unlink=True)
font=bpy.data.fonts.load(str(ROOT/'Content/Story/ExchangeSans.ttf'))
def house(i,x,y,flip):
    a=pi if flip else 0
    s=-1 if flip else 1
    name=names[i//3][i%3+1]
    with at(g,x,y,0,a):
        info=houses.build(g,i)
        import ward_fronts
        ward_fronts.add(g,i)
        for x0,y0,x1,y1 in info['walls']:
            wall(x+s*(x0+x1)/2,y+s*(y0+y1)/2,abs(x1-x0),abs(y1-y0))
        for u,v,z,r,b,c,p,d in info['lights']:
            lamp(x+s*u,y+s*v,z,p,d,(r,b,c))
        u,v,z=info['focus']
        band('Glow',u,v,.146,z+.028,.018,.012,24)
    words(name,x,y-s*4.929,3.77,a)
    import ward_heights,ward_shophouses,ward_quayside
    (ward_heights,ward_shophouses,ward_quayside)[i//6].dress(g,i,x,y,s,words)
    city['homes'].append(dict(name=name,id='ward%02d'%i,center=[x,y],door=[x,y-s*5.45],focus=[x+s*u,y+s*v,z]))
    def place(p):return [x+s*p[0],y+s*p[1],p[2]]
    def rect(q):
        x1,y1,x2,y2=q
        return [x+min(s*x1,s*x2),y+min(s*y1,s*y2),x+max(s*x1,s*x2),y+max(s*y1,s*y2)]
    if info['lift']:
        city['landings'].append(dict(home=i,lift=place(info['lift']),spawn=place([0,-3.07,1.67]),sign=s))
    import upper_story
    for loft in info['upper']:
        code='%02d_%d'%(i,loft['level'])
        who,title=next(((n,q[2]) for n,q in enumerate(upper_story.cases,16) if q[3]==code),(-1,""))
        city['upper'].append(dict(home=i,id='loft'+code,name=upper_story.floor_labels[code],level=loft['level'],
            resident=who,title=title,sign=s,z=loft['z'],bounds=rect(loft['bounds']),walls=list(map(rect,loft['walls'])),
            spawn=place(loft['spawn']),lift=place(loft['lift']),focus=place(loft['focus']),
            lights=[place(light)+list(light[3:]) for light in loft['lights']]))
def paving():
    box('Ash',0,0,-1,80,100,1.92)
    edge_rng=random.Random(7980)
    # Individually set running bonds, inlaid side bands, tram tracks and drains.
    for j in range(-63,63):
        y=(j+.5)*.8
        for i in range(-27,27):
            x=(i+.25+.5*(j%2))*1.5
            if abs(x)>6.15 and abs(y%16-8)<4.85 and abs(abs(x)-19.5)>2.05 and abs(x)<33.2:
                # Keep independent randomness so lamps, plants and debris never move.
                if not (abs(abs(x)-12)<3.35 or abs(abs(x)-27)<3.35) or abs(y%16-8)>2.7:
                    box(edge_rng.choice(('Stone','Slate','Lichen','Ash')),x,y,-.055,1.482,.78,.102,0,.009)
                continue
            sel=['Slate','Basalt','Lichen','Slate'] if abs(x)<5 else (['Marble','Stone','Ash','Lichen'] if x<0 else ['Slate','Stone','Ash','Porphyry'])
            box(rng.choice(sel),x,y,-.052+R(-.01,.01),1.482,.78,.102,R(-.007,.007),.012)
    for d in [-1,1]:
        for r,m in [(1.32,'Bronze'),(4.48,'Iron'),(4.64,'Brass')]:
            box(m,d*r,0,.012,.081,100,.036)
        for j in range(-22,23):
            box('Gold',4.81*d,j*2.2,.03,.16,.16,.035,.785)
        for j in range(-6,7):
            box('Iron',d*4.15,j*7.8,.015,.44,1.22,.05)
            for k in range(10):box('Bronze',d*4.15,j*7.8-.54+.12*k,.046,.42,.047,.03)
    for y in [-32,0,32]:
        for s in [-1,1]:
            box('Brass',0,y+s*2.57,.022,78,.065,.026)
        for r in (1.74,1.85,2.35):band('Gold',0,y,r,.034,.043,.017,60)
        for j in range(16):
            a=tau*j/16
            box('Brass',2.1*cos(a),y+2.1*sin(a),.037,.25,.1,.018,a)
    # Tyre ruts, chips, grit, loose shale, glass and dead leaves clustered near the gutters.
    for j in range(630):
        x=rng.choice([-36,-33,-20,-6,-4,4,6,20,33,36])+R(-.55,.55)
        y=R(-49,49)
        for i in range(rng.randint(3,10)):
            r=R(.015,.093)
            xx=x+R(-.4,.4); yy=y+R(-.82,.82)
            p=g.points([(xx+r*cos(a),yy+r*.71*sin(a),.016) for a in (0,1.12,2.46,3.92,5.05)]+[(xx+.28*r,yy,.014+R(.2,.87)*r)])
            m=rng.choice(['Shale','Marl','Salt','Lichen','Bronze','Wine','Canvas'])
            for t in range(5):g.face(m,p+t,p+(t+1)%5,p+5)
    finish('Paving')
def leaves(x,y,z,height,width,color,angle,hang=.4):
    c=cos(angle);s=sin(angle)
    end=(x+height*c,y+height*s,z-hang*height)
    spine=(x+c*height*.44,y+s*height*.44,z+height*.14)
    pts=[(x,y,z),(spine[0]+s*width,spine[1]-c*width,z+.05*height),end,spine,(spine[0]-s*width,spine[1]+c*width,z+.015*height)]
    i=g.points(pts)
    for k in [(0,1,3),(1,2,3),(2,4,3),(4,0,3)]:
        g.face(color,*(i+a for a in k))
        g.face(color,*(i+a for a in reversed(k)))
def tree(x,y,size,kind):
    with at(g,x,y):
        turn('Stone',0,0,[(.54,0),(.46,.25),(.64,.73),(.69,.81),(.6,.87)],9)
        band('Gold',0,0,.67,.73,.06,.055,9)
        turn('Ash',0,0,[(.57,.85),(.57,.89)],9)
        beam('Wood',(.07,0,.8),(-.08,.03,size*.62),.16,8)
        for j in range(7):
            a=j*2.40
            h=size*R(.67,1.06)
            p=(R(.57,1.13)*cos(a),R(.57,1.13)*sin(a),h)
            joint=(.62*p[0],.72*p[1],h*.77)
            beam('Wood',(-.08,.03,size*.60),joint,.081,7)
            beam('Wood',joint,p,.044,6)
            for t in range(4):
                u,v,z=p;u+=R(-.47,.47);v+=R(-.47,.47);z+=R(-.4,.37)
                beam('Wood',p,(u,v,z),.017,5)
                for w in range(11):
                    leaves(u,v,z+R(-.14,.13),R(.26,.71),R(.08,.24),rng.choice(kind),R(0,tau),R(-.5,.8))
                if t==1:ball('Canvas',u,v,z-.17,.104,5)
streamers=[]
def garland(a,b,mats,n=17):
    p=a
    for j in range(1,n+1):
        t=j/n
        end=tuple((1-t)*u+t*v for u,v in zip(a,b))
        x,y,z=end
        end=(x,y,z-.71*sin(pi*t))
        beam('Canvas',p,end,.018,5)
        if j%2:
            u,v,h=p
            col=rng.choice(mats)
            streamers.append((p,end,col))
        p=end
def streetlife():
    for z,y in enumerate([-32,0,32]):
        for sign in (-1,1):
            tone=[['Canvas','Velvet','Wine'],['Roof','Brass','Jade'],['Ivory','Green','Lime']][z]
            for x in [9,18,24,30]:
                garland((sign*x,y-4,6.1),(sign*(x+2),y+4,5.8+R(-.25,.65)),tone,10)
            # public notices and bundles of letters
            with at(g,sign*4.62,y+3.48,0,pi if sign>0 else 0):
                for x in [-.65,.65]:box('Iron',x,0,1.08,.103,.115,2.16)
                box('Wood',0,0,1.55,1.43,.13,1.09,0,.037)
                box('Brass',0,0,2.12,1.56,.21,.059)
                for k in range(8):
                    u=k%4*.303-.44;v=1.33+.45*(k//4)+R(-.04,.04)
                    box(rng.choice(['Marble','Canvas','Ivory']),u,-.078,v,.275,.018,.354)
                    for l in range(4):box('Wine',u,-.089,v+.1-.047*l,R(.114,.22),.009,.012)
                box('Roof',0,0,2.28,1.78,.81,.118,0,.04)
            wall(sign*4.62,y+3.48,1.5,.21)
            # benches outside the houses, flowerboxes at lane corners
            for j in (0,1):
                x=sign*34.57;v=y+(-7 if j==1 else 7)
                for t in range(4):
                    box('Wood',x-.29+t*.18,v,.53,.152,2.13,.087)
                for t in range(3):box('Wood',x+.38*sign,v,.69+.152*t,.06,2.1,.114)
                for d in (-1,1):
                    for e in (-1,1):
                        box('Iron',x+e*.27,v+d*.88,.276,.1,.084,.55)
                    box('Iron',x+sign*.36,v+d*.88,.76,.073,.088,.78)
                wall(x,v,.79,2.16)
                for a in (-1,1):
                    u=17.77*sign; q=y+(-1 if j else 1)*4.53+a*.22
                    turn('Porphyry',u,q,[(.13,0),(.25,.43),(.26,.45)],10)
                    for k in range(16):
                        leaves(u,q,.45,R(.15,.47),.06,rng.choice(['Green','Cypress','Lime']),R(0,tau),R(-1.1,.4))
                wall(u,q-.22,.52,1.02)
    for n in range(16):
        z=R(.6,1.1);x=rng.choice([-1,1])*R(34.3,37.1);y=R(13.6,17.4)*rng.choice([-1,1])
        turn('Wood',x,y,[(.31,.01),(.42,z*.48),(.33,z)],13)
        for h in (.16,.71):band('Iron',x,y,.42,h*z,.08,.066,13)
        wall(x,y,.82,.82)
    # Clay pipe channels and waxed-canvas pennants on the two long walks.
    for s in [-1,1]:
        for x in (37.95,38.48):
            beam('Bronze',(s*x,-49,.18),(s*x,49,.18),.146)
            for j in range(-15,16):
                beam('Iron',(s*x,3*j,.18),(s*x,3*j+.156,.18),.19)
    finish('Life')
    # Keep all 120 cloth panels in their own mesh. Each 20 cm drop
    # corresponds to one row in the wind solver. The top edge is pinned.
    for q,(a,b,tone) in enumerate(streamers):
        def node(i,j):
            f=i/4
            x,y,z=[u+f*(v-u) for u,v in zip(a,b)]
            drop=j/3
            # Exactly 20 cm of lateral offset per unit drop. The loom can
            # recover this coordinate even across UV seams and folded hems.
            z-=drop*(.64+.033*sin(q*1.44)-(.17*(1-abs(2*f-1)) if q%4==0 else .0))
            return x+.20*drop,y,z
        for i in range(4):
            for j in range(3):
                mat='Canvas' if q%3==1 and i==0 else tone
                face=node(i,j),node(i+1,j),node(i+1,j+1),node(i,j+1)
                g.quad(mat,*face)
                g.quad(mat,*face[::-1])
    finish('Pennants')
def streetlamp(x,y,d,side):
    with at(g,x,y):
        turn('Iron',0,0,[(.31,0),(.32,.26),(.17,.38),(.11,1.1),(.063,3.5),(.13,3.8),(.02,4.22)],10)
        for z in (.26,1,2.75,3.75):band('Brass',0,0,.17,z,.048,.07,10)
        beam('Bronze',(0,0,2.78),(.69*side,0,3.53),.042)
        beam('Iron',(0,0,3.55),(.87*side,0,3.55),.057)
        turn('Sun' if d%2 else 'Mist',.74*side,0,[(.11,2.85),(.24,3.31),(.21,3.45)],6)
        turn('Brass',.74*side,0,[(.29,3.4),(.16,3.57),(.01,3.69)],6)
        for i in range(6):
            a=tau*i/6
            beam('Iron',(.74*side+.11*cos(a),.11*sin(a),2.85),(.74*side+.24*cos(a),.24*sin(a),3.38),.017,5)
    wall(x,y,.55,.55)
    lamp(x+.74*side,y,3.16,720,5.3,(1,.48,.16) if d%2 else (.22,.82,1))
def court_floor(d):
    # Each public yard has its own working surface. The street course runs
    # underneath it to cover the irregular gaps at the parcel boundaries.
    finishers=random.Random(3346+d)
    trim=['Cobalt','Cypress','Brass','Jade','Iron','Gold'][d]
    bed=['Marble','Lichen','Basalt','Stone','Ash','Stone'][d]
    box(bed,0,0,.010,9.7,8.46,.012)
    for s in (-1,1):
        box(trim,0,s*4.16,.029,9.6,.074,.017)
        box(trim,s*4.79,0,.029,.07,8.34,.017)
    if d==0:
        for j in range(13):
            for k in range(11):
                tone='Ivory' if (j+k)%2==0 else 'Marble'
                box(tone,(j-6)*.72,(k-5)*.73,.022,.704,.71,.01)
        for x in (-2.1,0,2.1):
            box('Cobalt',x,-1.78,.034,.46,1.4,.012)
            box('Cobalt',x,-1.78,.035,1.4,.46,.012)
    elif d==1:
        for j in range(16):
            for k in range(9):
                box(finishers.choice(('Stone','Lichen','Marl')),(j-7.5)*.59,(k-4)*.9,.022,.57,.884,.009)
        for x in (-3.25,3.25):
            for y in (-2.7,0,2.7):
                for n in range(16):
                    a=n*tau/16
                    box('Wood',x+.99*cos(a),y+.99*sin(a),.038,.25,.36,.019,a)
    elif d==2:
        for i in range(9):
            for j in range(7):
                x,y=(i-4)*1.04,(j-3)*1.165
                box('Iron' if (i+j)%3 else 'Slate',x,y,.022,1.02,1.145,.012)
                for s in (-1,1):
                    box('Bronze',x+.427*s,y+.49*s,.035,.067,.067,.018,.785)
        for x in (-2.7,0,2.7):
            band('Brass',x,0,1.3,.036,.039,.015,28)
    elif d==3:
        for i in range(12):
            for k in range(10):
                box(finishers.choice(('Slate','Lichen','Stone')),(i-5.5)*.78,(k-4.5)*.805,.021,.761,.784,.009)
        for s in (-1,1):
            box('Black',0,s*1.7,.03,9.4,.39,.007)
            for n in range(64):
                box('Bronze',(n-31.5)*.146,s*1.7,.039,.038,.42,.009)
            for j in range(18):
                r=finishers.uniform(.025,.157)
                turn(finishers.choice(('Cobalt','Jade','Wine')),finishers.uniform(-3.7,3.7),s*finishers.uniform(.66,1.47),[(r,.029+j*.0002),(r,.031+j*.0002)],9)
    elif d==4:
        for i in range(38):
            x=(i-18.5)*.248
            box(finishers.choice(('Wood','Wood','Ash')),x,0,.023,.235,8.1,.012)
            for s in (-1,1):
                box('Iron',x,s*3.88,.035,.061,.068,.014)
        for s in (-1,1):
            box('Iron',0,s*2.54,.038,9.36,.11,.019)
            for j in range(-9,10):
                box('Brass',j*.47,s*2.71,.033,.034,.22 if j%3==0 else .13,.014)
    else:
        for i in range(11):
            for j in range(10):
                box('Marble' if (i+j)%2 else 'Stone',(i-5)*.847,(j-4.5)*.81,.022,.829,.795,.012)
        for r in (1.7,2.65,3.52,3.64):band('Gold',0,0,r,.036,.05,.011,48)
        for j in range(32):
            a=tau*j/32
            box('Porphyry',3.1*cos(a),3.1*sin(a),.036,.41,.41,.013,a+.785)
            box('Gold',3.1*cos(a),3.1*sin(a),.047,.14,.14,.012,a+.785)
def square(d,x,y):
    with at(g,x,y):
        court_floor(d)
        if d==0: # unclaimed ward beds under a colonnade
            for a in [-3,3]:
                for b in (-3,3):
                    turn('Marble',a,b,[(.46,0),(.34,.4),(.23,4.6),(.49,5.1)],10)
                    wall(x+a,y+b,.75,.75)
            for i in range(12):box('Roof' if i%2 else 'Ivory',0,i*.56-3.1,5.12,7.2,.55,.12)
            for i in (-2.1,0,2.1):
                box('Bronze',i,1.3,.5,1.46,2.65,.15)
                box('Ivory',i,1.3,.68,1.43,2.61,.28,0,.09)
                box('Velvet',i,1,.84,1.39,1.89,.06)
                box('Marble',i,2.29,.88,1.04,.52,.2,0,.074)
                for xx in [-.68,.68]:
                    for yy in [.03,2.57]:beam('Iron',(i+xx,yy,0),(i+xx,yy,1.2),.039)
                wall(x+i,y+1.3,1.48,2.65)
        elif d==1: # espaliered pear orchard
            for u in (-3.25,3.25):
                for v in (-2.7,0,2.7):
                    tree(u,v,3.8,['Green','Lime','Cypress'])
                    wall(x+u,y+v,1.32,1.32)
            for j in range(3):box('Ash',0,j*2.2-2.25,.06,4.3,1.56,.15,0,.05)
        elif d==2: # steam batteries
            for i in (-2.7,0,2.7):
                h=7.4-abs(i)
                turn('Bronze',i,0,[(1,0),(1.25,.45),(1.12,h),(.85,h+.37),(.08,h+.56)],20)
                for j in range(6):band('Iron',i,0,1.24,.5+j*h/6,.16,.13,20)
                beam('Brass',(i,-1.17,1),(i,-1.17,h-.4),.081)
                turn('Iron',i,0,[(.33,h),(.27,h+4.4),(.42,h+4.52)],12)
                wall(x+i,y,2.56,2.56)
            for j in range(4):beam('Brass',(-3,0,3.1+j*.35),(3,0,3.1+j*.35),.107)
        elif d==3: # open indigo vats and drying yard
            for i in range(4):
                for u in (-4,4):
                    beam('Wood',(u,i*2-3,0),(u,i*2-3,5),.085)
                    wall(x+u,y+i*2-3,.22,.22)
                beam('Iron',(-4,i*2-3,4.7),(4,i*2-3,4.7),.033)
                for k in range(6):box(['Wine','Jade','Velvet','Cobalt'][(k+i)%4],-3.2+1.25*k,i*2-3,3.67,1.13,.07,2.1,R(-.09,.09))
            for i in [-2.5,0,2.5]:
                band('Wood',i,0,1.01,0,.12,1.07,20)
                turn('Cobalt',i,0,[(.91,.89),(.91,.93)],20)
                wall(x+i,y,2,2)
        elif d==4: # the half-built hull
            for i in range(-9,10):
                w=1.81-.015*i*i; u=.46*i
                for s in (-1,1):
                    beam('Wood',(u,0,.46),(u,s*w,1.6),.084,6)
                    beam('Wood',(u,s*w,1.6),(u,s*w*1.13,2.27),.074,6)
                box('Ash',u,0,.31,.24,2.9,.54)
            box('Bronze',0,0,.55,9,.18,.38)
            beam('Wood',(1.6,0,.57),(1.6,0,8.9),.16)
            for a in (-3,3):beam('Canvas',(a,0,1.65),(1.6,0,8.42),.027)
            wall(x,y,8.7,4)
        else: # public balance under a sun disc
            turn('Basalt',0,0,[(1.51,0),(1.51,.3),(.72,1.1),(.44,5.1),(.82,5.6)],12)
            wall(x,y,2.9,2.9)
            beam('Gold',(-3,0,5.17),(3,0,5.17),.13)
            for u in (-2.7,2.7):
                turn('Bronze',u,0,[(.27,1.06),(1.21,1.52),(1.21,1.61)],18)
                for j in range(3):
                    a=tau*j/3
                    beam('Brass',(u+1.15*cos(a),1.15*sin(a),1.58),(u,0,5.17),.024)
                wall(x+u,y,2.56,2.54)
            ball('Gold',0,0,6.48,1.12,18)

def prom():
    for s in [-1,1]:
        box('Basalt',s*39.4,0,.58,.44,100,1.25)
        box('Brass',s*39.4,0,1.23,.47,100,.082)
        box('Basalt',0,s*49.5,.58,79,.44,1.25)
        box('Gold',0,s*49.5,1.22,79,.47,.078)
        for j in range(-5,6):
            y=8.6*j
            if j not in (-4,0,4):
                tree(36.8*s,y,R(2.7,5.8),['Green','Lichen','Cypress'] if s>0 else ['Canvas','Wine','Red'])
                wall(36.8*s,y,1.25,1.25)
        for i in range(-7,8):
            turn('Marble',s*39.38,6.9*i,[(.39,.52),(.42,1.39),(.11,1.74)],8)
            turn('Gold',5.4*i,49.41*s,[(.37,.64),(.38,1.36),(.08,1.68)],8)
        for j in range(-3,3):
            streetlamp(s*5.04,16*j+6.33,j,-s)
            for p in range(3):
                x=(5.48+.04*p)*s; z=2.44+p*.19
                beam('Bronze',(x,16*j+6,z),(x,16*j+14,z),.033)
            for u in (6.1,14):
                box('Iron',5.5*s,16*j+u,1.53,.18,.18,3)
                wall(5.5*s,16*j+u,.18,.18)
        for j in [-32,0,32]:
            for k in range(4):
                x=s*(8+6.7*k)
                lamp(x,j,4.9,905,6.7)
                beam('Bronze',(x,j-5,6.89),(x,j,5.7),.027)
                beam('Bronze',(x,j+5,6.89),(x,j,5.7),.027)
                turn('Window',x,j,[(.07,4.61),(.33,5.32),(.19,5.65)],6)
                turn('Brass',x,j,[(.46,5.35),(.095,5.74)],6)
    import crossings
    crossings.spans(sys.modules[__name__])
    import horizon
    horizon.build(g)
    import quayside
    quayside.skyline(g,ward=True)
    finish('Spine')
    crossings.moving(sys.modules[__name__])
    # Each clock hand has a separate pivot and runs on the town clock.
    for i in range(2):
        box('Brass' if i else 'Gold',0,0,1.57,.27,.16,6.87-i*2.32)
        ball('Window',0,0,4.81-i*1.14,.225)
        g.finish('WdsHand'+str(i),(0,396.8-i*.22,17))
def build():
    import quayside
    quayside.ink(sys.modules[__name__])
    streamers.clear()
    paving()
    for d,ward in enumerate(names):
        s=d%2*2-1
        y0=32-32*(d//2)
        # Each parcel has a public court in a different corner.
        outside=(d*3+1)%4
        i=3*d
        for k in range(4):
            x=(12 if k%2==0 else 27)*s;y=y0+(8.48 if k<2 else -8.48)
            if k==outside:square(d,x,y)
            else:
                house(i,x,y,k>1)
                i+=1
        import ward_lanes
        ward_lanes.span(g,words,d)
        import ward_ground
        ward_ground.dress(g,d)
        finish('Quarter'+str(d))
    streetlife()
    prom()
    import kerbs
    kerbs.dress(sys.modules[__name__])
    import water_city
    water_city.walks(sys.modules[__name__])
    water_city.district(sys.modules[__name__])
    import harbour_rooms
    harbour_rooms.build(sys.modules[__name__])
    (ROOT/'Content/Models/Streets.json').write_text(json.dumps(city,ensure_ascii=False),encoding='utf-8')
    export('Streets.tide')
    bpy.ops.object.camera_add(location=(0,303,1.65),rotation=(math.radians(98),0,0))
    bpy.context.scene.camera=bpy.context.object
    bpy.ops.object.light_add(type='SUN',rotation=(math.radians(54),math.radians(-17),math.radians(-20)))
    bpy.context.object.data.energy=3
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Art/Streets.blend'),compress=True)
if __name__=='__main__':build()
