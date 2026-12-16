"""Anatomical, in-place gait solver. Centimetres, -Y forward. Phase zero is L heel strike."""
from math import radians, degrees, sin, cos, sqrt, pi
from mathutils import Quaternion, Vector
import numpy as np

X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
sides=('_L','_R')
def turn(axis,degrees_):
    return Quaternion(axis,radians(degrees_))

def spline(t,knots):
    # Hermite velocities are in units per stride. Authored tangents keep both ends C1.
    for (a,x,u),(b,y,v) in zip(knots,knots[1:]):
        if t<=b:
            k=(t-a)/(b-a)
            return x+(y-x)*k*k*(3-2*k)+(b-a)*k*(1-k)*(u*(1-k)-v*k)
    return knots[-1][1]

class Boot:
    def __init__(self,side,ankle,points,scale):
        self.ankle=ankle
        # Centre the shoe itself, even where the scan is asymmetric about the rig.
        pts=points[(points[:,2]<7*scale)&(points[:,0]*side>0)]
        yaw=np.clip(np.arctan(np.polyfit(pts[:,1],pts[:,0],1)[0])+side*.075,-.18,.18)
        self.yaw=Quaternion(Z,float(yaw))
        local=(pts-np.array(ankle))@np.array(self.yaw.to_matrix()).T
        self.x=side*8.3*scale-np.median(local[:,0])
        # Roll about the changing ground contact on the actual sole. Integrating
        # its support radius gives the horizontal ankle travel without toe slip.
        self.angle=np.arange(-24.,61.,.25)
        rad=np.radians(self.angle)
        self.height=-(np.sin(rad[:,None])*local[:,1]+np.cos(rad[:,None])*local[:,2]).min(axis=1)
        self.shift=-np.cumsum((self.height+np.roll(self.height,1))*.5*radians(.25))
        self.shift-=self.shift[96]
    def place(self,p,stride,scale,fast,side):
        strength=min(1.,stride/(126*scale))
        start=-13.*strength
        push=(49. if fast else 43.)*strength
        pitch=spline(p,[(0,start,35),(.092,0,0),(.36,0,0),(.50,push*.40,push*5),
                         (.63,push,0),(.78,11*strength,-255*strength),(.94,start-1,0),(1,start,35)])
        height=np.interp(pitch,self.angle,self.height)
        roll=np.interp(pitch,self.angle,self.shift)
        # Step in world space from the current footprint to the next.
        lead=.248
        y=stride*(p-lead)+roll
        x=self.x
        if p>.60:
            leaving=spline(.60,[(.50,push*.40,push*5),(.63,push,0)])
            release=stride*(.60-lead)+np.interp(leaving,self.angle,self.shift)
            landing=-lead*stride+np.interp(start,self.angle,self.shift)
            y=spline(p,[(.6,release,stride-radians(push*3.2)*np.interp(leaving,self.angle,self.height)),
                        (.655,release+.004*stride,-.66*stride),(.785,-.009*stride,-2.43*stride),
                        (.91,landing-.04*stride,-.65*stride),(.945,landing-.05*stride,0),
                        (1,landing,stride-radians(35)*self.ankle.z)])
            height+=scale*strength*spline(p,[(.60,0,0),(.695,4.1,0),(.795,1.9,0),(.90,3.3,0),(1,0,0)])
            x+=side*scale*1.85*sin(pi*(p-.6)/.4)**2
        return Vector((x,y,height)),turn(X,pitch)@self.yaw

class Walk:
    def __init__(self,head,rest,scale,points,pace,kind):
        self.head,self.rest,self.scale,self.pace=head,rest,scale,pace
        self.fast=kind=='hurry'
        self.boots=[Boot(i,head['foot'+s],points,scale) for s,i in zip(sides,(-1,1))]
    def pose(self,q,rot,move,look=0):
        h,r,scale,fast=self.head,self.rest,self.scale,self.fast
        a=q*pi*2
        def orient(n,Q):
            rot(n,r[n].inverted()@Q@r[n])
        yaw=(6.6 if fast else 5.8)*cos(a-.08)
        roll=-2.35*sin(a+.41)
        pelvis=turn(Z,yaw)@turn(Y,roll)
        offset=Vector((-2.85*sin(a+.09),-.43*sin(2*a-.4),-1.57-1.67*cos(2*a-.81)))*scale
        goals=[]
        for j,s in enumerate(sides):
            sign=2*j-1
            foot,Q=self.boots[j].place((q+.5*j)%1,self.pace,scale,fast,sign)
            hip=h['pelvis']+pelvis@(h['thigh'+s]-h['pelvis'])
            u=h['shin'+s]-h['thigh'+s];v=h['foot'+s]-h['shin'+s]
            reach=u.length+v.length-.26*scale
            d=foot-hip-offset
            limit=foot.z+sqrt(reach**2-d.x*d.x-d.y*d.y)-hip.z
            # Soft reach limit keeps the knee from snapping straight.
            offset.z=.5*(offset.z+limit-sqrt((offset.z-limit)**2+(.78*scale)**2))
            goals.append((s,sign,hip,foot,Q,u,v))
        move('pelvis',offset);orient('pelvis',pelvis)
        for s,sign,hip,foot,Q,u,v in goals:
            delta=foot-hip-offset;dist=delta.length
            axis=delta.normalized();pole=Vector((sign*.105,-1,0))
            pole=(pole-axis*axis.dot(pole)).normalized()
            run=(dist**2+u.length_squared-v.length_squared)/(2*dist)
            thigh=axis*run+pole*sqrt(u.length_squared-run**2)
            A=u.rotation_difference(thigh);B=v.rotation_difference(delta-thigh)
            orient('thigh'+s,pelvis.inverted()@A)
            orient('shin'+s,A.inverted()@B)
            orient('foot'+s,B.inverted()@Q)
            # Scapula leads, forearm and loose wrist follow through.
            swing=-sign*cos(a-.18)
            orient('clavicle'+s,turn(Z,-1.65*cos(a-.1))@turn(Y,sign*.85*sin(2*a)))
            orient('upper'+s,turn(X,4+(18 if fast else 15.4)*swing)@turn(Y,sign*(1.1+.8*sin(a))))
            orient('lower'+s,turn(X,(-25 if fast else -13)+6.4*(-sign*cos(a-.41))))
            orient('hand'+s,turn(X,sign*4*cos(a-.71))@turn(Y,sign*5))
            for dig in range(1,5):
                for k in range(3):orient('digit%d_%d'%(dig,k)+s,turn(Y,sign*(7+dig*2)))
        lean=7.5 if fast else 4.1
        back=turn(X,lean+.73*sin(2*a-.28))@turn(Y,1.1*sin(a))@turn(Z,-2.2*cos(a-.14))
        chest=turn(Z,-(5 if fast else 4)*cos(a-.21))@turn(X,lean-.64*sin(2*a))
        orient('spine',pelvis.inverted()@back)
        orient('chest',back.inverted()@chest)
        orient('neck',chest.inverted()@turn(X,2.2+.54*sin(2*a-.75))@turn(Z,-1.35*cos(a-.39)+9.*look))
        orient('head',turn(X,-1.+.45*sin(2*a-1.3))@turn(Y,.6*cos(a))@turn(Z,26.*look)@turn(X,-7*look))
        return [(s,foot) for s,_,_,foot,_,_,_ in goals]

