"""Rigger performances in centimetres. The player faces -Y and the floor is Z=0.
The gait solver owns the pelvis and legs. This layer owns the spine through fingertips.
"""
from math import atan, atan2, cos, pi, radians, sin, sqrt
from mathutils import Matrix, Quaternion as Q, Vector as V
from motion_gait import X,Y,Z,turn

def _ease(q,a,b):
    u=max(0.,min(1.,(q-a)/(b-a)))
    return u*u*(3-2*u)

def _curve(f,rows):
    # Monotone Hermite through the wrist, finger and ocular attention beats.
    def slope(i,j):
        if i==0 or i==len(rows)-1:return 0.
        a,b,c=rows[i-1:i+2]
        u=(b[j]-a[j])/(b[0]-a[0])
        v=(c[j]-b[j])/(c[0]-b[0])
        return 0. if u*v<=0. else 2*u*v/(u+v)
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        if f<=b[0]:
            h=b[0]-a[0];q=max(0.,(f-a[0])/h)
            return tuple(a[j]+(b[j]-a[j])*q*q*(3-2*q)+
                         h*q*(1-q)*(slope(i,j)*(1-q)-slope(i+1,j)*q)
                         for j in range(1,len(a)))
    return rows[-1][1:]

# Frame, wrist XYZ, pitch, roll, yaw, finger curl, fan and thumb opposition.
# The reach closes after the camera's contact. The left palm opens, closes and turns over.
_REACH=[
    (0,29,-5,91,-88,-85,3,.32,.20,.46),
    (6,30,-16,102,-57,-86,9,.46,.11,.55),
    (11,24,-37,127,-16,-112,12,.24,.23,.39),
    (16,15,-46,141,7,-143,12,.075,.37,.20),
    (22,10,-53,146,3,-154,13,.17,.24,.39),
    (28,12,-48,143,5,-147,14,.56,.14,.69),
    (34,22,-38,126,-12,-112,10,.62,.14,.70),
    (39,29,-18,103,-56,-92,10,.5,.16,.57),
    (46,29,-5,91,-88,-85,3,.32,.20,.46)]
_EXAMINE=[
    (0,-29,-5,91,-88,85,-3,.32,.2,.46),
    (11,-29,-19,102,-40,65,-13,.59,.10,.62),
    (19,-23,-31,121,-12,53,-15,.42,.28,.40),
    (26,-14,-35,136,10,42,-14,.28,.34,.28),
    (43,-9,-36,145,20,15,-13,.07,.68,.13),
    (59,-9,-35,146,26,9,-12,.18,.46,.27),
    (76,-8,-34,147,14,15,-16,.75,.18,.72),
    (90,-8,-35,146,10,41,-18,.55,.19,.54),
    (112,-9,-36,145,14,128,-21,.13,.48,.25),
    (130,-10,-36,144,17,150,-17,.09,.31,.22),
    (145,-10,-36,143,10,118,-12,.27,.23,.34),
    (158,-20,-32,124,-10,77,-7,.44,.13,.48),
    (166,-28,-19,102,-47,80,-7,.41,.10,.52),
    (174,-29,-5,91,-88,85,-3,.32,.2,.46)]

def _digits(orient,side,s,curl,spread,thumb):
    # Transform the camera rig's rotations into the wrist's body rest basis.
    # A slight cascade from index to little finger prevents a flat paddle silhouette.
    for i,name in enumerate(('index','middle','ring','pinky')):
        c=curl*(.78,.92,1.025,1.12)[i]
        orient('meta_'+name+side,turn(Z,s*curl*(3,1,-3,-7)[i])@turn(Y,s*c*(1,2,4,7)[i]))
        cancel=Q(X,atan((1.4-i)*.024)-atan((1.4-i)*.19))
        for k,amount in enumerate((61,76,40)):
            q=turn(Y,s*((4,3,2)[k]+amount*c))
            if k==0:q=turn(X,-spread*(8,2,-3,-9)[i])@q
            else:q=cancel@q
            orient('digit%d_%d'%(i+1,k)+side,q@cancel.inverted())
    for k,(bend,pivot) in enumerate(((27,43),(2,10),(33,14))):
        orient('digit0_'+str(k)+side,turn(X,pivot*thumb)@turn(Y,s*((1,0,1)[k]+bend*thumb)))

# Transform from the camera bind space to the standing bind space in player_body.wrist.
_CAMERA=Matrix.Diagonal((1.,-1.,1.))
def _wrist_goal(s,pitch,roll,yaw):
    source=turn(Z,yaw)@turn(X,pitch)@turn(Y,roll)
    basis=Matrix(((0,0,-s),(-s,0,0),(0,-1,0)))
    return (_CAMERA@source.to_matrix()@basis.transposed()).to_quaternion()

def _aim(s,shoulder,wrist,hand):
    # Two-link IK with a side-biased pole. Keep a slight bend through full extension.
    u=V((5*s,0,-26));v=V((4*s,-2,-25))
    d=wrist-shoulder
    length=min(d.length,u.length+v.length-.35)
    axis=d.normalized()
    pole=V((s*.53,.49,-1))
    pole=(pole-axis*axis.dot(pole)).normalized()
    run=(u.length_squared-v.length_squared+length*length)/(2*length)
    arm=axis*run+pole*sqrt(max(0.,u.length_squared-run*run))
    upper=u.rotation_difference(arm)
    lower=v.rotation_difference(axis*length-arm)
    # Distribute pronation to the forearm so the sleeve turns with the wrist.
    roll=lower.inverted()@hand
    if roll.w<0:roll.negate()
    twist=2*atan2(V((roll.x,roll.y,roll.z)).dot(v.normalized()),roll.w)
    lower=lower@Q(v.normalized(),twist*.75)
    return upper,lower,hand

def perform(key,t,orient):
    """Emit rotations in armature rest axes at one sample, preserving leg IK."""
    if key not in ('Stand','Walk','Sprint','Reach','Examine'):raise ValueError(key)
    p=t*2*pi
    fast=key=='Sprint'
    walking=fast or key=='Walk'
    reach=key=='Reach'
    study=key=='Examine'
    f=t*(46 if reach else 174)
    focus=_ease(f,1,15)*_ease(f,44,28) if reach else _ease(f,3,33)*_ease(f,172,149) if study else 0.
    breath=sin(p)-.15*sin(2*p)
    if walking:
        # Invert the planted pelvis component from motion_gait.Walk before
        # applying counter-rotation, weight transfer and impact damping.
        pelvis=turn(Z,(6.6 if fast else 5.8)*cos(p-.08))@turn(Y,-2.35*sin(p+.41))
        load=cos(2*p-.98)
        lean=14.2 if fast else 4.4
        spine=turn(X,lean*.68+(.98 if fast else .51)*load)@turn(Y,1.55*sin(p-.31))@turn(Z,-2.3*cos(p-.03))
        chest=turn(Z,-(8.1 if fast else 5.8)*cos(p-.13))@turn(X,lean+(1.6 if fast else .69)*load)@turn(Y,2.12*sin(p-.49))
        neck=turn(X,(5.9 if fast else 2.4)+.67*cos(2*p-1.5))@turn(Z,-1.52*cos(p-.42))
        head=turn(X,(3.2 if fast else .9)+.4*cos(2*p-2.23))@turn(Y,.61*sin(p-.75))@turn(Z,-.69*cos(p-.69))
    else:
        pelvis=Q()
        squeeze=sin(pi*t)**2 if reach else 0.
        spine=turn(X,1.01+.45*breath+6.2*squeeze+2.1*focus*study)@turn(Y,.63*sin(p)-1.7*squeeze)
        chest=turn(Z,1.18*sin(p)-10.7*squeeze+4.3*focus*study)@turn(X,1.5+.91*breath+7.3*squeeze+2.3*focus*study)@turn(Y,.88*sin(p)-2.2*squeeze)
        gaze=(2.1*sin(p-.52)+1.1*sin(2*p+.32))*(1-focus)+(6.4 if reach else -10.8)*focus
        downward=(8.6 if reach else 21.8)*focus
        neck=turn(Z,.47*gaze)@turn(X,.48*downward+.23*breath)
        head=turn(Z,gaze)@turn(X,downward+.47*breath)@turn(Y,.95*sin(p)+focus*study*3.2)
    orient('spine',pelvis.inverted()@spine)
    orient('chest',spine.inverted()@chest)
    orient('neck',chest.inverted()@neck)
    orient('head',neck.inverted()@head)
    for s,side in ((-1,'_L'),(1,'_R')):
        active=(study and s<0) or (reach and s>0)
        if walking:
            lead=s*cos(p-.19)
            # Lead with the shoulder. The wrist trails the forearm at reversal.
            collar=turn(Z,-(3.5 if fast else 2.18)*cos(p-.06))@turn(Y,-s*(1.1+.94*sin(2*p-.46)))
            upper=turn(Z,-s*(9 if fast else 4)*lead)@turn(X,(18.3 if fast else 3.7)-(32.4 if fast else 19.7)*lead)@turn(Y,-s*(3.6 if fast else 2.7))
            lower=turn(X,(-67 if fast else -16)-(11.4 if fast else 6.7)*s*cos(p-.39))@turn(Z,-s*(11.2 if fast else 4.4))
            hand=turn(X,4.2*s*cos(p-.65))@turn(Y,s*(4.6+1.73*sin(p-.66)))@turn(Z,-s*(10 if fast else 6))
            curl=(.7 if fast else .36)+.032*s*cos(p-.71)
            spread=.095 if fast else .17
            thumb=.49+.31*curl
        else:
            bias=(focus if active else -.24*focus)
            collar=turn(Z,-s*(.48*breath+6.4*bias))@turn(Y,-s*(.81*breath+4.1*bias))
            upper=turn(X,5.7+1.09*s*sin(p)-10*bias)@turn(Y,-s*(1.56+1.1*abs(bias)))
            lower=turn(X,-13.7-.94*sin(p-.38*s)-11.2*abs(bias))
            hand=turn(Y,s*(2.5+1.2*sin(p-.89)))@turn(Z,-s*(5.2+.84*cos(p)))
            curl=.34+.027*sin(p-.4*s)
            spread=.18
            thumb=.49+.21*curl
            if active:
                x,y,z,pitch,roll,yaw,c,fan,opposition=_curve(f,_REACH if reach else _EXAMINE)
                mix=_ease(f,0,4)*_ease(f,46,42) if reach else _ease(f,0,7)*_ease(f,174,167)
                sternum=V((0,0,103))+spine@V((0,-1,19))
                pivot=sternum+chest@V((6*s,1,21))
                shoulder=pivot+(chest@collar)@V((s*13,1,-2))
                a,b,h=_aim(s,shoulder,V((x,y,z)),_wrist_goal(s,pitch,roll,yaw))
                upper=upper.slerp((chest@collar).inverted()@a,mix)
                lower=lower.slerp(a.inverted()@b,mix)
                hand=hand.slerp(b.inverted()@h,mix)
                curl+=(c-curl)*mix
                spread+=(fan-spread)*mix
                thumb+=(opposition-thumb)*mix
        orient('clavicle'+side,collar)
        orient('upper'+side,upper)
        orient('lower'+side,lower)
        orient('hand'+side,hand)
        _digits(orient,side,s,curl,spread,thumb)

