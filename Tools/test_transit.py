"""Independent clearance survey for every island dispatch and destination.

These are ideal manoeuvres on empty roads, sampled at 5 cm or 1 degree.
DriverTour separately exercises the actual Unreal steering and braking.
Coordinates below are in metres relative to the harbour centre.
"""
import math
from pathlib import Path
from itertools import permutations
import numpy as np
from test_waterfront import geometry

def cab_ok(x,y,r):
    return abs(x)<=55.20-r and abs(y)<=52.8-r and (
        abs(abs(y)-26)<=2.19-r or min(abs(x),abs(abs(x)-34))<=2.15-r
        or abs(x)>47.87+r or abs(y)>45.45+r)

def boat_ok(x,y,r):
    if abs(y)>45.1-r or abs(x)>55.2-r:return False
    if abs(y)>4.94-r and abs(abs(x)-17)>2.95-r:return False
    if abs(x-17)<3 and abs(y)>35.8-r:return False
    return not (abs(x+17)<3 and y < -35.8+r)

def safe(x,y,yaw,boat):
    extent=6 if boat else 3
    unit=.61 if boat else .47
    fx,fy=math.cos(yaw)*unit,math.sin(yaw)*unit
    for j in range(-extent,extent+1):
        r=(.72 if abs(j)>=5 else 1.39) if boat else 1.15
        if not (boat_ok if boat else cab_ok)(x+j*fx,y+j*fy,r):
            return False
    return True

def leg(a,b,angle):
    n=math.ceil(math.dist(a,b)*20)
    for i in range(n+1):
        t=i/max(n,1)
        yield a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,angle

def sail(a,b):
    x=34*(1-a//2)+(7.47 if a>=4 else -7.47)
    y=1.91*(1 if a%2 else -1)
    u,v=34*(1-b//2),1.91*(1 if b%2 else -1)
    # Pivot at idle. Take the shorter turn and use reverse when appropriate.
    heading=math.pi if a<2 else 0.
    change=(math.atan2(v-y,u-x)-heading+math.pi/2)%math.pi-math.pi/2
    for i in range(91):yield x,y,heading+i*change/90
    yield from leg((x,y),(u,v),heading+change)

def cab(a,b):
    x=34*(1-a//2)
    s=1 if a%2 else -1
    y=s*49.08
    u=34*(1-b//2)
    facing=1 if a in (2,4,5) else -1
    if (a-b)%2==0:
        yield from leg((x,y),(u,y),math.atan2(0,facing))
        return
    # At full steering lock the radius approaches 1.7 m at low speed. Leave a 2 m arc.
    # Back up to the tangent if turning towards the opposite bank at dispatch.
    sign=(1 if u>x else -1) if x!=u else facing
    r=2.
    tx=u-sign*r
    yield from leg((x,y),(tx,y),math.atan2(0,facing))
    for i in range(91):
        t=math.radians(i)
        yield tx+sign*r*math.sin(t),y-s*r*(1-math.cos(t)),math.atan2(-s*math.sin(t),sign*math.cos(t))
    yield from leg((u,y-s*r),(u,-s*26),-s*math.pi/2)

def survey():
    text=(Path(__file__).resolve().parents[1]/'Source/Torrid/Traffic.cpp').read_text(encoding='utf-8-sig')
    for key in ('1-N/2','Side*4908.','Side*191.','Boat?61.:47.','72.:139.','Boat?6:3',
                'X>4787+Clearance','Y>4545+Clearance','FMath::Abs(X-1700)<=295-Clearance'):
        assert key in text,'Update survey to reflect '+key
    for water,route in ((False,cab),(True,sail)):
        count=0
        for a,b in permutations(range(6),2):
            path=list(route(a,b))
            for x,y,yaw in path:assert safe(x,y,yaw,water),(a,b,x,y,yaw)
            count+=len(path)
            district=int(y>0)+(0 if x>17 else 2 if x>-17 else 4)
            assert district==b
        print('PASS',route.__name__,'30 ordered island pairs and',count,'empty-network clearance samples.')
    objects=geometry('Streets.tide',{'WdsCanals'}|{'WdsBoat'+str(j) for j in range(3)}|{'WdsCab'+str(j) for j in range(6)})
    for group,num in [('Cab',6),('Boat',3)]:
        for k in range(num):
            hull=objects['Wds'+group+str(k)][:,:,:3].reshape(-1,3)
            assert np.isfinite(hull).all()
            if group=='Boat':
                # Actual top of the new fittings at worst bob, pitch and roll.
                highest=np.max(hull[:,2]+np.abs(hull[:,0])*math.sin(math.radians(4))+np.abs(hull[:,1])*math.sin(math.radians(1.4)))
                assert highest+.04-3.24<-.55,(k,highest)
            else:
                assert np.max(np.abs(hull[:,1]))<2.3 and np.max(np.abs(hull[:,0]))<1.25
    print('PASS nine vehicle mesh envelopes, including stack and lifebuoy clearance.')

if __name__=='__main__':survey()
