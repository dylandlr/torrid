"""Blender kit for the Ninth Bell. Local +Y faces forward in game."""
from court import *
bpy.context.preferences.filepaths.save_version=0
def ring(m,x,y,z,r,w=.009,n=36):
    def pt(i):return (x+r*cos(tau*i/n),y,z+r*sin(tau*i/n))
    for i in range(n): beam(m,pt(i),pt(i+1),w,6)
def orb(m,x,y,z,r,n=16):
    turn(m,x,y,[(max(.0001,r*sin(pi*i/10)),z-r*cos(pi*i/10)) for i in range(11)],n)
def sun(m,y,r,count,reach):
    for i in range(count):
        a=i*tau/count
        beam(m,(r*cos(a),y,r*sin(a)),(reach*cos(a+.05),y,reach*sin(a+.05)),.005)
def jewel(x,y,z,r,c):
    orb(c,x,y,z,r)
    ring('Gold',x,y,z,r*1.02,.004,18)
def vane(m,points,w):
    i=g.points([(x,y+d,z) for d in (-w,w) for x,y,z in points])
    n=len(points)
    g.face(m,*range(i,i+n));g.face(m,*reversed(range(i+n,i+2*n)))
    for j in range(n):
        k=(j+1)%n
        g.face(m,i+j,i+j+n,i+k+n,i+k)
def finish(key):g.finish(key)
# Sun moths. Each wing and each iris spins on its own pivot.
for k in range(4):
    orb('Black',0,0,0,.202,28)
    ring('Gold',0,-.01,0,.215,.023)
    ring('Bronze',0,-.04,0,.253,.012)
    for i in range(12):
        a=i*tau/12
        x,z=cos(a),sin(a)
        beam('Gold',(.13*x,-.14,.13*z),(.245*x,.01,.245*z),.016)
        orb('Sun',.235*x,-.025,.235*z,.014,8)
    jewel(0,-.174,0,.118,'Sun')
    orb('Wine',0,-.264,0,.057)
    ring('Gold',0,-.243,0,.097,.012)
    for s in (-1,1):
        beam('Gold',(.09*s,0,.17),(.19*s,.03,.38),.011)
        jewel(.19*s,.03,.38,.029,'Sun')
        beam('Brass',(.11*s,0,-.14),(.18*s,.02,-.36),.009)
    if k==3:
        ring('Sun',0,.1,0,.365,.012)
        sun('Gold',.1,.365,32,.476)
    finish('Warden'+str(k))
    for side in (-1,1):
        for i in range(6):
            x=.91-.066*i;z=.37-i*.125
            p=[(side*.11,0,.08-i*.022),(side*x,.02,z),(side*(x-.12),0,z-.098),(side*.16,0,-.098)]
            if side>0:p.reverse()
            vane('Jade' if i%2 else 'Cobalt',p,.012)
            beam('Gold',(.115*side,-.015,.06-i*.025),(x*side,-.015,z),.011)
            beam('Sun',(.35*side,-.018,(z+.04-i*.02)*.35),(.82*x*side,-.019,z*.8),.004)
        finish(('WingL' if side<0 else 'WingR')+str(k))
    ring('Sun',0,0,0,.32,.007)
    sun('Sun',0,.32,12,.38)
    finish('Tell'+str(k))
# A gravity-bound astrolabe and a three-petalled sun bell.
for i in range(2):
    c='Glow' if i==0 else 'Sun'
    for y,r in ((0,.065),(.08,.089),(.23,.064),(.34,.042)):
        ring('Gold',0,y,0,r,.008)
        ring('Bronze',0,y+.012,0,r,.007)
    for j in range(7 if not i else 3):
        a=j*tau/(7 if not i else 3)
        path=[(cos(a)*r,y,sin(a)*r) for y,r in ((0,.061),(.09,.089),(.22,.122 if i else .065),(.36,.075 if i else .035))]
        for l in range(3):beam('Black',path[l],path[l+1],.021)
        beam('Gold',path[0],path[1],.009)
        jewel(*path[2],.024,c)
    orb('Jade' if not i else 'Wine',0,.04,0,.064)
    jewel(0,-.012,0,.036,c)
    beam(c,(0,.08,0),(0,.41,0),.019)
    sun('Gold',.04,.043,20,.071)
    if i:ring('Sun',0,.24,0,.128,.004)
    finish('Sunbell' if i else 'Starling')
# A lunar crescent and a clock mallet, suspended above their seal.
for i in range(2):
    beam('Black',(0,0,-.17),(0,0,.27),.026)
    for z in range(-15,25,3):band('Gold',0,0,.028,z*.01,.005,.006,16)
    jewel(0,0,-.149,.039,'Glow')
    if not i:
        p=[(-.08,0,.04),(-.088,0,.22),(-.02,0,.45),(.134,0,.67),(.035,0,.355),(.03,0,.086)]
        vane('Jade',list(reversed(p)),.015)
        for a,b in zip(p,p[1:]):beam('Glow',a,b,.008)
        beam('Gold',(-.17,0,.025),(.12,0,.025),.018)
        jewel(0,0,.056,.041,'Glow')
    else:
        box('Black',0,0,.285,.32,.105,.13,0,.015)
        for s in (-1,1):
            box('Gold',s*.132,0,.285,.04,.138,.165,0,.008)
            box('Sun',s*.095,0,.285,.015,.119,.137)
        jewel(0,-.05,.286,.066,'Sun')
    finish('Mallet' if i else 'Crescent')
for n,c in [('Tonic','Sun'),('Dew','Glow')]:
    turn('Wine' if n=='Tonic' else 'Jade',0,0,[(.031,-.075),(.065,-.03),(.063,.018),(.026,.06),(.026,.092)],8 if n=='Dew' else 24)
    for z,r in [(-.04,.061),(.007,.069),(.067,.033),(.084,.036)]:
        band('Gold',0,0,r,z,.008,.011,20)
    jewel(0,-.061,0,.026,c)
    orb('Gold',0,0,.098,.026)
    finish(n)
for n,c in [('Still','Glow'),('Toll','Sun'),('Slip','Mist')]:
    ring(c,0,0,0,1,.014,64)
    ring('Gold',0,0,0,.93,.011,64)
    sun(c,0,.84,32,1.06)
    finish(n)
for i in range(18):
    beam('Glow' if i<3 else 'Sun',(0,0,0),(0,1,0),.010 if i<3 else .018)
    finish('Trace'+str(i))
export('Ninth.tide')
for i,obj in enumerate(bpy.context.scene.objects):
    if obj.type=='MESH':obj.location=((i%6)*2.4,0,(i//6)*2.3)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Art'/'NinthBell.blend'),compress=True)

